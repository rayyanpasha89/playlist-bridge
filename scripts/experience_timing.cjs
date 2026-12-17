/** New UI only. In-memory timings for 24 distinct builds, no selection or labels persisted. */
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const base = "http://127.0.0.1:8508";
async function time(browser) {
  const page = await browser.newPage({
    viewport: { width: 1360, height: 880 },
    reducedMotion: "reduce",
    serviceWorkers: "block",
  });
  page.setDefaultTimeout(8000);
  await page.goto(base);
  await page.waitForFunction(() => document.querySelector("#tag").length > 1);
  await page.click(".way");
  await page.waitForSelector('[data-song="23"]');
  const rows = [];
  // Catalogue page three avoids the preset, the rehearsal pages and earlier Studio work.
  for (let k = 0; k < 2; k++) {
    await page.click('[data-page="1"]');
    await page.waitForSelector('[data-song="23"]');
  }
  for (let i = 0; i < 24; i++) {
    await page.click('[data-song="' + i + '"]');
    await page.waitForSelector('[data-song="23"]');
    await page.evaluate(() =>
      document.querySelector("#make").addEventListener(
        "click",
        () => {
          const t = performance.now();
          window.duration = new Promise((resolve) => {
            const observer = new MutationObserver(() => {
              if (!document.querySelector('#alternatives [data-row="4"]'))
                return;
              observer.disconnect();
              requestAnimationFrame(() =>
                requestAnimationFrame(() => resolve(performance.now() - t)),
              );
            });
            observer.observe(document.querySelector("#builder"), {
              childList: true,
              subtree: true,
            });
          });
        },
        { once: true },
      ),
    );
    const [response] = await Promise.all([
      page.waitForResponse((r) => r.url() === base + "/v1/build"),
      page.click("#make"),
    ]);
    assert(response.ok());
    const r = await response.json();
    assert.equal(r.route, "blend");
    assert.equal(r.cached, false);
    assert(r.journey.verified);
    await page.waitForSelector('[data-row="4"]');
    const rendered = await page.evaluate(() => window.duration);
    rows.push({
      browser_ms: rendered,
      server_ms: r.server_ms,
      replay_ms: r.journey.replay_ms,
      model_ms: r.compute_ms,
      retrieval_ms: r.stages.retrieval_ms,
    });
  }
  const stats = {
    n: rows.length,
    route: "blend",
    cached: 0,
    fallback: 0,
    percentiles: [50, 95],
    method:
      "nearest-rank, Chromium reduced motion, click to two animation frames after five rows",
  };
  for (const key of Object.keys(rows[0])) {
    const a = rows.map((r) => r[key]).sort((a, b) => a - b);
    stats[key] = stats.percentiles.map((q) =>
      Number(a[Math.ceil((q * a.length) / 100) - 1].toFixed(3)),
    );
  }
  console.log(stats);
  if (process.argv[2])
    fs.writeFileSync(process.argv[2], JSON.stringify(stats, null, 2) + "\n", {
      flag: "wx",
    });
}
(async () => {
  const b = await chromium.launch({
    executablePath:
      process.env.PB_CHROME ||
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  });
  try {
    await time(b);
  } finally {
    await b.close();
  }
})();
