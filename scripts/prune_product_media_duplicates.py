#!/usr/bin/env python3
"""Retired unsafe cleanup; use the manifest-based local media audit instead."""


if __name__ == "__main__":
    raise SystemExit(
        "Legacy media pruning is disabled. Use manage.py audit_local_media "
        "to prepare a dry-run manifest for explicit review."
    )
