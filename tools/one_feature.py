"""Move one feature of finished clay to where the pictures show it, beside what is around it, and hold the rest. The part of glopper tool fit-to-marks
that works with --only."""
from dataclasses import dataclass

import numpy as np

from nearest import nearest_face
from soft_clay import Clay, gap
from warp import FLIP, Warp

BESIDE = 0.02        # of the span of the marks: other marks this near to a feature say about equally much about where it belongs
WIDE, WIDEST = 0.5, 0.1  # how far around it the clay follows: this share of its own size, and at most this share of the span of the marks
GENTLE = 2.5         # but at least this many times as far as it moves, or the clay beside it gets steep
FADE = 1.25          # times that far, where the last of the movement ends
CELL = 0.25          # of how far the clay follows, between the places that hold the clay around it
FIRM, STILL = 0.006, 0.02  # the same for how far off the feature can end, and what is held
ON_LINE, TWIN = 0.1, 0.05  # of the size of a line: a point this near lies on it, and a line this near to its mirror image is the same one of the other side
MANY = 40            # places along one line
SAME = 0.01          # of the span of the marks: how far off the mirror image of a mark one on the other side can be to speak for the same place there
IMAGE = 0.1          # of the size of a part: how far the mirror image of its box can be off the box of its twin


@dataclass(eq=False)  # each is only equal to itself, as their arrays cannot be compared at once
class Moving:
    """A feature as it lies on one part."""
    places: np.ndarray
    by: np.ndarray
    core: np.ndarray     # the same places, on both sides when the part has both
    held: np.ndarray
    reach: float
    turn: np.ndarray     # 1, or -1 across, for places that lie on the other side than the mark itself


@dataclass
class Feature:
    """Marks that lie close together and move as one."""
    names: list
    places: np.ndarray
    by: np.ndarray       # how far each of them moves
    shift: np.ndarray    # how much more a fit of the whole model would move all of it
    beside: list         # the marks that say where it belongs, the nearest first. None where they are far and its middle stays
    held: np.ndarray     # places of marks around it that stay
    reach: float         # how far around it the clay follows
    on: tuple = ()       # the names of the parts it moves on
    alone: bool = False  # whether it moves on one side only, though the sides of the model are mirror images


