// Run against an isolated server containing the fictional Task 06 fixtures.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK06_BASE || "http://127.0.0.1:18786";
const output = process.env.TASK06_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

async function setup(context) {
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url.endsWith("/media/products/task06-fictional-missing.webp")) {
      return route.fulfill({
        contentType: "image/svg+xml",
        body: '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="500"><rect width="100%" height="100%" fill="#7b6cf6"/><text x="50%" y="50%" text-anchor="middle" fill="#031624" font-size="32">Fictional artwork</text></svg>',
      });
    }
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url))
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url))
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await context.addInitScript(() => document.addEventListener("DOMContentLoaded", () => {
    const style = document.createElement("style");
    style.textContent = ".site-preloader { display: none !important; }";
    document.head.appendChild(style);
  }));
}

async function capture(page, name, fullPage = false) {
  if (output) await page.screenshot({ path: path.join(output, `${name}.png`), fullPage });
}

async function checkHeading(heading) {
  assert(await heading.isVisible());
  const style = await heading.evaluate(el => ({
    font: getComputedStyle(el).fontFamily.toLowerCase(),
    transform: getComputedStyle(el).textTransform,
  }));
  assert(style.font.includes("picnic"));
  assert.equal(style.transform, "lowercase");
  const size = await heading.evaluate(el => {
    const range = document.createRange();
    range.selectNodeContents(el);
    return { heading: el.getBoundingClientRect().width, text: range.getBoundingClientRect().width };
  });
  assert(size.heading <= size.text + 1, "heading wobble area extends beyond its text");
  await heading.hover();
  assert.equal(await heading.evaluate(el => getComputedStyle(el).textTransform), "uppercase");
}

async function checkDialog(dialog, bioFontSize) {
  assert(await dialog.isVisible());
  const heading = dialog.locator("h2");
  assert.equal(await heading.evaluate(el => getComputedStyle(el).textAlign), "center");
  const actions = dialog.locator(".message-delete-actions");
  assert.equal(await actions.evaluate(el => getComputedStyle(el).alignItems), "center");
  const confirm = actions.getByRole("button", { name: "Delete", exact: true });
  const cancel = actions.getByRole("button", { name: "Cancel" });
  assert((await confirm.boundingBox()).y < (await cancel.boundingBox()).y);
  assert.equal(await confirm.evaluate(el => getComputedStyle(el).fontSize), bioFontSize);
  assert.match(await confirm.evaluate(el => getComputedStyle(el).fontFamily.toLowerCase()), /picnic/);
  assert.equal(await confirm.evaluate(el => getComputedStyle(el).backgroundColor), "rgba(0, 0, 0, 0)");
  assert.equal(await confirm.evaluate(el => getComputedStyle(el).textTransform), "lowercase");
  await confirm.hover();
  assert.equal(await confirm.evaluate(el => getComputedStyle(el).textTransform), "uppercase");
  assert.equal(await confirm.evaluate(el => getComputedStyle(el).animationName), "none");
  assert.equal(await dialog.evaluate(el => getComputedStyle(el).borderTopWidth), "0px");
  for (const paragraph of await dialog.locator(":scope > p").all())
    assert.equal(await paragraph.evaluate(el => getComputedStyle(el).textAlign), "center");
  assert(await cancel.evaluate(el => document.activeElement === el));
  await dialog.page().keyboard.press("Tab");
  assert(await confirm.evaluate(el => document.activeElement === el));
  assert.notEqual(await confirm.evaluate(el => getComputedStyle(el).outlineStyle), "none");
  await dialog.page().keyboard.press("Tab");
  assert(await cancel.evaluate(el => document.activeElement === el));
  await dialog.page().keyboard.press("Shift+Tab");
  assert(await confirm.evaluate(el => document.activeElement === el));
  await dialog.page().keyboard.press("Shift+Tab");
  assert(await cancel.evaluate(el => document.activeElement === el));
  await checkHeading(heading);
}

