// node site/check.mjs _site (see harness.mjs)
import { check } from "./harness.mjs";

await check(process.argv[2] || "_site", async (page, name, assert) => {
  const lines = page.locator("#lines"), size = () => page.evaluate(() => parseFloat(getComputedStyle(document.querySelector("#src")).fontSize));
  await page.waitForSelector("#src .going");
  const first = +await lines.textContent(), small = await size();
  await page.locator("#play").click();
  await page.waitForFunction((n) => +document.querySelector("#lines").textContent < n, first);
  await page.locator("#play").click();
  await page.locator("#at").focus();
  await page.keyboard.press("End");
  assert.equal(await lines.textContent(), await page.locator("#to").textContent());
  assert.ok(await size() > small * 1.3, "the type grows");
  assert.ok(await page.evaluate(() => { const f = document.querySelector(".frame"); return f.scrollWidth <= f.clientWidth && f.scrollHeight <= f.clientHeight; }), "it fits the frame");
  await page.keyboard.press("Home");
  await page.locator("#at").fill("30");
});
