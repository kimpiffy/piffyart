// Run against an isolated server; optionally set HERO_SCREENSHOTS and HERO_BASELINE.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium, webkit } = require("playwright");

const base = process.env.HERO_BASE || "http://127.0.0.1:18777";
const output = process.env.HERO_SCREENSHOTS;
const baselinePath = process.env.HERO_BASELINE;
const baselineMode = process.env.HERO_MODE === "baseline";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome = path.dirname(require.resolve("@fortawesome/fontawesome-free/package.json"));
const projects = {
  art: ["portals", "semiotics", "clothing", "ars-lapsu", "pine", "falmouth-university",
    "piffy", "illustration", "polycephaly", "hca", "matrascence", "simulacra"],
  community: ["wishing-tree", "imagining-a-bright-future", "elgar-at-the-asylum"],
};
const sizes = (process.env.HERO_EXTRA_SIZES === "1" ? [
  ["small-mobile", 320, 700, true],
  ["mobile-575", 575, 844, true],
  ["mobile-576", 576, 844, true],
  ["mobile-767", 767, 1024, true],
] : [
  ["mobile", 390, 844, true],
  ["tablet", 768, 1024, true],
  ["ipad-pro", 1024, 1366, true],
  ["desktop", 1440, 900, false],
]).filter(([name]) => !process.env.HERO_SIZE || process.env.HERO_SIZE === name);

