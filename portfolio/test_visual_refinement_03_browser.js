// Run against the isolated error-page test server with Playwright and Bootstrap on NODE_PATH.
const assert = require("node:assert/strict");
const { chromium, webkit } = require("playwright");
const path = require("node:path");

const base = process.env.TASK03_BASE || "http://127.0.0.1:18773";
const bootstrap = path.dirname(require.resolve("bootstrap/package.json"));
const fontAwesome = path.dirname(require.resolve("@fortawesome/fontawesome-free/package.json"));
const output = process.env.TASK03_SCREENSHOTS;
const artProjects = ["portals", "semiotics", "clothing", "ars-lapsu", "pine",
  "falmouth-university", "piffy", "illustration", "polycephaly", "hca", "matrascence", "simulacra"];
const communityProjects = ["wishing-tree", "imagining-a-bright-future", "elgar-at-the-asylum"];
const sizes = [
  ["mobile", 390, 844, true],
  ["tablet", 768, 1024, true],
  ["ipad-pro", 1024, 1366, true],
  ["desktop", 1440, 900, false],
];

async function prepare(page) {
  await page.route("**/*", route => {
    const url = route.request().url();
    if (/bootstrap@5\.3\.\d\/dist\/css/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/css/bootstrap.min.css`, contentType: "text/css" });
    }
    if (/bootstrap@5\.3\.\d\/dist\/js/.test(url)) {
      return route.fulfill({ path: `${bootstrap}/dist/js/bootstrap.bundle.min.js`, contentType: "application/javascript" });
    }
    const fa = url.match(/font-awesome\/[\d.]+\/(css\/all\.min\.css|webfonts\/[^/?]+)/);
    if (fa) return route.fulfill({ path: path.join(fontAwesome, fa[1]) });
    if (url.includes("/static/video/")) return route.abort();
    return url.startsWith(base) ? route.continue() : route.abort();
  });
  await page.addInitScript(() => {
    document.addEventListener("DOMContentLoaded", () => {
      const style = document.createElement("style");
      style.textContent = ".site-preloader { display: none !important; }";
      document.head.appendChild(style);
    });
  });
}

async function ready(page, url) {
  const response = await page.goto(`${base}${url}`, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  return response;
}

async function capture(page, name, fullPage = false) {
  if (output) await page.screenshot({ path: path.join(output, `${name}.png`), fullPage });
}

async function buttonStyle(locator) {
  return locator.evaluate(element => {
    const s = getComputedStyle(element);
    return {
      color: s.color, stroke: s.webkitTextStrokeColor, shadow: s.textShadow,
      transform: s.textTransform, family: s.fontFamily, size: s.fontSize,
      spacing: s.letterSpacing,
    };
  });
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [label, width, height, touch] of sizes.filter(([name]) =>
      !process.env.TASK03_SIZE || process.env.TASK03_SIZE === name)) {
      const page = await browser.newPage({ viewport: { width, height }, hasTouch: touch, reducedMotion: "reduce" });
      await prepare(page);
      await ready(page, "/contact/");
      const send = page.locator(".contact-form .contact-btn");
      const normal = await buttonStyle(send);
      await send.hover();
      await page.waitForFunction(() => getComputedStyle(document.querySelector(".contact-form .contact-btn")).color === "rgb(255, 75, 179)");
      const hover = await buttonStyle(send);

      for (const [name, url, status] of [
        ["404", "/__missing_page__/", 404], ["403", "/__test_permission__/", 403],
        ["csrf", "/__csrf_page__/", 403], ["500", "/__test_server_error__/", 500],
      ]) {
        await page.route(`${base}/__csrf_page__/`, async route => {
          const response = await page.request.post(`${base}/contact/`, { form: { message: "fictional" } });
          await route.fulfill({ response });
        });
        await page.mouse.move(0, 0);
        assert.equal((await ready(page, url)).status(), status);
        const home = page.locator(".error-home");
        assert.deepEqual(await buttonStyle(home), normal, `${name} ${label} default button`);
        await capture(page, `error-${name}-${label}`, true);
        await home.hover();
        await page.waitForFunction(() => getComputedStyle(document.querySelector(".error-home")).color === "rgb(255, 75, 179)");
        assert.deepEqual(await buttonStyle(home), hover, `${name} ${label} hovered button`);
        await capture(page, `error-${name}-${label}-hover`, true);
      }

      for (const [kind, projects] of [["art", artProjects], ["community", communityProjects]]) {
        for (const slug of projects) {
          const url = kind === "art" ? `/work/art/${slug}/` : `/community/${slug}/`;
          assert.equal((await ready(page, url)).status(), 200, url);
          const hero = page.locator(".blob-frame--hero");
          await hero.locator("img").first().evaluate(img => img.decode());
          const heroStyle = await hero.evaluate(element => {
            const s = getComputedStyle(element);
            const img = element.querySelector("img");
            const r = element.getBoundingClientRect();
            return { radius: s.borderTopLeftRadius, width: r.width, height: r.height,
              naturalRatio: img.naturalWidth / img.naturalHeight };
          });
          assert.equal(heroStyle.radius, "34px", `${url} hero radius`);
          if (width < 768) {
            assert(Math.abs(heroStyle.width / heroStyle.height - heroStyle.naturalRatio) < 0.02, `${url} hero ratio`);
          }
          if (slug === "simulacra") {
            for (const item of await page.locator(".gallery-item").all()) {
              assert.equal(await item.evaluate(el => getComputedStyle(el).borderTopLeftRadius), "34px");
            }
          }
          if (slug === "portals") {
            for (const item of await page.locator(".blob-frame").all()) {
              const style = await item.evaluate(el => {
                const s = getComputedStyle(el);
                return [s.backgroundColor, s.borderTopColor, s.boxShadow];
              });
              assert.deepEqual(style, ["rgba(0, 0, 0, 0)", "rgba(0, 0, 0, 0)", "none"]);
            }
          }
          await capture(page, `${kind}-${slug}-${label}`, true);
        }
      }

      for (const section of ["art", "digital", "people"]) {
        await ready(page, `/work/${section}/`);
        await page.locator("#blobLayer svg").first().waitFor();
        await capture(page, `carousel-${section}-${label}`);
        if (width < 768) {
          const top = await page.locator("#blobLayer").evaluate(el => el.getBoundingClientRect().top);
          assert(Math.abs(top - 80) < 2, `${section} mobile carousel top: ${top}`);
        }
      }
      await page.locator(".nav-x").click();
      const letters = await page.locator(".nav-x__upper .nav-x__piffy").evaluate(el => {
        const p = el.getBoundingClientRect();
        const y = el.querySelector(".nav-x__Y").getBoundingClientRect();
        return { p: p.toJSON(), y: y.toJSON(), nowrap: getComputedStyle(el).whiteSpace };
      });
      assert.equal(letters.nowrap, "nowrap");
      assert(letters.y.top < letters.p.bottom && letters.y.right <= letters.p.right + 4, `${label} navigation Y`);
      await capture(page, `navigation-expanded-${label}`);
      await page.close();
      console.log(`${label}: button, image, carousel and navigation checks passed`);
    }

    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, reducedMotion: "no-preference" });
    await prepare(page);
    await ready(page, "/work/digital/");
    const pathEl = page.locator(".blob-inner clipPath path");
    const animated = await pathEl.getAttribute("d");
    await page.waitForTimeout(500);
    assert.notEqual(await pathEl.getAttribute("d"), animated, "digital blob animates");
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.waitForTimeout(100);
    const stationary = await pathEl.getAttribute("d");
    await page.waitForTimeout(500);
    assert.equal(await pathEl.getAttribute("d"), stationary, "digital reduced motion stops warp");
    const speeds = await page.evaluate(async () => {
      const { createEdgeWarp } = await import("/static/js/digital/anim/edgeWarp.js");
      const { createBlobModel, computePathFromModel } = await import("/static/js/digital/blob/model.js");
      const layer = document.createElement("div");
      layer.innerHTML = '<button data-id="test"><svg data-uid="test"><path id="test_path"></path><path id="test_outline"></path></svg></button>';
      document.body.appendChild(layer);
      const originalRaf = window.requestAnimationFrame;
      const originalCancel = window.cancelAnimationFrame;
      const originalNow = performance.now;
      let frame;
      window.requestAnimationFrame = callback => { frame = callback; return 1; };
      window.cancelAnimationFrame = () => {};
      performance.now = () => 1000;
      try {
        return [0.45, 1].map(speed => {
          const warp = createEdgeWarp(layer);
          warp.start(speed);
          frame(2000);
          const actual = layer.querySelector("#test_path").getAttribute("d");
          warp.stop();
          return actual === computePathFromModel(createBlobModel("test"), 1 + speed);
        });
      } finally {
        window.requestAnimationFrame = originalRaf;
        window.cancelAnimationFrame = originalCancel;
        performance.now = originalNow;
        layer.remove();
      }
    });
    assert.deepEqual(speeds, [true, true], "phone warp is slower while desktop speed is unchanged");
    await page.close();

    for (const [width, height] of [[320, 700], [430, 932], [667, 375]]) {
      const small = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
      await prepare(small);
      await ready(small, "/work/art/");
      await small.locator("#blobLayer svg").first().waitFor();
      const bounds = await small.evaluate(() => ({
        arrows: document.querySelector("#navArrows").getBoundingClientRect().toJSON(),
        footer: document.querySelector(".site-footer").getBoundingClientRect().toJSON(),
      }));
      const limit = bounds.footer.height ? bounds.footer.top : height;
      assert(bounds.arrows.bottom <= limit, `art controls at ${width}x${height}`);
      await small.close();
    }
  } finally {
    await browser.close();
  }

  const safari = await webkit.launch();
  try {
    const page = await safari.newPage({ viewport: { width: 1024, height: 1366 }, hasTouch: true, reducedMotion: "reduce" });
    await prepare(page);
    await ready(page, "/work/people/");
    const center = page.locator(".people-carousel__slot--center");
    await center.locator("svg").waitFor();
    const size = await center.boundingBox();
    assert(Math.abs(size.width - 600) < 1, `WebKit iPad Pro center width: ${size.width}`);
    const left = await page.locator(".people-carousel__slot--left").boundingBox();
    assert(left.x + left.width < size.x + 10, "WebKit iPad Pro blob separation");
    await capture(page, "carousel-people-ipad-pro-webkit");
    await page.locator(".nav-x").click();
    assert.equal(await page.locator(".nav-x__upper .nav-x__piffy").evaluate(el =>
      getComputedStyle(el).whiteSpace), "nowrap", "WebKit navigation remains unwrapped");
    await capture(page, "navigation-expanded-ipad-pro-webkit");
    await page.close();
    console.log("WebKit iPad Pro carousel passed");
  } finally {
    await safari.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
