"""Bend a model you already have until it fits its reference pictures, in one step, from places marked on both.

glopper tool fit-to-marks MODEL.glb --marks marks.json --out NEW.glb --show fit.png

Use it in Blockout, when you start from a finished model of the same kind of thing: a head, a hand, an animal, a boot. The model keeps
everything it has, and gets the proportions and forms of the pictures.

  1. Write the same marks file as for glopper tool reference-overlay (its --help says how to read places off a sheet). Mark 15 to 20
     points in the main picture: ends, corners, the narrowest and widest spots, both sides of everything long. Mark what you can in the
     others. A point can be in one picture or in several, and each picture needs two or more.
  2. Say from which side each picture is seen with "angle": [yaw, elevation]. It is only a start, the tool finds the camera itself.
  3. Trace what matters between the points, all in pixels of the picture:
     - "outline" follows the edge of the model against what is behind it. Trace it in every picture where you can see it. Several pieces are
       fine: [[[x, y], ...], [[x, y], ...]]. Leave out where hair, clothes or another part covers the edge, and trace a soft turn that is no edge
       on the model as a line instead.
     - "lines" are lines on the surface, such as a seam or a crease. Give each a name, its places on the model beside "points", and its pixels
       in each picture that shows it. Both have to start and end at the same spots, and run the same way.
  4. Trust a generated or uncertain picture less, with "trust" above 0 and up to 1. 0.5 suits a generated side view beside a real or approved
     picture.

       {"points": {"toe": [412, 633, "turn.png"], "top": [410, 180, "turn.png"], "heel": [1010, 662, "side.png"]},
        "lines": {"seam": [[380, 500, "turn.png"], [412, 504, "turn.png"], [444, 500, "turn.png"]]},
        "pictures": [{"file": "front.png", "angle": [0, 0], "points": {"toe": [541, 748], "top": [540, 210]},
                      "lines": {"seam": [[500, 630], [541, 636], [580, 631]]}, "outline": [[300, 480], [290, 560], [310, 640]]},
                     {"file": "side.png", "angle": [90, 0], "trust": 0.5, "points": {"toe": [220, 750], "heel": [480, 790]}}]}

  5. Run it, read what it says and look at the picture, above all at the turned views. Correct the marks and run it again on the model you
     started from, not on the result.
  6. Lay the result over the pictures with glopper tool reference-overlay and the same marks file. For that, name the model you started
     from under "model" in it, beside "points". The marks then follow to the new shape. If a camera ended far from the "angle" you
     guessed, put the angle that the tool names into the file first.

Name parts that must keep their shape with --solid, such as a ball in a socket. They move whole, turn and change size, and the clay around
them lies on them again.

What it says:

  "Look again at" names marks that do not go with the others. A wrong one bends the clay around it.
  "Still off" lists what the model misses, the farthest first: up, down, left and right in the picture, then along the model's own directions.
  "Look at the clay beyond" names the unmarked part whose surface turned most, such as what hair or clothes hide in every picture.
  "Goes through itself" counts places that came with the model. Right beside them the count can change a little. It saves nothing if
  the marks would fold the clay or push it through itself anywhere else. --untangle smooths small ones away
  first, and leaves a part alone if that would change its shape.

What it cannot do:

  - Depth. One picture says nothing about it, so it stays that of the model you started from. Two pictures from different sides show it.
  - Add or remove anything, such as a finger, a hole or a heel under a flat sole.
  - Turn a model into a very different one. Choose one with the same parts and a similar pose.
  - Small forms between the marks. Shape them afterwards with glopper tool clay-brush.

A model whose sides are mirror images stays that way, unless the marks clearly show that its sides differ. The size of the
model stays its own, and its points keep their order.
"""
import time
from dataclasses import dataclass, field, replace
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from build_clay import curve, glb, known, numbers, save
from camera import OFF, SURE, TURNS, between, find_camera, fits_too, open_marks, picture_names, places_of, read_pair
from model import File, Part, Unreadable, facing, listed, many, named, unit
from part_contacts import nearest_face
from picture import Camera, draw, frame, length, mark, on_paper, options, page, seen, shown, spare, start
from reference_overlay import SPOT, draw_lines, draw_moves, each_move, fit_spots, load_marked, measured, millimeters, pieces, stacked, window
from soft_clay import gap, sides
from surface import EXACT, crossings, surface
from warp import FLIP, Warp

