"""The quads of a mesh with good loops, from coarse to fine, and how they are laid onto clay.

Lengths are in shares of a side of the coarse quads, so a hand, a body and an elephant are all the same."""
from functools import cached_property
from itertools import product

import numpy as np

from model import facing, on_face, unit
from nearest import Faces

WAYS = unit(np.array([way for way in product((-1, 0, 1), repeat=3) if any(way)], float))
ALIKE = 0.55  # of 1, for a face to be looked at from one of those ways
SLIDE = 0.003  # how much of the pull goes along the clay, so points keep their distances
# How stiff the quads are, how often they are pulled, and from how far off a place on the clay still pulls half: wide first, or an ear stays beside its clay.
FAR = [(30, 5, 5), (10, 6, 3.3), (3, 6, 2.5), (1, 6, 1.6), (0.3, 5, 1.3)]
CLOSE = [(3, 4, 1.3), (1, 4, 1), (0.3, 3, 0.7)]
FINER = [[(1, 3, 1), (0.3, 3, 0.7), (0.1, 3, 0.5)], [(0.3, 2, 0.33), (0.1, 2, 0.33), (0.03, 2, 0.25)]]
LAST = 0.1  # the same for the finest quads, which only go straight to the clay
UNITS = 1, 0.01, 0.001  # a mesh can already lie where the clay is, in meters, centimeters or millimeters
WIDE = 3    # how far around a mark the mesh goes along with it


def triangles(quads):
    """Both halves of every quad. One that names a corner twice has three sides."""
    faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    return faces[faces[:, 0] != faces[:, 2]]


def out_of(points, faces):
    """Which way the surface faces at every point."""
    way = facing(points, faces)
    return unit(np.stack([np.bincount(faces.ravel(), np.repeat(column, 3), len(points)) for column in way.T], 1))


class Level:
    """Quads, and how each is cut into smaller ones: from every corner to the middles of its two sides and its own middle."""

    def __init__(self, quads, count, cut=True):
        self.quads, self.count = quads, count
        if not cut:
            return
        real = np.ones(quads.shape, bool)
        real[:, 3] = quads[:, 3] != quads[:, 0]
        self.real, after = real, np.where(real, np.roll(quads, -1, 1), -1)
        sides = np.sort(np.stack([quads, after], 2), 2)
        self.sides, side, beside = np.unique(sides[real], axis=0, return_inverse=True, return_counts=True)
        self.rim = beside == 1
        self.middle = np.full(quads.shape, -1)          # the point that halves the side after each corner
        self.middle[real] = count + side.ravel()
        self.first = np.cumsum(real.sum(1)) - real.sum(1)  # the first smaller quad in each
        self.above, corner = np.nonzero(real)
        last = np.where(corner > 0, corner - 1, real.sum(1)[self.above] - 1)
        self.center = count + len(self.sides) + np.arange(len(quads))
        self.smaller = np.stack([quads[real], self.middle[real], self.center[self.above], self.middle[self.above, last]], 1)

    def smoothed(self, points):
        """The points of the smaller quads on a smooth surface (Catmull and Clark's rule). The first ones are the points there were."""
        share, row = self.real[..., None] / self.real.sum(1)[:, None, None], self.above
        center = (points[self.quads] * share).sum(1)
        half, beside = points[self.sides].mean(1), self.mean_of(self.middle[self.real] - self.count, center[row], len(self.sides))
        middle = np.where(self.rim[:, None], half, (half + beside) / 2)
        ends = self.sides.ravel()
        many = np.maximum(np.bincount(ends, minlength=self.count), 1)[:, None]
        around, along = self.mean_of(self.quads[self.real], center[row], self.count), self.mean_of(ends, np.repeat(half, 2, 0), self.count)
        still = np.zeros(self.count, bool)
        still[self.sides[self.rim]] = True
        return np.concatenate([np.where(still[:, None], points, (around + 2 * along + (many - 3) * points) / many), middle, center])

    @staticmethod
    def mean_of(rows, values, count):
        many = np.maximum(np.bincount(rows, minlength=count), 1)
        return np.stack([np.bincount(rows, column, count) / many for column in values.T], 1)


