"""Grooves and steps in a sheet of cloth, each found as one whole line (draft: the text is for Neon).

A ball rolls over the sheet. What it can't reach lies deep. Under a larger ball a groove is as deep as before, but a fold or a step is deeper."""
import heapq

import numpy as np

from loops import Clay
from model import facing, joined, unit
from nearest import Faces

# These are times the thickness of the cloth.
BALLS = 2, 4         # how large the two balls are
DEEP = 0.08          # what lies less deep is no groove
STEP = 0.3           # a bend less deep than this is no sharp step: the mesh follows it without rows of its own
JOINT = 0.8          # a groove this deep isn't cut into the cloth: two pieces meet there
POCKET = 2           # deeper than this is the room between two walls, as under an arm
SHORT, LONG = 5, 12  # shorter grooves and steps are left alone
ROOM = 6             # how far a step's rows stay from borders and from other steps
ROUND = 3            # how far apart the two halves of a line lie that goes around
ACROSS = 1.2         # lines closer together than this are one
ALONG = 1.5          # a line this close to a border belongs to that
REACH = 3            # how far a groove may reach from its deepest line
CORNER = 4           # how far before and behind a place it is measured which way a line goes there
GAP = 16             # how far apart two lines may be that are one
TURN, ON = 0.6, 0.9  # a line that turns more is two, and two that go on as straight as this are one: the cosine of the angle
LIP = 0.6            # how much of its lips goes with it
EDGE = 3             # how far from the bottom of a step its edge is looked for
EDGED = 0.2          # how deep an edge lies at least for a ball from inside: less is a seam, or a soft fold
MOST = 0.7           # how much of a step has to have such an edge beside it
EVEN = 12            # rounds that even out the way the sheet faces
LEVEL = 0.5          # how much higher one lip of a groove may be than the other
BESIDE = 2.5         # where its lips are, from its deepest line
GROWS = 1.5          # how much deeper a groove may be under the larger ball
SLACK = 0.02         # how far a ball may sink in, as clay is never quite smooth


def ends_of(faces):
    """Each side of these faces once, as its two points."""
    a, b = faces.ravel(), np.roll(faces, -1, 1).ravel()
    count = int(faces.max()) + 1
    return np.stack(np.divmod(np.unique(np.minimum(a, b) * count + np.maximum(a, b)), count), 1)


class Crease:
    """A line of points along the deepest places, whether it is closed, all points that belong to it, how deep it is, whether it is a groove, and whether
    it is a step that is sharp and long enough for rows of its own."""

    def __init__(self, points, row, closed, area, deep, groove, step):
        self.row, self.closed, self.area, self.deep, self.groove, self.step = row, closed, area, deep, groove, step
        self.places = points[np.r_[row, row[:1]] if closed else row]
        self.long = np.linalg.norm(np.diff(self.places, axis=0), axis=1).sum()


def depth(points, faces, out, radius, solid, rows, slack=SLACK):
    """How deep these points lie under a ball that rolls over the sheet. The others count as 0."""
    # The ball's middle is looked for around them, not over the whole sheet.
    cell = np.floor(points / radius).astype(int)
    cell -= cell.min(0) - 2
    size = cell.max(0) + 3
    near = np.zeros(size, bool)
    around = np.stack(np.meshgrid(*[np.arange(-2, 3)] * 3, indexing="ij"), -1).reshape(-1, 3)
    held = np.zeros(size, bool)
    held[tuple(cell[rows].T)] = True
    held = np.argwhere(held)
    for step in around:
        near[tuple((held + step).T)] = True
    middle, free = points + radius * out, np.zeros(len(points), bool)
    some = np.flatnonzero(near[tuple(cell.T)])
    free[some] = np.linalg.norm(solid.nearest(middle[some])[0] - middle[some], axis=1) > radius * (1 - slack)
    far, open_ = np.zeros(len(points)), faces[free[faces].all(1)]
    rows = rows[~free[rows]]
    if len(open_) and len(rows):
        far[rows] = np.linalg.norm(Faces(middle[open_]).nearest(points[rows])[0] - points[rows], axis=1) - radius
    return far


def reached(near, start, inside, most=np.inf, begin=None):
    """The points in reach of these along the sides in `near`: how far each is, and from which point it was reached. `begin` has how far each starts."""
    far, before, heap = {}, {}, [(begin[p][0] if begin else 0.0, int(p), -1) for p in start]
    heapq.heapify(heap)
    while heap:
        d, p, q = heapq.heappop(heap)
        if p in far:
            continue
        far[p], before[p] = d, q
        for r, long in near.get(p, ()):
            if r not in far and inside[r] and d + long < most:
                heapq.heappush(heap, (d + long, r, p))
    return far, before


