/** EXP-121. Read existing Balanced stage clocks from actual browser responses. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const crypto = require("node:crypto");
const { chromium } = require("playwright-core");
const [port, output] = process.argv.slice(2);
assert(/^\d{4,5}$/.test(port) && Number(port) < 65536 && output && !fs.existsSync(output));
const origin = "http://127.0.0.1:" + port;
const executablePath =
  process.env.PB_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const hash = (path) => crypto.createHash("sha256").update(fs.readFileSync(path)).digest("hex");
const log = {
  source: hash(__filename),
  protocol: hash("docs/studio_phases_protocol.md"),
  build: hash("experiments/results/studio_v1/browser.json"),
  rows: [],
};

async function choose(page, slot, term) {
  const input = page.locator(slot ? "#end" : "#start");
  await input.fill(term);
  await page
    .locator("#list" + slot + " [role=option]")
    .last()
    .waitFor();
  await input.press("ArrowUp");
  const last = await page
    .locator("#list" + slot + " [role=option]")
    .last()
    .getAttribute("aria-selected");
  assert.equal(last, "true");
  await input.press("Enter");
}

async function sample(page) {
  const [response] = await Promise.all([
    page.waitForResponse((res) => res.url() === origin + "/v1/build"),
    page.locator("#make").click(),
  ]);
  const body = await response.json();
  await page.waitForFunction(() => window.phase?.elapsed > 0);
  const { elapsed, ready } = await page.evaluate(() => window.phase);
  const row = {
    browser_ms: +elapsed.toFixed(3),
    server_ms: body.server_ms,
    ready,
    cached: !!body.cached,
    fallback: !!body.fallback,
    route: body.route,
    retrieval_ms: body.stages?.retrieval_ms,
    feature_ms: body.stages?.feature_ms,
    ranking_ms: body.stages?.ranking_ms,
    display_ms: body.stages?.display_ms,
  };
  log.rows.push(row);
  assert(ready && !row.cached && !row.fallback && row.route === "blend");
  return response.request().postDataJSON().ends.join("/");
}

(async () => {
  process.umask(0o077);
  const browser = await chromium.launch({ executablePath, args: ["--disable-background-networking"] });
  try {
    const page = await browser.newPage({
      viewport: { width: 1360, height: 940 },
      reducedMotion: "reduce",
      serviceWorkers: "block",
    });
    page.setDefaultTimeout(6000);
    const errors = [];
    page.on("pageerror", () => errors.push("page"));
    await page.route("**/*", (r) => {
      if (
        r
          .request()
          .url()
          .startsWith(origin + "/")
      )
        return r.continue();
      errors.push("external");
      return r.abort();
    });
    log.chrome = browser.version();
    await page.goto(origin + "/");
    await page.locator("#results[data-request]").waitFor();
    await page.evaluate(() => {
      document.addEventListener(
        "click",
        (event) => {
          if (!event.target.closest("#make")) return;
          const start = performance.now();
          window.phase = null;
          const el = document.getElementById("results");
          const observer = new MutationObserver(() => {
            if (!el.dataset.request || el.hidden) return;
            observer.disconnect();
            requestAnimationFrame(() =>
              requestAnimationFrame(() => {
                window.phase = {
                  elapsed: performance.now() - start,
                  ready:
                    document.visibilityState === "visible" &&
                    !el.hidden &&
                    el.querySelectorAll(".option").length === 5 &&
                    el.querySelectorAll(".factTitle").length === 2,
                };
              }),
            );
          });
          observer.observe(el, { attributes: true, attributeFilter: ["data-request"] });
        },
        true,
      );
    });
    const inputs = new Set();
    for (const a of ["pink", "led", "beatles", "jazz", "wilco", "norah"]) {
      for (const d of ["massive", "clash", "cure", "madonna", "pixies"]) {
        await choose(page, 0, a);
        await choose(page, 1, d);
        inputs.add(await sample(page));
      }
    }
    assert.equal(inputs.size, 30);
    assert.equal(errors.length, 0);
    log.complete = true;
  } finally {
    await browser.close();
    fs.writeFileSync(output, JSON.stringify(log, null, 2) + "\n", { flag: "wx" });
  }
  console.log("Thirty fresh Balanced stage traces captured.");
})().catch((error) => {
  console.error(error.name, "See the private trace for completed rows.");
  process.exitCode = 1;
});
