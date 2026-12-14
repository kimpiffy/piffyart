import hashlib
import hmac
import json
import os
import re
import sqlite3
import stat
import subprocess
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from PIL import Image, UnidentifiedImageError


SUFFIXED_IMAGE = re.compile(
    r"^(?P<base>[A-Za-z0-9.-]+?)(?:_[A-Za-z0-9]{7})+\.(?P<ext>png|jpe?g|webp)$",
    re.IGNORECASE,
)
IMAGE_TOKEN = re.compile(r"[A-Za-z0-9._-]+\.(?:png|jpe?g|webp)", re.IGNORECASE)
STEM_TOKEN = re.compile(r"[A-Za-z0-9.-]+(?:_[A-Za-z0-9]{7})+")
SOURCE_EXTENSIONS = {
    ".cfg", ".css", ".csv", ".example", ".html", ".ini", ".js", ".json", ".jsx", ".md",
    ".mjs", ".py", ".rst", ".sh", ".sql", ".svg", ".toml", ".ts", ".tsx",
    ".txt", ".xml", ".yaml", ".yml",
}


def signature(info):
    return {
        "dev": info.st_dev,
        "inode": info.st_ino,
        "size": info.st_size,
        "mtime_ns": info.st_mtime_ns,
        "ctime_ns": info.st_ctime_ns,
        "links": info.st_nlink,
    }


def digest_file(path, expected=None):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as source:
        before = signature(os.fstat(source.fileno()))
        if expected is not None and before != expected:
            raise CommandError(f"File changed during audit: {path}")
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        if signature(os.fstat(source.fileno())) != before:
            raise CommandError(f"File changed during audit: {path}")
    if signature(path.lstat()) != before:
        raise CommandError(f"File changed during audit: {path}")
    return digest


def literal_references(text, names, stems):
    found = set()
    for match in IMAGE_TOKEN.finditer(text):
        token = match.group().casefold()
        for index in range(len(token)):
            name = token[index:]
            if name in names:
                found.add(name)
    for match in STEM_TOKEN.finditer(text):
        token = match.group().casefold()
        for index in range(len(token)):
            found.update(stems.get(token[index:], ()))
    return found


