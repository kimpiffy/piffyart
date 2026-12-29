// Run against the isolated task13_settings server with Playwright and Bootstrap on NODE_PATH.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");
const base = process.env.TASK13_BASE || "http://127.0.0.1:18773";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, height] of [[320, 700], [768, 1024], [1440, 900]]) {
      const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
      await page.route("**/*", route => {
        const url = route.request().url();
        if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
          return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
        }
        if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
          return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
        }
        if (url.includes("/static/video/")) return route.abort();
        return url.startsWith(base) ? route.continue() : route.abort();
      });
      let reference;
      for (const url of ["/shop/", "/about/", "/contact/", "/work/art/", "/work/digital/", "/work/people/"]) {
        const response = await page.goto(`${base}${url}`);
        assert.equal(response.status(), 200, url);
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        await page.evaluate(() => document.fonts.ready);
        const login = page.locator(".cart-login");
        assert.equal(await login.getAttribute("href"), "/accounts/login/");
        const bounds = await login.boundingBox();
        assert(bounds && bounds.x >= 0 && bounds.x + bounds.width <= width, url);
        if (!reference) reference = bounds;
        assert(Math.abs(bounds.x - reference.x) < 1 && Math.abs(bounds.y - reference.y) < 1, `${url}: position`);
        assert(await login.evaluate(el => {
          const r = el.getBoundingClientRect();
          return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
        }), `${url}: login obscured`);
      }
      await page.close();
    }
    console.log("Customer login position and accessibility passed at three viewports.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
