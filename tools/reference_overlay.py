"""Compare a model with one or more reference pictures from the same camera.

glopper tool reference-overlay MODEL.glb --marks marks.json --out match.png
glopper tool reference-overlay --marks marks.json --out camera.png
glopper tool reference-overlay MODEL.glb --reference front.png --yaw 0 --out match-front.png

Find the camera with --marks (normal way):

  1. Render a clay sheet with glopper tool turnaround-sheet (saved sheets remember their cameras and parts). Use the uncropped
     photo, as cropping bends the camera; zoom in with --around instead.
  2. Pick 8 or more firm points visible in both (such as eye corners, nose tip, ear lobe or corners of a
     machine), spread across width, height and depth. Avoid hair or fur.
  3. Put their pixels in marks.json (each model point is [across, down, "sheet.png"] measured from the sheet's
     top-left corner, or [x, y, z] in meters; read it on a view where that spot faces you, not at the edge of the
     outline; on a multi-version sheet, read from the current version; omit hidden points per picture). Pixels in a
     picture count in the file's own size, not in a scaled view of it. If a picture is a mirror image, add
     "mirror": true and keep its file and pixels as they are; every tool turns it back, and an "angle" is the side it
     shows then:

       {"points": {"nose tip": [412, 233, "turn.png"], "eye corner": [448, 190, "turn.png"], "ear lobe": [1010, 262, "side.png"]},
        "pictures": [{"file": "photo.jpg", "points": {"nose tip": [541, 148], "eye corner": [576, 97], "ear lobe": [432, 170]}}]}

     Set "angle": [yaw, elevation] on any picture whose side you roughly know. With 8+ points, the search starts there and
     finds the exact camera (lens included) when the clay fits; a red line warns if it turns far from your guess. With fewer
     points (2 suffice) or clay still far off, it holds that angle with no perspective and says so. Give all 4 numbers
     [yaw, elevation, roll, lens] to lock a camera—e.g. [0, 0, 0, 0] for a flat front view, or a printed "angle".
     In a photo of another animal or design, the marks only give place, size and angle. It always differs from the clay, so
     misses, red and blue are no faults there. Look at it beside the clay instead: glopper tool turnaround-sheet --marks marks.json.

  4. Run with --marks marks.json --out match.png (omit --reference to match every picture in the file, which also works
     for one picture with several views, listed once for each).
  5. Inspect match-marks.png (past 15 marks, match-marks-2.png): per picture it pairs up to 3 worst-missing marks (plus
     up to 2 most-reshaped when carrying marks) up close at one scale, showing only the worse of a left/right pair. It
     does not judge (fitting marks appear too), so verify each mark before moving clay. Refine marks off match-marks.png
     or match.png ([across, down, "match-marks.png"] works for clay and picture), saving to a new output file. When carrying
     marks from "model", a mark read again off a sheet of the current clay counts on that clay, and the output prints its matching
     spot on "model" so it keeps following later edits. If nothing needs checking, no match-marks.png is written (any older
     one for that --out is removed). Add
     --around ACROSS DOWN HEIGHT to zoom in without refitting.
  6. After editing the clay, run the same marks again. If you only move mesh points without adding, removing or reordering
     any, set "model" beside "points" to the file you marked so each mark follows its spot on the surface (not the feature,
     so check match-marks.png after reshaping and re-place any mark that slid off):

       {"model": "round-1/head.glb", "points": ..., "pictures": ...}

     Keep that file unchanged and save each round as a new file. Marks that cannot follow (such as rebuilt clay) are
     refused; re-mark on a new sheet instead, especially with only two or three points. Parts extracted with glopper tool
     join-parts --only work too (marks on omitted parts are skipped).

Green rings show the marks; over the reference, each ring stretches from your mark to where that spot lands on the clay.

What to change, on a picture of this exact design (three or more points):

  Lists up to five mark-to-mark distances that differ most by percent (sure ones first), then every missed mark in
  millimeters (largest first) with a close-up arrow. Add "pairs" beside "points", e.g. [["top", "bottom"]], to choose
  which pairs are listed. Omits anything that already fits: within 1% of the mark span by default (set "off" in a
  picture in pixels), or twice that for distances.
  "Less sure" means a slightly different camera, dropping one mark, or small slips on both marks can explain half or more
  of the miss (especially on short distances in small pictures), or the camera is in doubt. Distances that such a camera
  flips (too large instead of too small) are left out unless listed in "pairs".
  Other pictures in the marks file within 30 degrees that share the same marks are checked too (for a height, from any
  side). If another picture shows the same miss, the distance is sure—though a wrong clay mark still looks sure in every
  picture, and small mark errors skew small features heavily. If it shows less than half of the miss, the pair
  moves under "Check these marks first" with both sizes: check your marks in both pictures before changing clay, as the
  pictures can also disagree. A mark in two or more of these pairs, or both marks of a pair that shares none, is less
  sure among the moves too.
  Place and size come from the marks, so a shift or scale error shared by all marks will not show (distances ignore a shift).
  A picture shows no depth, so check every change from other sides too.

Traced lines (compare outlines and inner forms):

  Add "lines" in a picture (e.g. "brow ridge": [[412, 300], [430, 292]]) and "outline" ([[x, y], ...] or pieces); both
  draw on the picture and clay. glopper tool fit-to-marks reads both too (with model-side "lines" beside "points"). Pass
  --lines FILE to draw a separate file on one picture without measuring.

  Outlines are measured (the edge only, nothing inside it): mean miss in mm and up to 3 worst stretches (where, too
  large/small, mm, drawn as red/blue strips). Single curls are smoothed out, and misses within mark or curl tolerance
  are ignored (each line prints its cutoff). Trace only true edges (against background or well in front of other
  clay)—surfaces like a jaw over the neck, or clay far off, are skipped and flagged. Trace the whole edge in every
  picture (e.g. hair from the side too); untraced clay edges are reported. Inner lines are measured only when matched by
  name in "lines" beside "points".

  The validation whole-outline-compared reads this file too: attach it with --supporting along with every sheet or
  "model" file it names, marking the approved Reference pictures themselves (front or back, and a side). Give each
  picture 4 or more points on the clay—including tips of the shape—plus "angle": [yaw, elevation] when fewer than 8
  points are marked, and its whole "outline" (optional on a transparent background). Compare at least one side with
  no more than a fifth left out. All hidden stretches on a side together may cover up to 20% of its outline.
  For a stretch, put "unseen": [{"from": "hip", "to": "knee", "why": "behind the coat"}] inside the picture.
  Only one side can have a reason for the whole side. If no picture shows it straight on, trace what you can and
  put "unseen": {"front": "All front and back views are at an angle."} beside "pictures" (use "side" for a side view).
  This covers gaps even between marks, or the whole side if no picture shows it. The finding gives the reviewer
  the share left out, each reason and which pictures to check.

Direction lines (find the angle without relying on the clay):

  Under "directions" in a picture, list straight edges that run along the model's own directions, each given as two
  pixels in the order the name says ("right" is the model's own right). Before any clay exists, a file with only
  directions is enough (omit MODEL.glb):

    {"pictures": [{"file": "photo.png", "directions": {
      "right to left": [[[410, 805], [640, 865]], [[440, 414], [620, 446]], [[410, 560], [627, 602]]],
      "bottom to top": [[[366, 740], [361, 480]], [[915, 600], [916, 470]], [[652, 970], [651, 880]]],
      "back to front": [[[803, 841], [735, 863]], [[860, 421], [720, 452]], [[840, 1079], [760, 1116]]]}}]}

  Mark two or more long lines, far apart, along two or three directions ("bottom to top" with only one other is often
  not enough). Pairs on a face or animal, such as both eyes, run along one direction only: they cannot find a camera
  and add little to points.
  Marked lines appear in green and the camera's matching direction in blue. When points and lines disagree, the camera
  follows the lines. Always compare the "Seen from" words with the picture: without visible perspective, lines given
  the wrong way round fit just as well and bring no warning.

Roll and perspective stay off unless the marks clearly call for them. Pass --yaw, --elevation, --roll or --fov to
keep a value fixed. Red warnings flag an unreliable camera or marks that no single camera can explain. With --only,
the whole model still finds the camera, and just that part's outline is drawn over the picture, also where something
covers it there. On a transparent background, red and blue then compare that part with the whole subject.

glopper tool shape-comparison reads the same marks file, but needs "base" in it (two of the points) and the camera's --yaw
and --elevation, as printed here.

Trace inner form lines (brow ridge, lids, lips, nostril wings, jaw—never hair or color like an eyebrow) on the reference
and pass --lines LINES.json to draw them on the clay from the same camera:

  {"brow ridge": [[412, 300], [430, 292], [455, 296]], "upper lip": [[420, 380], [446, 374], [470, 381]]}

Manual camera (without --marks): pass --reference and --yaw (plus --elevation, --roll, --fov). The model scales
evenly to the subject's height or width (never stretched); pass --box LEFT TOP RIGHT BOTTOM when the background is
not transparent, or pass --spot twice to align two firm points when one mis-sized part skews the fit.
"""
import hold_back  # noqa: F401, before NumPy

