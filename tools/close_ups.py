"""Which marks to look at up close before the clay is moved: those that miss most, and those whose clay changed most since they were placed."""
import re

import numpy as np

MISSED, CHANGED = 3, 2       # how many marks of one picture are shown
APART = 0.06                 # of the span of the marks: closer together than this, two marks are seen in one close-up
CLOSE, FAR = 0.1, 0.22       # of the span: how tall a close-up is
AROUND, ENOUGH = 0.05, 12    # of the span: the clay around a mark that is compared, and the fewest points that say something
LEAST = 0.002                # of the span: a smaller change of form is none
OTHER = {"l": "r", "r": "l", "left": "right", "right": "left"}


def mirrored(name, other):
    """Whether one name is the other as a mirror shows it, such as "ear lobe L" and "ear lobe R". Every side in it turns around: the left corner of the left
    eye is seen as the right corner of the right eye, and never as the right corner of the same eye."""
    one, two = (re.findall(r"[^\W_]+", each.casefold()) for each in (name, other))
    return one != two and [OTHER.get(word, word) for word in one] == two


def twins(one, other, places, span):
    """Whether two marks are the left and the right of one feature: by their names if they are on both sides of the model, or by where they are."""
    if mirrored(one, other) and places[one][0] * places[other][0] <= 0:
        return True
    return abs(places[one][0]) > AROUND * span and np.linalg.norm(places[one] * (-1, 1, 1) - places[other]) < AROUND * span


def reshaped(place, then, now, span):
    """How much the form around a place changed between two versions of a part, in meters. Moving, turning and stretching it as a whole is no change."""
    far = np.linalg.norm(then.points - place, axis=1)
    if len(far) < ENOUGH:
        return 0
    reach = max(AROUND * span, 1.01 * np.partition(far, ENOUGH - 1)[ENOUGH - 1])
    some = far < reach
    if not some.any():
        return 0
    share = 1 - (far[some] / reach) ** 2
    old, new = np.c_[then.points[some] - place, np.ones(some.sum())], now.points[some] - now.points[some].mean(0)
    left = new - old @ np.linalg.lstsq(old * share[:, None], new * share[:, None], rcond=None)[0]
    return np.sqrt((share ** 2 * (left ** 2).sum(1)).sum() / (share ** 2).sum())


def chosen(marks, places, missed, trail):
    """The marks to show: up to three that miss most, then up to two whose clay changed most. The left and the right of one feature count once, and so do marks
    close together. `marks` has the pixels of each in the picture and on the clay, `missed` the names, the worst first, and `trail` where each
    one that followed was, with its part as it was and as it is now."""
    want = {name: spots[0] for name, spots in marks.items()}
    span, long = (np.linalg.norm(np.ptp(list(some.values()), 0)) for some in (want, places))
    picked = []

    def pick(names, most):
        few = []
        for name in names:
            if len(few) < most and not any(np.linalg.norm(want[name] - want[one]) < APART * span or twins(name, one, places, long) for one in picked):
                few.append(name)
                picked.append(name)
        return few
    first = pick(missed, MISSED)
    changed = {name: reshaped(*trail[name], long) for name in want if name in trail}
    return first, pick(sorted((name for name in changed if changed[name] > LEAST * long), key=lambda name: -changed[name]), CHANGED)


def area(name, marks):
    """The square to show around a mark, with its place on the clay: smaller where other marks are close, larger where the clay is far off."""
    want = np.array([spots[0] for spots in marks.values()])
    span, spots = np.linalg.norm(np.ptp(want, 0)), np.asarray(marks[name])
    near = np.median(np.sort(np.linalg.norm(want - spots[0], axis=1))[1:4])
    half = max(np.clip(3 * near, CLOSE * span, FAR * span), 2.5 * np.linalg.norm(spots[0] - spots[1])) / 2
    return (*(spots.mean(0) - half), *(spots.mean(0) + half))
