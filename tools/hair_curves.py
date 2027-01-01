"""Curves from root to tip for every lock of a hairstyle, over plain hair clay. They know nothing about cards."""
from dataclasses import dataclass, fields, replace
from zlib import crc32

import numpy as np

from hair_flow import NEAR, Flow
from hair_mass import Grid, nearest, pairs, rise
from model import facing, joined, unit
from soft_clay import gap, sides

# All sizes are in meters on a grown person's head, whose hair grows on skin as large as a square of SIZE. Others get them in proportion.
SIZE = 0.27
PLACES = 49                # along every curve
CELL = 0.004               # between the places whose nearest clay and skin are known
STEP = 0.003               # of a curve that follows the hair
SAME = 1e-4                # places closer than this have the same random numbers
USUAL = 0.008              # hair this thick or thicker has room for every layer
BARE = 0.0004              # clay closer to the skin than this is where the hair ends
THIN_EAR, NEAR_EAR = 0.014, 0.045  # how thick an ear is at most, and how far from the end of the hair it can be
OVER_EAR, OVER_SKIN = 0.0165, 0.012  # hair this close above an ear or bare skin lies over it
ROOM = 0.0095              # how far the dark layer inside stays from where the hair ends
CLAY_NEAR = 0.006          # how far to the side of the clay is still on it
INNER = 0.012              # how far from where the hair ends that is
SUNK = 0.012               # how far the start of a drawn lock moves into the hair by itself
LIFTED = 0.15              # of the width of a curl, how far off the clay its underside can be before something has to be behind it
FAR_OUT = 0.015            # clay this far from the skin hangs beside the head more than it lies on it
BY_CUT = 0.048             # how far from the flat end of hanging hair its underside can still turn a lock around
ISLAND = 0.02              # how wide a patch has to be to count as the inside of the clay
WIDE = 0.018               # radius of a circle that fits in hair that is not narrow
POINT = 0.3                # how far a part has to reach out of such circles to be one that narrows to a point, of their radius
WAVER = 0.15               # and how far any edge that is not quite even does
BED = 0.004                # how much deeper hair lies under drawn locks, at most
AIR = 0.008                # a gap under it higher than this is meant to be seen, and stays open


