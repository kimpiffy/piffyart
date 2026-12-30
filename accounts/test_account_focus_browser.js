// Run with NODE_PATH pointing to Playwright and Bootstrap, TASK_FOCUS_BASE
// pointing to an isolated test server, and TASK_FOCUS_PATHS containing JSON
// paths for valid verification and password-reset links.
const { chromium } = require("playwright");
const path = require("node:path");

const base = process.env.TASK_FOCUS_BASE || "http://127.0.0.1:8767";
const paths = JSON.parse(process.env.TASK_FOCUS_PATHS);
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));

(async () => {
  const failures = [];
  const withPage = async (width, run) => {
    const browser = await chromium.launch({ args: ["--disable-gpu", "--disable-software-rasterizer"] });
    try {
      const context = await browser.newContext({ viewport: { width, height: 700 }, reducedMotion: "reduce" });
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
      const page = await context.newPage();
      // Avoid background rendering and transitions while comparing stable field styles.
      await page.addInitScript(() => {
        document.addEventListener("DOMContentLoaded", () => {
          const style = document.createElement("style");
          style.textContent = ".tessellated-bg { display: none !important; } .contact-form :is(input, select, textarea) { transition: none !important; }";
          document.head.appendChild(style);
        });
      });
      await run(page);
    } finally {
      await browser.close();
    }
  };
  const readStyle = locator => locator.evaluate(element => {
    const style = getComputedStyle(element);
    return {
      background: style.backgroundColor, border: style.borderColor,
      shadow: style.boxShadow, outline: style.outlineStyle,
    };
  });
  for (const width of [320, 768, 1440].filter(value => !process.env.TASK_FOCUS_WIDTH || value === Number(process.env.TASK_FOCUS_WIDTH))) {
    let empty;
    let focused;
    await withPage(width, async page => {
      await page.goto(`${base}/contact/`);
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      const reference = page.locator("#id_full_name");
      empty = await readStyle(reference);
      await reference.focus();
      focused = await readStyle(reference);
      if (focused.outline !== "none") failures.push(`${width}: contact reference unexpectedly has an outline`);
    });
    for (const [label, url] of [
      ["login", "/accounts/login/"], ["staff", "/accounts/staff/login/"], ["register", "/accounts/register/"],
      ["reset-request", "/accounts/password-reset/"], ["legacy", "/accounts/verify-existing/"],
      ["verify", paths.verify], ["reset-confirm", paths.reset],
    ].filter(([label]) => !process.env.TASK_FOCUS_CASE || label === process.env.TASK_FOCUS_CASE)) {
      console.log(`Checking ${width}px ${label}`);
      await withPage(width, async page => {
        await page.goto(`${base}${url}`);
        await page.locator(".site-preloader").waitFor({ state: "hidden" });
        const fields = page.locator(".login-form input:not([type=hidden]), .login-form select, .login-form textarea");
        if (!await fields.count()) {
          failures.push(`${width}/${label}: expected form fields`);
          return;
        }
        if (label === "verify" || label === "reset-confirm") {
          const help = page.locator(".login-shell .password-help");
          if (!await help.count()) {
            failures.push(`${width}/${label}: password guidance missing`);
          } else {
            for (const item of await help.all()) {
              const color = await item.evaluate(element => getComputedStyle(element).color);
              if (color !== "rgb(255, 75, 179)") failures.push(`${width}/${label}: password guidance is ${color}`);
            }
          }
        }
        for (const field of await fields.all()) {
          const initial = await readStyle(field);
          if (JSON.stringify(initial) !== JSON.stringify(empty)) {
            failures.push(`${width}/${label}: empty field differs from contact: ${JSON.stringify(initial)} vs ${JSON.stringify(empty)}`);
          }
          await field.focus();
          if (!await field.evaluate(element => element.matches(":focus-visible"))) {
            failures.push(`${width}/${label}: field did not receive keyboard-visible focus`);
          }
          const actual = await readStyle(field);
          if (JSON.stringify(actual) !== JSON.stringify(focused)) {
            failures.push(`${width}/${label}: focused field differs from contact: ${JSON.stringify(actual)} vs ${JSON.stringify(focused)}`);
          }
          await field.fill("synthetic");
          await field.blur();
          const actualFilled = await readStyle(field);
          if (JSON.stringify(actualFilled) !== JSON.stringify(empty)) {
            failures.push(`${width}/${label}: blurred field styling changed: ${JSON.stringify(actualFilled)} vs ${JSON.stringify(empty)}`);
          }
        }
        const link = page.locator(".account-shell a").first();
        if (await link.count()) {
          await page.keyboard.press("Tab");
          await link.focus();
          const outline = await link.evaluate(element => getComputedStyle(element).outlineStyle);
          if (outline === "none") failures.push(`${width}/${label}: keyboard focus lost on link`);
        }
      });
    }
    await withPage(width, async page => {
      await page.emulateMedia({ forcedColors: "active" });
      await page.goto(`${base}/accounts/login/`);
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      const field = page.locator(".login-form input:not([type=hidden])").first();
      await field.focus();
      const outline = await field.evaluate(element => getComputedStyle(element).outlineStyle);
      if (outline === "none") failures.push(`${width}: forced-colors focus indicator missing`);
    });
    if (paths.legacy && (!process.env.TASK_FOCUS_CASE || process.env.TASK_FOCUS_CASE === "legacy-confirm")) {
      await withPage(width, async page => {
        await page.goto(`${base}${paths.legacy}`);
        const button = page.getByRole("button", { name: "Send confirmation to verify email" });
        if (await button.count() !== 1 || (await button.innerText()).trim().toLowerCase() !== "send") {
          failures.push(`${width}: verification confirmation button is missing or incorrectly labeled`);
        }
      });
    }
  }
  console.log(JSON.stringify({ failures }, null, 2));
  if (failures.length) process.exitCode = 1;
})().catch(error => { console.error(error); process.exitCode = 1; });
