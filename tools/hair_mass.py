"""Grow hair, fur or a mane as one closed mass on an existing head or body, fit it to picture outlines, and cover it with large clumps that follow its flow.

glopper tool hair-mass HEAD.glb HAIR.json --marks marks.json --out HAIR.glb --show hair.png [--draft]

Use in Blockout for solid hair once the skull is right (hair cannot hide a wrong skull). HEAD.glb is never modified.

Fastest path to a good first result:
  1. Write HAIR.json with "edge", "outlines" and "flow" (where hair starts and which way it turns—the tool lays all the clumps),
     and run with --draft (coarser, about half the time) to check the flow.
  2. Tune "flow" until the back and both sides match the pictures. Fix "edge", add "hold" where hair lies flat, and "fill" where it
     hangs off the skin.
  3. Add a clump under "clumps" only where a picture shows one running differently (like a lift over the forehead); the laid clumps
     make room and turn along with it.
  4. Add "free" last, only for pieces leaving the mass (forehead lock, ponytail, bun). Run without --draft and read the misses.

Full example (every optional section shown; start with "edge", "outlines" and "flow"):

    {"edge": {"from": "right", "mirror": true, "at": [[0, 1.686, "front"], [0.098, 1.682], [0.082, 1.673], [0.07, 1.648], [0.06, 1.622],
                [0.05, 1.603], [0.038, 1.584], [0, 1.585], [-0.012, 1.55], [-0.018, 1.525], [0, 1.514, "back"]], "grows": [1, 4]},
     "outlines": {"front.png": [[210, 340], [190, 220], [300, 90], [420, 210], [400, 345]]},
     "flow": {"start": [-0.012, -0.05, "top"], "turn": 45, "sweep": 25},
     "wave": [0.07, 0.002],
     "hold": [[0, 1.535, "back", 0.007]],
     "fill": [{"name": "nape", "limb": [[0, 1.525, -0.026, 0.05, 0.02, 0.024], [0, 1.55, -0.024, 0.106, 0.03, 0.044],
                                        [0, 1.58, -0.036, 0.128, 0.03, 0.07], [0, 1.605, -0.04, 0.15, 0.03, 0.09]], "blend": 0.02}],
     "clumps": [{"name": "lift", "from": "front", "at": [[0.03, 1.7], [0.022, 1.735], [-0.025, 1.74], [-0.065, 1.715], [0, 1.68, "right"]],
                 "wide": 0.055, "leans": "left"}],
     "free": [{"name": "hook", "from": "front", "at": [[0.012, 1.735], [-0.02, 1.725], [-0.042, 1.705], [-0.041, 1.685], [-0.028, 1.677]],
               "wide": 0.026}]}

Units & places:
  Meters by default ("unit": 0.01 for cm). Y up, front +Z, model's left +X.
  Each place is [across, up] from a ruler in view "from" ("front", "back", "left", "right", "top", "bottom", or [yaw, elevation]).
  The six named views use the model's own axes, so a spot keeps the same numbers from every side:
    front, back   [x, y]   +X is the model's left (left half of the picture from the back).
    left, right   [z, y]   +Z is toward the face (left half from the left, right half from the right).
    top, bottom   [x, z]   +Z is toward the face (lower half from the top).
  Read them off the rulers on hair.png, or give pixels. A third entry overrides the view per point so a path wraps around the head, or
  reads pixels from a marks picture or tool sheet: [512, 96, "front.png"]. Each point projects onto visible clay (just beside hair snaps
  to its outline).

Keys:
  edge      Closed hairline on the skin (8 to 17 points; the last may repeat the first). Draw it straight over an ear: hair stops at the
            ear's root and thins out there (an ear wholly inside is covered). With "mirror": true give one side from x = 0 to x = 0. Give a list of edges for a mane.
            Hair grows on the side with the highest clay point; override with "inside": [0.1, 0.8, "left"].
            "grows": [first, last] 1-based point numbers where hair grows away from the edge (e.g. a forehead combed back), or true for
            all of it; elsewhere hair runs toward the edge and ends there.
  outlines  Hair silhouette pixels per marks picture (same format as marks file). Skip single curls; trace only where hair is
            the edge. Pictures, points and "trust" come from --marks (see glopper tool reference-overlay --help).
            A picture listed twice there (e.g. front and back on one sheet) uses "turns.png (1)" and "turns.png (2)".
  flow      Lays the clumps automatically. Give what the hair has:
              "start": one place for a whorl, or a list of places along a parting.
              "gather": where hair is tied; all hair runs there from the edge.
              "turn": degrees hair turns from the shortest way down (-90 to 90; positive turns counterclockwise seen from outside;
                defaults: whorl 40, parting 0). "sweep": same angle for hair that "grows" from the edge (default 0).
              "wide": usual clump width (default 0.17 of hair size, ~4 to 5 cm on an adult); laid clumps vary around it.
              "long": clump length before the next layer emerges (e.g. 0.11 for short layers).
  wave      [length, height] along clumps, e.g. [0.07, 0.002]. Laid clumps also sway sideways. Omit for straight hair.
  thick     Default thickness (auto from hair size if omitted; outlines adjust it locally).
  hold      Pin thickness at spots like tapered nape, flat temple or sideburn: [across, up, "back", thickness].
  fill      Soft shapes merged into the mass (glopper tool clay-from-shapes syntax) where hair leaves the skin (nape hollow,
            long hair). For long hair use one limb with a row every 5 cm covering full hair width and depth around the neck—
            separate side/back shapes leave gaps.
  clumps    Your own clumps over the laid ones. "wide": full width (0.03 to 0.06 on an adult). "high": 1 on the outline, 0.7 to 0.95
            between. Highest clump wins. "leans": "left" or "right" along the path for the steeper overlapping edge (default: lower
            side). "mirror": true copies to the other side. Without "flow", draw all clumps (10 to 17 per head).
  deep      Valley depth between clumps (default: 0.4 of clump width; much less for tightly combed hair).
  free      Like clumps, plus "thick", "tip" (end width, default 0.25 of "wide"), "blend" at root, and "off" (tip clearance
            off clay). Start it well inside the hair, where it gets a broad root. Give places in a view and it lies on the hair and
            skin; [x, y, z] points hang in open space (for a ponytail, or a forehead lock standing off the face).
  part      Part name to grow on (default: largest part).
  grain     Voxel/mesh detail size (auto from hair size). Coarser blurs the clumps; use --draft for speed instead.

Output: mean and worst millimeter miss per outline with pixel coordinates (2 to 4 mm mean is good for clumped hair), where
the bare head passes an outline or hair is suspiciously thick (fix skull first), and any smooth unclumped area. --draft skips the misses.

Limits: cannot fix a skull (only flags where to check), make single locks/curls/strands/plaits (Refinement), invent unseen
sides (continues from nearby areas), or generate game hair cards/strands.
"""
from hold_back import THREADS  # before NumPy

import json
import time
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from itertools import pairwise, product
from pathlib import Path

import numpy as np
from manifold3d import Error, Manifold, Mesh
from PIL.PngImagePlugin import PngInfo

import traced
from build_clay import LENGTHS, curve, field, known, numbers, opened, pack, read_shape, save, skin, spans
from camera import on_sheet, open_marks, picture_names, seen_at
from fit_to_marks import read_views, tile
from hair_flow import LONG, TURN, USUAL, Flow, lay
from model import Part, Unreadable, facing, joined, many, named, read, spread, unit
from picture import SMOOTH, VIEWS, Camera, draw, in_rows, labels, length, mark, on_paper, options, page, pen_over, ruler, start
from reference_overlay import LINE, SPOT, draw_lines, pieces, stacked
from soft_clay import gap, sides
from surface import surface
from traced import even, smooth, ways_across

# Of the size of the hair: the root of the area of skin it grows on, about 0.27 m on a grown person's head.
GRAIN, THICK, THICKEST, ACROSS, APART = 1 / 150, 0.06, 0.19, 0.045, 0.05  # triangles, usual and greatest thickness, how far around a place it changes along with it, and between places
STEP, BESIDE = 0.01, 0.35  # between the places measured along an outline, and how far from it the edge of the mass can be
JUMP = 0.022               # how far a step of the edge can go once it lies on the skin
LARGEST = 20               # thirds of the clay from corner to corner, that any size can have
SHORT = 0.05               # how far a place can miss the hair and still mean its edge
HIDDEN = 0.05              # how far behind something a place has to lie to be hidden by it. The edge of hair lies a little in the skin
# Of the usual thickness
THINNEST, TAPER, FEATHER, BACK = 0.3, 1.35, 0.4, 0.4  # inside the edge, how far in from it the full thickness starts, and how far clumps carry the edge out and valleys take it back
LEVEL = 0.72               # of full height, how high a clump is where it leaves the edge as it was
# Of the usual width of a clump
DEEP = 0.4                 # the valleys
MOST = 0.75                # of the hair at a place, how deep a valley can be
PIT, PIT_DEEP = 0.17, 0.33  # of the usual width, how far around a place counts, and how far below that it can go, of the valleys
LIFT = 0.18                # of the valleys, how far the end of a clump at full height rises
RAISED = 0.15              # of the valleys, how far all of the hair rises, so the outlines run between its crests and valleys
SEAT, CLEAR = 2.3, 1.7     # grains. How far the mass goes into the skin, and how far it stays off bare skin beside it
EAR = 0.045                # what is thinner than twice this and stands out of the clay, such as an ear, is not what hair grows on
WHOLE = 0.85               # of the length of the edge, about how large the hair is
CLOSE = 0.012              # between the places looked at to find it
STANDS = 0.013             # how far it has to stand out
FADE = 0.09                # how far around it the hair thins out into the skin
HELD = 0.1                 # of the size of the hair, how far around a place its thickness is held
ROUNDS = 24                # to fit the outlines. The last ones move nothing by more than a tenth of a millimeter
FLAT = 0.04                # grains a triangle can be off the surface, to save triangles
MENDS = 8                  # how often spots where the surface crosses itself are smoothed before giving up
COARSE = 3                 # grains, for what changes slowly
POINTS = 45_000_000        # in the grid, to limit memory
THIN = 3                   # grains
DRAFT = 2                  # how much coarser a draft is
CALM = 0.7                 # how much shallower valleys are where clumps start at the edge
MELT = 0.05                # how softly clumps run into each other
TURNS = 0.033              # of the size of the hair, between places when the path of a clump is smoothed, so it turns gently whatever the grain
EASE = 0.9                 # how much of the clumps is gone at the edge of thick hair
WHORL = 0.66               # how high the hair is where several clumps start
CREST, STEEP, GENTLE = 0.38, 2.6, 1.7  # across a clump: where its highest line lies, and how full its short and its long side are
ALONG = [0, 0.3, 0.65, 0.88, 1]
WIDE, HIGH = [0.6, 1, 1, 0.75, 0.45], [0.74, 0.88, 1, 0.94, 0.76]  # along a clump, of its width and height
FREE = [1.9, 1.35, 0.85, 0.6]        # the same for a free piece, before its tip: it grows out of a broad root
EVEN = 0.12                # of its length, how gently it narrows
FLATTER = 0.42             # of its width, how thick a free piece is
HANG = 0.06                # of its length, how gently it comes down over a step in the clay
ROOT = 3                   # how much more softly its root melts in than its end
SAID = 8                   # percent of the hair under no clump that is worth saying


