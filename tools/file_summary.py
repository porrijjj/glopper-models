"""List what is in a model file, whether its surface is sound, and whether its clay is plain or its textures are all there.

glopper tool file-summary MODEL.glb --out summary.png
glopper tool file-summary MODEL.glb --stage mesh --out summary.png

The file cannot say which stage it is at, so add --stage from Game mesh on. Without it, the model is inspected as clay.

  blockout, refine  clay: closed, and of one plain color
  mesh              Game mesh: openings are no fault, as cloth, cards and hidden ends are open on purpose. They are listed
                    and ringed in blue as places to look at. So are thin triangles that catch the light, in purple
  surface, rig, lod Materials, Rigging and LODs: the same, and every material is listed with its maps and what is missing

A skeleton, clips and shapes are named wherever the file has them. Red lines flag points with no joint, weights that do not
add up, or a model saved in another pose than its skeleton was fitted in. With --stage rig, red lines also flag a missing
skeleton or any part that does not follow it (no weights and not under a joint).

Each part comes with its middle and its size in meters. To see one up close, give the middle and a height a little larger
than its size to --around in glopper tool turnaround-sheet. Parts that repeat share a line if nothing is wrong with them.
Every shape is inspected alone. Where parts go into each other, glopper tool part-contacts shows it.

Ends with exit code 1 if anything is wrong.
"""
import hold_back  # noqa: F401, before NumPy

import re
from collections import Counter

import numpy as np

from model import bounds, facing, joined, listed, unit
from picture import INK, QUIET, TROUBLE, closeness, columns, command, draw, frame, length, mark, on_paper, page, run
from rig import doubts, left_behind, rigged
from surface import overlapping, surface
from textured_views import material_said
from textures import MAPS, surfaces

VIEWS = [(30, 20), (210, 20), (120, -20), (300, 60)]
NEUTRAL = 0.1    # how far apart red, green and blue can look, from 0 to 1
SAME = 1 / 255   # colors closer than this look the same
LOOKS_PLAIN = {"KHR_materials_unlit", "KHR_materials_ior", "KHR_materials_specular", "KHR_materials_emissive_strength"}  # what some programs write for plain gray too
FINISH = 0.05    # how far apart roughness or metal of one clay can be
CROSSING, MISFIT, OPEN = "pair of crossing faces", "face with wrong normals", "open edge"
LOOK = "#2b63b8"  # places to look at that are no fault
RINGED = 20      # openings in the pictures
CLAY, TEXTURED = ("blockout", "refine"), ("surface", "rig", "lod")  # stages, and between them is the Game mesh
SHINES = "#8e3fb5"  # and those that are thin triangles
THIN, SHORT = 10, 0.002  # a thin triangle is this many times as long as it is wide. A shorter one than this share of the model is too small to see
TURNED = 25      # degrees that the light on it turns away from both sides, and back
LEAN = 25        # degrees. Every way to smooth or crease that we tried stays under 15


def looks(parts):
    """Why the clay is not plain, and the colors it uses."""
    found = [f"{p.title} has painted color" for p in parts if paint(p)]
    colors, finishes = [], []
    for material in (m for p in parts for m in p.materials):
        base = (material or {}).get("pbrMetallicRoughness", {})
        color = on_screen(np.array(base.get("baseColorFactor", [1, 1, 1])[:3]))
        if not any(np.abs(color - c).max() < SAME for c in colors):
            colors.append(color)
        if material is None:
            continue
        name = material.get("name") or "Unnamed material"
        finishes.append((base.get("roughnessFactor", 1), base.get("metallicFactor", 1)))
        if textured(material):
            found.append(f"{name} uses a texture")
        if np.ptp(color) > NEUTRAL:
            found.append(f"{name} is not a neutral color")
        if material.get("alphaMode", "OPAQUE") != "OPAQUE":
            found.append(f"{name} is transparent")
        if base.get("metallicFactor", 1) > FINISH:
            found.append(f"{name} is metallic")
        if any(material.get("emissiveFactor", [])):
            found.append(f"{name} glows")
        found += [f"{name} uses {e}" for e in sorted(set(material.get("extensions", {})) - LOOKS_PLAIN)]
    found += [f"{len(colors)} different colors"] * (len(colors) > 1)
    found += ["one part is shinier than another"] * bool(finishes and np.ptp(finishes, 0).max() > FINISH)
    return list(dict.fromkeys(found)), colors


