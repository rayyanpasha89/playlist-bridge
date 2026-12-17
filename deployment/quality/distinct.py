"""EXP-119. Fill two columns without repeating a track anywhere in five pairs."""

from itertools import islice
from operator import index


def ten_tracks(columns):
    """Only the two ordered top tens are visible to this display rule."""
    ranks = [tuple(map(index, col)) for col in columns]
    if (
        len(ranks) != 2
        or any(len(c) != 10 or len(set(c)) != 10 or min(c) < 0 for c in ranks)
        or ranks[0][0] == ranks[1][0]
    ):
        raise ValueError("Expected two distinct top tens with a valid first pair")
    used = set()
    pairs = []
    for _ in range(5):
        choices = [
            list(islice((i for i, song in enumerate(col) if song not in used), 2))
            for col in ranks
        ]
        left, right = choices
        b, c = ranks[0][left[0]], ranks[1][right[0]]
        if b == c:
            if left[1] - left[0] < right[1] - right[0]:
                b = ranks[0][left[1]]
            else:
                c = ranks[1][right[1]]
        pairs.append((b, c))
        used.update((b, c))
    return pairs