async function prepare(page) {
  await page.route("**/*", route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    const fa = url.match(/font-awesome\/[\d.]+\/(css\/all\.min\.css|webfonts\/[^/?]+)/);
    if (fa) return route.fulfill({ path: path.join(fontAwesome, fa[1]) });
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await page.addInitScript(() => document.addEventListener("DOMContentLoaded", () => {
    const style = document.createElement("style");
    style.textContent = ".site-preloader { display: none !important; }";
    document.head.appendChild(style);
  }));
}

async function gallerySnapshot(page) {
  return page.locator(".project-gallery .gallery-item").evaluateAll(items => items.map(item => {
    const style = getComputedStyle(item);
    const image = item.querySelector("img");
    const imageStyle = getComputedStyle(image);
    const rect = item.getBoundingClientRect();
    return {
      width: rect.width, height: rect.height,
      radius: style.borderRadius, border: style.border, background: style.backgroundColor,
      shadow: style.boxShadow, fit: imageStyle.objectFit, source: image.getAttribute("src"),
    };
  }));
}

async function checkHero(page, label, width, slug) {
  const hero = page.locator(".blob-frame--hero");
  const info = await hero.evaluate((element, inspectTransparency) => {
    const style = getComputedStyle(element);
    const frame = element.getBoundingClientRect();
    const titleElement = document.querySelector(".project-title");
    const title = titleElement.getBoundingClientRect();
    const metadata = document.querySelector(".project-metadata").getBoundingClientRect();
    const description = document.querySelector(".project-description").getBoundingClientRect();
    const shell = document.querySelector(".community-project-shell").getBoundingClientRect();
    const intro = document.querySelector(".project-intro-grid");
    const gallery = document.querySelector(".gallery-grid");
    const gallerySection = document.querySelector(".project-gallery").getBoundingClientRect();
    const galleryItem = gallery.querySelector(".gallery-item").getBoundingClientRect();
    return {
      frame: frame.toJSON(), title: title.toJSON(), metadata: metadata.toJSON(),
      description: description.toJSON(), shell: shell.toJSON(),
      galleryWidth: gallery.getBoundingClientRect().width, galleryItemWidth: galleryItem.width,
      galleryItemLeft: galleryItem.left, galleryTop: gallerySection.top,
      galleryGap: parseFloat(getComputedStyle(gallery).columnGap),
      extraTextGap: parseFloat(getComputedStyle(document.documentElement).fontSize) * 0.5,
      introGap: parseFloat(getComputedStyle(intro).rowGap),
      titleMargin: parseFloat(getComputedStyle(titleElement).marginBottom),
      titleScrollWidth: titleElement.scrollWidth, titleClientWidth: titleElement.clientWidth,
      titleAlign: getComputedStyle(titleElement).textAlign,
      radius: parseFloat(style.borderTopLeftRadius),
      border: style.borderTopWidth, background: style.backgroundColor, shadow: style.boxShadow,
      images: Array.from(element.querySelectorAll("img"), image => {
        let visibleBounds = null;
        if (inspectTransparency) {
          const canvas = document.createElement("canvas");
          canvas.width = image.naturalWidth;
          canvas.height = image.naturalHeight;
          const context = canvas.getContext("2d", { willReadFrequently: true });
          context.drawImage(image, 0, 0);
          const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
          let left = canvas.width, right = 0, top = canvas.height, bottom = 0;
          for (let y = 0; y < canvas.height; y++) {
            for (let x = 0; x < canvas.width; x++) {
              if (!pixels[(y * canvas.width + x) * 4 + 3]) continue;
              left = Math.min(left, x); right = Math.max(right, x + 1);
              top = Math.min(top, y); bottom = Math.max(bottom, y + 1);
            }
          }
          visibleBounds = { left, right, top, bottom };
        }
        const imageStyle = getComputedStyle(image);
        return {
          box: image.getBoundingClientRect().toJSON(), visibleBounds,
          naturalWidth: image.naturalWidth, naturalHeight: image.naturalHeight,
          fit: imageStyle.objectFit, radius: parseFloat(imageStyle.borderTopLeftRadius),
          maxWidth: parseFloat(imageStyle.maxWidth) / 100,
        };
      }),
    };
  }, slug === "piffy");
  assert.equal(info.border, "0px", `${label}: hero has a border`);
  assert.equal(info.background, "rgba(0, 0, 0, 0)", `${label}: hero has a background`);
  assert.equal(info.radius, slug === "piffy" ? 0 : 34, `${label}: hero frame radius`);
  assert.equal(info.shadow, "none", `${label}: hero has a container shadow`);
  assert(info.titleScrollWidth <= info.titleClientWidth + 1, `${label}: title overflows its column`);
  assert(info.frame.left >= -0.5 && info.frame.right <= width + 0.5, `${label}: hero overflows`);
  for (const [name, rect] of Object.entries({
    title: info.title, metadata: info.metadata, description: info.description,
  })) {
    assert(rect.left >= -0.5 && rect.right <= width + 0.5, `${label}: ${name} overflows`);
  }
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    `${label}: horizontal page overflow`);
  assert(info.galleryTop >= Math.max(info.frame.bottom, info.description.bottom) - 1,
    `${label}: hero or text overlaps the gallery`);
  const landscape = info.images[0].naturalWidth > info.images[0].naturalHeight;
  if (width >= 768 && !landscape) {
    assert(info.title.right <= info.frame.left + 1, `${label}: title is not left of hero`);
    assert(info.metadata.width >= 270, `${label}: text column is too narrow`);
    assert(Math.abs(info.frame.top - info.title.top) < 1, `${label}: hero is not aligned with the title`);
    assert(Math.abs(info.metadata.top - info.title.bottom - info.titleMargin - info.introGap) < 1,
      `${label}: excess space between title and metadata`);
    assert(Math.abs(info.description.top - info.metadata.bottom - info.introGap) < 1,
      `${label}: excess space between metadata and description`);
  } else {
    assert(info.title.bottom <= info.frame.top + 1, `${label}: title is not above hero`);
    assert(info.frame.bottom <= info.metadata.top + 1, `${label}: metadata is not below hero`);
    assert(info.metadata.bottom <= info.description.top + 1, `${label}: description is not below metadata`);
    if (landscape) {
      const expectedWidth = width >= 768 ? info.galleryWidth : info.galleryItemWidth;
      assert.equal(info.titleAlign, "center", `${label}: landscape heading is not centred`);
      for (const [name, rect] of Object.entries({
        title: info.title, hero: info.frame, metadata: info.metadata, description: info.description,
        image: info.images[0].box,
      })) {
        assert(Math.abs(rect.width - expectedWidth) < 1, `${label}: ${name} does not match gallery width`);
      }
      assert(Math.abs(info.frame.left + info.frame.width / 2 - info.shell.left - info.shell.width / 2) < 1,
        `${label}: landscape hero is not centred`);
    }
  }
  if (width < 768) {
    for (const [name, rect] of Object.entries({
      hero: info.frame, metadata: info.metadata, description: info.description,
    })) {
      assert(Math.abs(rect.width - info.galleryItemWidth) < 1 &&
        Math.abs(rect.left - info.galleryItemLeft) < 1, `${label}: ${name} is not aligned with the gallery`);
    }
  }
  for (const image of info.images) {
    assert(image.naturalWidth && image.naturalHeight, `${label}: artwork did not load`);
    assert.equal(image.fit, "contain", `${label}: artwork is not contained`);
    assert.equal(image.radius, slug === "piffy" ? 0 : 34, `${label}: artwork corner radius`);
    assert(Math.abs(image.box.width / image.box.height - image.naturalWidth / image.naturalHeight) < 0.01,
      `${label}: artwork proportions changed`);
    const bounds = image.visibleBounds || {
      left: 0, right: image.naturalWidth, top: 0, bottom: image.naturalHeight,
    };
    const visibleLeft = image.box.left + image.box.width * bounds.left / image.naturalWidth;
    const visibleRight = image.box.left + image.box.width * bounds.right / image.naturalWidth;
    const visibleTop = image.box.top + image.box.height * bounds.top / image.naturalHeight;
    const visibleBottom = image.box.top + image.box.height * bounds.bottom / image.naturalHeight;
    assert(visibleLeft >= info.frame.left - 0.5 && visibleRight <= info.frame.right + 0.5 &&
      visibleTop >= info.frame.top - 0.5 && visibleBottom <= info.frame.bottom + 0.5,
    `${label}: visible artwork exceeds the hero frame`);
    const expectedScale = Math.min(
      info.frame.width * image.maxWidth / image.naturalWidth, info.frame.height / image.naturalHeight,
    );
    assert(Math.abs(image.box.width - image.naturalWidth * expectedScale) < 1,
      `${label}: artwork does not fill the available hero area proportionally`);
    const widthTolerance = slug === "piffy" ? 6 : 1;
    assert(Math.abs(visibleRight - visibleLeft - info.frame.width) < widthTolerance,
      `${label}: hero image does not fill the column`);
  }
  const normal = info.images[0];
  const bounds = normal.visibleBounds || { left: 0, right: normal.naturalWidth };
  const visibleLeft = normal.box.left + normal.box.width * bounds.left / normal.naturalWidth;
  const visibleRight = normal.box.left + normal.box.width * bounds.right / normal.naturalWidth;
  assert(Math.abs(visibleRight - visibleLeft - info.frame.width) < 1,
    `${label}: visible hero does not fill the column`);
  if (width >= 768 && !landscape) {
    assert(Math.abs(visibleLeft - info.description.right - info.galleryGap - info.extraTextGap) < 1,
      `${label}: description does not have the additional hero spacing`);
    assert(Math.abs(info.metadata.width - info.description.width - info.extraTextGap) < 1 &&
      Math.abs(info.metadata.left - info.description.left) < 1,
    `${label}: description is not slightly narrower than the text column`);
  }
  if (slug === "piffy") {
    assert(Math.abs(info.images[0].box.left + info.images[0].box.width / 2 -
      info.frame.left - info.frame.width / 2) < 1, `${label}: Piffy is not centred`);
  }
  return info.images.length;
}

