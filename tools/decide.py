"""Decide the validations that are plain facts of the files. Glopper runs this with glopper validate and reads answer.json.

python decide.py QUESTION.json
"""
import hold_back  # noqa: F401, before NumPy

import json
import sys
from functools import cache, lru_cache
from pathlib import Path

import numpy as np

from compared import outline_compared
from file_summary import file_summary, looks
from model import File, Unreadable, bounds, listed, many
from picture import save_sheet, write_file
from rig import doubts, left_behind
from surface import surface

NEAR = 2e-5   # of the model's size. Saving a file again moves a point less than this
TURNED = 0.99  # how much two stored normals have to agree, about 8 degrees
TRIED = 3      # straight moves of the whole to try, those after which it holds the most files
SAMPLE = 16    # points of a file that say where in the whole it can be
WAYS = ("to its left", "to its right"), ("up", "down"), ("forward", "back")  # along X, Y and Z, and against them


def spot(place):
    return "X {:.3f}, Y {:.3f}, Z {:.3f}".format(*place + 0.0)


@cache
def pieces(file):
    """Every point the file stores, in place, with its normal, or zeros where it has none: a list with one array for each surface."""
    posed = [file.posed(part.node, one)[:2] for part in file.parts for one, _ in part.surfaces]
    return [np.c_[p, np.zeros_like(p) if n is None else n] for p, n in posed]


def stored(file):
    return np.concatenate(pieces(file))


@cache
def ends(file):
    return np.array(bounds(file.parts))


class Points:
    """All that a file stores, sorted so that it is quick to ask what is in it."""

    def __init__(self, among, near):
        self.near, self.corner = near, among[:, :3].min(0) - 2 * near
        self.span = ((among[:, :3].max(0) - self.corner) / near).astype(np.int64) + 3
        keys = self.number(((among[:, :3] - self.corner) / near).astype(np.int64))
        order = np.argsort(keys, kind="stable")
        self.keys, self.among = keys[order], among[order]

    def number(self, cells):
        return (cells[:, 0] * self.span[1] + cells[:, 1]) * self.span[2] + cells[:, 2]

    def lack(self, rows):
        """Which of these points are not among them: none is as near with its normal turned the same way."""
        middle = np.floor((rows[:, :3] - self.corner) / self.near - 0.5)
        beside = ~((middle >= 0) & (middle < self.span - 1)).all(1)
        left, middle = np.flatnonzero(~beside), np.where(beside[:, None], 0, middle).astype(np.int64)
        for step in np.ndindex(2, 2, 2):  # the eight cells around a point hold all that is within half a cell
            own = self.number(middle[left] + step)
            at, end, some = np.searchsorted(self.keys, own), np.searchsorted(self.keys, own, "right"), np.arange(len(left))
            found = np.zeros(len(left), bool)
            while len(some := some[at[some] < end[some]]):
                other, mine = self.among[at[some]], rows[left[some]]
                plain = ~(other[:, 3:].any(1) & mine[:, 3:].any(1))
                fits = plain | ((other[:, 3:] * mine[:, 3:]).sum(1) > TURNED)
                found[some[fits]] = True
                at[some] += 1
                some = some[~fits]
            left = left[~found]
        return np.sort(np.r_[left, np.flatnonzero(beside)])


@lru_cache(4)
def points(file, near):
    return Points(stored(file), near)


def missing(one, other, move=(0, 0, 0)):
    """Which share of one file, moved this far, is not in the other, and that in words: a point in its place, or else the way it is shaded there."""
    rows, held = stored(one) + [*move, 0, 0, 0], points(other, NEAR * np.ptp(np.r_[ends(one), ends(other)], 0).max())
    lost = held.lack(rows)
    if not len(lost):
        return 0, []
    places = held.lack(rows * [1, 1, 1, 0, 0, 0])
    lost, what = (places, "has no point where") if len(places) else (lost, "is shaded differently where")
    return len(lost) / len(rows), [f"{other.path.name} {what} {one.path.name} has {len(lost):,} of its {many(len(rows), 'point')}, the first near {spot(rows[lost[0], :3])}."]


def models(step):
    """The model files of a step. Only LODs can have more than one."""
    found = [File(one["path"]) for one in step["files"] if one.get("path", "").lower().endswith((".glb", ".gltf"))]
    if not found:
        raise Unreadable("Attach a GLB model first: there is no GLB file to check.")
    return found


def earlier(asked, *stages):
    """The model of the whole asset at the first of these stages that has any."""
    for stage in stages:
        for step in asked.get("below", ()):
            if step["stage"] == stage and "part" not in step and step["files"]:
                return models(step)[0]
    raise Unreadable(f"There is no approved model from {' or '.join(stages)} to compare with.")


