"use strict";

const $ = (id) => document.getElementById(id);
const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
function button(label, cls, fn) {
  const btn = node("button", label, cls);
  btn.type = "button";
  btn.onclick = fn;
  return btn;
}
const catalog = [...library],
  endpoints = library.slice(0, 2);
const storeKey = "playlist-bridge.web.mixes.v1";
const number = (n) => String(n).padStart(2, "0");
const mixKey = (tracks) => JSON.stringify(tracks.map(identity));
let slot = 0,
  curve = 0,
  rows = [],
  selected = 0,
  timer,
  saved = [],
  writable = true;

function tell(message) {
  clearTimeout(timer);
  $("status").textContent = message;
  timer = setTimeout(() => {
    $("status").textContent = "";
  }, 3200);
}
function desc(track) {
  const box = node("span", undefined, "desc");
  box.append(node("b", track.title), node("small", track.artist));
  box.title = track.title + " · " + track.artist;
  return box;
}
function meter(track) {
  const el = node("span", undefined, "spark");
  el.title = "Energy " + track.energy + " out of 5";
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", el.title);
  for (let j = 0; j < 5; j++) el.append(node("i", undefined, j < track.energy ? "on" : ""));
  return el;
}
function listing(el, tracks) {
  el.replaceChildren();
  tracks.forEach((t, i) => {
    const li = node("li", undefined, "line");
    const a = node("a");
    a.href = "https://open.spotify.com/search/" + encodeURIComponent(t.artist + " " + t.title);
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.setAttribute("aria-label", "Search Spotify for " + t.title + " by " + t.artist + " in a new tab");
    a.append(desc(t));
    a.firstChild.title += " · Search on Spotify ↗";
    li.append(node("span", number(i + 1), "digit"), a, meter(t));
    el.append(li);
  });
}
function explain(row) {
  const [a, b, c, d] = row.tracks;
  const links = [a, b, c].map((x, i) => {
    const y = row.tracks[i + 1],
      tags = common(x, y);
    return tags.length ? x.title + " and " + y.title + " share " + tags.join(" and ") + "." : "";
  });
  const energy = row.tracks.map((t) => t.energy).join(" → ");
  const target = row.target.map((t) => +t.toFixed(1)).join(" and ");
  const repeats = 4 - new Set([a.artist, b.artist, c.artist, d.artist].map(normalize)).size;
  $("why").replaceChildren(
    node("strong", "Energy on a scale of 1–5 · " + energy),
    node(
      "p",
      "The two target levels are " +
        target +
        ". The middle songs have levels " +
        b.energy +
        " and " +
        c.energy +
        ".",
    ),
    node("p", links.filter(Boolean).join(" ") || "These songs change style at every step."),
    node(
      "p",
      "Total cost " +
        +row.penalty.toFixed(2) +
        " · " +
        (repeats ? repeats + " repeated artist credit(s)." : "Four different artist credits.") +
        " Lower cost ranks first, then we skip repeated songs across the five choices.",
    ),
  );
}
function choose(i) {
  selected = i;
  $("side").textContent = "MIX " + number(i + 1);
  listing($("lineup"), rows[i].tracks);
  explain(rows[i]);
  Array.from($("choices").children).forEach((el, j) => el.setAttribute("aria-pressed", String(i === j)));
  const exists = saved.some((m) => mixKey(m) === mixKey(rows[i].tracks));
  $("save").textContent = exists ? "Saved ✓" : "Save mix";
  $("save").disabled = exists;
}
function build() {
  for (const [i, id] of ["start", "end"].entries()) {
    $(id).replaceChildren(node("span", i ? "END" : "START", "marker"), desc(endpoints[i]));
    $(id).setAttribute(
      "aria-label",
      (i ? "Change last song, " : "Change first song, ") + endpoints[i].title,
    );
  }
  document
    .querySelectorAll("[data-curve]")
    .forEach((btn) => btn.setAttribute("aria-pressed", String(+btn.dataset.curve === curve)));
  $("edition").textContent = "Web edition · " + catalog.length + " songs · Style and energy matching";
  rows = suggest(catalog, ...endpoints, curve);
  $("choices").replaceChildren();
  rows.forEach((row, i) => {
    const option = button("", "choice", () => {
      choose(i);
      if (matchMedia("(max-width:780px)").matches)
        document.querySelector(".deck").scrollIntoView({ block: "nearest" });
      tell("Mix " + number(i + 1) + " selected.");
    });
    option.append(
      node("span", number(i + 1), "digit"),
      desc(row.tracks[1]),
      node("span", "→", "arrow"),
      desc(row.tracks[2]),
      node("span", "", "radio"),
    );
    $("choices").append(option);
  });
  choose(0);
}

