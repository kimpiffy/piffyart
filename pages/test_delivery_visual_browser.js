// Run against an isolated server with Playwright and Bootstrap on NODE_PATH.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK04_BASE || "http://127.0.0.1:18784";
const output = process.env.TASK04_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [label, width, height] of [
      ["mobile", 390, 844], ["tablet", 768, 1024], ["desktop", 1440, 900],
    ]) {
      const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
      await page.route("**/*", route => {
        const url = route.request().url();
        if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
          return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
        }
        if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
          return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
        }
        return url.startsWith(base) ? route.continue() : route.abort();
      });
      await page.goto(`${base}/delivery-returns/`);
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      await page.evaluate(() => document.fonts.ready);
      const policy = page.locator(".delivery-policy");
      const headings = policy.locator("h2");
      assert.equal(await headings.count(), 4);
      for (const heading of await headings.all()) {
        const style = await heading.evaluate(el => {
          const s = getComputedStyle(el);
          return [s.color, s.fontFamily.toLowerCase(), s.textTransform, el.tabIndex, el.querySelectorAll("a, button").length];
        });
        assert.equal(style[0], "rgb(255, 75, 179)");
        assert(style[1].includes("picnic"));
        assert.deepEqual(style.slice(2), ["lowercase", -1, 0]);
        await heading.hover();
        assert.equal(await heading.evaluate(el => getComputedStyle(el).textTransform), "uppercase");
        assert.equal(await heading.evaluate(el => getComputedStyle(el).animationName), "none");
        await page.mouse.move(0, 0);
      }
      for (const element of await policy.locator("p, address").all()) {
        assert.equal(await element.evaluate(el => getComputedStyle(el).color), "rgb(224, 255, 154)");
      }
      const links = policy.locator("a");
      assert.deepEqual(await links.evaluateAll(elements => elements.map(el => el.getAttribute("href"))),
        ["/contact/", "mailto:piffyinfo@gmail.com", "/contact/"]);
      for (const link of await links.all()) {
        const style = await link.evaluate(el => [getComputedStyle(el).color, getComputedStyle(el).fontFamily.toLowerCase()]);
        assert.equal(style[0], "rgb(255, 75, 179)");
        assert(style[1].includes("velvelyne"));
      }
      assert.equal(await policy.locator("h1").evaluate(el => getComputedStyle(el).color), "rgb(224, 255, 154)");
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.emulateMedia({ reducedMotion: "no-preference" });
      await headings.first().hover();
      assert.equal(await headings.first().evaluate(el => getComputedStyle(el).animationName), "navWobbleTouch");
      await page.mouse.move(0, 0);
      await page.emulateMedia({ reducedMotion: "reduce" });
      if (output) {
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.waitForTimeout(100);
        await page.screenshot({ path: path.join(output, `delivery-returns-${label}.png`), fullPage: true });
        if (label === "desktop") {
          await headings.first().hover();
          await page.screenshot({ path: path.join(output, "delivery-heading-hover-desktop.png") });
          await page.mouse.move(0, 0);
        }
        for (const [index, section] of [[1, "cancellation"], [2, "faulty"], [3, "form"]]) {
          await headings.nth(index).evaluate(el =>
            window.scrollTo(0, window.scrollY + el.getBoundingClientRect().top - 100));
          await page.waitForTimeout(100);
          await page.screenshot({ path: path.join(output, `delivery-${section}-${label}.png`) });
        }
      }
      await page.close();
      console.log(`${label}: policy typography, rollover and links passed`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