def closed_surface(asked):
    wrong, shapes, pictures = [], 0, []
    for file in models(asked):
        sound = len(wrong)
        for part in file.parts:
            found, shape = surface(part)
            shapes += len(np.unique(shape))
            wrong += [f"{part.title}: {len(places):,} × {what}, the first near {spot(places[0].reshape(-1, 3).mean(0))}." for what, places in found.items() if len(places)]
        if len(wrong) > sound:
            pictures.append(f"{file.path.stem}-faults.png")
            save_sheet(file_summary(None, file.parts)[0], Path(pictures[-1]))
    if wrong:
        return {"outcome": "fail", "finding": " ".join(wrong), "evidence": pictures}
    return {"outcome": "pass", "finding": f"{many(shapes, 'closed shape')}, each inspected alone."}


def plain_clay(asked):
    wrong = looks([part for file in models(asked) for part in file.parts])[0]
    return {"outcome": "fail", "finding": f"{listed(wrong, 20)}."} if wrong else {"outcome": "pass", "finding": "One neutral, opaque clay."}


def sample(file):
    """A few points of a file, the first and the one farthest from it before the rest."""
    rows = stored(file)[:, :3]
    return rows[[0, np.abs(rows - rows[0]).max(1).argmax(), *np.linspace(0, len(rows) - 1, SAMPLE).astype(int)]]


