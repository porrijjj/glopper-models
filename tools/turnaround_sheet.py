"""Draw a model from all around, above and below, at one scale, or beside earlier versions in the same frame.

glopper tool turnaround-sheet MODEL.glb --out turn.png [--angle YAW ELEVATION]
glopper tool turnaround-sheet MODEL.glb --around 0.1 0.45 0.2 0.25 --out elbow.png [--angle 40 10 --angle 130 15]
glopper tool turnaround-sheet ROUND-3.glb --earlier ROUND-1.glb --earlier ROUND-2.glb --out rounds.png [--angle 40 10]
glopper tool turnaround-sheet MODEL.glb --marks marks.json --out beside.png [--earlier BLOCKOUT.glb] [--around 0.1 0.45 0.2 0.25]
glopper tool turnaround-sheet MODEL.glb --around 0 1.6 0 0.36 --distance 0.7 --out close.png [--earlier CLAY.glb]

Yaw 0 is front, 90 is the model's own left, and elevation 90 looks straight down.
With --earlier, every view puts all versions side by side from one camera at one scale, oldest first and current last
(repeat --earlier per version; several files after one --earlier are parts of that version).
--angle with --around or --earlier draws only those angles at double size; --marks draws each picture's angle plus any
--angle at double size. With --marks, or --around with --angle, each view is drawn twice (lit from left and right), since
one light can hide or flip a form (a form under one light is still there); --around alone draws the 16 small views once.
Red is a face seen from behind. Two-sided open surfaces show plain backs, though a face turned against the rest stays red.
--triangles draws the triangles of a game mesh over the surface.
--distance METERS shows the model as a player sees it: in perspective, at its true size on a screen 1080 pixels high with a
30° field of view, lit from left and right (look at the sheet at full size). Without --angle it draws front and back, each
slightly turned and from slightly above; measured to --around or else the middle of the model. Small pictures are enlarged by
whole pixels with no detail added, and anything larger than the screen is cut off at the sides. Works with --earlier and
--triangles, not --marks or --ruler.
Hollows and places beside other parts are darkened on the model by how much light nearby clay blocks (keeping about a third
of brightness at the deepest spots so shape still shows): deep openings read clearly darker than shallow ones of the same
width. Look at nostrils from below to see their shape (from the front they are dark as in real light; from the side, dark at
the back and lighter toward the front end than in real light). Use a close-up (--around) for very small holes, which can be
too small to measure on a whole model. On large triangles this can look like bad shading; add --no-hollows to turn all of it
off and inspect the mesh's own saved shading.
If another part covers the one you want to see, name yours with --only.

Reference pictures beside the clay (--marks):

  Every picture in the marks file showing the spot appears once beside clay from the same angle, place and size (same file
  as glopper tool reference-overlay). For a new picture, mark 2+ far-apart shared points (e.g. eye corner and nose tip, or
  two machine corners; a chin has no firm side point) with pixels for both and "angle": [yaw, elevation]:

    {"points": {"eye corner": [448, 190, "turn.png"], "nose tip": [412, 233, "turn.png"]},
     "pictures": [{"file": "front.jpg", "angle": [0, 10], "points": {"eye corner": [576, 97], "nose tip": [541, 148]}},
                  {"file": "side.jpg", "angle": [90, 0], "points": {"eye corner": [310, 180], "nose tip": [232, 240]}}]}

  With 8+ points, "angle" only starts the camera search (optional), finding roll and perspective too (no --ruler). Fewer
  points keep the given angle without perspective; a bad angle often warns in red (mostly with 3+ points), but not always,
  so check how both turn and adjust. A 3rd number turns clay clockwise for a tilt; 4 numbers [yaw, elevation, roll, lens]
  lock the camera.
  List a multi-view picture once per view. The sheet frames the marked area (up to the whole model); add --around to reframe
  and --angle for extra views. With --around, pictures hiding the spot are skipped and named (if none sees it, the sheet
  warns and shows only clay). 4 to 6 pictures keep the sheet readable. If a spot looks off, glopper tool reference-overlay
  rings every mark; re-mark after large edits.
  Photos of other animals or designs work too: marks set only place, size and angle, so a difference is no fault alone—look
  for what all photos share.
"""
import hold_back  # noqa: F401, before NumPy

