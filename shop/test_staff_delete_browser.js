// Run against a disposable server populated with fictional staff and catalogue data.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK16_BASE || "http://127.0.0.1:18764";
const output = process.env.TASK16_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

async function setup(context) {
  await context.route("**/*", route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    return url.startsWith(base) ? route.continue() : route.abort();
  });
}

async function login(page) {
  await page.goto(`${base}/accounts/staff/login/`);
  await page.locator('[name="username"]').fill("fixture-staff");
  await page.locator('[name="password"]').fill("fixture-password");
  await page.locator('button[type="submit"]').first().click();
  assert(!page.url().includes("/login/"), "fixture staff login failed");
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, height] of [[320, 700], [768, 1024], [1440, 900]]) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
      await setup(context);
      const page = await context.newPage();
      await login(page);
      await page.goto(`${base}/shop/manage/products/`);
      const fixtureCard = page.locator(".product-management-card").filter({
        has: page.getByRole("heading", { name: "Fictional artwork", exact: true }),
      });
      const editUrl = await fixtureCard.getByRole("link", { name: "Edit" }).getAttribute("href");
      assert(editUrl, "fictional product not found");
      const cases = [
        ["product", "/shop/manage/products/", '[data-delete-description*="“Fictional artwork”"]', /fictional artwork/i],
        ["bulk", "/shop/manage/products/", "[data-delete-bulk]", /2 selected products/i],
        ["category", "/shop/manage/categories/", '[data-delete-description*="Fictional category"]', /fictional category/i],
        ["image", editUrl, '[data-delete-description^="Delete image"]', /delete image \d+/i],
        ["variant", editUrl, '[data-delete-description^="Delete variant"]', /Fictional variant/i],
        ["message", "/accounts/dashboard/messages/1/", '[data-delete-description^="Delete message"]', /fictional sender/i],
        ["subscriber", "/accounts/dashboard/newsletter/", '[data-delete-description^="Delete subscriber"]', /fictional@example.test/i],
      ];
      for (const [name, url, selector, expected] of cases) {
        await page.goto(base + url);
        const dialog = page.locator("#staff-delete-dialog");
        const trigger = page.locator(selector).first();
        const cancel = dialog.getByRole("button", { name: "Cancel" });
        const confirm = dialog.getByRole("button", { name: "Delete", exact: true });
        assert(!(await dialog.isVisible()), "closed dialog must be hidden");
        if (name === "bulk") {
          await trigger.click();
          assert(await page.locator("#product-selection-error").isVisible());
          await page.getByLabel("Select Fictional artwork", { exact: true }).check();
          await page.getByLabel("Select Second fictional artwork", { exact: true }).check();
        }
        await trigger.evaluate(element => element.scrollIntoView({ block: "center" }));
        const triggerBox = await trigger.boundingBox();
        assert(triggerBox && triggerBox.x >= -1 && triggerBox.x + triggerBox.width <= width + 1);
        assert(triggerBox.y + triggerBox.height <= height - 52 + 1, `${name}: control behind footer`);
        await trigger.click();
        assert(await dialog.isVisible(), `${name}: dialog did not open`);
        assert.match(await dialog.innerText(), expected);
        assert(await cancel.evaluate(element => document.activeElement === element));
        await page.keyboard.press("Tab");
        assert(await confirm.evaluate(element => document.activeElement === element));
        await page.keyboard.press("Shift+Tab");
        assert(await cancel.evaluate(element => document.activeElement === element));
        const box = await dialog.boundingBox();
        assert(box && box.x >= -1 && box.x + box.width <= width + 1 && box.y >= 0 && box.y + box.height <= height + 1);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        if (output) await page.screenshot({ path: path.join(output, `after-${name}-${width}.png`) });
        await page.keyboard.press("Escape");
        assert(!(await dialog.isVisible()));
        assert(await trigger.evaluate(element => document.activeElement === element), `${name}: focus not restored`);
        await trigger.click();
        await cancel.click();
        assert(!(await dialog.isVisible()));
      }
      if (width === 1440) {
        await page.goto(`${base}/shop/manage/products/`);
        await page.locator('[data-delete-description*="“Fictional artwork”"]').click();
        await Promise.all([
          page.waitForURL("**/shop/manage/products/"),
          page.locator("#staff-delete-confirm").click(),
        ]);
        assert.match(await page.locator('[role="alert"]').first().innerText(), /Product deleted/i);
        assert.equal(await page.locator('[data-delete-description*="“Fictional artwork”"]').count(), 0);

        await page.goto(`${base}/accounts/dashboard/messages/`);
        await page.locator('input[name="selected_messages"]').first().check();
        await page.getByRole("button", { name: "Delete selected" }).click();
        const bulkMessages = page.locator("#bulk-delete-dialog");
        assert(await bulkMessages.isVisible());
        await bulkMessages.getByRole("button", { name: "Cancel" }).click();
        assert.equal(await page.locator('input[name="selected_messages"]').count(), 1);
        await page.getByRole("button", { name: "Delete selected" }).click();
        await Promise.all([
          page.waitForURL("**/accounts/dashboard/messages/"),
          bulkMessages.getByRole("button", { name: "Delete", exact: true }).click(),
        ]);
        assert.match(await page.locator('[role="alert"]').first().innerText(), /1 message deleted/i);
      }
      const cookies = await context.cookies();
      await context.close();
      if (width === 1440) {
        const nojs = await browser.newContext({ javaScriptEnabled: false });
        await setup(nojs);
        await nojs.addCookies(cookies);
        const fallback = await nojs.newPage();
        await fallback.goto(`${base}/accounts/dashboard/newsletter/`);
        await fallback.getByRole("button", { name: "Delete", exact: true }).click();
        assert.match(await fallback.locator("body").innerText(), /Confirm deletion/i);
        await fallback.getByRole("link", { name: "Cancel", exact: true }).click();
        assert.equal(await fallback.getByRole("button", { name: "Delete", exact: true }).count(), 1);
        await fallback.getByRole("button", { name: "Delete", exact: true }).click();
        await fallback.getByRole("button", { name: "Delete", exact: true }).click();
        assert.match(await fallback.locator('[role="alert"]').first().innerText(), /Subscriber deleted/i);
        await nojs.close();
      }
      console.log(`${width}px: all seven dialogs, focus, cancellation and layout passed`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
