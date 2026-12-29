// Run against an isolated server configured to trust HTTP_X_TEST_VERIFIED_IP.
// TASK09B_SESSION_FILE must contain a synthetic staff session cookie value.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK09B_BASE || "http://127.0.0.1:18767";
const staffSession = fs.readFileSync(process.env.TASK09B_SESSION_FILE, "utf8").trim();
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const run = Date.now().toString(36);
const subnet = Date.now() % 240 + 1;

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
  await context.addInitScript(() => {
    document.addEventListener("DOMContentLoaded", () => {
      const style = document.createElement("style");
      style.textContent = ".tessellated-bg, .site-preloader { display: none !important; } " +
        ".contact-modal-overlay, .contact-modal { transition: none !important; } " +
        ".nav-x, .nav-x * { filter: none !important; text-shadow: none !important; } " +
        ".contact-form .contact-btn { animation: none !important; text-shadow: none !important; }";
      document.head.appendChild(style);
    });
  });
}

async function checkFormLayout(page, width) {
  const measurements = await page.evaluate(() => {
    const fields = [...document.querySelectorAll(".field-grid input, .field-grid select, .field-grid textarea, .contact-form .contact-btn")];
    return {
      width: document.documentElement.scrollWidth,
      outside: fields.filter(element => {
        const box = element.getBoundingClientRect();
        return box.left < -1 || box.right > innerWidth + 1;
      }).length,
      trap: (() => {
        const field = document.querySelector('input[name="website"]');
        const wrapper = field.closest(".contact-honeypot");
        return {
          aria: wrapper.getAttribute("aria-hidden"), tabIndex: field.tabIndex,
          autocomplete: field.getAttribute("autocomplete"), clip: getComputedStyle(wrapper).clip,
        };
      })(),
    };
  });
  assert(measurements.width <= width, `${width}: horizontal page overflow`);
  assert.equal(measurements.outside, 0, `${width}: form control outside viewport`);
  assert.equal(measurements.trap.aria, "true");
  assert.equal(measurements.trap.tabIndex, -1);
  assert.equal(measurements.trap.autocomplete, "off");
  assert.notEqual(measurements.trap.clip, "auto");
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [index, width, height] of [[1, 320, 700], [2, 768, 1024], [3, 1440, 900]]) {
      const context = await browser.newContext({
        viewport: { width, height }, reducedMotion: "reduce",
        extraHTTPHeaders: { "X-Test-Verified-IP": `198.18.${subnet}.${index}` },
      });
      await setup(context);
      const page = await context.newPage();
      await page.goto(`${base}/contact/?return_order=123`);
      assert.match(await page.locator("#id_message").inputValue(), /order #123/);
      await checkFormLayout(page, width);
      const csrf = await page.locator('input[name="csrfmiddlewaretoken"]').inputValue();
      const common = {
        csrfmiddlewaretoken: csrf, full_name: "Synthetic visitor",
        query_related: "art", message: "Synthetic accessibility test",
      };
      const spam = await context.request.post(`${base}/contact/`, {
        form: { ...common, email: `spam-${run}-${index}@example.test`, website: "automated", newsletter: "on" },
        maxRedirects: 0,
      });
      assert.equal(spam.status(), 200);
      for (let attempt = 0; attempt < 2; attempt++) {
        const response = await context.request.post(`${base}/contact/`, {
          form: { ...common, email: `accepted-${run}-${index}-${attempt}@example.test` },
          maxRedirects: 0,
        });
        assert.equal(response.status(), 302);
      }
      await page.locator("#id_full_name").fill("Synthetic visitor");
      await page.locator("#id_email").fill(`blocked-${run}-${index}@example.test`);
      await page.selectOption("#id_query_related", "art");
      await page.locator("#id_message").fill("Please preserve this message");
      const [response] = await Promise.all([page.waitForNavigation(), page.locator(".contact-btn").click()]);
      assert.equal(response.status(), 429);
      assert.match(await page.getByRole("alert").innerText(), /try again in/i);
      assert.equal(await page.locator("#id_message").inputValue(), "Please preserve this message");
      assert.equal(await page.locator("#contactModal").count(), 0);
      await checkFormLayout(page, width);
      await context.close();
      console.log(`${width}px: form, hidden trap and rate feedback verified`);
    }

    const nojs = await browser.newContext({
      javaScriptEnabled: false, extraHTTPHeaders: { "X-Test-Verified-IP": `198.18.${subnet}.4` },
    });
    await setup(nojs);
    const page = await nojs.newPage();
    await page.goto(`${base}/contact/`);
    await page.locator("#id_full_name").fill("Synthetic visitor");
    await page.locator("#id_email").fill(`nojs-${run}@example.test`);
    await page.selectOption("#id_query_related", "other");
    await page.locator("#id_other_specify").fill("Order return");
    await page.locator("#id_message").fill("Synthetic no-JavaScript enquiry");
    await page.locator("#id_newsletter").check();
    await Promise.all([page.waitForNavigation(), page.locator(".contact-btn").click()]);
    assert(await page.locator(".contact-success-banner").isVisible());
    await nojs.close();

    const staffContext = await browser.newContext({
      extraHTTPHeaders: { "X-Test-Verified-IP": `198.18.${subnet}.5` },
    });
    await setup(staffContext);
    const staffPage = await staffContext.newPage();
    await staffPage.goto(`${base}/contact/`);
    const csrf = await staffPage.locator('input[name="csrfmiddlewaretoken"]').inputValue();
    const payload = '<img src=x onerror="window.__contactTestExecuted=1">';
    const submission = await staffContext.request.post(`${base}/contact/`, {
      form: {
        csrfmiddlewaretoken: csrf, full_name: payload, email: `xss-${run}@example.test`,
        query_related: "other", other_specify: payload, message: payload,
      },
      maxRedirects: 0,
    });
    assert.equal(submission.status(), 302);
    await staffContext.addCookies([{ name: "sessionid", value: staffSession, url: base }]);
    await staffPage.goto(`${base}/accounts/dashboard/messages/`);
    const row = staffPage.locator("tr").filter({ hasText: `xss-${run}@example.test` });
    assert.equal(await row.count(), 1);
    const detailUrl = await row.locator("form").getAttribute("action");
    await staffPage.goto(`${base}${detailUrl}`);
    const box = staffPage.locator(".management-message-box");
    assert((await box.textContent()).includes(payload));
    assert.equal(await box.locator('img[src="x"]').count(), 0);
    assert.equal(await staffPage.evaluate(() => window.__contactTestExecuted), undefined);
    await staffContext.close();
    console.log("No-JavaScript submission and escaped staff message verified");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
