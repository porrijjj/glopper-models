"""Lay good edge loops onto refined clay to build a light game mesh within a triangle budget.

glopper tool mesh-from-loops CLAY.glb --part Head --loops BLOCKOUT.glb --triangles 36000 --out HeadMesh.glb --show mesh.png
glopper tool mesh-from-loops CLAY.glb --loops woman --as Head --marks marks.json --triangles 36000 --out HeadMesh.glb
glopper tool mesh-from-loops CLAY.glb --loops loops.obj --marks clay-marks.json obj-marks.json --triangles 20000 --out Mesh.glb

Use in Game mesh for faces, hands, bodies and other organic shapes that need clean loops around eyes, mouths and joints.
Refines the loops where the shape needs triangles, up to --triangles (~1.5 min for a head, ~0.5 min for a hand).

Where --loops comes from (best first):
  1. Your fitted Blockout GLB of the base person, before its clay was cut, melted or subdivided (mouth corners land within
     ~0.3 mm, no --marks needed).
  2. woman or man with --marks (without --marks, mouth corners can sit 4 to 8 mm off). Base people fit people only.
  3. A quad .obj file (four-sided faces; triangle meshes are refused). Animals need a quad mesh of their own kind; without
     one, build loops by hand (see glopper guide models/game-mesh).

Details:
  - --marks takes the clay's marks file (same as glopper tool fit-to-marks), plus a second file placing those names on the
    loops (required for .obj, allowed for GLB too). Marks off the clay are skipped and named.
  - --cover takes models hiding clay for good (hair, clothes) in the same place; mesh goes coarse under them and may drop
    bend rows there (everything else stays round and keeps bend rows at joints like wrists and necks, even where straight).
  - --cut names --cover parts (e.g. eyes) behind which mesh is removed; stops if nothing or all clay lies behind them.
  - --dense / --light take a base-person or --marks name, or X,Y,Z, plus radius in meters (repeatable; lids, lips,
    nostrils, nose wings and nails are dense enough already). --light stops at its radius, keeps bend rows (only --cover
    drops them), and reports what it saved and thinned visible clay (triangles, error). The rest stays as it is without
    --light, so the mesh ends up below --triangles; raise that to use the saved triangles elsewhere. --cut, --dense and
    --light affect one side: name both for both.

Output: error on the open surface (median, 95%, 99.9%) and its 4 worst places; a separate "Deep inside" line (when any exist,
visible from under 20% of directions) gives 95% error and the worst deep spot with its visible share (named, not drawn if
hidden); plus triangle shape, open edges/ends, nail fit, skipped marks and crossings. --show draws clay, mesh and triangles
side by side, with close-ups of the worst surface spots and any visible deep spot.

Check after running: nostrils carved deeper after Blockout may not be followed inside; shallow nails lose their sides and
need baking or their own loops; open ends at neck and wrists must meet the neighboring part.
"""
import hold_back  # noqa: F401, before NumPy

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import base_person
from build_clay import pack, save
from camera import open_marks, places_of
from fit_to_marks import untangled
from hold_back import THREADS
from loops import CLOSE, FAR, Clay, Loops, off_patch, out_of, triangles
from model import Part, Unreadable, facing, listed, many, named, read, unit
from nearest import Faces
from picture import LIGHT, Camera, closeness, draw_all, mark, on_paper, options, page, save_sheet, start
from surface import surface
from traced import lines_of, marked_lines

TIMES = 3            # how much more counts where the mesh is dense
# How far around these places of a base person it is, and how much more counts there. Nails are many, and would take all from the wrist.
DENSE = {"upper lid": (1.5, TIMES), "lower lid": (1.5, TIMES), "lips": (2, TIMES), "nostril": (1.2, TIMES), "nose wing": (0.7, TIMES), "nail": (1.3, 1.5)}
SMALL = 0.003        # how much the size of a quad counts there, however well it lies on the clay
INSIDE, UNDER = 0.3, 0.03  # how much counts inside the part's own openings, and under what covers it
SIGHTS, PIXELS, BARELY = 40, 360, 0.02  # looked at from so many sides, this large, and what is too little to count as seen
MOST_MOVED = 0.1, 0.2  # how far a point can go to undo a crossing, and how far if that leaves any
BESIDE = 2           # how far from a crossing the clay itself can be the cause
CUT = 0.5            # how far from what is seen clay is kept where it gets cut away
WORST, CLOSE_UPS, APART = 4, 3, 1.5  # places named on the surface, how many of those are drawn, and how far apart they lie
LINES = 400          # sight lines from each of those
HARDLY = 0.2         # a place that a smaller share of the sides around it sees lies deep inside
ROUND, FINE = 120, 700  # to find those, looked at from so many sides, this large
SPOTS = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4), (1, 1, 0), (0, 1, 1), (1, 0, 1)]) / np.array([[3], [6], [6], [6], [2], [2], [2]])

# A quad whose sides 0 to 3 have smaller quads beside them (1) or not (0), cut so that no gap opens. Corners are 0 to 3, the middles of the sides 4 to 7.
SPLITS = {(0, 0, 0, 0): [(0, 1, 2, 3)], (1, 0, 0, 0): [(0, 4, 3), (4, 2, 3), (4, 1, 2)], (1, 1, 0, 0): [(4, 1, 5), (0, 4, 3), (4, 5, 3), (5, 2, 3)],
          (1, 0, 1, 0): [(0, 4, 6, 3), (4, 1, 2, 6)], (0, 1, 1, 1): [(5, 2, 6), (6, 3, 7), (5, 6, 7), (0, 1, 5, 7)],
          (1, 1, 1, 1): [(4, 5, 6, 7), (7, 0, 4), (4, 1, 5), (5, 2, 6), (6, 3, 7)]}


# What the loops come from