import argparse
from collections import Counter
from dataclasses import dataclass, field, replace
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter

import build_clay
import close_ups
import traced
from camera import OFF, SURE, TURNS, Search, between, every_part, find_camera, fits_too, marks_of, open_marks, picture_names, places_of, read_pair, short, without
from model import Unreadable, bounds, listed
from picture import PAPER, SMOOTH, TROUBLE, Camera, command, draw, font, in_rows, labels, mark, on_paper, page, pen_over, run, shown, upright, will_save
from traced import lines_on_model, smooth

OUTLINE, MISSING, SPOT, LINE = "#ff1f6b", "#1677d2", "#12a150", "#00b4d8"
BEHIND = 0.2  # of how far apart places are: seen closer together than this, a few degrees more or less change the size too much
KEEP = 'Set all four numbers in "angle" (yaw, elevation, roll, lens) to lock a camera.'
ENOUGH = 8    # points that can say from which side a picture is seen
MISFIT = 0.2  # of the span across the points: more than photos of other animals miss by from the right side
TALL, WIDE = 1000, 2000  # pixels: one picture, and a row of them
TRACED = "Lines traced on the reference are drawn at the same place on the model. A wrong camera, fit or pose shifts them all."
LOOK = "Does each mark sit on the same feature in the picture and on the clay? If not, place it again before moving clay."
MEASURE = 'Add matching model places under "lines" beside "points" to measure them.'
CLOSE_UP, ACROSS, DOWN = 240, 3, 5  # pixels of one close-up of a mark, marks in a row, and rows on a sheet, so that it is not shrunk to be seen
DISTANCES = 5  # said when the marks do not name any
DOUBTED = 3    # the most of those that another picture does not show
ALIKE = np.cos(np.radians(30))  # how much of a change a second picture has to see, to say anything about it. From further around, depth can explain it


def load(path):
    with upright(path) as picture:
        if picture.mode[0] in "IF":  # more than 8 bits of gray, which Pillow would clip
            gray = np.asarray(picture, float)
            full = 65535 if picture.mode[0] == "I" else max(gray.max(), 1)
            picture = Image.fromarray((gray / full * 255).clip(0, 255).round().astype("u1"))
        picture = picture.convert("RGBA")
        picture.info = {}  # only its pixels: a sheet of ours also carries its cameras, which would pass for those of the new sheet
        return picture


def load_marked(path, given):
    """A picture, turned back if its marks call it mirrored. Then it knows how wide it is."""
    picture = load(path)
    picture.info["mirrored"] = picture.width if given.get("mirror") else None
    return picture.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if given.get("mirror") else picture


def load_reference(args):
    """The reference and the options. The pixels in the options are turned back with a mirrored picture."""
    reference = load_marked(args.reference, marks_of(args)[1] if args.marks else {})
    if not (wide := reference.info["mirrored"]):
        return reference, args
    box, around = args.box and [wide - args.box[2], args.box[1], wide - args.box[0], args.box[3]], args.around and [wide - args.around[0], *args.around[1:]]
    return reference, argparse.Namespace(**{**vars(args), "box": box, "around": around})


def title(reference):
    return "Reference" + ", mirrored" * bool(reference.info["mirrored"])


def window(picture, area, size):
    """An area of a picture at another size. Shrinking averages, so thin lines stay. Outside the picture everything is zero."""
    x, y = int(np.floor(area[0])), int(np.floor(area[1]))
    piece = area[0] - x, area[1] - y, area[2] - x, area[3] - y
    return picture.crop((x, y, x + int(np.ceil(piece[2])) + 1, y + int(np.ceil(piece[3])) + 1)).resize(size, Image.Resampling.BICUBIC, piece)


def subject(alpha):
    """The left, top, right and bottom of what is not clear. The soft pixels on an edge count for as much as they cover."""
    cover, sides = np.asarray(alpha) / 255, []
    for line in (cover.max(0), cover.max(1)):
        first, last = np.flatnonzero(line > 0.5)[[0, -1]]
        line = np.r_[0, line, 0]
        sides.append((first + 1 - line[first:first + 2].sum(), last + line[last + 1:last + 3].sum()))
    return np.transpose(sides).ravel().tolist()


def edges(cut):
    """Name the picture's edges, given one yes or no for each."""
    *most, last = [name for name, yes in zip(("left", "top", "right", "bottom"), np.ravel(cut)) if yes]
    return f"{', '.join(most)} and {last} edges" if most else f"{last} edge"


def settle(camera, size, error):
    """Move and scale the camera until nothing is off. `error` gives how many times too large the model is, the pixel its middle is on, and the one it
    should be on."""
    for _ in range(60):  # perspective changes a little each time it moves
        grow, middle, there = error(camera)
        if abs(grow - 1) < 1e-5 and np.abs(middle - there).max() < 0.01:
            return camera
        # Scaling moves what is far from the middle of the picture. Without counting that, a small head at its edge swings back and forth for good.
        move = middle - np.divide(size, 2) - grow * (there - np.divide(size, 2))
        center = np.asarray(camera.center) + camera.axes()[:, :2] @ (move * [1, -1]) * camera.height / size[1]
        camera = replace(camera, center=tuple(center), height=camera.height * grow)
    raise Unreadable("The model could not be fitted. Use a smaller field of view.")


def fit(points, camera, box, size, seen=True):
    """Fill the longer side of the box. Also gives how much of its width and height the model takes up, and which side was fitted.

    `seen` says which ends of the subject are in the picture: left and top, then right and bottom.
    """
    box, seen = np.reshape(box, (2, 2)), np.broadcast_to(seen, (2, 2))
    want = box[1] - box[0]
    side = int(want[1] >= want[0])
    if not (seen[:, side].all() and seen.any(0).all()):
        raise Unreadable(f"Subject reaches the {edges(~seen)} of the image, so its {('width', 'height')[side]} is unknown. Pass --box, or two points: under \"points\" in the marks file, or with --spot.")

    def error(camera):
        ends = np.array(extent(points, camera, size))
        long = (ends[1] - ends[0])[side]
        if not long > 0:
            raise Unreadable("The model is flat from this angle.")
        return long / want[side], *((some * seen).sum(0) / seen.sum(0) for some in (ends, box))
    camera = settle(camera, size, error)
    return camera, np.subtract(*extent(points, camera, size)[::-1]) / want, side


