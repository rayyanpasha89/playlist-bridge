"use strict";

// Independent editorial examples. No import from the historical training catalog.
// Energy is a subjective 1–5 label for the recording, not a measured audio feature.
const library = [
  ["Fake Plastic Trees", "Radiohead", "indie rock", 2],
  ["The Scientist", "Coldplay", "piano rock", 2],
  ["Dreams", "Fleetwood Mac", "pop rock", 3],
  ["Space Song", "Beach House", "indie electronic", 2],
  ["Yellow", "Coldplay", "pop rock", 3],
  ["No Surprises", "Radiohead", "indie rock", 2],
  ["First Day of My Life", "Bright Eyes", "folk indie", 2],
  ["Holocene", "Bon Iver", "folk indie", 1],
  ["Fast Car", "Tracy Chapman", "folk soul", 2],
  ["Landslide", "Fleetwood Mac", "folk rock", 1],
  ["Vienna", "Billy Joel", "piano pop", 2],
  ["Somewhere Only We Know", "Keane", "piano rock", 3],
  ["Chasing Cars", "Snow Patrol", "indie rock", 3],
  ["Heartbeats", "José González", "acoustic folk", 1],
  ["Skinny Love", "Birdy", "piano acoustic", 2],
  ["Bloom", "The Paper Kites", "acoustic indie", 1],
  ["Come Away with Me", "Norah Jones", "piano jazz", 1],
  ["At Last", "Etta James", "jazz soul", 2],
  ["Feeling Good", "Nina Simone", "jazz soul", 3],
  ["Lovely Day", "Bill Withers", "soul funk", 3],
  ["Put Your Records On", "Corinne Bailey Rae", "soul pop", 3],
  ["Pink + White", "Frank Ocean", "soul r&b", 2],
  ["Good Days", "SZA", "r&b soul", 2],
  ["Redbone", "Childish Gambino", "funk soul", 3],
  ["Get Lucky", "Daft Punk", "dance funk", 4],
  ["One More Time", "Daft Punk", "dance electronic", 5],
  ["Midnight City", "M83", "indie electronic", 4],
  ["Intro", "The xx", "indie electronic", 2],
  ["Sunset Lover", "Petit Biscuit", "electronic dance", 2],
  ["A Moment Apart", "ODESZA", "electronic dance", 3],
  ["Blinding Lights", "The Weeknd", "pop electronic", 5],
  ["Levitating", "Dua Lipa", "pop dance", 4],
  ["Dancing Queen", "ABBA", "pop dance", 4],
  ["September", "Earth, Wind & Fire", "dance funk", 5],
  ["As It Was", "Harry Styles", "pop indie", 4],
  ["Espresso", "Sabrina Carpenter", "pop funk", 4],
  ["Birds of a Feather", "Billie Eilish", "pop indie", 3],
  ["Ocean Eyes", "Billie Eilish", "pop electronic", 2],
  ["Anti-Hero", "Taylor Swift", "electronic pop", 3],
  ["Cruel Summer", "Taylor Swift", "dance pop", 5],
  ["Dog Days Are Over", "Florence + The Machine", "indie pop", 5],
  ["Electric Feel", "MGMT", "indie funk", 4],
  ["The Less I Know the Better", "Tame Impala", "rock funk", 4],
  ["Do I Wanna Know?", "Arctic Monkeys", "indie rock", 3],
  ["Mr. Brightside", "The Killers", "indie rock", 5],
  ["Everlong", "Foo Fighters", "rock alternative", 5],
  ["Smells Like Teen Spirit", "Nirvana", "rock alternative", 5],
  ["Come As You Are", "Nirvana", "rock alternative", 3],
  ["In the End", "Linkin Park", "rock rap", 4],
  ["Lose Yourself", "Eminem", "rap hip-hop", 5],
  ["Sunflower", "Post Malone & Swae Lee", "hip-hop pop", 3],
  ["Nights", "Frank Ocean", "r&b hip-hop", 3],
  ["Kasoor", "Prateek Kuhad", "indie acoustic", 2],
  ["Kho Gaye Hum Kahan", "Jasleen Royal & Prateek Kuhad", "indie acoustic", 2],
  ["Baarishein", "Anuv Jain", "acoustic folk", 1],
  ["Husn", "Anuv Jain", "acoustic indie", 2],
  ["Iktara", "Kavita Seth & Amitabh Bhattacharya", "hindi folk", 2],
  ["Kun Faya Kun", "A. R. Rahman, Javed Ali & Mohit Chauhan", "hindi sufi", 3],
  ["Arziyan", "Javed Ali & Kailash Kher", "sufi hindi", 2],
  ["Chaiyya Chaiyya", "Sukhwinder Singh & Sapna Awasthi", "hindi dance", 5],
  ["Ilahi", "Arijit Singh", "hindi pop", 4],
  ["Tum Hi Ho", "Arijit Singh", "hindi piano", 2],
  ["Agar Tum Saath Ho", "Alka Yagnik & Arijit Singh", "hindi piano", 2],
  ["Jashn-E-Bahaaraa", "Javed Ali", "hindi acoustic", 2],
  ["Patakha Guddi", "Nooran Sisters", "sufi folk", 5],
  ["Udd Gaye", "Ritviz", "electronic hindi", 4],
  ["Gul", "Anuv Jain", "indie folk", 2],
  ["Pasoori", "Ali Sethi & Shae Gill", "pop folk", 3],
  ["Brown Munde", "AP Dhillon, Gurinder Gill & Shinda Kahlon", "hip-hop rap", 4],
  ["Born to Shine", "Diljit Dosanjh", "pop hip-hop", 4],
  ["Malare", "Vijay Yesudas", "acoustic folk", 2],
  ["Why This Kolaveri Di", "Dhanush", "pop acoustic", 3],
].map(([title, artist, styles, energy]) => ({ title, artist, styles: styles.split(" "), energy }));

