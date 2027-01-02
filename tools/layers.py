"""Compares two parts by their surfaces as they are, without lids: cloth over cloth, a shaft in an open sleeve, a sheet over a body.

A lid makes a solid out of a part that ends open inside another one. It is wrong where something goes through the opening, as an arm through the cuff of a
sleeve, because the sleeve would count as filled.
"""
from functools import cached_property, lru_cache

import numpy as np

from model import facing, joined, unit
from nearest import Faces
from surface import EXACT, crossings

TIMES = 3     # as far apart as two layers lie in most places at rest, two places on them still count as lying together
NUDGE = np.array([0.53, 0.31, 0.79]) * 3e-6  # of the size. Edges that meet edges exactly, as in mirrored parts, would break up the line where two skins cross
STRAIGHT = 0.8  # of the way to the nearest place on another skin that goes along the way it faces there. Beside a rim it is less
LOOKS = 32    # spots that are looked at from all around
ALIKE = 4     # times the smaller piece, up to which a piece that is cut off on the other part can be what comes through


def cached_method(method):
    """Keep the answers on the object. A shared method cache would hold every pose and all its geometry."""
    return cached_property(lambda self: lru_cache(None)(method.__get__(self)))


class Skin:
    """The faces of a part, in the order of the file."""

    def __init__(self, points, faces):
        self.points, self.faces, self.corners = points, faces, points[faces]
        way = facing(points, faces)
        size = np.linalg.norm(way, axis=1)
        self.area, self.way, self.real = size / 2, unit(way), np.flatnonzero(size > 0)
        some = self.corners[self.real].reshape(-1, 3)
        self.low, self.high = some.min(0), some.max(0)

    def spread(self, apart):
        """Spots spread evenly over it, about this far apart: the face each is on and where on it."""
        count = np.ceil(self.area / apart ** 2).astype(int)
        face = np.repeat(np.arange(len(count)), count)
        step = np.arange(len(face)) - np.repeat(np.cumsum(count) - count, count) + 0.5
        u, v = np.sqrt(step * 0.7548776662 % 1), step * 0.5698402910 % 1  # fills any triangle evenly
        return face, np.stack([1 - u, u * (1 - v), u * v], 1)

    @cached_property
    def found(self):
        return Faces(self.corners[self.real])

    def nearest(self, points):
        """The nearest place to each point, how far off it is, and its face."""
        places, face = self.found.nearest(points)
        return places, np.linalg.norm(places - points, axis=1), self.real[face]

    @cached_method
    def seen_along(self, look):
        """The way across, up and toward somebody who looks from there, all faces as seen that way, and the box around each."""
        across = unit(np.cross(look, np.eye(3)[np.abs(look).argmin()])[None])[0]
        axes = np.stack([across, np.cross(look, across), look], 1)
        faces = self.corners[self.real] @ axes
        return axes, faces, faces.min(1), faces.max(1)

    def hides(self, point, look):
        """Whether it is in front of a point for somebody who looks from there."""
        axes, faces, low, high = self.seen_along(tuple(look))
        x, y, near = point @ axes
        a, b, c = faces[(low[:, 0] <= x) & (high[:, 0] >= x) & (low[:, 1] <= y) & (high[:, 1] >= y) & (high[:, 2] > near)].transpose(1, 0, 2)
        parts = np.stack([(p[:, 0] - x) * (q[:, 1] - y) - (p[:, 1] - y) * (q[:, 0] - x) for p, q in ((b, c), (c, a), (a, b))], 1)
        over = ((parts >= 0).all(1) | (parts <= 0).all(1)) & (parts.sum(1) != 0)
        parts, depth = parts[over], np.stack([a, b, c], 1)[over][..., 2]
        return bool(((parts * depth).sum(1) / parts.sum(1) > near).any())

    def at(self, face, share):
        return np.einsum("ij,ijk->ik", share, self.corners[face])

    def share(self, face, places):
        """Where on its face each of these places is."""
        a, b, c = self.corners[face].transpose(1, 0, 2)
        across = np.cross(b - a, c - a)
        return np.stack([(np.cross(p - places, q - places) * across).sum(1) for p, q in ((b, c), (c, a), (a, b))], 1) / np.maximum((across ** 2).sum(1), 1e-300)[:, None]


def openings(points, faces):
    """The sides of the faces that end open, the opening each belongs to, and the middle of every opening."""
    ends = np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2)
    edge, count = np.unique(np.sort(ends, 1) @ [len(points), 1], return_inverse=True, return_counts=True)[1:]
    rim = ends[count[edge] == 1]
    if not len(rim):
        return rim, np.zeros(0, int), np.zeros((0, 3))
    hole = np.unique(joined(len(points), rim)[rim[:, 0]], return_inverse=True)[1]
    return rim, hole, np.stack([np.bincount(hole, along) for along in points[rim[:, 0]].T], 1) / np.bincount(hole)[:, None]


