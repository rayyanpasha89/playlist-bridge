/** Drive the local app without external traffic or saving catalogue information. */
"use strict";
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const origin = "http://127.0.0.1:8508";
const chrome =
  process.env.PB_CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
function tone() {
  const n = 40000,
    b = Buffer.alloc(44 + 2 * n);
  b.write("RIFF");
  b.writeUInt32LE(36 + n * 2, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22);
  b.writeUInt32LE(8000, 24);
  b.writeUInt32LE(16000, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write("data", 36);
  b.writeUInt32LE(2 * n, 40);
  for (let i = 0; i < n; i++)
    b.writeInt16LE(Math.round(750 * Math.sin(i * Math.PI * 0.11)), 44 + i * 2);
  return b;
}
async function exercise(browser, width) {
  const p = await browser.newPage({
    viewport: { width, height: 860 },
    reducedMotion: "reduce",
    serviceWorkers: "block",
  });
  const errors = [];
  let builds = 0;
  p.setDefaultTimeout(5500);
  p.on("pageerror", (e) => {
    console.log(e.message.slice(0, 100));
    errors.push("page");
  });
  await p.route("**/*", (r) => {
    const url = r.request().url();
    if (url.startsWith(origin + "/") || url.startsWith("blob:" + origin)) {
      if (url.endsWith("/v1/build")) builds++;
      return r.continue();
    }
    if (!url.startsWith("https://embed.music.apple.com/in/album/"))
      errors.push("external");
    return r.abort();
  });
  const el = (s) => p.locator(s),
    click = (s) => el(s).first().click(),
    ready = (s) => el(s).first().waitFor(),
    visible = (s) => el(s).first().isVisible();
  const fits = async (label) =>
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      label + " overflow at " + width,
    );
  const api = (type, action) =>
    Promise.all([
      p.waitForResponse((r) => r.url() === origin + "/v1/" + type),
      action(),
    ]).then(([r]) => r.json());
  const browse = async (action) => {
    const r = await api("browse", action);
    await p.waitForFunction(
      (n) => document.querySelectorAll("#catalog article").length === n,
      r.items.length,
    );
    return r;
  };
  const build = async (action = () => click("#make")) => {
    const r = await api("build", action);
    assert(r.journey?.verified && !r.fallback);
    await ready('#alternatives [data-row="4"]');
    for (const [i, x] of r.pairs.entries()) {
      assert.deepEqual(
        x.songs.map((t) => t.id),
        r.journey.pairing.final[i].ids,
      );
      assert.equal(await el('[data-row="' + i + '"] .track').count(), 4);
    }
    return r;
  };
  await p.goto(origin);
  await p.waitForFunction(() => document.querySelector("#tag").length > 1);
  await fits("Cover");
  await browse(() => click(".way"));
  await fits("Discover");
  assert.equal(await el("#catalog article").count(), 24);
  const resp = await build();
  const trace = resp.journey;
  const titles = () => el(".slot .name b").allTextContents();
  const start = await titles();
  assert.equal(start.length, 4);
  await fits("Five alternatives");
  await click('[data-row="4"]');
  const active = await titles();
  await click('#modes [data-go="lab"]');
  await ready(".funnel");
  assert(
    (await el("#labHead").innerText()).includes(resp.request_id.slice(0, 10)),
  );
  assert.deepEqual(
    await el(".funnel strong").allTextContents(),
    [
      trace.catalog - 2,
      trace.slots[0].rows.length,
      100,
      trace.pairing.valid,
      100,
      5,
    ].map((x) => x.toLocaleString("en-US")),
  );
  await fits("Lab");
  await click(".inspect summary");
  assert.equal(await el(".inspect details table th").count(), 3);
  await click(".inspect summary");
  const labText = await el("#labContent").innerText();
  assert(
    labText.includes(resp.cached ? "Cache lookup + context" : "Model build"),
  );
  assert(
    labText.includes(
      Object.values(resp.stages)
        .reduce((sum, v) => sum + v, 0)
        .toFixed(3) + " ms",
    ),
  );
  for (let i = 0; i < 2; i++) {
    await click('[data-gap="' + i + '"]');
    const song = resp.pairs[4].songs[i],
      rows = trace.slots[i].rows,
      k = rows.findIndex((x) => x[0] === song.id);
    assert.equal(await el(".inspect h3").first().textContent(), song.title);
    assert.deepEqual(
      await el(".inspect .stat strong").allTextContents(),
      [k + 1, rows[k][4], rows[k][8]].map(
        (x) => "#" + x.toLocaleString("en-US"),
      ),
    );
    assert(Math.abs(rows[k][6].reduce((a, b) => a + b) - rows[k][5]) < 1e-5);
    await click('[data-example="loss"]');
    assert((await el(".inspect").innerText()).includes("Dropped"));
    await click('[data-example="win"]');
  }
  for (let i = 0; i < 6; i++) {
    await click('[data-stage="' + i + '"]');
    await fits("Stage " + i);
    if (i === 1) {
      if (!(await visible(".channels button"))) {
        await click("#labContent article summary");
        await click(".channels button");
      }
      await el("#subset").selectOption("cut");
      await click('[data-more="1"]');
      await el("#needle").fill("no-match-for-zzqql");
      assert.equal(await el("#candidates tbody tr").count(), 0);
      await el("#needle").fill("");
      await el("#subset").selectOption("all");
    }
    if (i === 3) {
      await click('[data-pairtrace^="1-"]');
      assert.equal(
        await el(".inspect h3").first().textContent(),
        resp.pairs[0].songs[1].title,
      );
    }
    if (i === 4) {
      for (let k = 0; k < 5; k++) {
        await click('[data-round="' + k + '"]');
        assert(
          (await el("#labContent article").innerText()).includes(
            "Winner · raw #" + trace.pairing.rounds[k].before + ".",
          ),
        );
      }
    }
  }
  await click("[data-map]");
  await ready(".map");
  assert.equal(await el(".map circle").count(), trace.slots[1].rows.length);
  await fits("Map");
  await click('[data-view="1"]');
  await ready("#route");
  assert.equal(await el(".curve circle").count(), 8);
  await el("#route").selectOption("frozen_k100");
  await fits("Sparse cutoffs");
  await el("#route").selectOption("graph");
  await el("#against").selectOption("A");
  for (let i = 0; i < 5; i++) {
    await click('[data-panel="' + i + '"]');
    await fits("Panel " + i);
    if (i === 1) {
      await el("#policy").selectOption("stage1");
      await el("#metric").selectOption("map10");
    }
    if (i === 3)
      assert((await el("#labContent").innerText()).includes("17.44%"));
  }
  await click('[data-view="2"]');
  await el("#searchExp").fill("EXP-124");
  assert.equal(await el("#notebook details").count(), 1);
  await click("#notebook summary");
  await click("[data-v2]");
  await click('[data-view="3"]');
  await click('[data-node="5"]');
  await fits("Architecture");
  await click('[data-view="0"]');
  await click('#modes [data-go="discover"]');
  assert.deepEqual(await titles(), active);
  assert.equal(builds, 1);
  await click('[data-do="shuffle"]');
  await click('[data-row="0"]');
  await click('[data-vote="Like"]');
  await click('[data-do="edit"]');
  await el("#mixname").fill("Test bridge");
  await click('[data-lock="0"]');
  await click('[data-replace="1"]');
  await click('[data-do="done"]');
  const edited = await titles();
  assert.equal(edited[1], start[1]);
  assert.notEqual(edited[2], start[2]);
  await click('[data-do="save"]');
  await click("#library");
  await click('[data-saved="0-Rename"]');
  await el("#rename").fill("New label");
  await click('[data-saved="0-Apply"]');
  const [dl] = await Promise.all([
    p.waitForEvent("download"),
    click('[data-saved="0-Export"]'),
  ]);
  const exported = JSON.parse(
    require("node:fs").readFileSync(await dl.path(), "utf8"),
  );
  assert.equal(exported.name, "New label");
  assert.deepEqual(
    exported.tracks.map((t) => t.title),
    edited,
  );
  assert(!("id" in exported.tracks[0]));
  await dl.delete();
  await click('[data-saved="0-Edit songs"]');
  await el("#savedslot").selectOption("1");
  await el("#newpick").fill("rock");
  await click("#replacements button");
  await ready('[data-saved="0-Export"]');
  await click(".close");
  await click('[data-do="swap"]');
  await click("#library");
  await click('[data-restore="0"]');
  assert.deepEqual(await titles(), edited);
  if (width === 1360) {
    await click('[data-do="queue"]');
    await ready("#file");
    assert.equal(await el("iframe").count(), 0);
    const linkFile = async (buffer) => {
      await el("#file").setInputFiles({
        name: "generated.wav",
        mimeType: "audio/wav",
        buffer,
      });
      await click('[data-listen="attach"]');
    };
    await linkFile(Buffer.from("not a recording"));
    await p.waitForFunction(() =>
      document.querySelector("#now").textContent.includes("Cannot play"),
    );
    await click('[data-listen="info"]');
    await linkFile(tone());
    await p.waitForFunction(
      () => document.querySelector("#audio").currentTime > 0.1,
    );
    await click('[data-listen="play"]');
    assert(await el("#audio").evaluate((a) => a.paused));
    await click('[data-listen="next"]');
    assert((await el("#now").textContent()).includes("2 / 4"));
    await click('[data-listen="previous"]');
    await click('[data-listen="queue"]');
    await click('[data-listen="forget"]');
    await click("#sampler");
    await click('[data-apple="0"]');
    await ready("iframe");
    assert(await visible("#sheet a"));
    await click(".close");
    await p.route(
      "**/v1/build",
      async (r) => {
        await new Promise((resolve) => setTimeout(resolve, 350));
        await r.fulfill({ status: 503, body: "{}" });
      },
      { times: 1 },
    );
    await click("#make");
    await ready("#make:disabled");
    await ready("#make:enabled");
    assert.deepEqual(await titles(), edited);
  }
  await browse(() => click('[data-pick="0"]'));
  await browse(() => el("#q").fill("zzxvqqqqxxxx"));
  assert.equal(await el("#catalog article").count(), 0);
  const fuzzy = await browse(() => el("#q").fill("radiohaed"));
  assert(fuzzy.approximate);
  await browse(() => el("#q").fill("Coldplay The Scientist"));
  const duplicate = await el("#catalog article").count();
  assert(duplicate >= 1);
  await click('[data-song="0"]');
  assert((await el("#toast").innerText()).includes("different"));
  await browse(() => click('#shelves [data-tab="popular"]'));
  await browse(() => click('[data-page="1"]'));
  await browse(() => el("#sort").selectOption("year"));
  await browse(() => el("#decade").selectOption("1990"));
  await browse(() => el("#tag").selectOption("rock"));
  await browse(() => click('[data-near="0"]'));
  await browse(() => click('[data-song="0"]'));
  await click('[data-tab="recent"]');
  await ready('[data-song="0"]');
  await browse(() => click('[data-tab="starter"]'));
  await build();
  for (const mode of ["boost", "distinct", "discover"]) {
    const r = await build(() => el("#style").selectOption(mode));
    assert.equal(r.route, mode);
    if (mode === "distinct")
      assert.equal(
        new Set(r.pairs.flatMap((x) => x.songs.map((t) => t.id))).size,
        10,
      );
    await click('#modes [data-go="lab"]');
    await click('[data-stage="4"]');
    await fits(mode);
    await click('#modes [data-go="discover"]');
  }
  await p.reload();
  await p.waitForFunction(() => document.querySelector("#tag").length > 1);
  await click(".way:nth-child(2)");
  await click("[data-run]");
  await ready(".funnel");
  await click("#library");
  await ready("[data-saved]");
  await click(".close");
  assert.deepEqual(errors, []);
  await p.close();
  console.log("Discover, Lab and recovery passed at", width);
}
(async () => {
  const browser = await chromium.launch({ executablePath: chrome });
  try {
    for (const w of [1360, 820, 390, 320]) await exercise(browser, w);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
