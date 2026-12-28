"""Bend an existing model to fit reference pictures in one step, from marks on both.

glopper tool fit-to-marks MODEL.glb --marks marks.json --out NEW.glb --show fit.png

Use in Blockout when starting from a finished model of the same kind (head, hand, animal, boot). It keeps every part and
feature while matching the pictures' proportions and forms. In Refinement, use it for small fixes without losing detail.

  1. Write the same marks file as glopper tool reference-overlay (see its --help to read pixels off a sheet). Mark 15 to 20
     points in the main picture (ends, corners, narrowest/widest spots, both sides of long forms) and what you can in the
     rest. A point may appear in one or several pictures; each picture needs two or more. List a multi-view picture once per
     view.
  2. Set "angle": [yaw, elevation] whenever you roughly know a picture's side. The search starts there and refines turn,
     tilt and (with 8+ points) lens. Give all 4 numbers [yaw, elevation, roll, lens] to lock a camera—e.g. [0, 0, 0, 0]
     for a flat front drawing, or a printed "angle".
  3. Trace shapes between points in picture pixels:
     - "outline": the model's edge against the background, traced in every picture where it is clear. Multiple pieces are
       fine: [[[x, y], ...], [[x, y], ...]]. Skip edges hidden by hair, clothes or another part; trace a soft inner turn as
       a line instead.
     - "lines": surface curves (seams, creases). Give each a name, its model places beside "points", and its pixels in each
       picture showing it—same start, end and direction. Picture-only lines are skipped and noted. Trace form, never hair
       or color (an eyebrow line pulls the brow into a frown).
  4. Lower "trust" (above 0, up to 1) on generated or uncertain pictures; 0.5 fits a generated side view beside a real or
     approved picture.

       {"points": {"toe": [412, 633, "turn.png"], "top": [410, 180, "turn.png"], "heel": [1010, 662, "side.png"]},
        "lines": {"seam": [[380, 500, "turn.png"], [412, 504, "turn.png"], [444, 500, "turn.png"]]},
        "pictures": [{"file": "front.png", "angle": [0, 0], "points": {"toe": [541, 748], "top": [540, 210]},
                      "lines": {"seam": [[500, 630], [541, 636], [580, 631]]}, "outline": [[300, 480], [290, 560], [310, 640]]},
                     {"file": "side.png", "angle": [90, 0], "trust": 0.5, "points": {"toe": [220, 750], "heel": [480, 790]}}]}

  5. Run, read the output and inspect --show (especially turned views). Fix bad marks and re-run on the starting model,
     never on the output.
  6. Check the result with glopper tool reference-overlay using the same marks file: add "model" beside "points" pointing
     to the starting model so marks follow the new shape. Copy each printed "angle" into the marks file to measure from the
     same cameras.

Pass --solid PART for parts that must keep their shape (such as an eye in a socket). They move, turn and scale whole, and
surrounding clay is refitted onto them. List nested parts together (e.g. eyeball and iris) so they move as one.

Output notes:

  "Check ..." flags marks that clash with the rest; a wrong mark warps nearby clay.
  "Still off" lists remaining misses in millimeters (largest first): picture direction, then model x, y, z.
  "Inspect unmarked clay" names the unmarked region whose surface turned most (e.g. hidden under hair or clothes).
  "goes through itself" counts crossings already on the input (counts near them can shift slightly). Nothing is saved if
  marks would fold clay or create new crossings; --untangle smooths small pre-existing ones first, skipping any part it
  would reshape.

Limits:

  - Depth: one picture shows none, leaving input depth unchanged. Add a second angle to fit depth.
  - Parts: cannot add or remove features (a finger, a hole, a heel under a flat sole).
  - Match: start from a model with the same parts and a similar pose.
  - Small forms: sculpt detail between marks afterwards with glopper tool clay-brush.

Mirrored models stay symmetric unless matching spots on both sides clearly differ (headline reports how far apart). For a
one-sided feature, mark its mirror spot too. Overall size and mesh point order stay unchanged.
"""
import time
from dataclasses import dataclass, field, replace
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from build_clay import glb, known, numbers, save
from camera import OFF, SURE, TURNS, WIDEST, between, find_camera, fits_too, open_marks, picture_names, read_pair, sheets_in, without
from model import File, Part, Unreadable, facing, listed, many, named, unit
from part_contacts import nearest_face
from picture import Camera, draw, frame, length, mark, on_paper, options, page, save_sheet, seen, shown, spare, start
from reference_overlay import ENOUGH, SPOT, draw_lines, draw_moves, each_move, fit_spots, in_marks, load_marked, measured, millimeters, pieces, stacked, window
from soft_clay import gap, sides
from surface import EXACT, crossings, surface
from traced import even, lines_on_model, smooth, ways_across
from warp import FLIP, Warp

# All of these are shares of the span: how far apart the marks lie on the model.
FIRST = (2, 0.1), (0.47, 0.034), (0.19, 0.017), (0.077, 0.0068)  # how far around a place moves with it, and how far such places usually move
SECOND = (2, 0.03), (0.3, 0.017), (0.12, 0.0127), (0.047, 0.0064)
CAREFUL = 0.0015     # how far off a mark can be in a picture that is trusted fully
ALONG = 0.0025       # the same for a place on a line
EVERY = 0.018        # how far apart the places on a line are, of the span across the marks in the picture
UNEVEN = 0.03, 0.05  # how much of a move the two sides of a mirrored model need not share, in the first and second step
APART_BY = 2         # the same if they differ in the pictures
SURER, SURE_APART = 3, 7  # how much better a lens, and sides that differ, have to explain the marks: 1 in 50 sets of careless marks passes 7, a bump marked on both sides reaches 22
TOO_FAR = 0.04  # how far a point can move to smooth away a tangle, of the size of its part
STRETCH, ROUGH, CLOSE = 0.5, 0.04, 0.15  # how much a whole model can be stretched, how rough a fit that is, and what is too little to do it
FREE, NEAR, TURNED = 0.2, 0.06, 5  # how far from every mark clay counts as unmarked, over how much of it the turn is averaged, and how many degrees are worth saying
LOST = 0.25  # how much of an outline can be out of reach before that is worth saying
ODD = 3  # how many times stranger than usual a mark is that may be wrong
WORST, FEW_MARKS, APART, TILE, TALL = 4, 10, 20, 480, 640
LOOSE = np.array([5, 4, 2, 0.04, 0.25, 0.25, 0])  # how far off a camera can start: yaw, elevation, roll, size, across, up and lens
LENS = 25            # degrees: the same for the lens, once the points show that the picture has one
CLUMSY = 1, 2, 4     # how many times farther off than careful all marks may be, before anything else has to explain it