from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from camera import NotHere, between, every_part, open_marks, picture_names, side
from cross_sections import colors
from model import Unreadable, bounds, listed, read, told_apart
from picture import LIGHT, OTHER_LIGHT, PAPER, TROUBLE, USUAL, WIDE, Camera, afar, angle, close, close_up, closeness, command, distance, draw_all, enlarged, frame, from_afar, in_rows, legend, length, on_paper, packed, page, pixels_deep, ruler, run, solid
from picture import shown as views_of
from reference_overlay import load_marked, place, title, window

LEVEL = [(yaw, 0) for yaw in range(0, 360, 45)]
RAISED = [(yaw, 30) for yaw in range(45, 360, 90)]
LARGE = 694  # pixels
SQUARE = 90  # pixels, for looking whether a picture sees a place
WAYS = [(0, 0), (90, 0), (180, 0), (270, 0), (0, 90), (0, -90)]
SPOT = 0.1  # of the height of a close-up: the clay this near to its place counts as it
SHOWS = 0.002  # of that clay: a picture that sees less of it is left out. In the trials those that see it show 0.004 or more, and the others nothing
NEARLY = 0.2  # degrees: an --angle this near to that of a picture is the same view, as captions are rounded
NEAR = 5  # degrees, for an --angle written in the marks too, from which the camera for 8 or more points can move a little
ENDS = [(0, 90), (0, -90), (45, -30), (225, -30)]
OUTLINES = LEVEL[:4] + RAISED  # opposite level views have the same outline, mirrored


def read_earlier(name, files, only):
    try:
        return read(files, only)
    except Unreadable as e:
        raise Unreadable(f"{name}: {e}") from None  # its files often have the same names as the current ones


def seen_near(parts, camera, size, point, tall):
    """How far from this place the clay is that a camera sees around it, for every pixel of a small square."""
    x, y, close = camera.project(point[None], size)[0]
    half = tall / 2 / camera.height * size[1] * (close if camera.fov else 1)
    area = x - half, y - half, x + half, y + half
    deep = closeness(parts, camera, size, area, (SQUARE, SQUARE)) / pixels_deep(camera, size, SQUARE / (2 * half))
    down, across = np.nonzero(np.isfinite(deep))
    places = [camera.place((area[0] + (i + 0.5) * 2 * half / SQUARE, area[1] + (j + 0.5) * 2 * half / SQUARE), deep[j, i], size) for j, i in zip(down, across)]
    return np.linalg.norm(np.array(places).reshape(-1, 3) - point, axis=1)


def that_see(parts, cameras, point, tall):
    """Which of these cameras, each with the size of its picture, see the clay at this place. Seen at a flat angle, or with a part of it free, is enough."""
    point = np.array(point, float)
    seen = [seen_near(parts, camera, size, point, tall) for camera, size in cameras]
    around = [seen_near(parts, Camera(*way, tuple(point), tall), (SQUARE, SQUARE), point, tall) for way in WAYS]
    far = SPOT * tall + min((some.min() for some in [*seen, *around] if len(some)), default=0)  # a place inside the clay means the outside nearest to it
    return [(some < far).sum() > SHOWS * np.pi * (far / tall * SQUARE) ** 2 for some in seen]


def around_all(parts, found, point):
    """How tall a frame around this place has to be for the whole model and every mark, from the camera of each picture."""
    points, most = np.concatenate([p.points[np.unique(p.faces)] for p in parts]), 0
    for _, picture, seen in found:
        camera, size = seen["camera"], picture.size
        middle, spots = camera.project(np.array([point]), size)[0], camera.project(points, size, clay=True)[:, :2]
        spots = np.concatenate([spots[np.isfinite(spots[:, 0])], [want for want, _ in seen["marks"].values()]])
        most = max(most, 2 * np.abs(spots - middle[:2]).max() * camera.height / size[1] / (middle[2] if camera.fov else 1))
    return 1.08 * most


