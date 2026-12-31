"""Bend an existing model to fit reference pictures in one step, from marks on both.

glopper tool fit-to-marks MODEL.glb --marks marks.json --out NEW.glb --show fit.png

Use in Blockout on a finished base of the same kind (head, hand, animal, boot) to match proportions and forms while keeping
every part. In a normal fit every mark in the file pulls and moves the whole model; to change only a small feature on finished
clay and hold the rest, mark it in the same file and pass --only:

glopper tool fit-to-marks MODEL.glb --marks marks.json --only "nostril L" "nostril R" --out NEW.glb --show fit.png

  1. Write the same marks file as glopper tool reference-overlay (see its --help to read pixels off a sheet). Mark 15 to 20
     points in the main picture (ends, corners, narrowest/widest spots, both sides of long forms) and what you can in the
     rest. A point may appear in one or several pictures; each picture needs two or more. List a multi-view picture once per
     view.
  2. Set "angle": [yaw, elevation] whenever you roughly know a picture's side. The search starts there and refines turn,
     tilt and (with 8+ points) lens. Give all 4 numbers [yaw, elevation, roll, lens] to lock a camera—e.g. [0, 0, 0, 0]
     for a flat front drawing, or a printed "angle". Never lock a guess: a wrong camera bends the clay instead.
  3. Trace shapes between points in picture pixels:
     - "outline": the model's edge against the background, traced in every picture where it is clear. Multiple pieces are
       fine: [[[x, y], ...], [[x, y], ...]]. On a head, trace the throat down to the neck pit too. Skip edges hidden by
       hair, clothes or another part; trace a soft inner turn as a line instead.
     - "lines": surface curves (seams, creases). Give each a name, its model places beside "points", and its pixels in each
       picture showing it, in the same direction everywhere. For a partly shown open line (seam, jaw), trace just the visible
       part (at least ~1/3 of the line); for a closed line (nostril), trace around what shows. Picture-only lines are skipped
       and noted. Trace form, never hair or color (an eyebrow line pulls the brow into a frown).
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

Pass --solid PART for parts that must keep their shape (such as an eye in a socket). They move, turn and scale whole
(an eyeball grows so wider lids close around it), and surrounding clay is refitted onto them. List nested parts
together (e.g. eyeball and iris) so they move as one.

With --only MARK, just those points or lines and the clay close around them move (output prints the reach); all other clay
and parts stay exactly where they were. Keep the other marks in the file—they give cameras and place the feature, so mark
something right beside it (with nothing marked nearby, a traced line reshapes while its middle stays put). Points on a
named line move with it, and on a mirrored model the other side moves too—even as a separate part (such as left and right
ears). To move one side only, mark a point on it and the same point on the other side at its current spot so that side
stays put. Clay resting on another part (like a lid on its eye) slides along it; run glopper tool part-contacts after
editing eyelids or lips. Best for small features (nostrils, eyelids, lips); big forms (like a jaw line) need a look from
all sides. Do not combine with --solid, --keep or --untangle.

Output notes:

  "Check ..." flags marks that clash with the rest; a wrong mark warps nearby clay.
  "Still off" lists remaining misses in millimeters (largest first): picture direction, then model x, y, z.
  "Lines still off" lists traced lines that the clay still misses clearly worse than points do.
  "Pictures disagree about" flags a line whose traces conflict across pictures, leaving the clay between them.
  "Check the locked angle" means marks clearly fit another camera better than the locked one.
  "No mark held" lists named model points that moved far with no picture marking them.
  "No picture traces" lists model lines beside your points that no picture traces yet.
  "Inspect unmarked clay" names the unmarked region whose surface turned most (e.g. hidden under hair or clothes).
  "goes through itself" counts crossings already on the input (counts near them can shift slightly). Nothing is saved if
  marks would fold clay or create new crossings; --untangle smooths small pre-existing ones first, skipping any part it
  would reshape.

Limits:

  - Depth: one straight-on picture shows none, leaving input depth unchanged. One angled picture shows little, so depth is partly a guess. Add a second
    angle to fit depth.
  - Parts: cannot add or remove features (a finger, a hole, a heel under a flat sole).
  - Match: start from a model with the same parts and a similar pose.
  - Small forms: sculpt detail between marks afterwards with glopper tool clay-brush.

Mirrored models (including --solid parts) stay exactly symmetric unless matching spots on both sides clearly differ
(headline reports how far apart). For a one-sided feature, mark its mirror spot too. Mesh point order stays unchanged.

Pictures cannot show size, so the model keeps its longest side (a person's height) and lowest point. Fit a whole person
at once where you can. For a separate part that joins others (such as a hand), pass --keep "wrist inner L" "wrist outer L"
to keep the distance and middle of those two marks-file points instead. Clay around them can still move, so check the joint.
"""
import hold_back  # noqa: F401, before NumPy

import time
from dataclasses import dataclass, field, replace
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from build_clay import numbers, save
from camera import OFF, SURE, TURNS, WIDEST, between, find_camera, fits_too, open_marks, picture_names, places_of, read_pair, without
from join_parts import tidied
from model import File, Part, Unreadable, facing, listed, many, named, unit
from one_feature import FADE, came_along, features, followed, marked_across, moved_along, moving, together
from part_contacts import nearest_face
from picture import Camera, draw, frame, length, mark, on_paper, options, page, save_sheet, seen, shown, start
from reference_overlay import ENOUGH, SPOT, draw_lines, draw_moves, each_move, fit_spots, in_marks, load_marked, measured, millimeters, pieces, stacked, way_in_words, window
from soft_clay import gap, sides
from surface import EXACT, crossings, surface
from traced import across, even, lines_on_model, shown_part, smooth, ways_across
from warp import FLIP, Warp