@dataclass
class View:
    """One picture, and what is marked in it."""
    name: str
    picture: object
    camera: Camera
    trust: float
    names: list         # of its points
    places: np.ndarray  # those on the model as it was
    pixels: np.ndarray
    lines: dict = field(default_factory=dict)  # by name, pixels, and the places on the model
    outline: list = field(default_factory=list)
    given: Camera = None     # as the marks file says, if it does
    kept: bool = False       # whether it says all of it, lens included
    lens: float = 0          # how far off its lens can start
    unused: list = ()        # its lines that have no places on the model
    absent: dict = field(default_factory=dict)  # its points on parts that this model does not have, and what those are called
    lost: list = ()          # for each place along its outlines, its pixel if it lies too far from the edge of the model, or None
    rows: list = ()          # which rows of the last warp are its points
    now: np.ndarray = None   # its places on the model as it is now
    held: tuple = None       # those and places along its lines, each with the way in the picture in which it has to stay

    @property
    def size(self):
        return self.picture.size

    def turned(self, by):
        """Its camera with other numbers."""
        c = self.camera
        return Camera(c.yaw + by[0], c.elevation + by[1], tuple(np.asarray(c.center) + c.axes()[:, :2] @ by[4:6]), c.height * np.exp(by[3]), c.roll + by[2], min(max(c.fov + by[6], 0), WIDEST))

    def loose(self, share, span):
        """How far off each number of its camera can be."""
        loose = LOOSE * np.r_[1, 1, 1, 1, span, span, 1] * share
        return np.where(np.isin(np.arange(7), (0, 1, 2)) & self.kept, 1e-3, loose) + np.r_[0, 0, 0, 0, 0, 0, self.lens * share]

    def see(self, by, places):
        """Where its camera sees places, and meters for each pixel there."""
        camera = self.turned(by)
        xyz = camera.project(places, self.size)
        return xyz[:, :2], camera.height / self.size[1] / (xyz[:, 2] if camera.fov else 1)

    def says(self, by, start, now, pixels, across):
        """For places that started somewhere and are now elsewhere: along which way each still has to move, how far it has to go from its start, and how
        much each number of the camera would do instead. `across` is the way in the picture that counts for each."""
        there, meters = self.see(by, now)
        camera = self.turned(by)
        right, up, toward = camera.axes().T
        q = (now - camera.center) @ camera.axes()
        bent = q[:, :2] / camera.away / (1 - q[:, 2:] / camera.away) if camera.fov else np.zeros((len(q), 2))
        ways = across[:, :1] * (right + bent[:, :1] * toward) - across[:, 1:] * (up + bent[:, 1:] * toward)
        slope = np.stack([((self.see(by + step, now)[0] - there) * across).sum(1) * meters / step.max() for step in 1e-5 * np.eye(7)], 1)
        return ways, ((pixels - there) * across).sum(1) * meters + (ways * (now - start)).sum(1) + slope @ by, slope


BOTH = np.array([(1.0, 0), (0, 1)])


def solve(views, marks, span, kernels, uneven, share, clumsy=1):
    """The warp that brings every mark to its pixels, with all cameras found along the way. `marks` has rows of places, pixels, the way across that counts
    and how far off it can be, for each view. `share` is how much of `LOOSE` the cameras can still be off, and `clumsy` how many times farther the marks."""
    count = np.cumsum([0, *(len(m[0]) for m in marks)])
    places, by = np.concatenate([m[0] for m in marks]), np.zeros((len(views), 7))
    now, loose, much = places, np.concatenate([view.loose(share, span) for view in views]), 1
    for _ in range(12):
        found = [view.says(b, m[0], now[s:e], *m[1:3]) for view, b, m, s, e in zip(views, by, marks, count, count[1:])]
        slope = np.zeros((len(places), 7 * len(views)))
        for n, (f, s, e) in enumerate(zip(found, count, count[1:])):
            slope[s:e, 7 * n:7 * n + 7] = f[2]
        warp = Warp(places, np.concatenate([f[0] for f in found]), np.concatenate([f[1] for f in found]), np.concatenate([m[3] for m in marks]) * span * clumsy,
                    slope, loose / much, [(reach * span, usual * span) for reach, usual in kernels], uneven)
        # Clay that has to move more than usual says nothing against the cameras, so they do not give way for it.
        much = max(much, (warp.pull @ np.concatenate([f[1] for f in found]) / len(places)) ** 0.5)
        change = np.abs(places + warp.bend(places)[0] - now).max() + np.abs(slope @ (warp.cameras - by.ravel())).max()
        now, by = places + warp.bend(places)[0], warp.cameras.reshape(-1, 7)
        if change < 1e-4 * span:
            break
    for view, b, s in zip(views, by, count):
        view.camera, view.rows = view.turned(b), s + np.arange(2 * len(view.pixels)).reshape(-1, 2)
    return warp


