"""Find where parts overlap, touch or almost touch, and show the spots most worth a look first.

glopper tool part-contacts BODY.glb COAT.glb STRAP.glb --out contacts.png [--near 0.02] [--page 2]
glopper tool part-contacts MODEL.glb --out contacts.png [--only Coat Strap]
glopper tool part-contacts MODEL.glb --posed CROUCH.glb RUN.glb --out poses.png

With several files, each file counts as one part; with one file, each named part counts as one part. Only different parts
are compared. Pass one part alone, or name it with --only, to compare the separate shapes inside it, even if they have no
names of their own.

A model with hundreds of shapes, such as hair, takes a few minutes, and all its pages in one run up to a quarter of an hour.
Name the parts you need with --only to make it quick.

By default, every page with pairs that matter (1 to 3 below) is drawn. The rest (4 below) is only listed in words, without
locations, and the output says how many pages were not drawn and which --page gets them. Pass --page to draw only the pages
you name.

Spots appear in priority order (up to 8 per page; use --only to focus on specific parts):
  1. Open ends that stop short: flat cut ends (such as a hair lock root or strap end) stopping just short of another part
     with a visible gap.
  2. Parts touching nothing, shown beside their nearest neighbor. That is right for what is meant to hang or turn free.
  3. What is unlike the rest between every two parts, closest to touching first. Contacts float near, touch, overlap or are
     wholly inside. What only a few of them do comes here whole, as one buried rivet of sixteen. Of what many do, the
     narrowest and widest gap and the shallowest and deepest overlap come here, with any few that stand apart from the
     rest. So does everything that comes out on the other side, as a knee through cloth or a pin through a plate.
  4. All other pairs between the same parts, such as the rest of forty locks of hair on one head. The page says where they
     start and what they do. When there are more than eight, they are grouped by part in the printed list (showing the
     smallest and largest gap or depth), and a text file beside the picture lists every pair on its own line. Skim them too,
     all in one run with --page 6-12: a rivet in the wrong place looks like all others here. Many are drawn small on a page,
     beside those that do the same. Name two parts with --only to see them large.

A line "Not near ..." names the few shapes of a part that stay away from what the rest of it meets, as one lifted scale of
many. That is right for what sits on its own part, as the sole of a boot. To see one, name both with --only and a larger
--near. It names none when more than a quarter of the part's shapes or more than eight are that far away, or when a part's
shapes are spread over several others.

No open ends on page 1 does not mean all contacts are right: rounded tips that stop short, wide flat ends that leave only a
thin slit, cloth standing off all around, and clay that bulges through cloth without a separate patch showing do not
appear first. Overlap depth is the farthest point of one part's surface inside the other. Compare every contact against the
reference; the tool only measures.

With --posed POSE.glb ..., the tool compares the model with poses of it, each saved as a still model whose parts have the
same names, as glopper tool poses --stills does. Only what changes between two parts is listed, each once, with the pose
where it is largest:
  1. Hidden ends that show: a flat or open end that other parts cover at rest and that can be seen in a pose, as the top of a
     leg that comes out from under a coat.
  2. Parts that come out through others: what lies under a part at rest is in front of the same place in a pose, as a shin
     that comes out through the front of a boot. The overlap can be as deep as before.
  3. Lost contacts: parts that touch or overlap at rest and stand apart in a pose, as a button that floats off.
  4. Parts that go wholly inside another, as a button that sinks in.
  5. Overlaps that are new or deeper. Bends and loose cloth do this on purpose.
A rounded end is not found. The first two are only looked for where a pose keeps the same triangles. The points may be stored
in another order. For measuring, small openings get a flat lid. Sheets that are open all around cannot be measured.
"""
from hold_back import THREADS  # before NumPy

import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import lru_cache
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np
from manifold3d import Error, Manifold, Mesh64
from PIL import Image

from cross_sections import COLORS, SIZE, cut_picture
from file_summary import CROSSING, placed
from model import Unreadable, bounds, facing, file_names, joined, listed, on_face, read, unit
from picture import PAPER, TROUBLE, Camera, closeness, command, draw, in_rows, length, mark, on_paper, page, run, step, will_save
from surface import EXACT, surface

NEAR = 0.01      # of the model's longest side
AT_ONCE = 20_000  # pairs of a point and a face worked on together. More are split into points closer together first
PAIRS = 8        # on one page
SMALL = 24       # on one page of the rest
STATES = ["only near", "touching", "overlapping", "wholly inside"]
JUMP = 2         # times as deep or as far off as the next: the few beyond it stand apart from the rest
SLIVER = 64      # of the distance looked at: what is thinner does not come out on the other side
MANY = 200       # shapes, from which on it takes minutes
SAME = 1000      # what two solids share is this much deeper than either goes under the other when they are the same
SHARP = 40       # degrees a surface turns by at the rim of an end
SPOTS = 64       # looked at on every end
ROUNDS = 4       # of a closer look around the deepest or narrowest spot
KEPT = 64        # faces in each
CHANGE = 1 / 1000  # of the model's longest side: poses are not compared any finer, and parts closer than this touch
SHOWS = 0.1      # of an end, from which on it counts as showing
SPREAD = 200     # spots along the model's longest side, on all skin that can lie over another part
LOOSE = 1 / 20   # of the model's longest side: what lies farther under a part's skin, or comes farther out of it, is not looked for
WORST = 4        # changes on one page
VIEWS = [(yaw, elevation) for elevation in (15, -30, 50) for yaw in range(0, 360, 45)]


def nearest(points, corners):
    """The place on these faces that is nearest to each point."""
    return nearest_face(points, corners)[0]


