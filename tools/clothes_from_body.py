"""Make shirts, trousers, skirts, dresses, capes and belts on a finished body as closed thin sheets.

glopper tool clothes-from-body BODY.glb CLOTHES.json --marks marks.json --out CLOTHES.glb --show clothes.png

Use in Blockout on a neutral-pose body with arms clear of the trunk; BODY.glb is never changed.

Fastest path to a first result:
  1. Joints: pass --marks (base person's marks file), or list left-side "joints" in CLOTHES.json.
  2. Bare clothes: list garments innermost first with ruler heights in meters, then run:
       {"clothes": [{"name": "Shirt", "kind": "top", "hem": 0.8, "sleeves": 2},
                    {"name": "Trousers", "kind": "trousers"}]}
  3. Fit: check clothes.png (all sides with rulers, each garment alone) and add "size" where a picture differs.
  4. Openings and folds: add "neck", "front" and "folds" last from the rulers or a picture.

Full example (for a body without a marks file):

    {"joints": {"shoulder": [0.162, 1.363, -0.05], "elbow": [0.287, 1.109, -0.076], "wrist": [0.427, 0.926, -0.014],
                "hip": [0.09, 0.875, -0.052], "knee": [0.109, 0.461, -0.01], "ankle": [0.13, 0.082, -0.064]},
     "solid": ["Boot L", "Boot R"],
     "clothes": [
       {"name": "Shirt", "kind": "top", "hem": 0.95, "sleeves": {"to": 1.9, "cuff": 0.05}},
       {"name": "Trousers", "kind": "trousers", "legs": {"to": 0.28, "size": [[0.7, 0.18], [0.45, 0.14]]}, "inside": ["Boot L", "Boot R"],
        "folds": [{"from": "front", "mirror": true, "at": [[0.18, 0.47], [0.13, 0.42], [0.07, 0.39]]}]},
       {"name": "Jacket", "kind": "top", "hem": 0.76, "flare": 0.3, "sleeves": 1, "seam": true,
        "neck": {"from": "front", "at": [[0.07, 1.42], [0.03, 1.33], [-0.03, 1.39], [-0.07, 1.42]]},
        "front": [{"from": "front", "over": "left", "at": [[0.03, 1.33], [-0.04, 1.23], [-0.13, 1.07]]}]},
       {"name": "Belt", "kind": "band", "from": 1.05, "to": 1.09}]}

Units & places:
  Meters by default ("unit": 0.01 for cm). Y up, front +Z, model's left +X (also from behind).
  Give left-side joints (right is mirrored); if sides differ, name both ("shoulder L", "shoulder R").
  A path is {"from": VIEW, "at": [[across, up], ...]} with VIEW "front", "back", "left", "right", "top", "bottom", or [yaw, elevation].
  A third entry overrides VIEW per point, or reads marks-picture/sheet pixels: [512, 96, "front.png"].

Kinds:
  top       Shirt, jacket, coat or dress. Needs "hem". "sleeves": 0 none (default), 1 elbow, 2 wrist, up to 2.6 over hand. Tucks in if "hem" ends inside later trousers/skirt.
  trousers  "top" and "legs" are heights (default: below waist to ankles).
  skirt     Needs "hem". "top": waist height (default: narrowest body point). Without "size", never narrows below seat.
  cape      Needs "hem". Lies over shoulders and arms; if narrower than hands, bulges over them and narrows below.
  band      Belt or sash. Needs "from", "to". Pulls earlier garments in under it (between "size" rows too, not at one).

Keys:
  room      Gap to layers below (default 0.008 skin, 0.005 cloth, 0.018 cape; 0.03-0.05 loose), or [height, room] rows. Loose sleeveless tops sit close at shoulders and add 3.5 cm per 10 cm down to "room".
  size      [height, width] or [height, width, depth] rows from a picture; holds wider or narrower over "room", "hang", "flare", "waves", "cuff",
            waistband and belts (trunk, sleeves, legs). Below seat it narrows skirts, dresses and capes; at a waistband height, no waistband edge
            shows. Between rows, cloth stays within a straight line unless the body is wider; lower trunk layers give way to ~0.5 mm (lower "thick"
            to slim further), while sleeves/legs keep usual clearance and lower sleeves stay put. Only body, an arm, the other leg or lower layers
            can block a size; reports misses (worst first, cuffs included: larger >= 3 mm if held out by body, skirt/dress legs, cape arms or lower
            layers, else >= 6 mm or 3%; smaller >= 6 mm or 3%, naming arm or other leg) and unmeasured rows (outside cloth, or where sleeve and trunk meet).
  hang      Height where cloth starts hanging straight down (default: below waist or belt).
  flare     Outward spread per meter down (0.3 suits a tunic).
  waves     Fold count around a hanging hem, or [count, height].
  cuff      Height of a gathered edge at the hem.
  sleeves, legs  Number, or {"to", "room", "size", "cuff", "hang", "flare"} (default: wrists/ankles). Sleeve places use 0 shoulder, 1 elbow,
            2 wrist; sleeves too short to wrap the arm become a shoulder cap with an armhole below.
  armpit    Drop below armpit (default: minimum over layers for full sleeves, ~3.5 cm sleeveless/cap; wide sized trunk/sleeve lowers it). 0.08-0.15 is a low, wide armhole.
  neck      Distance from neck (-0.06 to 0.16 at 1.65 m height, scaling with height; negative goes up it), or front path (back follows; "mirror": true can reach x = 0 at back). Sleeveless keeps ~3 cm on each shoulder; sleeves may go off-shoulder.
  hem       Height, or path around body (front/back/side views, not top/bottom). With "mirror": true, draw x = 0 front to back.
  front     Crossing path(s) with "over": "left" or "right" (model's side on top), or one path with "mirror": true for open front.
  folds     Large folds along paths: "wide" (number or [start, end]), "high", "mirror". Ending near a hem runs through it.
            To puff cloth over a belt, widen "size" 2 to 4 cm above the belt and add a fold there.
  seam      true adds a shoulder-seam groove (for a set-in sleeve).
  inside    Solid parts (such as boots) that trousers tuck into.
  thick     Cloth thickness (default 0.0032).
  outlines  Outer-edge pixels per marks picture, as in glopper tool hair-mass, to measure misses.
  solid     Top-level list of non-skin parts in BODY.glb; clothes stay clear of them.

Output: touches/crosses, extra holes or missing openings (clothes still save), closest gap to skin/lower layers, share hidden, sizes larger or smaller than asked (with reason) or not measured, neck edges kept back from armholes, outline miss in mm.

Limits: no plain buckles/hoods (glopper tool clay-from-shapes in Blockout); no buttons, small pockets, collars or wrinkles (Refinement; add shapes with glopper tool clay-from-shapes); no stitches (Materials); no cloth on ground/furniture. Cannot fix wrong body proportions.
"""
from hold_back import THREADS  # before NumPy

import json
import time
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from manifold3d import CrossSection, Error, FillRule, JoinType, Manifold, Mesh, OpType
from PIL.PngImagePlugin import PngInfo

from build_clay import clean, curve, known, numbers, opened, pack, save, skin
from camera import open_marks, read_point
from fit_to_marks import read_views
from hair_mass import COARSE, Eyes, Grid, Skin, beside, blurred, both, finer, misses, nearest, on_mass, outlines, over_picture, place, read_path, rise, twins
from model import Part, Unreadable, facing, joined, listed, many, named, read, unit
from picture import VIEWS, Camera, draw, in_rows, length, on_paper, options, page, ruler, start
from soft_clay import gap, sides
from surface import surface
from traced import even

# Meters on a grown person, whose shoulders are 1.28 m above the ankles. On a smaller or larger body all of them change alike.
USUAL = 1.28
GRAIN, STEP = 0.005, 0.01  # of the grid, and between the places along a limb where the body is measured
FINE = 0.0055              # between points on what lies under the cloth
THICK, CLEAR = 0.0032, 0.0014  # of cloth, and how far its inside stays off what lies under it
SNUG = 0.0005              # how far it stays off where a size asks for less than that
ROOM = {"top": 0.008, "trousers": 0.008, "skirt": 0.008, "cape": 0.018}

REACH = 0.1                # how far from a surface distances are known
ROUND = 0.014              # how much of the body's form is rounded away at the shoulders
LAP = 0.0013               # how far a crossing front stands off what it covers, besides being thick
SEAM = 0.0036              # how deep the groove is where a sleeve is set in
PIT = 0.004, 0.35          # room at the armpit beyond what is needed, and how much of what a loose garment has more than usual
EVENED = 0.006             # how far around the crease between arm and trunk is filled, so that the grid can show it
OPENS = 0.06, 0.12         # how much wider trunk and sleeve become for every meter away from the armpit, until they are as wide as they should be
LIFTS = 0.06               # how far around a high point the cloth is raised with it
SPREADS = 0.012            # how far what rounding took away is spread when it is given back
EASES = 3                  # over how much more than it is drawn in the cloth gets looser again, away from the edge of an opening
FADES = 1.5                # how fast the body's form sinks away below the armpits: so much times the square of how far below them it is
WEB = 0.015                # half the depth of the cloth between arm and trunk when the armpit has to be low
SLIVER = 0.0005            # triangles thinner than this catch the light the wrong way
WIDE, FULL, VALLEY = 0.08, 0.27, 0.3  # a fold: its usual width, how high it is for that, and how deep the cloth goes in beside it for that
WAVE = 0.17                # how high waves are, of the distance between them
HOLE = 0.015, 0.035, 0.05  # an armhole: how far inside the joint its edge runs, how far below the armpit it goes, and how round its corner is
SLOPES = 0.35              # how much looser a loose top without sleeves gets for every meter down from the shoulders
STRAP = 0.03               # how much cloth a neck leaves beside it
FARTHEST = 0.4             # how much farther out than planned the cloth is looked for when it is measured
PARTS = 0.1, 0.02          # how much farther each side of the gap between wide legs stands off for every meter down at first, and at most
RIM = 0.0045               # how far beyond the neck the edge of a plain opening lies
CLOSEST = (0.0002, 0.00025, 0.0003, 0.0001, 0.00005, 0.00002)  # points this close become one. The first that leaves a sound surface is used
AROUND = 120               # directions in which the body is measured
TURNS = np.arange(AROUND) * 2 * np.pi / AROUND
FLIP = np.array([-1.0, 1, 1])
JOINTS = "shoulder", "elbow", "wrist", "hip", "knee", "ankle"
LIMB = ["to", "room", "size", "cuff", "hang", "flare"]
KEYS = {"top": ["hem", "sleeves", "armpit", "neck", "front", "hang", "flare", "waves", "cuff", "seam", "size", "room", "folds"],
        "trousers": ["top", "legs", "size", "room", "folds", "inside"],
        "skirt": ["top", "hem", "front", "hang", "flare", "waves", "cuff", "size", "room", "folds"],
        "cape": ["hem", "neck", "front", "hang", "flare", "waves", "size", "room", "folds"],
        "band": ["from", "to"]}
EVERY = ["name", "kind", "thick", "outlines"]
LENGTHS = {"thick": (0.0005, 0.05), "room": (0, 0.3), "size": (0, 2.5), "cuff": (0, 0.3), "armpit": (0, 0.4), "neck": (-0.06, 0.16)}  # what they can be
COLORS = "#7f9fc0", "#b98f6b", "#8fae8b", "#c08a96", "#a59ac2", "#c9b06e", "#7fb0ae", "#a89a8c"
BODY, HARD = "#dcc3b2", "#8a7466"


# Reading the source

def load(path):
    """What the source says, in meters. Places stay as they were given."""
    said = opened(path)
    if not isinstance(said, dict) or not isinstance(said.get("clothes"), list) or not said["clothes"]:
        raise Unreadable('List the garments under "clothes", the innermost first, e.g. {"clothes": [{"name": "Shirt", "kind": "top", "hem": 0.8, "sleeves": 2}]}.')
    known("The source", said, ["unit", "joints", "solid", "clothes"])
    unit_ = numbers('"unit"', said.get("unit", 1), above=0)
    joints, solid = said.get("joints", {}), said.get("solid", [])
    if not isinstance(joints, dict):
        raise Unreadable('"joints" must map names to places, e.g. {"shoulder": [0.16, 1.36, -0.05]}.')
    known('"joints"', joints, [*JOINTS, *(f"{name} {side}" for name in JOINTS for side in "LR")])
    joints = {name: numbers(f'"joints": {name}', at, 3) * unit_ for name, at in joints.items()}
    texts('"solid"', solid)
    clothes = []
    for i, one in enumerate(said["clothes"], 1):
        if not isinstance(one, dict) or not isinstance(one.get("name"), str) or not one["name"].strip():
            raise Unreadable(f'Garment {i} needs a "name".')
        if one["name"] in [other["name"] for other in clothes]:
            raise Unreadable(f'Two garments are named "{one["name"]}". Rename one.')
        clothes.append(garment(one, unit_, solid))
    return SimpleNamespace(unit=unit_, joints=joints, solid=solid, clothes=clothes)


def texts(where, given):
    if not isinstance(given, list) or not all(isinstance(name, str) for name in given):
        raise Unreadable(f"{where} must be a list of part names.")


def garment(one, unit_, solid):
    """What the source says about one garment."""
    one = {key: value for key, value in one.items() if value is not None}
    name, kind = one["name"], one.get("kind")
    if not isinstance(kind, str) or kind not in KEYS:
        raise Unreadable(f'{name}: "kind" must be {", ".join(KEYS)}.')
    known(f"{name}, a {kind},", one, [*EVERY, *KEYS[kind]])
    for key in {"top": ["hem"], "skirt": ["hem"], "cape": ["hem"], "trousers": [], "band": ["from", "to"]}[kind]:
        if key not in one:
            raise Unreadable(f'{name} needs "{key}", a height read off the ruler.')
    s = {**dict.fromkeys(["thick", *KEYS[kind]]), **one, "unit": unit_, "outlines": one.get("outlines", {})}

    def number(key, **limits):
        if one.get(key) is not None:
            s[key] = numbers(f'{name}: "{key}"', one[key], **limits) * unit_
    number("thick", above=0)
    for key in ("top", "from", "to", "hang"):
        number(key)
    number("cuff", above=0)
    number("armpit", least=0)
    s["flare"] = numbers(f'{name}: "flare"', one["flare"], least=0, most=3) if "flare" in one else None
    if not isinstance(one.get("seam", False), bool):
        raise Unreadable(f'{name}: "seam" must be true or false.')
    if kind == "band" and not s["from"] < s["to"]:
        raise Unreadable(f'{name}: "from" must be below "to".')
    if not isinstance(one.get("hem"), (list, dict)):
        number("hem")
    else:
        s["hem"] = read_path(f'{name}: "hem"', one["hem"], ["mirror"], 2)
    if isinstance(one.get("neck"), dict):
        s["neck"] = read_path(f'{name}: "neck"', one["neck"], ["mirror"], 2)
    else:
        number("neck")
    s["size"], s["room"] = rows(name, "size", one.get("size"), unit_), rows(name, "room", one.get("room"), unit_)
    if "waves" in one:
        given = one["waves"] if isinstance(one["waves"], list) else [one["waves"]]
        given = numbers(f'{name}: "waves"', given, 1, 2, above=0)
        s["waves"] = int(round(given[0])), given[1] * unit_ if len(given) > 1 else None
        if not 2 <= s["waves"][0] <= 40:
            raise Unreadable(f'{name}: "waves" must be 2 to 40 folds around the hem.')
    for key, usual, place_unit in (("sleeves", 2, 1), ("legs", None, unit_)):
        if key not in KEYS[kind]:
            continue
        given = one.get(key, 0 if usual else None)
        given = {"to": usual, **{k: v for k, v in given.items() if v is not None}} if isinstance(given, dict) else {"to": given}  # who says how sleeves look wants some
        where = f'{name}: "{key}"'
        known(where, given, LIMB)
        if given.get("to") is not None:
            given["to"] = numbers(f'{where} "to"', given["to"], **({"least": 0, "most": 2.6} if key == "sleeves" else {})) * place_unit
        for some in ("size", "room"):
            given[some] = rows(where, some, given.get(some), unit_, place_unit)
        if key == "sleeves" and given["to"] is not None:
            for row in [row for some in ("size", "room") if given[some] is not None for row in given[some]]:
                numbers(f"{where}: a place in its rows", float(row[0]), least=0, most=3)
        for some, limits in (("cuff", {"above": 0}), ("hang", {"least": 0, "most": 3} if key == "sleeves" else {})):
            given[some] = numbers(f'{where} "{some}"', given[some], **limits) * (unit_ if some == "cuff" else place_unit) if given.get(some) is not None else None
        given["flare"] = numbers(f'{where} "flare"', given.get("flare", 0), least=0, most=3)
        s[key] = given
    s["front"] = [read_front(name, line) for line in (one["front"] if isinstance(one.get("front"), list) else [one["front"]] if "front" in one else [])]
    s["folds"], given = [], one.get("folds", [])
    if not isinstance(given, list):
        raise Unreadable(f'{name}: "folds" must be a list.')
    for i, fold in enumerate(given, 1):
        where = f"{name}: fold {i}"
        path = read_path(where, fold, ["wide", "high", "mirror"], 2)
        wide = fold.get("wide")
        wide = None if wide is None else numbers(f'{where}: "wide"', wide if isinstance(wide, list) else [wide, wide], 2, above=0) * unit_
        high = numbers(f'{where}: "high"', fold["high"], above=0) * unit_ if "high" in fold else None
        s["folds"].append({**path, "name": where, "wide": wide, "high": high, "leans": None})
    if kind == "trousers":
        s["inside"] = one.get("inside", [])
        texts(f'{name}: "inside"', s["inside"])
        if lost := [part for part in s["inside"] if part not in solid]:
            raise Unreadable(f'{name}: add {listed(lost)} to top-level "solid" before listing {"it" if len(lost) == 1 else "them"} in "inside".')
    if not isinstance(s["outlines"], dict):
        raise Unreadable(f'{name}: "outlines" must map each picture name to traced pixels, e.g. {{"front.png": [[x, y], ...]}}.')
    return s


def rows(where, key, given, unit_, place_unit=None):
    """Rows of a place and one or two lengths. A single number holds everywhere."""
    if given is None:
        return None
    if key == "room" and not isinstance(given, list):
        return np.array([[0, numbers(f'{where}: "room"', given, least=0) * unit_]])
    if not isinstance(given, list) or not given:
        raise Unreadable(f'{where}: "{key}" needs rows such as {"[height, width]" if key == "size" else "[height, room]"}.')
    found = []
    for i, row in enumerate(given, 1):
        row = numbers(f'{where}: "{key}" row {i}', row, *((2, 3) if key == "size" else (2,)))
        if (row[1:] < 0).any() or key == "size" and not (row[1:] > 0).all():
            raise Unreadable(f'{where}: "{key}" row {i} needs {"lengths above zero" if key == "size" else "a distance of 0 or more"} after the place.')
        found.append(np.r_[row[0] * (unit_ if place_unit is None else place_unit), row[1:] * unit_, [np.nan] * (3 - len(row) if key == "size" else 0)])
    if len({row[0] for row in found}) < len(found):
        raise Unreadable(f'{where}: "{key}" has two rows for the same place. Remove one.')
    return np.array(found)


def fits(s, figure):
    """Refuse heights and lengths that can't be meant on this body, most often because they are in another unit."""
    m, unit_, name, y = figure.scale, s["unit"], s["name"], figure.skin.points[:, 1]
    heights = y.min() - 0.15 * m, y.max() + 0.05 * m  # the feet can be left out under boots

    def within(what, values, least, most):
        for value in np.ravel(values):
            if value < least - 1e-9 or value > most + 1e-9:
                raise Unreadable(f'{what} is {value / unit_:.4g}, outside {least / unit_:.3g} to {most / unit_:.3g} for this body. Check the value and "unit" (meters by default).')
    for where, given in ((name, s), *((f'{name}: "{key}"', s[key]) for key in ("sleeves", "legs") if s.get(key))):
        for key in ("hem", "top", "from", "to", "hang"):
            if given is not s.get("sleeves") and isinstance(given.get(key), (int, float)):
                within(f'{where}: "{key}"', given[key], *heights)
        for key, most in LENGTHS.items():
            if given.get(key) is not None and not isinstance(given[key], dict):
                within(f'{where}: "{key}"', given[key][:, 1:] if key in ("room", "size") else given[key], *np.multiply(most, m))
        for key in ("room", "size"):
            if given is not s.get("sleeves") and given.get(key) is not None and (key == "size" or len(given[key]) > 1):
                within(f'{where}: a height in "{key}"', given[key][:, 0], *heights)
    if s["kind"] == "band":
        within(f'{name}: the height from "from" to "to"', s["to"] - s["from"], 0.004 * m, heights[1] - heights[0])
    if s.get("waves") and s["waves"][1] is not None:
        within(f'{name}: the height of "waves"', s["waves"][1], 0, 0.3 * m)
    for fold in s["folds"]:
        for key, least, most in (("wide", 0.01, 0.5), ("high", 0, 0.15)):
            if fold[key] is not None:
                within(f'{fold["name"]}: "{key}"', fold[key], least * m, most * m)