def paint(part):
    """Whether its points have color. Some programs store white for every point, which shows nothing."""
    if not part.painted:
        return False
    stored = [part.corner_values(k, name)[..., :3] for k, (surface, _) in enumerate(part.surfaces) for name in surface["attributes"] if name.startswith("COLOR_")]
    return any((np.abs(color - 1) > SAME).any() for color in stored)


def on_screen(color):
    """glTF stores light. This is how bright it looks, as in a color picker."""
    return np.where(color > 0.0031308, 1.055 * np.maximum(color, 0.0031308) ** (1 / 2.4) - 0.055, 12.92 * color)


def textured(material):
    return any(k.endswith("Texture") or isinstance(v, dict) and textured(v) for k, v in material.items())


def many(count, what):
    noun = next(n for n in ("edge", "shape", "pair", "face") if n in what)
    return f"{count:,} " + (what if count == 1 else what.replace(noun, noun + "s", 1))


def misfits(part):
    """The corners of every face whose normals cannot belong to this shape, or are no direction at all.

    However a shape is smoothed or creased, a normal leans about as far from the middle of the faces around it as they do, or less.
    Some programs go past that at one corner, but none turns a normal away from every face around it.
    """
    if part.normals is None:
        return np.empty((0, 3, 3))
    points, faces = part.welded
    normals, way, place = part.normals[part.whole], unit(facing(points, faces)), faces.ravel()
    middle = unit(np.stack([np.bincount(place, np.repeat(along, 3), len(points)) for along in way.T], 1))

    def lean(ways):
        return np.degrees(np.arccos(np.clip((ways.reshape(-1, 3) * middle[place]).sum(1), -1, 1)))
    most = np.zeros(len(points))
    np.maximum.at(most, place, lean(np.repeat(way, 3, 0)))
    past = (lean(normals) - most[place]).reshape(-1, 3)
    return points[faces[(past > LEAN).all(1) | (past > 90).any(1) | (normals == 0).all(2).any(1) & way.any(1)]]


def shining(part, size):
    """The corners of the thin triangles on this part that show as a scratch, the longest first. `size` is that of the whole model.

    It compares how the file shades both sides of every long edge. Along a bevel, a hem or a step the light turns from one side to the other, or both halves
    of a square share it. A scratch turns away from what lies on both of its sides.
    """
    points, faces = part.welded
    corners = points[faces]
    sides = np.linalg.norm(np.roll(corners, -1, 1) - corners, axis=2)
    long = sides.max(1)
    double = np.linalg.norm(facing(points, faces), axis=1)
    thin = (double > 0) & (long * long > THIN * double) & (long > SHORT * size)
    if not thin.any():
        return np.empty((0, 3, 3))
    near = np.zeros(len(points), bool)
    near[faces[thin]] = True
    rows = np.flatnonzero(near[faces].sum(1) > 1)  # all that can share a side with one
    faces, sides, thin = faces[rows], sides[rows], np.flatnonzero(thin[rows])
    ends = np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2)
    edge, count = np.unique(ends.min(1) * len(points) + ends.max(1), return_inverse=True, return_counts=True)[1:]
    pairs = np.argsort(edge, kind="stable")
    pairs = pairs[(count == 2)[edge[pairs]]].reshape(-1, 2)
    other = np.full(len(ends), -1)
    other[pairs] = pairs[:, ::-1]
    shades = part.shading[part.whole][rows]
    along = unit(shades + np.roll(shades, -1, 1)).reshape(-1, 3)  # how each side of each face is shaded
    beside, along, shared = along[other].reshape(-1, 3, 3)[thin], along.reshape(-1, 3, 3)[thin], (other >= 0).reshape(-1, 3)[thin]
    sides, one = sides[thin], np.arange(len(thin))
    first = sides.argmax(1)
    share = sides * shared
    share[one, first] = 0
    second, past = (unit((ways * share[..., None]).sum(1)) for ways in (along, beside))

    def turn(a, b):
        return np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))
    away = turn(along[one, first], beside[one, first]) + turn(second, past) - turn(beside[one, first], past)
    found = thin[(away > TURNED) & shared[one, first] & (2 * share.sum(1) > sides.max(1))]
    return corners[rows[found[np.argsort(-long[rows[found]], kind="stable")]]]