def read_quads(path):
    """The points and faces of an OBJ file. Faces with more sides are cut into quads."""
    points, quads = [], []
    try:
        for line in path.read_text("utf-8", "replace").splitlines():
            word, *rest = line.split() or [""]
            if word == "v":
                points.append([float(x) for x in rest[:3]])
            elif word == "f":
                face = [int(x.split("/")[0]) for x in rest]
                face = [n - 1 if n > 0 else len(points) + n for n in face]
                quads += [[face[0], face[i], face[i + 1], face[i + 2] if i + 2 < len(face) else face[0]] for i in range(1, len(face) - 1, 2)]
    except (OSError, ValueError) as e:
        raise Unreadable(f"Could not read {path.name}: {getattr(e, 'strerror', None) or e}.") from None
    if not quads:
        raise Unreadable(f"{path.name} has no faces.")
    points, quads = np.array(points), np.array(quads)
    if quads.min() < 0 or quads.max() >= len(points):
        raise Unreadable(f"{path.name} has faces with points that are not in the file.")
    if (quads[:, 0] == quads[:, 3]).mean() > 0.5:
        raise Unreadable(f"Most faces in {path.name} are triangles. Export it with its quads: triangles do not show where loops run.")
    used, rows = np.unique(quads, return_inverse=True)
    return points[used], rows.reshape(quads.shape)


def own_points(part, stored):
    """The points of a base person's part as this file has them, in the stored order. None if it is another mesh."""
    points, faces = stored[:2]
    if len(part.faces) != len(faces):
        return None
    rows = np.full(len(points), -1)
    rows[faces.ravel()] = part.faces.ravel()
    own = part.points[rows]
    return own if np.abs(own[faces] - part.points[part.faces]).max() < 1e-6 else None  # a file can have a point several times, at a sharp edge


def person(who, name, own=None):
    """The points and quads of a base person's part, and its named places. With `own`, as a maker has shaped it."""
    stored, (quads, more, other) = base_person.stored(who)[0][name][0], base_person.quads(who, name)
    points = np.concatenate([stored, more])
    used, corners = np.unique(quads, return_inverse=True)
    if own is not None:  # what the file does not have goes along with the points around it
        beside = used[used < len(stored)]
        far = ((more[:, None] - stored[beside]) ** 2).sum(2)
        near = np.argsort(far, 1)[:, :12]
        share = 1 / (np.take_along_axis(far, near, 1) + 1e-8)
        points = np.concatenate([own, more + ((own - stored)[beside[near]] * share[..., None]).sum(1) / share.sum(1)[:, None]])
    said, places = json.loads(base_person.MARKS.read_text("utf-8")), {}
    for word, at in [*((word, [at]) for word, at in said["points"].items()), *said["lines"].items()]:
        if at[0][0].split()[0] == name.split()[0]:
            rows = np.array([row for _, row in at])
            if name[-2:] in (" L", " R"):
                places[word + name[-2:]] = points[rows]
            else:
                left, right = points[rows], points[other[rows]]
                if rows[0] == other[rows[0]]:  # it starts in the middle
                    places[word] = np.concatenate([right[:0:-1], left])
                else:
                    places |= {f"{word} L": left, f"{word} R": right}
    for word, rows in said["nails"].items():
        if word.split()[0] == name.split()[0]:
            places |= {f"nail {n}{name[-2:]}": points[[row]] for n, row in enumerate(rows, 1)}
    return points[used], corners.reshape(quads.shape), places


def loops_for(args, clay):
    """The mesh whose loops are used, the named places on it, whether it has the shape of this clay already, and what to call it."""
    given, name = args.loops, args.part_of or clay.title.split("/")[-1]
    if str(given) in ("woman", "man"):
        parts = base_person.stored(str(given))[0]
        if name not in parts or name.startswith("Eye"):
            raise Unreadable(f"The base person has no part called {name}. Choose one with --as: {listed([part for part in parts if not part.startswith('Eye')])}.")
        return *person(str(given), name), False, f"the base {given}'s {name}"
    if given.suffix.lower() == ".obj":
        if args.part_of:
            raise Unreadable("--as is only for base-person loops, not an OBJ file. Leave --as out.")
        points, quads = read_quads(given)
        return points, quads, {}, False, given.name
    stored, found = base_person.stored("woman")[0], {}
    for part in read([given]):
        own = part.title.split("/")[-1]
        for kind in (own, *stored) if own in stored else stored:
            if not kind.startswith("Eye") and (points := own_points(part, stored[kind])) is not None:
                found.setdefault(own if own in stored else kind, []).append((kind, points))
                break
    if not found:
        raise Unreadable(f"{given.name} has no part with the base person's own points. Give the fitted base person from before its clay was cut, melted or got more triangles; or woman or man with --marks; or an OBJ file with quads.")
    if name not in found:
        if args.part_of or len(found) > 1:
            raise Unreadable(f"{given.name} has no part called {name}. Choose one with --as: {listed(list(found))}.")
        name = next(iter(found))
    if len(found[name]) > 1:
        raise Unreadable(f"{given.name} has {len(found[name])} parts called {name}. Pass a file with only the one for this clay.")
    kind, points = found[name][0]
    return *person("woman", kind, points), True, f"{name} in {given.name}"


def marked(args, parts, places, own):
    """Where the marks files say that names lie: on the clay, whose file has these `parts`, and on the loops, which name some `places` themselves and
    are the part `own`. Then the names that both have but whose part is missing, on the clay and on the loops."""
    if not args.marks:
        return {}, {}, [], []
    there, *more = [open_marks(path, twice=True, bare=True) for path in args.marks]
    named, ones = list(places), places
    if more:
        if plain := args.loops.suffix.lower() != ".glb":
            more[0].pop("model", None)  # nothing can follow to loops that are no GLB
        named = names_in(more[0])
        ones = said_places(args.marks[1], more[0], named, [own] if plain else read([args.loops]))
    both = [name for name in names_in(there) if name in named]
    if not both:
        raise Unreadable(f"{args.marks[0].name} and the loops have no named place in common. " + (f"The loops have {listed(named)}." if named else "Give a second marks file that says where the same names lie on the loops."))
    asked = {name for name, _ in args.dense + args.light}
    there = said_places(args.marks[0], there, [name for name in names_in(there) if name in both or name in asked], parts)
    return there, ones, [name for name in both if name not in there], [name for name in both if name not in ones]