def beside(args, parts, versions):
    """The pictures in the marks that show the place, and for each the camera that its marks give, the size of the whole picture, the piece of it to
    draw and a caption. Then the place, height and words of this close-up, what to say about the marks, and which of the angles asked for these pictures
    already have clay from. `versions` has the parts of every version drawn."""
    already = {}
    whole, marks, found, shown, shots, notes = every_part(args, parts), open_marks(args.marks, twice=True), [], [], [], []
    files = [args.marks.parent / given["file"] for given in marks["pictures"]]
    for file, name, given in zip(files, picture_names(files), marks["pictures"]):
        try:
            picture = load_marked(file, given)
            seen = place(args, whole, picture.size, marks, given)
            if not len(seen["places"]):
                raise Unreadable("Direction lines do not say where the model sits. Add two or more points.")
        except NotHere as e:
            notes.append((str(e), TROUBLE))
            continue
        except Unreadable as e:
            raise Unreadable(str(e) if file.name in str(e) else f"{file.name}: {e}") from None
        found.append((name, picture, seen | {"angle": tuple(given.get("angle", ()))[:2]}))
    if not found:
        raise Unreadable(notes[0][0])
    places = np.concatenate([seen["places"] for *_, seen in found])
    middle, tall = (places.min(0) + places.max(0)) / 2, 1.6 * np.ptp(places, 0).max()  # with room, as marks often cover only a face
    if not args.around and (most := around_all(versions, found, center := np.mean(bounds(versions), 0))) < tall:  # they cover all of it
        middle, tall = center, most
    point, tall, words = close(parts, args.around or [*middle, tall])
    hidden, free = [], that_see(parts, [(seen["camera"], picture.size) for _, picture, seen in found], point, tall) if args.around else [True] * len(found)
    for (name, picture, seen), shows in zip(found, free):
        camera, size = seen["camera"], picture.size
        x, y, near = camera.project(np.array([point]), size)[0]
        high = tall / camera.height * size[1] * (near if camera.fov else 1)  # in the picture's pixels
        if not (shows and 0 <= x < size[0] and 0 <= y < size[1] and 1 <= high <= 4 * max(size)):
            hidden.append(name)
            continue
        notes += [f"{name}: {seen['fitted']}", *((f"{name}: {text}", TROUBLE) for text in seen["wrong"])]
        for way in map(tuple, args.angle):
            if between(camera, Camera(*way), np.array(point)) < (NEAR if way == seen["angle"] else NEARLY):
                already.setdefault(way, name)
        left, top, label = x - high / 2, y - high / 2, Camera(*side(camera, np.array(point))).label
        piece = window(picture, (left, top, left + high, top + high), (LARGE, LARGE))
        piece.info["views"] = views_of(piece.size, (left, top, LARGE / high), None, picture.info["mirrored"])
        shown.append((on_paper(piece), f"{name}{title(picture).removeprefix('Reference')}  {label}"))
        shots.append((camera, size, (left, top, LARGE / high, LARGE, LARGE), label) if camera.fov else (replace(camera, center=point, height=tall), (LARGE, LARGE), None, label))
    if hidden and shown:
        notes.append(f"Left out (spot hidden or outside the picture): {listed(hidden)}.")
    elif not shown:
        notes.append(("No picture in the marks shows this spot, so only the clay is shown.", TROUBLE))
    if already:
        notes.append(f"Drawn once, beside the picture from the same angle: {listed([f'{angle(*way)} ({name})' for way, name in already.items()])}.")
    return shown, shots, point, tall, words, notes, already


