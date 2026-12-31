"""How far the edge of the clay misses what is traced on a picture. The parts of glopper tools reference-overlay, fit-to-marks and hair-mass that deal with
traced lines."""
from dataclasses import dataclass

import numpy as np

from build_clay import curve
from camera import places_of
from model import Unreadable, unit
from picture import in_front, seen, spots_of

REACH, CLOSE = 0.15, 0.05    # how far from an outline the clay's edge is looked for: of the outline's own size, and at least of the span of the marks
JUMP = 0.05                  # of the span of the marks: how far behind it the next clay has to lie, for an edge in front of other clay to count
EVEN = 0.05                  # of an outline's size, how far along it single curls are evened out
SHORTEST = 0.08              # of an outline's size, the shortest piece of an edge that counts
FINE = 1 / 200               # of an outline's size, between the places measured
APART = 4                    # steps: how far the clay's edge can jump from one of these places to the next and still be the same edge
STEEP = 1                    # sideways for each step along: an edge that leaves the line faster than this, once evened out, goes its own way
LEAP = 0.08                  # of an outline's size: an edge that starts this much further off than the one beside it is another edge, such as that of a neck under a jaw
OFF = 0.01                   # of the span of the marks: careful marks can be this far off
ENOUGH = 1 / 3               # of an outline: with an edge of the clay near less of it, the line is no outline
SHORT = 0.9                  # of the clay's line: a traced one shorter than this shows only a part of it. Left as whole, it bends the clay even with 85% of the line traced
AGREE = 0.15                 # of the clay's line: how far the length of such a part can differ from where its ends lie
BACK = 1.5                   # times as long as in the picture: a line on the clay that runs back and forth
STRETCHES = 3
WHERE = ("upper left", "top", "upper right"), ("left", "middle", "right"), ("lower left", "bottom", "lower right")


def even(line, count):
    """Places at even steps along a line of pixels or places."""
    gone = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return np.transpose([np.interp(np.linspace(0, gone[-1], count), gone, x) for x in line.T])


def smooth(line):
    """A smooth line through these places, close enough together to measure along."""
    line = np.array(line, float)
    line = line[np.r_[True, np.any(np.diff(line, axis=0), axis=1)]]
    return line if len(line) < 3 else curve(line, np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / 100)


def ways_across(line):
    """The way across a line at each of its places."""
    along = np.gradient(line, axis=0)
    return unit(np.stack([-along[:, 1], along[:, 0]], 1))


def evened(values, wide):
    """Each value with those beside it, up to about `wide` steps away. NaN counts for nothing and stays."""
    values = np.asarray(values, float)
    apart = np.arange(len(values))[:, None] - np.arange(len(values))
    fine = np.isfinite(values.reshape(len(values), -1)).all(1)
    pull = np.exp(-0.5 * (apart / wide) ** 2) * fine
    found = pull @ np.where(fine.reshape(-1, *[1] * (values.ndim - 1)), values, 0) / np.maximum(pull.sum(1), 1e-300).reshape(-1, *[1] * (values.ndim - 1))
    return np.where(fine.reshape(-1, *[1] * (values.ndim - 1)), found, np.nan)


def leaned(line, wide):
    """A line without its curls. Its ends go on straight, so they stay where they are."""
    ends = [2 * line[:1] - line[1:][:3 * wide][::-1], line, 2 * line[-1:] - line[:-1][-3 * wide:][::-1]]
    return evened(np.concatenate(ends), wide)[len(ends[0]):][:len(line)]


class Depth:
    """How near the clay is at every pixel around some lines, in meters toward the camera."""

    def __init__(self, parts, camera, size, low, high, most=1400):
        self.low, self.zoom = np.asarray(low), min(most / np.max(high - low), 4)
        shape = tuple(np.maximum(np.ceil((high - low) * self.zoom), 1).astype(int))
        near = seen(parts, camera, size, self.low, self.zoom, shape)[0]
        if camera.fov:
            near = np.where(near > 0, camera.away * (1 - 1 / np.where(near > 0, near, 1)), -np.inf)
        self.near = np.pad(near.reshape(shape[::-1]), 1, constant_values=-np.inf)

    def at(self, pixels):
        column, row = np.moveaxis(np.floor((pixels - self.low) * self.zoom).astype(int) + 1, -1, 0)
        return self.near[row.clip(0, self.near.shape[0] - 1), column.clip(0, self.near.shape[1] - 1)]

    def edge(self, spots, out, reach, jump):
        """How far out from each spot the clay ends, or stands clear of the clay behind it, nearest to the spot. NaN where it does neither."""
        steps = np.arange(-reach, reach, 1 / self.zoom)
        near = self.at(spots[:, None] + steps[None, :, None] * out[:, None])
        with np.errstate(invalid="ignore"):
            ends = np.isfinite(near[:, :-1]) & ~(near[:, :-1] - near[:, 1:] <= jump)
        far = np.where(ends, np.abs(steps[1:]), np.inf)
        best = far.argmin(1)
        return np.where(np.isfinite(far.min(1)), steps[1:][best], np.nan)