# All of these are shares of the span: how far apart the marks lie on the model.
FIRST = (2, 0.1), (0.47, 0.034), (0.19, 0.017), (0.077, 0.0068)  # how far around a place moves with it, and how far such places usually move
SECOND = (2, 0.03), (0.3, 0.017), (0.12, 0.0127), (0.047, 0.0064)
CAREFUL = 0.0015     # how far off a mark can be in a picture that is trusted fully
ALONG = 0.0025       # the same for a place on a line
EVERY = 0.018        # how far apart the places on a line are, of the span across the marks in the picture
UNEVEN = 0.03, 0.05  # how much of a move the two sides of a mirrored model need not share while the marks are weighed, in the first and second step
FAR_OFF, MOST_LOOSE = 0.02, 6  # of the span: how far a place without a mark has to move to be named, and how many are
APART_BY = 2         # the same if they differ in the pictures
LOCKED_WRONG = 10    # how much better another camera has to explain the marks than the one it was locked to: right ones reach 0, one off by 4° in two ways 33
SURER, SURE_APART = 3, 7  # how much better a lens, and sides that differ, have to explain the marks: 1 in 50 sets of careless marks passes 7, a bump marked on both sides reaches 22
STAYED = 0.01  # how far depth can move and still count as unchanged, of the size of the model
TOO_FAR = 0.04  # how far a point can move to smooth away a tangle, of the size of its part
KEPT, IN_SIGHT = 1e-3, 0.2  # how much of a size can be off and still count as kept, and how much of the distance to keep a picture has to show
STRETCH, ROUGH, CLOSE = 0.5, 0.04, 0.15  # how much a whole model can be stretched, how rough a fit that is, and what is too little to do it
FREE, NEAR, TURNED = 0.2, 0.06, 5  # how far from every mark clay counts as unmarked, over how much of it the turn is averaged, and how many degrees are worth saying
SLIDES, LIES_ON = 0.15, 0.25  # of a part's size: how far above it clay slides along it, and how much of that counts as lying on it
ON_CLAY = 0.02  # of the span: how far off the clay a mark can lie that is moved by itself
CAME = 0.5  # of the way a mark goes by itself: when the clay under it goes less, its triangles are too large
LOST = 0.25  # how much of an outline can be out of reach before that is worth saying
ODD = 3  # how many times stranger than usual a mark is that may be wrong
LINE_OFF = 1.5  # how many times farther than points usually miss a line is off, or pictures put it apart, to be named: with marks 1 to 2 mm off by carelessness it stays under 1.25, one line 3 mm aside reaches 1.6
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
    rolled: bool = False     # whether it says the roll
    lens: float = 0          # how far off its lens can start
    unused: list = ()        # its lines that have no places on the model
    better: Camera = None    # what its marks fit clearly better than the camera it was locked to
    absent: dict = field(default_factory=dict)  # its points on parts that this model does not have, and what those are called
    lost: list = ()          # for each place along its outlines, its pixel if it lies too far from the edge of the model, or None
    rows: list = ()          # which rows of the last warp are its points
    now: np.ndarray = None   # its places on the model as it is now
    held: tuple = None       # those and places along its lines, each with the way in the picture in which it has to stay
    along: dict = field(default_factory=dict)  # by name, the places of its lines on the model as it is now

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


def from_one_side(views):
    """Which way all pictures look, if it is about the same, so that they show little of how deep the model is. An axis of the model if it is about that."""
    ways, near = np.array([view.camera.axes()[:, 2] for view in views]), np.cos(np.radians(APART))
    if (ways @ ways.T).min() <= near:
        return None
    way = unit(ways.mean(0))
    return np.round(way) if np.abs(way).max() > near else way


def shown_by(views):
    """One for each axis of the model that the pictures show, zero for the one along which all of them look."""
    way = from_one_side(views)
    return 1 - np.abs(way) if way is not None and np.abs(way).max() == 1 else np.ones(3)


def stretched(views, span, middle, long):
    """How many times wider, taller and deeper the whole model has to get, about its middle, so the marks lie roughly right, with all cameras found along
    the way. One if that is close to how it is. Along `long` it stays as it is."""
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
    free = shown_by(views)  # where nothing shows how deep it is, that stays its own
    if np.abs((grown - grown @ free / free.sum()) * free).max() < CLOSE:
        return np.ones(3)
    larger = grown @ free / free.sum() if not free[long] else grown[long]
    for view, b in zip(views, by):
        view.camera = resized(view.turned(b), np.full(3, np.exp(-larger)), middle, middle)
    return np.exp((grown - larger) * free)


def resized(camera, by, old, new):
    """This camera when all it sees gets this many times as large along each axis, and what was at one place is at another. The picture stays the same.
    Where an axis differs from the others, it looks almost along that one, so it is off by far less than a mark can be."""
    return replace(camera, center=tuple(new + (camera.center - old) * by), height=camera.height * by[np.abs(camera.axes()[:, 2]).argmin()])


def riding(places, parts):
    """How much of each point two places are made of, so they go where the clay goes, and whether both lie on it. One that does stays on the same spot of
    the same triangle. One inside goes with the points around it, which is only an estimate."""
    points, starts = np.concatenate([part.points for part in parts]), np.cumsum([0, *(len(part.points) for part in parts)])
    faces, found = np.concatenate([part.faces + start for part, start in zip(parts, starts)]), []
    on, which = nearest_face(places, points[faces])
    lies = np.linalg.norm(on - places, axis=1) <= max(OFF * np.linalg.norm(np.subtract(*places)), 1e-6)
    for place, spot, face, fine in zip(places, on, faces[which], lies):
        rows = face if fine else np.arange(len(points))
        off = points[rows] - (spot if fine else place)
        near = np.linalg.norm(off, axis=1).max() if fine else 1e-3 * np.linalg.norm(np.ptp(points, 0))
        close = np.ones(3) if fine else 1 / ((off ** 2).sum(1) + near ** 2)
        share = np.zeros(len(points))
        np.add.at(share, rows, close * np.linalg.lstsq((np.c_[np.full(len(off), near), off] * close[:, None]).T, [near, 0, 0, 0], rcond=None)[0])
        found.append(share)
    return np.array(found), bool(lies.all())


def as_large(before, after, free, ride=None):
    """How many times larger the clay has to get along each axis to be as large as it was, with the place about which it does and where that belongs. A
    picture looks the same whatever the size, so nothing else holds it. What stays is its longest side and its lowest place, or with `ride` two places
    on it. Only the axes that are `free` can change much, as no picture shows how large the clay is along the other."""
    before, after = np.concatenate(before), np.concatenate(after)
    if ride is not None:
        old, new = ride @ before, ride @ after
        far, now = (np.subtract(*old) ** 2).sum(), np.subtract(*new) ** 2
        left = far - now @ (1 - free)  # what the axes that are free have to make up
        if left < IN_SIGHT ** 2 * far:
            raise Unreadable("--keep needs two points that lie apart in the picture. These lie almost behind each other, so no picture shows how far apart they are. Choose two other points or add a side picture.")
        return (left / (now @ free)) ** (free / 2), new.mean(0), old.mean(0)
    old, new = ((some.min(0), some.max(0)) for some in (before, after))
    long, about = np.argmax(old[1] - old[0]), (new[0] + new[1]) / 2
    about[1] = new[0][1]
    by = (old[1] - old[0])[long] / (new[1] - new[0])[long]
    return by ** (free if free[long] else 1 - free), about, np.r_[about[0], old[0][1], about[2]]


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
        seen_at = np.array([camera.project(ends[:, k], view.size, clay=True)[:, :2] for k in (0, 1)])
        fine = np.isfinite(seen_at).all((0, 2))
        if not fine.any():
            continue
        turns[turns], ends, seen_at = fine, ends[fine], seen_at[:, fine]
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
    """The same for lines marked on both. They start and end at the same places, or the picture shows a stretch of the model's, so only how far across the line
    each place is counts."""
    rows = []
    for (pixels, _), places in zip(view.lines.values(), moved):
        places = places[shown_part(pixels, view.see(np.zeros(7), places)[0])]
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


