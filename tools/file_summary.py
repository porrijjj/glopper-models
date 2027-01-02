"""List what is in a model file, whether its surface is sound, and whether its clay is plain or its textures are all there.

glopper tool file-summary MODEL.glb --out summary.png
glopper tool file-summary MODEL.glb --stage mesh [--clay CLAY.glb ...] --out summary.png

The file cannot say which stage it is at, so add --stage from Game mesh on. Without it, the model is inspected as clay.

  blockout, refine  clay: closed, and of one plain color
  mesh              Game mesh: openings are no fault, as cloth, cards and hidden ends are open on purpose. They are listed
                    and ringed in blue as places to look at. So are thin triangles that catch the light, in purple
  surface, rig, lod Materials, Rigging and LODs: the same, and every material is listed with its maps and what is missing

With --stage mesh, pass the approved clay in the same pose and place with --clay. Orange rings mark up to 20 visible sharp
turns (40 degrees or more) where the clay is smooth, sharpest first, as places to look at—not faults by themselves. If
other parts are worn over this one (such as a coat over a shirt), pass those parts and their clay too so covered areas
are left out. Check each listed spot up close with glopper tool turnaround-sheet and its --around values. Soft pinches
can go unmarked, so still inspect patch borders by eye.

Pink rings mark up to 20 visible spots where clay has no mesh, at any distance (estimated; farthest first, skipping shallow
relief), also places to look at—not faults by themselves; most hair cards get no ring (flat cards lie near the clay and face
the same way), though a lock standing out with no card can get one. At least two visible sides must meet at a clear angle
(60–120 degrees), so very thin pieces showing only front and back, tiny pieces, missing flat faces and slanted views can go
unmarked; still inspect from the side, from below and into gaps between layers.

Green rings and side-lit close-ups mark up to three points where stored shading turns away on a smooth surface,
showing a dark slit (places to look at; recomputing normals after thinning fixes it). Tiny spots and neighboring
wrong directions can go unmarked.

When sharp turns, missing clay or visible thin triangles are marked, a row of up to three close-ups (two if narrow with
--clay) appears below the four views at 35 cm scale, enlarged 3x—clay beside mesh with --clay, side-lit for turns and thin
triangles, normal light for missing clay (no openings; soft scratches can stay faint and wide gaps may show only in part).
Check the rest of the listed spots with glopper tool turnaround-sheet (--earlier CLAY.glb for missing clay).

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
from pathlib import Path

import numpy as np

from model import Unreadable, bounds, facing, joined, listed, named, on_face, read, spread, unit
from nearest import TOGETHER, Faces
from picture import (INK, LENS, LIGHT, QUIET, SCREEN, TROUBLE, Camera, closeness, columns, command, draw,
                     draw_each, enlarged, frame, length, mark, on_paper, page, run)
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
RINGED = 20      # rings each for openings, thin triangles and sharp turns
CLAY, TEXTURED = ("blockout", "refine"), ("surface", "rig", "lod")  # stages, and between them is the Game mesh
SHINES = "#8e3fb5"  # and those that are thin triangles
THIN, SHORT = 10, 0.002  # a thin triangle is this many times as long as it is wide. A shorter one than this share of the model is too small to see
TURNED = 25      # degrees that the light on it turns away from both sides, and back
LEAN = 25        # degrees. Every way to smooth or crease that we tried stays under 15
CREASE = "#c25c00"
ABSENT = "#bf2165"
SHADING = "#007958"
SAMPLES = 1024   # places to check on each clay part, fewer when there are many parts
SHARP, BACK, SHOWS = 40, 120, 10  # degrees across a join, folded back, and enough change of light across the two faces
SIGHTS = 20      # directions spread around the model
FIT = 0.0015     # how far the median mesh point can lie from the clay, as a share of the size of its file's model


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


def isolated_shading(part):
    """One stored direction out of place among neighbors that follow the surface.

    One skinny face can turn nearly edge on, so judge the patch by area. At a
    real crease the shading can follow just one face or split at the point.
    """
    if part.normals is None:
        return []
    points, faces = part.welded
    cross, normals = facing(points, faces), part.normals[part.whole]
    dot = np.einsum("ijk,ik->ij", normals, unit(cross))
    # A near-tangent normal can point behind some of the faces.
    away = dot < np.cos(np.radians(30))
    count = np.bincount(faces.ravel(), minlength=len(points))
    possible = (count >= 3) & (np.bincount(faces[away], minlength=len(points)) == count)
    if not possible.any():
        return []
    row, corner = np.where(possible[faces])
    at, first, which = np.unique(faces[row, corner], return_index=True, return_inverse=True)
    patch = np.zeros((len(at), 3))
    np.add.at(patch, which, cross[row])
    way, shade = unit(patch), normals[row[first], corner[first]]
    # Leave out patches smaller than a 3 mm square in the 35 cm close-up.
    area = np.linalg.norm(patch, axis=1) / 2
    found = (area >= 0.003 ** 2) & shade.any(1) & (turn(way, shade) >= 40)
    same = (normals[row, corner] == shade[which]).all(1)
    beside = normals[row[:, None], (corner[:, None] + [1, 2]) % 3]
    smooth = (np.einsum("ijk,ik->ij", beside, way[which]) > np.cos(np.radians(10))).all(1)
    found[which[~same | ~smooth]] = False
    return [(area[i], part.title, points[at[i]], way[i], way[i] - shade[i]) for i in np.flatnonzero(found)]


def paired(points, faces):
    """Both ends of each side, and the pairs of sides that make an ordinary shared edge."""
    ends = np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2)
    edge, count = np.unique(ends.min(1) * len(points) + ends.max(1), return_inverse=True, return_counts=True)[1:]
    order = np.argsort(edge, kind="stable")
    return ends, order[(count == 2)[edge[order]]].reshape(-1, 2)


def turn(a, b):
    return np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))


def shining(part, size):
    """The corners of each thin triangle that can show as a scratch and the direction its neighbors face,
    longest first. `size` is that of the whole model.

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
        return []
    near = np.zeros(len(points), bool)
    near[faces[thin]] = True
    rows = np.flatnonzero(near[faces].sum(1) > 1)  # all that can share a side with one
    faces, sides, thin = faces[rows], sides[rows], np.flatnonzero(thin[rows])
    ends, pairs = paired(points, faces)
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

    away = turn(along[one, first], beside[one, first]) + turn(second, past) - turn(beside[one, first], past)
    found = np.flatnonzero((away > TURNED) & shared[one, first] & (2 * share.sum(1) > sides.max(1)))
    order = found[np.argsort(-long[rows[thin[found]]], kind="stable")]
    return list(zip(corners[rows[thin[order]]], unit(beside[order, first[order]] + past[order])))


