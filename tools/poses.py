"""Put a model in extreme poses (rigged or not), show how far each joint goes, and map which directions no pose has shown yet.

glopper tool poses --list MODEL.glb
glopper tool poses MODEL.glb --poses poses.json --out poses.png [--stills FOLDER]
glopper tool poses PART1.glb PART2.glb --poses poses.json --clay CLAY1.glb CLAY2.glb --out poses.png [--stills FOLDER]
glopper tool poses MODEL.glb --poses poses.json --show limits --joints forearm_l --out limits.png
glopper tool poses MODEL.glb --poses poses.json --show coverage --suggest 4 --out coverage.png [--stills FOLDER]

To see where a part comes out through another in a pose, go on with what --stills saved:
glopper tool part-contacts MODEL.glb --posed FOLDER/reach.glb FOLDER/sprint.glb --out contacts.png

The poses file says how far each joint can turn, and holds the poses:

    {"joints": {
       "upper_arm_l": {"up": 100, "down": 40, "front": 120, "back": 45, "twist": [-60, 80],
                       "cannot": [{"back": 40, "down": 30, "within": 25, "why": "the chest is in the way"}]},
       "forearm_l": {"front": 140, "twist": [-80, 80]},
       "wheel_l": {"along": [1, 0, 0], "twist": [-180, 180]}},
     "poses": {
       "reach": {"turns": {"upper_arm_l": {"up": 90, "front": 20}, "forearm_l": {"front": 15}, "chest": {"left": 15}}},
       "sprint": {"clip": "Run", "time": 0.25, "picture": "runner.jpg", "crop": [300, 80, 900, 700], "angle": [90, 0]},
       "smile": {"shapes": {"mouth wide": 1}, "moves": {"hips": [0, -0.1, 0]}}}}

A turn says where the far end of a joint goes, in degrees from rest: up, down, front, back, left or right, all as the model
itself sees them. Name two to go in between. On an angled joint, each word maps to the nearest of its four ways in limits,
poses and suggestions alike. "twist" turns a joint around its own line, clockwise looking from the joint toward its far end.
Every turn rides along with what the joint hangs on. --list prints all joints of a rigged model with the words that fit.

Models without a skeleton (Game mesh test only; Rigging builds the real skeleton):
  Pass one or several GLBs that belong together; all layers follow the same bend. Place joints in "joints" with "at" and
  "to" in meters, and "on" for the joint it hangs on ("to" can be left out when exactly one joint hangs on it):

    {"joints": {
       "hips": {"at": [0, 0.95, 0], "to": [0, 0.85, 0]},
       "chest": {"at": [0, 1.15, 0], "to": [0, 1.45, 0], "on": "hips"},
       "collar_l": {"at": [0.03, 1.40, 0.04], "on": "chest", "up": 30},
       "upper_arm_l": {"at": [0.16, 1.40, -0.02], "to": [0.43, 1.18, -0.03], "on": "collar_l", "up": 100}},
     "stiff": ["Belt buckle"]}

  Turns, limits, "moves" and "shapes" work as with a skeleton. "stiff": ["Part"] keeps a part's shape and lets it ride where
  it lies; "stiff": {"Lid": "lid", "Chest": "box"} makes a part follow a named joint whole (needed for hinges and machines).
  "follows": {"Sole": ["foot", "toes"]} limits a part to bend only between those joints and ignore other nearby joints (use
  when a nearby joint bends a firm area, such as an ankle bending a boot's heel; order does not matter, and each joint still
  rides with what it hangs on). One joint moves the part whole (useful for a loose tread, stud or button that drifts).
  Touching parts with different lists can come apart where they meet, such as a boot's upper from its sole at the heel. Look
  there, and give them the same list if they do. Leave out a part that holds separate pieces on joints side by side, such as
  two fingers, as they would pull on each other. A part cannot be in both "stiff" and "follows" (even via a group), and
  "follows" does not fix a misplaced joint.
  Give every large part a joint, even one that never turns (hips under a skirt, head); the tool names any large part left out.
  On a person, add a collarbone joint between chest and upper arm even if it never turns (start ~3 cm beside the middle, near
  the breastbone; raise it ~25° with arms up, upper arm that much less). Give an animal's leg every joint it has, hock
  included. Check the printed thickness around each joint—a wrong number means the joint is misplaced.
  --clay CLAY.glb ... draws the clay below each pose, each clay point following the nearest mesh surface, or whole with
  a stiff part (2 poses per page instead of 4; clay stills go to FOLDER/clay; placed joints only). What both show (such
  as a crease under a raised arm) comes from the bend; what only the mesh shows is a mesh fault. Where parts touch or
  sit very close at rest (feet, pressed fingers), clay can grab the neighbor and stick out—ignore flaws seen only on the
  clay there. 13 poses take about 1 minute, or about 4 with fine clay.

joints  How far each one can go, as its maker decides from the anatomy or design. What you leave out is 0. "cannot" names
        a direction inside that range where the body is in the way. "along" is the line a joint turns around or points
        along, for one where a rigged file alone gives a poor answer, such as a wheel or a hinge.
poses   Joint turns, a clip and time in seconds, or both (named joints override the clip). "moves" slides a joint, in
        meters. "picture" puts a real picture of the same movement beside an extreme pose (the sheet and terminal remind
        you of poses without one, never an error), "crop" takes [left, top, right, bottom] in pixels of the picture when
        the figure is small in a wide photo, and "angle" sets the yaw and elevation to view the pose from.
        For several pictures, give "picture" a list of paths and, if needed, "crop" a list in the same order (use null
        to show a picture whole). Keep the name "rest" for the unchanged model.

--show says what to draw:

  poses     every pose from two sides, with close-ups of the places that suffer most: where the surface stretches, gets
            thin or passes through itself. They are places to look at, and some of that is normal, as in a bent elbow.
  limits    the joints named after --joints, each turned alone all the way to its limits, over the pale rest pose.
  coverage  a map for each joint: rest is in the middle, and a dot is where a pose turned it to. The farther out, the
            farther it turned. Clips count with all their moments. Then poses that would fill the gaps, several joints at
            once, because a shoulder and a spine fail together. It maps what was looked at, not how good it looks.

--stills saves each pose as a plain model with its textures, keeping points and triangles in the same order so every other
tool can read it. It replaces only stills that it saved itself and nobody changed since; otherwise it stops without saving,
so name another folder.
"""
import hold_back  # noqa: F401, before NumPy

import argparse
import json
import re
import zlib
from dataclasses import dataclass, field, replace
from itertools import count, islice, product
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from bend import PlacedRig
from build_clay import save
from model import Part, Unreadable, facing, listed, many, named, unit
from picture import INK, LIGHT, PAPER, QUIET, TROUBLE, Camera, closeness, command, draw, draw_all, font, frame, in_rows, legend, length, mark, on_paper, page, pen_over, run, saved_as, seen, upright, will_save
from rig import WAYS, Joint, Pose, Rig, doubts, still
from surface import EXACT, crossings

