"""Lay wide clumps over a mass of hair by themselves: find which way the hair runs at every place, then follow it."""
import numpy as np

from model import Unreadable, unit
from soft_clay import gap, sides

# Of the size of the hair
NEAR = 0.045               # how far around a start or an end its clay counts as part of it
STRIDE = 0.012             # between the places of a path
BOTTOM = -0.85             # how straight down the bottom of hanging hair faces
LONG = 1.7                 # how long clumps are before the next ones come out from under them: about as far as short hair runs. Shorter ones looked lumpy
USUAL = 0.17               # how wide a clump is
# Of the width of a clump
UNEQUAL = [1.2, 0.86, 1.08, 0.74, 1.3, 0.92]  # clumps in a row, so no two beside each other are alike
HIGHS = [1, 0.92, 0.97, 0.88, 1, 0.94]
SHORTER = [1, 0.8, 0.92, 0.72, 1.1]
SWAY = 0.12                # how far wavy hair swings to its sides
STEER = 1.3                # how far around a drawn clump the hair runs along with it
DOWN = 0.7                 # how much of its way hair takes from the end of a part that narrows to a point. The rest still runs to its sides, or their edge looks cut
TURN = 40                  # degrees the hair turns around a whorl
WIDER = 1.4                # how much wider a clump can get to close a gap
BEHIND = 1.2               # how far its root goes back, to come out from under those beside it
SHORTEST = 2               # shorter ones are left out


class Flow:
    """Which way the hair runs on the surface of the mass."""

    def __init__(self, points, faces, far, fill, ear, size):
        """`far` is how far each point is from the skin, `fill` whether it hangs away from it and `ear` whether it lies beside an ear."""
        self.size = size
        flat = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        out = unit(np.stack([np.bincount(faces.ravel(), np.repeat(n, 3), len(points)) for n in flat.T], 1))
        ends, outer = sides(faces, len(points))[1], far > 0
        rim = np.zeros(len(points), bool)
        rim[ends[outer[ends].sum(1) == 1]] = True
        new = np.cumsum(outer) - 1
        self.points, self.out, self.rim = points[outer], out[outer], rim[outer]
        self.ends = new[ends[outer[ends].all(1)]]
        self.ear = ear[outer]
        self.free = fill[outer]
        self.low = self.free & (self.out[:, 1] < BOTTOM)  # hair that hangs ends at the bottom

    def solve(self, starts, stops):
        """A value that climbs evenly from the starts, at 0, to the stops, at 1."""
        a, b = self.ends.T
        count, held = len(self.points), starts | stops
        value = np.where(stops, 1.0, np.where(starts, 0.0, 0.5))
        near = np.bincount(np.r_[a, b], minlength=count)

        def pull(x):
            return near * x - np.bincount(a, x[b], count) - np.bincount(b, x[a], count)
        free = ~held
        left = np.where(free, -pull(value), 0)
        way, power = left / np.maximum(near, 1), None
        for _ in range(3000):
            ready = left / np.maximum(near, 1)
            now = left @ ready
            if now < 1e-14 * count:
                break
            way = ready if power is None else ready + now / power * way
            power, pulled = now, np.where(free, pull(way), 0)
            step = now / (way @ pulled)
            value, left = value + step * way, left - step * pulled
        return value

    def climb(self, value):
        """The way up a value along the surface: at each point the slope that fits all of its edges best."""
        a, b = self.ends.T
        step = self.points[b] - self.points[a]
        close = 1 / np.maximum((step ** 2).sum(1), 1e-14)  # two points can share a place
        some, count = np.r_[a, b], len(self.points)
        add = lambda x: np.bincount(some, np.r_[x, x], count)
        rise_ = np.stack([add((value[b] - value[a]) * close * x) for x in step.T], 1)
        spread_ = np.stack([[add(x * y * close) for x in step.T] for y in step.T]).transpose(2, 0, 1)
        spread_ += self.out[:, :, None] * self.out[:, None] + 1e-6 * np.eye(3)
        return self.along(np.linalg.solve(spread_, rise_[:, :, None])[:, :, 0])

    def along(self, ways):
        return unit(ways - self.out * (ways * self.out).sum(1, keepdims=True))

    def smoothed(self, ways, rounds):
        a, b = self.ends.T
        for _ in range(rounds):
            ways = self.along(ways + np.stack([np.bincount(np.r_[a, b], np.r_[x[b], x[a]], len(ways)) for x in ways.T], 1))
        return ways

    def near(self, places, wide):
        return gap(self.points, places).min(1) < wide

    def run(self, starts, gather, drawn, tips=None):
        """`starts` are lines of places with a turn in degrees, `gather` the place where it all ends, and `drawn` paths with their widths. `tips` are the
        parts that narrow to a point, each with how far into it every place is and how much hair runs to its end there, both from 0 to 1, and the places
        at that end. With them, hair that starts at every edge and hangs away from the skin, as at the end of a tail, runs to the place farthest from there."""
        wide = NEAR * self.size
        from_, to = np.zeros(len(self.points), bool), self.rim & ~self.ear | self.low  # hair runs past an ear, not into it
        for places, _ in starts:
            from_ |= self.near(places, wide)
        if gather is not None:
            from_, to = from_ | self.rim & ~self.ear, self.near(gather, wide)
        to &= ~from_
        if tips is not None and from_.any() and not to.any() and self.free.any():
            to = self.near(self.points[np.where(self.free, gap(self.points, self.points[from_]).min(1), 0).argmax()][None], wide) & ~from_
        if not from_.any() or not to.any():
            raise Unreadable('Move "flow" start or end ("gather" or "grows"): hair has nowhere to run.')
        first, last, self.tip, down = from_.copy(), to.copy(), np.zeros(len(self.points)), np.zeros(len(self.points))
        for into, near, end in tips or ():
            if not from_[end].any():  # hair can start at a point too, as in the middle of a forehead
                self.tip, down = np.maximum(self.tip, into), np.maximum(down, near)
                first &= near == 0
                last &= near == 0
                last[end] = to[end] = True
        self.begin, self.finish = from_, to
        ways = self.climb(self.solve(from_, to))
        if down.any() and first.any():
            ways = self.along(ways * (1 - DOWN * down)[:, None] + self.climb(self.solve(first, last)) * DOWN * down[:, None])
        begun, left = (gap(self.points, self.points[some]).min(1) for some in (from_, to))
        self.share = begun / (begun + left + 1e-9)
        if starts:
            away = np.stack([gap(self.points, places).min(1) for places, _ in starts], 1) + 1e-9
            weight = away ** -3.0
            turn = np.radians(weight @ [turn for _, turn in starts] / weight.sum(1)) * (1 - np.clip((self.share - 0.6) / 0.4, 0, 1)) * (1 - down)
            ways = ways * np.cos(turn)[:, None] + np.cross(self.out, ways) * np.sin(turn)[:, None]
        ways = self.smoothed(ways, 3)
        for path, half in drawn:
            far = gap(self.points, path)
            weight = np.exp(-(far.min(1) / (STEER * half * 2)) ** 2)[:, None]
            ways = self.along(ways * (1 - weight) + unit(np.gradient(path, axis=0))[far.argmin(1)] * weight)
        self.ways = self.smoothed(ways, 3)
        return self

    def trace(self, place, long, back=False, stop=lambda place: False):
        """Follow the hair from a place on the surface."""
        step, found = STRIDE * self.size * (-1 if back else 1), [place]
        for _ in range(int(long / abs(step))):
            for share in (0.5, 1):  # look half a step ahead, then go
                here = found[-1] if share == 0.5 else ahead
                far = ((self.points - here) ** 2).sum(1)
                some = np.argpartition(far, 6)[:6]
                weight = 1 / (far[some] + 1e-8)
                weight /= weight.sum()
                way, out, middle = (weight @ x[some] for x in (self.ways, self.out, self.points))
                ahead = found[-1] + unit(way[None])[0] * step * share
                out = unit(out[None])[0]
            ahead = ahead - out * ((ahead - middle) @ out)
            if len(found) > 1 and (ahead - found[-1]) @ (found[-1] - found[-2]) < 0:
                break  # it turns back where hair runs together
            found.append(ahead)
            at = some[weight.argmax()]
            if self.rim[at] or (self.begin if back else self.finish)[at] or stop(ahead):
                break
        return np.array(found)


