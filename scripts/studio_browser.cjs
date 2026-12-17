/** Local-only Chrome rehearsal. Run from the checkout root. No profile reuse. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const crypto = require("node:crypto");
const { chromium } = require("playwright-core");
const executablePath =
  process.env.PB_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [command, port, output] = process.argv.slice(2);
assert(["--check", "--measure"].includes(command) && /^\d{4,5}$/.test(port) && +port < 65536);
const origin = "http://127.0.0.1:" + port;
const warm = ["blend", "boost", "distinct", "discover"];
const opening = ["stones", "metallica", "floyd", "sinatra", "beyonce", "kanye"];
const closing = ["queen", "nirvana", "abba", "bjork", "mozart"];
const sha = (path) => crypto.createHash("sha256").update(fs.readFileSync(path)).digest("hex");
const sources = [
  __filename,
  "docs/studio_protocol.md",
  "deployment/quality/distinct.py",
  ...[
    "model.py",
    "server.py",
    "contract.py",
    "evidence.py",
    "web/app.js",
    "web/index.html",
    "web/app.css",
    "web/sleeve.svg",
  ].map((name) => "deployment/studio/" + name),
];

async function browserPage(browser) {
  const page = await browser.newPage({
    viewport: { width: 1360, height: 940 },
    reducedMotion: "reduce",
    serviceWorkers: "block",
  });
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", () => errors.push("Script error"));
  await page.route("**/*", (r) => {
    if (
      r
        .request()
        .url()
        .startsWith(origin + "/")
    )
      return r.continue();
    errors.push("Unexpected network request");
    return r.abort();
  });
  // Observe user clicks and completed DOM updates from outside the app.
  await page.addInitScript(() => {
    window.trial = {};
    document.addEventListener(
      "click",
      (event) => {
        if (event.target.closest("#make")) window.trial = { start: performance.now() };
      },
      true,
    );
    new MutationObserver(() => {
      const el = document.getElementById("results");
      if (!el || el.hidden || !el.dataset.request || window.trial.pending) return;
      const current = window.trial;
      current.pending = true;
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          current.elapsed = performance.now() - (current.start || 0);
          current.ready =
            document.visibilityState === "visible" &&
            !el.hidden &&
            el.querySelectorAll(".option").length === 5 &&
            el.querySelectorAll(".factTitle").length === 2 &&
            el.querySelectorAll(".option[aria-pressed=true]").length === 1;
        }),
      );
    }).observe(document, { subtree: true, attributes: true, attributeFilter: ["data-request"] });
  });
  return { page, errors };
}

async function finish(page, response, requested) {
  const body = await response.json();
  await page.waitForFunction(() => window.trial.elapsed !== undefined);
  const observation = await page.evaluate(() => ({
    time: window.trial.elapsed,
    ready: window.trial.ready,
  }));
  const result = {
    requested,
    route: body.route,
    cached: !!body.cached,
    fallback: !!body.fallback,
    complete: !!observation.ready && body.pairs?.length === 5,
    browser_ms: +observation.time.toFixed(3),
    server_ms: body.server_ms,
  };
  return { result, body };
}
function nextBuild(page) {
  return page.waitForResponse(
    (res) => res.url() === origin + "/v1/build" && res.request().method() === "POST",
  );
}
async function enter(page) {
  const first = nextBuild(page);
  await page.goto(origin + "/");
  return finish(page, await first, "blend");
}
async function click(page, route) {
  const [response] = await Promise.all([nextBuild(page), page.locator("#make").click()]);
  return finish(page, response, route);
}
async function search(page, field, q) {
  const input = page.locator(field === 0 ? "#start" : "#end");
  await input.fill(q);
  await page
    .locator("#list" + field + " [role=option]")
    .first()
    .waitFor();
  await input.press("ArrowDown");
  await input.press("Enter");
}
async function download(page, id) {
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator(id).click()]);
  return fs.readFileSync(await download.path(), "utf8");
}

