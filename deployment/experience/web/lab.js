import { $, esc, api, art, button, tidy, options, modes } from "./art.js";
const fixed = (x, k = 3) => Number(x).toFixed(k);
const pct = (x) => fixed(x * 100, 2) + "%";
const ci = (bounds, f = pct) =>
  bounds ? " [" + bounds.map(f).join(", ") + "]" : "";
const rank = (x) => (x ? "#" + tidy(x) : "—");
const table = (head, rows) =>
  `<div class="scroll"><table><thead><tr>${head.map((t) => "<th>" + t + "</th>").join("")}</tr></thead><tbody>${rows.map((row) => "<tr>" + row.map((t) => "<td>" + t + "</td>").join("") + "</tr>").join("")}</tbody></table></div>`;
const stat = (label, value) =>
  `<div class="stat"><small>${label}</small><strong>${value}</strong></div>`;
const section = (title, body, open = false) =>
  `<details ${open ? "open" : ""}><summary>${title}</summary>${body}</details>`;
const tabs = (k, labels, index) =>
  `<div class="tools tabs">${labels.map((l, i) => `<button data-${k}="${i}" aria-pressed="${i === index}" class="${i === index ? "selected" : "plain"}">${esc(l)}</button>`).join("")}</div>`;
const bar = (label, v, max = 1, fmt = pct) =>
  `<div class="bar"><span>${esc(label)}</span><i><b style="width:${100 * Math.min(1, Math.max(0, v / max))}%"></b></i><strong>${fmt(v)}</strong></div>`;