def read_front(name, given):
    path = read_path(f'{name}: "front"', given, ["over", "mirror"], 2)
    over = given.get("over")
    if over not in (None, "left", "right"):
        raise Unreadable(f'{name}: "over" must be "left" or "right": the side of the model whose cloth lies on top.')
    if (over is None) != path["mirror"]:
        raise Unreadable(f'{name}: "front" needs "over" ("left" or "right") where it crosses, or "mirror": true for an open front.')
    return {**path, "over": over}


# What lies under the cloth

class Solid:
    """A closed surface with points close together on it, and which way it faces at each."""
    holds_all = Skin.holds_all

    def __init__(self, clay, fine, name):
        mesh = clay.simplify(0.04 * fine).refine_to_length(fine).to_mesh()  # a part can have far more triangles than are needed here
        self.name, self.clay, self.fine, self.points, self.faces = name, clay, fine, mesh.vert_properties.astype(float), mesh.tri_verts.astype(int)
        # At a sharp edge the mean of the sides counts by their angles there, so that what lies beside the edge is told from what lies in it.
        way, corners = facing(self.points, self.faces), self.points[self.faces]
        to, back = (np.roll(corners, -k, 1) - corners for k in (1, 2))
        turn = np.arccos(np.clip((unit(to) * unit(back)).sum(2), -1, 1))
        sliver = np.linalg.norm(way, axis=1) < 0.1 * fine * np.linalg.norm(to, axis=2).max(1)
        way = unit(way)

        def mean(way):
            return unit(np.stack([np.bincount(self.faces.ravel(), (turn * n[:, None]).ravel(), len(self.points)) for n in way.T], 1))
        # A sliver can face anywhere. Where all around it is flat, it counts as if it faced that way too.
        around = mean(way * np.where(sliver, 0.01, 1)[:, None])[self.faces].mean(1)
        self.ways = mean(np.where((sliver & (np.linalg.norm(around, axis=1) > 0.95))[:, None], unit(around), way))

        self.limb = self.kept = None  # for each point, which limb it lies on and whether it can count as body for the next layer

    @cached_property
    def outline(self):
        """Its outline seen from the front."""
        return self.clay.project().simplify(1e-4 * self.fine)

    def far(self, grid, reach, passed=None):
        """How far every point of a grid is from it, below zero inside, up to `reach`. With `passed`, some of its points: how far from the rest of
        it, and how far from those."""
        wide = grid.coarser()
        nodes = wide.places(np.arange(wide.size.prod())).reshape(*wide.size, 3)
        sets, roughly = [None] if passed is None else [~passed, passed], []
        for some in sets:
            which = self.spread(wide, 1.8, some)
            far = np.where(which < 0, np.inf, np.linalg.norm(nodes - self.points[which], axis=3))
            for _ in range(int(reach / wide.grain) + 1):  # farther away, the nearest point is one that is nearest to a neighbor
                for axis in range(3):
                    for way in (1, -1):
                        beside_ = np.roll(which, way, axis)
                        away = np.where(beside_ < 0, np.inf, np.linalg.norm(nodes - self.points[beside_], axis=3))
                        closer = away < far
                        which[closer], far[closer] = beside_[closer], away[closer]
            roughly.append(far)
        inside, found = self.holds_all(wide).reshape(wide.size), []
        for some, far in zip(sets, roughly):
            own = inside if some is None else inside & ((roughly[0] <= roughly[1]) == (far is roughly[0]))
            far = np.minimum(far, reach)
            far = finer(np.where(own, -far, far).astype("f4"), COARSE, grid.size)
            which = self.spread(grid, 2.3, some).ravel()
            close = np.flatnonzero(which >= 0)
            far.ravel()[close] = self.above(grid.places(close), which[close], far.ravel()[close])
            found.append(far)
        return found[0] if passed is None else found

    def spread(self, grid, reach, some=None):
        """The nearest point of this surface, or of `some` of it, for every point of a grid that has one within `reach` grains, else -1."""
        edge = 2 * int(reach + 1)
        size = grid.size + 2 * edge
        by = np.array([size[1] * size[2], size[2], 1])
        spots = self.points / grid.grain - grid.first + edge
        near = ((spots > edge / 2) & (spots < size - 1 - edge / 2)).all(1)
        rows_ = np.flatnonzero(near if some is None else near & some)
        base = np.rint(spots[rows_]).astype(int)
        off, flat = (base - spots[rows_]).astype("f4"), base @ by
        order = np.argsort(flat, kind="stable")
        rows_, off, flat = rows_[order], off[order], flat[order]
        turn = np.arange(len(flat)) - np.searchsorted(flat, flat)  # points in the same cell take turns, so no round writes a place twice
        best, which = np.full(size.prod(), reach ** 2, "f4"), np.full(size.prod(), -1)
        steps = np.stack(np.meshgrid(*[np.arange(-int(reach + 0.5), int(reach + 0.5) + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
        steps = steps[(steps ** 2).sum(1) <= (reach + 0.5) ** 2]
        for n in range(turn.max(initial=-1) + 1):
            row, cell, x = (some[turn == n] for some in (rows_, flat, off))
            square = (x * x).sum(1)
            for step in steps:
                at, away = cell + step @ by, square + 2 * (x @ step.astype("f4")) + step @ step
                wins = away < best[at]
                best[at[wins]], which[at[wins]] = away[wins], row[wins]
        return which.reshape(size)[edge:-edge, edge:-edge, edge:-edge].copy()

    def exactly(self, places, about):
        """How far some places are from it, when that is roughly known."""
        return self.above(places, nearest(places, self.points, 2.5 * self.fine)[0], about)

    def above(self, places, at, about):
        """The same when the nearest point is known. Close by, the way the surface faces there tells more than how far that point is."""
        away = np.linalg.norm(places - self.points[at], axis=1)
        above = ((places - self.points[at]) * self.ways[at]).sum(1)
        flat = away ** 2 - above ** 2 < (0.8 * self.fine) ** 2
        return np.where(flat, above, np.where(np.abs(above) > 0.3 * away, np.sign(above), np.sign(about)) * away)


def solid_of(part):
    points, faces = part.welded
    clay = Manifold(Mesh(points.astype("f4"), faces.astype("u4")))
    if clay.status() != Error.NoError or not clay.volume() > 0:
        raise Unreadable(f"Close {part.title} first: it is not a closed surface (glopper tool file-summary shows open edges).")
    return clay


class Figure:
    """The body, its joints, and what each piece of its skin belongs to."""

    def __init__(self, parts, joints):
        self.parts, self.around = parts, None
        clay = Manifold.batch_boolean([solid_of(part) for part in parts], OpType.Add) if len(parts) > 1 else solid_of(parts[0])
        self.arms, self.legs = ([np.array([joints[f"{name} {side}"] for name in names]) for side in "LR"] for names in (JOINTS[:3], JOINTS[3:]))
        self.scale = (np.mean([arm[0, 1] for arm in self.arms]) - np.mean([leg[2, 1] for leg in self.legs])) / USUAL
        if not self.scale > 0:
            raise Unreadable("Stand the body upright (+Y up, front +Z) and check the joints: the shoulders are below the ankles.")
        m = self.scale
        self.skin = Solid(clay, FINE * m, "the skin")
        points, body = self.skin.points, self.skin
        for name, at in joints.items():
            near = np.linalg.norm(points - at, axis=1).argmin()
            if (at - points[near]) @ body.ways[near] > 0.01 * m:
                raise Unreadable(f'Put joint "{name}" inside the limb: at {place(at)} it is {length(np.linalg.norm(at - points[near]), 2)} outside the body.')
        self.limb = np.zeros(len(points), int)  # 0 for the trunk and the legs, 1 and 2 for the arms
        for n, arm in enumerate(self.arms, 1):
            self.limb[self.follow(arm, "LR"[n - 1])] = n
        trunk = points[self.limb == 0]
        shoulder, hip = np.mean([arm[0] for arm in self.arms], 0), np.mean([leg[0] for leg in self.legs], 0)
        self.shoulder, self.hip, self.crotch = shoulder[1], hip[1], hip[1] - 0.09 * m
        self.pit = shoulder[1] - 0.06 * m
        # The middle of the trunk from front to back, and of the neck.
        self.heights = np.arange(self.crotch, points[self.limb == 0][:, 1].max(), STEP * m)
        middle, half = np.full(len(self.heights), np.nan), np.full(len(self.heights), np.nan)
        for i, y in enumerate(self.heights):
            some = trunk[np.abs(trunk[:, 1] - y) < STEP * m]
            if len(some):
                middle[i], half[i] = (some[:, 2].min() + some[:, 2].max()) / 2, np.ptp(some[:, 0]) / 2
        above = np.flatnonzero((self.heights > self.shoulder) & (self.heights < self.shoulder + 0.2 * m) & (half == half))
        if len(above) < 4:
            raise Unreadable("Pass a body with a neck (or include the head): neck openings are measured on it.")
        narrow = above[half[above].argmin()]
        self.thin = half[narrow]
        self.neck = np.array([0, self.heights[above[np.flatnonzero(half[above] < 1.5 * self.thin)[0]]], 0])
        for _ in range(8):
            middle[1:-1] = (middle[:-2] + 2 * middle[1:-1] + middle[2:]) / 4
        self.middles, self.x = middle, (shoulder[0] + hip[0]) / 2
        between = np.flatnonzero((self.heights > self.hip + 0.02 * m) & (self.heights < self.pit - 0.06 * m))
        self.waist = self.heights[between[np.nanargmin(half[between])]]  # where the trunk is narrowest
        self.neck[[0, 2]] = self.x, self.middle(self.neck[1])

    def nearest_limb(self, places):
        """Which limb these places lie on, as clothes do."""
        if self.around is None:
            low, high = self.skin.points.min(0) - 0.08 * self.scale, self.skin.points.max(0) + 0.08 * self.scale
            grid = Grid(low, high, 0.02 * self.scale)
            self.around = grid, self.skin.spread(grid, 3.5)
        grid, which = self.around
        at = np.rint(places / grid.grain - grid.first).astype(int)
        held = ((at >= 0) & (at < grid.size)).all(1)
        found = which[tuple(np.clip(at, 0, grid.size - 1).T)]
        return np.where(held & (found >= 0), self.limb[found], 0)

    def limb_under(self, solid):
        """Which limb each point of a garment lies on. What is close to the trunk and faces an arm is no sleeve but the trunk's side."""
        found, trunk = self.nearest_limb(solid.points), self.skin.points[self.limb == 0]
        for n, arm in enumerate(self.arms, 1):
            rows_ = np.flatnonzero(found == n)
            rows_ = rows_[nearest(solid.points[rows_], trunk, 0.04 * self.scale)[1] < 0.04 * self.scale]
            if len(rows_):
                points, ways = solid.points[rows_], solid.ways[rows_]
                line = np.concatenate([np.linspace(a, b, 30) for a, b in zip(arm[:-1], arm[1:])])
                faces = (ways * (points - line[gap(points, line).argmin(1)])).sum(1) < 0
                found[rows_[faces & (np.abs(ways @ unit(arm[1] - arm[0])) < 0.9)]] = 0  # but for the ends of sleeves
        return found

    def no_webs(self, places):
        """Which places on a garment don't hang between the arms and the trunk, or each layer would carry the next one's armpits farther down."""
        m, kept = self.scale, np.ones(len(places), bool)
        for arm in self.arms:
            near = np.flatnonzero(np.linalg.norm(places - (arm[0, 0], self.pit - 0.04 * m, arm[0, 2]), axis=1) < 0.15 * m)
            kept[near] = nearest(places[near], self.skin.points, 0.016 * m)[1] < 0.016 * m
        return kept

    def middle(self, y):
        return np.interp(y, self.heights, self.middles)

    def armpit(self, arm, under=()):
        """The highest place under an arm that is open, seen from the front, with these clothes on."""
        side, best = np.sign(arm[0, 0] - self.x), arm[1]
        shape = CrossSection.batch_boolean([some.outline for some in (self.skin, *under)], OpType.Add)
        for past in np.arange(0.6 * abs(arm[0, 0] - self.x), side * (arm[1, 0] - self.x), 0.002 * self.scale):
            strip = shape ^ CrossSection.square((1e-4 * self.scale, 2 * self.scale)).translate((self.x + side * past, arm[1, 1]))
            if not strip.is_empty() and strip.bounds()[1] > max(best[1], arm[1, 1] + 1e-3 * self.scale):
                best = np.array([self.x + side * past, strip.bounds()[1]])
        return best

    def follow(self, arm, side):
        """The skin of an arm: everything still joined to the wrist once a ring around the upper arm is taken out, and from there up what faces away
        from the arm's line."""
        points, ways, m = self.skin.points, self.skin.ways, self.scale
        long, way = np.linalg.norm(arm[1] - arm[0]), unit(arm[1] - arm[0])
        on = (points - arm[0]) @ way
        out = points - arm[0] - np.clip(on, 0, long)[:, None] * way
        far, faces_out = np.linalg.norm(out, axis=1), (out * ways).sum(1) > 0
        edges = sides(self.skin.faces, len(points))[1]
        for share in (0.4, 0.55, 0.7):  # on a heavy body the armpit can lie far down
            free = ~((np.abs(on - share * long) < 0.012 * m) & (far < 0.1 * m) & faces_out)
            group = joined(len(points), edges[free[edges].all(1)])
            found = group == group[np.flatnonzero(free)[np.linalg.norm(points[free] - arm[2], axis=1).argmin()]]
            if 0.004 < found.mean() < 0.3:
                break
        else:
            raise Unreadable(f"Check the {'left' if side == 'L' else 'right'} arm's shoulder, elbow and wrist, and keep it clear of the trunk (as in an A-pose): it can't be separated from the trunk.")
        return found | (on > 0.012 * m) & (on < share * long + 0.02 * m) & (far < 0.09 * m) & faces_out


class Tube:
    """Cloth around a line in the body, as wide in every direction as what lies under it there. It spans hollows, as cloth does."""

    def __init__(self, line, points, m, past=0.06, half=0.009, level=False):
        self.m, self.step, self.flat = m, STEP * m, level  # with `level` it is measured level at every height, as sizes are
        line = self.dense(line)
        count, first, last = int(round(past / STEP)), unit(line[0] - line[1]), unit(line[-1] - line[-2])
        self.line = np.concatenate([line[0] + first * np.arange(count, 0, -1)[:, None] * self.step, line, line[-1] + last * np.arange(1, count + 1)[:, None] * self.step])
        self.along = np.tile([0, -1.0, 0], (len(self.line), 1)) if level else unit(np.gradient(self.line, axis=0))
        front = np.array([0, 0, 1.0])
        self.v = unit(front - (self.along @ front)[:, None] * self.along)
        self.u = np.cross(self.along, self.v)
        self.past = count
        self.half = self.reach(points, -half, half)
        self.out, self.widest, self.asked = np.zeros_like(self.half), np.zeros(len(self.line)), None

    def reach(self, points, low, high):
        """How far out these points lie in every direction, from so far before every place on the line to so far behind it."""
        on, p, q = self.spot(points)
        found = np.full((len(self.line), AROUND), np.nan)
        for k in range(self.past, len(self.line) - self.past):
            near = (on - k > low / STEP) & (on - k < high / STEP)
            if near.sum() > 8:
                found[k] = (p[near, None] * np.cos(TURNS) + q[near, None] * np.sin(TURNS)).max(0)
        good, rows_ = np.flatnonzero(found[:, 0] == found[:, 0]), np.arange(len(self.line))
        if not len(good):
            raise Unreadable("Check the joints: no part of the body lies along a limb.")
        return np.stack([np.interp(rows_, good, found[good, j]) for j in range(AROUND)], 1)

    def dense(self, line):
        line = np.asarray(line, float)
        long = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        line = even(line, max(int(long / self.step), 2) + 1)
        for _ in range(12):
            line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
        return line

    def spot(self, places):
        """Where along the line every place is, and how far to its two sides."""
        if self.flat:
            on = self.height(places[:, 1])
        else:
            at = np.concatenate([gap(some, self.line).argmin(1) for some in np.array_split(places, len(places) // 50000 + 1)])
            on = np.clip(((places - self.line[at]) * self.along[at]).sum(1) / self.step, -0.5, 0.5)
            on = np.clip(at + on, 0, len(self.line) - 1)
        i = np.minimum(on.astype(int), len(self.line) - 2)
        t = (on - i)[:, None]
        middle, u, v = (x[i] * (1 - t) + x[i + 1] * t for x in (self.line, self.u, self.v))
        return on, ((places - middle) * u).sum(1), ((places - middle) * v).sum(1)

    def height(self, y):
        """Where along a line that runs down a height is."""
        return np.interp(-np.asarray(y, float), -self.line[:, 1], np.arange(len(self.line)))

    def smooth(self, rounds):
        for _ in range(rounds):
            self.half[1:-1] = (self.half[:-2] + 2 * self.half[1:-1] + self.half[2:]) / 4
        return self

    def span(self, wide):
        """Cloth spans hollows along the line too, up to this many steps to each side, and bends softly where it leaves the body."""
        held = self.half.copy()
        for reach in range(1, wide + 1):
            self.half[reach:-reach] = np.maximum(self.half[reach:-reach], (self.half[:-2 * reach] + self.half[2 * reach:]) / 2)
        for _ in range(2):
            self.smooth(8)
            lack = np.maximum(held - self.half, 0)
            for axis in (0, 1, 0, 1, 0):
                lack = np.maximum(lack, (np.roll(lack, 1, axis) + np.roll(lack, -1, axis)) / 2)
            self.half += lack
        return self.smooth(2)

    def roomy(self, at, room):
        self.half += np.interp(np.arange(len(self.line)), at, room)[:, None]
        return self

    def hang(self, begin, end, flare=0):
        """From here to there the cloth falls straight, or this much wider for every meter, and never comes back in."""
        begin, end = int(round(begin)), min(int(round(end)), len(self.line) - 1)
        for k in range(begin + 1, end + 1):
            self.half[k] = np.maximum(self.half[k], self.half[k - 1] + flare * self.step)
        self.half[end + 1:] = self.half[end]
        return self

    def size(self, at, wide, deep, fade=10, close=None):
        """As wide, and as deep where that is given, as a picture shows at some places. The rest goes along. Between two of them it is no wider than
        a straight line from one to the other, unless `close`, which is the same cloth where it spans nothing, is wider there."""
        order = np.argsort(at)
        at, wide, deep = self.asked = at[order], wide[order], deep[order]
        rows_, own = np.arange(len(self.line)), spans(self.half)
        across, through = (np.array([np.interp(a, rows_, some) for a in at]) for some in own)
        a = wide / across
        b = np.where(np.isnan(deep), a, deep / through)
        a, b = (1 + (np.interp(rows_, at, x) - 1) * rise(rows_, at[0] - fade, at[0]) for x in (a, b))
        if close is not None:
            most = [np.maximum(np.interp(rows_, at, asked), some * np.interp(rows_, at, np.minimum(asked / np.interp(at, rows_, some), 1))) for asked, some in zip((wide, deep), spans(close))]
            a, b = (np.where((rows_ > at[0]) & (rows_ < at[-1]), np.fmin(x, line / some), x) for x, line, some in zip((a, b), most, own))
        return self.scaled(a, b)

    def drop(self, begin, end, flare=0, still=None):
        """Hang from `begin`, but keep to the sizes: down to the last of them the cloth only spans what lies between two, from `still` on, and it
        hangs from there."""
        if self.asked is not None and (last := int(round(self.asked[0][-1]))) > begin:
            held, at, rows_ = self.half.copy(), self.asked[0], np.arange(len(self.line))
            first = int(round(begin if still is None else min(max(begin, still), last)))
            self.hang(first, last)
            self.half[last + 1:] = held[last + 1:]
            keeps, own = spans(held), spans(self.half)
            above = [first] if first < at[0] else []  # from where it hangs it narrows down to the first of them
            a, b = (np.interp(rows_, np.r_[above, at], np.r_[some[above], asked]) / has for asked, some, has in zip(self.asked[1:], keeps, own))
            # Never narrower than it was, or it would step out right below the last of them.
            self.scaled(*(np.fmin(np.fmax(some, was / has), 1) for some, was, has in zip((a, np.where(b == b, b, a)), keeps, own)))
            begin = last
        return self.hang(begin, end, flare)

    def scaled(self, across, through):
        self.half *= np.sqrt((across[:, None] * np.cos(TURNS)) ** 2 + (through[:, None] * np.sin(TURNS)) ** 2)
        return self

    def edge(self, at):
        """Places around the cloth at one place on the line."""
        i = int(np.clip(round(at), 0, len(self.line) - 1))
        return self.line[i] + self.ring()[i][:, None] * (np.cos(TURNS)[:, None] * self.u[i] + np.sin(TURNS)[:, None] * self.v[i])

    def ring(self):
        """How far out the cloth is in each direction, along the line."""
        turn = np.cos(TURNS[:, None] - TURNS)
        turn = np.where(turn > 0.05, turn, np.nan)
        return np.nanmin(self.half[:, None, :] / turn, 2) + self.out

    def level(self, places, ring):
        """How far out of the tube every place is."""
        on, p, q = self.spot(places)
        turn = np.arctan2(q, p) % (2 * np.pi) / (2 * np.pi) * AROUND
        i, j = np.minimum(on.astype(int), len(ring) - 2), turn.astype(int) % AROUND
        t, w, k = on - i, turn - np.floor(turn), (j + 1) % AROUND
        return np.hypot(p, q) - (ring[i, j] * (1 - w) + ring[i, k] * w) * (1 - t) - (ring[i + 1, j] * (1 - w) + ring[i + 1, k] * w) * t

    def field(self, grid, begin=None, end=None, soft=0.03):
        """The same for every point of a grid. The tube ends softly at `begin` and `end`."""
        ring = self.ring()

        def ended(places):
            level = self.level(places, ring)
            for k, way in ((begin, -1), (end, 1)):
                if k is not None:
                    i = int(round(k))
                    level = melted(level, way * ((places - self.line[i]) @ self.along[i]), -soft * self.m)
            return level
        return sampled(grid, ended)


def spans(half):
    """How wide and how deep a tube is along its line."""
    return [half[:, j] + half[:, j + AROUND // 2] for j in (0, AROUND // 4)]


def sampled(grid, level):
    """A field on a grid: exact close to where it is zero, and roughly elsewhere. Then it is made to grow by about a meter for every meter."""
    wide = grid.coarser()
    with ThreadPoolExecutor(THREADS) as pool:
        def every(grid, rows_):
            return np.concatenate(list(pool.map(lambda some: level(grid.places(some)), np.array_split(rows_, len(rows_) // 50000 + 1))))
        found = finer(every(wide, np.arange(wide.size.prod())).reshape(wide.size).astype("f4"), COARSE, grid.size)
        close = np.flatnonzero(np.abs(found.ravel()) < 2 * wide.grain)
        found.ravel()[close] = every(grid, close)
    slope = np.sqrt(sum(x * x for x in np.gradient(found, grid.grain)))
    return found / np.clip(slope, 0.5, 3)


def melted(a, b, soft):
    """The lower of two, melted over `soft`, or the higher if that is below zero."""
    way = np.sign(np.max(soft))
    return way * (np.minimum(way * a, way * b) - np.maximum(abs(soft) - np.abs(a - b), 0) ** 2 / (4 * abs(soft)))


# One garment

class Cloth:
    """A garment while it is made. `level` is below zero inside it, as if it were filled."""

    def __init__(self, said, figure, under, belts, over=()):
        self.said, self.figure, self.under, self.name, self.belts = said, figure, under, said["name"], belts
        self.m = figure.scale
        self.thick = said["thick"] or THICK * self.m
        self.grain, self.cuts, self.caps, self.ends = min(GRAIN * self.m, 1.6 * self.thick), [], [], []
        self.boots = []  # the solid parts it is tucked into
        self.held, self.tucked, self.needed, self.arch = {}, False, None, None
        self.sized = said.get("size") is not None or bool(over)
        self.over = over  # the name and sizes of what comes over it, less what that needs to lie on it
        self.snug = None  # where sizes hold: heights, how far from them that is, and how much closer than usual the cloth lies there
        self.close = self.thick + 1.3 * CLEAR * self.m  # room where the cloth is gathered
        for some in under:
            if some.limb is None:
                some.limb, some.kept = figure.limb_under(some), figure.no_webs(some.points)
        self.points = [figure.skin.points, *(some.points[some.kept] for some in under)]
        self.limb = [figure.limb, *(some.limb[some.kept] for some in under)]
        self.asked, self.notes = [], []  # sizes from the source, each with the tube and the place on it, and what to say about them
        self.between = ()  # what parts the legs of trousers, and how far the inside of the cloth stays off that
        self.around = None  # the part of it that goes around the trunk, if it has sleeves too
        self.pressed = 0, None  # how deep an arm that passes the cloth presses it in, and where
        self.sleeves_at = []  # its sleeves as fields
        self.sleeve = None  # below zero nearer to the arms than to the trunk, if sleeves reach below the hem
        self.arms, self.legs = [], []  # the tubes of its sleeves, with where each begins and ends, and of its legs
        self.holes, self.strap = [], ""  # the armholes, if it has no sleeves, and what to say about the straps beside them
        self.pits = []  # the highest opening under each arm: its side, its place, and which way it goes on, as an angle from straight down
        self.openings, self.rims = {}, []  # places around every opening it should have, and around those the finished piece has
        self.ended = []  # what lies beyond the end of each sleeve, the frame it stands on, and how wide it is
        self.sleeve_ends = []  # where the arms come out of it: a place and the way on from there

    def of(self, *limbs):
        """The points of these limbs, and of what lies on them."""
        return np.concatenate([points[np.isin(limb, limbs)] for points, limb in zip(self.points, self.limb)])

    def room(self, given=None):
        usual = ROOM[self.said["kind"]] * self.m
        return given[0, 1] if given is not None else max(usual - 0.003 * self.m, self.close) if self.under else usual  # one layer lies closer on another

    def spread(self, tube, given, where):
        """Give a tube its room."""
        rows_ = np.arange(len(tube.line))
        if given is None or len(given) < 2:
            room = np.full(len(rows_), self.room(given))
        else:
            order = np.argsort(at := where(given[:, 0]))
            room = np.interp(rows_, at[order], given[order, 1])
        if self.holes:  # the straps lie on the shoulders, and it slopes out from there
            room = np.minimum(room, self.room() + SLOPES * np.maximum(self.figure.shoulder - tube.line[:, 1], 0))
        return tube.roomy(rows_, room)

    def hangs(self, usual):
        """The height from which the cloth hangs free."""
        if self.said["hang"] is not None:
            return self.said["hang"]
        if self.tucked:
            return self.belts[-1][0]
        return min([low for low, high in self.belts if low > self.figure.crotch], default=usual)

    def sized_in(self, low, high):
        """Whether a size says how wide the cloth is between these heights, or right beside them."""
        given = self.said.get("size")
        return given is not None and bool(((given[:, 0] > low - 0.002 * self.m) & (given[:, 0] < high + 0.002 * self.m)).any())

    def gathers(self):
        """The heights where a band draws the cloth in, which is not where a size says how wide it is. The last is where it is tucked in, if it is."""
        bands = len(self.belts) - self.tucked
        return [belt for i, belt in enumerate(self.belts) if i >= bands or not self.sized_in(*belt)]

    def kept_wide(self, trunk, gives=1.0):
        """A field beyond which nothing may take the cloth in, or it would not be as wide as its sizes say: the trunk where they are, and so much
        farther in for every meter away from them. Between two it is the trunk too, unless a band draws the cloth in there."""
        y, at = self.places[1], np.sort(self.said["size"][:, 0])
        away = np.abs(y.ravel()[:, None] - at).min(1).reshape(y.shape)
        for low, high in pairwise(at):
            if not any(a < high and b > low for a, b in self.gathers()):
                away = np.where((y > low) & (y < high), 0, away)
        return trunk + gives * away

    def gathered(self, tube, held):
        """Draw the cloth in where a band goes around it."""
        for low, high in self.gathers():
            away = np.maximum(np.arange(len(tube.line)) - tube.height(low), tube.height(high) - np.arange(len(tube.line)))
            share = (1 - rise(away, 0.5, 11))[:, None]
            tube.half = tube.half * (1 - share) + (held + self.close) * share

    def trunk(self, points, top, hem, clamp, free):
        """The tube around the trunk, down to the hem. From `free` down its middle goes straight down, as the cloth hangs there."""
        said, body, m = self.said, self.figure, self.m
        lowest = min(hem, body.crotch) - 0.02 * m
        tube = Tube([[body.x, y, body.middle(max(y, free))] for y in [*np.arange(top, lowest + 0.01 * m, -0.02 * m), lowest]], points, m, level=self.sized)
        at = int(tube.height(clamp))
        tube.smooth(3).half[:at] = np.minimum(tube.half[:at], tube.half[at])
        if said["kind"] == "top":  # what is wider belongs to the sleeves
            slim = np.abs(body.arms[0][0, 0] - body.x) - 0.012 * m
            tube.half[:at + 4] = np.minimum(tube.half[:at + 4], slim * np.abs(np.cos(TURNS)) + tube.half[:at + 4, [AROUND // 4, 3 * AROUND // 4]].max() * np.abs(np.sin(TURNS)))
        self.form(tube, points, 7)
        return tube

    def form(self, tube, points, wide):
        """Room, belts and sizes of a tube around the trunk."""
        given, held = self.said["size"], tube.half.copy()
        close = self.spread(tube, self.said["room"], tube.height).half
        tube.half = held.copy()
        self.spread(tube.span(wide), self.said["room"], tube.height)
        self.gathered(tube, held)
        if given is not None:
            self.fit(tube, tube.height, given, close=close)
        if self.sized:  # the lower of both sides, or a slope would count as wider than it is
            self.least_tube = np.minimum.reduce([tube.reach(points, -0.006, 0.001), tube.reach(points, -0.001, 0.006), held])
            self.slim(tube)

    def slim(self, tube):
        """Give way to the sizes of what comes over it, and be nowhere smaller than what lies under it."""
        m, y, least = self.m, tube.line[:, 1], self.least_tube
        rows_ = [given[given[:, 0].argsort()] for given in ([self.said["size"]] if self.said["size"] is not None else []) + [given for _, given in self.over]]
        for given in rows_[len(rows_) - len(self.over):]:
            past = np.maximum(np.maximum(given[0, 0] - y, y - given[-1, 0]), 0)
            most = [np.interp(y, given[:, 0], some) + SLOPES * past for some in given[:, 1:].T]
            if self.said["size"] is not None:  # its own sizes hold where that one has none, and it narrows from there
                own = rows_[0]
                off = np.maximum(np.maximum(own[0, 0] - y, y - own[-1, 0]), 0)
                for k in range(2):
                    keeps = np.interp(y, own[:, 0], own[:, k + 1]) - SLOPES * off
                    keeps = np.where((off < tube.step) & (past > 2 * tube.step), keeps, np.minimum(keeps, most[k] + (1 - SLOPES) * np.maximum(past - 2 * tube.step, 0)))
                    most[k] = np.where(past > 0, np.fmax(most[k], keeps), most[k])
            tube.scaled(*(np.fmin(some / own, 1) for some, own in zip(most, spans(tube.half))))
        away = np.minimum.reduce([np.maximum(np.maximum(given[0, 0] - y, y - given[-1, 0]), 0) for given in rows_])
        usual = least + self.thick + 1.3 * CLEAR * m
        snug = np.clip((usual - tube.half).max(1) / ((1.3 * CLEAR - SNUG) * m), 0, 1)
        for _ in range(3):
            snug = np.maximum.reduce([snug, np.roll(snug, 1), np.roll(snug, -1)])
        snug = np.convolve(np.pad(snug, 2, "edge"), np.ones(5) / 5, "valid")
        least = least + self.thick + (CLEAR - (CLEAR - SNUG) * snug[:, None]) * m
        tube.half = np.maximum(tube.half, least)
        tube.half = np.maximum(tube.smooth(2).half, least)  # or a ring would show where it begins to be held
        self.snug = y[::-1], away[::-1], snug[::-1]

    def fit(self, tube, where, given, end=np.inf, sleeve=False, close=None):
        """Make a tube as wide as a picture shows, and remember what was asked. Nothing can be measured above the tube or below its end."""
        tube.widest, at, rows_ = tube.ring().max(1), where(given[:, 0]), np.arange(len(tube.line))
        if not sleeve:  # a height above or below the tube is as far from it as it says
            at = at + (np.interp(at, rows_, tube.line[:, 1]) - given[:, 0]) / tube.step
        held = (at >= 0) & (at <= min(end + 0.5, rows_[-1]))
        if held.any():
            tube.size(at[held], *given[held, 1:].T, close=close)
        for row, k, ok in zip(given, at, held):
            self.asked.append((f"sleeve place {row[0]:.4g}" if sleeve else f"{row[0] / self.said['unit']:.4g}", row[1:], tube, k if ok else None))

    def across(self, level, tube, at, under=False):
        """How wide and how deep the cloth is around a place on a line, or nan where it goes on into another piece. What is `under` it counts whole:
        both legs where that place lies between them, and the arms in a cape."""
        i, turn, m, body, sleeve = int(round(at)), TURNS[::2], self.m, self.figure, any(tube is arm for arm, *_ in self.arms)
        ways = np.cos(turn)[:, None] * tube.u[i] + np.sin(turn)[:, None] * tube.v[i]
        if not sleeve:  # level, as a height is read
            ways = unit(ways * (1, 0, 1))
        middle = np.array([np.interp(at, np.arange(len(tube.line)), some) for some in tube.line.T])
        out = np.arange(0, tube.ring()[i].max() + FARTHEST * m, 0.6 * self.grid.grain)
        places = middle + out[:, None, None] * ways
        found = self.grid.at(level, places.reshape(-1, 3)).reshape(len(out), -1)
        if tube in self.legs:  # each leg ends at the plane between them
            found = np.where(np.sign(middle[0] - body.x) * (places[:, :, 0] - body.x) < 0, 1, found)
        last, j = (found > 0).argmax(0), np.arange(len(turn))
        whole = under and not sleeve and tube not in self.legs and (self.said["kind"] == "cape" or found[0, 0] > 0)
        if whole:  # up to the last place inside, no farther out than the cloth
            inside = (found <= 0) & (out[:, None] < tube.ring()[i].max())
            last = np.where(inside.any(0), len(out) - inside[::-1].argmax(0), 0)
        a, b = found[last - 1, j], found[last, j]
        far = np.where(last > 0, out[last - 1] + (out[last] - out[last - 1]) * np.clip(a / np.minimum(a - b, -1e-9), 0, 1), 0 if whole else np.nan)
        if sleeve:  # what goes through the trunk is no outline of a sleeve
            near = self.grid.at(self.around, places.reshape(-1, 3)).reshape(found.shape) < 0.01 * m
            if np.isnan(far).any() or (near & (out[:, None] <= far + self.grid.grain)).any():
                return [np.nan, np.nan]
        elif self.sleeves_at and not whole:
            ends = middle + np.nan_to_num(far)[:, None] * ways
            far[np.min([self.grid.at(some, ends) for some in self.sleeves_at], 0) < np.minimum(self.grid.at(self.around, ends), 0.02 * m)] = np.nan
        return [np.nan if np.isnan(far[np.abs(side) > 0.8]).any() else np.nanmax(far * side) - np.nanmin(far * side) for side in (np.cos(turn), np.sin(turn))]

    def missed(self):
        """What to say about sizes that came out larger or smaller than asked, the worst first, and about those that can't be measured."""
        found, small, lost, grid = {}, {}, [], self.grid
        for called, asked, tube, at in self.asked:
            if called in found or called in small or any(called == one.split(" at ")[-1] for one in lost):
                continue
            spot = np.array([[np.interp(at or 0, np.arange(len(tube.line)), some) for some in tube.line.T]])
            if at is None or not 1 < spot[0, 1] / grid.grain - grid.first[1] < grid.size[1] - 2 or any(grid.at(cap, spot)[0] > 0 for cap in self.caps):
                lost.append(called)
                continue
            got, least = np.array(self.across(self.level, tube, at)), np.array(self.across(self.least(), tube, at, under=True))
            known_ = (asked == asked) & (got == got)
            partly = known_.any() and (known_ != (asked == asked)).any()
            if partly or not known_.any():
                lost.append(f"{('width', 'depth')[int(known_[0])]} at {called}" if partly else called)
            over, less = np.where(known_, got - asked, 0).max(), np.where(known_, asked - got, 0).max()
            held, most = bool((known_ & (least > asked)).any()), max(0.006 * self.m, 0.03 * np.nanmax(asked))
            if less > most:
                size = [" x ".join(f"{some * 100:.3g}" for some in sizes[known_]) for sizes in (got, asked)]
                small[called] = less, f"{('width', 'depth')[int(known_[1])]} " * bool(partly) + f"{size[0]} cm at {called} instead of {size[1]}{self.why_small(tube, at, asked)}"
            if over > (0.003 * self.m if held else most):
                size = [" x ".join(f"{some * 100:.3g}" for some in sizes[known_]) for sizes in (got, asked, least, np.array(self.across(self.every[0], tube, at, under=True)) if held else least)]
                why = f" (smallest fit over what is under it: {size[2]}; bare body: {size[3]})" if held else self.beside_it(tube, at, asked, self.least())
                found[called] = over, f"{('width', 'depth')[int(known_[1])]} " * bool(partly) + f"{size[0]} cm at {called} instead of {size[1]}{why}"
        worst = [text for _, text in sorted(found.values(), reverse=True)]
        said = [f'  Larger than asked in "size": {listed(worst, 3)}.'] if worst else []
        worst = [text for _, text in sorted(small.values(), reverse=True)]
        said += [f'  Smaller than asked in "size": {listed(worst, 3)}.'] if worst else []
        return said + [f'  Not measured in "size": {listed(lost, 6)} (outside the cloth or where sleeve joins trunk).'] * bool(lost)

    def why_small(self, tube, at, asked):
        """What keeps the cloth from being as wide as asked there, if that is known."""
        if tube in self.legs:
            return " (the other leg is in the way)"
        i, half = int(round(at)), asked[0] / 2
        ends = tube.line[i] + np.array([-half, half])[:, None] * tube.u[i]
        if half == half and self.off is not None and (self.grid.at(self.off, ends) > -0.002 * self.m).any():
            return " (an arm is in the way)"
        for name, given in self.over:
            given, y = given[given[:, 0].argsort()], tube.line[i, 1]
            if any(np.interp(y, given[:, 0], some) + max(given[0, 0] - y, y - given[-1, 0], 0) < most for some, most in zip(given[:, 1:].T, asked)):
                return f' (smaller "size" on {name} over it)'
        return ""

    def beside_it(self, tube, at, asked, least):
        """What is under the cloth just above or below a size, and holds it out there too, if nothing at that height itself does."""
        for off in range(1, int(0.04 / STEP) + 1):
            for near in (at - off, at + off):
                if 0 <= near <= len(tube.line) - 1:
                    size, y = np.array(self.across(least, tube, near, under=True)), np.interp(near, np.arange(len(tube.line)), tube.line[:, 1])
                    if (size > asked).any():
                        return f" ({' x '.join(f'{some * 100:.3g}' for some in size[asked == asked])} cm is the smallest fit at {y / self.said['unit']:.3g})"
        return ""

    def miscounted(self):
        """What to say if an opening has no rim around its place, or a rim is around none of them."""
        def apart(some, rim):
            """How far one lies from the other on average, as a share of the larger one."""
            between = gap(some[::len(some) // 100 + 1], rim).min(1).mean(), gap(rim[::len(rim) // 100 + 1], some).min(1).mean()
            return max(between) / max(np.linalg.norm(np.ptp(x, axis=0)) for x in (some, rim))
        names, over = list(self.openings), list(range(len(self.rims)))
        left = list(range(len(names)))
        away = {(i, k): apart(self.openings[names[i]], self.rims[k]) for i in left for k in over}
        for i, k in sorted(away, key=away.get):
            if i in left and k in over and away[i, k] < 0.2:
                left.remove(i)
                over.remove(k)
        return ([f"{self.name} has a hole near {place(self.rims[k].mean(0))}." for k in over]
                + [f"{self.name} has no opening of its own at the {names[i].strip()}, near {place(self.openings[names[i]].mean(0))}." for i in left])

    def fall(self, tube, begin, hem, flare=0.0):
        """Let the cloth hang from `begin` down to the hem, and gather it there in a cuff."""
        said, m = self.said, self.m
        flare = flare if said["flare"] is None else said["flare"]
        if hem < begin:
            held = tube.half.copy()
            tube.drop(tube.height(begin), tube.height(hem) + 4, flare, tube.height(self.figure.hip)).smooth(3)
            if self.sized:
                self.slim(tube)
            if said.get("cuff") and not self.sized_in(hem, hem + said["cuff"]):
                rows_ = np.arange(len(tube.line))
                share = rise(rows_, tube.height(hem + said["cuff"]) - 2.5, tube.height(hem + said["cuff"]) + 0.5)[:, None]
                tube.half = tube.half * (1 - share) + (held - self.room(said["room"]) + self.close) * share
        if said["waves"]:
            count, high = said["waves"]
            begin, end = tube.height(min(begin, hem + 0.2 * m) if hem > begin else begin), tube.height(hem)
            ring = tube.ring()[int(min(end, len(tube.line) - 1))]
            step = np.linalg.norm(np.diff(np.c_[ring * np.cos(TURNS), ring * np.sin(TURNS)], axis=0, append=[[ring[0], 0]]), axis=1)
            high = high or WAVE * step.sum() / count
            share = np.clip((np.arange(len(tube.line)) - begin) / max(end - begin, 1), 0, 1.2)[:, None]
            tube.out += high * share ** 1.4 * waves(count, share, (np.cumsum(step) - step) / step.sum() * 2 * np.pi)
            if tube.asked is not None:  # a size is measured over the waves, whose tips are rounded off later
                ring = tube.ring()
                ring = (np.roll(ring, 1, 1) + 2 * ring + np.roll(ring, -1, 1)) / 4
                tube.scaled(*(np.where(share[:, 0] > 0, 2 - np.ptp(ring * way, 1) / own, 1) for way, own in zip((np.cos(TURNS), np.sin(TURNS)), spans(tube.half))))

    def sleeves(self):
        """The tubes around the arms, and where each ends."""
        given, m, found = self.said["sleeves"], self.m, []
        if not given["to"]:
            return []
        for n, arm in enumerate(self.figure.arms, 1):
            down, on = unit(arm[1] - arm[0]), unit(arm[2] - arm[1])
            past = max(0.03 * m, (given["to"] - 2) * np.linalg.norm(arm[2] - arm[1]))
            tube = Tube([arm[0] - 0.03 * m * down, arm[0] + 0.02 * m * down, *arm[1:], arm[2] + past * on], self.of(n), m)
            at = [np.linalg.norm(tube.line - joint, axis=1).argmin() for joint in arm]

            def where(t, at=at):
                return np.interp(t, [0, 1, 2, 3], [*at, 2 * at[2] - at[1]])
            end = float(where(given["to"]))
            self.limb_form(tube, given, where, end)
            found.append((tube, float(where(0.16)), end))
        return found

    def roofs(self):
        """Where sleeves end that are too short to go around the arm: they would cut into the trunk above the armpit. A place, seen from the front, and the way on. None for others."""
        to, m, found = self.said["sleeves"]["to"], self.m, []
        room = self.room(self.said["sleeves"]["room"])
        for n, arm in enumerate(self.figure.arms, 1):
            spot, way = arm[0] + min(to, 1) * (arm[1] - arm[0]), unit(arm[1] - arm[0])
            in_ = unit(np.array([way[1], -way[0], 0]) * np.sign(arm[0, 0] - self.figure.x))  # across the arm, down and to the trunk
            points = self.of(n) - spot
            far = (points[np.abs(points @ way) < 0.01 * m] @ in_).max(initial=0.04 * m) + room
            pit = self.figure.armpit(arm, self.under)
            low = pit[1] - (self.said["armpit"] or 0) - PIT[1] * self.loose()
            far = max(far, abs(spot[0] - pit[0]) / max(abs(in_[0]), 1e-6))  # or as far as the trunk, which the end of a sleeve on a level arm never meets
            found.append((tuple(spot[:2]), tuple(unit(way[:2]))) if spot[1] + far * in_[1] > low - 0.02 * m else None)
        return found if all(found) else [None] * len(found)

    def limb_form(self, tube, given, where, end):
        """Room, widths, hanging and cuff of a sleeve or a leg."""
        m, rows_ = self.m, np.arange(len(tube.line))
        body = tube.smooth(2).half.copy()
        tube.span(8 if self.said["kind"] == "trousers" else 4)
        self.spread(tube, given["room"], where)
        if given["size"] is not None:
            self.fit(tube, where, given["size"], end, self.said["kind"] == "top")
        if given["hang"] is not None or given["flare"]:
            begin = where(given["hang"] if given["hang"] is not None else 0)
            tube.drop(begin, end + 3, given["flare"])
        tube.smooth(2)
        begin = end - (given["cuff"] or 0) / tube.step
        if given["cuff"] and not (tube.asked is not None and ((tube.asked[0] > begin - 0.2) & (tube.asked[0] < end + 0.5)).any()):
            if given["room"] is None and given["size"] is None:  # what a cuff gathers is fuller right above it
                tube.half += 0.007 * m * (rise(rows_, begin - 22, begin - 5))[:, None]
            share = rise(rows_, begin - 1.6, begin + 0.4)[:, None]
            tube.half = tube.half * (1 - share) + (body + self.close) * share

    def seen_height(self, what, camera, size, pixel):
        """How high a place in a picture is, before there is any cloth to find it on. Seen at an angle it can be lower than where it passes the
        middle of the body, so then this is the lowest it can be."""
        body = self.figure
        middle = np.array([body.x, body.hip, body.middle(body.hip)])
        spot = camera.place(pixel, camera.project(middle[None], size)[0, 2], size)
        way = camera.toward(spot)
        flat = np.hypot(way[0], way[2])
        if flat < 0.5:
            raise Unreadable(f"{what} is viewed from too far above or below to read its height. Use a front, back or side view.")
        return spot[1] + way[1] * ((middle - spot) * way)[[0, 2]].sum() / flat ** 2 - 0.25 * self.m * abs(way[1]) / flat

    def box(self, tubes, low, high):
        """A grid around these tubes, between two heights."""
        ends = []
        for tube, begin, end in tubes:
            some = slice(max(int(begin or 0), 0), int(end) + 3 if end is not None else None)
            out = np.maximum(tube.ring()[some].max(1), tube.widest[some])[:, None] + 0.02 * self.m  # never narrower than the body, whatever is asked
            ends += [tube.line[some] - out, tube.line[some] + out]
        ends = np.concatenate(ends)
        a, b = ends.min(0), ends.max(0)
        a[1], b[1] = max(a[1], low - 0.03 * self.m), min(b[1], high)
        self.measure(a, b)

    def passes(self, points, limb):
        """Which of these points the cloth doesn't cover, but passes: those on the arms, unless a sleeve or a cape lies over them."""
        if self.said["kind"] == "cape":
            return np.zeros(len(points), bool)
        found = limb > 0
        for n, (spot, way) in enumerate(self.sleeve_ends, 1):
            found &= (limb != n) | (self.holes[n - 1].beyond(*points.T[:2]) > 0 if self.holes else (points - spot) @ way > 0)
        return found

    def measure(self, low, high):
        """A grid between two corners, with how far everything under the cloth is, and the arms beside it."""
        self.grid = Grid(low, high, max(self.grain, (np.prod(high - low) / 6e6) ** (1 / 3)))
        self.places = [((np.arange(self.grid.size[k]) + self.grid.first[k]) * self.grid.grain).reshape([-1 if k == i else 1 for i in range(3)]) for k in range(3)]

        def far(solid, limb):
            passed = self.passes(solid.points, limb)
            near = ((solid.points > low - REACH * self.m) & (solid.points < high + REACH * self.m)).all(1)
            return solid.far(self.grid, REACH * self.m, passed) if (passed & near).any() else (solid.far(self.grid, REACH * self.m), None)
        with ThreadPoolExecutor(THREADS) as pool:
            found = list(pool.map(far, [self.figure.skin, *self.under], [self.figure.limb, *(some.limb for some in self.under)]))
        self.skin, *self.below = (under for under, _ in found)
        self.every = [under if beside_ is None else np.minimum(under, beside_) for under, beside_ in found]
        beside_ = [some for _, some in found if some is not None]
        self.off = self.passing = 2 * CLEAR * self.m + 0.3 * self.grid.grain - np.minimum.reduce(beside_) if beside_ else None
        if beside_ and self.sleeve_ends:  # but not where a sleeve ends
            on = np.maximum.reduce([hole.beyond(*self.places[:2]) for hole in self.holes] or [sum((x - at) * w for x, at, w in zip(self.places, spot, way)) for spot, way in self.sleeve_ends])
            self.off = np.minimum(self.off, on - 0.015 * self.m)
        self.level = np.full(self.grid.size, 0.3 * self.m, "f4")

    def add(self, level, melt):
        """Melt in another piece. Only where the two meet at an angle, since melting would swell them where one lies on the other."""
        near = np.flatnonzero(np.abs(self.level - level).ravel() < melt * self.m)
        if len(near):
            a, b = (np.stack([x.ravel()[near] for x in np.gradient(some, self.grid.grain)], 1).astype(float) for some in (self.level, level))
            soft = np.zeros(self.grid.size, "f4")
            soft.ravel()[near] = melt * self.m * np.clip(0.15 + (1 - (unit(a) * unit(b)).sum(1)) / 0.5, 0, 1)
            self.level = melted(self.level, level, np.maximum(blurred(soft, 1), 1e-6))
        else:
            self.level = np.minimum(self.level, level)

    def shoulders(self, room, lower=0.0, wider=0.0):
        """The body's own shape there and at the neck, rounded, dying out below the armpits and down the arms."""
        x, y, _ = self.places
        m, body = self.m, self.figure
        under = np.minimum.reduce([self.skin, *self.below])
        wide = abs(body.arms[0][0, 0] - body.x)
        level = blurred(under, ROUND * m / self.grid.grain)
        level = 2 * level - blurred(level, ROUND * m / self.grid.grain) - room  # blurred once more and turned around, so round forms don't shrink
        past = np.abs(x - body.x) - wide - wider * m
        y = y + np.maximum(past, 0)  # an arm goes down
        # It sinks into the trunk slowly, or an edge would show across chest and back where it comes out.
        self.add(level + FADES / m * np.maximum(body.pit - lower * m - y, 0) ** 2 + 0.12 * m * rise(past, 0.06 * m, 0.14 * m), 0.035)

    def soften(self, wide):
        """Round the cloth off, and more where its pieces meet on the back and the seat."""
        x, y, _ = self.places
        body, m, before = self.figure, self.m, self.level.astype("f4")
        self.level = blurred(before, wide * m / self.grid.grain)
        if self.said["kind"] == "trousers":
            share = rise(y, body.crotch - 0.12 * m, body.crotch - 0.04 * m) * (1 - rise(y, body.hip - 0.02 * m, body.hip + 0.04 * m))
        else:
            out = abs(body.arms[0][0, 0] - body.x)
            share = (1 - rise(np.abs(x - body.x), out - 0.05 * m, out + 0.01 * m)) * rise(y, body.waist, body.waist + 0.06 * m) * (1 - rise(y, body.shoulder, body.shoulder + 0.04 * m))
        self.level += share * (blurred(self.level, 0.022 * m / self.grid.grain) - self.level)
        # That makes round forms smaller, and a waist asked for would not come out. Give them back what they lost, as one broad form.
        self.level += blurred(np.minimum(before - self.level, 0), SPREADS * m / self.grid.grain)

    def hug(self, trunk):
        """Lay the cloth close where a band goes around it. It gets looser from there."""
        x, y, _ = self.places
        belts, soft = self.gathers(), 0.012 * self.m
        if self.tucked:  # the last is where it is tucked in: only well below that edge, or a line would show around the cloth above it
            belts[-1] = belts[-1][0], belts[-1][1] - 0.03 * self.m
        for low, high in belts:
            points = self.of(0)
            wide = np.abs(points[(points[:, 1] > low) & (points[:, 1] < high)][:, 0] - self.figure.x)
            if not len(wide):
                continue
            away = np.maximum(np.maximum(low - y, y - high), 0) + 2 * np.maximum(np.abs(x - self.figure.x) - wide.max() - 0.01 * self.m, 0)  # not around an arm
            under = blurred(np.minimum.reduce([self.skin, *self.below]), 0.008 * self.m / self.grid.grain)
            close = under - self.close - 0.002 * self.m - 0.6 * away
            self.level = both(self.level, close if self.said["size"] is None else np.minimum(close, self.kept_wide(trunk, 0.5) - soft), soft)

    def draw_in(self, trunk, limbs=()):
        """Where sizes hold, take back what rounding and raising the cloth have added to the trunk, but not where a sleeve begins."""
        if self.snug is None:
            return
        y, m = self.places[1], self.m
        least = [np.interp(y, *self.snug[:2]) ** 2]
        if self.said["kind"] == "top":
            pit = min(self.figure.armpit(arm, self.under)[1] for arm in self.figure.arms)
            least.append(np.maximum(y - pit + 0.06 * m, 0) ** 2)
        if len(limbs):
            limbs = np.minimum.reduce(limbs)
            trunk = np.minimum(trunk, limbs)
            if self.said["kind"] == "top":
                least.append(3 * np.maximum(0.05 * m - limbs, 0) ** 2)
        more = np.maximum(trunk - 2 / m * sum(least) - self.level, 0)
        self.level = (self.level + blurred(more.astype("f4"), 0.012 * m / self.grid.grain)).astype("f4")

    def lay(self, line, closed=True):
        """Lay the edge of an opening on what is under it. It touches where that is highest and spans the hollows between, so it stays a calm line.
        The cloth gets looser from there, and toward the ends of a line that isn't closed."""
        m, grid, given = self.m, self.grid, self.said["room"]
        most = (given[:, 1].max() if given is not None and not self.holes else self.room()) + 0.006 * m
        self.least()
        line = even(np.concatenate([line, line[:1]]), 81)[:-1] if closed else even(line, 40)
        deep = np.clip(grid.at(self.uncapped, line), 0, most)
        if not closed:
            deep *= np.sin(np.linspace(0, np.pi, 40)) ** 2
        deep = np.minimum.reduce([np.roll(deep, k) for k in (-1, 0, 1)])
        for _ in range(8):
            deep = (np.roll(deep, 1) + 2 * deep + np.roll(deep, -1)) / 4
        wide = max(0.03 * m, EASES * deep.max())
        rows_ = np.flatnonzero(np.abs(self.level) < 0.02 * m + deep.max())
        places = grid.places(rows_)
        near = ((places > line.min(0) - wide - deep.max()) & (places < line.max(0) + wide + deep.max())).all(1)
        rows_, places = rows_[near], places[near]
        at, far = nearest(places, line, 0.02 * m, wide + most)
        before = self.level.ravel()[rows_]
        # It spans creases, such as the one beside an arm, or they would show as wrinkles.
        form = np.maximum(before, blurred(self.uncapped, 1.7 * ROUND * m / grid.grain).ravel()[rows_] + 0.01 * m * (1 - rise(far, 0, 0.03 * m)))
        self.level = self.level.copy()
        self.level.ravel()[rows_] = np.maximum(before, -both(-(before + deep[at] * (1 - rise(far - deep[at], 0, wide))), -form, 0.004 * m)).astype("f4")

    def keep_off(self):
        """Press the cloth in softly where an arm passes it."""
        if self.off is not None:
            deep = np.minimum(-(self.level if self.around is None else self.around), self.off)
            most = deep.argmax()
            self.pressed = deep.flat[most], self.grid.places(np.array([most]))[0]
            self.level = both(self.level, self.off, 0.012 * self.m)

    def cap(self, level):
        """Where this is above zero there is no cloth to keep clear."""
        self.caps.append(np.broadcast_to(level, self.grid.size))

    def least(self):
        """How far out the cloth has to be everywhere, as a field."""
        if self.needed is not None:
            return self.needed
        need = self.thick + CLEAR * self.m
        if self.snug:
            y, _, snug = self.snug
            need = need - (CLEAR - SNUG) * self.m * np.interp(self.places[1], y, snug)
        found = np.minimum.reduce([self.skin, *self.below])
        # On sharp edges below, such as a hem, the surface rounds off between the points of the grid, so it starts farther out there.
        found = found - need - 0.7 * np.maximum(blurred(found, 1) - found, 0)
        self.uncapped = found
        self.needed = np.maximum(found, np.maximum.reduce(self.caps) - need) if self.caps else found
        return self.needed

    def open_armpits(self):
        """Take away the cloth between arm and trunk that isn't needed there, seen from the front. The two meet at a narrow angle, so the room of both
        would add up and carry the armpit far down, and farther with every layer."""
        if self.holes:  # they are cut out
            self.level = np.minimum(self.level, self.least())
            return
        soft = 0.008
        if self.arch is None:
            self.arch, soft = self.arches(), 0.024  # the edges of what is taken away are rounded once
            for kept in self.kept_open():
                self.arch = np.minimum(self.arch, kept - soft * self.m - 0.3 * self.loose())
        spare = 0.3 * max(self.grid.grain - 0.005 * self.m, 0) * np.clip(1 + self.arch / (0.05 * self.m), 0, 1)  # a coarse grid can't show a narrow angle exactly
        self.level = np.minimum(both(self.level, self.arch, soft * self.m + 0.3 * self.loose()), self.least() - spare).astype("f4")
        # Along the edge of the opening, arm and trunk meet in a crease too sharp for the grid, and it would come out ragged. Fill it a little.
        near = rise(self.arch, -0.03 * self.m, -0.005 * self.m)
        self.level = (self.level - near * np.maximum(self.level - blurred(self.level, EVENED * self.m / self.grid.grain), 0)).astype("f4")

    def kept_open(self):
        """Fields beyond which the opening under an arm may not take the cloth in: a wide trunk or sleeve goes on up to where they meet, and it begins
        below that."""
        if self.said["size"] is not None:
            yield self.kept_wide(self.around, 0.35)
        for (tube, *_), level in zip(self.arms, self.sleeves_at):
            if tube.asked is not None:
                first, last = np.round(tube.asked[0][[0, -1]]).astype(int)
                before, past = (sum((place - spot) * way for place, spot, way in zip(self.places, tube.line[i], tube.along[i])) for i in (first, last))
                yield level + 0.35 * np.maximum(np.maximum(-before, past), 0)

    def loose(self):
        """How much more room trunk or sleeves have than is usual."""
        given = [rows_[:, 1].max() for rows_ in (self.said["room"], self.said["sleeves"]["room"]) if rows_ is not None]
        return max([0, *(room - ROOM["top"] * self.m for room in given)])

    def let_fall(self, trunk, sleeves):
        """Below the armpits, let the cloth on the trunk's side of the opening fall back to the trunk. Wide sleeves are one with it down to their ends, and left a lump there."""
        x, y, _ = self.places
        for side, at, way in self.pits:
            low = 0.08 * self.m + 0.7 * np.clip(y - at[1], -0.1 * self.m, 0) + 3 * np.maximum(y - at[1], 0) + 4 * np.maximum(side * (x - at[0]) * np.cos(way) + (y - at[1]) * np.sin(way), 0) + np.maximum(sleeves, 0)
            fallen = np.minimum(both(self.level, trunk - low, 0.015 * self.m), self.least())
            self.level = np.where(side * (x - self.figure.x) > 0, np.maximum(self.level, fallen), self.level).astype("f4")

    def arches(self):
        """The open angle under each arm, seen from the front, above zero inside it. From the armpit one side runs down to the trunk and one along the arm."""
        m, body = self.m, self.figure
        x, y = self.places[0][:, :, 0], self.places[1][:, :, 0]
        need = np.minimum.reduce([self.skin, *self.below]).min(2) - self.thick - CLEAR * m
        skin_, every = body.skin.outline, CrossSection.batch_boolean([some.outline for some in (body.skin, *self.under)], OpType.Add)
        arch = np.full(need.shape, -REACH * m, "f4")

        def highest(shape, room, side, arm):
            """The highest place of the open angle under the arm, this far from the shape, or None if arm and trunk are too close."""
            shape, low, best = shape.offset(room) if room else shape, min(arm[1, 1], body.pit - 0.12 * m), None
            for past in np.arange(0.6 * abs(arm[0, 0] - body.x), side * (arm[1, 0] - body.x), 0.001 * m):
                at = body.x + side * past
                strip = shape ^ CrossSection.square((1e-4 * m, 2 * m)).translate((at, low))
                if not strip.is_empty() and strip.bounds()[1] > low + 1e-3 * m and (best is None or strip.bounds()[1] > best[1]):
                    best = np.array([at, strip.bounds()[1]])
            return best
        least = self.thick + CLEAR * m
        for arm in body.arms:
            side, room = np.sign(arm[0, 0] - body.x), PIT[0] * m + PIT[1] * self.loose()
            own = highest(skin_, 0, side, arm)
            if own is None:
                continue
            if self.said["armpit"]:
                low, high = 0.0, REACH * m
                for _ in range(12):  # as much room as brings it down to there
                    room = (low + high) / 2
                    found = highest(every, least + room, side, arm)
                    low, high = (room, high) if found is not None and found[1] > own[1] - self.said["armpit"] else (low, room)
                room = max(low, PIT[0] * m)
            edge = 0 if self.said["armpit"] else room
            at = highest(every, least + room, side, arm)
            if at is None:
                continue
            if self.said["armpit"]:
                at[1] -= 0.015 * m  # its thin edge loses that much when it is rounded
            between = np.flatnonzero((side * (x[:, 0] - body.x) > 0.6 * abs(arm[0, 0] - body.x)) & (side * (arm[1, 0] - x[:, 0]) > 0))
            # How the trunk and the arm go on from there, as angles from straight down.
            low = int(np.searchsorted(y[0], at[1] - 0.05 * m))
            free = between[need[between, low] > room]
            to = np.arctan2(np.sort(side * (x[free, 0] - at[0]))[[0, -1]], at[1] - y[0, low]) if len(free) else np.zeros(2)
            one, two = max(to[0], 0), to[1]
            opens = np.array(OPENS) + 5 * self.loose() / m
            opens = opens * np.clip((two - one) / (1.6 * opens.sum()), 0, 1)  # the arm may hang close to the trunk
            one, two, out = one + opens[0], two - opens[1], side * (x - at[0])
            self.pits.append((side, at, (one + two) / 2))
            trunk = out * np.cos(one) + (y - at[1]) * np.sin(one) + edge
            sleeve = -out * np.cos(two) - (y - at[1]) * np.sin(two) + edge
            open_ = -both(-trunk, -sleeve, 0.004 * m)
            if self.said["armpit"]:  # thin cloth from the arm to the trunk, down to there
                way = arm[1] - arm[0]
                on = np.clip((x - arm[0, 0]) / way[0], 0, 1)
                over = (y - arm[0, 1] - on * way[1]) * abs(way[0]) / np.hypot(*way[:2])
                flat = np.maximum(np.maximum(both(open_, at[1] - y, 0.02 * m), over), np.maximum(-side * (x - body.x), side * (x - arm[1, 0])))[:, :, None]
                self.add(np.maximum(flat, np.abs(self.places[2] - (arm[0, 2] + on * way[2])[:, :, None]) - WEB * m), 0.04)
            far = 2.5 / m * np.maximum(np.hypot(out, y - at[1]) - 0.06 * m, 0) ** 2  # there both are as wide as they like
            arch = np.maximum(arch, np.minimum(open_, need) - far)
        return arch[:, :, None]

    def thinned(self, over):
        """The highest values on a grid with fewer points."""
        size = self.grid.coarser().size
        return np.pad(over, [(1, COARSE * n - 1 - k) for n, k in zip(size, over.shape)]).reshape(size[0], COARSE, size[1], COARSE, size[2], COARSE).max((1, 3, 5))

    def lift(self):
        """Where softening sank the cloth into a high point, raise it all around there, so it lies over a chest as one broad form."""
        least = self.least()
        over = self.thinned((np.maximum(self.level - least, 0) * (np.abs(least) < 0.012 * self.m)).astype("f4"))
        wide = LIFTS * self.m / (COARSE * self.grid.grain)  # in points of the coarser grid
        for _ in range(max(round(wide), 1)):
            for axis in range(3):
                over = np.maximum.reduce([over, np.roll(over, 1, axis), np.roll(over, -1, axis)])
        self.level = self.level - finer(blurred(over, wide / 2), COARSE, self.grid.size)

    def swell_over_edges(self):
        """Widen the cloth softly where something under it ends, so that edge doesn't show through as a crease."""
        least, y = self.least(), self.places[1]
        near = np.abs(least) < self.grid.grain
        for points, limb in zip(self.points[1:], self.limb[1:]):
            if (limb == 0).any():
                edge = points[limb == 0][:, 1].min()
                lack = (self.level - least)[near & (np.abs(y - edge) < 0.01 * self.m)]
                if len(lack):
                    self.level = self.level - (max(np.percentile(lack, 97), 0) * np.exp(-((y - edge) / (0.05 * self.m)) ** 2 / 2)).astype("f4")

    def clear(self, *spread_):
        """Keep the cloth off everything under it. What pushes it out is spread around, over fewer and fewer points of the grid, so nothing below shows as a lump."""
        least = self.least()
        near = np.abs(least) < 0.012 * self.m  # deep inside and far outside, a difference means nothing
        for wide in spread_:
            over = (np.maximum(self.level - least, 0) * near).astype("f4")
            far = wide > 2 * COARSE - 1  # then a coarser grid is enough
            if far:
                over, wide = self.thinned(over), wide / COARSE
            for axis in range(3):
                over = np.maximum.reduce([over, np.roll(over, 1, axis), np.roll(over, -1, axis)])
            over = blurred(over, wide)
            self.level = self.level - (finer(over, COARSE, self.grid.size) if far else over)
        if self.off is not None:
            self.level = np.maximum(self.level, self.off)
        self.level = np.minimum(self.level, least)

    @property
    def surface(self):
        return Part(self.name, *skin(self.level.astype("f4").copy(), self.grid.first, self.grid.grain))

    @property
    def mass(self):
        """For what works on hair too."""
        return SimpleNamespace(grid=self.grid, level=self.level, skin=SimpleNamespace(size=0.3 * self.m))


class Armhole:
    """Where a top ends at an arm, seen from the front: straight down from the shoulder, and in a round corner out under the armpit. A sleeve too short
    to go around the arm is a roof over it, up to a line across the arm."""

    def __init__(self, body, arm, under, lower, roof=None):
        m, self.x, self.side = body.scale, body.x, np.sign(arm[0, 0] - body.x)
        self.edge, self.round = abs(arm[0, 0] - body.x) - HOLE[0] * m, HOLE[2] * m
        self.joint, self.roof = arm[0, 1:], roof
        self.low = body.armpit(arm, under)[1] - max(HOLE[1] * m, lower or 0)
        if roof:  # so far below its end that the corner between them isn't too narrow for the cloth
            (a, b), (c, d) = roof
            self.low = min(self.low, b - (self.x + self.side * self.edge - a) * c / d - 0.6 * self.round)

    def past(self, x, y):
        """How far places are out past the line down from the shoulder, or past the end of the roof where that is less."""
        out = self.side * (x - self.x) - self.edge
        if self.roof:
            (a, b), (c, d) = self.roof
            out = np.minimum(out, (x - a) * c + (y - b) * d)
        return out

    def beyond(self, x, y):
        """How far places on an arm are out of the cloth: above zero outside it, or below the armhole."""
        out = np.maximum(self.side * (x - self.x) - self.edge, self.low - y)
        return np.minimum(out, self.past(x, y)) if self.roof else out

    def within(self, x, y):
        """How far places are inside it, but for its round corner."""
        return np.minimum(self.past(x, y), y - self.low)

    def over(self, places, m):
        """How far these places are past where a strap beside it begins."""
        return self.past(places[..., 0], places[..., 1]) + STRAP * m

    def kept(self, places, m):
        """The same places, moved in to there."""
        out = self.side * (places[:, 0] - self.x) - self.edge + STRAP * m
        moved = np.column_stack([places[:, 0] - self.side * (out + both(-out, 0 * out, 0.02 * m)), places[:, 1:]])
        if self.roof:
            up = np.maximum(self.over(places, m), 0)[:, None] * (*self.roof[1], 0)
            moved = np.where((self.over(places, m) < out)[:, None], places - up, moved)
        return moved

    def around(self, cloth):
        """Places around it on the finished cloth: the first and the last of it that is seen along its outline."""
        x, y, z = cloth.places
        some = (np.abs(self.within(x, y)) < 0.6 * cloth.grid.grain)[:, :, 0]
        solid = cloth.level[some] < 0
        rows_ = np.argwhere(some)[solid.any(1)]
        solid = solid[solid.any(1)]
        return np.concatenate([np.column_stack([x.ravel()[rows_[:, 0]], y.ravel()[rows_[:, 1]], z.ravel()[at]]) for at in (solid.argmax(1), solid.shape[1] - 1 - solid[:, ::-1].argmax(1))])

    def strap(self, cloth):
        """Its edge over the shoulder, from in front to behind."""
        turn = np.radians(np.linspace(-90, 90, 60))
        ways = np.stack([0 * turn, np.cos(turn), -np.sin(turn)], 1)
        reach = np.arange(0, 0.15, 0.002)[:, None, None] * cloth.m
        spots = (self.x + self.side * self.edge, *self.joint) + reach * ways
        found = cloth.grid.at(cloth.level, spots.reshape(-1, 3)).reshape(len(reach), -1) > 0
        return spots[np.where(found.any(0), found.argmax(0), 0), np.arange(len(turn))][found.any(0) & ~found[0] & (self.roof is None)]

    @property
    def cut(self):
        d, far = np.linspace(-1, 1, 33) * self.round, 40 * self.round
        near = (self.round - np.abs(d)) ** 2 / (4 * self.round)
        line = np.column_stack([near + np.maximum(d, 0), near + np.maximum(-d, 0)])
        line = np.concatenate([[[0, far]], line, [[far, 0], [far, far]]]) + (self.edge, self.low)
        line[:, 0] = self.x + self.side * line[:, 0]
        shape = CrossSection([line], FillRule.EvenOdd)
        if self.roof:
            spot, way = (np.array(some) for some in self.roof)
            wide, corner = 2 * far * np.array([-way[1], way[0]]), 0.3 * self.round
            shape ^= CrossSection([np.array([spot - wide, spot + wide, spot + wide + 4 * far * way, spot - wide + 4 * far * way])], FillRule.NonZero)
            shape = shape.offset(-corner, JoinType.Round, 2, 64).offset(corner, JoinType.Round, 2, 64)
        return Manifold.extrude(shape, 2 * far).translate((0, 0, -far))


def waves(count, share, turn):
    """Folds around a hem, for every share of the way down and at every place around it: uneven in width and height, and wandering a little."""
    each = count * (turn + 0.13 * np.sin(2 * turn + 1) + 0.07 * np.sin(3 * turn + 2.2) + 0.12 * share)
    close = 1 + 0.26 * np.cos(2 * turn + 1) + 0.21 * np.cos(3 * turn + 2.2)  # where they are closer together they are lower
    high = 1 + 0.25 * np.sin(2.3 * np.sin(turn + 0.7) + 5 * np.sin(turn - 0.4))
    return (np.cos(each) + 0.22 * np.cos(2 * each)) * high / close


# Openings

class Openings:
    """The edge around the neck, at every direction around it and at steps along the cloth, away from the neck."""
    STEPS = np.arange(-0.06, 0.1601, 0.005)
    most = np.full(AROUND, np.inf)  # how far from the neck an edge can lie in every direction

    def __init__(self, cloth, spots=()):
        body, m, grid, level = cloth.figure, cloth.m, cloth.grid, cloth.level
        self.middle, self.m = body.neck, m
        if len(spots):  # as far as a drawn edge goes
            self.STEPS = np.arange(-0.06, max(0.16, 1.1 * np.linalg.norm(spots - body.neck, axis=1).max() / m) + 0.0001, 0.005)
        turn = np.linspace(-np.pi, np.pi, AROUND, endpoint=False)
        slant = -np.cos(turn) * (0.4 + 0.3 * np.cos(turn))  # the edge of the neck is lower in front, and nearly level behind
        ways = unit(np.stack([np.sin(turn), slant, np.cos(turn)], 1))
        reach = np.arange(0, 0.2 * m, 0.002 * m)
        found = grid.at(level, (body.neck + reach[:, None, None] * ways).reshape(-1, 3)).reshape(len(reach), -1)
        first = (found > 0).argmax(0)
        spots = body.neck + reach[first][:, None] * ways
        self.turn, rings = turn, {}
        for way in (1, -1):
            now = self.on(cloth, spots)
            for step in self.STEPS[self.STEPS >= 0] if way > 0 else -self.STEPS[self.STEPS < 0][::-1]:
                rings[round(way * step, 4)] = now
                out = grid.out(level, now)
                flat = unit((now - body.neck) * (1, 0, 1))
                along = unit(np.cross(np.cross(out, flat - (0, 1.0, 0) if way > 0 else np.array([0, 1.0, 0])), out))  # a neck can lean forward
                now = self.on(cloth, now + along * 0.005 * m)
                for _ in range(3):
                    now = (np.roll(now, 1, 0) + 2 * now + np.roll(now, -1, 0)) / 4
                now = self.on(cloth, now)
        self.rings = np.stack([rings[k] for k in sorted(rings)])

    @staticmethod
    def on(cloth, spots):
        for _ in range(3):
            spots = spots - cloth.grid.out(cloth.level, spots) * cloth.grid.at(cloth.level, spots)[:, None]
        return spots

    def ring(self, away, rows_=slice(None)):
        """The edge this far from the neck, one distance for all directions or one for each."""
        away = np.broadcast_to(np.asarray(away, float) / self.m, self.turn.shape)[rows_]
        at = np.clip((away - self.STEPS[0]) / 0.005, 0, len(self.STEPS) - 1.001)
        i, t = at.astype(int), (at % 1)[:, None]
        rows_ = np.arange(AROUND)[rows_]
        return self.rings[i, rows_] * (1 - t) + self.rings[i + 1, rows_] * t

    def at(self, turn, away):
        """Places in these directions, this far from the neck."""
        i = np.clip((away / self.m - self.STEPS[0]) / 0.005, 0, len(self.STEPS) - 1.001)
        k = (turn - self.turn[0]) / (2 * np.pi) * AROUND % AROUND
        t, w = (i % 1)[:, None], (k % 1)[:, None]
        i, k, k2 = i.astype(int), k.astype(int) % AROUND, (k.astype(int) + 1) % AROUND
        return (self.rings[i, k] * (1 - w) + self.rings[i, k2] * w) * (1 - t) + (self.rings[i + 1, k] * (1 - w) + self.rings[i + 1, k2] * w) * t

    def find(self, spots):
        """In which direction and how far from the neck these places are."""
        near = np.array([np.linalg.norm(self.rings - spot, axis=2).argmin() for spot in spots])
        turn, away, by = self.turn[near % AROUND].copy(), self.STEPS[near // AROUND] * self.m, (0.02, 0.002 * self.m)
        for _ in range(8):
            here = self.at(turn, away)
            a, b, lack = (self.at(turn + by[0], away) - here) / by[0], (self.at(turn, away + by[1]) - here) / by[1], spots - here
            aa, bb, ab, al, bl = ((p * q).sum(1) for p, q in ((a, a), (b, b), (a, b), (a, lack), (b, lack)))
            whole_ = np.maximum(aa * bb - ab * ab, 1e-12)
            turn, away = turn + np.clip((al * bb - bl * ab) / whole_, -0.1, 0.1), away + np.clip((bl * aa - al * ab) / whole_, -0.01 * self.m, 0.01 * self.m)
        return turn, away

    def along(self, cloth, spots, count=160):
        """A calm closed line through places on the cloth that stays on the cloth between them, where it leaves room for straps, and whether it had to move for them.
        Between two places in front, or two behind, it runs as it is seen from there. Over the shoulders the straight way would go through the body, so there
        it is drawn on a flat map around the neck."""
        turn, away = self.find(spots)
        far, rows_ = away + 0.1 * self.m, np.arange(count)
        flat, seen_ = np.column_stack([far * np.sin(turn), far * np.cos(turn), 0 * far]), even_loop(spots, count=count)
        drawn = even_loop(flat, count=count)
        near = gap(flat, drawn).argmin(1)
        off = np.column_stack([np.interp(rows_, near, lack, period=count) for lack in (spots - self.at(turn, away)).T])
        line = self.at(np.arctan2(drawn[:, 0], drawn[:, 1]), np.hypot(drawn[:, 0], drawn[:, 1]) - 0.1 * self.m) + off
        # The same stretch of both lines lies between the same two places.
        on = np.interp(rows_, np.r_[near, count], np.r_[gap(spots, seen_).argmin(1), count])
        seen_ = np.column_stack([np.interp(on, rows_, some, period=count) for some in seen_.T])
        faces = np.rint(cloth.grid.out(cloth.level, spots)[:, 2] * 1.6).clip(-1, 1)  # 1 for places seen from the front, -1 from the back
        side = np.where(faces == np.roll(faces, -1), faces, 0)[np.searchsorted(near, rows_, "right") - 1]
        deep = np.arange(0.3, -0.05, -0.003) * self.m
        places = np.stack(np.broadcast_arrays(seen_[:, 0], seen_[:, 1], self.middle[2] + side * deep[:, None]), 2)
        found = cloth.grid.at(cloth.level, places.reshape(-1, 3)).reshape(len(deep), count) < 0
        side *= found.any(0)
        line = self.on(cloth, np.where(side[:, None] != 0, places[found.argmax(0), rows_], line))
        turn, away = self.find(line)
        most = np.interp(turn, self.turn, np.minimum(self.most, 9), period=2 * np.pi)
        moved = away > most
        line = np.where(moved[:, None], self.at(turn, most), line)
        for some, wide, rounds in ((side != np.roll(side, 1), 9, 4), (moved, 25, 12)):
            share = np.convolve(np.tile(some, 3), np.ones(wide), "same")[count:2 * count, None] > 0
            for _ in range(rounds):
                line = np.where(share, (np.roll(line, 1, 0) + 2 * line + np.roll(line, -1, 0)) / 4, line)
        return line, bool(moved.any())

    def leave_straps(self, holes):
        """Let no edge come so close to an armhole that no strap stays over the shoulder."""
        over = np.maximum.reduce([hole.over(self.rings, self.m) for hole in holes])
        k = np.maximum((over > 0).argmax(0), 1)
        a, b = over[k - 1, np.arange(AROUND)], over[k, np.arange(AROUND)]
        self.most = np.where((over > 0).any(0), self.STEPS[k - 1] + 0.005 * np.clip(-a / np.maximum(b - a, 1e-9), 0, 1), np.inf) * self.m

    def closed(self, spots, where):
        """A line around the front, led on around the back of the neck."""
        turn = np.arctan2(spots[:, 0] - self.middle[0], spots[:, 2] - self.middle[2])
        front = np.abs(turn).argmin()
        turn = (turn := np.unwrap(turn)) - 2 * np.pi * np.round(turn[front] / (2 * np.pi))  # counted from the front, so two ends that meet behind stay apart
        if turn[0] > turn[-1]:
            spots, turn = spots[::-1], turn[::-1]
        if np.linalg.norm(spots[0] - spots[-1]) < 0.001 * self.m:  # it goes all around
            return spots[:-1]
        if turn[0] > -0.2 or turn[-1] < 0.2 or np.ptp(turn) > 2 * np.pi + 0.2:  # or it runs across the back
            raise Unreadable(f'{where} must run across the front of the neck from side to side, or start at x = 0 with "mirror": true.')
        away = []
        for spot, at in ((spots[-1], turn[-1]), (spots[0], turn[0])):
            row = np.abs(self.turn - at).argmin()
            away.append(self.STEPS[np.linalg.norm(self.rings[:, row] - spot, axis=1).argmin()] * self.m)
        room = 0.35
        behind = np.flatnonzero((self.turn > turn[-1] + room) | (self.turn < turn[0] - room))
        behind = behind[np.argsort(self.turn[behind] % (2 * np.pi))]
        share = np.linspace(0, 1, len(behind))
        # Around the back it draws in to the neck: softly from both ends, or it would have a notch there, and only halfway, or it would rise to a peak.
        near = rise(share, 0, 0.45) * (1 - rise(share, 0.55, 1))
        close = np.interp(share, [0, 1], away) * (1 - near) + max(min(RIM * self.m, *away), 0.5 * min(away)) * near
        full = np.zeros(AROUND)
        full[behind] = np.minimum(close, self.most[behind])
        back = self.ring(full, behind)[::4]
        return np.concatenate([spots, back])


def neck_edge(cloth, openings, eyes):
    """Places around the neck opening, on the cloth as it is now, with a strap left over each shoulder."""
    said, body, m, kind, neck = cloth.said, cloth.figure, cloth.m, cloth.said["kind"], cloth.said["neck"]
    cloth.strap, told = "", f'  "neck" was kept {length(STRAP * m, 2)} from the armholes to leave cloth on the shoulders.'
    if cloth.holes:
        openings.leave_straps(cloth.holes)
    if isinstance(neck, dict):
        spots = eyes.land(neck["places"], [cloth.surface], cloth.name)
        if neck["mirror"]:
            spots = mirrored(spots, f'{cloth.name}: "neck"', body.x, m)
        loop = openings.closed(spots, f'{cloth.name}: "neck"')
        if any(s["over"] for s in said["front"]):  # fronts that cross meet in a corner of it
            for hole in cloth.holes:
                if (hole.over(loop, m) > 0).any():
                    loop, cloth.strap = openings.on(cloth, hole.kept(loop, m)), told
            return loop
        loop, moved = openings.along(cloth, loop)
        cloth.strap = told * moved
        return openings.on(cloth, loop)
    away = (0.0 if kind == "top" else 0.012) * m + RIM * m if neck is None else neck
    loop = openings.ring(away)
    if np.linalg.norm(loop - loop.mean(0), axis=1).min() < 0.01 * m:
        raise Unreadable(f'{cloth.name} stands too far off the neck to open there. Use less "room" or "thick", or draw "neck" as a path.')

    def calm(away):  # one calm curve, whatever the neck is like
        loop = openings.ring(away)
        for _ in range(2):
            loop = openings.on(cloth, np.fft.irfft(np.fft.rfft(loop, axis=0)[:4], AROUND, 0))
        return loop

    def past(loop):
        return np.maximum.reduce([hole.over(loop, m) for hole in cloth.holes]) > 0 if cloth.holes else np.zeros(len(loop), bool)
    loop = calm(away)
    if past(loop).any():
        off = past(loop) | (openings.most < away)
        loop[off] = openings.ring(np.minimum(openings.most, away))[off]
        for _ in range(12):
            loop = (np.roll(loop, 1, 0) + 2 * loop + np.roll(loop, -1, 0)) / 4
        loop = openings.on(cloth, loop)
        if neck is not None:
            fits = [some for some in np.arange(-0.05, neck, 0.005) if not past(calm(some)).any()]
            cloth.strap = told + (f' Widest "neck" that fits: {fits[-1] / said["unit"]:.2g}.' if fits else "")
    return loop[::4] if not cloth.strap else loop[::2]


def loop_cut(loop, inner, cloth):
    """Everything seen through a loop from a place inside: it cuts one clean edge, square through the cloth, whatever way that runs."""
    m, count = cloth.m, len(loop)
    square = cloth.grid.out(cloth.level, loop)
    for _ in range(24):
        square = unit(np.roll(square, 1, 0) + 2 * square + np.roll(square, -1, 0))
    rings = [loop - 0.012 * m * square, loop + 0.012 * m * square]
    rings.append(rings[1] + unit(rings[1] - inner) * 0.5 * m)
    tip = rings[2].mean(0) + unit(loop.mean(0) - inner) * 0.4 * m
    a, b = np.arange(count) + 1, np.roll(np.arange(count), -1) + 1
    faces = [np.stack([0 * a, a, b], 1), np.stack([0 * a + 3 * count + 1, b + 2 * count, a + 2 * count], 1)]
    for k in (0, count):
        faces += [np.stack([a + k, a + k + count, b + k + count], 1), np.stack([a + k, b + k + count, b + k], 1)]
    faces, points = np.concatenate(faces), np.concatenate([[inner], *rings, [tip]])
    for way in (1, -1):
        clay = Manifold(Mesh(points.astype("f4"), faces[:, ::way].astype("u4", order="C")))
        if clay.volume() > 0:
            return clay
    raise Unreadable("Use fewer places around the opening: its path is too twisted to cut.")


def even_loop(spots, corner=None, count=320):
    """A closed smooth line through these places, with a corner at one of them if wanted."""
    if corner is not None:
        spots = np.roll(spots, -corner, 0)
    # Where another stretch of it is close, as in a slit, it must not swing out, or the two would cross.
    on, apart = np.r_[0, np.cumsum(np.linalg.norm(np.roll(spots, -1, 0) - spots, axis=1))], gap(spots, spots)
    along = np.abs(on[:-1] - on[:-1, None])
    calm = np.where(np.minimum(along, on[-1] - along) > 1.3 * apart + 1e-9, apart, np.inf).min(1)
    if corner is not None:
        return even(curve(np.concatenate([spots, spots[:1]]), np.linalg.norm(np.diff(spots, axis=0), axis=1).sum() / 800, np.r_[calm, calm[:1]]), count + 1)[:-1]
    around, calm = np.concatenate([spots[-3:], spots, spots[:3]]), np.r_[calm[-3:], calm, calm[:3]]
    steps = np.r_[True, np.linalg.norm(np.diff(around, axis=0), axis=1) > 1e-6]
    line = curve(around[steps], np.linalg.norm(np.diff(spots, axis=0), axis=1).sum() / 800, calm[steps])
    first, last = (np.linalg.norm(line - spot, axis=1) for spot in (spots[0], spots[-1]))
    half = len(line) // 2
    a, b = first[:half].argmin(), half + np.linalg.norm(line[half:] - spots[0], axis=1).argmin()
    return even(line[a:b + 1], count + 1)[:-1]


def slab(low, high, m):
    """Everything between two heights."""
    return Manifold.cube((9 * m, high - low, 9 * m), True).translate((0, (low + high) / 2, 0))


def end_cut(tube, at, wide, long):
    """What cuts a sleeve off square to its line, the frame it stands on, and how wide it is."""
    i = int(np.clip(round(at), 0, len(tube.line) - 1))
    way, spot = tube.along[i], tube.line[i]
    out = float(tube.ring()[i].max()) + wide
    u = unit(np.cross([0, 1.0, 0] if abs(way[1]) < 0.9 else [1.0, 0, 0], way))
    frame = np.column_stack([u, np.cross(way, u), way, spot])
    return Manifold.cylinder(long, out, out, 64).transform(frame), frame, out


def turns(line):
    """Twice the area a flat line goes around: above zero if it goes counterclockwise."""
    return (line[:, 0] * np.roll(line[:, 1], -1) - np.roll(line[:, 0], -1) * line[:, 1]).sum()


def from_front(line, z, m):
    """A flat shape as seen from the front, going straight back to z."""
    return Manifold.extrude(CrossSection([line if turns(line) > 0 else line[::-1]]), 2 * m).translate((0, 0, z))


# Folds and fronts

def swell(cloth, folds):
    """Large folds along drawn paths. Each grows out of the cloth, has a soft valley beside it, and runs out through a hem that it reaches."""
    grid, m = cloth.grid, cloth.m
    rows_ = np.flatnonzero(np.abs(cloth.level) < 0.06 * m)
    places = grid.places(rows_)
    ridge, valley = np.zeros(len(rows_)), np.zeros(len(rows_))
    for s in folds:
        for n, (a, b) in enumerate(zip(s["spots"], s["spots"][1:]), 1):
            far = np.linalg.norm(b - a)
            if grid.at(cloth.level, a + np.linspace(0.1, 0.9, 17)[:, None] * (b - a)).max() > np.clip(0.2 * far, 0.015 * m, 0.025 * m):
                raise Unreadable(f"{s['name']} jumps through the air from place {n} at {place(a)} to place {n + 1} at {place(b)}. Add a place between them, or check their signs: +X is the model's own left, also seen from the back.")
        path = on_mass(s["name"], s["spots"], cloth.mass)
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        runs = [any(abs((spot - at) @ way) < 0.045 * m and np.linalg.norm(spot - at) < 0.8 * m for at, way in cloth.ends) for spot in (path[0], path[-1])]
        wide = s["wide"] if s["wide"] is not None else np.array([0.65, 1.35] if runs[1] and not runs[0] else [1.35, 0.65] if runs[0] and not runs[1] else [1, 1]) * WIDE * m
        if s["wide"] is None:
            wide = wide * min(1, 0.45 * long / wide.mean())
        high = s["high"] or FULL * wide.mean()
        room = 1.1 * wide.max()
        some = np.flatnonzero(((places > path.min(0) - room) & (places < path.max(0) + room)).all(1))
        some = some[np.concatenate([gap(few, path).min(1) for few in np.array_split(places[some], len(places[some]) // 50000 + 1)]) < room]
        on, across, _ = beside(places[some], path, grid.out(cloth.level, path))
        t = np.clip(on, 0, 1)
        grown = np.ones(len(t))
        for run, way in zip(runs, (t, 1 - t)):
            if not run:
                grown = grown * rise(way, -0.03, 0.75 if any(runs) else 0.42)
        # Cloth hangs over: the side below is steeper.
        right = np.cross(unit(np.gradient(path, axis=0)), grid.out(cloth.level, path))[:, 1]
        below = np.clip(-np.sign(across) * right[np.rint(t * (len(path) - 1)).astype(int)], 0, 1)
        half = (wide[0] + (wide[1] - wide[0]) * t) / 2 * (1 - 0.3 * below)
        past = np.where((on < 0) & (not runs[0]) | (on > 1) & (not runs[1]), np.abs(on - t) * long, 0)
        r = np.hypot(across, past) / half
        ridge[some] = np.maximum(ridge[some], high * grown * np.exp(-2.2 * r * r))
        valley[some] = np.maximum(valley[some], VALLEY * high * grown * np.exp(-((r - 1.25) / 0.45) ** 2))
    up = np.zeros(grid.size, "f4")
    up.ravel()[rows_] = ridge - valley * np.exp(-ridge / (0.15 * WIDE * FULL * m))
    cloth.level = cloth.level - blurred(up, 0.006 * m / grid.grain)


def seam(cloth):
    """A groove along the line where the sleeves are set in, with the cloth raised on both sides of it: a step alone would only show on the side
    that is turned away from the light."""
    m = cloth.m
    x, y, _ = cloth.places
    for arm, way in zip(cloth.figure.arms, (1, -1)):
        side = np.sign(arm[0, 0] - cloth.figure.x) or way
        past = (side * (x - arm[0, 0]) + 0.006 * m - 0.15 * (y - arm[0, 1])) / np.hypot(1, 0.15)
        away = np.abs(past)
        cloth.level = cloth.level - SEAM * m * rise(away, 0, 0.014 * m) * (1 - rise(away, 0.016 * m, 0.06 * m)) * rise(y, cloth.figure.pit - 0.05 * m, cloth.figure.pit + 0.02 * m)


def fronts(cloth, loop, low):
    """Where a front crosses over or stands open: what stands higher there, the region where it does, and what is cut away."""
    m, grid, body = cloth.m, cloth.grid, cloth.figure
    up, over, z = np.zeros(grid.size, "f4"), [], body.middle(body.pit)
    for s in cloth.said["front"]:
        line = s["spots"][:, :2]
        first, last = line[0, 1], line[-1, 1]
        if first < last:
            line, first, last = line[::-1], last, first
        line = curve(np.c_[line, np.zeros(len(line))], 0.002 * m)[:, :2]
        top_, bottom = (loop is None or polygon_holds(loop[:, :2] - line[0]) or np.linalg.norm(loop[:, :2] - line[0], axis=1).min() < 0.03 * m), last < low(line[-1]) + 0.03 * m
        begin = [line[0] + unit(line[0] - line[min(4, len(line) - 1)]) * 0.15 * m]
        if top_ and loop is not None and s["over"]:  # into the opening, or a strip of what lies under it would show beside the neck
            neck = loop[:, :2]
            heart, edge = neck.mean(0), neck[np.linalg.norm(neck - line[0], axis=1).argmin()]
            begin = [heart + (0, 0.3 * m), heart] + [edge + 0.005 * m * unit(heart - edge)] * (not polygon_holds(neck - line[0]))
        line = np.concatenate([begin] * int(top_) + [line] + [[line[-1] + unit(line[-1] - line[-5 if len(line) > 4 else 0]) * 0.1 * m]] * int(bottom))
        if s["over"] is None:
            upper_ = "waist" if loop is None else "neck"
            if loop is None:
                top_ = line[0, 1] > cloth.openings["waist"][:, 1].min()
            ends = [name for name in cloth.openings if set([upper_] * bool(top_) + ["hem"] * bool(bottom)) & set(name.split(" and "))]
            if ends:  # it is one with these openings
                half = curve(s["spots"], 0.002 * m)
                cloth.openings[" and ".join(ends)] = np.concatenate([*(cloth.openings.pop(name) for name in ends), half, half * FLIP + (2 * body.x, 0, 0)])
            else:
                cloth.openings["front" + " " * len(cloth.openings)] = s["spots"]
            cloth.cuts.append(from_front(np.concatenate([line, line[::-1] * (-1, 1) + (2 * body.x, 0)]), z, m))
            continue
        side = 1 if s["over"] == "left" else -1
        x, y, deep = cloth.places
        flat = np.stack(np.broadcast_arrays(x, y), -1).reshape(-1, 2)
        away = np.concatenate([gap(some, line).min(1) for some in np.array_split(flat, len(flat) // 20000 + 1)]).reshape(grid.size[0], grid.size[1], 1)

        ends = (1 if top_ else rise(-y, -first, 0.015 * m - first)) * (1 if bottom else rise(y, last, last + 0.015 * m))
        up = np.maximum(up, (cloth.thick + LAP * m) * (1 - rise(away, 0.035 * m, 0.14 * m)) * rise(deep, z, z + 0.05 * m) * ends)
        over.append(from_front(np.concatenate([line, line[::-1] + (side * 1.5 * m, 0)]), z, m) ^ slab(-9 * m if bottom else last - 0.003 * m, 9 * m if top_ else first + 0.003 * m, m))
    return up, over


def whole(level, cloth):
    clay = Manifold(Mesh(*(a.astype(kind, order="C") for a, kind in zip(skin(level.astype("f4").copy(), cloth.grid.first, cloth.grid.grain), ("f4", "u4")))))
    if clay.status() != Error.NoError or not clay.volume() > 0:
        raise Unreadable(f"Check {cloth.name}'s heights and the joints: the garment came out empty.")
    return clay


def severed(cloth, sleeves, trunk):
    """What belongs to the sleeves rather than to the trunk: once for the cloth, and once, larger by its thickness, for the hollow inside."""
    off, need = np.minimum(0.6 * (trunk - sleeves), trunk), cloth.least()  # above zero outside the trunk and nearer to a sleeve
    if cloth.passing is not None:
        off = np.maximum(off, cloth.passing)
    rows_ = np.flatnonzero((need < 0) & (off > need))
    rows_ = rows_[cloth.figure.nearest_limb(cloth.grid.places(rows_)) == 0]
    off.ravel()[rows_] = need.ravel()[rows_]  # what lies under the trunk stays covered
    for _, *end in cloth.ended:
        keep_apart(cloth, off, *end)
    arm = -np.inf if cloth.passing is None else cloth.passing  # no cloth goes through an arm that comes out there
    # Not on the trunk's own two sides, where two surfaces in one place would cross.
    return 0.25 * cloth.thick - np.maximum(off, arm), np.maximum(-0.6 * cloth.thick - off, arm + 0.6 * cloth.thick)


def keep_apart(cloth, off, frame, wide):
    """Beyond its end, only the piece of cloth that hangs on the sleeve itself belongs to it. Everything else there stays with the trunk."""
    grid, level, off = cloth.grid, cloth.level.ravel(), off.ravel()
    steps = np.stack(np.meshgrid(*[[-1, 0, 1]] * 3, indexing="ij"), -1).reshape(-1, 3) @ [grid.size[1] * grid.size[2], grid.size[2], 1]
    rows_ = np.flatnonzero((level < 2 * grid.grain) & (off > -cloth.thick))
    places = (grid.places(rows_) - frame[:, 3]) @ frame[:, :3]
    near = (np.hypot(*places.T[:2]) < wide + grid.grain) & (places[:, 2] >= -grid.grain)
    rows_, places = rows_[near], places[near]
    solid = np.flatnonzero((level[rows_] < 0) & (off[rows_] > 0) & (places[:, 2] >= 0))
    if not len(solid):
        return
    number = np.full(level.size, -1)
    number[rows_[solid]] = np.arange(len(solid))
    pairs = np.concatenate([np.column_stack([np.arange(len(solid)), number[rows_[solid] + step]]) for step in steps[14:]])
    group = joined(len(solid), pairs[pairs[:, 1] >= 0])
    own = rows_[solid[group == group[(places[solid] ** 2).sum(1).argmin()]]]
    stays = np.setdiff1d(rows_, (own[:, None] + steps).ravel())
    off[stays] = np.minimum(off[stays], level[stays] - 1.5 * grid.grain)


def end_off(outer, inner, cloth, of_sleeves):
    """Cut the sleeves off at their ends. The hollow inside opens only through the outline that goes around the sleeve's own line. Everywhere else it stops
    a cloth's thickness earlier, so whatever else the cut goes through is closed, and no hole can stay."""
    thick, past = cloth.thick, 0.0005 * cloth.m
    for end, frame, _ in cloth.ended:
        spot, back = frame[:, 3], frame[:, :3].T
        cuts = inner.transform(np.column_stack([back, -back @ spot])).slice(0).to_polygons()
        own = max((CrossSection([c if turns(c) > 0 else c[::-1]]) for c in cuts), key=lambda c: (c ^ CrossSection.circle(0.03 * cloth.m)).area(), default=CrossSection())
        mouth = Manifold.extrude(own.offset(0.4 * thick, JoinType.Round), 2 * thick + past).translate((0, 0, -2 * thick)).transform(frame)
        way = frame[:, 2]
        outer = outer - (end ^ of_sleeves[0])
        inner = inner - ((end.translate(tuple(-thick * way)) - mouth) ^ of_sleeves[1])
    return outer, inner


def shell(cloth, up, over, of_sleeves=None):
    """The garment as a closed thin sheet, and as if it were filled."""
    with ThreadPoolExecutor(THREADS) as pool:
        outer, inner, *more = pool.map(lambda level: whole(level, cloth), [cloth.level, cloth.level + cloth.thick, *(of_sleeves or ())] + [cloth.level - up] * bool(over))
    if over:
        outer += more[-1] ^ Manifold.batch_boolean(over, OpType.Add)
    if of_sleeves:
        outer, inner = end_off(outer, inner, cloth, more[:2])
    cut = Manifold.batch_boolean(cloth.cuts, OpType.Add) if cloth.cuts else Manifold()
    filled = max((outer - cut).decompose(), key=lambda s: s.volume(), default=Manifold())
    if cloth.between:
        filled, inner = filled - cloth.between[0], inner - cloth.between[1]
    inner = inner.as_original()
    sheet_ = max((filled - inner).decompose(), key=lambda s: s.volume(), default=Manifold())
    if sheet_.is_empty():
        raise Unreadable(f"Check {cloth.name}'s heights (hem must be below the neck or waist): nothing was left after cutting its openings.")
    cloth.rims = rims(sheet_, inner)
    return tidy(cloth.name, sheet_, cloth.m), filled


def rims(sheet_, inner):
    """Places around every opening of a sheet: where its inside, which comes from `inner`, ends."""
    mesh = sheet_.to_mesh()
    faces, points = mesh.tri_verts.astype(np.int64), mesh.vert_properties[:, :3].astype(float)
    same = np.arange(len(points))
    same[mesh.merge_from_vert] = mesh.merge_to_vert
    runs = np.asarray(mesh.run_index) // 3
    from_ = np.repeat(mesh.run_original_id, np.diff(runs)) == inner.original_id()
    edges = same[np.stack([faces[from_], np.roll(faces[from_], -1, 1)], 2).reshape(-1, 2)]
    keys, back = edges @ [len(points), 1], edges @ [1, len(points)]
    edges = edges[~np.isin(keys, back)]
    if not len(edges):
        return []
    group = joined(len(points), edges)[edges[:, 0]]
    return [points[np.unique(edges[group == k])] for k in np.unique(group)]


def without_slivers(points, faces, thin):
    """The same surface, with every triangle that is thinner than this turned: it and its neighbor along its longest edge share their other two corners instead."""
    for _ in range(8):
        corners = points[faces]
        edges = np.roll(corners, -1, 1) - corners
        long = np.linalg.norm(edges, axis=2)
        ways = np.cross(edges[:, 0], edges[:, 1])
        low = np.linalg.norm(ways, axis=1) / long.max(1).clip(1e-12)
        slim = np.flatnonzero(low < thin)
        k = long[slim].argmax(1)
        p, q, r = (faces[slim, (k + n) % 3].astype(np.int64) for n in range(3))
        keys = (faces.astype(np.int64) * len(points) + np.roll(faces, -1, 1)).ravel()  # every edge, the way its triangle goes
        order = np.argsort(keys)

        def holds(a, b):
            at = order[np.searchsorted(keys, a * len(points) + b, sorter=order).clip(0, len(keys) - 1)]
            return keys[at] == a * len(points) + b, at
        there, at = holds(q, p)
        next_, t = at // 3, faces[at // 3, (at % 3 + 2) % 3].astype(np.int64)
        one, two = np.stack([p, t, r], 1), np.stack([t, q, r], 1)

        def seen(some):
            a, b, c = (points[some[:, n]] for n in range(3))
            way = np.cross(b - a, c - a)
            size = np.linalg.norm(way, axis=1).clip(1e-20)
            return way / size[:, None], size / np.max([np.linalg.norm(x, axis=1) for x in (b - a, c - b, a - c)], 0).clip(1e-12)
        (way_1, low_1), (way_2, low_2), around = seen(one), seen(two), unit(ways[slim] + ways[next_])
        stands = (unit(ways[slim]) * around).sum(1) < 0.7
        good = there & ~holds(r, t)[0] & ~holds(t, r)[0] & ((np.minimum(low_1, low_2) > 1.2 * low[slim]) | stands & (np.minimum(low_1, low_2) > 1e-6)) & ((way_1 * around).sum(1) > 0.7) & ((way_2 * around).sum(1) > 0.7)
        used, faces, turned = set(), faces.copy(), 0
        for i in np.flatnonzero(good)[np.argsort(low[slim][good])]:
            here = {("face", slim[i]), ("face", next_[i]), ("edge", min(r[i], t[i]), max(r[i], t[i]))}
            if not used & here:
                used |= here
                faces[slim[i]], faces[next_[i]] = one[i], two[i]
                turned += 1
        if not turned:
            break
    return faces


def tidy(name, clay, m):
    """The surface to save: points that nearly touch become one, and it is looked at before it counts."""
    wrong = {}
    for close in CLOSEST:
        mesh = clean(clay, close * m).to_mesh()
        points = mesh.vert_properties.astype(float)
        part = Part(name, points, without_slivers(points, mesh.tri_verts.astype(int), SLIVER * m))
        wrong = {k: v for k, v in surface(part)[0].items() if len(v)}
        if len(part.faces) and not wrong:
            return part
    raise Unreadable(f"Nothing saved: {name} crosses itself near {place(np.reshape(next(iter(wrong.values())), (-1, 3))[0]) if wrong else 'its edge'}. "
                     'Ease that spot: fewer or lower folds, more "room", or an edge farther from the next.')


# The kinds of garments

def make(cloth, eyes, tucked):
    """Shape one garment from what the source says."""
    said, body, m, kind = cloth.said, cloth.figure, cloth.m, cloth.said["kind"]
    hem = said.get("hem")
    path = hem if isinstance(hem, dict) else None
    if path:
        hem = max(min(cloth.seen_height(what, *eyes.look(what, view, at)) for what, view, at in path["places"]), body.skin.points[:, 1].min() - 0.15 * m)
    loop, arms = None, []
    if kind == "trousers":
        trunk_, sleeves = trousers(cloth)
    else:
        top = upper(said, body) if kind == "skirt" else body.shoulder - 0.005 * m
        if kind == "skirt" and said["room"] is None:
            cloth.belts.append((top - 0.03 * m, top))
        if kind == "skirt" and top > body.pit:
            raise Unreadable(f'{cloth.name}: "top" at {top:.3g} must be below the armpits ({body.pit:.3g}).')
        if not hem < top - 0.03 * m:
            raise Unreadable(f'{cloth.name}: "hem" at {hem:.3g} must be below where the garment starts ({top:.3g}).')
        if kind == "cape":
            points = cloth.of(0, 1, 2)
            arms_low = min(hem, body.pit) - 0.05 * m
            free = cloth.hangs(body.pit - 0.02 * m)
            tube = cloth.trunk(points[(points[:, 1] > arms_low) & (points[:, 1] < body.shoulder)], top, hem, body.pit, free)
            cloth.fall(tube, free, hem, 0.15)
        else:
            points = cloth.of(0)
            roofs = cloth.roofs() if kind == "top" and said["sleeves"]["to"] else [None, None]
            if kind == "top" and (roofs[0] or not said["sleeves"]["to"]):
                cloth.holes = [Armhole(body, arm, cloth.under, said["armpit"], roof) for arm, roof in zip(body.arms, roofs)]
            free = cloth.hangs(body.waist)
            tube = cloth.trunk(points[points[:, 1] > min(hem, body.hip) - 0.25 * m], top, hem, body.pit if kind == "top" else top - 0.01 * m, free)
            cloth.fall(tube, free, hem)
        tubes = [(tube, tube.height(top), tube.height(hem))]
        cloth.openings["hem"] = tube.edge(tube.height(hem))
        if kind == "skirt":
            cloth.openings["waist"] = tube.edge(tube.height(top))
        if kind == "top":
            arms = cloth.arms = cloth.sleeves()
            tubes += arms
            for n, arm in enumerate(body.arms):
                i = int(round(arms[n][2])) if arms else None
                cloth.sleeve_ends.append((arms[n][0].line[i], arms[n][0].along[i]) if arms else (arm[0] - 0.012 * m * unit(arm[1] - arm[0]), unit(arm[1] - arm[0])))
        ends = [arm.line[int(end)][1] - arm.ring()[int(end)].max() for arm, _, end in arms]
        cloth.box(tubes, min([hem, *ends]), body.neck[1] + (0.075 if kind != "skirt" else 0) * m if kind != "skirt" else top + 0.03 * m)
        cloth.around = tube.field(cloth.grid, None if kind == "skirt" else tube.height(top), soft=0.06)
        x, y, z = cloth.places
        if cloth.holes:
            arms, ends = [], []
        sleeves = [arm.field(cloth.grid, begin, end + 0.03 * m / arm.step, soft=0.05) for arm, begin, end in arms]
        trunk_ = cloth.around
        if ends and (path or min(ends) < hem):  # the sleeves go on below the hem, or below a part of it, and it only cuts what is nearer to the trunk
            cloth.sleeve = np.minimum.reduce(sleeves) - cloth.around
            cloth.around = np.maximum(cloth.around, hem - 0.03 * m - y)
        cloth.sleeves_at = sleeves
        cloth.add(cloth.around, 0.03)
        for level in sleeves:
            cloth.add(level, 0.014)
        if kind == "top":
            # However loose it is, straps lie on the shoulders, and so do sleeves that are only a roof.
            wider = max(abs(roof[0][0] - arm[0, 0]) for roof, arm in zip(roofs, body.arms)) / m + 0.04 if roofs[0] else 0
            cloth.shoulders(min(cloth.room(said["room"]), cloth.room() if cloth.holes else np.inf), wider=wider)
        elif kind == "cape":
            cloth.shoulders(cloth.room(said["room"]), 0.1, 0.02)
        cloth.cap(hem - y if cloth.sleeve is None else np.minimum(hem - y, cloth.sleeve))
        if kind == "skirt":
            cloth.cap(y - top)
        else:
            cloth.cap(y - body.neck[1] - 0.05 * m)
        for hole in cloth.holes:  # what lies in them, such as a sleeve, would push out the cloth around them
            cloth.cap(hole.within(x, y) - 0.015 * m)
    if kind == "top":
        for n, (spot, way) in enumerate(cloth.sleeve_ends):
            cloth.ends.append((spot, way))
            cloth.openings[("left", "right")[n] + (" sleeve" if said["sleeves"]["to"] else " armhole")] = arms[n][0].edge(arms[n][2]) if arms else None
            if arms:
                cloth.ended.append(end_cut(arms[n][0], arms[n][2], 0.035 * m, 0.5 * m))
            else:
                cloth.cuts.append(cloth.holes[n].cut)
    if kind == "top":
        cloth.open_armpits()
    cloth.keep_off()
    cloth.soften(0.01)
    cloth.swell_over_edges()
    if kind == "top":
        cloth.lift()
    if kind != "cape":
        cloth.hug(trunk_)
    cloth.draw_in(trunk_, sleeves)
    cloth.clear(6, 3, 1.5)
    if kind == "top":
        cloth.open_armpits()
    if path:  # now it shows how low they really are
        hem = eyes.land(path["places"], [cloth.surface], cloth.name)[:, 1].min()
    if hem is not None:
        cloth.ends.append((np.array([body.x, hem, body.middle(hem)]), np.array([0, 1.0, 0])))
    if kind in ("top", "cape"):
        for hole in cloth.holes:
            if len(line := hole.strap(cloth)) > 1:
                cloth.lay(line, closed=False)
        openings = Openings(cloth, eyes.land(said["neck"]["places"], [cloth.surface], cloth.name) if isinstance(said["neck"], dict) else ())
        cloth.lay(neck_edge(cloth, openings, eyes))
        openings.rings = openings.on(cloth, openings.rings.reshape(-1, 3)).reshape(openings.rings.shape)
        loop = neck_edge(cloth, openings, eyes)
        # Fronts that cross meet in a corner.
        tips = [max(eyes.land([s["places"][0], s["places"][-1]], [cloth.surface], cloth.name), key=lambda end: end[1]) for s in said["front"] if s["over"]] if isinstance(said["neck"], dict) else []
        away = np.min([np.linalg.norm(loop - tip, axis=1) for tip in tips], 0) if tips else np.array([1.0])
        loop = even_loop(loop, away.argmin() if away.min() < 0.012 * m else None)
        low = loop[:, 1].min()
        inner = np.array([body.x, low - 0.05 * m, body.middle(low - 0.05 * m)])
        cloth.cuts.append(loop_cut(loop, inner, cloth))
        cloth.openings["neck"] = loop
    if said.get("seam"):
        seam(cloth)
    folds = twins(said["folds"])
    if folds:
        now = [cloth.surface]
        for s in folds:
            s["spots"] = eyes.land(s["places"], now, cloth.name) * ([-1, 1, 1] if s["flip"] else 1)
        swell(cloth, folds)
    for part, clay in tucked:
        tuck(cloth, part, clay)
    if cloth.ended:
        cloth.let_fall(trunk_, np.minimum.reduce(sleeves))
    cloth.clear(2, 1.4)
    if kind == "top":
        cloth.open_armpits()
    if kind == "trousers":
        part_legs(cloth)
    if path:
        spots = eyes.land(path["places"], [cloth.surface], cloth.name)
        if path["mirror"]:
            spots = mirrored(spots, f'{cloth.name}: "hem"', body.x, m, both=True)
        if not polygon_holds((spots - (body.x, 0, body.middle(hem)))[:, [0, 2]]):
            raise Unreadable(f'{cloth.name}: "hem" must run all around the body. Add places at the sides and the back, such as [0, {hem / said["unit"]:.2g}, "back"], or draw one half from front to back with "mirror": true.')
        edge = even_loop(spots)
        cut = loop_cut(edge, edge.mean(0) + (0, 0.03 * m, 0), cloth)
        cloth.openings["hem"] = edge
    elif hem is not None:
        cut = slab(hem - 3 * m, hem, m)
    if hem is not None:
        cloth.cuts.append(cut if cloth.sleeve is None else cut - whole(cloth.sleeve, cloth))
    if kind == "skirt":
        cloth.cuts.append(slab(top, top + 3 * m, m))
    now = [cloth.surface]
    for s in said["front"]:
        s["spots"] = eyes.land(s["places"], now, cloth.name)
        if np.median(s["spots"][:, 2] - body.middle(s["spots"][:, 1])) < 0:
            raise Unreadable(f'{cloth.name}: "front" lies on the back of the body. Read its places from the front.')
    cloth.notes = [cloth.strap] * bool(cloth.strap) + cloth.missed()
    def low(spot):
        """How high the hem is in front, right below this place."""
        ahead = edge[edge[:, 2] > body.middle(edge[:, 1])] if path else np.array([[0, hem if hem is not None else -9]])
        return ahead[np.abs(ahead[:, 0] - spot[0]).argmin(), 1]
    for name, hole in zip([name for name, some in cloth.openings.items() if some is None], cloth.holes):
        cloth.openings[name] = hole.around(cloth)
    up, over = fronts(cloth, loop, low)
    return shell(cloth, up, over, severed(cloth, np.minimum.reduce(sleeves), trunk_) if cloth.ended else None)


def mirrored(spots, where, x, m, both=False):
    """Places from x = 0 to one side, with those of the other side. With `both` they end on x = 0 too, and go all around."""
    for end, word in ((0, "first"), (-1, "last"))[:1 + both]:
        if abs(spots[end, 0] - x) > 0.015 * m:
            raise Unreadable(f"Put the {word} place of mirrored {where} on x = 0 (now x = {spots[end, 0]:.3g})" + ", in a view from the front or back." * both + "." * (not both))
    return np.concatenate([spots[(-2 if both else None):0:-1] * FLIP, spots])



def upper(said, body):
    """The height of the upper edge of trousers or a skirt."""
    if said["top"] is not None:
        return said["top"]
    return body.waist if said["kind"] == "skirt" else body.hip + 0.27 * (body.shoulder - body.hip)


def tucked_in(said, later, body):
    """The heights between which a top lies inside trousers or a skirt put on after it, if its hem ends in there."""
    if said["kind"] == "top" and not isinstance(said["hem"], dict):
        for other in later:
            if other["kind"] in ("trousers", "skirt"):
                low = other["legs"]["to"] if other["kind"] == "trousers" else other["hem"]
                if (low is None or isinstance(low, dict) or low < said["hem"]) and said["hem"] < upper(other, body):
                    return said["hem"], upper(other, body)
    return None


def over_it(later, body):
    """The sizes of what is put on later, each less what it needs to lie on what is under it."""
    found = []
    for other in later:
        if other.get("size") is not None:
            low = other["hem"] if isinstance(other.get("hem"), float) else -np.inf
            rows_ = other["size"][(other["size"][:, 0] > low) & (other["size"][:, 0] < (upper(other, body) if other["kind"] in ("trousers", "skirt") else body.shoulder))]
            if len(rows_):
                found.append((other["name"], rows_ - (0, *[2 * ((other["thick"] or THICK * body.scale) + 1.3 * CLEAR * body.scale)] * 2)))
    return found


def trousers(cloth):
    said, body, m = cloth.said, cloth.figure, cloth.m
    legs, top = said["legs"], upper(said, body)
    ankle = np.mean([leg[2, 1] for leg in body.legs])
    low = legs["to"] if legs["to"] is not None else ankle + 0.02 * m
    if not low < body.crotch - 0.02 * m < top:
        raise Unreadable(f'{cloth.name}: end "legs" below the crotch ({body.crotch:.3g}) and put "top" above it.')
    if top > body.pit:
        raise Unreadable(f'{cloth.name}: "top" at {top:.3g} must be below the armpits ({body.pit:.3g}).')
    points, found = cloth.of(0), []
    for n, leg in enumerate(body.legs):
        if legs["hang"] is not None:  # it falls straight down, wherever the leg goes from there
            leg = leg * (1, 1, 0) + [[0, 0, np.interp(max(y, legs["hang"]), leg[::-1, 1], leg[::-1, 2])] for y in leg[:, 1]]
        side = np.sign(leg[1, 0] - body.x) or (1, -1)[n]
        down = unit(leg[2] - leg[1])
        some = points[(side * (points[:, 0] - body.x) > 0.004 * m) & (points[:, 1] < body.hip + 0.03 * m)]
        tube = Tube([leg[0], leg[1], leg[2] + down * max(0, leg[2, 1] - low)], some, m)
        end = float(tube.height(low))
        cloth.limb_form(tube, {**legs, "room": legs["room"] if legs["room"] is not None else np.array([[0, cloth.room(said["room"])]])}, tube.height, end)
        tube.smooth(1)
        found.append((tube, float(tube.height(body.hip + 0.05 * m)), end))
    lower = body.crotch + 0.005 * m
    seat = Tube([[body.x, y, body.middle(y)] for y in np.arange(top + 0.03 * m, lower, -0.02 * m)], points[(points[:, 1] > body.hip - 0.1 * m)], m, half=0.007, level=said["size"] is not None)
    if said["room"] is None:
        cloth.belts.append((top - 0.03 * m, top))
    cloth.form(seat.smooth(1), points, 6)
    seat.smooth(1)
    for tube, *_ in found:  # below the seat the legs begin as wide as it is, and narrow from there
        ring, side = seat.ring(), np.sign(tube.line[int(round(tube.height(lower))), 0] - body.x)

        def wider(y):
            """How much wider the seat is than this leg at a height, in every direction."""
            k, i = int(round(seat.height(y))), int(round(tube.height(y)))
            rim = seat.line[k] + ring[k][:, None] * (np.cos(TURNS)[:, None] * seat.u[k] + np.sin(TURNS)[:, None] * seat.v[k]) - tube.line[i]
            ways = np.cos(TURNS)[:, None] * tube.u[i] + np.sin(TURNS)[:, None] * tube.v[i]
            return np.maximum((rim[side * (rim[:, 0] + tube.line[i, 0] - body.x) > 0] @ ways.T).max(0) - tube.half[i], 0) * rise(side * ways[:, 0], -0.5, 0.2)
        i, more = int(round(tube.height(lower))), wider(lower)
        above = [np.minimum(more, wider(y)) for y in tube.line[:i, 1]] if said["size"] is not None else []  # where the seat is sized, a leg in it is no wider
        tube.half += more * (1 - rise(np.arange(len(tube.line)), i, i + 20))[:, None]
        if len(above):
            tube.half[:i] += above - more
    cloth.legs = [tube for tube, *_ in found]
    cloth.box([*found, (seat, 0, None)], low, top + 0.03 * m)
    fields = [tube.field(cloth.grid, max(begin, 0), soft=0.05) for tube, begin, _ in found]
    for level in fields:
        cloth.add(level, 0.012)
    y = cloth.places[1]
    trunk = seat.field(cloth.grid, None, seat.height(body.crotch - 0.02 * m)) + 0.08 * m * rise(-y, -(body.hip - 0.02 * m), -(body.crotch - 0.05 * m))
    cloth.add(trunk, 0.04)
    cloth.cap(np.maximum(y - top, low - y))
    cloth.cuts += [slab(top, top + 3 * m, m), slab(low - 3 * m, low, m)]
    cloth.ends += [(np.array([leg[2, 0], low, leg[2, 2]]), np.array([0, 1.0, 0])) for leg in body.legs]
    cloth.openings = {"waist": seat.edge(seat.height(top)), "left leg": found[0][0].edge(found[0][2]), "right leg": found[1][0].edge(found[1][2])}
    return trunk, fields


def part_legs(cloth):
    """Give each leg its own inner side, from as close below the crotch as two walls of cloth fit. Wide legs nearly touch there and part more and more
    on the way down. That starts too narrow for the grid, so it only gets the soft edges, and the rest is cut."""
    body, m, grid = cloth.figure, cloth.m, cloth.grid
    joints, step, half = np.array(body.legs), 0.004 * m, CLEAR * m
    middle = joints.mean(0)
    up = unit(middle[0] - middle[2])
    out = (joints[0] - joints[1]).mean(0)
    out = unit(out - (out @ up) * up)
    axes = np.column_stack([out, up, np.cross(out, up)])
    plane = Grid((-4 * step, cloth.grid.first[1] * cloth.grid.grain - middle[0, 1], -0.3 * m), (4 * step, 0, 0.3 * m), step)
    across, height, deep = np.meshgrid(*[(np.arange(n) + k) * step for n, k in zip(plane.size, plane.first)], indexing="ij")
    flat = np.stack([0 * height[0], height[0], deep[0]], -1).reshape(-1, 3)
    # How far everything is from the plane between the legs, beyond what the cloth needs. The crotch is where that first is enough on the way down.
    room = grid.at(np.minimum.reduce([cloth.skin, *cloth.below]), flat @ axes.T + middle[0]).reshape(height[0].shape) - half - cloth.thick - CLEAR * m
    under = room[:, np.abs(deep[0, 0]) < 0.025 * m][::-1]
    if not (under > 0).any():
        return
    crotch = height[0, ::-1, 0][(under > 0).any(1).argmax()]
    room = blurred(np.broadcast_to(np.minimum(room, crotch - height[0]), plane.size).astype("f4"), 1)

    def wall(room, half):
        points, faces = skin(np.maximum(-room, np.abs(across) - 2 * step).astype("f4"), plane.first, step)
        points[:, 0] *= (half + plane.at(opens, points)) / (2 * step)
        return Manifold(Mesh(points.astype("f4"), faces.astype("u4"))).transform(np.column_stack([axes, middle[0]]))
    around = cloth.thick * np.stack([0 * TURNS, np.cos(TURNS), np.sin(TURNS)], 1)[::AROUND // 12]
    less = np.minimum.reduce([plane.at(room, flat + by) for by in around]).reshape(height[0].shape)

    def parted(down):
        down = PARTS[0] * np.maximum(down, 0)
        return down / (1 + down / (PARTS[1] * m))
    # How much farther each side stands off, as long as the leg has room for it.
    spare = np.maximum(np.broadcast_to(less, plane.size) - 0.5 * step, 0)
    opens = np.minimum(blurred(np.minimum(parted(crotch - height), spare).astype("f4"), 2), spare)
    if (less > 0).any():
        cloth.between = wall(less, half), wall(room, half + cloth.thick)
    away, high = (sum((x - at) * w for x, at, w in zip(cloth.places, middle[0], way)) for way in (out, up))
    soft = parted(crotch - high) - np.abs(away) - 1.4 * CLEAR * m - np.maximum(high - crotch, 0)
    cloth.level = np.minimum(both(cloth.level, soft.astype("f4"), 0.03 * m), np.maximum(cloth.level, cloth.least()))


def tuck(cloth, part, clay):
    """Keep the cloth inside a solid part, such as a boot, from its rim down."""
    m, solid, found = cloth.m, Solid(clay, FINE * cloth.m, part.title), False
    for tube in cloth.legs:  # one part can be a pair
        side = np.sign(tube.line[-1, 0] - cloth.figure.x)
        mine = side * (solid.points[:, 0] - cloth.figure.x) > 0
        if mine.sum() > 100:
            tuck_leg(cloth, part, tube, side, solid.points[mine], solid.ways[mine])
            found = True
    if not found:
        raise Unreadable(f"{cloth.name} can't be tucked into {part.title}: no leg runs through it.")


def tuck_leg(cloth, part, tube, side, points, ways):
    m = cloth.m
    on, p, q = tube.spot(points)
    far, turn = np.hypot(p, q), np.rint(np.arctan2(q, p) % (2 * np.pi) / (2 * np.pi) * 40).astype(int) % 40
    middle = points - (np.stack([np.interp(on, np.arange(len(tube.line)), x) for x in tube.line.T], 1))
    faces_in = (middle * ways).sum(1) < -0.5 * np.linalg.norm(middle, axis=1)
    use = (on > 0.5) & (on < len(tube.line) - 1.5)
    k = np.rint(on).astype(int)
    wall = np.full((len(tube.line), 40), np.inf)
    hollow = (faces_in & use & (k < k[use].min() + 6)).sum() > 0.1 * (use & (k < k[use].min() + 6)).sum()
    if not (use & (k > 0)).any():
        raise Unreadable(f"{cloth.name} can't be tucked into {part.title}: no leg runs through it.")
    cloth.held[part.title] = "hollow" if hollow else "solid"
    some = use & (faces_in if hollow else True)
    np.minimum.at(wall, (k[some], turn[some]), far[some] - (0 if hollow else 0.006 * m))
    rim = np.full(40, np.inf)
    np.minimum.at(rim, turn[use], on[use])
    rim = np.minimum.reduce([rim, np.roll(rim, 1), np.roll(rim, -1)])
    wall = np.minimum.reduce([np.roll(np.roll(wall, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    rows_ = np.arange(len(tube.line))
    for j in range(40):
        good = np.isfinite(wall[:, j]) & (rows_ >= rim[j] - 0.5)
        if not good.any():
            raise Unreadable(f"{cloth.name} can't be tucked into {part.title}: no leg runs through it.")
        wall[:, j] = np.interp(rows_, rows_[good], wall[good, j]) + np.maximum(rim[j] - rows_, 0) * tube.step * 1.3
    ring = np.stack([np.interp(np.arange(AROUND) / AROUND * 40, np.arange(41), np.r_[row, row[0]]) for row in wall]) - CLEAR * m
    inside = sampled(cloth.grid, lambda places: tube.level(places, ring))
    x = cloth.places[0]
    mine = side * (x - cloth.figure.x) > 0
    cloth.level = np.where(mine, melted(cloth.level, inside.astype("f4"), -0.012 * m), cloth.level)


def band(cloth):
    """A strip that lies on what is under it all around, as a belt does."""
    said, body, m = cloth.said, cloth.figure, cloth.m
    thick, low, high = said["thick"] or 0.004 * m, said["from"], said["to"]
    z = body.middle((low + high) / 2)
    turn = np.arange(240) * 2 * np.pi / 240
    ways = np.stack([np.sin(turn), np.cos(turn)], 1)
    heights = np.linspace(low, high, max(7, int((high - low) / (0.003 * m)) + 2))
    clays = [body.skin.clay, *(some.clay for some in cloth.under)]
    out = np.zeros((len(heights), len(turn)))
    corners = []
    for clay in clays:
        near = clay ^ Manifold.cube((2 * m, high - low + 0.02 * m, 2 * m), True).translate((body.x, (low + high) / 2, z))
        boxes = [(piece, np.array(piece.bounding_box())) for piece in near.decompose()]  # an arm beside the waist is a piece of its own
        near = Manifold.compose([piece for piece, box in boxes if box[0] < body.x < box[3] and box[2] < z < box[5]])
        up = near.translate((-body.x, 0, -z)).rotate((90, 0, 0))
        corners.append(near.to_mesh().vert_properties[:, :3] - (body.x, 0, z))
        for i, y in enumerate(heights):
            for line in up.slice(float(y)).to_polygons():
                line = np.asarray(line) * (1, -1)
                if polygon_holds(line):
                    a, b = line, np.roll(line, -1, 0)
                    out[i] = np.maximum(out[i], reach_of(a, b, ways))
    if not (out > 0).all():
        raise Unreadable(f"Check {cloth.name}'s heights: nothing lies under it all around between {low:.3g} and {high:.3g}.")
    share = np.linspace(-1, 1, len(heights))
    if high - low < 0.05 * m:  # straight from edge to edge, leaning so that it lies on what sticks out most above and below its middle
        leans = np.linspace(-0.4, 0.4, 81) * (high - low) / 2
        lean = leans[(out[:, :, None] - share[:, None, None] * leans).max(0).argmin(1)]
        for _ in range(12):
            lean = (np.roll(lean, 1) + 2 * lean + np.roll(lean, -1)) / 4
        smooth_ = share[:, None] * lean
        smooth_ = smooth_ + (out - smooth_).max(0)
    else:
        form = np.stack([np.ones(len(share)), share, share ** 2], 1)
        smooth_ = form @ np.linalg.lstsq(form, out, rcond=None)[0]
    for _ in range(12):
        smooth_ = (np.roll(smooth_, 1, 1) + 2 * smooth_ + np.roll(smooth_, -1, 1)) / 4
        smooth_ += np.maximum(out - smooth_, 0).max(0) * 0.9
    smooth_ += np.maximum(out - smooth_, 0).max(0)
    # What sticks out between those heights and directions, such as the edge of a front, does so at a corner.
    x, y, deep = np.concatenate(corners).T.astype(float)
    on = (y >= low) & (y <= high)
    row, way = (y[on] - low) / (high - low) * (len(heights) - 1), np.arctan2(x, deep)[on] / (2 * np.pi) * len(turn)
    i, k = np.minimum(row.astype(int), len(heights) - 2), np.floor(way).astype(int)
    row, way, k, k2 = row - i, way - k, k % len(turn), (k + 1) % len(turn)
    lack = np.hypot(x, deep)[on] - (1 - row) * ((1 - way) * smooth_[i, k] + way * smooth_[i, k2]) - row * ((1 - way) * smooth_[i + 1, k] + way * smooth_[i + 1, k2])
    some = lack > 0
    more = np.zeros(len(turn))
    for where in (k, k2):
        np.maximum.at(more, where[some], lack[some])
    more = np.maximum.reduce([np.roll(more, n) for n in range(-3, 4)])
    smooth_ += np.convolve(np.r_[more[-2:], more, more[:2]], np.ones(5) / 5, "valid") + CLEAR * m

    def lofted(ring, y):
        points = np.stack([body.x + ring * ways[:, 0], np.repeat(y[:, None], len(turn), 1), z + ring * ways[:, 1]], 2).reshape(-1, 3)
        count, i = len(turn), np.arange(len(turn))
        j, rows_ = np.roll(i, -1), np.arange(len(y) - 1)[:, None] * count
        faces = np.concatenate([np.stack([(rows_ + i).ravel(), (rows_ + j).ravel(), (rows_ + j + count).ravel()], 1), np.stack([(rows_ + i).ravel(), (rows_ + j + count).ravel(), (rows_ + i + count).ravel()], 1)])
        points = np.concatenate([points, [[body.x, y[0], z], [body.x, y[-1], z]]])
        last = (len(y) - 1) * count
        faces = np.concatenate([faces, np.stack([j, i, 0 * i + len(points) - 2], 1), np.stack([last + i, last + j, 0 * i + len(points) - 1], 1)])
        clay = Manifold(Mesh(points.astype("f4"), faces.astype("u4", order="C")))
        return clay if clay.volume() > 0 else Manifold(Mesh(points.astype("f4"), faces[:, ::-1].astype("u4", order="C")))
    filled = lofted(smooth_ + thick, heights)
    hole = lofted(np.concatenate([smooth_[:1], smooth_, smooth_[-1:]]), np.r_[low - 0.01 * m, heights, high + 0.01 * m])
    return tidy(cloth.name, filled - hole, m), filled


def polygon_holds(line):
    """If a closed flat line runs around the middle."""
    turn = np.unwrap(np.arctan2(line[:, 0], line[:, 1]))
    last = np.arctan2(line[0, 0], line[0, 1])
    return abs(turn[-1] + (last - turn[-1] + np.pi) % (2 * np.pi) - np.pi - turn[0]) > np.pi


def reach_of(a, b, ways):
    """How far out from the middle the sides from a to b reach in each direction."""
    step = b - a
    across = ways[:, 0, None] * step[:, 1] - ways[:, 1, None] * step[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        far = (a[:, 0] * step[:, 1] - a[:, 1] * step[:, 0]) / across
        on = (a[:, 0] * ways[:, 1, None] - a[:, 1] * ways[:, 0, None]) / across
    return np.where((on >= 0) & (on <= 1) & (far > 0), far, 0).max(1)


# What came out

NEAR = 0.012  # how close two things have to be to say how far apart they are


def meet(part, clay, grid, level, other, m):
    """How far a garment stays off what lies under it, or minus how deep it goes in, and where. None if they are not near."""
    points = part.points[np.unique(part.faces)]
    if level is None:  # a boot it is tucked into
        points = points[((points > other.points.min(0) - NEAR * m) & (points < other.points.max(0) + NEAR * m)).all(1)]
        about = np.ones(len(points))
        if not len(points):
            return None
    else:
        about = grid.at(level, points)
        rows_ = np.argsort(about)[:400]
        points, about = points[rows_], about[rows_]
    away = other.exactly(points, about)
    shared = clay ^ other.clay  # this alone says for certain if they cross
    best = away.argmin()
    if not shared.volume() > 1e-10 * m ** 3:
        away = clay.min_gap(other.clay, NEAR * m)
        return (away, points[best]) if away < NEAR * m else None
    if away[best] > 0:  # between its points
        biggest = max(shared.decompose(), key=lambda s: s.volume())
        return -2 * biggest.volume() / biggest.surface_area(), np.reshape(biggest.bounding_box(), (2, 3)).mean(0)
    return away[best], points[best]


def report(made, figure, hard, against):
    """What touches or crosses where, what is hidden, and how far each garment misses its outlines."""
    m, said, wrong = figure.scale, [], []
    clays = {name: solid_of(part) for name, (part, *_) in made.items()}
    jobs, names = [], list(made)
    for name, (part, _, cloth) in made.items():
        if cloth.said["kind"] == "band":
            cloth.measure(part.points.min(0), part.points.max(0))
        jobs += [(name, solid.name, part, clays[name], cloth.grid, level, solid) for level, solid in zip(cloth.every, [figure.skin, *cloth.under])]
        jobs += [(name, solid.name, part, clays[name], None, None, solid) for solid in cloth.boots]
    with ThreadPoolExecutor(THREADS) as pool:
        found = list(pool.map(lambda job: meet(*job[2:], m), jobs))
    off = {name: [] for name in names}
    for (name, other, *_), met in zip(jobs, found):
        if not met:
            continue
        away, where = met
        if away < -1e-5 * m:
            cloth, boot = made[name][2], next((some for some in made[name][2].boots if some.name == other), None)
            if cloth.held.get(other) == "solid":  # it may go in at the top, but not come out at the side
                left, (low, high) = clays[name] - boot.clay, np.reshape(boot.clay.bounding_box(), (2, 3)) + [[-NEAR * m], [NEAR * m]]
                low[1] = high[1] = made[name][0].points[:, 1].min()
                ends = left ^ Manifold.cube(high - low + (0, 0.01 * m, 0)).translate(low)
                out = [some for some in [*sorted(left.decompose(), key=lambda some: some.volume())[:-1], ends] if some.volume() > 1e-9 * m ** 3]
                if out:
                    wrong.append(f"{name} comes out through {other} near {place(np.reshape(out[-1].bounding_box(), (2, 3)).mean(0))}.")
                else:
                    off[name].append(f"inside solid {other}")
                continue
            wrong.append(f"{name} crosses {other} near {place(where)}, up to {length(-away, 2)} deep.")
            if boot:
                near = boot.points[np.linalg.norm(boot.points - where, axis=1) < 0.02 * m]
                room = cloth.grid.at(cloth.skin, near).min() if len(near) else np.inf
                if room < 2 * CLEAR * m:
                    wrong[-1] += f" No cloth fits between {other} and the skin there; make {other} wider."
                elif room < cloth.thick + 2 * CLEAR * m:
                    wrong[-1] += f" Only {length(room, 2)} is free between {other} and the skin there, while the cloth needs {length(cloth.thick + 2 * CLEAR * m, 2)}; make the cloth thinner or {other} wider."
        elif away * 1000 < 0.05:
            wrong.append(f"{name} touches {other} near {place(where)}.")
        else:
            off[name].append(f"{length(away, 2)} from {other}")
    for i, name in enumerate(names):
        wrong += made[name][2].miscounted()
        part = made[name][0]
        text = f"{name}: {many(len(part.faces), 'triangle')}"
        if off[name]:
            text += f". At its closest {', '.join(off[name])}"
        over = [other for other in names[i + 1:] if not (clays[name] ^ made[other][1]).is_empty()]
        if over:
            whole_ = Manifold.batch_boolean([made[other][1] for other in over], OpType.Add)
            share = (clays[name] ^ whole_).volume() / clays[name].volume()
            if share > 0.005:
                text += f". {share:.0%} of it is hidden under {listed(over)}"
        said.append(text + ".")
        said += made[name][2].notes
        deep, where = made[name][2].pressed
        if deep > 0.01 * m:
            said.append(f"  An arm presses it in by up to {length(deep, 2)} near {place(where)}. If that shows, make it narrower there or move the arms out.")
        said += [f"  {name} in {misses(one, [part], name)}" for one in against.get(name, [])]
    return wrong, said



def sheet(made, figure, hard, against, head, notes):
    parts = [part for part, *_ in made.values()]
    skins, solids = figure.parts, [part for part, _ in hard]
    every = [*skins, *solids, *parts]
    paint = [BODY] * len(skins) + [HARD] * len(solids) + [COLORS[n % len(COLORS)] for n in range(len(parts))]
    points = np.concatenate([p.points for p in every])
    low, high = points.min(0), points.max(0)
    middle, wide = tuple((low + high) / 2), max(np.linalg.norm((high - low)[[0, 2]]), 0.5 * (high - low)[1])
    tall = 1.05 * (high - low)[1]

    def view(some, colors, yaw, elevation, size=720, lines=True):
        camera = Camera(yaw, elevation, middle, tall)
        shown = on_paper(draw(some, camera, (round(size * wide * 1.04 / tall), size), paint=colors))
        return (ruler(shown, camera, lines=lines) if not elevation else shown), camera.label
    jobs = [(every, paint, yaw, 0) for yaw in (0, 90, 180, -90)] + [(every, paint, yaw, 28) for yaw in (40, -40, 140, -140)]
    jobs += [([*skins, part], [BODY] * len(skins) + [color], yaw, elevation, 480, False) for part, color in zip(parts, paint[-len(parts):]) for yaw, elevation in ((30, 10), (-150, 10))]
    with ThreadPoolExecutor(THREADS) as pool:
        tiles = list(pool.map(lambda job: view(*job), jobs))
        rows_ = [row for name, some in against.items() for row in pool.map(lambda one: over_picture(one, [made[name][0]], name), some)]
    alone = [(picture, f"{list(made)[i // 2]} alone  {label}") for i, (picture, label) in enumerate(tiles[8:])]
    return page("Clothes from body", [head, *notes], [*rows_, tiles[:4], tiles[4:8], *in_rows(alone, 6)])


def find_joints(said, args, parts, figure_parts):
    """The joints on both sides, from the source or from the marks file."""
    found, marks = {}, open_marks(args.marks, twice=True) if args.marks else {"points": {}}
    given = {name: at for name, at in marks["points"].items() if name.rsplit(" ", 1)[0] in JOINTS and name[-2:] in (" L", " R")}
    for name, at in given.items():
        found[name] = read_point(f'"{name}" on the model', at, args.marks.parent, parts)
    if found and "model" in marks:  # the body has another shape now, and the joints go along with the skin around them
        then = [p for p in read([args.marks.parent / marks["model"]])]
        pairs = [(a, b) for a in then for b in figure_parts if a.path[1:] == b.path[1:] and len(a.points) == len(b.points)]
        if pairs:
            old, new = (np.concatenate(some) for some in zip(*((a.points, b.points) for a, b in pairs)))
            for name, at in found.items():
                away = np.linalg.norm(old - at, axis=1)
                weight = np.maximum(1.8 * away.min() - away, 0)
                found[name] = at + weight @ (new - old) / weight.sum()
    for name, at in said.joints.items():
        for side in [name[-1]] if name[-2:] in (" L", " R") else "LR":
            found[name if name[-2:] in (" L", " R") else f"{name} {side}"] = at * (FLIP if side == "R" and name[-2:] != " R" else 1)
    lost = [f"{name} {side}" for name in JOINTS for side in "LR" if f"{name} {side}" not in found]
    if lost:
        raise Unreadable(f'Missing joints: {listed(lost)}. Pass the base person\'s marks file with --marks, or add left-side "joints" to the source '
                         '(each in the middle of the limb, e.g. {"shoulder": [0.16, 1.36, -0.05]}; the right side is mirrored).')
    return found


def clothes_from_body(args):
    begun = time.perf_counter()
    if args.out.suffix.lower() != ".glb":
        raise Unreadable("Output model must end in .glb.")
    if args.show and args.show.suffix.lower() != ".png":
        raise Unreadable("Output picture must end in .png.")
    said, parts = load(args.source), read(args.models)
    firm = named(said.solid, parts) if said.solid else []
    body = [p for n, p in enumerate(parts) if n not in firm]
    if not body:
        raise Unreadable('Leave the body parts out of "solid": right now it names every part.')
    figure = Figure(body, find_joints(said, args, parts, body))
    hard = [(parts[n], solid_of(parts[n])) for n in firm]
    firm_solids = {part.title: Solid(clay, FINE * figure.scale, part.title) for part, clay in hard}
    # Pictures that outlines or places were read from.
    folder, views = args.source.parent, []
    places = [at for s in said.clothes for line in [*s["folds"], *s["front"], *(s[k] for k in ("neck", "hem") if isinstance(s.get(k), dict))] for at in line["places"]]
    sheets = {view for _, view, _ in places if isinstance(view, str) and view not in VIEWS}
    wanted = {name for s in said.clothes for name in s["outlines"]}
    if args.marks:
        views = read_views(args.marks, open_marks(args.marks, twice=True), parts, wanted | sheets)
    for s in said.clothes:
        fits(s, figure)
        if s["outlines"] and not views:
            raise Unreadable(f'{s["name"]}: pass --marks with a marks file containing the picture to check "outlines".')
        known(f'{s["name"]}: "outlines"', s["outlines"], [view.name for view in views])
    eyes = Eyes(folder, views, 0.6 * figure.scale, said.unit)
    made, under, against = {}, [], {}
    for s in said.clothes:
        tucked = [(part, clay) for part, clay in hard if parts.index(part) in (named(s["inside"], parts) if s.get("inside") else [])]
        beneath = [*under, *(firm_solids[part.title] for part, _ in hard if part.title not in [p.title for p, _ in tucked])]
        later = said.clothes[len(made) + 1:]
        cloth = Cloth(s, figure, beneath, [(other["from"], other["to"]) for other in later if other["kind"] == "band"], over_it(later, figure))
        if inside := tucked_in(s, later, figure):
            cloth.belts.append(inside)
            cloth.tucked = True
        part, filled = band(cloth) if s["kind"] == "band" else make(cloth, eyes, tucked)
        cloth.boots = [firm_solids[p.title] for p, _ in tucked]
        made[s["name"]] = part, filled, cloth
        under.append(Solid(filled, FINE * figure.scale, s["name"]))
        if s["outlines"]:
            some = part.points[np.random.default_rng(0).permutation(len(part.points))[:5000]]
            against[s["name"]] = outlines(s["outlines"], views, SimpleNamespace(points=some, hair=slice(None), size=0.27 * figure.scale))

    wrong, notes = report(made, figure, hard, against)
    save(args.out, pack({name: (part.points, part.faces) for name, (part, *_) in made.items()}), *args.models)
    head = f"{args.out.name}: {listed(made, 12)}. Every one is a closed sheet" + (f", but {many(len(wrong), 'spot')} {'needs' if len(wrong) == 1 else 'need'} a look" if wrong else ", and nothing touches or crosses")
    if args.show:
        save_picture(args.show, sheet(made, figure, hard, against, head + ".", [*wrong, *notes]))
    return "\n".join([f"{head}, in {time.perf_counter() - begun:.0f} s.", *wrong, *notes])


def save_picture(file, picture):
    note = PngInfo()
    note.add_text("views", json.dumps(picture.info.get("views", ()), default=float))
    file.parent.mkdir(parents=True, exist_ok=True)
    picture.save(file, pnginfo=note)


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("models", type=Path, nargs="+", metavar="BODY.glb", help='body in neutral pose (one or more files), plus any solid parts named in "solid"')
    ap.add_argument("source", type=Path, metavar="CLOTHES.json")
    ap.add_argument("--marks", type=Path, metavar="MARKS.json", help="marks file (Reference overlay format) with the body's joints and any picture used for outlines or places")
    ap.add_argument("--out", type=Path, required=True, metavar="CLOTHES.glb")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png", help="save a sheet showing all sides with rulers, each garment alone, and each outlined picture")
    start(clothes_from_body, ap)