def back(before, p):
    row = []
    while p != -1:
        row.append(p)
        p = before[p]
    return row


def along(points, faces, deep, inside, thick, least):
    """The lines along the deepest places, as the points of each and whether it is closed, and the sides of the deep places with their length."""
    ends = ends_of(faces)
    ends = ends[inside[ends].all(1)]
    long = np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1)
    # Going through a shallow place costs more.
    cost, near, plain = long / np.minimum(deep[ends].min(1) / thick + 0.05, 1) ** 2, {}, {}
    for (a, b), dear, far in zip(ends.tolist(), cost.tolist(), long.tolist()):
        for p, q in ((a, b), (b, a)):
            near.setdefault(p, []).append((q, dear))
            plain.setdefault(p, []).append((q, far))
    left, found = inside.copy(), []

    def length(row):
        return np.linalg.norm(np.diff(points[row], axis=0), axis=1).sum()
    while left.any():
        ends = ends[left[ends].all(1)]
        group = joined(len(points), ends)
        order = np.argsort(np.where(left, group, -1), kind="stable")
        order = order[np.flatnonzero(left[order])]
        for some in np.split(order, np.flatnonzero(np.diff(group[order])) + 1):
            if np.linalg.norm(np.ptp(points[some], 0)) < 0.3 * least * thick:
                left[some] = False
                continue
            far, before = reached(near, [some[deep[some].argmax()]], left)
            row, closed = None, False
            own = ends[group[ends[:, 0]] == group[some[0]]]
            for a, b in sorted(own.tolist(), key=lambda pair: far[pair[0]] + far[pair[1]]):
                # Two ways that meet again have gone around something.
                if before[a] == b or before[b] == a:
                    continue
                one, two = back(before, a), back(before, b)
                both = set(one) & set(two)
                shut = next(p for p in one if p in both)
                one, two = ([p for p in some_ if p not in both] for some_ in (one, two))
                # Around a hole in a wide groove the two run side by side.
                if one and two and length(one) + length(two) > LONG * thick and np.median(
                        np.linalg.norm(points[one][:, None] - points[two][None], axis=2).min(1)) > ROUND * thick:
                    row, closed = [*one, shut, *two[::-1]], True
                    break
            if row is None:
                far, before = reached(near, [max(far, key=far.get)], left)
                row = back(before, max(far, key=far.get))
            left[np.fromiter(reached(plain, row, left, ACROSS * thick)[0], int)] = False
            if length(row) > least * thick:
                found.append((np.array(row), closed))
    return found, plain


