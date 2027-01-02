"""Turn refined cloth clay into a light game mesh within a triangle budget.

glopper tool cloth-mesh CLAY.glb --loops BODY.glb --triangles 12000 --out Trousers.glb --show trousers.png
glopper tool cloth-mesh CLOTHES.glb --part Shirt --loops BODY.glb --cover Coat.glb --triangles 12000 --out Shirt.glb
glopper tool cloth-mesh CLAY.glb --triangles 5000 --out Blanket.glb

Use in Game mesh for cloth of all kinds: shirts, trousers, skirts, wraps, blankets and flags (~4 min for a large wrap).
The clay must be a closed surface with a thickness. The mesh keeps only the seen side, a rounded rim on every border and
a short lining behind it, so its material has to be two-sided in the game. Strips narrower than about 6 times their
thickness have no room for hems and cannot be done.

Details:
  - --loops takes the body under the cloth in the same place (fitted Blockout base person, before cutting, melting or
    subdividing, or a quad .obj file) so its loops run through the mesh. Leave it out when no body fills the cloth or
    the cloth lies over itself (skirt, blanket, overlapping front); the mesh then follows the cloth alone.
  - Relief finer than --fine (default 1.5 times thickness) is left out for the bake and named: grooves (seams, slits)
    over their whole length, low steps too short or close to a border, and narrow fold groups (gathers) when triangles
    are too few (unless high enough to change the outline). Broad folds always stay; long sharp steps (such as above a
    cuff) get even rows in the bottom, on the edge and on each side.
  - --keep / --bake overrule that per feature: give a place X,Y,Z within 5 times the thickness of it (repeatable).
  - --cover takes models hiding part of the cloth in the same place; mesh goes coarse under them, and covered borders
    get no lining.
  - --cut also removes cloth that far or farther under --cover (default 0.1 m along the cloth from what shows). Check
    the widest poses first: cloth that is gone cannot close a gap.
  - --seen X,Y,Z names a point in front of the visible side for cloth seen from both sides, such as a flag.

Output: triangle count (and hem count), thickness and borders, error off the clay (median, 95%, 99% and worst places),
error without left-out relief, removed area, features left out for the bake or given their own rows, scratchy thin
triangles and crossings. --show draws clay, mesh and triangles side by side with close-ups of the worst spots.
"""
import hold_back  # noqa: F401, before NumPy

from pathlib import Path

import manifold3d
import numpy as np

import base_person
import grooves
import mesh_from_loops as ml
from build_clay import pack, save
from file_summary import shining
from grooves import ends_of as edges
from loops import FAR, Clay, Loops, out_of, triangles
from model import Part, Unreadable, facing, joined, listed, many, named, read, unit
from nearest import Faces
from picture import options, save_sheet, start
from surface import surface

PAIRS = 20_000       # places from which the other wall is looked for
WALL = 2.5           # times the usual thickness, for two walls to belong together
UNTANGLE = 8         # rounds for faces that go through each other
ROUNDER = 40         # rounds in which sides are turned
SNAP = 0.3           # of a side: a point this close to a cut slides onto it
# These are times the thickness of the cloth.
FINE = 1.5           # relief finer than this is left out
TIP = 0.75           # how far before its tip the cloth begins to turn over
WIDE = 2             # how wide the row along a border is
FAR_OFF = 5          # where the mesh ends farther off a border than this, there was no room for the row
HOLE = 8             # how far it is around a hole that is closed
CLEAR = 0.1          # how much more of the seen side is in sight, to be sure which it is
HEMS = 0.4           # how much of the budget the hems may take
WIDER = 1, 1.4, 2, 2.8  # how much wider their steps may get for that
LAYER = 12           # a border this far along the cloth, but much closer straight through, is that of another layer
LINING = 3, 8        # rows of lining behind it
BEND = 0.025         # how far a border may cut across its curve
MISS = 0.3           # how far the row along it may miss a turn of the border before it gets more points
TRIM = 1.5           # how much of each end of a line is left out
GAP = 12             # how far apart the ends of a line may be that goes around
SEEDS = 0.5          # how close to a line it is sure which side of it a place is on
HOLD = 0.6           # how long the sides of the sheet may be beside a step or a border
REACH = 20           # how far from a line the mesh may have a side that crosses it
CLOSE = 5            # how far off a place may lie that names a groove
NARROW = 6           # folds narrower than about this can be left out
HIGH = 1.2           # but not if they are higher than this, as they change the outline
NEXT = 1             # how far from a step's outer rows one more lies on each side
ENDS = 4.5           # how close to a border the rows of a step go: both are cut out 2 wide, and there are triangles between them
CRISP = 2            # how far beside a step relief is kept that is finer
KEPT = 0.01          # how much of it is left out there
HEAVY = 5            # how far off a place may lie for a turn of its shade by one radian
# In degrees.
BENT = 10            # how far the cloth turns where it is folded
POOR = 4             # how far the shade may turn off a fold in three quarters of it
# The fit to the clay.
ROUNDS = 4
STIFF, SLOW = 0.005, 0.2  # how much points move alike, and how much they stay
SHADE = 0.12         # keep the fit of the shade at a bend from pulling a flat face beside it
ALIKE = 0.5          # how much a place on the clay has to face as the mesh does
FIRST = 3            # times the budget, before sides are closed
SIDE = 3.5           # without loops: how long a side of a large quad is, for the area that each triangle gets
LONGEST = 1.4        # how long a side may get, in sides of the largest loops
SLIDE = 0.05         # how much a place counts that is moved along the cloth, against one that is moved off it
THIN = 7             # how many times as long as wide a triangle may get
TURNS = 600
SMOOTH = 64          # rounds that take the small steps out of a border
STARTS = 8           # places from which two rows are joined to see which fits
CORNER = 0.6         # how far a border turns at a corner, in radians over 1.5 times the thickness
BEYOND = 4, 0.25     # how far the clay may go on past the border, and how much farther than its line to count
MITER = 0.7          # how much of the way to the next border the lining may take, as in a corner
WORST = 3            # places named
TOLD = 6             # grooves named
APART = 0.25         # of the size of the cloth: loops that lie farther off are not those of the body in it


def solved(times, wanted, diagonal, start, rounds=300, close=1e-3):
    """Conjugate gradients, for several columns at once."""
    now, left = start, wanted - times(start)
    step = near = left / diagonal
    size = first = (left * near).sum(0)
    for _ in range(rounds):
        if (size <= close ** 2 * first).all():
            break
        there = times(step)
        far = size / np.maximum((step * there).sum(0), 1e-300)
        now, left = now + far * step, left - far * there
        near, before = left / diagonal, size
        size = (left * near).sum(0)
        step = near + size / np.maximum(before, 1e-300) * step
    return now


def summed(rows, values, count):
    if values.ndim == 1:
        return np.bincount(rows, values, count)
    return np.stack([np.bincount(rows, column, count) for column in values.T], 1)


# The side of the cloth that is seen

