"use strict";

const $ = (id) => document.getElementById(id);
const fields = [$("start"), $("end")];
const modes = [...document.querySelectorAll("[data-mode]")];
const tabs = [...document.querySelectorAll("nav a")];
const key = "pb.saved.v1";
const presets = ["ambient, piano", "indie, rock"];
const modelHints = {
  blend: "Neural matches, playlist patterns and artist variety.",
  boost: "Experimental · searches eight sources for each gap.",
  discover: "Experimental · looks for a less familiar fifth option.",
  distinct: "Keep the first Deep search pair and try ten different songs.",
  tags: "Use up to six comma-separated tags per side. Try jazz, folk or rock.",
  popular: "Five pairs chosen by training playlist counts. No inputs required.",
};
const routeText = {
  blend: "Balanced · local neural search, directed transitions and five scoring signals.",
  boost: "Deep search · eight local sources, a trained tree ensemble and artist variety.",
  discover: "More discovery · deep search with an optional change to the last pair.",
  distinct: "No repeats · ten different songs from Deep search. This can break up good pairs.",
  tags: "Based on catalog tags and training popularity. No listening history used.",
  popular: "Popular picks from training playlists. No personal history used.",
};
let mode = "songs",
  preset,
  selected = [null, null],
  token = 0,
  result,
  ends = [],
  current,
  number = 0,
  name = "",
  custom = false;
let events = [],
  series = 0,
  delay,
  saved = [],
  writable = true,
  recording = false;
let inEditor = [],
  editingSaved = null,
  extraTimer,
  extraToken = 0;
const topics = [...$("topics").querySelectorAll("button")];
const lookup = fields.map(() => ({ seq: 0, rows: [], active: -1, timer: 0 }));