class Net:
    """The points of one level in their own shape, each tied to those of the quads around it."""

    def __init__(self, level, points):
        self.level, self.points, quads = level, points, level.quads
        pairs = np.sort(np.concatenate([quads[:, pair] for pair in ([0, 1], [1, 2], [2, 3], [3, 0], [0, 2], [1, 3])]), 1)
        pairs = np.unique(pairs[pairs[:, 0] != pairs[:, 1]], axis=0)
        self.one, self.other = np.concatenate([pairs, pairs[:, ::-1]]).T
        order = np.argsort(self.one, kind="stable")
        self.one, self.other, count = self.one[order], self.other[order], np.bincount(self.one, minlength=len(points))
        self.many, self.start = count.astype(float), np.cumsum(count) - count
        self.way, self.faces = points[self.one] - points[self.other], triangles(quads)
        self.rim = np.zeros(len(points), bool)
        self.rim[level.sides[level.rim]] = True

    def around(self, values):
        return np.add.reduceat(values, self.start, 0)

    def turns(self, now):
        """How the surroundings of every point have turned and grown."""
        both = self.around((now[self.one] - now[self.other])[:, :, None] * self.way[:, None])
        long = self.around((self.way ** 2).sum(1))
        both, long = (some + 0.5 * self.around(some[self.other]) / self.many.reshape(-1, *[1] * (some.ndim - 1)) for some in (both, long))
        u, size, v = np.linalg.svd(both)
        size[:, 2] *= (sign := np.sign(np.linalg.det(u @ v)))
        u[:, :, 2] *= sign[:, None]
        return u @ v * (size.sum(1) / np.maximum(long, 1e-300))[:, None, None]

    def eased(self, now, stiff, pull, toward, rounds=60, close=1e-3):
        """The points where their turned surroundings and the clay agree. `pull` is how strongly each is pulled along every axis, `toward` that times the place."""
        turn = self.turns(now)
        want = stiff * self.around(np.einsum("nij,nj->ni", (turn[self.one] + turn[self.other]) / 2, self.way)) + toward

        def held(points):
            return stiff * (self.many[:, None] * points - self.around(points[self.other])) + np.einsum("nij,nj->ni", pull, points)
        ready = np.linalg.inv(pull + (stiff * self.many + 1e-9)[:, None, None] * np.eye(3))
        left = want - held(now)
        step = near = np.einsum("nij,nj->ni", ready, left)
        size = first = (left * near).sum()
        for _ in range(rounds):
            if size <= close ** 2 * first:
                break
            there = held(step)
            far = size / (step * there).sum()
            now, left = now + far * step, left - far * there
            near, before = np.einsum("nij,nj->ni", ready, left), size
            size = (left * near).sum()
            step = near + size / before * step
        return now


class Clay:
    """Finds the nearest place on clay that faces about the same way, so an upper lip never lands on the lower one."""

    def __init__(self, points, faces, rim=None):
        self.points, self.faces, self.out, self.way, self.sets = points, faces, out_of(points, faces), unit(facing(points, faces)), {}
        self.rim = rim  # which points lie on an open end. A place beyond that has no clay to go to, so it gets no direction

    def nearest(self, places, out):
        """The place for each, and the way the clay faces there."""
        way, there, face = (out @ WAYS.T).argmax(1), places.copy(), np.zeros(len(places), int)
        for k in np.unique(way):
            if k not in self.sets:
                rows = np.flatnonzero(self.way @ WAYS[k] > ALIKE)
                self.sets[k] = rows, Faces(self.points[self.faces[rows]]) if len(rows) else None
            (rows, faces), mine = self.sets[k], way == k
            if faces:
                there[mine], near = faces.nearest(places[mine])
                face[mine] = rows[near]
        a, b, c = (self.points[self.faces[face, k]] - there for k in range(3))
        share = np.stack([np.linalg.norm(np.cross(p, q), axis=1) for p, q in ((b, c), (c, a), (a, b))], 1) + 1e-300
        out = unit((self.out[self.faces[face]] * share[..., None]).sum(1))
        if self.rim is not None:
            out[(share * ~self.rim[self.faces[face]]).sum(1) < 1e-3 * share.sum(1)] = 0
        return there, out