def outlines(parts, camera, size, lines, span):
    """How far the clay's edge misses each of these outlines, given by name. `span` is that of the marks, in pixels."""
    every = np.concatenate(list(lines.values()))
    room = 1.1 * max(REACH * np.linalg.norm(np.ptp(every, 0)), CLOSE * span)
    depth = Depth(parts, camera, size, every.min(0) - room, every.max(0) + room)
    return {name: against(depth, line, span, camera.height / size[1]) for name, line in lines.items()}


def one_edge(far, run, least, leap):
    """Keep only the runs that belong to the traced edge: long enough, and none that starts much further off than the one beside it, the nearest first."""
    runs = [np.flatnonzero(run == i) for i in np.unique(run[np.isfinite(far)])]
    kept, fine = np.zeros(len(far), bool), np.isfinite(far)
    for some in sorted((r[fine[r]] for r in runs), key=lambda r: np.abs(far[r]).mean()):
        there = np.flatnonzero(kept)
        ends = [(some[0], there[there < some[0]][-1:]), (some[-1], there[there > some[-1]][:1])]
        if len(some) >= least and all(abs(far[a] - far[b[0]]) < leap for a, b in ends if len(b)):
            kept[some] = True
    return np.where(kept, far, np.nan)


@dataclass
class Miss:
    """What one traced outline says. Distances are in pixels, more than zero where the clay goes past it."""
    spots: np.ndarray
    out: np.ndarray
    far: np.ndarray     # at each spot, evened out. NaN where the clay has no edge near it
    wavers: float       # how far single curls go to both sides of that
    each: float         # pixels between the spots


def against(depth, line, span, each):
    """Compare one outline with the clay's edge. `span` is that of the marks, in pixels, and `each` meters for a pixel."""
    long = np.linalg.norm(np.ptp(line, 0))
    count = max(int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / (FINE * long)), 8)
    spots = even(line, count)
    step = np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / (count - 1)
    wide = max(round(EVEN * long / step), 1)
    way, reach, tries = ways_across(leaned(spots, wide)), max(REACH * long, CLOSE * span), []
    for out in (way, -way):  # the side that the clay lies on is the one where its edge is
        far = depth.edge(spots, out, reach, JUMP * span * each)
        apart = np.linalg.norm(np.diff(spots + out * far[:, None], axis=0), axis=1)
        run = np.r_[0, np.cumsum(~(apart < APART * step))]  # one edge, without a jump
        for i in np.unique(run):
            some = run == i
            if some.sum() > 2:
                steep = np.abs(np.gradient(leaned(far[some], wide))) > STEEP * step
                far[some] = np.where(np.convolve(steep, np.ones(2 * wide + 1))[wide:][:some.sum()] > 0, np.nan, far[some])
        run = np.r_[0, np.cumsum((np.diff(run) > 0) | (np.diff(np.isfinite(far)) != 0))]
        far = one_edge(far, run, max(SHORTEST * long / step, 3), LEAP * long)
        tries.append((np.nansum(1 - np.abs(far) / reach), far, out))
    _, far, out = max(tries, key=lambda t: t[0])
    calm = evened(far, wide)
    off = far - calm
    return Miss(spots, out, calm, float(np.sqrt(np.nanmean(off ** 2))) if np.isfinite(off).any() else 0, step)


def shown_part(line, other):
    """Which places of the clay's line, seen in the picture, the traced one shows: all of them, or a stretch if it is clearly shorter and both of its ends lie
    beside one that long. A closed line is always whole, as nothing says where a part of it starts."""
    gone, long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(other, axis=0), axis=1))], np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
    if long < SHORT * gone[-1] and np.linalg.norm(other[0] - other[-1]) > CLOSE * gone[-1]:
        first, last = (np.linalg.norm(other - end, axis=1).argmin() for end in (line[0], line[-1]))
        if first < last and abs(gone[last] - gone[first] - long) < AGREE * gone[-1]:
            return slice(first, last + 1)
    return slice(None)


