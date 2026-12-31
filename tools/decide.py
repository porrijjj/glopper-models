"""Decide the validations that are plain facts of the files. Glopper runs this with glopper validate and reads answer.json.

python decide.py QUESTION.json
"""
import hold_back  # noqa: F401, before NumPy

import json
import sys
from functools import cache
from pathlib import Path

import numpy as np

from compared import outline_compared
from file_summary import file_summary, looks
from model import File, Unreadable, bounds, listed, many
from picture import save_sheet
from rig import doubts, left_behind
from surface import surface

NEAR = 2e-5   # of the model's size. Saving a file again moves a point less than this
TURNED = 0.99  # how much two stored normals have to agree, about 8 degrees
TRIED = 3      # straight moves of the whole to try, those that most pieces agree on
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


def lacking(rows, among, near):
    """Which of these points are not among the others: none is as near with its normal turned the same way."""
    corner = np.minimum(rows[:, :3].min(0), among[:, :3].min(0)) - 2 * near
    span = ((np.maximum(rows[:, :3].max(0), among[:, :3].max(0)) - corner) / near).astype(np.int64) + 3

    def number(cells):
        return (cells[:, 0] * span[1] + cells[:, 1]) * span[2] + cells[:, 2]
    keys = number(((among[:, :3] - corner) / near).astype(np.int64))
    order = np.argsort(keys, kind="stable")
    keys, among, left = keys[order], among[order], np.arange(len(rows))
    middle = np.floor((rows[:, :3] - corner) / near - 0.5).astype(np.int64)
    for step in np.ndindex(2, 2, 2):  # the eight cells around a point hold all that is within half a cell
        own = number(middle[left] + step)
        at, end, some = np.searchsorted(keys, own), np.searchsorted(keys, own, "right"), np.arange(len(left))
        found = np.zeros(len(left), bool)
        while len(some := some[at[some] < end[some]]):
            other, mine = among[at[some]], rows[left[some]]
            plain = ~(other[:, 3:].any(1) & mine[:, 3:].any(1))
            fits = plain | ((other[:, 3:] * mine[:, 3:]).sum(1) > TURNED)
            found[some[fits]] = True
            at[some] += 1
            some = some[~fits]
        left = left[~found]
    return left


def differs(one, other, move=(0, 0, 0)):
    """What of one file, moved this far, is not in the other, in words, or nothing: a point in its place, or else the way it is shaded there."""
    rows, among = stored(one) + [*move, 0, 0, 0], stored(other)
    near = NEAR * np.ptp(np.r_[ends(one) + move, ends(other)], 0).max()
    lost = lacking(rows, among, near)
    if not len(lost):
        return []
    places = lacking(rows * [1, 1, 1, 0, 0, 0], among, near)
    lost, what = (places, "has no point where") if len(places) else (lost, "is shaded differently where")
    return [f"{other.path.name} {what} {one.path.name} has {len(lost):,} of its {many(len(rows), 'point')}, the first near {spot(rows[lost[0], :3])}."]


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


def moves(parts, whole, near):
    """The straight moves that bring pieces of the parts onto pieces of the same size in the whole, those that the most pieces agree on first. Each is what one
    piece moved by, the middle one of those that agree, so that it is exact however small it is, and not that of a piece that changed a little beside them."""
    def boxes(files):
        return np.array([[rows[:, :3].min(0), rows[:, :3].max(0)] for file in files for rows in pieces(file)])
    own, there = boxes(parts), boxes([whole])
    fits = np.abs(np.ptp(own, 1)[:, None] - np.ptp(there, 1)[None]).max(2) < 2 * near
    found = np.r_[(there[None, :, 0] - own[:, None, 0])[fits], [there[:, 0].min(0) - own[:, 0].min(0)]]  # the last one for a whole that is one piece
    alike, votes = np.unique(np.round(found / (8 * near)), axis=0, return_inverse=True, return_counts=True)[1:]
    some = [found[alike.ravel() == n] for n in np.argsort(-votes, kind="stable")[:TRIED]]
    return [one[np.abs(one - np.median(one, 0)).max(1).argmin()] for one in some]


def far(move, near):
    """How far a move goes and which way, in words."""
    return ", ".join(f"{f'{mm:.2g}' if mm < 1 else f'{mm:,.1f}'.removesuffix('.0')} mm {ways[int(along < 0)]}" for along, ways in zip(move, WAYS) if (mm := abs(along) * 1000) > near * 1000)


def shift(parts, whole, near):
    """The straight move after which the whole holds the most of these files, and what is still wrong then, one text for each file it does not hold."""
    tried = []
    for move in [*moves(parts, whole, near), np.zeros(3)]:
        tried.append((move, [text for part in parts for text in differs(part, whole, move)]))
        if not tried[-1][1]:
            break
    return min(tried, key=lambda one: (len(one[1]), one[0].any()))


def left_alone(asked, whole, parts, move, near):
    """The pieces of the whole without a part file at this stage that did not move along with these parts, in words. Such a piece has to be where an earlier
    part file or an approved whole has it, moved as far as the parts. That whole can itself have been moved away from its part files."""
    steps = [step for step in asked["below"] if step["stage"] not in (asked["stage"], "reference") and any(one.get("path", "").lower().endswith((".glb", ".gltf")) for one in step["files"])]
    own = {}
    for step in steps:
        if "part" in step:
            own.setdefault(step["stage"], []).extend(models(step))
    files = [*parts, *(file for some in own.values() for file in some)]
    rows, titles = stored(whole), np.repeat([part.title for part in whole.parts for _ in part.surfaces], [len(piece) for piece in pieces(whole)])
    alone, before = np.arange(len(rows)), [(file, move) for file in files]  # each file, and how far the parts moved since it was approved

    def without(alone, file, far):
        return alone[lacking(rows[alone], stored(file) + [*far, 0, 0, 0], near)] if len(alone) else alone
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
            stayed = [title for title in dict.fromkeys(titles[alone]) if 2 * (titles[left] == title).sum() < (titles[alone] == title).sum()]
            if stayed:
                wrong.append(f"{listed(stayed)} stayed where {'it was' if len(stayed) == 1 else 'they were'} while the rest moved {words}.")
                alone = alone[~np.isin(titles[alone], stayed)]
    if len(alone) and far(move, near):
        some = list(dict.fromkeys(titles[alone]))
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
    return differs(before, file) or differs(file, before)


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
    Path("answer.json").write_text(json.dumps(answer, ensure_ascii=False), "utf-8")