def fit_spots(spots, camera, size, soft=None):
    """Put two or more places on the model as near to their pixels as an even scale and a move can. Also gives how far off they stay. Places that stay
    off by more than `soft` pixels pull less, so a few wrong ones do not drag the others along."""
    want, places = np.split(np.array(spots), [2], 1)
    if soft:
        camera, _ = fit_spots(spots, camera, size)
    if not np.ptp(want, 0).any():
        raise Unreadable("The spots all fall on the same pixel.")

    def error(camera):
        xy = camera.project(places, size)[:, :2]
        pull = np.ones(len(xy)) if soft is None else (1 + ((xy - want) ** 2).sum(1) / soft ** 2) ** -0.5
        pull /= pull.sum()
        middle, there = pull @ xy, pull @ want
        got, apart = ((v - m) * pull[:, None] ** 0.5 for v, m in ((xy, middle), (want, there)))
        if np.linalg.norm(xy - xy.mean(0)) < BEHIND * np.linalg.norm(places - places.mean(0)) * size[1] / camera.height:
            raise Unreadable("From this angle the places marked lie almost behind each other, so they cannot say how large the subject is. Check the angle, or mark places that lie apart in the picture.")
        if (got * apart).sum() <= 0:
            raise Unreadable("The spots appear reversed on the model. Confirm their order and the camera angle.")
        return (got ** 2).sum() / (got * apart).sum(), middle, there
    camera = settle(camera, size, error)
    return camera, np.linalg.norm(camera.project(places, size)[:, :2] - want, axis=1).max()


def extent(points, camera, size):
    """Where the model starts and ends in the picture. Clay beside a camera that has some behind it would lie endlessly far out."""
    xy = camera.project(points, size, clay=True)[:, :2]
    low, high = np.nanmin(xy, 0), np.nanmax(xy, 0)
    return np.clip([low, high], np.negative(size), np.multiply(size, 2)) if np.isnan(xy).any() else (low, high)


def sizes(ratio, sides):
    """How the model's width and height compare with the reference."""
    names, words = ("width", "height"), (("narrow", "wide"), ("short", "tall"))
    off = {side: ratio[side] - 1 for side in sides}
    wrong = [f"{abs(v):.1%} too {words[side][int(v > 0)]}" for side, v in off.items() if abs(v) >= 0.005]
    fine = [f"The {names[side]} matches." for side, v in off.items() if abs(v) < 0.005]
    return " ".join([f"Model is {' and '.join(wrong)}."] * bool(wrong) + fine)


def compare(parts, camera, reference, box, area, known=None):
    """The same area of the reference and the model, and which pixels each covers.

    Nothing outside the box counts as the subject, and nothing outside what is known counts as the model.
    """
    left, top, right, bottom = area
    zoom = TALL / max(bottom - top, right - left)
    w, h = max(round((right - left) * zoom), 1), max(round((bottom - top) * zoom), 1)
    model = draw(parts, camera, reference.size, (left, top, zoom, w, h))
    photo = window(reference, (left, top, left + w / zoom, top + h / zoom), (w, h))
    photo.info["views"] = shown((w, h), (left, top, zoom), None, reference.info.get("mirrored"))
    here, there = (np.asarray(p.getchannel("A")) > 127 for p in (model, photo))
    across, down = left + (np.arange(w) + 0.5) / zoom, top + (np.arange(h) + 0.5) / zoom
    for covered, limits in ((here, known), (there, box)):
        if limits:
            covered &= (across > limits[0]) & (across < limits[2]) & ((down > limits[1]) & (down < limits[3]))[:, None]
    return photo, model, here, there


@dataclass
class LinedUp:
    camera: Camera
    area: tuple      # around the subject and the model, in the reference's pixels
    known: list      # what the reference can show of the subject. None when its background is not transparent
    cut: np.ndarray  # whether the subject goes on past the left, top, right and bottom
    fitted: str      # what it was lined up on
    sizes: str       # how width and height compare
    wrong: list = field(default_factory=list)  # what may be wrong with the marks, for the page in red
    about: str = ""                            # how the camera was found from the marks
    more: list = field(default_factory=list)   # details to print
    marks: dict = field(default_factory=dict)  # by name, the pixel of each mark and of the same place on the model
    directions: dict = field(default_factory=dict)  # by name, the ends of each line along the model, as marked and as this camera sees them
    places: np.ndarray = None                  # where the marks are on the model
    around: list = None                        # the close-up to show when the marks cover only a part
    others: list = ()                          # more cameras that the marks allow
    largest: str = ""                          # the sentence about the largest misses in `fitted`


def line_up(args, parts, reference):
    """Find the camera that puts the model over the subject, from the options in `line_up_options`."""
    size, clear = reference.size, reference.getchannel("A").point(lambda a: 255 * (a > 127))
    cut_out = clear.getextrema()[0] == 0
    if cut_out and not clear.getbbox():
        raise Unreadable("Image is empty.")
    box = args.box or (subject(reference.getchannel("A")) if cut_out else None)
    if args.marks and args.spot:
        raise Unreadable("Pass --marks or --spot, not both.")
    if args.yaw is None and not args.marks:
        raise Unreadable("Pass --marks to find the camera, or set it by hand with --yaw.")
    if len(args.spot) not in (0, 2):
        raise Unreadable("Pass --spot twice, once for each spot.")
    if not box and not args.spot and not args.marks:
        raise Unreadable("No transparent background; pass --marks to find the camera, or --box for a manual fit.")
    if box and (box[0] >= box[2] or box[1] >= box[3]):
        raise Unreadable("Write the box as left, top, right, bottom.")
    if box and not clear.crop([int(np.floor(v)) for v in box[:2]] + [int(np.ceil(v)) for v in box[2:]]).getbbox():
        raise Unreadable(f"Selected box is empty. Image size is {size[0]} by {size[1]} pixels.")
    # A subject that touches the picture's edge goes on past it, as far as anyone can tell. A box from the user says how far.
    frame = 0, 0, *size
    cut = np.subtract(box, frame) * (1, 1, -1, -1) < (0 if args.box else 0.02) if box else np.zeros(4, bool)
    seen = ~cut.reshape(2, 2) | bool(args.box)
    known = np.where(cut, frame, (-np.inf, -np.inf, np.inf, np.inf)).tolist() if cut_out else None

    low, high = bounds(parts)
    camera = Camera(args.yaw or 0, args.elevation or 0, tuple((low + high) / 2), 4 * np.linalg.norm(high - low), args.roll or 0, args.fov or 0)
    points = np.concatenate([p.points[np.unique(p.faces)] for p in parts])
    found, fitted = {}, ""
    if args.marks:
        found = match(args, parts, size)
        fitted, camera = found.pop("fitted"), found["camera"] if found["marks"] else replace(found["camera"], center=camera.center, height=camera.height)
    marks = found.get("marks", {})
    if args.spot:
        camera, off = fit_spots(args.spot, camera, size)
        fitted = f"Aligned on two spots {'within 1 pixel' if off <= 1 else f'within {np.ceil(off):.0f} pixels'}. Two spots can line up even from a wrong camera angle, so inspect the rest of the model by eye."
    elif not marks and not box:
        raise Unreadable("Direction lines give the camera angle, not where the model sits in the picture. Add two or more points to this picture, or pass --box.")
    elif not marks:
        camera, _, side = fit(points, camera, box, size, seen)
        fitted = f"{fitted} Fitted by {('width', 'height')[side]}.".strip()
    low, high = extent(points, camera, size)
    whole = [s for s in (0, 1) if box and seen[:, s].all() and (args.spot or marks or s != side)]
    compared = sizes((high - low) / np.subtract(box[2:], box[:2]), whole) if whole else ""
    # Only the area around the subject.
    around = np.array([low, high] + ([box[:2], box[2:]] if box else []) + [spot for both in marks.values() for spot in both])
    long = np.ptp(around, 0).max()
    around = np.array([around.min(0) - 0.08 * long, around.max(0) + 0.08 * long])
    if marks:  # the subject can reach past a clay that does not fit, so the picture is shown for half the clay's size around it
        far = np.clip([around[0] - 0.5 * long, around[1] + 0.5 * long], 0, size)
        around = np.array([np.minimum(around[0], far[0]), np.maximum(around[1], far[1])])
    return LinedUp(**{**found, "camera": camera}, area=tuple(around.ravel()), known=known, cut=cut, fitted=fitted, sizes=compared)


def match(args, parts, size):
    return place(args, every_part(args, parts), size, *marks_of(args), (args.yaw, args.elevation, args.roll, args.fov), args.around)