def turnaround_sheet(args, parts):
    if args.distance is not None and (args.marks or args.ruler):
        raise Unreadable("--distance draws in perspective from a camera of its own, where a ruler does not hold. Leave out --marks and --ruler.")
    names, versions = [""], [parts]
    if args.earlier:
        names = told_apart([*args.earlier, args.models])
        versions = [*(read_earlier(n, files, args.only) for n, files in zip(names, args.earlier)), parts]
        parts = sum(versions, [])
    pictures, shots, point, tall, words, about, already = beside(args, versions[-1], parts) if args.marks else ([], [], None, None, "", [], {})
    more = [tuple(a) for a in args.angle if tuple(a) not in already]
    large = pictures or more and (args.around or args.earlier)
    views = more if large else [*more, *LEVEL, *RAISED, *ENDS]
    seen_from, times = "", 1
    if args.distance is not None:
        large, views = True, more or USUAL
        cameras, size, times = from_afar(versions, views, args.distance, args.around)
        tall, words, seen_from = cameras[0].height, close(parts, args.around)[2] if args.around else "", afar(args.distance, times)
    elif args.around or pictures:
        point, tall, words = (point, tall, words) if pictures else close(parts, args.around)
        cameras, size = [Camera(*v, point, tall) for v in views], (LARGE, LARGE) if large else (340, 340)
    else:
        cameras, size = frame(parts, views, LARGE if large else 340)
        tall = cameras[0].height
    shots += [(c, size, None, c.label + seen_from) for c in cameras]
    paint = [None] * len(versions)
    if args.colors:
        if args.earlier:  # a part keeps its color in every version, wherever each file has it
            for p in parts:
                p.group = 0, p.group[1]
        groups = list(dict.fromkeys(p.group for p in parts))
        shown = dict(zip(groups, colors(len(groups))))
        paint = [[shown[p.group] for p in version] for version in versions]
    looks = [(LIGHT, None), (OTHER_LIGHT, None)][:2 if large and point or seen_from else 1]
    drawn = in_rows(draw_all([(version, c, whole, looks, crop, tint, args.triangles, not args.no_hollows) for c, whole, crop, _ in shots for version, tint in zip(versions, paint)]), len(names))
    tiles = [(ruler(on_paper(seen[i]), c) if args.ruler and not c.fov else enlarged(on_paper(seen[i]), times), f"{n}  {label}{', lit from the right' * i}".strip())
             for (c, *_, label), row in zip(shots, drawn) for i in range(len(looks)) for n, seen in zip(names, row)]
    if pictures:  # both lights in one row, or below each other where that keeps the sheet from getting too wide
        one = not args.earlier or max(1 + 2 * len(names), len(shots)) <= max(1 + len(names), 2 * len(shots))
        rows = in_rows(tiles, len(names) * (2 if one else 1))
    elif seen_from:
        rows = packed(in_rows(tiles, len(names)), max(WIDE, 2 * size[0] * times + 14))
    elif args.earlier:
        rows = in_rows(tiles, len(names) * (1 if large else max(1, 8 // len(names))))
    elif large:
        rows = in_rows(tiles, 2)
    else:
        half = size[0] // 2 - 7, round(size[1] * (size[0] // 2 - 7) / size[0])
        outlines = [(solid(drawn[views.index(v)][0][0]).resize(half), angle(*v)) for v in OUTLINES]
        rows = [*in_rows(tiles[:len(more)], 4), *in_rows(tiles[len(more):], 4), outlines]
    notes = [f"{words}One scale. Each frame is {length(tall)} tall{' in its middle' * bool(seen_from)}.{' Look at this sheet at its full size.' * bool(seen_from)} Red marks flipped faces.{' Thin lines are the sides of the triangles.' * args.triangles}{' Hollows are not darkened.' * args.no_hollows}", *about]
    if pictures:  # each once, in the first of its rows
        each, blank = len(rows) // len(shots), (Image.new("RGB", (LARGE, LARGE), PAPER), "")
        places = {i * each: picture for i, picture in enumerate(pictures)}
        rows = [[places.get(i, blank), *row] for i, row in enumerate(rows)]
    if args.colors:
        rows.insert(0, [(legend([name for _, name in groups], shown.values()), "Colors")])
    sheet = page("Turnaround sheet", notes, rows)
    of = f" of {len(names)} versions" if args.earlier else ""
    of += f" beside {len(pictures)} {'picture' if len(pictures) == 1 else 'pictures'}" if pictures else ""
    said = [note if isinstance(note, str) else note[0] for note in about]
    return sheet, "\n".join([f"{args.out}: {len(shots)} {'view' if len(shots) == 1 else 'views'}{of}{', lit from the left and from the right' * (len(looks) > 1)}, each {length(tall)} tall{seen_from}", *said]), True


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--earlier", type=Path, nargs="+", action="append", default=[], metavar="MODEL.glb",
                    help="one earlier version, drawn beside the current one in the same frame (repeat --earlier once per version, oldest first; several files after one --earlier are parts of that one version, not separate versions)")
    ap.add_argument("--angle", type=float, nargs=2, action="append", default=[], metavar=("YAW", "ELEVATION"),
                    help="add a custom view at the top (repeat for several views); with --around or --earlier, draw only the named views at double size; with --marks, add extra clay angles beside the pictures' own (with --around or --marks, each view is drawn lit from the left and from the right)")
    ap.add_argument("--colors", action="store_true", help="give each part its own color, so you can see what pokes through what. With several files, each file is one part")
    ap.add_argument("--triangles", action="store_true", help="draw the sides of every triangle over the surface, to see where they are spent. Where they are too close to tell apart, add --around")
    ap.add_argument("--no-hollows", action="store_true", help="do not darken hollows and places beside other parts, to inspect the shading of the mesh itself")
    close_up(ap)
    distance(ap)
    ap.add_argument("--marks", type=Path, metavar="MARKS.json", help="show every reference picture in this marks file beside clay seen from its angle, at the same place and size")
    run(turnaround_sheet, ap)