def twin_of(group, groups, parts):
    """The solid parts that are the mirror image of these: others, these themselves when they lie in the middle, or None."""
    def spots(some):
        return np.concatenate([parts[n].points for n in some])
    mine = spots(group) * FLIP
    few = mine[::len(mine) // 400 + 1]
    return next((other for other in groups if np.median(gap(few, spots(other)).min(1)) < ON * np.linalg.norm(np.ptp(mine, 0))), None)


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
        there = view.camera.project(np.concatenate([points[n] for n in group]), view.size, clay=True)[:, :2]
        if not (there := there[np.isfinite(there[:, 0])]).size:
            continue
        low, long = there.min(0), np.ptp(there, 0).max()
        near, face, _ = seen(now, view.camera, view.size, low, 300 / max(long, 1e-9), (300, 300))
        found[face[np.isfinite(near)]] = True
    return corners[found & mine].mean(1)


ON = 0.03  # how close to a larger solid part a smaller one has to lie to belong to it, of its size
GROW, MOST, SHRINK = 0.03, 1.35, 0.5  # how much a solid part resists getting larger, how much larger it gets before it resists far more, and how much it resists getting smaller
HELD = 0.01  # how far off a mark can end on the clay around it, of its radius


@dataclass
class Seat:
    """A group of solid parts, where it goes, and the clay around it. Its rows in `which` are the number of a part and of a point."""
    group: list
    old: np.ndarray      # its points as they were
    size: float
    turn: np.ndarray
    to: np.ndarray       # its middle now
    base: np.ndarray     # the clay near it as it was
    before: np.ndarray   # how far that was above it
    which: np.ndarray
    shows: np.ndarray    # which of that lies around the piece that a picture sees
    seen: bool           # whether any picture shows a piece of it
    wide: float = 0      # the radius of a ball of its size
    want: np.ndarray = None  # how far above it the clay that shows belongs

    def carried(self, places):
        return (places - self.old.mean(0)) @ self.turn.T * self.size + self.to

    def split(self, parts):
        """Its points now, for each part."""
        return np.split(self.carried(self.old), np.cumsum([len(parts[n].points) for n in self.group])[:-1])

    def corners(self, parts):
        return [some[parts[n].faces] for n, some in zip(self.group, self.split(parts))]

    def clay(self, points, rows):
        return np.array([points[n][i] for n, i in self.which[rows]]).reshape(-1, 3)


def seat(group, solids, parts, points, views, twin):
    """Move solid parts that belong together whole and let them settle behind the clay around the piece of them that shows. What a picture shows of `twin`,
    the group on the other side, counts for this one as well."""
    old, new = (np.concatenate([some[n] for n in group]) for some in ([part.points for part in parts], points))
    size, turn = as_one(old, new)
    wide = np.linalg.norm(np.ptp(old, 0)) / 12 ** 0.5
    reach, room, cell, around = 0.15 * wide, 0.01 * wide, 0.15 * wide, [(np.zeros((0, 3)), np.zeros(0), np.zeros((0, 2), int))]
    was = np.split(old, np.cumsum([len(parts[n].points) for n in group])[:-1])
    for n, part in enumerate(parts):
        close = np.flatnonzero(((part.points > old.min(0) - reach) & (part.points < old.max(0) + reach)).all(1)) if n not in solids else []
        if len(close):
            above = above_all(part.points[close], [some[parts[m].faces] for m, some in zip(group, was)])[0]
            close, above = close[above < reach], above[above < reach]
            around.append((part.points[close], above, np.c_[np.full(len(close), n), close]))
    base, before, which = (np.concatenate(some) for some in zip(*around))
    # The clay nearest to it in every small cell. What is farther off follows, so no layer goes through another.
    order = np.lexsort((before, *np.floor(base / cell).astype(int).T))
    touch = order[np.r_[True, np.diff(np.floor(base[order] / cell), axis=0).any(1)][:len(order)]]
    base, before, which = base[touch], before[touch], which[touch]
    shows = np.zeros(len(base), bool)
    seen_ones = np.concatenate([in_sight(group, parts, points, views), *([in_sight(twin, parts, points, views) * FLIP] if twin else [])])
    if len(base) and len(seen_ones):
        shows = gap(base, seen_ones).min(1) < 0.35 * wide
    it = Seat(group, old, size, turn, new.mean(0), base, before, which, shows, len(seen_ones) > 0, wide)
    if not shows.any():
        return it
    # Its size and place are what fits the clay that shows best. Its size changes only as much as that clearly asks for.
    want, grown, now = np.maximum(before, room / size)[shows], size, it.clay(points, shows)
    ways_to = [(view.trust, view.camera, flip) for view in views for flip in ((1, FLIP) if twin else (1,))]
    for _ in range(20):
        above, way = above_all(now, it.corners(parts))
        off = above - want * it.size
        # Better a little loose than inside. Clay moved toward the camera does not show in its picture, clay moved across does.
        weight = np.where(off < 0, 3, 1) * (0.1 + sum(trust * (1 - (way * flip * camera.toward(now * flip)).sum(1) ** 2) for trust, camera, flip in ways_to) / sum(trust for trust, *_ in ways_to))
        moves = np.c_[way, ((now - it.to) * way).sum(1) / wide]  # to one side, and larger
        # One too small for a wider opening leaves a gap, as an eye that ends before its lids meet. But nearly flat clay would fit a ball of any size.
        firm = GROW * (1 + (np.log(it.size / grown) / np.log(MOST)) ** 8) if it.size >= grown else SHRINK
        step = np.linalg.solve((moves * weight[:, None]).T @ moves + weight.sum() * np.diag([0.01, 0.01, 0.01, firm]),
                               (moves * weight[:, None]).T @ off - weight.sum() * np.r_[0, 0, 0, firm * np.log(it.size / grown) * wide])
        it.to, it.size = it.to + step[:3], it.size * np.exp(np.clip(step[3] / wide, -0.1, 0.1))
        if np.linalg.norm(step) < 1e-3 * wide:
            break
    it.want = want
    return it


def set_in(team, solids, parts, points, views, seated, even):
    """Seat one group of solid parts, or two that are mirror images. Then bend the clay so it lies on them as before, or just off them where it was
    inside. What lies on the rest of them goes where they go. Changes `points`, which has the points of every part, but never those of other solid parts,
    and holds the clay on the ones in `seated`. With `even`, both sides stay alike. Gives for each group how much larger it got, whether a picture shows it,
    and a way to ask how far that clay is off now and how deep the deepest of it is inside, or None if none of it shows."""
    seats = [seat(group, solids, parts, points, views, team[-1 - n] if even else None) for n, group in enumerate(team)]
    if even:
        size, other = np.mean([it.size for it in seats]), seats[::-1]
        mean = [((it.to + twin.to * FLIP) / 2, it.turn + twin.turn * FLIP * FLIP[:, None]) for it, twin in zip(seats, other)]
        for it, (to, turn) in zip(seats, mean):
            u, _, v = np.linalg.svd(turn)
            it.size, it.to, it.turn = size, to, u @ v
    showing = [it for it in seats if it.want is not None]
    if showing:
        wide, rows, hold = showing[0].wide, [], []
        for it in showing:
            hidden = np.flatnonzero(~it.shows)
            rows.append((it, it.corners(parts), hidden[np.unique(np.floor(it.base[hidden] / (0.3 * wide)).astype(int), axis=0, return_index=True)[1]]))

        def beside(places):
            return np.min([np.linalg.norm(places - it.to, axis=1) for it in showing], 0) / wide
        # What is marked stays where the pictures show it, and moves only toward the camera or away from it. What lies on other solid parts slides along them.
        still = [some for some in (other() for other in seated) if len(some[0])]
        for view in views:
            for flip in (1, FLIP) if even else (1,):
                at, across = (some[beside(view.held[0] * flip) < 5] for some in view.held)
                if len(at):  # a picture can have no marks near it
                    still.append((at * flip, view.says(np.zeros(7), at, at, np.zeros((len(at), 2)), across)[0] * flip, np.full(len(at), HELD * wide / view.trust)))
        for _ in range(5):
            hold = []
            for it, own, hidden in rows:
                now = it.clay(points, it.shows)
                above, way = above_all(now, own)
                hold.append((now, way, it.want * it.size - above, np.full(len(now), 0.004 * wide)))
                there = it.clay(points, hidden)
                hold.append((np.repeat(there, 3, 0), np.tile(np.eye(3), (len(hidden), 1)), (it.carried(it.base[hidden]) - there).ravel(), np.full(3 * len(hidden), 0.12 * wide)))
            if max(np.abs(some[2]).max() for some in hold[::2]) < 0.002 * wide:
                break
            hold += [(at, ways, np.zeros(len(at)), off) for at, ways, off in still]
            places, ways, wanted, off = (np.concatenate(some) for some in zip(*hold))
            lift = Warp(places, ways, wanted, off, np.zeros((len(places), 1)), np.ones(1), [(1.2 * wide, 0.15 * wide), (0.4 * wide, 0.05 * wide)], 0 if even else None)
            for n in range(len(parts)):
                close = np.flatnonzero(beside(points[n]) < 5) if n not in solids else []
                if len(close):
                    by = lift.bend(points[n][close])[0]
                    points[n][close] += by * soft((5 - beside(points[n][close])) / 2)[:, None]
    for it in seats:
        for n, some in zip(it.group, it.split(parts)):
            points[n] = some

    def asked(it):
        def now_on():
            """The clay on it that shows, the way out there, how far off it can end, and how far off and how deep inside it is."""
            there = it.clay(points, it.shows)
            above, way = above_all(there, it.corners(parts))
            return there, way, np.full(len(there), 0.004 * it.wide), np.abs(above - it.want * it.size).max(), max(-above.min(), 0)
        return None if it.want is None else now_on
    return [(it.size, it.seen, asked(it)) for it in seats]


# The surface

def tangles(part, points, some=None):
    """The places where a part's surface goes through itself or lies folded on itself, or only where these faces do."""
    found = surface(Part(part.name, points, part.faces if some is None else some), None if some is None else np.zeros(len(some), int))[0]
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
        middle = points[faces[whole]].mean(1)
        close = np.flatnonzero(np.concatenate([gap(some, spots).min(1) for some in np.array_split(middle, len(middle) * len(spots) // 10_000_000 + 1)]) < near)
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


def put(file, part, points, exactly=False):
    """Write the new places of a part's points into the file, in the same order. Everything else stays as it was. With `exactly`, so does every last digit
    of the points that do not move."""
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
            if exactly:
                stays = (points[rows] == part.points[rows]).all(1) if what == "POSITION" else (ways[0][rows] == ways[1][rows]).all(1)
                values[stays] = file._values(has[what])[stays]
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


def read_views(path, marks, parts, wanted=None):
    """Every picture of the marks file, or only those `wanted` by name, with its lines and its camera so far."""
    views, lines = [], lines_on_model(path, marks, parts)
    for name, given in zip(picture_names([path.parent / given["file"] for given in marks["pictures"]]), marks["pictures"]):
        if wanted is not None and name not in wanted:
            continue
        if len(given["points"]) < 2:
            raise Unreadable(f"Mark two or more points in {name} that are also on the model to set position and scale.")
        picture = load_marked(path.parent / given["file"], given)
        points, pixels, straight, absent = read_pair(path, marks, given, parts, picture.width)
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
                          {n: (traced(f'line "{n}"', line), lines[n]) for n, line in own.items()}, [traced('"outline"', line) for line in outline], camera if "angle" in given else None, len(given.get("angle", ())) == 4, len(given.get("angle", ())) > 2, unused=unused, absent=absent))
    return views


def simplest(views, marks, span, even_sides, may_differ=True):
    """Which pictures were taken with a lens that shows, and whether both sides of a mirrored model stay alike. Marks that are a little off can look like
    a lens or like sides that differ, so either has to explain them clearly better than clumsy marks do. Without `may_differ` the sides stay alike whatever the marks say."""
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
    if even_sides and may_differ:
        even_sides = bool(tried(lenses, APART_BY)[0] < best + SURE_APART)
    # A wrong locked camera bends the clay instead. One is named at a time, as it makes others look wrong as well.
    locked = {}
    for n, view in enumerate(views):
        if view.kept and len(view.names) >= ENOUGH:
            views[n] = replace(view, kept=False)
            better, there = tried(lenses, uneven)
            views[n], locked[n] = view, (better - best, there[n])
    most = max(locked, key=lambda n: locked[n][0], default=None)
    if most is not None and locked[most][0] > LOCKED_WRONG:
        views[most].better = locked[most][1]
    # The search goes on from the cameras with a lens, as they can be far from where it started.
    return [replace(view, lens=lens, camera=camera) if lens else view for view, lens, camera in zip(views, lenses, cameras)], even_sides


def fit(parts, views, even_sides, ride=None, may_differ=True):
    """Bend the model until its marks lie where the pictures show them: first the points, then the lines too. Before that, stretch all of it if its
    proportions are far off. After that, bring all of it back to its size, see `as_large`. Gives the new points of every part, how many times its size the clay got at each, the span of the marks, what `left_out`
    says about the points, how far it was stretched, and whether both sides stayed alike."""
    every = np.concatenate([view.places for view in views])
    span = np.linalg.norm(np.ptp(np.concatenate([every, every * FLIP]) if even_sides else every, 0))
    if not span > 0:
        raise Unreadable("All points sit on one spot. Spread marks across width, height and depth.")
    points, volume, alone = [part.points for part in parts], [np.ones(len(part.points)) for part in parts], None
    places = [[view.places, *(line for _, line in view.lines.values())] for view in views]
    middle = every.mean(0) * ((0, 1, 1) if even_sides else 1)
    stretch = stretched(views, span, middle, np.argmax(np.ptp(np.concatenate(points), 0)))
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
            views[:], even_sides = simplest(views, marks, span, even_sides, may_differ)
            share = UNEVEN if even_sides else (APART_BY, APART_BY) if share[0] else share
        warp = solve(views, marks, span, kernels, share[n], loose)
        warp.even = even_sides  # wrong marks are found better while the sides can differ a little, but what is said to be alike has to be
        alone = alone or left_out(views, warp)
        moved, larger = zip(*(warp.bend(some) for some in points))
        points, volume = [some + by for some, by in zip(points, moved)], [some * by for some, by in zip(volume, larger)]
        places = [[some + warp.bend(some)[0] for some in own] for own in places]
        if not any(view.lines or view.outline for view in views):
            break
    by, old, new = as_large([part.points for part in parts], points, shown_by(views), ride)
    points, places = [new + (some - old) * by for some in points], [[new + (some - old) * by for some in own] for own in places]
    volume = [some * by.prod() for some in volume]
    for view, (own, *lines) in zip(views, places):
        view.camera = resized(view.camera, by, old, new)
        view.now, wide = own, np.linalg.norm(np.ptp(view.pixels, 0))
        view.along = dict(zip(view.lines, lines))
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


def name_of(line):
    """The two sides count as one."""
    return line[:-2] if line.endswith((" L", " R")) else line


def lines_off(views, span, alike):
    """What the pictures say about their lines on the bent model. The lines that are clearly off, the farthest first: how far on average, how far at the worst
    spot, the way there and its pixel, the name and the view. And by name those that the pictures clearly put in different places, so no shape suits all of
    them: how far each picture puts it from where it is, right and down, its name there and the view. All in meters. What counts as clear depends on how far
    the points are off, as no line can be surer than the camera they give."""
    far = [np.linalg.norm(view.see(np.zeros(7), view.now)[0] - view.pixels, axis=1) * view.see(np.zeros(7), view.now)[1] * view.trust for view in views]
    usual, off, every = max(np.median(np.concatenate(far)), CAREFUL * span), [], {}
    for view, own in zip(views, far):
        limit = LINE_OFF * max(usual, np.median(own)) / view.trust
        for name, (line, _) in view.lines.items():
            there, meters = view.see(np.zeros(7), view.along[name])
            if (miss := across(line, there)) is None:
                continue
            gone, meters = -miss.far * np.mean(meters), np.mean(meters)
            step = np.linalg.solve(miss.out.T @ miss.out + 0.1 * np.eye(2), miss.out.T @ gone)  # of all of it, as far as its own direction shows
            mirror = FLIP if alike and name.endswith(" L") else 1
            every.setdefault(name_of(name) if alike else name, []).append((step, view.camera.axes()[:, :2].T * mirror * [[1], [-1]], limit, name, view))
            if np.abs(gone).mean() > limit:
                worst = np.abs(gone).argmax()
                off.append((np.abs(gone).mean(), abs(gone[worst]), way_in_words(gone[worst] * miss.out[worst]), miss.spots[worst], name, view))
    apart = {}
    for name, some in every.items():
        rows, steps = np.concatenate([ways / limit for _, ways, limit, *_ in some]), np.concatenate([step / limit for step, _, limit, *_ in some])
        best, _, rank, _ = np.linalg.lstsq(rows, steps, rcond=0.05)
        if len(some) > 1 and np.sum((steps - rows @ best) ** 2) > len(steps) - rank:
            apart[name] = sorted(((step, own, view) for step, _, _, own, view in some), key=lambda s: -np.linalg.norm(s[0]))
    return sorted((one for one in off if (name_of(one[4]) if alike else one[4]) not in apart), key=lambda one: -one[0]), apart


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


def sizes(before, after, keep=None, ride=None, on=True):
    """How tall the model was and is, and what was held because no picture shows its size. All of it is measured on the models, but for places to keep
    that are not `on` the clay."""
    old, new = (np.concatenate([part.points for part in parts]) for parts in (before, after))
    tall, long = [np.ptp(some[:, 1]) for some in (old, new)], np.ptp(old, 0).argmax()
    was, now = (np.linalg.norm(np.subtract(*(ride @ some))) if keep else np.ptp(some[:, long]) for some in (old, new))
    what, stayed = f"the distance from {' to '.join(keep)}" if keep else "height" if long == 1 else "the longest side", bool(abs(now - was) <= KEPT * was)
    size = ("" if on else ", estimated because not both points lie on the surface,") if keep else "" if long == 1 else f" ({length(was)})"
    return f"Height: {length(tall[0])} before, {length(tall[1])} after (pictures cannot show size, " + (f"so {what}{size} was kept)." if stayed else f"and {what}{size if keep else ''} went from {length(was, 4)} to {length(now, 4)}).")


def report(views, off, span, alike, deeper):
    """What matters about a fit, the worst first."""
    def spot(view, pixel):
        return f"{view.picture.info['mirrored'] - pixel[0] if view.picture.info['mirrored'] else pixel[0]:.0f}, {pixel[1]:.0f}"
    said, write = [], millimeters(max(off[0][0], 1e-6))
    if strange := [f"{view.names[i]} in {view.name} ({write(far)} mm)" for far, _, view, i in odd_ones(off, span)]:
        said.append(f"Check {listed(strange)}: other marks put {'it' if len(strange) == 1 else 'them'} that far away (ignore if {'this mark is' if len(strange) == 1 else 'these marks are'} right{'; mark the mirror spot too for a one-sided feature' if alike else ''}).")
    for view in views:
        if view.better:
            said.append(f"Check the locked angle of {view.name}: its marks fit {turn_words(view.better)} clearly better than {turn_words(view.given)}. Give only [yaw, elevation] unless you know all 4 numbers.")
        if view.given and (turn := between(view.given, view.camera, view.now.mean(0))) > SURE:
            # The lens and roll it found hold for the given side too: without them, a photo with a lens bends the clay.
            yours = replace(view.camera, yaw=view.given.yaw, elevation=view.given.elevation, roll=view.given.roll if view.rolled else view.camera.roll)
            said.append(f"Camera of {view.name} turned {turn:.0f}° from your angle ({turn_words(view.camera)} vs {turn_words(view.given)}) to fit its marks better. If your angle is right, check the marks or lock it with {in_marks(yours)}.")
    if deeper is not None:
        kept, one = deeper < STAYED * span, len(views) == 1
        said.append(("Add a side picture to fit depth: one picture shows " + ("none" if kept else "little") if one else "Add a picture from another side to fit depth: these angles are nearly the same") +
                    (", so input depth stayed unchanged." if kept else f", so depth is partly a guess (moved up to {length(deeper, 2)})."))
    if wrong := sorted(((not sure, -float(far), f"  {name} in {view.name}: {way}") for view in views for name, far, sure, way in each_move(moves_of(view)))):
        said.append("Still off (mm: picture direction, then model x, y, z):")
        said += [line + ", less sure" * unsure for unsure, _, line in wrong[:WORST]] + [f"  and {len(wrong) - WORST} more"] * (len(wrong) > WORST)
        if any(unsure for unsure, *_ in wrong[:WORST]):
            said.append("Less sure: a slightly different camera or one wrong mark could explain half or more.")
    off_ones, apart = lines_off(views, span, alike)
    if off_ones:
        write_off = millimeters(off_ones[0][1])
        said.append("Lines still off (mm: average, then worst spot):")
        said += [f"  {name} in {view.name}: {write_off(mean)}, {way} {write_off(most)} at {spot(view, pixel)}" for mean, most, way, pixel, name, view in off_ones[:WORST]] + [f"  and {len(off_ones) - WORST} more"] * (len(off_ones) > WORST)
    for name, some in apart.items():
        write_off = millimeters(np.linalg.norm(some[0][0]))
        said.append(f"Pictures disagree about {name}, so no shape fits them all (mm from the clay): " + ", ".join(f"{own} in {view.name} {way_in_words(step)} {write_off(np.linalg.norm(step))}" for step, own, view in some) +
                    '. Check these traces; if all are right, lower "trust" on the picture you trust less.')
    for view in views:
        missed = [list(run) for lost, run in groupby(view.lost, lambda spot: spot is not None) if lost]
        if sum(map(len, missed)) > LOST * len(view.lost):
            longest = max(missed, key=len)
            said.append(f"Mark points or add a surface line near {spot(view, longest[len(longest) // 2])} in {view.name}: {sum(map(len, missed)) / len(view.lost):.0%} of its outline had no model edge close enough to follow.")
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


def not_held(marks, parts, points, views, span, alike):
    """The places that the marks file names on the model but no picture shows, where the clay still moved far: (how far, name), the farthest first. The
    two sides count as one name."""
    old, new = np.concatenate([part.points for part in parts]), np.concatenate(points)
    held = np.concatenate([np.concatenate([view.places, *(line for _, line in view.lines.values())]) for view in views])
    held = np.concatenate([held, held * FLIP]) if alike else held
    named_ones, found = {name for view in views for name in view.names}, {}
    for name, at in marks["points"].items():
        if name in named_ones or not (isinstance(at, list) and len(at) == 3 and all(isinstance(v, (int, float)) for v in at)):
            continue
        far = np.linalg.norm(old - at, axis=1)
        near = far.argmin()  # a joint inside a limb is not on the clay
        if far[near] < 0.01 * span and np.linalg.norm(held - at, axis=1).min() > FREE * span and (moved := np.linalg.norm(new[near] - old[near])) > FAR_OFF * span:
            both = name[:-2] if name.endswith((" L", " R")) else name
            found[both] = max(found.get(both, 0), moved)
    return sorted(((moved, name) for name, moved in found.items()), reverse=True)


def not_traced(marks, views, span):
    """The lines that the marks file names on the model but no picture traces, though the pictures mark points right beside them. The two sides count as one."""
    traced_ones, near = {name_of(line) for view in views for line in view.lines}, np.concatenate([view.places for view in views])
    return list(dict.fromkeys(name_of(line) for line, places in (marks.get("lines") or {}).items() if name_of(line) not in traced_ones
                              and (at := [place for place in places if len(place) == 3 and all(isinstance(v, (int, float)) for v in place)])
                              and gap(np.array(at, float), near).min() < NEAR * span))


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


def near_to(part, middle, far):
    """The part with only the faces near a place, or None. It draws the same there, and much sooner."""
    rows = np.flatnonzero(np.linalg.norm(part.points[part.faces].mean(1) - middle, axis=1) < far)
    if not len(rows):
        return None
    used = np.unique(part.faces[rows])
    number = np.zeros(len(part.points), int)
    number[used] = np.arange(len(used))
    return replace(part, points=part.points[used], faces=number[part.faces[rows]], normals=part.shading[rows], two_sided=None if part.two_sided is None else part.two_sided[rows], surfaces=[])


def sheet(views, before, after, head, around=None):
    """Every picture beside the model before and after, then both turned. With `around`, a place and how many meters around it, only that much of them."""
    rows, drawn = [], False
    for view in views:
        there, spots = view.see(np.zeros(7), view.now)[0], [view.pixels, *(line for line, _ in view.lines.values()), *view.outline]
        if around:
            middle, meters = view.see(np.zeros(7), around[0][None])
            spots = [middle - 0.4 * around[1] / np.mean(meters), middle + 0.4 * around[1] / np.mean(meters)]
        low, high = np.min([s.min(0) for s in spots], 0), np.max([s.max(0) for s in spots], 0)
        edge = 0.12 * (high - low).max()
        area = *(low - edge), *(high + edge)
        (photo, old, zoom), new = tile(view, before, area), tile(view, after, area)[1]
        here, shows = (np.asarray(p.getchannel("A")) > 127 for p in (new, photo))
        over = stacked(photo, here, shows, view.picture.getchannel("A").getextrema()[0] == 0)
        for line in (*(line for line, _ in view.lines.values()), *view.outline):
            draw_lines(over, {"": (line - area[:2]) * zoom})
        both = {name: (np.stack([want, got]) - area[:2]) * zoom for name, want, got in zip(view.names, view.pixels, there) if not around}
        moves = {name: (far, sure) for name, far, sure, _ in each_move(moves_of(view))} if not around else {}
        draw_moves(over, both, moves)
        for want, _ in both.values():
            mark(over, want[None], SPOT)
        drawn |= bool(moves)
        rows.append([(on_paper(photo), view.name), (on_paper(old), "Before"), (on_paper(new), "After"), (over, "After, over the picture")])
    side = 1 if sum(view.camera.axes()[0, 2] * view.trust for view in views) >= 0 else -1
    turns = [(yaw * side, 0) for yaw in (0, 45, 90, 180)] if not around else [(0, 0), (45 * side, 0), (90 * side, 0), (0, -40)]
    (_, (wide, _)), tall = frame(after, turns, TALL), TALL
    for when, parts in (("Before", before), ("After", after)):
        cameras, size = frame(parts, turns, round(tall * min(TILE / wide, 1))) if not around else ([Camera(*turn, tuple(around[0]), around[1]) for turn in turns], (TILE, TILE))
        rows.append([(on_paper(draw(parts, camera, size)), f"{when}  {camera.label}") for camera in cameras])
    traced = any(view.lines or view.outline for view in views)
    return page("Fit to marks", [head, "Pink: fitted model edge. Green rings: marked points" + ". Blue: traced lines" * traced + "." +
                                 " Arrows: remaining moves (mm)." * drawn], rows)


def slid(old, points, moved, others, reach):
    """Clay that moved near other parts slides along them instead of into them, as a lid does on its eye. What lay on one stays that far above it. Changes
    the rows of `points` that `moved`, and gives the names of the parts it touched."""
    found, low, high = {}, np.minimum(old, points[moved]).min(0) - reach, np.maximum(old, points[moved]).max(0) + reach
    for part in others:
        corners = part.points[part.faces]
        corners = corners[((corners.max(1) > low) & (corners.min(1) < high)).all(1)]
        if not len(corners):
            continue
        near, rows = min(SLIDES * np.ptp(part.points, 0).max(), reach / 2), np.flatnonzero(moved)
        some = ((old > corners.min((0, 1)) - near) & (old < corners.max((0, 1)) + near)).all(1)
        before = height(old[some], corners)[0]
        rows, before = rows[some][np.abs(before) < near], before[np.abs(before) < near]
        for _ in range(3 if len(rows) else 0):
            above, way = height(points[rows], corners)
            lost = before - above
            # What sinks in is held farther out than what lifts off, so a lid keeps its thickness, and lips are free to leave the teeth.
            by = soft(2 * (1 - np.abs(before) / np.where(lost > 0, near, LIES_ON * near))) * lost
            if np.abs(by).max() < 1e-3 * near:
                break
            points[rows] += way * by[:, None]
            found[part.title] = True
    return found


def too_large(one, wide, start, own):
    """Why the clay under a feature does not come along, and what to do."""
    it = "it" if len(one.names) == 1 else "them"
    near = min((name for name in start if name not in own), key=lambda name: gap(one.places, start[name]).min())
    far, point = gap(one.places, start[near]).min(), max(len(start[name]) for name in one.names) == 1  # a line's own size says how far around it clay follows
    apart = far > 0.1 * one.reach  # or no triangle is small enough
    return (f"Nothing saved: {listed(one.names)} cannot move—only clay within {length(FADE * one.reach, 2)} may follow, and triangles there are up to {length(wide, 2)} wide. "
            + (f"{near} {f'is {length(far, 2)} away' if apart else 'runs right through the same spot'} and stays fixed: add it to --only or remove it from the marks." if point and far < wide else "")
            + (f"{' Or make' if point and far < wide else 'Make'} the triangles around {it} smaller first with a smooth stroke of glopper tool clay-brush." if apart or not point else ""))


def fit_one(args, file, marks, begun):
    """Move only the marks that --only names and the clay right around them. The other marks say where each camera is, and where the feature belongs beside
    what stays."""
    parts, views = file.parts, [replace(view, outline=[]) for view in read_views(args.marks, marks, file.parts)]
    start = {name: places for view in views for name, places in [*zip(view.names, view.places[:, None]), *((name, line) for name, (_, line) in view.lines.items())]}
    if lost := [name for name in args.only if name not in start]:
        raise Unreadable(f"--only takes marks that are on the model and in a picture. Not on both: {listed(lost)}.")
    # Where all marks would go if the whole model bent. Its corners keep the size.
    low, high = np.min([part.points.min(0) for part in parts], 0), np.max([part.points.max(0) for part in parts], 0)
    corners = np.where(np.indices((2, 2, 2)).reshape(3, -1).T, high, low)
    few, ends = Part("marks", np.concatenate([corners, *start.values()]), np.zeros((0, 3), int)), np.cumsum([8, *map(len, start.values())])
    even_sides, wide = mirrored(parts), np.linalg.norm(np.ptp(few.points[8:], 0))
    # Marks elsewhere can make the sides look different. That says nothing about a feature that is only marked on one of them.
    may_differ = marked_across(start, moved_along(start, args.only, False, wide), wide)
    (bent,), _, span, alone, _, alike = fit([few], views, even_sides, may_differ=may_differ)
    gone = {name: (bent - few.points)[a:b] for name, a, b in zip(start, ends, ends[1:])}
    own = moved_along(start, args.only, alike, span)
    if set(start) <= own:
        raise Unreadable("--only needs other marks too: they say where the camera of each picture is and where the feature belongs.")
    points, found, on = [part.points for part in parts], features(start, gone, own, alike, span), {}
    for one in found:
        there, off, one.alone = moving(one, parts, alike, span)
        if off > ON_CLAY * span:
            raise Unreadable(f"--only moves clay, and {listed(one.names)} {'lies' if len(one.names) == 1 else 'lie'} up to {length(off, 2)} off it. Mark {'it' if len(one.names) == 1 else 'them'} on the surface.")
        one.on, one.names = [parts[number].title for number in sorted(there)], sorted(one.names, key=lambda name: name not in args.only)  # what was named comes first
        for number, piece in there.items():
            on.setdefault(number, []).append((one, piece))
    crossed, beside = [], {}
    for number, some in on.items():
        part = parts[number]
        others, new = [other for n, other in enumerate(parts) if n not in on], part.points
        for one, piece in some:  # first where the marks go, so the clay around them follows evenly, then what is still in the way
            there = piece.places + piece.by
            slid(piece.places, there, np.ones(len(there), bool), others, one.reach)
            piece.by = there - piece.places
            one.by = piece.by * piece.turn
        for few in together([piece for _, piece in some]):
            new = new + followed(part, few, alike)
        for one, piece in some:
            share, wide = came_along(part, new, piece)
            if piece.by.any() and share < CAME and wide > one.reach:
                raise Unreadable(too_large(one, wide, start, own))
        moved = (new != part.points).any(1)
        beside |= slid(part.points[moved], new, moved, others, max(one.reach for one, _ in some))
        points[number] = new
        low, high = np.minimum(part.points[moved], new[moved]).min(0), np.maximum(part.points[moved], new[moved]).max(0)
        near = part.faces[((part.points[part.faces].max(1) > low) & (part.points[part.faces].min(1) < high)).all(1)]  # nothing else can cross what moved
        old, now = tangles(part, part.points, near), tangles(part, new, near)
        if len(more := fresh(part, new, old, now, 0.01 * span)):
            points[number] = new = untangled(Part(part.name, new, near), more, 0.02 * span)[0]
            now = tangles(part, new, near)
        if len(more := fresh(part, new, old, now, 0.01 * span)):
            raise Unreadable(f"Nothing saved: {part.title} would go through itself in {many(len(more), 'new place')} (first near {np.round(more[0], 4).tolist()}). "
                             f"Check the traces of {listed([name for one, _ in some for name in one.names])}.")
        if len(now):
            crossed.append(f"{part.title} goes through itself in {many(len(now), 'place')} there ({len(old)} on input).")
        put(file, part, new, exactly=True)
    save(args.out, tidied(file.json, file.bytes), args.model)
    told, mine = [], [view for view in views if own & {*view.names, *view.lines}]
    for one in found:
        told.append(f"{listed(one.names)}: moved up to {length(np.linalg.norm(one.by, axis=1).max(), 2)} on {listed(one.on)}{' (nothing matching on the other side)' * one.alone}, {f'placed by {listed(one.beside)}' if one.beside else 'its middle kept, as no other mark is near'}. Clay up to {length(FADE * one.reach, 2)} away followed.")
    told.append("Everything else stayed exactly as it was.")
    if beside:
        told.append(f"Check {listed(list(beside))} with glopper tool part-contacts: the clay on {'it' if len(beside) == 1 else 'them'} moved, and slid along {'it' if len(beside) == 1 else 'them'} instead of through.")
    if from_one_side(mine) is not None:
        told.append(f"Mark {'it' if len(args.only) == 1 else 'them'} in a picture from another side too: {'this one shows' if len(mine) == 1 else 'these show'} little of how deep {'it is' if len(args.only) == 1 else 'they are'}.")
    if wrong := [f"{view.names[i]} in {view.name} ({length(far, 2)})" for far, _, view, i in odd_ones(alone, span)]:
        told.append(f"Check {listed(wrong)}: the other marks put {'it' if len(wrong) == 1 else 'them'} that far away.")
    far, apart = lines_off(views, span, alike)
    for mean, most, way, _, name, view in far:
        if name in own:
            told.append(f"{name} still misses its trace in {view.name} by {length(mean, 2)} on average, {way} {length(most, 2)} at the worst spot.")
    if apart := [name for name in apart if name in {name_of(one) if alike else one for one in own}]:
        told.append(f"Pictures disagree about {listed(apart)}, so no shape fits them all. Check these traces.")
    head = f"{args.out.name}: moved only {listed(args.only, 8)} to {many(len(mine), 'picture')}" + ", both sides alike" * bool(alike and not any(one.alone for one in found))
    if args.show:
        around = np.concatenate([one.places for one in found])
        around = np.concatenate([around, around * FLIP]) if alike else around
        middle, wide = (around.min(0) + around.max(0)) / 2, 2.2 * max(np.ptp(around, 0).max(), 4 * max(one.reach for one in found))
        # The cameras are those of the bent model. What stayed lies elsewhere, and the feature moved to where it belongs beside that.
        by = np.mean([one.shift * (alike and (0, 1, 1) or 1) for one in found], 0)
        for view in mine:
            view.camera = replace(view.camera, center=tuple(view.camera.center - by))
            view.lines = {name: line for name, line in view.lines.items() if name in own}
        save_sheet(sheet(mine, *([some for part in every if (some := near_to(part, middle, 1.5 * wide))] for every in (parts, File(args.out).parts)), head, (middle, wide)), args.show)
    return "\n".join([f"{head}, in {time.perf_counter() - begun:.0f} s.", *told, *crossed])


def fit_to_marks(args):
    begun = time.perf_counter()
    for path, end in ((args.out, ".glb"), (args.show, ".png")):
        if path and path.suffix.lower() != end:
            raise Unreadable(f"Output {'model must end in .glb' if end == '.glb' else 'picture must end in .png'}.")
    marks = open_marks(args.marks, twice=True)
    file = File(args.model)
    parts = file.parts
    if args.only and (args.solid or args.keep or args.untangle):
        raise Unreadable("--only holds everything else as it is, so leave out --solid, --keep and --untangle.")
    for part in parts:
        if any("targets" in piece or "JOINTS_0" in piece["attributes"] for piece, _ in part.surfaces):
            raise Unreadable(f"Fit {part.title} before adding bones or shape keys: they would no longer match the new shape.")
    if args.only:
        return fit_one(args, file, marks, begun)
    solids = named(args.solid, parts)
    if lost := [name for name in args.keep or () if name not in marks["points"]]:
        raise Unreadable(f"--keep needs two model points from {args.marks.name}. Missing: {listed(lost)}.")
    held = np.array(list(places_of(args.marks, marks, args.keep, parts).values())) if args.keep else None
    if held is not None and (len(held) < 2 or not np.ptp(held, 0).any()):
        raise Unreadable("--keep needs two different points.")
    before = [tangles(part, part.points) for part in parts]
    views = read_views(args.marks, marks, parts)
    ride, on_clay = riding(held, parts) if args.keep else (None, True)
    smoothed, start_from = np.zeros(len(parts)), parts
    if args.untangle:
        fixed = [untangled(part)[0] if len(old) else part.points for part, old in zip(parts, before)]
        smoothed = [np.linalg.norm(some - part.points, axis=1).max() for part, some in zip(parts, fixed)]
        start_from = [Part(part.name, some, part.faces) for part, some in zip(parts, fixed)]
    mirror = mirrored(parts)
    points, volume, span, alone, stretch, alike = fit(start_from, views, mirror, ride)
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
    groups, found = nested(solids, start_from), {}
    for group in groups:
        if group[0] in found:
            continue
        twin = twin_of(group, groups, start_from) if alike else None
        team = [group] if twin in (None, group) else [group, twin]
        others = [lambda on=on: on()[:3] for *_, on in found.values() if on]
        found |= zip([some[0] for some in team], set_in(team, solids, start_from, points, views, others, twin is not None))
    lies = {first: on()[3:] if on else (None, 0) for first, (*_, on) in found.items()}  # clay on one can move again for the next, so this is asked at the end
    if solids:  # marks on that clay went along
        old, by = np.concatenate(bent), np.concatenate(points) - np.concatenate(bent)
        for view in views:
            view.now = view.now + by[gap(view.now, old).argmin(1)]
            view.along = {name: line + by[gap(line, old).argmin(1)] for name, line in view.along.items()}
    crossed, shaped = [], []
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
        shaped.append(new)
    # Solid parts and smoothing change the size a little again, or a lot where all of it is solid. Then every axis changes, as those keep their shape.
    by, old, new = as_large([part.points for part in parts], shaped, np.ones(3) if solids else shown_by(views), ride)
    points = [new + (some - old) * by for some in shaped]
    for part, some in zip(parts, points):
        put(file, part, some)
    for view in views:
        view.camera, view.now = resized(view.camera, by, old, new), new + (view.now - old) * by
        view.along = {name: new + (line - old) * by for name, line in view.along.items()}
    for group in groups:
        (size, shows, _), (off, deep) = found[group[0]], lies[group[0]]
        size = size * by[0]
        words = f"{listed([parts[n].title for n in group])}: moved whole" + " together" * (len(group) > 1) + (f", scaled {abs(size - 1):.0%} {'up' if size > 1 else 'down'}" if abs(size - 1) >= 0.005 else "")
        seated.append(words + ("; no surrounding clay near where it shows, so nothing else was refitted." if off is None and shows else
                               "; hidden in all pictures, so surrounding clay was left alone." if off is None else f"; surrounding clay refitted within {length(off * by[0], 2)}." if not deep else
                               f"; lift surrounding clay with glopper tool clay-brush (still {length(deep * by[0], 2)} inside)."))
    save(args.out, tidied(file.json, file.bytes), args.model)
    after = File(args.out).parts
    way, moved = from_one_side(views), np.concatenate(points) - np.concatenate([part.points for part in parts])
    told = [*proportions(stretch), sizes(parts, after, args.keep, ride, on_clay)] + report(views, alone, span, alike, None if way is None else np.ptp(moved @ way) / 2)
    if loose := not_held(marks, parts, points, views, span, alike):
        told.append(f"No mark held {listed([f'{name} ({length(far, 2)})' for far, name in loose], MOST_LOOSE)}, which moved that far: mark any you can see, or trace the outline there.")
    if flat := not_traced(marks, views, span):
        told.append(f"No picture traces {listed(flat)}: trace {'it' if len(flat) == 1 else 'each'} in every picture that shows any of it, since points alone flatten the form.")
    if free:
        place = new + (free[1] - old) * by
        told.append(f"Inspect unmarked clay beyond {free[2]} (near {', '.join(f'{v:.2f}' for v in place)}) from all sides: its surface turned {free[0]:.0f}°, more than any other unmarked area. Add a mark there to hold it.")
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
    ap.add_argument("--only", nargs="+", metavar="MARK", help="move only these points or lines of the marks file and the clay right around them, and hold the rest")
    ap.add_argument("--solid", nargs="+", default=[], metavar="PART", help="parts that keep their shape (e.g. eye in a socket): move whole, with surrounding clay refitted")
    ap.add_argument("--keep", nargs=2, metavar="POINT", help="two model points from --marks whose distance and middle stay fixed instead of the longest side")
    ap.add_argument("--untangle", action="store_true", help="first smooth places where the input goes through itself")
    start(fit_to_marks, ap)