def nearer(camera, places, pixels, size):
    """The camera that the points ask for, searched from this one: with a lens, turned, or both, and with a tilt only if nothing less will do. Gives it, how
    far they miss from the first camera and from this one, in pixels, and whether it can be used. A fault in the clay looks like another camera too, so
    only clay that then fits says anything. None if the first camera does as well."""
    search, place = Search(places, pixels, [], size, (None,) * 4), np.isin(np.arange(7), (3, 4, 5))
    start = np.array([camera.yaw, camera.elevation, camera.roll, *(np.array(camera.center) - search.middle) @ camera.axes()[:, :2] / search.wide, np.log(camera.height / search.wide), camera.fov])
    best, used = start, place
    for more in ((6,), (0, 1), (0, 1, 6), (0, 1, 2, 6)):
        free = place | np.isin(np.arange(7), more)
        x = min((search.improve(start + [0, 0, 0, 0, 0, 0, lens], free, 60) for lens in ((0, 25) if 6 in more and not camera.fov else (0,))), key=lambda t: t[1])[0]
        if search.worse([best], used, x, free, max(free.sum() - used.sum(), 1)):
            best, used = x, free
    if best is start:
        return None
    here, there = search.spread(start, place) ** 0.5, search.spread(best, used) ** 0.5
    x = np.r_[np.round(best[:3], 1), best[3:6], np.round(best[6], 1)] + 0.0
    x[0] = (x[0] + 180) % 360 - 180
    return search.camera(search.improve(x, place, 40)[0]), here, there, there < search.soft and (not used[0] or search.doubt(best, used) < SURE)


def in_marks(camera):
    """A camera the way the marks file keeps it."""
    return f'"angle": [{", ".join(f"{round(v, 2) + 0.0:g}" for v in (camera.yaw, camera.elevation, camera.roll, camera.fov))}]'


def place(args, parts, size, marks, given, held=(None,) * 4, around=None):
    """The camera of a picture from its marks. The angle in the file is where the search starts. With all four numbers, or with few points, the points only
    say where the camera sits and how large the subject is."""
    points, pixels, lines, absent = read_pair(args.marks, marks, given, parts, size[0])
    if not parts and not lines:
        raise Unreadable('Pass a model too. Points only say something together with one, and before there is one only lines under "directions" find the camera.')
    angle, places = given.get("angle"), np.array(list(points.values()))
    if angle is None or not parts or any(v is not None for v in held):
        found = find_camera(parts, points, pixels, lines, size, held, around)
        return {**found, "fitted": found["fitted"] + without(absent), "places": places}
    if len(points) < 2:
        raise Unreadable(f"Mark two or more points in {Path(given['file']).name} that are also on the model. They say where it sits and how large it is.")
    spots, span, kept = np.c_[pixels, places], np.linalg.norm(np.ptp(pixels, 0)), len(angle) == 4
    soft = max(OFF * span, 1)
    camera, off = fit_spots(spots, Camera(*angle[:2], tuple(places.mean(0)), 4 * np.linalg.norm(np.ptp(places, 0)) or 1, *angle[2:]), size, soft)
    found, wrong, others, how, moved = nearer(camera, places, pixels, size) if len(points) >= ENOUGH else None, [], [], "", 0
    if found:
        there, here, less, fits = found
        moved = between(camera, there, places.mean(0))
        if fits and not kept:
            if moved > SURE:
                wrong.append(f"Camera turned {moved:.0f}° from your marks angle to fit far better (~{less:.0f} px miss vs {here:.0f} px). "
                             f"If your angle is certain, the clay leans or turns differently. {KEEP}")
            camera = there
            off = np.linalg.norm(camera.project(places, size)[:, :2] - pixels, axis=1).max()
            how = f" Refined to {in_marks(camera)}."
        elif fits and here > max(soft, 2 * less):
            wrong.append(f"Use {in_marks(there)} if your marks camera was a guess: the points fit it far better (~{less:.0f} px miss vs {here:.0f} px). "
                         "If yours is certain, the clay differs from the picture.")
        elif not kept:
            how = f" Kept as given{' (no perspective)' * (not camera.fov)}: points miss too much to refine the camera."
    elif len(points) < ENOUGH and not kept:
        how = f" Under {ENOUGH} points: kept that angle{' (no perspective)' * (not camera.fov)}."
    there = camera.project(places, size)[:, :2]
    seen, want = ((xy - xy.mean(0)) @ [1, 1j] for xy in (there, pixels))
    turned = np.vdot(seen, want) / np.vdot(seen, seen)
    turn, rest = np.degrees(np.angle(turned)), np.abs(seen * turned - want).max()  # what no tilt can explain
    if not wrong and rest > MISFIT * span:
        wrong.append(f"The points do not fit this angle: one misses by {rest / span:.0%} of the span across them, however the clay is tilted. Inspect the angle first, then the marks. "
                     "An animal or design with very different proportions can cause it too.")
    elif not wrong and abs(turn) > 2 * SURE:  # two animals differ by a few degrees, if the marks are firm and far apart
        wrong.append(f"The marks lie {abs(turn):.0f}° {'clockwise' if turn > 0 else 'counterclockwise'} of the same places on the clay. If the marks and the angle are right, the subject is "
                     "tilted in the picture, or its proportions differ, as those of another animal do. "
                     f"For a tilt, turn the clay to match: \"angle\": [{angle[0]:g}, {angle[1]:g}, {camera.roll + turn:.0f}].")
    if len(points) > 2 and rest <= MISFIT * span and moved <= SURE:  # the angle can be a little off, and so can each mark
        tilted = [replace(camera, roll=camera.roll + turn), *(replace(camera, yaw=camera.yaw + a, elevation=camera.elevation + b) for a, b in TURNS),
                  *(replace(camera, fov=max(camera.fov + more, 0)) for more in (-15, 15, 30) if not kept)]
        for some, c in [*((spots, c) for c in tilted), *((np.delete(spots, i, 0), camera) for i in range(len(spots)))]:
            try:
                other = fit_spots(some, c, size, soft)[0]
                if len(some) < len(spots) or fits_too(other.project(places, size)[:, :2] - pixels, there - pixels, soft):
                    others.append(other)
            except Unreadable:  # from there, or without that mark, nothing says how large it is
                continue
    share, unused = f" ({off / span:.0%} of the span across them)" * (len(points) > 2), " The direction lines are not used, as the file gives the angle." * bool(lines)
    return dict(camera=camera, places=places, others=others, marks=dict(zip(points, np.stack([pixels, there], 1))), wrong=wrong,
                fitted=f"Placed by {len(points)} points at the {'camera' if kept else 'angle'} in the marks file, within {max(np.ceil(off), 1):.0f} px{share}.{how}{unused}{without(absent)}",
                more=[f"Camera: {in_marks(camera)}. Copy all four numbers into the marks file to lock this camera."])


@dataclass
class Moves:
    """How far the clay is from each mark, for every camera that the marks allow, this one first. Rows are cameras, columns are marks."""
    names: list
    clay: np.ndarray   # right and up of the picture, in meters
    marks: np.ndarray  # the same for the picture's marks, as deep as the clay
    ways: np.ndarray   # for this camera, the shortest way there along x, y and z
    least: float       # meters: careful marks can be this far off
    axes: np.ndarray   # right and up of the picture along x, y and z

    def off(self, one):
        """How far a mark misses, and whether that is sure: other cameras are known, and all agree on at least half of it."""
        miss = (self.marks - self.clay)[:, one]
        far = np.linalg.norm(miss[0])
        return far, len(miss) > 1 and (miss @ miss[0] >= far ** 2 / 2).all()

    def apart(self, one, other):
        """How far apart two marks are on the clay and in the picture, and how much of the difference every camera agrees on: 1 for all of it, below 0 if
        one says the opposite, and 0 with no other camera to ask."""
        clay, mark = (np.linalg.norm(at[:, one] - at[:, other], axis=1) for at in (self.clay, self.marks))
        more = clay - mark
        return clay[0], mark[0], (more * more[0]).min() / max(more[0] ** 2, 1e-18) if len(more) > 1 else 0

    def way(self, one, other=None):
        """What a mark misses along x, y and z, without depth. With two, only how much closer or further apart they have to be."""
        miss = (self.marks - self.clay)[0]
        if other is None:
            return self.axes[0] @ miss[one]
        clay, mark = (at[0, one] - at[0, other] for at in (self.clay, self.marks))
        return self.axes[0] @ mark * (1 - np.linalg.norm(clay) / max(np.linalg.norm(mark), 1e-9))

    def shows(self, way, one, other=None):
        """Whether this picture misses the same marks in the same way as another one, which found this way: True, False, or None when it cannot tell."""
        miss, least = (self.marks - self.clay)[:, one], self.least
        if other is not None:
            miss, least = miss - (self.marks - self.clay)[:, other], 2 * least
        seen = way @ self.axes
        long = np.linalg.norm(seen, axis=1)
        if long[0] < ALIKE * np.linalg.norm(way):
            return None
        share = (miss * seen).sum(1) / long ** 2
        if share[0] >= 0.5 and share[0] * long[0] > least:
            return True
        return False if len(share) > 1 and (share < 0.5).all() and long[0] > 2 * self.least else None