def together(ends, near):
    """One number for all edges that meet or end within about `near` of one another."""
    # Rounded to a third of that, so a crowd of points is only a few.
    places, place = np.unique(np.pad(np.round(ends.reshape(-1, 3) / near * 3), ((0, 0), (0, 1))), axis=0, return_inverse=True)
    close = [np.stack(pair, 1) for pair in overlapping(places - [1.5, 1.5, 1.5, 0], places + [1.5, 1.5, 1.5, 0])]
    return joined(len(places), np.concatenate([place.reshape(-1, 2), *close]))[place.reshape(-1, 2)[:, 0]]


def sharp_edges(part, size):
    """Edges worth comparing with the clay. A turn can show in the stored normals alone. At a smooth join they agree
    exactly along the edge, so look across both faces too. On a coarse curve the light turns as far as the faces or
    farther. A fold back can show even with no change of light."""
    points, faces = part.welded
    ends, pairs = paired(points, faces)
    a, b = pairs.T
    way, shades = unit(facing(points, faces)), part.shading[part.whole]
    side = unit(shades + np.roll(shades, -1, 1)).reshape(-1, 3)
    fold, light = turn(way[a // 3], way[b // 3]), turn(side[a], side[b])
    edges = points[ends[a]]
    long = np.linalg.norm(edges[:, 1] - edges[:, 0], axis=1)
    some = (ends[a, 0] != ends[b, 0]) & way[a // 3].any(1) & way[b // 3].any(1)
    some &= np.maximum(fold, light) >= SHARP
    # Count a straight edge split by subdivision at its full length. Don't add up
    # short edges that meet at a corner or run around a small detail.
    if (long[some] <= SHORT * size).any():
        along = unit(edges[some, 1] - edges[some, 0])
        axis = along * np.sign(along[np.arange(len(along)), np.abs(along).argmax(1)])[:, None]
        ends_at = np.column_stack((ends[a[some]].ravel(), np.repeat(axis.round(2), 2, 0)))
        links = np.unique(ends_at, axis=0, return_inverse=True)[1].reshape(-1, 2)
        group = joined(ends_at.shape[0], links)[links[:, 0]]
        some[some] = np.bincount(group, weights=long[some])[group] > SHORT * size
    a, b, edges, fold, light, long = (x[some] for x in (a, b, edges, fold, light, long))
    least = (shades[a // 3] @ shades[b // 3].transpose(0, 2, 1)).min((1, 2))
    across = np.degrees(np.arccos(np.clip(least, -1, 1)))
    # Look as far over the clay as one edge or the width of either face, even where a short edge ends a long triangle.
    along = unit(edges[:, 1] - edges[:, 0])
    reach = np.maximum(long, 2 * SHORT * size)
    for row in (a, b):
        off = points[faces[row // 3, (row + 2) % 3]] - edges[:, 0]
        reach = np.maximum(reach, np.linalg.norm(np.cross(off, along), axis=1))
    out = unit(side[a] + side[b])
    for i in np.flatnonzero((light >= SHARP) | (fold >= BACK) | ((across >= SHOWS) & (across < fold))):
        yield part.title, edges[i], max(fold[i], light[i]), reach[i], out[i]


def smooth_clay(clay, edges, reach, out, turns, surface):
    """The direction of smooth clay under each edge, or zero where the clay turns too or there is no match.

    Allow for the mesh moving a little to one side. Check the whole neighborhood against the nearest face,
    including the shading, so a narrow seam between two flat stretches still counts. A thin sheet can have
    another side right behind it facing the opposite way."""
    middle = edges.mean(1)
    # Only the nearest part can explain the turn. Others still hide it from view.
    near, face = surface.nearest(middle)
    owner = np.searchsorted(np.cumsum([len(p.faces) for p in clay]), face, side="right")
    # Subdivision shortens the edges without moving the ridge any closer to the clay.
    reach = np.maximum(reach, 2.1 * np.linalg.norm(near - middle, axis=1))
    axis = np.zeros_like(middle)
    # A regular bend in the clay splits the mesh's turn about equally between the two sides. Stay below half.
    limit = np.radians(np.minimum(SHARP / 2, 0.4 * turns))
    for part, p in enumerate(clay):
        some = np.flatnonzero(owner == part)
        if not len(some):
            continue
        block, center, radius = p.blocks
        count, order = np.bincount(block), np.argsort(block)
        first = np.cumsum(count) - count
        corners, way = p.points[p.faces], unit(facing(p.points, p.faces))
        at = corners.mean(1)
        for i in some:
            spot, r = middle[i], reach[i]
            blocks = np.flatnonzero(sum((center[:, k] - spot[k]) ** 2 for k in range(3)) <= (radius + r) ** 2)
            if not len(blocks):
                continue
            row, offset = spread(count[blocks])
            j = order[first[blocks[row]] + offset]
            # Most are real corners. Two face centers inside the ball can settle that without measuring every triangle.
            inside = way[j[sum((at[j, k] - spot[k]) ** 2 for k in range(3)) <= r ** 2]]
            if len(inside) and np.abs(inside @ inside[0]).min() < np.cos(2 * limit[i]):
                continue
            q = corners[j] - spot
            j = j[(np.maximum(q.min(1), -q.max(1)) <= r).all(1)]
            if not len(j):
                continue
            near = on_face(np.broadcast_to(spot, (len(j), 3)), *corners[j].transpose(1, 0, 2))
            distance = np.linalg.norm(near - spot, axis=1)
            j, distance = j[distance <= r], distance[distance <= r]
            front = way[j] @ out[i] > 0
            if not front.any():
                continue
            normal = way[j[front][distance[front].argmin()]]
            least = np.abs(way[j] @ normal).min()
            if p.normals is not None:
                # Use the same side normals as sharp_edges. A split along a side
                # can disappear in the average with the triangle's third corner.
                shade = p.shading[j]
                least = min(least, np.abs(unit(shade + np.roll(shade, 1, 1)) @ normal).min())
            if least < np.cos(limit[i]):
                continue
            # A nearby edge of the clay or an unrelated surface on one side is not a match.
            across = unit(np.cross(normal, edges[i, 1] - edges[i, 0]))
            span = (corners[j[front]] - spot) @ across
            if distance[front].min() < r / 2 and span.min() < -r / 4 and span.max() > r / 4:
                axis[i] = normal
    return axis


def in_sight(parts, middle, way, size):
    """Test the actual line of sight to each edge. A glimpse from a single direction can be a slit between layers."""
    from camera import seen_at

    center, seen = tuple(middle.mean(0)), np.zeros(len(middle), int)
    view = np.zeros_like(way)
    for n in np.arange(SIGHTS) + 0.5:
        camera = Camera(n * 137.508, np.degrees(np.arcsin(1 - 2 * n / SIGHTS)), center, size)
        direction = camera.axes()[:, 2]
        i = np.flatnonzero((way @ direction > 0.55) & (seen < 2))
        if len(i):
            front = seen_at(parts, camera, (1, 1), camera.project(middle[i], (1, 1))[:, :2])
            hit = i[np.linalg.norm(front - middle[i], axis=1) < 1e-6 * size]
            seen[hit] += 1
            better = (way[hit] * (direction - view[hit])).sum(1) > 0
            view[hit[better]] = direction
    return seen >= 2, view


def on_clay(parts, surface):
    """Check from mesh to clay only. The mesh can leave out whole shapes or the back of a sheet.

    Count each place once, even at a split seam. A few points can be well inside the clay or pulled
    away by the very crease being sought. Judge each part separately so a large one cannot hide a miss.
    """
    points, files = [], {}
    for p in parts:
        places, faces = p.places
        used = places[np.unique(faces)]
        points.append(used)
        files.setdefault(id(p.file), []).extend([used.min(0), used.max(0)])
    sizes = {file: np.ptp(ends, 0).max() for file, ends in files.items()}
    mesh = np.concatenate(points)
    near, _ = surface.nearest(mesh)
    gaps = np.split(np.linalg.norm(mesh - near, axis=1), np.cumsum(list(map(len, points)))[:-1])
    compared, missing, distances = [], [], []
    for p, gap in zip(parts, gaps):
        if np.median(gap) <= FIT * sizes[id(p.file)]:
            compared.append(p)
            distances.append(gap)
        else:
            missing.append(p.title)
    return compared, missing, np.concatenate(distances).mean() if distances else 0, sizes


def clear_view(surface, points, directions):
    """Whether a ray from each point reaches the outside. Use the same boxes as for nearest faces.
    Even a narrow gap can give a clear view straight out from the side of a missing shape."""
    order, levels = surface.boxes
    inverse = 1 / np.where(directions == 0, 1e-30, directions)
    row, box = np.arange(len(points)), np.zeros(len(points), int)
    for low, high, _ in reversed(levels):
        box = (box[:, None] * TOGETHER + np.arange(TOGETHER)).ravel()
        real = box < len(low)
        row, box = np.repeat(row, TOGETHER)[real], box[real]
        a, b = ((end[box] - points[row]) * inverse[row] for end in (low, high))
        hit = np.maximum(0, np.minimum(a, b).max(1)) <= np.maximum(a, b).min(1)
        row, box = row[hit], box[hit]

    # Test the ray against the triangle itself, on either side.
    a, b, c = surface.corners[order[box]].transpose(1, 0, 2)
    u, v, off = b - a, c - a, points[row] - a
    normal, side = np.cross(u, v), np.cross(off, directions[row])
    det = (normal * directions[row]).sum(1)
    x, y = -(side * v).sum(1) * np.sign(det), (side * u).sum(1) * np.sign(det)
    hit = ((off * normal).sum(1) * det < 0) & (x >= 0) & (y >= 0) & (x + y <= np.abs(det))
    clear = np.ones(len(points), bool)
    clear[row[hit]] = False
    return clear


def clay_spots(part, count):
    """Spread samples by face area, giving even the small faces a share on coarse models."""
    area = np.linalg.norm(facing(part.points, part.faces), axis=1)
    if len(area) < count:
        area += area.mean()
    total = np.cumsum(area)
    i = np.arange(count) + 0.5
    face = np.searchsorted(total, total[-1] * i / count)
    u, v = np.sqrt(i * 0.7548776662 % 1), i * 0.5698402910 % 1
    share = np.stack([1 - u, u * (1 - v), u * v], 1)
    return np.einsum("ij,ijk->ik", share, part.points[part.faces[face]]), face


def missing_clay(parts, clay, reference, sizes, compared, omitted=()):
    """Find exposed sides of a volume that the mesh leaves out. A distance alone would find
    the back of every sheet of cloth, relief left to the bake and ends cut off under other parts."""
    if not compared:
        return []
    mesh = Faces(np.concatenate([p.points[p.faces] for p in parts]))
    # Keep each file's size and samples the same when other files are worn with it.
    per_file = Counter(id(p.file) for p in clay)
    count = [min(SAMPLES, max(32, 8192 // per_file[id(p.file)])) for p in clay]
    ends = np.cumsum([len(p.faces) for p in clay])
    spots, faces = map(np.concatenate, zip(*(clay_spots(p, n) for p, n in zip(clay, count))))
    source = np.repeat(np.arange(len(clay)), count)
    out = reference.way[faces + np.repeat(np.r_[0, ends[:-1]], count)]
    near, face = mesh.nearest(spots)
    owner = np.searchsorted(np.cumsum([len(p.faces) for p in parts]), face, side="right")
    checked = {id(p) for p in compared}
    size = np.array([sizes[id(p.file)] if id(p) in checked else 0 for p in parts])[owner]
    gap = np.linalg.norm(spots - near, axis=1)
    across = unit(spots - near)
    # Look for clay standing across the nearest mesh face, away from an open rim.
    some = (size > 0) & (gap > SHORT * size)
    some &= ((across * mesh.way[face]).sum(1) > 0.95) & (np.abs((across * out).sum(1)) < 0.5)
    rows = np.flatnonzero(some)
    for surface in (mesh, reference):
        if not len(rows):
            return []
        start = spots[rows] + 1e-7 * size[rows, None] * out[rows]
        rows = rows[clear_view(surface, start, out[rows])]
    if omitted and len(rows):
        # One piece of clay can span several mesh parts. Leave out only samples
        # already covered on the same side, not a gap beside an omitted neighbor.
        other = Faces(np.concatenate([p.points[p.faces] for p in omitted]))
        close, face = other.nearest(spots[rows])
        covered = np.linalg.norm(close - spots[rows], axis=1) <= SHORT * size[rows]
        rows = rows[~(covered & ((out[rows] * other.way[face]).sum(1) > 0.95))]
    places = []
    for part in np.unique(source[rows]):
        here = rows[source[rows] == part]
        groups = together(np.repeat(spots[here, None], 2, 1), 0.02 * np.median(size[here]))
        for group in np.unique(groups):
            i = here[groups == group]
            # Two sides must meet at a substantial angle. Opposite normals alone
            # can be the front and back of a sheet trimmed short in the mesh.
            if len(i) < 4 or np.abs(out[i] @ out[i].T).min() > 0.5:
                continue
            best = i[gap[i].argmax()]
            places.append((clay[part].title, gap[best], spots[i], out[best], spots[best]))
    return sorted(places, key=lambda place: -place[1])


def new_creases(parts, clay, size, compared, surface):
    """One spot per visible crease, sharpest first."""
    found = [edge for p in compared for edge in sharp_edges(p, size)]
    if not found:
        return []
    names, edges, turns, reach, out = map(np.array, zip(*found))
    way = smooth_clay(clay, edges, reach, out, turns, surface)
    seen, view = in_sight(parts, edges.mean(1), way, size)
    places = []
    for name in np.unique(names[seen]):
        rows = np.flatnonzero((names == name) & seen)
        group = together(edges[rows], 2 * SHORT * size)
        for k in np.unique(group):
            some = rows[group == k]
            best = some[turns[some].argmax()]
            edge = edges[best]
            side = np.cross(view[best], edge[1] - edge[0])
            if side @ way[best] < 0:
                side = -side  # light the clay across the edge, from its exposed side
            places.append((name, turns[best], edges[some], (edge.mean(0), view[best], side, CREASE)))
    return sorted(places, key=lambda place: -place[1])


def already_ringed(creases):
    """Test for thin triangles with a side already marked as a crease."""
    marked = {(name, frozenset(map(tuple, edge))) for name, _, edges, _ in creases for edge in edges}

    def marked_side(name, triangle):
        corners = list(map(tuple, triangle))
        return any((name, frozenset((corners[i - 1], corners[i]))) in marked for i in range(3))
    return marked_side


def faults(found, near):
    """Both ends and the middle of every trouble spot, together for each fault, and the least share of it you can see when it is in front.

    Spots less than about `near` apart are one fault.
    """
    # A line has two ends, and a triangle three sides with two each.
    found = {what: v.reshape(len(v), -1, 3) for what, v in found.items()}
    found = {what: np.stack([v, np.roll(v, -1, 1)], 2).reshape(-1, 2, 3) if v.shape[1] == 3 else v[:, [0, -1]] for what, v in found.items()}
    ends = np.concatenate(list(found.values()))
    fault = together(ends, near)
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


def thin_views(parts, triangles, beside):
    """Look between the face and its neighbors. Straight on, a scratch at a rim can
    lie right on the outline. Leave out views hidden behind another surface."""
    a, b, c = triangles.transpose(1, 0, 2)
    normal = unit(np.cross(b - a, c - a))
    middle = triangles.mean(1)
    surface = Faces(np.concatenate([p.points[p.faces] for p in parts]))
    start = middle + normal * (1e-7 * np.ptp(bounds(parts), 0).max())
    other = np.array([Camera(i * 137.508, np.degrees(np.arcsin(1 - 2 * i / 120))).axes()[:, 2]
                      for i in np.arange(120) + 0.5])
    for i, aim in enumerate(unit(normal + beside)):
        ways = np.vstack([aim, normal[i], other])
        ways = ways[ways @ normal[i] > 0]
        clear = ways[clear_view(surface, np.broadcast_to(start[i], ways.shape), ways)]
        if len(clear):
            yield middle[i], clear[(clear @ aim).argmax()], beside[i] - normal[i], SHINES


def shading_views(parts, spots):
    """Try straight out, then nearby directions, taking the largest visible patches first."""
    surface = Faces(np.concatenate([p.points[p.faces] for p in parts]))
    step = 1e-7 * np.ptp(bounds(parts), 0).max()  # start just clear of the point itself
    offsets = np.vstack([np.zeros(3), np.eye(3), -np.eye(3)])
    shown = []
    for area, name, point, way, light in spots:
        views = unit(way + offsets)
        views = views[views @ way > 0.55]
        clear = views[clear_view(surface, point + step * views, views)]
        if len(clear):
            shown.append((area, name, point, clear[(clear @ way).argmax()], light))
            if len(shown) == 3:
                break
    return shown


def close_ups(parts, clay, creases, absent, thin, across):
    """One row. Start with the worst visible example of each kind, then take
    another of each in turn. Keep the same scale and light in each pair."""
    turns = [view for _, _, _, view in creases]
    gaps = [(spot, view, None, ABSENT) for _, _, _, view, spot in absent[:RINGED]]
    groups = [turns, gaps, thin]
    count = 2 if clay and across < 1080 else 3
    chosen = [group[i] for i in range(RINGED) for group in groups if i < len(group)][:count]
    if not chosen:
        return []
    return [close_row(parts, clay, chosen, across)]


def close_row(parts, clay, chosen, across):
    # Use the screen density at 35 cm, enlarging whole pixels just as in turnaround-sheet.
    pixels = min(96, (max(across, 700) // (len(chosen) * (2 if clay else 1)) - 14) // 3)
    size = (pixels, pixels)
    height = 2 * 0.35 * np.tan(np.radians(LENS / 2)) * pixels / SCREEN[1]
    row, place = [], placed(parts)
    for point, view, side, color in chosen:
        yaw, up = np.degrees([np.arctan2(view[0], view[2]), np.arcsin(np.clip(view[1], -1, 1))])
        camera = Camera(yaw, up, tuple(point), height)
        light = LIGHT if side is None else np.r_[unit((side @ camera.axes())[:2]), 0.4]
        label = "Shading" if color == SHADING else "Mesh"
        for model, caption in ((clay, "Clay"), (parts, f"{label}  {place(point)}")):
            if model:
                here = [p.within(camera, size) for p in model]
                picture, = draw_each(here, camera, size, [(light, None)], hollows=color == CREASE)
                row.append((on_paper(enlarged(picture, 3)), (caption, color)))
    return row


def file_summary(args, parts):
    stage = args and args.stage or CLAY[-1]
    clay = getattr(args, "clay", None)
    if clay and stage != "mesh":
        raise Unreadable("--clay needs --stage mesh.")
    cameras, size = frame(parts, VIEWS, 420)
    low, high = bounds(parts)
    approved, creases, absent, omitted = [], [], [], []
    selection = None
    if clay:
        approved = read(clay)
        if only := getattr(args, "only", None):
            # As in Turnaround sheet, a name can select a group in either file.
            # A bad name need not prevent the rest of the mesh checks.
            try:
                approved = [approved[i] for i in named(only, approved)]
            except Unreadable as error:
                approved = []
                selection = (f"--clay: {error} Choose a name that exists in both files, or leave out --only.", LOOK)
            else:
                selection = (f"Clay parts selected by --only: {listed(p.title for p in approved)}. "
                             "If the clay and mesh are split differently, compare the whole model without --only.", QUIET)
                picked = {id(p) for p in parts}
                omitted = [p for p in parts[0].file.model if id(p) not in picked]
    if approved:
        reference = Faces(np.concatenate([p.points[p.faces] for p in approved]))
        compared, skipped, gap, sizes = on_clay(parts, reference)
        absent = missing_clay(parts, approved, reference, sizes, compared, omitted)
        creases = new_creases(parts, approved, (high - low).max(), compared, reference)
        del reference
    total, creases = len(creases), creases[:RINGED]
    marked = already_ringed(creases) if creases else None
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
        if marked and thin:
            thin = [(t, side) for t, side in thin if not marked(p.title, t)]
        checked.append((len(np.unique(shape)), around, wrong and f"{wrong}.", len(thin) and scratches([t for t, _ in thin], place)))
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
        sound = "flipped or crossing faces." if creases else "flipped, folded or crossing faces."
        facts.append(("No " if is_open else "Every surface is closed, with no ") + sound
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
    candidates = sorted((spot for p in parts for spot in isolated_shading(p)), key=lambda spot: -spot[0])
    shading = shading_views(parts, candidates) if candidates else []
    if shading:
        place = placed(parts)
        where = listed(f"{name} near {place(point)} ({length(point[1] - low[1])} above the bottom)" for _, name, point, *_ in shading)
        more = f" Showing {len(shading)} of {len(candidates):,}." if len(shading) < len(candidates) else ""
        facts.append((f"Stored shading turns away on {where} where the surface is smooth.{more} "
                      "Look for a dark slit; recompute stored normals on the finished mesh after thinning triangles.", SHADING))
        rings += [(np.tile(point, (3, 1)), 0.6, SHADING) for _, _, point, *_ in shading]
    checks = []
    if selection:
        facts.append(selection)
    if approved:
        if skipped:
            facts.append((f"Not compared with the clay (no clay lies there): {listed(skipped)}. "
                          "Check that --clay is the right file in the same pose and place, unless the part has no clay.", LOOK))
            if compared:
                facts.append(f"Compared parts: {listed([p.title for p in compared])}.")
        if compared and not creases:
            facts.append("Compared with the clay: no sharp turns on smooth clay.")
        if gap > 1e-6 * (high - low).max():
            facts.append(f"Mesh points are {length(gap, 2)} from the clay on average.")
    if creases:
        note = "Sharp turns where the clay is smooth (not faults by themselves)."
        if total > RINGED:
            note = f"{total:,} sharp turns where the clay is smooth (sharpest {RINGED} listed; not faults by themselves)."
        facts.append((f"{note} Check each up close with glopper tool turnaround-sheet and its --around values.", CREASE))
        place = placed(parts)
        for name, angle, edges, _ in creases:
            points = edges.reshape(-1, 3)
            center = (points.min(0) + points.max(0)) / 2
            height = 6 * np.linalg.norm(points - center, axis=1).max()
            checks.append((f"{name}, {angle:.0f} degrees. --around {place(center)} {height:.3g}", CREASE))
            rings.append((np.concatenate([edges, edges.mean(1, keepdims=True)], 1).reshape(-1, 3), 0.6, CREASE))

    def in_frame(projected):
        return ((projected[:, :2] >= 0) & (projected[:, :2] < size)).all(1)

    omissions, pink = [], []
    if absent:
        place = placed(parts)
        note = "Visible clay with no mesh there (not faults by themselves)."
        if len(absent) > RINGED:
            note = f"{len(absent):,} places of visible clay with no mesh there (farthest {RINGED} listed; not faults by themselves)."
        facts.append((f"{note} Compare side by side with glopper tool turnaround-sheet --earlier CLAY.glb and the --around and --angle values below.", ABSENT))
        for name, distance, points, direction, _ in absent[:RINGED]:
            center = (points.min(0) + points.max(0)) / 2
            height = 6 * np.linalg.norm(points - center, axis=1).max()
            yaw, up = np.degrees([np.arctan2(direction[0], direction[2]), np.arcsin(np.clip(direction[1], -1, 1))])
            # Keep the mesh large enough to read even when the clay is far outside it.
            outside = ""
            if any(in_frame(camera.project(points, size)).any() for camera in cameras):
                pink.append((np.repeat(points, 3, 0), 0.6, ABSENT))
            else:
                outside = " Outside all four views."
            omissions.append((f"{name}, clay {length(distance)} from nearest mesh.{outside} --around {place(center)} {height:.3g} --angle {yaw:.1f} {up:.1f}", ABSENT))
    for edges, _ in sorted(holes, key=lambda one: -one[1])[:RINGED]:
        rings.append((np.concatenate([edges, edges.mean(1, keepdims=True)], 1).reshape(-1, 3), 0.6, LOOK))
    thin = []
    if shine:
        triangles, beside = map(np.array, zip(*(item for group in shine.values() for item in group)))
        order = np.argsort(-np.linalg.norm(triangles - np.roll(triangles, 1, 1), axis=2).max(1), kind="stable")[:RINGED]
        worst = triangles[order]
        for view in thin_views(parts, worst, beside[order]):
            if all(np.linalg.norm(view[0] - point) > (high - low).max() / 50 for point, *_ in thin):
                thin.append(view)
                if len(thin) == 3:
                    break
        rings += [(*spot, SHINES) for spot in faults({THIN: worst}, (high - low).max() / 50)]
    # A missing piece often lies in an opening. Draw it over the opening's ring.
    rings += pink
    tiles = []
    for camera in cameras:
        tile = on_paper(draw(parts, camera, size))
        near = rings and closeness(parts, camera, size, (0, 0, *size), size)
        for spot, least, color in rings:
            spot = camera.project(spot, size)
            across, down, close = (spot[2::3] * [1, 1, size[1] / camera.height]).T
            inside = in_frame(spot[2::3])
            if not inside.any():
                continue
            seen = close[inside] > near[down[inside].astype(int), across[inside].astype(int)] - 1
            mark(tile, spot, color, dashed=seen.mean() < least)
        tiles.append((tile, camera.label))
    more = "Middle and size (wide, tall, deep) are in meters."
    words = "\n".join(f if isinstance(f, str) else f[0] for f in [*facts, *checks, *omissions, *about, more, *lines])
    if rings:
        what = ["Red rings mark each fault."] * bool(spots) + [f"Blue rings mark {f'the {RINGED} widest openings' if len(holes) > RINGED else 'each opening'}."] * bool(holes)
        what += [f"Purple rings mark {f'the {RINGED} longest thin triangles' if sum(map(len, shine.values())) > RINGED else 'each thin triangle'}."] * bool(shine)
        what += [f"Orange rings mark {f'the {RINGED} sharpest turns' if total > RINGED else 'each sharp turn'}."] * bool(creases)
        what += ["Green rings mark the points to check for dark slits."] * bool(shading)
        if pink and len(pink) < len(omissions):
            what.append("Pink rings mark the listed spots in these views where visible clay has no mesh.")
        elif pink:
            what.append(f"Pink rings mark {f'the {RINGED} farthest spots' if len(absent) > RINGED else 'each spot'} where visible clay has no mesh.")
        facts.append(f"{' '.join(what)} A dashed ring means it is partly or fully hidden.")
    across = sum(tile.width + 14 for tile, _ in tiles) - 14
    lists = [(checks, "Sharp turns")] * bool(checks) + [(omissions, "Missing from mesh")] * bool(omissions) + [(about, "Materials")] * bool(about) + [(lines, f"Parts. {more}")]
    details = close_ups(parts, approved, creases, absent, thin, across)
    if details:
        facts.append("Close-ups center on selected spots at 35 cm scale, enlarged 3 times (side-lit for turns and thin triangles, normal light for missing clay).")
    if shading:
        details.append(close_row(parts, [], [(point, way, side, SHADING) for _, _, point, way, side in shading], across))
        facts.append("Green captions show side-lit close-ups at 35 cm scale, enlarged 3 times.")
    rows = [tiles, *details, *([(columns(some, across), title)] for some, title in lists)]
    return page("File summary", facts, rows), words, not (spots or plain or missing or broken)


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--clay", type=Path, nargs="+", metavar="CLAY.glb", help="with --stage mesh, approved clay in the same pose and place, to ring sharp turns on smooth clay and visible clay missing from the mesh")
    ap.add_argument("--stage", choices=[*CLAY, "mesh", *TEXTURED], help="what to inspect the model as: blockout or refine for closed, plain clay, mesh for a Game mesh, which may be open, and surface, rig or lod for Materials, Rigging and LODs, which also have textures. Without it, the model is inspected as clay")
    run(file_summary, ap, moves=True)