def across(line, other):
    """The same for two lines that show one thing, such as a seam traced on the picture and on the clay. They start and end at the same places, or the traced
    one shows a stretch of the other, so only how far the other lies to the side counts. None if the other runs back and forth, as a line does that has slipped
    into a fold."""
    if np.linalg.norm(other[0] - line[0]) + np.linalg.norm(other[-1] - line[-1]) > np.linalg.norm(other[-1] - line[0]) + np.linalg.norm(other[0] - line[-1]):
        other = other[::-1]
    other = other[shown_part(line, other)]
    long = [np.linalg.norm(np.diff(some, axis=0), axis=1).sum() for some in (line, even(other, 25))]
    if long[1] > BACK * long[0]:
        return None
    spots = even(line, 101)
    out, step = ways_across(spots), np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / 100
    return Miss(spots, out, ((even(other, 101) - spots) * out).sum(1), 0, step)


def untraced(parts, camera, size, misses):
    """The pixels where the clay ends against the background inside the picture, and which of them have none of these outlines near them."""
    spots = np.concatenate([in_front(part, xyz, camera, size)[0] for part, xyz in zip(parts, spots_of(parts, camera, size))])[:, :2]
    low, high = np.nanmin(spots, 0).clip(0, np.array(size) - 1), np.nanmax(spots, 0).clip(1, size)
    depth = Depth(parts, camera, size, low, np.maximum(high, low + 1), 400)
    there = np.isfinite(depth.near)
    ends = there & ~(np.roll(there, 1, 0) & np.roll(there, -1, 0) & np.roll(there, 1, 1) & np.roll(there, -1, 1))
    row, column = np.nonzero(ends)
    pixels = depth.low + np.stack([column - 0.5, row - 0.5], 1) / depth.zoom
    pixels = pixels[((pixels > 2) & (pixels < np.array(size) - 2)).all(1)]
    far = np.full(len(pixels), np.inf)
    for miss in misses:
        fine = np.isfinite(miss.far)
        if fine.any():
            near = np.linalg.norm(pixels[:, None] - (miss.spots + miss.out * miss.far[:, None])[fine][None, ::3], axis=2).min(1)
            far = np.minimum(far, near / (EVEN * np.linalg.norm(np.ptp(miss.spots, 0))))
    return pixels, far > 1


def lines_on_model(path, marks, parts, names=None):
    """The lines marked on the model, "lines" beside "points" in the marks file: a smooth line of places for each name, or for only these. Those on
    parts that this model does not have are left out."""
    return {name: smooth(line) for name, line in marked_lines(path, marks, parts, names).items()}


def lines_of(marks):
    """The lines beside "points" as they stand in the marks file."""
    lines = marks.get("lines") or {}
    if not isinstance(lines, dict) or not all(isinstance(line, list) and len(line) > 1 for line in lines.values()):
        raise Unreadable('"lines" beside "points" must map each line name to two or more places on the model.')
    return lines


def marked_lines(path, marks, parts, names=None):
    """The same with only the places that were marked."""
    lines = {name: line for name, line in lines_of(marks).items() if names is None or name in names}
    spots = {name: [f"{name}, place {i}" for i in range(1, len(line) + 1)] for name, line in lines.items()}
    every = {spot: at for name, line in lines.items() for spot, at in zip(spots[name], line)}
    there = places_of(path, {**marks, "points": every}, list(every), parts, {})
    return {name: [there[spot] for spot in some] for name, some in spots.items() if all(spot in there for spot in some)}


def where(pixel, low, high):
    """Which part of an area a pixel is in, in words."""
    column, row = np.clip(((pixel - low) / np.maximum(high - low, 1e-9) * 3).astype(int), 0, 2)
    return WHERE[row][column]


def mostly(pixels, low, high):
    """The part of an area that most of these pixels are in, in words."""
    words = [where(pixel, low, high) for pixel in pixels]
    return max(dict.fromkeys(words), key=words.count)


def stretches(miss, least):
    """The pieces of an outline that the clay misses by more than `least` pixels to one side, the farthest first: first and last spot, and the worst."""
    side = np.where(np.isfinite(miss.far) & (np.abs(miss.far) > least), np.sign(miss.far), 0)
    starts = np.flatnonzero(np.r_[True, np.diff(side) != 0])
    found = [(a, b - 1, a + int(np.abs(miss.far[a:b]).argmax())) for a, b in zip(starts, np.r_[starts[1:], len(side)]) if side[a]]
    return sorted(found, key=lambda f: -abs(miss.far[f[2]]))