class Opening:
    """The flat lid of an opening, spots just inside of it, and its rim."""

    def __init__(self, rim, middle):
        a, b = rim.transpose(1, 0, 2)
        corners = np.stack([b, a, np.broadcast_to(middle, a.shape)], 1)
        self.lid, self.rim = Skin(corners.reshape(-1, 3), np.arange(3 * len(a)).reshape(-1, 3)), (a + b) / 2
        out = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]).sum(0)
        deep = 0.01 * np.linalg.norm(np.ptp(self.rim, 0)) * unit(out[None])[0]
        self.spots = np.concatenate([middle + (self.rim - middle) * part for part in (0, 0.3, 0.6, 0.9)]) - deep


def through(some, other, inside):
    """Whether a part goes through one of these openings, whose rim stays free of it. `inside` says which spots are in that part, if it is a solid."""
    for one in some:
        if (np.maximum(one.lid.low - other.high, other.low - one.lid.high) > 0).any() or inside and inside(one.rim).mean() > 0.5:
            continue
        if inside and inside(one.spots).any() or len(cross(one.lid, other)[0]):
            return True
    return False


def cross(one, two):
    """Which faces of two skins pass through each other, and both ends of the line they share."""
    low, high = np.maximum(one.low, two.low), np.minimum(one.high, two.high)
    rows = [s.real[((s.corners[s.real].max(1) >= low) & (s.corners[s.real].min(1) <= high)).all(1)] for s in (one, two)]
    if (low > high).any() or not all(map(len, rows)):
        return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 2, 3))
    corners, way = (np.concatenate([some[r] for some, r in zip(both, rows)]) for both in ((one.corners, two.corners), (one.way, two.way)))
    count = len(rows[0])
    i, j, places = crossings(corners, way, (np.zeros(len(corners), int),) * 2, EXACT * np.abs(corners).max())
    keep = (i < count) & (j >= count)
    return rows[0][i[keep]], rows[1][j[keep] - count], places[keep]


def nudged(skin):
    """The skin a hair beside its place, to find where it crosses another."""
    return Skin(skin.points + NUDGE * np.abs([skin.low, skin.high]).max(), skin.faces)


def in_places(i, j, lines):
    """One number for every line along which two skins cross. Neighbors on it share a face, or an end where an edge meets an edge."""
    links, cells = [], lines.reshape(-1, 3) / (100 * NUDGE.max() * np.abs(lines).max())
    line = np.tile(np.repeat(np.arange(len(i)), 2), 4)
    grids = np.concatenate([np.c_[np.floor(cells + shift), np.full(len(cells), shift)] for shift in (0, 0.25, 0.5, 0.75)])  # ends this near share a cell in one of them
    for some in (i, j):
        order = np.argsort(some, kind="stable")
        links.append(np.stack([order[:-1], order[1:]], 1)[some[order[:-1]] == some[order[1:]]])
    cell = np.unique(grids, axis=0, return_inverse=True)[1].ravel()
    order = np.argsort(cell, kind="stable")
    links.append(np.stack([line[order[:-1]], line[order[1:]]], 1)[cell[order[:-1]] == cell[order[1:]]])
    return np.unique(joined(len(i), np.concatenate(links)), return_inverse=True)[1]


def cut_off(skin, rows, others, lines):
    """The pieces that the line where it crosses another skin cuts off from a skin, without the largest of each shape: a number for every point, or -1. `rows`
    are its faces that cross, `others` those they cross, and `lines` both ends of what they share."""
    ends = np.stack([skin.faces, np.roll(skin.faces, -1, 1)], 2)
    a, b = (skin.points[ends[rows][..., k]][:, None] for k in range(2))  # by line, end of it and side of the face
    along, off = b - a, lines[:, :, None] - a
    off = off - along * np.clip((off * along).sum(3) / np.maximum((along ** 2).sum(3), 1e-300), 0, 1)[..., None]
    away = np.linalg.norm(off, axis=3)
    line, end = np.nonzero(away.min(2) < 1e-9 * np.abs(skin.points).max())
    side = np.sort(ends[rows[line], away[line, end].argmin(1)], 1)
    # An edge that goes through the other skin once has its ends on both sides of it. Going through twice, it comes back.
    pierced = np.unique(np.c_[side, others[line]], axis=0)[:, :2]
    pierced, times = np.unique(pierced @ [len(skin.points), 1], return_counts=True)
    links = ends.reshape(-1, 2)
    free = ~np.isin(np.sort(links, 1) @ [len(skin.points), 1], pierced[times % 2 == 1])
    shape, piece = joined(len(skin.points), links), joined(len(skin.points), links[free])
    size = np.bincount(piece[skin.faces].ravel(), np.repeat(skin.area, 3), len(piece))
    order = np.lexsort((np.arange(len(piece)), -size[piece]))
    first = np.unique(shape[order], return_index=True)
    largest = np.zeros(len(piece), int)
    largest[first[0]] = piece[order[first[1]]]
    return np.where(piece == largest[shape], -1, piece), size