function pick(track) {
  endpoints[slot] = track;
  $("picker").close();
  build();
  tell("Five new pairs for your mix.");
}
function matches() {
  const q = normalize($("query").value).split(" ");
  const hits = catalog.filter((t) =>
    q.every((part) => normalize(t.title + " " + t.artist).includes(part)),
  );
  $("matches").replaceChildren();
  if (!hits.length)
    $("matches").append(node("p", "No match. Add this song below or try another spelling."));
  for (const t of hits) {
    const hit = button("", "hit", () => pick(t));
    hit.append(desc(t), meter(t));
    if (t === endpoints[1 - slot]) {
      hit.disabled = true;
      hit.title = "Already at the other end";
      hit.append(node("small", "In mix"));
    }
    $("matches").append(hit);
  }
  $("matches").scrollTop = 0;
}
function browse() {
  $("browse").hidden = false;
  $("custom").hidden = true;
  $("pickTitle").textContent = slot ? "Choose the last song" : "Choose the first song";
  matches();
  $("query").focus();
}
for (const [i, id] of ["start", "end"].entries()) {
  $(id).onclick = () => {
    slot = i;
    $("query").value = "";
    $("picker").showModal();
    browse();
  };
}
$("query").oninput = matches;
$("query").onkeydown = (e) => {
  const first = $("matches").querySelector("button:enabled");
  if (e.key === "ArrowDown") first?.focus();
  if (e.key === "Enter" && !e.isComposing) first?.click();
};
$("matches").onkeydown = (e) => {
  if (!["ArrowDown", "ArrowUp"].includes(e.key)) return;
  e.preventDefault();
  const hits = Array.from($("matches").querySelectorAll("button:enabled"));
  const index = hits.indexOf(e.target) + (e.key === "ArrowDown" ? 1 : -1);
  (index < 0 ? $("query") : hits[index])?.focus();
};
$("picker").querySelector(".close").onclick = () => $("picker").close();
$("back").onclick = browse;
styleNames.forEach((s) => $("style").append(new Option(s, s)));
$("add").onclick = () => {
  $("custom").reset();
  $("invalid").textContent = "";
  $("song").value = $("query").value.trim();
  $("pickTitle").textContent = "Add a song";
  $("custom").hidden = false;
  $("browse").hidden = true;
  $("song").focus();
};
$("custom").onsubmit = (event) => {
  event.preventDefault();
  const t = {
    title: $("song").value.trim(),
    artist: $("artist").value.trim(),
    styles: [$("style").value],
    energy: +$("energy").value,
  };
  if (!validTrack(t)) {
    $("invalid").textContent = "Enter a song title and an artist.";
    return;
  }
  const duplicate = catalog.find((x) => identity(x) === identity(t));
  if (duplicate) {
    $("invalid").textContent = "That song is already listed. Go back to search for it.";
    return;
  }
  if (catalog.length >= 200) {
    $("invalid").textContent = "The library is full for this tab. Save your mix before reloading.";
    return;
  }
  catalog.push(t);
  pick(t);
};
$("swap").onclick = () => {
  endpoints.reverse();
  build();
  tell("Direction reversed.");
};
$("shuffle").onclick = () => {
  const other = catalog.filter((t) => !endpoints.includes(t));
  for (let j = 0; j < 2; j++)
    endpoints[j] = other.splice(Math.floor(Math.random() * other.length), 1)[0];
  build();
  tell("New first and last songs selected.");
};
document.querySelectorAll("[data-curve]").forEach((btn) => {
  btn.onclick = () => {
    curve = +btn.dataset.curve;
    build();
    tell(btn.textContent + " · Pairs updated.");
  };
});
$("explain").onclick = () => {
  $("why").hidden = !$("why").hidden;
  $("explain").setAttribute("aria-expanded", String(!$("why").hidden));
  $("explain").textContent = $("why").hidden ? "Why this pair?" : "Hide reasons";
};
function download(tracks) {
  const content =
    tracks.map((t, i) => number(i + 1) + ". " + t.title + " — " + t.artist).join("\n") + "\n";
  const a = node("a");
  a.download = "Playlist-Bridge.txt";
  a.href = URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
$("export").onclick = () => download(rows[selected].tracks);

function load() {
  try {
    const list = JSON.parse(localStorage.getItem(storeKey) || "[]");
    if (
      !Array.isArray(list) ||
      list.length > 100 ||
      !list.every(
        (m) =>
          Array.isArray(m) &&
          m.length === 4 &&
          m.every(validTrack) &&
          new Set(m.map(identity)).size === 4,
      )
    )
      throw new Error("Invalid saved mixes");
    saved = list;
    writable = true;
  } catch {
    writable = false;
    tell("Saved mixes unavailable here. Export a text copy.");
  }
  $("count").textContent = saved.length;
}
function persist(list) {
  try {
    if (!writable) throw new Error("Storage unavailable");
    localStorage.setItem(storeKey, JSON.stringify(list));
    saved = list;
    $("count").textContent = list.length;
    choose(selected);
    return true;
  } catch {
    tell("Could not change browser storage. Export a text copy.");
    return false;
  }
}
$("save").onclick = () => {
  load();
  const mix = rows[selected].tracks;
  if (saved.some((m) => mixKey(m) === mixKey(mix))) return choose(selected);
  if (saved.length >= 100) return tell("Remove a saved mix before adding another.");
  if (persist([mix, ...saved])) tell("Mix saved in this browser.");
};
function collection() {
  const list = $("collection");
  list.replaceChildren();
  if (!saved.length) {
    list.append(
      node(
        "p",
        writable ? "No saved mixes yet." : "Browser storage unavailable. You can still export a mix.",
      ),
      button("Create a mix", "primary", () => {
        location.hash = "create";
      }),
    );
  }
  for (const mix of saved) {
    const item = node("article"),
      tracks = node("ol"),
      actions = node("div", undefined, "row tools");
    listing(tracks, mix);
    const remove = button("Remove", "link", () => {
      if (!confirm("Remove this mix from this browser?")) return;
      load();
      if (persist(saved.filter((m) => mixKey(m) !== mixKey(mix)))) collection();
    });
    actions.append(
      remove,
      button("Export .txt", "secondary", () => download(mix)),
    );
    item.append(tracks, actions);
    list.append(item);
  }
}
function research(current) {
  const reports = $("reports");
  reports.replaceChildren();
  for (const card of findings.filter((c) => c.group === current)) {
    const panel = node("article");
    panel.append(node("span", card.stage, "caps"), node("h2", card.title), node("p", card.scope));
    for (const [label, value, display] of card.bars) {
      const row = node("div", undefined, "metric"),
        gauge = node("meter");
      gauge.setAttribute("aria-label", label);
      gauge.max = Math.max(...card.bars.map((b) => b[1])) || 1;
      gauge.value = value;
      row.append(node("span", label), gauge, node("strong", display));
      panel.append(row);
    }
    panel.append(node("p", card.note));
    reports.append(panel);
  }
}
function calculate() {
  const entries = ["sessions", "rate", "value", "expense"].map((id) => $(id));
  const lift = $("lift").valueAsNumber;
  $("assumed").textContent = lift.toFixed(1) + " percentage points";
  const [n, base, value, expense] = entries.map((el) => el.valueAsNumber);
  const output = $("decision");
  if (!entries.every((el) => el.checkValidity() && Number.isFinite(el.valueAsNumber))) {
    output.textContent =
      "Enter a whole session count, a rate between 0 and 100, a positive value and a cost of zero or more.";
    return;
  }
  if (base + lift > 100) {
    output.textContent =
      "That increase would put the save rate above 100%. Lower the increase or the current rate.";
    return;
  }
  const cents = Math.round(value * 100);
  const needed = Math.ceil(Math.round(expense * 100) / cents);
  const extra = (n * lift) / 100;
  const margin = (extra * cents - Math.round(expense * 100)) / 100;
  const money = margin.toLocaleString("en-IN", { style: "currency", currency: "INR" });
  output.textContent =
    "At " +
    (base + lift).toFixed(1) +
    "% saved, about " +
    extra.toLocaleString("en-IN", { maximumFractionDigits: 1 }) +
    " extra saves give " +
    money +
    " estimated monthly net value. " +
    (needed > (n * (100 - base)) / 100
      ? "Even saving every remaining session would fall short of break-even."
      : "Break-even requires " + needed.toLocaleString("en-IN") + " extra saves.");
}
$("business").oninput = calculate;
calculate();

const groups = document.querySelectorAll("#groups button");
groups.forEach((tab) => {
  tab.onclick = () => {
    groups.forEach((btn) => btn.setAttribute("aria-pressed", String(btn === tab)));
    research(tab.textContent);
  };
});
function navigate() {
  const view = ["#saved", "#research"].includes(location.hash) ? location.hash : "#create";
  for (const a of document.querySelectorAll("nav a")) {
    const active = a.hash === view;
    $(a.hash.slice(1)).hidden = !active;
    if (active) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  if (view === "#saved") collection();
  if (view === "#research") research($("groups").querySelector('[aria-pressed="true"]').textContent);
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", navigate);
window.addEventListener("storage", () => {
  load();
  choose(selected);
  if (location.hash === "#saved") collection();
});
load();
build();
navigate();
