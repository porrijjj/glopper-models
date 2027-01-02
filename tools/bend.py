"""Bends a model that has no skeleton yet, by joints that somebody places in the poses file. Only a test of the mesh: Rigging builds the real skeleton.

Clay follows the visible mesh and supplies missing measurements across gaps. Where limbs lie close together,
their surfaces tell which one a point belongs to. Cloth that spans both still bends with both.
"""
import shutil
import tempfile
import weakref
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from pathlib import Path

import numpy as np

from join_parts import join_parts
from model import File, Unreadable, facing, joined, listed, named, unit
from nearest import Faces
from picture import THREADS, length
from rig import Joint, Pose, Rig
from surface import EXACT

SOFT = 1.3    # how far to each side of a joint the bend reaches, in times the thickness of what bends there
EVEN = 1.0    # how far around a point its share is evened out, in the same measure
MORE = 1.4    # times the thickness of a bone, as thick as it can count around its joint. A knuckle would swell with the whole palm
LIMB = 0.5    # times the thickness of what it hangs on beside others, as thick as a limb can count
NEAR = 2.0    # times that thickness, from where on a joint decides more and more sharply
APART = 1.0   # times that thickness, from where on neighbors such as two fingers no longer pull on each other
CLEAR = 0.8   # how much nearer to one bone than to another a place has to be, as a share of both distances, to go along with it alone
SPLIT = 0.6   # the same between two neighbors
CLEARANCE = 1.25  # how far from the parent bone to look for separate limbs, in times its radius
SMOOTH = 360  # most steps along the surface to soften a bend on a fine mesh
AROUND = np.concatenate([np.stack(np.meshgrid(*[(-1, 1)] * 3), -1).reshape(-1, 3) / 3 ** 0.5, np.eye(3), -np.eye(3)])
BLEND = 2     # how sharply a place near a bend belongs to the nearer of the two bones that meet there
ROUND = 0.3   # how softly a place is held back when a bend would swing it away from both, as a share of how far it moved
ALONE, LARGE = 2, 0.006  # this many times the thickness of the nearest bone away from it, and this share of the surface, is a part without a joint
LOOKS = 500  # places on a part where it is looked at what it lies on
ROWS, COLUMNS = 8, 12  # places along and around a bone where its thickness is measured


def eased(share):
    share = np.clip(share, 0, 1)
    return share * share * (3 - 2 * share)


def spun(ways, axis, degrees):
    """Each of these turned by its own angle around one axis."""
    turn = np.radians(degrees)[:, None]
    return ways * np.cos(turn) + np.cross(axis, ways) * np.sin(turn) + axis * (ways @ axis)[:, None] * (1 - np.cos(turn))


def neighbors(x, f):
    """Mean value weights around each vertex, normalized to sum to one."""
    a, b, c = f.T
    a, b, c = np.r_[a, b, c], np.r_[b, c, a], np.r_[c, a, b]
    u, v = unit(x[b] - x[a]), unit(x[c] - x[a])
    tangent = np.linalg.norm(u - v, axis=1) / np.maximum(np.linalg.norm(u + v, axis=1), 1e-6)
    a, b = np.r_[a, a], np.r_[b, c]
    length = np.linalg.norm(x[a] - x[b], axis=1)
    weight = np.r_[tangent, tangent] / length
    total = np.bincount(a, weight, len(x))
    weight /= np.maximum(total[a], 1e-300)
    return a, b, length, weight, total