def nearest_face(points, corners):
    """The same, and which face it is on."""
    middle, found, faces = corners.mean(1), np.empty_like(points), np.empty(len(points), int)
    reach, hair = np.linalg.norm(corners - middle[:, None], axis=2).max(1), 1e-9 * max(np.ptp(points, 0).max(), 1e-300)
    waiting = [(np.arange(len(points)), np.arange(len(corners)))]
    while waiting:  # points close together, so most faces are too far for all of them
        rows, close = waiting.pop()
        some = points[rows]
        center = (some.min(0) + some.max(0)) / 2
        away = np.linalg.norm(middle[close] - center, axis=1)
        close = close[away - reach[close] <= away.min() + 2.001 * np.linalg.norm(some - center, axis=1).max() + hair]
        if len(rows) > 8 and len(rows) * len(close) > AT_ONCE:
            along = np.argsort(some[:, np.ptp(some, 0).argmax()])
            waiting += [(half, close) for half in np.array_split(rows[along], 2)]
            continue
        for few in np.array_split(np.arange(len(rows)), len(rows) * len(close) // (100 * AT_ONCE) + 1):
            away = np.linalg.norm(some[few, None] - middle[close], axis=2)
            row, face = np.nonzero(away - reach[close] <= away.min(1, keepdims=True) * (1 + 1e-9))
            places = on_face(some[few[row]], *corners[close[face]].transpose(1, 0, 2))
            order = np.lexsort((np.linalg.norm(places - some[few[row]], axis=1), row))
            best = order[np.unique(row[order], return_index=True)[1]]
            found[rows[few]], faces[rows[few]] = places[best], close[face[best]]
    return found, faces


def skin(solid):
    """The solid with its own shapes merged, so no face buried inside it counts as its surface. Clay is where there are more shapes than hollows."""
    shapes = solid.decompose()
    meshes = [shape.to_mesh64() for shape in shapes if shape.volume() < 0]
    hollows = [Manifold(Mesh64(np.array(m.vert_properties), np.array(m.tri_verts[:, ::-1], order="C"))) for m in meshes]

    def shared(some):
        """Where at least one of them is, at least two, and so on, up to one more than there are hollows."""
        levels = [Manifold()] * (len(hollows) + 1)
        for shape in some:
            for n, level in enumerate(levels):
                if shape.is_empty():
                    break
                levels[n], shape = level + shape, level ^ shape
        return levels
    return sum((clay - hollow for clay, hollow in zip(shared(s for s in shapes if s.volume() > 0), shared(hollows))), Manifold())


def measurable(part):
    """The part as a solid without the faces buried inside it, or None if its surface is open or broken. Also how many shapes it has."""
    points, faces = part.welded
    solid = Manifold(Mesh64(points, faces.astype("u8")))
    found, shape = surface(part)
    count = max(1, sum(s.volume() > 0 for s in solid.decompose()))
    if solid.status() != Error.NoError or any(len(v) for k, v in found.items() if k != CROSSING):
        return None, count
    return skin(solid) if np.ptp(shape) else solid, count


def corners(solid):
    mesh = solid.to_mesh64()
    return mesh.vert_properties[:, :3][mesh.tri_verts.astype(int)]


def search(solid, measure):
    """The point on the solid's surface where `measure` is largest, in the middle if there are many, and the first points tried with their measures."""
    cell = np.ptp(np.reshape(solid.bounding_box(), (2, 3)), 0).max() / 16
    faces = corners(solid.refine_to_length(cell))
    # In a thin sheet every corner is on one side or the other, and only the middles of the edges are in between.
    points = np.concatenate([faces, (faces + np.roll(faces, 1, 1)) / 2]).reshape(-1, 3)
    tried, most = None, -np.inf
    for fine in (cell, cell / 4, cell / 16):
        first, cells = np.unique(np.round(points / fine), axis=0, return_index=True, return_inverse=True)[1:]
        some, cells = points[first], cells.ravel()
        far = measure(some)
        tried = tried or (some, far)
        if far.max() > most:
            most, top = far.max(), some[far >= far.max() - 0.01 * abs(far.max()) - 1e-12]
        # Nowhere does the measure change faster than the place does, so most of the rest cannot win.
        points = points[far[cells] + np.linalg.norm(points - some[cells], axis=1) > most + 0.01 * abs(most)]
        if not len(points):
            break
    middle = top[np.linalg.norm(top - top.mean(0), axis=1).argmin()]
    # Between the points tried it can be a little more, so the faces around the best one are cut into four again and again.
    for _ in range(ROUNDS):
        faces = faces[np.linalg.norm(faces - middle, axis=2).min(1).argsort()[:KEPT]]
        halves = (faces + np.roll(faces, -1, 1)) / 2
        some = np.unique(halves.reshape(-1, 3), axis=0)
        far = measure(some)
        if far.max() > most + 0.001 * abs(most):
            most, middle = far.max(), some[far.argmax()]
        faces = np.concatenate([halves, *(np.stack([faces[:, n], halves[:, n], halves[:, n - 1]], 1) for n in range(3))])
    return middle, *tried


def separate(part):
    """Every shape in a part as a part of its own, the largest first. A hollow stays with the smallest shape around it."""
    points, faces = part.places
    shape = np.full(len(faces), -1)
    shape[part.whole] = surface(part)[1]
    a, b, c = points[faces].transpose(1, 0, 2)
    volume = {n: (a * np.cross(b, c)).sum(1)[shape == n].sum() / 6 for n in np.unique(shape[part.whole])}

    def clay(n, way=1):
        return Manifold(Mesh64(points, faces[shape == n][:, ::way].astype("u8", order="C")))
    for hollow in [n for n in volume if volume[n] < 0]:
        around = [(not (clay(hollow, -1) - clay(n)).is_empty(), volume[n], n) for n in volume if volume[n] > 0]
        if around:
            shape[shape == hollow] = min(around)[2]
            del volume[hollow]
    rows = [shape == n for n in sorted(volume, key=lambda n: -volume[n])]
    names = [f"{part.title} {n}" for n in range(1, len(rows) + 1)]
    return [replace(part, name=name, title=name, faces=part.faces[some], normals=None if part.normals is None else part.normals[some],
                    two_sided=None if part.two_sided is None else part.two_sided[some], group=(name, name)) for name, some in zip(names, rows)]


def ends(solid, least=None, spots=SPOTS):
    """Every small flat side of a solid with a sharp rim, but not the long edge of a sheet: spots spread evenly over it, the way it faces at each,
    and how wide it is. With `least`, every flat side that is wider than that."""
    mesh = solid.to_mesh64()
    points, faces = mesh.vert_properties[:, :3], mesh.tri_verts.astype(int)
    way = facing(points, faces)
    area, way = np.linalg.norm(way, axis=1) / 2, unit(way)
    sides = np.sort(np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2), 1)
    order = np.lexsort(sides.T).reshape(-1, 2)  # in a closed solid, two sides share each edge
    pairs, long = order // 3, np.linalg.norm(np.subtract(*points[sides[order[:, 0]]].transpose(1, 0, 2)), axis=1)
    sharp = (way[pairs[:, 0]] * way[pairs[:, 1]]).sum(1) < np.cos(np.radians(SHARP))
    side = joined(len(faces), pairs[~sharp])
    size, rim = np.bincount(side, area, len(faces)), np.bincount(side[pairs[sharp]].ravel(), np.repeat(long[sharp], 2), len(faces))
    flat = np.linalg.norm([np.bincount(side, area * x, len(faces)) for x in way.T], axis=0)
    step = np.arange(spots) + 0.5  # so none lies on a corner
    u, v = np.sqrt(step * 0.7548776662 % 1), step * 0.5698402910 % 1  # fills any triangle evenly
    fits = (rim ** 2 < 40 * size) & (size < area.sum() / 10) if least is None else 4 * size > least * rim  # a square has 16
    for n in np.flatnonzero((rim > 0) & fits & (flat > 0.9 * size)):
        rows = np.flatnonzero(side == n)
        rows = rows[np.searchsorted(np.cumsum(area[rows])[:-1], step / spots * size[n])]
        yield np.einsum("ij,ijk->ik", np.stack([1 - u, u * (1 - v), u * v], 1), points[faces[rows]]), way[rows], 4 * size[n] / rim[n]


def inside(spots, clay):
    """Which of these spots are inside the clay."""
    low, high = np.reshape(clay.bounding_box(), (2, 3))
    found = ((spots > low) & (spots < high)).all(1)
    way = (high - low).max() * np.array([2, 0.02, 0.03])  # a little off, so no edge or flat side lies along it. Any more would be slow
    for n in np.flatnonzero(found):
        hit = clay.ray_cast(tuple(spots[n]), tuple(spots[n] + way))
        found[n] = bool(hit) and np.dot(hit[0].normal, way) > 0
    return found


def sight(solids):
    """The box around every solid, and a function that finds the first surface of every solid on the way out from a place: how far off it is, and which
    one it is."""
    names, boxes = list(solids), np.array([np.reshape(s.bounding_box(), (2, 3)) for s in solids.values()])

    def met(start, way, far):
        sides = np.sort((boxes - start) / np.where(way, way, 1e-300), 1)  # where the way goes into each box and out again
        for n in np.flatnonzero(np.maximum(sides[:, 0].max(1), 0) <= np.minimum(sides[:, 1].min(1), far)):
            if hits := solids[names[n]].ray_cast(tuple(start), tuple(start + far * way)):
                yield hits[0].distance * far, names[n]
    return boxes, met