def straight(points, lines, solid, faces, thick):
    """These lines cut where they turn a corner, and joined where one goes straight on from another, as where a seam ends at a step."""
    pieces, kept = [], []
    for row, closed in lines:
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points[np.r_[row, row[:1]] if closed else row], axis=0), axis=1))]
        turn = np.array([towards(points[row[:k + 1]], thick) @ -towards(points[row[k:]][::-1], thick) if 0 < k < len(row) - 1 else 1 for k in range(len(row))])
        cuts, turn = [], np.where((far[:len(row)] > CORNER * thick) & (far[len(row) - 1] - far[:len(row)] > CORNER * thick), turn, 1)
        while turn.min(initial=1) < TURN:
            cuts.append(int(turn.argmin()))
            turn[abs(far[:len(row)] - far[cuts[-1]]) < CORNER * thick] = 1
        if closed and not cuts:
            kept.append((row, True))
            continue
        row = np.r_[row, row[:1]] if closed else row
        pieces += [row[a:b + 1] for a, b in zip([0, *sorted(cuts)], [*sorted(cuts), len(row) - 1])]
    while True:
        # The closest two ends that lead to each other, without their last bit: where lines meet, that turns aside.
        ends = [trimmed(points, some[::turn], thick)[::-1] for some in pieces for turn in (1, -1)]
        places, ways = np.array([points[some[-1]] for some in ends]).reshape(-1, 3), np.array([towards(points[some], thick) for some in ends]).reshape(-1, 3)
        gap = places[None] - places[:, None]
        long = np.linalg.norm(gap, axis=2)
        lead = np.minimum((ways[:, None] * gap).sum(2), -(ways[None] * gap).sum(2))
        # Half a thickness to the side is no turn.
        aside = np.maximum(np.sqrt(np.maximum(long ** 2 - lead ** 2, 0)) - 0.5 * thick, 0)
        lead = lead / np.maximum(np.hypot(lead, aside), 1e-300)
        own = np.arange(len(places)) // 2
        long[(np.minimum(lead, -ways @ ways.T) < ON) | (own[None] == own[:, None])] = np.inf
        if not len(pieces) or long.min() > GAP * thick:
            break
        i, j = np.unravel_index(long.argmin(), long.shape)
        one, two = ends[i], ends[j][::-1]
        between = points[one[-1]] + np.linspace(0, 1, max(2, int(2 * long[i, j] / thick)))[1:-1, None] * (points[two[0]] - points[one[-1]])
        corners = faces[solid.nearest(between)[1]] if len(between) else np.empty((0, 3), int)
        between = corners[np.arange(len(corners)), ((points[corners] - between[:, None]) ** 2).sum(2).argmin(1)]
        row = np.r_[one, between, two]
        pieces = [some for k, some in enumerate(pieces) if k not in (i // 2, j // 2)] + [row[np.r_[True, np.diff(row) != 0]]]
    return kept + [(row, False) for row in pieces]


def trimmed(points, row, thick):
    """The line without its first bit, if it is much longer than that."""
    away = np.linalg.norm(points[row] - points[row[0]], axis=1) > ACROSS * thick
    return row[away.argmax():] if away[len(row) // 2:].all() else row


def towards(line, thick):
    """Which way a line goes at its end."""
    far = np.linalg.norm(line - line[-1], axis=1)
    return unit((line[-1] - line[max(len(line) - 1 - int((far[::-1] > CORNER * thick).argmax()), 0) if (far > CORNER * thick).any() else 0])[None])[0]


def runs(points, row, closed, groove, thick):
    """The line in pieces, each a groove or a step over its whole length: the points, whether it is closed, and whether it is a groove."""
    line = points[row]
    if closed and groove.any() and not groove.all():
        turn = int((groove != np.roll(groove, 1)).argmax())
        row, line, groove = (np.roll(some, -turn, 0) for some in (row, line, groove))
        row, line, groove = (np.concatenate([some, some[:1]]) for some in (row, line, groove))
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    cuts = [0, *(np.flatnonzero(np.diff(groove.astype(int))) + 1).tolist(), len(row)]
    said = [bool(groove[a]) for a in cuts[:-1]]
    # The shortest piece goes with those beside it until all are long.
    while len(said) > 1:
        long = [far[min(b, len(row) - 1)] - far[a] for a, b in zip(cuts, cuts[1:])]
        k = int(np.argmin(long))
        if long[k] >= SHORT * thick:
            break
        said[k] = not said[k]
        keep = [0, *(i for i in range(1, len(said)) if said[i] != said[i - 1])]
        cuts, said = [cuts[i] for i in keep] + [len(row)], [said[i] for i in keep]
    return [(row[a:b], closed and len(said) == 1, groove_) for a, b, groove_ in zip(cuts, cuts[1:], said)]


def reach(points, faces, inside, most):
    """How far each point lies from these along the sheet, up to this."""
    ends = ends_of(faces)
    long, far = np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1), np.where(inside, 0, most)
    while True:
        new = far.copy()
        np.minimum.at(new, ends.ravel(), (far[ends[:, ::-1]] + long[:, None]).ravel())
        if (new == far).all():
            return far
        far = new


def spread(points, faces, inside, far):
    """These points and all that lie within this distance of them along the sheet."""
    return reach(points, faces, inside, 1.001 * far) <= far


def uneven(points, faces, out, solid, row, deep, thick, borders):
    """How much higher the sheet is on one side of this line than on the other, at each of its points. Where one side is the rim, that counts as 0."""
    way = unit(points[np.r_[row[2:], row[-1:], row[-1:]]] - points[np.r_[row[:1], row[:1], row[:-2]]])
    up = out[row]
    over, aside = points[row] + deep[row, None] * up, BESIDE * thick * unit(np.cross(up, way))
    (one, a), (two, b) = solid.nearest(over - aside), solid.nearest(over + aside)
    ways = unit(facing(points, faces))
    rim = np.min([np.linalg.norm(borders.nearest(some)[0] - some, axis=1) for some in (one, two)], 0) < thick
    return np.where(rim, 0, abs(((one - two) * unit(ways[a] + ways[b])).sum(1)))


def edged(points, faces, out, rows, thick):
    """How sharp an edge each point near these rows is: how deep it lies for a ball that rolls along the inside. The others count as 0."""
    near, back = np.zeros(len(points), bool), faces[:, ::-1]
    near[rows] = True
    return depth(points, back, -out, BALLS[0] * thick, Faces(points[back]), np.flatnonzero(spread(points, faces, near, EDGE * thick)))


def creases(points, faces, thick, borders):
    """The lines along everything that lies deep in this sheet, the longest first, without those that run along a border."""
    out, solid, every = Clay(points, faces).out, Faces(points[faces]), np.arange(len(points))
    small = depth(points, faces, out, BALLS[0] * thick, solid, every)
    rows = np.flatnonzero(small > DEEP * thick)
    if not len(rows):
        return []
    grows = np.zeros(len(points))
    grows[rows] = depth(points, faces, out, BALLS[1] * thick, solid, rows, SLACK / 2)[rows] / small[rows]
    deep = (small > DEEP * thick) & ~spread(points, faces, small > POCKET * thick, POCKET * thick)
    borders, ends, calm = Faces(np.concatenate([threes(line) for line in borders])), ends_of(faces), out
    for _ in range(EVEN):
        # At the bottom of a narrow groove the sheet faces like one of its walls, so take the way it faces around there.
        calm = unit(calm + np.stack([np.bincount(ends.ravel(), calm[ends[:, ::-1]][..., k].ravel(), len(points)) for k in range(3)], 1))
    lines, near = along(points, faces, small, deep, thick, SHORT)
    lines = straight(points, lines, solid, faces, thick)
    even, pieces = (grows < GROWS) & (small < JOINT * thick), []
    for row, closed in lines:
        # Where one lip is higher than the other, it is the same step all along, even if a part is narrow like a groove.
        high = np.convolve(np.pad(uneven(points, faces, calm, solid, row, small, thick, borders), 4, "edge"), np.ones(9) / 9, "valid") > LEVEL * thick
        pieces += [(some, shut, even[some].mean() > 0.5) for some, shut, _ in runs(points, row, closed, even[row] & ~high, thick)]
    # Every deep place goes with the line it is closest to.
    before, line_of = reached(near, np.concatenate([row for row, *_ in pieces] or [[]]).astype(int), deep, REACH * thick)[1], {}
    for number, (row, *_) in enumerate(pieces):
        line_of.update(dict.fromkeys(row.tolist(), number))
    area = [[] for _ in pieces]
    for p, q in before.items():
        # Those a point was reached from come before it.
        line_of.setdefault(p, line_of.get(q))
        area[line_of[p]].append(p)
    beside, found, taken = spread(points, faces, small > POCKET * thick, 2 * POCKET * thick), [], [borders]
    sharp = points[edged(points, faces, out, np.concatenate([row for row, *_ in pieces] or [[]]).astype(int), thick) > EDGED * thick]
    for (row, closed, groove), some in sorted(zip(pieces, area), key=lambda pair: -len(pair[0][0])):
        crease = Crease(points, row, closed, np.array(some), float(np.median(small[row])), groove, False)
        far = [np.linalg.norm(line.nearest(crease.places)[0] - crease.places, axis=1) for line in taken]
        if np.median(far[0]) < ALONG * thick:
            continue
        # A groove with one lip higher than the other is a step too, but without room for rows it is left out like a groove, not kept in pieces.
        high = not groove or np.median(uneven(points, faces, calm, solid, row, small, thick, borders)) > LEVEL * thick
        room = (np.min(far, 0) > ROOM * thick).mean() * crease.long > LONG * thick
        edge = len(sharp) and (np.min([((points[row] - some) ** 2).sum(1) for some in sharp], 0) < (EDGE * thick) ** 2).mean() > MOST
        crease.step = bool(high and room and edge and crease.deep > STEP * thick and beside[row].mean() < 0.2)
        crease.groove = bool(groove and not crease.step and (not high or crease.deep > STEP / 2 * thick))
        if crease.step:
            taken.append(Faces(threes(crease.places)))
        found.append(crease)
    return sorted(found, key=lambda some: -some.long)


def threes(line):
    """The pieces of a line as flat triangles, to look for the nearest place on it."""
    return np.stack([line[:-1], line[1:], line[1:]], 1)


def filled(points, faces, inside, solved, summed):
    """The sheet with these points on the evenest surface through the others."""
    a, b, c = faces.T
    size, one, two, much = np.linalg.norm(facing(points, faces), axis=1), [], [], []
    for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
        one.append(i)
        two.append(j)
        much.append(np.clip(((points[i] - points[k]) * (points[j] - points[k])).sum(1) / np.maximum(size, 1e-300), 0.02, 8) / 2)
    one, two, much = (np.concatenate(some) for some in (one, two, much))
    use = inside[one] | inside[two]
    one, two, much, free = one[use], two[use], much[use], inside[:, None]

    def apart(x):
        away = much[:, None] * (x[one] - x[two])
        return summed(np.r_[one, two], np.concatenate([away, -away]), len(points))
    diagonal = np.bincount(one, much, len(points)) + np.bincount(two, much, len(points))
    now = solved(lambda x: np.where(free, apart(np.where(free, x, 0)), x), np.where(free, -apart(np.where(free, 0, points)), 0),
                 np.where(inside, diagonal, 1)[:, None], np.where(free, points, 0), rounds=600, close=1e-4)
    return np.where(free, now, points)
