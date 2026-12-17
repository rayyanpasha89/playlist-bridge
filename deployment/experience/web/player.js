import { $, esc, mini, button, sheet, close, toast } from "./art.js";
const cuts = [
  {
    title: "Fake Plastic Trees",
    artist: "Radiohead",
    album: "The Bends",
    year: 1995,
    slug: "the-bends/1097862703?i=1097862845",
  },
  {
    title: "The Scientist",
    artist: "Coldplay",
    album: "A Rush of Blood to the Head",
    year: 2002,
    slug: "a-rush-of-blood-to-the-head/1122775993?i=1122776155",
  },
];
const edition = (s) =>
  cuts.findIndex((c) =>
    ["title", "artist", "album", "year"].every((k) => c[k] === s[k]),
  );
const audio = $("audio"),
  files = new Map();
let list = [],
  at = 0,
  selected = null,
  confirmFile = null;
const appleLink = (c, embed = false) =>
  "https://" + (embed ? "embed." : "") + "music.apple.com/in/album/" + c.slug;
const link = (url, name) =>
  `<a href="${url}" target="_blank" rel="noreferrer noopener">${name} ↗</a>`;
function sampler(i = -1) {
  const c = cuts[i];
  sheet(`<div class="eyebrow">OFFICIAL PLAYER</div><h2>Apple Music sampler</h2>
 <p>Two public studio editions. A song with the same name in your mix may be a different recording. Loading a player connects to Apple. Access and preview length depend on your region and account.</p>
 ${cuts.map((s, k) => button("apple", k, `<strong>${s.title}</strong><small>${s.artist} · ${s.album} · ${s.year}</small>`, "record")).join("")}
 ${c ? `<iframe title="Apple Music · ${c.title}" src="${appleLink(c, true)}" height="175" allow="autoplay; encrypted-media" referrerpolicy="no-referrer"></iframe><p>Player unavailable? ${link(appleLink(c), "Open this edition in Apple Music")} or close and use a local file.</p>` : ""}`);
  if (c) audio.pause();
}
$("sampler").onclick = () => sampler();
$("modal").addEventListener("close", () => {
  if ($("modal").open) return;
  $("sheet").replaceChildren();
  confirmFile = null;
});
function stop() {
  audio.pause();
  audio.removeAttribute("src");
  audio.load();
}
function paint() {
  const s = list[at];
  $("player").hidden = !s;
  document.body.classList.toggle("playing", !!s);
  if (!s) {
    $("player").replaceChildren();
    return;
  }
  $("player").innerHTML = `<div class="line wrap">
 <button class="track plain" data-listen="info">${mini(s)}</button>
 <div class="tools"><button data-listen="previous" aria-label="Previous song">‹</button>
 <button class="primary" data-listen="play">${files.has(s.id) ? "Play" : "Add audio"}</button>
 <button data-listen="next" aria-label="Next song">›</button></div>
 <div class="timeline"><small id="now" role="status">${files.has(s.id) ? "Local audio" : "No audio linked"} · ${at + 1} / ${list.length}</small>
 <input type="range" min="0" max="1000" value="0" aria-label="Playback position" id="seek" disabled></div>
 <input id="volume" aria-label="Volume" type="range" min="0" max="1" step=".01" value="${audio.volume}">
 <button data-listen="queue">Queue</button><button aria-label="Close player" data-listen="stop">×</button></div>`;
  $("volume").oninput = (e) => (audio.volume = Number(e.target.value));
  $("seek").oninput = (e) => {
    if (Number.isFinite(audio.duration))
      audio.currentTime = (audio.duration * Number(e.target.value)) / 1000;
  };
  update();
}
const seconds = (n) =>
  Math.floor(n / 60) + ":" + String(Math.floor(n % 60)).padStart(2, "0");
function update() {
  const play = $("player").querySelector('[data-listen="play"]');
  if (!play || !files.has(list[at].id)) return;
  play.textContent = audio.paused ? "Play" : "Pause";
  if (audio.error) return;
  if (Number.isFinite(audio.duration) && audio.duration > 0) {
    $("seek").disabled = false;
    $("seek").value = (1000 * audio.currentTime) / audio.duration;
    $("now").textContent =
      `Local · ${at + 1}/${list.length} · ${seconds(audio.currentTime)} / ${seconds(audio.duration)}`;
  }
}
for (const name of ["loadedmetadata", "timeupdate", "play", "pause"])
  audio.addEventListener(name, update);
