// Run against an isolated server with a fictional customer and local browser assets.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");
const base = process.env.TASK13_BASE || "http://127.0.0.1:18773";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const screenshots = process.env.TASK13_SCREENSHOTS;
const username = process.env.TASK13_USER;
const password = process.env.TASK13_PASSWORD;

assert(username && password, "Set TASK13_USER and TASK13_PASSWORD for a fictional customer");

async function setup(context) {
  await context.route("**/*", route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    if (route.request().resourceType() === "image" || url.includes("/static/video/")) return route.abort();
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await context.addInitScript(() => {
    if (location.pathname.startsWith("/work/")) window.requestAnimationFrame = () => 0;
    document.addEventListener("DOMContentLoaded", () => {
      const style = document.createElement("style");
      style.textContent = ".site-preloader, .tessellated-bg, .blob-layer { display: none !important; }";
      document.head.appendChild(style);
    });
  });
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, height] of [[320, 700], [390, 844], [768, 1024], [1024, 1366], [1440, 900]].filter(
      ([width]) => !process.env.TASK13_WIDTH || width === Number(process.env.TASK13_WIDTH)
    )) {
      for (const authenticated of [false, true]) {
        const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
        await setup(context);
        if (authenticated) {
          const page = await context.newPage();
          await page.goto(`${base}/accounts/login/`);
          await page.locator("#id_username").fill(username);
          await page.locator("#id_password").fill(password);
          await Promise.all([
            page.waitForURL(/\/accounts\/(?:dashboard|orders)\//),
            page.locator('button[type="submit"]').click(),
          ]);
          await page.close();
        }
        const urls = process.env.TASK13_URLS ? process.env.TASK13_URLS.split(",") : [
          "/shop/", "/shop/cart/", "/shop/cancel/", "/shop/thank-you/", "/about/", "/contact/", "/work/art/",
          "/work/digital/", "/work/people/", "/work/art/polycephaly/", "/community/wishing-tree/",
        ];
        for (const url of urls) {
          const page = await context.newPage();
          const response = await page.goto(`${base}${url}`);
          assert.equal(response.status(), 200, url);
          await page.evaluate(() => document.fonts.ready);
          const footer = page.locator(".footer-nav");
          const link = footer.locator("a").last();
          assert.equal(await link.textContent(), authenticated ? "ACCOUNT" : "LOGIN");
          assert.equal(await link.getAttribute("href"), authenticated ? "/accounts/dashboard/" : "/accounts/login/");
          assert.equal(await page.locator('a[href="/accounts/staff/login/"]').count(), 0, url);
          for (const item of await footer.locator("a").all()) {
            const bounds = await item.boundingBox();
            assert(bounds && bounds.x >= 0 && bounds.x + bounds.width <= width, `${width} ${url}: footer link not visible or outside viewport`);
            assert(await item.evaluate(el => {
              const r = el.getBoundingClientRect();
              return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
            }), `${width} ${url}: footer link obscured`);
          }
          const top = page.locator(".cart-login");
          if (url.startsWith("/shop/")) {
            assert.equal(await top.count(), 1);
            assert.equal(await top.getAttribute("href"), authenticated ? "/accounts/dashboard/" : "/accounts/login/");
            assert(await top.isVisible());
            const bounds = await top.boundingBox();
            assert(bounds && bounds.x >= width / 2 && bounds.x + bounds.width <= width, `${width} ${url}: top account position`);
            assert(await top.evaluate(el => {
              const r = el.getBoundingClientRect();
              return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
            }), `${width} ${url}: top account control obscured`);
            assert.equal(await page.locator(".cart-icon-fixed").count(), 1);
          } else {
            assert.equal(await top.count(), 0, url);
          }
          if (screenshots && (url === "/shop/" || url === "/about/")) {
            await page.screenshot({ path: path.join(screenshots, `customer-nav-${width}-${authenticated ? "account" : "login"}-${url === "/shop/" ? "shop" : "about"}.png`) });
          }
          await page.close();
        }
        await context.close();
      }
      console.log(`${width}x${height}: anonymous and authenticated navigation passed`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
