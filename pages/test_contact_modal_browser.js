// Run with NODE_PATH pointing to an existing Playwright installation and TASK09_BASE
// pointing to an isolated Django test server.
const { chromium } = require("playwright");
const path = require("path");

const base = process.env.TASK09_BASE || "http://127.0.0.1:8765";
const screenshots = process.env.TASK09_SCREENSHOTS;
const phase = process.env.TASK09_PHASE || "after";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome = path.dirname(require.resolve("@fortawesome/fontawesome-free/package.json"));

function routeRequest(route) {
  const url = route.request().url();
  if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
    return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
  }
  if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
    return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
  }
  const fa = url.match(/font-awesome\/6\.5\.2\/(css\/all\.min\.css|webfonts\/fa-(?:solid-900|regular-400|brands-400)\.woff2)/);
  if (fa) return route.fulfill({ path: path.join(fontAwesome, fa[1]) });
  return url.startsWith(base) ? route.continue() : route.abort();
}

(async () => {
  const browser = await chromium.launch();
  const failures = [];
  const check = (condition, message) => {
    if (!condition) failures.push(message);
  };
  try {
    for (const [label, width, height] of [
      ["mobile", 320, 700], ["mobile-wide", 390, 844],
      ["tablet", 768, 1024], ["tablet-wide", 1024, 768], ["desktop", 1440, 900],
    ].filter(([label]) => !process.env.TASK09_VIEWPORT || process.env.TASK09_VIEWPORT === label)) {
      const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" });
      await context.route("**/*", routeRequest);
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      await page.goto(`${base}/contact/`);
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      await page.locator("#id_full_name").fill("Synthetic visitor");
      await page.locator("#id_email").fill(`${label}@example.test`);
      await page.selectOption("#id_query_related", "art");
      await page.locator("#id_message").fill("Synthetic accessibility test");
      if (label === "mobile-wide") await page.locator("#id_newsletter").check();
      await Promise.all([
        page.waitForURL(`${base}/contact/`, { waitUntil: "load" }),
        page.locator(".contact-btn").click(),
      ]);
      const modal = page.locator("#contactModal");
      await modal.waitFor({ state: "visible" });
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      await page.waitForTimeout(500);
      if (screenshots) await page.screenshot({ path: path.join(screenshots, `${phase}-${label}.png`) });

      check(await page.getByRole("dialog", { name: "Message sent" }).count() === 1,
        `${label}: active dialog absent from accessibility tree or incorrectly named`);
      check(await modal.getAttribute("aria-modal") === "true", `${label}: missing aria-modal`);
      check(await modal.getAttribute("aria-hidden") !== "true", `${label}: active dialog is aria-hidden`);
      check(await modal.getAttribute("aria-describedby") === "contactModalDescription",
        `${label}: missing dialog description`);
      const cdp = await context.newCDPSession(page);
      const axTree = await cdp.send("Accessibility.getFullAXTree");
      check(!axTree.nodes.some(node => !node.ignored && node.role?.value === "textbox"),
        `${label}: background is exposed while modal is open`);
      await cdp.detach();
      check(await page.locator("#contactModalClose").evaluate(el => el === document.activeElement),
        `${label}: focus did not move to close button`);
      check(await page.locator("#contactModalClose").evaluate(el => {
        const style = getComputedStyle(el);
        return style.outlineStyle === "none" && parseFloat(style.webkitTextStrokeWidth) === 0 &&
          style.textDecorationLine === "none" && style.textTransform === "uppercase";
      }), `${label}: close focus must be uppercase without an underline, outline or text stroke`);
      const covered = await page.evaluate(() => {
        const modal = document.getElementById("contactModal");
        document.body.classList.add("nav-expanded");
        const nav = document.querySelector(".nav-x").getBoundingClientRect();
        const points = [[nav.left + nav.width / 2, nav.top + nav.height / 2],
          [5, window.innerHeight - 5]];
        const result = points.every(([x, y]) => modal.contains(document.elementFromPoint(x, y)));
        document.body.classList.remove("nav-expanded");
        return result;
      });
      check(covered, `${label}: navigation or footer is above the modal overlay`);
      const box = await page.locator(".contact-modal").boundingBox();
      check(box && box.x >= 0 && box.y >= 0 && box.x + box.width <= width && box.y + box.height <= height,
        `${label}: modal is clipped by viewport`);
      check(await page.locator(".contact-modal").evaluate((element, viewportWidth) => {
        const title = element.querySelector(".contact-modal-title").getBoundingClientRect();
        return title.top - element.getBoundingClientRect().top >= (viewportWidth <= 576 ? 31 : 50);
      }, width), `${label}: insufficient space above the heading`);
      const copyDisplay = await page.locator(".contact-modal-text, .contact-modal-subtext")
        .evaluateAll(elements => elements.map(element => getComputedStyle(element).display));
      check(copyDisplay.every(display => display === "inline"),
        `${label}: success messages do not use the expected responsive flow`);
      check(await page.locator(".contact-modal-copy").evaluate(element => {
        const paragraphs = [...element.querySelectorAll("p")];
        const first = paragraphs[0].getClientRects();
        const second = paragraphs[1].getClientRects();
        const gap = second[0].top - first[first.length - 1].bottom;
        return gap <= parseFloat(getComputedStyle(paragraphs[0]).lineHeight);
      }), `${label}: success messages have excess vertical spacing`);
      check(await page.locator(".contact-modal-copy").evaluate(element => {
        const style = getComputedStyle(element);
        return parseFloat(style.paddingLeft) >= 8 && parseFloat(style.paddingRight) >= 8;
      }), `${label}: success messages lack horizontal padding`);
      if (width <= 576) {
        check(await page.locator(".contact-modal").evaluate(element => {
          const title = element.querySelector(".contact-modal-title").getBoundingClientRect();
          const copy = element.querySelector(".contact-modal-text").getClientRects()[0];
          return copy.top >= title.bottom;
        }), `${label}: success message overlaps the title line`);
      }

      await page.locator("#contactModalClose").focus();
      await page.keyboard.press("Tab");
      check(await page.locator(".contact-social-btn").first().evaluate(el => el === document.activeElement),
        `${label}: Tab did not reach the first social link`);
      await page.keyboard.press("Shift+Tab");
      await page.keyboard.press("Shift+Tab");
      check(await page.locator(".contact-social-btn").last().evaluate(el => el === document.activeElement),
        `${label}: Shift+Tab did not wrap to last control`);
      await page.keyboard.press("Tab");
      check(await page.locator("#contactModalClose").evaluate(el => el === document.activeElement),
        `${label}: Tab did not wrap to first control`);
      await page.locator("#id_full_name").evaluate(el => el.focus());
      check(await modal.evaluate(el => el.contains(document.activeElement)),
        `${label}: focus escaped the active modal`);
      await page.keyboard.press("Escape");
      check(await page.getByRole("dialog", { name: "Message sent" }).count() === 0,
        `${label}: dismissed dialog remains in accessibility tree`);
      check(await page.locator(".contact-btn").evaluate(el => el === document.activeElement),
        `${label}: Escape did not restore focus to the contact form`);
      await page.waitForTimeout(450);
      check(await modal.count() === 0, `${label}: Escape did not dismiss modal`);
      await page.keyboard.press("Tab");
      check(await page.locator(".contact-social-btn").count() === 0,
        `${label}: dismissed controls remain in the page`);

      await page.goto(`${base}/contact/`);
      await page.locator(".site-preloader").waitFor({ state: "hidden" });
      await page.locator("#id_full_name").fill("Synthetic visitor");
      await page.locator("#id_email").fill("invalid");
      await page.selectOption("#id_query_related", "art");
      await page.locator("#id_message").fill("Invalid test");
      await Promise.all([
        page.waitForNavigation({ waitUntil: "load" }),
        page.locator(".contact-btn").click(),
      ]);
      check(await page.locator("#contactModal").count() === 0, `${label}: invalid submission opened modal`);
      await context.close();
    }

    // Exercise the close button as a keyboard action after a separate submission.
    const page = await browser.newPage();
    await page.route("**/*", routeRequest);
    await page.goto(`${base}/contact/`);
    await page.locator(".site-preloader").waitFor({ state: "hidden" });
    await page.locator("#id_full_name").fill("Synthetic visitor");
    await page.locator("#id_email").fill("close@example.test");
    await page.selectOption("#id_query_related", "art");
    await page.locator("#id_message").fill("Close button test");
    await Promise.all([page.waitForNavigation(), page.locator(".contact-btn").click()]);
    await page.locator("#contactModal.is-active").waitFor();
    await page.locator("#contactModalClose").focus();
    await page.keyboard.press("Enter");
    check(await page.locator(".contact-btn").evaluate(el => el === document.activeElement),
      "close button did not restore focus");
    check(await page.getByRole("dialog", { name: "Message sent" }).count() === 0,
      "close button did not hide dialog from accessibility tree");
    await page.close();

    const nojs = await browser.newContext({ javaScriptEnabled: false });
    await nojs.route("**/*", routeRequest);
    const nojsPage = await nojs.newPage();
    await nojsPage.goto(`${base}/contact/`);
    await nojsPage.locator("#id_full_name").fill("Synthetic visitor");
    await nojsPage.locator("#id_email").fill("nojs@example.test");
    await nojsPage.selectOption("#id_query_related", "art");
    await nojsPage.locator("#id_message").fill("No JavaScript test");
    await Promise.all([nojsPage.waitForNavigation(), nojsPage.locator(".contact-btn").click()]);
    check(await nojsPage.locator(".contact-success-banner").isVisible(),
      "success confirmation is unavailable without JavaScript");
    check(await nojsPage.getByRole("dialog", { name: "Message sent" }).count() === 0,
      "hidden no-JavaScript modal is exposed to accessibility tree");
    check(!await nojsPage.locator("#contactModalClose").isVisible(),
      "hidden no-JavaScript modal controls are visible");
    await nojs.close();
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({ phase, failures }, null, 2));
  if (failures.length) process.exitCode = 1;
})().catch(error => { console.error(error); process.exitCode = 1; });
