// Run against a disposable fixture server; set VISUAL_RESET_PATH, VISUAL_ORDER_PATH
// and optionally VISUAL_SCREENSHOTS. NODE_PATH must include Playwright and Bootstrap.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.VISUAL_BASE || "http://127.0.0.1:18787";
const output = process.env.VISUAL_SCREENSHOTS;
const resetPath = process.env.VISUAL_RESET_PATH;
const orderPath = process.env.VISUAL_ORDER_PATH;
if (!resetPath || !orderPath) throw new Error("Fixture reset and order paths are required");
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const uranium = "rgb(224, 255, 154)";
const pink = "rgb(255, 75, 179)";

async function login(page, staff = false) {
  await page.goto(`${base}/accounts/${staff ? "staff/" : ""}login/`);
  await page.locator('[name="username"]').fill(staff ? "fixture-staff" : "fixture-customer");
  await page.locator('[name="password"]').fill("fixture-password");
  await page.locator('button[type="submit"]').click();
  assert(!page.url().includes("/login/"));
}

async function capture(page, name, width) {
  if (output) await page.screenshot({ path: path.join(output, `${name}-${width}.png`) });
}

async function checkBorder(locator, width, height) {
  const result = await locator.evaluate(element => {
    const style = getComputedStyle(element);
    const box = element.getBoundingClientRect();
    return { color: style.borderTopColor, width: style.borderTopWidth, style: style.borderTopStyle,
      x: box.x, y: box.y, right: box.right, bottom: box.bottom };
  });
  assert(!(result.color === uranium && result.style !== "none" && parseFloat(result.width) > 0),
    `Unexpected uranium modal border: ${JSON.stringify(result)}`);
  assert(result.x >= -1 && result.y >= -1 && result.right <= width + 1 && result.bottom <= height + 1,
    JSON.stringify(result));
}

(async () => {
  const args = ["--disable-gpu", "--disable-software-rasterizer"];
  if (process.env.VISUAL_LOW_RESOURCE) args.push("--single-process", "--no-zygote");
  const browser = await chromium.launch({ args });
  try {
    for (const [width, height] of [[390, 844], [1440, 900]]) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
      await context.route("**/*", route => {
        const url = route.request().url();
        if (url.includes("/static/video/")) return route.abort();
        if (/bootstrap@5\.3\.\d\/dist\/css/.test(url))
          return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
        if (/bootstrap@5\.3\.\d\/dist\/js/.test(url))
          return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
        return url.startsWith(base) ? route.continue() : route.abort();
      });
      const page = await context.newPage();
      await page.addInitScript(() => document.addEventListener("DOMContentLoaded", () => {
        const style = document.createElement("style");
        style.textContent = ".site-preloader { display:none !important }";
        document.head.appendChild(style);
      }));

      for (const [name, url] of [
        ["login", "/accounts/login/"], ["staff-login", "/accounts/staff/login/"],
        ["register", "/accounts/register/"], ["register-done", "/accounts/register/done/"],
        ["verify-invalid", "/accounts/verify/invalid/"],
        ["existing-request", "/accounts/verify-existing/"],
        ["existing-done", "/accounts/verify-existing/done/"],
        ["existing-invalid", "/accounts/verify-existing/confirm/"],
        ["reset-request", "/accounts/password-reset/"], ["reset-done", "/accounts/password-reset/done/"],
        ["reset-confirm", resetPath], ["reset-invalid", "/accounts/reset/invalid/invalid/"],
        ["reset-complete", "/accounts/reset/done/"],
      ]) {
        await page.goto(base + url);
        const shell = page.locator(".login-shell");
        assert(await shell.isVisible(), name);
        for (const element of await shell.locator(":scope > p").all()) {
          assert.equal(await element.evaluate(el => getComputedStyle(el).color), uranium, name);
        }
        for (const link of await shell.locator("p a").all()) {
          assert.equal(await link.evaluate(el => getComputedStyle(el).color), pink, name);
        }
        if (name === "existing-request")
          assert.equal((await shell.locator('button[type="submit"]').innerText()).trim().toLowerCase(), "send");
        if (name === "reset-confirm") {
          const help = shell.locator(".password-help");
          assert(await help.count());
          assert.equal(await help.first().evaluate(el => getComputedStyle(el).color), pink);
        }
        await capture(page, name, width);
      }

      await login(page);
      await page.goto(base + orderPath);
      const order = page.locator(".customer-order-detail");
      for (const element of await order.locator(":scope > p:not(.customer-order-back), :scope > ul li").all()) {
        assert.equal(await element.evaluate(el => getComputedStyle(el).color), uranium);
      }
      const heading = order.locator(".order-detail-heading");
      const headingStyle = await heading.evaluate(el => ({
        font: getComputedStyle(el).fontFamily.toLowerCase(), transform: getComputedStyle(el).textTransform,
      }));
      assert(headingStyle.font.includes("picnic"));
      assert.equal(headingStyle.transform, "lowercase");
      await capture(page, "order-detail", width);
      await context.clearCookies();

      for (const [name, url, trigger] of [
        ["bio", "/about/", '.about-word[data-key="bio"]'],
        ["art", "/work/art/", "#projectTitleChip"],
        ["digital", "/work/digital/", "#projectTitleChip"],
        ["community", "/work/people/", "#projectTitleChip"],
      ]) {
        await page.goto(base + url);
        await page.locator(trigger).waitFor({ state: "attached" });
        await page.waitForTimeout(600);
        await page.locator(trigger).dispatchEvent("click");
        const panel = page.locator(".overlay-panel");
        await panel.waitFor({ state: "visible" });
        await checkBorder(panel, width, height);
        await capture(page, `modal-${name}`, width);
        await page.locator("#overlayClose").click();
        assert.equal(await page.locator("#overlay").getAttribute("aria-hidden"), "true");
      }

      await page.goto(`${base}/contact/`);
      await page.locator("#id_full_name").fill("Fictional visitor");
      await page.locator("#id_email").fill(`visitor${width}@example.test`);
      await page.selectOption("#id_query_related", "art");
      await page.locator("#id_message").fill("Fictional message");
      await Promise.all([page.waitForNavigation(), page.locator(".contact-btn").click()]);
      const contact = page.locator(".contact-modal");
      await contact.waitFor({ state: "visible" });
      await page.waitForTimeout(400);
      await checkBorder(contact, width, height);
      assert.equal(await page.getByRole("dialog", { name: "Message sent" }).count(), 1);
      await capture(page, "modal-contact", width);
      await page.keyboard.press("Escape");
      assert.equal(await page.getByRole("dialog", { name: "Message sent" }).count(), 0);

      await login(page, true);
      await page.goto(`${base}/accounts/dashboard/messages/1/`);
      const trigger = page.locator('[data-delete-description^="Delete message"]');
      await trigger.click();
      const dialog = page.locator("#staff-delete-dialog");
      await dialog.waitFor({ state: "visible" });
      await checkBorder(dialog, width, height);
      assert.equal(await dialog.locator("h2").evaluate(el => getComputedStyle(el).textAlign), "center");
      assert.equal(await dialog.locator(".message-delete-actions").evaluate(el => getComputedStyle(el).justifyContent), "center");
      assert(await dialog.getByRole("button", { name: "Cancel" }).evaluate(el => el === document.activeElement));
      await capture(page, "modal-delete", width);
      await page.keyboard.press("Escape");
      assert(!(await dialog.isVisible()));
      assert(await trigger.evaluate(el => el === document.activeElement));
      console.log(`${width}px: authentication, order details and six modal views passed`);
      await context.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