def open_ends(number, solids, parts, near):
    """The ends of a solid that stop short of another part and show: which part, the gap, both ends of it, no overlaps, and the spots that show."""
    names, boxes, met = list(solids), *sight(solids)
    exact, far = 4 * EXACT * np.abs(boxes).max(), 2 * np.ptp(boxes, (0, 1)).max()
    others = boxes[[parts[n].group != parts[number].group for n in solids]]
    looks = [Camera(*view).axes()[:, 2] for view in VIEWS]
    for spots, ways, wide in ends(solids[number]):
        reach = min(near, wide)  # farther off than it is wide, an end is just free
        if wide < near / 4 or not (np.maximum(others[:, 0] - spots.max(0), spots.min(0) - others[:, 1]).max(1) < reach).any():
            continue
        out, short = spots + ways * exact, []
        free = np.full(len(out), True)
        for n in np.flatnonzero((np.maximum(boxes[:, 0] - out.max(0), out.min(0) - boxes[:, 1]) < 0).all(1)):
            free &= ~inside(out, solids[names[n]])
        for spot, way in zip(out[free], ways[free]):
            gap, other = min(met(spot, way, reach), default=(far, number))
            if parts[other].group != parts[number].group:
                short.append((spot, way, gap, other))
        if len(short) < max(free.sum() / 2, SPOTS / 8):  # most of what is not buried has to face the other part, and most of that gap has to show
            continue
        # A slit that shows only from exactly along it is a close fit.
        seen = [(spot, other) for spot, way, gap, other in short if any(abs(way @ look) > 0.1 and not any(met(spot + way * gap / 2, look, far)) for look in looks)]
        if len(seen) >= max(len(short) / 2, SPOTS / 8):
            other = Counter(other for _, other in seen).most_common(1)[0][0]
            spots = np.array([spot for spot, which in seen if which == other])
            there = nearest(spots, corners(solids[other]))
            gap = np.linalg.norm(there - spots, axis=1)
            middle = gap.argsort()[len(gap) // 2]
            yield other, (gap[middle], spots[middle], there[middle], 0, spots)


def comes_out(one, two, least):
    """Where a solid goes through another and shows again behind it: a place on every piece that is cut off when the other is taken away, without the
    largest of each shape. Slivers do not count."""
    def pieces(solid):
        return sorted((p for p in solid.decompose() if 2 * p.volume() > least * p.surface_area()), key=lambda p: -p.volume())
    shapes = one.decompose()
    if min(shape.volume() for shape in shapes) < 0:  # a hollow belongs to the shape around it
        shapes = [one]
    spots = [corners(piece) for shape in shapes for piece in pieces(shape - two)[len(pieces(shape)):]]
    return [nearest((c.min((0, 1)) + c.max((0, 1)))[None] / 2, c)[0] for c in spots]


def reachable(low, high, corners):
    """The faces that can be the nearest to a place in this box."""
    middle = corners.mean(1)
    away = np.linalg.norm(middle - (low + high) / 2, axis=1)
    return corners[away - np.linalg.norm(corners - middle[:, None], axis=2).max(1) <= away.min() + 1.001 * np.linalg.norm(high - low)]


def few(things):
    """How many of these are few enough to be odd."""
    return min(len(things) // 4, PAIRS)


def unlike(some, states, sizes):
    """Which of the pairs between two parts are unlike the rest. `some` is sorted by size. What at most a quarter of them do comes whole. Of what more
    do, both ends come, with the few beyond a clear jump, and any few in the middle with a clear jump on both sides."""
    found = []
    for state, name in enumerate(STATES):
        alike = [pair for pair in some if states[pair] == state]
        if len(alike) <= few(some):
            found += alike
        elif name == "touching":
            found.append(alike[0])
        else:
            for line in (alike, alike[::-1]):
                jumps = [max(a, b) / min(a, b) for a, b in pairwise(sizes[pair] for pair in line[:few(alike) + 1])]
                found += line[:max((n for n, jump in enumerate(jumps, 1) if jump > JUMP), default=1)]
            jumps = [0, *(n for n, (a, b) in enumerate(pairwise(sizes[pair] for pair in alike), 1) if b > JUMP * a), len(alike)]
            found += [pair for a, b in pairwise(jumps) if b - a <= few(alike) for pair in alike[a:b]]
    return found


def apart(one, two, near):
    """How far apart two solids are, or `near` if that is less. It looks close by first, as looking far is slow on fine clay."""
    for part in (64, 16, 4, 1):
        if (gap := one.min_gap(two, near / part)) < near / part:
            break
    return gap


def contact(one, two, near):
    """How two solids meet, or None if they are not near: the gap or minus the depth, both ends of it, how many places overlap, and where to look.

    Solids that overlap completely, with one surface on the other, count no places.
    """
    a, b = corners(one), corners(two)
    exact = EXACT * max(np.abs(a).max(), np.abs(b).max())

    def deepest(solid):
        here, tried, deep = search(solid, lambda points: np.max([np.linalg.norm(nearest(points, c) - points, axis=1) for c in skins], 0))
        there = max((nearest(here[None], c)[0] for c in skins), key=lambda p: np.linalg.norm(p - here))
        rim = tried[deep < exact]  # where one surface goes under the other
        return -np.linalg.norm(there - here), here, there, rim if len(rim) else here[None]
    shared = one ^ two
    if not shared.is_empty():
        low, high = np.reshape(shared.bounding_box(), (2, 3))
        skins = [reachable(low, high, c) for c in (a, b)]
        *found, rim = deepest(shared)
        if -found[0] < (high - low).min() / SAME:  # maybe one surface lies on the other. Then only slices of what they share show how deep it is
            along = np.eye(3)[(high - low).argmax()]
            thick = (high - low) * (1 - along * 15 / 16)
            slices = sum((Manifold.cube(thick).translate(low + 2 * n * thick * along) for n in range(8)), Manifold())
            *inner, around = deepest(shared ^ slices)
            if inner[0] < min(SAME * found[0], -exact):
                return *inner, 0, around
        if -found[0] > exact:
            return *found, len(shared.decompose()), rim
    gap = apart(one, two, near)
    if gap >= near:
        return None
    low, high = np.reshape(two.bounding_box(), (2, 3))
    close = one ^ Manifold.cube(high - low + 2 * near).translate(low - near)
    here, *_ = search(close, lambda points: -np.linalg.norm(nearest(points, b) - points, axis=1))
    a, b = (reachable(here - near, here + near, c) for c in (a, b))
    for _ in range(20):  # back and forth to the narrowest spot
        there = nearest(here[None], b)[0]
        here = nearest(there[None], a)[0]
    return gap if gap > exact else 0, here, there, 0, (here + there)[None] / 2


def fact(amount, places, inside):
    """What was measured, in words. `inside` is "first" or "second" if that part lies inside the other."""
    size = length(abs(amount), 2)
    if not amount:
        return "touching"
    if amount > 0:
        return f"{size} gap"
    if not places:
        return f"overlap completely, up to {size} deep"
    if inside:
        return f"{inside} is inside {'second' if inside == 'first' else 'first'}, up to {size} deep"
    return f"overlap in {places} places, up to {size} deep" if places > 1 else f"overlap {size} deep"


def close_ups(pair, found, whole, paint=COLORS, size=SIZE, like=None, wide=None):
    """The two parts around their contact in clay, from the side that shows it best, and cut straight down through it. Also the camera,
    and what to say below the cut. `like` has the camera and the height of the cut of another picture to be set beside, and `wide` how much to show."""
    amount, here, there, _, rim = found
    middle, way = (here + there) / 2, unit(there - here)
    tall = np.clip(10 * abs(amount), whole / 40, max(whole / 8, 3 * abs(amount)))
    # The cut is as close as the gap or overlap needs. The clay also has room for all of the smaller part, up to a third of the model.
    # Where one part hides the other, it steps back until both show, or until all of both fits.
    small, large = sorted(2.2 * np.linalg.norm(p.points[p.faces].reshape(-1, 3) - middle, axis=1).max() for p in pair)
    close, wide = wide, wide or max(3 * tall, min(small, whole / 3))
    tall = min(tall, wide)

    def both_shown(view):
        """How much of the part that shows least is in sight, where 1 is enough."""
        camera, size = Camera(*view, tuple(middle), wide), (48, 48)
        one, two = (closeness([p.within(camera, size)], camera, size, (0, 0, *size), size) for p in pair)
        # Enough is a twentieth of the picture, or all of a part that is smaller than that. A part too thin to draw here is not counted as hidden.
        return min([1, *((a > b).sum() / min(np.isfinite(a).sum(), a.size / 20) for a, b in ((one, two), (two, one)) if np.isfinite(a).any())])

    def spot_shown(view):
        """How much of the spot is in sight, best seen from the side."""
        camera, size = Camera(*view, tuple(middle), close or 3 * tall), (96, 96)
        spots = camera.project(rim, size)
        spots = spots[((spots[:, :2] >= 0) & (spots[:, :2] < 96)).all(1)]
        near = closeness([p.within(camera, size) for p in pair], camera, size, (0, 0, *size), size)
        seen = spots[:, 2] * 96 / camera.height > near[spots[:, 1].astype(int), spots[:, 0].astype(int)] - 1.5
        return seen.sum() / len(rim) - 0.3 * abs(way @ camera.axes()[:, 2])

    if like:
        (yaw, elevation, wide), tall = like
    while not like and max(both := [both_shown(view) for view in VIEWS]) < 0.5 and not close and wide < large:
        wide = min(1.5 * wide, large)
    if not like:
        yaw, elevation = VIEWS[max(range(len(VIEWS)), key=lambda n: spot_shown(VIEWS[n]) + 0.3 * both[n])]
    camera = Camera(yaw, elevation, tuple(middle), wide)
    across = np.cross(way, (0, 1, 0)) if np.hypot(way[0], way[2]) > 0.1 else np.array([0, 0, 1])
    across = across * (1 if across @ camera.axes()[:, 2] >= 0 else -1)  # from the same side as the clay
    side = Camera(np.degrees(np.arctan2(across[0], across[2])), 0, tuple(middle), tall)
    ends = np.stack([here, there])
    tile = on_paper(draw([p.within(camera, (size, size)) for p in pair], camera, (size, size), paint=paint))
    mark(tile, camera.project(ends, tile.size))

    near, cuts = size // 20, []

    def shown(insides):
        """How much of the picture beside the spot both parts are in, or for a gap, how much of one is at each end of it."""
        spots = side.project(ends, (2 * size, 2 * size))[:, :2].astype(int)
        one, two = ([inside[max(y - near, 0):y + near, max(x - near, 0):x + near] for x, y in spots] for inside in insides)
        return (one[0] & two[0]).sum() if amount < 0 else max(min(one[0].sum(), two[1].sum()), min(two[0].sum(), one[1].sum()))
    # A spot at the very edge of a part has no clay on one side, so the cut moves over by up to as much as it is deep until it shows both parts.
    alone = [replace(p, group=(n,)) for n, p in enumerate(pair)]  # two parts of one group would share a color
    for over in (0, *(way / 2 ** n for n in range(5, -1, -1) for way in (1, -1))):
        cut, _, insides, _ = cut_picture(alone, side, middle @ side.axes()[:, 2] + over * abs(amount), paint, size=size)
        cuts.append((shown(insides), cut))
        if cuts[-1][0] > near ** 2 / 2:
            break
    clay, cut = max(cuts, key=lambda c: c[0])
    mark(cut, side.project(ends, cut.size))
    cut.info["tall"] = tall
    return tile, cut, camera, f"Squares are {length(step(tall))}" + ". Too thin to show here" * bool(clay < near ** 2 / 10)


def not_measured(names):
    return f"Not measured (open or broken surface): {', '.join(names)}. See glopper tool file-summary.", TROUBLE


def closed_up(part):
    """The part with a flat lid on every opening, as where a hidden end was left open, so it can be measured. None if they are too large for that, as
    around a sheet of cloth."""
    points, faces = part.places
    ends = np.stack([faces[part.whole], np.roll(faces[part.whole], -1, 1)], 2).reshape(-1, 2)
    edge, count = np.unique(np.sort(ends, 1) @ [len(points), 1], return_inverse=True, return_counts=True)[1:]
    rim = ends[count[edge] == 1]
    if not len(rim):
        return part
    hole = np.unique(joined(len(points), rim)[rim[:, 0]], return_inverse=True)[1]
    middles = np.stack([np.bincount(hole, along) for along in points[rim[:, 0]].T], 1) / np.bincount(hole)[:, None]
    points, lids = np.concatenate([points, middles]), np.c_[rim[:, ::-1], len(points) + hole]
    skin, lid = (np.linalg.norm(facing(points, some), axis=1).sum() for some in (faces, lids))
    return replace(part, points=points, faces=np.concatenate([faces, lids]), normals=None, two_sided=None) if lid < skin / 2 else None


def follow(rest, posed):
    """The part at rest with every point where the pose has it, or None if the faces are not the same ones. The points can be stored in another order, or be
    split in other places: what counts is that the corners which share a place at rest still do."""
    if len(rest.faces) != len(posed.faces):
        return None
    (points, faces), corners = rest.places, posed.points[posed.faces].reshape(-1, 3)
    moved = np.empty_like(points)
    moved[faces.ravel()] = corners
    size = np.ptp(corners, 0).max()
    return replace(posed, points=moved, faces=faces) if np.abs(moved[faces.ravel()] - corners).max() < 1e-5 * size else None


def turned(rest, posed, exact):
    """How a part moved, if it kept its shape: a turn and a shift."""
    if posed is None:
        return None
    (a, b), used = (rest.places[0], posed.points), np.unique(rest.places[1])
    a, b = a[used], b[used]
    u, _, v = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0)))
    turn = (u @ np.diag([1, 1, np.sign(np.linalg.det(u @ v))]) @ v).T
    shift = b.mean(0) - turn @ a.mean(0)
    return (turn, shift) if np.abs(a @ turn.T + shift - b).max() < exact else None