TILE, SMALL = 340, 269   # pixels, for four or five pictures in a row
EACH = 4                 # poses on one page
VIEWS = [(35, 12), (215, 12)]
LOOK = "#2b63b8"         # rings around places to look at, which are no faults by themselves
SPOTS = 2                # close-ups for each pose
WIDE = 0.03              # how far around a place counts as the same one, as a share of the model's size
STRETCHED, THIN = 1.5, 0.6  # times as long, and times as thick, from where on a place is pointed at
ASKED = 1500             # places where thickness is measured
REACH, SHARE = 25, 0.35  # a direction counts as shown this many degrees around a pose, or this share of how far the joint goes if that is less
SUGGESTED = "-suggested.json"  # what the file of suggestions adds to the name after --out
STILL = re.compile(rb"glopper tool poses, ([0-9a-f]{8})")  # what a still says made it, with a number for all else in the file
MOMENTS, MOST = 30, 240  # of a clip: each second, and in all
SHOWN, MORE, GAP, BLOCKED, OUTSIDE = "#a9c9e0", "#d9e8c4", "#f3c98b", "#a3a7ab", "#ecebe7"


# The poses file

@dataclass
class Range:
    """How far a joint can go: its end in the four directions of its `sides`, its twist both ways, and the places it cannot get to, each with how far
    around that holds and why."""
    joint: Joint
    out: np.ndarray
    twist: tuple = (0, 0)
    cannot: list = field(default_factory=list)

    @property
    def near(self):
        """How far around a pose counts as shown, for each of the three numbers."""
        far = np.array([max(self.out[0], self.out[2]), max(self.out[1], self.out[3]), max(np.abs(self.twist))])
        return np.where(far > 0, np.minimum(REACH, SHARE * far), REACH)

    def share(self, places):
        """How far out each place is: 1 on the limit, more past it. The limit runs evenly from one direction to the next."""
        side = np.where(places[..., :2] >= 0, self.out[:2], self.out[2:])
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.sqrt(np.nansum(np.where(np.abs(places[..., :2]) < 0.5, 0, places[..., :2] / side) ** 2, -1))

    def blocked(self, places):
        return np.any([np.linalg.norm(places[..., :2] - at, axis=-1) <= within for at, within, _ in self.cannot] or [np.zeros(places.shape[:-1], bool)], 0)

    def grid(self):
        """Places all over the range, close enough that none of it lies between them, without the blocked ones."""
        lines = [np.unique(np.r_[0, np.linspace(-self.out[k + 2], self.out[k], max(int(np.ceil((self.out[k] + self.out[k + 2]) / self.near[k] * 3)), 1) + 1)]) for k in (0, 1)]
        turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        rim = np.stack([np.cos(turn), np.sin(turn)], 1)
        places = np.concatenate([np.stack(np.meshgrid(*lines), -1).reshape(-1, 2), rim * np.where(rim >= 0, self.out[:2], self.out[2:])])
        return places[(self.share(places) <= 1.001) & ~self.blocked(places)]

    def twists(self):
        return np.unique(np.r_[0, np.linspace(*self.twist, 13)])


def pairs(where, given, *known):
    if not isinstance(given, dict):
        raise Unreadable(f"{where} must be named values in {{ }}.")
    if known and (odd := [k for k in given if k not in known]):
        raise Unreadable(f"{where} has {listed(odd)}, which means nothing here. Known: {listed(known)}.")
    return given


def number(where, given, count=1):
    rows = np.atleast_1d(np.array(given, object))
    if rows.shape != (count,) or not all(type(x) in (int, float) and np.isfinite(x) for x in rows):
        raise Unreadable(f"{where} must be {'a number' if count == 1 else f'{count} numbers in [ ]'}.")
    return rows.astype(float) if count > 1 else float(rows[0])


def by_side(joint, where, given):
    """How far the file says a joint goes to each of its sides, by their numbers in `sides`."""
    found = {}
    for word in WAYS.keys() & given.keys():
        found.setdefault(joint.side(word), []).append(word)
    if twice := next((words for words in found.values() if len(words) > 1), None):
        raise Unreadable(f"{' and '.join(sorted(twice))} in {where} are the same way for this joint. Keep one.")
    return {side: (word, number(f"{word} in {where}", given[word])) for side, (word,) in found.items()}


def turned(joint, where, given):
    """What the file says about one joint as its three numbers."""
    state = np.zeros(3)
    for side, (_, much) in by_side(joint, where, given).items():
        state[side % 2] += much if side < 2 else -much
    state[2] = number(f"twist in {where}", given.get("twist", 0))
    return state


def placed_joints(given):
    """Where the file puts joints for models without a skeleton: for each its place, its far end and the joint it hangs on, or None."""
    found = {}
    for name, some in given.items():
        if "at" not in some:
            raise Unreadable(f"{name} has no place. Say where it is with \"at\", as for the other joints.")
        if "along" in some:
            raise Unreadable(f"{name} has both a place and \"along\". Say where its far end is with \"to\" instead.")
        on = some.get("on")
        if on is not None and not isinstance(on, str):
            raise Unreadable(f'"on" in {name} must be the name of one joint.')
        if on is not None and on not in given:
            raise Unreadable(f"{name} hangs on {on}, which is not among the joints. Joints: {listed(given)}.")
        found[name] = [number(f"at in {name}", some["at"], 3), None, on]
    for name, some in given.items():
        above, on = [name], found[name][2]
        while on is not None:
            if on in above:
                raise Unreadable(f"{listed(above)} hang on each other in a circle. One joint has to hang on nothing.")
            above.append(on)
            on = found[on][2]
        ends = [at for at, _, on in found.values() if on == name]
        if "to" not in some and len(ends) != 1:
            raise Unreadable(f"Say where the far end of {name} is with \"to\". {'Nothing hangs' if not ends else 'Several joints hang'} on it, so that is not clear.")
        found[name][1] = number(f"to in {name}", some["to"], 3) if "to" in some else ends[0]
        if np.allclose(found[name][0], found[name][1]):
            raise Unreadable(f"The far end of {name} is at the joint itself.")
    return found


def crops(name, some):
    """Check the paths and pair each with its crop. A single path keeps its single crop."""
    if "picture" not in some:
        if "crop" in some:
            raise Unreadable(f"{name} has a crop but no picture to take it from.")
        return None
    paths = some["picture"]
    several = isinstance(paths, list)
    paths = paths if several else [paths]
    if not paths or not all(isinstance(p, str) and p.strip() and "\0" not in p for p in paths):
        raise Unreadable(f'"picture" in {name} must be a path or a list of paths.')
    if "crop" not in some:
        return None
    if not several:
        return tuple(number(f"crop in {name}", some["crop"], 4))
    given = some["crop"]
    if not isinstance(given, list) or len(given) != len(paths):
        raise Unreadable(f'"crop" in {name} needs one entry per picture. Use null to show a picture whole.')
    return tuple(None if box is None else tuple(number(f"crop of {path} in {name}", box, 4)) for path, box in zip(paths, given))


