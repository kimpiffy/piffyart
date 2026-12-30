// Run against the isolated task13_settings server with Playwright and Bootstrap on NODE_PATH.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK13_BASE || "http://127.0.0.1:18773";
const output = process.env.TASK13_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, height] of [[320, 700], [390, 844], [768, 1024], [1440, 900], [844, 390]]
      .filter(([width]) => !process.env.TASK13_WIDTH || width === Number(process.env.TASK13_WIDTH))) {
      for (const [name, url, status] of [
        ["404", "/__missing_page__/", 404],
        ["403", "/__test_permission__/", 403],
        ["csrf", "/__csrf_page__/", 403],
        ["500", "/__test_server_error__/", 500],
      ]) {
        const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
        await page.route("**/*", async route => {
          const requestUrl = route.request().url();
          if (requestUrl === `${base}/__csrf_page__/`) {
            const response = await page.request.post(`${base}/contact/`, { form: { message: "fictional" } });
            return route.fulfill({ response });
          }
          if (/bootstrap@5\.3\.\d\/dist\/css/.test(requestUrl)) {
            return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
          }
          if (/bootstrap@5\.3\.\d\/dist\/js/.test(requestUrl)) {
            return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
          }
          return requestUrl.startsWith(base) ? route.continue() : route.abort();
        });
        const response = await page.goto(`${base}${url}`);
        assert.equal(response.status(), status, `${name}: status`);
        if (name !== "500") await page.locator(".site-preloader").waitFor({ state: "hidden" });
        await page.evaluate(() => document.fonts.ready);
        const link = page.locator(".error-home");
        assert.equal(await link.getAttribute("href"), "/");
        assert.equal(await link.innerText(), "home");
        assert.equal(await page.locator("h1").innerText(), String(status));
        assert.equal(await page.locator(".error-page > p").first().evaluate(el => getComputedStyle(el).color),
          "rgb(224, 255, 154)", `${name}: explanatory text color`);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, `${name}: overflow`);
        const bounds = await link.boundingBox();
        assert(bounds && bounds.x >= 0 && bounds.x + bounds.width <= width, `${name}: link fits`);
        if (name !== "500") {
          const footer = await page.locator(".site-footer").boundingBox();
          assert(footer && bounds.y + bounds.height <= footer.y, `${name}: footer clearance`);
        }
        assert.equal(await link.evaluate(el => getComputedStyle(el).textDecorationLine), "none");
        for (let n = 0; n < 30 && !(await link.evaluate(el => el === document.activeElement)); n++) {
          await page.keyboard.press("Tab");
        }
        assert(await link.evaluate(el => el === document.activeElement), `${name}: keyboard reachability`);
        const focused = await link.evaluate(el => {
          const style = getComputedStyle(el);
          return { outline: style.outlineStyle, width: parseFloat(style.outlineWidth), decoration: style.textDecorationLine };
        });
        assert(focused.outline !== "none" && focused.width > 0, `${name}: focus indicator`);
        assert.equal(focused.decoration, "none");
        await page.mouse.move(0, 0);
        await page.evaluate(() => document.activeElement.blur());
        if (output) await page.screenshot({ path: path.join(output, `${name}-${width}x${height}.png`), fullPage: true });
        await page.close();
      }
    }
    const offline = await browser.newPage({ viewport: { width: 390, height: 844 }, javaScriptEnabled: false });
    await offline.route("**/static/**", route => route.abort());
    const fallback = await offline.goto(`${base}/__test_server_error__/`);
    assert.equal(fallback.status(), 500);
    assert(await offline.getByRole("link", { name: "home" }).isVisible());
    assert.equal(await offline.locator(".error-page > p").first().evaluate(el => getComputedStyle(el).color),
      "rgb(224, 255, 154)");
    assert.equal(await offline.locator(".error-home").evaluate(el => getComputedStyle(el).textDecorationLine), "none");
    await offline.close();
    console.log("Error pages passed status, layout and keyboard checks.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
