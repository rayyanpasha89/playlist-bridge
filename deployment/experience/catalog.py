"""Bounded, paged browsing over the verified in-memory training catalog."""

from collections import defaultdict
from functools import lru_cache
from heapq import nsmallest

from deployment.studio.model import normalize, text
from mlops.bundle import require

STYLES = (
    "rock",
    "indie",
    "electronic",
    "pop",
    "jazz",
    "soul",
    "hip-hop",
    "folk",
    "ambient",
    "classical",
    "metal",
    "punk",
    "blues",
    "piano",
    "dance",
    "reggae",
    "acoustic",
    "country",
    "alternative",
    "funk",
    "instrumental",
    "r&b",
)
PAGE = 24


def near(word, target):
    """Accept one substitution, insertion, deletion or adjacent transposition."""
    if abs(len(word) - len(target)) > 1:
        return False
    if len(word) < len(target):
        word, target = target, word
    for i, (x, y) in enumerate(zip(word, target)):
        if x == y:
            continue
        if len(word) > len(target):
            return word[i + 1 :] == target[i:]
        return word[i + 1 :] == target[i + 1 :] or (
            word[i : i + 2][::-1] == target[i : i + 2]
            and word[i + 2 :] == target[i + 2 :]
        )
    return True


class Shelf:
    def __init__(self, studio):
        self.songs = studio.songs
        self.pop = studio.base.app.service.c.popularity
        self.order = tuple(int(i) for i in studio.base.cold.popular)
        self.audiences = studio.extra.union.t.astype("float32")
        self.displays = defaultdict(set)
        self.words = defaultdict(list)
        self.entries = []
        self.columns = {}
        for label in STYLES:
            col = studio.base.cold.vocab.get(label)
            if col is not None:
                self.columns[label] = col
                self.displays[label] = set(studio.base.cold.tags[col].indices.tolist())
        for song, (title, artist, _) in zip(
            self.songs, studio.catalog.tokens, strict=True
        ):
            album = normalize(song["album"])
            self.entries.append((title, artist, album))
            for word in set(f"{title} {artist} {album}".split()):
                self.words[word].append(song["id"])
        self.prefixes = defaultdict(list)
        for word in self.words:
            self.prefixes[word[:2]].append(word)
        self.all_ids = frozenset(self.order)
        self.lookup = lru_cache(48)(self._lookup)
        self.related = lru_cache(16)(self._related)

    def labels(self, i):
        return [x for x, entries in self.displays.items() if i in entries]

    def item(self, i):
        return {**self.songs[i], "tags": self.labels(i)[:4]}

    def _lookup(self, term):
        pieces = term.split()
        exact, adjusted = None, []
        for part in pieces:
            if len(part) == 1:
                vocab = (w for w in self.words if w.startswith(part))
            else:
                vocab = (
                    w for w in self.prefixes.get(part[:2], ()) if w.startswith(part)
                )
            ids = {i for word in vocab for i in self.words[word]}
            if not ids and 4 <= len(part) <= 30:
                options = nsmallest(
                    4,
                    (
                        w
                        for w in self.words
                        if abs(len(w) - len(part)) <= 1 and near(w, part)
                    ),
                    key=lambda w: (-len(self.words[w]), w),
                )
                if options:
                    ids = {i for w in options for i in self.words[w]}
                    adjusted.append(options[0])
            exact = ids if exact is None else exact.intersection(ids)
            if not exact:
                break
        return frozenset(exact or ()), adjusted

    def _related(self, song):
        # Membership can span gaps. It never licenses an adjacency claim.
        overlap = (self.audiences[song] @ self.audiences.T).tocoo()
        return {
            int(i): int(n)
            for i, n in zip(overlap.col, overlap.data, strict=True)
            if i != song and n > 0
        }

    def page(self, body):
        require(
            isinstance(body, dict)
            and set(body) <= {"q", "tag", "sort", "page", "decade", "related"},
            "Browse fields",
        )
        query, tag = body.get("q", ""), body.get("tag", "")
        how, page = body.get("sort", "popular"), body.get("page", 0)
        decade, related = body.get("decade", 0), body.get("related")
        require(
            isinstance(query, str)
            and len(query) <= 80
            and isinstance(tag, str)
            and (not tag or tag in self.displays)
            and how in ("popular", "title", "artist", "year")
            and type(page) is int
            and 0 <= page <= len(self.songs) // PAGE
            and type(decade) is int
            and decade in (0, *range(1900, 2030, 10))
            and (related is None or type(related) is int and related in self.all_ids),
            "Browse input",
        )
        term = normalize(text(query)) if query else ""
        require(
            not query or (len(term) >= 2 and len(term.split()) <= 8), "Search length"
        )
        matches, adjusted = self.lookup(term) if term else (self.all_ids, [])
        if tag:
            matches = matches.intersection(self.displays[tag])
        if decade:
            matches = [
                i for i in matches if (self.songs[i]["year"] or 0) // 10 * 10 == decade
            ]
        overlap = self.related(related) if related is not None else {}
        if related is not None:
            matches = [i for i in matches if i in overlap]
        start = page * PAGE

        def key(i):
            fields = self.entries[i]
            if how in ("title", "artist"):
                return (fields[how == "artist"], i)
            if how == "year":
                return (-(self.songs[i]["year"] or 0), i)
            relevance = (
                0
                if term in fields[:2]
                else 1
                if any(s.startswith(term) for s in fields[:2])
                else 2
            )
            return (relevance, -overlap.get(i, 0), -int(self.pop[i]), i)

        if how == "popular" and not term and related is None:
            pool = (
                self.order
                if matches is self.all_ids
                else [i for i in self.order if i in matches]
            )
        else:
            pool = sorted(matches, key=key)
        return {
            "items": [
                {**self.item(i), "together": overlap.get(i)}
                for i in pool[start : start + PAGE]
            ],
            "page": page,
            "total": len(pool),
            "more": start + PAGE < len(pool),
            "approximate": bool(adjusted),
        }