def names_in(marks):
    return [*marks["points"], *lines_of(marks)]


def said_places(path, marks, names, parts):
    """Where these names lie on the model with these parts, each as rows of places. What lies on a part that is not there is left out."""
    found = places_of(path, marks, [name for name in marks["points"] if name in names], parts, {})
    return {name: np.atleast_2d(np.array(at, float)) for name, at in {**found, **marked_lines(path, marks, parts, names)}.items()}


def pairs(there, ones, loops, clay):
    """Numbers of points of the finest level and where on the clay they belong, from the places that both sides name. Also the names left out."""
    rows, goals, off = [], [], []
    points, faces = loops.points, Faces(clay.points[clay.faces])
    for name in (name for name in there if name in ones):
        one, two = ones[name], there[name]
        if len(one) != len(two):
            one, two = (along(line, max(len(one), len(two))) for line in (one, two))
        if np.linalg.norm(faces.nearest(two)[0] - two, axis=1).max() > 0.5 * loops.side:
            off.append(name)
            continue
        row = np.array([((points - place) ** 2).sum(1).argmin() for place in one])
        rows, goals = [*rows, *row], [*goals, *two + points[row] - one]
    keep = np.unique(rows, return_index=True)[1]
    return (np.array(rows, int)[keep], np.array(goals).reshape(-1, 3)[keep]), off


def along(line, count):
    """So many places along a line, evenly."""
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, far[-1], count), far, column) for column in line.T], 1)


# What can be seen

def around(points, step):
    """A box with room for covers that hang well off these points, like wide hair or a coat, and how far apart dots in it lie, in pixels of a look."""
    room = np.linalg.norm(np.ptp(points, 0))
    return points.min(0) - room / 2, points.max(0) + room / 2, step * room / PIXELS