const stages = [
  "Inputs",
  "Retrieval",
  "Ranking",
  "Pairs",
  "Diversity",
  "Output",
];
const names = [
  "Neural",
  "Shared creators",
  "Tags",
  "Cornac BPR",
  "Original rank",
];
export function laboratory(s, { build, select }) {
  const head = $("labHead"),
    body = $("labContent");
  let tab = 0,
    data,
    loading = false,
    fail = false,
    stage = 1,
    gap = 0,
    pick,
    signature,
    filter = "",
    page = 0,
    channel = -1,
    subset = "all",
    round = 4,
    projection = false;
  let panel = 0,
    route = "A+ann+graph",
    against = "ann",
    policy = "blend",
    compare = "mmr",
    metric = "ndcg10",
    group = "",
    search = "",
    node = 3;
  function render() {
    if (s.mode !== "lab") return;
    const r = s.result;
    head.innerHTML = `<div class="line"><h1>Research lab</h1><small>${r ? "Request · " + esc(r.request_id.slice(0, 10)) : "No request yet"}</small></div>${tabs("view", ["Journey", "Evaluation", "Experiments", "Architecture"], tab)}`;
    if (tab === 0) return journey();
    if (!data) {
      body.innerHTML = fail
        ? button("again", 1, "Reload research")
        : '<p role="status">Reading aggregate reports…</p>';
      if (!loading && !fail) {
        loading = true;
        api("research")
          .then((r) => (data = r))
          .catch(() => (fail = true))
          .finally(() => {
            loading = false;
            render();
          });
      }
      return;
    }
    if (tab === 1) evaluation();
    else if (tab === 2) experiments();
    else architecture();
  }
  function journey() {
    const r = s.result,
      j = r?.journey;
    const routeLine = `<div class="line request"><div>${s.ends.map((x) => esc(x.title)).join(" &nbsp; → &nbsp; ")}<small>${modes[r?.route || s.style]} · ${s.edit ? "Original before your edit" : "Local recommendation"}</small></div><div class="tools">${button("go", "discover", "Change songs", "quiet")}${!j ? button("run", 0, s.pending ? "Computing…" : "Make a bridge", "primary") : ""}</div></div>`;
    if (!j) {
      body.innerHTML =
        routeLine +
        `<p>${r?.fallback ? "The worker was busy. Popular picks have no ranked trace. Retry to inspect a full bridge." : "Choose Make a bridge to inspect these songs, or open Evaluation for archived results."}</p>`;
      return;
    }
    const p = j.pairing,
      slot = j.slots[gap],
      rows = slot.rows,
      n = rows.length,
      isBlend = j.mode === "blend";
    const key = r.request_id + "-" + s.row;
    if (signature !== key) {
      signature = key;
      pick = null;
      page = 0;
      filter = "";
      channel = -1;
      subset = "all";
      round = s.row;
      stage = 1;
      projection = false;
    }
    if (pick === null || !rows.some((x) => x[0] === pick))
      pick = p.final[s.row].ids[gap];
    const shown = p.final.map((x) => x.ids[gap]),
      selected = rows.find((x) => x[0] === pick),
      idx = rows.indexOf(selected) + 1;
    const song = (i) => esc(j.songs[i][0]),
      artist = (i) => esc(j.songs[i][1]),
      pairText = (ids) => ids.map(song).join(" → ");
    const goSong = (i) => button("trace", i, song(i), "plain link");
    const goPair = (id, col) =>
      button("pairtrace", col + "-" + id, song(id), "plain link");
    const code = selected[4],
      best = selected[8],
      reached = shown.flatMap((id, i) => (id === pick ? [i + 1] : []));
    const verdict = reached.length
      ? "Shown on " +
        (reached.length > 1 ? "rows " : "row ") +
        reached.join(", ")
      : !code
        ? "Dropped by the fusion cut"
        : code > 100
          ? "Below the tree top 100"
          : best > 100
            ? "Best pair missed the MMR shortlist"
            : "Absent from the five final rows";
    const fusion = selected[1].reduce((a, v) => a + (v ? 1 / (60 + v) : 0), 0);
    const ch = selected[1].map((v, i) => [
      esc(j.channels[i]),
      rank(v),
      v ? fixed(1 / (60 + v), 6) : "—",
    ]);
    const total = slot.sizes.reduce((a, b) => a + b, 0);
    const tiles = [
      ["Eligible", j.catalog - 2],
      ["Union", n],
      ["Kept", 100],
      ["Valid pairs", p.valid],
      ["MMR pool", p.shortlist.length],
      ["Bridges", p.final.length],
    ];
    const sizes = [
      (j.catalog - 2) / j.catalog,
      n / (j.catalog - 2),
      100 / n,
      p.valid / p.possible,
      p.shortlist.length / p.valid,
      p.final.length / p.shortlist.length,
    ];
    const rival =
      rows.find((x) => x[4] === 1 && x[0] !== pick) ??
      rows.find((x) => x[4] === 2);
    const comparison = section(
      "Compare with another candidate",
      table(
        ["Evidence", song(pick), song(rival[0])],
        [
          ["Fusion", rank(idx), rank(rows.indexOf(rival) + 1)],
          ["Ranked", rank(code), rank(rival[4])],
          ["Inner product", fixed(selected[2], 5), fixed(rival[2], 5)],
          ["Directed count", selected[3], rival[3]],
          [
            isBlend ? "Blend" : "Logit",
            code ? fixed(selected[5], 5) : "—",
            fixed(rival[5], 5),
          ],
          ...j.channels.map((name, i) => [
            esc(name),
            rank(selected[1][i]),
            rank(rival[1][i]),
          ]),
          ...(isBlend
            ? names.map((name, i) => [
                name + " term",
                selected[6] ? fixed(selected[6][i], 5) : "—",
                fixed(rival[6][i], 5),
              ])
            : []),
        ],
      ) + goSong(rival[0]),
    );
    const facts = `<div class="inspect"><div class="eyebrow">SONG TRACE · GAP ${gap + 1}</div><div class="track big">${art({ id: pick })}<div><h3>${song(pick)}</h3><small>${artist(pick)}</small></div></div><b class="accent">${verdict}</b>
 <div class="stats">${stat("Fusion", rank(idx))}${stat("Ranked", rank(code))}${stat("Best pair", rank(best))}</div>
 <small>Reciprocal-rank sum ${fixed(fusion, 6)} · inner product ${fixed(selected[2], 5)} · directed count ${selected[3]}</small>
 ${table(["Source", "Rank", "1/(60+r)"], ch)}
 ${code ? `<h3>${isBlend ? "Additive score" : "Tree logit"} · ${fixed(selected[5], 5)}</h3>${isBlend ? selected[6].map((v, i) => bar(names[i] + (selected[7].includes(i) ? " (missing)" : ""), v, Math.max(0.35, ...selected[6]), (x) => fixed(x, 5))).join("") : "<p>Tree splits combine features. Per-feature attribution was not recorded.</p>"}` : "<p>This song received no second-stage score.</p>"}
 ${best ? `<small>Best pair score, −ln(rank product) · ${fixed(-Math.log(code * j.slots[1 - gap].rows.reduce((min, x) => (x[0] !== pick && x[4] && x[4] < min ? x[4] : min), 101)), 4)}</small>` : ""}
 ${p.shortlist.some((ids) => ids[gap] === pick) ? `<p>First shortlist appearance · ${pairText(p.shortlist[best - 1])}</p>` : ""}
 <div class="tools">${button("example", "win", "Selected song")}${button("example", "loss", "Rejected song")}</div>${comparison}</div>`;
    const measured = Object.entries(r.stages || {});
    const stageTotal = measured.reduce((sum, [, v]) => sum + v, 0);
    const timing = measured
      .map(([name, v]) =>
        bar(
          name.replace(/_ms$/, "").replaceAll("_", " "),
          v,
          stageTotal || 1,
          (x) => fixed(x) + " ms",
        ),
      )
      .join("");
    const shared = `<div class="line"><div class="tools">${tabs("gap", ["Gap 1", "Gap 2"], gap)}</div><label>Bridge <select id="labrow">${options(Object.fromEntries(p.final.map((x, i) => [i, i + 1])), s.row)}</select></label></div>
 <div class="funnel">${tiles.map(([label, num], i) => `<button data-stage="${i}" aria-pressed="${i === stage}" style="--i:${i}"><span>0${i + 1} · ${stages[i]}</span><strong>${tidy(num)}</strong><small>${label}</small><i style="width:${sizes[i] * 100}%"></i></button>`).join("")}</div>
 <small>First three counts are for gap ${gap + 1}. Pairing crosses both top hundreds. Each line shows the fraction kept at this step.</small>`;
    let content = "";
    if (stage === 0)
      content = `<h2>From text to two known songs</h2>
 ${table(
   ["Input", "Artist", "Year", "Album"],
   s.ends.map((x) => [esc(x.title), esc(x.artist), esc(x.year), esc(x.album)]),
 )}
 <p>Selection passes two distinct catalogue keys to the server. Excluding both leaves ${tidy(j.catalog - 2)} eligible tracks per slot. These endpoints appear together in ${tidy(r.shared_playlists)} training playlists.</p>
 ${section("Offline · identity and preparation", "<p>Preserve each unknown position as a break. Match exact recordings, keep metadata missingness, split by playlist time and remove repeated evaluation windows. Membership can cross a break. Transitions cannot.</p>", true)}
 ${section("Offline · representation learning", "<p>Playlist and tag SVD capture two kinds of similarity. A multilayer perceptron (MLP) learns two queries from both endpoints and projects items into a shared space. Training uses sampled alternatives. Day-of search reads the fitted vectors.</p>")}
 ${section("Local request · placement", "<p>A candidate near the opening competes for gap one. A candidate leading into the destination competes for gap two. Inspect each list independently.</p>")}`;
    if (stage === 1 || stage === 2) {
      const unique = j.channels.map(
        (_, i) =>
          rows.filter((x) => x[1][i] && x[1].filter(Boolean).length === 1)
            .length,
      );
      const ranked = rows.filter((x) => x[4] && x[4] <= 100);
      content =
        stage === 1
          ? `<h2>Where candidates meet</h2><p>${tidy(total)} list entries collapse to ${tidy(n)} unique songs. ${tidy(total - n)} duplicate entries merge. ${tidy(j.catalog - 2 - n)} eligible songs appear in no returned list.</p>
 ${section(
   "Compare channel lists · first five",
   `<div class="channels">${j.channels
     .map(
       (c, i) =>
         `<div><b>${esc(c)}</b><small>${slot.sizes[i]} hits · ${unique[i]} exclusive</small>${rows
           .filter((x) => x[1][i])
           .sort((a, b) => a[1][i] - b[1][i])
           .slice(0, 5)
           .map((x) => goSong(x[0]))
           .join("")}</div>`,
     )
     .join("")}</div>`,
 )}
 <p>${ranked.filter((x) => !x[1][0] || x[1][0] > 100).length} kept songs were outside neural top 100. ${rows.filter((x) => x[1][0] > 0 && x[1][0] <= 100 && !(x[4] <= 100)).length} neural top-100 songs lost a place. These are movements, not measured hits.</p>`
          : `<h2>Who moves up?</h2><p>${isBlend ? "Fusion selects 100. The transparent blend then combines neural, creator, tag, collaborative and rank evidence." : "The tree scores the entire union. It learned to separate retrieved historical targets from sampled alternatives. Consensus is a feature, not a cut."} ${tidy(n - 100)} songs miss pairing in this gap. Positive movement means a better rank.</p>`;
      content += `<div class="filters compact"><input id="needle" aria-label="Find candidate" placeholder="Find a song or artist" value="${esc(filter)}">
 <select id="subset" aria-label="Survival">${options({ all: "All candidates", win: "Displayed", out: "Rejected", cut: "Outside 100", overlap: "Multi-channel", kept: "Top 100" }, subset)}</select>
 <select id="channel" aria-label="Retrieval channel">${options({ "-1": "All channels", ...Object.fromEntries(j.channels.map((c, i) => [i, c])) }, channel)}</select></div><div id="candidates"></div>`;
    }
    if (stage === 3 || stage === 4) {
      const before = p.shortlist.slice(0, 5),
        after = p.rounds.map((x) => p.shortlist[x.before - 1]);
      const chosen = p.rounds.slice(0, round).map((x) => x.before);
      const a = p.rounds[round],
        tested = p.shortlist
          .map((ids, i) => ({
            ids,
            i,
            sim: a.overlap[i],
            v: p.relevance[i] - 0.25 * a.overlap[i],
          }))
          .filter((x) => !chosen.includes(x.i + 1))
          .sort((x, y) => y.v - x.v);
      const position = rows.find((x) => x[0] === pick)?.[8];
      const contender = tested.find((x) => x.ids[gap] === pick);
      const info = (x) => [
        rank(x.i + 1),
        x.ids.map(goPair).join(" → "),
        fixed(p.relevance[x.i]),
        fixed(0.25 * x.sim),
        fixed(x.v),
      ];
      const diversity = (arr) =>
        new Set(
          arr.flatMap((ids) =>
            ids.map((i) => j.songs[i][1].trim().toLowerCase()),
          ),
        ).size;
      content =
        stage === 3
          ? `<h2>From two lists to ordered pairs</h2><p>100 × 100 yields ${tidy(p.possible)} possibilities. Excluding ${p.possible - p.valid} self-pairs leaves ${tidy(p.valid)}. Sort by −ln(rank B × rank C). This is an ordering score. There is no learned middle-link term in this route.</p>
 <p>Only the first 100 enter MMR. ${tidy(p.valid - 100)} sit outside. The traced song’s best pair is ${rank(position)}.</p>
 ${table(
   ["Row", "Product", "Score", "Raw", "MMR", "Shown"],
   p.final.map((x, i) => [
     x.ids.map(goPair).join(" → "),
     x.product,
     fixed(x.score),
     rank(x.before),
     rank(x.mmr),
     rank(i + 1),
   ]),
 )}
 ${section(
   "All 100 shortlisted pairs",
   table(
     ["#", "First", "Second"],
     p.shortlist.map((ids, i) => [i + 1, ...ids.map(goPair)]),
   ),
 )}`
          : `<h2>Make room for another artist</h2>
 <p>Maximal marginal relevance (MMR) takes five of 100. Subtract 0.25 × the greatest artist-set Jaccard overlap with an earlier pick from 1 − (raw rank − 1)/99. The 95 others remain in order.</p>
 ${table(
   ["Raw top five", "After MMR", "Final"],
   before.map((ids, i) => [
     pairText(ids),
     pairText(after[i]),
     pairText(p.final[i].ids),
   ]),
 )}
 <p>Distinct artist names · ${diversity(before)} → ${diversity(after)} → ${diversity(p.final.map((x) => x.ids))}. ${j.mode === "distinct" ? "No repeats recombines the two distinct top tens after MMR." : j.mode === "discover" ? (p.reserve > 0 ? "Row five uses reserve #" + p.reserve + "." : p.reserve === 0 ? "A less frequent song was already shown." : "No eligible reserve in the first 100.") : "No further display change."}</p>
 ${tabs("round", ["Pick 1", "Pick 2", "Pick 3", "Pick 4", "Pick 5"], round)}
 <p>Winner · raw ${rank(a.before)}. ${contender ? "Best remaining pair for the traced song · " + rank(contender.i + 1) : "No remaining pair here contains this song in this gap."}</p>
 ${table(["Raw", "Pair", "Relevance", "Penalty", "Net"], [...tested.slice(0, 5), ...(contender && !tested.slice(0, 5).includes(contender) ? [contender] : [])].map(info))}`;
    }
    if (stage === 5) {
      const chain = [s.ends[0], ...r.pairs[s.row].songs, s.ends[1]];
      content = `<h2>Five ways across</h2><p>Choose a bridge to trace both middle picks. Each edge counts observed forward transitions. Zero means the connection is inferred.</p>
 ${p.final.map((x, i) => button("out", i, "0" + (i + 1) + " · " + pairText(x.ids) + "<small>Raw " + rank(x.before) + " → MMR " + rank(x.mmr) + "</small>", "record " + (i === s.row ? "selected" : ""))).join("")}
 <h3>Training transitions</h3><div class="path">${chain.map((x, i) => `<b>${esc(x.title)}</b>` + (i === 3 ? "" : `<span>→ ${r.pairs[s.row].counts[i]} →</span>`)).join("")}</div>`;
    }
    body.innerHTML =
      routeLine +
      shared +
      `<div class="split"><article>${content}</article>${facts}</div>
 ${button("map", 1, projection ? "Hide embedding map" : "Explore embedding map", "quiet")}<div id="projection"></div>
 ${section("Request timing · " + fixed(r.server_ms, 1) + " ms server time", `<div class="stats">${stat(r.cached ? "Cache lookup + context" : "Model build", fixed(r.compute_ms, 2) + " ms")}${stat("Verified replay", fixed(j.replay_ms, 2) + " ms")}${stat("Current handler work", fixed(r.server_ms, 2) + " ms")}</div><h3>${r.cached ? "Original build stages" : "Build stages"}</h3><small>Measured stages sum to ${fixed(stageTotal)} ms. Bars show each share of this sum.${r.cached ? " The current request reused this computation." : ""}</small>${timing}<p>Server time includes the worker and replay, before JSON encoding. Stage measurements belong to the original computation. The replay rechecks both lists and every displayed pair. The animation follows the completed result.</p>`, true)}`;
    $("labrow").onchange = (e) => select(+e.target.value);
    if ($("candidates")) {
      const candidates = () => {
        let list = rows
          .map((row, i) => ({ row, i }))
          .filter(
            ({ row: x }) =>
              (channel < 0 || x[1][channel]) &&
              (!filter ||
                j.songs[x[0]]
                  .slice(0, 2)
                  .join(" ")
                  .toLowerCase()
                  .includes(filter.toLowerCase())) &&
              {
                all: true,
                win: shown.includes(x[0]),
                out: !shown.includes(x[0]),
                cut: !(x[4] <= 100),
                kept: x[4] <= 100,
                overlap: x[1].filter(Boolean).length > 1,
              }[subset],
          );
        if (stage === 2)
          list.sort((a, b) => (a.row[4] ?? Infinity) - (b.row[4] ?? Infinity));
        else if (channel >= 0)
          list.sort((a, b) => a.row[1][channel] - b.row[1][channel]);
        $("candidates").innerHTML =
          table(
            [
              "Candidate",
              channel >= 0 ? "Channel" : "Sources",
              "Fusion",
              "Ranked",
              "Move",
            ],
            list
              .slice(page * 8, page * 8 + 8)
              .map(({ row: x, i }) => [
                button(
                  "trace",
                  x[0],
                  song(x[0]) + "<small>" + artist(x[0]) + "</small>",
                  x[0] === pick ? "selected" : "plain",
                ),
                channel >= 0
                  ? rank(x[1][channel])
                  : x[1].filter(Boolean).length,
                rank(i + 1),
                rank(x[4]),
                x[4] ? (i + 1 > x[4] ? "+" : "") + (i + 1 - x[4]) : "—",
              ]),
          ) +
          `<div class="tools"><small>${tidy(list.length)} songs · page ${page + 1}</small>${page ? button("more", -1, "Previous") : ""}${list.length > (page + 1) * 8 ? button("more", 1, "Next") : ""}</div>`;
      };
      $("needle").oninput = (e) => {
        filter = e.target.value;
        page = 0;
        candidates();
      };
      $("channel").onchange = (e) => {
        channel = +e.target.value;
        page = 0;
        candidates();
      };
      $("subset").onchange = (e) => {
        subset = e.target.value;
        page = 0;
        candidates();
      };
      candidates();
    }
    if (projection) map(j, rows, pick, goSong);
    if (stage === 4) {
      const detail = body.querySelector("article");
      const order = p.shortlist.findIndex((x) => x[gap] === pick);
      if (order >= 0) {
        const history = [];
        for (let i = 0; i < p.rounds.length; i++) {
          const step = p.rounds[i],
            cost = 0.25 * step.overlap[order];
          history.push([
            i + 1,
            fixed(p.relevance[order], 5),
            fixed(cost, 5),
            fixed(p.relevance[order] - cost, 5),
            step.before === order + 1 ? "Selected" : "Passed over",
          ]);
          if (step.before === order + 1) break;
        }
        detail.insertAdjacentHTML(
          "beforeend",
          section(
            "Follow the traced song’s best pair",
            "<p>Raw " +
              rank(order + 1) +
              " · " +
              pairText(p.shortlist[order]) +
              "</p>" +
              table(
                ["Pick", "Relevance", "Penalty", "Net", "Decision"],
                history,
              ),
          ),
        );
      }
    }
  }
  function map(j, rows, pick, goSong) {
    const pts = rows.map((r) => [r[0], ...j.songs[r[0]].slice(2)]),
      active = j.songs[pick];
    const max = Math.max(
      ...pts.flatMap((p) => p.slice(1).map(Math.abs)),
      0.0001,
    );
    const dist = (p) => (active[2] - p[1]) ** 2 + (active[3] - p[2]) ** 2;
    $("projection").innerHTML =
      `<div class="split"><svg class="map" viewBox="0 0 600 380" role="group" aria-label="Local principal component projection">${pts
        .sort((a, b) => dist(b) - dist(a))
        .map(
          ([id, x, y]) =>
            `<circle data-trace="${id}" cx="${300 + (x / max) * 180}" cy="${190 - (y / max) * 180}" r="${id === pick ? 7 : 3}" fill="${id === pick ? "var(--peach)" : "var(--lilac)"}"><title>${esc(j.songs[id][0])}</title></circle>`,
        )
        .join(
          "",
        )}</svg><article><h3>Nearby in two dimensions</h3><p>Principal component analysis of ${j.pca.dimensions}-dimensional item vectors across both gaps and endpoints retains ${pct(j.pca.variance.reduce((a, b) => a + b))} of local variance. This gap’s points and distances are approximate. Select one to inspect.</p><div class="tools">${pts
        .reverse()
        .filter((p) => p[0] !== pick)
        .slice(0, 5)
        .map((p) => goSong(p[0]))
        .join("")}</div></article></div>`;
  }
  const definitions = {
    precision10: [
      "Precision@10",
      "Hits ÷ (10 × positions). One correct fourth-place pick gives 0.10 for its gap. Useful for list efficiency. With one answer per gap it cannot exceed 0.10.",
    ],
    ndcg10: [
      "NDCG@10",
      "Mean of 1/log₂(1 + rank) for a hit by ten, zero otherwise. Fourth earns 0.431. Rewards visibility, but the one recorded song gets all the credit.",
    ],
    map10: [
      "MAP@10",
      "Average precision across positions. A fourth-place hit gives 1/4. One relevant item makes this equal to MRR here. It misses other good songs.",
    ],
    mrr10: [
      "MRR@10",
      "Mean reciprocal rank, zero for misses. A fourth-place hit gives 0.25. Rewards early retrieval but ignores later valid choices.",
    ],
    slot_hit10: [
      "Hit rate@10",
      "Positions with a hit ÷ all positions. One of two gives 50%. This equals slot recall here. The hits can appear on different rows.",
    ],
    artist_ild5: [
      "Artist diversity@5",
      "Mean 1 − intersection/union of artist sets over ten row pairs. One shared of three gives 2/3. Artist variety can change while tracks repeat.",
    ],
    novelty_bits10: [
      "Novelty in bits",
      "Mean −log₂(training share) in distinct columns. A 1/8 share earns 3 bits. Less popular does not guarantee a listener finds it new.",
    ],
    tail10: [
      "Tail share",
      "Fraction of exposures outside the 10,000 most supported tracks. Two of ten gives 20%. The popularity cutoff is a convention.",
    ],
    coverage10: [
      "Track coverage",
      "Unique displayed-column tracks ÷ catalogue size. 20 unique of 100 gives 20%. Breadth says nothing about how evenly they appear.",
    ],
    artist_gini10: [
      "Artist Gini",
      "Σᵢ(2i−n−1)xᵢ / (n Σᵢxᵢ) for sorted artist counts. Equal counts give 0. Higher means more exposure concentration. The artist universe matters.",
    ],
    exact5: [
      "Exact pair@5",
      "Fraction of queries with both correct songs in order on one row. One such query of ten gives 10%. Other enjoyable bridges get no credit.",
    ],
    displayed_distinct_tracks: [
      "Distinct tracks",
      "Average unique middle songs across five rows. Reusing one of ten once gives nine. Maximizing the count can displace exact matches.",
    ],
  };
  function evaluation() {
    const c = data.classroom,
      v = data.validation,
      l = data.later,
      i = data.internal,
      rt = data.runtime;
    let text = "";
    const labels = {
      A: "BM25 · title + artist",
      B: "BM25 · add album",
      C: "BM25 · add tags",
      D: "BM25 · weighted",
      ann: "OpenSearch HNSW",
      graph: "Neptune adjacency",
      "A+ann+graph": "BM25 + HNSW + graph",
    };
    if (panel === 0) {
      const list = Object.fromEntries(
        Object.keys(c.retrieval).map((k) => [k, labels[k] || k]),
      );
      const pair = [route, against].map((k) => c.retrieval[k]);
      const keys = ["10", "50", "100", "500"],
        f = c.funnel;
      text = `<h2>What survives a fixed budget?</h2><p>Classroom development · 450 queries, 900 positions, 64 unavailable. Same examples, separate implementations. Recall@K divides hits in the correct gap by all positions. At 100, one hit in two positions gives 50% even if no complete pair survives.</p>
 <div class="tools"><select aria-label="Retrieval A" id="route">${options(list, route)}</select><span>vs</span><select aria-label="Retrieval B" id="against">${options(list, against)}</select></div>
 ${recallCurve(pair, [list[route], list[against]], keys)}
 <div class="duo">${pair
   .map(
     (
       r,
       t,
     ) => `<article><h3>${esc(list[[route, against][t]])}</h3><small>${r.source} · Recall@K · scale 0–100%</small>${keys.map((k) => (r.cutoffs[k] ? bar("K = " + k, r.cutoffs[k].recall) : "<p>K = " + k + " unavailable</p>")).join("")}
 ${table(
   ["K", "Hits", "95% interval", "Joint", "Coverage"],
   keys
     .filter((k) => r.cutoffs[k])
     .map((k) => {
       const a = r.cutoffs[k];
       return [
         k,
         a.hits,
         ci(a.recall_ci95),
         a.joint_hits + "/450",
         pct(a.catalog_coverage),
       ];
     }),
 )}</article>`,
   )
   .join("")}</div>
 <h3>Why fusion can lose</h3><p>In the three-way classroom run, ${f.ann100} HNSW hits − ${f.lost_ann} displaced + ${f.gained_ann} rescued = ${f.kept100}. Each new vote competes for a place. ${f.kept100_joint} of 450 retained both answers, one in each pool. Joint retrieval is necessary for an exact pair and does not guarantee it.</p>`;
    } else if (panel === 1) {
      const list = Object.fromEntries(
          Object.keys(c.ranking).map((k) => [k, k]),
        ),
        group = [policy, compare],
        x = c.ranking;
      text = `<h2>Which rankings help on screen?</h2><p>Same 450 classroom queries. Ten distinct songs per column define rank metrics. A visible hit means at least one correct gap anywhere on five rows. One such playlist of ten gives 10%, even if the other gap misses.</p>
 <div class="tools"><select id="policy" aria-label="Ranker A">${options(list, policy)}</select> vs <select id="compare" aria-label="Ranker B">${options(list, compare)}</select><select id="metric" aria-label="Metric">${options(Object.fromEntries(Object.entries(definitions).map(([k, v]) => [k, v[0]])), metric)}</select></div>
 <article><h3>${definitions[metric][0]}</h3><p>${definitions[metric][1]}</p>
 ${group.map((k) => bar(k, x[k][metric], Math.max(...group.map((t) => x[t][metric]), 0.0001), (n) => fixed(n, 5) + ci(x[k][metric + "_ci95"], (a) => fixed(a, 4)))).join("")}
 <small>Bars scale to the larger value. Brackets give archived 95% intervals where available. No independent significance test is implied.</small></article>
 ${table(["Metric", ...group], [...Object.entries(definitions).map(([k, [label]]) => [label, ...group.map((t) => fixed(x[t][k], 5))]), ["Visible / 450", ...group.map((k) => x[k].display?.by_5 ?? "Unavailable")], ["Hits / 900", ...group.map((k) => x[k].hits10)]])}
 <p>Raw fusion found ${c.funnel.raw10} hits at ten. After basic pairing, the distinct-column count was ${x.stage1.hits10}. The blend reached ${x.blend.hits10}. Its paired NDCG gain over raw fusion was ${fixed(x.blend.raw_ndcg_delta_paired.mean, 5)}${ci(x.blend.raw_ndcg_delta_paired.ci95, (n) => fixed(n, 5))}.</p>`;
    } else if (panel === 2) {
      const m = v.all.metrics,
        a = l.metrics["100"].release,
        cold = data.cold;
      text = `<h2>Development and frozen results</h2><p>Development · ${tidy(v.all.playlists)} playlists across two samples. Resample ${tidy(v.all.clusters)} creator-name clusters to keep repeated creators together. Intervals apply to differences.</p>
 ${table(
   ["Measure", "Reference", "Wider search", "Change · 95%"],
   Object.entries(m).map(([k, x]) => [
     k,
     fixed(x.reference, 5),
     fixed(x.boost, 5),
     fixed(x.delta, 5) + ci(x.ci95, (n) => fixed(n, 5)),
   ]),
 )}
 <p>Visible playlists on the second 1,000 only · ${v.second.visible.reference.by_5} → ${v.second.visible.boost.by_5}. Difference ${pct(v.second.visible.effect.delta)}${ci(v.second.visible.effect.ci95)}. Visibility and retrieval answer different questions.</p>
 <h3>Frozen warm-v1 · later 1,000 playlists</h3><div class="stats">${stat("Recall@100", pct(a.recall))}${stat("Both retained", pct(a.joint))}${stat("Exact@5", pct(a.exact5))}</div>
 <p>199 of 2,000 positions, including 513 unavailable. The five displayed rows recovered zero exact pairs. This locked panel cannot be used to tune V2.</p>
 ${table(
   ["Signed measure", "Observed", "Goal", "Result"],
   l.goals.map((x) => [
     esc(x.metric),
     x.observed ? fixed(x.observed, 5) : "—",
     esc(x.direction) + " " + x.target,
     x.status,
   ]),
 )}
 <h3>Cold endpoints · separate audit</h3><p>With missing endpoint evidence, the richer route found ${cold.inputs.full.hits} of ${cold.inputs.positions} targets versus ${cold.inputs.known.hits} with the known endpoint alone. Change ${pct(cold.inputs.effect.mean)}${ci(cold.inputs.effect.ci95)}. A separate discovery check recovered ${cold.outputs.cold_hits} of ${cold.outputs.cold_available} available cold targets. Coverage does not ensure recall.</p>`;
    } else if (panel === 3) {
      const a = i.multimodal_minus_context,
        b = i.joint_decoder_minus_multimodal;
      text = `<h2>A wider pool still loses 990 targets</h2><p>EXP-123–125 · previously explored internal training split. 3,963 supervision playlists and ${tidy(i.queries)} later checks. All ${tidy(i.positions)} targets count, including ${i.positions - i.known} outside the prefix catalogue.</p>
 <article><h3>Candidate ceilings · before top 100</h3>${Object.entries(i.gates)
   .map(([k, x]) => bar(k, x.hits, i.positions, (x) => x + " / " + i.positions))
   .join("")}</article>
 ${table(
   ["Arm", "Recall@100", "Joint", "Visible", "Exact", "Artist ILD", "p95 ms"],
   ["context", "sequence", "multimodal", "joint_decoder"].map((k) => {
     const m = i[k];
     return [
       k,
       pct(m.recall) + " · " + m.known_hits,
       m.joint_count,
       m.visible,
       m.exact_count,
       fixed(m.artist_ild5),
       fixed(m.total_ms[1], 2),
     ];
   }),
 )}
 <p>Paired by 687 creator clusters. Multimodal minus context · ${pct(a.recall.delta)}${ci(a.recall.ci95)}. Exact pairs fell from five to zero. Joint decoding changed visible recovery by ${pct(b.visible.delta)}${ci(b.visible.ci95)}. Neither passed. A future release needs a fresh protocol and independent data.</p>`;
    } else {
      text = `<h2>Different clocks, different claims</h2><p>p95 is the 95th percentile of durations. At 100 observations, roughly five exceed it. Small samples make tail estimates unstable.</p>
 ${table(
   ["Archived operation", "p95 ms", "Scope"],
   [
     [
       "Original CPU retrieval",
       fixed(rt.cpu.original_retrieval[1], 2),
       "200 paired",
     ],
     [
       "Faster CPU retrieval",
       fixed(rt.cpu.partial_retrieval[1], 2),
       "same 200",
     ],
     ["Studio browser", fixed(rt.web.browser[1], 2), "20 extra builds"],
     ["Service replay", fixed(rt.profiles.local.p95, 2), "local"],
     [
       "Remote search",
       fixed(rt.profiles.search_and_snapshot.p95, 2),
       "local graph snapshot",
     ],
   ],
 )}
 <p>The replay process peaked at ${fixed(rt.peak_rss_bytes / 1e9, 2)} GB resident memory. RSS measures physical pages mapped into the process and includes its runtime. Current Lab timings appear under Journey. Full joint AWS serving remains unmeasured.</p>`;
    }
    body.innerHTML =
      '<p class="eyebrow">ARCHIVED RESULTS · NO LIVE LABELS</p>' +
      tabs(
        "panel",
        ["Retrieval", "Ranking", "Validation", "V2 training", "Runtime"],
        panel,
      ) +
      text;
    for (const [id, fn] of Object.entries({
      route: (x) => (route = x),
      against: (x) => (against = x),
      policy: (x) => (policy = x),
      compare: (x) => (compare = x),
      metric: (x) => (metric = x),
    }))
      if ($(id))
        $(id).onchange = (e) => {
          fn(e.target.value);
          evaluation();
          $(id).focus({ preventScroll: true });
        };
  }
  function experiments() {
    const labels = {
      "": "All topics",
      data: "Data preparation",
      embedding: "Representations",
      retrieval: "Retrieval",
      ranking: "Ranking",
      diversity: "Reranking",
      graph: "Graphs",
      audio: "Audio",
      lyric: "Lyrics",
      cold: "Cold start",
      deploy: "Deployment",
      speed: "Performance",
    };
    const filters = {
      data: /clean|preprocess|data|catalog|audit|identity|split/i,
      embedding: /svd|embed|vector|transformer|encoder|neural|mlp/i,
      retrieval: /recall|retriev|search|bm25|hnsw/i,
      ranking: /rank|blend|logistic|bpr|tree|boost/i,
      diversity: /mmr|divers|rerank|repetition|distinct|exposure/i,
      graph: /graph|walk|neptune|adjacen/i,
      audio: /audio|acoustic|tempo/i,
      lyric: /lyric/i,
      cold: /cold|unseen/i,
      deploy: /deploy|cloud|aws|service|endpoint|opensearch/i,
      speed: /speed|latency|p95|batch|cpu/i,
    };
    body.innerHTML = `<h2>Experiment notebook</h2><p>Archived registry · latest first. Topics match terms in each entry and can overlap. Open an experiment for the recorded outcome. Unresolved entries remain open.</p><div class="tools"><input id="searchExp" aria-label="Find experiment" placeholder="Method or EXP number" value="${esc(search)}"><select id="topics" aria-label="Research topic">${options(labels, group)}</select></div><div id="notebook"></div>`;
    const draw = () => {
      const rows = data.registry
        .filter((x) => {
          const text = [
            ...Object.values(x),
            ...(questions[Number(x.id.split("-")[1])] || []),
          ].join(" ");
          return (
            (!group || filters[group].test(text)) &&
            (/^EXP-[0-9]{3}$/i.test(search.trim())
              ? x.id === search.trim().toUpperCase()
              : text.toLowerCase().includes(search.toLowerCase()))
          );
        })
        .reverse();
      $("notebook").innerHTML =
        "<p>" +
        rows.length +
        " records</p>" +
        rows
          .map((x) => section(esc(x.id + " · " + x.experiment), study(x)))
          .join("");
    };
    $("searchExp").oninput = (e) => {
      search = e.target.value;
      draw();
    };
    $("topics").onchange = (e) => {
      group = e.target.value;
      draw();
    };
    draw();
  }
  function architecture() {
    const {
      history: h,
      playlists: x,
      graph: g,
      catalog: c,
      search: a,
    } = data.pipeline;
    const steps = [
      [
        "Ingest",
        "Offline",
        `Art of the Mix contains ${tidy(h.positions)} positions. ${tidy(h.matched)} matched. MSD supplies metadata, Last.fm supplies tags, and the research branch uses academic lyric vectors. Raw files stay private.`,
      ],
      [
        "Transform",
        "Offline",
        `Chronology · ${Object.values(x).map(tidy).join(" / ")} playlists. Matching four adjacent identified songs gives ${tidy(h.valid_windows)} windows and ${tidy(h.unique_windows)} distinct windows. ${tidy(c.strict)} strict metadata matches, ${tidy(c.positive_tags)} with positive tags in the warm vocabulary.`,
      ],
      [
        "Train & bind",
        "Offline",
        "Fit behavior features on prior data. Save the encoder, projections, graph and rankers. Check the release manifest and 15 frozen source hashes before loading. Keep V2 training trials separate.",
      ],
      [
        "Serve",
        "Local now",
        "Browser → same-origin loopback API → one bounded inference worker → five checked rows. Balanced uses exact neural retrieval and local adjacency. Wider search adds six other lists and a tree. A replay verifies the response before showing a trace.",
      ],
      [
        "OpenSearch",
        "AWS archive",
        `${tidy(a.count)} documents, ${tidy(a.vector_flags)} vector flags. BM25 searched fields and HNSW approximated inner-product neighbors. The service run is historical. No connection from this app.`,
      ],
      [
        "Neptune",
        "AWS archive",
        `${tidy(g.vertices)} vertices and ${tidy(g.edges)} edges. ${g.matched} adjacency lists agreed with the reference. Matching list order verifies implementation, not recommendation quality.`,
      ],
      [
        "Reliability",
        "Local now",
        "Process-local computation cache, request timing and a two-second worker deadline. Busy workers return labelled popular picks. No listener telemetry, private request logs or automatic uploads. Use the separate Studio if the viewer fails.",
      ],
      [
        "Joint host",
        "Proposed",
        "Private API service with least-privilege access to both indexes, versioned artifacts, shadow comparisons, latency and error alarms, exposure checks and rollback. Require rights, an approved network, budget, expiry and cleanup inventory before provisioning.",
      ],
    ];
    body.innerHTML = `<h2>What runs where?</h2><div class="system">${steps.map(([name, status], i) => button("node", i, `<small>${status}</small>${name}`, i === node ? "selected" : "")).join("")}</div><article><div class="eyebrow">${steps[node][1]}</div><h2>${steps[node][0]}</h2><p>${steps[node][2]}</p></article><p>The public editor runs a separate browser-only scorer over 72 examples. It has no route to the private service.</p>`;
  }
  head.addEventListener("click", (e) => {
    const d = e.target.closest("button")?.dataset;
    if (d && "view" in d) {
      tab = +d.view;
      render();
    }
  });
  body.addEventListener("click", (e) => {
    const d = e.target.closest("button,circle")?.dataset;
    if (!d) return;
    if ("go" in d) return;
    if ("run" in d) return build();
    if ("out" in d) {
      select(+d.out);
      stage = 5;
    }
    if ("again" in d) fail = false;
    if ("gap" in d) {
      gap = +d.gap;
      pick = null;
      page = 0;
      filter = "";
      subset = "all";
    }
    if ("stage" in d) {
      stage = +d.stage;
      page = 0;
    }
    if ("more" in d) page += +d.more;
    if ("trace" in d) pick = +d.trace;
    if ("pairtrace" in d) {
      [gap, pick] = d.pairtrace.split("-").map(Number);
      page = 0;
      subset = "all";
      filter = "";
      channel = -1;
    }
    if ("round" in d) round = +d.round;
    if ("example" in d) {
      const j = s.result.journey;
      pick =
        d.example === "win"
          ? j.pairing.final[s.row].ids[gap]
          : (j.slots[gap].rows.find((x) => !(x[4] <= 100))?.[0] ?? null);
    }
    if ("map" in d) projection = !projection;
    if ("panel" in d) panel = +d.panel;
    if ("v2" in d) {
      tab = 1;
      panel = 3;
    }
    if ("node" in d) node = +d.node;
    const open = [...body.querySelectorAll("details[open] summary")].map(
      (x) => x.textContent,
    );
    render();
    body.querySelectorAll("summary").forEach((x) => {
      if (open.includes(x.textContent)) x.parentElement.open = true;
    });
    if (
      ("trace" in d || "pairtrace" in d) &&
      matchMedia("(max-width:820px)").matches
    )
      body.querySelector(".inspect")?.scrollIntoView({ block: "start" });
    if ("map" in d && projection)
      $("projection").scrollIntoView({ block: "nearest" });
  });
  return render;
}

