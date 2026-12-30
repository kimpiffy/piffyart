const assert = require('node:assert/strict');
const { execFileSync, spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const sharp = require('sharp');

test('media optimization preserves existing targets and creates missing ones', async (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'piffy-media-test-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const images = path.join(root, 'static', 'img');
  const videos = path.join(root, 'static', 'video');
  fs.mkdirSync(images, { recursive: true });
  fs.mkdirSync(videos, { recursive: true });
  fs.mkdirSync(path.join(root, 'scripts'));
  fs.copyFileSync(path.join(__dirname, 'optimize-media.js'), path.join(root, 'scripts', 'optimize-media.js'));

  const image = { create: { width: 800, height: 800, channels: 3, background: '#ff00aa' } };
  await sharp(image).png().toFile(path.join(images, 'existing.png'));
  await sharp(image).png().toFile(path.join(images, 'new.png'));
  await sharp(image).webp().toFile(path.join(images, 'existing.webp'));
  await sharp({ create: { width: 2001, height: 2, channels: 3, background: '#00ff00' } })
    .webp().toFile(path.join(images, 'large.webp'));
  fs.writeFileSync(path.join(images, 'drawing.svg'),
    `<svg xmlns="http://www.w3.org/2000/svg">${' '.repeat(1000)}<path d="M0 0h10v10z"/></svg>`);
  fs.writeFileSync(path.join(images, 'new-drawing.svg'),
    `<svg xmlns="http://www.w3.org/2000/svg">${' '.repeat(1000)}<path d="M0 0h10v10z"/></svg>`);
  fs.writeFileSync(path.join(images, 'drawing.optimized.svg'), '<svg>existing</svg>');
  execFileSync(require('ffmpeg-static'), [
    '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=black:s=32x32:d=0.2',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', path.join(videos, 'clip.mp4'),
  ]);
  fs.writeFileSync(path.join(videos, 'clip-optimized.mp4'), 'existing video');

  const protectedPaths = [
    path.join(images, 'existing.webp'),
    path.join(images, 'large.webp'),
    path.join(images, 'drawing.optimized.svg'),
    path.join(videos, 'clip-optimized.mp4'),
  ];
  const originals = protectedPaths.map(file => fs.readFileSync(file));
  const nodeModules = path.dirname(path.dirname(require.resolve('sharp/package.json')));
  const result = spawnSync(process.execPath, [path.join(root, 'scripts', 'optimize-media.js')], {
    encoding: 'utf8',
    env: { ...process.env, NODE_PATH: nodeModules },
  });
  assert.equal(result.status, 0, result.stderr);
  protectedPaths.forEach((file, index) => {
    assert.deepEqual(fs.readFileSync(file), originals[index], `${path.basename(file)} was changed`);
  });
  assert(fs.existsSync(path.join(images, 'new.webp')), 'missing WebP target was not created');
  assert(fs.existsSync(path.join(images, 'new-drawing.optimized.svg')), 'missing SVG target was not created');
  assert.match(result.stdout, /target already exists/, 'existing targets were not reported');
  assert.doesNotMatch(result.stderr, /Cannot use same file for input and output/);
});
