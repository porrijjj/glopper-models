"""Find where parts overlap, touch or almost touch, and show the spots most worth a look first.

glopper tool part-contacts BODY.glb COAT.glb STRAP.glb --out contacts.png [--near 0.02] [--page 2]
glopper tool part-contacts MODEL.glb --out contacts.png [--only Coat Strap]
glopper tool part-contacts MODEL.glb --posed FOLDER --out poses.png   # or CROUCH.glb RUN.glb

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
reference; the tool only measures. Small openings get a flat lid for solid measuring; open or broken parts (up to 200),
parts passing through another's opening (an arm through a cuff) and parts inside an open-ended tube are compared by their
surfaces instead, with outline-only cuts.

With --posed POSE.glb ... or FOLDER (such as glopper tool poses --stills FOLDER; rest.glb is skipped), the tool compares
the rest model with still poses whose parts keep the same names. Pass the whole model (or parts closing openings like cuffs
and waist), since visibility depends on the parts passed. Only what changes between two parts is listed, once per pair for
each kind of change, in the pose where that change is largest (one spot per entry, a visible spot before a deeper hidden one):
  1. A layer comes through another in sight (such as a shirt through a coat), and how far.
  2. Hidden ends that show: a flat or open end covered at rest that shows in a pose, as a leg top from under a coat.
  3. Parts that come out through others: what lay under a part at rest sits in front in a pose, as a shin through a boot.
  4. Lost contacts: touching or overlapping at rest, apart in a pose, as a floating button. Closed parts that almost touch
     count too (gap under 1/1000 of the model).
  5. Parts that go wholly inside another, as a sinking button.
  6. Overlaps that are new or deeper (bends and loose cloth do this on purpose). Between solid parts, poses are ranked by
     the share of the smaller part inside the other, not printed depth, so a shallow wide overlap can beat a deeper one.
  7. A layer comes through another out of sight.
  8. Cloth or limbs that only meet (such as a hand on a hip), to look at.
Parts already crossing at rest are named with place and depth. An arm hanging very near a skirt at rest counts as a layer.
Rounded ends are not found. Layer checks, hidden ends and parts coming out need the same triangles as at rest (point order
may differ).
"""
from hold_back import THREADS  # before NumPy

import gc
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np
from manifold3d import Error, Manifold, Mesh64
from PIL import Image

from cross_sections import COLORS, SIZE, cut_picture
from file_summary import CROSSING, placed
from layers import LOOKS, STRAIGHT, TIMES, Layers, Opening, Skin, cached_method, cross, meet, openings, through
from model import Unreadable, bounds, facing, file_names, joined, listed, many, read, unit
from nearest import Faces, nearest_face
from picture import PAPER, TROUBLE, Camera, closeness, command, draw, in_rows, length, mark, on_paper, page, run, step, will_save
from surface import EXACT, surface

NEAR = 0.01      # of the model's longest side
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
WARN_AT = 7 << 30    # warn about large estimates only. Available memory and job limits vary.
FACE_ROOM = 4096     # estimated bytes per triangle for both skins, solids, sight and nearest-face searches
HOLLOW = 1 / 5   # of the room inside its outline: a closed part that fills less is cloth around something, and the thickest cloth fills an eighth
THIN = 1 / 20    # of a sheet's width, up to which its thickness still makes it a layer
VIEWS = [(yaw, elevation) for elevation in (15, -30, 50) for yaw in range(0, 360, 45)]


def nearest(points, corners):
    """The place on these faces that is nearest to each point."""
    return nearest_face(points, corners)[0]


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


def measurable(part, measured=None):
    """The part as a solid without the faces buried inside it, or None if its surface is open or broken. Also how many shapes it has.
    `measured` is its surface, if that is known already."""
    points, faces = part.welded
    solid = Manifold(Mesh64(points, faces.astype("u8")))
    found, shape = measured or surface(part)
    count = max(1, sum(s.volume() > 0 for s in solid.decompose()))
    if solid.status() != Error.NoError or any(len(v) for k, v in found.items() if k != CROSSING):
        return None, count
    return skin(solid) if np.ptp(shape) else solid, count


def corners(solid):
    mesh = solid.to_mesh64()
    return mesh.vert_properties[:, :3][mesh.tri_verts.astype(int)]


@lru_cache(4)
def faces_of(solid):
    """The same, ready to look for the nearest place on them. Kept for the next pairs, as it takes long on fine clay."""
    return Faces(corners(solid))


def search(solid, measure):
    """The point on the solid's surface where `measure` is largest, in the middle if there are many, and the first points tried with their measures."""
    cell = np.ptp(np.reshape(solid.bounding_box(), (2, 3)), 0).max() / 16
    faces = corners(solid.refine_to_length(cell))
    # In a thin sheet every corner is on one side or the other, and only the middles of the edges are in between.
    points = np.concatenate([faces, (faces + np.roll(faces, 1, 1)) / 2]).reshape(-1, 3)
    tried, most = None, -np.inf
    for fine in (cell, cell / 4, cell / 16):
        cells = np.round(points / fine).astype(int)
        cells -= cells.min(0)
        first, cells = np.unique(cells @ [(wide := cells.max() + 1) ** 2, wide, 1], return_index=True, return_inverse=True)[1:]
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
    names, boxes = list(solids), np.array([np.reshape(s.bounding_box(), (2, 3)) for s in solids.values()]).reshape(-1, 2, 3)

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
            there = nearest(spots, faces_of(solids[other]))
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
    a, b = faces_of(one), faces_of(two)
    exact = EXACT * max(a.largest, b.largest)

    def deepest(solid):
        here, tried, deep = search(solid, lambda points: np.max([np.linalg.norm(nearest(points, c) - points, axis=1) for c in (a, b)], 0))
        there = max((nearest(here[None], c)[0] for c in (a, b)), key=lambda p: np.linalg.norm(p - here))
        rim = tried[deep < exact]  # where one surface goes under the other
        return -np.linalg.norm(there - here), here, there, rim if len(rim) else here[None]
    shared = one ^ two
    if not shared.is_empty():
        low, high = np.reshape(shared.bounding_box(), (2, 3))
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


