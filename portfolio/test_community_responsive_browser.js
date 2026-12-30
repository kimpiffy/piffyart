// Run against an isolated server; optionally set COMMUNITY_SCREENSHOTS.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.COMMUNITY_BASE || "http://127.0.0.1:18775";
const output = process.env.COMMUNITY_SCREENSHOTS;
const before = process.env.COMMUNITY_PHASE === "before";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [label, width, height, touch, tablet] of [
      ["phone-portrait", 390, 844, true, false],
      ["narrow-phone-landscape", 667, 375, true, false],
      ["ipad-pro", 1024, 1366, true, true],
      ["ipad-pro-13", 1032, 1376, true, true],
      ["large-tablet", 1200, 1600, true, true],
      ["large-tablet-max", 1366, 1821, true, true],
      ["tablet-landscape", 1024, 768, true, true],
      ["phone-landscape", 956, 430, true, true],
      ["desktop-landscape", 1440, 900, false, false],
      ["desktop-portrait", 1200, 1600, false, false],
      ["large-landscape-touch", 1366, 1024, true, false],
    ]) {
      const page = await browser.newPage({
        viewport: { width, height }, hasTouch: touch, isMobile: touch,
        reducedMotion: "reduce",
      });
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
      await page.addInitScript(() => {
        document.addEventListener("DOMContentLoaded", () => {
          const style = document.createElement("style");
          style.textContent = ".site-preloader { display: none !important; }";
          document.head.appendChild(style);
        });
      });
      await page.goto(`${base}/work/people/`);
      if (label === "phone-portrait" || label === "narrow-phone-landscape") {
        await page.locator(".blob-inner svg").waitFor({ state: "attached" });
        // Freeze animated blob paths after rendering to keep geometry checks stable.
        await page.evaluate(() => { window.requestAnimationFrame = () => 0; });
        if (output) {
          await page.screenshot({ path: path.join(output, `${before ? "before" : "after"}-${label}.png`) });
        }
        if (!before && label === "phone-portrait") {
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
          const title = await page.locator("#projectTitleChip").innerText();
          await page.locator("#nextSet").click();
          assert.notEqual(await page.locator("#projectTitleChip").innerText(), title);
        }
        if (!before && label === "narrow-phone-landscape") {
          assert.equal(await page.locator("main").evaluate(element => getComputedStyle(element).display), "none");
        }
        console.log(`${label}: ${before ? "captured baseline" : "layout and controls passed"}`);
        await page.close();
        continue;
      }
      await page.locator(".people-carousel__slot--center svg").waitFor();
      await page.evaluate(() => { window.requestAnimationFrame = () => 0; });
      await page.evaluate(() => document.fonts.ready);
      const layout = await page.evaluate(() => {
        const rect = selector => document.querySelector(selector).getBoundingClientRect().toJSON();
        return {
          center: rect(".people-carousel__slot--center"),
          left: rect(".people-carousel__slot--left"),
          right: rect(".people-carousel__slot--right"),
          title: rect("#projectTitleChip"),
          arrows: rect("#navArrows"),
          footer: rect(".site-footer"),
          footerHeight: parseFloat(getComputedStyle(document.querySelector("#blobLayer"))
            .getPropertyValue("--footer-bar-h")) || 52,
          rootSize: parseFloat(getComputedStyle(document.documentElement).fontSize),
        };
      });
      if (output && (tablet || label === "desktop-landscape")) {
        await page.screenshot({ path: path.join(output, `${before ? "before" : "after"}-${label}.png`) });
      }
      if (!before) {
        const largePortrait = tablet && height > width && width >= 992;
        const expected = tablet
          ? Math.min(width * 0.696, largePortrait ? 600 : 950.4, height - layout.footerHeight - layout.rootSize)
          : Math.min(width * 0.87, 1188);
        assert(Math.abs(layout.center.width - expected) < 1, `${label}: ${JSON.stringify(layout)}`);
        if (tablet && height > 500) {
          assert(layout.left.x < -0.065 * width, `${label}: left blob not outward`);
          assert(layout.right.right > width * 1.065, `${label}: right blob not outward`);
        } else if (!tablet) {
          assert(layout.left.x > 0 && layout.right.right < width, `${label}: desktop side positions changed`);
        }
        assert(Math.abs(layout.title.x + layout.title.width / 2 - width / 2) < 2, `${label}: title not centered`);
        assert(layout.arrows.bottom <= layout.footer.top, `${label}: arrows obstructed by footer`);
        if (largePortrait) {
          assert(Math.abs(layout.title.bottom - (layout.center.bottom - 8)) < 2, `${label}: title too far from artwork`);
        }
        if (label === "large-tablet" || label === "ipad-pro-13") {
          const title = await page.locator("#projectTitleChip").innerText();
          await page.locator("#nextSet").click();
          assert.notEqual(await page.locator("#projectTitleChip").innerText(), title);
          await page.locator("#projectTitleChip").click();
          assert.equal(await page.locator("#overlay").getAttribute("aria-hidden"), "false");
          await page.locator("#overlayClose").click();
          assert.equal(await page.locator("#overlay").getAttribute("aria-hidden"), "true");
        }
      }
      console.log(`${label}: ${before ? "captured baseline" : "layout and controls passed"}`);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