function failed() {
  if (!$("now") || !list[at]) return;
  $("now").textContent = "Cannot play this file. Replace audio in Queue.";
  $("seek").disabled = true;
  toast("Try another supported audio file.");
}
audio.onerror = failed;
audio.onended = () => {
  if (at + 1 < list.length) move(at + 1, true);
};
function play() {
  if (!files.has(list[at].id)) return details(list[at]);
  if (!audio.paused) {
    audio.pause();
    return;
  }
  if (!audio.src) audio.src = files.get(list[at].id);
  audio.play().catch((err) => {
    if (err.name !== "AbortError") failed();
  });
}
function move(i, autoplay = false) {
  stop();
  at = (i + list.length) % list.length;
  paint();
  if (files.has(list[at].id)) {
    audio.src = files.get(list[at].id);
    if (autoplay) play();
  } else if (autoplay) details(list[at]);
}
export function queue(songs, i = 0) {
  list = songs.slice();
  move(i, true);
}
function tracks() {
  sheet(
    `<div class="eyebrow">ON THIS DEVICE</div><h2>Play queue</h2><p>Add your own authorized files to play in order. Playback pauses at missing songs.</p>${list.map((s, i) => `<div class="line">${button("jump", i, mini(s), "track plain")}${button("info", i, files.has(s.id) ? "Replace" : "Add audio")}</div>`).join("")}<hr>${button("listen", "forget", "Clear local audio")}`,
  );
}
export function details(s) {
  selected = s;
  confirmFile = null;
  const idx = edition(s);
  sheet(`<div class="eyebrow">LISTEN</div><div class="track big">${mini(s)}</div>
 <p>${esc([s.album, s.year].filter(Boolean).join(" · "))}</p>
 ${idx >= 0 ? button("apple", idx, "Load Apple Music player", "primary") : "<p>No verified stream for this edition. You can play your own audio or search a music service.</p>"}
 <label class="file">Choose an audio file<input id="file" type="file" accept="audio/*"></label>
 <small>Files stay in this tab. You’ll confirm the recording before it plays.</small>
 <div id="confirm"></div>
 ${files.has(s.id) ? button("listen", "local", "Play local audio", "primary") : ""}
 <hr><h3>Search on a music service</h3>
 <p>These links open an empty search. No song details are sent.</p>
 <div class="tools">${button("listen", "copy", "Copy title & artist")}
 ${link("https://open.spotify.com/search", "Spotify")}${link("https://music.apple.com/in/search", "Apple Music")}${link("https://music.youtube.com/", "YouTube Music")}</div>
 <hr>${button("listen", "sampler", "Explore the Apple Music sampler", "plain")}`);
  $("file").onchange = (e) => {
    confirmFile = e.target.files[0] || null;
    $("confirm").innerHTML = confirmFile
      ? `<p>I have permission to play this file and it matches the song and edition shown above.</p>${button("listen", "attach", "Confirm & play", "primary")}`
      : "";
  };
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const { apple, jump, info, listen } = b.dataset;
  if (apple !== undefined) return sampler(+apple);
  if (jump !== undefined) {
    close();
    return move(+jump, true);
  }
  if (info !== undefined) return details(list[+info]);
  switch (listen) {
    case "sampler":
      return sampler();
    case "attach":
      if (!confirmFile) return;
      if (files.has(selected.id)) URL.revokeObjectURL(files.get(selected.id));
      files.set(selected.id, URL.createObjectURL(confirmFile));
    // Preserve the queue even when adding its next recording from the dialog.
    case "local": {
      const i = list.findIndex((s) => s.id === selected.id);
      close();
      return i < 0 ? queue([selected]) : move(i, true);
    }
    case "copy":
      try {
        await navigator.clipboard.writeText(
          selected.title + " — " + selected.artist,
        );
        b.textContent = "Copied";
      } catch {
        b.textContent = "Select the title above to copy";
      }
      return;
    case "info":
      return details(list[at]);
    case "previous":
      return move(at - 1, !audio.paused);
    case "next":
      return move(at + 1, !audio.paused);
    case "play":
      return play();
    case "queue":
      return tracks();
    case "forget":
      for (const url of files.values()) URL.revokeObjectURL(url);
      files.clear();
      close();
    case "stop":
      stop();
      list = [];
      paint();
  }
});
