"""Which stretches of a model's outline were never compared with a reference picture. The part of decide.py that reads marks files and lays their traced
outlines over the model. It says what was compared, never how well it matches."""
import json
import posixpath
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from build_clay import opened
from camera import find_camera, open_marks, places_of, read_pair, read_point
from model import Unreadable, bounds, listed, on_face, unit
from picture import TROUBLE, Camera, in_rows, page, save_sheet, seen, upright, write_file
from traced import even

ACROSS = 600      # pixels, the square view the outline is taken from
STEP = 3          # pixels between the places looked at along it
PIECE = 0.02      # of the whole silhouette: a loose piece or a hole smaller than this is left out
# All of these are shares of the size of the outline, corner to corner, unless said otherwise. The trials in the task set them.
ON_CLAY = 0.01    # how far from the clay a point marked on the model can be
BESIDE = 0.04     # a traced line this near was compared with the outline
ALONG = 0.6       # how much their directions have to agree, 1 for the same way
MISPLACED = 0.08  # the marked points miss by more than this on average: they do not belong together
LONGEST, ALL = 0.035, 0.10  # of the length of the outline: the longest stretch without a line, and all of them together
EXCUSED = 0.2     # of the length of the outline: more than this cannot be called unseen
NEARBY = 30       # degrees between two pictures that can share an outline
ON_EDGE, MANY = 0.45, 30  # of a traced outline: less of it on edges of the picture is no tracing, once it is long enough for this many windows
ONE_LINE, SOME = 0.2, 5  # the same for each line alone, once it is long enough for this many windows
STRAY = 0.2       # of the marked points of a picture: this many can lie beside the clay, such as one on the ground, and are left out
FEWEST = 4        # marked points that place a picture
ENOUGH = 8        # marked points that also tell which side it shows
PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
SIDES = {"front": "the front or back", "side": "a side"}


@dataclass
class Traced:
    """One marked picture: its named points on the model and in pixels, its outlines in pixels, and where it was taken from. One from behind or from the
    right is turned around, to be laid on the outline from the front or the left."""
    name: str
    points: dict
    pixels: np.ndarray
    lines: list
    yaw: float
    elevation: float
    unseen: list
    drawing: Image.Image
    source: str = ""

    @property
    def side(self):
        return "front" if self.yaw <= 45 else "side"

    @property
    def length(self):
        """Of its lines, in lengths of the area that its points cover."""
        return sum(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() for line in self.lines) / max(np.linalg.norm(np.ptp(self.pixels, 0)), 1e-9)


# The outline of the model

def pieces_of(mask, least):
    """The connected pieces of a mask, one mask each, that have at least this many pixels."""
    left = [row.tolist() for row in np.pad(mask, 1)]
    found = []
    for r, c in np.argwhere(mask) + 1:
        if not left[r][c]:
            continue
        left[r][c], piece = False, [(r, c)]
        for y, x in piece:
            for at in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if left[at[0]][at[1]]:
                    left[at[0]][at[1]] = False
                    piece.append(at)
        if len(piece) >= least:
            alone = np.zeros(mask.shape, bool)
            alone[tuple(np.transpose(piece) - 1)] = True
            found.append(alone)
    return found


AROUND = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]


def border(mask):
    """The pixels along the outer edge of one piece, in order."""
    m = np.pad(mask, 1)
    start = at = tuple(np.argwhere(m)[0])
    back, ring = 6, [start]
    for _ in range(4 * m.size):
        turn = next((k for k in range(1, 9) if m[at[0] + AROUND[(back + k) % 8][0], at[1] + AROUND[(back + k) % 8][1]]), None)
        if turn is None:
            break
        (a, b), (c, d) = AROUND[(back + turn) % 8], AROUND[(back + turn - 1) % 8]
        before, at = (at[0] + c, at[1] + d), (at[0] + a, at[1] + b)
        back = AROUND.index((before[0] - at[0], before[1] - at[1]))
        if at == start:
            break
        ring.append(at)
    return np.array(ring)[:, ::-1] - 0.5


def smooth(loop, reach=4):
    wide = np.ones(2 * reach + 1) / (2 * reach + 1)
    return np.stack([np.convolve(np.r_[x[-reach:], x, x[:reach]], wide, "valid") for x in loop.T], 1)