class Pose:
    """The parts of a model in one pose, as solids where they can be measured, by the number each has in the rest model."""

    def __init__(self, name, parts, rest=None, exact=0):
        self.name, self.parts, self.solids, self.followed, self.moved = name, dict(parts), {}, {}, {}
        for n, part in self.parts.items():
            own = self.followed[n] = follow(rest.parts[n], part) if rest else part
            self.moved[n] = turned(rest.parts[n], own, exact) if rest else None
            if self.moved[n]:
                if n in rest.solids:
                    self.solids[n] = rest.solids[n].transform(np.c_[self.moved[n]])
                continue
            whole = closed_up(own or part)
            solid = whole and measurable(whole)[0]
            if solid:
                self.solids[n] = solid
        self.boxes, self.met = sight(self.solids)
        self.box = dict(zip(self.solids, self.boxes))

    @lru_cache(None)
    def closed(self, n):
        """The part with lids, and with its points and faces as at rest."""
        return closed_up(self.followed[n])

    def at(self, n, face, share):
        """Where spots of a part are, by the face each is on and where on it, and the way its skin faces there."""
        part = self.closed(n)
        faces = part.faces[face]
        return np.einsum("ij,ijk->ik", share, part.points[faces]), unit(facing(part.points, faces))

    def still(self, pair, rest, exact):
        """Whether two parts moved as one, so nothing between them changed."""
        one, two = (self.moved[n] for n in pair)
        if not (one and two):
            return False
        low, high = rest.box[pair[0]]
        spots = low + np.vstack([np.zeros(3), np.diag(high - low)])
        return np.abs(spots @ (one[0] - two[0]).T + one[1] - two[1]).max() < exact

    @lru_cache(None)
    def between(self, pair, least):
        """How two parts meet, as in `contact`, and how much of the smaller one is inside the other. None where they are farther apart than `least`."""
        one, two = (self.solids[n] for n in pair)
        (low, high), (start, end) = (self.box[n] for n in pair)
        if np.maximum(low - end, start - high).max() >= least or not (found := contact(one, two, least)):
            return None
        return found, (one ^ two).volume() / min(one.volume(), two.volume())