def walls(points, clay, count):
    """Some of the points, the place on the wall behind each, and how thick the cloth usually is. Only points with a wall close behind them."""
    some = np.arange(0, len(points), max(1, len(points) // count))
    out = clay.out[some]
    there, _ = clay.nearest(points[some] - out * 2e-4 * np.ptp(points, 0).max(), -out)
    far = np.linalg.norm(there - points[some], axis=1)
    inward = ((points[some] - there) * out).sum(1) > 0.8 * far
    if inward.mean() < 0.5:
        raise Unreadable("This clay has no back wall close behind the front, so it is not cloth with a thickness.")
    thick = float(np.median(far[inward]))
    good = inward & (far < WALL * thick)
    return some[good], there[good], thick


def evenly(points, faces, thick):
    """The same clay without triangles it doesn't need, and with none so long that it reaches from one side of the cloth to the other."""
    clay = manifold3d.Manifold(manifold3d.Mesh64(points, faces.astype(np.uint64)))
    if clay.status() != manifold3d.Error.NoError or not clay.num_tri():
        raise Unreadable("This clay is not one closed surface.")
    clay = clay.simplify(0.01 * thick)
    mesh = clay.refine_to_length(3 * thick).to_mesh64()
    return clay, mesh.vert_properties[:, :3], rounder(mesh.vert_properties[:, :3], mesh.tri_verts.astype(int), 0.02 * thick)


def rounder(points, faces, off):
    """A closed surface with sides turned wherever that makes two thin triangles rounder and moves it less than this."""
    faces, count = faces.copy(), len(points)
    for _ in range(ROUNDER):
        ends, third = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), np.concatenate([faces[:, 2], faces[:, 0], faces[:, 1]])
        keys = ends.min(1) * count + ends.max(1)
        order = np.argsort(keys, kind="stable")
        one, two = order[::2], order[1::2]
        keys = keys[one]
        (a, b), c, d = ends[one].T, third[one], third[two]
        p, q, u, v = (points[some] for some in (a, b, c, d))
        # Two triangles are best as they are if the angles across from their side are no more than half a turn together.
        score = sum(((p - some) * (q - some)).sum(1) / np.maximum(np.linalg.norm(np.cross(p - some, q - some), axis=1), 1e-300) for some in (u, v))
        across = np.cross(q - p, v - u)
        good = (score < -1e-3) & (abs((across * (u - p)).sum(1)) < off * np.linalg.norm(across, axis=1))
        before = np.cross(q - p, u - p) + np.cross(p - q, v - q)
        for some in (np.cross(v - p, u - p), np.cross(q - v, u - v)):
            good &= (some * before).sum(1) > 0
        new = np.minimum(c, d) * count + np.maximum(c, d)
        rows = np.flatnonzero(good)
        rows = rows[~np.isin(new[rows], keys)]
        rows = rows[np.argsort(score[rows], kind="stable")]
        rows = rows[np.sort(np.unique(new[rows], return_index=True)[1])]
        # Each triangle only once a round, with its worst side.
        sides, rank, first = np.stack([one[rows], two[rows]], 1) % len(faces), np.arange(len(rows)), np.full(len(faces), len(rows))
        np.minimum.at(first, sides.ravel(), np.repeat(rank, 2))
        chosen = (first[sides] == rank[:, None]).all(1)
        if not chosen.any():
            break
        rows, sides = rows[chosen], sides[chosen]
        faces[sides[:, 0]], faces[sides[:, 1]] = np.stack([a[rows], d[rows], c[rows]], 1), np.stack([d[rows], b[rows], c[rows]], 1)
    return faces


def sided(points, faces, clay, front=None):
    """How surely each point lies on the seen side of the cloth, above 0, or on the other, below 0, and by how much more of it is in sight. The two walls lie
    back to back, so whatever one is, the other is not. The wall closest to `front` is seen."""
    out, count = clay.out, len(points)
    some, there, thick = walls(points, clay, count)
    face = faces[Faces(points[faces]).nearest(there)[1]]
    other = face[np.arange(len(face)), ((points[face] - there[:, None]) ** 2).sum(2).argmin(1)]
    seen = ml.sight(points, out, points)
    a, b = edges(faces).T
    # Each wall is one side as a whole, as the inner flap of an overlap shows nothing but its lining. It ends well before the rim, where no wall lies behind
    # a point or the place behind it moves the other way.
    behind = np.full((count, 3), np.nan)
    behind[some] = there
    bad = ~(((points[a] - points[b]) * (behind[a] - behind[b])).sum(1) > 0) | ((out[a] * out[b]).sum(1) < 0.5)
    ends = np.zeros(count, bool)
    ends[np.r_[a[bad], b[bad]]] = True
    inner = grooves.reach(points, faces, ends, 2 * thick) > thick
    wall = joined(count, np.stack([a, b], 1)[inner[a] & inner[b]])
    votes, size = np.bincount(wall[some], seen[some] - seen[other], count), np.bincount(wall[some], minlength=count)
    clear = abs(votes[size.argmax()]) / size.max()
    if front is not None:
        votes[wall[inner][((points[inner] - front) ** 2).sum(1).argmin()]], clear = np.inf, 1
    step = max(1, len(some) // PAIRS)
    some, other = some[::step], other[::step]
    side = float(np.median(np.linalg.norm(points[a] - points[b], axis=1)))
    pull = (side / thick) ** 2 * count / len(some)

    def times(x):
        apart, both = x[a] - x[b], pull * (x[some] + x[other])
        return summed(np.r_[a, b, some, other], np.concatenate([apart, -apart, both, both]), count) + 1e-3 * pull * x
    diagonal = np.bincount(np.r_[a, b], minlength=count) + pull * np.bincount(np.r_[some, other], minlength=count) + 1e-3 * pull
    wanted, start = np.zeros(count), np.zeros(count)
    wanted[some] = 0.05 * pull * np.sign(votes[wall[some]] - votes[wall[other]]) * (inner[some] & inner[other])
    return solved(times, wanted[:, None], diagonal[:, None], start[:, None], close=1e-2)[:, 0], clear


def cut(points, faces, far, *more, snap=0.0):
    """The part of a surface where `far` is above 0, with points right on the line. Those close to it slide onto it. `more` goes along."""
    values, far = [points.copy(), *(some.copy() for some in more)], far.astype(float).copy()
    if snap:
        a, b = edges(faces).T
        cross = far[a] * far[b] < 0
        a, b = a[cross], b[cross]
        share = far[a] / (far[a] - far[b])
        one, other, share = np.r_[a, b], np.r_[b, a], np.r_[share, 1 - share]
        order = np.lexsort((share, one))
        order = order[np.r_[True, np.diff(one[order]) > 0]] if len(order) else order
        order = order[share[order] < snap]
        one, other, share = one[order], other[order], share[order, None]
        for some in values:
            some[one] += (share if some.ndim > 1 else share[:, 0]) * (some[other] - some[one])
        far[one] = 0
    up, count = far >= 0, len(points)
    ends = edges(faces)
    ends = ends[up[ends[:, 0]] != up[ends[:, 1]]]
    a, b = ends.T
    share = (far[a] / (far[a] - far[b]))[:, None]
    values = [np.concatenate([some, some[a] + (share if some.ndim > 1 else share[:, 0]) * (some[b] - some[a])]) for some in values]
    key, number = a * count + b, np.where(far[a] == 0, a, np.where(far[b] == 0, b, count + np.arange(len(a))))

    def middle(p, q):
        return number[np.searchsorted(key, np.minimum(p, q) * count + np.maximum(p, q))]
    many = up[faces].sum(1)
    kept = [faces[(many == 3) & (far[faces] > 0).any(1)]]

    def turned(rows, first):
        some = faces[rows]
        return (some[np.arange(len(some)), (first[rows].argmax(1) + k) % 3] for k in range(3))
    a, b, c = turned(many == 1, up[faces])
    kept.append(np.stack([a, middle(a, b), middle(a, c)], 1))
    a, b, c = turned(many == 2, ~up[faces])
    p, q, at = middle(a, b), middle(a, c), values[0]
    short = np.linalg.norm(at[p] - at[c], axis=1) <= np.linalg.norm(at[b] - at[q], axis=1)
    kept += [np.where(short[:, None], np.stack([p, b, c], 1), np.stack([p, b, q], 1)), np.where(short[:, None], np.stack([p, c, q], 1), np.stack([b, c, q], 1))]
    faces = np.concatenate(kept)
    used, faces = np.unique(unpinched(faces[(faces != np.roll(faces, 1, 1)).all(1)]), return_inverse=True)
    return faces.reshape(-1, 3), *(some[used] for some in values)


def split(faces, ends, count):
    """The faces with a new point in the middle of each of these sides, numbered from `count`."""
    key = ends[:, 0] * count + ends[:, 1]
    order = np.argsort(key)
    a, b = faces, np.roll(faces, -1, 1)
    want = np.minimum(a, b) * count + np.maximum(a, b)
    at = np.minimum(np.searchsorted(key[order], want), len(key) - 1)
    new = np.where(key[order][at] == want, count + order[at], -1)
    many, kept = (new >= 0).sum(1), [faces[(new < 0).all(1)]]
    for number in (1, 2, 3):
        rows = np.flatnonzero(many == number)
        first = (new[rows] >= 0).argmax(1) if number != 2 else ((new[rows] < 0).argmax(1) + 1) % 3
        (a, b, c), (p, q, r) = (([some[rows, (first + k) % 3] for k in range(3)]) for some in (faces, new))
        found = {1: [(a, p, c), (p, b, c)], 2: [(p, b, q), (a, p, q), (a, q, c)], 3: [(a, p, r), (p, b, q), (r, q, c), (p, q, r)]}[number]
        kept += [np.stack(some, 1) for some in found]
    return np.concatenate(kept)


def finer(points, faces, near, long, inside):
    """The same surface with no side longer than this at the points that are `near`. New points are `inside` if an end of their side is."""
    while True:
        a, b = ends = edges(faces).T
        some = (near[a] | near[b]) & (np.linalg.norm(points[a] - points[b], axis=1) > long)
        if not some.any():
            return points, faces, inside
        a, b = ends = ends[:, some]
        faces = split(faces, ends.T, len(points))
        points, near, inside = np.concatenate([points, (points[a] + points[b]) / 2]), np.r_[near, near[a] & near[b]], np.r_[inside, inside[a] | inside[b]]


def rims(faces):
    """The open edges as loops of points in order, the surface on their left."""
    ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    count = ends.max() + 1
    after = dict(ends[~np.isin(ends[:, 0] * count + ends[:, 1], ends[:, 1] * count + ends[:, 0])].tolist())
    found = []
    while after:
        first = at = next(iter(after))
        loop = [first]
        while (at := after.pop(at, first)) != first:
            loop.append(at)
        found.append(np.array(loop))
    return found


def filled(loop, faces, *values):
    """With this open edge closed, all to one point in its middle."""
    faces = np.concatenate([faces, np.stack([np.roll(loop, -1), loop, np.full(len(loop), len(values[0]))], 1)])
    return faces, *(np.concatenate([some, some[loop].mean(0, keepdims=True)]) for some in values)


def mended(faces, points, *values, least):
    """Without holes that are too small for a hem."""
    for loop in rims(faces):
        if np.linalg.norm(points[loop] - points[np.roll(loop, 1)], axis=1).sum() < least:
            faces, points, *values = filled(loop, faces, points, *values)
    return faces, points, *values


def unpinched(faces):
    """Without the smaller part where a surface hangs together in no more than a point, so every open edge is one line."""
    while True:
        ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        count = ends.max() + 1
        open_ = np.bincount(ends[~np.isin(ends[:, 0] * count + ends[:, 1], ends[:, 1] * count + ends[:, 0]), 0])
        gone = []
        for p in np.flatnonzero(open_ > 1):
            fans = []
            for row in np.flatnonzero((faces == p).any(1)):
                own = set(faces[row].tolist()) - {p}
                near = [fan for fan in fans if fan[1] & own]
                fans = [fan for fan in fans if not fan[1] & own] + [([row, *(k for fan in near for k in fan[0])], own.union(*(fan[1] for fan in near)))]
            gone += [k for fan in sorted(fans, key=lambda fan: -len(fan[0]))[1:] for k in fan[0]]
        if not gone:
            return faces
        faces = np.delete(faces, np.unique(gone), 0)


def pieces(points, faces):
    """One number per face for the piece it belongs to."""
    return joined(len(points), np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]]))[faces[:, 0]]


def missing(part, mesh, cloth):
    """Bounds of pieces of the original clay with no piece in the export. A cut can split off scraps anywhere in between."""
    points, faces = part.welded
    group = pieces(points, faces)
    left = set(np.unique(group))
    if len(left) > 1:
        p, f = mesh.welded
        island = pieces(p, f)
        # Each piece votes as a whole, so a hem near another piece cannot speak for it.
        clay = Faces(points[faces])
        near = group[clay.nearest(p[f].mean(1))[1]]
        for k in np.unique(island):
            left.discard(np.bincount(near[island == k]).argmax())
        cut = set()
        if left and cloth.deep is not None:
            # Only a piece still present on the sheet could have been removed by the cut.
            on = group[clay.nearest(cloth.sheet.points)[1]]
            cut = set(on) - set(on[cloth.deep <= cloth.least])
        for k in sorted(left):
            piece = points[faces[group == k].ravel()]
            yield piece.min(0), piece.max(0), k in cut


def largest(faces, *values, least=0.002):
    """Without small loose pieces."""
    group = pieces(values[0], faces)
    size = np.bincount(group)
    keep = size > least * size.max()
    faces = faces[keep[group]]
    used, faces = np.unique(faces, return_inverse=True)
    return faces.reshape(-1, 3), *(some[used] for some in values)


def calmed(points, faces, wide, less, rounds=2):
    """The surface without relief finer than about this. Folds stay. `less` says for each point how much of that is done there, up to 1. With more `rounds` at
    a smaller `wide`, less is taken of what is a little wider."""
    a, b, c = faces.T
    size = np.linalg.norm(facing(points, faces), axis=1)
    area = np.bincount(faces.ravel(), np.repeat(size / 6, 3), len(points))
    one, other, much = [], [], []
    for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
        one.append(i)
        other.append(j)
        much.append(np.clip(((points[i] - points[k]) * (points[j] - points[k])).sum(1) / np.maximum(size, 1e-300), 0.02, 8) / 2)
    one, other, much = np.concatenate(one), np.concatenate(other), np.concatenate(much) * wide ** 2 / 4
    much *= np.minimum(less[one], less[other])
    key, row = np.unique(np.minimum(one, other) * len(points) + np.maximum(one, other), return_inverse=True)
    one, other, much = *np.divmod(key, len(points)), np.bincount(row.ravel(), much)
    diagonal = area + np.bincount(one, much, len(points)) + np.bincount(other, much, len(points))

    def times(x):
        apart = much[:, None] * (x[one] - x[other])
        return area[:, None] * x + summed(np.r_[one, other], np.concatenate([apart, -apart]), len(points))

    def soft(now, start):
        for _ in range(rounds):
            now = start = solved(times, area[:, None] * now, diagonal[:, None], start, close=0.02)
        return now
    # What the first time took away is softened too and put back: that is the part of the folds in it.
    now = soft(points, points)
    return now + soft(points - now, np.zeros_like(points))


