"""Bends a model that has no skeleton yet, by joints that somebody places in the poses file. Only a test of the mesh: Rigging builds the real skeleton.

How far a point goes along with a joint depends on nothing but where it is at rest. So cloth, what is under it and the clay it was made from all follow
alike wherever they lie together, whatever their triangles are.
"""
import shutil
import tempfile
import weakref
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from join_parts import join_parts
from model import File, facing, listed, named, unit
from nearest import Faces
from picture import THREADS, length
from rig import Joint, Pose, Rig

SOFT = 1.3    # how far to each side of a joint the bend reaches, in times the thickness of what bends there
EVEN = 1.0    # how far around a point its share is evened out, in the same measure
MORE = 1.4    # times the thickness of a bone, as thick as it can count around its joint. A knuckle would swell with the whole palm
LIMB = 0.5    # times the thickness of what it hangs on beside others, as thick as a limb can count
NEAR = 2.0    # times that thickness, from where on a joint decides more and more sharply
APART = 1.0   # times that thickness, from where on neighbors such as two fingers no longer pull on each other
CLEAR = 0.8   # how much nearer to one bone than to another a place has to be, as a share of both distances, to go along with it alone
SPLIT = 0.6   # the same between two neighbors
BORDER = 0.07  # how near to the border between two limbs a surface has to come to need a soft change, in times how far apart the two are
TIP = 0.6     # how far around the end of a limb its border to the next one is sharp, as a share of the way to such a surface
OFF = 1.5, 2.0  # how far from such a surface a place has to be for that, in times how far it is from the border. On a skirt both are the same
AROUND = np.concatenate([np.stack(np.meshgrid(*[(-1, 1)] * 3), -1).reshape(-1, 3) / 3 ** 0.5, np.eye(3), -np.eye(3)])
BLEND = 2     # how sharply a place near a bend belongs to the nearer of the two bones that meet there
ROUND = 0.3   # how softly a place is held back when a bend would swing it away from both, as a share of how far it moved
ALONE, LARGE = 2, 0.006  # this many times the thickness of the nearest bone away from it, and this share of the surface, is a part without a joint
ASKED = 20000  # places on the surface where that is looked at
LOOKS = 500  # places on a part where it is looked at what it lies on
ROWS, COLUMNS = 8, 12  # places along and around a bone where its thickness is measured


def eased(share):
    share = np.clip(share, 0, 1)
    return share * share * (3 - 2 * share)


def spun(ways, axis, degrees):
    """Each of these turned by its own angle around one axis."""
    turn = np.radians(degrees)[:, None]
    return ways * np.cos(turn) + np.cross(axis, ways) * np.sin(turn) + axis * (ways @ axis)[:, None] * (1 - np.cos(turn))


