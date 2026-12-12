"""A count-min sketch: fixed memory, one-sided error, no per-key storage.

Each key is hashed into every row of a width x depth table and the estimate is the
minimum of those counters, so a count is never underestimated and overestimates
only when a collision has been hit in every row. With width = ceil(e / epsilon)
and depth = ceil(ln(1 / delta)) the estimate is within epsilon * N of the truth
with probability 1 - delta.
"""
from __future__ import annotations

import hashlib
import math

import numpy as np


class CountMinSketch:
    def __init__(self, epsilon: float = 0.001, delta: float = 0.01, seed: int = 0):
        if not 0.0 < epsilon < 1.0:
            raise ValueError("epsilon must be between 0 and 1")
        if not 0.0 < delta < 1.0:
            raise ValueError("delta must be between 0 and 1")
        self.epsilon = epsilon
        self.delta = delta
        self.seed = seed
        self.width = math.ceil(math.e / epsilon)
        self.depth = math.ceil(math.log(1.0 / delta))
        self.table = np.zeros((self.depth, self.width), dtype=np.int64)
        self.total = 0

    # ---------- hashing ----------
    def _row_index(self, key: str, row: int) -> int:
        digest = hashlib.blake2b(f"{self.seed}:{row}:{key}".encode(), digest_size=8).digest()
        return int.from_bytes(digest, "little") % self.width

    def _indices(self, key: str):
        return [self._row_index(key, row) for row in range(self.depth)]

    # ---------- interface ----------
    def add(self, key: str, count: int = 1):
        if count < 0:
            raise ValueError("count must be non-negative")
        if not isinstance(key, str):
            raise TypeError("keys must be strings")
        for row, column in enumerate(self._indices(key)):
            self.table[row, column] += count
        self.total += count
        return self

    def estimate(self, key: str) -> int:
        return min(int(self.table[row, column]) for row, column in enumerate(self._indices(key)))

    def __getitem__(self, key: str) -> int:
        return self.estimate(key)

    def merge(self, other: "CountMinSketch"):
        if (self.width, self.depth, self.seed) != (other.width, other.depth, other.seed):
            raise ValueError("can only merge sketches with the same shape and seed")
        self.table += other.table
        self.total += other.total
        return self

    @property
    def error_bound(self) -> float:
        """Guaranteed additive error as a fraction of the total count, with prob 1 - delta."""
        return self.epsilon

    def memory_bytes(self) -> int:
        return int(self.table.nbytes)

    def heavy_hitters(self, candidates, threshold_fraction: float = 0.1):
        """Keys whose estimated count is at least threshold_fraction of the total."""
        if self.total == 0:
            return []
        threshold = threshold_fraction * self.total
        return sorted(((key, self.estimate(key)) for key in candidates
                       if self.estimate(key) >= threshold), key=lambda kv: -kv[1])