def open_poses(path, models):
    """The rig, the poses and the ranges."""
    if path is None:
        return Rig(models[0]), [], {}
    try:
        given = json.loads(path.read_text("utf-8-sig"))
        if isinstance(given, dict):
            given.pop("made", None)  # our own note, in a file of suggestions
    except OSError as e:
        raise Unreadable(f"Could not read {path.name}: {e.strerror}.") from None
    except ValueError as e:
        raise Unreadable(f"{path.name} is not valid JSON: {e}.") from None
    pairs(path.name, given, "joints", "poses", "stiff", "follows")
    limits = {name: pairs(name, some, *WAYS, "twist", "along", "cannot", "at", "to", "on") for name, some in pairs("joints", given.get("joints", {})).items()}
    lines = {name: number(f"along in {name}", some["along"], 3) for name, some in limits.items() if "along" in some}
    if odd := [name for name, way in lines.items() if not way.any()]:
        raise Unreadable(f"along in {odd[0]} must be a non-zero direction, such as [1, 0, 0].")
    if any("at" in some for some in limits.values()):
        stiff = given.get("stiff", {})
        stiff = {str(word): None for word in stiff} if isinstance(stiff, list) else pairs("stiff", stiff)
        rig = PlacedRig(models, placed_joints(limits), stiff, follows=pairs("follows", given.get("follows", {})))
    elif odd := [word for word in ("to", "on") if any(word in some for some in limits.values())] + [word for word in ("stiff", "follows") if word in given]:
        raise Unreadable(f"{path.name} has {listed(odd)}, which only works for joints with a place. Say where they are with \"at\".")
    elif len(models) > 1:
        raise Unreadable("Several models can only be bent together by joints that the poses file places. Say where each joint is with \"at\".")
    else:
        rig = Rig(models[0], lines)
    ranges, poses = {}, []
    for name, some in limits.items():
        joint, out = rig.joint(name), np.zeros(4)
        for side, (word, much) in by_side(joint, name, some).items():
            if not 0 <= much <= 180:
                raise Unreadable(f"{word} in {name} must be from 0 to 180 degrees.")
            out[side] = much
        twist = number(f"twist in {name}", some.get("twist", [0, 0]), 2)
        if not twist[0] <= 0 <= twist[1]:
            raise Unreadable(f"twist in {name} must go from 0 or less to 0 or more, such as [-60, 80].")
        ranges[name] = Range(joint, out, tuple(twist))
        for spot in some.get("cannot", []):
            where = f"cannot in {name}"
            pairs(where, spot, *WAYS, "within", "why")
            ranges[name].cannot.append((turned(joint, where, {k: v for k, v in spot.items() if k in WAYS})[:2], number(f"within in {where}", spot.get("within", REACH)), str(spot.get("why", ""))))
    for name, some in pairs("poses", given.get("poses", {})).items():
        pairs(name, some, "turns", "moves", "shapes", "clip", "time", "picture", "crop", "angle")
        if name == "rest" and any(some.get(key) for key in ("turns", "moves", "shapes", "clip")):
            raise Unreadable('The name "rest" is for the unchanged model. Give the moving pose another name.')
        pose = Pose(name, clip=some.get("clip"), time=number(f"time in {name}", some.get("time", 0)), picture=some.get("picture"))
        pose.angle = tuple(number(f"angle in {name}", some["angle"], 2)) if "angle" in some else None
        pose.crop = crops(name, some)
        for joint, turns in pairs(f"turns in {name}", some.get("turns", {})).items():
            pose.turns[joint] = turned(rig.joint(joint), f"{joint} in {name}", pairs(f"{joint} in {name}", turns, *WAYS, "twist"))
        pose.moves = {rig.joint(joint).name: number(f"{joint} in {name}", way, 3) for joint, way in pairs(f"moves in {name}", some.get("moves", {})).items()}
        pose.shapes = {shape: number(f"{shape} in {name}", much) for shape, much in pairs(f"shapes in {name}", some.get("shapes", {})).items()}
        if pose.clip is not None and not 0 <= pose.time <= rig.lasts(pose.clip) + 1e-3:
            raise Unreadable(f"time in {name} is {pose.time:g}, but {pose.clip} lasts {rig.lasts(pose.clip):.2f} seconds.")
        poses.append(pose)
    return rig, poses, {name: ranges[name] for name in rig.joints if name in ranges}


# Places that suffer

@dataclass
class Spot:
    place: np.ndarray
    weight: float      # how much surface it takes and how badly, to put the worst first
    said: str
    faces: np.ndarray  # rows of the faces there