def stretched(views, span, middle):
    """How many times wider, taller and deeper the whole model has to get, about its middle, so the marks lie roughly right, with all cameras found along
    the way. One if that is close to how it is."""
    grown, by, places = np.zeros(3), np.zeros((len(views), 7)), [np.repeat(view.places, 2, 0) - middle for view in views]
    count, firm = 7 * len(views), np.maximum(np.r_[np.full(3, STRETCH), *(view.loose(1, span) for view in views)], 1e-4) ** -2.0
    for _ in range(20):
        rows, wanted = [], []
        for n, (view, start, b) in enumerate(zip(views, places, by)):
            now = start * np.exp(grown)
            ways, far, slope = view.says(b, now + middle, now + middle, np.repeat(view.pixels, 2, 0), np.tile(BOTH, (len(now) // 2, 1)))
            row = np.zeros((len(now), 3 + count))
            row[:, :3], row[:, 3 + 7 * n:10 + 7 * n] = ways * now, slope
            rows.append(row * view.trust)
            wanted.append((far + (ways * now) @ grown) * view.trust)
        rows, wanted = np.concatenate(rows) / (ROUGH * span), np.concatenate(wanted) / (ROUGH * span)
        found = np.linalg.solve(rows.T @ rows + np.diag(firm), rows.T @ wanted)
        change, grown, by = np.abs(found[:3] - grown).max(), found[:3], found[3:].reshape(-1, 7)
        if change < 1e-4:
            break
    grown -= grown.mean()  # its size stays its own
    if np.abs(grown).max() < CLOSE:
        return np.ones(3)
    for view, b in zip(views, by):
        view.camera = view.turned(b)
    return np.exp(grown)


def points_of(view, places, off):
    """The rows of a view's points: across and down for each."""
    n = len(places)
    return np.repeat(places, 2, 0), np.repeat(view.pixels, 2, 0), np.tile(BOTH, (n, 1)), np.full(2 * n, off / view.trust)


def rim(parts, view, reach, deep):
    """Where the model turns away from the camera, in sight of it: places, their pixels, and the way out of the clay there in the picture."""
    camera, found = view.camera, []
    low, high = np.min([line.min(0) for line in view.outline], 0) - reach, np.max([line.max(0) for line in view.outline], 0) + reach
    zoom = min(1200 / (high - low).max(), 2)
    shape = tuple(np.maximum(np.ceil((high - low) * zoom), 1).astype(int))
    near = np.pad(seen(parts, camera, view.size, low, zoom, shape)[0].reshape(shape[::-1]), 1, constant_values=-np.inf)
    near = np.min([np.roll(near, (y, x), (0, 1)) for y in (-1, 0, 1) for x in (-1, 0, 1)], 0)[1:-1, 1:-1]
    for part in parts:
        points, faces = part.welded
        way = unit(facing(points, faces))
        front = (way * camera.toward(points[faces].mean(1))).sum(1) > 0
        side, edges = sides(faces, len(points))
        order, count = np.argsort(side.ravel(), kind="stable"), np.bincount(side.ravel())
        first = (np.cumsum(count) - count)[count == 2]
        one, two = order[first] // 3, order[first + 1] // 3
        turns = front[one] != front[two]
        if not turns.any():
            continue
        ends = points[edges[count == 2][turns]]
        seen_at = [camera.project(ends[:, k], view.size)[:, :2] for k in (0, 1)]
        # Long sides of triangles get several places, so a coarse model has as many as a fine one.
        times = np.clip(np.ceil(np.linalg.norm(seen_at[1] - seen_at[0], axis=1) / (0.1 * reach)), 1, 100).astype(int)
        t = ((np.arange(times.sum()) - np.repeat(np.cumsum(times) - times, times) + 0.5) / np.repeat(times, times))[:, None]
        ends = np.repeat(ends, times, 0)
        places = ends[:, 0] * (1 - t) + ends[:, 1] * t
        xyz = camera.project(places, view.size)
        out = np.repeat(unit((way[one[turns]] + way[two[turns]]) @ camera.axes()[:, :2] * (1, -1)), times, 0)
        cell = np.floor((xyz[:, :2] - low) * zoom).astype(int)
        inside = ((cell >= 0) & (cell < shape)).all(1)
        column, row = np.where(inside[:, None], cell, 0).T
        meters = xyz[:, 2] if not camera.fov else camera.away * (1 - 1 / xyz[:, 2])
        there = near[row, column]
        there = np.where(np.isfinite(there), there, -np.inf) if not camera.fov else camera.away * (1 - 1 / np.where(there > 0, there, 1e-9))
        ok = inside & (there <= meters + deep)
        found.append((places[ok], xyz[ok, :2], out[ok]))
    return [np.concatenate(some) for some in zip(*found)] if found else [np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 2))]


def outlined(parts, view, span, wide):
    """For places along the traced outlines, the place on the model that should lie there: where it turns away from the camera, straight across the line."""
    reach = 0.05 * wide
    places, pixels, out = rim(parts, view, reach, 0.01 * span)
    rows, view.lost = [], []
    for line in view.outline:
        spots = even(line, max(int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / (EVERY * wide)), 3))
        ways, best = ways_across(spots), []
        for way in (ways, -ways):
            if not len(places):
                break
            step = pixels - spots[:, None]
            far, beside = np.abs((step * way[:, None]).sum(2)), np.abs(step[..., 0] * way[:, None, 1] - step[..., 1] * way[:, None, 0])
            far[(beside > 0.005 * wide) | (far > reach) | (out @ way.T < 0.8).T] = np.inf
            pick = far.argmin(1)
            fine = np.isfinite(far[np.arange(len(far)), pick])
            best.append((fine, places[pick[fine]], spots[fine], way[fine]))
        fine, *found = max(best, key=lambda b: b[0].sum()) if best else (np.zeros(len(spots), bool), np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 2)))
        rows.append(found)
        view.lost += [None if ok else spot for ok, spot in zip(fine, spots)] + [None]
    return rows


def along_lines(view, moved, wide):
    """The same for lines marked on both. They start and end at the same places, so only how far across the line each place is counts."""
    rows = []
    for (pixels, _), places in zip(view.lines.values(), moved):
        places = even(places, int(np.clip(np.linalg.norm(np.diff(pixels, axis=0), axis=1).sum() / (EVERY * wide), 7, 100)))
        seen_at = view.see(np.zeros(7), places)[0]
        gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(seen_at, axis=0), axis=1))]
        line = even(pixels, 201)
        pick = np.rint(gone / max(gone[-1], 1e-9) * 200).astype(int)
        rows.append((places, line[pick], ways_across(line)[pick]))
    return rows


# Solid parts

def height(points, corners):
    """How far each point is above a surface, less than zero inside it, and the way out there."""
    places, faces = nearest_face(points, corners)
    step, way = points - places, unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]))[faces]
    far, side = np.linalg.norm(step, axis=1), np.where((step * way).sum(1) < 0, -1, 1)
    return far * side, np.where((far > 1e-9 * np.abs(corners).max())[:, None], unit(step) * side[:, None], way)


def as_one(old, new):
    """Turn, size and place that bring these points nearest to where they should be without changing their shape."""
    a, b = old - old.mean(0), new - new.mean(0)
    u, s, v = np.linalg.svd(b.T @ a)
    keep = np.r_[1, 1, np.sign(np.linalg.det(u @ v))]
    return (s * keep).sum() / (a ** 2).sum(), u * keep @ v