def outline_from(parts, yaw, elevation):
    """The camera, the silhouette, and its outlines as closed loops of evenly spaced places: every large piece, and every large hole in it."""
    lo, hi = bounds(parts)
    camera = Camera(yaw, elevation, tuple((lo + hi) / 2))
    flat = (np.concatenate([part.points for part in parts]) - camera.center) @ camera.axes()[:, :2]
    middle = camera.center + camera.axes()[:, :2] @ ((flat.max(0) + flat.min(0)) / 2)
    camera = Camera(yaw, elevation, tuple(middle), np.ptp(flat, 0).max() * 1.12)
    size = (ACROSS, ACROSS)
    solid = np.isfinite(seen(parts, camera, size, (0, 0), 1, size)[0].reshape(size))
    least = PIECE * solid.sum()
    holes = [hole for hole in pieces_of(~solid, least) if not hole[0].any()]
    loops = []
    for piece in [*pieces_of(solid, least), *holes]:
        loop = smooth(border(piece))
        loop = np.r_[loop, loop[:1]]
        loops.append(even(loop, max(round(np.linalg.norm(np.diff(loop, axis=0), axis=1).sum() / STEP), 8) + 1)[:-1])
    return camera, solid, loops


# Laying the picture on it

def fitted(points, onto):
    """Moves, turns and sizes a picture so that its points come as near as they can to these places."""
    a, b = (points - points.mean(0)) @ [1, 1j], (onto - onto.mean(0)) @ [1, 1j]
    turn = np.vdot(a, b) / max(np.vdot(a, a).real, 1e-12)

    def lay(at):
        there = (at - points.mean(0)) @ [1, 1j] * turn
        return np.stack([there.real, there.imag], 1) + onto.mean(0)
    return lay, abs(turn)


def bent(points, onto, size):
    """Bends the picture so that its points land on these places, as another pose or another animal needs."""
    def pull(at):
        far = np.linalg.norm(at[:, None] - points[None], axis=2) / size
        return far ** 2 * np.log(np.maximum(far, 1e-12))
    flat = np.c_[np.ones(len(points)), points / size]
    grid = np.block([[pull(points) + 1e-3 * np.eye(len(points)), flat], [flat.T, np.zeros((3, 3))]])
    much = np.linalg.lstsq(grid, np.r_[onto - points, np.zeros((3, 2))], rcond=None)[0]
    return lambda at: at + np.c_[pull(at), np.ones(len(at)), at / size] @ much


def beside(loops, lines, near):
    """Which places of the outline have a line of their own: the nearest one that runs the same way, which leads back to about the same place. So the
    top of a nose does not stand in for the chin under it."""
    places, number = np.concatenate(loops), np.repeat(np.arange(len(loops)), [len(loop) for loop in loops])
    ways = np.concatenate([unit(np.roll(loop, -1, 0) - np.roll(loop, 1, 0)) for loop in loops])
    line, along = np.concatenate(lines), np.concatenate([unit(np.gradient(one, axis=0)) for one in lines])
    far = np.linalg.norm(places[:, None] - line[None], axis=2)
    far[np.abs(ways @ along.T) < ALONG] = np.inf
    nearest = far.argmin(1)
    back = far.argmin(0)[nearest]
    apart = np.abs(back - np.arange(len(places)))
    apart = np.minimum(apart, np.array([len(loop) for loop in loops])[number] - apart) * STEP
    return (far[np.arange(len(places)), nearest] < near) & (number[back] == number) & (apart < near)


def stretches(fine):
    """The start and length of every stretch of a loop that is not fine."""
    if fine.all():
        return []
    if not fine.any():
        return [(0, len(fine))]
    first = int(fine.argmax())
    ends = np.flatnonzero(np.diff(np.r_[1, np.roll(fine, -first).astype(int), 1]))
    return [(int(a + first) % len(fine), int(b - a)) for a, b in zip(ends[::2], ends[1::2])]


# Whether the lines were traced