def skin_fact(found):
    """The same for two parts that are compared as surfaces."""
    amount, _, _, places, _ = found
    return fact(amount, 0, "") if amount >= 0 else f"cross in {many(places, 'place')}, up to {length(-amount, 2)}"


def close_ups(pair, found, whole, paint=COLORS, size=SIZE, like=None, wide=None, fill=True):
    """The two parts around their contact in clay, from the side that shows it best, and cut straight down through it. Also the camera,
    and what to say below the cut. Without `fill`, the cut has only outlines. `like` has the camera and the height of the cut of another picture to be set
    beside, and `wide` how much to show."""
    amount, here, there, _, rim = found
    middle, way = (here + there) / 2, unit(there - here)
    tall = np.clip(10 * abs(amount), whole / 40, max(whole / 8, 3 * abs(amount)))
    # The cut is as close as the gap or overlap needs. The clay also has room for all of the smaller part, up to a third of the model.
    # Where one part hides the other, it steps back until both show, or until all of both fits.
    small, large = sorted(2.2 * np.linalg.norm(p.points[p.faces].reshape(-1, 3) - middle, axis=1).max() for p in pair)
    close, wide = wide, wide or max(3 * tall, min(small, whole / 3))
    tall = min(tall, wide)

    @lru_cache(None)
    def both_shown(view, wide):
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
    while not like and not close and wide < large and not any(both_shown(view, wide) >= 0.5 for view in VIEWS):
        wide = min(1.5 * wide, large)
    if not like:
        # The best that each view could still be, before any of it is looked at. Most need no look, as they cannot be better than the best one so far.
        could = [1.3 - 0.3 * abs(way @ Camera(*view).axes()[:, 2]) for view in VIEWS]
        best, chosen = -np.inf, 0
        for n in sorted(range(len(VIEWS)), key=lambda n: -could[n]):
            if could[n] < best - 1e-9 or could[n] - 0.3 + 0.3 * both_shown(VIEWS[n], wide) < best - 1e-9:
                continue
            if (-(shown := spot_shown(VIEWS[n]) + 0.3 * both_shown(VIEWS[n], wide)), n) < (-best, chosen):
                best, chosen = shown, n
        yaw, elevation = VIEWS[chosen]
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
        cut, _, insides, _ = cut_picture(alone, side, middle @ side.axes()[:, 2] + over * abs(amount), paint, size=size, fill=fill)
        cuts.append((shown(insides), cut))
        if cuts[-1][0] > near ** 2 / 2 or not fill:
            break
    clay, cut = max(cuts, key=lambda c: c[0])
    mark(cut, side.project(ends, cut.size))
    cut.info["tall"] = tall
    return tile, cut, camera, f"Squares are {length(step(tall))}" + ". Too thin to show here" * bool(fill and clay < near ** 2 / 10)


def not_measured(names):
    return f"Not measured (open or broken surface): {', '.join(names)}. See glopper tool file-summary.", TROUBLE


def closed_up(part):
    """The part with a flat lid on every opening, as where a hidden end was left open, so it can be measured. None if they are too large for that, as
    around a sheet of cloth."""
    points, faces = part.places
    rim, hole, middles = openings(points, faces[part.whole])
    if not len(rim):
        return part
    points, lids = np.concatenate([points, middles]), np.c_[rim[:, ::-1], len(points) + hole]
    skin, lid = (np.linalg.norm(facing(points, some), axis=1).sum() for some in (faces, lids))
    return replace(part, points=points, faces=np.concatenate([faces, lids]), normals=None, two_sided=None) if lid < skin / 2 else None


def through_each_other(count, shows, far):
    return f"one layer comes through the other in at least {many(count, 'place')}{'' if shows else ', out of sight'}, up to {length(far, 2)}"