def faults(found, near):
    """Both ends and the middle of every trouble spot, together for each fault, and the least share of it you can see when it is in front.

    Spots less than about `near` apart are one fault.
    """
    # A line has two ends, and a triangle three sides with two each.
    found = {what: v.reshape(len(v), -1, 3) for what, v in found.items()}
    found = {what: np.stack([v, np.roll(v, -1, 1)], 2).reshape(-1, 2, 3) if v.shape[1] == 3 else v[:, [0, -1]] for what, v in found.items()}
    ends = np.concatenate(list(found.values()))
    # Rounded to a third of that, so a crowd of points is only a few.
    places, place = np.unique(np.pad(np.round(ends.reshape(-1, 3) / near * 3), ((0, 0), (0, 1))), axis=0, return_inverse=True)
    close = [np.stack(pair, 1) for pair in overlapping(places - [1.5, 1.5, 1.5, 0], places + [1.5, 1.5, 1.5, 0])]
    fault = joined(len(places), np.concatenate([place.reshape(-1, 2), *close]))[place.reshape(-1, 2)[:, 0]]
    points = np.concatenate([ends, ends.mean(1, keepdims=True)], 1)
    # From behind a hole, half of its edge can still be on the outline. Where a surface passes through itself, much of the line is always around the back.
    least = np.repeat([0.1 if what == CROSSING else 0.6 for what in found], [len(v) for v in found.values()])
    return [(points[fault == n].reshape(-1, 3), least[fault == n].min()) for n in np.unique(fault)]


def openings(edges):
    """The open edges of each opening together, and how wide it is, the widest first."""
    places, place = np.unique(edges.reshape(-1, 3), axis=0, return_inverse=True)
    opening = joined(len(places), place.reshape(-1, 2))[place.reshape(-1, 2)[:, 0]]
    found = [edges[opening == n] for n in np.unique(opening)]
    return sorted(((some, 2 * np.linalg.norm(some - some.mean((0, 1)), axis=2).max()) for some in found), key=lambda one: -one[1])


def made_of(parts):
    """Every material with its maps, what is missing, and a sentence if nothing is."""
    lost, bare, users, left = [], {}, {}, {}
    for s in surfaces(parts, lost):
        users.setdefault(s.material, []).append(s.part.title)
        if s.missing:
            bare.setdefault((s.material.name, *s.missing), []).append(s.part.title)
    wrong = [f"{listed(dict.fromkeys(where))} {'has' if len(set(where)) == 1 else 'have'} no texture coordinates for these maps of {name}: {', '.join(MAPS[what] for what in maps)}." for (name, *maps), where in bare.items()]
    said = [f"{material_said(m)} On {listed(dict.fromkeys(where), 4)}." for m, where in users.items()]
    for m in users:
        for what in m.left_out:
            left.setdefault(what, []).append(m.name)
    said += [f"{listed(dict.fromkeys(where))} also asks for {what}, which no tool here inspects." for what, where in left.items()]
    said += [f"Painted color on the points: {listed(painted)}."] if (painted := [p.title for p in parts if p.painted]) else []
    missing = list(dict.fromkeys(lost)) + wrong
    return said, missing, ["Every map is in the file and has texture coordinates to lie on."] * (not missing and any(m.maps for m in users))


def placed(parts, fine=3):
    """A function that writes a place as finely as suits the size of the model."""
    digits = max(0, fine - int(np.floor(np.log10(max(np.ptp(bounds(parts), 0).max(), 1e-9)))))
    return lambda spot: " ".join(f"{round(x, digits) + 0.0:.{digits}f}" for x in spot)


def amount(counts, what):
    """How many there are, as one number, or from the least to the most."""
    return f"{min(counts):,}" + f" to {max(counts):,}" * (min(counts) < max(counts)) + f" {what}" + "s" * (max(counts) != 1)


def widest(holes, place):
    """What to say about openings."""
    (edges, wide), more = max(holes, key=lambda one: one[1]), len(holes) > 1
    return f"{f'{len(holes):,} openings, the widest' if more else '1 opening,'} {length(wide)} across near {place(edges.reshape(-1, 3).mean(0))}."


def scratches(thin, place):
    """What to say about thin triangles that catch the light."""
    spots = [place(corners.mean(0)) for corners in thin[:3]]
    longest = length(np.linalg.norm(thin[0] - np.roll(thin[0], 1, 0), axis=1).max())
    return f"{amount([len(thin)], 'thin triangle')} {'catch' if len(thin) > 1 else 'catches'} the light, {'the longest ' if len(thin) > 1 else ''}{longest} long, near {listed(dict.fromkeys(spots))}."