def dots(parts, low, high, step):
    """Places spread evenly over these parts, so close that nothing shows between them. Only those near the box from `low` to `high`."""
    found = []
    for part in parts:
        corners = part.points[part.faces]
        corners = corners[((corners.max(1) > low) & (corners.min(1) < high)).all(1)]
        times = np.ceil(np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1) / step).astype(int)
        for count in np.unique(times[times > 0]):
            i, j = np.divmod(np.arange(count * count), count)
            i, j = np.where(i + j < count, i + 1 / 3, count - i - 1 / 3), np.where(i + j < count, j + 1 / 3, count - j - 1 / 3)
            share = np.stack([count - i - j, i, j], 1) / count
            for some in np.array_split(corners[times == count], (times == count).sum() * count * count // 2_000_000 + 1):
                spots = np.einsum("kj,njd->nkd", share, some).reshape(-1, 3)
                spots = spots[((spots > low) & (spots < high)).all(1)]
                cell = np.floor((spots - low) / step).astype(int) @ (1, 1 << 20, 1 << 40)
                found.append(spots[np.unique(cell, return_index=True)[1]])
    return np.concatenate(found) if found else np.empty((0, 3))


def sight(points, out, *things):
    """How well each point is seen from all around, from 0 to 1, with these places on what may be in the way."""
    low, high = points.min(0), points.max(0)
    middle, tall, n = (low + high) / 2, np.linalg.norm(high - low) * 1.02, np.arange(SIGHTS) + 0.5
    ways = np.stack([n * 137.508 % 360, 0.8 * np.degrees(np.arcsin(1 - 2 * n / SIGHTS))], 1)

    def seen_from(way):
        axes = Camera(*way, tuple(middle), tall).axes()

        def pixels(places):
            across, up, near = ((places - middle) @ axes / tall * PIXELS).T
            column, row = (np.clip(some + PIXELS / 2, 0, PIXELS - 1).astype(int) for some in (across, up))
            return row * PIXELS + column, near
        front = np.full(PIXELS * PIXELS, -np.inf)
        for thing in things:
            np.maximum.at(front, *pixels(thing))
        (pixel, near), toward = pixels(points), np.maximum(out @ axes[:, 2], 0)
        return toward * (near > front[pixel] - 1.2 - 1.5 * (1 - toward)), toward
    with ThreadPoolExecutor(THREADS) as pool:
        shown, could = np.swapaxes(list(pool.map(seen_from, ways)), 0, 1)
    return shown.sum(0) / np.maximum(could.sum(0), 1e-9)


# Which quads stay large

class Choice:
    """For every quad at every level: how far the clay lies off it, and which others it shares a side with. Both sides of a mesh with a `twin` for each
    point are cut alike, but for what was asked for in one place: `dense`, `light` and which quads are `gone`. `bend` says for each of the first quads
    how far off it would lie in a bend, for the square of its length. `light` says for every point whether the mesh may be coarser there, or is None."""

    def __init__(self, loops, now, out, twin, weight, floor, dense, light, gone, bend):
        self.now, self.out, self.levels, self.gone, self.off, self.beside = now, out, loops.levels, [gone], [], []
        self.lighter, self.within = [], []  # for `light`: how far off each quad counts as, and which quads lie in there with all that they can be cut into
        finest = self.levels[-1].quads
        under = np.arange(len(finest))
        above = []
        for level in self.levels[-2::-1]:
            under = level.above[under]
            above.insert(0, under)
        for k, level in enumerate(self.levels[:-1]):
            quads, off = level.quads, np.zeros(len(level.quads))
            for corner in range(1, 4):
                rows = finest[:, corner]
                np.maximum.at(off, above[k], np.abs((off_patch(now[rows], now[quads[above[k]]]) * out[rows]).sum(1)))
            size = np.linalg.norm(now[quads] - np.roll(now[quads], 1, 1), axis=2).max(1)
            here = dense[quads].max(1) * (off + SMALL * size)
            off = off * weight[quads].max(1) + size * floor[quads].max(1)
            if twin is not None:
                off = np.maximum(off, off[same(quads, twin[:level.count])])
            off = np.maximum(off, here)

            def evened(far):
                far = far if k else np.maximum(far, bend * size ** 2)
                for _ in range(2):  # so that no quad stands out from those around it
                    far = (far + level.mean_of(quads.ravel(), np.repeat(far, 4)[:, None], level.count)[quads, 0].mean(1)) / 2
                return far
            self.off.append(evened(off))
            if light is not None:
                within = np.bincount(above[k], ~light[finest].all(1), len(quads)) == 0
                self.within.append(within)
                self.lighter.append(evened(np.where(within, UNDER, 1) * off))
            side = level.middle[level.real] - level.count
            order = np.argsort(side, kind="stable")
            order = order[~level.rim[side[order]]]
            both = side[order[1:]] == side[order[:-1]]
            self.beside.append((level.above[order[1:][both]], level.above[order[:-1][both]]))
            self.gone.append(self.gone[-1][level.above])

    def cut(self, most):
        """Which quads of each level are cut into smaller ones, so that none lies farther off than this. Neighbors differ by one level at most."""
        return self.evenly([far > most for far in self.off])

    def lightened(self, most, cut):
        """The same with fewer cuts where `light` lets the mesh be coarser. All other quads stay as they are in `cut`."""
        return self.evenly([some & (~within | (far > most)) for some, within, far in zip(cut, self.within, self.lighter)])

    def evenly(self, cut):
        for _ in range(8):
            for k in range(len(cut) - 1, -1, -1):
                (a, b), above = self.beside[k], self.levels[k - 1].above if k else None
                cut[k] |= np.bincount(a, cut[k][b], len(cut[k])) + np.bincount(b, cut[k][a], len(cut[k])) >= 3
                if k:
                    cut[k - 1][above[cut[k]]] = True
                    cut[k - 1][above[b[cut[k][a]]]] = True
                    cut[k - 1][above[a[cut[k][b]]]] = True
        for k in range(1, len(cut)):
            cut[k] &= cut[k - 1][self.levels[k - 1].above]
        return [some & ~gone for some, gone in zip(cut, self.gone)]

    def kept(self, cut):
        """The quads that are drawn at each level, and which of their sides have smaller ones beside them, by the point in the middle."""
        there, used, found = [~self.gone[0]], np.zeros(len(self.now) + 1, bool), []
        for level, some in zip(self.levels, cut):
            there.append((there[-1] & some)[level.above])
        for k in range(len(self.levels) - 1, -1, -1):
            level = self.levels[k]
            quads = level.quads[there[k] & ~cut[k] if k < len(cut) else there[k]]
            middle = np.full(quads.shape, -1)
            if k < len(cut):
                middle = level.middle[there[k] & ~cut[k]]
                middle = np.where(used[middle], middle, -1)
            used[quads] = used[middle[middle >= 0]] = True
            found.append((quads, middle))
        return found

    def count(self, cut):
        return sum(2 * len(quads) - (quads[:, 0] == quads[:, 3]).sum() + (middle >= 0).sum() for quads, middle in self.kept(cut))

    def faces(self, cut):
        """The triangles. Where a side has smaller quads beside it, its middle is a corner too."""
        quads, faces = [], []
        for some, middle in self.kept(cut):
            has = (middle >= 0).astype(int)
            for case, pieces in SPLITS.items():
                left = np.ones(len(some), bool)
                for turn in range(4):
                    rows = np.flatnonzero(left & (np.roll(has, -turn, 1) == case).all(1))
                    left[rows] = False
                    corners = np.concatenate([np.roll(some[rows], -turn, 1), np.roll(middle[rows], -turn, 1)], 1)
                    for piece in pieces:
                        (quads if len(piece) == 4 else faces).append(corners[:, piece])
        # Of both diagonals, the one along which the clay turns less, and the shorter one if they are about alike.
        quads = np.concatenate(quads)

        def bend(a, b):
            way = self.now[quads[:, b]] - self.now[quads[:, a]]
            return np.abs(((self.out[quads[:, a]] - self.out[quads[:, b]]) * way).sum(1)) + 0.15 * np.linalg.norm(way, axis=1)
        other = bend(1, 3) < bend(0, 2) * (1 - 1e-3)
        quads[other] = np.roll(quads[other], -1, 1)
        faces = np.concatenate([*faces, quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        return faces[(faces != np.roll(faces, 1, 1)).all(1)]


def mirrored(loops):
    """Which point of the finest level is the mirror image of each. None if the first quads are not the same on both sides."""
    first = loops.points[:loops.levels[0].count]
    middle = (first[:, 0].min() + first[:, 0].max()) / 2
    turned = first * base_person.FLIP + (2 * middle, 0, 0)
    twin = np.concatenate([((some[:, None] - first) ** 2).sum(2).argmin(1) for some in np.array_split(turned, len(first) // 500 + 1)])
    if np.linalg.norm(first[twin] - turned, axis=1).max() > 0.05 * loops.side or (twin[twin] != np.arange(len(twin))).any():
        return None
    for level in loops.levels[:-1]:
        sides, quads = same(level.sides, twin), same(level.quads, twin)
        if sides is None or quads is None:
            return None
        twin = np.concatenate([twin, level.count + sides, level.center[quads]])
    return twin


def same(rows, twin):
    """Which of these rows names the mirror images of the points that each one names."""
    ends = np.concatenate([np.sort(rows, 1), np.sort(twin[rows], 1)])
    number, count = np.unique(ends, axis=0, return_inverse=True, return_counts=True)[1:]
    number, first = number.ravel(), np.empty(len(count), int)
    first[number[:len(rows)]] = np.arange(len(rows))
    return None if (count != 2).any() else first[number[len(rows):]]


# The tool

def asked_for(given, places):
    """The places and distances that --dense or --light were given. A place is a name or three numbers."""
    found = []
    for name, wide in given:
        try:
            far = float(wide)
        except ValueError:
            far = 0
        if not 0 < far < np.inf:
            raise Unreadable(f'"{name} {wide}" needs a name or X,Y,Z and then a distance in meters.')
        if name not in places and "," not in name:
            raise Unreadable(f"No place is called {name}. " + (f"Places: {listed(list(places), 40)}." if places else "Give it as X,Y,Z in meters."))
        try:
            line = places[name] if name in places else np.array([[float(x) for x in name.split(",")]])
        except ValueError:
            line = np.empty((1, 0))
        if line.shape[1] != 3 or not np.isfinite(line).all():
            raise Unreadable(f'"{name.strip()}" must be three numbers, X,Y,Z in meters, without spaces.')
        found.append((line, far))
    return found


def zones(asked, now):
    """How much each point lies near one of these lines: 1 up to its distance, and fading out around that."""
    much = np.zeros(len(now))
    for line, wide in asked:
        line = along(line, 60) if len(line) > 1 else line
        far = np.sqrt(np.concatenate([((some[:, None] - line) ** 2).sum(2).min(1) for some in np.array_split(now, len(now) // 20_000 + 1)]))
        much = np.maximum(much, np.interp(far, [wide, 1.6 * wide], [1, 0]))
    return much


def mesh_from_loops(args):
    if args.out.suffix.lower() != ".glb" or args.show and args.show.suffix.lower() != ".png":
        raise Unreadable("--out must end in .glb and --show in .png.")
    if args.triangles < 100:
        raise Unreadable("--triangles needs to be at least 100.")
    if len(args.marks) > 2:
        raise Unreadable("--marks takes one file for the clay and at most one for the loops.")
    if args.cut and not args.cover:
        raise Unreadable("--cut names parts of the models given with --cover.")
    parts = read([args.clay])
    chosen = [parts[k] for k in named([args.part], parts)] if args.part else parts
    if len(chosen) != 1:
        raise Unreadable(f"Choose one part with --part: {listed([part.title for part in chosen])}.")
    clay_part, covers = chosen[0], read(args.cover) if args.cover else []
    cut_by = [covers[k] for k in named(args.cut, covers)] if args.cut else []
    clay = Clay(*clay_part.welded)
    points, quads, places, fitted, what = loops_for(args, clay_part)
    there, ones, off, off_loops = marked(args, parts, places, Part("loops", points, triangles(quads)))
    for given in (args.dense, args.light):  # what is wrong with them is said before the slow part
        asked_for(given, {**there, **ones, **places})
    loops = Loops(points, quads)
    twin = mirrored(loops)
    # From here on the loops have the size of the clay, whatever unit they came in.
    by, add = loops.lined_up(clay, turn=not fitted)
    start_at, ones, places = loops.nets[0].points @ by.T + add, *({name: line @ by.T + add for name, line in some.items()} for some in (ones, places))
    loops.side *= np.cbrt(np.linalg.det(by))
    loops.shape(start_at)
    marks, far_off = pairs(there, ones, loops, clay)
    off += far_off
    rest = {name: [((loops.points - place) ** 2).sum(1).argmin() for place in line] for name, line in {**ones, **places}.items()}
    now = loops.laid(start_at, clay, CLOSE if fitted else FAR, marks)
    side = float(np.median(np.linalg.norm(np.subtract(*now[loops.levels[0].sides].transpose(1, 0, 2)), axis=1)))
    finest = triangles(loops.levels[-1].quads)
    way = out_of(now, finest)
    nearest, out = clay.nearest(now, way)
    out = np.where((np.linalg.norm(nearest - now, axis=1) < 0.1 * side)[:, None], out, way)
    every = {**there, **{name: now[rows] for name, rows in rest.items()}}
    places = {name: every[name] for name in places}

    weight, floor, gone, shown, bend = counted(loops, now, out, places, covers, cut_by, side)
    if twin is not None:
        bend = np.maximum(bend, bend[same(loops.levels[0].quads, twin[:loops.levels[0].count])])
    if gone.all():
        raise Unreadable(f"All of this clay lies hidden behind {listed([part.title for part in cut_by])}, so --cut would leave nothing. Nothing was saved; change --cut or leave it out.")
    end, some = open_ends(loops, len(now)), now[:len(weight)]
    lighter = asked_for(args.light, every)
    dense = TIMES * zones(asked_for(args.dense, every), some)
    choice = Choice(loops, now, out, twin, weight, floor, dense, zones(lighter, now) == 1 if lighter else None, gone, bend)
    low, high, cut = 1e-5 * side, 2 * side, None
    for _ in range(18):
        most = (low * high) ** 0.5
        some = choice.cut(most)
        if choice.count(some) > args.triangles:
            low = most
        else:
            high, cut = most, some
    if cut is None:
        raise Unreadable(f"These loops need at least {choice.count(choice.cut(np.inf)):,} triangles.")
    faces = choice.faces(cut)
    without = len(faces)
    if lighter:  # the mesh as it is without it, but for these places. What that saves is not spent elsewhere
        plain, faces = now[faces].mean(1)[shown[faces].any(1) & ~end[faces].all(1)], choice.faces(choice.lightened(high, cut))
        lighter = [(" ".join(given).strip(), one, (zones([one], plain) == 1).sum()) for given, one in zip(args.light, lighter)]
    used, faces = np.unique(faces, return_inverse=True)
    faces, mesh, out, shown = faces.reshape(-1, 3), now[used], out[used], shown[used]
    mesh, crossed, still, far = uncrossed(mesh, faces, [much * side for much in MOST_MOVED])
    data = pack({args.name or clay_part.title.split("/")[-1]: (mesh, faces, out[faces])}, **credit(args))
    lines, picture = report(args, clay_part, clay, what, off, off_loops, without, lighter, places, mesh, faces, out, shown, crossed, still, far, side, end[used])
    # Nothing is written before all of it has worked.
    save(args.out, data, args.clay)
    if args.show:
        save_sheet(picture, args.show)
        lines.append(f"{args.show}: clay and mesh beside each other.")
    return "\n".join(lines)


def counted(loops, now, out, places, covers, cut_by, side):
    """How much an error counts at every point where a quad can be cut, and how much the size of a quad counts there. Which of the first quads are cut
    away. Then for all points: whether each can be seen. Then for the first quads: how far off each would lie in a bend, for the square of its length."""
    level, count = loops.levels[2], loops.levels[2].count
    some, facing_out = now[:count], out[:count]
    box = around(some, 0.6)
    own = dots([Part("own", some, triangles(level.quads))], *box)
    alone = sight(some, facing_out, own)
    weight, gone, shown = np.where(alone == 0, INSIDE, 1.0), np.zeros(len(loops.levels[0].quads), bool), alone > 0
    if covers:
        left = sight(some, facing_out, own, dots(covers, *box))
        left = left / np.maximum(alone, 1e-9)
        weight = np.where(alone == 0, INSIDE, np.interp(left, [0, 0.05, 0.3], [UNDER, 0.15, 1]))
        shown &= left > BARELY
        for part in cut_by:
            away = behind(part, some, facing_out, own, dots([part], *box), loops, side)
            if not away.any():
                raise Unreadable(f"Nothing of this clay lies hidden behind {part.title}. Is it in the same place as this clay? Else leave it out of --cut.")
            gone |= away
    # A part can bend about as sharply as it is thick, and there a straight side lies this far off the round clay (the height of an arc).
    bend = weight[loops.levels[0].quads].max(1) / 8 / thickness(loops.levels[0], now, out, alone > 0)
    dense = np.max([times * zones([(line, wide * side) for name, line in places.items() if name.rstrip("LR 12345") == word], some) for word, (wide, times) in DENSE.items()], 0)
    # A finest point is seen if one is that its quad came from.
    finer, came = np.r_[level.middle[level.real], level.center[level.above]] - count, np.tile(shown[level.quads[level.real]].astype(float), 2)
    return np.maximum(weight, dense), dense * SMALL, gone, np.concatenate([shown, level.mean_of(finer, came[:, None], len(now) - count)[:, 0] > 0]), bend


def thickness(level, now, out, open_):
    """How thick the part is under each of these quads, straight through to where it can be seen again, so the lining of a mouth does not count."""
    faces = triangles(level.quads)
    faces = faces[open_[faces].all(1)]
    a, b, c = now[faces].transpose(1, 0, 2)
    face, ways, places, found = facing(now, faces), -out[level.center], now[level.center], []
    for way, place in zip(*(np.array_split(some, len(places) * len(faces) // 200_000 + 1) for some in (ways, places))):
        much, turned = way @ face.T, np.cross(way, place)
        u, v = (sign * (turned @ side.T - way @ np.cross(a, side).T) for sign, side in ((1, c - a), (-1, b - a)))
        far = (a * face).sum(1) - place @ face.T
        inside = (much > 0) & (u >= 0) & (v >= 0) & (u + v <= much) & (far > 0)
        found.append(np.divide(far, much, out=np.full(far.shape, np.inf), where=inside).min(1, initial=np.inf))
    return np.concatenate(found)


def open_ends(loops, count):
    """Which points lie in the first quads along an open end, where clay is often cut or closed."""
    end, first = np.zeros(count, bool), loops.levels[0]
    end[first.sides[first.rim]] = True
    near = end[first.quads].any(1)
    for k, level in enumerate(loops.levels):
        near = near[loops.levels[k - 1].above] if k else near
        end[level.quads[near]] = True
    return end


def behind(part, now, out, own, over, loops, side):
    """Which of the first quads lie behind this part for good, like the socket behind an eye, but for a rim along what is seen."""
    points, faces = part.welded
    size = np.linalg.norm(np.ptp(points, 0)) / 2 / 3 ** 0.5
    close = ((now > points.min(0) - 0.4 * size) & (now < points.max(0) + 0.4 * size)).all(1)
    near = np.zeros(len(now), bool)
    near[close] = np.linalg.norm(nearest_to(now[close], points[faces]) - now[close], axis=1) < 0.4 * size
    open_to = np.where(near & (sight(now, out, own, over) < BARELY), np.inf, 0)
    quads = loops.levels[2].quads
    a, b = np.concatenate([quads[:, [k, (k + 1) % 4]] for k in range(4)]).T
    long = np.linalg.norm(now[a] - now[b], axis=1)
    for _ in range(30):
        np.minimum.at(open_to, a, open_to[b] + long)
        np.minimum.at(open_to, b, open_to[a] + long)
    return (open_to[:loops.levels[0].count] > CUT * side)[loops.levels[0].quads].all(1)


def nearest_to(places, corners):
    return Faces(corners).nearest(places)[0]


def uncrossed(points, faces, limits):
    """The points with the surface smoothed where it goes through itself, none of them moved farther than the first of these limits that undoes all.
    Also where it did, where it still does, and how far a point went."""
    part = Part("mesh", points, faces)
    found = surface(part)[0]["pair of crossing faces"]
    if not len(found):
        return points, found, found, 0.0
    move, best = untangled(part)[0] - points, (points, found, found, 0.0)
    far = np.linalg.norm(move, axis=1)
    for most in limits:
        now = points + move * np.minimum(1, most / np.maximum(far, 1e-300))[:, None]
        left = surface(Part("mesh", now, faces))[0]["pair of crossing faces"]
        if len(left) < len(best[2]):
            best = now, found, left, min(far.max(), most)
        if not len(left):
            break
    return best


def torn(clay, crossed, near, ends):
    """Where the clay itself has holes or goes through itself, this close to where the mesh did. What lies as close to the `ends` is open on purpose."""
    def close(place, spots):
        return np.linalg.norm(spots - place, axis=1).min(initial=np.inf) < near
    found = surface(Part("clay", clay.points, clay.faces))[0]
    wrong = np.concatenate([found[what].mean(1) for what in ("open edge", "edge shared by 3+ faces", "pair of crossing faces")])
    return np.array([place for place in wrong if close(place, crossed.mean(1)) and not close(place, ends)]).reshape(-1, 3)


def credit(args):
    return {"copyright": base_person.CREDIT} if args.loops.suffix.lower() != ".obj" else {}


def openness(mesh):
    """How much of what lies in front of each triangle sees it past the others, from 0 to 1."""
    low, high = mesh.points.min(0), mesh.points.max(0)
    middle, tall, size, n = tuple((low + high) / 2), np.linalg.norm(high - low) * 1.02, (FINE, FINE), np.arange(ROUND) + 0.5
    places, out = mesh.points[mesh.faces].mean(1), unit(facing(mesh.points, mesh.faces))

    def seen_from(way):
        camera = Camera(*way, middle, tall)
        front = closeness([mesh], camera, size, (0, 0, *size), size)
        across, down, near = camera.project(places, size).T
        toward = out @ camera.axes()[:, 2]
        toward = np.where(toward > 0.05, toward, 0)
        slope = np.sqrt(1 - np.minimum(toward, 1) ** 2) / np.maximum(toward, 0.05)
        return toward * (near * FINE / tall > front[down.astype(int), across.astype(int)] - 0.5 - slope), toward
    with ThreadPoolExecutor(THREADS) as pool:
        free, could = (sum(some) for some in zip(*pool.map(seen_from, np.stack([n * 137.508 % 360, np.degrees(np.arcsin(1 - 2 * n / ROUND))], 1))))
    return free / np.maximum(could, 1e-9)


def best_side(place, out, corners):
    """The side from which a place is seen best, in the middle of all sides that see it past these triangles: yaw and elevation. Also how much of what
    lies in front of the place sees it, from 0 to 1."""
    n = np.arange(LINES) + 0.5
    up, turn = 1 - 2 * n / LINES, np.radians(n * 137.508)
    ways = np.stack([np.sqrt(1 - up ** 2) * np.sin(turn), up, np.sqrt(1 - up ** 2) * np.cos(turn)], 1)
    ways = ways[ways @ out > 0.05]
    a, b, c = (corners - place).transpose(1, 0, 2)
    past = np.stack([np.cross(p, q) @ ways.T for p, q in ((b, c), (c, a), (a, b))])  # a line goes through a triangle if it passes all sides the same way
    through = (past >= 0).all(0) | (past <= 0).all(0)
    deep, whole = (a * np.cross(b, c)).sum(1)[:, None], past.sum(0)
    far = np.divide(deep, whole, out=np.zeros_like(whole), where=through & (whole != 0))
    free = (ways @ out) * ~(far > 1e-6).any(0)
    x, y, z = ways[(free @ np.exp(20 * (ways @ ways.T - 1)) * (free > 0)).argmax()]
    return (float(np.degrees(np.arctan2(x, z))), float(np.degrees(np.arcsin(y)))), free.sum() / (ways @ out).sum()


def spots_apart(places, far, apart, most):
    """The rows of the farthest places, none close to another."""
    found, left = [], far.copy()
    while len(found) < most and left.max() > 0:
        found.append(row := int(left.argmax()))
        left[((places - places[row]) ** 2).sum(1) < apart ** 2] = 0
    return found


def where(place, places, side):
    """A place in meters, with the name of what it is near."""
    said = " ".join(f"{x:.3f}" for x in place)
    near = min(((np.linalg.norm(line - place, axis=1).min(), name) for name, line in places.items()), default=(np.inf, ""))
    return f"{said} ({near[1]})" if near[0] < 2 * side else said


def report(args, clay_part, clay, what, off, off_loops, without, lighter, places, mesh, faces, out, shown, crossed, still, moved, side, end):
    """What it says, line by line, and the picture if one is wanted: how far the mesh lies off the clay where it can be seen, and where most."""
    spots = np.einsum("kj,njd->nkd", SPOTS, mesh[faces])
    ends = end[faces].all(1)
    seen, far = shown[faces].any(1) & ~ends, np.zeros(spots.shape[:2])
    asked = seen | ends
    far[asked] = np.linalg.norm(nearest_to(spots[asked].reshape(-1, 3), clay.points[clay.faces]) - spots[asked].reshape(-1, 3), axis=1).reshape(-1, len(SPOTS)) * 1000
    worst_of, deep = far.max(1), seen & (openness(Part("mesh", mesh, faces)) < HARDLY)
    if deep[seen].all():  # a part that is only an inside
        deep[:] = False
    outside = seen & ~deep
    middle = mesh[faces].mean(1)
    rows, inside = (spots_apart(middle, np.where(some, worst_of, 0), APART * side, most) for some, most in ((outside, WORST), (deep, 1)))
    a, b, c = mesh[faces].transpose(1, 0, 2)
    long = sum(((p - q) ** 2).sum(1) for p, q in ((a, b), (b, c), (c, a)))
    shape = 2 * 3 ** 0.5 * np.linalg.norm(facing(mesh, faces), axis=1) / np.maximum(long, 1e-300)
    found = surface(Part("mesh", mesh, faces))[0]
    names, close = [], []
    for n, row in enumerate(rows + inside):
        (way, share), place = best_side(middle[row], unit(facing(mesh, faces[row:row + 1]))[0], mesh[faces]), where(middle[row], places, side)
        name, label = f"{worst_of[row]:.2f} mm at {place}", f"{worst_of[row]:.2f} mm off at {place}"
        if row in inside:
            name += f", visible from {share:.0%} of directions" if share else ", hidden from all directions (not drawn)"
            label = f"{worst_of[row]:.2f} mm off deep inside (visible from {share:.0%})"
        names.append(name)
        if share and (n < CLOSE_UPS or row in inside):
            close.append((middle[row], way, label))
    if outside.any():
        half, most, all_most = np.percentile(far[outside], [50, 95, 99.9])
        off_clay = f"Off the clay on the surface: half within {half:.3f} mm, 95% within {most:.3f} mm, 99.9% within {all_most:.3f} mm." + f" Farthest: {'; '.join(names[:len(rows)])}." * bool(rows)
    else:
        off_clay = "No open surface to measure: every triangle lies at an open end or is hidden."
    lines = [f"{args.out.name}: {len(faces):,} triangles from {many(len(clay.faces), 'triangle')} of clay, with the loops of {what}.", off_clay,
             *([f"Deep inside (visible from under {HARDLY:.0%} of directions): 95% within {np.percentile(far[deep], 95):.3f} mm. Farthest: {names[-1]}."] if inside else []),
             f"Triangle shape (1 is even): half above {np.median(shape):.2f}, 95% above {np.percentile(shape, 5):.2f}. Open edges: {len(found['open edge'])}."]
    if ends.any():
        lines.append(f"Its open ends lie up to {far[ends].max():.2f} mm off the clay." + " They are not counted above." * bool(outside.any()))
    nails = np.array([place for name, line in places.items() if name.startswith("nail ") for place in line]).reshape(-1, 3)
    near = seen & (((middle[:, None] - nails) ** 2).sum(2) < (DENSE["nail"][0] * side) ** 2).any(1)
    if near.any():
        lines.append(f"At the nails 95% lies within {np.percentile(far[near], 95):.3f} mm. A nail edge that is not clearly deeper than that is lost here: bake it, or give the nails loops of their own.")
    if len(faces) < without:
        lines.append(f"--light saved {many(without - len(faces), 'triangle')}: without it, this mesh has {without:,}. The rest is the same.")
    for name, one, plain in lighter:
        near = seen & (zones([one], middle) == 1)
        if near.sum() < 0.9 * plain:
            lines.append(f"--light {name} thins visible clay: {near.sum():,} triangles instead of {plain:,}, up to {far[near].max(initial=0):.2f} mm off.")
    for names, there in ((off, "this clay"), (off_loops, "the loops")):
        if names:
            lines.append(f"Marks left out, as they do not lie on {there}: {listed(names)}.")
    def some_of(spots):
        return "; ".join(where(spots[row], places, side) for row in spots_apart(spots, np.ones(len(spots)), APART * side, WORST))
    if len(crossed):
        left = f"{len(still)} left at {some_of(still.mean(1))}" if len(still) else "all undone"
        lines.append(f"Went through itself in {many(len(crossed), 'place')}, {left}. Points moved at most {moved * 1000:.2f} mm for that.")
        if len(wrong := torn(clay, crossed, BESIDE * side, mesh[end])):
            lines.append(f"The clay itself has holes or goes through itself at {some_of(wrong)}, so the mesh shape there is still wrong. Mend the clay and run this again.")
    return lines, drawn(clay_part, Part("mesh", mesh, faces, normals=out[faces]), lines, close, side) if args.show else None


def drawn(clay, mesh, lines, worst, side, title="Mesh from loops"):
    """Clay, mesh and its triangles beside each other, whole from three sides and close where the mesh lies farthest off, with a ring around
    the place."""
    low, high = mesh.points.min(0), mesh.points.max(0)
    middle, size = tuple((low + high) / 2), (460, 460)
    views = [(Camera(yaw, 0, middle, max(high[1] - low[1], np.ptp(mesh.points[:, 0 if yaw in (0, 180) else 2])) * 1.08), name) for yaw, name in ((0, "Front"), (90, "Left"), (180, "Back"))]
    for place, way, name in worst:
        views.append((Camera(*way, tuple(place), 8 * side), name))
    jobs = [([part.within(camera, size)], camera, size, [(LIGHT, None)], None, None, sides) for camera, _ in views for part, sides in ((clay, False), (mesh, False), (mesh, True))]
    pictures = [on_paper(some[0]) for some in draw_all(jobs)]
    for picture in pictures[-3 * len(worst):] if worst else []:
        mark(picture, np.array([size]) / 2)
    rows = [[(pictures[3 * n], f"{name}: clay"), (pictures[3 * n + 1], "mesh"), (pictures[3 * n + 2], "its triangles")] for n, (_, name) in enumerate(views)]
    return page(title, lines, rows)


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("clay", type=Path, metavar="CLAY.glb", help="refined clay file (.glb)")
    ap.add_argument("--part", metavar="PART", help="clay part to use when CLAY.glb has several")
    ap.add_argument("--loops", type=Path, required=True, metavar="BLOCKOUT.glb|woman|man|MESH.obj", help="loop source: fitted Blockout GLB (best), woman/man (with --marks), or quad .obj")
    ap.add_argument("--as", dest="part_of", metavar="PART", help="base-person part name (e.g. Head, Hand L) when the clay part's name does not say")
    ap.add_argument("--triangles", type=int, required=True, metavar="N", help="target triangle count (at least 100)")
    ap.add_argument("--cover", type=Path, nargs="+", default=[], metavar="MODEL.glb", help="models hiding part of the clay for good (hair, clothes) in the same place; mesh goes coarse under them")
    ap.add_argument("--cut", nargs="+", default=[], metavar="PART", help="parts of --cover (e.g. eyes) behind which mesh is removed (one side only: name both sides); errors if nothing or all clay lies behind them")
    ap.add_argument("--dense", nargs=2, action="append", default=[], metavar=("PLACE", "METERS"), help="keep mesh dense within METERS of a base-person/--marks name or X,Y,Z (repeatable; one side only)")
    ap.add_argument("--light", nargs=2, action="append", default=[], metavar=("PLACE", "METERS"), help="allow coarser mesh strictly within METERS of a base-person/--marks name or X,Y,Z (repeatable; one side only; keeps bend rows)")
    ap.add_argument("--marks", type=Path, nargs="+", default=[], metavar="MARKS.json", help="clay marks file, plus a second marks file on the loops (required for .obj, optional for GLB)")
    ap.add_argument("--name", metavar="NAME", help="part name in the saved mesh (default: clay part's name)")
    ap.add_argument("--out", type=Path, required=True, metavar="MESH.glb", help="output light mesh (.glb)")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png", help="sheet showing clay, mesh and triangles side by side, plus close-ups of worst spots (.png)")
    # A place such as -0.1,0,0 would be taken for an option. With a space before it, it is not.
    sys.argv[1:] = [" " * bool(re.match(r"-[\d.][^ ]*,", word)) + word for word in sys.argv[1:]]
    start(mesh_from_loops, ap)
