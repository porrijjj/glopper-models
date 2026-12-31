"""How open a place on the clay is: which share of all the light around the model reaches it."""
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import numpy as np

from hold_back import THREADS

LINES, ACROSS = 64, 224  # how many lines the model is looked at along, each from both ends, and how many steps its longest side has
CLOSE, BESIDE = 0.4, 0.25  # what share of the model a close-up shows at most, and how much around it can cover something, as a share of what it shows
FINE = 6  # how many steps of a space clay has to be away at least, to be measured with it
GRID = 180  # how many places across a picture it is worked out for
SPREAD = 2, 1  # each time it is evened out, how many of those places apart the neighbors are. Last the ones side by side, or a grid would stay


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
    most = np.minimum(deep[1:-1, :-2], deep[1:-1, 2:])
    for one, other in (deep[:-2, 1:-1], deep[2:, 1:-1]), (deep[:-2, :-2], deep[2:, 2:]), (deep[:-2, 2:], deep[2:, :-2]):
        np.maximum(most, np.minimum(one, other), out=most)
    np.maximum(inner, most, out=inner)


Clay = namedtuple("Clay", "middle size step places")  # places all over the clay in a space, `step` apart and seen from its middle


def sampled(parts, low, high, step):
    """The clay between two corners."""
    middle, size = (low + high) / 2, high - low
    corners = []
    for p in parts:
        off = p.points - middle
        beside = np.where(off < -size / 2, (1, 2, 4), 0) + np.where(off > size / 2, (8, 16, 32), 0)  # one number for each side a point lies beyond
        a, b, c = beside.sum(1).astype("u1")[p.faces].T
        corners.append(within(off[p.faces[a & b & c == 0]].astype("f4"), size / 2))  # not the faces that lie beyond one side with all corners
    places = spots(np.concatenate(corners), step)
    return Clay(middle, size, step, places[(np.abs(places) <= size / 2 + step).all(1)])


class Openness:
    """How far the clay in a space reaches along each line, in both ways, and so how open places on it are."""

    def __init__(self, clay):
        self.middle, self.size, self.step, places = clay
        self.half = int(np.linalg.norm(self.size) / 2 / self.step) + 4
        self.reach = np.full((LINES, 2, (2 * self.half + 1) ** 2), -np.inf, "f4")

        def look(line, both):
            here, deep = self.seen(places @ line)
            np.maximum.at(both[0], here, deep)
            np.maximum.at(both[1], here, -deep)
            for one in both:
                fill(one.reshape(2 * self.half + 1, -1))
        with ThreadPoolExecutor(THREADS) as pool:
            list(pool.map(look, lines(), self.reach))

    def seen(self, q):
        a, b = (np.clip(q[:, n] * (1 / self.step) + (self.half + 0.5), 0, 2 * self.half).astype("i4") for n in (0, 1))
        return a * (2 * self.half + 1) + b, q[:, 2]

    def free(self, places, ways, beyond):
        """Along which lines nothing covers these places that lies farther than `beyond` from them. It gives a function for each line."""
        at = (places - self.middle).astype("f4") + ways * min(1.5 * self.step, beyond / 4 or np.inf)  # a little above the clay, or it would cover itself

        def along(number, line, facing):
            here, deep = self.seen(at @ line)
            far, near = self.reach[number]
            return np.where(facing > 0, far[here] < deep + beyond, near[here] < beyond - deep)
        return along


def openness(places, ways, spaces):
    """For places on the clay and the way it faces there: from 0 where no light gets in to 1 where nothing is in the way. `spaces` are pairs of what
    can cover them and how far away it has to be at least."""
    ways, free, most = ways.astype("f4"), 0, 0
    spaces = [space.free(places, ways, beyond) for space, beyond in spaces]
    for number, line in enumerate(lines()):
        facing = ways @ line[:, 2]
        free = free + np.all([along(number, line, facing) for along in spaces], 0) * np.abs(facing)
        most = most + np.abs(facing)
    return free / most


KEPT, ONE = [], Lock()


def known(parts):
    """What was already measured of a model: the clay of all of it, and spaces by their name. Every picture of the same model shares it."""
    shapes = [a for p in parts for a in (p.points, p.faces)]
    found = next((some for some in KEPT if len(some[0]) == len(shapes) and all(a is b for a, b in zip(some[0], shapes))), None)
    if not found:
        low, high = np.min([p.points.min(0) for p in parts], 0), np.max([p.points.max(0) for p in parts], 0)
        found = shapes, sampled(parts, low, high, max((high - low).max() / ACROSS, 1e-9)), {}
        KEPT[:] = [*KEPT[-3:], found]
    return found[1:]


