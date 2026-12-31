// Run against an isolated server with a fictional staff account and Playwright on NODE_PATH.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium, webkit } = require("playwright");

const base = process.env.FOOTER_TEST_BASE || "http://127.0.0.1:18862";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome = path.dirname(require.resolve("@fortawesome/fontawesome-free/package.json"));

async function prepare(page) {
  await page.route("**/*", route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url))
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url))
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    const font = url.match(/font-awesome\/6\.5\.2\/(css\/all\.min\.css|webfonts\/[^/?]+)/);
    if (font) return route.fulfill({ path: path.join(fontAwesome, font[1]) });
    return url.startsWith(base) ? route.continue() : route.abort();
  });
}

function intersects(a, b) {
  return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
}

async function checkFooter(page, width) {
  await page.evaluate(() => document.fonts.ready);
  const boxes = await page.evaluate(() => {
    const box = element => {
      const { left, right, top, bottom } = element.getBoundingClientRect();
      return { left, right, top, bottom };
    };
    return {
      signoff: box(document.querySelector(".footer-signoff")),
      links: [...document.querySelectorAll(".footer-email-copy, .footer-social-link, .footer-nav .footer-link")].map(box),
      size: getComputedStyle(document.querySelector(".footer-signoff")).fontSize,
    };
  });
  for (const link of boxes.links) {
    assert(!intersects(boxes.signoff, link), `${width}px: footer credit overlaps a link`);
    assert(link.left >= 0 && link.right <= width, `${width}px: footer link is clipped`);
  }
  if (width >= 992 && width < 1200) assert.equal(boxes.size, "14px");
  if (width >= 1200) assert.equal(boxes.size, "16px");
}

async function checkNavigation(page, width) {
  const brand = page.getByRole("link", { name: "Dashboard", exact: true });
  const links = page.locator(".management-nav .navbar-nav > .nav-item");
  const positions = async () => Promise.all((await links.all()).map(item => item.boundingBox()));
  const assertStable = (before, after, state) => {
    before.forEach((box, index) => {
      assert(Math.abs(box.x - after[index].x) < 0.5 && Math.abs(box.y - after[index].y) < 0.5,
        `${width}px: staff navigation moved on Dashboard ${state}`);
    });
  };
  await page.mouse.move(1, 200);
  const before = await positions();
  await brand.hover();
  assert.equal(await brand.evaluate(element => getComputedStyle(element).textTransform), "uppercase");
  assertStable(before, await positions(), "hover");
  await page.mouse.move(1, 200);
  await brand.focus();
  assert.equal(await brand.evaluate(element => getComputedStyle(element).textTransform), "uppercase");
  assertStable(before, await positions(), "focus");
}

(async () => {
  const engine = process.env.FOOTER_TEST_BROWSER === "webkit" ? webkit : chromium;
  const browser = await engine.launch();
  try {
    const page = await browser.newPage({ reducedMotion: "reduce" });
    await prepare(page);
    await page.goto(`${base}/accounts/staff/login/`);
    await page.locator("#id_username").fill(process.env.FOOTER_TEST_USER || "audit-staff");
    await page.locator("#id_password").fill(process.env.FOOTER_TEST_PASSWORD || "fixture-only-password");
    await Promise.all([page.waitForURL("**/accounts/dashboard/"), page.locator('button[type="submit"]').click()]);
    await page.goto(`${base}/shop/manage/products/`);
    for (const width of [320, 390, 768, 992, 1000, 1024, 1032, 1100, 1199, 1200, 1366, 1440]) {
      await page.setViewportSize({ width, height: 1366 });
      await checkFooter(page, width);
      await checkNavigation(page, width);
      console.log(`${engine.name()} ${width}px: footer and staff navigation passed`);
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