class Loops:
    """A mesh of quads in its own shape, at every level from its own quads to the finest."""

    def __init__(self, points, quads, finest=3):
        self.levels = [Level(quads, len(points))]
        for k in range(finest):
            self.levels.append(Level(self.levels[-1].smaller, self.levels[-1].center[-1] + 1, k + 1 < finest))
        self.shape(points)

    def shape(self, points):
        """Take on another shape, given by the first points. The finer ones follow, on a smooth surface through those."""
        held = points
        for _ in range(9):
            smooth = self.levels[1].smoothed(self.levels[0].smoothed(held))
            held = held + points - smooth[:len(points)]
        for level in self.levels[2:-1]:
            smooth = level.smoothed(smooth)
        self.points = smooth
        self.nets = [Net(level, smooth[:level.count]) for level in self.levels[:-1]]

    @cached_property
    def side(self):
        """How long a side of the first quads is."""
        return float(np.median(np.linalg.norm(np.subtract(*self.points[self.levels[0].sides].transpose(1, 0, 2)), axis=1)))

    def finer(self, now, k):
        """Where the points of the next level are when those of this one are here: each goes along with the ones it lies between."""
        turn, smaller = self.nets[k].turns(now), self.levels[k].smaller
        first = smaller[:, 0]
        places = now[first][:, None] + np.einsum("nij,nkj->nki", turn[first], self.points[smaller] - self.points[first][:, None])
        return Level.mean_of(smaller.ravel(), places.reshape(-1, 3), self.levels[k + 1].count)

    def pulled(self, now, k, clay, steps):
        """The points of one level on the clay, with ever less stiffness."""
        net = self.nets[k]
        for stiff, rounds, reach in steps:
            for _ in range(rounds):
                there, out, much = self.found(now, net.faces, clay, reach)
                much[net.rim] *= 0.05
                pull = much[:, None, None] * (out[:, :, None] * out[:, None] * (1 - SLIDE) + SLIDE * np.eye(3))
                now = net.eased(now, stiff, pull, np.einsum("nij,nj->ni", pull, there))
        return now

    def found(self, now, faces, clay, reach):
        """Where each point belongs on the clay, the way it faces there, and how surely."""
        way = out_of(now, faces)
        there, out = clay.nearest(now, way)
        far = np.linalg.norm(there - now, axis=1)
        return there, out, np.clip((way * out).sum(1) * 1.6 - 0.6, 0, 1) / (1 + (far / (reach * self.side)) ** 2) ** 2

    def laid(self, now, clay, steps, marks=None):
        """All points of the finest level on the clay, from where the first ones are now. `marks` are numbers of points and where on the clay those
        belong. They bend the shape the mesh keeps to, softly, so no single point is held by force and the loops around it come along."""
        if marks and len(marks[0]):
            rows, goals = marks

            def near(some):
                return np.exp(-((some[:, None] - goals) ** 2).sum(2) / 2 / (WIDE * self.side) ** 2)
            hold, side = near(goals) + 0.02 * np.eye(len(goals)), self.side
            for again in range(3):
                now = self.pulled(now, 0, clay, steps[-3:] if again else steps)
                for k in range(len(self.nets)):
                    now = self.finer(now, k)
                push = np.linalg.solve(hold, goals - now[rows])
                now = np.concatenate([some + near(some) @ push for some in np.array_split(now, len(now) * len(goals) // 5_000_000 + 1)])
                now = now[:self.levels[0].count]
                self.shape(now)
                self.side = side
            steps = CLOSE[1:]
        now = self.pulled(now, 0, clay, steps)
        for k, finer in enumerate(FINER[:len(self.nets) - 1]):
            now = self.pulled(self.finer(now, k), k + 1, clay, finer)
        for k in range(len(FINER), len(self.nets)):
            now = self.finer(now, k)
            there, out, much = self.found(now, triangles(self.levels[k + 1].quads), clay, LAST)
            now = now + (much * ((there - now) * out).sum(1))[:, None] * out
        return now

    def lined_up(self, clay, turn=True, rounds=30):
        """How the first points move onto the clay whole, also turned and resized if they can `turn`: what to multiply them with, and what to add."""
        net = self.nets[0]
        size = np.ptp(clay.points, 0).max() / np.ptp(net.points, 0).max() if turn else 1
        middle = [(some.min(0) + some.max(0)) / 2 for some in (net.points, clay.points)]
        tries = [(np.eye(3) * size, middle[1] - size * middle[0]), *((np.eye(3) * unit, np.zeros(3)) for unit in (UNITS if turn else (1,)))]

        def off(move):
            now = net.points @ move[0].T + move[1]
            way = out_of(now, net.faces)
            there, out = clay.nearest(now, way)
            return now, there, np.linalg.norm(there - now, axis=1), (way * out).sum(1)
        move = min(tries, key=lambda move: np.median(off(move)[2]))
        for _ in range(rounds):
            now, there, far, same = off(move)
            use = (same > 0.5) & (far <= np.percentile(far, 80)) & ~net.rim
            if use.sum() < 4:
                break
            a, b = net.points[use], there[use]
            if turn:
                u, much, v = np.linalg.svd((b - b.mean(0)).T @ (a - a.mean(0)))
                sign = np.array([1, 1, np.sign(np.linalg.det(u @ v))])
                by = (u * sign) @ v * (much * sign).sum() / ((a - a.mean(0)) ** 2).sum()
            else:
                by = np.eye(3)
            before, move = now, (by, b.mean(0) - by @ a.mean(0))
            if np.abs(net.points @ by.T + move[1] - before).max() < 0.02 * self.side * np.cbrt(np.linalg.det(by)):
                break
        return move


def off_patch(places, corners):
    """The way from the nearest place between the four corners to each place, with the quad split along the better of its diagonals."""
    best = None
    for halves in (((0, 1, 2), (0, 2, 3)), ((1, 2, 3), (1, 3, 0))):
        ways = [places - on_face(places, *corners[:, half].transpose(1, 0, 2)) for half in halves]
        long = [np.linalg.norm(way, axis=1) for way in ways]
        way, far = np.where((long[0] <= long[1])[:, None], *ways), np.minimum(*long)
        best, least = (way, far) if best is None else (np.where((far < least)[:, None], way, best), np.minimum(far, least))
    return best