class Bones:
    """The lines from joint to joint, how thick the model is around each, and how much every place goes along with them."""

    def __init__(self, joints, holder, parts):
        """`holder` has the name of the joint that each one hangs on, or None."""
        self.joints, self.holder, self.names = joints, holder, list(joints)
        self.at, self.way = (np.array([getattr(joints[name], what) for name in self.names]) for what in ("place", "along"))
        self.long = np.array([joints[name].long for name in self.names])
        self.up = [None if holder[name] is None else self.names.index(holder[name]) for name in self.names]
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
        self.apart = {(k, n): self.between_ends(k, n) for k, others in enumerate(self.others) for n in others}
        self.free, self.over = self.unspanned(parts)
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
            limb = self.others[k] and self.up.count(k) < 2  # a chest beside two legs has limbs of its own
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
            # Both distances grow alike far from the bones. Around the end of a limb it counts how far across to the other one a place is, so a toe stays with
            # its own leg. A skirt around both legs still needs the soft change
            apart, thick = self.apart[k, n]
            sharp = np.maximum(soft, both / max(apart - thick, 1e-6) ** 2)
            tip = 1 - eased((self.from_ends(k, n, places) / self.free[k, n] - TIP) / (1 - TIP))
            some = np.flatnonzero((tip > 0) & (np.abs(other - own) * soft < SPLIT))
            if len(some) and (k, n) in self.over:
                away = np.linalg.norm(self.over[k, n].found(places[some])[0] - places[some], axis=1)
                across = np.abs(self.across(k, n, own[some], other[some]))
                tip[some] *= eased((away / np.maximum(across, 1e-9) - OFF[0]) / (OFF[1] - OFF[0]))
            share *= eased(0.5 + (other - own) * (soft + (sharp - soft) * tip) / SPLIT / 2)
        return 1 - (1 - share) * eased(np.linalg.norm(places - self.at[k], axis=1) / self.reach[k] - APART)

    def across(self, k, n, own, other):
        """About how far places are from the border between two limbs, or minus that on the side of the second one."""
        apart, thick = self.apart[k, n]
        return (other - own) * (np.maximum(own, 0) + np.maximum(other, 0) + thick) / (2 * max(apart, 1e-9))

    def between_ends(self, k, n):
        """How far apart two limbs are at their ends, and how thick both are there together."""
        found = []
        for one, two in ((k, n), (n, k)):
            other = np.flatnonzero(self.below[two])
            for end in np.flatnonzero(self.below[one] & self.last):
                away = self.outside(self.ends[end][None])[0, other]
                thick = self.thick[end] + self.thick[other[away.argmin()]]
                found.append((away.min() + thick - self.thick[end], thick))
        return min(found, key=lambda some: some[0] - some[1])

    def from_ends(self, k, n, places):
        """How far these places are from the nearest end of two limbs, such as both ankles when no joints are placed for the feet."""
        return np.linalg.norm(places[:, None] - self.ends[(self.below[k] | self.below[n]) & self.last], axis=2).min(1)

    def unspanned(self, parts):
        """How far around the ends of each two neighbors no surface comes to the border between them, as a long skirt or the edges of an open coat do and
        two feet do not."""
        free, found = np.full((len(self.names),) * 2, np.inf), {}
        for p in parts:
            outside = np.concatenate([self.outside(some) for some in np.array_split(p.points, len(p.points) // 8192 + 1)])
            limbs = np.stack([outside[:, some].min(1) for some in self.below], 1)
            for k, n in ((k, n) for k, others in enumerate(self.others) for n in others if k < n):
                across, near = self.across(k, n, limbs[:, k], limbs[:, n])[p.faces], BORDER * self.apart[k, n][0]
                over = p.faces[(across.min(1) < near) & (across.max(1) > -near)]
                if len(over):
                    free[k, n] = free[n, k] = min(free[k, n], self.from_ends(k, n, p.points[over].mean(1)).min())
                    found.setdefault((k, n), []).append(p.points[over])
        faces = {pair: Faces(np.concatenate(some)) for pair, some in found.items()}
        return free, faces | {pair[::-1]: some for pair, some in faces.items()}

    def along(self, k, places):
        return np.clip((places - self.at[k]) @ self.way[k] / self.long[k], 0, 1)

    def shares(self, places):
        """How much each place goes along with every joint, as its end swings and as it twists."""
        with ThreadPoolExecutor(THREADS) as pool:
            found = list(pool.map(self.some_shares, np.array_split(places, len(places) // 8192 + 1)))
        return np.concatenate(found, 1)

    def some_shares(self, places):
        """A twist spreads evenly along the bone up to what hangs on it, as in a forearm. The last of a chain, such as a head, twists whole."""
        swing, twist = np.ones((2, len(places), len(self.names)))
        outside, own = self.outside(places), {}
        for family in self.families:
            for k in family:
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
            most = swing[:, family].max(1)
            for k in family:
                own[k] = self.beside(k, places, outside)
                swing[:, k] *= own[k]
            # between the roots of two fingers a place follows both, but together no more than it would follow one alone
            part = np.minimum(most / np.maximum(swing[:, family].sum(1), 1e-300), 1)
            for k in family:
                part_of = part if self.up[k] is None else part * own[self.up[k]]
                own[k], swing[:, k] = own[k] * part_of, swing[:, k] * part_of
        for k in range(len(self.names)):
            ends = [n for n, up in enumerate(self.up) if up == k]
            twist[:, k] = self.along(k, places) * swing[:, k] if ends and self.up[k] is not None else swing[:, k]
            if self.up[k] is not None:
                for n in ends:  # what hangs on a bone goes with the place where it hangs
                    twist[:, k] += (self.along(k, self.at[n][None]) - twist[:, k]) * swing[:, n]
        return np.stack([swing, twist])

    def whole(self, k):
        """The shares of what goes along with one joint alone."""
        swing, chain = (self.above[k] | (np.arange(len(self.names)) == k)).astype(float), k
        twist = swing.copy()
        while (up := self.up[chain]) is not None:  # it hangs where the next joint does
            twist[up] = self.along(up, self.at[chain][None])[0] if self.up[up] is not None else 1
            chain = up
        return [swing, twist]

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
                if len(some):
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


def turned_along(ways, before, after):
    """These directions turned as far, and around the same axis, as each point's `before` has to turn to become `after`."""
    axis, even = np.cross(before, after), (before * after).sum(1)[:, None]
    return ways * even + np.cross(axis, ways) + axis * ((axis * ways).sum(1)[:, None] / np.maximum(1 + even, 1e-6))


class PlacedRig(Rig):
    """Joints that the poses file places in one or several files without a skeleton."""

    def __init__(self, paths, joints, stiff, like=None):
        """`joints` has for every name where it is, where its far end is and the name of the joint it hangs on, or None. `stiff` has the parts that keep
        their shape, each with the joint it hangs on, or None where its place decides. `like` is the rig of a mesh whose clay this is, so that both bend in the same way, whatever the clay measures."""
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
        if like:
            self.bones, self.size = like.bones, like.size
            if like.stiff:
                self.as_stiff_as(like)
            return
        self.bones = Bones(self.joints, {name: on for name, (_, _, on) in joints.items()}, self.file.parts)
        self.size = self.bones.size
        for word, on in stiff.items():
            rows = named([word], self.file.parts)
            points = np.concatenate([self.file.parts[n].points[np.unique(self.file.parts[n].faces)] for n in rows])  # several parts can share one list of points
            shares = [np.median(some, 0) for some in self.bones.shares(points)] if on is None else self.bones.whole(self.bones.names.index(self.joint(on).name))
            self.middle |= {self.file.parts[n].node: points.mean(0) for n in rows}
            self.stiff |= {self.file.parts[n].node: shares for n in rows}

    def as_stiff_as(self, like):
        """Keep the shape of the clay of every stiff part of the mesh: what has the same name, or else what lies on it, as clay often has names of its own.
        `unlike` says which stiff parts are in clay that bends or goes with another joint, as when a buckle is one piece with its belt."""
        names = {part.name: n for n, part in enumerate(like.file.parts)}
        lies = lies_on([part for part in self.file.parts if part.name not in names], like.file.parts)
        for part in self.file.parts:
            node = like.file.parts[names[part.name] if part.name in names else next(lies)].node
            if node in like.stiff:
                self.stiff[part.node], self.middle[part.node] = like.stiff[node], like.middle[node]
        stiff = [part for part in like.file.parts if part.node in like.stiff]
        odd = [part.title for part, n in zip(stiff, lies_on(stiff, self.file.parts))
               if not np.allclose(self.stiff.get(self.file.parts[n].node, np.nan), like.stiff[part.node], atol=0.05)]
        if odd:
            self.unlike.append(f"{listed(odd)} {'is stiff, but its' if len(odd) == 1 else 'are stiff, but their'} clay is missing or joined to clay that bends. A difference there is no fault of the mesh.")

    def shares(self, number, surface):
        """The shares of the points of a surface at rest."""
        key = number, surface["attributes"]["POSITION"]
        if key not in self.known:
            points = self.file.posed(number, surface)[0]
            self.known[key] = [np.broadcast_to(some, (len(points), len(some))) for some in self.stiff[number]] if number in self.stiff else self.bones.shares(points)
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
        parts = self.file.parts
        corners, faces = [np.concatenate(some) for some in ([p.points[p.faces] for p in parts], [np.linalg.norm(facing(p.points, p.faces), axis=1) for p in parts])]
        owner = np.repeat(np.arange(len(parts)), [len(p.faces) for p in parts])
        some = np.linspace(0, len(faces) - 1, min(ASKED, len(faces))).astype(int)
        corners, areas, owner = corners[some], faces[some], owner[some]
        points, low, high = corners.mean(1), corners.min(1), corners.max(1)
        outside, moves = self.bones.outside(points), self.bones.shares(points)[0][:, [self.bones.names.index(name) for name in turned]].max(1, initial=0) > 0.02
        near = outside.argmin(1)
        bends = np.array([part.node not in self.stiff for part in parts])[owner]
        far = np.flatnonzero(moves & bends & (outside.min(1) > ALONE * self.bones.thick[near]))
        spots = []
        for part, bone in np.unique(np.stack([owner[far], near[far]], 1), axis=0):
            spot, rest = far[(owner[far] == part) & (near[far] == bone)], []
            for other in spots:  # both halves of a head, each nearest to the collarbone on its side, are one spot
                room = self.bones.thick[bone]
                if owner[other[0]] == part and (low[spot].min(0) < high[other].max(0) + room).all() and (low[other].min(0) < high[spot].max(0) + room).all():
                    spot = np.concatenate([spot, other])
                else:
                    rest.append(other)
            spots = [*rest, spot]
        spots = sorted((some for some in spots if areas[some].sum() >= LARGE * areas.sum()), key=lambda some: -areas[some].sum())
        return [f"{parts[owner[some[0]]].title}: a large part of it lies far from every joint and still bends with {self.bones.names[np.bincount(near[some], areas[some]).argmax()]}, "
                f"near {' '.join(f'{x:.3f}' for x in np.average(points[some], 0, areas[some]))}. Place a joint there too, even if it never turns." for some in spots]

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