// Archived comparisons retain their own denominators. Never infer an outcome for a plan.
const questions = {
  47: [
    "Where can a model actually learn transitions?",
    "Count support in intact sequences. Compare adjacency with membership before treating a playlist as an ordered training example.",
    "Keep the catalogue broad and evaluate missing targets explicitly. Most of the longest tail lacks a complete window.",
  ],
  62: [
    "Can activity near the cutoff track changing taste?",
    "Hold the training prefix fixed and compare recent windows and decay with the full eligible history.",
    "Time is a source of distribution shift. Keep later interactions out of feature fitting.",
  ],
  78: [
    "Do graph reads preserve direction?",
    "Check scoped Neptune adjacency against the local reference including order and weights.",
    "Parity supports the implementation. Ranking still needs a separate test.",
  ],
  79: [
    "Do lexical and graph votes help HNSW?",
    "Keep 100 slots, merge the three rankings with reciprocal ranks, and count rescues and losses.",
    "On 900 positions, 112 vector hits became 107 after 38 losses and 33 rescues. A new channel consumes a scarce place.",
  ],
  80: [
    "Is behavioral complexity worth it?",
    "Include training popularity, Cornac factorization and metadata controls on the same 450 queries.",
    "The simple popularity order is a useful baseline. It reached 63 hits at 100 against ten for the SVD control.",
  ],
  81: [
    "Can ranking help without a new retrieval pool?",
    "Score 90,000 fixed entries. Compare raw retrieval, basic pairing, pairwise factors and a normalized blend.",
    "The blend gave 41 hits at ten versus 29 after basic pairing. Its NDCG gain over raw fusion is uncertain.",
  ],
  82: [
    "Could a fitted linear combination beat manual weights?",
    "Fit a logistic stack on earlier supervision and compare it with the blend on the same classroom entries.",
    "Forty hits at ten versus 41 for the blend. Retain the inspectable blend.",
  ],
  83: [
    "Can the service respond to sparse input and meet its deadline?",
    "Measure local metadata requests and a separate remote-search profile with a local graph snapshot.",
    "Retain a labelled fallback and avoid relying on live service latency in the presentation.",
  ],
  84: [
    "Does a wider search help at a fixed cutoff?",
    "Train a histogram tree on earlier retrieved examples. Compare eight sources with the frozen reference using equal final budgets.",
    "The gain replicated on two samples. Keep Wider search optional because complete pairs remain rare.",
  ],
  85: [
    "Can a less frequent recording get a chance?",
    "Compare the normal list with a rule changing only the last pair when an eligible alternative exists.",
    "The reserve increased exposure. It cannot promise an improvement in historical accuracy.",
  ],
  94: [
    "Are changes just negative-sampling noise?",
    "Share negative draws across competing fits and check an ensemble rather than picking the best run.",
    "The averaged ranking gain was unsupported. Keep the simpler comparison.",
  ],
  97: [
    "Do people prefer the choices?",
    "Prepare a blinded comparison with separate consent, assignment and feedback.",
    "No participants or preference estimate. Preparation is not an outcome.",
  ],
  110: [
    "Can we introduce a cold recording without a disruptive jump?",
    "Replace a repeated fifth-slot choice using a cold candidate. Compare acoustic gaps with endpoint-only selection.",
    "Exposure changed, but no correct cold target was recovered. Loudness alone cannot establish preference.",
  ],
  111: [
    "What actually reached a listener?",
    "Follow the historical answer from the same classroom lists into the five visible rows.",
    "Basic pairs showed a correct slot on 17 playlists. Blend plus MMR reached 18 of 450. Neither recovered an exact pair.",
  ],
  112: [
    "Why did fusion lose vector hits?",
    "Compare the original HNSW hits with the fused survivors and inspect support from the other two channels.",
    "All 38 displaced vector hits lacked support from the other lists. Multiple votes can crowd out useful specialists.",
  ],
  114: [
    "Can word counts improve early placement?",
    "Add prefix-fitted TF-IDF and 64-dimensional lyric cosines to a matched control. Preserve missing coverage.",
    "One fewer hit at 100 and six more at ten. The interval for NDCG gain crosses zero.",
  ],
  115: [
    "Can playlist diffusion connect sparse tracks?",
    "Explore two rounds of shared membership, with and without word counts, on the earlier training check.",
    "Together, hits rose from 437 to 455 at 100 but fell from 111 to 103 at ten. The gate failed.",
  ],
  116: [
    "Can a stronger tree reorder the classroom lists?",
    "Transfer the learned scorer only where its inputs exist and keep unsupported entries in place.",
    "The mismatch between candidate distributions limits transfer. A good new pool does not guarantee a good reranker.",
  ],
  117: [
    "Would optimizing the whole candidate list help?",
    "Normalize over natural competitors, mask padding and compare a three-seed ensemble with a restricted tree.",
    "More recall failed to translate into higher NDCG. Never pick a seed from the check results.",
  ],
  119: [
    "Can we remove repeats without losing good pairs?",
    "Keep the first pair and recombine the distinct top tens for later alternatives.",
    "Offer as an explicit editing choice. The visibility gain came with an exact-pair cost.",
  ],
  122: [
    "Can we sort less and preserve the same winners?",
    "Evaluate the complete score vector, select at the boundary and test stable ties on 200 paired builds.",
    "All outputs matched. Adopt the local optimization without making a new accuracy claim.",
  ],
  123: [
    "Where are the missing transitions?",
    "Add recent directional evidence and two-sided artist backoff. Fit matched trees with 80 and 105 features on identical candidate pools.",
    "Sequence gained 12 positions but lost three exact matches. The pool before the budget is only a ceiling.",
  ],
  124: [
    "Do lyrics and acoustic features add enough signal?",
    "Use a 121-feature tree with explicit missingness. Compare against the 80-feature context arm on the same 2,644 positions.",
    "The primary difference missed one percentage point and its interval includes zero. Leave the release unchanged.",
  ],
  125: [
    "Can the middle link rescue whole pairs?",
    "Hold the two multimodal pools fixed. Reward adjacency and playlist overlap between the middle songs before artist diversity.",
    "Visibility improved by four playlists but the interval crosses zero. Exact recovery stayed at zero.",
  ],
};
function study(row) {
  const id = Number(row.id.split("-")[1]),
    q = questions[id];
  return (
    (q ? `<h3>${esc(q[0])}</h3><p>${esc(q[1])}</p>` : "") +
    `<b>${esc(row.status)}</b><p>${esc(row.evidence_or_next_step)}</p>` +
    (q ? `<p class="accent">${esc(q[2])}</p>` : "") +
    (id >= 123 ? button("v2", 1, "Compare the four arms") : "")
  );
}
function recallCurve(pair, labels, keys) {
  const max = Math.max(
    0.1,
    Math.ceil(
      Math.max(
        ...pair.flatMap((r) => Object.values(r.cutoffs).map((x) => x.recall)),
      ) * 10,
    ) / 10,
  );
  const y = (v) => 166 - (v / max) * 140,
    x = (k) => 68 + 160 * k;
  const grid = Array.from({ length: 5 }, (_, i) => (max * i) / 4)
    .map(
      (v) =>
        `<text x="50" y="${y(v) + 4}" text-anchor="end">${fixed(v * 100, 1)}%</text><path d="M60 ${y(v)} H565" stroke="#514b61"/>`,
    )
    .join("");
  const lines = pair
    .map((r, t) => {
      const points = keys.map((k, i) =>
        r.cutoffs[k] ? [x(i), y(r.cutoffs[k].recall), k] : null,
      );
      const color = t ? "var(--peach)" : "var(--lilac)";
      return points
        .map((p, i) => {
          if (!p) return "";
          const prev = points[i - 1];
          return (
            (prev
              ? `<path d="M${prev[0]} ${prev[1]} L${p[0]} ${p[1]}" stroke="${color}" stroke-width="3" ${t ? 'stroke-dasharray="7 5"' : ""}/>`
              : "") +
            `<circle cx="${p[0]}" cy="${p[1]}" fill="${color}" r="${t ? 4 : 6}"><title>${esc(labels[t])} at ${p[2]} · ${pct(r.cutoffs[p[2]].recall)}</title></circle>`
          );
        })
        .join("");
    })
    .join("");
  return `<div class="curve"><svg viewBox="0 0 588 202" role="img" aria-label="Position recall at the four measured cutoffs. Exact values follow in the tables.">${grid}${lines}${keys.map((k, i) => `<text x="${x(i)}" y="190" text-anchor="middle">K = ${k}</text>`).join("")}</svg>
 <div><h3>Position recall by cutoff</h3><p class="accent">━ &nbsp; ${esc(labels[0])}</p><p style="color:var(--peach)">┄ &nbsp; ${esc(labels[1])}</p><small>Equally spaced cutoffs. Lines connect adjacent archived measurements only.</small></div></div>`;
}
