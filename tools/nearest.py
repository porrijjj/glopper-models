"""Find the nearest place on a surface for many points at once."""
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property

import numpy as np

from hold_back import THREADS
from model import on_face

TOGETHER = 4       # boxes in the next larger one
FEW = 20_000       # pairs of a point and a face that are all looked at, as sorting takes longer
AT_ONCE = 400_000  # pairs worked on together, to limit memory
POINTS = 1000      # for one thread at a time


class Faces:
    """The faces of a surface, sorted into boxes in larger boxes, so that all far from a point are ruled out at once. What can be the nearest is measured
    exactly, so the answer is the same as from all of them."""

    def __init__(self, corners):
        self.corners, self.middle, self.largest = corners, corners.mean(1), np.abs(corners).max()
        self.reach = np.linalg.norm(corners - self.middle[:, None], axis=2).max(1)
        way = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        size = np.linalg.norm(way, axis=1)
        self.way = np.where((size > 1e-6 * self.reach ** 2)[:, None], way / np.maximum(size, 1e-300)[:, None], 0)  # no way is sure for a sliver
        self.out = np.cross(np.roll(corners, -1, 1) - corners, self.way[:, None])  # of the face over each side
        self.out /= np.maximum(np.linalg.norm(self.out, axis=2, keepdims=True), 1e-300)
        self.side = np.einsum("ijk,ijk->ij", self.out, corners - self.middle[:, None])  # how far each side is from the middle

    @cached_property
    def boxes(self):
        """Which face each of the smallest boxes holds, and from those to the largest: both corners of every box and a place on the surface in it."""
        cell = ((self.middle - self.middle.min(0)) / max(np.ptp(self.middle, 0).max(), 1e-300) * 65535).astype(int)
        order = np.argsort(sum((cell[:, axis] >> bit & 1) << (3 * bit + axis) for bit in range(16) for axis in range(3)), kind="stable")
        levels = [(self.corners.min(1)[order], self.corners.max(1)[order], self.corners[order, 0])]
        while len(levels[-1][0]) > TOGETHER:
            more = (-len(levels[-1][0]) % TOGETHER, 3)
            low, high, spot = (np.concatenate([some, np.full(more, end)]).reshape(-1, TOGETHER, 3) for some, end in zip(levels[-1], (np.inf, -np.inf, np.inf)))
            levels.append((low.min(1), high.max(1), spot[:, 0]))
        return order, levels

    def nearest(self, points):
        """The place on these faces that is nearest to each point, and which face it is on."""
        if len(points) <= POINTS:
            return self.found(points)
        with ThreadPoolExecutor(THREADS) as pool:
            places, faces = zip(*pool.map(self.found, np.array_split(points, -(-len(points) // POINTS))))
        return np.concatenate(places), np.concatenate(faces)

    def found(self, points):
        rows, places, faces = np.arange(len(points)), np.empty_like(points), np.empty(len(points), int)

        def every(count):
            return np.repeat(rows, count), np.tile(np.arange(count), len(rows))
        if len(points) * len(self.corners) <= FEW:
            waiting, order, levels, best = [(-1, *every(len(self.corners)))], np.arange(len(self.corners)), [], np.full(len(points), np.inf)
        else:
            order, levels = self.boxes
            waiting, best = [(len(levels) - 1, *every(len(levels[-1][0])))], np.full(len(points), np.inf)
        while waiting:
            level, row, box = waiting.pop()
            if len(row) > AT_ONCE and row[0] < row[-1]:
                half = np.searchsorted(row, (row[0] + row[-1]) // 2, "right")
                waiting += [(level, row[:half], box[:half]), (level, row[half:], box[half:])]
            elif level < 0:
                self.measure(points, row, order[box], best, places, faces)
            else:
                (low, high, spot), at = levels[level], points[row]
                first, away = np.flatnonzero(np.diff(row, prepend=-1)), spot[box] - at
                best[row[first]] = np.minimum(best[row[first]], np.sqrt(np.minimum.reduceat(np.einsum("ij,ij->i", away, away), first)))
                gap = np.maximum(np.maximum(low[box] - at, at - high[box]), 0)
                near = np.einsum("ij,ij->i", gap, gap) <= self.enough(best[row]) ** 2
                row, box = row[near], box[near]
                if level:
                    row, box = np.repeat(row, TOGETHER), (box[:, None] * TOGETHER + np.arange(TOGETHER)).ravel()
                    real = box < len(levels[level - 1][0])
                    row, box = row[real], box[real]
                waiting.append((level - 1, row, box))
        return places, faces

    def enough(self, best):
        """How near a face has to be to be measured. Rounding never leaves out the nearest."""
        return best * (1 + 1e-9) + 1e-9 * self.largest

    def measure(self, points, row, face, best, places, faces):
        """The nearest of these faces for each of these points."""
        def nearest(row, face):
            there = on_face(points[row], *self.corners[face].transpose(1, 0, 2))
            return there, np.linalg.norm(there - points[row], axis=1)

        def first(*by):
            """The first pair of each point in this order."""
            order = np.lexsort((*by, row))
            return order[np.flatnonzero(np.diff(row[order], prepend=-1))]
        # No place on a face is nearer than its plane is, and along that than its farthest side or the circle around it.
        off = points[row] - self.middle[face]
        high, aside = np.einsum("ij,ij->i", off, self.way[face]), (np.einsum("ij,ikj->ik", off, self.out[face]) - self.side[face]).max(1)
        least = np.sqrt(np.maximum(high ** 2 + np.maximum(aside, 0) ** 2, np.maximum(np.sqrt(np.einsum("ij,ij->i", off, off)) - self.reach[face], 0) ** 2))
        some = first(least)
        best[row[some]] = np.minimum(best[row[some]], nearest(row[some], face[some])[1])
        near = least <= self.enough(best[row])
        row, face = row[near], face[near]
        there, away = nearest(row, face)
        some = first(face, away)
        places[row[some]], faces[row[some]] = there[some], face[some]


def nearest_face(points, corners):
    """The same for faces that are used once."""
    return (corners if isinstance(corners, Faces) else Faces(corners)).nearest(points)