def hidden_ends(rest, exact, least):
    """Every flat side at rest that is inside other parts: its part, the part most of it is in, and on which faces its spots are and where on them."""
    for n, solid in rest.solids.items():
        for spots, ways, _ in ends(solid, least):
            out, within = spots + ways * exact, {}
            for m in np.flatnonzero((np.maximum(rest.boxes[:, 0] - out.max(0), out.min(0) - rest.boxes[:, 1]) < 0).all(1)):
                m = list(rest.solids)[m]
                within[m] = inside(out, rest.solids[m])
            if within and np.any(list(within.values()), 0).mean() > 1 - SHOWS:
                part = rest.closed(n)
                faces = part.points[part.faces]
                flat = np.linalg.norm(facing(part.points, part.faces), axis=1) > 0
                places, face = nearest_face(spots, faces[flat])
                face = np.flatnonzero(flat)[face]
                a, b, c = faces[face].transpose(1, 0, 2)
                across = np.cross(b - a, c - a)
                share = np.stack([(np.cross(p - places, q - places) * across).sum(1) for p, q in ((b, c), (c, a), (a, b))], 1) / (across ** 2).sum(1)[:, None]
                yield n, max(within, key=lambda m: within[m].sum()), spots, face, share


def in_sight(pose, spots, ways, exact):
    """Which of these spots on the skin can be seen from around the model."""
    out = spots + ways * exact
    far, looks = 2 * np.ptp(pose.boxes, (0, 1)).max(), [Camera(*view).axes()[:, 2] for view in VIEWS]
    free = np.full(len(out), True)
    for solid in pose.solids.values():  # these are not seen from anywhere, which is quicker to find this way
        free[free] = ~inside(out[free], solid)
    for n in np.flatnonzero(free):
        free[n] = any(ways[n] @ look > 0.1 and not any(pose.met(out[n], look, far)) for look in looks)
    return free


class Over:
    """Where parts lie over others at rest, to see in a pose where what was under a part comes out through it."""

    def __init__(self, rest, whole, exact):
        self.rest, self.whole, self.exact, self.near = rest, whole, exact, LOOSE * whole

    @lru_cache(None)
    def spots(self, n):
        """Spots spread evenly over a part: the face each is on and where on it."""
        part = self.rest.closed(n)
        area = np.linalg.norm(facing(part.points, part.faces), axis=1) / 2
        count = np.where(area > 0, np.ceil(area * (SPREAD / self.whole) ** 2), 0).astype(int)
        face = np.repeat(np.arange(len(count)), count)
        step = np.arange(len(face)) - np.repeat(np.cumsum(count) - count, count) + 0.5
        u, v = np.sqrt(step * 0.7548776662 % 1), step * 0.5698402910 % 1
        return face, np.stack([1 - u, u * (1 - v), u * v], 1)

    def skin(self, solid, spots, ways, outward):
        """Which spots have skin of a solid right in front of them, or right behind them, that faces the same way, and where it is."""
        way = ways if outward else -ways
        box = np.reshape(solid.bounding_box(), (2, 3))
        sides = np.sort((box[:, None] - spots) / np.where(way, way, 1e-300), 0)  # where each way goes into the box and out again
        found = []
        for k in np.flatnonzero((np.maximum(sides[0].max(1), 0) <= sides[1].min(1)) & (sides[0].max(1) < self.near)):
            hit = solid.ray_cast(tuple(spots[k] + self.exact * way[k]), tuple(spots[k] + self.near * way[k]))
            if hit and np.dot(hit[0].normal, ways[k]) > 0.5:
                found.append((k, hit[0].position))
        return [np.array(some) for some in zip(*found)] if found else None

    @lru_cache(None)
    def under(self, n, by):
        """The spots of a part that have another right under them at rest: the face each is on, where on it, and where the other is."""
        face, share = self.spots(n)
        found = self.skin(self.rest.solids[by], *self.rest.at(n, face, share), False)
        return found and (face[found[0]], share[found[0]], found[1])

    def comes_out(self, pose, n, by, least):
        """Where a part that lies under another at rest is in front of it in a pose, and in sight: how far, both ends of that, and all such spots."""
        if any(np.maximum(some.box[n][0] - some.box[by][1], some.box[by][0] - some.box[n][1]).max() > self.near for some in (self.rest, pose)):
            return None
        if not (known := self.under(n, by)):
            return None
        there, ways = pose.at(n, *known[:2])
        if not (found := self.skin(pose.solids[by], there, ways, True)):
            return None
        some, there = found[0], there[found[0]]
        places = nearest(there, corners(pose.solids[by]))
        gap = np.linalg.norm(places - there, axis=1)
        seen = gap > least
        seen[seen] = in_sight(pose, places[seen], unit(places - there)[seen], self.exact)
        if not seen.any():
            return None
        some, places, there, gap = some[seen], places[seen], there[seen], gap[seen]
        most, face, share, old = gap.argmax(), *(what[some] for what in known)
        spots = self.rest.at(n, face, share)[0]
        return (gap[most], places[most], there[most], 0, places), (-np.linalg.norm(old[most] - spots[most]), old[most], spots[most], 1, spots)