class Bodies:
    """Parts as solids and as skins, by number, and which two of them have to be compared by their skins."""

    def __init__(self, parts, solids):
        """`parts` has the points and faces of each as they are at rest."""
        self.parts, self.solids = parts, solids

    @cached_method
    def skin(self, n):
        return Skin(*self.parts[n])

    @cached_method
    def openings(self, n):
        points, faces = self.parts[n]
        rim, hole, middles = openings(points, faces[(faces != np.roll(faces, 1, 1)).all(1)])
        return [Opening(points[rim[hole == k]], middle) for k, middle in enumerate(middles)]

    def sheets(self):
        """The parts that are no solids. Skins take longer to compare, so none of them if there are very many."""
        found = [n for n in self.parts if n not in self.solids]
        return found if len(found) <= MANY else []

    def within(self, n):
        """What says which spots are inside a part, or None if it is no solid."""
        return (lambda spots: inside(spots, self.solids[n])) if n in self.solids else None

    @cached_method
    def by_skin(self, pair):
        """Whether a lid would be wrong between two parts: one goes through an opening of the other, lies in a tube that is open at both ends, or is a sheet."""
        if not all(n in self.solids for n in pair):
            return True
        for n, by in (pair, pair[::-1]):
            if not (ends := self.openings(n)):
                continue
            skin, other = self.skin(n), self.skin(by)
            if (np.maximum(skin.low - other.high, other.low - skin.high) >= 0).any():
                continue
            if through(ends, other, self.within(by)):
                return True
            free = [end for end in ends if self.within(by)(end.rim).mean() < 0.5]
            if len(free) < 2:
                continue
            some = other.corners[other.real][:, 0]
            some = some[::len(some) // SPOTS + 1]
            some = some[~self.within(n)(some)]
            exact = EXACT * np.abs([skin.low, skin.high]).max()  # what ends at the very height of an opening lies in the tube as well
            if (not len(some) or np.min([end.lid.nearest(some)[1] for end in ends], 0).max() <= exact) and not len(cross(skin, other)[0]):
                return True
        return False


def by_surface(pairs, sheets, names):
    """What to say about what is compared by its surface: pairs of solids, and parts that are no solids."""
    return ([f"Compared as surfaces, not as solid bodies, since one goes through an opening of the other: {listed([f'{names[i]} + {names[j]}' for i, j in pairs], 6)}."] * bool(pairs)
            + [f"Compared only as surfaces, since they are open or broken: {listed([names[n] for n in sorted(sheets)])}. See glopper tool file-summary."] * bool(sheets))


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
        self.bodies = Bodies({n: (own.points, own.faces) if rest and (own := self.followed[n]) else part.places for n, part in self.parts.items() if len(part.faces)}, self.solids)
        self.box = {n: box for n in self.bodies.parts for box in [np.array([self.bodies.skin(n).low, self.bodies.skin(n).high])]} | dict(zip(self.solids, self.boxes))

    @cached_method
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

    @cached_method
    def between(self, pair, least):
        """How two parts meet, as in `contact`, and how much of the smaller one is inside the other. None where they are farther apart than `least`."""
        one, two = (self.solids[n] for n in pair)
        (low, high), (start, end) = (self.box[n] for n in pair)
        if np.maximum(low - end, start - high).max() >= least or not (found := contact(one, two, least)):
            return None
        return found, (one ^ two).volume() / min(one.volume(), two.volume())


def hidden_ends(rest, exact, least):
    """Every flat side at rest that is inside other parts: its part, the part most of it is in, and on which faces its spots are and where on them."""
    @lru_cache(1)
    def skin_of(n):
        """The faces of a part, which of them are not squeezed to a line, and those ready to look for the nearest place on them."""
        part = rest.closed(n)
        faces, flat = part.points[part.faces], np.flatnonzero(np.linalg.norm(facing(part.points, part.faces), axis=1) > 0)
        return faces, flat, Faces(faces[flat])
    for n, solid in rest.solids.items():
        for spots, ways, _ in ends(solid, least):
            out, within = spots + ways * exact, {}
            for m in np.flatnonzero((np.maximum(rest.boxes[:, 0] - out.max(0), out.min(0) - rest.boxes[:, 1]) < 0).all(1)):
                m = list(rest.solids)[m]
                within[m] = inside(out, rest.solids[m])
            if within and np.any(list(within.values()), 0).mean() > 1 - SHOWS:
                faces, flat, skin = skin_of(n)
                places, face = skin.nearest(spots)
                face = flat[face]
                a, b, c = faces[face].transpose(1, 0, 2)
                across = np.cross(b - a, c - a)
                share = np.stack([(np.cross(p - places, q - places) * across).sum(1) for p, q in ((b, c), (c, a), (a, b))], 1) / (across ** 2).sum(1)[:, None]
                yield n, max(within, key=lambda m: within[m].sum()), spots, face, share


def on_skin(skin, places):
    """The face each of these places on a skin is on. What it takes to look is not kept, as it is large for fine clay."""
    return skin.real[nearest_face(places, skin.corners[skin.real])[1]]


def front(faces, spots, ways, hits):
    """The nearest place to each spot on the faces that face about the same way as it does. Cloth that came out whole has its back nearer, and that says only
    how thick it is. `hits` are places on those faces right in front of the spots."""
    places, face = faces.nearest(spots)
    back = (faces.way[face] * ways).sum(1) < 0
    look = np.round(ways / np.abs(ways).max(1)[:, None])
    for way in np.unique(look[back], axis=0):
        some = np.flatnonzero(back & (look == way).all(1))
        far = np.linalg.norm(hits[some] - spots[some], axis=1).max()
        low, high = spots[some].min(0) - far, spots[some].max(0) + far
        corners = faces.corners[faces.way @ way > 0]
        corners = corners[((corners.max(1) >= low) & (corners.min(1) <= high)).all(1)]
        places[some] = hits[some]
        if len(corners):
            there = nearest(spots[some], corners)
            nearer = np.linalg.norm(there - spots[some], axis=1) < np.linalg.norm(hits[some] - spots[some], axis=1)
            places[some[nearer]] = there[nearer]
    return places


def in_sight(pose, spots, ways, exact):
    """Which of these spots on the skin can be seen from around the model."""
    out = spots + ways * exact
    far, looks = 2 * np.ptp(list(pose.box.values()), (0, 1)).max(), [Camera(*view).axes()[:, 2] for view in VIEWS]
    free = np.full(len(out), True)
    for solid in pose.solids.values():  # these are not seen from anywhere, which is quicker to find this way
        free[free] = ~inside(out[free], solid)
    others = [pose.bodies.skin(n) for n in pose.bodies.sheets()]
    for n in np.flatnonzero(free):
        free[n] = any(ways[n] @ look > 0.1 and not any(pose.met(out[n], look, far)) and not any(skin.hides(out[n], look) for skin in others) for look in looks)
    return free


class Over:
    """Where parts lie over others at rest, to see in a pose where what was under a part comes out through it."""

    def __init__(self, rest, whole, exact):
        self.rest, self.whole, self.exact, self.near = rest, whole, exact, LOOSE * whole

    @cached_method
    def spots(self, n, fewer=False):
        """Spots spread evenly over a part: the face each is on and where on it. `fewer` leaves out most small faces instead of looking at each, as fine clay
        has a million."""
        part = self.rest.closed(n)
        area = np.linalg.norm(facing(part.points, part.faces), axis=1) / 2
        count = np.where(area > 0, np.ceil(area * (SPREAD / self.whole) ** 2), 0).astype(int)
        face = np.repeat(np.arange(len(count)), count)
        step = np.arange(len(face)) - np.repeat(np.cumsum(count) - count, count) + 0.5
        if fewer:
            upto = np.cumsum(area) * (SPREAD / self.whole) ** 2
            step = np.arange(int(upto[-1])) + 0.5
            face = np.searchsorted(upto, step)
        u, v = np.sqrt(step * 0.7548776662 % 1), step * 0.5698402910 % 1
        return face, np.stack([1 - u, u * (1 - v), u * v], 1)

    def skin(self, solid, spots, ways, outward, far, whole=False):
        """Which spots have skin of a solid in front of them up to this far off, or behind them, that faces the same way, and where it is. With
        `whole`, its back can be nearer, as of cloth that came out whole."""
        way, far = ways if outward else -ways, np.broadcast_to(far, len(spots))
        box = np.reshape(solid.bounding_box(), (2, 3))
        sides = np.sort((box[:, None] - spots) / np.where(way, way, 1e-300), 0)  # where each way goes into the box and out again
        found = []
        for k in np.flatnonzero((np.maximum(sides[0].max(1), 0) <= sides[1].min(1)) & (sides[0].max(1) < far)):
            hit = solid.ray_cast(tuple(spots[k] + self.exact * way[k]), tuple(spots[k] + far[k] * way[k]))
            if same := [one for one in hit[:None if whole else 1] if np.dot(one.normal, ways[k]) > 0.5]:
                found.append((k, same[0].position))
        return [np.array(some) for some in zip(*found)] if found else None

    @cached_method
    def under(self, n, by, over=False, cloth=False):
        """The spots of a part that have another right under them at rest, or right `over` them: the face each is on, where on it, and where the other is."""
        face, share = self.spots(n, cloth)
        found = self.skin(self.rest.solids[by], *self.rest.at(n, face, share), over, self.near, over)
        return found and (face[found[0]], share[found[0]], found[1])

    @cached_method
    def hollow(self, n):
        """Whether a part wraps around something or is a thin sheet. A flat sheet fills its hull."""
        solid = self.rest.solids[n]
        area = solid.surface_area() / 2
        width = area / np.linalg.norm(self.rest.box[n][1] - self.rest.box[n][0])
        return solid.volume() < THIN * width * area or solid.volume() < HOLLOW * solid.hull().volume()

    def cloth(self, pose, pair):
        """Whether two parts are layers that can be followed."""
        return all(self.hollow(n) and pose.followed[n] for n in pair)

    @cached_method
    def reach(self, pair):
        """How far apart two places on cloth can be at rest and still count as together, as `Layers` has it: across an armpit they do not."""
        gaps = [np.median(np.linalg.norm(known[2] - self.rest.at(n, *known[:2])[0], axis=1)) for n, by in (pair, pair[::-1]) if (known := self.under(n, by, cloth=True))]
        return min(max(TIMES * min(gaps, default=0), NEAR * self.whole), self.near)

    @cached_method
    def beside(self, n, by, over):
        """The spots of cloth that lie together with other cloth at rest, as in `under`, and the face of the other at each and where on it. None without any."""
        if not (known := self.under(n, by, over, True)):
            return None
        near = np.linalg.norm(known[2] - self.rest.at(n, *known[:2])[0], axis=1) <= self.reach((min(n, by), max(n, by)))
        if not near.any():
            return None
        other, known = self.rest.bodies.skin(by), tuple(what[near] for what in known)
        on = on_skin(other, known[2])
        return known, (on, other.share(on, known[2]))

    @cached_method
    def pieces(self, n):
        skin = self.rest.bodies.skin(n)
        return joined(len(skin.points), np.concatenate([skin.faces[:, :2], skin.faces[:, 1:]]))[skin.faces[:, 0]]

    def together(self, pose, known, other, n, by, some, places):
        """Which of these places on cloth lay near the spots they are in front of now, on the same side. The others came from elsewhere, as an arm that hangs
        beside the hip."""
        spots, ways = self.rest.at(n, known[0][some], known[1][some])
        now = pose.bodies.skin(by)
        reach = self.reach((min(n, by), max(n, by)))
        on = on_skin(now, places)
        rest = self.rest.bodies.skin(by)
        # In a crease a spot can turn over by itself, and then the inner side of the other cloth is in front of it.
        alike = (rest.way[on] * ways).sum(1) > 0
        # A slide around a bend follows neither tangent. Measure across the layer halfway between the two directions it faced at rest.
        off = rest.at(on, now.share(on, places)) - spots
        piece = self.pieces(by)
        across = unit(ways + rest.way[on])
        return alike & (piece[on] == piece[other[0][some]]) & (abs((off * across).sum(1)) <= reach)

    def comes_out(self, pose, n, by, least, over=False):
        """Where a part that lies under another at rest is in front of it in a pose: whether it shows, the measurements now and at rest, and the spots on top now. Looked
        for from the spots of the one on top, and for cloth also from those of the one that comes out, which is then the first. What nobody can see counts
        only for cloth."""
        if any(np.maximum(some.box[n][0] - some.box[by][1], some.box[by][0] - some.box[n][1]).max() > self.near for some in (self.rest, pose)):
            return None
        cloth = self.cloth(pose, (n, by))
        if not (found := self.beside(n, by, over) if cloth else (self.under(n, by), None)) or not found[0]:
            return None
        known, other = found
        there, ways = pose.at(n, *known[:2])
        turned, far = slice(None), self.near
        if cloth:  # what lay under the spot is over it now, or the other way around
            off = pose.bodies.skin(by).at(*other) - there
            turned = np.flatnonzero((off * ways).sum(1) * (-1 if over else 1) > 0)
            far = self.near + 2 * np.linalg.norm(off[turned], axis=1)
        if not (found := self.skin(pose.solids[by], there[turned], ways[turned], not over, far, cloth)):
            return None
        some = np.arange(len(there))[turned][found[0]]
        there = there[some]
        faces = faces_of(pose.solids[by])
        places = front(faces, there, ways[some], found[1]) if cloth else nearest(there, faces)
        gap = np.linalg.norm(places - there, axis=1)
        out = gap > least
        if cloth:  # other cloth can lie there too, so the nearest has to be on the other side, and not beside a rim
            out &= ((places - there) * ways[some]).sum(1) * (-1 if over else 1) > STRAIGHT * gap
            if out.any():
                out[out] = self.together(pose, known, other, n, by, some[out], places[out])
        out = np.flatnonzero(out)
        look = out
        if cloth:  # the farthest, and some of all others
            look = out[np.argsort(-gap[out], kind="stable")]
            look = np.r_[look[:LOOKS], look[LOOKS::max(len(look) // LOOKS, 1)]]
        seen = look[in_sight(pose, (there if over else places)[look], unit(there - places if over else places - there)[look], self.exact)] if len(look) else look
        shows = bool(len(seen))
        if not (shows or cloth and len(out)):
            return None
        most = max(seen if shows else out, key=lambda n: gap[n])
        seen = out if cloth else seen
        most = np.flatnonzero(seen == most)[0]
        some, places, there, gap = some[seen], places[seen], there[seen], gap[seen]
        face, share, old = (what[some] for what in known)
        spots = self.rest.at(n, face, share)[0]
        now = gap[most], places[most], there[most], 0, places
        before = -np.linalg.norm(old[most] - spots[most]), old[most], spots[most], 1, spots
        return shows, now, before, there if over else places


def breakthroughs(pose, pair, out):
    """Count the pieces that came out beyond the other wall. Inside it a graze can join two of them. Both sides can show the same change."""
    count = 1
    for n, by in (pair, pair[::-1]):
        if not (spots := [found[3] for found, k in out if k == n]):
            continue
        pieces = (pose.solids[n] - pose.solids[by]).decompose()
        if len(pieces) > count:
            faces = [corners(piece) for piece in pieces]
            face = nearest_face(np.concatenate(spots), np.concatenate(faces))[1]
            group = np.repeat(np.arange(len(faces)), [len(f) for f in faces])
            count = max(count, len(np.unique(group[face])))
    return count


def stills(paths):
    """The files to compare with. A folder means all models in it but the one at rest, as glopper tool poses --stills saves them."""
    for path in paths:
        if not path.is_dir():
            yield path
        elif found := sorted(p for p in path.glob("*.glb") if p.stem != "rest"):
            yield from found
        else:
            raise Unreadable(f"No pose file found in {path.name} (rest.glb is skipped).")


def less_at_once(parts):
    """A smaller selection the maker can ask for using the names in the model."""
    names = list(dict.fromkeys(p.title for p in sorted(parts, key=lambda p: len(p.faces))))
    if len(names) <= 2:
        return "Try a lighter mesh of these parts."
    return f'Try fewer parts at a time, for example --only "{names[0]}" "{names[1]}". Include any parts that hide them when checking visibility.'


@contextmanager
def pose_memory(parts):
    """The triangle count is an estimate. Handle an allocation failure during comparison or later, drawing pages."""
    try:
        yield
    except MemoryError:
        raise Unreadable(f"Not enough memory to compare these poses. {less_at_once(parts)}") from None


def across_poses(args, parts):
    """What changes between the parts from the rest model to each pose."""
    if args.near is not None:
        raise Unreadable("--near does not work with --posed. All changes are listed, however far apart the parts are.")

    def numbered(parts, start=1):
        count = Counter()
        for p in parts:
            count[p.path[start:]] += 1
            yield (p.path[start:], count[p.path[start:]]), p

    warned = False

    def check_room(selected):
        nonlocal warned
        if not warned and (estimate := sum(len(p.faces) for p in selected) * FACE_ROOM) > WARN_AT:
            print(f"Comparing one pose may need about {estimate / 1e9:.1f} GB of memory. {less_at_once(parts)}", file=sys.stderr, flush=True)
            warned = True

    if len(parts) < 2:
        raise Unreadable("--posed compares parts with each other, and this model has only one.")
    check_room(parts)
    # Names without the file each is in. Stills of several files together are one file, where each of those is a group of its name, or of its clay's.
    levels = [(1, 1), (0, 1), (1, 2)][:1 if len({p.path[0] for p in parts}) == 1 else 3]
    whole = np.ptp(bounds(parts), 0).max()
    least, exact, names, place = CHANGE * whole, 4 * EXACT * np.abs(bounds(parts)).max(), [p.title for p in parts], placed(parts)
    rest, about, changes, worst = Pose("at rest", enumerate(parts)), [], {}, {}
    lost_track = {}
    sheets = rest.bodies.sheets()
    if len(rest.solids) + len(sheets) < 2:
        raise Unreadable(f"The surfaces of {listed(names)} are open or broken, so there is nothing to measure. See glopper tool file-summary.")
    over = Over(rest, whole, exact)

    @lru_cache(None)
    def spread(n):
        return rest.bodies.skin(n).spread(whole / SPREAD)

    @lru_cache(None)
    def layers(pair):
        """Two parts as layers at rest, and how they meet there."""
        skins = [rest.bodies.skin(n) for n in pair]
        return Layers(*skins, NEAR * whole, LOOSE * whole, [rest.bodies.within(n) for n in pair], [spread(n) for n in pair]), meet(*skins, least)
    surfaces, opened, broken = {}, set(), set()
    hidden = list(hidden_ends(rest, exact, NEAR / 4 * whole))
    posed = list(stills(args.posed))
    labels = file_names(posed)

    def matched(file):
        posed_parts = read([file], args.only)
        fits = [({key: n for n, (key, _) in enumerate(numbered(parts, a))}, dict(numbered(posed_parts, b))) for a, b in levels]
        known, found = max(fits, key=lambda fit: len(fit[0].keys() & fit[1].keys()))
        return known, found, {known[key]: p for key, p in found.items() if key in known}

    def compare(file, name):
        known, found, matched_parts = matched(file)
        check_room(matched_parts.values())
        pose = Pose(name, matched_parts, rest, least / 100)
        if missing := [names[n] for key, n in known.items() if key not in found]:
            about.append(f"Not in {name}: {listed(missing)}.")
        if len(found) + len(missing) > len(known):
            about.append(f"Only in {name}: {listed(p.title for key, p in found.items() if key not in known)}.")
        compared = sorted({*rest.solids, *sheets} & {*pose.solids, *pose.bodies.sheets()})
        broken.update(n for n in compared if n not in rest.solids or n not in pose.solids)
        for what, some in (("Not measured", [n for n in pose.parts if n not in compared]), ("Only gaps and overlaps compared", [n for n in pose.parts if not pose.followed[n]])):
            for n in some:
                lost_track.setdefault((what, n), []).append(name)
        both = [n for n in rest.solids if n in pose.solids]
        if len(pose.parts) < 2:
            raise Unreadable(f"{name} shares fewer than two parts with the rest model, so nothing can be compared. Give every part the same name in both files.")
        moving = [pair for pair in combinations(compared, 2) if not pose.still(pair, rest, least / 100)]
        if not moving and len(compared) > 1:
            about.append((f"Nothing in {name} moved against anything else. A model with a skeleton is read as it stands, so save its poses with glopper tool poses --stills.", TROUBLE))

        def note(kind, pair, size, found, before, said, short):
            key = kind, pair
            changes.setdefault(key, []).append((size, name, short))
            # Only the worst pose needs its spots for the picture. Keep the first on a tie, as in the sorted report.
            if key not in worst or size > worst[key][0]:
                worst[key] = size, file, found, before, said, by_skin

        by_skin = set()
        for n, by, spots, face, share in hidden:
            if n not in both or by not in both or not pose.followed[n]:
                continue
            there, ways = pose.at(n, face, share)
            seen = in_sight(pose, there, ways, exact)
            if seen.mean() > SHOWS:
                near = nearest(there[seen], faces_of(pose.solids[by]))
                gap = np.linalg.norm(near - there[seen], axis=1)
                far, held = gap.argmax(), nearest(spots[:1], faces_of(rest.solids[by]))[0]
                note(0, (n, by), seen.mean(), (gap[far], there[seen][far], near[far], 0, there[seen]), (-np.linalg.norm(held - spots[0]), spots[0], held, 1, spots),
                     f"{seen.mean():.0%} of an end that is hidden at rest shows", f"{seen.mean():.0%}")
        for pair in moving:
            if all(np.maximum(some.box[pair[0]][0] - some.box[pair[1]][1], some.box[pair[1]][0] - some.box[pair[0]][1]).max() >= least for some in (rest, pose)):
                continue
            if rest.bodies.by_skin(pair) or pose.bodies.by_skin(pair):
                skins = [pose.bodies.skin(n) for n in pair]
                at_rest, before = layers(pair)
                surfaces[pair] = before
                by_skin.add(pair)
                if all(n in some.solids for n in pair for some in (rest, pose)):
                    opened.add(pair)
                if not all(pose.followed[n] for n in pair):
                    if (now := meet(*skins, least)) and now[0] < min(before[0] if before else 0, 0) - least:
                        note(6, pair, -now[0], now, before, f"cross in {many(now[3], 'place')}, up to {length(-now[0], 2)}", length(-now[0], 2))
                    continue
                layer, meets = at_rest.in_pose(skins, [pose.bodies.within(n) for n in pair], lambda spots, ways: in_sight(pose, spots, ways, exact), least)
                if layer:
                    shows, far, here, there, old, under, spots, count = layer
                    note(-1 if shows else 5, pair, far, (far, here, there, 0, spots), (-np.linalg.norm(old - under), old, under, 1, old[None]),
                         through_each_other(count, shows, far), length(far, 2))
                elif meets and meets[0] > least:
                    wide, spot, old, _, count, spots = meets
                    note(6, pair, wide, (wide, spot, spot, 0, spots), (0, old, old, 0, old[None]), f"meet in {many(count, 'place')}, over {length(wide, 2)}", length(wide, 2))
                elif before and before[0] <= 0 and not (now := meet(*skins, least)):
                    now = meet(*skins, 4 * whole)
                    note(2, pair, now[0], now, before, f"{fact(now[0], 0, '')} (at rest: {skin_fact(before)})", length(now[0], 2))
                continue
            before, now = rest.between(pair, least), pose.between(pair, least)
            sunk = now and now[1] > 1 - 1e-6 > (before[1] if before else 0)
            cloth = over.cloth(pose, pair)  # and nothing comes through cloth without crossing it
            tries = [(n, by) for n, by in (pair, pair[::-1]) if not sunk and pose.followed[n] and (not cloth or now and now[0][0] < 0)]
            out = [(found, by) for n, by in tries if (found := over.comes_out(pose, n, by, least))]
            if out and cloth:
                out += [(found, n) for n, by in tries if (found := over.comes_out(pose, n, by, least, True))]
            if out:
                (shows, found, old, _), n = max(out, key=lambda one: (one[0][0], one[0][1][0]))
                which = ["first", "second"][::1 if n == pair[0] else -1]
                if cloth:
                    count = breakthroughs(pose, pair, out)
                    note(-1 if shows else 5, pair, found[0], found, old, through_each_other(count, shows, found[0]), length(found[0], 2))
                    continue
                note(1, pair, found[0], found, old, f"{which[0]} comes out through {which[1]}, up to {length(found[0], 2)}", length(found[0], 2))
            elif before and not now:
                one, two = (pose.solids[n] for n in pair)
                gap = one.min_gap(two, 4 * whole)
                note(2, pair, gap, contact(one, two, 1.01 * gap), before[0], f"{fact(gap, 0, '')} (at rest: {fact(*before[0][0:4:3], '')})", length(gap, 2))
            elif now and now[0][0] < min(before[0][0] if before else 0, 0) - least:
                (found, share), had = now, before[1] if before else 0
                small = "first" if pose.solids[pair[0]].volume() < pose.solids[pair[1]].volume() else "second"
                note(3 if sunk else 4, pair, share - had, found, before and before[0], f"{fact(*found[0:4:3], sunk and small)} (at rest: {fact(*before[0][0:4:3], '') if before else 'apart'})", length(-found[0], 2))

    for file, name in zip(posed, labels):
        compare(file, name)
        # Parts point back to their file and the file to all its parts. Collect those cycles before loading another pose.
        gc.collect()
    shown = [(key, sorted(some, key=lambda one: -one[0])) for key, some in changes.items()]
    shown = list(enumerate(sorted(shown, key=lambda one: (one[0][0], -one[1][0][0])), 1))
    pages = in_rows(shown, WORST) or [[]]
    start, stop, files, fewer = asked_pages(args.page or 1, len(pages))
    will_save(args, *files)

    count = Counter(kind for _, ((kind, _), _) in shown)
    says = [(-1, "layer comes through another", "layers come through others"), (0, "hidden end shows", "hidden ends show"), (1, "part comes out through another", "parts come out through others"), (2, "contact is lost", "contacts are lost"),
            (3, "part goes wholly inside another", "parts go wholly inside another"), (4, "overlap is new or deeper", "overlaps are new or deeper"),
            (5, "layer comes through another out of sight", "layers come through others out of sight"), (6, "place where cloth or limbs meet, to look at", "places where cloth or limbs meet, to look at")]
    facts = [f"{listed(labels)} compared with the model at rest.",
             (", ".join(f"{count[kind]} {one if count[kind] == 1 else more}" for kind, one, more in says if count[kind]) or "No contact is lost, new or deeper, and no hidden end shows") + ".",
             f"Overlaps and breakthroughs under {length(least, 2)} are left out; a contact counts as lost once its gap reaches {length(least, 2)}. Joints and loose parts change on purpose, so weigh each one by how it should move.", *about]
    for what in ("Not measured", "Only gaps and overlaps compared"):
        some = {}
        for (which, n), where in lost_track.items():
            if which == what:
                some.setdefault(", ".join(where) if len(where) < len(posed) else "any pose", []).append(names[n])
        why = "open or broken surface" if what == "Not measured" else "its triangles are not those of the model at rest"
        facts += [f"{what} in {where} ({why}): {listed(which)}." for where, which in some.items()]
    facts += by_surface(sorted(opened), broken, names)
    if crossed := [(pair, found) for pair, found in surfaces.items() if found and found[0] < -least]:
        facts.append(f"Already at rest: {listed([f'{names[i]} + {names[j]} {skin_fact(found)}, near {place((found[1] + found[2]) / 2)}' for (i, j), found in crossed], 4)}.")
    if len(pages) > 1:
        facts.append(f"Page {start} of {len(pages)}." if start == stop else f"Pages {start} to {stop} of {len(pages)}.")
    words = [f if isinstance(f, str) else f[0] for f in facts] + fewer
    for number, ((kind, (i, j)), ((_, name, _), *more)) in shown:
        _, _, found, _, said, _ = worst[kind, (i, j)]
        also = f" Also in {listed([f'{name} ({short})' for _, name, short in more], 6)}." if more else ""
        words.append(f"{number}. {names[i]} + {names[j]} in {name}: {said}, near {place((found[1] + found[2]) / 2)}.{also}")

    @pose_memory(parts)
    def drawn(number):
        # Reopen just the stills on this page, once each, without rebuilding their solids or checking the poses again.
        on_page = {worst[key][1] for _, (key, _) in pages[number - 1]}
        models = {file: matched(file)[2] for file in on_page}

        def row(one):
            number, ((kind, pair), ((_, name, _), *_)) = one
            _, file, found, before, said, by_skin = worst[kind, pair]
            flat = pair in by_skin
            tile, cut, camera, squares = close_ups([models[file][n] for n in pair], found, whole, fill=not flat, wide=max(3 * np.ptp(found[4], 0).max(), 8 * found[0], whole / 10) if kind == 1 else max(8 * found[0], whole / 10) if kind == -1 else None)
            before = before or (meet(*(rest.bodies.skin(n) for n in pair), 4 * whole) if flat else contact(*(rest.solids[n] for n in pair), 4 * whole))
            old, old_cut, *_ = close_ups([rest.parts[n] for n in pair], before, whole, fill=not flat, like=((camera.yaw, camera.elevation, camera.height), cut.info["tall"]))
            return [(old, f"{number}. {names[pair[0]]} + {names[pair[1]]} at rest"), (old_cut, "Cut at rest"), (tile, f"In {name}"), (cut, f"{said[0].upper()}{said[1:]}. {squares}")]
        with ThreadPoolExecutor(THREADS) as pool:
            rows = list(pool.map(row, pages[number - 1]))
        notes = [*facts, "Each change is drawn at rest and then in the pose where it is largest, from the same side. The first part named is blue, the second is orange; dark shading marks solid overlap."] if rows else facts
        return page("Part contacts across poses", notes, rows)
    return ((file, drawn(n)) for n, file in enumerate(files, start)) if any(files) else drawn(start), "\n".join(words), True


ASKED = r"(\d+)(?:-(\d+))?"


def of_pages(start, stop):
    """What each of these pages adds to the name of its file."""
    return [f"-{n}" * (start < stop) for n in range(start, stop + 1)]


def asked_pages(text, last):
    """The first and the last page that somebody asks for, as far as there are any, what each adds to the name of its file, and what to say if they asked for more."""
    asked = re.fullmatch(ASKED, str(text))
    start, stop = (int(asked[1]), int(asked[2] or asked[1])) if asked else (0, 0)
    if not asked or stop < start:
        raise Unreadable("Write one page after --page, such as 6, or several, such as 6-12.")
    if not 0 < start <= last:
        raise Unreadable(f"There is no page {start}. The last one is {last}.")
    return start, min(stop, last), of_pages(start, stop)[:last - start + 1], [f"There {'is only 1 page' if last == 1 else f'are only {last} pages'}."] * (stop > last)


def part_contacts(args, parts):
    if asked := re.fullmatch(ASKED, str(args.page)):
        start, stop = int(asked[1]), int(asked[2] or asked[1])
        will_save(args, *of_pages(start, min(stop, start + 999)))  # more there never are, and what is wrong with it is said later
    if args.posed:
        with pose_memory(parts):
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
    with ThreadPoolExecutor(THREADS) as pool:
        lidded = [closed_up(part) or part for part in parts]
        measured = list(pool.map(surface, lidded))
    for number, part in enumerate(parts):
        # One after the other, as the order they are made in decides the order of the faces where two of them overlap.
        solid, count = measurable(lidded[number], measured[number])
        inside[part.group] += count
        if solid is not None:
            solids[number] = solid
    exact, close, beside, behind, met, states = EXACT * np.abs(bounds(parts)).max(), [], [], {}, {}, {}
    bodies, surfaces = Bodies({n: part.places for n, part in enumerate(parts) if len(part.faces)}, solids), []
    sheets = bodies.sheets()
    for pair in combinations(sorted([*solids, *sheets]), 2):
        if bodies.by_skin(pair):
            other, closed = parts[pair[0]].group != parts[pair[1]].group, all(n in solids for n in pair)
            found = meet(*map(bodies.skin, pair), near if other else 2 * exact) if other or closed else None
            surfaces += [pair] * bool(other and (closed or found))
            if found:
                met[pair], states[pair] = found, 2 if found[0] < 0 else int(not found[0])
                close.append((abs(found[0]), pair, found[0] <= 0))
            continue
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
                    behind[pair] = out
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
    between, sizes, differ = {}, {pair: size for size, pair, _ in close}, set(behind)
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
    start, stop, files, fewer = asked_pages(args.page or f"1-{matter}", len(pages))
    listed_only = {} if args.page else dict(sum(pages[stop:], []))  # found, and named without a picture
    drawn_now = dict(sum(pages[start - 1:stop], []))
    ordinary = {n for n, _ in numbered[large:]} & {*drawn_now, *listed_only}  # so many that the printed list puts them together by part
    one_by_one = args.out.with_name(f"{args.out.stem}-pairs.txt")
    will_save(args, *files, *["-pairs.txt"] * bool(ordinary))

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
    facts += by_surface([pair for pair in surfaces if not {*pair} & {*sheets}], sheets, names)
    if missing := [name for number, name in enumerate(names) if number not in solids and number not in sheets]:
        facts.append(not_measured(missing))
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
        seen = f"open end stops about {length(found[0], 2)} short" if end else skin_fact(found) if key in surfaces else fact(found[0], found[3], within and within[0])
        out, some = behind.get(key, {}), between.get(frozenset(parts[n].group for n in (i, j)), ())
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
            spots[number] = [parts[i], parts[j]], found, key not in surfaces, name, seen + "".join(f", {names[n]} comes out on the other side" for n in out)
    words += fewer
    if ordinary:
        words.append(f"All {len(shown)} pairs are listed one by one in {one_by_one.name}; the ordinary ones below are grouped by part.")
    words += printed
    for some in kinds.values():
        words += [together([one[:4] for one in some])] if len(some) > 3 else [said for *_, said in some]

    def drawn(number):
        """One page. The rest is smaller, so that many of a kind are side by side."""
        small, some = number > len(in_rows(numbered[:large], PAIRS)), [spots[n] for n, _ in pages[number - 1]]
        with ThreadPoolExecutor(THREADS) as pool:
            pictures = list(pool.map(lambda spot: close_ups(*spot[:2], whole, size=SIZE * 3 // 5 if small else SIZE, fill=spot[2]), some))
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
            notes.append("Each pair is shown alone, then sliced straight down. The first part named is blue, the second is orange; dark shading marks solid overlap. "
                         "Red rings circle the narrowest gap, deepest overlap or open end.")
        return page("Part contacts", notes, in_rows(tiles, 4))
    sheets = [(page, drawn(n)) for n, page in enumerate(files, start)]
    return [*sheets, *[("-pairs.txt", "\n".join(complete))] * bool(ordinary)], "\n".join(words), True


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--near", type=float, metavar="METERS", help="skip pairs farther apart than this (default: one hundredth of the model's longest side)")
    ap.add_argument("--posed", type=Path, nargs="+", default=[], metavar="POSE.glb", help="compare the model with these pose files or a folder of them (skipping rest.glb), each a still model with the same part names, and list what changed")
    ap.add_argument("--page", metavar="PAGE", help="which page of contacts to list and draw, or several at once, such as 6-12. Several are saved as contacts-6.png, contacts-7.png and so on (default: every page with pairs that matter, or page 1 with --posed)")
    run(part_contacts, ap)
