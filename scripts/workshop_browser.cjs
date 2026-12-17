/** Verify the local comparison edition with synthetic actions. No user profile or public network. */
"use strict";
const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");
const origin = "http://127.0.0.1:8507";
const chrome = process.env.PB_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function exercise(browser, width) {
  const page = await browser.newPage({
    viewport: { width, height: 820 },
    reducedMotion: "reduce",
    serviceWorkers: "block",
  });
  const errors = [];
  page.setDefaultTimeout(5000);
  page.on("pageerror", () => errors.push("Page error"));
  await page.route("**/*", (request) => {
    if (
      request
        .request()
        .url()
        .startsWith(origin + "/")
    )
      return request.continue();
    errors.push("Unexpected network");
    return request.abort();
  });
  const el = (id) => page.locator("#" + id);
  const button = (name) => page.getByRole("button", { name, exact: true });
  const built = () => page.waitForResponse((r) => r.url() === origin + "/v1/build");
  const [response] = await Promise.all([built(), page.goto(origin)]);
  const first = await response.json();
  assert(first.route === "blend" && first.trace.length === 5);
  await el("explain").click();
  for (let i = 0; i < 5; i++) {
    await page.locator(".option").nth(i).click();
    const visible = (await page.locator(".traceLine b").allTextContents()).map((x) => Number(x.slice(1)));
    const [[a, b], [c, d]] = first.trace[i].slots;
    assert.deepEqual(visible, [a, c, b, d]);
    assert.equal(await page.locator(".rowMove").innerText(), "#" + first.trace[i].before + " → #" + (i + 1));
  }
  await page.locator(".option").first().click();
  await el("compare").focus();
  await page.keyboard.press("Enter");
  await el("different").waitFor();
  assert.equal(await page.locator(".bin:visible .selectPick").count(), 20);
  const fits = () =>
    page.evaluate(
      () =>
        document.documentElement.scrollWidth <= innerWidth &&
        document.querySelector("#remix").scrollWidth <= document.querySelector("#remix").clientWidth,
    );
  assert(await fits());
  await el("different").click();
  await button("Back to Deep search").waitFor();
  assert.equal(await page.locator(".bin:visible .selectPick").count(), 20);
  assert(await fits());
  await el("different").click();
  const other = page.locator(".bin:visible").nth(1).locator(".selectPick").nth(1);
  await other.click();
  assert((await page.locator(".remixFoot p").innerText()).includes("no model score"));
  await button("Reset picks").click();
  assert((await page.locator(".remixFoot p").innerText()).includes("explanation available"));
  await other.click();
  await button("Use this mix").click();
  assert(await el("explain").isHidden());
  assert(await el("trace").isHidden());
  assert.equal(await page.locator(".song").count(), 4);
  await el("edit").click();
  assert((await el("pickA").inputValue()) && (await el("pickB").inputValue()));
  await el("mixName").fill("Practice");
  await el("apply").click();
  await el("save").click();
  assert.equal(await el("amount").innerText(), "1");
  const [download] = await Promise.all([page.waitForEvent("download"), el("download").click()]);
  assert.equal(download.suggestedFilename(), "playlist-bridge.txt");
  await page.locator('nav a[href="#saved"]').click();
  await page.reload();
  await page.locator(".savedRow").waitFor();
  assert.equal(await page.locator(".savedRow h3").innerText(), "Practice");
  await page.locator('nav a[href="#build"]').click();
  await el("reset").click();
  await el("compare").waitFor();
  // A rescue result cannot masquerade as another model or erase a completed mix.
  await page.route(
    origin + "/v1/build",
    (route) => route.fulfill({ json: { version: "studio/1", fallback: true, route: "popular" } }),
    { times: 1 },
  );
  await el("compare").click();
  await button("Try again").click();
  await el("different").waitFor();
  await page.keyboard.press("Escape");
  await el("remix").waitFor({ state: "hidden" });
  await page.locator('[data-mode="tags"]').click();
  const [tagReply] = await Promise.all([built(), el("make").click()]);
  assert.equal((await tagReply.json()).route, "tags");
  await el("results").waitFor();
  assert(await el("compare").isHidden());
  assert.equal(await page.locator(".song").count(), 2);
  await page.locator('[data-mode="popular"]').click();
  const [popular] = await Promise.all([built(), el("make").click()]);
  assert.equal((await popular.json()).route, "popular");
  assert(await el("compare").isHidden());
  assert.deepEqual(errors, []);
  await page.close();
  console.log("Passed at width", width);
}
(async () => {
  const browser = await chromium.launch({ executablePath: chrome });
  try {
    for (const width of [1360, 800, 390, 320]) await exercise(browser, width);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