def space(parts, low=None, high=None, step=None):
    """The clay between two corners, in places `step` apart, or all of it."""
    name = None if step is None else (*low, *high, step)
    with ONE:
        clay, spaces = known(parts)
        if name in spaces:
            return spaces[name]
    if name:
        ends = clay.middle - clay.size / 2, clay.middle + clay.size / 2
        clay = sampled(parts, np.clip(low, *ends), np.clip(high, *ends), step)
    with ONE:  # one after the other, as each keeps all threads busy
        if name not in spaces:
            for old in [n for n in spaces if n][:-7]:
                del spaces[old]
            spaces[name] = Openness(clay)
        return spaces[name]


def around(parts, middle, wide, beyond):
    """What can cover the places at most `wide` from the middle on each axis from farther away than `beyond`, as pairs for `openness`. The farther away, the
    coarser it is measured, but always so finely that the clay right beside a place does not count as something over it."""
    with ONE:
        coarse = known(parts)[0].step
    if coarse <= beyond / FINE:
        return [(space(parts), beyond)]
    half = 1.5 ** np.ceil(np.log(12 * beyond) / np.log(1.5))
    near = np.rint(middle / (half / 3)) * half / 3  # so that pictures of one place share it
    return [(space(parts, near - half, near + half, 2 * half / ACROSS), beyond), *around(parts, middle, wide, half - half / 6 - wide)]


def measuring(parts, middle, shown, places):
    """How far apart the clay is measured for a picture that shows this much around the middle and these places, and a function that tells how open some of
    them are. What lies far before or behind the middle gets spaces of its own."""
    with ONE:
        clay = known(parts)[0]
    if shown >= CLOSE * clay.size.max():
        return clay.step, lambda places, ways: openness(places, ways, [(space(parts), 0)])
    found, left, wide = [], places, shown
    while len(left):
        near = np.abs(left - middle).max(1) <= wide
        if near.any():
            low, high = left[near].min(0), left[near].max(0)
            found.append((low, high, [(space(parts, low - wide * BESIDE, high + wide * BESIDE, 2 * wide / ACROSS), 0), *around(parts, (low + high) / 2, wide, wide * BESIDE)]))
            left = left[~near]
        if len(left):
            middle = left[np.abs(left - np.median(left, 0)).max(1).argmin()]
            wide *= 1 + (len(found) > 1)  # so that a few are enough

    def measure(places, ways):
        light, todo = np.ones(len(places)), np.ones(len(places), bool)
        for low, high, spaces in found:
            inside = np.flatnonzero(todo & ((places >= low) & (places <= high)).all(1))
            light[inside], todo[inside] = openness(places[inside], ways[inside], spaces), False
        return light
    return 2 * shown / ACROSS, measure


def alike(places, ways, others, theirs, far):
    """How much two places lie on one smooth surface, from 0 to 1. `far` is how many meters apart they may be across it."""
    off = np.abs(((others - places) * (ways + theirs)).sum(-1)) / 2
    return np.maximum(1 - off / far, 0) * np.maximum((ways * theirs).sum(-1), 0)


def open_at(parts, middle, shown, row, column, places, ways, deep):
    """How open the clay is at these pixels of a picture that shows this much around `middle`, which has to lie as deep as what it shows. It changes slowly along a surface, so it is worked out for
    some of them and goes from there to the others. Only where less than `deep` gets in does it have to be exact."""
    parts = [p for p in parts if len(p.faces)]  # one that lies beside the picture has nothing left in it
    every = max(1, round(max(np.ptp(row), np.ptp(column)) / GRID))
    some = np.flatnonzero((row % every == 0) & (column % every == 0))
    step, measure = measuring(parts, middle, shown, places)
    edge = 2 * max(SPREAD)
    wide = column.max() // every + 2 + 2 * edge
    cells = (row.max() // every + 2 + 2 * edge) * wide
    at, way, light = np.zeros((cells, 3)), np.zeros((cells, 3)), np.ones(cells)

    spot = (row[some] // every + edge) * wide + column[some] // every + edge
    at[spot], way[spot], light[spot] = places[some], ways[some], measure(places[some], ways[some])
    far = 2 * step
    low = np.flatnonzero(light < min(deep + 0.2, 1))
    for apart in SPREAD:
        total, count = 0, 1e-9
        for down, right in np.ndindex(5, 5):
            near = low + ((down - 2) * wide + right - 2) * apart
            share = alike(at[low], way[low], at[near], way[near], far) * (3 - abs(down - 2)) * (3 - abs(right - 2))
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