class Skin:
    """The whole surface at rest, to compare every pose with."""

    def __init__(self, rig, only):
        self.rig, self.only = rig, only
        parts = self.shown(rig.file)
        self.points, self.faces = joined(parts)
        self.size, self.wide = rig.size, WIDE * rig.size
        self.area = np.linalg.norm(facing(self.points, self.faces), axis=1) / 2
        long = np.linalg.norm(self.points[self.faces] - self.points[np.roll(self.faces, 1, 1)], axis=2).max(1)
        self.whole, self.even = (np.flatnonzero(self.area > slim * long ** 2) for slim in (1e-6, 0.025))  # a needle of a face says little about stretch
        self.chief, soft = [], []
        for part in parts:
            for surface, _ in part.surfaces:
                nodes, joints, much = rig.held(part, surface)
                much = np.broadcast_to(much, joints.shape)
                most = much.argmax(1)[:, None]
                self.chief.append(nodes[np.take_along_axis(joints, most, 1)[:, 0]])
                soft.append(np.take_along_axis(much, most, 1)[:, 0] < 0.98)
        self.chief, soft = np.concatenate(self.chief), np.concatenate(soft)
        self.across(np.flatnonzero(soft[self.faces].any(1) & (self.area > 0)))
        i, j, places = self.crossed(self.points)
        self.before = np.zeros(len(self.faces), bool)  # already in or beside another surface at rest, as a peg in its hole
        if len(places):
            taken = {tuple(cell) for cell in (places.mean(1) // self.wide).astype(int)}
            taken = {tuple(np.add(cell, step)) for cell in taken for step in product((-1, 0, 1), repeat=3)}
            self.before = np.array([tuple(cell) in taken for cell in (self.points[self.faces].mean(1) // self.wide).astype(int)])

    def shown(self, file):
        return [file.parts[n] for n in named(self.only, file.parts)] if self.only else file.parts

    def across(self, faces):
        """For places all over the soft surface, the place right across on the other side. How far apart the two are is how thick it is there."""
        faces = faces[np.linspace(0, len(faces) - 1, min(ASKED, len(faces))).astype(int)] if len(faces) else faces
        corners = self.points[self.faces]
        out = unit(facing(self.points, self.faces))
        start, way, middle = corners[faces].mean(1), -out[faces], corners.mean(1)
        far = np.linalg.norm(corners - middle[:, None], axis=2).max(1)
        found = []
        for n in np.array_split(np.arange(len(faces)), len(faces) // 64 + 1):
            along = middle @ way[n].T - (start[n] * way[n]).sum(1)
            beside = (middle ** 2).sum(1)[:, None] - 2 * middle @ start[n].T + (start[n] ** 2).sum(1) - along ** 2
            face, ray = np.nonzero((beside <= far[:, None] ** 2 * (1 + 1e-9)) & (along > -far[:, None]) & (out @ way[n].T > 0.2))
            a, b, c = corners[face].transpose(1, 0, 2) - start[n[ray]]
            way_there = way[n[ray]]
            parts = np.stack([(way_there * np.cross(p, q)).sum(1) for p, q in ((b, c), (c, a), (a, b))], 1)
            total = parts.sum(1)
            hit = ((parts >= 0).all(1) | (parts <= 0).all(1)) & (total != 0)
            face, ray, share = face[hit], ray[hit], parts[hit] / total[hit][:, None]
            deep = (np.einsum("ij,ijk->ik", share, corners[face] - start[n[ray]][:, None]) * way[n[ray]]).sum(1)
            real = np.flatnonzero(deep > 1e-4 * self.size)
            order = real[np.lexsort((deep[real], ray[real]))]
            first = order[np.r_[True, np.diff(ray[order]) > 0][:len(order)]]
            found.append((faces[n[ray[first]]], face[first], share[first], deep[first]))
        self.here, self.there, self.share, self.thick = (np.concatenate(v) for v in zip(*found))
        some = self.thick < 0.2 * self.size
        self.here, self.there, self.share, self.thick = (v[some] for v in (self.here, self.there, self.share, self.thick))

    def crossed(self, points):
        """Pairs of faces that pass through each other, and the two ends of the line they share."""
        rows = self.whole
        i, j, places = crossings(points[self.faces[rows]], unit(facing(points, self.faces[rows])), (np.zeros(len(rows), int),) * 2, EXACT * np.abs(points).max())
        once = i < j
        return rows[i[once]], rows[j[once]], places[once]

    def worst(self, file, most=SPOTS):
        """The places in a pose that suffer most."""
        points, _ = joined(self.shown(file))
        faces, found = self.faces[self.even], []
        # How much longer a face got in the direction where that is most.
        (a, b, c), (d, e, f) = (((s * s).sum(1), (s * t).sum(1), (t * t).sum(1)) for s, t in ((p[faces[:, 1]] - p[faces[:, 0]], p[faces[:, 2]] - p[faces[:, 0]]) for p in (self.points, points)))
        whole = a * c - b * b
        half = (d * c - 2 * b * e + a * f) / whole / 2
        long = np.sqrt(half + np.sqrt(np.maximum(half ** 2 - (d * f - e * e) / whole, 0)))
        bad, area = np.flatnonzero(long > STRETCHED), self.area[self.even]
        found += self.gathered(points[faces[bad]].mean(1), area[bad] * (np.minimum(long[bad], 5) - 1), long[bad], self.even[bad], lambda much: f"stretched {much:.1f} times")
        there = np.einsum("ij,ijk->ik", self.share, points[self.faces[self.there]])
        thick = np.linalg.norm(there - points[self.faces[self.here]].mean(1), axis=1) / self.thick
        bad, each = np.flatnonzero(thick < THIN), self.area.sum() / max(len(self.here), 1)
        each = min(each, self.wide ** 2 / 4)
        found += self.gathered(((there + points[self.faces[self.here]].mean(1)) / 2)[bad], each * 2 * (1 - thick[bad]), 1 / np.maximum(thick[bad], 0.01), self.here[bad], lambda much: f"{100 / much:.0f}% as thick as at rest")
        i, j, places = self.crossed(points)
        new = ~(self.before[i] & self.before[j])
        i, j, places = i[new], j[new], places[new]
        found += self.gathered(places.mean(1), np.linalg.norm(places[:, 1] - places[:, 0], axis=1) * self.wide / 4, np.ones(len(i)), i, lambda much: "passes through itself", j)
        found.sort(key=lambda spot: -spot.weight)
        kept = []
        for spot in found:
            beside = next((other for other in kept if np.linalg.norm(other.place - spot.place) < 2.5 * self.wide), None)
            if beside is None:
                kept.append(spot)
            elif spot.said.split()[0] not in beside.said and "," not in beside.said:  # two things are enough to say
                beside.said += f", {spot.said}"
        names = {joint.node: joint.name for joint in self.rig.joints.values()}
        for spot in kept[:most]:
            holder = np.bincount(self.chief[self.faces[spot.faces]].ravel()).argmax()
            while holder not in names and holder in file.holder:
                holder = file.holder[holder]
            spot.said = f"{names.get(holder, 'surface')}: {spot.said}"
        return kept[:most]

    def gathered(self, places, weights, values, faces, say, others=None):
        """Bad places that lie together as one, the worst first."""
        found, left = [], np.arange(len(places))
        for _ in range(3):
            if not len(left):
                break
            cell = np.unique((places[left] // self.wide).astype(int), axis=0, return_inverse=True)[1].ravel()
            some = left[cell == np.bincount(cell, weights[left]).argmax()]
            middle = np.average(places[some], 0, weights[some])
            far = np.linalg.norm(places[left] - middle, axis=1)
            some = left[far < self.wide]
            rows = faces[some] if others is None else np.r_[faces[some], others[some]]
            found.append(Spot(np.average(places[some], 0, weights[some]), weights[some].sum(), say(np.quantile(values[some], 0.9)), rows))
            left = left[far >= 2 * self.wide]
        return [spot for spot in found if spot.weight > 0.05 * self.wide ** 2]


def joined(parts):
    """All points, and all faces as rows of them."""
    before = np.cumsum([0, *(len(p.points) for p in parts)])
    return np.concatenate([p.points for p in parts]), np.concatenate([p.faces + n for p, n in zip(parts, before)])


def best_view(parts, faces, center, tall):
    """The view from which most of these faces is in sight."""
    points, all_faces = joined(parts)
    out = unit(facing(points, all_faces[faces]).sum(0))
    views = sorted(((yaw, up) for up in (10, 50, -25) for yaw in range(0, 360, 45)), key=lambda view: -(Camera(*view).axes()[:, 2] @ out))[:6]
    whole, wanted = [Part("all", points, all_faces)], np.zeros(len(all_faces), bool)
    wanted[faces] = True

    def shown(view):
        near, face, _ = seen(whole, Camera(*view, tuple(center), tall), (72, 72), (0, 0), 1, (72, 72))
        return (wanted[face] & (near > -np.inf)).sum() * (1 + 0.1 * Camera(*view).axes()[2, 2])
    return max(views, key=shown)


# The sheets

def rung(tile, camera, parts, spots, numbered=True):
    """Rings around the places, dashed where something hides them."""
    size, near = tile.size, closeness(parts, camera, tile.size, (0, 0, *tile.size), tile.size) if spots else None
    turn = np.linspace(0, 2 * np.pi, 24)
    for count, spot in enumerate(spots, 1):
        x, y, close = camera.project(spot.place[None], size)[0]
        if not (0 <= x < size[0] and 0 <= y < size[1]):
            continue
        wide = WIDE * parts_size(parts) * size[1] / camera.height
        hidden = near[min(int(y), size[1] - 1), min(int(x), size[0] - 1)] > close * size[1] / camera.height + 1.5 * wide
        mark(tile, np.c_[x + wide * np.cos(turn), y + wide * np.sin(turn)], LOOK, dashed=hidden)
        if numbered:
            at = min(x + wide + 14, size[0] - 8), max(y - wide - 6, 12)
            ImageDraw.Draw(tile).text(at, str(count), LOOK, font(18), "mm", stroke_width=3, stroke_fill=PAPER)
    return tile


def parts_size(parts):
    return np.linalg.norm(np.ptp(np.concatenate([p.points for p in parts]), 0))


def pictures(pose):
    """One copy of the pose for each picture beside it."""
    if isinstance(pose.picture, list):
        for path, box in zip(pose.picture, pose.crop or [None] * len(pose.picture)):
            yield replace(pose, picture=path, crop=box)
    elif pose.picture:
        yield pose


def reference(folder, pose, tall):
    """The picture beside a pose, as tall as the pose is drawn."""
    try:
        with upright(folder / pose.picture) as picture:
            picture = picture.convert("RGB")
    except Unreadable:
        raise Unreadable(f"The picture of {pose.name}, {pose.picture}, could not be read. Give its path from the poses file.") from None
    if pose.crop:
        left, top, right, bottom = (round(x) for x in pose.crop)
        if not (0 <= left < right <= picture.width and 0 <= top < bottom <= picture.height):
            raise Unreadable(f"crop in {pose.name} must be [left, top, right, bottom] in pixels inside {pose.picture} ({picture.width} x {picture.height}), with right past left and bottom below top.")
        picture = picture.crop((left, top, right, bottom))
    return ImageOps.contain(picture, (2 * tall, tall))


def unseen(poses):
    """A reminder of the poses that stand beside no picture, or nothing."""
    bare = [pose.name for pose in poses if pose.name != "rest" and not pose.picture]
    return [f"No picture beside {listed(bare, len(bare))}. Put a real picture of the same movement beside each extreme pose before you judge it."] if bare else []


def each_page(args):
    """How many poses go on one page. With the clay below each, half as many."""
    return EACH // 2 if args.clay else EACH


def pose_sheets(args, skin, poses, clay=None):
    """All poses in one picture, then a few on every page with close-ups, each with the clay in the same pose below it."""
    files = [skin.rig.posed(pose) for pose in poses]
    parts = [skin.shown(file) for file in files]
    views = [[pose.angle, ((pose.angle[0] + 180) % 360, pose.angle[1])] if pose.angle else VIEWS for pose in poses]
    framed = [frame(some, seen_from, TILE) for some, seen_from in zip(parts, views)]
    # As tall and as wide as the largest pose needs, so a long animal is not half the size of its picture.
    high, wide = (max(c.height * size[k] / size[1] for cameras, size in framed for c in cameras) for k in (1, 0))
    side = round(TILE * np.clip(wide / high, 1, 2)), TILE
    tall = max(high, wide * side[1] / side[0])
    cameras = [[replace(c, height=tall) for c in some] for some, _ in framed]
    spots, words = [skin.worst(file) if pose.name != "rest" else [] for file, pose in zip(files, poses)], []
    jobs = [(some, c, side, [(LIGHT, None)]) for some, both in zip(parts, cameras) for c in both]
    near, square = [(n, spot, Camera(*best_view(parts[n], spot.faces, spot.place, 5 * skin.wide), tuple(spot.place), 6 * skin.wide)) for n, some in enumerate(spots) for spot in some], (TILE, TILE)
    drawn = [on_paper(one[0]) for one in draw_all([*jobs, *((parts[n], c, square, [(LIGHT, None)]) for n, _, c in near)])]
    whole, close = in_rows(drawn[:len(jobs)], 2), drawn[len(jobs):]
    rows = []
    for n, pose in enumerate(poses):
        said = f"{pose.clip} at {pose.time:g} s" if pose.clip else ""
        row = [(reference(args.poses.parent, one, TILE), f"{pose.name}: {one.picture}") for one in pictures(pose)]
        row += [(rung(tile.copy(), c, parts[n], spots[n]), f"{pose.name}{f' ({said})' if said and not k else ''}  {c.label}") for k, (tile, c) in enumerate(zip(whole[n], cameras[n]))]
        mine = [(tile, spot, c) for tile, (m, spot, c) in zip(close, near) if m == n]
        row += [(tile, (f"{k}. {spot.said}", LOOK)) for k, (tile, spot, c) in enumerate(mine, 1)]
        rows.append([row])
        if clay:
            wet = clay.posed(pose).parts
            below = draw_all([(wet, c, size, [(LIGHT, None)]) for c, size in (*((c, side) for c in cameras[n]), *((c, square) for m, _, c in near if m == n))])
            rows[-1].append([(on_paper(one[0]), "the clay" if k < 2 else f"{k - 1}. the clay") for k, one in enumerate(below)])
        words.append(f"{pose.name}: " + ("; ".join(f"{spot.said}, near {' '.join(f'{x:.3f}' for x in spot.place)}" for spot in spots[n]) or "nothing stands out") + "." if pose.name != "rest" else "")
    notes = [f"One scale. Each frame is {length(tall)} tall, a close-up {length(6 * skin.wide)}. Blue rings are places to look at, dashed where something hides them. Look at the rest of each pose too. Red is the inside of the surface.", *((doubt, TROUBLE) for doubt in doubts(skin.rig.file))]
    if clay:
        notes[1:1] = ["Below each pose is the clay following the nearest mesh. What both show comes from the bend; what only the mesh shows comes from the mesh (ignore clay-only pulls where parts touch at rest).", *((said, TROUBLE) for said in clay.unlike)]
    words += unseen(poses)
    if len(poses) <= each_page(args):
        return [page("Poses", [*notes, *unseen(poses)], sum(rows, []))], words
    small = [(ImageOps.contain(tile, (SMALL, SMALL), Image.Resampling.LANCZOS), pose.name) for pose, (tile, _) in zip(poses, whole)]
    pages = in_rows(rows, each_page(args))
    return [page("Poses", [f"One scale. Each frame is {length(tall)} tall.", *unseen(poses)], in_rows(small, 5)),
            *(page(f"Poses, page {k} of {len(pages)}", [*notes, *unseen(mine)], sum(some, [])) for k, (some, mine) in enumerate(zip(pages, in_rows(poses, each_page(args))), 1))], words


def limit_sheet(skin, span):
    """One joint turned alone to its limits, over the rest pose."""
    joint, rig, rows, words = span.joint, skin.rig, [], []
    tall, size = max(2.4 * joint.long, 0.14 * rig.size), (SMALL, SMALL)
    rest = skin.shown(rig.file)
    for k, (low, high) in enumerate(((-span.out[2], span.out[0]), (-span.out[3], span.out[1]), span.twist)):
        if low == high:
            continue
        steps = [low, low / 2, 0, high / 2, high] if low and high else list(np.linspace(low, high, 5))
        states = [np.eye(3)[k] * step for step in steps]
        files = [rig.posed(Pose("", {joint.name: state})) for state in states]
        worst = {file: skin.worst(file, 1) if state.any() else [] for file, state in zip(files, states)}
        axis = np.cross(joint.along, joint.sides[0][k]) if k < 2 else joint.sides[0][0]
        beside = unit(0.45 * axis + 0.9 * (np.cross(axis, joint.along) if k < 2 else np.cross(joint.along, axis)))
        for way in (axis, beside):
            views = [view_along(sign * way) for sign in (1, -1)]
            around = np.flatnonzero(np.linalg.norm(skin.points[skin.faces].mean(1) - joint.place, axis=1) < tall / 4)
            view = best_of(rest, around, joint.place, tall, views)
            camera = Camera(*view, tuple(joint.place), tall)
            under, deep = on_paper(draw(rest, camera, size)), closeness(rest, camera, size, (0, 0, *size), size)
            drawn, row = draw_all([(skin.shown(file), camera, size, [(LIGHT, None)]) for file in files]), []
            for file, (picture,), state in zip(files, drawn, states):
                tile, spots = on_paper(picture), worst[file]
                # The rest pose shines through wherever the pose has left it, in front of what lies behind too.
                left = deep > closeness(skin.shown(file), camera, size, (0, 0, *size), size) + 0.02 * size[1]
                pale = Image.blend(Image.blend(tile, Image.new("RGB", size, PAPER), 0.45), under, 0.2)
                tile.paste(pale, mask=Image.fromarray((left * 255).astype("u1")))
                row.append((rung(tile, camera, skin.shown(file), spots, False), joint.said(state)))
                if spots and way is axis:
                    words.append(f"{joint.name} {joint.said(state)}: {spots[0].said.partition(': ')[2]}.")
            rows.append(row)
    notes = [f"Turned alone. Each frame is {length(tall)} tall. The pale shape is the rest pose. Where it lies on top, the surface sank in or moved away. Each turn is seen from two sides. Blue rings are places to look at, dashed where something hides them."]
    return page(f"Limits of {joint.name}", notes, rows), words


def view_along(way):
    """The yaw and elevation from which this direction points at the camera."""
    return round(float(np.degrees(np.arctan2(way[0], way[2]))), 1) % 360, round(float(np.degrees(np.arcsin(np.clip(way[1], -1, 1)))), 1)


def best_of(parts, faces, center, tall, views):
    points, all_faces = joined(parts)
    wanted = np.zeros(len(all_faces), bool)
    wanted[faces] = True

    def shown(view):
        near, face, _ = seen([Part("all", points, all_faces)], Camera(*view, tuple(center), tall), (72, 72), (0, 0), 1, (72, 72))
        return (wanted[face] & (near > -np.inf)).sum()
    return max(views, key=shown)


# Coverage

@dataclass
class Shown:
    """Where the poses and clips turned one joint to."""
    span: Range
    poses: np.ndarray           # (n, 3), a row for each pose
    clips: list                 # (moments, 3) for each clip
    more: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))  # what is suggested
    letters: list = field(default_factory=list)                         # and what each of those is called

    @property
    def given(self):
        return np.concatenate([np.zeros((1, 3)), self.poses, *self.clips])

    @property
    def all(self):
        return np.concatenate([self.given, self.more])

    def colors(self, places, k):
        """The color for each place on the map (`k` is the first two numbers) or on the bar for the twist (the third)."""
        far = [np.min(np.linalg.norm((places[:, None] - some[:, k]) / self.span.near[k], axis=2), 1, initial=np.inf) for some in (self.given, self.more)]
        return np.where(far[0][:, None] <= 1, rgb(SHOWN), np.where(far[1][:, None] <= 1, rgb(MORE), rgb(GAP)))

    def gaps(self):
        """Directions and twists that nothing came near, the farthest from everything first."""
        near, found = self.span.near, []
        seen_ends, seen_twists = self.all[:, :2] / near[:2], self.all[:, 2] / near[2]
        places = self.span.grid()
        for spots, have, scale in ((places, seen_ends, near[:2]), (self.span.twists()[:, None], seen_twists[:, None], near[2:])):
            far = np.min(np.linalg.norm(spots[:, None] / scale - have, axis=2), 1)
            for _ in range(3):
                n = far.argmax()
                if far[n] <= 1:
                    break
                found.append(np.r_[spots[n], 0] if len(scale) == 2 else np.r_[0, 0, spots[n]])
                far = np.minimum(far, np.linalg.norm((spots - spots[n]) / scale, axis=1) / 1.5)
        return found


def turned_to(rig, poses, ranges):
    """For every joint with a range, where all poses and all clips of the file turned it."""
    placed = [rig.stance(pose)[0] for pose in poses]
    moments = {name: int(np.clip(rig.lasts(name) * MOMENTS, 1, MOST)) + 1 for name in rig.clips}
    clips = {name: rig.moments(name, np.linspace(0, rig.lasts(name), count))[0] for name, count in moments.items()}
    found = {}
    for name, span in ranges.items():
        joint = span.joint
        own = [rig.states(joint, places[joint.node][None])[0] if joint.node in places else np.zeros(3) for places in placed]
        found[name] = Shown(span, np.reshape(own, (-1, 3)), [rig.states(joint, places[joint.node]) if joint.node in places else np.zeros((moments[clip], 3)) for clip, places in clips.items()])
    return found


def letters(poses):
    """A to Z, then AA, BB and so on, without those of earlier suggestions that somebody kept among the poses."""
    taken = {pose.name for pose in poses}
    return (letter for number in count() if f"suggestion {(letter := chr(65 + number % 26) * (number // 26 + 1))}" not in taken)


def first(places, far_out, past, near):
    """The places to try next: those far out, and once all of these were shown, what is left between them."""
    new = np.min(np.linalg.norm((places[:, None] - past) / near, axis=2), 1) > 1
    return places[new] if new.any() and not (new & far_out).any() else places[far_out] if far_out.any() else places


def suggested(rig, found, names):
    """Poses that go where nothing has been yet, one for each of these letters or fewer. Every joint with a range turns at once, and each looks for the
    place that is farthest from all before it, alone and together with the joint it hangs on."""
    past = {name: some.all / some.span.near for name, some in found.items()}

    above = {}
    for name, some in found.items():
        node = some.span.joint.hangs_on
        while node is not None and (holder := next((n for n, other in found.items() if other.span.joint.node == node), None)) is None:
            node = next(j.hangs_on for j in rig.joints.values() if j.node == node)
        above[name] = holder if node is not None else None
    poses = []
    for letter in names:
        if not any(some.gaps() for some in found.values()):
            break
        chosen = {}
        for name, some in found.items():
            span = some.span
            ends, twists = span.grid(), span.twists()
            ends = first(ends, span.share(ends) > 0.6, past[name][:, :2] * span.near[:2], span.near[:2])
            twists = first(twists[:, None], np.isin(twists, [span.twist[0], 0, span.twist[1]]), past[name][:, 2:] * span.near[2], span.near[2:])[:, 0]
            tries = np.concatenate([np.c_[ends, np.full(len(ends), twist)] for twist in twists]) / span.near
            end = np.min(np.linalg.norm(tries[:, None, :2] - past[name][:, :2], axis=2), 1)
            twist = np.min(np.abs(tries[:, None, 2] - past[name][:, 2]), 1)
            worth = np.minimum(end, 3) + 0.7 * np.minimum(twist, 3)
            if (up := above[name]) is not None:  # the same place again is still new while what holds it is turned another way
                apart = np.linalg.norm(tries[:, None] - past[name], axis=2) + np.linalg.norm(chosen[up] - past[up], axis=1)
                worth += 0.5 * np.minimum(apart.min(1), 4)
            chosen[name] = tries[worth.argmax()]
        # In whole degrees, and never past a limit between two of them.
        poses.append(Pose(f"suggestion {letter}", {joint: np.trunc(np.round(state * found[joint].span.near, 3)) for joint, state in chosen.items()}))
        for name, some in found.items():
            past[name] = np.r_[past[name], chosen[name][None]]
            some.more, some.letters = np.array([pose.turns[name] for pose in poses]), names[:len(poses)]
    return poses


def joint_map(some, locator):
    """One joint's range as a round map with a bar for its twist below."""
    span, joint = some.span, some.span.joint
    wide, room, bar = TILE, 30, 46
    far = max(span.out.max(), 1.05 * np.linalg.norm(some.all[:, :2], axis=1).max(), 20) * 1.04
    scale = (wide / 2 - room) / far
    middle = wide / 2
    y, x = np.mgrid[0:wide, 0:wide] + 0.5
    places = np.stack([(middle - y) / scale, (x - middle) / scale], -1)
    fat = replace(span, out=np.maximum(span.out, 0.045 * far))  # a hinge still gets a line one can see
    inside = np.sqrt(((places / np.where(places >= 0, fat.out[:2], fat.out[2:])) ** 2).sum(2)) <= 1

    tile = Image.new("RGB", (wide, wide + bar), PAPER)
    color = np.tile(np.array(rgb(PAPER)), (wide, wide, 1))
    color[inside] = some.colors(places[inside] * (span.out[:2] + span.out[2:] > 0), slice(0, 2))
    stripes = ((x + y) // 5 % 2 == 0)
    color[inside & span.blocked(places)] = rgb(BLOCKED)
    color[inside & span.blocked(places) & stripes] = rgb(OUTSIDE)
    tile.paste(Image.fromarray(color.astype("u1")))
    step = next(s for s in (10, 15, 30, 45) if far / s <= 4.5 or s == 45)
    kind = font(11)
    with pen_over(tile) as pen:
        for r in np.arange(step, far, step):
            pen.ellipse([2 * (middle - r * scale), 2 * (middle - r * scale), 2 * (middle + r * scale), 2 * (middle + r * scale)], outline="#8a8f9470", width=2)
        for a, b in (((middle, room), (middle, wide - room)), ((room, middle), (wide - room, middle))):
            pen.line([2 * v for v in (*a, *b)], fill="#8a8f9470", width=2)
        for clip in some.clips:
            if clip.any():
                pen.line([(2 * (middle + v * scale), 2 * (middle - u * scale)) for u, v, _ in clip], fill="#1f2428b0", width=3)
    pen = ImageDraw.Draw(tile)
    for r in np.arange(step, far, step):
        x, y = middle + 0.38 * r * scale, middle - 0.92 * r * scale  # beside the lines, where most dots are
        pen.text((x, y), f"{r:.0f}°", QUIET, kind, "mm", stroke_width=2, stroke_fill=tuple(int(v) for v in color[int(y), int(x)]))
    one, two, other, last = joint.sides[1]
    for text, at, how in ((one, (middle, room - 8), "ms"), (other, (middle, wide - room + 16), "ms"), (two, (wide - 2, middle - 8), "rs"), (last, (2, middle - 8), "ls")):
        pen.text(at, text, INK, font(14), how, stroke_width=2, stroke_fill=PAPER)
    tile.paste(located(locator, joint), (0, 0))

    def dot(x, y, text, hollow):
        pen.ellipse([x - 8, y - 8, x + 8, y + 8], PAPER if hollow else INK, INK, 2)
        pen.text((x, y + 0.5), text, INK if hollow else PAPER, font(11), "mm")
    low, high = span.twist
    left, right, top = 60, wide - 60, wide + 12
    ends = (low, high) if high > low else (-1, 1)

    def turn(t):
        return left + (np.clip(t, *ends) - ends[0]) / (ends[1] - ends[0]) * (right - left)

    if high > low:
        along = np.linspace(*ends, right - left)[:, None]
        for x, paint in enumerate(some.colors(along, slice(2, 3)), left):
            pen.line([x, top, x, top + 14], tuple(int(v) for v in paint))
        pen.text((left - 14, top + 11), f"{low:.0f}°", INK, kind, "rs")
        pen.text((right + 14, top + 11), f"{high:.0f}°", INK, kind, "ls")
        for clip in some.clips:
            pen.line([turn(clip[:, 2].min()), top + 7, turn(clip[:, 2].max()), top + 7], INK, 2)
    pen.text((middle, top + 30), "twist" if high > low else "does not twist", INK if high > low else QUIET, font(12), "ms")
    for rows, names, hollow in ((some.poses, [str(n) for n in range(1, len(some.poses) + 1)], False), (some.more, some.letters, True)):
        for (u, v, t), text in zip(rows, names):
            if np.hypot(u, v) >= 0.5:
                dot(middle + v * scale, middle - u * scale, text, hollow)
            if high > low and abs(t) >= 0.5:
                dot(turn(t), top + 7, text, hollow)
    return tile


def rgb(color):
    return tuple(int(color[k:k + 2], 16) for k in (1, 3, 5))


def located(locator, joint):
    """A small picture of the model with this joint's line on it."""
    picture, camera = locator
    small = picture.copy()
    ends = camera.project(np.array([joint.place, joint.place + joint.along * max(joint.long, 0.04 * camera.height)]), small.size)[:, :2]
    with pen_over(small) as pen:
        pen.line([2 * v for v in ends.ravel()], TROUBLE, 6)
        x, y = 2 * ends[0]
        pen.ellipse([x - 6, y - 6, x + 6, y + 6], TROUBLE)
    return small


def coverage_sheet(args, skin, poses, ranges, names):
    """The maps, then the suggested poses."""
    if not ranges:
        raise Unreadable("The poses file has no ranges to draw a map of. Say under \"joints\" how far each one can turn.")
    rig = skin.rig
    found = turned_to(rig, poses, ranges)
    before = {name: some.gaps() for name, some in found.items()}
    more = suggested(rig, found, names)
    if more:
        will_save(args, SUGGESTED)
    parts = skin.shown(rig.file)
    (camera,), size = frame(parts, [(30, 10)], 76)
    locator = Image.blend(Image.new("RGB", size, PAPER), on_paper(draw(parts, camera, size)), 0.6), camera
    words = []
    for name, some in found.items():
        left = before[name]
        words.append(f"{name}: " + (f"nothing near {'; '.join(some.span.joint.said(gap) for gap in left)}." if left else "some pose came near every direction and twist."))
        words += [f"{name}: cannot reach {some.span.joint.said(np.r_[at, 0])}{f' ({why})' if why else ''}." for at, _, why in some.span.cannot]
        past = [pose.name for pose, state in zip(poses, some.poses) if some.span.share(state) > 1.02 or not some.span.twist[0] - 1 <= state[2] <= some.span.twist[1] + 1]
        words += [f"{name}: turned past its range in {listed(past)}."] * bool(past)
    if more:
        after = [name for name, some in found.items() if some.gaps()]
        words.append(f"With the {many(len(more), 'suggestion')}, " + (f"there are still gaps in {listed(after)}." if after else "no gap is left."))
    bare = [name for name in dict.fromkeys(name for pose in poses for name in pose.turns) if name not in ranges]
    words += [f"Turned in a pose, but without a range: {listed(bare)}."] * bool(bare and not args.joints)
    maps = [(joint_map(some, locator), name) for name, some in found.items()]
    rows = [[(legend(["A pose or clip came near", "Nothing yet, but a suggestion goes there", "Nothing yet", "Cannot get there"], [SHOWN, MORE, GAP, BLOCKED]), "Colors")], *in_rows(maps, 4)]
    if more:
        files = [rig.posed(pose) for pose in more]
        framed = [frame(skin.shown(file), VIEWS[:1], TILE) for file in files]
        tall = max(max(c.height, c.height * size[0] / size[1]) for (c,), size in framed)
        drawn = draw_all([(skin.shown(file), replace(c, height=tall), (TILE, TILE), [(LIGHT, None)]) for file, ((c,), _) in zip(files, framed)])
        rows += in_rows([(on_paper(picture), pose.name[0].upper() + pose.name[1:]) for (picture,), pose in zip(drawn, more)], 4)
    numbered = ", ".join(f"{n} {pose.name}" for n, pose in enumerate(poses, 1))
    clips = f" The line is {listed(rig.clips)}." if rig.clips else ""
    notes = ["Each map is one joint, drawn red on the small model. The middle is rest. A dot is where a pose turned it: the direction its far end went, and farther out the more it turned.",
             f"Dots: {numbered or 'no poses yet'}.{clips}{' Letters are suggestions.' if more else ''} Something counts as shown within {REACH} degrees of a dot, and less where a joint turns only a little.",
             "This maps what was looked at. It says nothing about how it looks."]
    return page("Coverage", notes, rows), words, more


def as_written(pose, rig):
    """A pose as the poses file has it."""
    turns = {}
    for name, state in pose.turns.items():
        words = rig.joints[name].sides[1]
        turns[name] = {words[k + 2 * (state[k] < 0)]: int(abs(state[k])) for k in (0, 1) if state[k]} | ({"twist": int(state[2])} if state[2] else {})
    return {"turns": {name: some for name, some in turns.items() if some}}


def suggestions(args):
    return saved_as(args.out, SUGGESTED)


def as_ours(still):
    """The bytes of a still with the number that fits them, so that one saved here can be told from any other file, and from one changed since."""
    blank = STILL.sub(b"glopper tool poses, " + b"0" * 8, still, count=1)
    return blank.replace(b"glopper tool poses, " + b"0" * 8, b"glopper tool poses, %08x" % zlib.crc32(blank), 1)


def is_ours(path):
    data = path.read_bytes()
    return bool(STILL.search(data)) and as_ours(data) == data


def outputs(args, poses, ranges, more):
    """What each picture adds to the name after --out, and the path of every still. Refuses before anything is drawn or saved if two files would get one
    name, or if one would lie over a file that is read here. `more` has the letters of what may be suggested."""
    def plain(name, keeps):
        return "".join(c if c.isalnum() or c in keeps else "-" for c in name)
    names, pages = [pose.name for pose in poses], []
    if "poses" in args.show:
        pages += [("the poses", ""), *((f"page {k} of the poses", f"-{k}") for k in range(1, len(in_rows(names, each_page(args))) + 1) if len(names) > each_page(args))]
    if "limits" in args.show:
        pages += [(f"the limits of {name}", f"-{plain(name, '_-')}") for name in ranges]
    if "coverage" in args.show:
        pages.append(("the coverage", "-coverage"))
    if len(pages) == 1:
        pages = [(pages[0][0], "")]
    stills = {(name, False): args.stills / f"{plain(name, ' _-')}.glb" for name in [*names, *(f"suggestion {letter}" for letter in more)]} if args.stills else {}
    if args.clay:
        stills |= {(name, True): path.parent / "clay" / path.name for (name, _), path in stills.items()}
    read, taken = [*args.models, *args.clay, *filter(None, [args.poses]), *(args.poses.parent / one.picture for pose in poses for one in pictures(pose))], {}
    for what, path, option in [*((what, args.out.with_stem(args.out.stem + page), "--out") for what, page in pages), *[("the suggestions", suggestions(args), "--out")] * bool(more),
                               *((f"{name} of the clay" if clay else name, path, "--stills") for (name, clay), path in stills.items())]:
        if any(path.exists() and other.exists() and path.samefile(other) for other in read):
            raise Unreadable(f"{option} would overwrite {path.name}, an input file. Choose another {'folder' if option == '--stills' else 'name'}.")
        if (other := taken.setdefault(str(path.resolve()).casefold(), what)) is not what:  # capitals alone make no other file on many computers
            raise Unreadable(f"{other} and {what} would both be saved as {path.name}. Rename one.")
    if others := [path.name for path in stills.values() if path.exists() and not (path.is_file() and is_ours(path))]:
        one = len(others) == 1
        raise Unreadable(f"Will not overwrite {listed(others)}: {'it was' if one else 'they were'} not saved by this version with --stills, or {'was' if one else 'were'} changed since. "
                         "Choose a different --stills folder.")
    will_save(args, *(page for _, page in pages), maybe=re.escape(SUGGESTED) if more else None)
    return [page for _, page in pages], stills


def poses(args, parts):
    if len(args.models) > 1 and not args.poses:
        raise Unreadable("Give one rigged model at a time, or a poses file that places joints for all of these.")
    rig, all_poses, ranges = open_poses(args.poses, args.models)
    if args.clay and not isinstance(rig, PlacedRig):
        raise Unreadable("--clay only works with joints placed in the poses file. Give each joint a place with \"at\".")
    clay = PlacedRig(args.clay, *rig.placed, like=rig) if args.clay else None
    if args.pose:
        known = [pose.name for pose in all_poses]
        if odd := [name for name in args.pose if name not in known]:
            raise Unreadable(f"No pose named {listed(odd)}. Poses: {listed(known)}.")
        all_poses = [pose for pose in all_poses if pose.name in args.pose]
    if args.joints:
        for name in args.joints:
            rig.joint(name)
            if name not in ranges:
                raise Unreadable(f"The poses file does not say how far {name} can turn. Add it under \"joints\".")
        ranges = {name: span for name, span in ranges.items() if name in args.joints}
    if "limits" in args.show and not args.joints:
        raise Unreadable("Name the joints to turn to their limits after --joints.")
    rest = [] if any(pose.name == "rest" for pose in all_poses) else [Pose("rest")]
    more = list(islice(letters(all_poses), max(args.suggest, 0))) if "coverage" in args.show else []
    pages, stills = outputs(args, [*rest, *all_poses], ranges, more)
    skin, sheets, texts, words, extra = Skin(rig, args.only), [], [], [], []
    if "poses" in args.show:
        made, said = pose_sheets(args, skin, [*rest, *all_poses], clay)
        sheets += made
        words += said
    for name in ranges if "limits" in args.show else ():
        sheet, said = limit_sheet(skin, ranges[name])
        sheets.append(sheet)
        words += said
    if "coverage" in args.show:
        sheet, said, extra = coverage_sheet(args, skin, all_poses, ranges, more)
        sheets.append(sheet)
        words += said
        if extra:
            texts.append((SUGGESTED, json.dumps({"poses": {pose.name: as_written(pose, rig) for pose in extra}}, indent=1)))
            words.append(f"The suggestions are in {suggestions(args).name}. Copy what you want to keep into the poses file.")
    if args.stills:
        for pose in [*rest, *all_poses, *extra]:
            for is_clay, one in ((False, rig), (True, clay)):
                if one:
                    save(stills[pose.name, is_clay], as_ours(still(one.posed(pose), "glopper tool poses, 00000000")))
        words.append(f"{args.stills}: {many(len(rest) + len(all_poses) + len(extra), 'still')}{', plus clay stills in clay/' if clay else ''}.")
    return [*zip(pages, sheets, strict=True), *texts], "\n".join([f"{args.out}: {many(len(sheets), 'picture')}.", *doubts(rig.file), *rig.about({*ranges, *(name for pose in all_poses for name in pose.turns)}), *(clay.unlike if clay else []), *filter(None, words)]), True


class List(argparse.Action):
    """Print what can be named, and stop."""

    def __call__(self, ap, args, values, option=None):
        rig = Rig(values)
        lines = [f"{many(len(rig.joints), 'joint')}. The words say where the far end of each can go. Every joint can also twist."]
        lines += [f"  {joint.name}: {', '.join(joint.sides[1])}{'' if joint.holds else '. Holds nothing'}" for joint in rig.joints.values()]
        lines += [f"  clip {name}: {rig.lasts(name):.2f} seconds" for name in rig.clips] or ["No clips."]
        lines += [f"  shape {name}" for name in rig.shapes] or ["No face or body shapes."]
        print("\n".join(lines))
        raise SystemExit(0)


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--list", action=List, type=Path, metavar="MODEL.glb", help="print the joints, clips and shapes that can be named, and stop")
    ap.add_argument("--poses", type=Path, metavar="POSES.json", help="the file with the ranges and the poses. Without it, only the rest pose is drawn")
    ap.add_argument("--clay", type=Path, nargs="+", default=[], metavar="CLAY.glb", help="the clay of these parts (placed joints only), drawn below each pose in the same bend (2 poses per page) and saved in FOLDER/clay with --stills")
    ap.add_argument("--show", nargs="+", choices=("poses", "limits", "coverage"), default=["poses"], metavar="WHAT", help="poses (default), limits or coverage. Naming several writes one picture each")
    ap.add_argument("--joints", nargs="+", default=[], metavar="JOINT", help="only these joints, for limits and coverage")
    ap.add_argument("--pose", nargs="+", default=[], metavar="NAME", help="only these poses from the file")
    ap.add_argument("--suggest", type=int, default=4, metavar="COUNT", help="at most this many suggested poses (default 4; 0 for none)")
    ap.add_argument("--stills", type=Path, metavar="FOLDER", help="also save every pose, the rest pose and the suggestions as plain models in this folder")

    run(poses, ap, moves=True)