class Bones:
    """The lines from joint to joint, how thick the model is around each, and how much every place goes along with them."""

    def __init__(self, joints, holder, parts):
        """`holder` has the name of the joint that each one hangs on, or None."""
        self.joints, self.holder, self.names = joints, holder, list(joints)
        self.at, self.way = (np.array([getattr(joints[name], what) for name in self.names]) for what in ("place", "along"))
        self.long = np.array([joints[name].long for name in self.names])
        self.up = [None if holder[name] is None else self.names.index(holder[name]) for name in self.names]
        self.fork = np.array([self.up.count(k) > 1 for k in range(len(self.names))])
        self.others = [[n for n, up in enumerate(self.up) if n != k and up == self.up[k]] for k in range(len(self.names))]
        self.below = np.array([[self.hangs(n, k) for n in range(len(self.names))] for k in range(len(self.names))])
        self.above = self.below.T & ~self.below
        self.ends, self.last = self.at + self.way * self.long[:, None], self.below.sum(1) == 1
        self.order = np.argsort(self.above.sum(1), kind="stable")  # what others hang on comes first
        self.families = [[k, *self.others[k]] for k in self.order if k < min(self.others[k], default=len(self.names))]
        places = np.concatenate([p.points[p.faces].mean(1) for p in parts])
        self.bare = []  # joints with nothing around them
        self.thick = self.measured(places)
        self.reach = np.clip(self.around_joints(places), self.thick, MORE * self.thick)
        self.size = np.linalg.norm(np.ptp(np.concatenate([p.points for p in parts]), 0))

    def hangs(self, n, k):
        while n is not None and n != k:
            n = self.up[n]
        return n is not None

    def measured(self, places):
        """Half of how far apart the first surfaces on opposite sides of each bone are, in the middle of what is found all around it. So a bone that is off
        the middle of a curved tail counts as thick as the tail."""
        thick = np.zeros(len(self.names))
        for k, name in enumerate(self.names):
            off = places - self.at[k]
            along, (x, y) = off @ self.way[k] / self.long[k], (off @ self.joints[name].sides[0].T).T
            beside = (along > 0) & (along < 1)
            cell = (along[beside] * ROWS).astype(int) * COLUMNS + ((np.arctan2(y, x)[beside] / np.pi + 1) * COLUMNS / 2).astype(int) % COLUMNS
            first = np.full(ROWS * COLUMNS, np.inf)
            np.minimum.at(first, cell, np.hypot(x, y)[beside])
            found = first.reshape(ROWS, 2, -1).mean(1).ravel()
            found = found[np.isfinite(found)]
            if len(found) > len(first) / 4:
                thick[k] = np.median(found)
            else:  # what is there lies to one side of it, as a skirt beside a hand that is not in these files
                self.bare.append(name)
        self.found = thick.copy()
        for k in self.order:  # an upper arm inside the chest of an animal would count as thick as the chest
            limb = self.others[k] and not self.fork[k]  # a chest beside two legs has limbs of its own
            thick[k] = min([thick[k] or self.long[k] / 3, *([] if self.up[k] is None else [(LIMB if limb else 1) * thick[self.up[k]]])])
        return thick

    def around_joints(self, places):
        """The same around each joint, in all directions square to its bone or up to 45 degrees off."""
        thick = np.zeros(len(self.names))
        for k, name in enumerate(self.names):
            off = places - self.at[k]
            along, (x, y), far = off @ self.way[k], (off @ self.joints[name].sides[0].T).T, np.linalg.norm(off, axis=1)
            beside = np.abs(along) < 0.7 * far
            cell = ((along / far)[beside] * 2.8 + 2).astype(int) * COLUMNS + ((np.arctan2(y, x)[beside] / np.pi + 1) * COLUMNS / 2).astype(int) % COLUMNS
            first = np.full(4 * COLUMNS, np.inf)
            np.minimum.at(first, cell, far[beside])
            found = first[np.isfinite(first)]
            thick[k] = np.median(found) if len(found) > COLUMNS else 0
        return thick

    def outside(self, places):
        """How far each place is outside the tube around every bone, or minus how far it is inside."""
        off = places[:, None] - self.at
        along = np.einsum("nkj,kj->nk", off, self.way)
        beside = np.sqrt(np.maximum((off ** 2).sum(2) - along ** 2, 0)) - self.thick
        far = np.hypot(np.maximum(beside, 0), np.maximum(np.maximum(-along, along - self.long), 0))
        return np.where(far > 0, far, beside)

    def follows(self, k, places, outside):
        """How much places go along with a joint and not with what it hangs on. Next to the joint this changes softly. Farther away the nearer of the two
        decides more and more sharply, so an arm that goes up leaves the skirt beside it alone."""
        own, rest = (np.maximum(outside[:, some].min(1), 0) for some in (self.below[k], self.above[k]))
        far = np.linalg.norm(places - self.at[k], axis=1) / (NEAR * self.reach[k])
        both = np.maximum(own + rest, 1e-300)
        past = (rest - own) * np.maximum(own, rest) / both  # between two tubes both change at once
        return eased(0.5 + past / (2 * SOFT * self.reach[k]) + eased(far - 1) * (rest - own) / both / CLEAR / 2)

    def beside(self, k, places, outside):
        """How much places belong to a joint and not to its neighbors on the same bone, such as the other fingers of a hand. Next to the joint all do."""
        own, share = outside[:, self.below[k]].min(1), np.ones(len(outside))
        for n in self.others[k]:
            other = outside[:, self.below[n]].min(1)
            both = np.maximum(own, 0) + np.maximum(other, 0)
            soft = 1 / (both + self.thick[self.below[k] | self.below[n]].min() / 4)
            share *= eased(0.5 + (other - own) * soft / SPLIT / 2)
        return 1 - (1 - share) * eased(np.linalg.norm(places - self.at[k], axis=1) / self.reach[k] - APART)

    def separate(self, family, points, faces, beside, from_surface):
        """Follow the skin from the ends of neighboring limbs inward, stopping where they meet their parent.
        A patch reaching both ends, such as a skirt, must still share the movement."""
        up = self.up[family[0]]
        radius = max(self.thick[up], self.found[up])

        def away(places):
            off = places - self.at[up] - self.along(up, places)[:, None] * self.way[up] * self.long[up]
            return np.linalg.norm(off, axis=1) / radius

        distance = away(points)
        far = distance > CLEARANCE
        edges = np.vstack([faces[:, :2], faces[:, 1:], faces[:, ::2]])
        region = joined(len(points), edges[far[edges].all(1)])
        # A patch reaches a branch if it gets closer to its end than to the parent, and clearly
        # closer than to the other ends. The whole patch follows it, including the back of a heel.
        gap = np.full((len(points), len(family)), np.inf)
        for i, k in enumerate(family):
            for n in np.flatnonzero(self.below[k] & self.last):
                gap[:, i] = np.minimum(gap[:, i], np.linalg.norm(points - self.ends[n], axis=1))
        nearest, close = gap.argmin(1), gap.min(1)
        gap[np.arange(len(points)), nearest] = np.inf
        clear = close < CLEAR * gap.min(1)
        anchor = far & clear & (close < distance * radius)
        if not anchor.any():
            return
        held = np.zeros_like(gap, bool)
        held[region[anchor], nearest[anchor]] = True
        # A branch that forks before clearing the parent is itself a trunk. A fork farther
        # down, such as the toes of one foot, still belongs to a single limb here.
        trunk = self.below[family][:, self.fork & (away(self.at) < NEAR)].any(1)
        held[held[:, trunk].any(1)] = False
        held = held[region]
        count = held.sum(1)
        # A detached piece needs no blend. On continuous skin, keep the soft bend near the parent unless
        # another limb would take over a patch that does not run to it.
        attached = np.zeros(len(points), bool)
        attached[region[faces[~far[faces].all(1)]]] = True
        share = beside[:, family]
        foreign = np.where(held, 0, share).max(1)
        local = np.where(held, share, 0).max(1)
        crossed = np.zeros(len(points), bool)
        crossed[region[(foreign > local) & (count > 0)]] = True
        free = ~attached[region] | crossed[region]
        amount = np.where(free, 1, eased(distance - NEAR))
        for i, k in enumerate(family):
            alone = (count > 0) & (~held[:, i] | (count == 1))
            from_surface |= alone & (amount > 0)
            beside[alone, k] += (held[alone, i] - beside[alone, k]) * amount[alone]
        if (crossed & attached).any():
            return radius, distance

    def along(self, k, places):
        return np.clip((places - self.at[k]) @ self.way[k] / self.long[k], 0, 1)

    def shares(self, places, faces=None, from_surface=None):
        """How much each place goes along with every joint, as its end swings and as it twists.
        Mark in `from_surface` where the answer depends on the way the faces are joined."""
        with ThreadPoolExecutor(THREADS) as pool:
            found = list(pool.map(self.some_shares, np.array_split(places, len(places) // 8192 + 1)))
        swing, beside = (np.concatenate(some) for some in zip(*found))
        own, changes = {}, []
        if from_surface is None:
            from_surface = np.zeros(len(places), bool)
        for family in self.families:
            if faces is not None and len(family) > 1 and self.up[family[0]] is not None:
                if patch := self.separate(family, places, faces, beside, from_surface):
                    changes.append((family, *patch))
            most = swing[:, family].max(1)
            swing[:, family] *= beside[:, family]
            # between the roots of two fingers a place follows both, but together no more than it would follow one alone
            part = np.minimum(most / np.maximum(swing[:, family].sum(1), 1e-300), 1)
            for k in family:
                part_of = part if self.up[k] is None else part * own[self.up[k]]
                own[k] = beside[:, k] * part_of
                swing[:, k] *= part_of
        for family, radius, distance in changes:
            self.soften(places, faces, swing, family, radius, distance, from_surface)
        twist = swing.copy()
        for k in range(len(self.names)):
            ends = [n for n, up in enumerate(self.up) if up == k]
            if self.up[k] is not None and ends:
                twist[:, k] *= self.along(k, places)
                for n in ends:  # what hangs on a bone goes with the place where it hangs
                    twist[:, k] += (self.along(k, self.at[n][None]) - twist[:, k]) * swing[:, n]
        return np.stack([swing, twist])

    @staticmethod
    def soften(points, faces, swing, family, radius, d, from_surface):
        """Spread a change at the attachment along the skin. Mean value coordinates give closer neighbors more
        say, and keep a straight slope on a flat patch even when the triangles are uneven."""
        # Keep half a radius of smoothing beyond the cut, taper over the next radius, and
        # leave a buffer so the edge of the calculation is invisible.
        end = CLEARANCE + 1.5
        mask = d < end + 0.3
        f = np.cumsum(mask)[faces[mask[faces].all(1)]] - 1
        if not len(f):
            return
        x = points[mask]
        a, b, length, weight, total = neighbors(x, f)
        along = eased(end - d[mask]) * (total > 0)
        from_surface[mask] |= along > 0
        # In a random walk the distance covered grows as the square root of the number of steps.
        count = int(np.clip((0.5 * radius / np.median(length)) ** 2, 1, SMOOTH))
        for n in family:
            values = swing[mask, n]
            if not values.any():
                continue
            for _ in range(count):
                values = 0.25 * values + 0.75 * np.bincount(a, weight * values[b], len(x))
            swing[mask, n] += (values - swing[mask, n]) * along

    def some_shares(self, places):
        swing = np.ones((len(places), len(self.names)))
        outside, beside = self.outside(places), np.empty_like(swing)
        for k in range(len(self.names)):
            beside[:, k] = self.beside(k, places, outside)
            if self.above[k].any():
                reach = EVEN * self.reach[k] * np.clip(2 - np.linalg.norm(places - self.at[k], axis=1) / (NEAR * self.reach[k]), 0, 1)
                swing[:, k] = self.follows(k, places, outside)
                near = np.flatnonzero(reach > 0)
                if len(near):
                    swing[near, k] *= 2
                    for way in AROUND:
                        moved = places[near] + reach[near, None] * way
                        swing[near, k] += self.follows(k, moved, self.outside(moved))
                    swing[near, k] /= len(AROUND) + 2
        return swing, beside

    def whole(self, k):
        """The shares of what goes along with one joint alone."""
        swing, chain = (self.above[k] | (np.arange(len(self.names)) == k)).astype(float), k
        twist = swing.copy()
        while (up := self.up[chain]) is not None:  # it hangs where the next joint does
            twist[up] = self.along(up, self.at[chain][None])[0] if self.up[up] is not None else 1
            chain = up
        return [swing, twist]

    def between(self, places, chosen):
        """Bend only at the transitions between the named bones. The motion of each
        includes what it hangs on, even when the part never bends there itself."""
        branches = {}
        for k in self.order:
            if k in chosen:
                up = self.up[k]
                while up is not None and up not in chosen:
                    up = self.up[up]
                branches.setdefault(up, []).append(k)

        def distance(k):
            end = self.at[k] + self.along(k, places)[:, None] * self.long[k] * self.way[k]
            return np.linalg.norm(places - end, axis=1)

        own = {None: np.ones(len(places))}
        for up, family in branches.items():
            # Where the chain forks, share the incoming movement between the nearest
            # branches, counting only the bones chosen for this part.
            split = np.ones((len(family), len(places)))
            if len(family) > 1:
                gaps = np.array([np.minimum.reduce([distance(n) for n in chosen if self.below[k, n]]) for k in family])
                split = eased(1 - (gaps - gaps.min(0)) / (self.long[family, None] / 3))
                split /= split.sum(0)
            for k, share in zip(family, split):
                if up is not None:
                    # A plane across the bend divides the two rigid ends. Limit the
                    # transition to leave room on each bone for the next joint.
                    way = self.way[up] + self.way[k]
                    way = unit(way) if np.linalg.norm(way) > 1e-6 else self.way[k]
                    width = min(self.long[up], self.long[k]) / 3
                    share *= eased(0.5 + (places - self.at[k]) @ way / (2 * width))
                own[k] = own[up] * share
            own[up] -= sum(own[k] for k in family)
        weights = np.stack([own[k] for k in chosen], axis=1)
        return np.einsum("nk,kij->inj", weights, [self.whole(k) for k in chosen]).clip(0, 1)

    def held_back(self, k, before, turned, whole, way):
        """How far to pull places back that a turn swings away from the bones. Just behind a knuckle a place goes along a little, and would rise around the
        joint as a lump. No place ends up farther from the line of both bones than it was, and none is pulled farther than the turn moved it."""
        back = self.at[self.up[k]] - self.at[k]
        back = unit(back) if back.any() else -self.way[k]

        def line(places, ways):
            ends = [np.maximum(places @ way, 0)[:, None] * way for way in ways]
            gaps = [np.maximum(np.linalg.norm(places - end, axis=1), 1e-12) for end in ends]
            first = (1 / (1 + (gaps[0] / gaps[1]) ** BLEND))[:, None]
            end = ends[0] * first + ends[1] * (1 - first)
            return end, np.linalg.norm(places - end, axis=1)

        (_, room), (end, gap) = line(before, (back, self.way[k])), line(turned, (back, way))
        most = np.minimum(np.linalg.norm(turned - before, axis=1), np.linalg.norm(turned - whole, axis=1)) + 1e-12
        over = (gap - room + np.hypot(gap - room, ROUND * most)) / 2
        return (end - turned) * (over / (1 + (over / most) ** 4) ** 0.25 / np.maximum(gap, 1e-12))[:, None]

    def bend(self, places, shares, turns, slides=(), middle=None):
        """Where these places go. The joint farthest from the body turns first, so each one takes along what hangs on it. `middle` is that of a stiff part,
        which goes along whole."""
        swing, twist = shares
        if middle is not None:
            places, (swing, twist) = np.concatenate([places, middle[None]]), (np.broadcast_to(some[:1], (len(some) + 1, some.shape[1])) for some in shares)
        for k in sorted(range(len(self.names)), key=lambda k: self.below[k].sum()):
            joint, at = self.joints[self.names[k]], self.at[k]
            state = turns.get(joint.name, np.zeros(3))
            if state[2]:
                places = at + spun(places - at, joint.along, state[2] * twist[:, k])
            if far := np.linalg.norm(state[:2]):
                axis, before = np.cross(joint.along, unit(state[:2] @ joint.sides[0])), places - at
                places = at + spun(before, axis, far * swing[:, k])
                some = np.flatnonzero((swing[:, k] > 0) & (swing[:, k] < 1))
                if len(some) and self.up[k] is not None:
                    whole, way = (spun(ways, axis, np.full(len(ways), far)) for ways in (before[some], joint.along[None]))
                    held = self.held_back(k, before[some], places[some] - at, whole, way[0])
                    places[some] += held if middle is None else held[-1]
            if joint.name in slides:
                places = places + swing[:, k, None] * slides[joint.name]
        return places if middle is None else places[:-1]


class Bent(File):
    """A model as the joints of a poses file bend it."""

    def __init__(self, path, rig, pose):
        self.rig, self.pose = rig, pose
        super().__init__(path, shapes=rig.stance(pose)[1])

    def posed(self, number, surface):
        points, normals, tangents = super().posed(number, surface)
        moved = self.rig.bones.bend(points, self.rig.shares(number, surface), self.pose.turns, self.pose.moves, self.rig.middle.get(number))
        if normals is not None:
            faces = (self._values(surface["indices"]).ravel() if "indices" in surface else np.arange(len(points))).reshape(-1, 3)
            before, after = (around(some, faces) for some in (points, moved))
            normals = unit(turned_along(normals, before, after))
            tangents = None if tangents is None else np.c_[unit(turned_along(tangents[:, :3], before, after)), tangents[:, 3]]
        return moved, normals, tangents


def around(points, faces):
    """Which way the faces around each point look together, one meter long, or nothing where they cancel out."""
    out, ways = np.zeros((3, len(points))), facing(points, faces)
    for k in range(3):
        out[k] = sum(np.bincount(faces[:, corner], ways[:, k], len(points)) for corner in range(3))
    return unit(out.T)


def lies_on(parts, others):
    """For each of these parts, the number of the other one that most of it lies nearest to."""
    faces = Faces(np.concatenate([p.points[p.faces] for p in others])) if parts else None
    owner = np.repeat(np.arange(len(others)), [len(p.faces) for p in others])
    for p in parts:
        some = np.linspace(0, len(p.faces) - 1, min(LOOKS, len(p.faces))).astype(int)
        yield np.bincount(owner[faces.nearest(p.points[p.faces[some]].mean(1))[1]]).argmax()


def by_name(parts, others):
    """Match the path under the file, then the short name, only where unique on both sides."""
    matches = {}
    for key in (lambda p: p.path[1:], lambda p: p.name):
        here, there = Counter(map(key, parts)), Counter(map(key, others))
        names = {key(p): n for n, p in enumerate(others) if here[key(p)] == there[key(p)] == 1}
        for n, p in enumerate(parts):
            if key(p) in names:
                matches.setdefault(n, names[key(p)])
    return matches


def matching(parts, others):
    matches = by_name(parts, others)
    lies = lies_on([p for n, p in enumerate(parts) if n not in matches], others)
    return [matches[n] if n in matches else next(lies) for n in range(len(parts))]


def clay_pieces(clay):
    """Join across seams where a change of normals or material split the indices.
    At a contact between closed pieces an edge can have four faces. Never bridge it."""
    f = clay.faces
    group = joined(len(clay.points), np.vstack([f[:, :2], f[:, 1:]]))
    if np.all(group == group[0]):
        return group
    points, faces = clay.places
    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    edge = np.minimum(a, b) * len(points) + np.maximum(a, b)
    order = np.argsort(edge)
    starts = np.flatnonzero(np.r_[True, np.diff(edge[order]) != 0, True])
    first = starts[:-1][np.diff(starts) == 2]
    pairs = order[np.stack([first, first + 1], 1)]
    pairs = pairs[a[pairs[:, 0]] == b[pairs[:, 1]]]
    return joined(len(group), group[f[pairs // 3, 0]])[group]


def area_samples(surface):
    # Sample uniformly in area. A dense detail should not outweigh the rest of the surface.
    a, b, c = surface.corners.transpose(1, 0, 2)
    area = np.cumsum(np.linalg.norm(np.cross(b - a, c - a), axis=1))
    count = min(LOOKS, len(area))
    return np.searchsorted(area, area[-1] * (np.arange(count) + 0.5) / count)


def support(clay, group, mesh, source):
    """A mesh part drawn on the clay should project onto it and back to
    itself over most of its area. A mere contact does not do that."""
    low, high = clay.points.min(0), clay.points.max(0)
    skin = None
    matches = {}
    # Check the named layer last. Without any other candidates the piece
    # cannot span several parts, so it needs no second search.
    for part, surface, lo, hi in sorted(mesh.skin, key=lambda item: item[0] is source):
        if part is source and not matches:
            break
        if (low > hi).any() or (high < lo).any():
            continue
        rows = area_samples(surface)
        at = surface.middle[rows]
        # Skip a part if most sampled triangles cannot reach the clay box.
        outside = np.maximum(0, np.maximum(low - at, at - high))
        if (np.linalg.norm(outside, axis=1) > surface.reach[rows]).sum() * 2 >= len(rows):
            continue
        if skin is None:
            skin = Faces(clay.points[clay.faces])
        there, faces = skin.nearest(at)
        same = np.einsum("ij,ij->i", surface.way[rows], skin.way[faces]) > 0
        if same.sum() * 2 <= len(rows):
            continue
        skin_mesh, nodes = mesh.all_skin
        back, which = skin_mesh.nearest(there)
        same &= nodes[which] == part.node
        if same.sum() * 2 > len(rows):
            pieces = group[clay.faces[faces, 0]]
            # A coarse triangle can cut across a curve. Use the measured
            # round-trip distance as the allowance for this part.
            gap = np.linalg.norm(there - at, axis=1) + np.linalg.norm(back - there, axis=1)
            limit = max(EXACT * surface.largest, gap[same].max())
            for piece in np.unique(pieces[same]):
                matches.setdefault(piece, []).append((part, surface, limit))
    return matches


def nearest_parts(clay, group, surfaces):
    """Choose the layer that best fits each separate piece when there is no local match."""
    points = clay.points
    owner = np.empty(len(points), int)
    size = np.bincount(group)
    best = np.where(size, np.inf, 0.0)
    low, high = points.min(0), points.max(0)

    def distance(item):
        _, _, lo, hi = item
        return np.linalg.norm(np.maximum(0, np.maximum(lo - high, low - hi)))

    for item in sorted(surfaces, key=distance):
        if distance(item) > best[size > 0].max():
            break
        part, surface, lo, hi = item
        # Even with overlapping boxes the mean distance to the box can
        # already rule out a part, without visiting any of its triangles.
        gap = np.linalg.norm(np.maximum(0, np.maximum(lo - points, points - hi)), axis=1)
        if not (np.bincount(group, gap) < best * size).any():
            continue
        there, _ = surface.nearest(points)
        fit = np.bincount(group, np.linalg.norm(there - points, axis=1)) / np.maximum(size, 1)
        take = fit < best
        best[take] = fit[take]
        owner[take[group]] = part.node
    return owner


def owners(clay, source, mesh, group):
    """Find the visible patches on each piece and leave gaps for the
    continuous bend along the clay."""
    surfaces = mesh.skin
    if len(surfaces) == 1:
        return np.full(len(group), surfaces[0][0].node)
    matches = support(clay, group, mesh, source)
    spans = np.zeros(group.max() + 1, bool)
    owner = np.full(len(group), -1)
    for piece, choices in matches.items():
        if len(choices) < 2:
            continue
        spans[piece] = True
        rows = np.flatnonzero(group == piece)
        points = clay.points[rows]
        best = np.full(len(rows), np.inf)
        for part, surface, limit in sorted(choices, key=lambda item: item[0].node):
            low, high = part.points.min(0) - limit, part.points.max(0) + limit
            some = np.flatnonzero(((points >= low) & (points <= high)).all(1))
            if not len(some):
                continue
            there, _ = surface.nearest(points[some])
            gap = np.linalg.norm(points[some] - there, axis=1)
            take = (gap <= limit) & (gap < best[some])
            owner[rows[some[take]]] = part.node
            best[some[take]] = gap[take]
    single = ~spans[group]
    if single.any():
        if source is not None and np.all(group == group[0]):
            owner[:] = source.node
        else:
            owner[single] = nearest_parts(clay, group, surfaces)[single]
    return owner


def turned_along(ways, before, after):
    """These directions turned as far, and around the same axis, as each point's `before` has to turn to become `after`."""
    axis, even = np.cross(before, after), (before * after).sum(1)[:, None]
    return ways * even + np.cross(axis, ways) + axis * ((axis * ways).sum(1)[:, None] / np.maximum(1 + even, 1e-6))


class PlacedRig(Rig):
    """Joints that the poses file places in one or several files without a skeleton."""

    def __init__(self, paths, joints, stiff, like=None, follows=None):
        """`joints` has for every name where it is, where its far end is and the name of the joint it hangs on, or None. `stiff` has the parts that keep
        their shape, each with the joint it hangs on, or None where its place decides. `follows` limits a part to the joints named for it.
        `like` is the rig of a mesh whose clay this is, so that the clay follows it wherever they coincide."""
        path = paths[0]
        if len(paths) > 1:
            folder = tempfile.mkdtemp(prefix="poses-")
            weakref.finalize(self, shutil.rmtree, folder, True)
            path = Path(folder) / "together.glb"
            join_parts(paths, path)
        self.file, self.clips = File(path), {}
        self.doc, self.nodes = self.file.json, self.file.json.get("nodes", [])
        self.joints = {name: Joint(len(self.nodes) + k, name, at, unit(to - at), np.linalg.norm(to - at), 1, None) for k, (name, (at, to, _)) in enumerate(joints.items())}
        for name, (_, _, on) in joints.items():
            self.joints[name].hangs_on = on and self.joints[on].node
        self.known, self.stiff, self.middle, self.placed, self.unlike = {}, {}, {}, (joints, stiff), []
        self.like, self.from_surface, self.follows = like, {}, {}
        if like:
            self.bones, self.size = like.bones, like.size
            if like.stiff:
                self.as_stiff_as(like)
            self.unmapped = {p.node for p in self.file.parts if p.node not in self.stiff}
            self.sources = {self.file.parts[i].node: like.file.parts[j] for i, j in by_name(self.file.parts, like.file.parts).items()}
            return
        self.bones = Bones(self.joints, {name: on for name, (_, _, on) in joints.items()}, self.file.parts)
        self.size = self.bones.size
        for word, on in stiff.items():
            rows = named([word], self.file.parts)
            points = np.concatenate([self.file.parts[n].points[np.unique(self.file.parts[n].faces)] for n in rows])  # several parts can share one list of points
            shares = [np.median(some, 0) for some in self.bones.shares(points)] if on is None else self.bones.whole(self.bones.names.index(self.joint(on).name))
            self.middle |= {self.file.parts[n].node: points.mean(0) for n in rows}
            self.stiff |= {self.file.parts[n].node: shares for n in rows}
        for word, names in (follows or {}).items():
            if not isinstance(names, list) or not names or not all(isinstance(name, str) and name.strip() for name in names):
                raise Unreadable(f'In "follows", give {word} one or more joint names in [ ].')
            chosen = {self.bones.names.index(self.joint(name).name) for name in names}
            for n in named([word], self.file.parts):
                part = self.file.parts[n]
                if part.node in self.stiff:
                    raise Unreadable(f'{part.title} is in both "stiff" and "follows". Choose one.')
                if part.node in self.follows:
                    raise Unreadable(f'{part.title} is named twice in "follows". Give it one list of joints.')
                self.follows[part.node] = sorted(chosen)

    def as_stiff_as(self, like):
        """Keep the shape of the clay of every stiff part of the mesh: what has the same name, or else what lies on it, as clay often has names of its own.
        `unlike` says which stiff parts are in clay that bends or goes with another joint, as when a buckle is one piece with its belt."""
        for part, n in zip(self.file.parts, matching(self.file.parts, like.file.parts)):
            node = like.file.parts[n].node
            if node in like.stiff:
                self.stiff[part.node], self.middle[part.node] = like.stiff[node], like.middle[node]
        odd = [part.title for part, n in zip(like.file.parts, matching(like.file.parts, self.file.parts))
               if part.node in like.stiff and not np.allclose(self.stiff.get(self.file.parts[n].node, np.nan), like.stiff[part.node], atol=0.05)]
        if odd:
            self.unlike.append(f"{listed(odd)} {'is stiff, but its' if len(odd) == 1 else 'are stiff, but their'} clay is missing or joined to clay that bends. A difference there is no fault of the mesh.")

    def part_shares(self, part):
        values = [self.shares(part.node, s) for s, _ in part.surfaces]
        return values[0] if len(values) == 1 else np.concatenate(values, axis=1)

    def on_part(self, part, points, faces=None, from_surface=None):
        if part.node in self.follows:
            return self.bones.between(points, self.follows[part.node])
        return self.bones.shares(points, faces, from_surface)

    @cached_property
    def skin(self):
        """Flexible mesh surfaces and their bounds, shared by all the clay."""
        def bounds(p):
            surface = Faces(p.points[p.faces])
            exact = EXACT * surface.largest
            return p, surface, p.points.min(0) - exact, p.points.max(0) + exact

        return [bounds(p) for p in self.file.parts if p.node not in self.stiff]

    @cached_property
    def all_skin(self):
        """A single index to find which part is closest to a point on the clay."""
        faces = Faces(np.concatenate([s.corners for _, s, _, _ in self.skin]))
        nodes = np.repeat([p.node for p, *_ in self.skin], [len(p.faces) for p, *_ in self.skin])
        return faces, nodes

    def on_mesh(self, clay, source):
        """Local patches can identify several parts even across missing skin.
        At contacts, or where a layer is hidden, use the name or the whole piece."""
        if source is not None and np.array_equal(source.points, clay.points) and np.array_equal(source.faces, clay.faces):
            return self.part_shares(source)
        points = clay.points
        group = clay_pieces(clay)
        owner = owners(clay, source, self, group)
        shares = np.empty((2, len(points), len(self.joints)))
        for p, surface, _, _ in self.skin:
            some = np.flatnonzero(owner == p.node)
            if not len(some):
                continue
            values = self.part_shares(p)
            if self.from_surface[p.node].any():
                near, rows = surface.nearest(points[some])
                shares[:, some] = self.carried_by(p, values, points[some], near, rows)
            else:
                shares[:, some] = self.on_part(p, points[some])
        if (owner < 0).any():
            self.fill_skin(clay, group, shares, owner < 0)
        return shares

    def fill_skin(self, clay, group, shares, missing):
        """Continue the bend along the clay between visible patches. Join
        copies at material seams but never join separate touching pieces."""
        places, index = np.unique(np.column_stack([clay.points, group]), axis=0, return_inverse=True)
        points = places[:, :3]
        faces = index[clay.faces]
        faces = faces[(faces != np.roll(faces, 1, 1)).all(1)]
        bones = Bones(self.joints, self.bones.holder, [clay])
        # Missing skin can leave bones bare, narrowing the bend on every
        # branch below them. Let the clay supply the missing thickness.
        bones.thick = np.maximum(bones.thick, self.bones.thick)
        bones.reach = np.maximum(bones.reach, self.bones.reach)
        values = bones.shares(points, faces)
        # Smooth the bend only inside the opening, holding the mesh edges fixed.
        # A short edge counts more, so fine detail at the rim cannot make a step.
        fixed = np.zeros(len(points), bool)
        fixed[index[~missing]] = True
        values[:, index[~missing]] = shares[:, ~missing]
        a, b, distance, weight, total = neighbors(points, faces)
        free = np.flatnonzero(~fixed & (total > 0))
        if not len(free):
            shares[:, missing] = values[:, index[missing]]
            return
        a, b, distance, weight = (v[~fixed[a]] for v in (a, b, distance, weight))
        square = np.bincount(a, weight * distance ** 2, len(points))[free]
        # A random walk spans a radius in about (radius / edge length)^2
        # steps. Fine edges near a cut need enough steps to meet the rim.
        rim = fixed[b]
        step = np.median(distance[rim]) if rim.any() else np.median(distance)
        active = np.unique(np.r_[free, b])
        for kind in values:
            for k, radius in enumerate(bones.reach):
                field = kind[:, k].copy()
                if not np.ptp(field[active]):
                    continue
                # Keep the local bend as a guide over long gaps. For small
                # triangles the neighboring values carry more weight.
                keep = square / (square + radius ** 2)
                original = field[free] * keep
                count = int(np.clip((radius / step) ** 2, 1, SMOOTH))
                for _ in range(count):
                    average = np.bincount(a, field[b] * weight, len(points))[free]
                    updated = original + (1 - keep) * average
                    change = np.abs(updated - field[free]).max()
                    field[free] = updated
                    if change < 1e-6:
                        break
                kind[:, k] = field.clip(0, 1)
        shares[:, missing] = values[:, index[missing]]

    def carried_by(self, part, values, points, near, rows):
        """Interpolate the shares at the nearest place on this part."""
        corners = part.faces[rows]
        use = self.from_surface[part.node][corners]
        if not use.any():
            return self.on_part(part, points)
        a, b, c = (part.points[corners[:, k]] - near for k in range(3))
        weights = np.stack([np.linalg.norm(np.cross(p, q), axis=1) for p, q in ((b, c), (c, a), (a, b))], 1)
        weights[weights.sum(1) == 0, 0] = 1
        weights /= weights.sum(1, keepdims=True)
        # A mesh can leave out clay hidden under another layer. A distant edge of the
        # right part tells us little there. Between half and five typical triangle
        # widths away, ease back to the bend given by position.
        longest = np.zeros(len(part.faces))
        for k in range(3):
            edge = part.points[part.faces[:, k]] - part.points[part.faces[:, k - 1]]
            np.maximum(longest, np.linalg.norm(edge, axis=1), out=longest)
        distance = np.linalg.norm(points - near, axis=1) / max(np.median(longest), 1e-12)
        far = eased((distance - 0.5) / 4.5)
        # Only the shares decided by the surface need interpolation. Elsewhere the joints already
        # give the same answer at any place, even between the points of a coarse mesh.
        some = ~use.all(1) | (far > 0)
        free = self.on_part(part, points[some])

        # Interpolate differences so a share of exactly one stays one.
        def at(k):
            shares = values[:, corners[:, k]]
            shares[:, some] = np.where(use[some, k, None], shares[:, some], free)
            return shares

        base = at(0)
        result = base + (at(1) - base) * weights[:, 1, None] + (at(2) - base) * weights[:, 2, None]
        result[:, some] += (free - result[:, some]) * far[some, None]
        return result.clip(0, 1)

    def shares(self, number, surface):
        """The shares of the points of a surface at rest."""
        key = number, surface["attributes"]["POSITION"]
        if key not in self.known:
            if number in self.stiff:
                count = len(self.file.posed(number, surface)[0])
                self.known[key] = [np.broadcast_to(some, (count, len(some))) for some in self.stiff[number]]
            else:
                part = next(p for p in self.file.parts if p.node == number)
                if self.like:
                    shares = self.like.on_mesh(part, self.sources.get(number))
                    self.unmapped.discard(number)
                    if not self.unmapped:
                        # Later poses reuse the weights. Release the mesh search trees
                        # before the posed copies of the clay need the space.
                        self.like.__dict__.pop("skin", None)
                        self.like.__dict__.pop("all_skin", None)
                else:
                    # A seam can split a single surface over several materials or copies of one point.
                    points, rows = np.unique(part.points, axis=0, return_inverse=True)
                    faces = rows[part.faces]
                    from_surface = np.zeros(len(points), bool)
                    shares = self.on_part(part, points, faces[(faces != np.roll(faces, 1, 1)).all(1)], from_surface)
                    self.from_surface[number] = from_surface[rows]
                    shares = shares[:, rows]
                start = 0
                for s, _ in part.surfaces:
                    position = s["attributes"]["POSITION"]
                    count = self.doc["accessors"][position]["count"]
                    self.known[number, position] = shares[:, start:start + count]
                    start += count
        return self.known[key]

    def held(self, part, surface):
        swing = self.shares(part.node, surface)[0]
        own = swing.copy()  # what is left of each share when the joints that hang on it have taken theirs
        for k, up in enumerate(self.bones.up):
            if up is not None:
                own[:, up] -= swing[:, k]
        return np.array([joint.node for joint in self.joints.values()]), np.tile(np.arange(len(self.joints)), (len(own), 1)), np.maximum(own, 0)

    def alone(self, turned):
        """What to say about every large part of the surface that lies far from every bone and yet goes along with one of these joints, as a skirt with the
        hand beside it when no joint was placed for the hips. What is stiff does not bend, so it needs no joint of its own."""
        if not turned:
            return []
        columns = [self.bones.names.index(name) for name in turned]
        areas = [np.linalg.norm(facing(p.points, p.faces), axis=1) for p in self.file.parts]
        large, spots = LARGE * sum(a.sum() for a in areas), []
        for part, area in zip(self.file.parts, areas):
            if part.node in self.stiff or area.sum() < large:
                continue
            swing = np.concatenate([self.shares(part.node, s)[0][:, columns].max(1) for s, _ in part.surfaces])
            moving = np.flatnonzero((swing[part.faces].mean(1) > 0.02) & (area > 0))
            points = part.points[part.faces[moving]].mean(1)
            near, far = [], []
            for some in np.array_split(points, len(points) // 8192 + 1):
                outside = self.bones.outside(some)
                near.append(outside.argmin(1))
                far.append(outside.min(1) > ALONE * self.bones.thick[near[-1]])
            rows = np.flatnonzero(np.concatenate(far))
            if not len(rows):
                continue
            # Join only distant faces. A near strip can separate two regions of a single piece.
            vertices, faces = part.places
            faces = faces[moving[rows]]
            group = joined(len(vertices), np.vstack([faces[:, :2], faces[:, 1:]]))[faces[:, 0]]
            size = np.bincount(group, area[moving[rows]])
            near = np.concatenate(near)
            for region in np.flatnonzero(size >= large):
                some = rows[group == region]
                weights = area[moving[some]]
                bone = np.bincount(near[some], weights).argmax()
                center = np.average(points[some], 0, weights)
                place = points[some[np.linalg.norm(points[some] - center, axis=1).argmin()]]
                spots.append((size[region], part.title, self.bones.names[bone], place))
        return [f"{title}: a large part of it lies far from every joint and still bends with {bone}, "
                f"near {' '.join(f'{x:.3f}' for x in place)}. Place a joint there too, even if it never turns."
                for _, title, bone, place in sorted(spots, key=lambda spot: -spot[0])]

    def about(self, turned):
        """How thick each bone was measured, as a joint in the wrong place shows there."""
        said = [f"{name}: goes {', '.join(joint.sides[1])}. " + ("Nothing is around it" if name in self.bones.bare else f"The model is {length(2 * thick, 2)} thick around it") for (name, joint), thick in zip(self.joints.items(), self.bones.found)]
        return ["Bent by the joints of the poses file, as a test of the mesh. Rigging builds the real skeleton.", *self.alone(turned), *said]

    def stance(self, pose):
        return {self.joint(name).node: np.pad(self.joints[name].turn(state), (0, 1)) for name, state in pose.turns.items()}, super().stance(Pose(pose.name, shapes=pose.shapes))[1]

    def states(self, joint, places):
        return joint.state(places[..., :3, :3])

    def posed(self, pose):
        return Bent(self.file.path, self, pose)
