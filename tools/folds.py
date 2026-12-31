"""Folds and seams for the clay brush. All that stand together in the list are measured on the clay as it is and moved at once, so they blend
instead of piling up."""
import heapq
from itertools import groupby, pairwise

import numpy as np

from build_clay import curve
from creases import normals_to_write
from hair_mass import nearest, rise
from model import Unreadable, facing, joined, unit
from soft_clay import Clay, along, between, closed, gap, onto, sides

BEND = np.cos(np.radians(42))  # clay that turns more than this along an edge has a sharp edge there
ACROSS = 16     # triangles across a fold
FADES = 8       # a seam fades out over this many times its width
LEANS = 0.45    # how much narrower one side of a fold gets, and the other wider, when it leans all the way
SINKS = 0.9     # how much of its own mean height a group of folds sinks, so cloth keeps its width
WALL = 1 / 3    # how much of a wall a seam may cut into


def distances(line):
    return np.r_[0, np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1).cumsum()]


def even(rows, step):
    """The same line with places this far apart. What else its rows hold goes along."""
    gone = distances(rows)
    at = np.linspace(0, gone[-1], max(4, int(np.ceil(gone[-1] / step)) + 1))
    return np.stack([np.interp(at, gone, column) for column in rows.T], 1)


def softened(rows, times):
    """Every row a little more like the ones beside it. The ends stay, unless they are one place."""
    rows, ring = rows.copy(), closed(rows)
    for _ in range(times):
        middle, end = (rows[:-2] + 2 * rows[1:-1] + rows[2:]) / 4, (rows[-2] + 2 * rows[0] + rows[1]) / 4
        rows[1:-1] = middle
        if ring:
            rows[0] = rows[-1] = end
    return rows