def meet(one, two, near):
    """How two skins meet, like `contact` does for solids, or None if they are not near: the gap or minus how far one comes through the other, both ends of
    that, in how many places, and where to look."""
    if np.maximum(one.low - two.high, two.low - one.high).max() >= near:
        return None
    exact = EXACT * max(np.abs([s.low, s.high]).max() for s in (one, two))
    beside = nudged(two)
    i, j, lines = cross(one, beside)
    if len(i):
        found = []
        for a, b, lies, rows, others in ((one, two, one, i, j), (two, one, beside, j, i)):
            piece, size = cut_off(lies, rows, others, lines)
            for n in np.unique(piece[piece >= 0]):
                points = a.points[piece == n]
                there, far, _ = b.nearest(points)
                k = far.argmax()
                found.append((size[n], far[k], *((points[k], there[k]) if a is one else (there[k], points[k]))))
        if found:
            least = min(size for size, *_ in found)
            _, deep, here, there = max((p for p in found if p[0] <= ALIKE * least), key=lambda p: p[1])
        else:  # it crosses from rim to rim, so nothing is cut off. Then only the faces that cross say how far
            ends = []
            for a, b, rows in ((one, two, i), (two, one, j)):
                points = a.points[np.unique(a.faces[rows])]
                there, far, face = b.nearest(points)
                side = ((points - there) * b.way[face]).sum(1) > 0
                n = min((far * (side == way)).argmax() for way in (False, True) if (side == way).any())
                ends.append((far[n], *((points[n], there[n]) if a is one else (there[n], points[n]))))
            deep, here, there = min(ends, key=lambda end: end[0])
        if deep > exact:
            return -deep, here, there, int(in_places(i, j, lines).max()) + 1, lines.mean(1)
    best = None
    for a, b in ((one, two), (two, one)):
        points = a.points[np.unique(a.faces[a.real])]
        points = points[((points > b.low - near) & (points < b.high + near)).all(1)]
        if len(points):
            there, far, _ = b.nearest(points)
            n = far.argmin()
            if best is None or far[n] < best[0]:
                best = far[n], *((points[n], there[n]) if a is one else (there[n], points[n]))
    if best is None:
        return None
    here = best[1]
    for _ in range(20):  # back and forth to the narrowest spot
        there = two.nearest(here[None])[0][0]
        here = one.nearest(there[None])[0][0]
    gap = np.linalg.norm(here - there)
    return None if gap >= near else (gap if gap > exact else 0, here, there, 0, (here + there)[None] / 2)


