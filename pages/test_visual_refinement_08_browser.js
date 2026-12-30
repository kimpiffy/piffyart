// Run against an isolated server with Playwright, Bootstrap and Font Awesome on NODE_PATH.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium, webkit } = require("playwright");

const base = process.env.TASK08_BASE || "http://127.0.0.1:18777";
const output = process.env.TASK08_SCREENSHOTS;
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome6 = path.dirname(require.resolve("@fortawesome/fontawesome-free/package.json"));
const fontAwesome7 = process.env.BIO_FA_DIR;
if (!fontAwesome7) throw new Error("Set BIO_FA_DIR to Font Awesome 7.2");

async function prepare(page) {
  await page.route("**/*", async route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    const fa6 = url.match(/font-awesome\/6\.5\.2\/(css\/all\.min\.css|webfonts\/[^/?]+)/);
    if (fa6) return route.fulfill({ path: path.join(fontAwesome6, fa6[1]) });
    const fa7 = url.match(/fontawesome-free@7\.2\.0\/(css\/all\.min\.css|webfonts\/[^/?]+)/);
    if (fa7) return route.fulfill({ path: path.join(fontAwesome7, fa7[1]) });
    if (url.includes("/static/video/")) return route.abort();
    if (!url.startsWith(base)) return route.abort();
    if (route.request().isNavigationRequest() && page.url() !== "about:blank") {
      await new Promise(resolve => setTimeout(resolve, 600));
    }
    return route.continue();
  });
}