async function checkInteraction(page, label, width, slug, imageCount) {
  const hero = page.locator(".blob-frame--hero");
  if (slug === "piffy" && width === 1440) {
    await hero.hover();
    assert.equal(await hero.evaluate(element => getComputedStyle(element).boxShadow), "none",
      `${label}: hover adds a box around Piffy`);
    await page.keyboard.press("Tab");
    await hero.focus();
    assert.notEqual(await hero.evaluate(element => getComputedStyle(element).outlineStyle), "none",
      `${label}: Piffy has no keyboard focus indicator`);
  }
  if (imageCount > 1 && width === 1440) {
    await hero.click();
    await page.waitForFunction(() => Number(getComputedStyle(
      document.querySelector(".blob-frame--hero .gallery-swap-img--uv")
    ).opacity) > 0.99);
    assert(await hero.evaluate(element => element.classList.contains("is-toggled")), `${label}: UV swap`);
    await hero.click();
  } else if (slug === "portals" && width === 1440) {
    await hero.click();
    assert.equal(await page.locator("#communityImageOverlay").getAttribute("aria-hidden"), "false");
    await page.locator("#communityImageOverlayClose").click();
  }
}

(async () => {
  if (baselineMode) assert(baselinePath, "Set HERO_BASELINE when capturing the baseline");
  if (output) fs.mkdirSync(output, { recursive: true });
  const baseline = baselinePath && !baselineMode ? JSON.parse(fs.readFileSync(baselinePath, "utf8")) : {};
  const snapshots = {};
  const browser = await (process.env.HERO_BROWSER === "webkit" ? webkit : chromium).launch();
  try {
    for (const [size, width, height, touch] of sizes) {
      const page = await browser.newPage({ viewport: { width, height }, hasTouch: touch, reducedMotion: "reduce" });
      await prepare(page);
      for (const [kind, slugs] of Object.entries(projects)) {
        for (const slug of slugs) {
          const label = `${kind}-${slug}-${size}`;
          const url = kind === "art" ? `/work/art/${slug}/` : `/community/${slug}/`;
          await page.mouse.move(0, 0);
          const response = await page.goto(`${base}${url}`, { waitUntil: "load" });
          assert.equal(response.status(), 200, label);
          await page.evaluate(() => document.fonts.ready);
          await page.locator(".blob-frame--hero img").evaluateAll(images =>
            Promise.all(images.map(image => image.decode())));
          await page.locator(".project-gallery img").evaluateAll(images =>
            Promise.all(images.map(image => image.decode())));
          snapshots[label] = await gallerySnapshot(page);
          if (!baselineMode) {
            if (baselinePath) assert.deepEqual(snapshots[label], baseline[label], `${label}: gallery changed`);
            const imageCount = await checkHero(page, label, width, slug);
            if (output) {
              await page.screenshot({ path: path.join(output, `${label}.png`) });
              await page.screenshot({
                path: path.join(output, `${label}-fullpage.jpg`), fullPage: true, quality: 90,
                style: ".site-footer { visibility: hidden !important; }",
              });
            }
            await checkInteraction(page, label, width, slug, imageCount);
          }
        }
      }
      await page.close();
      console.log(`${size}: ${baselineMode ? "gallery baseline captured" : "15 project heroes passed"}`);
    }
  } finally {
    await browser.close();
  }
  if (baselineMode) fs.writeFileSync(baselinePath, JSON.stringify(snapshots, null, 2));
})().catch(error => { console.error(error); process.exitCode = 1; });
