// Run with NODE_PATH pointing to Playwright and Bootstrap, and BIO_FA_DIR to
// the Font Awesome 7.2.0 package used by the about page.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const path = require("node:path");

const base = process.env.TASK09_BASE || "http://127.0.0.1:8765";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome = process.env.BIO_FA_DIR;
if (!fontAwesome) throw new Error("Set BIO_FA_DIR to the Font Awesome 7.2.0 package directory");

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [320, 390, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
      await page.route("**/*", route => {
        const url = route.request().url();
        if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
          return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
        }
        if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
          return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
        }
        const fa = url.match(/fontawesome-free@7\.2\.0\/(css\/all\.min\.css|webfonts\/fa-(?:solid-900|regular-400)\.woff2)/);
        if (fa) return route.fulfill({ path: path.join(fontAwesome, fa[1]) });
        if (url.includes("/static/video/")) return route.abort();
        return url.startsWith(base) ? route.continue() : route.abort();
      });
      await page.goto(`${base}/about/`);
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      const bio = page.locator('.about-word[data-key="bio"]');
      await bio.dispatchEvent("click");
      const symbols = page.locator(".bio-zodiac i");
      await symbols.first().waitFor({ state: "attached" });
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(600);
      assert.equal(await symbols.count(), 3);
      const spacing = await page.locator("#overlayContent").evaluate(element => {
        const title = element.querySelector(".bio-modal-title").getBoundingClientRect();
        const glyphs = element.querySelector(".bio-zodiac").getBoundingClientRect();
        const copy = element.querySelector(".bio-modal-copy").getBoundingClientRect();
        return { titleGap: glyphs.top - title.bottom, copyGap: copy.top - glyphs.bottom };
      });
      assert(spacing.titleGap >= 0 && spacing.titleGap <= 8);
      assert(spacing.copyGap > spacing.titleGap && spacing.copyGap >= 12);
      const layout = await symbols.evaluateAll(elements => elements.map(element => {
        const bounds = element.getBoundingClientRect();
        const pseudo = getComputedStyle(element, "::before");
        return { className: element.className, x: bounds.x, y: bounds.y, right: bounds.right,
          content: pseudo.content, family: pseudo.fontFamily };
      }));
      assert.deepEqual(layout.map(item => item.className), [
        "fa-solid fa-aquarius", "fa-solid fa-taurus", "fa-solid fa-virgo",
      ]);
      assert(layout.every(item => item.y === layout[0].y && item.x >= 0 && item.right <= width));
      assert(layout[0].x < layout[1].x && layout[1].x < layout[2].x);
      assert(layout.every(item => item.content !== "none" && item.content !== '""'
        && item.family.includes("Font Awesome 7 Free")));
      assert.equal(await page.evaluate(() => document.fonts.check('900 16px "Font Awesome 7 Free"')), true);
      assert.equal(await page.getByRole("img", { name: "Aquarius, Taurus, Virgo" }).count(), 1);
      if (process.env.BIO_SCREENSHOTS && (width === 390 || width === 1440)) {
        await page.screenshot({ path: path.join(process.env.BIO_SCREENSHOTS, `bio-modal-${width}.png`) });
      }
      await page.close();
    }
    console.log("Bio zodiac icons passed at 320, 390, 768 and 1440px.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