# Reading the source

def load(path):
    """What the source says, in meters, with everything filled in. Places stay as they were given."""
    said = opened(path)
    if not isinstance(said, dict) or not said.get("edge"):
        raise Unreadable('Add "edge" to the source: the closed hairline on the skin.')
    known("The source", said, ["unit", "part", "edge", "inside", "outlines", "thick", "hold", "fill", "flow", "clumps", "deep", "wave", "free", "grain"])
    unit_ = numbers('"unit"', said.get("unit", 1), above=0)
    if not isinstance(said.get("part") or "", str):
        raise Unreadable('"part" must be the name of the part hair grows on, e.g. "Head".')
    found = {"unit": unit_, "part": said.get("part"), "inside": said.get("inside"), "outlines": said.get("outlines", {})}
    for key in ("thick", "deep", "grain"):
        found[key] = numbers(f'"{key}"', said[key], above=0) * unit_ if key in said else None
    found["wave"] = numbers('"wave"', said["wave"], 2, above=0) * unit_ if "wave" in said else None
    lines = said["edge"] if isinstance(said["edge"], list) else [said["edge"]]
    found["edge"] = [read_path(f'"edge" {i}' if len(lines) > 1 else '"edge"', line, ["mirror", "grows"], 3) for i, line in enumerate(lines, 1)]
    for line, given in zip(found["edge"], lines):
        line["grows"] = read_grows(given.get("grows"), len(line["places"]))
    found["flow"] = read_flow(said["flow"], unit_, any(line["grows"] for line in found["edge"])) if "flow" in said else None
    if not isinstance(said.get("hold", []), list) or not all(isinstance(pin, list) and len(pin) == 4 for pin in said.get("hold", [])):
        raise Unreadable('"hold" must list [across, up, view, thickness] entries, e.g. [0, 1.53, "back", 0.006].')
    found["hold"] = [(*read_path('"hold"', {"at": [pin[:3]]}, [], 1)["places"], numbers('"hold": the thickness', pin[3], above=0) * unit_) for pin in said.get("hold", [])]
    if not isinstance(found["outlines"], dict):
        raise Unreadable('"outlines" must map each picture name to traced pixels, e.g. {"front.png": [[x, y], ...]}.')
    found["clumps"], found["free"] = [], []
    for kind, more in (("clumps", ("high", "leans")), ("free", ("thick", "off", "tip", "blend"))):
        given = said.get(kind, [])
        if not isinstance(given, list):
            raise Unreadable(f'"{kind}" must be a list.')
        for i, one in enumerate(given, 1):
            if not isinstance(one, dict) or not isinstance(one.get("name"), str) or not one["name"].strip():
                raise Unreadable(f'"{kind}" item {i} needs a "name".')
            where = one["name"]
            if where in [other["name"] for other in found["clumps"] + found["free"]]:
                raise Unreadable(f'Two pieces are named "{where}". Rename one.')
            s = {"high": 1, "leans": None, "off": 0, "tip": 0.25, **one, **read_path(where, one, ["name", "wide", "mirror", *more], 2, kind == "free")}
            for key, limits in (("wide", {"above": 0}), ("thick", {"above": 0}), ("off", {"least": 0}), ("blend", {"least": 0})):
                if key in one or key == "wide":
                    s[key] = numbers(f'{where}: "{key}"', one.get(key), **limits) * unit_
            numbers(f'{where}: "high"', s["high"], above=0, most=1)
            numbers(f'{where}: "tip"', s["tip"], above=0, most=1)
            if s["leans"] not in (None, "left", "right"):
                raise Unreadable(f'{where}: "leans" must be "left" or "right" (looking along the path, skin below).')
            s.setdefault("thick", s["wide"] * FLATTER)
            s.setdefault("blend", s["thick"] * 0.3)
            found[kind].append(s)
    found["fill"] = said.get("fill", [])
    if not isinstance(found["fill"], list):
        raise Unreadable('"fill" must be a list of soft shapes, as in glopper tool clay-from-shapes.')
    return found


def check_sizes(said, skin_):
    """Refuse a size or a place in the open that is far larger than the clay, which would fill the memory. Most often it is in another unit."""
    most, found = LARGEST * skin_.rough, [(f'"{key}"', said[key]) for key in ("thick", "deep", "grain") if said[key]]
    if said["wave"] is not None:
        found.append(('"wave"', said["wave"].max()))
    found += [('"hold": the thickness', thick) for _, thick in said["hold"]]
    found += [(f'"flow": "{key}"', said["flow"][key]) for key in ("wide", "long") if said["flow"] and said["flow"][key]]
    for s in said["clumps"] + said["free"]:
        found += [(f'{s["name"]}: "{key}"', s[key]) for key in ("wide", "thick", "off", "blend")]
    away = [(what, at * said["unit"]) for s in said["free"] for what, view, at in s["places"] if view == "space"]
    for s in said["fill"]:
        limb = s["kind"] == "limb"
        found.append((f'{s["where"]}: a size', (s["points"][:, 3:] if limb else s["points"]).max()))
        found.append((f'{s["where"]}: "blend"', s["blend"]))
        away += [(s["where"], at) for at in (s["points"][:, :3] + s["at"] if limb else [s["at"]])]
    for what, size in found:
        if size > most:
            raise Unreadable(f'{what} is {length(size, 2)}, far too large for {skin_.part.title}. Check the value and "unit" (meters by default).')
    for what, at in away:
        if (far := np.linalg.norm(at - skin_.points.mean(0))) > most:
            raise Unreadable(f'{what} lies {length(far, 2)} from {skin_.part.title}. Check the coordinates and "unit" (meters by default).')


def read_grows(given, count):
    """The stretch of an edge where hair grows back from it, as its first and last place."""
    if given in (None, False):
        return None
    if given is True:
        return 1, count
    ends = numbers('"grows"', given, 2).astype(int) if isinstance(given, list) else [0, 0]
    if list(ends) != given or not 1 <= ends[0] < ends[1] <= count:
        raise Unreadable(f'"grows" must be true or [first, last] point numbers on "edge", e.g. [1, 5] (1 to {count}).')
    return tuple(ends)


def read_flow(given, unit_, grows):
    """Which way the hair runs, for clumps the tool lays by itself."""
    if not isinstance(given, dict):
        raise Unreadable('"flow" needs {"start": [across, up, view]}, "gather", or an "edge" with "grows".')
    known('"flow"', given, ["start", "turn", "sweep", "gather", "wide", "long"])
    found = {}
    for key in ("start", "gather"):
        at = given.get(key)
        if at is not None and (not isinstance(at, list) or not at):
            raise Unreadable(f'"flow": "{key}" must be a place, [across, up, view]' + (', or a list of places for a parting.' if key == "start" else "."))
        found[key] = read_path(f'"flow": "{key}"', {"at": at if isinstance(at[0], list) else [at]}, [], 1)["places"] if at else None
    if not found["start"] and not found["gather"] and not grows:
        raise Unreadable('"flow" needs "start", "gather", or an "edge" with "grows".')
    for key in ("wide", "long"):
        found[key] = numbers(f'"flow": "{key}"', given[key], above=0) * unit_ if key in given else None
    found["turn"] = numbers('"flow": "turn"', given.get("turn", TURN if len(found["start"] or ()) == 1 else 0), least=-90, most=90)
    found["sweep"] = numbers('"flow": "sweep"', given.get("sweep", 0), least=-90, most=90)
    return found


def read_path(where, given, more, least, free=False):
    """A line of places. Each is two numbers on the ruler of "from", or carries its own view or picture as a third."""
    if not isinstance(given, dict):
        raise Unreadable(f'{where} needs "from" and "at".')
    known(where, given, ["from", "at", *more])
    if not isinstance(given.get("at"), list) or len(given["at"]) < least or not all(isinstance(at, list) for at in given["at"]):
        raise Unreadable(f'{where}: "at" needs a list of {least} or more places.')
    if not isinstance(given.get("mirror", False), bool):
        raise Unreadable(f'{where}: "mirror" must be true or false.')
    places = []
    for i, at in enumerate(given["at"], 1):
        what = f"{where}: place {i}"
        if free and len(at) == 3 and not isinstance(at[2], (str, list)):
            places.append((what, "space", numbers(what, at, 3)))
            continue
        view = at[2] if len(at) == 3 else given.get("from")
        if view is None:
            raise Unreadable(f'{what} needs a view: set "from" on the path, or add a 3rd entry like "left" or "front.png".')
        if isinstance(view, list):
            view = tuple(numbers(f"{what}: the view", view, 2).tolist())
        elif not isinstance(view, str) or view not in VIEWS and "." not in view:
            raise Unreadable(f'{what}: unknown view "{view}". Use {", ".join(VIEWS)}, [yaw, elevation], a marks picture or a sheet.')
        places.append((what, view, numbers(what, at[:2], 2)))
    return {"places": places, "mirror": given.get("mirror", False)}


def read_fill(given, unit_, grain):
    """The soft shapes that belong to the mass. A mirrored one becomes two."""
    found = []
    for i, one in enumerate(given, 1):
        s = read_shape("fill", i, one, grain / unit_)
        if not s["soft"] or s["cut"]:
            raise Unreadable(f'{s["where"]}: "fill" only takes a limb, ball or box with "blend", and cannot cut.')
        s.update({key: s[key] * unit_ for key in LENGTHS & s.keys()})
        found.append(s)
        if s["mirror"]:
            flip = np.array([-1, 1, 1])
            points = s["points"] * [-1, 1, 1, 1, 1, 1] if s["kind"] == "limb" else s["points"]
            found.append({**s, "points": points, "at": s["at"] * flip, "turn": s["turn"] * -flip})
    return found


# The skin

