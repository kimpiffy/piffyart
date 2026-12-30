// Use a disposable test server and a synthetic staff session.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK09C_BASE || "http://127.0.0.1:18768";
const session = fs.readFileSync(process.env.TASK09C_SESSION_FILE, "utf8").trim();
const output = process.env.TASK09C_SCREENSHOTS;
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
  await context.addCookies([{ name: "sessionid", value: session, url: base }]);
}

async function bounds(locator, width, height, footer = false) {
  await locator.scrollIntoViewIfNeeded();
  const box = await locator.boundingBox();
  assert(box && box.x >= -1 && box.x + box.width <= width + 1, "control extends outside viewport");
  if (footer) assert(box.y + box.height <= height - 52 + 1, "control covered by fixed footer");
}

(async () => {
  const browser = await chromium.launch();
  try {
    const nojs = await browser.newContext({ javaScriptEnabled: false });
    await setup(nojs);
    const nojsPage = await nojs.newPage();
    await nojsPage.goto(`${base}/accounts/dashboard/messages/`);
    assert.match(await nojsPage.locator("noscript p").innerText(), /JavaScript is required for bulk deletion/i);
    assert(await nojsPage.locator("noscript p").isVisible());
    assert(await nojsPage.getByRole("button", { name: "Delete selected" }).isDisabled());
    assert.equal(await nojsPage.getByRole("button", { name: "Open", exact: true }).count(), 3);
    await nojs.close();

    for (const [width, height] of [[320, 700], [768, 1024], [1440, 900]]) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
      await setup(context);
      const page = await context.newPage();
      await page.goto(`${base}/accounts/dashboard/messages/`);
      const boxes = page.locator('input[name="selected_messages"]');
      const all = page.getByLabel("Select all");
      const clear = page.getByRole("button", { name: "Clear selection" });
      const trigger = page.getByRole("button", { name: "Delete selected" });
      const count = page.locator("#selected-message-count");
      const dialog = page.getByRole("dialog", { name: "Delete messages?" });
      const cancel = dialog.getByRole("button", { name: "Cancel" });
      const confirm = dialog.getByRole("button", { name: "Delete", exact: true });

      assert.equal(await boxes.count(), 3);
      const remainingId = await boxes.nth(1).inputValue();
      assert(await trigger.isDisabled());
      assert.match(await count.innerText(), /0 messages selected/i);
      await boxes.nth(2).evaluate(box => { box.closest("tr").style.display = "none"; });
      await all.check();
      assert(await boxes.nth(0).isChecked());
      assert(await boxes.nth(1).isChecked());
      assert(!(await boxes.nth(2).isChecked()));
      await all.uncheck();
      await boxes.nth(2).evaluate(box => { box.closest("tr").style.display = ""; });
      await all.check();
      assert.match(await count.innerText(), /3 messages selected/i);
      await boxes.nth(1).uncheck();
      assert(await all.evaluate(element => element.indeterminate));
      assert.match(await count.innerText(), /2 messages selected/i);
      await clear.click();
      assert(await trigger.isDisabled());
      assert.match(await count.innerText(), /0 messages selected/i);

      await boxes.nth(0).check();
      await boxes.nth(2).check();
      const submitted = await page.locator("#bulk-message-form").evaluate(form => (
        new FormData(form).getAll("selected_messages")
      ));
      assert.equal(submitted.length, 1);
      assert.equal(submitted[0].split(",").length, 2);
      await trigger.scrollIntoViewIfNeeded();
      await bounds(all, width, height, true);
      await bounds(clear, width, height, true);
      await bounds(trigger, width, height, true);
      for (const control of await page.locator('input[name="selected_messages"], .message-management-table .management-view').all()) {
        await control.evaluate(element => element.scrollIntoView({ block: "center" }));
        await bounds(control, width, height, true);
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: path.join(output, `selection-${width}.png`) });

      await trigger.focus();
      await page.keyboard.press("Enter");
      assert(await dialog.isVisible());
      assert.match(await dialog.innerText(), /delete 2 selected messages/i);
      assert(await cancel.evaluate(element => element === document.activeElement));
      await page.keyboard.press("Tab");
      assert(await confirm.evaluate(element => element === document.activeElement));
      await page.keyboard.press("Shift+Tab");
      assert(await cancel.evaluate(element => element === document.activeElement));
      await all.evaluate(element => element.focus());
      assert(await dialog.evaluate(element => element.contains(document.activeElement)));
      await bounds(dialog, width, height);
      await bounds(cancel, width, height);
      await bounds(confirm, width, height);
      await page.screenshot({ path: path.join(output, `confirmation-${width}.png`) });
      await page.keyboard.press("Escape");
      assert(!(await dialog.isVisible()));
      assert(await trigger.evaluate(element => element === document.activeElement));
      assert.match(await count.innerText(), /2 messages selected/i);
      await trigger.click();
      await cancel.click();
      assert(!(await dialog.isVisible()));
      assert.equal(await boxes.count(), 3);

      if (width === 1440) {
        await trigger.click();
        await Promise.all([page.waitForURL("**/accounts/dashboard/messages/"), confirm.click()]);
        await page.getByRole("alert").waitFor();
        assert.match(await page.getByRole("alert").innerText(), /2 messages deleted/i);
        assert.equal(await page.locator('input[name="selected_messages"]').count(), 1);
        assert.equal(await page.locator('input[name="selected_messages"]').inputValue(), remainingId);
        await page.locator('input[name="selected_messages"]').check();
        await trigger.click();
        assert.match(await dialog.innerText(), /delete 1 selected message\?/i);
        await confirm.click();
        await page.getByText("No messages yet.").waitFor();
        assert(await all.isDisabled());
        assert(await trigger.isDisabled());
      }
      await context.close();
      console.log(`${width}px: selection, cancellation, keyboard and layout verified`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