# All of these are shares of the span: how far apart the marks lie on the model.
FIRST = (2, 0.1), (0.47, 0.034), (0.19, 0.017), (0.077, 0.0068)  # how far around a place moves with it, and how far such places usually move
SECOND = (2, 0.03), (0.3, 0.017), (0.12, 0.0127), (0.047, 0.0064)
CAREFUL = 0.0015     # how far off a mark can be in a picture that is trusted fully
ALONG = 0.0025       # the same for a place on a line
EVERY = 0.018        # how far apart the places on a line are, of the span across the marks in the picture
UNEVEN = 0.03, 0.05  # how much of a move the two sides of a mirrored model need not share, in the first and second step
APART_BY, SURER = 2, 3  # the same if they differ in the pictures, and how much better that has to explain the marks (20 times as likely)
TOO_FAR = 0.04  # how far a point can move to smooth away a tangle, of the size of its part
STRETCH, ROUGH, CLOSE = 0.5, 0.04, 0.15  # how much a whole model can be stretched, how rough a fit that is, and what is too little to do it
FREE, NEAR, TURNED = 0.2, 0.06, 5  # how far from every mark clay counts as unmarked, over how much of it the turn is averaged, and how many degrees are worth saying
LOST = 0.25  # how much of an outline can be out of reach before that is worth saying
ODD = 3  # how many times stranger than usual a mark is that may be wrong
WORST, FEW_MARKS, APART, TILE, TALL = 4, 10, 20, 480, 640
LOOSE = np.array([5, 4, 2, 0.04, 0.25, 0.25])  # how far off a camera can start: yaw, elevation, roll, size, across and up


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
        return Camera(c.yaw + by[0], c.elevation + by[1], tuple(np.asarray(c.center) + c.axes()[:, :2] @ by[4:]), c.height * np.exp(by[3]), c.roll + by[2], c.fov)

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
        slope = np.stack([((self.see(by + step, now)[0] - there) * across).sum(1) * meters / step.max() for step in 1e-5 * np.eye(6)], 1)
        return ways, ((pixels - there) * across).sum(1) * meters + (ways * (now - start)).sum(1) + slope @ by, slope


BOTH = np.array([(1.0, 0), (0, 1)])


def solve(views, marks, span, kernels, uneven, loose):
    """The warp that brings every mark to its pixels, with all cameras found along the way. `marks` has rows of places, pixels, the way across that counts
    and how far off it can be, for each view."""
    count = np.cumsum([0, *(len(m[0]) for m in marks)])
    places, by = np.concatenate([m[0] for m in marks]), np.zeros((len(views), 6))
    now, loose, much = places, np.tile(loose * np.r_[1, 1, 1, 1, span, span], len(views)), 1
    for _ in range(12):
        found = [view.says(b, m[0], now[s:e], *m[1:3]) for view, b, m, s, e in zip(views, by, marks, count, count[1:])]
        slope = np.zeros((len(places), 6 * len(views)))
        for n, (f, s, e) in enumerate(zip(found, count, count[1:])):
            slope[s:e, 6 * n:6 * n + 6] = f[2]
        warp = Warp(places, np.concatenate([f[0] for f in found]), np.concatenate([f[1] for f in found]), np.concatenate([m[3] for m in marks]) * span,
                    slope, loose / much, [(reach * span, usual * span) for reach, usual in kernels], uneven)
        # Clay that has to move more than usual says nothing against the cameras, so they do not give way for it.
        much = max(much, (warp.pull @ np.concatenate([f[1] for f in found]) / len(places)) ** 0.5)
        change = np.abs(places + warp.bend(places)[0] - now).max() + np.abs(slope @ (warp.cameras - by.ravel())).max()
        now, by = places + warp.bend(places)[0], warp.cameras.reshape(-1, 6)
        if change < 1e-4 * span:
            break
    for view, b, s in zip(views, by, count):
        view.camera, view.rows = view.turned(b), s + np.arange(2 * len(view.pixels)).reshape(-1, 2)
    return warp


