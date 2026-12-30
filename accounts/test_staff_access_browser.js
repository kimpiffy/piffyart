// Run against an isolated DEBUG=False server with fictional fixture users.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK14_BASE || "http://127.0.0.1:18773";
const output = process.env.TASK14_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, height] of [[390, 844], [768, 1024], [1440, 900]]) {
      for (const role of ["anonymous", "customer", "staff"]) {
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
        if (role !== "anonymous") {
          await page.goto(`${base}/accounts/${role === "staff" ? "staff/" : ""}login/`);
          await page.locator("#id_username").fill(`fixture-${role}`);
          await page.locator("#id_password").fill("fixture-password");
          await Promise.all([
            page.waitForURL("**/accounts/dashboard/"),
            page.locator('button[type="submit"]').click(),
          ]);
        }
        const response = await page.goto(`${base}/shop/manage/products/`);
        assert.equal(response.status(), role === "customer" ? 403 : 200);
        if (role === "anonymous") assert(page.url().includes("/accounts/staff/login/?next="));
        if (role === "customer") assert.equal(await page.locator("h1").innerText(), "403");
        if (role === "staff") assert(await page.getByText("Fictional product").isVisible());
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        await page.evaluate(() => document.fonts.ready);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        assert.equal(await page.locator('.footer-nav a[href="/accounts/staff/login/"]').count(), 0);
        if (output) await page.screenshot({ path: path.join(output, `${role}-${width}x${height}.png`), fullPage: true });
        await page.close();
      }
    }
    console.log("Staff access and footer checks passed at mobile, tablet and desktop widths.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
