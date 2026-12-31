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


def features(start, gone, own, alike, span):
    """The marks named in `own` as features, from where all marks start and how far a fit of the whole model moves them. Such a fit moves what is around a
    feature too. That stays now, so its part in the movement is taken off again. With `alike`, the sides are mirror images."""
    flips = (1, FLIP) if alike else (1,)
    at = {(name, n): start[name] * flip for name in start for n, flip in enumerate(flips)}
    go = {(name, n): gone[name] * flip for name in start for n, flip in enumerate(flips)}
    size, groups = {key: np.linalg.norm(np.ptp(at[key], 0)) for key in at}, []
    for key in (key for key in at if key[0] in own):
        near = [group for group in groups if any(gap(at[key], at[other]).min() < max(size[key], size[other]) for other in group)]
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


def lies_on(places, parts):
    """The number of the part that these places lie on, and how far off it they are at most."""
    away = [np.linalg.norm(np.maximum(np.maximum(part.points.min(0) - places, places - part.points.max(0)), 0), axis=1).max() for part in parts]
    best, least = 0, np.inf
    for n in np.argsort(away):
        if away[n] >= least:
            break
        far = np.linalg.norm(nearest_face(places, parts[n].points[parts[n].faces])[0] - places, axis=1).max()
        if far < least:
            best, least = int(n), far
    return best, least


def followed(part, one, alike):
    """How far each point of a part moves with one of its features. Zero from a little beyond its reach on, along the surface, so clay just across an
    opening or on the other side of a thin wall counts as far as it is to walk there."""
    (points, faces), moved = part.places, np.zeros_like(part.points)
    core = np.concatenate([one.places, one.places * FLIP]) if alike else one.places
    near = ((points > core.min(0) - 2 * one.reach) & (points < core.max(0) + 2 * one.reach)).all(1)
    rows = faces[near[faces].all(1) & part.whole]
    used = np.unique(rows)
    number, far = np.zeros(len(points), int), np.full(len(points), np.inf)
    number[used] = np.arange(len(used))
    far[used] = Clay(points[used], number[rows]).reach(core, FADE * one.reach)[0]
    # The clay at the edge of that stays, wherever it lies close by. Then the way there is even, without a crease between two features.
    still = points[used][far[used] >= one.reach]
    still = still[np.concatenate([gap(some, core).min(1) for some in np.array_split(still, len(still) // 100_000 + 1)]) < 2 * one.reach] if len(still) else still
    still = still * (np.sign(still[:, :1]) * (1, 0, 0) + (0, 1, 1)) if alike else still
    still = still[np.unique(np.floor(still / (CELL * one.reach)).astype(int), axis=0, return_index=True)[1]]
    at = np.concatenate([one.places, still, one.held])
    off = np.r_[np.full(len(one.places), FIRM), np.full(len(still) + len(one.held), STILL)] * one.reach
    warp = Warp(np.repeat(at, 3, 0), np.tile(np.eye(3), (len(at), 1)), np.concatenate([one.by, np.zeros((len(at) - len(one.by), 3))]).ravel(), np.repeat(off, 3),
                np.zeros((3 * len(at), 1)), np.ones(1), [(4 * one.reach, 0.4 * one.reach), (one.reach, 0.04 * one.reach)], 0 if alike else None)
    warp.even = alike
    mine = np.full(len(part.points), np.inf)
    mine[part.faces.ravel()] = far[faces.ravel()]
    go = np.flatnonzero(mine < FADE * one.reach)
    t = np.clip((FADE - mine[go] / one.reach) / (FADE - 1), 0, 1)
    moved[go] = warp.bend(part.points[go])[0] * (t * t * (3 - 2 * t))[:, None]
    return moved
