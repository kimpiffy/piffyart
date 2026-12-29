// Run against an isolated server populated with the fictional admin fixture.
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.TASK12_BASE || "http://127.0.0.1:18773";
const output = process.env.TASK12_SCREENSHOTS;
const before = process.env.TASK12_PHASE === "before";

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  try {
    await page.route("**/*", route => (
      route.request().url().startsWith(base) ? route.continue() : route.abort()
    ));
    await page.goto(`${base}/admin/login/`);
    await page.locator("#id_username").fill("fixture-admin");
    await page.locator("#id_password").fill("fixture-password");
    await Promise.all([page.waitForURL("**/admin/"), page.locator('input[type="submit"]').click()]);

    for (const [model, label] of [["product", "product"], ["productvariant", "variant"]]) {
      const response = await page.goto(`${base}/admin/shop/${model}/add/`);
      assert.equal(response.status(), before ? 500 : 200);
      if (before) {
        assert.match(await page.locator("body").innerText(), /stock_at_load/);
      } else {
        assert.equal(await page.locator('[name="stock_at_load"]').count(), 0);
        assert(await page.locator("#id_stock").isVisible());
      }
      if (output) {
        await page.screenshot({
          path: path.join(output, `${before ? "before" : "after"}-${label}-add.png`),
          fullPage: !before,
        });
      }
    }

    if (!before) {
      await page.goto(`${base}/admin/shop/product/add/`);
      await page.locator("#id_title").fill("Fictional browser product");
      await page.locator("#id_slug").fill("fictional-browser-product");
      await page.locator("#id_category").selectOption({ label: "Fictional category" });
      await page.locator("#id_price").fill("12.50");
      await page.locator("#id_stock").fill("4");
      await page.locator('input[name="_save"]').click();
      await page.waitForURL("**/admin/shop/product/");
      assert.match(await page.locator("body").innerText(), /Fictional browser product/);

      await page.goto(`${base}/admin/shop/productvariant/add/`);
      await page.locator("#id_product").selectOption({ label: "Fictional browser product" });
      await page.locator("#id_name").fill("Fictional browser option");
      await page.locator("#id_stock").fill("2");
      await page.locator("#id_price_adjust").fill("3.25");
      await page.locator('input[name="_save"]').click();
      await page.waitForURL("**/admin/shop/productvariant/");
      assert.match(await page.locator("body").innerText(), /Fictional browser option/);
    }
    console.log(before ? "Captured both original admin errors" : "Admin creation forms and fictional products passed");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
