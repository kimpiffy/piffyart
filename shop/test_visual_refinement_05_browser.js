// Run against an isolated server with the fictional Task 05 products.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK05_BASE || "http://127.0.0.1:18785";
const output = process.env.TASK05_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

async function setup(page) {
  await page.route("**/*", route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url))
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url))
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await page.addInitScript(() => document.addEventListener("DOMContentLoaded", () => {
    const style = document.createElement("style");
    style.textContent = ".site-preloader { display: none !important; }";
    document.head.appendChild(style);
  }));
}

async function go(page, url) {
  const response = await page.goto(`${base}${url}`);
  assert.equal(response.status(), 200, url);
  await page.evaluate(() => document.fonts.ready);
}

async function capture(page, name, fullPage = false) {
  if (output) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: path.join(output, `${name}.png`), fullPage });
  }
}

async function withinViewport(locator, width) {
  const result = await locator.evaluate(element => {
    const r = element.getBoundingClientRect();
    return { left: r.left, right: r.right, scroll: element.scrollWidth, client: element.clientWidth };
  });
  assert(result.left >= -1 && result.right <= width + 1, JSON.stringify(result));
  assert(result.scroll <= result.client + 1, JSON.stringify(result));
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [label, width, height] of [
      ["mobile-small", 320, 700], ["mobile", 390, 844],
      ["tablet", 768, 1024], ["ipad-pro", 1024, 1366], ["desktop", 1440, 900],
    ]) {
      const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
      await setup(page);
      await go(page, "/about/");
      await page.locator('.about-word[data-key="bio"]').dispatchEvent("click");
      const bioContact = page.locator("#overlayContent .project-cta");
      await bioContact.waitFor();
      const bioContactSize = await bioContact.evaluate(el => getComputedStyle(el).fontSize);
      await go(page, "/shop/");
      assert.equal(await page.locator(".shop-stage > p a").count(), 0);
      assert.equal(await page.locator("footer a[href='/delivery-returns/']").count(), 1);
      const sold = page.locator('[data-product-slug="task05-sold"]');
      assert.equal(await sold.locator(".product-sold-out").innerText(), "SOLD OUT");
      assert.equal(await sold.locator(".price").innerText(), "£15.00");
      const imageRatio = await sold.evaluate(el =>
        el.querySelector(".product-image-link").getBoundingClientRect().width / el.getBoundingClientRect().width);
      assert(Math.abs(imageRatio - (width >= 577 && width < 992 ? 0.85 : 1)) < 0.01,
        `${label}: catalogue image ratio ${imageRatio}`);
      await capture(page, `catalogue-${label}`, true);

      await go(page, "/shop/task05-sold/");
      assert.equal(await page.locator("#productPrice").innerText(), "£15.00");
      assert(await page.locator(".product-sold-out").isVisible());
      assert(await page.locator(".buy-btn").isDisabled());
      await capture(page, `sold-out-${label}`, true);

      await go(page, "/shop/task05-print/");
      await Promise.all([page.waitForURL("**/shop/task05-print/"), page.locator(".buy-btn").click()]);
      const feedback = page.getByRole("status").filter({ hasText: "added to cart" });
      await feedback.waitFor();
      const feedbackStyle = await feedback.evaluate(el => {
        const s = getComputedStyle(el);
        return [s.backgroundColor, s.borderTopColor, s.borderTopLeftRadius];
      });
      assert.deepEqual(feedbackStyle, ["rgba(123, 108, 246, 0.96)", "rgba(255, 75, 179, 0.9)", "999px"]);
      await capture(page, `added-to-cart-${label}`);

      await go(page, "/shop/task05-shirt/");
      await page.locator("#variantSelect").selectOption({ label: "Medium — £22.00" });
      await Promise.all([page.waitForURL("**/shop/task05-shirt/"), page.locator(".buy-btn").click()]);
      await go(page, "/shop/cart/");
      assert.equal(await page.locator(".cart-table tbody tr").count(), 2);
      const rows = page.locator(".cart-table tbody tr");
      const print = rows.filter({ hasText: "Fictional long name" });
      const shirt = rows.filter({ hasText: "Fictional shirt" });
      await print.locator(".cart-qty-input").fill("2");
      await Promise.all([page.waitForURL("**/shop/cart/"), print.locator(".cart-update-btn").click()]);
      assert((await page.locator(".cart-summary").innerText()).includes("£5.50"));
      assert((await page.locator(".cart-summary").innerText()).includes("£51.50"));
      assert.match(await shirt.innerText(), /medium/i);
      assert.match(await print.innerText(), /£12\.00 each/i);
      assert.equal(await print.locator(".cart-remove-btn").evaluate(el => getComputedStyle(el).color), "rgb(255, 75, 179)");
      assert.notEqual(await page.locator(".cart-page-title").evaluate(el => getComputedStyle(el).textShadow), "none");
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      for (const element of await page.locator(".cart-table, .cart-table td, .cart-qty-input, .cart-remove-btn, .cart-update-btn, .cart-checkout-btn").all()) {
        await withinViewport(element, width);
      }
      await capture(page, `basket-populated-${label}`, true);
      if (output) {
        await page.locator(".cart-checkout-btn").evaluate(el => el.scrollIntoView({ block: "center" }));
        await page.screenshot({ path: path.join(output, `basket-summary-${label}.png`) });
      }
      await Promise.all([page.waitForURL("**/shop/cart/"), page.locator(".cart-checkout-btn").click()]);
      const unavailable = page.getByRole("alert").filter({ hasText: "Checkout is temporarily unavailable" });
      await unavailable.waitFor();
      assert.deepEqual(await unavailable.evaluate(el => {
        const s = getComputedStyle(el);
        return [s.backgroundColor, s.borderTopColor, s.borderTopLeftRadius];
      }), feedbackStyle);
      await capture(page, `checkout-unavailable-${label}`, true);
      await Promise.all([page.waitForNavigation({ waitUntil: "load" }), page.locator(".cart-remove-btn").first().click()]);
      await Promise.all([page.waitForNavigation({ waitUntil: "load" }), page.locator(".cart-remove-btn").first().click()]);
      assert(await page.locator(".cart-empty").isVisible());
      assert.notEqual(await page.locator(".cart-page-title").evaluate(el => getComputedStyle(el).textShadow), "none");
      await capture(page, `basket-empty-${label}`);

      await go(page, "/shop/cancel/");
      assert.equal((await page.locator(".cart-page-title").textContent()).trim(), "Payment Cancelled");
      assert.match(await page.locator(".payment-cancelled p").textContent(), /payment has been cancelled/);
      assert.equal((await page.locator(".payment-cancelled a").textContent()).trim(), "Back");
      assert.equal(await page.locator(".payment-cancelled p").evaluate(el => getComputedStyle(el).color), "rgb(255, 75, 179)");
      assert.equal(await page.locator(".payment-cancelled a").evaluate(el => getComputedStyle(el).color), "rgb(224, 255, 154)");
      await page.locator(".cart-page-title").hover();
      assert.equal(await page.locator(".cart-page-title").evaluate(el => getComputedStyle(el).textTransform), "uppercase");
      await page.mouse.move(0, 0);
      await capture(page, `payment-cancelled-${label}`);

      for (const [name, url] of [["pending", "/shop/thank-you/"], ["confirmed", "/__task05_order__/"]]) {
        await go(page, url);
        const modal = page.locator(".checkout-confirmation");
        assert(await modal.evaluate(el => el.open));
        assert.equal(await modal.evaluate(el => getComputedStyle(el).backgroundColor), "rgb(255, 75, 179)");
        assert.equal(await modal.locator("#confirmation-message").evaluate(el => getComputedStyle(el).color), "rgb(3, 22, 36)");
        assert.equal(await modal.locator("#confirmation-message").evaluate(el => getComputedStyle(el).textAlign), "center");
        assert.equal(await modal.locator("#confirmation-message").evaluate(el =>
          parseFloat(getComputedStyle(el).lineHeight) / parseFloat(getComputedStyle(el).fontSize)), 1.25);
        assert.equal(await modal.locator(".confirmation-label").count(), 0);
        const titleBox = await modal.locator("h1").boundingBox();
        const closeBox = await modal.locator(".confirmation-close").boundingBox();
        assert(titleBox.y >= closeBox.y + closeBox.height, "Confirmation title overlaps the close control");
        assert.equal(await modal.locator("h1").evaluate(el => getComputedStyle(el).textTransform), "lowercase");
        assert.equal(await modal.locator("h1").evaluate(el => getComputedStyle(el).webkitTextStrokeWidth), "0px");
        assert.equal(await modal.locator("h1").evaluate(el => getComputedStyle(el).outlineStyle), "none");
        assert.equal(await modal.locator(".confirmation-close").evaluate(el => getComputedStyle(el).color), "rgb(0, 0, 0)");
        const continueLink = modal.locator(".confirmation-continue");
        assert.equal(await continueLink.evaluate(el => getComputedStyle(el).fontSize), bioContactSize);
        if (name === "pending") {
          const titleSize = parseFloat(await modal.locator("h1").evaluate(el => getComputedStyle(el).fontSize));
          assert(Math.abs(titleSize - parseFloat(bioContactSize) * 1.2) < 0.02);
        }
        assert.equal(await continueLink.evaluate(el => getComputedStyle(el).backgroundColor), "rgba(0, 0, 0, 0)");
        assert.equal(await continueLink.evaluate(el => getComputedStyle(el).borderTopStyle), "none");
        assert.equal(await continueLink.evaluate(el => getComputedStyle(el).textTransform), "lowercase");
        await withinViewport(modal, width);
        await capture(page, `checkout-${name}-${label}`);
        await modal.locator(".confirmation-close").hover();
        assert.equal(await modal.locator(".confirmation-close").evaluate(el => getComputedStyle(el).textTransform), "uppercase");
        await page.emulateMedia({ reducedMotion: "no-preference" });
        assert.equal(await modal.locator(".confirmation-close").evaluate(el => getComputedStyle(el).animationName), "navWobbleTouch");
        await page.emulateMedia({ reducedMotion: "reduce" });
        await continueLink.hover();
        assert.equal(await continueLink.evaluate(el => getComputedStyle(el).textTransform), "uppercase");
        await page.mouse.down();
        assert.equal(await continueLink.evaluate(el => getComputedStyle(el).textTransform), "uppercase");
        await Promise.all([page.waitForURL("**/shop/"), page.mouse.up()]);
      }
      await page.close();
      console.log(`${label}: catalogue, cart, checkout and feedback passed`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