def lay(flow, drawn, wide, long, wave=None):
    """Cover the hair with clumps, the ones nearest its start first, that swing to their sides over the length of a wave. Gives their paths, widths and heights."""
    found, clear = [], np.full(len(flow.points), np.inf)
    taken = [(path, half) for path, half in drawn]

    def cover(path, half):
        far = gap(flow.points, path[:max(int(0.85 * len(path)), 2)]).min(1)
        np.minimum(clear, far - half, out=clear)
    for path, half in taken:
        cover(path, half)
    for least in (0.8, 0.55):
        while len(found) < 60:
            n = len(found)
            half = wide * UNEQUAL[n % len(UNEQUAL)] / 2
            open_ = np.flatnonzero((clear > least * half) & ~flow.rim)
            if not len(open_):
                break
            place = flow.points[open_[flow.share[open_].argmin()]]
            half = min(half, max(clear[open_[flow.share[open_].argmin()]], 0.6 * half))
            inside = lambda at: any(np.linalg.norm(path - at, axis=1).min() < 0.45 * other for path, other in taken)
            path = flow.trace(place, long * SHORTER[n % len(SHORTER)], stop=inside)
            root = flow.trace(place, BEHIND * 2 * half, back=True, stop=inside)
            path = np.concatenate([root[:0:-1], path])
            if wave and len(path) > 3:
                along = np.arange(len(path)) * STRIDE * flow.size
                out = flow.out[gap(path, flow.points).argmin(1)]
                aside = np.cross(unit(np.gradient(path, axis=0)), out)
                path = path + aside * (2 * SWAY * half * np.sin(2 * np.pi * along / wave + 2.4 * n) * np.minimum(4 * along / along[-1], 1))[:, None]
            if len(path) * STRIDE * flow.size < SHORTEST * 2 * half:
                clear[np.linalg.norm(flow.points - place, axis=1) < half] = -1
                continue
            taken.append((path, half))
            cover(path, half)
            found.append({"path": path, "wide": 2 * half, "high": HIGHS[n % len(HIGHS)]})
    # Where clumps leave gaps between them, those beside a gap grow into it.
    if found:
        away = np.stack([gap(flow.points, path).min(1) for path, _ in taken], 1)
        whose = away.argmin(1)
        for n, s in enumerate(found, len(drawn)):
            mine = away[whose == n, n]
            if len(mine):
                s["wide"] = float(np.clip(2 * np.percentile(mine, 85), s["wide"], WIDER * s["wide"]))
    return found
