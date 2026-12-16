"""Rank fusion on the candidate union. Each channel supplies unique, eligible IDs."""

import numpy as np


def compact_fuse(channels):
    """Aggregate in channel order, then sort by descending score and catalog ID.

    Input lists are already unique within each channel and exclude both endpoints.
    """
    ids = np.concatenate([np.asarray(row, dtype=np.intp) for row in channels])
    unique, loc = np.unique(ids, return_inverse=True)
    totals = np.zeros(len(unique))
    weights = np.concatenate([1 / (61 + np.arange(len(row))) for row in channels])
    np.add.at(totals, loc, weights)
    return unique[np.argsort(-totals, kind="stable")[:100]]