def doubted(moves, others, *names):
    """What the other pictures say about a miss of one mark or of two: whether one shows it too, and the first that does not when none shows it."""
    way, said = moves.way(*(moves.names.index(name) for name in names)), {}
    for title, other in others:
        if set(names) <= set(other.names):
            said.setdefault(other.shows(way, *(other.names.index(name) for name in names)), (title, other))
    return True in said, None if True in said else said.get(False)


def measured(found, size, off=None):
    names, places, pixels = list(found.marks), found.places, np.array([want for want, _ in found.marks.values()])
    clay, marks, ways = [], [], None
    for camera in (found.camera, *found.others):
        there = np.array([camera.place(pixel, near, size) for pixel, near in zip(pixels, camera.project(places, size)[:, 2])])
        ways = there - places if ways is None else ways
        clay.append(places @ camera.axes()[:, :2])
        marks.append(there @ camera.axes()[:, :2])
    off = max(OFF * np.linalg.norm(np.ptp(pixels, 0)), 1) if off is None else build_clay.numbers('"off" of a picture', off, least=0)
    return Moves(names, np.array(clay), np.array(marks), ways, off * found.camera.height / size[1], np.array([camera.axes()[:, :2] for camera in (found.camera, *found.others)]))


def measured_too(args, parts, marks, given):
    """The same for the other pictures in the marks file that can be placed, each with its name."""
    known, all_parts, found = getattr(args, "known", {}), every_part(args, parts), []
    files = [args.marks.parent / one["file"] for one in marks["pictures"]]
    for number, (one, file, name) in enumerate(zip(marks["pictures"], files, picture_names(files))):
        if one is given:
            continue
        if number not in known:
            try:
                with upright(file) as picture:
                    size = picture.size
                there = argparse.Namespace(**{"others": [], **place(args, all_parts, size, marks, one)})
                known[number] = measured(there, size, one.get("off")) if len(there.marks) > 2 else None
            except Unreadable:  # it says so itself when its turn comes
                known[number] = None
        if known[number]:
            found.append((name, known[number]))
    return found


def millimeters(most):
    """Writes meters in millimeters, all as fine as two digits of the largest."""
    digits = max(1 - int(np.floor(np.log10(max(most * 1000, 1e-9)))), 0)
    return lambda v: f"{round(v * 1000, digits) + 0.0:.{digits}f}"


def likely_wrong(pairs):
    """The marks to blame for these distances between two: those in more than one of them, and both of a distance that shares none with another."""
    count = Counter(name for pair in pairs for name in pair)
    return {name for pair in pairs for name in pair if count[name] > 1 or max(count[one] for one in pair) == 1}


def each_move(moves, others=(), check=()):
    """Every mark that the clay misses, the farthest first: its name, how far in millimeters, whether that is sure, and the way there in words. It is not
    sure when another picture does not show it, or when the mark is one to `check`."""
    far = {i: moves.off(i) for i in range(len(moves.names))}
    wrong = sorted((i for i, (long, _) in far.items() if long > moves.least), key=lambda i: -far[i][0])
    write, found = millimeters(far[wrong[0]][0] if wrong else 1), []
    for i in wrong:
        right, up = (moves.marks - moves.clay)[0, i]
        ways = [f"{way} {write(abs(v))}" for v, way in sorted(((up, "up" if up > 0 else "down"), (right, "right" if right > 0 else "left")), key=lambda t: -abs(t[0])) if float(write(abs(v)))]
        found.append((moves.names[i], write(far[i][0]), far[i][1] and moves.names[i] not in check and not doubted(moves, others, moves.names[i])[1], f"{', '.join(ways)} (x {write(moves.ways[i][0])}, y {write(moves.ways[i][1])}, z {write(moves.ways[i][2])})"))
    return found


def say_moves(moves, others=(), check=()):
    """What to move, in words, and by name how to draw it: its length and whether it is sure."""
    said, wrong = [], each_move(moves, others, check)
    if wrong:
        said.append("Move clay like this (exact design only, mm as seen, then shortest move on the model; pictures show no depth):")
        said += [f"  {name}: {way}" for name, _, sure, way in wrong if sure]
        if doubt := [f"  {name}: {way}" for name, _, sure, way in wrong if not sure]:
            said += ["Less sure (a slightly different camera or one wrong mark could explain half or more):", *doubt]
    return said, {name: (long, sure) for name, long, sure, _ in wrong}


def say_distances(moves, pairs, others=()):
    """The distances between marks that differ, the sure ones first, then the most for their length. One is sure when no other camera explains half of it,
    nor two careful marks, or when another picture shows it too. Those that another picture does not show come apart, as marks to check. One that another
    camera turns around says nothing, so it is only there when the marks ask for it. Also gives the marks that are likely wrong."""
    number = {name: i for i, name in enumerate(moves.names)}
    named = combinations(number, 2) if pairs is None else [pair for pair in pairs if all(name in number for name in pair)]
    wrong, doubtful = [], []
    for pair in named:
        clay, mark, agreed = moves.apart(*(number[name] for name in pair))
        if (off := abs(mark - clay)) > 2 * moves.least and (agreed >= 0 or pairs is not None):
            shown, against = doubted(moves, others, *pair)
            sure = shown or agreed >= 0.5 and off > 2 * 2 ** 0.5 * moves.least
            (doubtful if against else wrong).append((not sure and not against, -off / max(clay, mark), pair, clay, mark, against))

    def worst(some, most):
        """One mark that is off changes its distance to every other, so each is named twice at most."""
        some, few, seen = sorted(some, key=lambda f: f[:2]), [], Counter()
        for f in some if pairs is None else ():
            if len(few) < most and max(seen[name] for name in f[2]) < 2:
                few.append(f)
                seen.update(f[2])
        return sorted(few if pairs is None else some, key=lambda f: (f[0], -abs(f[3] - f[4]) / max(f[4], 1e-9)))
    wrong, doubtful, said = worst(wrong, DISTANCES), worst(doubtful, DOUBTED), []
    write = millimeters(max([max(f[3:5]) for f in wrong + doubtful], default=1) / 10)
    if wrong:
        said.append("Mark distances, sure first then worst (exact design only, mm as seen, clay vs picture):")
    for unsure, _, (a, b), clay, mark, _ in wrong:
        share = f"{abs(clay / mark - 1):.0%} " if mark > moves.least else ""  # of nearly nothing it would say nothing
        said.append(f"  {a} to {b}: {share}too {'large' if clay > mark else 'small'} ({write(clay)} vs {write(mark)}){', less sure' * unsure}")
    if doubtful:
        said.append("Check these marks first (another picture does not show this miss, mm as seen, clay vs picture):")
    for _, _, (a, b), clay, mark, (name, other) in doubtful:
        there = other.apart(other.names.index(a), other.names.index(b))
        said.append(f"  {a} to {b}: {write(clay)} vs {write(mark)}, but {write(there[0])} vs {write(there[1])} in {name}")
    return said, likely_wrong([f[2] for f in doubtful])


def named_pairs(marks):
    """The distances that the marks ask for, or None."""
    pairs = marks.get("pairs")
    if pairs is not None and not (isinstance(pairs, list) and all(isinstance(p, list) and len(p) == 2 and all(isinstance(name, str) and name in marks["points"] for name in p) for p in pairs)):
        raise Unreadable('"pairs" must list pairs of point names from "points", like [["nose tip", "chin"]].')
    return pairs