def stirred(keys):
    """Whole numbers of 64 bits turned into others that have nothing in common with them (SplitMix64)."""
    with np.errstate(over="ignore"):
        keys = (keys ^ (keys >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        keys = (keys ^ (keys >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return keys ^ (keys >> np.uint64(31))


class Luck:
    """Random numbers that belong to a place or a lock, so whatever changes elsewhere leaves them as they are. Each call gives one for every key, or a
    row of so many `columns`."""

    def __init__(self, keys, name=""):
        self.keys, self.turn = stirred(np.asarray(keys, np.uint64) ^ np.uint64(crc32(name.encode()))), 0

    @classmethod
    def at(cls, seed, places, name):
        keys = np.full(len(places), seed % 2 ** 64, np.uint64)
        while seed := seed >> 64:  # the rest of a very large one
            keys = stirred(keys) + np.uint64(seed % 2 ** 64)
        for x in np.round(np.asarray(places, float).T / SAME).astype(np.int64).astype(np.uint64):
            keys = stirred(keys + x + np.uint64(0x9E3779B97F4A7C15))
        return cls(keys, name)

    def new(self):
        """Other keys, for what is made of each."""
        self.turn += 1
        return stirred(self.keys ^ stirred(np.uint64(self.turn)))

    def take(self, some):
        return Luck(self.new()[some])

    def random(self, columns=None):
        keys = self.new()
        if columns is not None:
            keys = stirred(keys[..., None] ^ stirred(np.arange(1, columns + 1, dtype=np.uint64)))
        return (keys >> np.uint64(11)) * 2.0 ** -53

    def uniform(self, low, high, columns=None):
        return low + (high - low) * self.random(columns)

    def normal(self, columns=None):
        return np.sqrt(-2 * np.log(1 - self.random(columns))) * np.cos(2 * np.pi * self.random(columns))


@dataclass
class Locks:
    """Many curves with what a card needs to know about each. All rows belong together."""
    path: np.ndarray     # (n, PLACES, 3)
    out: np.ndarray      # (n, PLACES, 3), which way it faces
    wide: np.ndarray     # (n,)
    shape: np.ndarray    # (n, PLACES), of that width
    roll: np.ndarray     # (n,), radians it is turned around its own line
    layer: np.ndarray    # (n,), its name
    color: np.ndarray    # (n, 3), NaN for the usual one
    drawn: np.ndarray    # (n,), number of the curl somebody drew that it belongs to, or -1
    key: np.ndarray      # (n,), what its random numbers come from

    def __len__(self):
        return len(self.path)

    def take(self, some):
        return Locks(*(getattr(self, f.name)[some] for f in fields(self)))


def locks(path, out, wide, shape, layer, key, roll=0.0, color=None, drawn=-1):
    n = len(path)
    shape = np.interp(np.linspace(0, 1, PLACES), *shape) if isinstance(shape, tuple) else shape
    return Locks(np.asarray(path, float), np.broadcast_to(out, (n, PLACES, 3)).astype(float), np.broadcast_to(wide, n).astype(float), np.broadcast_to(shape, (n, PLACES)).astype(float),
                 np.broadcast_to(roll, n).astype(float), np.full(n, layer, dtype="U8"), np.broadcast_to(np.nan if color is None else color, (n, 3)).astype(float), np.broadcast_to(drawn, n).astype(int), np.broadcast_to(key, n))


def together(some):
    some = [s for s in some if len(s)]
    return Locks(*(np.concatenate([getattr(s, f.name) for s in some]) for f in fields(Locks))) if some else locks(np.zeros((0, PLACES, 3)), np.zeros(3), 0, ([0, 1], [1, 1]), "", np.uint64(0))


# Many lines at once, as rows of places

def picked(lines, at):
    """The places between those of each line, at these rows of it."""
    at = np.clip(at, 0, lines.shape[1] - 1.000001)
    low, row = at.astype(int), np.arange(len(lines))[:, None]
    part = (at - low)[..., None]
    return lines[row, low] * (1 - part) + lines[row, low + 1] * part


def gone(lines):
    """How far along each line every place is."""
    return np.cumsum(np.pad(np.linalg.norm(np.diff(lines, axis=1), axis=2), ((0, 0), (1, 0))), 1)


def evened(lines, count=PLACES, last=None):
    """The same lines with places at even steps, up to the row `last` of each."""
    far = gone(lines)
    ends = far[:, -1] if last is None else far[np.arange(len(lines)), last]
    at = [np.interp(np.linspace(0, end, count), some, np.arange(len(some))) for end, some in zip(ends, far + np.arange(far.shape[1]) * 1e-12)]
    return picked(lines, np.reshape(at, (len(lines), count)))


def eased(lines, times):
    """Every place moved toward those beside it. The ends stay."""
    for _ in range(times):
        lines = np.concatenate([lines[:, :1], (lines[:, :-2] + 2 * lines[:, 1:-1] + lines[:, 2:]) / 4, lines[:, -1:]], 1)
    return lines


def ways(lines):
    return unit(np.gradient(lines, axis=1))


def flat(v, normal):
    """What of a direction lies along a surface."""
    return unit(v - normal * (v * normal).sum(-1, keepdims=True))


# The clay and the skin

def sampled(points, faces, step):
    """Places all over a surface, about this far apart, which way it faces there, and how much of it each stands for."""
    normal = facing(points, faces)
    smooth = unit(np.stack([np.bincount(faces.ravel(), np.repeat(n, 3), len(points)) for n in normal.T], 1))
    corners = points[faces]
    count = np.clip(np.ceil(np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1) / step), 1, 60).astype(int)
    found = []
    for n in np.unique(count):
        i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
        low = i + j < n
        a, b = (i[low] + 1 / 3) / n, (j[low] + 1 / 3) / n
        weight, some = np.stack([1 - a - b, a, b], 1), count == n
        found.append((np.einsum("kc,fcx->fkx", weight, corners[some]).reshape(-1, 3), np.einsum("kc,fcx->fkx", weight, smooth[faces[some]]).reshape(-1, 3),
                      np.repeat(np.linalg.norm(normal[some], axis=1) / 2 / low.sum(), low.sum())))
    places, out, area = map(np.concatenate, zip(*found))
    keep, group = np.unique(np.floor((places - places.min(0)) / step).astype(np.int64) @ (2 ** 40, 2 ** 20, 1), return_index=True, return_inverse=True)[1:]
    return places[keep], unit(out[keep]), np.bincount(group.ravel(), area)


def flooded(spots, grid):
    """The nearest spot to every place of a grid, handed on from place to place: far first, then to those right beside it."""
    size, wide = grid.size, int(grid.size.max())
    at = [((np.arange(n) + first) * grid.grain).astype("f4").reshape([-1 if i == axis else 1 for i in range(3)]) for axis, (n, first) in enumerate(zip(size, grid.first))]
    best, x = np.full(size, -1, "i4"), np.append(spots, [[1e6] * 3], 0).astype("f4")
    best[tuple(np.clip(np.round(spots / grid.grain).astype(int) - grid.first, 0, size - 1).T)] = np.arange(len(spots))

    def far(some, where):
        return sum((x[some, axis] - at[axis][tuple(w if at[axis].shape[i] > 1 else slice(None) for i, w in enumerate(where))]) ** 2 for axis in range(3))
    away = far(best, [slice(None)] * 3)
    steps = [2 ** n for n in range(int(np.log2(wide)), -1, -1)] + [2, 1]
    for step in steps:
        for axis in range(3):
            if step >= size[axis]:
                continue
            for to, from_ in ((slice(step, None), slice(None, -step)), (slice(None, -step), slice(step, None))):
                to, from_ = ([part if i == axis else slice(None) for i in range(3)] for part in (to, from_))
                other = best[tuple(from_)]
                new = far(other, to)
                closer = new < away[tuple(to)]
                away[tuple(to)] = np.where(closer, new, away[tuple(to)])
                best[tuple(to)] = np.where(closer, other, best[tuple(to)])
    return best


class Near:
    """Which of many spots are nearest, known ahead for a grid of places, so that any number of places can ask."""

    def __init__(self, spots, low, high, cell):
        self.spots, self.grid = spots, Grid(low, high, cell)
        self.best = flooded(spots, self.grid)

    def around(self, places):
        x = np.clip(places / self.grid.grain - self.grid.first, 0, self.grid.size - 1.001).astype(int)
        some = np.stack([self.best[x[:, 0] + i, x[:, 1] + j, x[:, 2] + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], 1)
        return some, np.linalg.norm(self.spots[some] - places[:, None], axis=2)

    def closest(self, places):
        """The nearest one, and how far it is."""
        shape, places = places.shape[:-1], places.reshape(-1, 3)
        some, far = self.around(places)
        first, row = far.argmin(1), np.arange(len(places))
        return some[row, first].reshape(shape), far[row, first].reshape(shape)

    def mixed(self, places, *values):
        """What the spots around each place have, mixed by how near they are."""
        shape, places = places.shape[:-1], places.reshape(-1, 3)
        some, far = self.around(places)
        weight = 1 / (far + 1e-4) ** 2
        weight /= weight.sum(1, keepdims=True)
        return [np.einsum("nk,nk...->n...", weight, v[some]).reshape(*shape, *v.shape[1:]) for v in values]


class Coat:
    """Plain hair clay over the skin it grows on: how thick it is everywhere, and which way the hair runs."""

    def __init__(self, skin, clay):
        """Both are (points, faces). The clay is one closed piece, with places all over it."""
        points, faces = clay
        low, high = points.min(0) - 0.05, points.max(0) + 0.05
        corners = skin[0][skin[1]]
        self.faces, self.clay = faces, points
        self.skin, self.skin_out, area = sampled(skin[0], skin[1][((corners.max(1) > low) & (corners.min(1) < high)).all(1)], 0.0035)
        self.clay_out = unit(np.stack([np.bincount(faces.ravel(), np.repeat(n, 3), len(points)) for n in facing(points, faces).T], 1))
        self.of_skin, self.of_clay = Near(self.skin, low + 0.01, high - 0.01, CELL), Near(points, low + 0.01, high - 0.01, CELL)
        over, self.skin_far = self.of_clay.closest(self.skin)
        self.under = ((self.skin - points[over]) * self.clay_out[over]).sum(1)  # of the skin, below zero where the clay covers it
        self.covered = (self.under < BARE) & (self.skin_far < 0.12)
        self.size = area[self.covered].sum() ** 0.5
        self.k = float(np.clip(self.size / SIZE, 0.1, 10))
        aside = np.flatnonzero(self.covered & (self.under > -0.5 * self.skin_far) & (self.skin_far > 0.003 * self.k))  # past an edge the nearest clay can face the skin too
        self.covered[aside] = self.roofed(aside)
        # Clay beside an ear stands on the head, not on the ear.
        self.flap = self.thin_places(np.arange(len(self.skin)))
        self.of_head = self.of_skin if not self.flap.any() or self.flap.all() else Near(np.where(self.flap[:, None], 1e3, self.skin), low + 0.01, high - 0.01, CELL)
        self.far = self.over(points)
        into = (self.above(points) < BARE * self.k) & (self.of_skin.closest(points)[1] < 0.004 * self.k)
        self.outer = (self.far > BARE * self.k) & ~into & self.outward(points, self.clay_out, -0.3)
        ends, inner = sides(faces, len(points))[1], ~self.outer
        group = joined(len(points), ends[inner[ends].all(1)])  # a few places taken for the inside amid the outside would be a hairline there
        self.outer |= inner & (self.far > BARE * self.k) & (np.bincount(group, np.bincount(faces.ravel(), np.repeat(np.linalg.norm(facing(points, faces), axis=1) / 6, 3), len(points)))[group] < (ISLAND * self.k) ** 2)
        self.usual = float(np.median(self.far[self.outer])) if self.outer.any() else 0.0  # how thick the hair is
        self.thin = min(1.0, self.usual / (USUAL * self.k))  # below 1, everything that keeps a distance from the skin has to come closer

    def roofed(self, some):
        """Whether one that looks straight out from this skin sees the clay."""
        a, b, c = self.clay[self.faces].transpose(1, 0, 2)
        ab, ac, met = b - a, c - a, np.zeros(len(some), bool)
        for n, i in enumerate(some):
            way, start = self.skin_out[i], self.skin[i] - a
            p, q = np.cross(way, ac), np.cross(start, ab)
            area = (ab * p).sum(1)
            area = np.where(np.abs(area) < 1e-16, np.inf, area)
            u, v, far = (start * p).sum(1) / area, (q @ way) / area, (ac * q).sum(1) / area
            met[n] = ((u >= 0) & (v >= 0) & (u + v <= 1) & (far > 0) & (far < 0.12)).any()
        return met

    def outward(self, places, out, least):
        """Which places of the clay look away from the skin. Far out, what counts is the way there from the skin, since the nearest may be the edge of an ear."""
        near, far = self.of_head.closest(places)
        return ((out * self.skin_out[near]).sum(1) > least) | ((far > FAR_OUT * self.k) & ((out * (places - self.skin[near])).sum(1) > 0.4 * far))

    def hangs(self):
        """How much open air lies between every place of the clay and the skin nearest to it. Clay that lies on the skin has none, however thick it is."""
        near, _ = self.of_skin.closest(self.clay)
        way = self.skin[near] - self.clay
        there = self.clay[:, None] + way[:, None] * np.linspace(0.05, 0.95, 19)[:, None]
        beside = self.of_clay.closest(there)[0]
        open_ = ((there - self.clay[beside]) * self.clay_out[beside]).sum(2) > 0.001 * self.k
        return open_.mean(1) * np.linalg.norm(way, axis=1) * (self.far > 0)

    def above(self, places, skin=None):
        """How far places are from the skin, below zero in it."""
        some, far = (skin or self.of_skin).around(places.reshape(-1, 3))
        weight = 1 / (far + 1e-4) ** 2
        up = ((places.reshape(-1, 1, 3) - self.skin[some]) * self.skin_out[some]).sum(2)
        return ((up * weight).sum(1) / weight.sum(1)).reshape(places.shape[:-1])

    def over(self, places):
        """How far the clay is from the head at these places. Behind an ear and below its lobe the nearest skin faces elsewhere, once with the ear and once without."""
        return np.maximum(self.above(places), self.above(places, self.of_head))

    def thin_places(self, some):
        """Which of this skin has skin that looks the other way close behind it, as an ear has."""
        thin = np.zeros(len(self.skin), bool)
        for row, spot in pairs(self.skin[some], self.skin, THIN_EAR * self.k):
            way = self.skin[spot] - self.skin[some[row]]
            back = (self.skin_out[some[row]] * self.skin_out[spot]).sum(1) < -0.5
            hit = back & ((way * self.skin_out[some[row]]).sum(1) < 0) & ((way ** 2).sum(1) < (THIN_EAR * self.k) ** 2)
            thin[some[row[hit]]] = True
        return thin

    def find_ears(self):
        """Skin outside the clay that is thin, and near where the hair ends."""
        ends = sides(self.faces, len(self.clay))[1]
        rim = np.unique(ends[self.outer[ends].sum(1) == 1])
        self.edge = self.clay[rim]
        self.to_edge = nearest(self.skin, self.edge, most=NEAR_EAR * 2 * self.k)[1] if len(rim) else np.full(len(self.skin), np.inf)
        self.shore = self.find_shore()
        self.ear = self.flap & ~self.covered & (self.to_edge < NEAR_EAR * self.k)
        if self.ear.any():  # and the hollows between its folds
            self.ear |= ~self.covered & (nearest(self.skin, self.skin[self.ear], most=0.02 * self.k)[1] < 0.005 * self.k)
        self.ear_front = self.ear & ((self.skin_out * unit(self.skin - self.skin[self.covered].mean(0))).sum(1) > 0.2)  # hair can lie close behind one

    def find_shore(self):
        """Where the clay leaves the skin, on the skin itself. Under hair that stands out like a visor that is far behind its edge."""
        found, up = [np.zeros((0, 3))], self.under - BARE
        for row, spot in pairs(self.skin, self.skin, 0.006):
            use = self.covered[row] & ~self.covered[spot] & (up[spot] > 0)
            row, spot = row[use], spot[use]
            found.append(self.skin[row] + (self.skin[spot] - self.skin[row]) * (up[row] / (up[row] - up[spot]))[:, None])
        return np.concatenate(found)

    def over_ear(self, places, far_from):
        """Which places lie in front of an ear, or in it. Within the clay hair is where it should be, however near the ear is."""
        near, far = self.of_skin.closest(places)
        up, aside, _ = self.on(places)
        within = (up < 0.001 * self.k) & (aside < 0.003 * self.k) & (far > 0.003 * self.k)
        return self.ear[near] & ~within & (far < np.where(self.ear_front[near], far_from, 0.002) * self.k)

    def comb(self, starts, gather, strokes):
        """Find which way the hair runs. `starts`, `gather` and `strokes` are as in Flow."""
        self.find_ears()
        beside = nearest(self.clay, self.skin[self.ear], most=0.05)[1] < 0.02 * self.k if self.ear.any() else np.zeros(len(self.clay), bool)
        self.starts = np.concatenate([places for places, _ in starts]) if starts else None
        flow = self.flow = Flow(self.clay, self.faces, np.where(self.outer, self.far, 0), self.far > 0.02 * self.k, beside, self.size)
        flow.run(starts, gather, strokes, self.tips() if gather is None else None)
        self.thick, new = self.far[self.outer], np.cumsum(self.outer) - 1
        ends = sides(self.faces, len(self.clay))[1]
        ends = new[ends[self.outer[ends].all(1)]]
        for _ in range(3):  # no lock should follow a single dent
            total = np.bincount(ends.ravel(), self.thick[ends[:, ::-1]].ravel(), len(self.thick))
            self.thick = (self.thick + total / np.maximum(np.bincount(ends.ravel(), minlength=len(self.thick)), 1)) / 2
        low, high = flow.points.min(0) - 0.04, flow.points.max(0) + 0.04
        self.hair = Near(flow.points, low, high, CELL)

    def tips(self):
        """The parts of the clay that narrow to a point, as a sideburn does: where no circle fits that fits in the rest. For each how far into it every
        place is and how close to it, both from 0 to 1, and the places at its end. A narrow bridge between two wide parts is none."""
        flow, wide = self.flow, WIDE * self.k
        count, found = len(flow.points), []
        core = nearest(flow.points, flow.points[flow.rim], most=0.1 * self.k)[1] > wide if flow.rim.any() else np.zeros(count, bool)
        if not core.any():
            return found
        far = nearest(flow.points, flow.points[core], most=0.2 * self.k)[1] / wide - 1
        left = far > WAVER
        group = joined(count, flow.ends[left[flow.ends].all(1)])
        for one in np.unique(group[left & (far > POINT)]):
            mine = left & (group == one)
            beside = flow.ends[mine[flow.ends].sum(1) == 1]
            beside = np.unique(beside[~mine[beside] & ~flow.rim[beside]])
            if len(beside) and gap(flow.points[beside], flow.points[beside]).max() < 3 * wide:
                close = 1 - rise(nearest(flow.points, flow.points[mine], most=0.05 * self.k)[1], 0, wide)
                found.append((np.where(mine, rise(far, WAVER, WAVER + 0.8 * POINT), 0.0), close, np.flatnonzero(mine & flow.rim & (far > far[mine].max() - POINT / 2))))
        return [one for one in found if len(one[2])]

    def bed(self, curls):
        """How much deeper than usual everything under these drawn locks lies, at every place of the clay, so there is air between them. Thin hair has no room for it."""
        k, flow = self.k, self.flow
        if not len(curls):
            return np.zeros(len(flow.points))
        near = 1 - rise(nearest(flow.points, curls.path.reshape(-1, 3), most=0.05 * k)[1], 0.008 * k, 0.022 * k)
        deep = np.clip(0.35 * (self.thick - 0.003 * k), 0, BED * k) * near
        if len(self.edge):
            deep = deep * rise(nearest(flow.points, self.edge, most=0.05 * k)[1], 0.006 * k, 0.018 * k)
        a, b = flow.ends.T
        for _ in range(6):
            deep = (deep + np.bincount(np.r_[a, b], np.r_[deep[b], deep[a]], len(deep)) / np.maximum(np.bincount(np.r_[a, b], minlength=len(deep)), 1)) / 2
        return deep

    def cut_ends(self):
        """Places on the flat end of hair that hangs beside the head, where it runs straight at the skin."""
        flow = self.flow
        return flow.points[(self.thick > FAR_OUT * self.k) & ((flow.ways * self.skin_out[self.of_skin.closest(flow.points)[0]]).sum(1) < -0.5)]

    def on(self, places):
        """How far places stand above the clay, and how far to its side they are."""
        near, far = self.hair.closest(places)
        up = ((places - self.flow.points[near]) * self.flow.out[near]).sum(-1)
        return up, np.sqrt(np.maximum(far ** 2 - up ** 2, 0)), near

    def landed(self, places):
        """These places moved onto the clay."""
        out, middle = self.hair.mixed(places, self.flow.out, self.flow.points)
        out = unit(out)
        return places - out * ((places - middle) * out).sum(-1, keepdims=True)

    def lifted(self, lines, least):
        """Lines moved out where they are closer to the skin than `least`, which can differ along them."""
        near = self.of_skin.closest(lines)[0]
        return lines + self.skin_out[near] * np.maximum(least - self.above(lines), 0)[..., None]

    def follow(self, places, long, back=False, more=0):
        """Lines from places on the clay along the way the hair runs, each this long. `more` is how many steps each goes on where the hair ends: down and
        away from the skin. One that runs `back` to its root goes on over the clay to where the hair starts, and that far past it, so the roots there lie
        under others. Gives the lines, and the last row of each and whether it reached an end."""
        flow, step = self.flow, STEP * self.k
        ends, sign = (flow.begin, -1) if back else (flow.finish | flow.rim, 1)
        more, here = np.broadcast_to(more, len(places)).copy(), places.copy()
        found, count, live, ended, last = [here], np.zeros(len(places), int), np.ones(len(places), bool), np.zeros(len(places), bool), None
        for n in range(int(np.max(long, initial=0) / step) + int(np.max(more, initial=0)) + 1 + back * 2 * int(NEAR * self.size / step)):
            if not live.any():
                break
            way, out = self.hair.mixed(here, flow.ways, flow.out)
            way, out = unit(way) * sign, unit(out)
            if last is not None:
                turned = ~ended & ((way * last).sum(1) < 0.2)
                live &= ~turned
                way = np.where(ended[:, None], unit(last + (0 if back else out * 0.06 + [0, -0.05, 0])), way)
            there = here + way * step
            out, middle = self.hair.mixed(there, flow.out, flow.points)
            out = unit(out)
            down = there - out * ((there - middle) * out).sum(1)[:, None]
            there = np.where((ended & (not back))[:, None], there, down)
            live &= np.where(ended, more > 0, (n + 1) * step <= long)
            more -= ended
            here, last = np.where(live[:, None], there, here), way
            count += live
            found.append(here)
            at = self.hair.closest(here)[0]
            now = live & ends[at] & ~ended
            if back and now.any() and self.starts is not None:
                left = gap(here[now], self.starts).min(1) / step
                more[now] = np.where(flow.rim[at[now]], 0, more[now] + np.where(left < 2 * NEAR * self.size / step, left, 0).astype(int))
            ended |= now
        return np.stack(found, 1), count, ended

    def spots(self, room, seed, name, some=None):
        """Rows of clay places, no two closer than `room`, which can differ by place. A place in `some` is taken first come, first served, and the `seed`
        and `name` say in which order."""
        points, open_ = self.flow.points, np.ones(len(self.flow.points), bool) if some is None else some.copy()
        room, found = np.broadcast_to(room, len(points)), []
        for i in in_turn(np.flatnonzero(open_), points, seed, name):
            if open_[i]:
                found.append(i)
                open_ &= ((points - points[i]) ** 2).sum(1) > room[i] ** 2
        return np.array(found, int)


def in_turn(some, places, seed, name):
    """Rows in random order. Each place has its own turn, however many others there are."""
    return some[np.argsort(Luck.at(seed, places[some], name).random(), kind="stable")]


class Drift:
    """Numbers that change slowly from place to place, so that neighbors wave together."""

    def __init__(self, k):
        waves = np.random.default_rng(11).normal(size=(10, 3))
        self.waves = waves * (2 * np.pi / (0.09 * k) / np.linalg.norm(waves, axis=1))[:, None]

    def __call__(self, places):
        return np.sin(places @ self.waves.T + np.arange(10) * 1.7).sum(-1) / 4


# Locks

NARROW = ([0, 0.2, 0.6, 0.85, 1], [0.15, 1, 0.95, 0.55, 0.06])
POINTED = ([0, 0.25, 0.6, 0.85, 1], [0.3, 1, 0.95, 0.55, 0.06])
BOTH_ENDS = ([0, 0.25, 0.65, 1], [0.35, 1, 0.8, 0.1])


def plump(t, tip, begins=0):
    """How wide a round lock is along its way, of its full width. One that `begins` to show only there is still narrow at that place, or it would look cut off."""
    return np.interp(t, [0, begins, 0.15 + begins, max(0.42, 0.3 + begins), 0.75, 1], [0.12, 0.12 + 1.2 * min(begins, 0.15), 0.68, 1, 0.62, tip])


def bundle(path, out, wide, layer, rng, many, tip=0.12, around=74, loose=0.62, color=None, drawn=-1, wisps=0, begins=0):
    """Round locks, each of many narrow cards side by side over half a tube. It starts narrow, fans out in the middle and ends in one or two fine points.
    So many `wisps` of a few single hairs leave it on the way."""
    n, t = len(path), np.linspace(0, 1, PLACES)
    wide = np.broadcast_to(wide, n).astype(float)
    side = np.cross(ways(path), out)
    size = wide[:, None] / 2 * plump(t, tip, begins)
    two = rng.random() < 0.5
    aside = np.where(two[:, None], np.array([-0.4, 0.4]) * loose + rng.normal(2) * 0.1 * loose, 0) * wide[:, None]
    high = rng.uniform(-0.3, 0.3, 2) * wide[:, None] * 0.45 * loose
    color, drawn, found = np.broadcast_to(np.nan if color is None else color, (n, 3)), np.broadcast_to(drawn, n), []
    for m, angle in enumerate(np.linspace(-around, around, many)):
        half = np.where(two, m * 2 // many, 0)
        angle = np.radians(angle + rng.uniform(-6, 6))
        turn, deep = angle[:, None] + rng.normal(1) * 0.3 * t, rng.uniform(0.8, 1.04, 1)
        own = rng.normal(2) * wide[:, None] * np.where(rng.random(1) < 0.2, 0.16, 0.05)
        part, late = rise(t, 0.5, 1), rise(t, 0.25, 1)
        row = np.arange(n)
        over = size * deep * np.sin(turn) + aside[row, half][:, None] * part + own[:, :1] * late
        up = 0.85 * size * (deep * np.cos(turn) - 1) + high[row, half][:, None] * part + 0.7 * own[:, 1:] * late
        lines = path + side * over[..., None] + out * up[..., None]
        first, last = (0, 1) if m == many // 2 else (rng.uniform(0, 0.16 if layer == "curl" else 0.06, 1), rng.uniform(0.8, 1, 1))  # no two start or end side by side
        found.append(locks(picked(lines, (first + t * (last - first)) * (PLACES - 1)), out, wide * 2.5 / many * rng.uniform(0.75, 1.2), NARROW, layer, rng.new(), angle, color, drawn))
    for m in range(int(np.ceil(wisps))):
        i = np.flatnonzero(rng.random() < wisps - m)
        own = rng.take(i)
        turn = np.radians(own.uniform(-around, around, 1)) + own.normal(1) * 0.6 * t
        far = size[i] * (1 + own.uniform(0.05, 0.3, 1) * np.sin(np.pi * np.clip(t * own.uniform(0.9, 1.5, 1), 0, 1))) + wide[i, None] * own.uniform(0, 0.25, 1) * t ** 2
        lines = path[i] + side[i] * (far * np.sin(turn))[..., None] + out[i] * (0.85 * (far * np.cos(turn) - size[i]) + 0.04 * wide[i, None])[..., None]
        found.append(locks(picked(lines, t * own.uniform(0.8, 1, 1) * (PLACES - 1)), out[i], wide[i] * own.uniform(0.22, 0.4), NARROW, "wisp", own.new(), turn[:, 0], color[i], drawn[i]))
    return together(found)


def wound(line, out, turn, lean, start):
    """The end of a line winds up into a hook: outward for a `lean` of 0, to a side for more or less."""
    k = int(start * len(line))
    way = unit(line[k] - line[k - 2])
    step, line = np.linalg.norm(np.diff(line[k:], axis=0), axis=1).mean(), line.copy()
    toward = flat(out[k] * np.cos(lean) + np.cross(way, out[k]) * np.sin(lean), way)
    for i in range(1, len(line) - k):
        angle = np.radians(turn) * (i / (len(line) - 1 - k)) ** 1.1
        line[k + i] = line[k + i - 1] + step * (way * np.cos(angle) + toward * np.sin(angle))
    return line


# Layers of loose hair. How far apart, how high in the clay (0 the skin, 1 its surface), how long, of the wave's height and length, and how wide
LAYERS = {"base": (0.0165, (0.35, 0.6), 1.15, 0.15, 1.05, 0.034), "body": (0.0165, (0.58, 0.8), 1.25, 0.65, 1.0, 0.017), "fill": (0.025, (0.84, 1.03), 1.5, 1.0, 1.0, 0.0165)}


SLIM = 0.5                 # how wide a lock is at an edge of the hair, of its width elsewhere
STUB = 0.032               # a wide lock shorter than this, as where the hair turns at a parting, crumples


def loose(coat, said, seed, curls):
    """Hair that lies over the head in layers and ends where the clay does. `curls` are Locks somebody drew, which it makes room for."""
    flow, k, drift, found = coat.flow, coat.k, Drift(coat.k), []
    length, height = (0.056 * k, 0.0) if said["wave"] is None else said["wave"]
    bent = float(np.clip(height / (0.01 * k), 0, 1))
    taken = None
    if len(curls):
        taken = nearest(flow.points, curls.path[:, 4:].reshape(-1, 3), most=0.03 * k)[1]
    points, out, thick = flow.points, flow.out, coat.thick
    bed = coat.bed(curls)
    slim = lambda far: SLIM + (1 - SLIM) * rise(far, 0.002 * k, 0.026 * k)  # near an edge of the hair the locks get narrower, and more of them lie side by side
    to_edge = nearest(points, coat.edge, most=0.05 * k)[1] if len(coat.edge) else np.full(len(points), 1.0)
    for layer, (room, high, long, waves, longer, wide) in LAYERS.items():
        some = thick > 0.0025 * k * coat.thin
        if layer == "fill":
            some &= flow.share < 0.985
            if taken is not None:
                some &= taken > 0.0085 * k
        i = coat.spots(room * k * np.clip(0.62 + thick / (0.045 * k), 0.6, 1.15) * slim(to_edge) ** 0.6, seed, layer, some)
        if not len(i):
            continue
        rng = Luck.at(seed, points[i], f"{layer} lock")
        long = long * (1 + 0.9 * (1 - bent)) * np.clip(0.026 * k + 2.1 * thick[i], 0.03 * k, 0.105 * k) * rng.uniform(0.8, 1.2)
        back, a, _ = coat.follow(points[i], 0.5 * long, True, rng.uniform(1, 6).astype(int))
        on, b, ended = coat.follow(points[i], 0.6 * long, False, (rng.uniform(1.3, 4.3) * (0.6 if layer == "base" else 1.3)).astype(int))
        both = np.concatenate([back[:, ::-1], on[:, 1:]], 1)
        first = back.shape[1] - 1 - a
        lines = picked(both, first[:, None] + (a + b)[:, None] * np.linspace(0, 1, PLACES))
        keep = a + b >= 5
        lines, ended, i, long = evened(eased(lines[keep], 3)), ended[keep], i[keep], long[keep]
        rng = rng.take(keep)
        n, s = len(lines), gone(lines)
        if not n:
            continue
        whole = s[:, -1:]
        t, (normal, deep, bed_, tip) = s / whole, coat.hair.mixed(lines, out, thick, bed, flow.tip)
        normal = unit(normal)
        up = rng.uniform(*high, 1) * rise(s, -0.002 * k, np.clip(1.5 * deep.max(1, keepdims=True), 0.012 * k, 0.42 * whole))
        up = (up - 1) * deep - 0.0015 * k * (1 - rise(s, 0, 0.006 * k)) - bed_
        side, start = np.cross(ways(lines), normal), lines[:, 0]
        wavy = waves * height * np.clip((deep - 0.004 * k) / (0.022 * k), 0.12, 1.15) * rng.uniform(0.55, 1.3, 1) * rise(t, 0.05, 0.55) * (1 + 0.35 * t)
        phase = (2 * np.pi * 1.6 * drift(start) + rng.normal() * 0.35)[:, None] + 2 * np.pi * s / (longer * length) * rng.uniform(0.8, 1.35, 1) * (1 + 0.1 * t ** 2)
        hand = np.where(drift(start + 0.5) > rng.normal() * 0.15, 1, -1)[:, None]
        lines = lines + normal * (up + (0.35 if layer == "fill" else 0.22) * wavy * np.cos(phase))[..., None] + side * (wavy * np.sin(phase) * hand)[..., None]
        middle = deep.mean(1)
        wide = wide * k * rng.uniform(0.65, 1.35) * np.clip(0.7 + middle / (0.05 * k), 0.7, 1.1)
        if layer == "fill" and bent:
            free = 1.0 if taken is None else rise(coat.hair.mixed(lines, taken)[0].min(1), 0.006 * k, 0.016 * k)  # beside a drawn lock its end would wind through that
            turn = 1.15 * bent * (1 - tip.max(1)) * free * rng.uniform(110, 200) * (1 - 0.55 * ended) * np.clip(middle / (0.016 * k), 0.25, 1)
            lean, begins = np.where(rng.random() < 0.5, -1, 1) * rng.uniform(0.9, 1.5), 1 - np.clip(rng.uniform(0.019, 0.029) * k / whole[:, 0], 0.15, 0.45)
            for m in range(n):
                lines[m] = wound(lines[m], normal[m], turn[m], lean[m], begins[m])
        lines = eased(coat.lifted(lines, np.where(s > 0.008 * k, 0.003 * k * coat.thin, -9)), 2)
        if layer == "fill":
            wide = np.clip(wide * np.exp(rng.normal() * 0.35), 0.008 * k, 0.026 * k) * np.clip(middle / (0.014 * k), 0.5, 1)
            whole = gone(lines)[:, -1] > STUB * k
            made = bundle(lines[whole], normal[whole], (wide * (1 + 0.35 * (1 - bent)) * slim(coat.hair.mixed(lines, to_edge)[0].mean(1)))[whole], layer, rng.take(whole), 4, around=25 + 49 * bent, wisps=0.3)
        else:
            made = locks(lines, normal, wide, np.interp(t, *POINTED) * slim(coat.hair.mixed(lines, to_edge)[0] * (1 - tip)) * (1 - 0.35 * tip), layer, rng.keys, rng.normal() * 0.12)
        found.append(cut_back(coat, on_clay(coat, made) if layer != "fill" else made))
    if bent:
        found.append(hooks(coat, seed, bent))
    made = together([*found, ending(coat, seed)])
    if coat.ear.any():  # what lies right beside an ear from end to end is a sliver by itself
        far = nearest(made.path.reshape(-1, 3), coat.skin[coat.ear], most=0.02 * k)[1].reshape(made.path.shape[:2])
        made = made.take(far.max(1) > 0.008 * k)
    return made


def kept(some, last, name, least, first=0):
    """Every lock only from one row up to another, where it now ends in a point, some a little sooner. Those that get shorter than `least` go."""
    cut, first = last < PLACES - 1, np.broadcast_to(first, len(last))
    last = np.maximum(np.where(cut, first + (last - first) * (1 - 0.25 * Luck(some.key, name).random() ** 2), last), first)
    far, row, t = gone(some.path), np.arange(len(some)), np.linspace(0, 1, PLACES)
    long = far[row, last.astype(int)] - far[row, first]
    path, out = (picked(x, first[:, None] + (last - first)[:, None] * t) for x in (some.path, some.out))
    shape = some.shape * np.where(cut[:, None], np.interp(t, [0, 0.55, 1], [1, 0.9, 0.08]), 1) * np.where(first[:, None] > 0, np.interp(t, [0, 0.25], [0.15, 1]), 1)
    return replace(some, path=path, out=out, shape=shape).take(long > least)


def first_bad(bad, start=0):
    """The row before the first bad one in each line."""
    bad = bad.copy()
    bad[:, :start] = False
    return np.where(bad.any(1), bad.argmax(1) - 1, PLACES - 1)


def cut_back(coat, some):
    """Without what stands out of the clay or beside it, which looks like spikes."""
    up, aside, near = coat.on(some.path)
    rim = coat.flow.rim[near]
    return kept(some, first_bad((np.where(rim, 0, up) > 0.0045 * coat.k) | (aside > np.where(rim, 0.02, 0.006) * coat.k), 3), "cut", 0.012 * coat.k)


def on_clay(coat, some):
    """Narrower where one side of a card reaches past the clay, as beside an ear."""
    side = np.cross(some.out, ways(some.path)) * (some.wide[:, None] * some.shape)[..., None] / 2
    past = np.max([coat.on(some.path + way * side)[1] for way in (-1, 1)], 0) > 0.004 * coat.k
    past = np.max([np.pad(past, ((0, 0), (3, 3)), mode="edge")[:, i:i + PLACES] for i in range(7)], 0)
    return replace(some, shape=eased(np.where(past, 0.35, 1.0)[..., None] * some.shape[..., None], 6)[..., 0])


def off_ears(coat, some, whole=False):
    """Without what lies over an ear, or over bare skin farther down than hair falls at its end. Curls that hang free may do both. `whole` locks have
    to reach their end, as those that run to a tie do, or they go."""
    near, far = coat.of_skin.closest(some.path)
    side = np.cross(some.out, ways(some.path)) * (some.wide[:, None] * some.shape)[..., None] / 2
    over = coat.over_ear(some.path, OVER_EAR) | coat.over_ear(some.path + side, OVER_EAR) | coat.over_ear(some.path - side, OVER_EAR)
    over |= ~coat.covered[near] & (coat.to_edge[near] > 0.02 * coat.k) & (far < OVER_SKIN * coat.k)
    first = np.where(over[:, 0], np.where(over.all(1), PLACES - 1, (~over).argmax(1)), 0)  # one that starts there starts later
    over &= np.arange(PLACES) >= first[:, None]
    last = np.maximum(first_bad(over), first)
    return kept(some, np.where(whole & (last < PLACES - 1), first, last), "ear", 0.008 * coat.k, first)


def hooks(coat, seed, bent):
    """Small loose ends that leave the hair and bend round again, as open Cs, for its outline."""
    flow, k, found = coat.flow, coat.k, []
    start = nearest(flow.points, flow.points[flow.begin & flow.rim], most=0.05 * k)[1] if (flow.begin & flow.rim).any() else np.full(len(flow.points), np.inf)
    spots = coat.spots(0.0245 * k, seed, "hook", (coat.thick > 0.011 * k) & (flow.share < 0.95) & (start > 0.022 * k))
    for i, key in zip(spots, Luck.at(seed, flow.points[spots], "hook lock").keys):
        rng = Luck(key)
        place, out, way = flow.points[i], flow.out[i], flow.ways[i]
        side, turn = np.cross(out, way), rng.normal() * 0.9
        along = way * np.cos(turn) + side * np.sin(turn)
        axis, size = np.cross(along, out), rng.uniform(0.0065, 0.0125) * k * (1 + 0.5 * rise(out[1], 0.3, 0.8))
        angle = np.radians(np.linspace(rng.uniform(40, 65), -bent * rng.uniform(110, 190), 22))[:, None]
        ahead = unit(np.cos(angle) * along + np.sin(angle) * out + axis * rng.normal() * 0.35 * np.linspace(0, 1, 22)[:, None])
        step = size * abs(np.diff(angle[:, 0]).mean()) * np.linspace(1.35, 0.75, 22)[:, None]
        line = place - out * 0.0075 * k - along * 0.004 * k + np.cumsum(ahead * step, 0)
        line = np.concatenate([line[0] - (way * 0.7 + out * 0.35) * np.array([[0.009], [0.0045]]) * k, line])
        line = eased(evened(line[None]), 6)[0]
        t, along = np.linspace(0, 1, PLACES)[:, None], ways(line[None])[0]
        for face, up, over in ((flat(np.tile(axis, (PLACES, 1)), along), 0, rng.uniform(0, 0.001)), (unit(np.cross(axis, along)), rng.uniform(-0.0012, 0), 0)):
            own = line + (unit(np.cross(axis, along)) * up + axis * over) * k * (1 - 0.8 * t ** 2) + axis * rng.normal() * 0.0012 * k * t
            found.append(locks(picked(own[None], t.T * rng.uniform(0.86, 1) * (PLACES - 1)), face, rng.uniform(0.0036, 0.0056) * k, ([0, 0.2, 0.6, 1], [0.6, 1, 0.8, 0.15]), "hook", rng.new()))
    return together(found)


# Under where loose hair ends: how far apart, how wide a card, how long, how far past the edge, and how high in the clay
ENDING = [(0.0033, 0.0122, (0.02, 0.032), (0.002, 0.007), (0.15, 0.35)), (0.0055, 0.007, (0.018, 0.034), (0.003, 0.009), (0.3, 0.55))]
STRIP, BETWEEN = 0.018, 0.0022  # how far from the edge no skin may show, and how far from the middle of a card it would


def ending(coat, seed):
    """Short locks side by side along every edge where hair ends. The others get there by chance, as tips with skin between them."""
    flow, k, found, drift = coat.flow, coat.k, [], Drift(0.3 * coat.k)
    edge = flow.rim & ~flow.begin
    clear = lambda places: nearest(places, coat.skin[coat.ear], most=0.05 * k)[1] > 0.006 * k if coat.ear.any() else np.ones(len(places), bool)  # right beside an ear they would lie on it
    edge &= clear(flow.points)
    if not edge.any():
        return together([])

    inner = coat.covered & (coat.to_edge > INNER / 2 * k)
    inner, toward, flat_end = coat.skin[inner], unit(coat.edge[nearest(coat.skin[inner], coat.edge)[0]] - coat.skin[inner]), coat.cut_ends()
    if len(inner):  # as those around it go, so locks side by side lie side by side
        toward = unit(sum(np.stack([np.bincount(row, x[spot], len(inner)) for x in toward.T], 1) for row, spot in pairs(inner, inner, INNER * k)))

    by_cut = lambda places: nearest(places, flat_end, most=0.05 * k)[1] < BY_CUT * k if len(flat_end) else np.zeros(len(places), bool)

    def down(here, out):
        """Which way the hair runs over the skin. Under a flat end it runs into the skin, and what is left of it can lead back, so there it is the way to that end."""
        way = coat.hair.mixed(here, flow.ways)[0]
        way = way - out * (way * out).sum(1)[:, None]
        if not len(inner) or not len(flat_end):
            return unit(way)
        end = flat(toward[nearest(here, inner)[0]], out)
        lost = by_cut(here) & ((np.linalg.norm(way, axis=1) < 0.5) | ((unit(way) * end).sum(1) < -0.5))
        return np.where(lost[:, None], end, unit(way))

    def lay(here, past, wide, long, high, rng):
        """From the tip back to the root, over the skin, since the clay can end like a wall."""
        high = rng.uniform(*high, 1)
        lean = np.radians(10 * drift(here) + 4 * rng.normal())[:, None]
        step, line, outs = (rng.uniform(*long, 1) * k + past) / (PLACES - 1), [], []
        here = here + down(here, unit(coat.of_skin.mixed(here, coat.skin_out)[0])) * past
        for t in np.linspace(1, 0, PLACES):
            deep, out = coat.hair.mixed(here, coat.thick)[0], unit(coat.of_skin.mixed(here, coat.skin_out)[0])
            here = here - out * coat.above(here)[:, None]
            line.append(here + out * (0.0012 * k * rise(t, 0, 0.1) - 0.0008 * k * (1 - rise(t, 0, 0.1)) + high * deep[:, None] * rise(t, 0.05, 0.4) * (1 - rise(t, 0.55, 1))))
            outs.append(out)
            way = down(here, out)
            here = here - (way * np.cos(lean * t) + np.cross(out, way) * np.sin(lean * t)) * step
        lines = eased(np.stack(line[::-1], 1), 6)
        made = locks(lines, np.stack(outs[::-1], 1), wide * k * rng.uniform(0.8, 1.25), ([0, 0.25, 0.78, 1], [0.3, 1, 0.95, 0.08]), "base", rng.keys, rng.normal() * 0.1)
        root = coat.of_skin.closest(lines[:, :PLACES // 2])[0]  # one that comes from an ear, or from the neck below a flat end, has none
        bare = ~coat.covered[root]
        found.append(made.take(~(coat.ear[root].any(1) | bare[:, :PLACES // 8].all(1) | by_cut(lines[:, -1]) & bare.any(1))))  # nor one from bare skin
    for n, (room, wide, long, past, high) in enumerate(ENDING):
        i = coat.spots(room * k, seed, f"end {n}", edge)
        rng = Luck.at(seed, flow.points[i], f"end lock {n}")
        lay(flow.points[i], rng.uniform(*past, 1) * k, wide, long, high, rng)
    skin = np.flatnonzero(coat.covered & (coat.to_edge > 0.003 * k) & (nearest(coat.skin, flow.points[edge], most=0.05 * k)[1] < STRIP * k))
    skin = skin[clear(coat.skin[skin])]
    _, wide, long, past, high = ENDING[0]
    for n in range(4):  # where they lean apart, or have come to a point, more of them lie between
        middles = np.concatenate([some.path[:, 4:-9] for some in found]).reshape(-1, 3)
        bare = skin[nearest(coat.skin[skin], middles, most=0.05 * k)[1] > BETWEEN * k] if len(middles) else skin
        some = []
        for i in in_turn(bare, coat.skin, seed, f"more {n}"):
            if not some or np.linalg.norm(coat.skin[some] - coat.skin[i], axis=1).min() > 0.006 * k:
                some.append(i)
        if not some:
            break
        rng = Luck.at(seed, coat.skin[some], f"more lock {n}")
        lay(coat.skin[some], coat.to_edge[some][:, None] + rng.uniform(*past, 1) * k, wide, long, high, rng)
    return together(found)


# In a hole: how far apart, how wide a card, how long, and how high over the skin or how deep under the clay, of the hair's thickness
FILLER = (0.0045, 0.0125, (0.024, 0.034), (0.1, 0.35), (0.15, 0.4))


def filler(coat, places, on_skin, seed, turn):
    """Short locks where one sees the skin, or nothing at all. Each runs as the hair around it does, over the skin or a little under the clay, so the others
    lie over it and it shows only in the hole. It ends where the hair does. Every `turn` they lie nearer to the clay, since along its outline one looks
    through only the outermost of it."""
    flow, k, some, name = coat.flow, coat.k, [], f"gap {turn} {int(on_skin)}"
    room, wide, long, high, low = FILLER
    for i in in_turn(np.arange(len(places)), places, seed, name):
        if not some or np.linalg.norm(places[some] - places[i], axis=1).min() > room * k:
            some.append(i)
    rng = Luck.at(seed, places[some], f"{name} lock")
    step, sides_ = rng.uniform(*long, 1) * k / (PLACES - 1), []
    for sign in (-1, 1):
        here, line = places[some], []
        for _ in range(PLACES // 2 + 1):
            if on_skin:
                out = unit(coat.of_skin.mixed(here, coat.skin_out)[0])
                here = here - out * coat.above(here)[:, None]
            else:
                here = coat.landed(here)
                out = unit(coat.hair.mixed(here, flow.out)[0])
            line.append(here)
            here = here + flat(coat.hair.mixed(here, flow.ways)[0], out) * step * sign
        sides_.append(np.stack(line, 1))
    lines = eased(np.concatenate([sides_[0][:, ::-1], sides_[1][:, 1:]], 1), 6)
    near = coat.of_skin.closest(lines)[0]
    ended = ~coat.covered[near] if on_skin else coat.on(lines)[1] > 0.003 * k
    middle = PLACES // 2
    first = np.where(ended[:, :middle].any(1), middle - ended[:, :middle][:, ::-1].argmax(1), 0)
    last = np.where(ended[:, middle:].any(1), middle - 1 + ended[:, middle:].argmax(1), PLACES - 1)
    out, deep = coat.hair.mixed(lines, flow.out, coat.thick)
    last = np.maximum(last, first)
    t = np.clip((np.arange(PLACES) - first[:, None]) / np.maximum(last - first, 1)[:, None], 0, 1)  # along what is left of each
    if on_skin:
        out = unit(coat.of_skin.mixed(lines, coat.skin_out)[0])
        up = 0.0012 * k + rng.uniform(*high, 1) * deep * rise(t, 0, 0.4) * (1 - rise(t, 0.6, 1))
    else:
        deep = np.maximum(deep, 0)
        up = np.clip(rng.uniform(*low, 1) * deep, 0.001 * k * coat.thin, 0.006 * k) / (1 + 2 * turn)
        out, up = unit(out), -up - np.maximum(deep + 0.0005 * k - up, 0) * (1 - rise(t, 0, 0.3))  # its root goes down to the skin
    path = lines + out * up[..., None]
    path = path + (eased(path, 2) - path) * (1.0 if on_skin else rise(t, 0, 0.2)[..., None])  # smoothed, but its root stays on the skin
    made = locks(path, out, wide * k * rng.uniform(0.85, 1.2), ([0, 0.25, 0.7, 1], [0.15, 1, 1, 0.1]), "base", rng.keys, rng.normal() * 0.08)
    return off_ears(coat, kept(made, last, "gap", 0.006 * k, first))


# Short hairs along the hairline: how far apart, how wide a card, how long, how high in the clay, and how far in front of the line they can start
FRINGE = [(0.0065, 0.0115, (0.014, 0.028), (0.15, 0.5), 0.009), (0.0055, 0.0095, (0.016, 0.034), (0.4, 0.85), 0.003)]
SWIRL, CROOKED = 45, 20    # degrees they are turned, together with their neighbors and each by itself


def hairline(coat, seed):
    """Fine short hairs where the hair starts. They begin at different places, lean together in patches and bend back into the rest, so the skin shows
    less and less instead of ending at a line."""
    flow, k, found, drift = coat.flow, coat.k, [], Drift(0.45 * coat.k)
    edge = flow.rim & ~flow.finish
    if coat.ear.any():  # right beside an ear they would lie on it
        edge &= nearest(flow.points, coat.skin[coat.ear], most=0.05 * k)[1] > 0.01 * k
    if not edge.any():
        return together([])
    for n, (room, wide, long, high, front) in enumerate(FRINGE):
        i = coat.spots(room * k, seed, f"edge {n}", edge)
        rng = Luck.at(seed, flow.points[i], f"edge lock {n}")
        long = rng.uniform(*long, 1) * k
        turn = np.radians(np.clip(SWIRL * drift(flow.points[i]) + CROOKED * rng.normal(), -65, 65))[:, None]
        ahead, high = front * k * rng.random(1) ** 2 * flow.begin[i][:, None] - 0.001 * k, rng.uniform(*high, 1)
        # They run over the skin, since the clay stands up like a wall where hair begins.
        here, step, line, outs = flow.points[i], (long + np.maximum(ahead, 0)) / (PLACES - 1), [], []
        way, out = coat.hair.mixed(here, flow.ways)[0], coat.of_skin.mixed(here, coat.skin_out)[0]
        here = here - flat(way, unit(out)) * ahead
        for t in np.linspace(0, 1, PLACES):
            way, deep = coat.hair.mixed(here, flow.ways, coat.thick)
            out = unit(coat.of_skin.mixed(here, coat.skin_out)[0])
            here = here - out * coat.above(here)[:, None]
            line.append(here + out * (0.001 * k + high * deep[:, None] * rise(t, 0.1, 1)))
            outs.append(out)
            way, bent = flat(way, out), turn * (1 - 1.2 * t)  # it starts out crooked and falls in with the rest
            here = here + (way * np.cos(bent) + np.cross(out, way) * np.sin(bent)) * step
        lines = eased(np.stack(line, 1), 6)
        found.append(locks(lines, np.stack(outs, 1), wide * k * rng.uniform(0.75, 1.25), BOTH_ENDS, "edge", rng.keys, rng.normal() * 0.12))
    return together(found)


# Tied hair

START = (0.001, 0.008)     # how far in from the hairline the locks start

def tied(coat, seed, tie, tail, wave=None):
    """Long hair drawn from where it starts to a tie. `tail` has the path and width of what hangs from there, or is None. `wave` is as in loose hair:
    the tail has all of it, and the hair drawn tight over the head a little."""
    flow, k, found = coat.flow, coat.k, []
    edge = flow.begin & flow.rim

    def lay(layer, i, more, wide, high, turn=0):
        """Locks from places on the clay to the tie."""
        rng = Luck.at(seed, flow.points[i], f"{layer} lock {turn}")
        lines, count, _ = coat.follow(flow.points[i], 3 * coat.size)
        if more:
            back, a, _ = coat.follow(flow.points[i], more, True)
            lines, first = np.concatenate([back[:, ::-1], lines[:, 1:]], 1), back.shape[1] - 1 - a
            count = count + a
        else:
            first = np.zeros(len(i), int)
        keep = count >= 7
        lines = evened(eased(picked(lines, first[:, None] + count[:, None] * np.linspace(0, 1, PLACES))[keep], 6))
        n, rng = len(lines), rng.take(keep)
        if not n:
            return np.zeros((0, 3))
        if not more:  # each starts a little way in, so together they end in no line. The fine hairs fill that
            lines = picked(lines, PLACES - 1 - (PLACES - 1) * (1 - np.minimum(rng.uniform(*START, 1) * k / gone(lines)[:, -1:], 0.3)) * np.linspace(1, 0, PLACES))
        s, t = gone(lines), np.linspace(0, 1, PLACES)[None]
        normal, deep = coat.hair.mixed(lines, flow.out, coat.thick)
        normal = unit(normal)
        up = rng.uniform(*high, 1) * rise(s, -0.002 * k, 0.022 * k)
        lines = lines + normal * ((up - 1) * deep - 0.0008 * k * (1 - rise(t, 0, 0.05)))[..., None]
        if layer == "strand":
            bow = np.sin(np.pi * t)
            lines = lines + normal * (0.0015 * k * bow)[..., None] + np.cross(normal, ways(lines)) * (rng.normal(1) * 0.004 * k * bow)[..., None]
        ends = np.linalg.norm(lines[:, -1] - tie, axis=1) < 0.035 * k
        into, on = (tie, tie - flow.out[np.linalg.norm(flow.points - tie, axis=1).argmin()] * 0.004 * k) if tail is None else (tail[0][5], tail[0][11])
        last = lines[:, -1]
        longer = np.concatenate([lines, (0.35 * last + 0.65 * into)[:, None], (on + 0.3 * (last - into))[:, None]], 1)
        lines = np.where(ends[:, None, None], eased(evened(longer), 3), lines)
        if wave is not None and layer != "under":
            phase = 2 * np.pi * (s / wave[0] + 0.8 * Drift(k)(lines[:, 0])[:, None])[..., None] + rng.normal(1)[..., None] * 0.3
            lines = lines + np.cross(normal, ways(lines)) * (TIGHT * wave[1] * rise(t, 0.05, 0.3) * (1 - rise(t, 0.7, 0.95)))[..., None] * np.sin(phase)
        lines = eased(coat.lifted(lines, np.where(t > 0.04, 0.0018 * k * coat.thin, -9) * np.ones((n, 1))), 2)
        found.append(locks(lines, normal, wide * k * rng.uniform(0.8, 1.25), ([0, 0.05, 0.14, 0.6, 1], [0.4, 0.75, 1, 0.75, 0.34]), layer, rng.keys, np.radians(rng.normal() * 5)))
        if layer != "strand":
            found[-1] = on_clay(coat, found[-1])
        return lines.reshape(-1, 3)
    for layer, room, high, wide in (("under", 0.017, (0.35, 0.6), 0.026), ("sleek", 0.0095, (0.82, 1.02), 0.019), ("strand", 0.021, (1.0, 1.14), 0.011)):
        mine = lay(layer, coat.spots(room * k, seed, layer, edge), 0, wide, high)
        for turn in range(1, 5 if layer != "strand" else 1):  # where the locks spread apart, more of them start between
            far = nearest(flow.points, mine, most=0.05 * k)[1] if len(mine) else np.full(len(flow.points), np.inf)
            i = coat.spots(0.8 * wide * k, seed, f"{layer} {turn}", (far > (0.33 * wide + 0.0012) * k) & ~flow.finish)
            if not len(i):
                break
            mine = np.concatenate([mine, lay(layer, i, 0.02 * k, wide, high, turn)])
    if tail is not None:
        found.append(hanging(coat, seed, *tail, wave))
    return together(found)


# Rings of locks in a tail, from the inside: how many, how far out, their layer, and their width and how much they stray, of the tail's width
RINGS = [(8, 0.4, "tail", 0.283, 0.02), (13, 0.72, "tail", 0.264, 0.02), (24, 0.95, "tail", 0.245, 0.02), (16, 1.02, "lock", 0.123, 0.057), (9, 1.07, "strand", 0.094, 0.057)]
TIGHT = 0.25               # of the height of a wave, on hair that is drawn tight
FLATTER = 0.55             # of its width, how deep a tail is


def hanging(coat, seed, path, wide, wave=None):
    """A tail of locks in rings around a path, which has its width at every place."""
    n, most, along = len(path), wide.max(), ways(path[None])[0]
    side = np.eye(3)[[0, 2][int(abs(along[0, 0]) > 0.8)]]
    sides_ = []
    for way in along:  # carried along, so the tail never twists by itself
        side = flat(side, way)
        sides_.append(side)
    side, t, found = np.array(sides_), np.linspace(0, 1, n), []
    out = np.cross(side, along)
    out *= np.sign((out[:n // 2] * (coat.flow.out[np.linalg.norm(coat.flow.points - path[0], axis=1).argmin()])).sum()) or 1
    share = np.maximum(wide / most, 0.3)
    for ring, (count, far, layer, width, stray) in enumerate(RINGS):
        rng = Luck.at(seed, np.arange(count)[:, None] * [1, 0, 0], f"ring {ring}")
        turn = 2 * np.pi * (np.arange(count) + rng.uniform(-0.18, 0.18) + 0.5 * (far == 0.72))[:, None] / count
        turn = turn + rng.normal(1) * (0.1 if layer == "tail" else 0.3) * t
        size, own = wide / 2 * far * rng.uniform(0.94, 1.04, 1), rng.normal(2)[..., None] * stray * most * rise(t, 0.15, 0.9)
        lines = path + side * (size * np.sin(turn) + own[:, 0])[..., None] + out * (FLATTER * size * np.cos(turn) + own[:, 1])[..., None]
        if wave is not None:  # locks beside each other wave together, and more toward the tip
            far_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
            phase = 2 * np.pi * far_ / wave[0] + 0.7 * np.sin(turn) + rng.normal(1) * 0.45
            high = wave[1] * np.minimum(share, 1) * rise(t, 0.04, 0.4) * rng.uniform(0.7, 1.2, 1)
            lines = lines + side * (high * np.sin(phase))[..., None] + out * (0.5 * high * np.cos(phase))[..., None]
        face = unit(side * (FLATTER * np.sin(turn))[..., None] + out * np.cos(turn)[..., None])
        at = t * rng.uniform(0.82, 1, 1) * (n - 1)
        at = at[:, np.linspace(0, n - 1, PLACES).round().astype(int)]
        shape = np.interp(at / (n - 1), t, share) * np.interp(np.linspace(0, 1, PLACES), [0, 0.6, 1], [1, 1, 0.55])
        found.append(locks(picked(lines, at), picked(face, at), width * most * rng.uniform(0.85, 1.15), shape, layer, rng.keys, np.radians(rng.normal() * 6)))
    return together(found)


# Curls somebody drew

def drawn_curl(coat, line, out, wide, free, over_skin):
    """The middle of a round lock along a line that lies on the hair or in the open. Its root dives into the hair."""
    k, t = coat.k, np.linspace(0, 1, PLACES)
    line, out = eased(evened(line[None]), 4), out[None]
    line = line + out * ((0.3 if over_skin else 0.18) * wide - (wide + 0.003 * k) * (1 - rise(t, 0, 0.14 if over_skin else 0.2)))[None, :, None]
    line = eased(coat.lifted(line, np.where(t > 0.12, 0.0035 * k, -9)[None]), 2)
    up, _, near = coat.on(line[:, 0])  # it starts in the hair, not on it
    line = line - coat.flow.out[near][:, None] * (np.clip(up + 0.004 * k, 0, SUNK * k)[:, None] * (1 - rise(t, 0, 0.2)))[..., None]
    if not free:  # it rests on the hair
        up, _, near = coat.on(line)
        far = np.linalg.norm(line - coat.flow.points[near], axis=2)
        move = (coat.flow.points[near] - line) * (np.maximum(far - 0.45 * wide, 0) / np.maximum(far, 1e-9) * (up > -0.002 * k))[..., None]
        line = eased(line + eased(move, 12), 4)
    return line[0]


def gaps(coat, path, wide):
    """Where a lock leaves the hair and comes back to it, and stays so near that a gap looks like a mistake: the first and last row of each, from where the
    lock comes out of the hair to where it is in it again. Higher up, air under it is what one expects, and a tip in the open hides nothing."""
    up, aside, near = coat.on(path)
    over = aside < CLAY_NEAR * coat.k
    inner = np.linalg.norm(coat.edge[None] - coat.flow.points[near][:, None], axis=2).min(1, initial=1) > INNER * coat.k  # nearer the edge one sees skin under it anyway
    most = wide * (LIFTED + 0.31 * plump(np.linspace(0, 1, PLACES), 0.12))  # the underside of a lock is that much lower than its middle
    high, down, found = up > most, over & (up <= most), []
    ends = np.flatnonzero(np.diff(np.r_[0, high.astype(int), 0]))
    for first, last in zip(ends[::2], ends[1::2] - 1):
        if last - first >= 2 and first > 0 and down[first - 1] and last < PLACES - 1 and down[last + 1] and (over & inner)[first:last + 1].all() and (up - most)[first:last + 1].max() < AIR * coat.k:
            while first > 0 and up[first] > 0 and (over & inner)[first - 1]:
                first -= 1
            while last < PLACES - 1 and up[last] > 0 and (over & inner)[last + 1]:
                last += 1
            found.append((first, last))
    return found


def backed(coat, path, wide, number, color, rng):
    """What lies behind a lock that stands a little off the hair: a dark card on edge from the lock down into the clay, so nobody looks through under it."""
    found, (up, aside, near) = [], coat.on(path)
    over = aside < CLAY_NEAR * coat.k  # past the edge of the hair there is nothing to close
    into = np.maximum(0.003 * coat.k, np.minimum(0.003 * coat.k + BED * coat.k, 0.5 * coat.thick[near]))  # the hair there can lie that much deeper than its clay
    foot = eased((coat.flow.points[near] - coat.flow.out[near] * into[:, None])[None], 4)
    rows = []
    for first, last in gaps(coat, path, wide):
        while first > 0 and up[first] > -0.5 * into[first] and over[first - 1]:
            first -= 1
        while last < PLACES - 1 and up[last] > -0.5 * into[last] and over[last + 1]:
            last += 1
        if rows and first <= rows[-1][1]:  # it runs into the one before, so one card lies behind both
            first, last = rows[-1][0], max(rows.pop()[1], last)
        rows.append((first, last))
    for first, last in rows:
        at = np.linspace(first, last, PLACES)[None]
        top, low = picked(path[None], at)[0], picked(foot, at)[0]
        top = top + unit(top - low) * 0.18 * wide  # strands are thin along its side, so that lies in the lock
        # Both ends get lower toward the hair, or they would stick out of it. On a short one the two slopes meet instead of crossing.
        up, down = np.minimum([3, 6], np.array([1, 2]) * (last - first) / 3)
        tall = np.linalg.norm(top - low, axis=1) * np.interp(at[0], [first, first + up, last - down, last], [0.3, 1, 1, 0.1 if last < PLACES - 1 else 0.3])
        face = flat(np.cross(ways(path[None])[0][np.round(at[0]).astype(int)], unit(top - low)), ways(((top + low) / 2)[None])[0])
        found.append(locks(((top + low) / 2)[None], face, tall.max(), (tall / tall.max())[None], "back", rng.new(), 0.0, color, number))
    return together(found)


def beneath(coat, path, wide, off):
    """Places all over the gaps that have to be closed, from the lock down to the clay but `off` from its middle at least, and which way the lock runs there."""
    found = [np.zeros((0, 6))]
    near, along = coat.on(path)[2], ways(path[None])[0]
    for first, last in gaps(coat, path, wide):
        rows = np.arange(first, last + 1)
        for t in np.linspace(0.3, 1, 8):
            move = (coat.flow.points[near[rows]] - path[rows]) * t
            use = np.linalg.norm(move, axis=1) > off
            found.append(np.c_[path[rows] + move, along[rows]][use])
    return np.concatenate(found)
