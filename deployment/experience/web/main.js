import {
  $,
  api,
  art,
  button,
  close,
  download,
  esc,
  mini,
  modes,
  options,
  press,
  sheet,
  songName,
  tidy,
  toast,
} from "./art.js";
import { details, queue } from "./player.js";
import { laboratory } from "./lab.js";
const read = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem("pb2." + key)) ?? fallback;
  } catch {
    return fallback;
  }
};
function store(key, value) {
  try {
    localStorage.setItem("pb2." + key, JSON.stringify(value));
    return true;
  } catch {
    toast("Storage unavailable. Changes last for this tab.");
    return false;
  }
}
const s = {
  mode: "home",
  ends: [],
  style: "blend",
  row: 0,
  result: null,
  edit: null,
  lock: null,
  order: [0, 1, 2, 3, 4],
  pending: false,
  history: [],
  recent: [],
  saved: read("saved", []),
  votes: read("votes", {}),
  name: "",
};
let start,
  focus = 0,
  queryId = 0,
  buildId = 0,
  page = 0,
  related = null,
  items = [],
  timer,
  tab = "popular";
const styles = {
  blend: "Balanced",
  boost: "Wider search",
  distinct: "No repeats",
  discover: "More discovery",
};
const hints = {
  blend: "Follow connections from both songs.",
  boost: "Explore more songs before choosing the middle two.",
  distinct: "Ten different picks across five bridges.",
  discover: "Look for a less familiar pick in the last bridge when available.",
};
const path = (i = s.row, edited = true) => [
  s.ends[0],
  ...((edited && i === s.row && s.edit) ||
    s.result?.pairs[i].songs || [null, null]),
  s.ends[1],
];
const key = (tracks) => tracks.map((x) => x.id).join("-");
const title = () => s.name || s.ends.map((x) => x.title).join(" to ");
const lab = laboratory(s, { build, select, go });
function remember() {
  if (!s.result) return;
  const record = {
    ends: s.ends.slice(),
    style: s.style,
    row: s.row,
    result: s.result,
    order: [...s.order],
    edit: s.edit?.slice() || null,
    name: s.name,
    lock: s.lock,
  };
  s.history = [
    record,
    ...s.history.filter((r) => r.result.request_id !== s.result.request_id),
  ].slice(0, 8);
  try {
    sessionStorage.setItem("pb2.last", JSON.stringify(record));
  } catch {}
}
function clear() {
  buildId++;
  s.pending = false;
  remember();
  Object.assign(s, {
    result: null,
    row: 0,
    edit: null,
    name: "",
    lock: null,
    order: [0, 1, 2, 3, 4],
  });
}
function go(mode) {
  s.mode = mode;
  document.body.dataset.mode = mode;
  for (const m of ["home", "discover", "lab"])
    $(m + "Page").hidden = mode !== m;
  $("library").hidden = $("modes").hidden = mode === "home";
  $("modes")
    .querySelectorAll("button")
    .forEach((b) => press(b, b.dataset.go === mode));
  if (mode === "discover" && !items.length) browse();
  render();
  window.scrollTo(0, 0);
  $("screen").focus({ preventScroll: true });
}
function render() {
  if (!start) return;
  if (s.mode === "lab") lab();
  if (s.mode === "discover") builder();
}
function select(i) {
  s.row = i;
  s.edit = null;
  s.name = "";
  s.lock = null;
  remember();
  render();
}
function setEnd(x) {
  if (s.ends[1 - focus]?.id === x.id) {
    toast("Choose a different song for each end.");
    return;
  }
  clear();
  s.ends = [...s.ends];
  s.ends[focus] = x;
  s.recent = [x, ...s.recent.filter((t) => t.id !== x.id)].slice(0, 12);
  focus = 1 - focus;
  render();
  browse();
  $("builder").scrollIntoView({ block: "start" });
  $("make").focus({ preventScroll: true });
}
function choose(i) {
  focus = i;
  related = null;
  tab = "popular";
  resetFilters();
  browse();
  $("browse").scrollIntoView({ block: "start" });
  $("q").focus({ preventScroll: true });
}
async function build() {
  if (s.pending || !start) return;
  const id = ++buildId;
  s.pending = true;
  render();
  try {
    const data = await api("build", {
      ends: s.ends.map((x) => x.id),
      mode: s.style,
    });
    if (id !== buildId) return;
    if (
      data.pairs?.length !== 5 ||
      (!data.fallback &&
        (!data.journey?.verified ||
          data.route !== s.style ||
          data.journey.ends.some((n, i) => n !== s.ends[i].id)))
    )
      throw Error("mismatch");
    clear();
    s.result = data;
    remember();
  } catch {
    if (id === buildId)
      toast("Couldn’t make this bridge. Check the local app and try again.");
  } finally {
    if (id === buildId) s.pending = false;
    render();
  }
}
function why(i) {
  const pair = s.result.pairs[i],
    [a, b, c] = pair.counts;
  if (s.result.fallback) return "Popular picks while the bridge maker is busy.";
  if (b > 0)
    return `These two songs appeared back to back ${b === 1 ? "once" : tidy(b) + " times"} in playlists, in this order.`;
  if (a && c)
    return "Past playlists placed the first pick after your opener and the second before your destination.";
  if (a) return "The first pick followed your opening song in past playlists.";
  if (c) return "The second pick led into your destination in past playlists.";
  if (s.style === "distinct")
    return "Two fresh picks that appear only once in these five bridges.";
  return "Both picks were chosen using your opening song and destination. The two picks never appeared back to back in this order in the collection.";
}
function slot(track, i) {
  const end = i === 0 || i === 3,
    k = i === 0 ? 0 : 1;
  const label = ["Opening", "First stop", "Second stop", "Destination"][i];
  return `<div class="slot ${end ? "" : "inside"}"><div class="label">${label}${end ? button("previewend", k, "Listen", "plain endpoint") : ""}</div>
 ${track ? button(end ? "pick" : "listenat", end ? k : i, `<div class="sleeve">${art(track)}<span>${end ? "Change" : "Listen"}</span></div>${songName(track)}`, "tile plain") : '<div class="hole">?</div><small>To discover</small>'}
 </div>`;
}
function builder() {
  const tracks = path(),
    r = s.result,
    vote = r ? s.votes[key(tracks)] : null;
  $("builder").innerHTML = `
 <div class="line"><h1>${r ? "Your bridge" : "Connect two songs"}</h1>${button("do", "swap", "⇄ &nbsp; Swap ends", "quiet")}</div>
 <div class="deck ${s.pending ? "loading" : ""}">${tracks.map(slot).join("")}</div>
 <div class="line controls"><div><label class="muted">Journey &nbsp; <select id="style">${options(styles, s.style)}</select></label><small>${hints[s.style]}</small></div>
 <div class="tools">${r ? button("do", "queue", "Listen", "primary") + button("do", "save", "Save") + button("do", "edit", "Edit") + button("do", "export", "Export") : ""}
 <button id="make" class="${r ? "quiet" : "primary"}" ${s.pending ? "disabled" : ""}>${s.pending ? "Finding songs…" : r ? "Build again" : "Make a bridge →"}</button></div></div>
 ${
   r
     ? `<div class="note line"><span>${s.edit ? "Your edit · Lab keeps the original recommendation." : esc(why(s.row))}</span><div class="tools">${["Like", "Dislike"].map((v) => button("vote", v, (vote === v ? "✓ " : "") + v, "quiet")).join("")}</div></div>
 <div class="line"><h2>Five ways across</h2>${button("do", "shuffle", "Shuffle", "plain")}</div>
 <div id="alternatives">${s.order
   .map(
     (i) =>
       `<button data-row="${i}" aria-pressed="${i === s.row && !s.edit}"><span class="index">0${i + 1}</span>${path(
         i,
         false,
       )
         .map((t) => `<span class="track">${mini(t)}</span>`)
         .join("")}<small>${esc(why(i))}</small></button>`,
   )
   .join("")}</div>`
     : ""
 }`;
  $("style").onchange = (e) => {
    const had = !!s.result;
    clear();
    s.style = e.target.value;
    builder();
    if (had) build();
  };
}
function resetFilters() {
  page = 0;
  $("q").value = $("tag").value = "";
  $("sort").value = "popular";
  $("decade").value = "0";
}
function showShelf() {
  $("target")
    .querySelectorAll("button")
    .forEach((b) => press(b, +b.dataset.end === focus));
  $("shelfTitle").textContent = related
    ? "Often alongside " + related.title
    : "Find a song";
  $("shelves").innerHTML =
    button(
      "tab",
      "popular",
      "Popular picks",
      tab === "popular" ? "selected" : "",
    ) +
    button("tab", "recent", "Recent", tab === "recent" ? "selected" : "") +
    button("tab", "starter", "Try this pair") +
    (related ? button("tab", "popular", "Clear related ×") : "");
  $("catalog").innerHTML = items
    .map(
      (x, i) => `<article>
 ${button("song", i, `<div class="sleeve">${art(x)}<span>+ ${focus ? "Destination" : "Opening"}</span></div>${songName(x)}`, "plain tile")}
 <small class="albumText">${esc([x.album, x.year].filter(Boolean).join(" · "))}</small>
 <small>${x.together ? tidy(x.together) + " shared playlists" : esc(x.tags?.slice(0, 2).join(" · "))}</small>
 <div class="tools">${button("audio", i, "Listen", "plain")}${button("near", i, "Similar", "plain")}</div></article>`,
    )
    .join("");
}
async function browse() {
  const req = ++queryId;
  clearTimeout(timer);
  items = [];
  showShelf();
  $("pages").replaceChildren();
  if (tab === "recent") {
    items = s.recent;
    showShelf();
    $("found").textContent = items.length
      ? "Selected in this tab"
      : "Choose a song to see it here.";
    return;
  }
  const q = $("q").value.trim();
  if (q && q.length < 2) {
    $("found").textContent = "Enter at least two characters.";
    return;
  }
  $("found").textContent = "Looking through the shelves…";
  $("catalog").innerHTML = '<div class="skeleton"></div>'.repeat(6);
  try {
    const data = await api("browse", {
      q,
      sort: $("sort").value,
      decade: +$("decade").value,
      tag: $("tag").value,
      related: related?.id ?? null,
      page,
    });
    if (req !== queryId) return;
    items = data.items;
    showShelf();
    $("found").textContent =
      (data.approximate ? "Similar spellings · " : "") +
      (items.length
        ? `${tidy(page * 24 + 1)}–${tidy(page * 24 + items.length)} of ${tidy(data.total)} songs · Choose your ${focus ? "destination" : "opening song"}`
        : "No songs here. Try another spelling or clear filters.");
    $("pages").innerHTML =
      (page ? button("page", -1, "← Previous") : "") +
      (data.more ? button("page", 1, "Next 24 →", "primary") : "") +
      button("tab", "popular", "Reset filters", "quiet");
  } catch (err) {
    if (req !== queryId) return;
    $("catalog").replaceChildren();
    $("found").textContent =
      err.message === "400"
        ? "Try a shorter song or artist name."
        : "The catalogue is unavailable.";
    $("pages").innerHTML = button("tab", "popular", "Try again");
  }
}
function edit() {
  const tracks = path(),
    pair = tracks.slice(1, 3);
  sheet(`<div class="eyebrow">PERSONAL MIX</div><h2>Edit your bridge</h2><label>Name<input id="mixname" maxlength="90" value="${esc(title())}"></label>
 <p>Replace a song with another pick from these five bridges. The other song stays in place.</p>
 ${pair.map((x, i) => `<div class="editline"><div class="track">${mini(x)}</div><div class="tools">${button("lock", i, s.lock === i ? "Unlock" : "Lock")}${s.lock !== i ? button("replace", i, "Replace") : ""}</div></div>`).join("")}
 <hr><div class="tools">${button("do", "done", "Done", "primary")}${button("do", "original", "Restore original")}${button("do", "save", "Save a copy")}</div>`);
}
function replace(i) {
  if (s.lock === i) return;
  const pair = path().slice(1, 3),
    pool = s.result.pairs.flatMap((x) => x.songs);
  const possible = [
    ...new Map(
      pool
        .filter((x) => !pair.some((t) => t.id === x.id))
        .map((x) => [x.id, x]),
    ).values(),
  ];
  if (!possible.length) return toast("No other picks available.");
  const old = pool.findIndex((x) => x.id === pair[i].id);
  pair[i] = pool
    .slice(old + 1)
    .concat(pool)
    .find((x) => possible.some((t) => t.id === x.id));
  s.edit = pair;
  remember();
  builder();
  edit();
}
function library() {
  sheet(`<h2>Your library</h2><p>Saved on this browser. Exports include song details only.</p>
 ${s.saved.map((r, i) => `<article><h3>${esc(r.name)}</h3><small>${esc(r.songs.map((t) => t.title).join(" → "))}</small><div class="tools">${["Listen", "Edit songs", "Rename", "Export", "Use ends", "Delete"].map((a) => button("saved", i + "-" + a, a)).join("")}</div></article>`).join("") || "<p>No saved bridges yet.</p>"}
 <hr><h3>Recent bridges</h3><p>Reopen a recommendation with its original Lab trace.</p>
 ${s.history.map((h, i) => button("restore", i, `<b>${esc(h.name || h.ends.map((x) => x.title).join(" → "))}</b><small>${modes[h.result.route]} · Bridge ${h.row + 1}</small>`, "record")).join("") || "<p>Make a bridge to start your history.</p>"}`);
}
function save() {
  const name = title(),
    songs = path();
  if (!s.saved.some((r) => r.name === name && key(r.songs) === key(songs)))
    s.saved.unshift({ name, songs });
  close();
  remember();
  render();
  if (store("saved", s.saved)) toast("Saved to your library.");
}
function action(act) {
  if ($("mixname")) {
    s.name = $("mixname").value.trim();
    remember();
  }
  switch (act) {
    case "swap":
      clear();
      s.ends.reverse();
      render();
      break;
    case "queue":
      queue(path());
      break;
    case "save":
      save();
      break;
    case "export":
      download(title(), path());
      break;
    case "edit":
      edit();
      break;
    case "done":
      close();
      remember();
      render();
      break;
    case "original":
      close();
      select(s.row);
      break;
    case "shuffle": {
      const order = s.order.slice();
      for (let i = order.length - 1; i > 0; i--) {
        let j = Math.floor(Math.random() * (i + 1));
        [order[i], order[j]] = [order[j], order[i]];
      }
      if (order[0] === s.row) order.push(order.shift());
      s.order = order;
      select(order[0]);
      break;
    }
  }
}
// A saved playlist is independent of the immutable model trace.
function editSaved(i) {
  const r = s.saved[i];
  sheet(`<h2>${esc(r.name)}</h2><p>Replace any song. Changes update this saved copy only.</p>
  <select id="savedslot" aria-label="Song to replace">${options(Object.fromEntries(r.songs.map((song, k) => [k, k + 1 + " · " + song.title])), 0)}</select>
  <input type="search" id="newpick" aria-label="Search for replacement" placeholder="Song, album or artist" maxlength="80">
  <div id="replacements" aria-live="polite"></div>${button("saved", i + "-Back", "Back to library", "quiet")}`);
  const input = $("newpick"),
    out = $("replacements");
  let seq = 0,
    delay;
  input.oninput = () => {
    const req = ++seq,
      q = input.value.trim();
    clearTimeout(delay);
    out.replaceChildren();
    if (q.length < 2) return;
    delay = setTimeout(async () => {
      try {
        const { items } = await api("browse", { q });
        if (seq !== req || !input.isConnected) return;
        const found = items
          .filter((x) => !r.songs.some((t) => t.id === x.id))
          .slice(0, 6);
        if (!found.length)
          out.textContent = "No other matches. Try another spelling.";
        for (const x of found) {
          const b = document.createElement("button");
          b.className = "track record";
          b.innerHTML = mini(x);
          b.onclick = () => {
            r.songs = r.songs.slice();
            r.songs[+$("savedslot").value] = x;
            store("saved", s.saved);
            library();
          };
          out.append(b);
        }
      } catch {
        if (seq === req) out.textContent = "Search unavailable. Try again.";
      }
    }, 200);
  };
}
function savedAction(token) {
  const [i, a] = token.split("-"),
    r = s.saved[i];
  if (a === "Edit songs") return editSaved(i);
  if (a === "Export") return download(r.name, r.songs);
  if (a === "Rename") {
    sheet(
      `<h2>Rename bridge</h2><input id="rename" aria-label="Name" maxlength="90" value="${esc(r.name)}">${button("saved", i + "-Apply", "Apply")}`,
    );
    return;
  }
  if (a === "Apply") r.name = $("rename").value.trim() || r.name;
  if (a === "Listen") {
    close();
    return queue(r.songs);
  }
  if (a === "Use ends") {
    close();
    clear();
    s.ends = [r.songs[0], r.songs[3]];
    return go("discover");
  }
  if (a === "Delete")
    return sheet(
      `<h2>Delete this saved copy?</h2>${button("saved", i + "-Remove", "Delete copy")}${button("saved", i + "-Cancel", "Cancel")}`,
    );
  if (a === "Remove") s.saved.splice(+i, 1);
  store("saved", s.saved);
  library();
}
$("home").onclick = () => go("home");
$("library").onclick = library;
$("modal").querySelector(".close").onclick = close;
$("q").oninput = () => {
  page = 0;
  queryId++;
  tab = "popular";
  clearTimeout(timer);
  timer = setTimeout(browse, 220);
};
for (const id of ["tag", "decade", "sort"])
  $(id).onchange = () => {
    page = 0;
    tab = "popular";
    browse();
  };
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  if ("go" in d) {
    if (start) go(d.go);
    else toast("Opening the catalogue…");
    return;
  }
  if (b.id === "make") return build();
  if ("do" in d) return action(d.do);
  if ("previewend" in d) return details(s.ends[d.previewend]);
  if ("pick" in d) return choose(+d.pick);
  if ("listenat" in d) return queue(path(), +d.listenat);
  if ("end" in d) {
    focus = +d.end;
    return browse();
  }
  if ("song" in d) return setEnd(items[d.song]);
  if ("audio" in d) return details(items[d.audio]);
  if ("near" in d) {
    related = items[d.near];
    tab = "popular";
    resetFilters();
    browse();
    return $("browse").scrollIntoView();
  }
  if ("page" in d) {
    page += +d.page;
    browse();
    return $("browse").scrollIntoView();
  }
  if ("tab" in d) {
    tab = d.tab;
    related = null;
    resetFilters();
    if (tab === "starter") {
      tab = "popular";
      clear();
      s.ends = [...start.preset];
      s.style = "blend";
      focus = 0;
      render();
      $("builder").scrollIntoView();
    }
    return browse();
  }
  if ("row" in d) {
    select(+d.row);
    return $("builder").scrollIntoView();
  }
  if ("vote" in d) {
    const k = key(path());
    s.votes[k] = s.votes[k] === d.vote ? null : d.vote;
    store("votes", s.votes);
    builder();
    return toast("Your rating stays in this browser.");
  }
  if ("lock" in d || "replace" in d) {
    s.name = $("mixname").value.trim();
    if ("replace" in d) return replace(+d.replace);
    s.lock = s.lock === +d.lock ? null : +d.lock;
    edit();
    remember();
  }
  if ("saved" in d) return savedAction(d.saved);
  if ("restore" in d) {
    const record = s.history[d.restore];
    close();
    clear();
    Object.assign(s, record);
    remember();
    go("discover");
  }
  if (b.id === "retry") init();
});
async function init() {
  try {
    start = await api("start");
    s.ends = [...start.preset];
    try {
      const last = JSON.parse(sessionStorage.getItem("pb2.last"));
      if (last?.result?.version === "bridge/2") s.history.push(last);
    } catch {}
    $("tag").innerHTML += start.tags
      .map((t) => `<option>${esc(t)}</option>`)
      .join("");
    for (let y = 2010; y >= 1900; y -= 10)
      $("decade").add(new Option(y + "s", y));
    $("privacy").textContent =
      tidy(start.songs) +
      " songs · Original illustrated sleeves · Private session";
    $("problem").hidden = true;
  } catch {
    $("problem").hidden = false;
    $("problem").innerHTML =
      'Catalogue unavailable. Check the local app. <button id="retry">Retry</button>';
  }
}
init();
