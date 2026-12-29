// Run with an isolated server containing the fictional-pricing and fictional-card fixtures.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK11_BASE || "http://127.0.0.1:18772";
const output = process.env.TASK11_SCREENSHOTS;
const before = process.env.TASK11_PHASE === "before";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

async function setup(page, noJavaScript = false) {
  await page.route("**/*", async route => {
    const url = route.request().url();
    if (noJavaScript && route.request().isNavigationRequest() && url.startsWith(base)) {
      const response = await route.fetch();
      const html = await response.text();
      return route.fulfill({ response, body: html.replace("</head>", "<style>.site-preloader{display:none!important}</style></head>") });
    }
    if (url.endsWith("/media/products/task11.svg")) {
      return route.fulfill({
        contentType: "image/svg+xml",
        body: '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="500"><rect width="100%" height="100%" fill="#7b6cf6"/><text x="50%" y="50%" text-anchor="middle" fill="#031624" font-size="48">Fictional image</text></svg>',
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
  await page.addInitScript(() => document.addEventListener("DOMContentLoaded", () => {
    const style = document.createElement("style");
    style.textContent = ".site-preloader {display:none!important}";
    document.head.appendChild(style);
  }));
}

async function snapshot(page, name) {
  if (output) await page.screenshot({ path: path.join(output, name), fullPage: true });
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [label, width, height] of process.env.TASK11_ONLY_NOJS ? [] : [
      ["mobile", 390, 844], ["tablet", 768, 1024], ["desktop", 1440, 900],
    ]) {
      const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
      await setup(page);
      await page.goto(`${base}/shop/fictional-pricing/`);
      const select = page.locator("#variantSelect");
      const price = page.locator(".product-price");
      await snapshot(page, `${before ? "before" : "after"}-${label}-initial.png`);
      const options = select.locator("option");
      if (!before) {
        assert(await options.nth(0).isDisabled());
        assert.equal(await select.inputValue(), await options.nth(1).getAttribute("value"));
        assert.equal((await price.textContent()).trim(), "£12.50");
      }
      await select.selectOption({ label: "D premium — £23.75" });
      await snapshot(page, `${before ? "before" : "after"}-${label}-premium.png`);
      if (!before) {
        assert.equal((await price.textContent()).trim(), "£23.75");
        await select.selectOption({ label: "C same price — £12.50" });
        assert.equal((await price.textContent()).trim(), "£12.50");
        await select.selectOption({ label: "B standard — £12.50" });
        assert.equal((await price.textContent()).trim(), "£12.50");
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        await select.selectOption({ label: "D premium — £23.75" });
        await page.locator(".carousel-container").click();
        assert(await page.locator("#productImageOverlay").isVisible());
        await page.locator("#productImageOverlayClose").click();
        assert(await page.locator("#productImageOverlay").isHidden());
        assert.equal((await price.textContent()).trim(), "£23.75");
        await page.locator(".buy-btn").click();
        await page.goto(`${base}/shop/cart/`);
        assert.match(await page.locator(".cart-product-meta").textContent(), /D premium/);
        assert.match(await page.locator(".cart-product-meta").textContent(), /£23\.75 each/);
        assert.equal((await page.locator(".cart-line-total").textContent()).trim(), "£23.75");
        await page.goto(`${base}/shop/fictional-card/`);
        assert.equal((await page.locator(".product-price").textContent()).trim(), "£3.25");
        assert.equal(await page.locator("#variantSelect").count(), 0);
      }
      await page.close();
      console.log(`${label}: ${before ? "baseline screenshots" : "pricing and cart passed"}`);
    }
    if (!before) {
      const context = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
      const page = await context.newPage();
      page.setDefaultTimeout(10000);
      page.setDefaultNavigationTimeout(10000);
      await setup(page, true);
      await page.goto(`${base}/shop/fictional-pricing/`, { waitUntil: "domcontentloaded" });
      assert.match(await page.locator("noscript").textContent(), /shown in your cart/);
      await page.locator("#variantSelect").selectOption({ label: "D premium — £23.75" });
      await page.locator(".buy-btn").click();
      await page.goto(`${base}/shop/cart/`);
      assert.match(await page.locator(".cart-product-meta").textContent(), /D premium/);
      assert.match(await page.locator(".cart-product-meta").textContent(), /£23\.75 each/);
      await context.close();
      console.log("JavaScript-disabled variant submission passed");
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