def bridged(line, skip):
    """The values along a closed line, with those to skip straight between the ones beside them."""
    rows = np.flatnonzero(~skip)
    if not len(rows) or not skip.any():
        return line
    every, count = np.arange(len(line)), len(line)
    return np.stack([np.interp(every, np.r_[rows[-1] - count, rows, rows[0] + count], np.r_[column[rows[-1]], column[rows], column[rows[0]]]) for column in line.T], 1)


def reach_along(points, faces, first, most):
    """How far each point lies from the nearest of these, along the surface, and which one that is. `first` has how far each of them starts."""
    middle, half = (points[list(first)].max(0) + points[list(first)].min(0)) / 2, np.ptp(points[list(first)], 0) / 2 + most
    ends = edges(faces)
    ends = ends[(abs(points[ends[:, 0]] - middle) < half).all(1)]
    near = {}
    for (a, b), long in zip(ends.tolist(), np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1).tolist()):
        near.setdefault(a, []).append((b, long))
        near.setdefault(b, []).append((a, long))
    reached, before = grooves.reached(near, first, np.ones(len(points), bool), most, first)
    far, start = np.full(len(points), most), np.full(len(points), -1)
    for p, back in before.items():
        far[p], start[p] = reached[p], p if back == -1 else start[back]
    return far, start


class Step:
    """A long step in the cloth: the `rows` of places that the mesh gets there, one along its bottom and one along its edge if it has a sharp one, and for
    each point of the sheet how far it lies from them along the sheet, on which side, and beside which place."""

    def __init__(self, line, closed, sheet, solid, thick, sharp):
        self.closed, points = closed, sheet.points
        line = solid.nearest(line)[0]
        long = np.linalg.norm(np.diff(np.concatenate([line, line[:1]]) if closed else line, axis=0), axis=1)
        far, ends = np.r_[0, np.cumsum(long)], np.roll(line, -1, 0) if closed else np.r_[line[1:], 2 * line[-1:] - line[-2:-1]]
        ways = unit(ends - line)

        def seeds(line, reach=SEEDS):
            rows = np.flatnonzero((points > line.min(0) - thick).all(1) & (points < line.max(0) + thick).all(1))
            there, piece = Faces(grooves.threes(np.concatenate([line, line[:1]]) if closed else line)).nearest(points[rows])
            away = np.linalg.norm(points[rows] - there, axis=1)
            some = away < reach * thick
            return rows[some], there[some], piece[some], away[some]
        # The bottom alone can face like either wall. Everything close to it together faces out between them.
        rows, _, piece, _ = seeds(line, 1)
        out = unit(ring_mean(summed(piece, sheet.out[rows], len(line)), 8))
        rows, there, piece, away = seeds(line)
        first = dict(zip(rows.tolist(), away[:, None].tolist()))
        self.far, start = reach_along(points, sheet.faces, first, REACH * thick)
        side, beside = np.zeros(len(points)), np.zeros(len(points))
        side[rows] = np.where(((points[rows] - there) * np.cross(out[piece], ways[piece])).sum(1) >= 0, 1, -1)
        beside[rows] = far[piece] + np.linalg.norm(there - line[piece], axis=1)
        self.side, self.beside, self.long, self.bottom = np.where(start >= 0, side[start], 0), np.where(start >= 0, beside[start], 0), far[-1], line
        below, over = (self.edge(sheet, solid, thick, sharp, side) for side in (-1, 1))
        self.rows = [row for row in (below, line, over) if row is not None]
        for row in self.rows:
            more, _, _, away = seeds(row)
            for p, off in zip(more.tolist(), away.tolist()):
                first[p] = [min(off, first.get(p, [np.inf])[0])]
        low, (self.far, start) = self.far, reach_along(points, sheet.faces, first, REACH * thick)
        # One more on each side, so that the round of an edge and the foot of a wall get even points too.
        near = np.where(low > low[start], np.maximum(0.5 * thick - abs(self.far - NEXT * thick), 0), 0)
        below, over = (self.row(sheet, solid, (self.side == side) & (near > 0) & np.isin(start, seeds(line if row is None else row)[0]), near)
                       for side, row in ((-1, below), (1, over)))
        self.rows = [row for row in (below, *self.rows, over) if row is not None]

    def edge(self, sheet, solid, thick, sharp, side):
        """The row along the edge on this side, if there is a sharp one: beside each place of the bottom, the middle of what is sharp there."""
        return self.row(sheet, solid, (self.side == side) & (sharp > grooves.EDGED * thick) & (self.far < grooves.EDGE * thick) & (self.far > 0.5 * thick), sharp ** 2)

    def row(self, sheet, solid, some, much):
        """The row through these points of the sheet, weighed, if there are some along most of the step."""
        rows, count = np.flatnonzero(some), len(self.bottom)
        at, pad = np.minimum((self.beside[rows] / self.long * count).astype(int), count - 1), 0 if self.closed else SMOOTH
        total, off = np.bincount(at, much[rows], count), summed(at, (sheet.points[rows] - self.bottom[at]) * much[rows, None], count)
        if (ring_mean(1.0 * (total > 0), 4) > 0).mean() < grooves.MOST:
            return None
        # How far they lie from the bottom, evened out along it.
        total, off = (ring_mean(np.pad(some, ((pad, pad), (0, 0))), SMOOTH)[pad:pad + count] for some in (total[:, None], off))
        return solid.nearest(self.bottom + off / np.maximum(total, 1e-300))[0]

    def spaced(self, thick, longest, bend):
        """The places for the points of each row."""
        return [spaced(row, thick, longest, bend, self.closed) for row in self.rows]


def smooth(line, closed):
    """A line without its small steps. The ends of one that is not closed stay where they are."""
    if closed:
        return softened(line, SMOOTH)
    # It goes on beyond each end, turned around it.
    more = min(len(line) - 1, 2 * SMOOTH)
    return softened(np.pad(line, ((more, more), (0, 0)), "reflect", reflect_type="odd"), SMOOTH)[more:more + len(line)]


def drawn_out(line, closed, thick):
    """The line in even steps, without its ends, which are not sure. If those of one that goes around nearly meet, it is closed."""
    line = np.concatenate([line, line[:1]]) if closed else line
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    off = 0 if closed else TRIM * thick
    at = np.linspace(off, far[-1] - off, max(16, int(far[-1] / (thick / 4))))
    line = np.stack([np.interp(at, far, column) for column in line.T], 1)
    gap = line[0] - line[-1]
    if closed:
        line = line[:-1]
    elif np.linalg.norm(gap) < min(GAP * thick, 0.2 * far[-1]) and min(gap @ (line[-1] - line[-9]), gap @ (line[8] - line[0])) > 0:
        closed, count = True, max(1, int(np.linalg.norm(gap) / (thick / 4)))
        line = np.concatenate([line, line[-1] + gap * (np.arange(1, count) / count)[:, None]])
    return smooth(line, closed), closed


class Border:
    """The lines where the cloth ends, and how far places lie from them."""

    def __init__(self, lines):
        self.lines = lines
        ends = np.concatenate([np.stack([line, np.roll(line, -1, 0)], 1) for line in lines])
        self.faces = Faces(np.concatenate([ends, ends[:, 1:]], 1))
        self.number = np.repeat(np.arange(len(lines)), [len(line) for line in lines])

    @classmethod
    def along(cls, points, loops, calm, skip):
        """Evenly along these open edges, without their small steps. Points to `skip`, as where a groove ends, don't count."""
        lines = []
        for loop in loops:
            line = bridged(points[loop], skip[loop])
            far = np.r_[0, np.cumsum(np.linalg.norm(np.roll(line, -1, 0) - line, axis=1))]
            count = max(16, int(far[-1] / (calm / 4)))
            line = np.stack([np.interp(np.arange(count) * far[-1] / count, far, np.r_[column, column[:1]]) for column in line.T], 1)
            lines.append(softened(line, SMOOTH))
        return cls(lines)

    def nearest(self, places):
        """The place on the lines, how far that is, and which line."""
        there, row = self.faces.nearest(places)
        return there, np.linalg.norm(there - places, axis=1), self.number[row]


class Fold:
    """Narrow folds side by side: which `rows` of the sheet they are, where, how `high`, and whether they are left `out`, or the maker said they stay."""

    def __init__(self, rows, places, high):
        self.rows, self.places, self.high, self.out, self.kept, self.poor = rows, places, high, False, False, False