def across_poses(args, parts):
    """What changes between the parts from the rest model to each pose."""
    if args.near is not None:
        raise Unreadable("--near does not work with --posed. All changes are listed, however far apart the parts are.")

    def numbered(parts):
        count = Counter()
        for p in parts:
            count[p.path[1:]] += 1
            yield (p.path[1:], count[p.path[1:]]), p
    if len(parts) < 2:
        raise Unreadable("--posed compares parts with each other, and this model has only one.")
    known, whole = {key: n for n, (key, _) in enumerate(numbered(parts))}, np.ptp(bounds(parts), 0).max()
    least, exact, names, place = CHANGE * whole, 4 * EXACT * np.abs(bounds(parts)).max(), [p.title for p in parts], placed(parts)
    rest, poses, about, changes = Pose("at rest", enumerate(parts)), [], [], {}
    lost_track = {}
    if len(rest.solids) < 2:
        raise Unreadable(f"The surfaces of {listed(names)} are open or broken, so there is nothing to measure. See glopper tool file-summary.")
    over = Over(rest, whole, exact)
    hidden = list(hidden_ends(rest, exact, NEAR / 4 * whole))
    for file, name in zip(args.posed, file_names(args.posed)):
        found = dict(numbered(read([file], args.only)))
        pose = Pose(name, ((known[key], p) for key, p in found.items() if key in known), rest, least / 100)
        if missing := [names[n] for key, n in known.items() if key not in found]:
            about.append(f"Not in {name}: {listed(missing)}.")
        if len(found) + len(missing) > len(known):
            about.append(f"Only in {name}: {listed(p.title for key, p in found.items() if key not in known)}.")
        for what, some in (("Not measured", [n for n in pose.parts if n not in pose.solids or n not in rest.solids]), ("Only gaps and overlaps compared", [n for n in pose.parts if not pose.followed[n]])):
            for n in some:
                lost_track.setdefault((what, n), []).append(name)
        both = [n for n in rest.solids if n in pose.solids]
        if len(pose.parts) < 2:
            raise Unreadable(f"{name} shares fewer than two parts with the rest model, so nothing can be compared. Give every part the same name in both files.")
        moving = [pair for pair in combinations(both, 2) if not pose.still(pair, rest, least / 100)]
        if not moving and len(both) > 1:
            about.append((f"Nothing in {name} moved against anything else. A model with a skeleton is read as it stands, so save its poses with glopper tool poses --stills.", TROUBLE))

        def note(kind, pair, size, *more):
            changes.setdefault((kind, pair), []).append((size, name, *more))
        for n, by, spots, face, share in hidden:
            if n not in both or by not in both or not pose.followed[n]:
                continue
            there, ways = pose.at(n, face, share)
            seen = in_sight(pose, there, ways, exact)
            if seen.mean() > SHOWS:
                near = nearest(there[seen], corners(pose.solids[by]))
                gap = np.linalg.norm(near - there[seen], axis=1)
                far, held = gap.argmax(), nearest(spots[:1], corners(rest.solids[by]))[0]
                note(0, (n, by), seen.mean(), (gap[far], there[seen][far], near[far], 0, there[seen]), (-np.linalg.norm(held - spots[0]), spots[0], held, 1, spots),
                     f"{seen.mean():.0%} of an end that is hidden at rest shows", f"{seen.mean():.0%}")
        for pair in moving:
            before, now = rest.between(pair, least), pose.between(pair, least)
            sunk = now and now[1] > 1 - 1e-6 > (before[1] if before else 0)
            out = [(found, by) for n, by in (pair, pair[::-1]) if not sunk and pose.followed[n] and (found := over.comes_out(pose, n, by, least))]
            if out:
                (found, old), n = max(out, key=lambda one: one[0][0][0])
                which = ["first", "second"][::1 if n == pair[0] else -1]
                note(1, pair, found[0], found, old, f"{which[0]} comes out through {which[1]}, up to {length(found[0], 2)}", length(found[0], 2))
            elif before and not now:
                one, two = (pose.solids[n] for n in pair)
                gap = one.min_gap(two, 4 * whole)
                note(2, pair, gap, contact(one, two, 1.01 * gap), before[0], f"{fact(gap, 0, '')} (at rest: {fact(*before[0][0:4:3], '')})", length(gap, 2))
            elif now and now[0][0] < min(before[0][0] if before else 0, 0) - least:
                (found, share), had = now, before[1] if before else 0
                small = "first" if pose.solids[pair[0]].volume() < pose.solids[pair[1]].volume() else "second"
                note(3 if sunk else 4, pair, share - had, found, before and before[0], f"{fact(*found[0:4:3], sunk and small)} (at rest: {fact(*before[0][0:4:3], '') if before else 'apart'})", length(-found[0], 2))
        poses.append(pose)
    shown = [(key, sorted(some, key=lambda one: -one[0])) for key, some in changes.items()]
    shown = list(enumerate(sorted(shown, key=lambda one: (one[0][0], -one[1][0][0])), 1))
    pages = in_rows(shown, WORST) or [[]]
    start, stop = asked_pages(args.page or 1, len(pages))
    will_save(args, *of_pages(start, stop))

    count = Counter(kind for _, ((kind, _), _) in shown)
    says = [(0, "hidden end shows", "hidden ends show"), (1, "part comes out through another", "parts come out through others"), (2, "contact is lost", "contacts are lost"),
            (3, "part goes wholly inside another", "parts go wholly inside another"), (4, "overlap is new or deeper", "overlaps are new or deeper")]
    facts = [f"{listed(pose.name for pose in poses)} compared with the model at rest.",
             (", ".join(f"{count[kind]} {one if count[kind] == 1 else more}" for kind, one, more in says if count[kind]) or "No contact is lost, new or deeper, and no hidden end shows") + ".",
             f"Changes under {length(least, 2)} are left out. Joints and loose parts change on purpose, so weigh each one by how it should move.", *about]
    for what in ("Not measured", "Only gaps and overlaps compared"):
        some = {}
        for (which, n), where in lost_track.items():
            if which == what:
                some.setdefault(", ".join(where) if len(where) < len(poses) else "any pose", []).append(names[n])
        why = "open or broken surface" if what == "Not measured" else "its triangles are not those of the model at rest"
        facts += [f"{what} in {where} ({why}): {listed(which)}." for where, which in some.items()]
    if len(pages) > 1:
        facts.append(f"Page {start} of {len(pages)}." if start == stop else f"Pages {start} to {stop} of {len(pages)}.")
    words = [f if isinstance(f, str) else f[0] for f in facts]
    for number, ((_, (i, j)), ((_, name, found, _, said, _), *more)) in shown:
        also = f" Also in {listed([f'{name} ({short})' for _, name, *_, short in more], 6)}." if more else ""
        words.append(f"{number}. {names[i]} + {names[j]} in {name}: {said}, near {place((found[1] + found[2]) / 2)}.{also}")

    def drawn(number):
        rows, by_name = [], {pose.name: pose for pose in poses}

        def row(one):
            number, ((kind, pair), ((_, name, found, before, said, _), *_)) = one
            pose = by_name[name]
            tile, cut, camera, squares = close_ups([pose.parts[n] for n in pair], found, whole, wide=max(3 * np.ptp(found[4], 0).max(), 8 * found[0], whole / 10) if kind == 1 else None)
            before = before or contact(*(rest.solids[n] for n in pair), 4 * whole)
            old, old_cut, *_ = close_ups([rest.parts[n] for n in pair], before, whole, like=((camera.yaw, camera.elevation, camera.height), cut.info["tall"]))
            return [(old, f"{number}. {names[pair[0]]} + {names[pair[1]]} at rest"), (old_cut, "Cut at rest"), (tile, f"In {name}"), (cut, f"{said[0].upper()}{said[1:]}. {squares}")]
        with ThreadPoolExecutor(THREADS) as pool:
            rows = list(pool.map(row, pages[number - 1]))
        notes = [*facts, "Each change is drawn at rest and then in the pose where it is largest, from the same side. The first part named is blue, the second is orange, and dark shading marks overlap."] if rows else facts
        return page("Part contacts across poses", notes, rows)
    return drawn(start) if start == stop else ((f"-{n}", drawn(n)) for n in range(start, stop + 1)), "\n".join(words), True


ASKED = r"(\d+)(?:-(\d+))?"


def of_pages(start, stop):
    """What each of these pages adds to the name of its file."""
    return [f"-{n}" * (start < stop) for n in range(start, stop + 1)]