def git_paths(project, *args):
    try:
        result = subprocess.run(
            ["git", "-C", str(project), *args],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as exc:
        raise CommandError("Unable to inspect Git tracking and source files.") from exc
    return result.stdout


def database_references(path, names, stems):
    refs = set()
    try:
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            tables = [
                row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            ]
            if "shop_productimage" not in tables:
                raise CommandError("SQLite database does not contain shop_productimage.")
            for table in tables:
                quoted = '"' + table.replace('"', '""') + '"'
                for row in db.execute(f"SELECT * FROM {quoted}"):
                    for value in row:
                        if isinstance(value, str):
                            refs.update(literal_references(value, names, stems))
        finally:
            db.close()
    except sqlite3.Error as exc:
        raise CommandError(f"Unable to read local SQLite database: {exc}") from exc
    return refs


def source_references(project, media, paths, names, stems):
    refs = set()
    for raw in paths:
        relative = os.fsdecode(raw)
        path = project / relative
        if path.suffix.casefold() not in SOURCE_EXTENSIONS:
            continue
        if path.is_relative_to(media):
            continue
        if path.is_symlink() or not path.is_file():
            raise CommandError(f"Cannot safely inspect source file: {path}")
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise CommandError(f"Cannot inspect source file: {path}") from exc
        refs.update(literal_references(content, names, stems))
    return refs


def collect_files(media):
    files = {}

    def failed(error):
        raise CommandError(f"Cannot enumerate media: {error}")

    for directory, subdirs, names in os.walk(media, followlinks=False, onerror=failed):
        directory = Path(directory)
        for name in list(subdirs):
            if (directory / name).is_symlink():
                subdirs.remove(name)
                names.append(name)
        for name in names:
            path = directory / name
            info = path.lstat()
            files[path.relative_to(media).as_posix()] = info
    return files


def load_inventory(path, media):
    if not path:
        return {}, None
    data = path.read_bytes()
    try:
        inventory = json.loads(data)
        if Path(inventory["root"]).resolve() != media:
            raise CommandError("Inventory media root does not match.")
        files = inventory["files"]
        entries = {item["path"]: item for item in files}
        if len(entries) != len(files):
            raise CommandError("Inventory contains duplicate paths.")
    except (ValueError, KeyError, TypeError) as exc:
        raise CommandError("Invalid media inventory.") from exc
    return entries, hashlib.sha256(data).hexdigest()


def matches_inventory(info, entry):
    return all(
        entry.get(key) == value
        for key, value in (
            ("dev", info.st_dev), ("inode", info.st_ino),
            ("size", info.st_size), ("mtime_ns", info.st_mtime_ns),
        )
    )


def valid_image(path):
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            image.load()
        return True
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
        return False


def make_report(project, media, database, inventory_path, progress):
    tracked_raw = git_paths(project, "ls-files", "-z", "--cached").split(b"\0")
    tracked = {os.fsdecode(path) for path in tracked_raw if path}
    sources = [
        path for path in git_paths(
            project, "ls-files", "-z", "--cached", "--others", "--exclude-standard"
        ).split(b"\0") if path
    ]
    files = collect_files(media)
    names = {Path(path).name.casefold() for path in files}
    stems = {}
    for name in names:
        stems.setdefault(Path(name).stem, set()).add(name)
    db_refs = database_references(database, names, stems)
    code_refs = source_references(project, media, sources, names, stems)
    inventory, inventory_hash = load_inventory(inventory_path, media)
    media_prefix = media.relative_to(project).as_posix()
    candidates, protected, ambiguous = [], [], []
    canonical_cache = {}
    total_bytes = sum(info.st_size for info in files.values() if stat.S_ISREG(info.st_mode))

    for index, (relative, info) in enumerate(sorted(files.items()), 1):
        if index % 5000 == 0:
            progress(f"Checked {index}/{len(files)} media entries")
        path = media / relative
        name = path.name.casefold()
        reasons = []
        if f"{media_prefix}/{relative}" in tracked:
            reasons.append("git-tracked")
        if name in db_refs:
            reasons.append("database-reference")
        if name in code_refs:
            reasons.append("application-reference")
        if reasons:
            protected.append({"path": relative, "reasons": reasons})
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            ambiguous.append({"path": relative, "reason": "not-a-single-link-regular-file"})
            continue
        match = SUFFIXED_IMAGE.fullmatch(path.name)
        if not match or path.parent != media / "products":
            ambiguous.append({"path": relative, "reason": "unmatched-or-ambiguous-name"})
            continue
        canonical = path.with_name(match.group("base") + "." + match.group("ext"))
        canonical_relative = canonical.relative_to(media).as_posix()
        canonical_info = files.get(canonical_relative)
        if (
            canonical_info is None
            or f"{media_prefix}/{canonical_relative}" not in tracked
            or not stat.S_ISREG(canonical_info.st_mode)
            or canonical_info.st_nlink != 1
        ):
            ambiguous.append({"path": relative, "reason": "canonical-not-verified-tracked-file"})
            continue
        if inventory_path and (
            relative not in inventory or canonical_relative not in inventory
            or not matches_inventory(info, inventory[relative])
            or not matches_inventory(canonical_info, inventory[canonical_relative])
        ):
            ambiguous.append({"path": relative, "reason": "changed-or-absent-in-inventory"})
            continue
        if canonical_relative not in canonical_cache:
            canonical_signature = signature(canonical_info)
            image_valid = valid_image(canonical)
            canonical_hash = digest_file(canonical, canonical_signature)
            canonical_cache[canonical_relative] = (image_valid, canonical_hash, canonical_signature)
        image_valid, canonical_hash, canonical_signature = canonical_cache[canonical_relative]
        if not image_valid:
            ambiguous.append({"path": relative, "reason": "invalid-canonical-image"})
            continue
        file_signature = signature(info)
        file_hash = digest_file(path, file_signature)
        if file_hash != canonical_hash:
            reason = "content-mismatch" if valid_image(path) else "invalid-image"
            ambiguous.append({"path": relative, "reason": reason})
            continue
        if inventory_path and (
            inventory[relative].get("sha256") not in (None, file_hash)
            or inventory[canonical_relative].get("sha256") not in (None, canonical_hash)
        ):
            ambiguous.append({"path": relative, "reason": "inventory-hash-mismatch"})
            continue
        candidates.append({
            "path": relative, "canonical": canonical_relative,
            "sha256": file_hash, "file": file_signature,
            "canonical_file": canonical_signature,
        })

    recoverable = sum(item["file"]["size"] for item in candidates)
    return {
        "version": 1,
        "project_root": str(project),
        "media_root": str(media),
        "database_path": str(database),
        "database_file": signature(database.stat()),
        "inventory_path": str(inventory_path) if inventory_path else None,
        "inventory_sha256": inventory_hash,
        "summary": {
            "file_count": len(files), "total_bytes": total_bytes,
            "removable_count": len(candidates), "recoverable_bytes": recoverable,
            "expected_remaining": len(files) - len(candidates),
            "protected_count": len(protected), "ambiguous_count": len(ambiguous),
        },
        "candidates": candidates, "protected": protected, "ambiguous": ambiguous,
    }


class Command(BaseCommand):
    help = "Audit local media; deletion requires an explicitly approved manifest."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--project-root", required=True)
        parser.add_argument("--media-root", required=True)
        parser.add_argument("--database-path", required=True)
        parser.add_argument("--inventory")
        parser.add_argument("--output")
        parser.add_argument("--apply-manifest")
        parser.add_argument("--approved-sha256")
        parser.add_argument("--confirm-quiescent", action="store_true")
        parser.add_argument("--confirm-backup", action="store_true")

    def handle(self, *args, **options):
        try:
            self.audit(**options)
        except OSError as exc:
            raise CommandError(f"Local media audit failed: {exc}") from exc

    def audit(self, **options):
        project = Path(options["project_root"]).absolute()
        media = Path(options["media_root"]).absolute()
        database = Path(options["database_path"]).absolute()
        for path in (project, media, database):
            if path.resolve() != path:
                raise CommandError(f"Symlinked or non-canonical path is not allowed: {path}")
        if not project.is_dir() or not media.is_dir() or not database.is_file():
            raise CommandError("Project, media directory and local SQLite database must exist.")
        if media != project / "media" or not database.is_relative_to(project) or database.is_relative_to(media):
            raise CommandError("Use the project's local media directory and a separate local SQLite database.")
        actual_root = Path(os.fsdecode(git_paths(project, "rev-parse", "--show-toplevel")).strip()).resolve()
        if actual_root != project:
            raise CommandError("Project root must be the Git repository root.")
        inventory_path = Path(options["inventory"]).resolve() if options.get("inventory") else None
        apply_path = options.get("apply_manifest")
        output = options.get("output")
        if apply_path:
            if (
                output or not options.get("approved_sha256")
                or not options.get("confirm_quiescent")
                or not options.get("confirm_backup")
            ):
                raise CommandError(
                    "Apply requires an approved SHA-256, quiescent and backup confirmations, without --output."
                )
            content = Path(apply_path).read_bytes()
            actual_hash = hashlib.sha256(content).hexdigest()
            if not hmac.compare_digest(actual_hash, options["approved_sha256"].lower()):
                raise CommandError("Manifest approval SHA-256 does not match.")
            try:
                approved = json.loads(content)
            except ValueError as exc:
                raise CommandError("Invalid approved manifest.") from exc
            if inventory_path is None and approved.get("inventory_path"):
                inventory_path = Path(approved["inventory_path"]).resolve()
        else:
            if not output:
                raise CommandError("Dry run requires --output for the complete manifest.")
            output_path = Path(output).resolve()
            if output_path.is_relative_to(media):
                raise CommandError("Manifest must not be written inside the media directory.")

        report = make_report(project, media, database, inventory_path, self.stdout.write)
        if apply_path:
            if report != approved:
                raise CommandError("State changed since the approved manifest; no files were deleted.")
            for item in report["candidates"]:
                path = media / item["path"]
                if signature(path.lstat()) != item["file"]:
                    raise CommandError(f"File changed before deletion: {path}")
                path.unlink()
            self.stdout.write(f"Deleted {len(report['candidates'])} approved local files.")
            return

        with output_path.open("x", encoding="utf-8") as target:
            json.dump(report, target, indent=2)
            target.write("\n")
        self.stdout.write(json.dumps(report["summary"], sort_keys=True))
        self.stdout.write(f"Dry-run manifest: {output_path}")