class Cloth:
    """Clay of cloth: how thick it is, its `whole` surface, the side that is seen as a `sheet` without fine relief, and the lines where that ends."""

    def __init__(self, points, faces, fine=None, keep=(), bake=(), front=None):
        self.thick, self.deep, self.least = walls(points, Clay(points, faces), 2000)[2], None, 0
        self.fine = fine or FINE * self.thick
        self.clay, points, faces = evenly(points, faces, self.thick)
        self.whole = Clay(points, faces)
        side, self.clear = sided(points, faces, self.whole, front)
        # The cut can round off a corner. Keep the actual clay on both sides of its line for measuring the rim.
        across = side[faces] > 0
        rim = points[np.unique(faces[across.any(1) & ~across.all(1)])]
        faces, points = largest(*cut(points, faces, side, snap=SNAP))
        faces, points = mended(faces, points, least=HOLE * self.thick)
        if not (lines := rims(faces)):
            raise Unreadable("No border was found on this cloth, so there is no seen side to keep.")
        self.creases = grooves.creases(points, faces, self.thick, [points[np.r_[loop, loop[:1]]] for loop in lines])
        asked = [(place, bake_) for some, bake_ in ((keep, False), (bake, True)) for place in some if not self.told(place, bake_)]
        self.grooves, steps = [one for one in self.creases if one.groove], [one for one in self.creases if one.step]

        def those(rows, reach):
            """The points in these rows, and those close to them."""
            some = np.zeros(len(points), bool)
            some[np.concatenate([[], *rows]).astype(int)] = True
            return grooves.spread(points, faces, some, reach * self.thick) if reach else some
        gone = those([one.area for one in self.grooves], grooves.LIP) & ~those([one.area for one in steps], 0)
        self.taken = Faces(points[faces[gone[faces].any(1)]]) if gone.any() else None
        self.tips = Border.along(points, lines, self.thick, gone)
        self.front = np.concatenate([points, rim[self.tips.nearest(rim)[1] < FAR_OFF * self.thick]])
        points = grooves.filled(points, faces, gone, solved, summed)
        rows = [one.row for one in steps]
        points, faces, gone = finer(points, faces, those(rows, grooves.EDGE) | (self.tips.nearest(points)[1] < WIDE * self.thick), HOLD * self.thick, gone)
        sharp = grooves.edged(points, faces, Clay(points, faces).out, np.concatenate([[], *rows]).astype(int), self.thick)
        # Close to a border a step gets no rows, so it fades before that.
        less = np.where(those([row[self.tips.nearest(points[row])[1] > (ENDS + 1) * self.thick] for row in rows], CRISP), KEPT, 1.0)
        for _ in range(8):
            less = summed(faces.ravel(), np.repeat(less[faces].mean(1), 3), len(points)) / np.maximum(np.bincount(faces.ravel(), minlength=len(points)), 1)
        steps = [drawn_out(points[one.row], one.closed, self.thick) for one in steps]
        rim = np.zeros(len(points), bool)
        rim[np.concatenate(rims(faces))] = True
        self.way = grooves.reach(points, faces, rim, LAYER * self.thick)
        far = self.off(self.tips, points, self.way) - TIP * self.thick
        faces, points, gone, sharp = mended(*largest(*cut(calmed(points, faces, self.fine, less), faces, far, 1.0 * gone, sharp, snap=SNAP)), least=HOLE * self.thick)
        lines, rim = rims(faces), np.zeros(len(points), bool)
        if len(lines) != len(self.tips.lines):
            self.narrow(points[min(lines, key=len)].mean(0))
        rim[np.concatenate(lines)] = True
        self.rim, self.border, self.way = rim, Border.along(points, lines, self.thick, gone > 0), grooves.reach(points, faces, rim, LAYER * self.thick)
        self.lies(points, faces)
        self.follow(steps, sharp)
        self.folds = self.folded()
        for place, bake_ in asked:
            far = [np.linalg.norm(one.places - place, axis=1).min() for one in self.folds]
            if not far or min(far) > CLOSE * self.thick:
                raise Unreadable(f"No groove, step or fold was found at {ml.where(place, {}, 0)}.")
            one = self.folds[int(np.argmin(far))]
            one.out, one.kept = bake_, not bake_
        self.leave([one for one in self.folds if one.out])

    def narrow(self, place):
        raise Unreadable(f"This cloth is narrower than its two hems at {ml.where(place, {}, 0)}. Each needs {1000 * (WIDE + TIP) * self.thick:.0f} mm.")

    def off(self, border, places, way):
        """How far these places lie from the border. `way` is how far that is along the cloth, as it can lie close behind them under another layer."""
        far = border.nearest(places)[1]
        return np.where((way > 1.5 * far + self.thick) & (far < LAYER / 2 * self.thick), way, far)

    def cut(self, covers, least):
        """Marks the cloth that lies at least this far, along it, from any place where the covers leave it in sight."""
        points, faces = self.sheet.points, self.sheet.faces
        self.least, self.deep = least, grooves.reach(points, faces, seen(self.sheet, covers), 2 * least)
        area = np.linalg.norm(facing(points, faces), axis=1) / 2
        self.taken_away = area[(self.deep[faces] > least).all(1)].sum()
        if not 0 < self.taken_away < 0.99 * area.sum():
            raise Unreadable(f"{'Nothing' if not self.taken_away else 'All'} of this cloth lies {100 * least:g} cm or more under --cover. Give --cut another distance, or leave it out.")

    def left(self, places):
        """How far each place lies before the line where cloth is taken away, below 0 beyond it."""
        if self.deep is None:
            return np.full(len(places), np.inf)
        rows, share = self.along(places)
        return self.least - (self.deep[rows] * share).sum(1)

    def bare(self, loop):
        """Whether these points of an open edge lie along the line where cloth was taken away."""
        return np.median(self.left(loop)) < 0.1 * self.least

    def lies(self, points, faces):
        self.sheet, self.solid = Clay(points, faces, self.rim), Faces(points[faces])

    def told(self, place, groove):
        """What the maker says about the groove or step closest to this place, if there is one."""
        far = [np.linalg.norm(Faces(grooves.threes(one.places)).nearest(place[None])[0] - place) for one in self.creases]
        if not far or min(far) > CLOSE * self.thick:
            return False
        one = self.creases[int(np.argmin(far))]
        one.groove, one.step = groove, not groove
        return True

    def folded(self):
        """The narrow folds, in groups: where the sheet turns away from how it lies without them."""
        points, faces, thick = self.sheet.points, self.sheet.faces, self.thick
        self.plain = calmed(points, faces, NARROW / 3 * thick, np.ones(len(points)), 4)
        turn = (Clay(self.plain, faces).out * self.sheet.out).sum(1)
        some = (turn < np.cos(np.radians(BENT))) & (self.off(self.border, points, self.way) > WIDE * thick) & (self.apart(points) > (WIDE + 1) * thick)
        some = grooves.spread(points, faces, some, WIDE * thick)
        ends = edges(faces)
        group = np.where(some, joined(len(points), ends[some[ends].all(1)]), -1)
        order = np.argsort(group, kind="stable")[(~some).sum():]
        area = np.bincount(faces.ravel(), np.repeat(np.linalg.norm(facing(points, faces), axis=1) / 6, 3), len(points))
        high = abs(((points - self.plain) * self.sheet.out).sum(1)) / thick
        found = [Fold(rows, points[rows], np.percentile(high[rows], 98)) for rows in np.split(order, np.flatnonzero(np.diff(group[order])) + 1)
                 if len(rows) and area[rows].sum() > (NARROW * thick) ** 2]
        for end in [line[k] for step in self.rows if not step.closed for line in step.rows[1:-1] for k in (0, -1)]:
            # Where the rows of a step end before it does, the rest of it stays too.
            for one in found:
                if np.linalg.norm(one.places - end, axis=1).min() < CLOSE * thick:
                    one.high = np.inf
        return sorted(found, key=lambda one: -np.ptp(one.places, 0).max())

    def leave(self, folds):
        """The sheet without these folds."""
        if folds:
            faces, much = self.sheet.faces, np.zeros(len(self.sheet.points))
            much[np.concatenate([one.rows for one in folds])] = 1
            for _ in range(8):
                much = summed(faces.ravel(), np.repeat(much[faces].mean(1), 3), len(much)) / np.maximum(np.bincount(faces.ravel(), minlength=len(much)), 1)
            self.lies(self.sheet.points + much[:, None] * (self.plain - self.sheet.points), faces)

    def follow(self, lines, sharp):
        """Keeps the steps that have room for rows on both sides."""
        self.rows = []
        for line, closed in sorted(lines, key=lambda some: -len(some[0])):
            free = self.inside(line) > ENDS * self.thick
            for step in self.rows:
                free &= np.linalg.norm(Faces(np.concatenate([grooves.threes(row) for row in step.rows])).nearest(line)[0] - line, axis=1) > grooves.ROOM * self.thick
            while True:
                if not free.all():
                    # The longest piece that has.
                    cuts = np.flatnonzero(np.diff(np.r_[False, free, False].astype(int))).reshape(-1, 2)
                    a, b = cuts[np.argmax(cuts[:, 1] - cuts[:, 0])] if len(cuts) else (0, 0)
                    line, closed = line[a:b], False
                if (len(line) - 1) * self.thick / 4 <= (grooves.LONG - 2 * TRIM) * self.thick:
                    break
                step = Step(line, closed, self.sheet, self.solid, self.thick, sharp)
                rows = np.concatenate(step.rows)
                near = rows[self.inside(rows) < ENDS * self.thick]
                if not len(near):
                    self.rows.append(step)
                    break
                # Its other rows come closer to the border than its bottom.
                free = np.ones(len(line), bool)
                free[((near[:, None] - line[None]) ** 2).sum(2).argmin(1)] = False

    def along(self, places):
        """The sheet at these places: the corners of the face there, and how much each counts."""
        there, face = self.solid.nearest(places)
        rows = self.sheet.faces[face]
        a, b, c = (self.sheet.points[rows[:, k]] - there for k in range(3))
        share = np.stack([np.linalg.norm(np.cross(p, q), axis=1) for p, q in ((b, c), (c, a), (a, b))], 1)
        return rows, share / np.maximum(share.sum(1), 1e-300)[:, None]

    def apart(self, places):
        """How far each place lies from the nearest step, along the sheet."""
        if not self.rows:
            return np.full(len(places), np.inf)
        rows, share = self.along(places)
        return np.min([(step.far[rows] * share).sum(1) for step in self.rows], 0)

    def owner(self, places):
        """The number of the border these places lie along. After those come the two sides of each step."""
        _, far, number = self.border.nearest(places)
        most, found = np.median(far), int(np.bincount(number).argmax())
        for k, step in enumerate(self.rows):
            rows, share = self.along(places)
            if (much := np.median((step.far[rows] * share).sum(1))) < most:
                side = step.closed and np.median((step.side[rows] * share).sum(1)) > 0
                most, found = much, len(self.border.lines) + 2 * k + side
        return found

    def grooved(self, places):
        """Which of these places lie at a groove that was taken out."""
        return np.zeros(len(places), bool) if self.taken is None else np.linalg.norm(self.taken.nearest(places)[0] - places, axis=1) < 1.5 * self.thick

    def inside(self, places):
        """How far each place lies from the border, below 0 beyond it."""
        rows, share = self.along(places)
        beyond = (share * ~self.sheet.rim[rows]).sum(1) <= 1e-3
        return self.off(self.border, places, (share * self.way[rows]).sum(1)) * np.where(beyond, -1, 1)


def placed(text):
    try:
        place = np.array([float(some) for some in text.split(",")])
        if place.shape == (3,) and np.isfinite(place).all():
            return place
    except ValueError:
        pass
    raise Unreadable(f'"{text}" must be three numbers, X,Y,Z in meters, without spaces.')


# The loops

def whole_person(who, own):
    """The parts of a base person as one mesh of quads. `own` has the points of each part as a maker has shaped it."""
    first, last, quads, under, count = [], [], [], [], 0
    stored = base_person.stored(who)[0]
    for name in own:
        start, rows, _ = ml.person(who, name)
        first.append(start)
        last.append(ml.person(who, name, own[name])[0])
        used, hidden = np.unique(base_person.quads(who, name)[0]), stored[name][2]
        under.append(np.array([k < len(hidden) and hidden[k] for k in used]))
        quads.append(rows + count)
        count += len(start)
    first, last, quads, under = (np.concatenate(some) for some in (first, last, quads, under))
    place = np.unique(np.round(first / base_person.STEP), axis=0, return_inverse=True)[1].ravel()
    share = np.where(under, 1e-6, 1)
    points = summed(place, last * share[:, None], place.max() + 1) / np.bincount(place, share)[:, None]
    quads = place[quads[~under[quads].any(1)]]
    used, quads = np.unique(quads, return_inverse=True)
    return points[used], quads.reshape(-1, 4)


def loops_for(given):
    """The points and quads of the body under the cloth."""
    if given.suffix.lower() == ".obj":
        return ml.read_quads(given)
    stored, own = base_person.stored("woman")[0], {}
    for part in read([given]):
        name = part.title.split("/")[-1]
        if name in stored and not name.startswith("Eye") and (points := ml.own_points(part, stored[name])) is not None:
            own[name] = points
    if not own:
        raise Unreadable(f"{given.name} has no part with the base person's points. Give the fitted Blockout base person (before it was cut, melted or subdivided), or a quad .obj file.")
    return whole_person("woman", own)