def stretched(views, span, middle):
    """How many times wider, taller and deeper the whole model has to get, about its middle, so the marks lie roughly right, with all cameras found along
    the way. One if that is close to how it is."""
    grown, by, places = np.zeros(3), np.zeros((len(views), 6)), [np.repeat(view.places, 2, 0) - middle for view in views]
    count, firm = 6 * len(views), np.r_[np.full(3, STRETCH), np.tile(LOOSE * np.r_[1, 1, 1, 1, span, span], len(views))] ** -2.0
    for _ in range(20):
        rows, wanted = [], []
        for n, (view, start, b) in enumerate(zip(views, places, by)):
            now = start * np.exp(grown)
            ways, far, slope = view.says(b, now + middle, now + middle, np.repeat(view.pixels, 2, 0), np.tile(BOTH, (len(now) // 2, 1)))
            row = np.zeros((len(now), 3 + count))
            row[:, :3], row[:, 3 + 6 * n:9 + 6 * n] = ways * now, slope
            rows.append(row * view.trust)
            wanted.append((far + (ways * now) @ grown) * view.trust)
        rows, wanted = np.concatenate(rows) / (ROUGH * span), np.concatenate(wanted) / (ROUGH * span)
        found = np.linalg.solve(rows.T @ rows + np.diag(firm), rows.T @ wanted)
        change, grown, by = np.abs(found[:3] - grown).max(), found[:3], found[3:].reshape(-1, 6)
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


def even(line, count):
    """Places at even steps along a line of pixels or places."""
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return np.transpose([np.interp(np.linspace(0, gone[-1], count), gone, x) for x in line.T])


def smooth(line):
    """A smooth line through these places, close enough together to measure along."""
    line = np.array(line, float)
    line = line[np.r_[True, np.any(np.diff(line, axis=0), axis=1)]]
    return line if len(line) < 3 else curve(line, np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / 100)


def ways_across(line):
    """The way across a line at each of its places."""
    along = np.gradient(line, axis=0)
    return unit(np.stack([-along[:, 1], along[:, 0]], 1))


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
        seen_at = view.see(np.zeros(6), places)[0]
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


def in_sight(solid, parts, points, views):
    """The middles of the faces of a part that any picture sees."""
    now = [Part(part.name, some, part.faces) for part, some in zip(parts, points)]
    first, found = sum(len(part.faces) for part in parts[:solid]), set()
    for view in views:
        there = view.see(np.zeros(6), points[solid])[0]
        low, long = there.min(0), np.ptp(there, 0).max()
        near, face, _ = seen(now, view.camera, view.size, low, 300 / max(long, 1e-9), (300, 300))
        found.update(face[np.isfinite(near)].tolist())
    rows = np.array(sorted(found), int) - first
    return rows[(rows >= 0) & (rows < len(parts[solid].faces))]


GROW, HELD = 0.5, 0.01  # how readily a solid part changes size, and how far off a mark can end on the clay around it, of its radius


def set_in(solid, parts, points, views):
    """Move a solid part whole and let it settle behind the clay around the piece of it that shows. Then bend that clay so it lies on it as before, or just
    off it where it was inside. What lies on the rest of it goes where it goes. Changes `points`, which has the points of every part. Gives how much
    larger it got, how far the clay had to move, and how deep the deepest of it that shows is still inside."""
    old, new, faces = parts[solid].points, points[solid], parts[solid].faces
    size, turn = as_one(old, new)
    middle, to, wide = old.mean(0), new.mean(0), np.linalg.norm(np.ptp(old, 0)) / 12 ** 0.5  # the radius of a ball
    reach, room, cell, around = 0.15 * wide, 0.01 * wide, 0.15 * wide, []
    for n, part in enumerate(parts):
        if n != solid:
            close = np.flatnonzero(((part.points > old.min(0) - reach) & (part.points < old.max(0) + reach)).all(1))
            above = height(part.points[close], old[faces])[0] if len(close) else np.zeros(0)
            around.append((part.points[close][above < reach], points[n][close][above < reach], above[above < reach]))
    base, now, before = (np.concatenate(some) for some in zip(*around)) if around else (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0))
    # The clay nearest to it in every small cell. What is farther off follows, so no layer goes through another.
    order = np.lexsort((before, *np.floor(base / cell).astype(int).T))
    touch = order[np.r_[True, np.diff(np.floor(base[order] / cell), axis=0).any(1)][:len(order)]]
    base, now, before = base[touch], now[touch], before[touch]
    shows = np.zeros(len(base), bool)
    if len(base) and len(rows := in_sight(solid, parts, points, views)):
        shows = gap(base, old[faces[rows]].mean(1)).min(1) < 0.35 * wide

    def carried(places):
        return (places - middle) @ turn.T * size + to
    if not shows.any():
        points[solid] = carried(old)
        return size, None, 0
    # Its size and place are what fits the clay that shows best. Its size changes only as much as that clearly asks for.
    want, grown = np.maximum(before, room / size)[shows], size
    for _ in range(12):
        own = carried(old)
        above, way = height(now[shows], own[faces])
        off = above - want * size
        # Better a little loose than inside. Clay moved toward the camera does not show in its picture, clay moved across does.
        weight = np.where(off < 0, 3, 1) * (0.1 + sum(view.trust * (1 - (way * view.camera.toward(now[shows])).sum(1) ** 2) for view in views) / sum(view.trust for view in views))
        moves = np.c_[way, ((now[shows] - to) * way).sum(1) / wide]  # to one side, and larger
        step = np.linalg.solve((moves * weight[:, None]).T @ moves + weight.sum() * np.diag([0.01, 0.01, 0.01, GROW]),
                               (moves * weight[:, None]).T @ off - weight.sum() * np.r_[0, 0, 0, GROW * np.log(size / grown) * wide])
        to, size = to + step[:3], size * np.exp(step[3] / wide)
        if np.linalg.norm(step) < 1e-3 * wide:
            break
    want = want * size
    own, hidden = carried(old), np.flatnonzero(~shows)
    hidden = hidden[np.unique(np.floor(base[hidden] / (0.3 * wide)).astype(int), axis=0, return_index=True)[1]]
    # What is marked stays where the pictures show it, and moves only toward the camera or away from it.
    still = []
    for view in views:
        at, across = (some[np.linalg.norm(view.held[0] - to, axis=1) < 5 * wide] for some in view.held)
        still.append((at, view.says(np.zeros(6), at, at, np.zeros((len(at), 2)), across)[0], np.full(len(at), HELD * wide / view.trust)))
    for _ in range(2):
        above, way = height(now[shows], own[faces])
        places = np.concatenate([now[shows], np.repeat(now[hidden], 3, 0), *(some for some, *_ in still)])
        wanted = np.r_[want - above, (carried(base[hidden]) - now[hidden]).ravel()]
        lift = Warp(places, np.concatenate([way, np.tile(np.eye(3), (len(hidden), 1)), *(ways for _, ways, _ in still)]), np.r_[wanted, np.zeros(len(places) - len(wanted))],
                    np.concatenate([np.full(shows.sum(), 0.004 * wide), np.full(3 * len(hidden), 0.12 * wide), *(off for *_, off in still)]), np.zeros((len(places), 1)), np.ones(1),
                    [(1.2 * wide, 0.15 * wide), (0.4 * wide, 0.05 * wide)])
        now = now + lift.bend(now)[0]
        for n in range(len(parts)):
            close = np.flatnonzero(np.linalg.norm(points[n] - to, axis=1) < 5 * wide) if n != solid else []
            if len(close):
                by = lift.bend(points[n][close])[0]
                points[n][close] += by * soft((5 - np.linalg.norm(points[n][close] - to, axis=1) / wide) / 2)[:, None]
    points[solid] = own
    above = height(now[shows], own[faces])[0]
    return size, np.abs(above - want).max(), max(-above.min(), 0)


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

def mirrored(parts, close=0.004):
    """Whether the sides of a model are mirror images of each other."""
    points = np.concatenate([p.points[np.unique(p.faces)] for p in parts])
    some, all_of = points[::len(points) // 400 + 1] * FLIP, points[::len(points) // 40000 + 1]
    apart = np.linalg.norm(np.ptp(points, 0))
    return np.median(gap(some, all_of).min(1)) < close * apart + np.median(gap(some * FLIP, all_of).min(1))


def read_views(path, marks, parts, out):
    """Every picture of the marks file, with its lines and its camera so far."""
    views, lines = [], marks.get("lines") or {}
    if not isinstance(lines, dict) or not all(isinstance(line, list) and len(line) > 1 for line in lines.values()):
        raise Unreadable('"lines" beside "points" needs a name and two or more places on the model for each line.')
    spots = {name: [f"{name}, place {i}" for i in range(1, len(line) + 1)] for name, line in lines.items()}
    every = {spot: at for name, line in lines.items() for spot, at in zip(spots[name], line)}
    on_model = places_of(path, {**marks, "points": every}, list(every), parts)
    lines = {name: smooth([on_model[spot] for spot in some]) for name, some in spots.items()}
    for name, given in zip(picture_names([path.parent / given["file"] for given in marks["pictures"]]), marks["pictures"]):
        if len(given["points"]) < 2:
            raise Unreadable(f"Mark two or more points in {name} that are also on the model. They say where it sits and how large it is.")
        picture = load_marked(path.parent / given["file"], given)
        points, pixels, straight = read_pair(path, marks, given, parts, out, picture.width)
        places, wide = np.array(list(points.values())), picture.info["mirrored"]

        def traced(what, line):
            if not isinstance(line, list) or len(line) < 2:
                raise Unreadable(f"{name}: {what} needs two or more pixels.")
            line = np.array([numbers(f"{name}: {what}, pixel {i},", at, 2) for i, at in enumerate(line, 1)])
            return smooth((wide, 0) + line * (-1, 1) if wide else line)
        own, outline = given.get("lines") or {}, pieces(given.get("outline"))
        known(f'"lines" of {name}', own, list(lines))
        if "angle" in given:
            camera = Camera(*given["angle"][:2], tuple(places.mean(0)), 4 * np.linalg.norm(np.ptp(places, 0)) or 1, *given["angle"][2:])
            camera = fit_spots(np.c_[pixels, places], camera, picture.size, max(OFF * np.linalg.norm(np.ptp(pixels, 0)), 1))[0]
        else:
            camera = find_camera(parts, points, pixels, straight, picture.size, (None,) * 4)["camera"]
        views.append(View(name, picture, camera, numbers(f'{name}: "trust"', given.get("trust", 1), above=0, most=1), list(points), places, pixels,
                          {n: (traced(f'line "{n}"', line), lines[n]) for n, line in own.items()}, [traced('"outline"', line) for line in outline], camera if "angle" in given else None))
    return views


def fit(parts, views, even_sides):
    """Bend the model until its marks lie where the pictures show them: first the points, then the lines too. Before that, stretch all of it if its
    proportions are far off. Gives the new points of every part, how many times its size the clay got at each, the span of the marks, what `left_out`
    says about the points, how far it was stretched, and whether both sides stayed alike."""
    every = np.concatenate([view.places for view in views])
    span = np.linalg.norm(np.ptp(np.concatenate([every, every * FLIP]) if even_sides else every, 0))
    if not span > 0:
        raise Unreadable("All points sit at the same spot. Spread them across width, height and depth.")
    points, volume, alone = [part.points for part in parts], [np.ones(len(part.points)) for part in parts], None
    places = [[view.places, *(line for _, line in view.lines.values())] for view in views]
    middle = every.mean(0) * ((0, 1, 1) if even_sides else 1)
    stretch = stretched(views, span, middle)
    if (stretch != 1).any():
        points, places = [middle + (some - middle) * stretch for some in points], [[middle + (some - middle) * stretch for some in own] for own in places]
    share = UNEVEN if even_sides else (None, None)
    for n, (kernels, loose) in enumerate(((FIRST, LOOSE), (SECOND, LOOSE / 5))):
        marks = []
        for view, (own, *lines) in zip(views, places):
            rows, wide = [points_of(view, own, CAREFUL)], np.linalg.norm(np.ptp(view.pixels, 0))
            if alone:
                now = [Part(part.name, some, part.faces) for part, some in zip(parts, points)]
                for some in [*(outlined(now, view, span, wide) if view.outline else []), *along_lines(view, lines, wide)]:
                    rows.append((*some, np.full(len(some[0]), ALONG * (0.01 / EVERY) ** 0.5 / view.trust)))
            marks.append([np.concatenate(some) for some in zip(*rows)])
        tried = [replace(view) for view in views]
        warp = solve(views, marks, span, kernels, share[n], loose)
        if even_sides and not alone and (differ := solve(tried, marks, span, kernels, APART_BY, loose)).likely > warp.likely + SURER:
            views[:], warp, share, even_sides = tried, differ, (APART_BY, APART_BY), False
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
    spots, best = np.c_[view.pixels, view.now], view.see(np.zeros(6), view.now)[0] - view.pixels
    for a, b in TURNS:
        try:
            other = fit_spots(spots, replace(view.camera, yaw=view.camera.yaw + a, elevation=view.camera.elevation + b), view.size, soft_by)[0]
        except Unreadable:
            continue
        if fits_too(other.project(view.now, view.size)[:, :2] - view.pixels, best, soft_by):
            others.append(other)
    there = view.see(np.zeros(6), view.now)[0]
    return measured(SimpleNamespace(camera=view.camera, others=others, places=view.now, marks=dict(zip(view.names, np.stack([view.pixels, there], 1)))), view.size)


def turn_words(camera):
    return f"{camera.yaw:.0f}, {camera.elevation:.0f}" + (f", {camera.roll:.0f}" if abs(camera.roll) >= 0.5 else "")


def proportions(stretch):
    """What was done to the proportions of the whole model."""
    if (stretch == 1).all():
        return []
    ways = [(abs(np.log(by)), f"{abs(by - 1):.0%} {more if by > 1 else less}") for by, more, less in zip(stretch, ("wider", "taller", "deeper"), ("narrower", "shorter", "shallower")) if abs(by - 1) > 0.02]
    return [f"The model's proportions were far from the pictures. All of it was first made {listed([way for _, way in sorted(ways, reverse=True)])}, and then bent."]


def report(views, off, span):
    """What matters about a fit, the worst first."""
    said, usual, write = [], np.median([odd for _, odd, *_ in off]), millimeters(max(off[0][0], 1e-6))
    if strange := [f"{view.names[i]} in {view.name} ({write(far)} mm)" for far, odd, view, i in off if odd > ODD * usual and far > 0.02 * span][:3]:
        said.append(f"Look again at {listed(strange)}. That is how far the other marks would put {'it' if len(strange) == 1 else 'them'} from where you did. If {'it is' if len(strange) == 1 else 'they are'} right, change nothing.")
    for view in views:
        if view.given and (turn := between(view.given, view.camera, view.now.mean(0))) > SURE:
            said.append(f"The camera of {view.name} ended {turn:.0f}° from the angle you gave ({turn_words(view.camera)} instead of {turn_words(view.given)}). If that angle was right, look for a wrong mark first.")
    ways = np.array([view.camera.axes()[:, 2] for view in views])
    if (ways @ ways.T).min() > np.cos(np.radians(APART)):
        said.append(("One picture shows no depth" if len(views) == 1 else "These pictures show the model from nearly the same side, so they show little depth") + ". How deep everything is still comes from the model you started from. A picture from another side changes that.")
    if wrong := sorted(((not sure, -float(far), f"  {name} in {view.name}: {way}") for view in views for name, far, sure, way in each_move(moves_of(view)))):
        said.append("Still off, in millimeters, as seen in the picture and then along the model's x, y and z:")
        said += [line + ", less sure" * unsure for unsure, _, line in wrong[:WORST]] + [f"  and {len(wrong) - WORST} more"] * (len(wrong) > WORST)
        if any(unsure for unsure, *_ in wrong[:WORST]):
            said.append("Less sure means that a slightly different camera or one wrong mark could explain half of it or more.")
    for view in views:
        missed = [list(run) for lost, run in groupby(view.lost, lambda spot: spot is not None) if lost]
        if sum(map(len, missed)) > LOST * len(view.lost):
            longest = max(missed, key=len)
            across, down = longest[len(longest) // 2]
            across = view.picture.info["mirrored"] - across if view.picture.info["mirrored"] else across
            said.append(f"{sum(map(len, missed)) / len(view.lost):.0%} of the outline in {view.name} has no edge of the model close enough to follow, most of it near {across:.0f}, {down:.0f}. Mark points there, or trace it as one of the \"lines\" on both.")
    names = {name for view in views for name in view.names}
    if len(names) < FEW_MARKS:
        said.append(f"Only {many(len(names), 'point')}. With fewer than about {FEW_MARKS} the rest of the model hardly gets closer to the pictures. 15 to 20 work well.")
    best = max(view.trust for view in views)
    said.append(f"Where nothing is marked, expect to be about {write(np.mean([far for far, _, view, _ in off if view.trust == best]))} mm off. That is how far the points miss when each is left out in turn.")
    return said


def unmarked(parts, before, after, views, span, alike):
    """Where the surface turned most though nothing is marked there: degrees, the place now, and the mark nearest to it. None if it turned little."""
    marks, now = (np.concatenate(some) for some in zip(*((np.concatenate([view.places, *(line for _, line in view.lines.values())]), view.held[0]) for view in views)))
    marks, now = (np.concatenate([some, some * FLIP]) if alike else some for some in (marks, now))
    olds, news, ways = [], [], []
    for part, a, b in zip(parts, before, after):
        faces, few = part.places[1], np.unique(part.places[1])
        a, b = placed(part, a), placed(part, b)
        few = few[::len(few) // 3000 + 1]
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
        there, spots = view.see(np.zeros(6), view.now)[0], [view.pixels, *(line for line, _ in view.lines.values()), *view.outline]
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
    return page("Fit to marks", [head, "Pink is the edge of the model now. Green rings are your points" + ", and blue lines are what you traced" * traced + "." +
                                 " Arrows show where the model still has to go, in millimeters." * drawn], rows)


def fit_to_marks(args):
    begun = time.perf_counter()
    for path, end in ((args.out, ".glb"), (args.show, ".png")):
        if path and path.suffix.lower() != end:
            raise Unreadable(f"Name the {'new model something.glb' if end == '.glb' else 'picture something.png'}.")
    marks = open_marks(args.marks)
    pictures = [args.marks.parent / given["file"] for given in marks["pictures"]]
    for path in filter(None, (args.out, args.show)):
        spare(path, args.model, args.marks, *pictures, *(args.marks.parent / marks[key] for key in ["model"] if key in marks))
    file = File(args.model)
    parts = file.parts
    for part in parts:
        if any("targets" in piece or "JOINTS_0" in piece["attributes"] for piece, _ in part.surfaces):
            raise Unreadable(f"{part.title} has bones or shape keys, which would no longer fit the new shape. Fit the model before it gets them.")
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
        raise Unreadable(f"Nothing was saved: {parts[worst].title} would fold over near {listed([name for name, _ in near])}. These marks ask places close together to go far apart, or past each other. "
                         f"Check them, and {view.names[i]} in {view.name}, which the others would put {length(far, 2)} away. If they are right, start from a model that is closer to the pictures.")
    bent = [some.copy() for some in points]
    soft_ones = [n for n in range(len(parts)) if n not in solids]
    free = unmarked(*([some[n] for n in soft_ones] for some in (start_from, [part.points for part in start_from], points)), views, span, alike) if soft_ones else None
    seated = []
    for n in solids:
        size, off, deep = set_in(n, start_from, points, views)
        words = f"{parts[n].title}: moved whole" + (f" and made {abs(size - 1):.0%} {'larger' if size > 1 else 'smaller'}" if abs(size - 1) >= 0.005 else "")
        seated.append(words + (". None of it shows in a picture, so nothing was laid on it." if off is None else f". The clay around it lies on it again, within {length(off, 2)}." if not deep else
                               f". The clay around it is still {length(deep, 2)} inside it. Lift it with glopper tool clay-brush."))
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
            raise Unreadable(f"Nothing was saved: {part.title} would go through itself in {len(more)} new places, first near {np.round(more[0], 4).tolist()}. Check the marks close to there"
                             + (", or leave the solid part out" if solids else "") + ".")
        if len(old) and args.untangle and far:
            crossed.append(f"{part.title} went through itself in {many(len(old), 'place')}, and now in {len(now) or 'none'}. Smoothing them moved no point more than {length(far, 2)}.")
        elif len(old):
            crossed.append(f"{part.title} goes through itself in {many(len(now), 'place')}, {len(old)} before. They came with the model. " +
                           ("Smoothing them would change its shape, so they stayed." if args.untangle else "--untangle smooths them away."))
        put(file, part, new)
    save(args.out, glb(file.json, file.bytes))
    after = File(args.out).parts
    told = proportions(stretch) + report(views, alone, span)
    if free:
        told.append(f"Look at the clay beyond {free[2]}, around {', '.join(f'{v:.2f}' for v in free[1])}, from all sides. Nothing is marked there, and its surface turned {free[0]:.0f}°, more than any other unmarked part. A mark there would hold it.")
    told += seated + crossed
    count = len({name for view in views for name in view.names}), len({name for view in views for name in view.lines}) + sum(len(view.outline) for view in views)
    head = f"{args.out.name}: fitted to {many(len(views), 'picture')} with {many(count[0], 'point')}" + f" and {many(count[1], 'traced line')}" * bool(count[1]) + (", both sides alike" if alike else ", each side on its own" if mirror else "") + "."
    if args.show:
        picture = sheet(views, parts, after, head)
        args.show.parent.mkdir(parents=True, exist_ok=True)
        picture.save(args.show)
    return "\n".join([f"{head[:-1]}, in {time.perf_counter() - begun:.0f} s.", *told])


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("model", type=Path, metavar="MODEL.glb")
    ap.add_argument("--marks", type=Path, required=True, metavar="MARKS.json", help="the marks file of Reference overlay, with points on the model and in every picture")
    ap.add_argument("--out", type=Path, required=True, metavar="NEW.glb")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png", help="draw every picture beside the model before and after")
    ap.add_argument("--solid", nargs="+", default=[], metavar="PART", help="parts that keep their shape, such as a ball in a socket. They move whole, and the clay on them lies on them again")
    ap.add_argument("--untangle", action="store_true", help="first smooth the clay where the model already goes through itself")
    start(fit_to_marks, ap)