def moves(parts, whole, near):
    """The straight moves that bring the most of these files onto points of the whole, whatever pieces it is stored in. A file has a say only where all of its
    sample fits, so one that changed has none, and each has the same say, however many pieces are in it."""
    held, found = points(whole, near), np.zeros((0, 3))

    def fit(some, moves):
        """Which of these moves bring all of the sample onto points of the whole."""
        rows = (some[None] + moves[:, None]).reshape(-1, 3)
        lost = held.lack(np.c_[rows, 0 * rows])
        return np.bincount(lost // len(some), minlength=len(moves)) == 0
    samples = [sample(part) for part in parts]
    for some in samples:
        if len(found) and fit(some, found).any():
            continue
        there = held.among[:, :3]
        for one in some[1:]:  # each leaves fewer places where the first point can be
            rows = there + one - some[0]
            there = np.delete(there, held.lack(np.c_[rows, 0 * rows]), 0)
        found = np.r_[found, there - some[0]]
    if not len(found):
        return []
    votes = np.sum([fit(some, found) for some in samples], 0)
    first = np.lexsort((np.abs(found).max(1), -votes))
    alike = np.unique(np.round(found[first] / near), axis=0, return_index=True)[1]

    def exact(move):
        """On clay whose points lie closer than `near`, other moves fit as well. What most of the sample moved by to the nearest point is the one."""
        rows = np.concatenate([some for some in samples if fit(some, move[None])[0]][:4])
        return np.median([held.among[np.abs(held.among[:, :3] - one - move).max(1).argmin(), :3] - one for one in rows], 0)
    return [exact(move) for move in found[first[np.sort(alike)[:TRIED]]]]


def titles(file):
    """What each point that the file stores is called."""
    return np.repeat([part.title for part in file.parts for _ in part.surfaces], [len(piece) for piece in pieces(file)])


def far(move, near):
    """How far a move goes and which way, in words."""
    return ", ".join(f"{f'{mm:.2g}' if mm < 1 else f'{mm:,.1f}'.removesuffix('.0')} mm {ways[int(along < 0)]}" for along, ways in zip(move, WAYS) if (mm := abs(along) * 1000) > near * 1000)


def shift(parts, whole, near):
    """The straight move after which the whole holds the most of these files, and what is still wrong then, one text for each file it does not hold."""
    tried = []
    for move in [*moves(parts, whole, near), np.zeros(3)]:
        lost, said = zip(*(missing(part, whole, move) for part in parts))
        tried.append((sum(share > 0.5 for share in lost), move, sum(said, [])))
        if not tried[-1][2]:
            break
    return min(tried, key=lambda one: (len(one[2]), one[0], one[1].any()))[1:]  # where each has some fault, files that are mostly there still tell the move


def left_alone(asked, whole, parts, move, near):
    """The pieces of the whole without a part file at this stage that did not move along with these parts, in words. Such a piece has to be where an earlier
    part file or an approved whole has it, moved as far as the parts. That whole can itself have been moved away from its part files."""
    steps = [step for step in asked["below"] if step["stage"] not in (asked["stage"], "reference") and any(one.get("path", "").lower().endswith((".glb", ".gltf")) for one in step["files"])]
    own = {}
    for step in steps:
        if "part" in step:
            own.setdefault(step["stage"], []).extend(models(step))
    files = [*parts, *(file for some in own.values() for file in some)]
    rows, called = stored(whole), titles(whole)
    alone, before = np.arange(len(rows)), [(file, move) for file in files]  # each file, and how far the parts moved since it was approved

    def without(alone, file, far):
        return alone[points(file, near).lack(rows[alone] - [*far, 0, 0, 0])] if len(alone) else alone
    for file in files:
        alone = without(alone, file, move)
    for step in steps if len(alone) else ():
        if "part" not in step:
            file = models(step)[0]
            was, wrong = shift(parts, file, near)
            if len(wrong) < len(parts):  # a part that is still the same says how that whole lies to these parts
                ways = [was]
            else:  # else they were made from its part files, or taken out of the whole itself
                ways = [shift(own[step["stage"]], file, near)[0], np.zeros(3)] if step["stage"] in own else []
            alone = min((without(alone, file, move - was) for was in ways or [np.zeros(3)]), key=len)
            before += [(file, move - was) for was in ways]
    wrong = []
    for file, moved in before if len(alone) else ():
        if words := far(moved, near):
            left = without(alone, file, np.zeros(3))
            stayed = [title for title in dict.fromkeys(called[alone]) if 2 * (called[left] == title).sum() < (called[alone] == title).sum()]
            if stayed:
                there = alone[np.isin(called[alone], stayed)]
                own, lost = titles(file), Points(rows[there], near).lack(stored(file))  # in a whole that is one mesh, only the approved file has names
                names = [title for title in dict.fromkeys(own) if 2 * (own[lost] == title).sum() < (own == title).sum()] or stayed
                wrong.append(f"{listed(names)} stayed where {'it was' if len(names) == 1 else 'they were'} while the rest moved {words}.")
                alone = alone[~np.isin(called[alone], stayed)]
    if len(alone) and far(move, near):
        some = list(dict.fromkeys(called[alone]))
        wrong.append(f"{listed(some)} {'has' if len(some) == 1 else 'have'} {many(len(alone), 'point')} not in any approved file (first near {spot(rows[alone[0], :3])}), so the check cannot confirm they moved with the rest ({far(move, near)}).")
    return wrong


def newest_parts(asked):
    whole, = models(asked)
    parts = [part for step in asked.get("below", ()) if step["stage"] == asked["stage"] and "part" in step for part in models(step)]
    if not parts:
        return {"outcome": "pass", "finding": "No part has a step of its own at this stage, so there is nothing to compare."}
    near = NEAR * np.ptp(ends(whole), 0).max()
    move, wrong = shift(parts, whole, near)
    moved = far(move, near)
    apart = f" The other parts moved together ({moved})." if moved and wrong else ""
    if wrong := wrong or left_alone(asked, whole, parts, move, near):
        return {"outcome": "fail", "finding": f"{' '.join(wrong)}{apart} Join the newest parts again, or extract and attach updated parts if the whole was edited directly."}
    return {"outcome": "pass", "finding": f"The whole holds {many(len(parts), 'part')} just as last approved" + (f" (all shifted together: {moved})." if moved else ".")}


def same_model(file, before):
    """What differs between a file and the approved model, in words, or nothing."""
    return missing(before, file)[1] or missing(file, before)[1]


def holds_the_model(asked):
    (file,), before = models(asked), earlier(asked, "surface")
    joints = {joint for skin in file.json.get("skins", ()) for joint in skin["joints"]}

    def hangs(number):
        while (number := file.holder.get(number)) is not None:
            if number in joints:
                return True
        return False
    roots = [file.json["nodes"][joint].get("name", f"joint {joint}") for joint in sorted(joints) if not hangs(joint)]
    wrong = [*left_behind(file), *doubts(file), *([f"{len(roots)} root bones: {listed(roots)}."] if len(roots) > 1 else []), *same_model(file, before)]
    return {"outcome": "fail" if wrong else "pass", "finding": " ".join(wrong) or f"At rest every point is where {before.path.name} has it. {many(len(joints), 'joint')} under {roots[0]} hold all of them."}


def lighter_levels(asked):
    levels, before = models(asked), earlier(asked, "rig", "surface")
    counts = [sum(len(part.faces) for part in level.parts) for level in levels]
    said = [f"{level.path.name} has {many(count, 'triangle')}" for level, count in zip(levels, counts)]
    wrong = [f"{b}, and {a} before it." for a, b, more, less in zip(said, said[1:], counts, counts[1:]) if less >= more]
    wrong += ["Attach at least one lighter copy: there is only one level."] * (len(levels) == 1)
    wrong += same_model(levels[0], before)
    return {"outcome": "fail" if wrong else "pass", "finding": " ".join(wrong) or f"{', '.join(said)}. The first is the approved model."}


def whole_outline(asked):
    return outline_compared([part for file in models(asked) for part in file.parts], asked)


FACTS = {"closed-surface": closed_surface, "plain-clay": plain_clay, "newest-parts": newest_parts, "skeleton-holds-model": holds_the_model, "levels-get-lighter": lighter_levels,
         "whole-outline-compared": whole_outline}


if __name__ == "__main__":
    question = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    try:
        answer = {"results": [FACTS[question["validation"]](question)]}
    except Unreadable as e:
        raise SystemExit(str(e)) from None
    write_file(Path("answer.json"), json.dumps(answer, ensure_ascii=False).encode())