def features(start, gone, own, alike, span):
    """The marks named in `own` as features, from where all marks start and how far a fit of the whole model moves them. Such a fit moves what is around a
    feature too. That stays now, so its part in the movement is taken off again. With `alike`, the sides are mirror images."""
    flips = (1, FLIP) if alike else (1,)
    at = {(name, n): start[name] * flip for name in start for n, flip in enumerate(flips)}
    go = {(name, n): gone[name] * flip for name in start for n, flip in enumerate(flips)}
    size, groups = {key: np.linalg.norm(np.ptp(at[key], 0)) for key in at}, []
    for key in (key for key in at if key[0] in own):
        near = [group for group in groups if any(gap(at[key], at[other]).min() < max(size[key], size[other], TWIN / 10 * span) for other in group)]
        groups = [group for group in groups if group not in near] + [sum(near, [key])]
    found, others = [], [key for key in at if key[0] not in own]
    done = set()
    for group in groups:
        if done & set(group):  # its mirror image moves with it
            continue
        done |= {(name, 1 - n) for name, n in group}
        mine = [key for key in group if not key[1]] or group
        places, close = np.concatenate([at[key] for key in group]), []
        for key in others:
            far = gap(places, at[key]).min(0)
            close.append((far.min(), key, go[key][far.argmin()]))
        close.sort(key=lambda c: c[0])
        much = np.array([(far ** 2 + (BESIDE * span) ** 2) ** -2 for far, *_ in close])
        # Marks farther away than half its size say little about where it belongs. Then its middle stays, and only its shape changes.
        long = max(size[key] for key in mine)
        stays = ((long / 2) ** 2 + (BESIDE * span) ** 2) ** -2 if long else 0
        shift = (much @ np.array([by for *_, by in close]) + stays * np.concatenate([go[key] for key in group]).mean(0)) / (much.sum() + stays)
        some = {key: np.unique(np.linspace(0, len(at[key]) - 1, MANY).astype(int)) for key in mine}
        by = np.concatenate([go[key][rows] - shift for key, rows in some.items()])
        reach = max(min(WIDE * (long or close[0][0]), WIDEST * span), GENTLE * np.linalg.norm(by, axis=1).max())
        told = [] if stays > much.sum() else list(dict.fromkeys(name for (_, (name, _), _), share in zip(close, much / much.max()) if share > 0.3))
        held = np.concatenate([at[key][::max(len(at[key]) // MANY, 1)] for key in others])
        found.append(Feature(list(dict.fromkeys(name for name, _ in group)), np.concatenate([at[key][rows] for key, rows in some.items()]), by, shift, told,
                             held[gap(held, places).min(1) < 2 * reach], reach))
    return found


def moved_along(start, named, alike, span):
    """The marks named, and those that cannot stay when these move: points on a named line, such as the corner of an eye, and, where the sides are
    mirror images, the same marks of the other side."""
    own = set(named)
    for name in named:
        there, size = start[name], np.linalg.norm(np.ptp(start[name], 0))
        both = np.concatenate([there, there * FLIP]) if alike else there
        for other, places in start.items():
            if len(places) == 1 and size and gap(places, both).min() < ON_LINE * size or alike and gap(places, there * FLIP).min(1).max() < max(TWIN * size, TWIN / 10 * span):
                own.add(other)
    return own


def marked_across(start, own, span):
    """Whether any of these marks has one on the other side, by its place or its name. Only that can say that the other side does something else."""
    def twin(name, other):
        return name[-2:] in (" L", " R") and other == name[:-1] + "LR"[name[-1] == "L"]
    return any(twin(name, other) or gap(start[other], start[name] * FLIP).min() < SAME * span for name in own for other in start)


def off(places, part):
    """How far off a part these places are at most."""
    return np.linalg.norm(nearest_face(places, part.points[part.faces])[0] - places, axis=1).max()


def lies_on(places, parts):
    """The number of the part that these places lie on, and how far off it they are at most."""
    away = [np.linalg.norm(np.maximum(np.maximum(part.points.min(0) - places, places - part.points.max(0)), 0), axis=1).max() for part in parts]
    best, least = 0, np.inf
    for n in np.argsort(away):
        if away[n] >= least:
            break
        if (far := off(places, parts[n])) < least:
            best, least = int(n), far
    return best, least


def moving(one, parts, alike, span):
    """A feature on each part that it moves, by the number of the part, how far off its part it lies at most, and whether it is only on one side of a model
    whose sides are mirror images. Else it moves on both sides there: they are two halves of one part, or two parts, such as a left and a right ear."""
    if not alike:
        number, far = lies_on(one.places, parts)
        return {number: Moving(one.places, one.by, one.places, one.held, one.reach, 1)}, far, False
    close, turn = TWIN / 10 * span, np.where(one.places[:, :1] < 0, FLIP, 1)
    places, by = one.places * turn, one.by * turn  # all on one side
    marked = [side for side in (1, -1) if (side * one.places[:, 0] > close).any()] or [1]
    on = {side: lies_on(places * (side, 1, 1), parts) for side in marked}  # the number of the part, and how far off it is
    number, far = max(on.values(), key=lambda found: found[1])
    if len(on) == 1:
        across = places * (-marked[0], 1, 1)
        box = [np.stack([part.points.min(0), part.points.max(0)]) for part in parts]
        image = np.sort(box[number] * FLIP, 0)
        twins = [n for n in range(len(parts)) if n != number and np.abs(box[n] - image).max() < IMAGE * np.ptp(image, 0).max()]
        if off(across, parts[number]) <= far + close:
            on[-marked[0]] = number, far
        elif twins and (there := lies_on(across, [parts[n] for n in twins]))[1] <= far + close:
            on[-marked[0]] = twins[there[0]], there[1]
    if len({n for n, _ in on.values()}) < len(on):
        return {number: Moving(one.places, one.by, np.concatenate([one.places, one.places * FLIP]), one.held, one.reach, 1)}, far, False
    return {n: Moving(places * (side, 1, 1), by * (side, 1, 1), places * (side, 1, 1), one.held, one.reach, turn * (side, 1, 1)) for side, (n, _) in on.items()}, far, len(on) == 1


def together(some):
    """Features of one part in groups that are near enough to pull at the same clay. Each of these is bent in one go, or their movements would add up."""
    groups = []
    for one in some:
        near = [group for group in groups if any(gap(one.core, other.core).min() < max(one.reach, other.reach) for other in group)]
        groups = [group for group in groups if group not in near] + [sum(near, []) + [one]]
    return groups


def followed(part, some, alike):
    """How far each point of a part moves with features that lie close together. Zero from a little beyond their reach on, along the surface, so clay just
    across an opening or on the other side of a thin wall counts as far as it is to walk there."""
    (points, faces), moved = part.places, np.zeros_like(part.points)
    corners, far, close = points[faces], np.full(len(points), np.inf), []  # how many times the reach away each point is
    for one in some:
        # Any triangle that comes near counts, as large ones can have all their corners far away.
        rows = faces[((corners.max(1) > one.core.min(0) - 2 * one.reach) & (corners.min(1) < one.core.max(0) + 2 * one.reach)).all(1) & part.whole]
        used, number = np.unique(rows, return_inverse=True)
        close.append(used)
        if len(used):
            far[used] = np.minimum(far[used], Clay(points[used], number.reshape(-1, 3)).reach(one.core, FADE * one.reach)[0] / one.reach)
    # The clay at the edge of that stays, wherever it lies close by. Then the way there is even, without a crease between two features.
    at, wanted, loose = [], [], []
    for one, used in zip(some, close):
        still = points[used][far[used] >= 1]
        still = still[np.concatenate([gap(few, one.core).min(1) for few in np.array_split(still, len(still) // 100_000 + 1)]) < 2 * one.reach] if len(still) else still
        still = still * (np.sign(still[:, :1]) * (1, 0, 0) + (0, 1, 1)) if alike else still
        still = still[np.unique(np.floor(still / (CELL * one.reach)).astype(int), axis=0, return_index=True)[1]]
        at += [one.places, still, one.held]
        wanted += [one.by, np.zeros((len(still) + len(one.held), 3))]
        loose.append(np.r_[np.full(len(one.places), FIRM), np.full(len(still) + len(one.held), STILL)] * one.reach)
    at, wide = np.concatenate(at), max(one.reach for one in some)
    warp = Warp(np.repeat(at, 3, 0), np.tile(np.eye(3), (len(at), 1)), np.concatenate(wanted).ravel(), np.repeat(np.concatenate(loose), 3),
                np.zeros((3 * len(at), 1)), np.ones(1), [(4 * wide, 0.4 * wide), (wide, 0.04 * wide)], 0 if alike else None)
    warp.even = alike
    mine = np.full(len(part.points), np.inf)
    mine[part.faces.ravel()] = far[faces.ravel()]
    go = np.flatnonzero(mine < FADE)
    t = np.clip((FADE - mine[go]) / (FADE - 1), 0, 1)
    moved[go] = warp.bend(part.points[go])[0] * (t * t * (3 - 2 * t))[:, None] if len(go) else 0
    return moved


def came_along(part, new, one):
    """How much of its way a feature really went with the clay under it, from 0 to 1, and how long the triangles are there. Large ones have no corner close
    enough to go along."""
    faces = part.faces[part.whole]
    places, rows = nearest_face(one.places, part.points[faces])
    corners = part.points[faces[rows]]
    away = corners - places[:, None]
    share = np.linalg.norm(np.cross(np.roll(away, -1, 1), np.roll(away, -2, 1)), axis=2)
    went = ((share / share.sum(1, keepdims=True))[:, :, None] * (new - part.points)[faces[rows]]).sum(1)
    return (went * one.by).sum() / max((one.by ** 2).sum(), 1e-300), np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max()
