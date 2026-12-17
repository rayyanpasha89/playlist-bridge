/** Offline end-to-end test for the standalone public edition. No external requests. */
"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const fs = require("node:fs");
const { chromium } = require("playwright-core");
const base = pathToFileURL(path.resolve(process.argv[2] || "web") + path.sep).href;
const executablePath =
  process.env.PB_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const errors = [];
async function open(browser, width, broken = false) {
  const page = await browser.newPage({ viewport: { width, height: 950 }, serviceWorkers: "block" });
  page.setDefaultTimeout(4000);
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text().slice(0, 120));
  });
  await page.route("**/*", (route) => {
    if (route.request().url().startsWith(base)) return route.continue();
    errors.push("Unexpected external request");
    return route.abort();
  });
  if (broken)
    await page.addInitScript(() =>
      Object.defineProperty(window, "localStorage", {
        get() {
          throw new Error("private browsing");
        },
      }),
    );
  await page.goto(base + "index.html");
  await page.locator("#lineup li").first().waitFor();
  return page;
}
async function fits(page) {
  const [body, screen] = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
  assert(body <= screen, "Horizontal overflow at " + screen);
}
async function test(browser, width) {
  const page = await open(browser, width);
  const $ = (selector) => page.locator(selector);
  const titles = () => $("#lineup b").allTextContents();
  const original = await titles();
  assert.equal(new Set(original).size, 4);
  assert.equal(await $(".choice").count(), 5);
  assert.equal(new Set(await $(".choice b").allTextContents()).size, 10);
  await fits(page);
  if (process.env.PB_WEB_RENDER)
    await page.screenshot({
      path: path.join(process.env.PB_WEB_RENDER, "web-" + width + ".png"),
      fullPage: true,
    });
  await $(".choice").nth(2).click();
  assert.equal(await $("#side").innerText(), "MIX 03");
  await $("#explain").click();
  assert.match(await $("#why").innerText(), /Total cost/);
  await $("#swap").click();
  assert.equal((await titles())[0], original[3]);
  for (const curve of ["1", "-1", "0"]) {
    await $('[data-curve="' + curve + '"]').click();
    assert.equal(new Set(await titles()).size, 4);
  }
  await $("#start").click();
  await $("#query").fill("jose gon");
  await $("#query").press("ArrowDown");
  await page.keyboard.press("Enter");
  assert.equal((await titles())[0], "Heartbeats");
  await $("#end").click();
  await $("#query").fill("heartbeats");
  assert(await $(".hit").first().isDisabled());
  await $("#query").fill("Example <test>");
  assert.equal(await $(".hit").count(), 0);
  await $("#add").click();
  await $("#artist").fill("Example & artist");
  await $("#energy").selectOption("4");
  await $("#custom .primary").click();
  assert.equal((await titles())[3], "Example <test>");
  assert.equal(await $("test").count(), 0);
  await $("#start").click();
  await $("#add").click();
  await $("#song").fill("  example <TEST>  ");
  await $("#artist").fill("Example & artist");
  await $("#custom .primary").click();
  assert.match(await $("#invalid").innerText(), /already/);
  await page.keyboard.press("Escape");
  await $("#save").click();
  assert(await $("#save").isDisabled());
  const saved = await titles();
  await $('nav a[href="#saved"]').click();
  await page.reload();
  await $("#collection article").waitFor();
  assert.deepEqual(await $("#collection b").allTextContents(), saved);
  const [dl] = await Promise.all([page.waitForEvent("download"), $("#collection .secondary").click()]);
  const lines = fs
    .readFileSync(await dl.path(), "utf8")
    .trim()
    .split("\n");
  assert.equal(lines.length, 4);
  lines.forEach((line, i) => assert(line.includes(saved[i])));
  await fits(page);
  page.once("dialog", (dialog) => dialog.accept());
  await $("#collection .link").click();
  assert.equal(await $("#collection article").count(), 0);
  await $('nav a[href="#research"]').click();
  await $("#business summary").click();
  assert.match(await $("#decision").innerText(), /200 extra saves/);
  await $("#rate").fill("99");
  assert.match(await $("#decision").innerText(), /above 100%/);
  await $("#rate").fill("10");
  await $("#value").fill("0");
  assert.match(await $("#decision").innerText(), /positive value/);
  await $("#value").fill("5");
  await $("#expense").fill("50000");
  assert.match(await $("#decision").innerText(), /fall short/);
  await $("#expense").fill("500");
  assert.match(await $("#decision").innerText(), /₹500.00/);
  await fits(page);
  await $("#business summary").click();
  for (const [j, expected] of [4, 3, 3].entries()) {
    await $("#groups button").nth(j).click();
    assert.equal(await $("#reports article").count(), expected);
    await fits(page);
  }
  await $('nav a[href="#create"]').click();
  await $("#shuffle").click();
  assert.notEqual((await titles())[0], original[0]);
  await page.close();
}
(async () => {
  const browser = await chromium.launch({ executablePath, args: ["--disable-background-networking"] });
  try {
    for (const width of [1360, 390, 320, 800]) await test(browser, width);
    const page = await open(browser, 390, true);
    await page.click("#save");
    assert.match(await page.innerText("#status"), /storage/);
    assert.equal(await page.locator("#lineup li").count(), 4);
    const [copy] = await Promise.all([page.waitForEvent("download"), page.click("#export")]);
    assert.equal(
      fs
        .readFileSync(await copy.path(), "utf8")
        .trim()
        .split("\n").length,
      4,
    );
    assert.deepEqual(errors, []);
    console.log(
      "Four widths passed. Song choices, custom entries, privacy, exports and research cards verified.",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.message, errors.slice(0, 3));
  process.exitCode = 1;
});