class Skin:
    """The clay the hair grows on."""

    def __init__(self, part, others):
        self.part, (points, faces) = part, part.welded
        solid = Manifold(Mesh(points.astype("f4"), faces.astype("u4")))
        if solid.status() != Error.NoError or not solid.volume() > 0:
            raise Unreadable(f"{part.title} is not a closed surface. Close it first (glopper tool file-summary shows open edges).")
        self.rough, self.all = float(np.linalg.norm(np.ptp(points, 0))) / 3, [part, *others]
        mesh = solid.refine_to_length(self.rough / 40).to_mesh()
        self.points, self.faces = mesh.vert_properties.astype(float), mesh.tri_verts.astype(int)
        normal = facing(self.points, self.faces)
        self.areas = np.linalg.norm(normal, axis=1) / 2
        self.ways = unit(np.stack([np.bincount(self.faces.ravel(), np.repeat(n, 3), len(self.points)) for n in normal.T], 1))
        self.ends = sides(self.faces, len(self.points))[1]
        self.real, self.ear, self.soft = self.points, np.zeros(len(self.points), bool), np.zeros(len(self.points))

    def flatten(self, line, size, times=1):
        """Move what stands out near a line, such as an ear, down to the clay it grows on, so that the line and the hair can run straight over it. `times` is how much coarser."""
        round_ = self.round = EAR * size
        grid = Grid(line.min(0) - 2 * round_, line.max(0) + 2 * round_, times * CLOSE * size)
        # How far every place is from the clay: roughly, and well where a ball just fits.
        wide = grid.coarser()
        far = finer(nearest(wide.places(np.arange(wide.size.prod())), self.points)[1].reshape(wide.size), COARSE, grid.size).ravel()
        level = np.where(self.holds_all(grid), -1, 1) * far
        rows = np.flatnonzero(np.abs(level + round_) < 0.8 * wide.grain)
        level[rows] = -nearest(grid.places(rows), self.points, 2 * wide.grain)[1]
        # The clay without its thin parts: everything a ball of this size reaches that stays inside it.
        core = (level + round_).reshape(grid.size).astype("f4")
        for axis in range(3):
            for end in (0, -1):
                np.moveaxis(core, axis, 0)[end] = round_
        core = skin(core, grid.first, grid.grain)[0].astype(float)
        if not len(core):
            return
        rows = np.flatnonzero((level >= -round_) & (level < 4 * grid.grain))
        level[rows] = nearest(grid.places(rows), core)[1] - round_
        level = level.reshape(grid.size)
        low, high = (grid.first + 1) * grid.grain, (grid.first + grid.size - 2) * grid.grain
        inside = np.flatnonzero(((self.points > low) & (self.points < high)).all(1))
        self.up = np.zeros(len(self.points))
        self.up[inside] = grid.at(level, self.points[inside])
        out = self.up > STANDS * size
        group = joined(len(self.points), self.ends[out[self.ends].all(1)])
        close = nearest(self.points, line)[1] < 1.5 * round_
        self.ear = out & np.isin(group, np.unique(group[out & close]))
        if not self.ear.any():
            return
        around = np.flatnonzero((nearest(self.points, self.points[self.ear])[1] < round_ / 2) & (self.up > 0))
        self.plain = grid, level, low, high
        self.points = self.points.copy()
        self.points[around] = self.under(self.points[around])
        self.ways[around] = grid.out(level, self.points[around])

    def under(self, places):
        """Where places on an ear, or whatever stands out, lie on the clay under it."""
        if not self.ear.any():
            return places
        grid, level, low, high = self.plain
        near = nearest(places, self.real[self.ear])[1] < self.round
        moved = places[near]
        for _ in range(8):
            moved = np.clip(moved, low, high)
            moved = moved - grid.out(level, moved) * grid.at(level, moved)[:, None]
        places = places.copy()
        places[near] = moved
        return places

    def around_ears(self, size):
        """Hair goes on to where an ear begins, and thins out there. One that lies in the hair is covered by it."""
        if not self.ear.any():
            return
        a, b = self.ends[self.ear[self.ends].sum(1) == 1].T
        a, b = np.where(self.ear[a], a, b), np.where(self.ear[a], b, a)
        share = ((self.up[a] - STANDS * size) / np.maximum(self.up[a] - self.up[b], 1e-9))[:, None]
        root = self.points[a] + np.clip(share, 0, 1) * (self.points[b] - self.points[a])
        group = joined(len(self.points), self.ends[self.ear[self.ends].all(1)])
        for one in np.unique(group[a]):
            if (self.within[b[group[a] == one]] > 0).mean() > 0.9:
                back = nearest(self.real, self.real[group == one])[1] < EAR * size / 2
                self.points[back], self.ear[group == one] = self.real[back], False
                root = root[group[a] != one]
                a, b = a[group[a] != one], b[group[a] != one]
        if not len(root):
            return
        near = nearest(self.points, root)[1]
        self.soft = np.exp(-(near / (FADE * size)) ** 2)
        gap_ = (EAR * size - np.maximum(-self.within, 0) - near) / 2
        self.within = np.minimum(np.maximum(self.within, gap_), np.where(self.ear, -near, near))
        self.hair = self.within > 0

    def split(self, lines, inside):
        """Find the skin inside the closed lines, and how far every point of the skin is from them, above zero inside."""
        line = np.concatenate(lines)
        along = np.concatenate([np.roll(some, -1, 0) - np.roll(some, 1, 0) for some in lines])
        left = unit(np.cross(self.ways[nearest(line, self.points)[0]], along))
        # A band around the lines, as wide as the triangles there, that no step from point to point can jump over.
        long, reach = np.linalg.norm(self.points[self.ends[:, 0]] - self.points[self.ends[:, 1]], axis=1), np.zeros(len(self.points))
        np.maximum.at(reach, self.ends.ravel(), long.repeat(2))
        at, far = nearest(self.points, line)
        free = far > np.maximum(reach, 1.5 * np.linalg.norm(along, axis=1).max() / 2)
        group = joined(len(self.points), self.ends[free[self.ends].all(1)])
        side = ((self.points - line[at]) * left[at]).sum(1) > 0
        seed = np.flatnonzero(free)[nearest(inside[None], self.points[free])[0][0]]
        self.hair = free & (group == group[seed])
        beside_ = free & (far < 3 * np.maximum(reach, 0.01 * self.rough))
        which = side[beside_ & self.hair].mean() if (beside_ & self.hair).any() else 0.5
        if self.hair[beside_].mean() > 0.85:
            raise Unreadable('Close "edge" (hair leaks outside it): end at the start, or with "mirror": true start and end at x = 0.')
        self.hair |= ~free & (side == (which > 0.5))
        self.size = float(np.sqrt(self.areas[self.hair[self.faces].all(1)].sum()))
        self.within = far * np.where(self.hair, 1, -1)

    def holds_all(self, grid):
        """Which points of a grid lie in the clay: those with more of its surface in front that faces them from outside than from inside."""
        # A little to the side, so no line runs right through an edge.
        corners = self.points[self.faces] / grid.grain - grid.first - (1.3e-5, 2.7e-5, 0)
        low, high = np.ceil(corners[..., :2].min(1)).astype(int), np.floor(corners[..., :2].max(1)).astype(int)
        low, high = np.maximum(low, 0), np.minimum(high, grid.size[:2] - 1)
        use = (high >= low).all(1)
        corners, low, count = corners[use], low[use], (high - low + 1)[use]
        face, step = spread(count.prod(1))
        x, y = low[face, 0] + step // count[face, 1], low[face, 1] + step % count[face, 1]
        a, b, c = (corners[face, k, :2] - np.stack([x, y], 1) for k in range(3))
        weight = np.stack([b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0], c[:, 0] * a[:, 1] - c[:, 1] * a[:, 0], a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]], 1)
        area = weight.sum(1)
        hit = (weight * np.sign(area)[:, None] > 0).all(1)
        deep = (weight[hit] * corners[face[hit], :, 2]).sum(1) / area[hit]
        turns = np.zeros((*grid.size[:2], grid.size[2] + 1), int)
        np.add.at(turns, (x[hit], y[hit], np.clip(np.ceil(deep), 0, grid.size[2]).astype(int)), -np.sign(area[hit]).astype(int))
        return np.cumsum(turns, 2)[..., :-1].ravel() > 0

    def thinned(self, grain, reach):
        """Points about a grain apart on the hair and up to `reach` around it. A coarse skin gets more points first."""
        low, high = (f(self.points[self.hair], axis=0) for f in (np.min, np.max))
        use = ((self.points > low - reach) & (self.points < high + reach)).all(1)
        use &= ~self.ear
        values = self.points, self.ways, self.within, self.soft
        found = [value[use] for value in values]
        faces = self.faces[use[self.faces].any(1) & ~self.ear[self.faces].any(1)]
        long = np.linalg.norm(np.roll(self.points[faces], -1, 1) - self.points[faces], axis=2).max(1)
        extra = []
        for count in np.unique(parts := np.ceil(long / (1.5 * grain)).astype(int)):
            if count > 1:
                weight = np.array([(i, j, count - i - j) for i in range(count + 1) for j in range(count + 1 - i)]) / count
                chosen = faces[parts == count]
                extra.append([np.einsum("wk,fk...->fw...", weight, value[chosen]).reshape(-1, *value.shape[1:]) for value in values])
        if extra:
            found = [np.concatenate([a, *b]) for a, b in zip(found, zip(*extra))]
        keep = apart(found[0], grain)
        points, ways, within, soft = (value[keep] for value in found)
        return points, unit(ways), within, soft


def thin(places, step):
    """One place in every cube this wide."""
    return places[apart(places, step)]


def apart(places, step):
    """The rows of places that are about this far apart."""
    where = np.floor((places - places.min(0)) / step).astype(np.int64)
    return np.unique(where @ (2 ** 40, 2 ** 20, 1), return_index=True)[1]


def cells(places, cell, low):
    where = np.floor((places - low) / cell).astype(np.int64) + 1
    return where[:, 0] * 2 ** 40 + where[:, 1] * 2 ** 20 + where[:, 2]


def pairs(places, spots, cell):
    """Every place with every spot in its own cell and the 26 around it, one of those cells at a time: rows of places, in order, and of spots."""
    low = np.minimum(places.min(0), spots.min(0)) - cell
    order = np.argsort(key := cells(spots, cell, low))
    key, here = key[order], cells(places, cell, low)
    for x, y, z in product((-1, 0, 1), repeat=3):
        want = here + x * 2 ** 40 + y * 2 ** 20 + z
        first = np.searchsorted(key, want)
        count = np.searchsorted(key, want, "right") - first
        row, step = spread(count)
        if len(row):
            yield row, order[first[row] + step]