def by_group(parts, checked):
    """A line for every part and every group, those with a fault first. Parts whose names differ only in their numbers share one if nothing is wrong
    with them. `checked` has for every part how many shapes it has, its openings, its faults in words, and what to say about its thin triangles."""
    place, size, blocks = placed(parts, 2), Counter(p.group for p in parts), {}
    for p, (shapes, holes, wrong, thin) in zip(parts, checked):
        group = p.group if size[p.group] > 1 else None
        same = (group, p.path if wrong or thin else " ".join(re.findall(r"[^\W\d_]+", p.name)), len(holes))
        blocks.setdefault(group or same, {}).setdefault(same, []).append((p, shapes, holes, wrong, thin))

    def line(name, parts, what, said):
        low, high = bounds(parts)
        return f"{name}: {what}. {said}Middle {place((low + high) / 2)}, size {place(high - low)}."

    def told(some):
        own, shapes, holes, wrong, thin = zip(*some)
        name = own[0].title if len(own) == 1 else " and ".join(p.title for p in own) if len(own) == 2 else f"{own[0].title} to {own[-1].title}, {len(own)} parts"
        holes = sum(holes, [])
        said = " ".join(filter(None, [" ".join(filter(None, [holes and widest(holes, placed(own)), wrong[0]])) or "Closed.", thin[0]]))
        what = amount([len(p.faces) for p in own], "triangle") + f", {amount(shapes, 'shape')}" * (max(shapes) > 1) + " each" * (len(own) > 1)
        return line(name, own, what, f"{said} "), TROUBLE if wrong[0] else LOOK if holes or thin[0] else QUIET

    def urgent(lines):
        return min([TROUBLE, LOOK, QUIET, INK].index(color) for _, color in lines)
    found = []
    for group, folds in blocks.items():
        lines = sorted(map(told, folds.values()), key=lambda one: urgent([one]))
        if size.get(group, 0) > 1:
            some = [p for p in parts if p.group == group]
            lines = [(line(group[1], some, f"{len(some)} parts, {sum(len(p.faces) for p in some):,} triangles", ""), INK), *((f"  {text}", color) for text, color in lines)]
        found.append(lines)
    return sum(sorted(found, key=urgent), [])


