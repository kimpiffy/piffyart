// Run against an isolated server with synthetic products at the paths below.
// Set BIO_FA_DIR to Font Awesome 7.2 and NODE_PATH to Playwright and Bootstrap.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK09_BASE || "http://127.0.0.1:8765";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome = path.dirname(require.resolve("@fortawesome/fontawesome-free/package.json"));

async function setup(page) {
  await page.route("**/*", route => {
    const url = route.request().url();
    if (url.startsWith(`${base}/media/products/synthetic-close.png`)) {
      return route.fulfill({ path: path.join(__dirname, "../static/img/cart.png"), contentType: "image/png" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    const fa6 = url.match(/font-awesome\/6\.5\.2\/(css\/all\.min\.css|webfonts\/fa-(?:solid-900|regular-400|brands-400)\.woff2)/);
    if (fa6) return route.fulfill({ path: path.join(fontAwesome, fa6[1]) });
    const fa7 = url.match(/fontawesome-free@7\.2\.0\/(css\/all\.min\.css|webfonts\/fa-(?:solid-900|regular-400)\.woff2)/);
    if (fa7) return route.fulfill({ path: path.join(process.env.BIO_FA_DIR, fa7[1]) });
    if (url.includes("/static/video/")) return route.abort();
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await page.addInitScript(() => {
    // Close-control style checks do not need the portfolio's continuous animation.
    if (location.pathname.startsWith("/work/")) window.requestAnimationFrame = () => 0;
    document.addEventListener("DOMContentLoaded", () => {
      const style = document.createElement("style");
      style.textContent = ".tessellated-bg, .site-preloader, .blob-layer { display: none !important; }";
      document.head.appendChild(style);
    });
  });
}

async function checkClose(page, label, selector) {
  const close = page.locator(selector);
  await close.waitFor({ state: "visible" });
  await page.mouse.move(2, 2);
  await close.evaluate(element => element.blur());
  assert.equal((await close.textContent()).trim(), "x", `${label}: close glyph`);
  assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "lowercase", `${label}: default`);
  await close.hover({ force: true });
  assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "uppercase", `${label}: hover`);
  await page.mouse.move(2, 2);

  const cdp = await page.context().newCDPSession(page);
  await cdp.send("DOM.enable");
  await cdp.send("CSS.enable");
  const document = await cdp.send("DOM.getDocument");
  const { nodeId } = await cdp.send("DOM.querySelector", { nodeId: document.root.nodeId, selector });
  for (const state of ["active", "focus-visible"]) {
    const forcedPseudoClasses = state === "focus-visible" ? ["focus", state] : [state];
    await cdp.send("CSS.forcePseudoState", { nodeId, forcedPseudoClasses });
    const expected = label === "Product image" && state === "focus-visible" ? "lowercase" : "uppercase";
    assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), expected, `${label}: ${state}`);
    if (label === "Product image" && state === "focus-visible") {
      await page.emulateMedia({ forcedColors: "active" });
      assert.notEqual(await close.evaluate(element => getComputedStyle(element).outlineStyle), "none",
        "Product image: forced-colors focus indicator");
      await page.emulateMedia({ forcedColors: "none" });
    }
  }
  await cdp.send("CSS.forcePseudoState", { nodeId, forcedPseudoClasses: [] });
  await cdp.detach();
  console.log(`${label}: lowercase, hover, active and keyboard-focus styles verified`);
}

(async () => {
  const browser = await chromium.launch();
  const failures = [];
  try {
    async function withPage(run) {
      const width = Number(process.env.CLOSE_WIDTH || 1440);
      const page = await browser.newPage({ viewport: { width, height: width < 768 ? 844 : 900 }, reducedMotion: "reduce" });
      await setup(page);
      try {
        await run(page);
      } finally {
        await page.close();
      }
    }

    const cases = [
      ["/about/", "#overlay", "#overlayClose", "About"],
      ["/work/art/", "#overlay", "#overlayClose", "Art"],
      ["/work/digital/", "#overlay", "#overlayClose", "Digital"],
      ["/work/people/", "#overlay", "#overlayClose", "Community"],
      ["/work/art/polycephaly/", "#communityImageOverlay", "#communityImageOverlayClose", "Project image"],
      ["/shop/synthetic-close-test/", "#productImageOverlay", "#productImageOverlayClose", "Product image"],
    ];
    for (const [url, overlay, selector, label] of cases.filter(([, , , label]) => (
      !process.env.CLOSE_CASE || process.env.CLOSE_CASE === label
    ))) {
      await withPage(async page => {
        await page.goto(`${base}${url}`);
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        if (label === "Product image") {
          assert(await page.locator(overlay).isHidden(), "Product image viewer must start hidden");
          await page.locator(".carousel-container").click();
        } else {
          await page.locator(overlay).evaluate(element => element.classList.add("is-open"));
        }
        try {
          await checkClose(page, label, selector);
          if (label === "Product image") {
            await page.locator(selector).click();
            await page.locator(overlay).waitFor({ state: "hidden" });
            assert.equal(await page.locator(overlay).getAttribute("open"), null);
            await page.goto(`${base}/shop/synthetic-close-multi/`);
            await page.locator(".site-preloader").waitFor({ state: "hidden" });
            assert.equal(await page.locator(".carousel-dot").count(), 2);
            await page.locator(".carousel-container").click();
            await page.locator(selector).waitFor({ state: "visible" });
            await page.locator(selector).click();
            await page.locator(overlay).waitFor({ state: "hidden" });
          }
        } catch (error) {
          failures.push(error.message);
        }
      });
    }

    if (!process.env.CLOSE_CASE || process.env.CLOSE_CASE === "Checkout confirmation") {
      await withPage(async page => {
        await page.goto(`${base}/shop/thank-you/`);
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        try {
          await checkClose(page, "Checkout confirmation", ".confirmation-close");
        } catch (error) {
          failures.push(error.message);
        }
      });
    }

    if (!process.env.CLOSE_CASE || process.env.CLOSE_CASE === "Contact success") {
      await withPage(async page => {
        await page.goto(`${base}/contact/`);
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        await page.locator("#id_full_name").fill("Synthetic visitor");
        await page.locator("#id_email").fill(`close-${Date.now()}@example.test`);
        await page.locator("#id_query_related").selectOption("art");
        await page.locator("#id_message").fill("Synthetic close-button test");
        await Promise.all([page.waitForNavigation(), page.locator(".contact-btn").click()]);
        await page.locator("#contactModalClose").waitFor({ state: "visible" });
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        try {
          await checkClose(page, "Contact success", "#contactModalClose");
        } catch (error) {
          failures.push(error.message);
        }
      });
    }
    assert.deepEqual(failures, []);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