def trimmed(points, quads, cloth):
    """Only the quads that the cloth covers, and two rows more."""
    faces, sheet = triangles(quads), cloth.sheet
    some = np.arange(0, len(sheet.points), max(1, len(sheet.points) // 5000))
    near, _ = Faces(points[faces]).nearest(sheet.points[some])
    keep = cloth.inside(points) > 0
    if not keep.any() or np.median(np.linalg.norm(near - sheet.points[some], axis=1)) > APART * np.linalg.norm(np.ptp(sheet.points, 0)):
        raise Unreadable("--loops does not lie under this cloth. Both must be in the same place and at the same size.")
    # What the clay itself lies closest to, so a hand beside the hip is left out.
    rows = np.flatnonzero(keep[quads].any(1))
    group = joined(len(points), np.concatenate([quads[rows][:, [0, 1]], quads[rows][:, [1, 2]], quads[rows][:, [2, 3]]]))
    near = Clay(points, faces).nearest(sheet.points[some], sheet.out[some])[0]
    face = faces[Faces(points[faces]).nearest(near)[1]][:, 0]
    votes = np.bincount(group[face[keep[face]]], minlength=len(points))
    keep &= votes[group] > 0.03 * votes.sum()
    for _ in range(2):
        wide = np.zeros(len(points), bool)
        wide[quads[keep[quads].any(1)]] = True
        keep = wide
    quads = quads[keep[quads].all(1)]
    used, quads = np.unique(quads, return_inverse=True)
    return points[used], quads.reshape(-1, 4)


# The mesh

def closed(points, faces, out, fixed, longest, count, weigh, heavy, bare=()):
    """The mesh with sides closed until so many faces are left, always where place and shade change least. Along a fold neither does, so the triangles stretch
    along it. `weigh` says how much each point counts, and `heavy` how far off a place may lie for a turn of its shade by one radian. `fixed` points stay, and
    points on an open edge stay on its line. Each of those counts as a face, as the hem has one for it, but for those that are `bare`."""
    points, out, faces, total, longest = points.copy(), unit(out), faces.copy(), len(points), np.full(len(points), float(longest))
    # Each point with its shade is one of six numbers, and each face is flat among them. A table for each point says how far off all planes around it lie.
    both = np.c_[points, heavy * out]
    a, b, c = (both[faces[:, k]] for k in range(3))
    one, two = unit(b - a), c - a
    two = unit(two - (two * one).sum(1)[:, None] * one)
    at, to = (a * one).sum(1)[:, None], (a * two).sum(1)[:, None]
    table = np.concatenate([(np.eye(6) - one[:, :, None] * one[:, None] - two[:, :, None] * two[:, None]).reshape(-1, 36), at * one + to * two - a,
                            (a * a).sum(1)[:, None] - at ** 2 - to ** 2], 1)
    # Going along the cloth counts a little too: where it is flat now, it may bend later.
    middle = points[faces].mean(1)
    table[:, [0, 7, 14]] += SLIDE ** 2
    table[:, 36:39] -= SLIDE ** 2 * middle
    table[:, 42] += SLIDE ** 2 * (middle ** 2).sum(1)
    table *= (np.linalg.norm(facing(points, faces), axis=1) * weigh[faces].mean(1))[:, None]
    table = summed(faces.ravel(), np.repeat(table, 3, 0), total)
    rim = np.concatenate([np.stack([loop, np.roll(loop, -1)], 1) for loop in rims(faces)])
    a, b = both[rim[:, 0]], both[rim[:, 1]]
    one, long = unit(b - a), np.linalg.norm(b - a, axis=1)
    at = (a * one).sum(1)[:, None]
    line = np.concatenate([(np.eye(6) - one[:, :, None] * one[:, None]).reshape(-1, 36), at * one - a, (a * a).sum(1)[:, None] - at ** 2], 1) * (long ** 2)[:, None]
    # Cutting across a curved border can put the sheet through its lining.
    table += 4 * summed(rim.ravel(), np.repeat(line, 2, 0), total)
    open_ = np.zeros(total, bool)
    open_[rim] = True
    thin, never, last = THIN, np.empty(0, int), len(faces)

    def off(table, both):
        return np.einsum("ni,nij,nj->n", both, table[:, :36].reshape(-1, 6, 6), both) + 2 * (table[:, 36:42] * both).sum(1) + table[:, 42]
    for turn in range(TURNS):
        left = len(faces) + open_.sum() - open_[np.asarray(bare, int)].sum() - count
        if left <= 0:
            break
        if turn % 8 == 7:
            never = never[:0]
            if len(faces) > 0.97 * last:
                longest, thin = longest * 1.3, thin * 1.2
            last = len(faces)
        key, times = np.unique(np.sort(np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2), 1) @ [total, 1], return_counts=True)
        every, alone = np.stack(np.divmod(key, total), 1), times == 1
        a, b = every.T
        good = ~(fixed[a] & fixed[b]) & (~(open_[a] & open_[b]) | alone) & ~(open_[a] & fixed[b]) & ~(open_[b] & fixed[a])
        ends, alone = every[good], alone[good]
        good = ~np.isin(ends @ [total, 1], never)
        ends, alone = ends[good], alone[good]
        if not len(ends):
            continue
        a, b = ends.T
        places = np.stack([both[a], both[b], np.c_[(points[a] + points[b]) / 2, heavy * unit(out[a] + out[b])]], 1)
        far = np.stack([off(table[a] + table[b], places[:, k]) for k in range(3)], 1)
        held = fixed | open_
        far[held[b] & ~alone, 0] = far[held[a] & ~alone, 1] = far[held[a] | held[b], 2] = np.inf
        which = far.argmin(1)
        rank = np.empty(len(ends), int)
        rank[np.argsort(far.min(1) + 1e-16 * np.linalg.norm(points[a] - points[b], axis=1), kind="stable")] = np.arange(len(ends))
        # Many at once, each the first among all that touch it or its neighbors.
        least = np.full(total, len(ends))
        np.minimum.at(least, ends.ravel(), np.repeat(rank, 2))
        around = least.copy()
        np.minimum.at(around, every.ravel(), least[every[:, ::-1]].ravel())
        some = np.flatnonzero((rank == np.minimum(around[a], around[b])) & (rank < max(0.25 * len(ends), 50)))
        some = some[np.argsort(rank[some])][:(left + 1) // 2]
        own = np.full(total, -1)
        own[a[some]] = own[b[some]] = np.arange(len(some))
        # Only two others may be beside both of its ends, and one at an open edge.
        near = np.concatenate([every, every[:, ::-1]])
        near = near[own[near[:, 0]] >= 0]
        near, times = np.unique(own[near[:, 0]] * total + near[:, 1], return_counts=True)
        good = np.bincount(near[times > 1] // total, minlength=len(some)) == 2 - alone[some]
        place, then = places[some, which[some]], points.copy()
        then[a[some]] = then[b[some]] = place[:, :3]
        rows = np.flatnonzero((own[faces] >= 0).sum(1) == 1)
        who, corners = own[faces[rows]].max(1), faces[rows]
        (way, long), (to, reach) = ((facing(some_, corners), np.linalg.norm(some_[corners] - some_[np.roll(corners, 1, 1)], axis=2).max(1)) for some_ in (points, then))
        size, new = np.linalg.norm(way, axis=1), np.linalg.norm(to, axis=1)
        bad = (unit(way) * unit(to)).sum(1) < 0.7
        # A long chord across a turn of the border pulls the triangle beside it into the cloth.
        rim = alone[some[who]] & (open_[corners].sum(1) == 2)
        turn = (out[corners[rim]] * unit(place[who[rim], 3:])[:, None]).sum(2)
        bad[rim] |= ((turn < 0.7) & open_[corners[rim]] & (own[corners[rim]] < 0)).any(1)
        bad |= (reach ** 2 > 2 * thin * new) & (reach ** 2 * size > long ** 2 * new)
        bad |= (reach > longest[corners].min(1)) & (reach > 1.0001 * long)
        good &= np.bincount(who[bad], minlength=len(some)) == 0
        never = np.r_[never, ends[some[~good]] @ [total, 1]]
        some, place = some[good], place[good]
        keep, gone = np.where(held[b[some]] & ~alone[some], ends[some].T[::-1], ends[some].T)
        open_[gone] = False
        points[keep], both[keep], out[keep] = place[:, :3], place, unit(place[:, 3:])
        table[keep] += table[gone]
        longest[keep] = np.minimum(longest[keep], longest[gone])
        now = np.arange(total)
        now[gone] = keep
        faces = now[faces]
        faces = faces[(faces != np.roll(faces, 1, 1)).all(1)]
    return points, faces, out


def merged(points, faces, short, fixed):
    """The faces with sides shorter than `short` (for each point) closed. Points that are `fixed` stay."""
    faces = [list(face) for face in faces.tolist()]
    around = [set() for _ in range(len(points))]
    for k, face in enumerate(faces):
        for p in face:
            around[p].add(k)
    ends = edges(np.array(faces))
    long = np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1) / np.minimum(*short[ends].T)
    order, gone = np.argsort(long), set()
    for a, b in ends[order[:(long < 1).sum()]].tolist():
        if fixed[b]:
            a, b = b, a
        if fixed[b] or a in gone or b in gone:
            continue
        shared = around[a] & around[b]
        near = [{p for k in around[x] for p in faces[k]} for x in (a, b)]
        if len(shared) != 2 or len(near[0] & near[1]) != 4:
            continue
        moved = [[a if p == b else p for p in faces[k]] for k in around[b] - shared]
        old, new = (points[np.array(some)] for some in ([faces[k] for k in around[b] - shared], moved))
        ways = [np.cross(some[:, 1] - some[:, 0], some[:, 2] - some[:, 0]) for some in (old, new)]
        if ((ways[0] * ways[1]).sum(1) < 0.5 * np.linalg.norm(ways[0], axis=1) * np.linalg.norm(ways[1], axis=1)).any():
            continue
        for k in shared:
            for p in faces[k]:
                around[p].discard(k)
            faces[k] = None
        for k in list(around[b]):
            faces[k] = [a if p == b else p for p in faces[k]]
            around[a].add(k)
        around[b] = set()
        gone.add(b)
    return np.array([face for face in faces if face])


def evened(points, faces, out, clay, free, rounds=5):
    """Free points slid along the clay to the middle of those around them."""
    ends = edges(faces)
    # Sliding toward the middle across a sharp turn leaves long triangles over the bend.
    free = free.copy()
    free[ends[(out[ends[:, 0]] * out[ends[:, 1]]).sum(1) < 0.95].ravel()] = False
    many_ = np.maximum(np.bincount(ends.ravel(), minlength=len(points)), 1)[:, None]
    points, out = points.copy(), out.copy()
    for _ in range(rounds):
        way = summed(np.r_[ends[:, 0], ends[:, 1]], points[np.r_[ends[:, 1], ends[:, 0]]], len(points)) / many_ - points
        way -= (way * out).sum(1)[:, None] * out
        there, faced = clay.nearest(points[free] + 0.5 * way[free], out[free])
        good = faced.any(1)
        rows = np.flatnonzero(free)[good]
        points[rows], out[rows] = there[good], faced[good]
    return points, out


def shares(points, faces, places):
    """Where each place meets the mesh: the place there, the face, its corners, and how much each corner counts."""
    there, face = Faces(points[faces]).nearest(places)
    rows = faces[face]
    a, b, c = (points[rows[:, k]] - there for k in range(3))
    share = np.stack([np.linalg.norm(np.cross(p, q), axis=1) for p, q in ((b, c), (c, a), (a, b))], 1)
    return there, face, rows, share / np.maximum(share.sum(1), 1e-300)[:, None]


def fitted(count, faces, rows, share, left, fixed, stiff, ways=None, slow=0.0):
    """How to change three numbers of each point so that what lies between the points comes closest to what is `left` at each place. With `ways`, only what
    lies along the way of each place counts. Points that are `fixed` stay, and neighbors change alike as far as they can."""
    ends = edges(faces)
    much, free = stiff * len(rows) / count, ~fixed[:, None]
    ways = None if ways is None else ways[:, None]

    def back(values):
        values = share[..., None] * (values[:, None] if ways is None else values[:, None, None] * ways)
        return summed(rows.ravel(), values.reshape(-1, 3), count)

    def times(x):
        x = x.reshape(-1, 3)
        apart, corners = much * (x[ends[:, 0]] - x[ends[:, 1]]), share[..., None] * x[rows]
        near = back(corners.sum(1) if ways is None else (corners * ways).sum((1, 2)))
        return np.where(free, near + slow * much * x + summed(np.r_[ends[:, 0], ends[:, 1]], np.concatenate([apart, -apart]), count), x).reshape(-1, 1)
    own = share[..., None] ** 2 * (np.ones((1, 1, 3)) if ways is None else ways ** 2)
    diagonal = summed(rows.ravel(), own.reshape(-1, 3), count) + much * (np.bincount(ends.ravel(), minlength=count)[:, None] + slow) + 1e-9
    goal = np.where(free, back(left), 0)
    return solved(times, goal.reshape(-1, 1), np.where(free, diagonal, 1).reshape(-1, 1), np.zeros((3 * count, 1)), close=0.01).reshape(-1, 3)


def closest(points, faces, out, places, ways, fixed, on):
    """The points moved so the whole surface lies closest to these places on the clay, and shaded as the clay is there. Only the distance to the plane of each
    place counts, so points slide along the clay to where it folds."""
    for _ in range(ROUNDS):
        there, face, rows, share = shares(points, faces, places)
        # Only places that face as the mesh does there: under an overhang the nearest one can lie on another wall.
        good = (ways * unit(facing(points, faces))[face]).sum(1) > ALIKE
        there, rows, share, at, way = (some[good] for some in (there, rows, share, places, ways))
        points = points + fitted(len(points), faces, rows, share, ((at - there) * way).sum(1), fixed | (on >= 0), STIFF, way, SLOW)
    there, face, rows, share = shares(points, faces, places)
    good = (ways * unit(facing(points, faces))[face]).sum(1) > ALIKE
    rows, share = rows[good], share[good]
    out = unit(out + fitted(len(points), faces, rows, share, ways[good] - (share[..., None] * out[rows]).sum(1), fixed, SHADE))
    return points, out


def strip(a, b):
    """Two rows of as many points, as triangles. The first is an open edge."""
    a2, b2 = np.roll(a, -1), np.roll(b, -1)
    return np.concatenate([np.stack([a2, a, b], 1), np.stack([a2, b, b2], 1)])


def softened(line, rounds):
    """A closed line without its small steps. What the first time took away is softened too and put back, so it doesn't shrink."""
    soft = ring_mean(line, rounds)
    return soft + ring_mean(line - soft, rounds)


def ring_mean(values, rounds):
    for _ in range(rounds):
        values = (np.roll(values, 1, 0) + 2 * values + np.roll(values, -1, 0)) / 4
    return values


def zipped(points, a, b, turn=True):
    """Triangles between two closed rows with different numbers of points, always the shorter way across. The first is an open edge. With `turn`, the second
    begins wherever they then lie closest: beside a narrow slit the nearest point can be on its other side, so several places are tried."""
    if turn:
        found = []
        for k in range(0, len(a), max(1, len(a) // STARTS)):
            first = np.roll(a, -k)
            found.append(zipped(points, first, from_end(points, b, points[first[0]]), False))
        return min(found, key=lambda faces: np.linalg.norm(points[faces] - points[np.roll(faces, 1, 1)], axis=2).sum())
    a, b = np.r_[a, a[0]], np.r_[b, b[0]]
    return ribbon(points, a, b)[:, [1, 0, 2]]


def spaced(line, thick, longest, bend, closed=True):
    """Places along a line, closer together where it curves more, so that a straight side between two never lies farther off than `bend`."""
    if not closed:
        # There and back again, so both ends keep their place.
        whole, count = np.concatenate([line, line[-2:0:-1]]), len(line)
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        many_ = max(3, len(spaced(whole, thick, longest, bend)) // 2 + 1)
        return np.stack([np.interp(np.linspace(0, far[-1], many_), far, column) for column in line.T], 1)
    ahead = np.roll(line, -1, 0) - line
    long = np.linalg.norm(ahead, axis=1)
    step = max(1, int(1.5 * thick / long.mean()))
    before, after = line - np.roll(line, step, 0), np.roll(line, -step, 0) - line
    turn = np.linalg.norm(unit(after) - unit(before), axis=1)
    curve = turn / np.maximum(np.linalg.norm(after, axis=1), 1e-300)
    many_ = ring_mean(np.clip(np.sqrt(curve / 8 / bend), 1 / longest, 1 / thick), 4 * step)
    total = np.r_[0, np.cumsum(many_ * long)]
    count = max(8, int(np.ceil(total[-1])))
    at = np.interp(np.arange(count) * total[-1] / count, total, np.arange(len(total)))
    # A corner gets a point of its own.
    for k in np.flatnonzero(turn > CORNER):
        if turn[k] >= turn[np.arange(k - step, k + step + 1) % len(line)].max():
            at[abs((at - k + len(line) / 2) % len(line) - len(line) / 2).argmin()] = k
    low = at.astype(int)
    return line[low] + (at - low)[:, None] * ahead[low % len(line)]


def hemmed(points, faces, out, hidden, cloth, longest, bend):
    """The mesh with its open edges carried on to the border in an even row, around it, and a little way back along the inner side."""
    border, whole, thick, faces = cloth.border, cloth.whole, cloth.thick, [faces]
    for loop in rims(faces[0]):
        if cloth.bare(points[loop]):
            continue
        number = np.bincount(border.nearest(points[loop])[2]).argmax()
        covered = hidden[loop].mean() > 0.5
        line = border.lines[number]
        place = spaced(line, thick, longest, bend * (20 if covered else 1))
        way = out[loop][((place[:, None] - points[loop]) ** 2).sum(2).argmin(1)]
        # Both run with the cloth on their left.
        to = unit(ring_mean(np.cross(unit(np.roll(place, -1, 0) - np.roll(place, 1, 0)), way), 1))
        _, way_ = whole.nearest(place - to * 0.25 * thick, way)
        faced = ring_mean(np.where(((way_ * way).sum(1) > 0.5)[:, None], way_, way), 3)
        faced = unit(faced - (faced * to).sum(1)[:, None] * to)
        before, count = loop, len(points)

        def add(place, shade, join=strip):
            nonlocal before, count, points, out
            row = np.arange(len(place)) + count
            points, out = np.concatenate([points, place]), np.concatenate([out, shade])
            faces.append(join(before, row))
            before, count = row, count + len(row)
        def between(a, b):
            return zipped(points, a, b)
        add(place, faced, between)
        guess = place - faced * thick - to * 0.5 * thick
        there, _ = whole.nearest(guess, -faced)
        skip = cloth.grooved(place)
        wall = bridged(((place - there) * faced).sum(1)[:, None], skip)[:, 0]
        wall = ring_mean(np.clip(np.where(np.linalg.norm(there - guess, axis=1) < thick, wall, thick), 0.6 * thick, 1.6 * thick), 12)[:, None]
        # Each point's own place on the tip, so the two edges of a narrow slit never pass each other.
        tip = cloth.tips.nearest(place)[0] - place
        tip = place + tip - (tip * faced).sum(1)[:, None] * faced
        # Its line is rounder than the clay, so at a corner the tip goes on to where the clay ends.
        reach = BEYOND[0] * thick
        for k in np.flatnonzero(~skip):
            start = place[k] - faced[k] * wall[k] / 2
            hits = cloth.clay.ray_cast(tuple(start), tuple(start + reach * to[k]))
            if hits and np.dot(hits[0].normal, to[k]) > 0:
                far = hits[0].distance * reach
                if far > (tip[k] - place[k]) @ to[k] + BEYOND[1] * thick:
                    tip[k] = place[k] + far * to[k]
        add(tip - faced * wall * 0.22, unit(to + 0.9 * faced))
        add(tip - faced * wall * 0.78, unit(to - 0.9 * faced))
        inner = place - faced * wall
        add(inner, -faced)
        some = slice(None, None, 2)
        inner, faced, to, done = inner[some], faced[some], to[some], 0
        for deep in () if covered else LINING:
            # Not past the middle between two borders, as in a corner.
            step = (deep - done) * thick
            there = border.nearest(inner - to * step)[1]
            step = ring_mean(np.clip(MITER * there - done * thick, 0.05 * step, step), 1)[:, None]
            guess = inner - to * step
            there, _ = whole.nearest(guess, -faced)
            move = np.where(np.linalg.norm(there - guess, axis=1) < 1.5 * thick, ((there - guess) * faced).sum(1), 0)
            move = bridged(move[:, None], cloth.grooved(inner) | cloth.grooved(guess))
            inner, done = guess + ring_mean(move, 6) * faced, deep
            to = unit(ring_mean(to, 6))
            add(inner, -faced, strip if deep != LINING[0] else between)
    return points, np.concatenate(faces), out


def stepped(points, faces, out, hidden, cloth, longest):
    """The mesh with the gaps along the steps filled by even rows, and for each point the number of the row it is in, or -1."""
    on, first = np.full(len(points), -1), len(cloth.border.lines)
    loops = {cloth.owner(points[loop]): loop for loop in rims(faces) if not cloth.bare(points[loop])}
    faces = [faces]
    for k, step in enumerate(cloth.rows):
        ours = [loops[first + 2 * k + side] for side in ((0, 1) if step.closed else (0,))]
        rows = []
        for place in step.spaced(cloth.thick, longest, 2 * BEND * cloth.thick):
            rows.append(np.arange(len(place)) + len(points))
            corner = cloth.along(place)
            near = ((points[np.concatenate(ours)][None] - place[:, None]) ** 2).sum(2).argmin(1)
            points, out = np.concatenate([points, place]), np.concatenate([out, unit((cloth.sheet.out[corner[0]] * corner[1][..., None]).sum(1))])
            hidden, on = np.r_[hidden, hidden[np.concatenate(ours)[near]]], np.r_[on, np.full(len(place), on.max() + 1)]

        def off(a, b):
            return np.linalg.norm(points[a][:, None] - points[b][None], axis=2).min(1).mean()
        if not step.closed:
            # Around the one gap: along the first row, over the ends of those between, and back along the last.
            rows = [row if k == 0 or np.linalg.norm(points[row[0]] - points[rows[0][0]]) < np.linalg.norm(points[row[-1]] - points[rows[0][0]]) else row[::-1]
                    for k, row in enumerate(rows)]
            found = []
            for some in (rows, rows[::-1]):
                ring = np.r_[some[0], [row[-1] for row in some[1:-1]], some[-1][::-1], [row[0] for row in some[-2:0:-1]]].astype(int) if len(rows) > 1 else np.r_[some[0], some[0][-2:0:-1]]
                found.append([zipped(points, from_end(points, ours[0], points[ring[0]]), ring, False), *(ribbon(points, a, b)[:, [1, 0, 2]] for a, b in zip(some, some[1:]))])
            faces += min(found, key=lambda some: np.linalg.norm(points[some[0]] - points[np.roll(some[0], 1, 1)], axis=2).sum())
            continue
        a, b = ours
        if off(a, rows[-1]) < off(a, rows[0]):
            a, b = b, a
        chain, other = [a], [b]
        for row in rows:
            row = row if same_way(points, chain[-1], row) else row[::-1]
            faces.append(zipped(points, chain[-1], row))
            chain.append(row)
        last = chain[-1] if same_way(points, b, chain[-1]) else chain[-1][::-1]
        faces.append(zipped(points, b, last))
    return points, np.concatenate(faces), out, hidden, on


def from_end(points, loop, place):
    """The loop from the point closest to this place on."""
    return np.roll(loop, -int(((points[loop] - place) ** 2).sum(1).argmin()))


def same_way(points, a, b):
    """Whether two closed rows beside each other run the same way."""
    near = ((points[a][:, None] - points[b][None]) ** 2).sum(2).argmin(1)
    ahead = (np.roll(near, -1) - near + len(b) / 2) % len(b) - len(b) / 2
    return ahead.sum() > 0


def ribbon(points, a, b):
    """Triangles between two rows that run the same way and are not closed."""
    i, j, found = 0, 0, []
    p, q = points[a], points[b]
    while i < len(a) - 1 or j < len(b) - 1:
        one = np.linalg.norm(p[i + 1] - q[j]) if i < len(a) - 1 else np.inf
        two = np.linalg.norm(p[i] - q[j + 1]) if j < len(b) - 1 else np.inf
        if one <= two:
            found.append((a[i], a[i + 1], b[j]))
            i += 1
        else:
            found.append((a[i], b[j + 1], b[j]))
            j += 1
    return np.array(found)


def laid_out(now, faces, out, shown, cloth, side):
    """This mesh on the cloth, cut off a row before the border: points, faces, which way each point faces, which are hidden, which lie on an open edge, and
    the row of a step each is in, or -1."""
    solid, border, thick, far, start = cloth.solid, cloth.border, cloth.thick, cloth.inside(now), faces
    no_room = "Nothing is left of this cloth between its hems. Cloth narrower than about 6 times its thickness cannot be done here."
    while True:
        faces, points, faced, off, hidden = start, now, out, np.minimum(far, cloth.apart(now)) - WIDE * thick, 1.0 * ~shown
        for _ in range(4):
            # Sides that would miss a turn of the border get a point in the middle.
            a, b = ends = edges(faces).T
            near = (np.minimum(abs(off[a]), abs(off[b])) < np.linalg.norm(points[a] - points[b], axis=1)) & (hidden[a] + hidden[b] < 2)
            a, b = ends = ends[:, near]
            middle, _ = solid.nearest((points[a] + points[b]) / 2)
            there = np.minimum(cloth.inside(middle), cloth.apart(middle)) - WIDE * thick
            miss = abs(there - (off[a] + off[b]) / 2) > MISS * thick
            if not miss.any():
                break
            a, b = ends = ends[:, miss]
            faces = split(faces, ends.T, len(points))
            points, off = np.concatenate([points, middle[miss]]), np.r_[off, there[miss]]
            faced, hidden = (np.concatenate([some, (some[a] + some[b]) / 2]) for some in (faced, hidden))
        if not (off > 0).any():
            raise Unreadable(no_room)
        faces, points, faced, hidden = cut(points, faces, off, unit(faced), hidden, snap=SNAP)
        if cloth.deep is not None:
            faces, points, faced, hidden = cut(points, faces, cloth.left(points), faced, hidden, snap=SNAP)
        faces, points, faced, hidden = largest(faces, points, unit(faced), hidden)
        loops = [loop for loop in rims(faces) if not cloth.bare(points[loop])]
        number = np.array([cloth.owner(points[loop]) for loop in loops])
        first = len(border.lines)
        room = [step for k, step in enumerate(cloth.rows) if {first + 2 * k, first + 2 * k + step.closed} <= set(number.tolist())]
        if len(room) < len(cloth.rows):
            # The mesh didn't open along the whole step, as where two walls nearly touch.
            cloth.rows = room
            continue
        for k in np.unique(number):
            # A border has one edge, and so has each side of a step. Any other near it is a small gap, and is closed.
            for loop in sorted((loop for loop, n in zip(loops, number) if n == k), key=len)[:-1]:
                faces, points, faced, hidden = filled(loop, faces, points, faced, hidden)
        if not (lines := rims(faces)):
            raise Unreadable(no_room)
        open_ = np.concatenate([grooves.threes(points[np.r_[loop, loop[:1]]]) for loop in lines])
        for line in border.lines:
            far = np.where(cloth.left(line) < FAR_OFF * thick, 0, np.linalg.norm(Faces(open_).nearest(line)[0] - line, axis=1))
            if far.max() > FAR_OFF * thick:
                cloth.narrow(line[far.argmax()])
        edge = np.zeros(len(points), bool)
        edge[np.concatenate(lines)] = True
        ends = edges(faces)
        long = np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1)
        usual = summed(ends.ravel(), np.repeat(long, 2), len(points)) / np.maximum(np.bincount(ends.ravel(), minlength=len(points)), 1)
        faces = merged(points, faces, 0.35 * usual, edge)
        used, faces = np.unique(faces, return_inverse=True)
        faces, points, faced, edge, hidden = faces.reshape(-1, 3), points[used], unit(faced[used]), edge[used], hidden[used]
        points, faces, faced, hidden, on = stepped(points, faces, faced, hidden, cloth, side / 2)
        edge = np.zeros(len(points), bool)
        edge[np.concatenate(rims(faces))] = True
        return points, faces, faced, hidden, edge, on


def light(budget, points, faces, out, shown, side, cloth):
    """The mesh with its hems: points, faces, which way each point faces, how many of the faces come before the hems, and `side`."""
    points, faces, faced, hidden, edge, on = laid_out(points, faces, out, shown, cloth, side)
    sheet = cloth.sheet
    # One face of the hem goes with each point on the open edge, which is closed too.
    loops = rims(faces)
    bare = np.concatenate([[], *(loop for loop in loops if cloth.bare(points[loop]))]).astype(int)
    along = sum(len(loop) for loop in loops) - len(bare)
    for wide in WIDER:
        # Wider steps along the border, where its hems would take too much of the budget.
        hem = hidden, cloth, wide * side / 2, wide ** 2 * BEND * cloth.thick
        hems = len(hemmed(points, faces, faced, *hem)[1]) - len(faces) - along
        if hems < HEMS * budget:
            break
    if hems > 0.8 * budget:
        raise Unreadable(f"The hems alone need {hems:,} triangles. Give more than {budget:,}.")
    near = sheet.nearest(points, faced)[1]
    faced = np.where(near.any(1)[:, None], near, faced)
    points, faces, faced = closed(points, faces, faced, on >= 0, LONGEST * side, budget - hems, 1 - 0.9 * hidden, HEAVY * cloth.thick, bare)
    used, faces = np.unique(faces, return_inverse=True)
    faces, points, faced, edge, on = faces.reshape(-1, 3), points[used], faced[used], edge[used], on[used]
    points, faced = evened(points, faces, faced, sheet, ~edge & (on < 0) & (np.minimum(cloth.inside(points), cloth.apart(points)) < WIDE * cloth.thick + side))
    some = np.arange(0, len(sheet.points), max(1, len(sheet.points) // (12 * len(points))))
    some = some[(cloth.off(cloth.border, sheet.points[some], cloth.way[some]) > WIDE * cloth.thick) & (cloth.left(sheet.points[some]) > 0)]
    points, faced = closest(points, faces, faced, sheet.points[some], sheet.out[some], edge, on)
    # Folds that too few triangles run through.
    for one in cloth.folds:
        rows = one.rows[::max(1, len(one.rows) // 1500)]
        _, _, corner, share = shares(points, faces, sheet.points[rows])
        turn = (unit((share[..., None] * faced[corner]).sum(1)) * sheet.out[rows]).sum(1)
        one.poor = not one.out and (share * hidden[used][corner]).sum(1).mean() < 0.5 and np.percentile(turn, 25) < np.cos(np.radians(POOR))
        if one.poor:
            # Keep a rounded edge if 90% of the movement is in one direction. The flat points beside it barely move.
            high = ((sheet.points[rows] - cloth.plain[rows]) * sheet.out[rows]).sum(1)
            one.poor = abs(high.sum()) < 0.8 * abs(high).sum()
    points, whole, faced = hemmed(points, faces, faced, hidden[used], *hem[1:])
    return untangled(points, whole, cloth.thick), whole, faced, len(faces), side


def untangled(points, faces, thick):
    """The points, with the few where faces go through each other, as at the end of a sharp step, moved toward the middle of those around them."""
    ends, points = edges(faces), points.copy()
    many_ = np.bincount(ends.ravel(), minlength=len(points))[:, None]
    for turn in range(UNTANGLE):
        if not len(crossed := surface(Part("mesh", points, faces))[0]["pair of crossing faces"]):
            break
        near = np.linalg.norm(Faces(np.concatenate([crossed, crossed[:, 1:]], 1)).nearest(points)[0] - points, axis=1) < (0.5 + turn / 4) * thick
        middle = summed(ends[:, ::-1].ravel(), points[ends.ravel()], len(points)) / many_
        points[near] = (points[near] + middle[near]) / 2
    return points


def laid(budget, loops, cloth, covers):
    """The loops on the cloth in several times as many faces as this, more where they lie farther off it: points, faces, which way each point faces, whether
    it is seen, and how long a side of the largest quads is."""
    now = loops.laid(loops.nets[0].points.copy(), cloth.sheet, FAR)
    side = float(np.median(np.linalg.norm(np.subtract(*now[loops.levels[0].sides].transpose(1, 0, 2)), axis=1)))
    way = out_of(now, triangles(loops.levels[-1].quads))
    near, out = cloth.sheet.nearest(now, way)
    out = np.where((out.any(1) & (np.linalg.norm(near - now, axis=1) < 0.15 * side))[:, None], out, way)
    far = cloth.inside(now)
    weight, floor, _, shown, bend = ml.counted(loops, now, out, {}, covers, [], side)
    # What lies beyond the border counts nothing, and quads with nothing on the cloth go.
    count, first, reach = len(weight), np.arange(len(loops.levels[0].quads)), np.full(len(loops.levels[0].quads), -np.inf)
    for level in loops.levels[:-1]:
        first = first[level.above]
    np.maximum.at(reach, first, far[loops.levels[-1].quads].max(1))
    weight, bend = np.where(far[:count] < 0, 1e-6, weight), np.where(reach < 0.5 * side, 0, bend)
    choice = ml.Choice(loops, now, out, None, weight, floor, np.zeros(count), None, reach <= 0, bend)
    low, high, kept = 1e-5 * side, 2 * side, None
    for _ in range(18):
        most = (low * high) ** 0.5
        some = choice.cut(most)
        if choice.count(some) > FIRST * budget:
            low = most
        else:
            high, kept = most, some
    if kept is None:
        raise Unreadable(f"These loops need more than {budget:,} triangles. Raise --triangles.")
    used, faces = np.unique(choice.faces(kept), return_inverse=True)
    return now[used], faces.reshape(-1, 3), out[used], shown[used], side


def seen(sheet, covers):
    """Which points of the cloth can be seen from outside."""
    box = ml.around(sheet.points, 0.5)
    much = ml.sight(sheet.points, sheet.out, *(ml.dots(some, *box) for some in ([Part("own", sheet.points, sheet.faces)], covers) if some))
    # A single point that shows between two dots doesn't count, so each goes with those around it.
    ends = edges(sheet.faces)
    return (much + np.bincount(ends.ravel(), much[ends[:, ::-1]].ravel())) / (1 + np.bincount(ends.ravel())) > ml.BARELY


def itself(budget, cloth, covers):
    """The same from the cloth itself, for what has no body with loops in it, or lies over itself."""
    points, faces, out = cloth.sheet.points, cloth.sheet.faces, cloth.sheet.out
    return points, faces, out, seen(cloth.sheet, covers), SIDE * np.sqrt(np.linalg.norm(facing(points, faces), axis=1).sum() / 2 / budget)


def cloth_mesh(args):
    if args.out.suffix.lower() != ".glb" or args.show and args.show.suffix.lower() != ".png":
        raise Unreadable("--out must end in .glb and --show in .png.")
    if args.triangles < 100:
        raise Unreadable("--triangles needs to be at least 100.")
    if args.fine is not None and not args.fine > 0:
        raise Unreadable("--fine needs to be more than 0 meters.")
    if args.cut is not None and not (args.cover and args.cut > 0):
        raise Unreadable("--cut needs --cover and a distance of more than 0 meters.")
    parts = read([args.clay])
    chosen = [parts[k] for k in named([args.part], parts)] if args.part else parts
    if len(chosen) != 1:
        raise Unreadable(f"Choose one part with --part: {listed([part.title for part in chosen])}.")
    part, covers, body = chosen[0], read(args.cover) if args.cover else [], loops_for(args.loops) if args.loops else None
    cloth = Cloth(*part.welded, args.fine, [placed(text) for text in args.keep], [placed(text) for text in args.bake], placed(args.seen) if args.seen else None)
    if args.cut is not None:
        cloth.cut(covers, args.cut)
    loops = Loops(*trimmed(*body, cloth)) if body else None
    while True:
        points, faces, faced, before, side = light(args.triangles, *(laid(args.triangles, loops, cloth, covers) if loops else itself(args.triangles, cloth, covers)), cloth)
        # A narrow fold is in the mesh or out of it, never in pieces.
        if not (gone := [one for one in cloth.folds if one.poor and not one.kept and one.high < HIGH]):
            break
        for one in gone:
            one.out = True
        cloth.leave(gone)
    save(args.out, pack({args.name or part.title.split("/")[-1]: (points, faces, faced[faces])}, two_sided=True, **(ml.credit(args) if args.loops else {})), args.clay)
    mesh = read([args.out])[0]
    lines, close = report(args, part, cloth, mesh, before, side)
    if args.show:
        save_sheet(ml.drawn(part, mesh, lines, close, side, "Cloth mesh"), args.show)
        lines.append(f"{args.show}: clay and mesh beside each other.")
    return "\n".join(lines)


def report(args, part, cloth, mesh, before, side):
    """What it says, line by line, and the places to draw close."""
    points, faces = mesh.points, mesh.faces
    corners = points[faces]
    spots = np.einsum("kj,njd->nkd", ml.SPOTS, corners).reshape(-1, 3)
    # Only the sheet without fine relief ends before the hems.
    plain = spots[:before * len(ml.SPOTS)]
    calm = np.linalg.norm(cloth.solid.nearest(plain)[0] - plain, axis=1) * 1000
    sample = np.concatenate([spots, points])
    off = np.linalg.norm(Faces(cloth.whole.points[cloth.whole.faces]).nearest(sample)[0] - sample, axis=1) * 1000
    # A mesh that cuts across a corner can lie on the clay everywhere. Look back from the seen side too.
    front = cloth.front[cloth.left(cloth.front) > 0]
    solid = Faces(corners)
    far = np.linalg.norm(solid.nearest(front)[0] - front, axis=1) * 1000
    places, distances = np.concatenate([sample, front]), np.r_[off, far]
    close, names = [], []
    for row in ml.spots_apart(places, distances, 1.5 * side, WORST):
        place = places[row]
        names.append(f"{distances[row]:.2f} mm at {ml.where(place, {}, side)}")
        if args.show:
            face = solid.nearest(place[None])[1][0]
            close.append((place, ml.best_side(place, unit(facing(points, faces))[face], corners)[0], names[-1]))
    borders = [f"{np.linalg.norm(np.roll(line, -1, 0) - line, axis=1).sum() * 100:.0f} cm around {ml.where(line.mean(0), {}, side)}" for line in cloth.border.lines]
    lines = [f"{args.out.name}: {many(len(faces), 'triangle')} from {many(len(part.faces), 'triangle')} of clay, {len(faces) - before:,} of them in the hems.",
             f"The cloth is {cloth.thick * 1000:.1f} mm thick, with {many(len(borders), 'border')}: {'; '.join(borders)}.",
             "Off the clay: half within {:.2f} mm, 95% within {:.2f} mm, 99% within {:.2f} mm.".format(*np.percentile(off, [50, 95, 99])) + f" Farthest: {'; '.join(names)}.",
             f"Relief finer than {cloth.fine * 1000:.1f} mm is left out. Off the clay without it: 95% within {np.percentile(calm, 95):.2f} mm."]
    for low, high, cut in missing(part, mesh, cloth):
        why = "removed by --cut under --cover" if cut else "too small to keep"
        lines.append(f"Left out a loose piece {why}: {(high - low).max() * 1000:.3g} mm across at {ml.where((low + high) / 2, {}, side)}.")
    if cloth.clear < CLEAR:
        lines.append("Both sides of this cloth are in sight. If the mesh shows the wrong one, name a place in front of the other with --seen.")
    if cloth.deep is not None:
        lines.append(f"Removed: {cloth.taken_away * 1e4:.0f} cm² lying {100 * cloth.least:g} cm or more under --cover.")
    out, poor = [one for one in cloth.folds if one.out], [one for one in cloth.folds if one.poor and not one.out]
    for what, name, some in (("Left out for the bake", "groove", cloth.grooves), ("Left out for the bake", "fold group", out), ("With rows of their own", "step", cloth.rows),
                             ("Too few triangles for", "fold group", poor)):
        said = [(f"{np.ptp(one.places, 0).max() * 100:.0f} cm at " if name == "fold group" else f"{one.long * 100:.0f} cm around ")
                + ml.where((one.bottom if some is cloth.rows else one.places).mean(0), {}, side) for one in some]
        if said:
            lines.append(f"{what}: {many(len(said), name)}: {'; '.join(said[:TOLD])}" + (f" and {len(said) - TOLD} smaller." if len(said) > TOLD else "."))
    if thin := len(shining(mesh, np.linalg.norm(np.ptp(points, 0)))):
        lines.append(f"{many(thin, 'thin triangle')} can show as a scratch.")
    if len(crossed := surface(mesh)[0]["pair of crossing faces"]):
        some = crossed.mean(1)
        lines.append(f"It goes through itself in {many(len(crossed), 'place')}, such as {'; '.join(ml.where(some[row], {}, side) for row in ml.spots_apart(some, np.ones(len(some)), 1.5 * side, WORST))}.")
    return lines, close


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("clay", type=Path, metavar="CLAY.glb", help="refined cloth clay file (.glb), a closed surface with a thickness")
    ap.add_argument("--part", metavar="PART", help="clay part to use when CLAY.glb has several")
    ap.add_argument("--loops", type=Path, metavar="BODY.glb|MESH.obj", help="body under the cloth in the same place: fitted Blockout base person or quad .obj (leave out for cloth no body fills or lying over itself)")
    ap.add_argument("--triangles", type=int, required=True, metavar="N", help="target triangle count, hems included (at least 100)")
    ap.add_argument("--fine", type=float, metavar="METERS", help="leave out relief finer than this for the bake (default: 1.5 times cloth thickness)")
    ap.add_argument("--keep", action="append", default=[], metavar="X,Y,Z", help="keep the groove or fold group at X,Y,Z (within 5 times thickness) in the mesh, giving grooves their own rows (repeatable)")
    ap.add_argument("--bake", action="append", default=[], metavar="X,Y,Z", help="leave out the groove, step or fold group at X,Y,Z (within 5 times thickness) for the bake (repeatable)")
    ap.add_argument("--seen", metavar="X,Y,Z", help="point X,Y,Z in front of the visible side, for cloth seen from both sides (such as a flag)")
    ap.add_argument("--cover", type=Path, nargs="+", default=[], metavar="MODEL.glb", help="models hiding part of the cloth in the same place; mesh goes coarse under them and covered borders get no lining")
    ap.add_argument("--cut", type=float, nargs="?", const=0.1, metavar="METERS", help="remove cloth this far or farther under --cover, along the cloth from what shows (default: 0.1 m; check widest poses first)")
    ap.add_argument("--name", metavar="NAME", help="part name in the saved mesh (default: clay part's name)")
    ap.add_argument("--out", type=Path, required=True, metavar="MESH.glb", help="output light mesh (.glb)")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png", help="sheet showing clay, mesh and triangles side by side, plus close-ups of worst spots (.png)")
    start(cloth_mesh, ap)
