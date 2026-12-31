"""How open a place on the clay is: which share of all the light around the model reaches it."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import numpy as np

from hold_back import THREADS

LINES, ACROSS = 64, 224  # how many lines the model is looked at along, each from both ends, and how many steps its longest side has
CLOSE, BESIDE = 0.4, 0.5  # what share of the model a close-up shows at most, and how much around it can cover something, as a share of what it shows
GRID = 180  # how many places across a picture it is worked out for
SPREAD = 1, 2, 4  # each time it is evened out, how many of those places apart the neighbors are


def lines():
    """Ways spread evenly over half a ball, each with two ways across it."""
    up = 1 - (np.arange(LINES) + 0.5) / LINES
    turn, flat = np.arange(LINES) * np.pi * (3 - 5 ** 0.5), np.sqrt(1 - up ** 2)
    way = np.stack([flat * np.cos(turn), up, flat * np.sin(turn)], 1)
    one = np.stack([np.sin(turn), 0 * turn, -np.cos(turn)], 1)
    return np.stack([one, np.cross(way, one), way], 2).astype("f4")


def within(corners, half):
    """The faces that reach into a space this large on each side of the middle. Large ones are split until only the pieces near it are left."""
    kept = []
    while len(corners):
        corners = corners[((corners.min(1) <= half) & (corners.max(1) >= -half)).all(1)]
        sides = ((corners - corners[:, [1, 2, 0]]) ** 2).sum(2)
        large = sides.max(1) > (2 * half.max()) ** 2
        kept.append(corners[~large])
        corners, first = corners[large], sides[large].argmax(1)
        a, b, c = (corners[np.arange(len(corners)), (first + n) % 3] for n in range(3))
        corners = np.concatenate([np.stack([a, (a + b) / 2, c], 1), np.stack([(a + b) / 2, b, c], 1)])
    return np.concatenate(kept) if kept else corners


def spots(corners, step):
    """Places all over these faces, about `step` apart at most, and only one in each cube of that size."""
    if not len(corners):
        return np.zeros((0, 3), "f4")
    longest = np.sqrt(((corners - corners[:, [1, 2, 0]]) ** 2).sum(2).max(1))
    sides, found = np.maximum(np.ceil(longest / step), 1).astype(int), []
    for n in np.unique(sides):
        some, (i, j) = corners[sides == n], np.divmod(np.arange((n + 1) ** 2), n + 1)
        share = (np.stack([i, j, n - i - j], 1)[i + j <= n] / n).astype("f4")
        if n == 1:  # small faces share their corners with others
            share = np.full((1, 3), 1 / 3, "f4")
        for few in np.array_split(some, len(some) * len(share) // 500_000 + 1):
            found.append(np.einsum("ij,kjl->kil", share, few).reshape(-1, 3))
    found = np.concatenate(found)
    cube = ((found - found.min(0)) / step).astype(int)
    taken = np.full(cube.max(0) + 1, -1, "i4")
    taken[tuple(cube.T)] = np.arange(len(found))
    return found[taken[taken >= 0]]


def fill(deep):
    """Close gaps of one step between places that lie on both sides of it, or light would leak through the clay there."""
    inner = deep[1:-1, 1:-1]
    sides = (deep[1:-1, :-2], deep[1:-1, 2:]), (deep[:-2, 1:-1], deep[2:, 1:-1]), (deep[:-2, :-2], deep[2:, 2:]), (deep[:-2, 2:], deep[2:, :-2])
    np.maximum(inner, np.max([np.minimum(*pair) for pair in sides], 0), out=inner)


class Openness:
    """How far the clay between two corners of a space reaches along each line, in both ways."""

    def __init__(self, parts, low, high):
        self.middle, self.size, self.step = (low + high) / 2, high - low, max((high - low).max() / ACROSS, 1e-9)
        faces = [within((p.points[p.faces] - self.middle).astype("f4"), self.size / 2) for p in parts]
        places = spots(np.concatenate(faces), self.step)
        places = places[(np.abs(places) <= self.size / 2 + self.step).all(1)]
        self.half = int(np.linalg.norm(high - low) / 2 / self.step) + 4
        self.lines = lines()
        self.reach = np.full((LINES, 2, (2 * self.half + 1) ** 2), -np.inf, "f4")

        def look(line, both):
            here, deep = self.seen(places @ line)
            np.maximum.at(both[0], here, deep)
            np.maximum.at(both[1], here, -deep)
            for one in both:
                fill(one.reshape(2 * self.half + 1, -1))
        with ThreadPoolExecutor(THREADS) as pool:
            list(pool.map(look, self.lines, self.reach))

    def holds(self, places):
        return (np.abs(places - self.middle) <= self.size / 2 + self.step).all(1)

    def seen(self, q):
        a, b = np.clip(np.rint(q[:, :2].T / self.step) + self.half, 0, 2 * self.half).astype("i4")
        return a * (2 * self.half + 1) + b, q[:, 2]

    def __call__(self, places, ways):
        """For places on the clay and the way it faces there: from 0 where no light gets in to 1 where nothing is in the way."""
        ways = ways.astype("f4")
        at, free, most = (places - self.middle).astype("f4") + ways * 1.5 * self.step, 0, 0
        for line, (far, near) in zip(self.lines, self.reach):
            here, deep = self.seen(at @ line)
            facing = ways @ line[:, 2]
            free = free + np.where(facing > 0, far[here] < deep, near[here] < -deep) * np.abs(facing)
            most = most + np.abs(facing)
        return free / most


KEPT, ONE = [], Lock()


def space(parts, middle, shown):
    """The clay around a close-up, or the whole model if more of it shows, or if `shown` is 0. Every picture of the same place shares it."""
    low, high = np.min([p.points.min(0) for p in parts], 0), np.max([p.points.max(0) for p in parts], 0)
    if 0 < shown < CLOSE * (high - low).max():
        near = np.maximum(low, middle - shown * (0.5 + BESIDE)), np.minimum(high, middle + shown * (0.5 + BESIDE))
        low, high = near if (near[0] <= near[1]).all() else (low, high)  # it may show only what lies far behind its middle
    shapes = [a for p in parts for a in (p.points, p.faces)]
    with ONE:
        for known, *box, clay in KEPT:
            if len(known) == len(shapes) and all(a is b for a, b in zip(known, shapes)) and np.array_equal(box, (low, high)):
                return clay
        clay = Openness(parts, low, high)
        KEPT[:] = [*KEPT[-3:], (shapes, low, high, clay)]
        return clay


def alike(places, ways, others, theirs, far):
    """How much two places lie on one smooth surface, from 0 to 1. `far` is how many meters apart they may be across it."""
    off = np.abs(((others - places) * (ways + theirs)).sum(-1)) / 2
    return np.maximum(1 - off / far, 0) * np.maximum((ways * theirs).sum(-1), 0)


def open_at(parts, middle, shown, row, column, places, ways, deep):
    """How open the clay is at these pixels of a picture that shows this much around `middle`. It changes slowly along a surface, so it is worked out for
    some of them and goes from there to the others. Only where less than `deep` gets in does it have to be exact."""
    parts = [p for p in parts if len(p.faces)]  # one that lies beside the picture has nothing left in it
    every = max(1, round(max(np.ptp(row), np.ptp(column)) / GRID))
    some = np.flatnonzero((row % every == 0) & (column % every == 0))
    clay, rest = space(parts, middle, shown), None
    edge = 2 * max(SPREAD)
    wide = column.max() // every + 2 + 2 * edge
    cells = (row.max() // every + 2 + 2 * edge) * wide
    at, way, light = np.zeros((cells, 3)), np.zeros((cells, 3)), np.ones(cells)

    def measure(places, ways):
        nonlocal rest
        found, out = clay(places, ways), ~clay.holds(places)
        if out.any():  # behind or in front of what the close-up shows
            rest = rest or space(parts, middle, 0)
            found[out] = rest(places[out], ways[out])
        return found

    spot = (row[some] // every + edge) * wide + column[some] // every + edge
    at[spot], way[spot], light[spot] = places[some], ways[some], measure(places[some], ways[some])
    far = 2 * clay.step
    low = np.flatnonzero(light < 2 * deep)
    for apart in SPREAD:
        total, count = 0, 1e-9
        for down, right in np.ndindex(5, 5):
            near = low + ((down - 2) * wide + right - 2) * apart
            share = alike(at[low], way[low], at[near], way[near], far)
            total, count = total + share * light[near], count + share
        light[low] = total / count
    (down, y), (right, x) = np.divmod(row, every), np.divmod(column, every)
    cell, found = (down + edge) * wide + right + edge, np.ones(len(row))
    empty = (way == 0).all(1)
    ask = np.flatnonzero(np.any([(light[cell + n] < deep) | empty[cell + n] for n in (0, 1, wide, wide + 1)], 0))
    total, count = 0, 1e-9
    for j, i in np.ndindex(2, 2):
        near = cell[ask] + j * wide + i
        share = alike(places[ask], ways[ask], at[near], way[near], far) * (np.abs(1 - j - y[ask] / every) * np.abs(1 - i - x[ask] / every) + 1e-3)
        total, count = total + share * light[near], count + share
    found[ask] = total / count
    lone = ask[count < 0.02]
    if len(lone):  # nothing of the same surface near enough
        found[lone] = measure(places[lone], ways[lone])
    return found