class Layers:
    """Two skins at rest, to tell in a pose whether one layer comes through the other or whether cloth or limbs only meet there."""

    def __init__(self, one, two, near, reach, inside, spots):
        """Places up to `near` apart always count as together, and none that are farther apart than `reach`, or than a few times what lies between the two in
        most places. `inside` has for each part what says which places lie inside it, or None for a sheet, and `spots` some of each skin: their faces and
        where on them."""
        self.skins, self.near, self.most, self.inside, self.some = (one, two), near, reach, inside, spots

    @cached_property
    def crossed(self):
        return len(cross(self.skins[0], nudged(self.skins[1]))[0]) > 0

    @cached_property
    def spots(self):
        """How the spots of each skin lie over the other at rest, of those that are near enough."""
        found = []
        for n, (face, share) in enumerate(self.some):
            rest, other = self.skins[::1 - 2 * n]
            places = rest.at(face, share)
            near = ((places > other.low - self.most) & (places < other.high + self.most)).all(1)
            found.append(self.lying(n, face[near], share[near]))
        return found

    @cached_property
    def reach(self):
        """How far apart two places on the two skins can be at rest and still count as together."""
        near, reach = self.near, self.most
        usual = [np.median(gap[over]) for _, _, _, _, gap, high, _ in self.spots if (over := (gap <= reach) & (np.abs(high) > STRAIGHT * gap)).any()]
        return min(max(TIMES * min(usual, default=0), near), reach)

    def lying(self, n, face, share):
        """How spots on one skin lie over the other at rest: the spots, their places, the nearest ones on the other, how far those are, how high above the
        other the spots are, and the faces they are over."""
        rest, other = self.skins[::1 - 2 * n]
        places = rest.at(face, share)
        near, gap, on = other.nearest(places)
        return face, share, places, near, gap, ((places - near) * other.way[on]).sum(1), on

    def in_pose(self, posed, inside, seen, least=0):
        """Where one layer comes through the other: whether that shows, how far, both ends in the pose and at rest, all such spots and in how many places.
        And where the two only meet: over what length, a spot in it, where that was on both at rest, in how many places, and all of them. Each is None if
        there is none. `seen` says which spots on a skin can be seen, by the way it faces there, and what comes through by up to `least` is left out."""
        i, j, lines = cross(posed[0], nudged(posed[1]))
        if not len(i):
            return None, None
        middle, number = lines.mean(1), in_places(i, j, lines)
        a, b = (rest.at(rows, now.share(rows, middle)) for rest, now, rows in zip(self.skins, posed, (i, j)))
        close = np.linalg.norm(a - b, axis=1) <= self.reach
        layers = np.unique(number[close])
        layered = np.isin(number, layers)
        out = [found for n, rows in enumerate((i[layered], j[layered])) if len(layers) and (found := self.turned_out(n, posed, inside, seen, least, np.unique(rows)))]
        # What crosses in a crease without a clear side is still something to look at, but not what crossed at rest already.
        other, meets = np.unique(number if not out and not self.crossed else number[~layered]), None
        if len(other):
            wide = {n: np.linalg.norm(np.ptp(lines[number == n].reshape(-1, 3), 0)) for n in other}
            most = max(other, key=wide.get)
            some = np.flatnonzero(number == most)
            n = some[np.linalg.norm(middle[some] - middle[some].mean(0), axis=1).argmin()]
            meets = wide[most], middle[n], a[n], b[n], len(other), middle[some]
        return (*max(out, key=lambda found: found[:2]), len(layers)) if out else None, meets

    def turned_out(self, n, posed, inside, seen, least, rows):
        """The spots of one skin that are on the other side of the other skin than at rest: whether any can be seen, how far the farthest of those is, both
        ends of that in the pose and at rest, and all spots. `rows` are its faces that cross the other."""
        other, (now, there) = self.skins[1 - n], posed[::1 - 2 * n]
        corners = np.concatenate([np.eye(3), np.full((1, 3), 1 / 3)])
        more = self.lying(n, np.repeat(rows, 4), np.tile(corners, (len(rows), 1)))
        face, share, places, near, gap, high, on = (np.concatenate(some) for some in zip(self.spots[n], more))
        sure = np.abs(high) > STRAIGHT * gap  # beside a rim there is no side
        keep = (gap <= self.reach) & (sure | (gap < self.near / 100))
        if not (keep & sure).any():
            return None
        usual = np.median(np.sign(high[keep & sure])) or 1
        side = np.where(np.abs(high) > self.near / 100, np.sign(high), usual)  # what lies on the other has no side of its own
        face, share, places, near, side, on = (some[keep] for some in (face, share, places, near, side, on))
        moved = now.at(face, share)
        # It has to be on the other side of the very place it lay over, and of the nearest one now. Around thick parts the nearest side can turn over by
        # itself, although nothing came through.
        over = ((moved - there.at(on, other.share(on, near))) * there.way[on]).sum(1) * side < 0
        across, far, on = there.nearest(moved)
        out = over & (((moved - across) * there.way[on]).sum(1) * side < -STRAIGHT * far) & (far > least)
        if self.inside[1 - n] and inside[1 - n]:  # in a fold the nearest side can be another one, although nothing came through
            out[out] = self.inside[1 - n](places[out]) != inside[1 - n](moved[out])
        out[out] = np.linalg.norm(places[out] - other.at(on[out], there.share(on[out], across[out])), axis=1) <= self.reach
        if not out.any():
            return None
        out = np.flatnonzero(out)
        first = out[np.argsort(-far[out], kind="stable")]
        first = np.r_[first[:LOOKS], first[LOOKS::max(len(first) // LOOKS, 1)]]  # the farthest, and some of all others
        # What lay under the other shows by itself when it comes out. What lay over it and sinks in shows by the skin that is over it now.
        shows = np.where(side[first] < 0, seen(moved[first], now.way[face[first]]), seen(across[first], there.way[on[first]]))
        n = first[shows][0] if shows.any() else first[0]
        return bool(shows.any()), far[n], moved[n], across[n], places[n], near[n], across[out]