async function checkTransition(page, source, label, observedFrames, aboutWord = false) {
  await page.goto(`${base}${source}`, { waitUntil: "load" });
  await page.locator("#site-preloader").waitFor({ state: "hidden" });
  assert.equal(await page.locator("#site-preloader .site-preloader__dot").first()
    .evaluate(element => getComputedStyle(element).animationName), "none",
  `${source}: reduced motion should stop preloader animation`);
  if (source !== "/about/") {
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  }
  const token = `${label}-${source}-${aboutWord}`;
  await page.evaluate(token => {
    const frames = [];
    function sample() {
      const footer = document.querySelector(".site-footer");
      const preloader = document.getElementById("site-preloader");
      const rect = footer.getBoundingClientRect();
      const style = preloader && getComputedStyle(preloader);
      return {
        time: performance.now(), top: rect.top, bottom: rect.bottom, height: innerHeight,
        scrollHeight: document.documentElement.scrollHeight, scrollY,
        preloader: style && {
          visibility: style.visibility, opacity: style.opacity, background: style.backgroundColor,
          transition: style.transitionDuration, pointerEvents: style.pointerEvents,
        },
      };
    }
    function frame() {
      const current = sample();
      frames.push(current);
      if (frames.length > 240) frames.shift();
      window.task08RecordFrame({ token, ...current });
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
    window.addEventListener("beforeunload", () => {
      sessionStorage.setItem("task08-transition", JSON.stringify({ frames, departure: sample() }));
    }, { once: true });
  }, token);
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await Promise.all([
    page.waitForURL(`${base}${aboutWord ? "/work/art/" : "/contact/"}`),
    aboutWord
      ? page.locator('.about-word[data-key="art"]').click({ force: true })
      : page.locator(".footer-nav").getByRole("link", { name: "CONTACT" }).click(),
  ]);
  const recorded = await page.evaluate(() => JSON.parse(sessionStorage.getItem("task08-transition")));
  assert(recorded && recorded.frames.length, `${source}: no outgoing animation frames`);
  const streamed = observedFrames.filter(frame => frame.token === token);
  assert(streamed.length && streamed.every(frame => Math.abs(frame.bottom - frame.height) < 1),
    `${source}: footer left the viewport bottom during navigation`);
  assert.equal(recorded.departure.preloader?.visibility, "visible", `${source}: no outgoing transition cover`);
  assert.equal(recorded.departure.preloader?.opacity, "1", `${source}: outgoing transition cover is transparent`);
  assert.equal(recorded.departure.preloader?.background, "rgb(3, 22, 36)", `${source}: cover is not opaque`);
  assert.equal(recorded.departure.preloader?.transition, "0s", `${source}: departure cover is delayed`);
  assert.equal(recorded.departure.preloader?.pointerEvents, "none", `${source}: cover blocks controls`);
  if (output) {
    const name = aboutWord ? "about-word" : source === "/about/" ? "short" : "long";
    fs.writeFileSync(path.join(output, `footer-${name}-${label}-frames.json`),
      JSON.stringify({ ...recorded, frames: streamed }, null, 2));
  }
  await page.goBack({ waitUntil: "load" });
  await page.locator("#site-preloader").waitFor({ state: "hidden" });
  assert(await page.locator(".footer-nav").getByRole("link", { name: "CONTACT" }).isVisible(),
    `${source}: footer did not recover after back navigation`);
}

async function checkZodiac(page, label) {
  await page.goto(`${base}/about/`);
  await page.locator("#site-preloader").waitFor({ state: "hidden" });
  await page.locator('.about-word[data-key="bio"]').click({ force: true });
  const trigger = page.getByRole("button", { name: "Explore Aquarius, Taurus and Virgo" });
  await trigger.click();
  const dialog = page.getByRole("dialog", { name: "Aquarius, Taurus and Virgo" });
  const close = dialog.getByRole("button", { name: "Close zodiac details" });
  await close.waitFor({ state: "visible" });
  const glyph = close.locator(".picnic-interactive");
  assert.equal(await glyph.count(), 1, "zodiac close should use the shared interactive glyph");
  await page.mouse.move(1, 1);
  for (const sign of ["Aquarius", "Taurus", "Virgo"]) {
    await dialog.getByRole("heading", { name: sign, exact: true }).scrollIntoViewIfNeeded();
    const normal = await close.evaluate(element => {
      const style = getComputedStyle(element);
      return {
        stroke: style.webkitTextStrokeWidth, transform: style.textTransform,
        shadow: style.textShadow, outline: style.outlineStyle,
      };
    });
    assert.deepEqual(normal, { stroke: "0px", transform: "lowercase", shadow: "none", outline: "none" });
    if (output) await page.screenshot({ path: path.join(output, `zodiac-${sign.toLowerCase()}-${label}-default.png`) });
    await close.hover();
    assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "uppercase");
    assert.equal(await close.evaluate(element => getComputedStyle(element).webkitTextStrokeWidth), "0px");
    assert.equal(await glyph.evaluate(element => getComputedStyle(element).animationName), "none",
      "reduced motion should stop close-control animation");
    if (output) await page.screenshot({ path: path.join(output, `zodiac-${sign.toLowerCase()}-${label}-hover.png`) });
    await page.mouse.move(1, 1);
  }
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await close.hover();
  assert.equal(await glyph.evaluate(element => getComputedStyle(element).animationName), "navWobbleTouch",
    "shared close-control wobble is missing");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await close.click();
  assert(await trigger.evaluate(element => element === document.activeElement), "focus did not return to zodiac trigger");
  await page.keyboard.press("Enter");
  await close.waitFor({ state: "visible" });
  assert(await close.evaluate(element => element === document.activeElement && element.matches(":focus-visible")));
  assert.equal(await close.evaluate(element => getComputedStyle(element).outlineStyle), "none",
    "keyboard focus should not have a box");
  assert.equal(await glyph.evaluate(element => getComputedStyle(element).textDecorationLine), "none",
    "keyboard focus should not have an underline");
  assert.equal(await close.evaluate(element => getComputedStyle(element).textTransform), "uppercase",
    "keyboard focus should change the close glyph to uppercase");
  assert.equal(await glyph.evaluate(element => getComputedStyle(element).animationName), "none",
    "reduced motion should stop keyboard focus animation");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  assert.equal(await glyph.evaluate(element => getComputedStyle(element).animationName), "navWobbleTouch",
    "keyboard focus wobble is missing");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.keyboard.press("Escape");
  assert(await dialog.isHidden(), "Escape did not close zodiac dialog");
  assert(await trigger.evaluate(element => element === document.activeElement), "Escape did not restore focus");
}

(async () => {
  if (output) fs.mkdirSync(output, { recursive: true });
  const browser = await (process.env.TASK08_BROWSER === "webkit" ? webkit : chromium).launch();
  try {
    for (const [label, width, height] of [["mobile", 390, 844], ["tablet", 768, 1024],
      ["ipad-pro", 1024, 1366], ["desktop", 1440, 900]]) {
      const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
      const observedFrames = [];
      await page.exposeFunction("task08RecordFrame", frame => observedFrames.push(frame));
      await prepare(page);
      for (const source of ["/about/", "/work/art/portals/"]) {
        await checkTransition(page, source, label, observedFrames);
      }
      await checkTransition(page, "/about/", label, observedFrames, true);
      if (label === "desktop") {
        await page.evaluate(() => window.dispatchEvent(new Event("beforeunload")));
        assert(await page.locator("#site-preloader").isVisible(), "departure cover did not appear");
        await page.locator("#site-preloader").waitFor({ state: "hidden", timeout: 7000 });
      }
      await checkZodiac(page, label);
      await page.close();
      console.log(`${label}: navigation frames and zodiac controls passed`);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