def asked_pages(text, last):
    """The first and the last page that somebody asks for."""
    asked = re.fullmatch(ASKED, str(text))
    start, stop = (int(asked[1]), int(asked[2] or asked[1])) if asked else (0, 0)
    if not asked or stop < start:
        raise Unreadable("Write one page after --page, such as 6, or several, such as 6-12.")
    if not (start and stop <= last):
        raise Unreadable(f"There is no page {stop if start else start}. The last one is {last}.")
    return start, stop


def part_contacts(args, parts):
    if asked := re.fullmatch(ASKED, str(args.page)):
        start, stop = int(asked[1]), int(asked[2] or asked[1])
        will_save(args, *of_pages(start, min(stop, start + 999)))  # more there never are, and what is wrong with it is said later
    if args.posed:
        return across_poses(args, parts)
    will_save(args, maybe=r"-pairs\.txt" if args.page else r"-(\d+\.png|pairs\.txt)")
    if len(parts) == 1:
        parts = separate(parts[0])
    if len(parts) < 2:
        raise Unreadable("Need at least two parts to compare, or one part that contains two or more separate shapes.")
    if len(parts) > MANY:
        print(f"{len(parts)} shapes take a few minutes. Name the parts you need with --only to make it quick.", file=sys.stderr, flush=True)
    whole = np.ptp(bounds(parts), 0).max()
    near = NEAR * whole if args.near is None else args.near
    if not 0 < near < np.inf:
        raise Unreadable("Distance after --near must be a number greater than zero.")
    names, place = [p.title for p in parts], placed(parts)
    solids, inside = {}, Counter()
    for number, part in enumerate(parts):
        solid, count = measurable(part)
        inside[part.group] += count
        if solid is not None:
            solids[number] = solid
    exact, close, beside, through, met, states = EXACT * np.abs(bounds(parts)).max(), [], [], {}, {}, {}
    for pair in combinations(solids, 2):
        one, two = (solids[n] for n in pair)
        (low, high), (start, end) = (np.reshape(s.bounding_box(), (2, 3)) for s in (one, two))
        far, other = np.maximum(low - end, start - high).max(), parts[pair[0]].group != parts[pair[1]].group
        # Hair can be hundreds of shapes in one part. Which of those touch is enough here, and how far apart they are is only measured for what is loose.
        reach = near if other else 2 * exact
        gap = reach if far >= reach else apart(one, two, near) if other else one.min_gap(two, reach)
        states[pair] = int(gap <= exact)
        if not gap and other and not (one ^ two).is_empty():
            met[pair] = contact(one, two, near)
            close.append((abs(met[pair][0]), pair, True))
            if met[pair][0] < 0:
                states[pair] = 2 + ((low >= start).all() and (high <= end).all() and (one - two).is_empty() or (start >= low).all() and (end <= high).all() and (two - one).is_empty())
                if out := {n: spots for n, a, b in ((pair[0], one, two), (pair[1], two, one)) if (spots := comes_out(a, b, near / SLIVER))}:
                    through[pair] = out
        elif gap < reach:
            close.append((gap, pair, gap <= exact))
        elif far < near and not other:
            beside.append(pair)

    # Whatever touches nothing, next to its nearest neighbor. The piece with the most clay is what the rest should touch.
    piece = joined(len(parts), np.array([pair for _, pair, touch in close if touch], int).reshape(-1, 2))
    clay = {}
    for n, solid in solids.items():
        clay[piece[n]] = clay.get(piece[n], 0) + solid.volume()
    loose = [[k for k in solids if piece[k] == n] for n in clay if clay[n] < max(clay.values())]
    single = set(sum(loose, []))
    close += [(gap, pair, False) for pair in beside if piece[pair[0]] != piece[pair[1]] and single & {*pair} and (gap := apart(*(solids[n] for n in pair), near)) < near]
    close.sort()
    pairs = [pair for _, pair, _ in close if parts[pair[0]].group != parts[pair[1]].group]
    beside = [next((pair for _, pair, _ in close if (pair[0] in some) != (pair[1] in some)), None) for some in loose]
    between, sizes, differ = {}, {pair: size for size, pair, _ in close}, set(through)
    for pair in pairs:
        between.setdefault(frozenset(parts[n].group for n in pair), []).append(pair)
    alone = []  # the few shapes that do not meet what the rest of their part meets
    for some in between.values():
        differ |= set(unlike(some, states, sizes))
        groups = dict.fromkeys(parts[n].group for n in some[0])
        for group in groups:
            mine = {n for n in solids if parts[n].group == group}
            missing = mine - {*sum(some, ())}
            if len(missing) <= few(mine) and (missing := sorted(missing - single)):
                alone.append(f"Not near {' + '.join(g[1] for g in groups if g != group)}, unlike the rest of {group[1]}: {listed([names[n] for n in missing], 4)}.")
    short = [((n, other), found) for n in solids for other, found in open_ends(n, solids, parts, near)]
    first = dict.fromkeys(filter(None, [*beside, *(pair for pair in pairs if pair in differ)]))
    same = [pair for some in between.values() for pair in sorted(some, key=states.get) if pair not in first]  # each beside its own kind, doing the same
    shown = sorted(short, key=lambda p: -p[1][0]) + [(pair, None) for pair in [*first, *same]]

    large = len(shown) - len(same) if len(same) > PAIRS else len(shown)
    numbered = list(enumerate(shown, 1))
    pages = [*in_rows(numbered[:large], PAIRS), *in_rows(numbered[large:], SMALL)] or [[]]
    matter = sum(page[0][0] <= max(len(shown) - len(same), 1) for page in pages if page) or 1  # up to where the rest starts
    start, stop = asked_pages(args.page or f"1-{matter}", len(pages))
    listed_only = {} if args.page else dict(sum(pages[stop:], []))  # found, and named without a picture
    drawn_now = dict(sum(pages[start - 1:stop], []))
    ordinary = {n for n, _ in numbered[large:]} & {*drawn_now, *listed_only}  # so many that the printed list puts them together by part
    one_by_one = args.out.with_name(f"{args.out.stem}-pairs.txt")
    will_save(args, *of_pages(start, stop), *["-pairs.txt"] * bool(ordinary))

    def called(some):
        """The names of a piece: a part whose shapes are all in it once, and otherwise each shape."""
        own = Counter(parts[n].group for n in some)
        found = list(dict.fromkeys(group[1] if own[group] == size[group] else names[n] for n in some for group in [parts[n].group]))
        return " with ".join(found[:3]) + " and more" * (len(found) > 3)

    def both(pair):
        """The two parts of the asset that a pair is between."""
        return " + ".join(dict.fromkeys(parts[n].group[1] for n in sorted(pair)))

    def together(some):
        """One line for many ordinary pairs of the same two parts: what they do, from the smallest to the largest, and how many with each shape of the part that has fewer."""
        alike, sides = {}, {}
        for number, pair, amount, state in some:
            alike.setdefault(state, []).append((amount, pair))
            for n in pair:
                sides.setdefault(parts[n].group, set()).add(n)
        fewer = min((side for side in sides.values() if len(side) > 1), key=len)
        says = []
        for state, these in alike.items():
            low, high = (length(end, 2) for end in (min(these)[0], max(these)[0]))
            size = "" if state == "touching" else f", {f'{low} to ' * (low != high)}{high} {'gap' if state == 'only near' else 'deep'}"
            each = Counter(n for _, pair in these for n in pair if n in fewer).most_common()
            says.append(f"{len(these)} {state}{size}" + f" ({listed([f'{names[n]}: {count}' for n, count in each])})" * (2 * len(fewer) <= len(some)))
        return f"{some[0][0]}-{some[-1][0]}. {both(some[0][1])}, {len(some)} of {len(between[frozenset(sides)])} pairs: {'; '.join(says)}"
    facts, size = [], Counter(p.group for p in parts)
    if short:
        facts.append((f"{len(short)} open {'end stops' if len(short) == 1 else 'ends stop'} just short of another part with a visible gap (shown first, even if left on purpose for moving parts).", TROUBLE))
    if loose:
        facts.append(f"Not touching any other part: {listed([called(some) for some in loose], 4)}. "
                     "That is right for what is meant to hang or turn free, and a fault where the reference or notes show contact, or where the part should rest on something.")
    count = f"{len(pairs)} {'pair' if len(pairs) == 1 else 'pairs'}" if pairs else "No pairs"
    facts.append(f"{count} overlapping, touching or less than {length(near, 2)} apart.")
    if len(pairs) > len(between) > 1:
        facts[-1] += f" By part: {listed([f'{name} ({count})' for name, count in Counter(map(both, pairs)).most_common()], 4)}."
    if alone:
        facts.append(" ".join(alone) + " That is right for what sits on its own part. To see one, name both with --only and a larger --near.")
    if same:
        rest, at = Counter(states[pair] for pair in same), next(n for n, page in enumerate(pages, 1) if page[-1][0] > len(shown) - len(same))
        facts.append(f"The first {len(shown) - len(same)} show what is unlike the rest between every two parts: what only a few of them do, the narrowest and widest gap, the shallowest and "
                     f"deepest overlap, and all that comes out on the other side. The other {len(same)} start with number {len(shown) - len(same) + 1} on page {at}: "
                     f"{', '.join(f'{rest[n] or 'none'} {state}' for n, state in enumerate(STATES))}."
                     + (f" {len(pages) - stop} {'page' if len(pages) - stop == 1 else 'pages'} with {'the last' if at == stop else 'all'} {len(listed_only)} of them {'is' if len(pages) - stop == 1 else 'are'} "
                        f"not drawn, only listed. Add --page {f'{stop + 1}-' * (len(pages) - stop > 1)}{len(pages)} to draw them." if listed_only else
                        f" Add --page {at}-{len(pages)} to see them all in one run, which measures only once." * (at < len(pages))))
    if held := [f"{name} ({count})" for (_, name), count in inside.most_common() if count > 1]:
        facts.append(f"Shapes inside the same part are not compared: {listed(held, 4)}. Add --only PART to compare the shapes inside one part.")
    if len(solids) < len(parts):
        facts.append(not_measured([name for number, name in enumerate(names) if number not in solids]))
    words, spots = [f if isinstance(f, str) else f[0] for f in facts], {}
    if len(pages) > 1:
        words.append(f"Page {start} of {len(pages)}." + (f" Add --page {start + 1} for the next pairs." if start < len(pages) and args.page else "") if start == stop else
                     f"Pages {start} to {stop} of {len(pages)} are in {args.out.stem}-{start}.png to {args.out.stem}-{stop}.png.")
    printed, complete, kinds = [], [], {}
    for number, ((i, j), end) in numbered if ordinary else [*drawn_now.items(), *listed_only.items()]:
        key, shown_now = min((i, j), (j, i)), number in drawn_now
        # How far apart two parts are is known by now. Where exactly takes seconds on fine clay, so that is only looked for where it is drawn.
        found = end or met.get(key) or (contact(solids[i], solids[j], near) if shown_now else (sizes[key] * (states[key] == 0), None, None, 0))
        within = [which for which, m, n in (("first", i, j), ("second", j, i)) if found[3] and states[key] == 3 and (solids[m] - solids[n]).is_empty()]
        seen = f"open end stops about {length(found[0], 2)} short" if end else fact(found[0], found[3], within and within[0])
        out, some = through.get(key, {}), between.get(frozenset(parts[n].group for n in (i, j)), ())
        name = f"{number}. {names[i]} + {names[j]}"
        line = (f"{name}: {seen}" + (f", near {place((found[1] + found[2]) / 2)}" if found[1] is not None else "")
                + "".join(f"; {names[n]} comes out on the other side near {listed([place(spot) for spot in where], 4)}" for n, where in out.items()))
        among = f" (one of {len(some)} between {both((i, j))}, {sum(states[pair] == states[key] for pair in some)} of them {STATES[states[key]]})" * (len(some) > 3)
        complete.append(line + among)
        if number in ordinary:
            kinds.setdefault(frozenset(parts[n].group for n in key), []).append((number, key, abs(found[0]), STATES[states[key]], f"{name}: {seen}"))
        elif shown_now:
            printed.append(line + among * (args.page is not None or not ordinary))  # the lines for many pairs say it once for all of them
        elif number in listed_only:
            printed.append(f"{name}: {seen}")
        if shown_now:
            spots[number] = [parts[i], parts[j]], found, name, seen + "".join(f", {names[n]} comes out on the other side" for n in out)
    if ordinary:
        words.append(f"All {len(shown)} pairs are listed one by one in {one_by_one.name}; the ordinary ones below are grouped by part.")
    words += printed
    for some in kinds.values():
        words += [together([one[:4] for one in some])] if len(some) > 3 else [said for *_, said in some]

    def drawn(number):
        """One page. The rest is smaller, so that many of a kind are side by side."""
        small, some = number > len(in_rows(numbered[:large], PAIRS)), [spots[n] for n, _ in pages[number - 1]]
        with ThreadPoolExecutor(THREADS) as pool:
            pictures = list(pool.map(lambda spot: close_ups(*spot[:2], whole, size=SIZE * 3 // 5 if small else SIZE), some))
        tiles = []
        for (tile, cut, _, squares), (*_, name, seen) in zip(pictures, some):
            if small:
                two = Image.new("RGB", (2 * tile.width + 4, tile.height), PAPER)
                two.paste(tile, (0, 0))
                two.paste(cut, (tile.width + 4, 0))
                tiles.append((two, f"{name}: {seen}"))
            else:
                tiles += [(tile, name), (cut, f"{seen[0].upper()}{seen[1:]}. {squares}")]
        notes = [*facts, f"Page {number} of {len(pages)}."] if len(pages) > 1 else [*facts]
        if tiles:
            notes.append("Each pair is shown alone, then sliced straight down. The first part named is blue, the second is orange, and dark shading marks overlap. "
                         "Red rings circle the narrowest gap, deepest overlap or open end.")
        return page("Part contacts", notes, in_rows(tiles, 4))
    sheets = [(page, drawn(n)) for n, page in enumerate(of_pages(start, stop), start)]
    return [*sheets, *[("-pairs.txt", "\n".join(complete))] * bool(ordinary)], "\n".join(words), True


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--near", type=float, metavar="METERS", help="skip pairs farther apart than this (default: one hundredth of the model's longest side)")
    ap.add_argument("--posed", type=Path, nargs="+", default=[], metavar="POSE.glb", help="compare the model with these poses of it, each saved as a still model with the same part names, and list what changed between its parts")
    ap.add_argument("--page", metavar="PAGE", help="which page of contacts to list and draw, or several at once, such as 6-12. Several are saved as contacts-6.png, contacts-7.png and so on (default: every page with pairs that matter, or page 1 with --posed)")
    run(part_contacts, ap)
