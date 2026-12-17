/** EXP-122. New Balanced requests only, in a fresh local test profile. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { chromium } = require("playwright-core");
const [port, output] = process.argv.slice(2);
assert(/^\d{4,5}$/.test(port) && +port < 65536 && output && !fs.existsSync(output));
const origin = "http://127.0.0.1:" + port;
const executablePath =
  process.env.PB_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

async function choose(page, slot, term) {
  const input = page.locator(slot ? "#end" : "#start");
  await input.fill(term);
  const option = page.locator("#list" + slot + " [role=option]").first();
  await option.waitFor();
  await input.press("ArrowDown");
  assert.equal(await option.getAttribute("aria-selected"), "true");
  await input.press("Enter");
}

async function record(page, rows) {
  await page.goto(origin + "/");
  await page.locator("#results[data-request]").waitFor();
  await page.evaluate(() => {
    const results = document.querySelector("#results");
    document.addEventListener("click", (event) => {
      if (!event.target.closest("#make")) return;
      const start = performance.now();
      window.drawn = null;
      const change = new MutationObserver(() => {
        if (!results.dataset.request || results.hidden) return;
        change.disconnect();
        requestAnimationFrame(() => requestAnimationFrame(() => {
          window.drawn = {
            ms: performance.now() - start,
            ready: document.visibilityState === "visible" && !results.hidden &&
              results.querySelectorAll(".option").length === 5 &&
              results.querySelectorAll(".factTitle").length === 2,
          };
        }));
      });
      change.observe(results, { attributes: true, attributeFilter: ["data-request"] });
    }, true);
  });
  const seen = new Set();
  for (const opening of ["bowie", "oasis", "prince", "blur", "marley"]) {
    for (const closing of ["green", "cash", "doors", "air"]) {
      await choose(page, 0, opening);
      await choose(page, 1, closing);
      const [res] = await Promise.all([
        page.waitForResponse(origin + "/v1/build"), page.locator("#make").click(),
      ]);
      const body = await res.json();
      await page.waitForFunction(() => window.drawn?.ms > 0);
      const drawn = await page.evaluate(() => window.drawn);
      rows.push([body.stages?.retrieval_ms, body.server_ms, +drawn.ms.toFixed(3)]);
      assert(drawn.ready && body.pairs?.length === 5 && body.route === "blend");
      assert(!body.cached && !body.fallback);
      seen.add(res.request().postDataJSON().ends.join("/"));
      assert.equal(seen.size, rows.length);
    }
  }
}

(async () => {
  process.umask(0o077);
  const browser = await chromium.launch({ executablePath, args: ["--disable-background-networking"] });
  const log = {
    rows: [], chrome: browser.version(), playwright: require("playwright-core/package.json").version,
    complete: false,
  };
  try {
    const page = await browser.newPage({
      viewport: { width: 1360, height: 940 }, reducedMotion: "reduce", serviceWorkers: "block",
    });
    page.setDefaultTimeout(6000);
    let errors = 0;
    page.on("pageerror", () => errors++);
    await page.route("**/*", (r) => {
      if (r.request().url().startsWith(origin + "/")) return r.continue();
      errors++;
      return r.abort();
    });
    await record(page, log.rows);
    assert.equal(errors, 0);
    assert.equal(log.rows.length, 20);
    log.complete = true;
  } finally {
    fs.writeFileSync(output, JSON.stringify(log) + "\n", { flag: "wx" });
    await browser.close();
  }
  console.log("20 fresh Balanced builds complete.");
})().catch((e) => {
  console.error(e.name, "Check the private receipt for completed rows.");
  process.exitCode = 1;
});