const normalize = (s) =>
  s.normalize("NFKD").replace(/\p{M}/gu, "").trim().toLowerCase().replace(/\s+/g, " ");
const identity = (t) => JSON.stringify([normalize(t.title), normalize(t.artist)]);
const common = (x, y) => x.styles.filter((s) => y.styles.includes(s));
const cost = (x, y) => (common(x, y).length ? 0 : 0.75);
const styleNames = [...new Set(library.flatMap((t) => t.styles))].sort();

function validTrack(t) {
  return (
    t &&
    [t.title, t.artist].every(
      (s) =>
        typeof s === "string" &&
        normalize(s) &&
        s.length <= 100 &&
        !/[\ud800-\udfff]/u.test(s) &&
        !/[\x00-\x1f\x7f]/.test(s),
    ) &&
    Array.isArray(t.styles) &&
    t.styles.length > 0 &&
    t.styles.length <= 2 &&
    t.styles.every((s) => styleNames.includes(s)) &&
    Number.isInteger(t.energy) &&
    t.energy >= 1 &&
    t.energy <= 5
  );
}

function suggest(catalog, a, d, curve) {
  if (![-1, 0, 1].includes(curve) || identity(a) === identity(d))
    throw new Error("Choose different songs.");
  const target = [1, 2].map((i) =>
    Math.min(5, Math.max(1, ((3 - i) * a.energy + i * d.energy) / 3 + curve)),
  );
  const outer = new Set([identity(a), identity(d)]);
  const eligible = catalog.filter((t) => !outer.has(identity(t)));
  const rows = [];
  const outerArtists = [a.artist, d.artist].map(normalize);
  const artists = new Map(eligible.map((t) => [t, normalize(t.artist)]));
  for (const b of eligible) {
    for (const c of eligible) {
      if (b === c) continue;
      const repeats = 4 - new Set([...outerArtists, artists.get(b), artists.get(c)]).size;
      const error = Math.abs(b.energy - target[0]) + Math.abs(c.energy - target[1]);
      const penalty = error + cost(a, b) + cost(b, c) + cost(c, d) + repeats * 1.5;
      rows.push({ tracks: [a, b, c, d], penalty, target });
    }
  }
  // Stable ties use the order in the example library. Keep ten different middle songs.
  rows.sort((x, y) => x.penalty - y.penalty);
  const seen = new Set(),
    choices = [];
  for (const row of rows) {
    const [, b, c] = row.tracks;
    if (seen.has(b) || seen.has(c)) continue;
    seen.add(b);
    seen.add(c);
    choices.push(row);
    if (choices.length === 5) break;
  }
  return choices;
}
if (typeof module !== "undefined") module.exports = { library, suggest, validTrack, identity };
