"""Bend space as smoothly as marks allow, so places on a model come to lie where pictures show them.

Every mark in a picture says two things about one place: how far it is to the right, and how far down. A line or an outline says one: how far across
it. Nothing says how deep. All of these are rows of one linear system. What no mark says follows from the rest: places near each other move alike, and
on a mirrored model so do both sides. The cameras are in the same system, so a wrong angle is not bent into the clay.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from hold_back import THREADS
from soft_clay import gap

FLIP = np.array([-1.0, 1, 1])
LEAST = 1e-6  # of what usually moves, squared: marks that already fit say no more than this
AT_ONCE = 1_000_000  # pairs of a point and a mark, to limit memory


def alike(far, kernels):
    """How much two places this far apart move together, for (reach, how far such places usually move) summed up, and how fast that falls, divided by the
    distance."""
    total, fall = np.zeros((2, *far.shape))
    for reach, usual in kernels:
        r = 5 ** 0.5 / reach * far
        near = usual ** 2 * np.exp(-r)
        r += 1
        fall -= 5 / 3 / reach ** 2 * near * r
        total += near * (r + (r - 1) ** 2 / 3)
    return total, fall


class Warp:
    """`places`, `ways`, `wanted` and `off` have a row for everything a mark says: this place should move this far along this way, give or take `off`.
    `slope` says how much of that each number of the cameras would explain instead, and `loose` how far those numbers can be from where they start.
    `kernels` go from the widest to the finest. With `uneven`, the model is mirrored, and its sides may differ by this share of what a place moves.
    Set `even` once it is found, and each side moves by the mean of both, so they stay mirror images however little the marks agree.
    `likely` says how well all of this explains the marks, to compare it with other kernels or another share."""

    def __init__(self, places, ways, wanted, off, slope, loose, kernels, uneven=None):
        self.kernels, self.uneven, self.ways, self.even = kernels, uneven, ways, False
        self.at, self.row = np.unique(places, axis=0, return_inverse=True)
        self.row = self.row.ravel()
        pick = np.ix_(self.row, self.row)
        together = sum(total[pick] * (ways @ (ways * flip).T) for (total, _), flip in zip(self.shares(self.at), (1, FLIP)))
        together += (slope * loose ** 2) @ slope.T + np.diag(off ** 2)
        self.inverse = np.linalg.inv(together)
        self.pull = self.inverse @ wanted
        more = max(wanted @ self.pull / len(wanted), LEAST)  # everything moves this many times more than usual, squared
        self.likely = -(len(wanted) * np.log(more) + wanted @ self.pull / more + np.linalg.slogdet(together)[1]) / 2
        self.cameras = loose ** 2 * (slope.T @ self.pull)
        self.push = np.zeros_like(self.at)
        np.add.at(self.push, self.row, ways * self.pull[:, None])

    def shares(self, points):
        """How much each point moves with each mark, and with its copy on the other side. Each comes with how fast that falls."""
        total, fall = alike(gap(points, self.at), self.kernels)
        if self.uneven is None:
            return [(total, fall)]
        own = alike(gap(points, self.at), self.kernels[1:])
        other, far = alike(across := gap(points, self.at * FLIP), self.kernels)
        if not self.even:
            return [(total / 2 + self.uneven * own[0], fall / 2 + self.uneven * own[1]), (other / 2, far / 2)]
        there = alike(across, self.kernels[1:])
        return [((some + self.uneven * mine) / 2 for some, mine in zip(both, few)) for both, few in (((total, fall), own), ((other, far), there))]

    def bend(self, points):
        """How far these points move, and how many times its size a bit of clay at each gets. Zero or less is a fold."""
        def bent(few):
            move, turn = np.zeros_like(few), np.broadcast_to(np.eye(3), (len(few), 3, 3)).copy()
            for (total, fall), flip in zip(self.shares(few), (1, FLIP)):
                at, push = self.at * flip, self.push * flip
                move += total @ push
                turn += (fall @ push)[:, :, None] * few[:, None] - (fall @ (push[:, :, None] * at[:, None]).reshape(-1, 9)).reshape(-1, 3, 3)
            return move, np.linalg.det(turn)
        with ThreadPoolExecutor(THREADS) as pool:
            return [np.concatenate(some) for some in zip(*pool.map(bent, np.array_split(points, len(points) * len(self.at) // AT_ONCE + 1)))]

    def left_out(self, rows):
        """How far off the marks say these rows are when they are not among them, and how odd that is: a place the others know little about can be far
        off without being wrong."""
        far = np.linalg.solve(self.inverse[np.ix_(rows, rows)], self.pull[rows])
        return np.linalg.norm(far), (far @ self.pull[rows] / len(rows)) ** 0.5
