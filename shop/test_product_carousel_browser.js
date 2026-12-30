// Isolated server fixtures: carousel-single, carousel-two, carousel-five and carousel-seven.
// TASK10_SCREENSHOTS is the output directory; TASK10_PHASE=before captures the baseline.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK10_BASE || "http://127.0.0.1:18770";
const output = process.env.TASK10_SCREENSHOTS;
const before = process.env.TASK10_PHASE === "before";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

async function setup(page) {
  await page.route("**/*", route => {
    const url = route.request().url();
    const image = url.match(/\/media\/products\/task10-(\d)\.svg/);
    if (image) {
      const index = Number(image[1]);
      const [width, height] = index % 2 ? [600, 1100] : [1100, 600];
      return route.fulfill({
        contentType: "image/svg+xml",
        body: `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}"><rect width="100%" height="100%" fill="${["#7b6cf6", "#ff4bb3", "#e0ff9a", "#b4659a", "#7083c0", "#729a80", "#996caa"][index]}"/><text x="50%" y="50%" text-anchor="middle" fill="#031624" font-size="80">Image ${index + 1}</text></svg>`,
      });
    }
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await page.addInitScript(() => {
    document.addEventListener("DOMContentLoaded", () => {
      const style = document.createElement("style");
      style.textContent = ".site-preloader { display: none !important; }";
      document.head.appendChild(style);
    });
  });
}

async function snapshot(page, name, fullPage = false) {
  if (output) await page.screenshot({ path: path.join(output, name), fullPage });
}

async function imageIndex(page) {
  return Number((await page.locator("#main-img").getAttribute("src")).match(/task10-(\d)/)[1]);
}

async function assertActive(page, index, count = 5) {
  assert.equal(await imageIndex(page), index);
  const dots = page.locator(".carousel-dot");
  assert.equal(await dots.count(), count);
  assert.equal(await dots.locator(".active").count(), 0);
  for (let position = 0; position < count; position++) {
    const dot = dots.nth(position);
    assert.equal(await dot.evaluate(element => element.classList.contains("active")), position === index);
    assert.equal(await dot.getAttribute("aria-pressed"), String(position === index));
    assert.equal(await dot.getAttribute("aria-label"), `Show image ${position + 1} of ${count}`);
    assert(await dot.evaluate((element, color) => element.classList.contains(`site-preloader__dot--${color}`),
      ["lilac", "pink", "uranium"][position % 3]));
  }
}

async function assertImageBounds(page, width, height) {
  const geometry = await page.locator("#productImageOverlayImage").evaluate(image => {
    const rect = image.getBoundingClientRect();
    return { left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom,
      width: rect.width, height: rect.height, natural: image.naturalWidth / image.naturalHeight };
  });
  assert(geometry.width > 0 && geometry.height > 0);
  assert(geometry.left >= 0 && geometry.top >= 0 && geometry.right <= width && geometry.bottom <= height);
  assert(Math.abs(geometry.width / geometry.height - geometry.natural) < 0.02);
  assert(Math.abs((geometry.left + geometry.right) / 2 - width / 2) < 2);
  assert(Math.abs((geometry.top + geometry.bottom) / 2 - height / 2) < 2);
}

async function checkViewport(browser, label, width, height) {
  const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
  await setup(page);
  await page.clock.install();
  await page.goto(`${base}/shop/carousel-five/`);
  const trigger = page.locator(".carousel-container");
  const modal = page.locator("#productImageOverlay");
  const close = page.locator("#productImageOverlayClose");
  await trigger.scrollIntoViewIfNeeded();
  await snapshot(page, `${before ? "before" : "after"}-${label}-carousel.png`, before);
  if (before) {
    await trigger.click();
    await snapshot(page, `before-${label}-modal.png`, true);
    await page.close();
    return;
  }
  assert(await modal.isHidden());
  assert.equal(await modal.evaluate(element => element.getClientRects().length), 0);
  assert.equal(await page.locator("#productImageOverlayImage").getAttribute("src"), null);
  assert.equal(await page.locator(".carousel-dot").count(), 5);
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  assert.equal(await page.locator(".buy-btn").count(), 1);
  assert.equal(await page.locator("#variantSelect option").count(), 1);
  const center = await page.evaluate(() => {
    const carousel = document.querySelector(".carousel-container").getBoundingClientRect();
    const dots = document.querySelector(".carousel-dots").getBoundingClientRect();
    return Math.abs(carousel.left + carousel.width / 2 - dots.left - dots.width / 2);
  });
  assert(center < 2, `indicators not centered: ${center}px`);
  const footer = await page.evaluate(() => {
    const dots = document.querySelector(".carousel-dots");
    dots.scrollIntoView({ block: "center" });
    return dots.getBoundingClientRect().bottom <= document.querySelector(".site-footer").getBoundingClientRect().top + 1;
  });
  assert(footer, "indicators obscured by footer");
  await assertActive(page, 0);
  for (let index = 1; index < 5; index++) {
    await page.clock.fastForward(4000);
    await assertActive(page, index);
  }
  await page.locator(".carousel-dot").nth(2).click();
  await assertActive(page, 2);
  const source = await page.locator("#main-img").getAttribute("src");
  await trigger.click();
  assert(await modal.isVisible());
  assert.equal(await modal.getAttribute("aria-modal"), "true");
  assert.equal(await page.locator("#productImageOverlayImage").getAttribute("src"), source);
  assert(await close.evaluate(element => element === document.activeElement));
  assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "lowercase");
  await page.mouse.move(1, 1);
  await close.evaluate(element => element.blur());
  const closeStyle = await close.evaluate(element => {
    const style = getComputedStyle(element);
    return { font: style.fontFamily, stroke: style.webkitTextStrokeWidth,
      decoration: style.textDecorationLine, transform: style.textTransform,
      color: style.color, fill: style.webkitTextFillColor };
  });
  assert.match(closeStyle.font.toLowerCase(), /picnic/);
  assert.equal(closeStyle.stroke, "0px");
  assert.equal(closeStyle.decoration, "none");
  assert.equal(closeStyle.transform, "lowercase");
  assert.equal(closeStyle.color, "rgb(224, 255, 154)");
  assert.equal(closeStyle.fill, closeStyle.color);
  await close.hover();
  assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "uppercase");
  assert.equal(await close.evaluate(element => getComputedStyle(element).color), closeStyle.color);
  assert.equal(await close.evaluate(element => getComputedStyle(element).webkitTextFillColor), closeStyle.color);
  await page.mouse.move(1, 1);
  await page.clock.fastForward(200);
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("DOM.enable");
  await cdp.send("CSS.enable");
  const root = await cdp.send("DOM.getDocument");
  const { nodeId } = await cdp.send("DOM.querySelector", { nodeId: root.root.nodeId, selector: "#productImageOverlayClose" });
  const normalShadow = await close.evaluate(element => getComputedStyle(element).textShadow);
  await cdp.send("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: ["focus", "focus-visible"] });
  await page.clock.fastForward(200);
  const focusStyle = await close.evaluate(element => {
    const style = getComputedStyle(element);
    return { outline: style.outlineStyle, border: style.borderTopStyle,
      background: style.backgroundColor, shadow: style.textShadow, transform: style.textTransform,
      color: style.color, fill: style.webkitTextFillColor, boxShadow: style.boxShadow };
  });
  assert.equal(focusStyle.outline, "none");
  assert.equal(focusStyle.border, "none");
  assert.equal(focusStyle.background, "rgba(0, 0, 0, 0)");
  assert.equal(focusStyle.boxShadow, "none");
  assert.equal(focusStyle.transform, "lowercase");
  assert.equal(focusStyle.color, closeStyle.color);
  assert.equal(focusStyle.fill, closeStyle.color);
  assert.notEqual(focusStyle.shadow, normalShadow);
  await cdp.send("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: ["active"] });
  assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "uppercase");
  assert.equal(await close.evaluate(element => getComputedStyle(element).color), closeStyle.color);
  assert.equal(await close.evaluate(element => getComputedStyle(element).webkitTextFillColor), closeStyle.color);
  await cdp.send("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: [] });
  await cdp.detach();
  await close.focus();
  await page.locator(".buy-btn").evaluate(element => element.focus());
  assert(await close.evaluate(element => element === document.activeElement));
  await page.keyboard.press("Tab");
  assert(await close.evaluate(element => element === document.activeElement));
  await page.keyboard.press("Shift+Tab");
  assert(await close.evaluate(element => element === document.activeElement));
  await assertImageBounds(page, width, height);
  await snapshot(page, `after-${label}-modal.png`);
  await page.clock.fastForward(12000);
  assert.equal(await imageIndex(page), 2);
  await page.keyboard.press("Escape");
  assert(await modal.isHidden());
  await page.waitForFunction(() => !document.getElementById("productImageOverlayImage").hasAttribute("src"), null, { polling: 50 });
  assert(await trigger.evaluate(element => element === document.activeElement));
  await page.clock.fastForward(4000);
  await assertActive(page, 3);
  await trigger.click();
  assert.equal(await page.locator("#productImageOverlayImage").getAttribute("src"), await page.locator("#main-img").getAttribute("src"));
  await page.locator("#productImageOverlayImage").evaluate(image => image.decode());
  await assertImageBounds(page, width, height);
  await close.click();
  assert(await modal.isHidden());
  await trigger.click();
  await modal.click({ position: { x: 2, y: 2 } });
  assert(await modal.isHidden());
  assert(await trigger.evaluate(element => element === document.activeElement));
  await page.close();
  console.log(`${label}: carousel, dialog, timing and layout passed`);
}

async function checkTabletSizing(browser) {
  for (const [label, width, height, touch, expected] of [
    ["phone", 390, 844, true, 1],
    ["phone-landscape", 844, 390, true, 1],
    ["tablet-portrait", 768, 1024, true, 0.6],
    ["tablet-air", 820, 1180, true, 0.6],
    ["tablet-landscape", 1024, 768, true, 0.6],
    ["tablet-pro-portrait", 1024, 1366, true, 0.6],
    ["tablet-pro-landscape", 1366, 1024, true, 0.6],
    ["desktop", 1024, 768, false, 1],
    ["large-desktop", 1440, 900, false, 1],
  ]) {
    const page = await browser.newPage({
      viewport: { width, height }, hasTouch: touch, isMobile: touch,
      reducedMotion: "reduce",
    });
    await setup(page);
    await page.goto(`${base}/shop/carousel-five/`);
    const ratio = await page.locator(".product-carousel").evaluate(carousel => {
      const parent = carousel.parentElement;
      const style = getComputedStyle(parent);
      const contentWidth = parent.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      return carousel.getBoundingClientRect().width / contentWidth;
    });
    assert(Math.abs(ratio - expected) < 0.02, `${label}: expected ${expected}, got ${ratio}`);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (label === "tablet-air") await snapshot(page, "tablet-touch-carousel.png", true);
    await page.close();
    console.log(`${label}: carousel size passed`);
  }
}

async function checkDotWrapping(browser) {
  for (const [width, height] of [[320, 700], [820, 1180]]) {
    const page = await browser.newPage({ viewport: { width, height }, hasTouch: true, isMobile: true });
    await setup(page);
    await page.goto(`${base}/shop/carousel-seven/`);
    await assertActive(page, 0, 7);
    const bounds = await page.locator(".carousel-dots").evaluate(container => {
      const rect = container.getBoundingClientRect();
      return [...container.querySelectorAll("button")].every(dot => {
        const bounds = dot.getBoundingClientRect();
        return bounds.left >= rect.left - 1 && bounds.right <= rect.right + 1;
      });
    });
    assert(bounds, `${width}: dots extend outside their container`);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.locator(".carousel-dot").nth(6).click();
    await assertActive(page, 6, 7);
    await page.close();
  }
}

(async () => {
  const browser = await chromium.launch();
  try {
    if (!before) {
      await checkTabletSizing(browser);
      await checkDotWrapping(browser);
    }
    for (const [label, width, height] of [
      ["mobile", 390, 844], ["mobile-landscape", 844, 390],
      ["tablet", 768, 1024], ["tablet-landscape", 1024, 768], ["desktop", 1440, 900],
    ]) await checkViewport(browser, label, width, height);
    if (!before) {
      const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
      await setup(page);
      for (const [slug, count] of [["carousel-single", 1], ["carousel-two", 2]]) {
        await page.goto(`${base}/shop/${slug}/`);
        assert.equal(await page.locator(".carousel-dot").count(), count);
        await assertActive(page, 0, count);
        await page.locator(".carousel-container").click();
        await page.locator("#productImageOverlayClose").click();
        assert(await page.locator("#productImageOverlay").isHidden());
      }
      await page.clock.install();
      await page.goto(`${base}/shop/carousel-seven/`);
      for (let index = 0; index < 7; index++) {
        await assertActive(page, index, 7);
        await page.clock.fastForward(4000);
      }
      await assertActive(page, 0, 7);
      await page.close();
      console.log("single- and two-image products passed");
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