async function check(page) {
  const first = await enter(page);
  assert(first.result.complete && first.body.route === "blend");
  const el = (id) => page.locator("#" + id);
  await el("explain").click();
  assert.equal(await page.locator("#reasons .legend span").count(), 10);
  assert.equal(await page.locator("#reasons .graph p").count(), 4);
  assert.equal(await el("eventExport").isVisible(), false);
  await el("privacy").click();
  assert(await el("eventExport").isDisabled());
  await el("logging").check();
  await page.keyboard.press("Escape");
  await search(page, 0, "bjork");
  await search(page, 1, "nirvana");
  const a = await el("start").inputValue(),
    d = await el("end").inputValue();
  await el("swap").click();
  assert.equal(await el("start").inputValue(), d);
  assert.equal(await el("end").inputValue(), a);
  let base;
  for (const route of warm) {
    await el("policy").selectOption(route);
    const { result, body } = await click(page, route);
    assert(result.complete && result.route === route && !result.fallback);
    if (route === "boost") base = body.pairs[0];
    if (route === "distinct") {
      assert.deepEqual(body.pairs[0], base);
      assert.equal(new Set(body.pairs.flatMap((row) => row.songs.map((s) => s.id))).size, 10);
    }
    assert.equal(await page.locator(".song").count(), 4);
    assert(await el("history").isVisible());
  }
  await el("policy").selectOption("distinct");
  await click(page, "distinct");
  await page.locator(".option").nth(2).click();
  assert.equal(await page.locator(".option").nth(2).getAttribute("aria-pressed"), "true");
  await el("edit").click();
  await el("mixName").fill("Local rehearsal");
  await el("pickA").selectOption(await el("pickB").inputValue());
  await el("apply").click();
  assert((await el("editorError").innerText()).includes("different"));
  await el("extraTracks").locator("summary").click();
  await el("extraQuery").fill("metallica");
  await page.locator("#extras button").first().click();
  await el("apply").click();
  assert(
    (await el("editor").isHidden()) && (await el("explain").isHidden()) && (await el("trace").isHidden()),
  );
  const text = await download(page, "#download");
  assert(text.startsWith("Local rehearsal\n") && text.trim().split("\n").length === 6);
  await el("save").click();
  assert.equal(await el("amount").innerText(), "1");
  await el("privacy").click();
  const records = (await download(page, "#eventExport")).trim().split("\n").map(JSON.parse);
  assert(records.some((r) => r.event === "save" && r.custom && r.position === null));
  assert(records.some((r) => r.event === "impression" && r.positions === 5));
  for (const r of records) {
    assert(
      Object.keys(r).every((k) =>
        [
          "event",
          "at",
          "request",
          "client",
          "route",
          "requested",
          "position",
          "custom",
          "cached",
          "positions",
          "server_ms",
          "client_ms",
          "fallback",
        ].includes(k),
      ),
    );
    assert(!JSON.stringify(r).includes("Local rehearsal") && !JSON.stringify(r).includes("metallica"));
  }
  await el("logging").uncheck();
  assert(await el("eventExport").isDisabled());
  await page.keyboard.press("Escape");
  await page.locator('nav a[href="#saved"]').click();
  await page.reload();
  await page.locator(".savedRow").waitFor();
  assert.equal(await download(page, '.savedRow button:has-text("Export .txt")'), text);
  await page.locator(".savedRow button").first().click();
  await el("mixName").fill("Renamed");
  await el("apply").click();
  await page.reload();
  assert.equal(await page.locator(".savedRow h3").innerText(), "Renamed");
  page.once("dialog", (d) => d.accept());
  await page.locator(".savedRow .subtle").click();
  assert.equal(await el("amount").innerText(), "0");
  await page.locator('nav a[href="#build"]').click();
  await page.locator('[data-mode="tags"]').click();
  assert.equal((await click(page, "tags")).result.route, "tags");
  assert.equal(await page.locator(".song").count(), 2);
  assert(await el("history").isHidden());
  await el("start").fill("definitelyunknownxyz");
  await el("make").click();
  await el("error").waitFor();
  assert(await el("results").isHidden());
  await page.locator('[data-mode="popular"]').click();
  const popular = await click(page, "popular");
  assert.equal(popular.result.route, "popular");
  // The response is a deterministic test double for a busy worker.
  await page.locator('[data-mode="tags"]').click();
  await page.route(
    origin + "/v1/build",
    (route) =>
      route.fulfill({
        json: { ...popular.body, fallback: true },
      }),
    { times: 1 },
  );
  const fallback = await click(page, "tags");
  assert(fallback.result.fallback && (await el("route").innerText()).includes("popular picks"));
  assert.equal((await click(page, "tags")).result.route, "tags");
  await page.locator('[data-mode="songs"]').click();
  await search(page, 0, "abba");
  await search(page, 1, "abba");
  await el("make").click();
  await el("error").waitFor();
  assert(await el("results").isHidden());
  await el("start").fill("notarealsongxyz");
  await page.locator("#list0 p").waitFor();
  await el("start").press("Escape");
  assert(await el("list0").isHidden());
  await el("reset").click();
  await el("results").waitFor();
  await page.route(origin + "/v1/build", (r) => r.abort(), { times: 1 });
  await el("make").click();
  await el("error").waitFor();
  assert(await el("results").isHidden());
  assert((await click(page, "blend")).result.complete);
  // A delayed, obsolete response must not repaint the previous mix.
  let release;
  const hold = new Promise((resolve) => {
    release = resolve;
  });
  await page.route(
    origin + "/v1/build",
    async (r) => {
      await hold;
      await r.continue();
    },
    { times: 1 },
  );
  const pending = nextBuild(page);
  await el("make").click();
  await el("swap").click();
  release();
  await pending;
  await page.waitForLoadState("networkidle");
  assert(await el("results").isHidden());
  assert((await click(page, "blend")).result.complete);
  await page.evaluate(() => localStorage.setItem("pb.saved.v1", "malformed"));
  await el("save").click();
  assert.equal(await page.evaluate(() => localStorage.getItem("pb.saved.v1")), "malformed");
  await page.locator('nav a[href="#evidence"]').click();
  await page.locator(".research").first().waitFor();
  for (const [name, expected] of [
    ["Models", 3],
    ["Outcomes", 3],
    ["Pipeline", 4],
  ]) {
    await page.locator("#topics").getByText(name).click();
    assert.equal(await page.locator(".research:visible").count(), expected);
  }
  await page.locator("#business summary").click();
  assert((await el("threshold").innerText()).includes("2.00 percentage points"));
  await el("sessions").fill("0");
  assert.equal(await el("margin").innerText(), "");
  await el("sessions").fill("50");
  assert((await el("threshold").innerText()).includes("exceeds"));
  for (const hash of ["evidence", "build"]) {
    await page.locator('nav a[href="#' + hash + '"]').click();
    for (const width of [320, 390, 480, 768, 925, 1360]) {
      await page.setViewportSize({ width, height: 900 });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
  }
}

function summarize(samples) {
  const series = {};
  for (const row of samples) {
    const key = row.requested + (row.repeat ? "_repeat" : "");
    (series[key] ??= []).push(row);
  }
  const output = {};
  for (const [key, rows] of Object.entries(series)) {
    const stats = { n: rows.length };
    for (const clock of ["browser_ms", "server_ms"]) {
      const sorted = rows.map((r) => r[clock]).sort((a, b) => a - b);
      stats[clock] = Object.fromEntries(
        [50, 90, 95, 99].map((p) => ["p" + p, sorted[Math.ceil((sorted.length * p) / 100) - 1]]),
      );
    }
    stats.ok = rows.every(
      (r) => r.complete && r.route === r.requested && r.cached === r.repeat && !r.fallback,
    );
    output[key] = stats;
  }
  return output;
}
async function measure(page, log) {
  const first = await enter(page);
  log.navigation = first.result;
  log.rows = [];
  const inputs = new Set();
  let j = 0;
  for (const a of opening)
    for (const d of closing) {
      await search(page, 0, a);
      await search(page, 1, d);
      const key = await page.evaluate(() =>
        ["start", "end"].map((id) => document.getElementById(id).value).join("\n"),
      );
      assert(!inputs.has(key));
      inputs.add(key);
      for (let k = 0; k < warm.length; k++) {
        const style = warm[(j + k) % warm.length];
        await page.locator("#policy").selectOption(style);
        for (const repeat of [false, true]) {
          const { result } = await click(page, style);
          log.rows.push({ ...result, repeat, case: j + 1 });
        }
      }
      j++;
    }
  for (const mode of ["tags", "popular"]) {
    await page.locator('[data-mode="' + mode + '"]').click();
    for (let i = 1; i <= 30; i++) {
      const { result } = await click(page, mode);
      log.rows.push({ ...result, repeat: false, case: i });
    }
  }
  assert.equal(inputs.size, 30);
  log.summary = summarize(log.rows);
}
(async () => {
  process.umask(0o077);
  const timing = command === "--measure";
  if (timing) assert(output && !fs.existsSync(output), "Choose a new receipt");
  const browser = await chromium.launch({ executablePath, args: ["--disable-background-networking"] });
  try {
    const { page, errors } = await browserPage(browser);
    if (!timing) {
      await check(page);
      assert.equal(errors.length, 0);
      console.log("Studio editor, recovery, privacy and responsive checks passed.");
      return;
    }
    const log = {
      version: "studio/1",
      chrome: browser.version(),
      playwright: require("playwright-core/package.json").version,
      sources: Object.fromEntries(
        sources.map((path) => [path === __filename ? "scripts/studio_browser.cjs" : path, sha(path)]),
      ),
    };
    try {
      await measure(page, log);
      log.errors = errors.length;
      assert.equal(errors.length, 0);
      assert(log.navigation.complete && !log.navigation.cached && log.navigation.route === "blend");
      assert(Object.values(log.summary).every((s) => s.ok && s.n === 30));
      log.complete = true;
    } finally {
      fs.writeFileSync(output, JSON.stringify(log, null, 2) + "\n", { flag: "wx" });
    }
    console.log(log.navigation, log.summary);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(
    e.name,
    e.message.slice(0, 180),
    e.stack
      ?.split("\n")
      .filter((s) => s.includes("studio_browser.cjs"))
      .slice(-2),
  );
  process.exitCode = 1;
});