def on_edges(colors, line, size):
    """How much of a line runs along the clearest edge near it, looked at in short windows. A line drawn anywhere finds about a quarter by chance."""
    near, reach, window = max(round(0.006 * size), 2), int(np.ceil(0.03 * size)), 12
    long = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
    line = even(line, max(int(long / max(0.035 * size / window, 0.5)), window + 1))
    along = unit(np.gradient(line, axis=0))
    off = np.arange(-reach, reach + 1)
    at = line[:, None] + off[None, :, None] * np.stack([-along[:, 1], along[:, 0]], 1)[:, None]
    x, y = at[..., 0].clip(0, colors.shape[1] - 1.01), at[..., 1].clip(0, colors.shape[0] - 1.01)
    i, j = x.astype(int), y.astype(int)
    a, b = (x - i)[..., None], (y - j)[..., None]
    ahead = colors[j, i] * (1 - a) * (1 - b) + colors[j, i + 1] * a * (1 - b) + colors[j + 1, i] * (1 - a) * b + colors[j + 1, i + 1] * a * b
    sums = np.cumsum(np.pad(ahead, ((0, 0), (1, 0), (0, 0))), 1)
    middle = np.arange(near, 2 * reach + 1 - near)
    change = (sums[:, middle + near] - 2 * sums[:, middle] + sums[:, middle - near]) / near
    found = [np.linalg.norm(change[k:k + window].mean(0), axis=1) for k in range(0, len(line) - window + 1, window // 2)]
    return np.array([one.max() > 0 and abs(off[middle[one.argmax()]]) <= near + 1 for one in found])


# Reading the marks

def moved_to(value, find):
    """The marks with every sheet they were read off where it lies now."""
    if isinstance(value, dict):
        return {key: moved_to(one, find) for key, one in value.items()}
    if not isinstance(value, list):
        return value
    if len(value) == 3 and isinstance(value[2], str):
        return [*value[:2], find(value[2])]
    return [moved_to(one, find) for one in value]


def files_of(step):
    return {one["name"]: Path(one["path"]) for one in [*step.get("files", ()), *step.get("supporting", ())] if one.get("path")}


def named(file, beside, files):
    """The one of these files that a marks file means: at that place seen from the marks file, or else the only one with that name."""
    place = posixpath.normpath(posixpath.join(posixpath.dirname(beside), file.replace("\\", "/")))
    if place in files:
        return files[place]
    same = [path for name, path in files.items() if posixpath.basename(name) == posixpath.basename(place)]
    return same[0] if len(same) == 1 else None


def read_marks(name, path, attached, pictures, here):
    """One marks file, with its pictures and sheets where they lie now. None for a JSON file that has no marks."""
    marks = opened(path)
    if not isinstance(marks, dict) or not isinstance(marks.get("pictures"), list):
        return None

    def sheet(file):
        if (found := named(file, name, attached)) is None:
            names = listed([Path(one["file"]).name for one in marks["pictures"]])
            raise Unreadable(f"The outline for {names} was marked on {file}. Attach that file too, with --supporting.")
        return str(found)
    for given in marks["pictures"]:
        if not isinstance(given, dict) or not isinstance(given.get("file"), str):
            raise Unreadable('Every entry in "pictures" needs a "file" pointing to an approved Reference picture.')
        if (picture := named(given["file"], name, pictures)) is None:
            raise Unreadable(f"{given['file']} is not among the approved Reference files. Mark the approved picture itself, not a copy or a crop.")
        given["file"] = str(picture)
    for key in ("model", "base"):
        if isinstance(marks.get(key), str):
            marks[key] = sheet(marks[key])
    write_file(here, json.dumps(moved_to(marks, sheet)).encode())
    return open_marks(here, twice=True)


def marks_files(asked):
    """Every attached marks file that can be read, what they say no picture shows, and what is wrong with the others."""
    pictures = {name: path for step in asked.get("below", ()) if step["stage"] == "reference" for name, path in files_of(step).items() if path.suffix.lower() in PICTURES}
    attached = files_of(asked)
    found, unseen, wrong = [], {}, []
    for name, path in attached.items():
        if path.suffix.lower() != ".json":
            continue
        here = Path(f"marks-{len(found) + 1}.json").resolve()
        try:
            marks = read_marks(name, path, attached, pictures, here)
        except Unreadable as e:
            wrong.append((name, str(e).replace(here.name, "the marks file")))
            continue
        if marks:
            unseen |= marks.get("unseen", {})
            found.append((name, here, marks))
    def source(name):
        return f"{name}: " if len(found) + len(wrong) > 1 else ""
    faults = [source(name) + fault for name, fault in wrong]
    if not found:
        raise Unreadable(" ".join(faults) or "No marks file found. Attach the marks file with outlines traced on the approved reference pictures using --supporting.")
    return [(source(name), path, marks) for name, path, marks in found], unseen, faults


def lines_of(given, colors, alpha, path):
    """The outlines of a picture in pixels. One on a transparent background has its own."""
    outline = given.get("outline") or []
    if outline and not (isinstance(outline[0], list) and (not outline[0] or isinstance(outline[0][0], list))):
        outline = [outline]
    if not outline and alpha is not None and (alpha < 128).any():
        solid = alpha >= 128
        loops = [border(piece) for piece in pieces_of(solid, PIECE * solid.sum())] + [border(hole) for hole in pieces_of(~solid, PIECE * solid.sum()) if not (hole[0].any() or hole[-1].any() or hole[:, 0].any() or hole[:, -1].any())]
        return [np.r_[loop, loop[:1]] for loop in loops], True
    name = Path(given["file"]).name
    lines = [np.array([read_point(f"{name}: outline", at, path.parent) for at in line]) for line in outline]
    return [line[np.r_[True, np.any(np.diff(line, axis=0), axis=1)]] if len(line) else line for line in lines], False


def over_photo(colors, lines, tall=900):
    """The picture with what was traced on it, near the traced area."""
    every = np.concatenate(lines)
    room = 0.05 * np.linalg.norm(np.ptp(every, 0))
    left, top = np.maximum(every.min(0) - room, 0).astype(int)
    right, bottom = np.minimum(every.max(0) + room, colors.shape[1::-1]).astype(int)
    zoom = tall / max(bottom - top, right - left)
    picture = Image.fromarray(colors[top:bottom, left:right].astype(np.uint8))
    picture = picture.resize((max(round(picture.width * zoom), 1), max(round(picture.height * zoom), 1)))
    for line in lines:
        ImageDraw.Draw(picture).line([tuple(p) for p in (line - (left, top)) * zoom], "#2f6fdb", 2)
    return picture


def nearest(parts, places):
    """How far each of these places is from the clay."""
    corners = np.concatenate([part.points[part.faces] for part in parts])
    middle = corners.mean(1)
    reach = np.linalg.norm(corners - middle[:, None], axis=2).max(1)
    out = []
    for place in places:
        far = np.linalg.norm(middle - place, axis=1)
        close = corners[far - reach <= (far + reach).min()]
        out.append(np.linalg.norm(on_face(np.broadcast_to(place, (len(close), 3)), *close.transpose(1, 0, 2)) - place, axis=1).min())
    return np.array(out)


def followed(name, colors, lines, pixels):
    """The lines that were traced along edges of the picture, and what is wrong with the others."""
    wrong = [f"{name}: outline {i} needs two different points and was skipped." for i, line in enumerate(lines, 1) if len(line) < 2]
    numbered = {i: line for i, line in enumerate(lines, 1) if len(line) >= 2}
    if not numbered:
        return [], wrong
    span = 1.2 * np.linalg.norm(np.ptp(np.concatenate([pixels, *numbered.values()]), 0))
    kept, hits = [], []
    for i, line in numbered.items():
        hit = on_edges(colors, line, span)
        hits.append(hit)
        if len(hit) >= SOME and hit.mean() < ONE_LINE:
            wrong.append(f"{name}: outline {i} follows no edge in the picture and was skipped; trace along the visible edge.")
        else:
            kept.append(line)
    every = np.concatenate(hits)
    if len(every) >= MANY and every.mean() < ON_EDGE:
        wrong.append(f"{name}: only {every.mean():.0%} of the traced outline follows an edge in the picture. Trace along the visible edge again.")
        return [], wrong
    return kept, wrong


def read_picture(parts, path, marks, given):
    """One picture, or None without an outline that can be used, and what is wrong with single lines of it."""
    name = Path(given["file"]).name
    with upright(Path(given["file"])) as picture:
        alpha = np.asarray(picture.convert("RGBA"))[..., 3] if "A" in picture.getbands() or "transparency" in picture.info else None
        colors = np.asarray(picture.convert("RGB"), float)
    lines, own = lines_of(given, colors, alpha, path)
    if not lines:
        # A picture without "outline" is there for its points or inner lines only.
        return None, [f"{name} has no outline to compare."] if "outline" in given else []
    if len(given["points"]) < FEWEST:
        raise Unreadable(f"{name} needs {FEWEST} or more named points (including tips) to lay its outline on the model; add more points.")
    points, pixels, straight, _ = read_pair(path, marks, given, parts, colors.shape[1])
    stray = nearest(parts, np.array(list(points.values()))) > ON_CLAY * np.linalg.norm(np.ptp(bounds(parts), 0))
    if stray.mean() > STRAY:
        raise Unreadable(f"{name}: {listed([one for one, far in zip(points, stray) if far], 4)} not on this model. Re-mark them on a sheet of the attached model.")
    points, pixels = {one: at for (one, at), far in zip(points.items(), stray) if not far}, pixels[~stray]
    if len(points) < FEWEST:
        raise Unreadable(f"{name} needs {FEWEST} or more named points on the clay after dropping stray marks; re-mark them on a sheet of the attached model.")
    if "angle" in given:
        yaw, elevation = given["angle"][:2]
    elif len(points) < ENOUGH and not straight:
        raise Unreadable(f'{name} has fewer than {ENOUGH} points on the clay, too few to tell its side. Add "angle": [yaw, elevation] (such as [0, 0] for the front or [90, 0] for the model\'s left side), or mark {ENOUGH} or more points.')
    else:
        camera = find_camera(parts, points, pixels, straight, colors.shape[1::-1], (None,) * 4)["camera"]
        yaw, elevation = camera.yaw, camera.elevation
    if abs(elevation) > 45:
        return None, [f"{name} looks too far up or down to compare the outline."]

    def turned(at):
        return at * (-1, 1) + (colors.shape[1], 0) if given.get("mirror") else at
    lines, wrong = (lines, []) if own else followed(name, colors, lines, turned(pixels))
    if not lines:
        return None, wrong
    drawing, lines = over_photo(colors, lines), [turned(line) for line in lines]
    yaw = (yaw + 180) % 360 - 180
    if not -45 <= yaw < 135:  # from behind an outline is the same, turned around
        yaw, elevation, pixels, lines = yaw % 360 - 180, -elevation, pixels * (-1, 1), [line * (-1, 1) for line in lines]
    return Traced(name, points, pixels, lines, float(yaw), float(elevation), given.get("unseen", []), drawing), wrong


def read_pictures(parts, files):
    """Every picture that can be used, and what is wrong with the others."""
    found, wrong = [], []
    for source, path, marks in files:
        for given in marks["pictures"]:
            try:
                picture, faults = read_picture(parts, path, marks, given)
            except Unreadable as e:
                picture, faults = None, [str(e)]
            wrong.extend(source + fault for fault in faults)
            if picture:
                picture.source = source
                found.append(picture)
    return found, wrong


# The answer

def apart(a, b):
    return max(abs((a.yaw - b.yaw + 180) % 360 - 180), abs(a.elevation - b.elevation))


def placed(parts, picture, camera):
    """Where the points of a picture lie in this view, the picture laid there without bending it, and how far each point misses in shares of their span."""
    onto = camera.project(np.array(list(picture.points.values())), (ACROSS, ACROSS))[:, :2]
    lay, scale = fitted(picture.pixels, onto)
    return onto, lay, scale, np.linalg.norm(lay(picture.pixels) - onto, axis=1)


def one_side(parts, side, pictures, rest=None):
    """What is left out on one side of the model, in words, which pictures do not fit, what was not compared for a reason of the maker (see `told`), the
    pictures it was compared with, a drawing of it, and whether it needed the maker's reason for the whole side."""
    wrong, faults, laid, names, spots, near = [], [], [], [], [], []
    views, tried = {}, sorted(pictures, key=lambda one: -one.length)
    for picture in tried:
        angle = picture.yaw, picture.elevation
        if angle not in views:
            views[angle] = outline_from(parts, *angle)
        camera, _, loops = views[angle]
        size, miss = np.linalg.norm(np.ptp(np.concatenate(loops), 0)), placed(parts, picture, camera)[3]
        if miss.mean() > MISPLACED * size:
            faults.append(f"{picture.source}{picture.name} cannot be laid over the model: its marked points miss their places on the clay by too much ({list(picture.points)[miss.argmax()]} is furthest). Check the points, angle, mirror setting or the model's shape (this check only places the outline and does not judge likeness).")
        else:
            near.append(picture)
    main = (near or tried)[0]
    camera, solid, loops = views[main.yaw, main.elevation]
    places = np.concatenate(loops)
    size, used = np.linalg.norm(np.ptp(places, 0)), []
    for picture in near:
        if apart(picture, main) > NEARBY:
            continue
        onto, lay, scale, _ = placed(parts, picture, camera)
        bend = bent(lay(picture.pixels), onto, size)
        laid += [bend(lay(even(line, max(int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() * scale / 2), 3)))) for line in picture.lines]
        used.append((picture, len(names)))
        names += picture.points
        spots += [*onto]
    fine = beside(loops, laid, BESIDE * size) if laid else np.zeros(len(places), bool)
    said, excused, starts = [], np.zeros(len(places), bool), np.cumsum([0, *(len(loop) for loop in loops)])
    for picture, first in used:
        for one in picture.unseen:
            if not {one["from"], one["to"]} <= set(picture.points):
                continue
            a, b = (np.linalg.norm(places - spots[first + list(picture.points).index(one[end])], axis=1).argmin() for end in ("from", "to"))
            loop = np.searchsorted(starts, a, "right") - 1
            if loop != np.searchsorted(starts, b, "right") - 1:
                faults.append(f'{picture.source}{picture.name}: unseen endpoints "{one["from"]}" and "{one["to"]}" are not on the same outline loop. Pick two points along one continuous edge.')
                continue
            count = len(loops[loop])
            ahead = (b - a) % count
            begin, many = (a, ahead) if ahead <= count / 2 else (b, count - ahead)
            stretch = np.zeros(len(places), bool)
            stretch[starts[loop] + (begin - starts[loop] + np.arange(many + 1)) % count] = True
            if (alone := stretch & ~fine & ~excused).any():
                said.append((alone.mean(), side, f"{one['from']} to {one['to']} in {picture.name}", one["why"], [picture.name]))
            excused |= stretch
    beyond = "" if rest else f'; if no picture shows the rest of this side, explain why under "unseen": {{"{side}": "..."}} beside "pictures"'
    if (excused & ~fine).mean() > EXCUSED:
        wrong.append(f"{(excused & ~fine).mean():.0%} of the outline from {SIDES[side]} is marked unseen (limit {EXCUSED:.0%}). Add an approved picture that shows more of it and trace its outline{beyond}.")
    lone = ~(fine | excused) if rest and laid else np.zeros(len(places), bool)
    if lone.any():
        excused |= lone
        shown = list(dict.fromkeys(picture.name for picture, _ in used))
        said.append((lone.mean(), side, f"in {listed(shown, 4)}", rest, shown))
    open_ = ~(fine | excused)
    gaps = sorted(((starts[k] + a, many, k) for k, loop in enumerate(loops) for a, many in stretches(~open_[starts[k]:starts[k + 1]])), key=lambda gap: -gap[1])
    long = [gap for gap in gaps if gap[1] > LONGEST * len(places)] or (gaps[:3] if open_.sum() > ALL * len(places) else [])

    def called(k, at):
        return names[np.linalg.norm(np.array(spots) - loops[k][at % len(loops[k])], axis=1).argmin()]
    for start, many, k in long if laid else []:
        at = start - starts[k]
        words = list(dict.fromkeys(called(k, at + many * step // 4) for step in range(5)))
        way = f"from {words[0]} to {words[-1]}" + f", past {listed(words[1:-1])}" * (len(words) > 2) if len(words) > 1 else f"near {words[0]}"
        wrong.append(f"Not compared from {SIDES[side]}: {way} ({many / len(places):.0%} of the outline).")
    if long and laid:
        wrong.append('Trace it, or mark it under "unseen" with a reason if no picture shows it; if already traced, mark points there too so the line lands on the clay' + beyond + ".")
    if not laid:
        wrong.append(f"The outline from {SIDES[side]} was not compared with any picture. Fix the marks or angle on a picture from {SIDES[side]}, or add one that fits.")
    return wrong, faults, said, [picture.name for picture, _ in used], drawn(solid, loops, fine, excused, laid), lone.any()


def drawn(solid, loops, fine, excused, laid, zoom=1.5):
    """The silhouette with the traced lines in blue and what is left out in red."""
    picture = Image.fromarray(np.where(solid[..., None], (205, 200, 194), (245, 245, 243)).astype(np.uint8)).resize((round(ACROSS * zoom),) * 2)
    pen, at = ImageDraw.Draw(picture), 0
    for line in laid:
        pen.line([tuple(p) for p in line * zoom], "#2f6fdb", 2)
    for loop in loops:
        for k, place in enumerate(loop):
            if not fine[at + k]:
                pen.line([tuple(place * zoom), tuple(loop[(k + 1) % len(loop)] * zoom)], "#9a9a94" if excused[at + k] else TROUBLE, 7)
        at += len(loop)
    return picture


def told(said):
    """What was not compared: its share of the outline, the side, where, the maker's reason and the pictures that can show whether it is true."""
    each = [f"{'all' if share == 1 else 'less than 1%' if share < 0.01 else f'{share:.0%}'} of the outline from {SIDES[side]}{where and f', {where}'} (maker's reason: {why})"
            for share, side, where, why, _ in said]
    return f"Not compared: {'; '.join(each)}."


def to_judge(said):
    """Where a reviewer can see whether the reasons are true. No tool can know that."""
    files = list(dict.fromkeys(name for *_, names in said for name in names))
    sides = [SIDES[side] for _, side, *_, names in said if not names]
    return " ".join([*[f"Open {listed(files, 6)} and judge whether {'that is' if len(said) == 1 else 'each reason is'} true."] * bool(files),
                     *(f"Check the approved pictures for a view from {side}." for side in sides)])


def outline_compared(parts, asked):
    files, unseen, unread = marks_files(asked)
    pictures, faults = read_pictures(parts, files)
    faults += unread
    wrong, said, rows, used, open_sides = [], [], [], [], 0
    for side, words in SIDES.items():
        some = [picture for picture in pictures if picture.side == side]
        if some:
            missing, unfit, hidden, compared, tile, leaned = one_side(parts, side, some, unseen.get(side))
            open_sides += leaned
            wrong += missing
            faults += unfit
            said += hidden
            rows += in_rows([(tile, f"From {words}"), *((picture.drawing, picture.name) for picture in some)], 3)
            used += compared
        elif side in unseen:
            said.append((1, side, "", unseen[side], []))
            open_sides += 1
        else:
            wrong.append(f'The outline from {words} was not compared with any picture. Mark and trace an approved picture from {words}, or explain why under "unseen".')
    if open_sides == 2 and rows:
        wrong.append("Only one side can rely on a whole-side reason. Compare at least one side with no more than a fifth left out.")
    if not rows and not wrong:
        wrong.append("No outline was compared with any picture. Mark and trace at least one approved front-or-back or side picture.")
    if rows:
        save_sheet(page("Outline compared with the pictures", ["Blue: traced lines laid on the model. Red: gaps without a reason. Gray: gaps with a reason."], rows), Path("outline.png"))
    said.sort(key=lambda one: -one[0])
    hidden, pair = [told(said)] if said else [], listed(list(dict.fromkeys(used)), 6)
    if wrong:
        finding = [*faults, *wrong, *hidden]
    else:
        finding = [*hidden, to_judge(said), f"The rest was compared with {pair}."] if said else [f"The whole outline was compared with {pair}."]
        finding += faults
    return {"outcome": "fail" if wrong else "pass", "finding": " ".join(finding), **({"evidence": ["outline.png"]} if rows else {})}
