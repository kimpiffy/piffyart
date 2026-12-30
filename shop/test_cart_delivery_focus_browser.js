// Use an isolated server with a fictional, in-stock product.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");

const base = process.env.CART_FOCUS_BASE || "http://127.0.0.1:8767";
const productPath = process.env.CART_FOCUS_PRODUCT_PATH;
const productId = process.env.CART_FOCUS_PRODUCT_ID;
assert(productPath && /^\d+$/.test(productId || ""), "Set CART_FOCUS_PRODUCT_PATH and CART_FOCUS_PRODUCT_ID");
assert(!process.env.CART_FOCUS_WIDTH || ["390", "1440"].includes(process.env.CART_FOCUS_WIDTH),
  "CART_FOCUS_WIDTH must be 390 or 1440");

(async () => {
  const browser = await chromium.launch({ headless: true, args: ["--no-sandbox", "--disable-dev-shm-usage"] });
  try {
    for (const [width, height] of [[390, 844], [1440, 900]].filter(
      ([width]) => !process.env.CART_FOCUS_WIDTH || String(width) === process.env.CART_FOCUS_WIDTH
    )) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
      await context.route("**/*", route => route.request().url().startsWith(`${base}/`) ? route.continue() : route.abort());
      const page = await context.newPage();
      await page.goto(`${base}${productPath}`, { waitUntil: "domcontentloaded" });
      const token = await page.locator('input[name="csrfmiddlewaretoken"]').first().inputValue();
      const response = await context.request.post(`${base}/shop/add-to-cart/${productId}/`, {
        form: { quantity: "1", csrfmiddlewaretoken: token },
        headers: { Referer: page.url() },
      });
      assert(response.ok(), "Could not add the fixture product");
      await page.goto(`${base}/shop/cart/`, { waitUntil: "domcontentloaded" });
      await page.addStyleTag({ content: ".site-preloader { display: none !important; }" });
      const link = page.locator(".cart-delivery-link");
      const restingColor = await link.evaluate(element => getComputedStyle(element).color);
      await link.focus();
      assert(await link.evaluate(element => element === document.activeElement));
      const focused = await link.evaluate(element => {
        const style = getComputedStyle(element);
        return { outline: style.outlineStyle, thickness: style.textDecorationThickness, color: style.color };
      });
      assert.equal(focused.outline, "none", "Focus should not draw a box");
      assert.notEqual(focused.thickness, "auto", "Focus should have a distinct underline");
      assert.notEqual(focused.color, restingColor, "Focus should change the link color");
      await page.emulateMedia({ forcedColors: "active" });
      assert.notEqual(await link.evaluate(element => getComputedStyle(element).outlineStyle), "none",
        "Forced colors must retain a focus indicator");
      await context.close();
      console.log(`PASS cart delivery focus ${width}x${height}`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
