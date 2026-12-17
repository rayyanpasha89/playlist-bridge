// Original miniature record sleeves. No remote artwork or provider identifiers.
export const $ = (id) => document.getElementById(id);
export const esc = (s) =>
  String(s ?? "").replace(
    /[<&>"']/g,
    (x) =>
      ({ "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "&": "&amp;" })[
        x
      ],
  );
export const tidy = (n) => Number(n).toLocaleString("en-US");
export const modes = {
  blend: "Balanced",
  boost: "Wider search",
  distinct: "No repeats",
  discover: "More discovery",
  popular: "Popular picks",
  tags: "By style",
};
export function options(dict, v) {
  return Object.entries(dict)
    .map(
      ([k, label]) =>
        `<option value="${esc(k)}" ${k === String(v) ? "selected" : ""}>${esc(label)}</option>`,
    )
    .join("");
}
export function press(e, on) {
  e.setAttribute("aria-pressed", String(!!on));
}
export function button(key, value, label, cls = "") {
  return `<button class="${cls}" data-${key}="${esc(value)}">${label}</button>`;
}
export function sheet(html) {
  $("sheet").innerHTML = html;
  if (!$("modal").open) $("modal").showModal();
  $("modal").scrollTop = 0;
}
export function close() {
  $("modal").close();
}
let timer;
export function toast(msg) {
  clearTimeout(timer);
  $("toast").textContent = msg;
  timer = setTimeout(() => ($("toast").textContent = ""), 3800);
}
export async function api(path, body) {
  const res = await fetch("/v1/" + path, {
    signal: AbortSignal.timeout(8500),
    ...(body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {}),
  });
  if (!res.ok) throw new Error(String(res.status));
  const data = await res.json();
  if (data.version !== "bridge/2") throw new Error("version");
  return data;
}
export function art(song) {
  const t = (song.id * 173 + 137) % 997;
  const palettes = [
    ["#fcbb84", "#ed5a47", "#451738", "#ffe6af"],
    ["#799dab", "#253762", "#12233b", "#d1dfcb"],
    ["#c3b1ff", "#755de8", "#29205b", "#ffeece"],
    ["#ef647d", "#c03968", "#35184c", "#ffbf74"],
    ["#a9d9bc", "#287675", "#0f4246", "#efffaa"],
    ["#eee0be", "#a55a41", "#3d1825", "#ffa466"],
    ["#ae97c4", "#7a4471", "#2f1735", "#ffd8db"],
  ];
  const [a, b, c, d] = palettes[t % palettes.length],
    n = 15 + (t % 59),
    y = 16 + (t % 42);
  const bands = Array.from(
    { length: 11 },
    (_, i) =>
      `<path d="M-10 ${i * 4 + 38} Q${n} ${i * 5 + 9} 60 ${i * 4 + 52} T125 ${i * 3 + 42}" fill="none" stroke="${i % 3 ? c : d}" stroke-width="1.4"/>`,
  ).join("");
  let shape = [
    `<circle cx="${n}" cy="38" r="27" fill="${d}"/><path d="M0 65 L36 33 69 74 100 43V100H0" fill="${b}"/><path d="M0 69Q34 47 75 77L100 59V100H0" fill="${c}"/>${bands}`,
    `<rect x="10" y="10" width="80" height="80" fill="${c}"/><circle cx="48" cy="45" r="32" fill="${d}"/><circle cx="${n}" cy="42" r="22" fill="${b}"/>${bands}`,
    Array.from(
      { length: 15 },
      (_, i) =>
        `<ellipse cx="50" cy="50" rx="39" ry="${y * 0.42}" transform="rotate(${i * 12} 50 50)" stroke="${i % 2 ? b : c}" stroke-width="1.5" fill="none"/>`,
    ).join("") + `<circle cx="50" cy="50" r="10" fill="${d}"/>`,
    `<path d="M0 0H68L19 100H0" fill="${b}"/><path d="M0 95L90 9 100 86 32 100Z" fill="${c}"/><circle cx="${n}" cy="${y}" r="21" fill="${d}"/><path d="M0 89L100 51V100H0Z" fill="${b}" opacity=".7"/>`,
    `<circle cx="${n}" cy="${y}" r="38" fill="${b}"/><circle cx="${100 - n}" cy="55" r="30" fill="${d}"/><path d="M0 16Q${n} 90 100 36V100H0" fill="${c}"/>${bands}`,
  ][t % 5];
  return `<svg class="art" aria-hidden="true" viewBox="0 0 100 100"><rect width="100" height="100" fill="${a}"/>${shape}<g fill="${d}"><rect x="6" y="7" width="15" height="2"/><rect x="6" y="11" width="7" height="1"/></g></svg>`;
}
export function songName(s) {
  return `<span class="name"><b>${esc(s.title)}</b><small>${esc(s.artist)}</small></span>`;
}
export function mini(s) {
  return art(s) + songName(s);
}
export function download(name, songs) {
  const url = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          {
            name,
            tracks: songs.map(({ title, artist, album, year }) => ({
              title,
              artist,
              album,
              year,
            })),
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
  );
  const a = document.createElement("a");
  a.download = "Playlist-Bridge.json";
  a.href = url;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