def soft(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def nested(solids, parts):
    """The solid parts in groups that move as one: a part that lies mostly in another one, or right on it, belongs to it, as an iris to its eyeball."""
    groups = []
    for n in sorted(solids, key=lambda n: -np.linalg.norm(np.ptp(parts[n].points, 0))):
        points = parts[n].points
        for group in groups:
            whole = parts[group[0]]
            if np.mean(height(points, whole.points[whole.faces])[0] < ON * np.linalg.norm(np.ptp(whole.points, 0))) > 0.5:
                group.append(n)
                break
        else:
            groups.append([n])
    return groups


def above_all(places, corners):
    """How far places are above several surfaces together, and the way out."""
    far, ways = zip(*(height(places, some) for some in corners))
    near = np.argmin(far, 0)
    return np.min(far, 0), np.array(ways)[near, np.arange(len(places))]


def in_sight(group, parts, points, views):
    """The middles of the faces of these parts that any picture sees, where they were at first."""
    now = [Part(part.name, some, part.faces) for part, some in zip(parts, points)]
    corners, mine = np.concatenate([part.points[part.faces] for part in parts]), np.repeat(np.isin(np.arange(len(parts)), group), [len(part.faces) for part in parts])
    found = np.zeros(len(mine), bool)
    for view in views:
        there = view.see(np.zeros(7), np.concatenate([points[n] for n in group]))[0]
        low, long = there.min(0), np.ptp(there, 0).max()
        near, face, _ = seen(now, view.camera, view.size, low, 300 / max(long, 1e-9), (300, 300))
        found[face[np.isfinite(near)]] = True
    return corners[found & mine].mean(1)


ON = 0.03  # how close to a larger solid part a smaller one has to lie to belong to it, of its size
GROW, HELD = 0.5, 0.01  # how readily a solid part changes size, and how far off a mark can end on the clay around it, of its radius


def set_in(group, solids, parts, points, views, seated):
    """Move solid parts that belong together whole and let them settle behind the clay around the piece of them that shows. Then bend that clay so it lies on
    them as before, or just off them where it was inside. What lies on the rest of them goes where they go. Changes `points`, which has the points of every
    part, but never those of other solid parts, and holds the clay on the ones in `seated`. Gives how much larger they got, and a way to ask how far that
    clay is off now and how deep the deepest of it is inside, or None if none of them shows."""
    old, new = (np.concatenate([some[n] for n in group]) for some in ([part.points for part in parts], points))
    ends = np.cumsum([len(parts[n].points) for n in group])[:-1]
    size, turn = as_one(old, new)
    middle, to, wide = old.mean(0), new.mean(0), np.linalg.norm(np.ptp(old, 0)) / 12 ** 0.5  # the radius of a ball
    reach, room, cell, around = 0.15 * wide, 0.01 * wide, 0.15 * wide, [(np.zeros((0, 3)), np.zeros(0), np.zeros((0, 2), int))]

    def corners(places):
        return [some[parts[n].faces] for n, some in zip(group, np.split(places, ends))]
    for n, part in enumerate(parts):
        close = np.flatnonzero(((part.points > old.min(0) - reach) & (part.points < old.max(0) + reach)).all(1)) if n not in solids else []
        if len(close):
            above = above_all(part.points[close], corners(old))[0]
            close, above = close[above < reach], above[above < reach]
            around.append((part.points[close], above, np.c_[np.full(len(close), n), close]))
    base, before, which = (np.concatenate(some) for some in zip(*around))
    # The clay nearest to it in every small cell. What is farther off follows, so no layer goes through another.
    order = np.lexsort((before, *np.floor(base / cell).astype(int).T))
    touch = order[np.r_[True, np.diff(np.floor(base[order] / cell), axis=0).any(1)][:len(order)]]
    base, before, which = base[touch], before[touch], which[touch]
    shows = np.zeros(len(base), bool)
    if len(base) and len(seen_ones := in_sight(group, parts, points, views)):
        shows = gap(base, seen_ones).min(1) < 0.35 * wide

    def clay(rows):
        return np.array([points[n][i] for n, i in which[rows]]).reshape(-1, 3)

    def put_whole():
        for n, some in zip(group, np.split(carried(old), ends)):
            points[n] = some

    def carried(places):
        return (places - middle) @ turn.T * size + to
    if not shows.any():
        put_whole()
        return size, None
    # Its size and place are what fits the clay that shows best. Its size changes only as much as that clearly asks for.
    want, grown, now = np.maximum(before, room / size)[shows], size, clay(shows)
    for _ in range(12):
        above, way = above_all(now, corners(carried(old)))
        off = above - want * size
        # Better a little loose than inside. Clay moved toward the camera does not show in its picture, clay moved across does.
        weight = np.where(off < 0, 3, 1) * (0.1 + sum(view.trust * (1 - (way * view.camera.toward(now)).sum(1) ** 2) for view in views) / sum(view.trust for view in views))
        moves = np.c_[way, ((now - to) * way).sum(1) / wide]  # to one side, and larger
        step = np.linalg.solve((moves * weight[:, None]).T @ moves + weight.sum() * np.diag([0.01, 0.01, 0.01, GROW]),
                               (moves * weight[:, None]).T @ off - weight.sum() * np.r_[0, 0, 0, GROW * np.log(size / grown) * wide])
        to, size = to + step[:3], size * np.exp(step[3] / wide)
        if np.linalg.norm(step) < 1e-3 * wide:
            break
    want = want * size
    own, hidden = corners(carried(old)), np.flatnonzero(~shows)
    hidden = hidden[np.unique(np.floor(base[hidden] / (0.3 * wide)).astype(int), axis=0, return_index=True)[1]]
    # What is marked stays where the pictures show it, and moves only toward the camera or away from it. What lies on other solid parts slides along them.
    still = [some for some in (other() for other in seated) if len(some[0])]
    for view in views:
        at, across = (some[np.linalg.norm(view.held[0] - to, axis=1) < 5 * wide] for some in view.held)
        if len(at):  # a picture can have no marks near it
            still.append((at, view.says(np.zeros(7), at, at, np.zeros((len(at), 2)), across)[0], np.full(len(at), HELD * wide / view.trust)))
    for _ in range(2):
        now = clay(shows)
        above, way = above_all(now, own)
        places = np.concatenate([now, np.repeat(clay(hidden), 3, 0), *(some for some, *_ in still)])
        wanted = np.r_[want - above, (carried(base[hidden]) - clay(hidden)).ravel()]
        lift = Warp(places, np.concatenate([way, np.tile(np.eye(3), (len(hidden), 1)), *(ways for _, ways, _ in still)]), np.r_[wanted, np.zeros(len(places) - len(wanted))],
                    np.concatenate([np.full(shows.sum(), 0.004 * wide), np.full(3 * len(hidden), 0.12 * wide), *(off for *_, off in still)]), np.zeros((len(places), 1)), np.ones(1),
                    [(1.2 * wide, 0.15 * wide), (0.4 * wide, 0.05 * wide)])
        for n in range(len(parts)):
            close = np.flatnonzero(np.linalg.norm(points[n] - to, axis=1) < 5 * wide) if n not in solids else []
            if len(close):
                by = lift.bend(points[n][close])[0]
                points[n][close] += by * soft((5 - np.linalg.norm(points[n][close] - to, axis=1) / wide) / 2)[:, None]
    put_whole()

    def now_on():
        """The clay on it that shows, the way out there, how far off it can end, and how far off and how deep inside it is."""
        there = clay(shows)
        above, way = above_all(there, own)
        return there, way, np.full(len(there), 0.004 * wide), np.abs(above - want).max(), max(-above.min(), 0)
    return size, now_on


# The surface

def tangles(part, points):
    """The places where a part's surface goes through itself or lies folded on itself."""
    found = surface(Part(part.name, points, part.faces))[0]
    return np.concatenate([found["pair of crossing faces"].mean(1), found["folded edge"].mean(1)])


def fresh(part, points, old, new, near):
    """The tangles that were not there before, nor right beside one."""
    if not len(old) or not len(new):
        return new
    moved = np.concatenate([some + (points - part.points)[gap(some, part.points).argmin(1)] for some in np.array_split(old, len(old) // 50 + 1)])
    return new[np.concatenate([gap(some, moved).min(1) for some in np.array_split(new, len(new) // 1000 + 1)]) > near]


def untangled(part, spots=None, near=0, rounds=60):
    """The points of a part with its surface smoothed only where it goes through itself, a little at a time, until it no longer does. Where that does not
    help, or would change the shape, they stay as they were. Also how often it did before and after. With `spots`, only near those."""
    points, faces = part.places
    shape, whole = surface(part)[1], part.whole
    edges = sides(faces[whole], len(points))[1]
    many_beside = np.maximum(np.bincount(edges.ravel(), minlength=len(points)), 1)

    def beside(values):
        """The mean of each point's neighbors."""
        total = np.stack([np.bincount(np.r_[edges[:, 0], edges[:, 1]], np.r_[column[edges[:, 1]], column[edges[:, 0]]], len(points)) for column in values.T], 1)
        return total / many_beside[:, None]

    def through(some):
        """Which of these faces go through each other, twice for each pair."""
        rows = faces[whole][some]
        return some[crossings(now[rows], unit(facing(now, rows)), (shape[some], shape[some]), EXACT * np.abs(now).max())[0]]
    now, best, first, close = points.copy(), points, None, np.arange(whole.sum())
    if spots is not None:
        close = np.flatnonzero(gap(points[faces[whole]].mean(1), spots).min(1) < near)
    for _ in range(rounds):
        i = through(close)
        if first is None:
            first = least = len(i) // 2
            ring = np.isin(np.arange(len(points)), faces[whole][i])[:, None].astype(float)
            for _ in range(12):  # only clay this close can change
                ring = beside(ring) + ring
            close = np.intersect1d(close, np.flatnonzero((ring[faces[whole]] > 0).any((1, 2))))
        elif len(i) // 2 < least:
            best, least = now.copy(), len(i) // 2
        if not len(i):
            break
        much = np.zeros((len(points), 1))
        much[faces[whole][i].ravel()] = 1
        for _ in range(4):
            much = np.maximum(much, np.minimum(1.1 * beside(much), 1))
        for _ in range(4):
            now += 0.5 * much * (beside(now) - now)
    if np.linalg.norm(best - points, axis=1).max() > TOO_FAR * np.linalg.norm(np.ptp(points, 0)):
        best, least = points, first
    where = np.zeros(len(part.points), int)
    where[part.faces.ravel()] = faces.ravel()
    return np.where(np.isin(np.arange(len(part.points)), part.faces)[:, None], best[where], part.points), first, least


# Saving

def turned(normals, before, after):
    """Turn these directions the way that brings one direction to the other."""
    axis, level = np.cross(before, after), (before * after).sum(1, keepdims=True)
    return unit(normals * level + np.cross(axis, normals) + axis * (axis * normals).sum(1, keepdims=True) / np.maximum(1 + level, 1e-6))


def leaning(points, faces):
    """The way a smooth surface faces at each point."""
    push = facing(points, faces)
    return unit(np.stack([np.bincount(faces.ravel(), np.repeat(push[:, k], 3), len(points)) for k in range(3)], 1))


def put(file, part, points):
    """Write the new places of a part's points into the file, in the same order. Everything else stays as it was."""
    doc, node = file.json, file.json["nodes"][part.node]
    own, at, made = np.linalg.solve(part.matrix[:3, :3], (points - part.matrix[:3, 3]).T).T, 0, []
    same = np.empty(len(points), int)
    same[part.faces.ravel()] = part.places[1].ravel()
    ways = [leaning(p, part.places[1])[same] for p in (part.places[0], placed(part, points))]
    for old, _ in part.surfaces:
        has = {k: v for k, v in old["attributes"].items() if k != "TANGENT"}
        count = doc["accessors"][has["POSITION"]]["count"]
        rows = slice(at, at + count)
        held = {"POSITION": own[rows]}
        if "NORMAL" in has:
            held["NORMAL"] = unit(turned(file.posed(part.node, old)[1], ways[0][rows], ways[1][rows]) @ part.matrix[:3, :3])
        for what, values in held.items():
            values = values.astype("<f4")
            doc["bufferViews"].append({"buffer": 0, "byteOffset": len(file.bytes), "byteLength": values.nbytes})
            doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": 5126, "count": count, "type": "VEC3", "min": values.min(0).tolist(), "max": values.max(0).tolist()})
            has[what] = len(doc["accessors"]) - 1
            file.bytes += values.tobytes()
        made.append({**old, "attributes": has})
        at += count
    doc["meshes"].append({**doc["meshes"][node["mesh"]], "primitives": made})
    node["mesh"] = len(doc["meshes"]) - 1


def placed(part, points):
    """The new points with every place listed once, as in `part.places`."""
    once = np.empty_like(part.places[0])
    once[part.places[1].ravel()] = points[part.faces.ravel()]
    return once


# Fitting

CLOSE_BY = 0.004  # how near a place its mirror image is on a mirrored model, of its size


def mirrored(parts, close=CLOSE_BY):
    """Whether the sides of a model are mirror images of each other."""
    points = np.concatenate([p.points[np.unique(p.faces)] for p in parts])
    some, all_of = points[::len(points) // 400 + 1] * FLIP, points[::len(points) // 40000 + 1]
    apart = np.linalg.norm(np.ptp(points, 0))
    return np.median(gap(some, all_of).min(1)) < close * apart + np.median(gap(some * FLIP, all_of).min(1))


def uneven(parts, points):
    """How far the sides of a model that was mirrored are from mirror images of each other now, at most."""
    old, new = np.concatenate([part.points[np.unique(part.faces)] for part in parts]), np.concatenate([some[np.unique(part.faces)] for part, some in zip(parts, points)])
    apart = [0]
    for some in np.array_split(np.arange(0, len(old), len(old) // 2000 + 1), 20):  # a few at a time, to limit memory
        far = gap(old[some] * FLIP, old)
        off, twin = far.min(1), far.argmin(1)
        apart.append(np.max((np.linalg.norm(new[some] * FLIP - new[twin], axis=1) - off)[off < CLOSE_BY * np.linalg.norm(np.ptp(old, 0))], initial=0))
    return max(apart)


def read_views(path, marks, parts, out, wanted=None):
    """Every picture of the marks file, or only those `wanted` by name, with its lines and its camera so far."""
    views, lines = [], lines_on_model(path, marks, parts)
    for name, given in zip(picture_names([path.parent / given["file"] for given in marks["pictures"]]), marks["pictures"]):
        if wanted is not None and name not in wanted:
            continue
        if len(given["points"]) < 2:
            raise Unreadable(f"Mark two or more points in {name} that are also on the model to set position and scale.")
        picture = load_marked(path.parent / given["file"], given)
        points, pixels, straight, absent = read_pair(path, marks, given, parts, out, picture.width)
        places, wide = np.array(list(points.values())), picture.info["mirrored"]

        def traced(what, line):
            if not isinstance(line, list) or len(line) < 2:
                raise Unreadable(f"{name}: {what} needs two or more pixels.")
            line = np.array([numbers(f"{name}: {what}, pixel {i},", at, 2) for i, at in enumerate(line, 1)])
            return smooth((wide, 0) + line * (-1, 1) if wide else line)
        own, outline = given.get("lines") or {}, pieces(given.get("outline"))
        unused, own = [line for line in own if line not in (marks.get("lines") or {})], {line: at for line, at in own.items() if line in lines}
        if "angle" in given:
            camera = Camera(*given["angle"][:2], tuple(places.mean(0)), 4 * np.linalg.norm(np.ptp(places, 0)) or 1, *given["angle"][2:])
            camera = fit_spots(np.c_[pixels, places], camera, picture.size, max(OFF * np.linalg.norm(np.ptp(pixels, 0)), 1))[0]
        else:
            camera = find_camera(parts, points, pixels, straight, picture.size, (None,) * 4)["camera"]
        views.append(View(name, picture, camera, numbers(f'{name}: "trust"', given.get("trust", 1), above=0, most=1), list(points), places, pixels,
                          {n: (traced(f'line "{n}"', line), lines[n]) for n, line in own.items()}, [traced('"outline"', line) for line in outline], camera if "angle" in given else None, len(given.get("angle", ())) == 4, unused=unused, absent=absent))
    return views


def simplest(views, marks, span, even_sides):
    """Which pictures were taken with a lens that shows, and whether both sides of a mirrored model stay alike. Marks that are a little off can look like
    a lens or like sides that differ, so either has to explain them clearly better than clumsy marks do."""
    def tried(lenses, uneven):
        found = []
        for clumsy in CLUMSY:
            some = [replace(view, lens=lens) for view, lens in zip(views, lenses)]
            found.append((solve(some, marks, span, FIRST, uneven, 1, clumsy).likely, [view.camera for view in some]))
        return max(found, key=lambda f: f[0])
    lenses, uneven = [LENS * (view.camera.fov > 0 and not view.kept) for view in views], UNEVEN[0] if even_sides else None
    best, cameras = tried(lenses, uneven)
    for n, view in enumerate(views):
        if not lenses[n] and not view.kept and len(view.names) >= ENOUGH:
            with_lens = [*lenses[:n], LENS, *lenses[n + 1:]]
            better, there = tried(with_lens, uneven)
            if better > best + SURER:
                lenses, best, cameras = with_lens, better, there
    if even_sides:
        even_sides = bool(tried(lenses, APART_BY)[0] < best + SURE_APART)
    # The search goes on from the cameras with a lens, as they can be far from where it started.
    return [replace(view, lens=lens, camera=camera) if lens else view for view, lens, camera in zip(views, lenses, cameras)], even_sides


def fit(parts, views, even_sides):
    """Bend the model until its marks lie where the pictures show them: first the points, then the lines too. Before that, stretch all of it if its
    proportions are far off. Gives the new points of every part, how many times its size the clay got at each, the span of the marks, what `left_out`
    says about the points, how far it was stretched, and whether both sides stayed alike."""
    every = np.concatenate([view.places for view in views])
    span = np.linalg.norm(np.ptp(np.concatenate([every, every * FLIP]) if even_sides else every, 0))
    if not span > 0:
        raise Unreadable("All points sit on one spot. Spread marks across width, height and depth.")
    points, volume, alone = [part.points for part in parts], [np.ones(len(part.points)) for part in parts], None
    places = [[view.places, *(line for _, line in view.lines.values())] for view in views]
    middle = every.mean(0) * ((0, 1, 1) if even_sides else 1)
    stretch = stretched(views, span, middle)
    if (stretch != 1).any():
        points, places = [middle + (some - middle) * stretch for some in points], [[middle + (some - middle) * stretch for some in own] for own in places]
    share = UNEVEN if even_sides else (None, None)
    for n, (kernels, loose) in enumerate(((FIRST, 1), (SECOND, 1 / 5))):
        marks = []
        for view, (own, *lines) in zip(views, places):
            rows, wide = [points_of(view, own, CAREFUL)], np.linalg.norm(np.ptp(view.pixels, 0))
            if alone:
                now = [Part(part.name, some, part.faces) for part, some in zip(parts, points)]
                for some in [*(outlined(now, view, span, wide) if view.outline else []), *along_lines(view, lines, wide)]:
                    rows.append((*some, np.full(len(some[0]), ALONG * (0.01 / EVERY) ** 0.5 / view.trust)))
            marks.append([np.concatenate(some) for some in zip(*rows)])
        if not alone:
            views[:], even_sides = simplest(views, marks, span, even_sides)
            share = UNEVEN if even_sides else (APART_BY, APART_BY) if share[0] else share
        warp = solve(views, marks, span, kernels, share[n], loose)
        alone = alone or left_out(views, warp)
        moved, larger = zip(*(warp.bend(some) for some in points))
        points, volume = [some + by for some, by in zip(points, moved)], [some * by for some, by in zip(volume, larger)]
        places = [[some + warp.bend(some)[0] for some in own] for own in places]
        if not any(view.lines or view.outline for view in views):
            break
    for view, (own, *lines) in zip(views, places):
        view.now, wide = own, np.linalg.norm(np.ptp(view.pixels, 0))
        view.held = tuple(np.concatenate(some) for some in zip((own.repeat(2, 0), np.tile(BOTH, (len(own), 1))), *((at, across) for at, _, across in along_lines(view, lines, wide))))
    return points, volume, span, alone, stretch, even_sides


# What to say

def left_out(views, warp):
    """How far from its pixels the other marks would put each mark: (meters, how odd that is, view, its number), the oddest first."""
    return sorted(((*warp.left_out(rows), view, i) for view in views for i, rows in enumerate(view.rows)), key=lambda f: -f[1])


def moves_of(view):
    """How far its points still are from their pixels, as Reference overlay measures it."""
    others, soft_by = [], max(OFF * np.linalg.norm(np.ptp(view.pixels, 0)), 1)
    spots, best = np.c_[view.pixels, view.now], view.see(np.zeros(7), view.now)[0] - view.pixels
    for a, b in TURNS:
        try:
            other = fit_spots(spots, replace(view.camera, yaw=view.camera.yaw + a, elevation=view.camera.elevation + b), view.size, soft_by)[0]
        except Unreadable:
            continue
        if fits_too(other.project(view.now, view.size)[:, :2] - view.pixels, best, soft_by):
            others.append(other)
    there = view.see(np.zeros(7), view.now)[0]
    return measured(SimpleNamespace(camera=view.camera, others=others, places=view.now, marks=dict(zip(view.names, np.stack([view.pixels, there], 1)))), view.size)


def turn_words(camera):
    return f"{camera.yaw:.0f}, {camera.elevation:.0f}" + (f", {camera.roll:.0f}" if abs(camera.roll) >= 0.5 else "")


def proportions(stretch):
    """What was done to the proportions of the whole model."""
    if (stretch == 1).all():
        return []
    ways = [(abs(np.log(by)), f"{abs(by - 1):.0%} {more if by > 1 else less}") for by, more, less in zip(stretch, ("wider", "taller", "deeper"), ("narrower", "shorter", "shallower")) if abs(by - 1) > 0.02]
    return [f"Proportions were far off: scaled whole model {listed([way for _, way in sorted(ways, reverse=True)])} before bending."]


def odd_ones(off, span):
    """The marks that the others put clearly elsewhere, from what `left_out` says."""
    usual = np.median([odd for _, odd, *_ in off])
    return [mark for mark in off if mark[1] > ODD * usual and mark[0] > 0.02 * span][:3]


def report(views, off, span, alike):
    """What matters about a fit, the worst first."""
    said, write = [], millimeters(max(off[0][0], 1e-6))
    if strange := [f"{view.names[i]} in {view.name} ({write(far)} mm)" for far, _, view, i in odd_ones(off, span)]:
        said.append(f"Check {listed(strange)}: other marks put {'it' if len(strange) == 1 else 'them'} that far away (ignore if {'this mark is' if len(strange) == 1 else 'these marks are'} right{'; mark the mirror spot too for a one-sided feature' if alike else ''}).")
    for view in views:
        if view.given and (turn := between(view.given, view.camera, view.now.mean(0))) > SURE:
            said.append(f"Check marks in {view.name} first if your angle was right: camera moved {turn:.0f}° ({turn_words(view.camera)} vs {turn_words(view.given)}).")
    ways = np.array([view.camera.axes()[:, 2] for view in views])
    if (ways @ ways.T).min() > np.cos(np.radians(APART)):
        said.append(("Add a side picture to fit depth: one picture shows none" if len(views) == 1 else "Add a picture from another side to fit depth: these angles are nearly the same") + ", so input depth stayed unchanged.")
    if wrong := sorted(((not sure, -float(far), f"  {name} in {view.name}: {way}") for view in views for name, far, sure, way in each_move(moves_of(view)))):
        said.append("Still off (mm: picture direction, then model x, y, z):")
        said += [line + ", less sure" * unsure for unsure, _, line in wrong[:WORST]] + [f"  and {len(wrong) - WORST} more"] * (len(wrong) > WORST)
        if any(unsure for unsure, *_ in wrong[:WORST]):
            said.append("Less sure: a slightly different camera or one wrong mark could explain half or more.")
    for view in views:
        missed = [list(run) for lost, run in groupby(view.lost, lambda spot: spot is not None) if lost]
        if sum(map(len, missed)) > LOST * len(view.lost):
            longest = max(missed, key=len)
            across, down = longest[len(longest) // 2]
            across = view.picture.info["mirrored"] - across if view.picture.info["mirrored"] else across
            said.append(f"Mark points or add a surface line near {across:.0f}, {down:.0f} in {view.name}: {sum(map(len, missed)) / len(view.lost):.0%} of its outline had no model edge close enough to follow.")
    for view in views:
        if view.absent:
            said.append(f"{view.name}:{without(view.absent)}")
        if view.unused:
            said.append(f'Skipped {"line" if len(view.unused) == 1 else "lines"} {listed(view.unused)} in {view.name}: add model places to "lines" beside "points" to fit {"it" if len(view.unused) == 1 else "them"}.')
    names = {name for view in views for name in view.names}
    if len(names) < FEW_MARKS:
        said.append(f"Add more points (only {many(len(names), 'point')}): under {FEW_MARKS} barely moves unmarked clay; 15 to 20 work well.")
    best = max(view.trust for view in views)
    said.append(f"Expect about {write(np.mean([far for far, _, view, _ in off if view.trust == best]))} mm error on unmarked areas (average miss when each point is held out).")
    return said


def unmarked(parts, before, after, views, span, alike):
    """Where the surface turned most though nothing is marked there: degrees, the place now, and the mark nearest to it. None if it turned little."""
    marks, now = (np.concatenate(some) for some in zip(*((np.concatenate([view.places, *(line for _, line in view.lines.values())]), view.held[0]) for view in views)))
    marks, now = (np.concatenate([some, some * FLIP]) if alike else some for some in (marks, now))
    olds, news, ways = [], [], []
    every = sum(len(part.points) for part in parts) // 5000 + 1  # enough to tell, however many parts and triangles there are
    for part, a, b in zip(parts, before, after):
        faces, few = part.places[1], np.unique(part.places[1])
        a, b = placed(part, a), placed(part, b)
        few = few[::every]
        olds, news, ways = [*olds, a[few]], [*news, b[few]], [*ways, np.stack([leaning(a, faces)[few], leaning(b, faces)[few]])]
    old, new, (old_way, new_way) = np.concatenate(olds), np.concatenate(news), np.concatenate(ways, 1)
    turn = as_one(old, new)[1]
    turned_by = np.degrees(np.arccos(np.clip((old_way @ turn.T * new_way).sum(1), -1, 1)))
    free = np.flatnonzero(np.minimum(gap(old, marks).min(1), gap(new, now).min(1)) > FREE * span)
    if not len(free):
        return None
    close = gap(new[free], new) < NEAR * span
    mean = close @ turned_by / close.sum(1)
    if mean.max() < TURNED:
        return None
    place = new[free[mean.argmax()]]
    far, name = min((np.linalg.norm(at - place), name) for view in views for name, at in zip(view.names, view.now))
    return mean.max(), place, name


def tile(view, parts, area):
    """The picture, the model from its camera, and the model over the picture, all at one size."""
    left, top, right, bottom = area
    zoom = TILE / max(right - left, bottom - top)
    size = round((right - left) * zoom), round((bottom - top) * zoom)
    photo = window(view.picture, (left, top, left + size[0] / zoom, top + size[1] / zoom), size)
    photo.info["views"] = shown(size, (left, top, zoom), None, view.picture.info.get("mirrored"))
    return photo, draw(parts, view.camera, view.size, (left, top, zoom, *size)), zoom


def sheet(views, before, after, head):
    """Every picture beside the model before and after, then both turned."""
    rows, drawn = [], False
    for view in views:
        there, spots = view.see(np.zeros(7), view.now)[0], [view.pixels, *(line for line, _ in view.lines.values()), *view.outline]
        low, high = np.min([s.min(0) for s in spots], 0), np.max([s.max(0) for s in spots], 0)
        edge = 0.12 * (high - low).max()
        area = *(low - edge), *(high + edge)
        (photo, old, zoom), new = tile(view, before, area), tile(view, after, area)[1]
        here, shows = (np.asarray(p.getchannel("A")) > 127 for p in (new, photo))
        over = stacked(photo, here, shows, view.picture.getchannel("A").getextrema()[0] == 0)
        for line in (*(line for line, _ in view.lines.values()), *view.outline):
            draw_lines(over, {"": (line - area[:2]) * zoom})
        both = {name: (np.stack([want, got]) - area[:2]) * zoom for name, want, got in zip(view.names, view.pixels, there)}
        moves = {name: (far, sure) for name, far, sure, _ in each_move(moves_of(view))}
        draw_moves(over, both, moves)
        for want, _ in both.values():
            mark(over, want[None], SPOT)
        drawn |= bool(moves)
        rows.append([(on_paper(photo), view.name), (on_paper(old), "Before"), (on_paper(new), "After"), (over, "After, over the picture")])
    side = 1 if sum(view.camera.axes()[0, 2] * view.trust for view in views) >= 0 else -1
    turns = [(yaw * side, 0) for yaw in (0, 45, 90, 180)]
    (_, (wide, _)), tall = frame(after, turns, TALL), TALL
    for when, parts in (("Before", before), ("After", after)):
        cameras, size = frame(parts, turns, round(tall * min(TILE / wide, 1)))
        rows.append([(on_paper(draw(parts, camera, size)), f"{when}  {camera.label}") for camera in cameras])
    traced = any(view.lines or view.outline for view in views)
    return page("Fit to marks", [head, "Pink: fitted model edge. Green rings: marked points" + ". Blue: traced lines" * traced + "." +
                                 " Arrows: remaining moves (mm)." * drawn], rows)


def fit_to_marks(args):
    begun = time.perf_counter()
    for path, end in ((args.out, ".glb"), (args.show, ".png")):
        if path and path.suffix.lower() != end:
            raise Unreadable(f"Output {'model must end in .glb' if end == '.glb' else 'picture must end in .png'}.")
    marks = open_marks(args.marks, twice=True)
    pictures = [args.marks.parent / given["file"] for given in marks["pictures"]]
    for path in filter(None, (args.out, args.show)):
        spare(path, args.model, args.marks, *pictures, *sheets_in(marks, args.marks.parent), *(args.marks.parent / marks[key] for key in ["model"] if key in marks))
    file = File(args.model)
    parts = file.parts
    for part in parts:
        if any("targets" in piece or "JOINTS_0" in piece["attributes"] for piece, _ in part.surfaces):
            raise Unreadable(f"Fit {part.title} before adding bones or shape keys: they would no longer match the new shape.")
    solids = named(args.solid, parts)
    before = [tangles(part, part.points) for part in parts]
    views = read_views(args.marks, marks, parts, args.out)
    smoothed, start_from = np.zeros(len(parts)), parts
    if args.untangle:
        fixed = [untangled(part)[0] if len(old) else part.points for part, old in zip(parts, before)]
        smoothed = [np.linalg.norm(some - part.points, axis=1).max() for part, some in zip(parts, fixed)]
        start_from = [Part(part.name, some, part.faces) for part, some in zip(parts, fixed)]
    mirror = mirrored(parts)
    points, volume, span, alone, stretch, alike = fit(start_from, views, mirror)
    worst = min(range(len(parts)), key=lambda n: volume[n].min())
    if volume[worst].min() <= 0:
        place = start_from[worst].points[volume[worst].argmin()]
        near = sorted({name: np.linalg.norm(at - place) for view in views for name, at in zip(view.names, view.places)}.items(), key=lambda t: t[1])[:3]
        far, _, view, i = alone[0]
        raise Unreadable(f"Nothing saved: {parts[worst].title} would fold near {listed([name for name, _ in near])} (nearby marks pull far apart or past each other). "
                         f"Check those marks and {view.names[i]} in {view.name} (other marks put it {length(far, 2)} away), or start from a closer base model.")
    bent = [some.copy() for some in points]
    soft_ones = [n for n in range(len(parts)) if n not in solids]
    free = unmarked(*([some[n] for n in soft_ones] for some in (start_from, [part.points for part in start_from], points)), views, span, alike) if soft_ones else None
    seated = []
    groups = nested(solids, start_from)
    found = []
    for group in groups:
        found.append(set_in(group, solids, start_from, points, views, [lambda on=on: on()[:3] for _, on in found if on]))
    for group, (size, on) in zip(groups, found):  # clay on one can move again for the next, so this is said at the end
        off, deep = on()[3:] if on else (None, 0)
        words = f"{listed([parts[n].title for n in group])}: moved whole" + " together" * (len(group) > 1) + (f", scaled {abs(size - 1):.0%} {'up' if size > 1 else 'down'}" if abs(size - 1) >= 0.005 else "")
        seated.append(words + ("; hidden in all pictures, so surrounding clay was left alone." if off is None else f"; surrounding clay refitted within {length(off, 2)}." if not deep else
                               f"; lift surrounding clay with glopper tool clay-brush (still {length(deep, 2)} inside)."))
    if solids:  # marks on that clay went along
        old, by = np.concatenate(bent), np.concatenate(points) - np.concatenate(bent)
        for view in views:
            view.now = view.now + by[gap(view.now, old).argmin(1)]
    crossed = []
    for part, begin, new, old, far in zip(parts, start_from, points, before, smoothed):
        now = tangles(part, new)
        base = tangles(part, begin.points) if args.untangle else old
        more = fresh(begin, new, base, now, 0.01 * span)
        if len(more):  # triangles are flat, so where clay lies close to clay, even a smooth bend can bring a few through each other
            new = untangled(Part(part.name, new, part.faces), more, 0.02 * span)[0]
            now = tangles(part, new)
            more = fresh(begin, new, base, now, 0.01 * span)
        if len(more):
            raise Unreadable(f"Nothing saved: {part.title} would go through itself in {len(more)} new places (first near {np.round(more[0], 4).tolist()}). Check nearby marks"
                             + (", or drop --solid" if solids else "") + ".")
        if len(old) and args.untangle and far:
            crossed.append(f"{part.title} went through itself in {many(len(old), 'place')}, now {len(now) or 'none'} (max move {length(far, 2)}).")
        elif len(old):
            crossed.append(f"{part.title} goes through itself in {many(len(now), 'place')} ({len(old)} on input). " +
                           ("Left alone: smoothing would change its shape." if args.untangle else "Run with --untangle to smooth them away."))
        put(file, part, new)
    save(args.out, glb(file.json, file.bytes))
    after = File(args.out).parts
    told = proportions(stretch) + report(views, alone, span, alike)
    if free:
        told.append(f"Inspect unmarked clay beyond {free[2]} (near {', '.join(f'{v:.2f}' for v in free[1])}) from all sides: its surface turned {free[0]:.0f}°, more than any other unmarked area. Add a mark there to hold it.")
    told += seated + crossed + ["Cameras found (copy into marks file to reuse):", *(f"  {view.name}: {in_marks(view.camera)}" + f" (under {ENOUGH} points: no perspective assumed)" * (len(view.names) < ENOUGH and not view.kept) for view in views)]
    count = len({name for view in views for name in view.names}), len({name for view in views for name in view.lines}) + sum(len(view.outline) for view in views)
    head = f"{args.out.name}: fitted to {many(len(views), 'picture')} with {many(count[0], 'point')}" + f" and {many(count[1], 'traced line')}" * bool(count[1]) + (", both sides alike" if alike else f", each side on its own (up to {length(uneven(start_from, points), 2)} apart)" if mirror else "") + "."
    if args.show:
        save_sheet(sheet(views, parts, after, head), args.show)
    return "\n".join([f"{head[:-1]}, in {time.perf_counter() - begun:.0f} s.", *told])


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("model", type=Path, metavar="MODEL.glb")
    ap.add_argument("--marks", type=Path, required=True, metavar="MARKS.json", help="marks file (same format as Reference overlay) with points on the model and in each picture")
    ap.add_argument("--out", type=Path, required=True, metavar="NEW.glb")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png", help="draw each picture beside the model before and after")
    ap.add_argument("--solid", nargs="+", default=[], metavar="PART", help="parts that keep their shape (e.g. eye in a socket): move whole, with surrounding clay refitted")
    ap.add_argument("--untangle", action="store_true", help="first smooth places where the input goes through itself")
    start(fit_to_marks, ap)