def stacked(photo, here, there, cut_out):
    """The model over the reference."""
    over = on_paper(photo)
    if cut_out:
        over = Image.blend(over, Image.new("RGB", over.size, PAPER), 0.45)
        over.paste(TROUBLE, mask=Image.fromarray((here & ~there) * np.uint8(190)))
        over.paste(MISSING, mask=Image.fromarray((there & ~here) * np.uint8(190)))
    else:
        shape = Image.fromarray(here * np.uint8(255))
        over.paste(OUTLINE, mask=Image.fromarray(np.asarray(shape.filter(ImageFilter.MaxFilter(5))) - np.asarray(shape.filter(ImageFilter.MinFilter(3)))))
    over.info["views"] = photo.info["views"]
    return over


def way_in_words(step):
    """A way in the picture, such as "up and left"."""
    words = ("down" if step[1] > 0 else "up", "right" if step[0] > 0 else "left")
    return " and ".join(word for word, far in zip(words, np.abs(step[::-1])) if far > 0.38 * np.linalg.norm(step))


def compare_traced(args, marks, given, parts, found, size, wide):
    """How far the clay misses what is traced on a picture: outlines by where the clay ends, other lines if the marks have them on the model too. Gives
    what to say and the worst stretches to draw: a strip of pixels, whether the clay goes past the line there (None for an inner line), and the words for it.
    `wide` is that of a mirrored picture."""
    camera, inner, own = found.camera, given.get("lines") or {}, lines_on_model(args.marks, marks, parts, given.get("lines") or {})
    lines = {name: smooth((wide, 0) + line * (-1, 1) if wide else line) for name, line in read_lines(args.marks, traced_on(given)).items()}
    if flat := [name for name, line in lines.items() if not np.ptp(line, 0).any()]:
        raise Unreadable(f'"{flat[0]}" needs two or more points that differ.')
    want, got = np.stack(list(found.marks.values()), 1)
    span, each = np.linalg.norm(np.ptp(want, 0)), camera.height / size[1]
    least = max(traced.OFF * span, np.linalg.norm(want - got, axis=1).mean(), 1)
    outer = traced.outlines(parts, camera, size, some, span) if (some := {name: line for name, line in lines.items() if name not in inner}) else {}
    both = {name: traced.across(lines[name], smooth(camera.project(own[name], size)[:, :2])) for name in inner if name in own}
    said, drawn = [], []
    pixel = lambda spot: f"pixel {wide - spot[0] if wide else spot[0]:.0f} {spot[1]:.0f}"
    for misses, head in ((outer, "Traced edge only, nothing inside it (clay vs outline, exact design only, mm, single curls smoothed):"), (both, "Model lines vs picture lines (mm):")):
        if misses:
            said.append(head)
            every = np.concatenate([lines[name] for name in misses])
            low, high = every.min(0), every.max(0)
        for name, miss in misses.items():
            if miss is None:
                said.append(f"  {name}: re-mark on the clay (not measured: the clay line doubles back).")
                continue
            counts = np.isfinite(miss.far)
            if counts.mean() < traced.ENOUGH:
                said.append(f"  {name}: not measured (no clay edge near most of it—either an inner line, or clay is far off).")
                continue
            allowed = max(least, miss.wavers)
            worst = traced.stretches(miss, allowed)[:traced.STRETCHES]
            write, words = millimeters(max(np.nanmax(np.abs(miss.far)), allowed) * each), []
            for first, last, at in worst:
                far, spot = miss.far[at], miss.spots[at]
                long = write(abs(far) * each)
                how = f"too {'large' if far > 0 else 'small'} by {long}" if misses is outer else f"move it {way_in_words(-far * miss.out[at])} by {long}"
                words.append(f"{how} at the {traced.where(spot, low, high)} ({pixel(spot)})")
                some = slice(first, last + 1)
                edge = miss.spots[some] + miss.out[some] * miss.far[some, None]
                drawn.append((miss.spots[some], edge, far > 0 if misses is outer else None, how if misses is outer else f"{name}: {how.removeprefix('move it ')}"))
            text = f"  {name}: {write(np.nanmean(np.abs(miss.far)) * each)} mean; " + (f"{', '.join(words)} (up to {write(allowed * each)} ignored)." if words else f"no miss over {write(allowed * each)}.")
            if counts.mean() < 0.9:
                text += f" Only {counts.mean():.0%} measured: no clay edge near the rest, mostly at the {traced.mostly(miss.spots[~counts], low, high)} (inner line, or clay far off)."
            said.append(text)
    if outer:
        edge, bare = traced.untraced(parts, camera, size, outer.values())
        if len(edge) and bare.mean() > 0.1:
            said.append(f"Trace the rest of the edge: {bare.mean():.0%} has no outline near it, mostly at the {traced.mostly(edge[bare], edge.min(0), edge.max(0))} (unmeasured).")
    if gone := [name for name in inner if name not in own and name in (marks.get("lines") or {})]:
        said.append(f"Drawn only (not measured): {listed(gone)} (on parts not in this model).")
    if only := [name for name in inner if name not in own and name not in gone]:
        said.append(f"Drawn only (not measured): {listed(only)}. {MEASURE}")
    return said, drawn


def draw_misses(picture, drawn, corner, zoom):
    """The worst stretches as strips between the traced line and the clay, and how far each is off."""
    named = {}
    with pen_over(picture) as pen:
        for line, edge, past, words in drawn:
            line, edge = (line - corner) * zoom, (edge - corner) * zoom
            color = SPOT if past is None else TROUBLE if past else MISSING
            pen.polygon([tuple(p) for p in np.concatenate([line, edge[::-1]]) * SMOOTH], (*ImageColor.getrgb(color), 150))
            pen.line([tuple(p) for p in line * SMOOTH], LINE, 2 * SMOOTH)
            middle = edge[np.linalg.norm(edge - line, axis=1).argmax()]
            if (middle > 0).all() and (middle < picture.size).all():
                named[words + " " * sum(name.strip() == words for name in named)] = middle  # two can be off by the same
    labels(picture, named)


def close_to(spots):
    """The area around the marks, with room for their names."""
    low, high = np.min(spots, (0, 1)), np.max(spots, (0, 1))
    edge = 0.2 * (high - low).max()
    return (*(low - edge), *(high + edge))


