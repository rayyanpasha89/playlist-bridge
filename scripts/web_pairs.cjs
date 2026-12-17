/** All possible ordered endpoints and energy settings for the small web library. */
"use strict";
const assert = require("node:assert/strict");
const { library, suggest, validTrack, identity } = require("../web/music.js");
assert.equal(library.length, 72);
assert.equal(new Set(library.map(identity)).size, library.length);
assert(library.every(validTrack));
assert.throws(() => suggest(library, library[0], library[0], 0));
assert.throws(() => suggest(library, library[0], library[1], 2));
assert(!validTrack({ ...library[0], energy: 0 }));
assert(!validTrack({ ...library[0], artist: "\udc00" }));
let count = 0;
for (const a of library) {
  for (const d of library) {
    if (a === d) continue;
    for (const curve of [-1, 0, 1]) {
      const rows = suggest(library, a, d, curve);
      assert.equal(rows.length, 5);
      const used = new Set([a, d]);
      let previous = 0;
      for (const row of rows) {
        const [first, b, c, last] = row.tracks;
        assert(first === a && last === d);
        assert(row.penalty >= previous && Number.isFinite(row.penalty));
        assert(row.target.every((n) => n >= 1 && n <= 5));
        previous = row.penalty;
        used.add(b);
        used.add(c);
      }
      assert.equal(used.size, 12);
      count++;
    }
  }
}
assert.equal(count, 15336);
console.log(count, "ordered builds produced five valid bridges and ten unique middle songs each.");