def within_reach(places, spots, most):
    """The nearest spot to every place and how far it is, endless where that is more than `most`."""
    best, far = np.zeros(len(places), int), np.full(len(places), np.inf)
    rows = np.flatnonzero(((places > spots.min(0) - most) & (places < spots.max(0) + most)).all(1))
    rows = rows[np.lexsort(np.floor(places[rows] / most).T)]
    for some in np.array_split(rows, len(rows) // 500 + 1) if len(rows) else ():
        close = np.flatnonzero(((spots > places[some].min(0) - most) & (spots < places[some].max(0) + most)).all(1))
        if len(close):
            away = gap(places[some], spots[close])
            k = away.argmin(1)
            best[some], far[some] = close[k], away[np.arange(len(some)), k]
    far[far >= most] = np.inf
    return best, far


def spread(lines, room, what=None):
    """Places along all these lines, close enough to tell what is within the `room` of each, and for every place that room, or `what` else."""
    rows = [even(line.line, room(line) / 3) for line in lines]
    return np.concatenate(rows), np.concatenate([np.full(len(some), (what or room)(line)) for some, line in zip(rows, lines)])


# The clay and its edges

class Net:
    """The edges of some clay, which faces meet there and which way everything is turned."""

    def __init__(self, clay):
        self.clay, self.count = clay, len(clay.points)
        self.side, self.edges = sides(clay.faces, self.count)
        self.long = np.linalg.norm(np.subtract(*clay.points[self.edges].transpose(1, 0, 2)), axis=1)
        self.beside = np.bincount(self.edges.ravel(), minlength=self.count)
        two = np.bincount(self.side.ravel()) == 2
        order = np.argsort(self.side.ravel(), kind="stable")
        self.whole, self.pairs = np.flatnonzero(two), order[two[self.side.ravel()[order]]].reshape(-1, 2) // 3
        self.push = facing(clay.points, clay.faces)
        size, long = np.linalg.norm(self.push, axis=1), self.long[self.side].max(1)
        thin = size < long * np.minimum(0.03 * long, 0.1 * np.median(self.long))  # the narrow side of a sheet is no sliver
        self.face = unit(self.push)
        if thin.any():  # a sliver can be turned any way, so it takes that of the largest face beside it
            here, there = np.concatenate([self.pairs, self.pairs[:, ::-1]]).T
            order, best = np.argsort(size[there], kind="stable"), np.arange(len(size))
            best[here[order]] = there[order]
            for _ in range(3):
                self.face[thin] = self.face[best[thin]]

    def mean(self, rows):
        """What the points beside every point come to."""
        (a, b), n = self.edges.T, self.count
        made = [np.bincount(a, column[b], n) + np.bincount(b, column[a], n) for column in np.reshape(rows, (n, -1)).T]
        return (np.stack(made, 1) / np.maximum(self.beside, 1)[:, None]).reshape(np.shape(rows))

    def ways(self, faces=slice(None)):
        """Which way is out at every point, by all faces or some."""
        push, n = np.repeat(self.push[faces], 3, 0), self.count
        return unit(np.stack([np.bincount(self.clay.faces[faces].ravel(), column, n) for column in push.T], 1))

    def sharp(self):
        """The edges where the clay bends sharply, which of those stick out, and which sheet between them every face belongs to."""
        middle, (a, b) = self.clay.points[self.clay.faces].mean(1), self.pairs.T
        bent = (self.face[a] * self.face[b]).sum(1) < BEND
        out = bent & (((middle[b] - middle[a]) * self.face[a]).sum(1) < 0)
        ends = np.zeros(self.count, bool)
        ends[self.edges[self.whole[out]]] = True
        out |= bent & ends[self.edges[self.whole]].all(1)  # a sliver on the edge can look as if it bent the other way
        return self.whole[bent], self.whole[out], joined(len(middle), self.pairs[~bent])

    def walk(self, start, end, dear):
        """The points on the shortest way along the edges. `dear` says how many times as long each counts, 1 or more."""
        ends = np.concatenate([self.edges, self.edges[:, ::-1]])
        order = np.argsort(ends[:, 0], kind="stable")
        to, by, first = ends[order, 1], np.tile(self.long * dear, 2)[order], np.r_[0, np.bincount(ends[:, 0], minlength=self.count).cumsum()]
        left = np.linalg.norm(self.clay.points - self.clay.points[end], axis=1)
        far, back, done, line = {start: 0}, {}, set(), [(0, start)]
        while line:
            here = heapq.heappop(line)[1]
            if here == end:
                found = [here]
                while found[-1] != start:
                    found.append(back[found[-1]])
                return found[::-1]
            if here in done:
                continue
            done.add(here)
            for k in range(first[here], first[here + 1]):
                there, gone = int(to[k]), far[here] + by[k]
                if gone < far.get(there, np.inf):
                    far[there], back[there] = gone, here
                    heapq.heappush(line, (gone + left[there], there))


def around(clay, spots, room):
    """The faces that come within the box around these spots, and some just outside it."""
    if not hasattr(clay, "longest"):
        corners = clay.points[clay.faces]
        clay.longest = np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max()
    inside = ((clay.points > spots.min(0) - room - clay.longest) & (clay.points < spots.max(0) + room + clay.longest)).all(1)
    return np.flatnonzero(inside[clay.faces[:, 0]])


def set_down(clay, line, out, soft=0):
    """A line on the nearest clay that faces about `out`, and which way is out there, evened out over `soft`."""
    step = np.linalg.norm(np.diff(line, axis=0), axis=1).max(initial=0)
    close = around(clay, line, 4 * step)
    corners = clay.points[clay.faces[close]]
    middle, close = corners.mean(1), np.arange(len(close))
    size = np.linalg.norm(corners - middle[:, None], axis=2).max(1)
    way, made, ways = unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])), line.copy(), out.copy()
    few = max(2, min(24, int(np.median(size) / max(step, 1e-12))))

    def within(some, near):
        """Those of these faces that can be nearest to any of these places."""
        near = near[(way[near] @ out[some].T > 0.1).any(1)]
        if not len(near):
            return near
        spot = line[some].mean(0)
        far, most = np.linalg.norm(middle[near] - spot, axis=1), np.linalg.norm(line[some] - spot, axis=1).max()
        return near[far - size[near] <= far.min() + 2 * most]
    for many in np.array_split(np.arange(len(line)), len(line) // 24 + 1):
        there = within(many, close)
        for some in np.array_split(many, len(many) // few + 1):
            near = within(some, there) if len(some) else some
            place, face = np.repeat(some, len(near)), np.tile(near, len(some))
            good = (way[face] * out[place]).sum(1) > 0.1
            place, face = place[good], face[good]
            if len(place):
                spots, away = onto(corners[face], line[place])
                order = np.lexsort([away, place])
                best = order[np.unique(place[order], return_index=True)[1]]
                made[place[best]], ways[place[best]] = spots[best], way[face[best]]
    if closed(line):
        made[-1], ways[-1] = made[0], ways[0]
    return made, unit(softened(ways, 2 + int(4 * (soft / step) ** 2) if step else 0))


# Where they go

class Line:
    """One fold or seam on the clay: its line, which way is out there, and how strong it is."""

    def __init__(self, clay, s, flip, say, land):
        self.s, self.flip, self.wide = s, flip, s["wide"]
        self.broad = self.wide / (1 - LEANS * abs(s.get("lean", 0)))  # the gentle side of a fold that leans goes farther
        self.far = s.get("edge")
        self.inside = 0 if self.far is None else np.max(self.far)
        over, broad, ring = np.array([-1 if flip else 1, 1, 1]), self.wide * (8 if s["does"] == "seam" else 1), s["around"]
        plain, rows = {**s, "around": False, "wide": broad}, []
        views = s["views"]
        if ring and self.far is None and all(view is views[0] for view in views):  # straight through the form
            front = land(clay, {**plain, "around": True}, flip, say)[0]
            faces = nearest(front, clay.points[clay.faces].mean(1))[0]
            rows = np.c_[front, np.ones(len(front)), Net(clay).face[faces]]
        else:
            order = [*range(len(views))]
            for _, some in groupby(order, key=lambda i: (views[i], i * (self.far is not None))):
                some = list(some)
                front = land(clay, {**plain, "from": views[some[0]], "at": s["at"][some]}, flip, say)[0]
                seen = np.stack([front * over @ way for _, way in views[some[0]].ruler()], 1)
                at = gap(seen, s["at"][some]).argmin(0)
                spots, out = set_down(clay, front, np.repeat((views[some[0]].axes()[:, 2] * over)[None], len(front), 0))
                rows.append(np.c_[spots, np.interp(np.arange(len(front)), at, s["full"][some]), out])
            rows = np.concatenate(rows)
            if self.far is not None:
                self.spots = rows
                return
            if ring:
                count = len(rows)
                rows = np.concatenate([rows[-2:], rows, rows[:3]])
        step = self.wide / 12 if s["does"] == "fold" else self.wide / 2
        rows = rows[np.r_[True, np.linalg.norm(np.diff(rows[:, :3], axis=0), axis=1) > 1e-9]]
        if distances(rows)[-1] < self.wide / 20:
            raise Unreadable(f"{s['where']}: all places land on the same spot near {say(rows[0, :3])}. Move them apart.")
        if ring and not closed(rows):
            line = curve(rows, step)
            first, last = (gap(line[:, :3], rows[[i], :3])[:, 0] for i in (2, 2 + count))
            line = line[first[:len(line) // 2].argmin():len(line) // 2 + last[len(line) // 2:].argmin() + 1]
            line[-1] = line[0]
        else:
            line = rows if ring else curve(rows, step)
        line = even(line, step)
        self.settle(clay, line[:, :3], unit(line[:, 4:]))
        if (long := np.linalg.norm(np.diff(self.line, axis=0), axis=1)).max() > max(broad / 2, 6 * step):
            a, b = (say(self.line[long.argmax() + k]) for k in (0, 1))
            raise Unreadable(f"{s['where']} jumps from one form to another, from {a} to {b}. End it before that, or add a place between those two.")
        self.full = line[:, 3].copy()
        if not ring:
            gone = distances(self.line)
            long = 0.3 * gone[-1] if s["does"] == "fold" else min(FADES * self.wide, gone[-1] / 2)
            for fades, away in zip(s["fades"], (gone, gone[-1] - gone)):
                self.full *= rise(away, 0, long) if fades else 1

    def settle(self, clay, line, out):
        """Lay it onto the clay again, without the small steps the clay's facets give it."""
        soft = self.wide / 4
        for _ in range(2):
            line, out = set_down(clay, softened(line, 3), out, soft)
        self.line, self.out = line, out

    def follow(self, net, say):
        """The edge a seam goes along, in runs that each keep one distance from it."""
        s, clay, wide = self.s, net.clay, self.wide
        _, crisp, sheet = net.sharp()
        middle, spots = clay.points[clay.faces].mean(1), self.spots
        on = []
        for row in spots:
            near = np.flatnonzero((net.face @ row[4:]) > 0.5)
            near = near[np.argsort(gap(row[None, :3], middle[near])[0])[:400]]
            on.append(near[onto(clay.points[clay.faces[near]], row[:3])[1].argmin()])
        self.sheet = sheet[on[0]]
        for i, face in enumerate(on):
            if sheet[face] != self.sheet:
                raise Unreadable(f'{s["where"]}: place {i + 1} is not on the same side of the clay as place 1. All places of a seam with "edge" go on the side it runs on.')
        far = np.broadcast_to(self.far, len(spots)).astype(float)
        wall = np.zeros(len(net.edges), bool)
        wall[net.whole] = (sheet[net.pairs] == self.sheet).any(1)
        rim = crisp[wall[crisp]]
        points, room = np.unique(net.edges[rim]), np.maximum(2 * far, FADES * wide)
        away = gap(spots[:, :3], clay.points[points]) if len(points) else np.full((len(spots), 1), np.inf)
        self.crisp = bool((away.min(1) < room + max(far.max(), 3 * wide)).all())  # from as far as it would look like a round one
        dear = np.full(len(net.edges), 1.0)
        if self.crisp:
            dear[:], dear[rim], stops = 30, 1, points[away.argmin(1)]
        else:
            bulge = bulges(net, spots[:, :3], max(far.max(), 3 * wide))
            stops = []
            for i, (row, most) in enumerate(zip(spots, room)):
                d = np.linalg.norm(clay.points - row[:3], axis=1)
                near = np.flatnonzero((d < most) & (bulge > 0.1))
                if not len(near):
                    raise Unreadable(f'{s["where"]}: there is no edge within {say(most)} of place {i + 1}. Put it closer to the edge, or leave out "edge".')
                stops.append(near[(bulge[near] - 0.15 * (d[near] / most) ** 2).argmax()])
            usual = np.median(bulge[stops])
            dear = 1 + 30 * np.clip(1 - bulge[net.edges].mean(1) / usual, 0, 1) ** 2
        order = [*range(len(spots)), *[0] * s["around"]]
        self.runs, start, gone = [], 0, []
        while start < len(order) - 1:
            end = start + 1
            while end < len(order) - 1 and far[order[end]] == far[order[start]]:
                end += 1
            found, known = [int(stops[order[start]])], [(0, spots[order[start], 3:])]
            for k in range(start + 1, end + 1):
                again = np.isin(net.edges, gone).any(1) if s["around"] else 0  # a ring never goes back the way it came
                way = net.walk(found[-1], int(stops[order[k]]), dear * (1 + 1000 * again))
                if way is None:
                    raise Unreadable(f'{s["where"]}: no edge runs from place {order[k - 1] + 1} to place {order[k] + 1}.')
                found += way[1:]
                gone += way[1:-1]
                known.append((len(found) - 1, spots[order[k], 3:]))
            if len(found) < 2:
                raise Unreadable(f'{s["where"]}: places {order[start] + 1} and {order[end] + 1} are at the same place of the edge. Move or remove one.')
            for back in (False, True):  # an end kept full
                if self.crisp and not s["around"] and not s["fades"][back] and (end == len(order) - 1 if back else not start):
                    more, full = self.beyond(net, rim, middle[sheet == self.sheet], found[::-1] if back else found, known[-back][1][1:])
                    more, full = [[*zip(range(len(found), len(found) + len(more)), full)], more] if back else [[*zip(range(-1, -1 - len(more), -1), full)][::-1], more[::-1]]
                    row = known[-back][1]
                    new = [(k, np.r_[share * row[0], row[1:]]) for k, share in more]
                    known = known + new if back else new + known
                    found = found + full if back else full + found
            at, rows = zip(*known)
            at = np.array(at) - at[0]
            rows = np.stack([np.interp(np.arange(len(found)), at, column) for column in np.array(rows).T], 1)
            self.runs.append([np.c_[clay.points[found], rows], far[order[start]], clay.points[found]])
            start = end
        step, whole, ways = min(wide, 0.1 * far.min() + 0.5 * wide), s["around"] and len(self.runs) == 1, []
        for i, run in enumerate(self.runs):
            rows = softened(even(run[0], step), 6 if self.crisp else 60)
            rims = rows[:, :3], unit(rows[:, 4:])
            for back in (False, True):
                rows = rows[::-1] if back else rows
                gone, free = distances(rows), not s["around"] and i == (len(self.runs) - 1 if back else 0)
                if free and s["fades"][back]:
                    rows[:, 3] *= rise(gone, 0, min(FADES * wide, gone[-1] / 2))
                elif not whole and not free:  # on past its end, to meet the next run square at a corner
                    long = 1.5 * far.max() + 6 * wide
                    a, b = np.searchsorted(gone, np.minimum([0.4 * far.max(), 1.2 * far.max()], [0.2 * gone[-1], 0.6 * gone[-1]]))
                    way = unit(rows[a, :3] - rows[max(b, a + 1), :3])
                    more = np.arange(np.ceil(long / step), 0, -1) * step
                    rows = np.concatenate([np.c_[rows[a, :3] + way * more[:, None], np.tile(rows[a, 3:], (len(more), 1))], rows[a:]])
                rows = rows[::-1] if back else rows
            run.append(rims[0])
            ways.append(rims[1])
            run[0] = rows
        self.line = np.concatenate([rims for *_, rims in self.runs])
        # Which way is out beside the edge. A hem can be so round that its sheet goes on around it, so only what faces about the way the places do.
        some, ways = np.flatnonzero(sheet == self.sheet), np.concatenate(ways)
        near, away = within_reach(middle[some], self.line, far.max() + 6 * wide + clay_size(net))
        some, near = some[away < np.inf], near[away < np.inf]
        good = (net.face[some] * ways[near]).sum(1) > 0.3
        if not good.any():
            raise Unreadable(f'{s["where"]}: the clay beside that edge is too narrow for a seam. Leave out "edge".')
        self.like = middle[some[good]], net.face[some[good]]
        self.out = self.like[1][nearest(self.line, self.like[0])[0]]

    def beyond(self, net, rim, middle, found, out):
        """Where an edge goes on past the end of a seam, and how full the seam still is there. It only goes far where other clay lies over it."""
        points, wide = net.clay.points, self.wide
        beside, long = {}, 0
        for a, b in net.edges[rim].tolist():
            beside.setdefault(a, []).append(b)
            beside.setdefault(b, []).append(a)
        more, back = [found[0]], points[found[0]] - points[found[min(len(found) - 1, 6)]]
        while long < self.inside + 3 * FADES * wide:
            here = more[-1]
            ahead = [there for there in beside.get(here, []) if there not in more and there != found[1]]
            straight = [unit(points[there] - points[here]) @ unit(back) for there in ahead]
            if not ahead or max(straight) < 0.5:
                break
            more.append(ahead[int(np.argmax(straight))])
            back = points[more[-1]] - points[here] + 0.5 * back
            long += np.linalg.norm(points[more[-1]] - points[here])
        spots = points[more]
        way = unit(spots[0] - points[found[min(len(found) - 1, 6)]])
        inward = middle[np.linalg.norm(middle - spots[0], axis=1) < max(self.inside, np.linalg.norm(middle - spots[0], axis=1).min() * 2)].mean(0) - spots[0]
        inward -= inward @ way * way
        inward = self.inside * unit(inward - inward @ out * out)  # the seam is there, not on the edge
        over = np.isfinite(net.clay.across(np.tile(-out, (len(more), 1)), spots + inward + wide * out, 6 * wide)[0][:, 0])
        gone = distances(spots)
        first = gone[over.argmax()] + 3 * wide if over.any() else 0
        return more[1:], (1 - rise(gone, first, first + (3 if over.any() else 1.5) * wide))[1:]


def clay_size(net):
    return np.median(net.long)


def bulges(net, spots, wide):
    """How far every point near these spots sticks out of the clay within `wide`, as a share of it. About 0.3 on a sharp edge."""
    clay, found = net.clay, np.zeros(net.count)
    reach = np.linalg.norm(np.diff(spots, axis=0), axis=1).max(initial=wide) + wide
    middle, size = clay.points[clay.faces].mean(1), np.linalg.norm(net.push, axis=1)
    some = np.flatnonzero(gap(middle, spots).min(1) < reach + wide)
    cell = np.unique(np.floor(4 * middle[some] / wide), axis=0, return_inverse=True)[1].ravel()
    area = np.bincount(cell, size[some])
    spot = np.stack([np.bincount(cell, column * size[some]) for column in middle[some].T], 1) / area[:, None]
    rows, ways = np.flatnonzero(gap(clay.points, spots).min(1) < reach), net.ways()
    for part in np.array_split(rows, len(rows) // 1000 + 1):
        close = ((spot > clay.points[part].min(0) - 2 * wide) & (spot < clay.points[part].max(0) + 2 * wide)).all(1)
        weight = np.exp(-2 * (gap(clay.points[part], spot[close]) / wide) ** 2) * area[close] + 1e-300
        found[part] = ((clay.points[part] - weight @ spot[close] / weight.sum(1, keepdims=True)) * ways[part]).sum(1) / wide
    return found


# Finer clay where one goes

def finer(clay, size, most):
    """Halve triangles until none is longer than `size` says for its middle, given how long it is. Stops and says no if that takes too many."""
    fresh = np.arange(len(clay.faces))
    while len(fresh):
        corners = clay.points[clay.faces[fresh]]
        long = np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1)
        wanted = np.zeros(len(clay.faces), bool)
        wanted[fresh] = long > size(corners.mean(1), long, unit(facing(clay.points, clay.faces[fresh])))
        if not wanted.any():
            break
        side, edges = sides(clay.faces, len(clay.points))
        long = np.linalg.norm(np.subtract(*clay.points[edges].transpose(1, 0, 2)), axis=1)
        stay = len(clay.faces) - clay.split(side, edges, long, wanted, np.bincount(side.ravel()) > 1)
        fresh = np.arange(stay, len(clay.faces))
        if len(clay.faces) > most:
            return False
        flat = fresh[thin_ones(clay, fresh)]
        if len(flat):  # halving a long narrow triangle again and again would make needles
            some = touching(clay, flat)
            clay.swap(np.isin(np.arange(len(clay.faces)), some[some >= stay]))
    return True


def thin_ones(clay, faces):
    """Which of these faces are much longer than high."""
    corners = clay.points[clay.faces[faces]]
    return np.linalg.norm(facing(clay.points, clay.faces[faces]), axis=1) < 0.15 * np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1) ** 2


def tidy(clay, near, small, held, thin):
    """Take out the thinnest triangles near a stroke, as they fold when the clay moves: join the ends of very short edges and swap the long edge of
    flat ones. Neither moves the clay by anything that shows. The first `held` points stay. `near` says which points count, and with `thin` only
    what is beside thin triangles does."""
    fresh = near
    for again in range(60):
        some = fresh[clay.faces].any(1)
        if thin or again:
            rows = np.flatnonzero(some)
            some = touching(clay, touching(clay, rows[thin_ones(clay, rows)]))
            if not len(some):
                return
        else:
            some = np.flatnonzero(some)
        before = clay.faces
        clay.swap(np.isin(np.arange(len(before)), some), 0.2 * small)
        swapped = clay.faces
        found = shorter(clay, small, held, some)
        if found is None:
            return
        left, fresh = found  # only what is beside a change can be better next time
        fresh[before[(before != swapped).any(1)]] = True
        near = near[left]
        fresh = fresh[left] & near


def touching(clay, faces):
    """These faces and all that share a point with them."""
    touched = np.zeros(len(clay.points), bool)
    touched[clay.faces[faces]] = True
    return np.flatnonzero(touched[clay.faces].any(1))


def shorter(clay, small, held, some):
    """Join the ends of the very short edges of these faces. Returns which points are left and which are worth another look, or None when there was
    nothing to join."""
    inner = np.zeros(len(clay.points), bool)
    inner[clay.faces[some]] = True
    inner[:held] = False
    rows = np.flatnonzero(inner[clay.faces].any(1))
    if not len(rows):
        return None
    ids, faces = np.unique(clay.faces[rows], return_inverse=True)
    points, faces, count = clay.points[ids], faces.reshape(-1, 3), len(ids)
    net = Net(Clay(points, faces, clay.shading[rows]))
    edges, inner = net.edges, inner[ids]
    crisp, bent = np.zeros(count, bool), net.sharp()[0]
    crisp[edges[bent]] = True
    fits = ~crisp[edges].all(1)
    fits[bent] = True
    k = np.flatnonzero((net.long < small) & inner[edges].all(1) & fits)
    if not len(k):
        return None
    # The shortest go first, but any of about the same length, or a row of them would go one by one.
    k = k[np.lexsort([np.random.default_rng(0).permutation(len(k)), np.floor(np.log2(np.maximum(net.long[k] / small, 1e-9)))])]
    keep, drop = edges[k].T.copy()
    turn = crisp[drop] & ~crisp[keep]
    keep[turn], drop[turn] = drop[turn], keep[turn].copy()

    def turns(keep, drop):
        """Which of these would turn a face over."""
        into, owner = np.arange(count), np.full(count, -1)
        into[drop], owner[drop] = keep, np.arange(len(drop))
        hit = np.flatnonzero((into[faces] != faces).any(1))
        new = into[faces[hit]]
        way = facing(points, new)
        over = ~(new == np.roll(new, 1, 1)).any(1) & ((way * net.face[hit]).sum(1) < 0.3 * np.linalg.norm(way, axis=1))
        bad = np.zeros(len(keep), bool)
        bad[owner[faces[hit[over]]].max(1)] = True
        return bad
    # Two neighbors in common and no more, or the clay would close on itself.
    beside = {}
    for a, b in edges[np.isin(edges, np.r_[keep, drop]).any(1)].tolist():
        beside.setdefault(a, set()).add(b)
        beside.setdefault(b, set()).add(a)
    good = np.array([len(beside[a] & beside[b]) == 2 for a, b in zip(keep.tolist(), drop.tolist())])
    into = np.arange(count)
    while good.any():
        # Of all that are close together only the shortest goes now.
        rows_ = np.flatnonzero(good)
        rank = np.full(count, len(k))
        for ends in (keep, drop):
            np.minimum.at(rank, ends[rows_], rows_)
        for _ in range(2):
            new = rank.copy()
            np.minimum.at(new, edges[:, 0], rank[edges[:, 1]])
            np.minimum.at(new, edges[:, 1], rank[edges[:, 0]])
            rank = new
        now = rows_[(rank[keep[rows_]] == rows_) & (rank[drop[rows_]] == rows_)]
        bad = turns(keep[now], drop[now])
        if not bad.all():
            into[drop[now[~bad]]] = keep[now[~bad]]
            good[now[bad]] = False
            break
        good[now] = False
    else:
        return None
    clay.faces = clay.faces.copy()
    clay.faces[rows] = ids[into[faces]]
    stays = ~(clay.faces == np.roll(clay.faces, 1, 1)).any(1)
    left = np.ones(len(clay.points), bool)
    left[ids[into != np.arange(count)]] = False
    fresh = np.zeros(len(left), bool)
    fresh[ids[np.r_[keep[good], drop[good]]]] = True  # those joined now, and those that waited for them
    fresh[np.unique(clay.faces[rows][fresh[clay.faces[rows]].any(1)])] = True
    new = np.cumsum(left) - 1
    clay.points, clay.faces, clay.shading = clay.points[left], new[clay.faces[stays]], clay.shading[stays]
    return left, fresh


def taken_out(clay, lines, reach):
    """The clay near some lines as a piece of its own. Its first points are those on its rim, which have to stay."""
    spots, room = np.concatenate([line.line for line in lines]), np.concatenate([np.full(len(line.line), r) for line, r in zip(lines, reach)])
    corners = clay.points[clay.faces]
    middle, long = corners.mean(1), np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1)
    step = max(1, int(room.min() / 4 / np.median(np.linalg.norm(np.diff(lines[0].line, axis=0), axis=1))))
    spots, room = spots[::step], 1.2 * room[::step]
    long = 2 * long[:, None]  # so no long edge on its rim, which has to stay whole, belongs to a triangle that has to be split
    box = np.flatnonzero(((middle + long > spots.min(0) - room.max()) & (middle - long < spots.max(0) + room.max())).all(1))
    near = np.zeros(len(corners), bool)
    for wide in np.unique(room):
        here = spots[room == wide]
        near[box] |= within_reach(middle[box], here, wide + long[box].max())[1] < wide + long[box, 0]
    faces = clay.faces[near]
    side, edges = sides(faces, len(clay.points))
    rim = np.unique(edges[np.bincount(side.ravel()) == 1])
    ids = np.r_[rim, np.setdiff1d(faces, rim)]
    new = np.empty(len(clay.points), int)
    new[ids] = np.arange(len(ids))
    return near, ids, len(rim), Clay(clay.points[ids], new[faces], clay.shading[near])


# What they do

def beside(net, ways, line, half, deep):
    """The points on the side of the clay a line lies on: which, how far to its left, and where along it. Only what hangs together with the line,
    so a form that is only near stays."""
    points, at_line, out = net.clay.points, line.line, line.out
    rows = np.flatnonzero(((points > at_line.min(0) - half) & (points < at_line.max(0) + half)).all(1))
    at = along(points[rows], at_line)
    way = unit(between(out, at))
    off = points[rows] - between(at_line, at)
    up = (off * way).sum(1)
    off -= up[:, None] * way
    k = np.minimum(at.astype(int), len(at_line) - 2)
    left, away = np.cross(way, unit(at_line[k + 1] - at_line[k])), np.linalg.norm(off, axis=1)
    near = (away < half) & (np.abs(up) < deep) & ((ways[rows] * way).sum(1) > 0)
    rows, at, away, turn = rows[near], at[near], away[near], np.where((off * left).sum(1) < 0, -1, 1)[near]  # what lies straight ahead of an end is as far off too
    keep = together(net, rows, away < max(0.15 * half, away.min(initial=0) * 1.01))
    return rows[keep], (away * turn)[keep], at[keep]


def together(net, rows, start, faces=None):
    """Which of these points hang together, over faces that share an edge, with the ones to start from. Two forms can touch in one point."""
    mine, begun = np.zeros(net.count, bool), np.zeros(net.count, bool)
    mine[rows], begun[rows[start]] = True, True
    some = np.flatnonzero(mine[net.clay.faces].all(1) & (True if faces is None else faces))
    new = np.full(len(net.clay.faces), -1)
    new[some] = np.arange(len(some))
    pairs = new[net.pairs]
    own = joined(len(some), pairs[(pairs >= 0).all(1)])
    good = np.isin(own, own[begun[net.clay.faces[some]].any(1)])
    mine[:] = False
    mine[net.clay.faces[some[good]]] = True
    return mine[rows]


def profile(s, off, up):
    """How far out a seam goes this far from its line. `up` is 0 where the raised side ends."""
    half, deep = s["wide"] / 2, s["seam"]
    made = -deep * np.exp(-(off / half) ** 2) + 0.3 * deep * np.exp(-((np.abs(off) - 3.2 * half) / (1.6 * half)) ** 2)
    made += abs(s["raise"]) * rise(off, -0.7 * half, half) * up
    if s["stitch"]:
        made -= 0.45 * deep * np.exp(-((off - s["stitch"]) / (0.7 * half)) ** 2)
    return made


def seamed(clay, net, lines, say, said):
    """How far out every point goes for the seams, and which faces are on a side that has one."""
    (_, crisp, sheet), ways, points = net.sharp(), net.ways(), clay.points
    low, high, outside, rimmed = np.zeros(net.count), np.zeros(net.count), np.zeros(len(clay.faces), bool), np.zeros(net.count, bool)
    rimmed[net.edges[crisp]] = True
    middle = points[clay.faces].mean(1)
    for line in lines:
        s, half = line.s, line.wide / 2
        walls = wall_at(clay, line)
        share = np.minimum(1, WALL * walls / max(s["seam"], 1e-300)) if s["seam"] > 0 else np.ones(len(walls))
        if share.min() < 0.99:
            said.append(f'{s["where"]}: the clay is only {say(walls.min())} thick at {say(line.line[walls.argmin()])}, so there the seam is {say(share.min() * s["seam"])} deep.')
        if line.far is None:
            line.settle(clay, line.line, line.out)
            sign, wide = -1 if s["raise"] < 0 else 1, 6 * half + s["stitch"]
            rows, off, at = beside(net, ways, line, wide, wide)
            amount = profile(s, off * sign, 1 - rise(off * sign, 5 * half, wide)) * np.interp(at, np.arange(len(line.full)), line.full * share)
            low[rows], high[rows] = np.minimum(low[rows], amount), np.maximum(high[rows], amount)
            mine = np.zeros(net.count, bool)
            mine[rows] = True
            outside |= mine[clay.faces].all(1)
            continue
        spots, way = line.like
        close = nearest(spots, middle)[0]
        good = (net.face[close] * way).sum(1) > 0.5
        faces = np.isin(sheet, (lambda found, count: found[count > 0.05 * count.sum()])(*np.unique(sheet[close[good]], return_counts=True)))
        if line.crisp:
            rows = np.flatnonzero(faces)
            near, away = within_reach(middle[rows], line.line, line.inside + 6 * line.wide)
            faces[rows[(away == np.inf) | ((net.face[rows] * line.out[near]).sum(1) < 0.2)]] = False
        own = np.zeros(net.count, bool)
        own[clay.faces[faces]] = True
        best, full, last = np.full(net.count, -np.inf), np.ones(net.count), np.zeros(net.count)
        for rows_, inside, begun, _ in line.runs:
            reach, path = inside + 6 * half, rows_[:, :3]
            back = 0 if line.crisp else 2 * inside + 6 * half
            for a, b in pieces(path, reach):
                some = path[a:b + 1]
                rows = np.flatnonzero(own & ((points > some.min(0) - reach - back) & (points < some.max(0) + reach + back)).all(1))
                at = along(points[rows], some)
                off = points[rows] - between(some, at)
                away = np.linalg.norm(off, axis=1)
                if not line.crisp:
                    k = np.minimum((at + a).astype(int), len(path) - 2)
                    out = line.out[nearest(points[rows], line.line)[0]]
                    turn = np.where((np.cross(out, unit(path[k + 1] - path[k])) * off).sum(1) < 0, -1, 1)
                    lean = np.sign((np.cross(line.out[nearest(spots, line.line)[0]], unit(path[1:] - path[:-1])[np.minimum(nearest(spots, path)[0], len(path) - 2)]) * (spots - path[nearest(spots, path)[0]])).sum(1).sum())
                    away = away * turn * lean
                past = np.zeros(len(rows))
                if not s["around"]:  # it fades out past an end, or a seam far from its edge would bend around it
                    for end, last_, one in ((path[0], at + a <= 0, path[1]), (path[-1], at + a >= len(path) - 1, path[-2])):
                        ahead = np.where(last_, np.maximum((points[rows] - end) @ unit(end - one), 0), 0)
                        away, past = np.sign(away) * np.sqrt(np.maximum(away ** 2 - ahead ** 2, 0)), past + ahead
                keep = (away < reach) & (away >= -back) & (past < 1.5 * line.wide)
                rows, at, away, past = rows[keep], at[keep], away[keep], past[keep]
                if line.crisp:
                    start = rimmed[rows] & (within_reach(points[rows], begun, 0.02 * half)[1] < np.inf)  # its very points, as another edge can be close
                    if not start.any():
                        continue
                    keep = together(net, rows, start, faces)
                    rows, at, away, past = rows[keep], at[keep], away[keep], past[keep]
                better = inside - away > best[rows]
                rows, at, away, past = rows[better], at[better], away[better], past[better]
                best[rows], last[rows] = inside - away, inside
                full[rows] = np.interp(at + a, np.arange(len(path)), rows_[:, 3]) * (1 - rise(past, 0, 1.5 * line.wide))
        rows = np.flatnonzero(best > -np.inf)
        share = share[nearest(points[rows], line.line)[0]]
        up = np.ones(len(rows)) if line.crisp else 1 - rise(best[rows] - last[rows], 0, last[rows])
        amount = profile(s, best[rows], up) * full[rows] * share
        low[rows], high[rows] = np.minimum(low[rows], amount), np.maximum(high[rows], amount)
        outside |= faces
    # Where two meet or cross, the deeper groove goes on through what the other raises.
    return low + high * (1 - rise(-low, 0, 0.5 * max(-low.min(), 1e-300))) if len(lines) > 1 else low + high, outside


def pieces(path, reach):
    """Where to cut an edge so that each piece only comes near clay beside itself, as another panel can lie close behind."""
    cuts = np.linspace(0, len(path) - 1, max(1, round(distances(path)[-1] / (1.5 * reach))) + 1).astype(int)
    return [*pairwise(cuts)]


def wall_at(clay, line):
    """How thick the clay is along a seam, endless where that is no matter."""
    s, spots, out = line.s, line.line, line.out
    if line.far is not None:  # beside the edge, not on it
        spots, out = line.like
    some = np.linspace(0, len(spots) - 1, min(60, len(spots))).astype(int)
    thick, faces = np.full(len(some), np.inf), unit(facing(clay.points, clay.faces))
    for deep in (line.wide / 40, line.wide / 4):  # the first can start above the facet the line lies on, the second below a very thin wall
        ends, other = clay.across(out[some], spots[some] - deep * out[some], 4 / WALL * max(s["seam"], s["wide"]))
        far = np.where((faces[other] * out[some]).sum(1) < 0, np.linalg.norm(ends - spots[some], axis=1), np.inf)
        thick = np.fmin(thick, far)
    near = nearest(line.line, spots[some])[0]
    return np.array([np.partition(thick[max(k - 1, 0):k + 2], 0)[0] for k in range(len(thick))])[near] if line.far is None else np.full(len(line.line), np.median(thick))


def folded(clay, net, lines):
    """How far every point goes for the folds."""
    (_, _, sheet), ways, points, n = net.sharp(), net.ways(), clay.points, net.count
    high = 0.1 * max(abs(line.s["fold"]) for line in lines)
    wide = np.array([line.wide for line in lines])
    size, most = 0.6 * np.median(wide), 0.3 * np.median(wide)
    middle, faces, above, below = points[clay.faces].mean(1), np.zeros(len(clay.faces), bool), np.zeros(n), np.zeros(n)
    for line in lines:
        s, half = line.s, 0.85 * line.broad
        line.settle(clay, line.line, line.out)
        close = nearest(line.line, middle)[0]
        faces |= np.isin(sheet, sheet[close[(net.face[close] * line.out).sum(1) > 0.5]])
        rows, off, at = beside(net, ways, line, half, half)
        x = 2 * off / line.wide * (1 + LEANS * s["lean"] * np.sign(off))
        amount = abs(s["fold"]) * np.interp(at, np.arange(len(line.full)), line.full) * np.maximum(np.exp(-(x / 0.62) ** 2) - np.exp(-(1.7 / 0.62) ** 2), 0)
        (above if s["fold"] > 0 else below)[rows] += np.expm1(amount / high)
    spots, half = spread(lines, lambda line: 0.85 * line.broad)
    best, far = within_reach(points, spots, half.max() + 2.2 * size)
    near = 1 - rise(far - half[best], 1.2 * size, 2.2 * size)
    own, zone = np.zeros(n, bool), near > 0
    own[clay.faces[faces]] = True
    rows, faces = np.flatnonzero(own & zone), clay.faces[faces & zone[clay.faces].all(1)]
    rises, soft = high * (np.log1p(above) - np.log1p(below)) * own, wide.min() / 4
    way = np.zeros((n, 3))
    way[rows] = clay.outward(faces, soft, rows)[rows]

    # What they add up to on the whole goes off again, so cloth in folds is as wide as it was.
    push, spot = facing(points, faces), points[faces].mean(1)
    area, face = np.linalg.norm(push, axis=1), unit(push)
    cell = np.unique(np.c_[np.floor(spot / soft), np.sign(np.round(face))], axis=0, return_inverse=True)[1].ravel()
    total = np.maximum(np.bincount(cell, area), 1e-12 * area.max())
    spot, face = np.stack([np.bincount(cell, area * x) for x in spot.T], 1) / total[:, None], unit(np.stack([np.bincount(cell, x) for x in push.T], 1))
    mean, level = np.bincount(cell, area * rises[faces].mean(1)) / total, np.empty(len(total))
    for some in np.array_split(np.lexsort(np.floor(spot / size).T), len(spot) // 200 + 1):
        close = ((spot > spot[some].min(0) - 2.5 * size) & (spot < spot[some].max(0) + 2.5 * size)).all(1)
        weight = np.exp(-(gap(spot[some], spot[close]) / size) ** 2) * (face[some] @ face[close].T > -1e-9) * total[close]
        level[some] = weight @ mean[close] / weight.sum(1)
    lower = np.zeros(n)
    order = rows[np.lexsort(np.floor(points[rows] / (4 * soft)).T)]
    for some in np.array_split(order, len(order) // 1500 + 1):
        close = ((spot > points[some].min(0) - 3 * soft) & (spot < points[some].max(0) + 3 * soft)).all(1)
        close = close if close.any() else slice(None)
        far = (gap(points[some], spot[close]) / (0.8 * soft)) ** 2 + 1e6 * (way[some] @ face[close].T <= 0)
        weight = np.exp(far.min(1, keepdims=True) - far)  # on coarse clay the nearest is far away, and it counts all the same
        lower[some] = weight @ level[close] / weight.sum(1)
    rises = (rises - SINKS * lower * near) * own

    # The other side of thin clay goes along, so a wall stays as thick as it is.
    other = np.flatnonzero(zone & ~own)
    if len(other) and len(faces):
        used = np.unique(faces)
        best, far = nearest(points[other], points[used], most / 3, most)
        best = used[best]
        behind = (far < most) & ((ways[other] * way[best]).sum(1) < 0.5) & (((points[best] - points[other]) * way[best]).sum(1) > 0)
        across = other[behind]
        if len(across):
            rises[across], way[across] = opposite(points, faces, best[behind], points[across], np.c_[rises, way])
        moves = own.copy()
        moves[across] = True
        other = other[~moves[other] | (net.mean(~moves) > 0)[other]]  # the rest of it melts into what stays, but not where a wall is thinner than that
        for _ in range(6):
            rises[other] = net.mean(rises)[other]
        way[other] = unit(net.mean(way)[other])
    return rises[:, None] * way


def opposite(points, faces, near, places, values):
    """What the values come to on the clay straight across from some places, given the point of it nearest to each. The first value, and the others as a way."""
    order = np.argsort(faces.ravel(), kind="stable")
    count = np.bincount(faces.ravel(), minlength=len(points))
    first, many = np.r_[0, count.cumsum()][near], count[near]
    place = np.repeat(np.arange(len(near)), many)
    face = faces[order[np.repeat(first - np.r_[0, many.cumsum()[:-1]], many) + np.arange(many.sum())] // 3]
    spots, away = onto(points[face], places[place])
    best = np.lexsort([away, place])[np.r_[0, many.cumsum()[:-1]]]
    a, b, c = points[face[best]].transpose(1, 0, 2)
    spot, whole = spots[best], facing(points, face[best])
    size = np.maximum((whole ** 2).sum(1), 1e-300)
    share = np.stack([(np.cross(c - b, spot - b) * whole).sum(1) / size, (np.cross(a - c, spot - c) * whole).sum(1) / size], 1)
    share = np.clip(np.c_[share, 1 - share.sum(1)], 0, 1)
    found = (share[:, :, None] * values[face[best]]).sum(1)
    return found[:, 0], unit(found[:, 1:])


def fold(clay, strokes, shape, most, say, land, freed):
    """The clay with some folds and seams, how far each point moved, the shape each face belongs to if that was known, the line of each stroke,
    what there is to say, and which strokes have no place on the clay and why."""
    lines, net, said, missed = [], None, [], []

    def too_fine(s):
        return s, f"{s['where']} is too fine. With it, the folds and seams here need more than {most:,} triangles. Make it wider or shorter."
    for s, flip in [(s, flip) for s in strokes for flip in (False, True)[:1 + s["mirror"]]]:
        try:
            line = Line(clay, s, flip, say, land)
            if line.far is not None:
                low, high = (pick(line.spots[:, :3], 0) for pick in (np.min, np.max))
                room, count = max(line.inside, 2 * line.wide), len(clay.faces)
                fine = Clay(clay.points, clay.faces, clay.shading)
                if not finer(fine, lambda middle, long, way: np.where(((middle > low - room - long[:, None]) & (middle < high + room + long[:, None])).all(1), room, np.inf), most):
                    missed.append(too_fine(s))
                    continue
                if len(fine.faces) > count:  # an edge with few points has nothing to follow
                    clay, net, shape = fine, None, None
                net = net or Net(clay)
                line.follow(net, say)
            lines.append(line)
        except Unreadable as e:
            missed.append((s, e))
    if not lines:
        return clay, np.zeros_like(clay.points), shape, lines, said, missed
    folds, seams = ([line for line in lines if line.s["does"] == does] for does in ("fold", "seam"))
    usual = np.median([line.wide for line in folds]) if folds else 0
    reach = [0.9 * line.broad + 1.4 * usual if line.s["does"] == "fold" else line.inside + 6 * line.wide + line.s["stitch"] for line in lines]
    small = 0.22 * min([line.wide for line in seams] or [usual / ACROSS])
    near, ids, held, piece = taken_out(clay, lines, reach)
    need = prepare(piece, folds, seams, small, held, most)
    if need is not None:  # without those that need the most, so what is wrong with the others is found too
        order = np.argsort(-need)
        count = 1 + np.flatnonzero(need.sum() - np.cumsum(need[order]) <= most)[0]
        over = {id(s): s for s in ((folds + seams)[k].s for k in order[:count])}
        *rest, missed = fold(clay, [s for s in strokes if id(s) not in over], shape, most, say, land, freed)
        return *rest, missed + [too_fine(s) for s in over.values()]
    net, begun = Net(piece), piece.points.copy()
    even_out(piece, net, folds, seams)
    net = Net(piece)
    by, outside = seamed(piece, net, seams, say, said)
    if folds:
        piece.points = piece.points + folded(piece, net, folds)
    # A seam goes square to its own side, so an edge moves whole and stays even.
    if seams:
        net = Net(piece)
        ways, crisp = net.ways(outside), np.zeros(net.count, bool)
        crisp[net.edges[net.sharp()[0]]] = True
        inside = np.flatnonzero((by != 0) & ~crisp)
        for _ in range(3):
            ways[inside] = unit(ways + net.mean(ways))[inside]
        push, other = by[:, None] * ways, np.ones(net.count, bool)
        other[piece.faces[outside]] = False
        for _ in range(12):  # the clay just past its side follows less and less, or a raised band would pass through a wall that stands on it
            push[other] = net.mean(push)[other]
        piece.points = piece.points + push
    moved = piece.points - begun
    moved[:held] = 0

    # Back into the rest of the clay.
    count = len(clay.points)
    new = np.r_[ids[:held], count + np.arange(len(begun) - held)]
    points, faces = np.concatenate([clay.points, begun[held:]]), np.concatenate([clay.faces[~near], new[piece.faces]])
    by = np.zeros((len(points), 3))
    by[new] = moved
    used = np.unique(faces)
    into = np.full(len(points), -1)
    into[used] = np.arange(len(used))
    made = Clay(points[used], into[faces], np.concatenate([clay.shading[~near], piece.shading]))
    by = by[used] * freed(made)[:, None]
    made.points = made.points + by
    rows = np.arange((~near).sum(), len(faces))
    changed = (np.abs(by) > 1e-6 * np.abs(made.points).max()).any(1)[made.faces[rows]]
    # Also where an edge was swapped or joined, as shading from before may not fit the new triangle.
    changed |= (made.shading[rows] * unit(facing(made.points, made.faces[rows]))[:, None]).sum(2) < 0.5
    fresh = normals_to_write(made.points, made.faces[rows])
    made.shading[rows] = np.where(changed[..., None], fresh, made.shading[rows])
    if shape is not None:  # a new face belongs where the clay it hangs together with did
        faces, known = piece.faces, np.full(len(begun), -1)
        known[:len(ids)] = 0
        old = np.full(count, -1)
        old[clay.faces] = shape[:, None]
        known[:held] = old[ids[:held]]
        own = joined(len(begun), np.concatenate([faces[:, :2], faces[:, 1:]]))
        named = np.full(len(begun), -1)
        named[own[:held]] = known[:held]
        shape = np.r_[shape[~near], named[own[faces[:, 0]]]] if (named[own] >= 0).all() else None
    return made, by, shape, lines, said, missed


def prepare(clay, folds, seams, small, held, most):
    """Finer clay where a fold or seam goes, without thin triangles. If that takes too many, about how many each of them needs."""
    def reach(line):
        return line.broad if line.s["does"] == "fold" else line.inside + 6 * line.wide
    spots, room = spread(folds + seams, reach)
    owner = spread(folds + seams, reach, (folds + seams).index)[1].astype(int)
    if folds:
        paths, wides = spread(folds, lambda line: 0.75 * line.broad)
        grain = spread(folds, lambda line: 0.75 * line.broad, lambda line: line.wide / ACROSS)[1]

    def near(clay):
        best, far = within_reach(clay.points, spots, room.max())
        return far < room[best]
    tidy(clay, near(clay), small, held, False)

    def size(middle, long, way):
        wanted = np.full(len(middle), np.inf)
        if folds:
            for some in (long > wides.min(), long <= wides.min()):  # a long one can reach a fold from far away
                best, far = within_reach(middle[some], paths, wides.max() + long[some].max(initial=0) / 2)
                wanted[some] = np.where(far - long[some] / 2 * (long[some] > wides[best]) < wides[best], grain[best], np.inf)
        for line in seams:
            half, runs = line.wide / 2, [(line.line, 0, False)]
            if line.far is not None:
                runs = [(rows[a:b + 1, :3], inside, a or b < len(rows) - 1) for rows, inside, *_ in line.runs
                        for a, b in [(0, len(rows) - 1), *pieces(rows[:, :3], inside + 6 * half)]]
            for path, inside, part in runs:
                wide = max(4 * half, 1.4 * line.s["stitch"] + half)
                best, far = within_reach(middle, path, inside + wide + long.max())
                far -= inside
                here = np.flatnonzero((np.abs(far) < wide + long / 2) & ((best > 0) & (best < len(path) - 1) | (not part)))
                here = here[(way[here] * line.out[nearest(middle[here], line.line)[0]]).sum(1) > 0.2]
                aside = np.minimum(np.abs(far[here]), np.abs(np.abs(far[here]) - line.s["stitch"])) - long[here] / 2
                wanted[here] = np.minimum(wanted[here], np.where(aside < 1.5 * half, 0.65, 1.2) * half)
        return wanted
    if not finer(clay, size, most):
        some = clay.faces[::10]
        corners = clay.points[some]
        middle, long = corners.mean(1), np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1)
        need = 10 * np.maximum(long / size(middle, long, unit(facing(clay.points, some))), 1) ** 2
        best, far = within_reach(middle, spots, room.max())
        return np.bincount(owner[best], need * (far < np.inf), len(folds + seams))
    tidy(clay, near(clay), small, held, True)


def even_out(clay, net, folds, seams):
    """Take the flat facets and small steps out of the clay a fold or seam goes over, without making it smaller."""
    touched, points = np.zeros(net.count), clay.points
    (a, b), long = net.edges.T, net.long
    grain = (np.bincount(a, long, net.count) + np.bincount(b, long, net.count)) / net.beside
    if folds:
        spots, wide = spread(folds, lambda line: 0.7 * line.broad)
        best, far = within_reach(points, spots, wide.max())
        touched[far < wide[best]] = 1
    for line in seams:
        touched[(within_reach(points, line.line, line.inside + 2.5 * line.wide + line.s["stitch"])[1] < np.inf) & (grain < 0.6 * line.wide)] = 1
    weight = net.mean(net.mean(touched))
    weight[net.edges[net.sharp()[0]]] = 0
    for _ in range(12):
        for share in (0.6, -0.62):
            points = points + share * weight[:, None] * (net.mean(points) - points)
    clay.points = points