def nearest(places, spots, cell=None, most=np.inf):
    """The nearest spot to every place, and how far it is. Looks among a few spots far apart first, then among those around the best of them,
    unless the place is farther than `most` anyway."""
    best, far, left = np.zeros(len(places), int), np.full(len(places), np.inf), np.arange(len(places))
    sets = {}

    def look(rows, around, wide, step):
        some = sets.setdefault(step, apart(spots, step) if step else np.arange(len(spots)))
        for row, spot in pairs(around, spots[some], wide):
            away = ((places[rows[row]] - spots[some[spot]]) ** 2).sum(1)
            first = np.flatnonzero(np.r_[True, row[1:] != row[:-1]])
            pick = np.flatnonzero(away == np.repeat(np.minimum.reduceat(away, first), np.diff(np.r_[first, len(row)])))
            pick = pick[np.unique(row[pick], return_index=True)[1]]
            closer = pick[away[pick] < far[rows[row[pick]]]]
            far[rows[row[closer]]], best[rows[row[closer]]] = away[closer], some[spot[closer]]
    usual = 1.2 * np.ptp(spots, 0).max() / max(len(spots), 1) ** 0.5
    step = cell / 2.5 if cell else 0
    cell = cell or max(2.5 * usual, 1e-9)
    while len(left):
        look(left, places[left], cell, step)
        done, left, finer_ = left[far[left] <= cell ** 2], left[far[left] > cell ** 2], step
        done = done[far[done] < most ** 2]
        while finer_ and len(done):
            finer_, wide = finer_ / 3 if finer_ > 3 * usual else 0, finer_
            look(done, spots[best[done]], wide, finer_)
        cell *= 2
        step = cell / 2.5
    return best, np.sqrt(far)


# Fields. Every point of a grid holds how far it is from the clay, below zero inside.

class Grid:
    def __init__(self, low, high, grain):
        low, high = np.asarray(low), np.asarray(high)

        def measured(g):
            """In decimals: with a tiny grain a count is too large for a whole number. The cube root of the count, for the same reason."""
            first = (np.floor(low / g) - 3) // COARSE * COARSE
            size = np.ceil(high / g) + 4 - first
            return first, size, np.prod(np.cbrt(size))
        first, size, count = measured(grain)
        if not count <= (most := POINTS ** (1 / 3)):  # nor is it a number at all with the tiniest
            least = grain
            for _ in range(20):
                least = np.prod(np.cbrt(high - low + 8 * least)) / most
            step, advised = 10.0 ** (np.floor(np.log10(least)) - 1), 0
            while not advised or measured(advised)[2] > most:  # the grid starts and ends at whole grains, so one a little coarser can be larger
                least += step
                advised = float(f"{np.floor(least / step) * step:.2g}")
            raise Unreadable(f'Raise "grain" to at least {advised:g} m: the hair volume is too large for this grain.')
        self.grain, self.first, self.size = grain, first.astype(int), size.astype(int)

    def coarser(self):
        """A grid over the same places with one point for every `COARSE` along each side."""
        wide = Grid.__new__(Grid)
        wide.grain, wide.first, wide.size = self.grain * COARSE, self.first // COARSE, (self.size - 1) // COARSE + 2
        return wide

    def places(self, rows):
        return (np.stack(np.unravel_index(rows, self.size), 1) + self.first) * self.grain

    def at(self, values, places):
        """The values between the points of the grid."""
        x = np.clip(places / self.grain - self.first, 0, self.size - 1.001)
        i, t = x.astype(int), x % 1
        total = 0
        for corner in product((0, 1), repeat=3):
            total = total + values[tuple((i + corner).T)] * np.prod(np.where(corner, t, 1 - t), 1)
        return total

    def out(self, values, places):
        """The way out of the clay."""
        step = np.eye(3) * 1.5 * self.grain
        return unit(np.stack([self.at(values, places + by) - self.at(values, places - by) for by in step], 1))


def blurred(values, wide):
    """Averaged over about `wide` points of the grid all around."""
    reach = int(np.ceil(3 * wide))
    weight = np.exp(-0.5 * (np.arange(-reach, reach + 1) / wide) ** 2).astype("f4")
    weight /= weight.sum()
    for axis in range(3):
        padded = np.pad(np.moveaxis(values, axis, 0), [(reach, reach), (0, 0), (0, 0)], mode="edge")
        found = np.empty((len(padded) - 2 * reach, *padded.shape[1:]), "f4")
        for i in range(padded.shape[1]):  # in slices, which stay in the processor's own memory
            some = padded[:, i]
            found[:, i] = sum((some[k:k + len(found)] + some[2 * reach - k:2 * reach - k + len(found)]) * weight[k] for k in range(reach)) + some[reach:reach + len(found)] * weight[reach]
        values = np.moveaxis(found, 0, axis)
    return values