def file_summary(args, parts):
    stage = args and args.stage or CLAY[-1]
    cameras, size = frame(parts, VIEWS, 420)
    low, high = bounds(parts)
    wide, tall, deep = map(length, high - low)
    checked, spots, faulty, crossed, odd, is_open, holes, shine = [], [], [], [], [], [], [], {}
    for p in parts:
        found, shape = surface(p)
        around = [] if stage in CLAY or not len(found.get(OPEN, ())) else openings(found.pop(OPEN))
        found = {k: v for k, v in {**found, MISFIT: misfits(p)}.items() if len(v)}
        spots += faults(found, np.ptp([low, high], 0).max() / 50) if found else []
        place = placed([p])
        wrong = ", ".join(f"{many(len(v), k)} near {place(v[0].reshape(-1, 3).mean(0))}" for k, v in found.items())
        thin = shining(p, (high - low).max()) if stage == "mesh" else ()
        checked.append((len(np.unique(shape)), around, wrong and f"{wrong}.", len(thin) and scratches(thin, place)))
        shine |= {p.title: thin} if len(thin) else {}
        holes += around
        is_open += [p.title] if around else []
        crossed += [p.title] if CROSSING in found else []
        odd += [p.title] if MISFIT in found else []
        faulty += [p.title] if found.keys() - {CROSSING, MISFIT} else []
    about, missing, whole, plain = [], [], [], []
    if stage in TEXTURED:
        about, missing, whole = made_of(parts)
    else:
        plain, _ = looks(parts)

    facts = [f"{wide} wide, {tall} tall, {deep} deep. {sum(len(p.faces) for p in parts):,} triangles{f' in {len(parts)} parts' * (len(parts) > 1)}."]
    if faulty:
        facts.append((f"Surface has faults: {listed(faulty)}.", TROUBLE))
    if crossed:
        facts.append((f"Surface passes through itself: {listed(crossed)}.", TROUBLE))
    if not (faulty or crossed):
        facts.append(("No flipped, folded or crossing faces." if is_open else "Every surface is closed, with no flipped, folded or crossing faces.")
                     + " Each shape is inspected alone, as shapes may go into each other on purpose." * (sum(shapes for shapes, *_ in checked) > 1))
    if is_open:
        facts.append((f"Open, which is no fault in a game mesh: {listed(is_open)}. Look at each opening: is it there on purpose, and can a camera see into it?", LOOK))
    if shine:
        count = sum(map(len, shine.values()))
        facts.append((f"{amount([count], 'thin triangle')} of {sum(len(p.faces) for p in parts):,} {'catch' if count > 1 else 'catches'} the light, which is no fault by itself: {listed(sorted(shine, key=lambda name: -len(shine[name])))}. "
                      "Look at each place up close: does it show as a scratch?", LOOK))
    if odd:
        facts.append((f"Stored normals do not fit the shape: {listed(odd)}.", TROUBLE))
    if bare := [p.title for p in parts if p.normals is None or np.isnan(p.normals).any()]:
        facts.append(f"No stored normals, shaded flat: {listed(bare)}.")
    files = {id(p.file): p.file for p in parts if p.file}.values()
    for file in files:
        if about_rig := rigged(file):
            if file.json.get("skins") and stage not in ("rig", "lod"):
                about_rig.insert(1, "Leave it out if it was only for trying poses, because Rigging makes the real one.")
            facts.append(" ".join(about_rig))
    broken = [text for file in files for text in [*doubts(file), *(left_behind(file) if stage == "rig" else ())]]
    facts += [(text, TROUBLE) for text in broken]
    if stage in TEXTURED:
        facts += [(text, TROUBLE) for text in missing] + whole
    else:
        facts.append((f"Clay is not plain: {', '.join(plain)}.", TROUBLE) if plain else "Clay is plain.")
    if not (args and args.stage) and (plain or any(OPEN in wrong for _, _, wrong, _ in checked)):
        facts.append("Inspected as clay. If this is a later stage, name it with --stage.")
    lines = by_group(parts, checked)

    rings = [(*spot, TROUBLE) for spot in spots]
    for edges, _ in sorted(holes, key=lambda one: -one[1])[:RINGED]:
        rings.append((np.concatenate([edges, edges.mean(1, keepdims=True)], 1).reshape(-1, 3), 0.6, LOOK))
    if shine:
        worst = np.concatenate(list(shine.values()))
        worst = worst[np.argsort(-np.linalg.norm(worst - np.roll(worst, 1, 1), axis=2).max(1), kind="stable")[:RINGED]]
        rings += [(*spot, SHINES) for spot in faults({THIN: worst}, (high - low).max() / 50)]
    tiles = []
    for camera in cameras:
        tile = on_paper(draw(parts, camera, size))
        near = rings and closeness(parts, camera, size, (0, 0, *size), size)
        for spot, least, color in rings:
            spot = camera.project(spot, size)
            across, down, close = (spot[2::3] * [1, 1, size[1] / camera.height]).T
            seen = close > near[down.astype(int), across.astype(int)] - 1
            mark(tile, spot, color, dashed=seen.mean() < least)
        tiles.append((tile, camera.label))
    more = "Middle and size (wide, tall, deep) are in meters."
    words = "\n".join(f if isinstance(f, str) else f[0] for f in [*facts, *about, more, *lines])
    if rings:
        what = ["Red rings mark each fault."] * bool(spots) + [f"Blue rings mark {f'the {RINGED} widest openings' if len(holes) > RINGED else 'each opening'}."] * bool(holes)
        what += [f"Purple rings mark {f'the {RINGED} longest thin triangles' if sum(map(len, shine.values())) > RINGED else 'each thin triangle'}."] * bool(shine)
        facts.append(f"{' '.join(what)} A dashed ring means it is partly or fully hidden.")
    across = sum(tile.width + 14 for tile, _ in tiles) - 14
    lists = [(about, "Materials")] * bool(about) + [(lines, f"Parts. {more}")]
    rows = [tiles, *([(columns(some, across), title)] for some, title in lists)]
    return page("File summary", facts, rows), words, not (spots or plain or missing or broken)


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--stage", choices=[*CLAY, "mesh", *TEXTURED], help="what to inspect the model as: blockout or refine for closed, plain clay, mesh for a Game mesh, which may be open, and surface, rig or lod for Materials, Rigging and LODs, which also have textures. Without it, the model is inspected as clay")
    run(file_summary, ap, moves=True)