def draw_moves(picture, spots, drawn):
    """An arrow from the clay to each mark that it misses. One that is less sure is hollow."""
    with pen_over(picture) as pen:
        for name, (_, sure) in drawn.items():
            end, start = spots[name] * SMOOTH
            way = (end - start) / max(np.linalg.norm(end - start), 1e-9)
            head = min(14 * SMOOTH, 0.7 * np.linalg.norm(end - start))
            neck, side = end - way * head, way[::-1] * (-1, 1) * head * 0.55
            tip = [tuple(p) for p in (end, neck + side, neck - side)]
            for color, wide in ((PAPER, 7), (SPOT, 3)):
                pen.line([tuple(start), tuple(neck)], color, wide * SMOOTH)
                pen.line([*tip, *tip[:2]], color, (wide - 1) * SMOOTH // 2 * 2, "curve")
            pen.polygon(tip, SPOT if sure else PAPER)
            if not sure:
                pen.line([*tip, tip[0]], SPOT, SMOOTH * 3 // 2)


def line_up_options(ap, close="", several=False):
    """The options that say where the subject is and which camera to use. `close` adds what else a close-up does. `several` allows every picture of the marks."""
    ap.add_argument("--reference", type=Path, required=not several, metavar="PICTURE", help="reference picture (omit with --marks to match every picture in the file)" if several else "reference picture")
    ap.add_argument("--marks", type=Path, metavar="MARKS.json", help="find the camera from matching points or direction lines in a marks file (normal way)")
    ap.add_argument("--box", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"), help="subject bounds in reference pixels (manual camera or lines-only fit when background is not transparent)")
    ap.add_argument("--spot", type=float, nargs=5, action="append", default=[], metavar=("ACROSS", "DOWN", "X", "Y", "Z"),
                    help="manual fit: align one reference pixel to one model point (pass twice)")
    ap.add_argument("--around", type=float, nargs=3, metavar=("ACROSS", "DOWN", "HEIGHT"),
                    help=f"zoom in around one reference pixel, this many pixels tall{close} (does not refit the camera)")
    ap.add_argument("--yaw", type=float, help="camera yaw in degrees (0 is front, 90 is the model's left side); with --marks, keeps yaw fixed")
    ap.add_argument("--elevation", type=float, help="camera elevation in degrees; with --marks, keeps elevation fixed")
    ap.add_argument("--roll", type=float, help="clockwise camera roll in degrees; with --marks, keeps roll fixed")
    ap.add_argument("--fov", type=float, help="vertical field of view in degrees (omit for flat views); with --marks, keeps field of view fixed")


def close_area(around, reference, room=1):
    """The area of a close-up, and how to say it in the pixels of the file. `room` is how many times as large the area is."""
    x, y, tall = around
    own = wide - x if (wide := reference.info["mirrored"]) else x
    if not tall > 0:
        raise Unreadable("Height after --around must be greater than zero.")
    if tall > (most := 2 * max(reference.size)):
        raise Unreadable(f"Height after --around must be at most {most} pixels, twice the longer side of the picture.")
    half = room * tall / 2
    return (x - half, y - half, x + half, y + half), f"Close-up around pixel {own:g} {y:g}, {tall:g} pixels tall."


def read_lines(path, lines=None):
    """The lines traced on the reference, by name, in its pixels: those of a file, or of one picture in the marks."""
    lines = build_clay.opened(path) if lines is None else lines
    if not isinstance(lines, dict) or not lines:
        raise Unreadable(f'{path.name} needs named lines, like {{"brow ridge": [[412, 300], [430, 292]]}}.')
    for name, line in lines.items():
        if not isinstance(line, list) or len(line) < 2:
            raise Unreadable(f'"{name}" needs two or more points.')
    return {name: np.array([build_clay.numbers(f'"{name}", point {i},', at, 2) for i, at in enumerate(line, 1)]) for name, line in lines.items()}


def pieces(outline):
    """The outline traced on a picture, as a list of lines. It can be one line of pixels, or several."""
    return [outline] if outline and not (isinstance(outline[0], list) and outline[0] and isinstance(outline[0][0], list)) else outline or []


def traced_on(given):
    """Everything traced on one picture of the marks, by name."""
    outline, lines = pieces(given.get("outline")), given.get("lines") or {}
    return {**lines, **{f"outline {i}" if len(outline) > 1 else "outline": line for i, line in enumerate(outline, 1)}} if isinstance(lines, dict) else lines


def draw_lines(picture, lines):
    """Draw lines on a picture, in its own pixels. Gives the names of those that lie wholly outside it."""
    outside = []
    with pen_over(picture) as pen:
        for name, line in lines.items():
            pen.line([tuple(p) for p in line * SMOOTH], LINE, 2 * SMOOTH)
            seen = Image.new("1", picture.size)
            ImageDraw.Draw(seen).line([tuple(p) for p in line], 1, 2)
            if not seen.getbbox():
                outside.append(name)
    return outside


def name_all(picture, spots, lines):
    """Names beside the points, and beside the middle of what the picture shows of each line, clear of all of them."""
    dots, middles = [], {}
    for name, line in lines.items():
        long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        dots.append(np.transpose([np.interp(np.arange(0, long[-1] + 6, 6), long, x) for x in np.transpose(line)]))
        if len(inside := dots[-1][((dots[-1] > 0) & (dots[-1] < picture.size)).all(1)]):
            middles[name] = inside[len(inside) // 2]
    labels(picture, {**spots, **middles}, lines=dots)


def draw_directions(picture, directions, corner, zoom, marked=True):
    """The lines along the model: green as marked, and longer in blue the way this camera sees the same direction."""
    with pen_over(picture) as pen:
        for ends, seen in directions.values():
            ends, seen = ((np.asarray(line) - corner) * zoom * SMOOTH for line in (ends, seen))
            pen.line([tuple(p) for p in seen + (seen - seen[::-1]) * 0.3], MISSING, 2 * SMOOTH)
            if marked:
                pen.line([tuple(p) for p in ends], SPOT, 3 * SMOOTH)


def view(camera):
    lens = f"field of view {camera.fov:g}°" if camera.fov else "no perspective"
    return f"Yaw {camera.yaw:g}°, elevation {camera.elevation:g}°, roll {camera.roll:g}°, {lens}"


def every_picture(args, parts, tool):
    """What the tool draws of each picture in the marks, one below the other."""
    if not args.marks:
        raise Unreadable("Pass --reference, or --marks with the pictures to match.")
    files, rows, said = [args.marks.parent / given["file"] for given in open_marks(args.marks, twice=True)["pictures"]], [], []
    if len(files) > 1 and (one := next((name for name in ("around", "lines", "box") if getattr(args, name, None)), None)):
        raise Unreadable(f"--{one} works on one picture at a time. " + ("Pass --reference to choose which picture." if len({f.resolve() for f in files}) == len(files) else
                         "One picture is listed for several views, so put the marks of the view you want in a marks file of its own."))
    known = {}  # how far the marks of each picture are off, which the others ask for too
    for number, (file, name) in enumerate(zip(files, picture_names(files))):
        try:
            sheet, words, _ = tool(argparse.Namespace(**{**vars(args), "reference": file, "number": number, "known": known}), parts)
        except Unreadable as e:
            if len(files) == 1:
                raise
            sheet, words = Image.new("RGB", (1, 1), PAPER), str(e)
        rows.append([(sheet, name if sheet.width > 1 else (f"{name}: {words}", TROUBLE))])
        for text in (f"{TRACED}\n", f" {MEASURE}"):  # once is enough
            if any(text in one for one in said):
                words = words.replace(text, "")
        said.append(f"{name}: {words.removeprefix(f'{args.out}: ')}")
    return (sheet, words, True) if len(files) == 1 else (page("Every picture", [], rows), f"{args.out}:\n" + "\n\n".join(said), True)


def from_lines(args, reference):
    """The angles and lens of a picture before there is a model."""
    if not args.marks:
        raise Unreadable('Pass a model, or pass --marks with lines under "directions" to find the camera before a model exists.')
    found = match(args, [], reference.size)
    zoom = TALL / max(reference.size)
    picture = on_paper(reference.resize([max(round(v * zoom), 1) for v in reference.size]))
    picture.info["views"] = shown(picture.size, (0, 0, zoom), None, reference.info["mirrored"])
    draw_directions(picture, found["directions"], (0, 0), zoom)
    name_all(picture, {}, {name: ends * zoom for name, (ends, _) in found["directions"].items()})
    sheet = page("Camera from direction lines", [found["fitted"], *((text, TROUBLE) for text in found["wrong"]), found["about"], view(found["camera"])], [[(picture, title(reference))]])
    return sheet, f"{args.out}: " + "\n".join([found["fitted"], *found["wrong"], found["about"], *found["more"]]), True


def with_close_ups(args, parts):
    """The sheet, and the marks to check up close on sheets of their own: beside all the rest they would be too small to see."""
    if args.marks and not (args.around or args.lines):  # else no mark is checked up close
        will_save(args, maybe=r"-marks(-\d+)?\.png")
    args.close = argparse.Namespace(tiles=[], trail={}, names={})  # what every picture adds to
    sheet, words, fine = reference_overlay(args, parts)
    sheets = [page("Marks up close", [LOOK], rows) for rows in in_rows(in_rows(args.close.tiles, 2 * ACROSS), DOWN)]
    names = ["-marks" + f"-{i}" * (i > 1) for i in range(1, len(sheets) + 1)]
    if again := placed_again(args, args.close.names, parts):
        words = f"{again}\n{words}"
    if sheets:
        words = f"{listed([args.out.with_stem(args.out.stem + name).name for name in names])}: {LOOK}\n{words}"
    return [("", sheet), *zip(names, sheets)], words, fine


def placed_again(args, names, parts):
    """What to say of marks that were placed again on this clay while the rest follow from an earlier file. This clay is in no later marks, so it gives
    their spots on that file, from where they follow too."""
    marks = open_marks(args.marks, twice=True) if names else {}
    if "model" not in marks or not any(isinstance(marks["points"][name][-1], str) for name in names):
        return ""
    again = {}
    places_of(args.marks, marks, list(names), every_part(args, parts), {}, again=again)
    spots = ", ".join(f'"{name}": [{", ".join(f"{v:.6g}" for v in np.round(at, 6) + 0.0)}]' for name, at in again.items())
    return f"Re-placed on this clay: {listed(again)}. To keep following later edits, put the matching spot on {short(marks['model'])} under \"points\": {spots}." if again else ""


def marks_up_close(args, parts, reference, found, marks, missed):
    """Add the marks to check, each in the picture and on the clay at one size. `missed` has how far the clay is from those that it misses, the worst first."""
    trail, parts = args.close.trail, every_part(args, parts)
    if "model" in marks and (new := [name for name in found.marks if name not in trail]):
        places_of(args.marks, marks, new, parts, {}, trail)
    worst, changed = close_ups.chosen(found.marks, dict(zip(found.marks, found.places)), list(missed), trail)
    said = {name: f"clay, misses by {missed[name][0]} mm" for name in worst} | dict.fromkeys(changed, "clay, reshaped here")
    for name, how in said.items():
        area = close_ups.area(name, found.marks)
        crop = (*area[:2], CLOSE_UP / (area[2] - area[0]))
        photo, model = window(reference, area, (CLOSE_UP, CLOSE_UP)), draw(parts, found.camera, reference.size, (*crop, CLOSE_UP, CLOSE_UP))
        photo.info["views"] = shown(photo.size, crop, None, reference.info["mirrored"])
        for picture, spot, text in zip((photo, model), found.marks[name], (f"{name}, {args.reference.name}", how)):
            picture = on_paper(picture)
            mark(picture, (spot - area[:2])[None] * crop[2], SPOT)
            args.close.tiles.append((picture, cut_short(text, CLOSE_UP)))


def cut_short(text, wide):
    """A caption that is no wider than its picture."""
    kind, long = font(14, text), len(text)
    while long and kind.getlength(text[:long] + "…" * (long < len(text))) > wide:
        long -= 1
    return text[:long] + "…" * (long < len(text))


def reference_overlay(args, parts):
    if not args.reference:
        return every_picture(args, parts, reference_overlay)
    (reference, args), marks = load_reference(args), marks_of(args) if args.marks else ({}, {})
    on_picture = traced_on(marks[1])
    lines = read_lines(args.lines) if args.lines else read_lines(args.marks, on_picture) if on_picture else {}
    if wide := reference.info["mirrored"]:
        lines = {name: (wide, 0) + line * (-1, 1) for name, line in lines.items()}
    if not parts:
        return from_lines(args, reference)
    found = line_up(args, parts, reference)
    camera, area, cut, cut_out = found.camera, found.area, found.cut, found.known is not None
    (told, drawn), apart, (missed, strips) = ([], {}), [], ([], [])
    if on_picture and not args.lines and found.marks:
        missed, strips = compare_traced(args, *marks, parts, found, reference.size, reference.info["mirrored"])
    if len(found.marks) > 2:
        moves = measured(found, reference.size, marks[1].get("off"))
        if getattr(args, "known", None) is not None:
            args.known[args.number] = moves
        others = measured_too(args, parts, *marks)
        apart, check = say_distances(moves, named_pairs(marks[0]), others)
        told, drawn = say_moves(moves, others, check)
        if getattr(args, "close", None) is not None and not args.around and not args.lines:
            marks_up_close(args, parts, reference, found, marks[0], drawn)
    said = [found.fitted.replace(found.largest, "").strip() if told else found.fitted, found.sizes]
    if cut.any():
        lost = "" if args.box else " and ".join(np.array(["width", "height"])[cut.reshape(2, 2).any(0)])
        said.append(f"Subject is cut off at the {edges(cut)}" + (f", so its {lost} cannot be compared." if lost else "."))
    photo, model, here, there = compare(parts, camera, reference, args.box, area, found.known)
    notes = [" ".join(filter(None, said)), *((text, TROUBLE) for text in found.wrong), *filter(None, [found.about])]
    if cut_out:
        off = f"{(here ^ there).sum() / max(there.sum(), 1):.1%} of the {'visible subject' if cut.any() else 'subject'}"
        notes.append(f"Red extends past the reference; blue falls short. Total difference: {off}.")
    if around := args.around or found.around:
        area, close = close_area(around, reference)
        photo, model, here, there = compare(parts, camera, reference, args.box, area, found.known)
        notes.append(close if found.around else f"{close} Fit and error apply to the whole model.")

    pictures, zoom = [on_paper(photo), on_paper(model), stacked(photo, here, there, cut_out)], TALL / max(area[2] - area[0], area[3] - area[1])
    if lines:
        lines = {name: (line - area[:2]) * zoom for name, line in lines.items()}
        _, outside = (draw_lines(picture, lines) for picture in pictures[:2])
        notes.append(TRACED + f" Outside this area: {', '.join(outside)}." * bool(outside))
        draw_misses(pictures[2], strips, area[:2], zoom)
    if args.spot:
        want, places = np.split(np.array(args.spot), [2], 1)
        for picture, spots in zip(pictures, (want, camera.project(places, reference.size)[:, :2], want)):
            for spot in (spots - area[:2]) * zoom:
                mark(picture, spot[None], SPOT)
    if "model" in marks[0]:
        if getattr(args, "close", None):
            args.close.names |= dict.fromkeys(found.marks)
        notes.append(f"The marks follow from {short(marks[0]['model'])}.")
    marks = {name: (spots - area[:2]) * zoom for name, spots in found.marks.items()}
    marks = {name: spots for name, spots in marks.items() if (spots > 0).all() and (spots < pictures[0].size).all()}
    for i, picture in enumerate(pictures[:2]):
        draw_directions(picture, found.directions, area[:2], zoom, marked=i == 0)
    for i, picture in enumerate(pictures):
        for spots in marks.values():
            mark(picture, spots if i == 2 else spots[i:i + 1], SPOT)
        if i < 2:
            along = {name: (ends - area[:2]) * zoom for name, (ends, _) in found.directions.items() if i == 0}
            name_all(picture, {name: spots[i] for name, spots in marks.items()}, {**along, **lines})
    names = [title(reference), "Model", "Model over reference" + " (traced line misses in mm)" * bool(strips)]
    if drawn := {name: how for name, how in drawn.items() if name in marks}:
        area = around and area or close_to(list(found.marks.values()))
        photo, _, here, there = compare(parts, camera, reference, args.box, area, found.known)
        pictures.append(stacked(photo, here, there, cut_out))
        names.append("Moves in millimeters: clay to marks" + " (hollow: less sure)" * any(not sure for _, sure in drawn.values()))
        spots = {name: (found.marks[name] - area[:2]) * TALL / max(area[2] - area[0], area[3] - area[1]) for name in drawn}
        draw_moves(pictures[-1], spots, drawn)
        labels(pictures[-1], {f"{name} {long}": spots[name][0] for name, (long, _) in drawn.items()}, lines=[np.linspace(*ends, 9) for ends in spots.values()])
    said = [note if isinstance(note, str) else note[0] for note in notes] + apart + missed + told
    sheet = page("Reference overlay", [*notes, view(camera)], in_rows(list(zip(pictures, names)), 3 if 3 * pictures[0].width <= WIDE else 2))
    return sheet, f"{args.out}: " + ("\n".join([*said, *found.more]) if args.marks else " ".join(said)), True


if __name__ == "__main__":
    ap = command(__doc__, models="*")
    line_up_options(ap, several=True)
    ap.add_argument("--lines", type=Path, metavar="LINES.json", help="inner lines traced on the reference (pixels) to draw over the clay from the same camera, instead of what is traced in the marks file")
    run(with_close_ups, ap)