def coarser(values, times):
    """Every so many points of a grid, each the mean of those around it."""
    values = np.pad(values, [(times // 2, times + times // 2)] * 3)
    for axis in range(3):
        values = np.moveaxis(values, axis, 0)
        count = len(values) // times
        values = np.moveaxis(values[:count * times].reshape(count, times, *values.shape[1:]).mean(1), 0, axis)
    return values


def finer(values, times, size):
    """A grid with that many points for each, up to a size."""
    for axis, count in enumerate(size):
        x = np.arange(count) / times
        i = np.minimum(x.astype(int), values.shape[axis] - 2)
        t = np.expand_dims((x - i).astype("f4"), tuple(k for k in range(3) if k != axis))
        values = values.take(i, axis) * (1 - t) + values.take(i + 1, axis) * t
    return values


def place(at):
    """For a message, ready to paste."""
    return (np.round(np.asarray(at, float), 3) + 0.0).tolist()


def rise(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def both(a, b, soft):
    """The higher of two, melted over `soft`."""
    return np.maximum(a, b) + np.maximum(soft - np.abs(a - b), 0) ** 2 / (4 * np.maximum(soft, 1e-9))


class Mass:
    """Hair without its clumps: how thick it is over every place of the skin."""

    def __init__(self, skin_, said, grain):
        self.said, self.grain, self.skin = said, grain, skin_
        self.usual = said["thick"] or THICK * skin_.size
        self.least, self.most = THINNEST * self.usual, max(THICKEST * skin_.size, 1.5 * self.usual)
        self.taper = TAPER * self.usual
        self.fill = said["fill"]
        spots = skin_.points[skin_.hair]
        self.spots = thin(spots, APART * skin_.size)
        self.over = np.full(len(self.spots), self.usual)
        self.held, self.holds = np.zeros(len(self.spots)), np.zeros(len(self.spots))
        near = np.exp(-(gap(self.spots, self.spots) / (APART * skin_.size)) ** 2)
        self.beside = near / near.sum(1, keepdims=True)

    def hold(self, places, thick):
        """Keep the hair this thick around these places."""
        weight = np.exp(-(gap(self.spots, places) / (HELD * self.skin.size)) ** 2)
        self.holds = np.clip(1.5 * weight.max(1), 0, 1)
        self.held = weight @ thick / np.maximum(weight.sum(1), 1e-12)
        self.over = self.over * (1 - self.holds) + self.held * self.holds

    def full(self, places):
        """How thick the hair is away from its edge."""
        found = np.empty(len(places))
        for rows in np.array_split(np.arange(len(places)), len(places) // 20000 + 1):
            weight = np.exp(-(gap(places[rows], self.spots) / (ACROSS * self.skin.size)) ** 2) + 1e-12
            found[rows] = weight @ self.over / weight.sum(1)
        return found

    def thick(self, full, within, soft):
        """How thick it is, given how far inside the edge a place is. A grain at the edge, or nothing where it is soft, and below zero outside."""
        deep = np.clip(within / self.taper, 0, 1)
        least = self.grain * (1 - soft)
        return np.where(within < 0, least + 3 * within, np.maximum(full * (np.sqrt(1 - (1 - deep) ** 2) * (1 - soft) + deep * soft), least))

    def fit(self, views, cut=None):
        """Change the thickness until the mass reaches the traced outlines. `cut` is a mass and its field once clumps are cut into it, to count what they take away: up to twice as deep as the hair can still grow."""
        size = self.skin.size
        rows = np.flatnonzero(self.skin.within > 0)
        rows = rows[apart(self.skin.points[rows], 0.012 * size)]
        places, ways, within, soft = (value[rows] for value in (self.skin.points, self.skin.ways, self.skin.within, self.skin.soft))
        weight = np.exp(-(gap(places, self.spots) / (ACROSS * size)) ** 2)
        weight /= weight.sum(1, keepdims=True)
        spots, reach = np.concatenate([places, self.fixed()]), gap(places, self.spots)
        pull = np.exp(-(reach / (0.052 * size)) ** 2)
        less, most = 0, self.most
        if cut:
            grid, level, most = cut[0].grid, cut[1], np.minimum(self.over + cut[2] / 2, self.most)
            on = places + ways * np.maximum(self.thick(weight @ self.over, within, soft), 0)[:, None]
            less = np.clip(grid.at(level, on) - grid.at(cut[0].level, on), -self.usual, self.usual)
        for again in ((True,) if cut else (False, True)):
            for _ in range(ROUNDS // 2):
                spots[:len(places)] = places + ways * (np.maximum(self.thick(weight @ self.over, within, soft), 0) - less)[:, None]
                total, count = np.zeros(len(self.spots)), np.full(len(self.spots), 0.25)
                seen = np.zeros(len(self.spots))
                for view in views:
                    for short, _, _, own in view.against(spots, len(places)):
                        fine = np.isfinite(short) & (own >= 0)
                        add = pull[own[fine]] * view.trust * 3
                        total, count, seen = total + short[fine] @ add, count + add.sum(0), seen + add.sum(0)
                over = np.clip(self.over + 0.8 * total / count, self.least, most)
                over = 0.8 * over + 0.2 * self.beside @ over
                self.over = over * (1 - self.holds) + self.held * self.holds
            if not again and seen.any():  # what no picture shows is as thick as the rest
                usual, seen = seen @ self.over / seen.sum(), seen / (seen + 0.5)
                self.over = (self.over * seen + usual * (1 - seen)) * (1 - self.holds) + self.held * self.holds

    def fixed(self):
        """Places on the fill, which the outlines see too."""
        if not self.fill:
            return np.zeros((0, 3))
        found = []
        for s in self.fill:
            low, high = self.box([s])
            grid = Grid(low, high, max(np.max(high - low) / 40, self.grain))
            found.append(skin(field([(a - 9 * grid.grain, b + 9 * grid.grain, far) for a, b, far in spans(s, grid.grain)], 9 * grid.grain, grid.first, grid.size, grid.grain), grid.first, grid.grain)[0])
        return thin(np.concatenate(found).astype(float), 0.012 * self.skin.size)

    def box(self, shapes):
        ends = [(low, high) for s in shapes for low, high, _ in spans(s, self.grain)]
        return np.min([low for low, _ in ends], 0), np.max([high for _, high in ends], 0)

    def build(self, grain, more=()):
        """The field of the mass on a grid of its own, with room for `more` places."""
        size, times = self.skin.size, COARSE
        room = self.over.max() + 0.03 * size
        some = self.skin.points[self.skin.hair]
        ends = [some - room, some + room, *more, *(np.array(self.box(self.fill)) + [[-room / 2], [room / 2]] if self.fill else ())]
        ends = np.concatenate([np.atleast_2d(e) for e in ends])
        grid = Grid(ends.min(0), ends.max(0), grain)
        points, ways, within, soft = self.skin.thinned(grain, room + 0.1 * size)
        full = self.full(points)
        wide = grid.coarser()
        nodes = wide.places(np.arange(wide.size.prod()))
        at, far = nearest(nodes, points, 2 * times * grain, room)
        far = np.where(self.skin.holds_all(wide), -far, far)
        values = [finer(v.reshape(wide.size).astype("f4"), times, grid.size) for v in (far, within[at], full[at], soft[at])]
        # Close to the skin every point counts, a little averaged over the skin around it.
        rows = np.flatnonzero(np.abs(values[0].ravel()) < (times + 0.8) * grain)
        close, (top, *under) = grid.places(rows), np.zeros((5, len(rows)))
        for row, spot in pairs(close, points, times * grain):
            step = close[row] - points[spot]
            weight = ((step ** 2).sum(1) + (0.8 * grain) ** 2) ** -2.0
            top += np.bincount(row, weight, len(rows))
            for total, value in zip(under, ((step * ways[spot]).sum(1), within[spot], full[spot], soft[spot])):
                total += np.bincount(row, weight * value, len(rows))
        hit = top > 0
        for value, total in zip(values, under):
            value.ravel()[rows[hit]] = total[hit] / top[hit]
        self.grid, (self.far, self.within, self.deep, self.soft) = grid, values
        thick = self.thick(self.deep, self.within, self.soft).astype("f4")
        level = blurred(self.far - thick, 2 * GRAIN * size / grain if grain < GRAIN * size * 1.5 else 1)
        self.hair, self.grown = np.maximum(thick, 0), level
        for s in self.fill:
            reach = s["blend"] + 4 * wide.grain
            d = field([(low - reach, high + reach, far) for low, high, far in spans(s, wide.grain)], reach, wide.first, wide.size, wide.grain)
            d = finer(np.minimum(d, reach), times, grid.size)
            level = -both(-level, -d, s["blend"])
            self.hair = np.maximum(self.hair, np.where(d < 3 * grain, np.clip(self.far, 0, 1.5 * self.usual), 0))
        self.level = level.astype("f4")
        return self


# Places

class Eyes:
    """Finds places on the clay from what is seen in views, pictures and sheets."""

    def __init__(self, folder, views, size, unit_):
        self.folder, self.views, self.size, self.unit = folder, {view.name: view for view in views}, size, unit_

    def look(self, what, view, at):
        """The camera, the size of its picture and the pixel there."""
        if isinstance(view, tuple) or view in VIEWS:
            camera = Camera(*(VIEWS[view] if isinstance(view, str) else view))
            return camera, (1, 1), camera.project(np.sum([a * self.unit * way for a, (_, way) in zip(at, camera.ruler())], 0)[None], (1, 1))[0, :2]
        if view in self.views:
            view = self.views[view]
            return view.camera, view.size, (view.size[0] - at[0], at[1]) if view.picture.info["mirrored"] else at
        for pixel, _, camera, size, *_ in on_sheet(at, self.folder / view, True):
            return camera, size, pixel
        raise Unreadable(f"{what} misses all clay views in {view}. Read pixels from the top-left corner of the whole sheet.")

    def seen_from(self, spots, parts):
        """The named view that shows most of these spots, and where the first of them is there. Nothing if none does."""
        best, most = None, 0
        for view, angle in VIEWS.items():
            camera = Camera(*angle)
            over = seen_at(parts, camera, (1, 1), camera.project(spots, (1, 1))[:, :2]) - spots
            if (seen_ := np.abs((over * camera.toward(spots)).sum(1)) < 1e-3 * self.size).sum() > most:
                best, most = (view, [spots[seen_.argmax()] @ way / self.unit for _, way in camera.ruler()]), seen_.sum()
        return best

    def hidden(self, spots, pixels, camera, size, before):
        """Which of these spots lie behind the parts `before` them. Each pixel has one, or several to choose from."""
        over = seen_at(before, camera, size, pixels).reshape(-1, *[1] * (spots.ndim - 2), 3) - spots if before else np.full(spots.shape, np.nan)
        return (over * camera.toward(spots)).sum(-1) > HIDDEN * self.size

    def unseen(self, what, view, thing, spots, parts):
        """What to say where these spots, the nearest ones, are all hidden in that view."""
        there = self.seen_from(spots, parts)
        return Unreadable(f"{what}: {view} cannot place it, as {thing} is hidden there." + (f' It is visible from "{there[0]}" at {place(there[1])}.' if there else ""))

    def land(self, places, parts, thing, before=()):
        """Where they are on these parts. What lies behind the parts `before` them is not seen, so a place beside the hair on one side of a head is never one on the other."""
        found = []
        looks, alike = [None if view == "space" else self.look(what, view, at) for what, view, at in places], {}
        for n, look in enumerate(looks):
            if look:
                alike.setdefault(str(look[:2]), []).append(n)
        spots, missed = np.full((len(places), 3), np.nan), np.zeros(len(places), bool)
        for some in alike.values():  # all in one view at once
            (camera, size, _), pixels = looks[some[0]], np.array([looks[n][2] for n in some])
            spots[some] = seen_at(parts, camera, size, pixels)
            missed[some] = ~np.isfinite(spots[some]).all(1) | self.hidden(spots[some], pixels, camera, size, before)
        for (what, view, at), look, spot, miss in zip(places, looks, spots, missed):
            if not look:
                found.append(at * self.unit)
                continue
            camera, size, pixel = look
            if miss:
                every = np.concatenate([p.points for p in parts])
                xyz = camera.project(every, size, clay=True)
                off = np.nan_to_num(np.linalg.norm(xyz[:, :2] - pixel, axis=1), nan=np.inf)
                if not np.isfinite(off).any():
                    ahead = ((every - camera.center) @ camera.axes()[:, 2] < camera.away).any()
                    raise Unreadable(f'{what}: {view} cannot place it, as {thing} lies {"too close to" if ahead else "behind"} the camera of that picture. Use another picture or a named view (such as "front" or "left").')
                if before:
                    order = np.flatnonzero(np.isfinite(off))
                    for some in np.array_split(order[off[order].argsort()], max(len(order) // 200, 1)):  # the nearest ones first
                        if not (away := self.hidden(every[some], xyz[some, :2], camera, size, before)).all():
                            off = np.where(np.isin(np.arange(len(off)), some[~away]), off, np.inf)
                            break
                    else:
                        raise self.unseen(what, view, thing, every[order[off[order].argsort()][:200]], [*parts, *before])
                near = np.flatnonzero(off < off.min() * 1.02 + 1e-3 * self.size * size[1] / camera.height)
                near = near[xyz[near, 2].argmax()]
                away = off.min() * camera.height / size[1]
                if away > SHORT * self.size:
                    there = [every[near] @ way / self.unit for _, way in camera.ruler()] if size == (1, 1) else None
                    raise Unreadable(f"{what} misses {thing} by {length(away, 2)}." + (f" Nearest in that view: {place(there)}." if there else " Re-read the pixel."))
                spot = every[near]
            found.append(spot)
        return np.array(found)


def closed_line(where, spots, mirror, size, skin_):
    """The edge as places close together all around, on the skin."""
    if mirror:
        for end in (0, -1):
            if abs(spots[end, 0]) > SHORT * size:
                raise Unreadable(f'Put the {"last" if end else "first"} point of mirrored {where} on x = 0 (now x = {spots[end, 0]:.3g}): use [0, ..., "front"], "back", "top" or "bottom".')
            spots[end, 0] = 0
        line = curve(spots, size / 400)
        line = np.concatenate([line, line[-2:0:-1] * [-1, 1, 1]])
    else:
        line = curve(np.concatenate([spots, spots[:1]]), size / 400)[:-1]
    line = skin_.under(line)
    for _ in range(2):
        at = nearest(line, skin_.points)[0]
        line = line - skin_.ways[at] * ((line - skin_.points[at]) * skin_.ways[at]).sum(1)[:, None]
    jump = np.linalg.norm(np.roll(line, -1, 0) - line, axis=1)
    if jump.max() > JUMP * size:
        at = line[jump.argmax()] * ([-1, 1, 1] if mirror and np.sign(line[jump.argmax(), 0]) != np.sign(np.median(spots[:, 0])) else 1)
        near = np.sort(np.linalg.norm(spots - at, axis=1).argsort()[:2]) + 1
        raise Unreadable(f"Add a point or route {where} around what sticks out between places {near[0]} and {near[1]} (near {place(at)}): it jumps across a gap.")
    return line


def on_mass(where, spots, mass, sink=0):
    """A smooth path through these places that stays on the mass."""
    grid, size = mass.grid, mass.skin.size
    for i, (a, b) in enumerate(pairwise(spots), 1):
        if np.linalg.norm(b - a) < 2 * GRAIN * size:
            raise Unreadable(f"{where}: places {i} and {i + 1} are at the same spot. Move or remove one.")
        if grid.at(mass.level, (a + b)[None] / 2)[0] < -0.22 * size:
            raise Unreadable(f"Add a point between places {i} and {i + 1} of {where}: they lie on opposite sides.")
    path = curve(spots, grid.grain)
    long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    path = even(path, max(int(long / (TURNS * size)), 8))
    for _ in range(3):
        for _ in range(3):
            path = path - grid.out(mass.level, path) * grid.at(mass.level, path)[:, None]
        padded = np.concatenate([2 * path[:1] - path[3:0:-1], path, 2 * path[-1:] - path[-2:-5:-1]])
        path = np.stack([np.convolve(x, np.array([1, 3, 6, 7, 6, 3, 1]) / 27, "valid") for x in padded.T], 1)
        path = even(path, len(path))
    return even(curve(path, grid.grain), max(int(long / (2.5 * grid.grain)), 8))


def beside(places, path, out):
    """Where along the path every place is, from 0 to 1 and beyond, how far to its right, and how far out."""
    at = np.concatenate([gap(some, path).argmin(1) for some in np.array_split(places, len(places) // 50000 + 1)])
    way = unit(np.gradient(path, axis=0))
    out = unit(out - way * (out * way).sum(1, keepdims=True))
    step, each = places - path[at], np.linalg.norm(np.diff(path, axis=0), axis=1).mean()
    on = (step * way[at]).sum(1) / each
    on = np.where((at == 0) | (at == len(path) - 1), on, np.clip(on, -0.5, 0.5))
    return (at + on) / (len(path) - 1), (step * np.cross(way, out)[at]).sum(1), (step * out[at]).sum(1)


# Clumps

def comb(mass, clumps, usual, deep, wave):
    """Cut wide unequal clumps into the mass. Gives the new field, and how much of the hair lies under none, with a place there.

    Across a clump the crest is near one side, short and steep there, with a long slope on the other, so it seems to lie over its neighbor. Along it,
    the root is low and the end highest. The highest clump wins.
    """
    grid, grain = mass.grid, mass.grid.grain
    rows = np.flatnonzero((mass.level > -deep - 4 * grain) & (mass.level < LIFT * deep + 5 * grain))
    places, count = grid.places(rows).astype("f4"), len(rows)
    roots, calm = np.zeros(count), np.zeros(count)
    high, up, waves, off = np.full(count, -1.0), np.zeros(count), np.zeros(count), np.full(count, 9.0)
    for n, s in enumerate(clumps):
        path, half = s["path"], s["wide"] / 2
        out = grid.out(mass.level, path)
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        lean = s["leans"] and (1 if s["leans"] == "right" else -1) or leaning(path, out)
        room = max(1.8 * half, deep)
        some = np.flatnonzero(((places > path.min(0) - room) & (places < path.max(0) + room)).all(1))
        some = some[np.concatenate([gap(few, path[::4]).min(1) for few in np.array_split(places[some], len(some) // 50000 + 1)]) < 1.8 * half + 6 * grain + deep / 2]
        on, across, above = beside(places[some], path, out)
        within = np.clip(on, 0, 1)
        # A clump that starts at the edge has its full width there and goes on past it, so its root is no knob.
        rooted = grid.at(mass.within, path[:1])[0] < half and grid.at(mass.grown, path[:1])[0] < grid.at(mass.level, path[:1])[0] + 2 * grain
        wide = half * np.interp(within, ALONG, [1, *WIDE[1:]] if rooted else WIDE)
        u = across / wide * lean
        q = np.where(u > CREST, (u - CREST) / (1 - CREST), (CREST - u) / (1 + CREST))
        # The root goes on for half a width, so it reaches the edge of the hair, or its neighbors at a whorl.
        q = np.hypot(q, np.where(on < 0, 0 if rooted else np.minimum((on * long + half) / half, 0), (on - within) * long / (0.7 * half)))
        form = np.where(u > CREST, 1 - np.minimum(q, 1.4) ** STEEP, 1 - np.minimum(q, 1.4) ** GENTLE)
        near = np.abs(above) < deep + 8 * grain
        here = np.where(near & (q < 1.35), s["high"] * np.interp(within, ALONG, HIGH) - 1 + form, -1)
        roots[some] += np.exp(-((places[some] - path[0]) ** 2).sum(1) / half ** 2)
        if rooted:
            calm[some] = np.maximum(calm[some], (1 - rise(on * long / half, 0.3, 1.8)) * (1 - rise(q, 1.1, 1.8)))
        off[some] = np.where(near, np.minimum(off[some], q), off[some])
        if wave is not None:
            wins = here > high[some]
            bend = wave[1] * np.sin(2 * np.pi * within * long / wave[0] + 2.4 * n) * np.clip(form, 0, 1) * rise(within, 0.08, 0.3)
            waves[some] = np.where(wins, bend, waves[some])
        top = np.maximum(high[some], here)
        high[some] = np.where(top < -0.9, top, both(high[some], here, MELT))
        up[some] = np.maximum(up[some], np.where(near, np.maximum(form, 0), 0) * rise(within, 0.55, 0.95) * rise(s["high"], 0.93, 1))
    # Where no clump lies the hair comes back up, so a gap between them is a low swell and not a pit.
    bare = 0.84 * rise(off, 1.1, 1.8) * rise(mass.within.ravel()[rows], 0, mass.taper)
    hair = mass.hair.ravel()[rows]
    skin_ = (np.abs(mass.level.ravel()[rows]) < 0.6 * grain) & (mass.within.ravel()[rows] > mass.taper / 2)
    empty = skin_ & (off > 1.35)
    where = None
    if empty.any():
        some = places[empty]
        cell = np.floor(some / (0.12 * mass.skin.size)).astype(int)
        _, group, many_ = np.unique(cell, axis=0, return_inverse=True, return_counts=True)
        middle = some[group.ravel() == many_.argmax()].mean(0)
        where = some[np.linalg.norm(some - middle, axis=1).argmin()]
    # Where several roots meet, as at a whorl, they close over the skin between them.
    high = np.clip(both(both(high, bare, 0.1), WHORL * rise(roots, 0.9, 2.6), 0.3), 0, 1.05)
    # Where valleys meet from all sides they would make a pit, so nothing goes far below what is around it.
    around, there = (np.zeros(grid.size, "f4") for _ in range(2))
    around.ravel()[rows], there.ravel()[rows] = high, 1
    around, there = (blurred(coarser(x, 3), PIT * usual / grain / 3) for x in (around, there))
    around = finer(around / np.maximum(there, 1e-3), 3, grid.size).ravel()[rows]
    high = both(high, around - PIT_DEEP, 0.1)
    # Thick hair over the edge, as above a forehead, turns under there. Clump ends run out softly on it, or they would tear it.
    full, within, soft = (x.ravel()[rows] for x in (mass.deep, mass.within, mass.soft))
    ease = EASE * (1 - rise(within, 0.5 * mass.taper, 2.5 * mass.taper)) * rise(full, mass.usual, 1.6 * mass.usual)
    high += (around - high) * ease
    dig = np.zeros(grid.size, "f4")
    # Clumps carry the edge of the hair out a little, and valleys take it back.
    feather = mass.taper * np.where(high > LEVEL, FEATHER, BACK) * np.maximum(high - LEVEL, LEVEL - 1.05) * (1 - calm)
    dig.ravel()[rows] = (1 - RAISED - high) * (1 - CALM * calm) * np.minimum(deep, MOST * np.maximum(hair, 0.1 * mass.usual)) - LIFT * deep * up \
        + (mass.thick(full, within, soft) - mass.thick(full, within + feather, soft)) * (1 - rise(mass.grown.ravel()[rows] - mass.level.ravel()[rows], grain, 4 * grain))
    found = mass.level + blurred(dig, 1.2)
    if wave is not None:
        dig[:] = 0
        dig.ravel()[rows] = waves * rise(hair, 0.25 * mass.usual, 0.75 * mass.usual)
        found -= blurred(dig, 1.2)
    return found, empty.sum() / max(skin_.sum(), 1), where


def leaning(path, out):
    """Which side is steep when the source does not say: the lower one, as hair from above lies over hair below. On a path straight down, the outer one."""
    right = np.cross(unit(np.gradient(path, axis=0)), out)
    down = -right[:, 1].mean()
    if abs(down) < 0.2:
        down = (right[:, 0] * np.sign(path[:, 0])).mean()
    return 1 if down >= 0 else -1


def lay_free(s, spots, mass, level):
    """The path of a free piece. Its root goes into the hair, given with its clumps cut, and what lands on clay stands off it more and more."""
    grid, clay = mass.grid, np.minimum(mass.level, mass.far)
    path = curve(spots, grid.grain)
    path = even(path, max(int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / (1.5 * grid.grain)), 8))
    share = np.linspace(0, 1, len(path))
    landed = np.interp(share, np.linspace(0, 1, len(s["places"])), [view != "space" for _, view, _ in s["places"]])
    out = grid.out(clay, path)
    if landed.any():  # it hangs over a step in the clay instead of following it down
        away = unit((out * landed[:, None]).sum(0))
        weight = np.exp(-0.5 * ((share[:, None] - share) / HANG) ** 2)
        for _ in range(4):
            high = path @ away
            path = path + ((weight @ high / weight.sum(1) - high) * landed)[:, None] * away
            short = s["off"] * share + s["thick"] / 2 * rise(share, 0.1, 0.5) - grid.at(clay, path)
            path = path + (np.maximum(short, 0) * landed)[:, None] * away
    above = grid.at(level, path[:1])[0]
    sunk = (1 - rise(share, 0, 0.4)) * (0.6 * s["thick"] + above) * (landed[0] > 0 or above < s["thick"])
    return path - out[:1] * sunk[:, None]


def add_free(level, s, mass):
    """Melt in a free piece: flat and round-edged across, and narrow toward its tip."""
    grid, path, half, thick = mass.grid, s["path"], s["wide"] / 2, s["thick"] / 2
    room = max(half * FREE[0], thick) + ROOT * s["blend"] + 3 * grid.grain
    low, high = (np.clip(np.round(end / grid.grain).astype(int) - grid.first, 0, grid.size) for end in (path.min(0) - room, path.max(0) + room))
    axes = [np.arange(a, b) for a, b in zip(low, high)]
    places = (np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3) + grid.first) * grid.grain
    out = np.ones_like(path) * unit(grid.out(mass.far, path).mean(0)) * 0.4 + grid.out(mass.far, path)
    on, across, above = beside(places, path, out)
    within, long = np.clip(on, 0, 1), np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    # A root is no broader than the hair it grows out of, and one in the open is no broader than the piece.
    around = np.maximum(grid.at(mass.within, path) / half * (s["places"][0][1] != "space"), 1)
    # It narrows evenly, with no step before its tip.
    share = np.linspace(0, 1, 101)
    form = np.interp(share, ALONG, [*FREE, s["tip"]])
    weight = np.exp(-((share[:, None] - share) / EVEN) ** 2)
    form = weight @ form / weight.sum(1)
    part = np.minimum(np.interp(within, share, form + (s["tip"] - form[-1]) * share ** 4), np.interp(within, np.linspace(0, 1, len(path)), around))
    sizes = [half * part, np.maximum(thick * np.minimum(part, 1) ** 0.7, min(1.5 * grid.grain, thick)), np.minimum(half * part, 0.6 * half)]
    ratio = [x / h for x, h in zip((across, above, (on - within) * long), sizes)]
    r = np.sqrt(sum(x ** 2 for x in ratio)) + 1e-6
    d = r * (r - 1) / (np.sqrt(sum((x / h) ** 2 for x, h in zip(ratio, sizes))) + 1e-6)
    box = tuple(slice(a, b) for a, b in zip(low, high))
    melt = s["blend"] * (1 + (ROOT - 1) * (1 - rise(within, 0.1, 0.7))).reshape(level[box].shape)
    level[box] = -both(-level[box], -d.reshape(level[box].shape).astype("f4"), melt)


def cleared(mass, level):
    """Keep the mass off bare skin beside it."""
    grain = mass.grid.grain
    bare = mass.within < -FEATHER * (1.05 - LEVEL) * mass.taper - grain / 2
    off = np.where(mass.far > 0, np.minimum(CLEAR * grain - mass.far, level + 2 * grain), grain)
    level = np.where(bare & (mass.soft < 0.5), np.maximum(level, off), level)
    return level


def shell(mass, level, free):
    """The closed surface of the finished hair."""
    grid, grain = mass.grid, mass.grid.grain
    level = np.maximum(level, -(mass.far + SEAT * grain))
    level = blurred(np.clip(level, -6 * grain, 6 * grain), 0.9)
    points, faces = skin(level, grid.first, grain)
    whole = Manifold(Mesh(points, faces.astype("u4", "C")))
    solids = sorted((s for s in whole.decompose() if s.volume() > 0), key=lambda s: -s.volume())
    if not solids:
        raise Unreadable('Increase "thick" or reduce "grain": no hair surface remained.')
    said = []
    for s in solids[1:]:
        if s.volume() > (4 * grain) ** 3:
            middle = np.reshape(s.bounding_box(), (2, 3)).mean(0)
            close = min(free, key=lambda f: np.linalg.norm(f["path"] - middle, axis=1).min(), default=None)
            if close and np.linalg.norm(close["path"] - middle, axis=1).min() < close["wide"]:
                raise Unreadable(f"Start {close['name']} on the hair or move it closer: it floats loose near {place(middle)}.")
            said.append(f"Dropped loose piece near {place(middle)}: " + ('"fill" pokes out past the edge there.' if mass.fill else "hair is too thin there to stay joined."))
    mesh = solids[0].simplify(FLAT * grain).to_mesh()
    points, faces = mesh.vert_properties.astype(float), mesh.tri_verts.astype(int)
    a, b = sides(faces, len(points))[1].T
    count, now = np.bincount(np.r_[a, b], minlength=len(points))[:, None], points

    def around():
        return np.stack([np.bincount(np.r_[a, b], np.r_[now[b, k], now[a, k]], len(points)) for k in range(3)], 1) / count
    for share in (0.5, -0.52) * 8:
        now = now + share * (around() - now)
    # Where the hair thins out to a knife edge the surface can cross itself. Those spots are smoothed on, a little farther around every time.
    for wide in range(2, 2 + MENDS):
        now = now.astype("f4").astype(float)
        wrong = [np.reshape(spots, (-1, 3)) for spots in surface(Part("Hair", now, faces))[0].values() if len(spots)]
        if not wrong:
            return now, faces, said
        near = nearest(now, thin(np.concatenate(wrong), grain / 2), most=wide * grain)[1] < wide * grain
        for _ in range(4):
            now[near] = (now + 0.6 * (around() - now))[near]
    raise Unreadable(f'Nothing saved: hair crosses itself near {place(wrong[0][0])}. Increase thickness there or reduce "grain".')


# The outlines

class Outline:
    """What one picture says about the edge of the hair."""

    def __init__(self, view, lines, skin_):
        self.view, self.trust, self.lines, self.size = view, view.trust, lines, skin_.size
        middle, each = view.see(np.zeros(7), skin_.points[skin_.hair].mean(0)[None])
        self.each = float(np.ravel(each)[0]) if np.ndim(each) else each
        self.spots = []
        for line in lines:
            some = even(line, max(int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() * self.each / (STEP * skin_.size)), 3))
            out = ways_across(some)
            self.spots.append((some, out if ((some - middle) * out).sum() > 0 else -out))

    def against(self, places, own):
        """While fitting, from places on the clay alone, which is fast but can miss the edge between them. For each line: how far the clay stops short of it
        at each of its places, below zero where it passes it, NaN where there is none; those places; the ways out; and which clay is the outermost, -1 past
        the first `own`."""
        seen_ = self.view.camera.project(places, self.view.size, clay=True)[:, :2]
        found = []
        for spots, out in self.spots:
            aside = out[:, ::-1] * (1, -1)
            far, beside_ = ((way @ seen_.T - (spots * way).sum(1)[:, None]) * self.each for way in (out, aside))
            beside_ = np.abs(beside_)
            far[~((beside_ <= 0.6 * STEP * self.size) & (np.abs(far) <= BESIDE * self.size))] = -np.inf  # also what is not a number
            best = far.argmax(1)
            short = -far[np.arange(len(far)), best]
            mine = far[:, :max(own, 1)].argmax(1)
            short = np.where(np.isfinite(short), short, np.nan)
            found.append((short, spots, out, np.where((best < own) | (short > 0) & np.isfinite(far[np.arange(len(far)), mine]), mine, -1)))
        return found

    def measured(self, parts):
        """How far the edge of these parts goes past each place of the outline, in meters, the way Reference overlay measures it, and those places."""
        span = np.linalg.norm(np.ptp(self.view.pixels, 0))
        found = traced.outlines(parts, self.view.camera, self.view.size, dict(enumerate(self.lines)), span).values()
        return np.concatenate([miss.far for miss in found]) * self.view.camera.height / self.view.size[1], np.concatenate([miss.spots for miss in found])

    def pixel(self, spot):
        wide = self.view.picture.info["mirrored"]
        return f"{wide - spot[0] if wide else spot[0]:.0f}, {spot[1]:.0f}"


def outlines(said, views, skin_):
    found = []
    for view in views:
        if view.name in said:
            wide = view.picture.info["mirrored"]
            if not isinstance(said[view.name] or [], list):
                raise Unreadable(f"{view.name}: an outline must be a list of [x, y] pixels (or a list of such lines).")
            given = pieces(said[view.name])
            if not given:
                raise Unreadable(f"Trace or remove the empty outline for {view.name}.")
            lines = []
            for line in given:
                line = np.array([numbers(f"{view.name}: outline, pixel {k},", at, 2) for k, at in enumerate(line if isinstance(line, list) else [], 1)]).reshape(-1, 2)
                if len(np.unique(line, axis=0)) < 3:
                    raise Unreadable(f"{view.name}: an outline needs three or more different pixels.")
                if (outside := ((line < np.negative(view.size)) | (line > 2 * np.array(view.size))).any(1)).any():
                    raise Unreadable(f"{view.name}: outline pixel {outside.argmax() + 1} lies far outside the picture ({view.size[0]} x {view.size[1]}). Check the pixel coordinates.")
                lines.append(smooth((wide, 0) + line * (-1, 1) if wide else line))
            found.append(Outline(view, lines, skin_))
    return found


def misses(one, parts, name="hair"):
    """In words, how far these parts miss an outline and where."""
    far, spots = one.measured(parts)
    some = np.isfinite(far)
    if not some.any():
        raise Unreadable(f"Check {one.view.name} outline pixels and marks: the outline is nowhere near the {name}.")
    text = f"{one.view.name}: {np.abs(far[some]).mean() * 1000:.1f} mm mean miss"
    for word, sign in (("inside", -1), ("outside", 1)):
        worst = np.nanargmax(sign * far)
        if sign * far[worst] * 1000 > 2:
            text += f", max {sign * far[worst] * 1000:.1f} mm {word} at px {one.pixel(spots[worst])}"
    if some.mean() < 0.9:
        lost = np.flatnonzero(~some)
        text += f"; {len(lost) / len(far):.0%} has no nearby {name} (around px {one.pixel(spots[lost[len(lost) // 2]])})"
    return text + "."


def report(outlines_, hair, skin_, mass):
    """How far the hair misses each outline and where, and where the head itself is to blame."""
    said, write = [], lambda x: f"{x * 1000:.1f}"
    for one in outlines_:
        said.append(misses(one, [hair, *skin_.all]))
        bare, spots = one.measured(skin_.all)
        if np.isfinite(bare).any() and np.nanmax(bare) * 1000 > 1:
            worst = np.nanargmax(bare)
            said.append(f"  Fix the skull (or camera/outline) at px {one.pixel(spots[worst])}: bare head already extends {write(bare[worst])} mm past the outline.")
    thick = mass.over > 0.93 * mass.most
    if thick.any():
        said.append(f'Check the bare skull around {place(mass.spots[mass.over.argmax()])} first (flat or sloping skull hides here): hair needs >{length(mass.over.max(), 2)} thickness vs {length(np.median(mass.over), 2)} elsewhere. If hair truly stands off there, add a "fill".')
    return said


# The picture

def over_picture(one, every, name="Hair"):
    """A picture around its outline, the clay as that camera sees it, and one over the other."""
    spots = np.concatenate(one.lines)
    low, high = spots.min(0), spots.max(0)
    edge = 0.12 * (high - low).max()
    area = *(low - edge), *(high + edge)
    photo, now, zoom = tile(one.view, every, area)
    here, shows = (np.asarray(p.getchannel("A")) > 127 for p in (now, photo))
    over = stacked(photo, here, shows, one.view.picture.getchannel("A").getextrema()[0] == 0)
    draw_lines(over, {str(i): (line - area[:2]) * zoom for i, line in enumerate(one.lines)})
    return [(on_paper(photo), one.view.name), (on_paper(now), name), (over, f"{name} over picture")]


def sheet(outlines_, skin_, mass, hair, clumps, free, head, notes, draft):
    every = [*skin_.all, hair]
    some = np.concatenate([hair.points, skin_.points[skin_.hair]])
    low, high = some.min(0), some.max(0)
    middle, tall = tuple((low + high) / 2), 1.25 * np.linalg.norm(high - low) / 3 ** 0.5 * 1.15
    tall = max(tall, 1.12 * (high - low).max())

    def view(parts, yaw, elevation, lines=()):
        camera = Camera(yaw, elevation, middle, tall)
        shown_ = on_paper(draw(parts, camera, (480, 480)))
        for s in lines:
            way = grid_out(mass, s["path"])
            front = (way * camera.axes()[:, 2]).sum(1) > -0.1
            xy = camera.project(s["path"], (480, 480))[:, :2]
            with pen_over(shown_) as pen:
                for a, b, ok in zip(xy, xy[1:], front):
                    if ok:
                        pen.line([*(a * SMOOTH), *(b * SMOOTH)], LINE, 2 * SMOOTH)
            if front[0]:
                mark(shown_, xy[:1], SPOT)
        names = {s["name"]: camera.project(s["path"][:1], (480, 480))[0, :2] for s in lines if (grid_out(mass, s["path"][:1]) @ camera.axes()[:, 2])[0] > -0.1}
        if names:
            labels(shown_, names)
        return (ruler(shown_, camera, lines=not lines) if elevation in (0, 90) and not lines else shown_), camera.label
    jobs = [(view, every, *angle) for angle in ((0, 0), (90, 0), (180, 0), (-90, 0), (40, 15), (145, 35), (-145, 35), (0, 90))]
    if draft:
        jobs = jobs[:7]
        outlines_ = []
    elif clumps or free:
        bare = Part("Mass", *skin(mass.level.copy(), mass.grid.first, mass.grid.grain))
        jobs += [(view, [*skin_.all, bare], *angle, [*clumps, *free]) for angle in ((0, 20), (90, 20), (180, 20), (-90, 20))]
    with ThreadPoolExecutor(THREADS) as pool:  # a few at a time so the computer stays usable
        rows, tiles = pool.map(lambda one: over_picture(one, every), outlines_), list(pool.map(lambda job: job[0](*job[1:]), jobs))
        rows = [*rows, *in_rows(tiles[:8], 4), *([[(p, f"Mass and paths  {c}") for p, c in tiles[8:]]] if tiles[8:] else [])]
    return page("Hair mass", [head, *notes], rows)


def grid_out(mass, places):
    return mass.grid.out(mass.level, places)


def hair_mass(args):
    begun = time.perf_counter()
    if args.out.suffix.lower() != ".glb":
        raise Unreadable("Output model must end in .glb.")
    if args.show and args.show.suffix.lower() != ".png":
        raise Unreadable("Output picture must end in .png.")
    said, folder = load(args.source), args.source.parent
    places = [at for line in [*said["edge"], *said["clumps"], *said["free"]] for at in line["places"]]
    flow = said["flow"]
    if flow:
        places += [*(flow["start"] or ()), *(flow["gather"] or ())]
    places += [at for at, _ in said["hold"]]
    if said["inside"] is not None:
        places += read_path('"inside"', {"at": [said["inside"]]}, [], 1)["places"]
    sheets = {view for _, view, _ in places if isinstance(view, str) and view != "space" and view not in VIEWS}
    names, views, parts = [], [], read([args.model])
    if args.marks:
        marks = open_marks(args.marks, twice=True)
        names = picture_names([args.marks.parent / given["file"] for given in marks["pictures"]])
    known('"outlines"', said["outlines"], names)
    if wanted := {*said["outlines"], *sheets} & {*names}:
        views = read_views(args.marks, marks, parts, wanted)
    numbers_ = named([said["part"]], parts) if said["part"] else [max(range(len(parts)), key=lambda n: np.ptp(parts[n].points, 0).prod())]
    if len(numbers_) != 1:
        raise Unreadable(f'"part" must name one part. {said["part"]} names {len(numbers_)}.')
    skin_ = Skin(parts[numbers_[0]], [p for n, p in enumerate(parts) if n != numbers_[0]])
    eyes = Eyes(folder, views, skin_.rough, said["unit"])
    lines = [eyes.land(line["places"], [skin_.part], skin_.part.title) for line in said["edge"]]
    every = np.concatenate([spots * side for spots, line in zip(lines, said["edge"]) for side in ([1, 1, 1], [-1, 1, 1])[:1 + line["mirror"]]])
    skin_.flatten(every, WHOLE * np.linalg.norm(np.ptp(every, 0)), 1.6 if args.draft else 1)
    ends = [skin_.under(spots) for spots in lines]
    for n, (spots, line) in enumerate(zip(ends, said["edge"])):
        # An edge can end by naming its first place once more. That place then counts once, but "grows" can still go up to it.
        line["again"] = bool(not line["mirror"] and np.linalg.norm(spots[-1] - spots[0]) < 2 * GRAIN * skin_.rough)
        ends[n] = spots[:len(spots) - line["again"]]
        if len(ends[n]) < 3:
            raise Unreadable('"edge": "at" needs a list of 3 or more places.')
    lines = [closed_line('"edge"', spots, line["mirror"], skin_.rough, skin_) for spots, line in zip(ends, said["edge"])]
    inside = skin_.points[skin_.points[:, 1].argmax()] if said["inside"] is None else eyes.land(places[-1:], [skin_.part], skin_.part.title)[0]
    for spots, given, line in zip(ends, said["edge"], lines):
        given["ends"] = np.sort(gap(spots[[(n - 1) % len(spots) for n in given["grows"]]], line[:len(line) // 2 + 1 if given["mirror"] else None]).argmin(1)) if given["grows"] else None
        if given["again"] and given["grows"] and given["grows"][1] > len(spots):  # to where the line starts again, all the way around
            given["ends"] = np.array([0 if given["grows"][0] == 1 else given["ends"][1], len(line) - 1])
    skin_.split(lines, inside)
    skin_.around_ears(skin_.size)
    eyes.size = skin_.size
    grain = said["grain"] or min(GRAIN * skin_.size, (said["thick"] or 1) / THIN)
    if said["thick"] and said["thick"] < 2 * grain:
        raise Unreadable(f'Set "grain" to {said["thick"] / THIN:.2g} or less: "thick" is under two grains and would break up.')
    fine, grain = grain, grain * (DRAFT if args.draft else 1)
    said["fill"] = read_fill(said["fill"], said["unit"], grain)
    check_sizes(said, skin_)
    mass = Mass(skin_, said, grain)
    if said["hold"]:
        pins = eyes.land([at for at, _ in said["hold"]], [skin_.part], skin_.part.title)
        thick = np.array([thick for _, thick in said["hold"]])
        both_sides = any(line["mirror"] for line in said["edge"])
        mass.hold(*((np.concatenate([pins, pins * [-1, 1, 1]]), np.tile(thick, 2)) if both_sides else (pins, thick)))
    against = outlines(said["outlines"], views, skin_)
    if against:
        mass.fit(against)
    clumps, free, laid = twins(said["clumps"]), twins(said["free"]), []
    if clumps or free or flow:
        first = copy(mass).build(2.5 * fine)
        body = Part("Hair", *skin(first.level.copy(), first.grid.first, first.grid.grain))
        for s in clumps + free:
            on, before = ([body], [skin_.part]) if s in clumps else ([body, *skin_.all], ())
            s["spots"] = eyes.land(s["places"], on, "the hair", before) * ([-1, 1, 1] if s["flip"] else 1)
        if flow:
            if flow["wide"] and flow["wide"] < 10 * fine:
                raise Unreadable(f'"flow": make "wide" at least {length(10 * fine, 2)} or reduce "grain".')
            laid = lay_flow(flow, said["edge"], lines, first, body, clumps, eyes, 6 * fine, None if said["wave"] is None else said["wave"][0])
        room = [s["spots"] + side * (s["wide"] / 2 + s["off"] + s["thick"]) for s in free for side in (-1, 1)]
    notes, drawn = [], len(clumps)
    clumps += laid
    usual = flow and flow["wide"] or float(np.median([s["wide"] for s in clumps] or [0]))
    deep = said["deep"] or DEEP * usual
    if clumps and against and not args.draft:
        for s in clumps:
            s["path"] = on_mass(s["name"], s["spots"], first)
        mass.fit(against, (first, comb(first, clumps, usual, deep, None)[0], deep))
    mass.build(grain, room if free else ())
    level = mass.level
    for s in clumps:
        if s["wide"] < 6 * fine:
            raise Unreadable(f'Make {s["name"]} at least {length(6 * fine, 2)} wide or reduce "grain": too narrow for this grain (belongs in Refinement).')
        s["path"] = on_mass(s["name"], s["spots"], mass)
    if clumps:
        level, empty, where = comb(mass, clumps, usual, deep, said["wave"])
        if empty * 100 > SAID:
            notes.append(f"Add clumps around {place(where)}: {empty:.0%} of the hair had no clump and stayed smooth.")
    level = cleared(mass, level)
    for s in free:
        s["path"] = lay_free(s, s["spots"], mass, level)
        add_free(level, s, mass)
    points, faces, loose = shell(mass, level, free)
    hair = Part("Hair", points, faces)
    notes = report([] if args.draft else against, hair, skin_, mass) + notes + loose
    save(args.out, pack({"Hair": (points, faces)}), args.model)
    head = f"{args.out.name}: {'draft of ' * args.draft}one closed mass" + f" with {many(len(clumps), 'clump')}" * bool(clumps) + f" ({drawn} of them yours)" * bool(laid and drawn) + f"{' and' if clumps else ' with'} {many(len(free), 'free piece')}" * bool(free) \
        + f", {many(len(faces), 'triangle')}, {length(np.median(mass.over), 2)} thick in the middle"
    if args.show:
        picture, note = sheet(against, skin_, mass, hair, clumps, free, head + ".", notes, args.draft), PngInfo()
        note.add_text("views", json.dumps(picture.info.get("views", ()), default=float))
        args.show.parent.mkdir(parents=True, exist_ok=True)
        picture.save(args.show, pnginfo=note)
    return "\n".join([f"{head}, in {time.perf_counter() - begun:.0f} s.", *notes])


def lay_flow(said, edges, lines, mass, body, drawn, eyes, least=0, wave=None):
    """Clumps that follow the hair from where it starts to where it ends, around those that are drawn."""
    size, grid = mass.skin.size, mass.grid
    points = body.points
    flow = Flow(points, body.faces, grid.at(mass.far, points), grid.at(mass.grown, points) - grid.at(mass.level, points) > 2 * grid.grain, grid.at(mass.soft, points) > 0.5, size)
    starts, grows = [], []
    if said["start"]:
        spots = eyes.land(said["start"], [body], "the hair", [mass.skin.part])
        starts.append((spots if len(spots) == 1 else on_mass('"flow": "start"', spots, mass), said["turn"]))
    for edge, line in zip(edges, lines):
        if edge["grows"]:
            first, last = edge["ends"]
            grows.append(np.concatenate([line[first:last + 1], *([line[len(line) - last:len(line) - first + 1]] if edge["mirror"] else [])]))
    if grows:
        starts.append((np.concatenate(grows), said["sweep"]))
    gather = eyes.land(said["gather"], [body], "the hair", [mass.skin.part]) if said["gather"] else None
    paths = [(on_mass(s["name"], s["spots"], mass), s["wide"] / 2) for s in drawn]
    flow.run(starts, gather, paths)
    said["wide"] = said["wide"] or USUAL * size
    long = said["long"] or (9 if gather is not None else LONG) * size  # tied hair runs all the way
    found = []
    for n, s in enumerate(lay(flow, paths, said["wide"], long, wave), 1):
        some = np.linspace(0, len(s["path"]) - 1, max(len(s["path"]) // 4, 3)).astype(int)
        found.append({**s, "name": str(n), "leans": None, "wide": max(s["wide"], least), "spots": s["path"][some]})
    return found


def twins(some):
    """Every piece, and its mirrored copy where it asks for one."""
    return [{**s, "flip": flip, "name": s["name"] + ", mirrored" * flip, "leans": s["leans"] if not flip or not s["leans"] else {"left": "right", "right": "left"}[s["leans"]]}
            for s in some for flip in ([False, True] if s["mirror"] else [False])]


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("model", type=Path, metavar="HEAD.glb")
    ap.add_argument("source", type=Path, metavar="HAIR.json")
    ap.add_argument("--marks", type=Path, metavar="MARKS.json", help="marks file (Reference overlay format) with points on the head and each outlined picture")
    ap.add_argument("--out", type=Path, required=True, metavar="HAIR.glb")
    ap.add_argument("--draft", action="store_true", help="coarser and faster, to check the flow: skips outline misses and draws only the clay")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png", help="draw the hair over each picture and from all sides, plus mass and paths")
    start(hair_mass, ap)