async function checkFallback(page) {
  const box = page.locator(".management-confirmation");
  const alignment = await box.evaluate(el => {
    const bounds = el.getBoundingClientRect();
    return Math.abs((bounds.left + bounds.right) / 2 - innerWidth / 2);
  });
  assert(alignment < 1, "Confirmation box is not centred");
  for (const paragraph of await box.locator(":scope > p").all())
    assert.equal(await paragraph.evaluate(el => getComputedStyle(el).textAlign), "center");
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [label, width, height] of [
      ["mobile-small", 320, 700], ["mobile", 390, 844], ["tablet", 768, 1024],
      ["ipad-pro", 1024, 1366], ["desktop", 1440, 900],
    ]) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
      await setup(context);
      const page = await context.newPage();
      await page.goto(`${base}/accounts/staff/login/`);
      await page.locator("#id_username").fill("fixture-staff");
      await page.locator("#id_password").fill("fixture-password");
      await Promise.all([page.waitForURL("**/accounts/dashboard/"), page.locator('button[type="submit"]').click()]);
      await page.evaluate(() => document.fonts.ready);
      assert(await page.evaluate(() => document.fonts.check('700 16px picnic')));
      await page.goto(`${base}/about/`);
      await page.locator('.about-word[data-key="bio"]').dispatchEvent("click");
      const bioContact = page.locator("#overlayContent .project-cta");
      await bioContact.waitFor();
      const bioFontSize = await bioContact.evaluate(el => getComputedStyle(el).fontSize);
      await page.goto(`${base}/accounts/dashboard/`);

      for (const heading of await page.locator(".staff-dashboard h1, .staff-dashboard-group h2").all()) {
        await checkHeading(heading);
        assert.equal(await heading.evaluate(el => getComputedStyle(el).animationName), "none");
        if (await heading.getAttribute("id") === "staff-shop-heading")
          await capture(page, `dashboard-heading-hover-${label}`);
        await page.mouse.move(0, 0);
      }
      await capture(page, `dashboard-${label}`);

      const pages = [
        ["products", "/shop/manage/products/"],
        ["add-product", "/shop/manage/products/add/"],
        ["edit-product", "/shop/manage/products/13/edit/"],
        ["categories", "/shop/manage/categories/"],
        ["add-category", "/shop/manage/categories/add/"],
        ["edit-category", "/shop/manage/categories/6/edit/"],
        ["add-variant", "/shop/manage/variants/add/13/"],
        ["edit-variant", "/shop/manage/variants/1/edit/"],
        ["orders", "/shop/manage/orders/"],
        ["order-detail", "/shop/manage/orders/1/"],
        ["messages", "/accounts/dashboard/messages/"],
        ["message", "/accounts/dashboard/messages/1/"],
        ["newsletter", "/accounts/dashboard/newsletter/"],
      ];
      for (const [name, url] of pages) {
        const response = await page.goto(base + url);
        assert.equal(response.status(), 200, name);
        await page.evaluate(() => document.fonts.ready);
        const heading = page.locator(name === "order-detail" ?
          ".staff-orders-detail > h1" : ".management-page-content h1, .management-page-content > h2").first();
        assert(await heading.isVisible(), name);
        await checkHeading(heading);
        if (name === "add-product")
          assert.equal(await heading.evaluate(el => getComputedStyle(el).color), "rgb(255, 75, 179)");
        if (name === "order-detail") {
          assert.equal(await heading.evaluate(el => getComputedStyle(el).color), "rgb(123, 108, 246)");
          await page.mouse.move(0, 0);
          await checkHeading(page.locator(".staff-orders-detail h5").first());
        }
        await page.mouse.move(0, 0);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name);
        await capture(page, `${name}-${label}`, true);
      }

      await page.goto(`${base}/shop/manage/products/`);
      const brand = page.locator(".management-nav .navbar-brand");
      const navItems = page.locator(".management-nav .nav-link");
      assert.equal(await brand.evaluate(el => getComputedStyle(el).color), "rgb(123, 108, 246)");
      for (const link of [brand, ...await navItems.all()]) {
        const box = await link.boundingBox();
        assert(box.x >= 0 && box.x + box.width <= width + 1, "navigation is clipped");
        const isBrand = await link.evaluate(el => el.classList.contains("navbar-brand"));
        assert.equal(await link.evaluate(el => getComputedStyle(el).textTransform), isBrand ? "lowercase" : "uppercase");
        if (!isBrand) {
          assert.match(await link.evaluate(el => getComputedStyle(el).fontFamily.toLowerCase()), /velvelyne/);
          assert.equal(await link.evaluate(el => getComputedStyle(el).color), "rgb(224, 255, 154)");
        }
        await link.hover();
        assert.equal(await link.evaluate(el => getComputedStyle(el).textTransform), "uppercase");
        assert.equal(await link.evaluate(el => getComputedStyle(el).color), isBrand ? "rgb(123, 108, 246)" : "rgb(224, 255, 154)");
        assert.equal(await link.evaluate(el => getComputedStyle(el).animationName), "none");
        await page.mouse.move(0, 0);
      }
      await page.keyboard.press("Tab");
      await brand.focus();
      assert.notEqual(await brand.evaluate(el => getComputedStyle(el).outlineStyle), "none");
      assert.equal(await brand.evaluate(el => getComputedStyle(el).color), "rgb(123, 108, 246)");
      await page.emulateMedia({ reducedMotion: "no-preference" });
      await brand.hover();
      assert.equal(await brand.evaluate(el => getComputedStyle(el).animationName), "navWobbleTouch");
      await page.mouse.down();
      assert.equal(await brand.evaluate(el => getComputedStyle(el).color), "rgb(123, 108, 246)");
      await page.mouse.move(0, 0);
      await page.mouse.up();
      await brand.hover();
      await capture(page, `navigation-hover-${label}`);
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.locator("#shopDropdown").click();
      assert.equal(await page.locator("#shopDropdown").getAttribute("aria-expanded"), "true");
      assert(await page.getByRole("link", { name: "Categories", exact: true }).isVisible());
      await capture(page, `navigation-expanded-${label}`);
      await page.keyboard.press("Escape");
      assert.equal(await page.locator("#shopDropdown").getAttribute("aria-expanded"), "false");

      await page.goto(`${base}/accounts/dashboard/messages/`);
      await page.locator('input[name="selected_messages"]').first().check();
      await page.locator("#delete-selected-messages").click();
      const bulk = page.locator("#bulk-delete-dialog");
      await checkDialog(bulk, bioFontSize);
      await page.mouse.move(0, 0);
      await capture(page, `delete-messages-${label}`);
      await page.keyboard.press("Escape");
      assert(!(await bulk.isVisible()));

      await page.goto(`${base}/accounts/dashboard/messages/1/`);
      const trigger = page.locator('[data-delete-description^="Delete message"]');
      await trigger.click();
      const dialog = page.locator("#staff-delete-dialog");
      await checkDialog(dialog, bioFontSize);
      await page.mouse.move(0, 0);
      await capture(page, `delete-message-${label}`);
      await dialog.getByRole("button", { name: "Delete", exact: true }).hover();
      await capture(page, `delete-message-hover-${label}`);
      await page.keyboard.press("Escape");
      assert(await trigger.evaluate(el => document.activeElement === el));

      await page.goto(`${base}/accounts/dashboard/messages/1/delete/`);
      await checkFallback(page);
      assert.equal(await page.locator(".management-confirmation-title").evaluate(el => getComputedStyle(el).textAlign), "center");
      await checkHeading(page.locator(".management-confirmation h2"));
      assert.equal(await page.locator(".message-delete-actions").first().evaluate(el => getComputedStyle(el).alignItems), "center");
      await page.mouse.move(0, 0);
      await capture(page, `delete-fallback-${label}`, true);

      await page.goto(`${base}/accounts/dashboard/newsletter/1/delete/`);
      await checkFallback(page);
      assert.equal(await page.locator(".management-confirmation-title").evaluate(el => getComputedStyle(el).textAlign), "center");
      await checkHeading(page.locator(".management-confirmation h2"));
      await page.mouse.move(0, 0);
      await capture(page, `delete-subscriber-fallback-${label}`, true);

      const nojs = await browser.newContext({ viewport: { width, height }, javaScriptEnabled: false });
      await setup(nojs);
      await nojs.addCookies(await context.cookies());
      const fallback = await nojs.newPage();
      await fallback.goto(`${base}/shop/manage/products/`);
      await fallback.locator('[data-delete-description*="“Fictional artwork”"]').click();
      await checkFallback(fallback);
      await checkHeading(fallback.locator(".management-confirmation h2"));
      assert.equal(await fallback.locator(".management-confirmation-title").evaluate(el => getComputedStyle(el).textAlign), "center");
      await fallback.mouse.move(0, 0);
      await capture(fallback, `delete-product-fallback-${label}`, true);
      await nojs.close();
      await context.close();
      console.log(`${label}: staff headings, navigation, dialogs and responsive layout passed`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