function node(kind, text, cls) {
  const el = document.createElement(kind);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function button(text, action, style = "outline") {
  const el = node("button", text, style);
  el.type = "button";
  el.onclick = action;
  return el;
}
function notify(message) {
  clearTimeout(delay);
  $("toast").textContent = message;
  $("toast").hidden = false;
  delay = setTimeout(() => ($("toast").hidden = true), 3500);
}
function warn(message = "") {
  $("error").textContent = message;
  $("error").hidden = !message;
}
function live(ok) {
  $("health").className = ok ? "status online" : "status";
  $("health").textContent = ok ? "Local catalog" : "Check connection";
}
async function api(path, data) {
  const options = { signal: AbortSignal.timeout(4000) };
  if (data)
    Object.assign(options, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
  const response = await fetch("/v1/" + path, options);
  if (!response.ok) throw new Error(response.status);
  const out = await response.json();
  if (out.version !== "studio/1") throw new Error("version");
  return out;
}
function log(event, detail = {}) {
  if (!recording || !$("logging").checked) return;
  events.push({ event, at: new Date().toISOString(), request: series, client: "studio/1", ...detail });
  if (events.length > 500) events.shift();
}
function activity() {
  $("eventSummary").textContent = events.length + " of up to 500 local events";
  $("eventExport").disabled = !events.length;
}
$("privacy").onclick = () => {
  activity();
  $("activity").showModal();
};
$("logging").checked = false;
$("logging").onchange = () => {
  recording = false;
  events = [];
  activity();
};
$("eventExport").onclick = () =>
  download("activity.jsonl", events.map((x) => JSON.stringify(x)).join("\n") + "\n");
document.querySelectorAll(".close").forEach((b) => (b.onclick = () => b.closest("dialog").close()));

function label(song) {
  return song.title + " — " + song.artist;
}
function describe(song) {
  const el = node("span");
  el.append(node("strong", song.title), node("small", song.artist));
  el.title = label(song);
  return el;
}
function lineup(songs) {
  const el = $("lineup");
  el.replaceChildren();
  songs.forEach((s, i) => {
    const track = node("div", undefined, "song");
    track.setAttribute("aria-label", "Track " + (i + 1) + ". " + label(s));
    track.append(node("span", undefined, "art a" + (s.id % 7)), describe(s));
    el.append(track);
  });
}
function hideMatches(i) {
  const l = lookup[i];
  clearTimeout(l.timer);
  l.seq++;
  l.active = -1;
  l.rows = [];
  $("list" + i).hidden = true;
  fields[i].setAttribute("aria-expanded", "false");
  fields[i].removeAttribute("aria-activedescendant");
}
function clearResult() {
  token++;
  result = null;
  current = null;
  $("results").removeAttribute("data-request");
  $("results").hidden = true;
  $("progress").textContent = "";
  $("make").disabled = false;
  $("reasons").hidden = true;
  $("reasons").replaceChildren();
  $("explain").setAttribute("aria-expanded", "false");
  $("explain").textContent = "Why these songs? ＋";
  $("sleeveStart").textContent = "Playlist";
  $("sleeveEnd").textContent = "Bridge";
  $("issue").textContent = "VOL. 01";
  warn();
}
function selectSong(i, s) {
  selected[i] = s;
  fields[i].value = label(s);
  hideMatches(i);
  clearResult();
}
function matches(i) {
  clearResult();
  hideMatches(i);
  selected[i] = null;
  const l = lookup[i],
    input = fields[i],
    q = input.value.trim(),
    list = $("list" + i);
  if (mode !== "songs" || q.length < 2) return;
  const expected = l.seq;
  l.timer = setTimeout(async () => {
    try {
      const response = await api("search", { q });
      if (l.seq !== expected || document.activeElement !== input) return;
      live(true);
      list.replaceChildren();
      l.rows = response.matches;
      if (!l.rows.length)
        list.append(node("p", "No match. Try fewer words or switch to moods & genres."));
      l.rows.forEach((s, j) => {
        const option = node("div");
        option.setAttribute("role", "option");
        option.id = "match-" + i + "-" + j;
        option.setAttribute("aria-selected", "false");
        option.append(
          node("strong", s.title),
          node("span", [s.artist, s.album, s.year].filter(Boolean).join(" · ")),
        );
        option.onmousedown = (e) => e.preventDefault();
        option.onclick = () => selectSong(i, s);
        list.append(option);
      });
      list.hidden = false;
      input.setAttribute("aria-expanded", "true");
    } catch {
      if (l.seq === expected) {
        live(false);
        warn("Search is unavailable. Check the local service and try again.");
      }
    }
  }, 110);
}
fields.forEach((input, i) => {
  input.oninput = () => matches(i);
  input.onfocus = () => {
    if (mode === "songs") {
      if (selected[i]) input.select();
      else if (input.value.trim().length >= 2) matches(i);
    }
  };
  input.onblur = () => {
    if (!document.activeElement?.closest?.(".matches")) hideMatches(i);
  };
  input.onkeydown = (e) => {
    const l = lookup[i];
    if (e.key === "Escape") {
      hideMatches(i);
      return;
    }
    if (!l.rows.length) return;
    if (e.key === "Enter" && l.active >= 0) {
      e.preventDefault();
      selectSong(i, l.rows[l.active]);
      return;
    }
    if (!["ArrowDown", "ArrowUp"].includes(e.key)) return;
    e.preventDefault();
    l.active =
      l.active < 0 && e.key === "ArrowUp"
        ? l.rows.length - 1
        : (l.active + (e.key === "ArrowDown" ? 1 : -1) + l.rows.length) % l.rows.length;
    [...$("list" + i).children].forEach((el, j) => {
      el.setAttribute("aria-selected", String(j === l.active));
      if (j === l.active) {
        input.setAttribute("aria-activedescendant", el.id);
        el.scrollIntoView({ block: "nearest" });
      }
    });
  };
});
document.querySelectorAll("[data-clear]").forEach(
  (b) =>
    (b.onclick = () => {
      const i = Number(b.dataset.clear);
      fields[i].value = "";
      matches(i);
      fields[i].focus();
    }),
);
$("swap").onclick = () => {
  clearResult();
  selected.reverse();
  const values = fields.map((f) => f.value).reverse();
  fields.forEach((f, i) => {
    hideMatches(i);
    f.value = values[i];
  });
};
function style() {
  return mode === "songs" ? $("policy").value : mode;
}
function setMode(next) {
  clearResult();
  mode = next;
  modes.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
  $("endpoints").hidden = mode === "popular";
  $("policy").hidden = mode !== "songs";
  $("intro").textContent =
    mode === "songs"
      ? "Choose a first and last track. Get five ways to connect them."
      : mode === "tags"
        ? "Set two moods. Find songs that connect them without a listening history."
        : "Explore the songs most often picked by playlist creators.";
  $("hint").textContent = modelHints[style()];
  selected = mode === "songs" && preset ? [...preset] : [null, null];
  fields.forEach((f, i) => {
    hideMatches(i);
    f.value = mode === "tags" ? presets[i] : selected[i] ? label(selected[i]) : "";
    f.placeholder = mode === "tags" ? "Mood or genre" : "Title or artist";
    f.setAttribute("aria-autocomplete", mode === "tags" ? "none" : "list");
  });
}
modes.forEach(
  (b) =>
    (b.onclick = () => {
      if (b.dataset.mode !== mode) setMode(b.dataset.mode);
    }),
);
$("policy").onchange = () => {
  clearResult();
  $("hint").textContent = modelHints[style()];
};
$("reset").onclick = () => {
  if (!preset) {
    start();
    return;
  }
  $("policy").value = "blend";
  setMode("songs");
  build();
};

async function build(reveal = false) {
  clearResult();
  fields.forEach((_, i) => hideMatches(i));
  if (mode === "songs" && selected.some((s) => !s))
    return warn("Choose both songs from the search results. Use two or more letters.");
  const inputs =
    mode === "songs"
      ? selected.map((s) => s.id)
      : mode === "tags"
        ? fields.map((f) => f.value.trim())
        : [];
  if (mode !== "popular" && (inputs.includes("") || inputs[0] === inputs[1]))
    return warn("Choose two different starting and ending points.");
  if (mode === "tags" && inputs.some((x) => x.split(",").length > 6))
    return warn("Use six tags or fewer per side.");
  const id = token,
    requestMode = style(),
    before = performance.now();
  series++;
  recording = $("logging").checked;
  $("progress").textContent = "Finding five pairs…";
  $("make").disabled = true;
  try {
    const response = await api("build", { mode: requestMode, ends: inputs });
    if (token !== id) return;
    live(true);
    if (response.route === "empty") {
      log("empty", { requested: requestMode });
      return warn(
        "Choose two different sets of known tags. Try ambient, piano on one side and indie, rock on the other.",
      );
    }
    if (response.pairs.length !== 5 || (response.route !== requestMode && !response.fallback))
      throw new Error("incomplete");
    result = response;
    ends = mode === "songs" ? [...selected] : [];
    $("results").hidden = false;
    const route = result.fallback
      ? "The ranker is busy. These are popular picks. Try again for a tailored mix."
      : routeText[result.route];
    $("route").textContent =
      route +
      (result.matched
        ? " Matched " + result.matched.map((side) => side.join(", ")).join(" → ") + "."
        : "");
    const shared = response.shared_playlists;
    $("history").textContent = shared
      ? "Your first and last songs appeared together in " +
        shared +
        " training playlist" +
        (shared === 1 ? "" : "s") +
        ". They may have been far apart."
      : "Your first and last songs never appeared together in training. Try a different pair or edit either pick.";
    $("variety").textContent =
      new Set(response.pairs.flatMap((row) => row.songs.map((s) => s.id))).size +
      " different songs across five pairs";
    $("options").replaceChildren();
    result.pairs.forEach((p, j) => {
      const el = button(
        "",
        () => {
          choose(j);
          if ($("lineup").getBoundingClientRect().top < 0)
            $("results").scrollIntoView({ block: "start" });
          log("choice", { route: result.route, position: j + 1 });
        },
        "option",
      );
      el.append(
        node("span", String(j + 1).padStart(2, "0"), "number"),
        describe(p.songs[0]),
        node("span", "→", "arrow"),
        describe(p.songs[1]),
        node("span", "", "choice"),
      );
      $("options").append(el);
    });
    choose(0);
    const elapsed = performance.now() - before;
    $("timing").textContent = Math.ceil(elapsed) + " ms to update" + (result.cached ? " · cached" : "");
    const notes = [
      "Local CPU · " +
        result.server_ms.toFixed(2) +
        " ms server time. Browser update includes the request and page changes before paint.",
    ];
    if (result.cached) notes.push("Reused the previous result for this exact model and song order.");
    else if (result.stages) {
      const stageNames = {
        retrieval_ms: "Search",
        feature_ms: "Features",
        ranking_ms: "Ranking",
        display_ms: "Pair selection and evidence",
        search_and_features: "Search and features",
        ranking: "Ranking",
        pairing: "Pairing",
        explanation: "Explanation",
        tag_search_and_pairing: "Tag search and pairing",
      };
      notes.push(
        Object.entries(result.stages)
          .map(([key, value]) => stageNames[key] + " " + value.toFixed(2) + " ms")
          .join(" · "),
      );
    }
    if (result.sizes)
      notes.push(
        "Considered " +
          result.sizes.join(" and ") +
          " distinct songs for the two gaps. Kept 100 per gap.",
      );
    if (result.route === "distinct")
      notes.push(
        "Kept the first pair. For every later row we took the earliest unused songs from each side’s ten highest distinct choices. No extra search.",
      );
    if (result.route === "discover")
      notes.push(
        result.reserve > 0
          ? "Moved pair " + result.reserve + " into fifth place to include a less common song."
          : result.reserve === 0
            ? "The first five already include a less common song."
            : "No less common song appeared in the first 100 pairs.",
      );
    notes.push("All graph counts are from the training snapshot. This request did not call AWS.");
    $("trace").replaceChildren(...notes.map((x) => node("p", x)));
    $("results").dataset.request = String(series);
    if (reveal && $("results").getBoundingClientRect().top > innerHeight * 0.48) {
      $("results").scrollIntoView({ block: "start" });
    }
    log("impression", {
      route: response.route,
      requested: requestMode,
      positions: 5,
      server_ms: result.server_ms,
      client_ms: Math.round(elapsed),
      cached: !!result.cached,
      fallback: !!result.fallback,
    });
  } catch (e) {
    if (token !== id) return;
    $("results").hidden = true;
    result = null;
    if (e.message === "400") warn("Use different inputs and up to six tags per side.");
    else {
      live(false);
      warn(
        "Couldn’t build a verified mix. Check the local service and try again. Your saved mixes are still available.",
      );
    }
    log("failure", { requested: requestMode });
  } finally {
    if (token === id) {
      $("make").disabled = false;
      $("progress").textContent = "";
    }
  }
}
$("builder").onsubmit = (e) => {
  e.preventDefault();
  build(true);
};

function choose(j) {
  number = j;
  custom = false;
  name = "";
  current = result.pairs[j].songs;
  draw();
}
function allTracks() {
  return ends.length ? [ends[0], ...current, ends[1]] : current;
}
function title() {
  return name || allTracks()[0].artist + " → " + allTracks().at(-1).artist;
}
function draw() {
  lineup(allTracks());
  $("sleeveStart").textContent = allTracks()[0].artist;
  $("sleeveEnd").textContent = allTracks().at(-1).artist;
  $("issue").textContent = custom ? "CUSTOM" : "VOL. 0" + (number + 1);
  $("resultTitle").textContent =
    name ||
    (custom
      ? "Your custom mix"
      : (ends.length ? "Your bridge" : "Your pair") + " · " + (number + 1) + " of 5");
  [...$("options").children].forEach((b, i) => {
    const on = !custom && number === i;
    b.setAttribute("aria-pressed", String(on));
    b.lastChild.textContent = on ? "✓" : "";
  });
  $("explain").hidden = custom;
  $("route").hidden = custom;
  $("history").hidden = custom || !Number.isInteger(result.shared_playlists);
  $("timing").hidden = custom;
  $("trace").parentElement.hidden = custom;
  $("reasons").replaceChildren();
  if (custom) {
    $("reasons").hidden = true;
    $("explain").setAttribute("aria-expanded", "false");
    $("explain").textContent = "Why these songs? ＋";
  } else explain();
  updateSave();
}
function explain() {
  const pair = result.pairs[number],
    facts = node("div", undefined, "facts");
  pair.facts.forEach((fact, j) => {
    const part = node("div");
    part.append(node("div", current[j].title, "factTitle"), node("p", fact.reason));
    if (fact.sources)
      part.append(
        node(
          "p",
          "Found through " +
            fact.sources.join(", ") +
            ". " +
            (fact.tail ? "Outside the 10,000 most common tracks." : ""),
        ),
      );
    if (fact.rank) part.append(node("p", "The rank is for this song in its own gap, before pairing."));
    if (fact.ranks)
      part.append(
        node(
          "p",
          Object.entries(fact.ranks)
            .map(
              ([k, v]) =>
                k.replace("NEXT_TRACK", "Next track").replace("Exact MLP", "Neural search") + " #" + v,
            )
            .join(" · "),
        ),
      );
    if (fact.parts && fact.score > 0) {
      part.append(
        node("p", "Relative score " + fact.score.toFixed(3) + ". Compare scores within this gap only."),
      );
      const bar = node("div", undefined, "bar"),
        legend = node("div", undefined, "legend");
      part.append(bar, legend);
      const names = ["Neural", "Creators", "Tags", "BPR", "Initial rank"];
      fact.parts.forEach((v, i) => {
        const ratio = (100 * v) / fact.score,
          block = node("span"),
          key = node("span");
        block.style.width = ratio + "%";
        bar.append(block);
        key.append(node("i"), document.createTextNode(names[i] + " " + ratio.toFixed(1) + "%"));
        legend.append(key);
      });
      part.append(
        node(
          "p",
          "Each share shows how much one signal added to the score. BPR learns which songs belong together from playlist choices.",
        ),
      );
    }
    facts.append(part);
  });
  const graph = node("div", undefined, "graph");
  graph.append(node("strong", "Transitions in training playlists"));
  const tracks = allTracks();
  tracks.slice(1).forEach((s, i) => {
    const count = pair.counts[ends.length ? i : 1];
    graph.append(
      node(
        "p",
        tracks[i].title +
          " → " +
          s.title +
          " · " +
          (count === null
            ? "unavailable"
            : count === 0
              ? "no recorded link"
              : count + " recorded transition" + (count === 1 ? "" : "s")),
      ),
    );
  });
  graph.append(node("p", "Each link is counted separately. The entire sequence may be new."));
  $("reasons").append(facts, graph);
  $("reasons")
    .querySelectorAll(".factTitle")
    .forEach((t) => {
      const colors = t.parentElement.querySelectorAll(".bar span");
      t.parentElement
        .querySelectorAll(".legend i")
        .forEach((dot, j) => (dot.style.backgroundColor = getComputedStyle(colors[j]).backgroundColor));
    });
}
$("explain").onclick = () => {
  const open = $("reasons").hidden;
  $("reasons").hidden = !open;
  $("explain").setAttribute("aria-expanded", String(open));
  $("explain").textContent = "Why these songs? " + (open ? "−" : "＋");
  if (open) log("explanation", { route: result.route, position: number + 1 });
};
function choices() {
  return [...new Map(result.pairs.flatMap((p) => p.songs).map((s) => [s.id, s])).values()];
}
function populatePicks(ids) {
  [$("pickA"), $("pickB")].forEach((field, i) => {
    field.replaceChildren(...inEditor.map((s) => new Option(label(s), s.id)));
    field.value = ids[i];
  });
}
function openEditor(stored = null) {
  editingSaved = stored;
  const middle = stored
    ? stored.tracks.length === 4
      ? stored.tracks.slice(1, 3)
      : stored.tracks
    : current;
  inEditor = stored ? [...middle] : choices();
  $("editorError").textContent = "";
  $("editIntro").textContent = stored
    ? "Change the name or either pick. The first and last songs of a four-song mix stay in place."
    : "Combine different suggestions or add a song. A custom mix has no model score.";
  $("apply").textContent = stored ? "Save changes" : "Apply changes";
  $("mixName").value = (stored ? stored.title : title()).slice(0, 80);
  $("extraTracks").open = false;
  $("extraQuery").value = "";
  $("extras").replaceChildren();
  populatePicks(middle.map((s) => s.id));
  $("editor").showModal();
}
$("edit").onclick = () => openEditor();
$("editor").onclose = () => {
  extraToken++;
  clearTimeout(extraTimer);
  editingSaved = null;
};
$("extraQuery").onkeydown = (e) => {
  if (e.key === "Enter") e.preventDefault();
};
$("extraQuery").oninput = () => {
  const q = $("extraQuery").value.trim(),
    seq = ++extraToken,
    list = $("extras");
  clearTimeout(extraTimer);
  list.replaceChildren();
  if (q.length < 2) return;
  extraTimer = setTimeout(async () => {
    try {
      const response = await api("search", { q });
      if (seq !== extraToken) return;
      const outer = editingSaved
        ? editingSaved.tracks.length === 4
          ? [editingSaved.tracks[0], editingSaved.tracks[3]]
          : []
        : ends;
      const available = response.matches.filter((s) => !outer.some((o) => o.id === s.id));
      if (!available.length) list.append(node("p", "No other matches. Try fewer words."));
      for (const song of available) {
        const item = node("div");
        item.append(describe(song));
        ["Pick 1", "Pick 2"].forEach((what, i) => {
          const pick = button(
            what,
            () => {
              const ids = [$("pickA").value, $("pickB").value];
              if (!inEditor.some((s) => s.id === song.id)) inEditor.push(song);
              ids[i] = song.id;
              populatePicks(ids);
              $("editorError").textContent = "";
              $("extraTracks").open = false;
              $(i ? "pickB" : "pickA").focus();
            },
            "subtle",
          );
          pick.setAttribute("aria-label", what + " · " + label(song));
          item.append(pick);
        });
        list.append(item);
      }
    } catch {
      if (seq === extraToken)
        list.textContent = "Search is unavailable. You can still use the listed songs.";
    }
  }, 110);
};
$("editForm").onsubmit = (e) => {
  e.preventDefault();
  const chosen = [$("pickA"), $("pickB")].map((input) =>
    inEditor.find((s) => s.id === Number(input.value)),
  );
  const newName = $("mixName").value.trim();
  if (!chosen.every(Boolean) || chosen[0].id === chosen[1].id || !newName) {
    $("editorError").textContent = "Choose two different songs and enter a name.";
    return;
  }
  if (editingSaved) {
    loadSaved();
    const prior = saved.findIndex(
      (s) => identity(s) === identity(editingSaved) && s.title === editingSaved.title,
    );
    const tracks = editingSaved.tracks;
    const changed = {
      title: newName,
      tracks: (tracks.length === 4 ? [tracks[0], ...chosen, tracks[3]] : chosen).map(savedTrack),
    };
    if (prior < 0 || saved.some((s, i) => i !== prior && identity(s) === identity(changed))) {
      $("editorError").textContent =
        prior < 0
          ? "This mix changed in another tab. Close and reopen the editor."
          : "That mix already exists in Saved.";
      return;
    }
    if (!persist(saved.map((s, i) => (i === prior ? changed : s)))) {
      $("editorError").textContent = "Storage unavailable. Your previous mix is unchanged.";
      return;
    }
    collection();
    notify("Saved changes in this browser.");
  } else {
    current = chosen;
    name = newName;
    custom = chosen.some((s, i) => s.id !== result.pairs[number].songs[i].id);
    draw();
  }
  $("editor").close();
};
function download(filename, content) {
  const a = node("a");
  a.download = filename;
  a.href = URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }));
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}
function exportMix(mix) {
  download(
    "playlist-bridge.txt",
    mix.title + "\n\n" + mix.tracks.map((s, i) => i + 1 + ". " + label(s)).join("\n") + "\n",
  );
}
function savedTrack({ title, artist, id }) {
  return { title, artist, id };
}
function mix() {
  return { title: title(), tracks: allTracks().map(savedTrack) };
}
function identity(m) {
  return m.tracks.map((s) => s.id).join("-");
}
function updateSave() {
  $("amount").textContent = saved.length;
  if (!current) return;
  const found = saved.find((s) => identity(s) === identity(mix()));
  $("save").textContent = found ? (found.title === title() ? "View saved" : "Update name") : "Save mix";
}
function loadSaved() {
  try {
    const raw = JSON.parse(localStorage.getItem(key) || "[]");
    if (
      !Array.isArray(raw) ||
      raw.length > 100 ||
      !raw.every(
        (x) =>
          typeof x.title === "string" &&
          Array.isArray(x.tracks) &&
          [2, 4].includes(x.tracks.length) &&
          new Set(x.tracks.map((s) => s.id)).size === x.tracks.length &&
          x.tracks.every(
            (s) =>
              Number.isInteger(s.id) &&
              s.id >= 0 &&
              s.id < 85051 &&
              typeof s.title === "string" &&
              typeof s.artist === "string",
          ),
      )
    )
      throw new Error();
    saved = raw;
    writable = true;
  } catch {
    writable = false;
    saved = [];
  }
  updateSave();
}
function persist(next) {
  try {
    if (!writable || next.length > 100) throw new Error();
    localStorage.setItem(key, JSON.stringify(next));
    saved = next;
    updateSave();
    return true;
  } catch {
    notify("Local storage unavailable or full. Export your mix as text.");
    return false;
  }
}
$("save").onclick = () => {
  loadSaved();
  const m = mix(),
    prev = saved.find((s) => identity(s) === identity(m));
  if (prev && prev.title === m.title) {
    location.hash = "saved";
    return;
  }
  if (persist([m, ...saved.filter((s) => identity(s) !== identity(m))])) {
    notify("Saved in this browser.");
    log("save", { route: result.route, position: custom ? null : number + 1, custom });
  }
};
$("download").onclick = () => {
  exportMix(mix());
  log("export_request", { route: result.route, position: custom ? null : number + 1, custom });
};
function collection() {
  const holder = $("collection");
  holder.replaceChildren();
  if (!writable)
    holder.append(
      node("p", "Unable to open your saved mixes. Enable browser storage or use text export."),
    );
  else if (!saved.length)
    holder.append(
      node("p", "Your saved mixes will appear here."),
      button("Create a mix", () => (location.hash = "build"), "primary"),
    );
  saved.forEach((m) => {
    const article = node("article", undefined, "savedRow"),
      actions = node("div", undefined, "buttons");
    article.append(node("h3", m.title), node("p", m.tracks.map((s) => label(s)).join("  →  ")));
    const remove = button(
      "Remove",
      () => {
        if (
          confirm("Remove this mix from this browser?") &&
          persist(saved.filter((s) => identity(s) !== identity(m)))
        )
          collection();
      },
      "subtle",
    );
    actions.append(
      button("Edit mix", () => openEditor(m)),
      button("Export .txt", () => exportMix(m)),
      remove,
    );
    article.append(actions);
    holder.append(article);
  });
}
window.addEventListener("storage", (e) => {
  if (e.key === key || e.key === null) {
    loadSaved();
    collection();
  }
});
function threshold() {
  const [n, v, c] = ["sessions", "value", "cost"].map((k) => $(k).valueAsNumber);
  const uplift = $("uplift").valueAsNumber;
  $("assumption").textContent = uplift.toFixed(1) + " percentage points";
  const required = Math.ceil(c / v);
  const valid =
    Number.isInteger(n) &&
    n > 0 &&
    n <= 1e9 &&
    v > 0 &&
    v <= 1e9 &&
    c >= 0 &&
    c <= 1e12 &&
    Number.isSafeInteger(required);
  const extra = (n * uplift) / 100;
  $("margin").textContent = valid
    ? "At this assumed lift, " +
      extra.toLocaleString("en-IN", { maximumFractionDigits: 1 }) +
      " additional saving sessions would give a monthly net value of " +
      (extra * v - c).toLocaleString("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2,
      }) +
      "."
    : "";
  $("threshold").textContent = valid
    ? required.toLocaleString() +
      " extra saving sessions per month to break even, or " +
      ((100 * required) / n).toFixed(2) +
      " percentage points of uplift." +
      (required > n
        ? " That exceeds all eligible sessions."
        : " Feasibility depends on today’s save rate.")
    : "Enter a positive whole session count, a positive value and a non-negative cost.";
}
document.querySelectorAll("#business input").forEach((input) => (input.oninput = threshold));
topics.forEach(
  (topic) =>
    (topic.onclick = () => {
      topics.forEach((t) => t.setAttribute("aria-pressed", String(t === topic)));
      for (const article of $("study").children)
        article.hidden = article.dataset.group !== topic.textContent;
    }),
);
async function evidence() {
  threshold();
  try {
    const r = await fetch("/results.json");
    if (!r.ok) throw new Error();
    const cards = await r.json();
    $("study").replaceChildren();
    cards.forEach((card) => {
      const panel = node("article", undefined, "research");
      panel.dataset.group = card.group;
      panel.hidden =
        card.group !== topics.find((t) => t.getAttribute("aria-pressed") === "true").textContent;
      panel.append(node("div", card.stage, "kicker"), node("h3", card.title), node("p", card.scope));
      const max = Math.max(...card.bars.map((b) => b[1]));
      for (const [method, value, display] of card.bars) {
        const row = node("div", undefined, "metric"),
          bar = node("span"),
          mark = node("i");
        mark.style.width = (100 * value) / max + "%";
        bar.append(mark);
        row.append(document.createTextNode(method), bar, node("b", display));
        panel.append(row);
      }
      panel.append(node("p", card.note));
      $("study").append(panel);
    });
  } catch {
    $("study").textContent =
      "The local research summary is unavailable. Reopen this tab after checking the service.";
  }
}
function navigate() {
  const route = ["evidence", "saved"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "build";
  for (const tab of tabs) {
    const show = tab.hash === "#" + route;
    $(tab.hash.slice(1)).hidden = !show;
    if (show) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  }
  if (route === "saved") {
    loadSaved();
    collection();
  }
  if (route === "evidence") evidence();
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", navigate);
async function start() {
  loadSaved();
  navigate();
  try {
    const initial = await api("start");
    preset = initial.preset;
    live(true);
    setMode("songs");
    if (!$("build").hidden) await build();
  } catch {
    live(false);
    $("progress").textContent = "";
    warn("The catalog is unavailable. Check the local service, then use Reset.");
  }
}
start();
