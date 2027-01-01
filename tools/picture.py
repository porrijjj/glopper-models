"""Draw parts as plain clay from any camera, and arrange the pictures on one page.

Yaw 0 looks at the front. Yaw 90 looks at the model's own left side, 180 at its back.
Elevation is how far the camera is raised: 90 looks straight down.
"""
import argparse
import glob
import io
import json
import math
import os
import re
import sys
import warnings
import zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import astuple, dataclass
from functools import lru_cache
from itertools import combinations, pairwise, product
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps
from PIL.PngImagePlugin import PngInfo

from hold_back import THREADS
from model import Unreadable, at_rest, bounds, facing, listed, read, spread, unit
from openness import open_at

PAPER, INK, QUIET, TROUBLE = "#f5f5f3", "#1f2428", "#6b7278", "#d92d20"
CLAY = np.array([186, 180, 172.0])
LIGHT, OTHER_LIGHT = np.array([(-0.45, 0.6, 0.66), (0.45, 0.6, 0.66)])  # over the viewer's left shoulder, and over the right one
INKED = np.array(ImageColor.getrgb(INK))  # the sides of the triangles
LINE, CROWDED = 0.8, 16  # how far a line reaches from a side, and the size of triangle below which lines get fainter, in pixels before shrinking
COLUMN = 800        # pixels, for a line of notes beside others
SMOOTH = 2          # drawn this many times larger, then shrunk
NEAREST = 0.98      # how much of the way to the camera clay can lie and still be seen
AT_ONCE, FACES, ROWS = 50_000, 2_000, 64  # pixels, faces and rows of pixels worked on together. Windows clears new memory for every array over half a megabyte
REACH = 0.1          # how far around a place other clay can darken it, as a share of the picture's longer side
DEEP, LEAST = 0.4, 0.3  # a place that less light than this share reaches gets darker, down to this at the bottom of a deep hole
BESIDE, RIM = 0.6, 0.95  # beside a deep opening, one that less than this reaches, and up to which share it is no lighter than clay that faces the viewer, or the rim would shine
SCREEN, LENS = (1920, 1080), 30  # pixels, and degrees from its top to its bottom: how a player sees a character in a talk, or the closest camera of a game
WIDE, ENOUGH = 1402, 420  # pixels: a row of a sheet, and a picture smaller than this is enlarged by whole pixels
USUAL = [(30, 15), (210, 15)]  # the views where nobody asks for others
OPENING = 0.25       # what counts as deep there
AWAY = 0.04          # how far that goes from what is deep, as a share of the picture's longer side
CREASE, ROUND = 0.6, 0.1  # clay that turns more than this from one pixel to the next has an edge there, and that turns this much within `AWAY` is a rim, in radians
WAYS, STEPS = 6, 6   # how many ways each pixel looks for that clay, and how often along each
# The pixels of a 4 by 4 block in an order that keeps numbers close to each other apart
ORDER = sorted(product(range(4), repeat=2), key=lambda p: (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)[p[0] * 4 + p[1]])
# For letters the built-in font lacks. Each is looked for by name where the system keeps its fonts.
FONTS = ["segoeui.ttf", "YuGothM.ttc", "malgun.ttf", "msyh.ttc", "Nirmala.ttc", "Nirmala.ttf", "LeelawUI.ttf", "seguiemj.ttf",
         "Arial Unicode.ttf", "NotoSansCJK-Regular.ttc", "DejaVuSans.ttf"]
SIDES = {0: "Front", 45: "Front left", 90: "Left", 135: "Back left", 180: "Back", 225: "Back right", 270: "Right", 315: "Front right"}
VIEWS = {"front": (0, 0), "back": (180, 0), "left": (90, 0), "right": (270, 0), "top": (0, 90), "bottom": (0, -90)}


INSIDE = "The camera is inside the model. Use a smaller field of view."


@dataclass(frozen=True)
class Camera:
    yaw: float = 0
    elevation: float = 0
    center: tuple = (0, 0, 0)  # the point in the middle of the picture
    height: float = 1          # meters from the picture's bottom to its top, at that point
    roll: float = 0            # turns the picture clockwise
    fov: float = 0             # top to bottom, in degrees. 0 draws without perspective

    def axes(self):
        """Columns: right, up, and toward the camera."""
        (y, e, r), (Y, E, R) = np.sin(turn := np.radians([self.yaw, self.elevation, self.roll])).tolist(), np.cos(turn).tolist()
        right, up = np.array([Y, 0, -y]), np.array([-y * e, E, -Y * e])
        return np.array([right * R + up * r, up * R - right * r, [y * E, e, Y * E]]).T

    @property
    def away(self):
        """Meters from the point in the middle to the camera. Without perspective, so far that every line to it runs the same way."""
        return self.height / 2 / np.tan(np.radians(self.fov) / 2) if self.fov else 1e9

    def toward(self, places):
        """From these places to the camera, one meter long."""
        return unit(self.axes()[:, 2] * self.away + self.center - places)

    def project(self, points, size, clay=False):
        """Pixels across, pixels down, and closeness, which is larger for nearer points. `clay` can lie behind the camera, where it is not seen, so it
        gets NaN there."""
        q = (points - np.asarray(self.center)) @ self.axes()
        if self.fov:
            if (past := q[:, 2] > NEAREST * self.away).any():
                if not clay:
                    raise Unreadable(INSIDE)
                q[past] = np.nan
        return self.flat(q, size)

    def flat(self, q, size):
        """The same for places given as right, up and toward the camera, from the point in the middle."""
        near = 1 / (1 - q[:, 2] / self.away) if self.fov else np.ones(len(q))
        k = size[1] / self.height
        return np.column_stack([size[0] / 2 + q[:, 0] * near * k, size[1] / 2 - q[:, 1] * near * k, near if self.fov else q[:, 2]])

    def place(self, pixel, closeness, size):
        """The place that `project` puts there."""
        near, deep = (closeness, self.away * (1 - 1 / closeness)) if self.fov else (1, closeness)
        across, up = ((np.asarray(pixel) - np.divide(size, 2)) * (1, -1) * self.height / size[1]).T / near
        return self.center + (self.axes() @ np.stack([across, up, deep])).T

    def ruler(self):
        """What a ruler along the picture's bottom reads, and one up its side: the model's own axis where it runs along one."""
        for name, way in zip(("across", "up"), self.axes().T):
            axis = np.abs(way).argmax()
            yield ("xyz"[axis], np.eye(3)[axis]) if abs(way[axis]) > 1 - 1e-9 else (name, way)

    @property
    def label(self):
        side = {90: "Top", -90: "Bottom"}.get(self.elevation) or SIDES.get(self.yaw % 360, "")
        return f"{side}  {angle(self.yaw, self.elevation)}".strip()


def angle(yaw, elevation):
    return f"{yaw:g}°" + (f", {abs(elevation):g}° {'up' if elevation > 0 else 'down'}" if elevation else "")


def twice_area(a, b, c):
    """Of flat triangles. The sign says which way around their corners go."""
    return (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])


def fragments(xyz, faces, size, back):
    """Yield the pixels each face covers, in batches: face row, pixel, and how close the face is there. Faces seen from behind are put `back` a little.

    Works along each face's own rows, so a long thin face costs no more than the pixels it fills.
    """
    # Most faces of fine clay lie outside the picture, or between two rows or columns of pixels, and cover none. `in_front` cuts those that reach behind the camera.
    use, flat = np.isfinite(xyz[:, 2])[faces].all(1), edge_on(xyz)
    for line in np.ceil(np.clip(np.nan_to_num(xyz[:, :2].T) - 0.5, -1, np.reshape(size, (2, 1)))).astype("i4"):
        a, b, c = line[faces.T]
        use &= (a != b) | (b != c)
    use = np.flatnonzero(use)
    for use in np.split(use, range(FACES, len(use), FACES)):
        corners = xyz[faces[use]]
        double = twice_area(*corners.transpose(1, 0, 2))
        first = np.maximum(np.ceil(corners[..., 1].min(1) - 0.5), 0).astype(int)
        last = np.minimum(np.floor(corners[..., 1].max(1) - 0.5), size[1] - 1).astype(int)
        f, y = spread(np.where(double != 0, np.maximum(last - first + 1, 0), 0))
        y += first[f]
        slope, start = weights(corners, double, f, y)
        # Rounding could leave a pixel right between two faces out of both, so each reaches a billionth of a pixel past its sides.
        b, c = corners[:, [1, 2, 0]], corners[:, [2, 0, 1]]
        hair = 1e-9 * ((np.abs(b - c)[..., 0] + np.abs(b - c)[..., 1]) / np.where(double, np.abs(double), 1)[:, None])[f]
        with np.errstate(divide="ignore", invalid="ignore"):
            edge = -(start + hair) / slope
        low = np.where(slope > 0, edge, np.where((slope == 0) & (start < -hair), np.inf, -np.inf)).max(1)
        high = np.where(slope < 0, edge, np.inf).min(1)
        left = np.ceil(np.clip(low, 0, size[0] + 1) - 0.5).astype(int)
        right = np.floor(np.clip(high, -1, size[0]) - 0.5).astype(int)
        wide = np.maximum(right - left + 1, 0)
        slope, start = (np.einsum("ij,ij->i", v, corners[f, :, 2]) for v in (slope, start))
        start -= behind(corners, flat)[f] * back
        for some in np.split(np.arange(len(f)), np.flatnonzero(np.diff(np.cumsum(wide) // AT_ONCE)) + 1):
            i, x = spread(wide[some])
            i = some[i]
            x += left[i]
            yield use[f[i]], y[i] * size[0] + x, slope[i] * (x + 0.5) + start[i]


def weights(corners, double, f, y):
    """The weight of each corner changes evenly along a row of pixels: slope * x + start. A pixel is inside where all three are positive."""
    b, c = corners[:, [1, 2, 0]], corners[:, [2, 0, 1]]
    slope = ((b - c)[..., 1] / np.where(double, double, 1)[:, None])[f]
    across = ((c - b)[..., 0] / np.where(double, double, 1)[:, None])[f]
    return slope, across * (y[:, None] + 0.5 - b[f, :, 1]) - slope * b[f, :, 0]


def spots_of(parts, camera, size):
    """Where the points of every part fall, NaN for those behind the camera. It can stand between parts, but not inside the clay of one."""
    spots = [camera.project(part.points, size, clay=True) for part in parts]
    for part, xyz in zip(parts, spots):
        if np.isnan(xyz[:, 2]).any():
            corners = part.points[part.faces] - camera.center - camera.axes()[:, 2] * camera.away
            a, b, c = corners.transpose(1, 0, 2)
            x, y, z = np.linalg.norm(corners, axis=2).T
            # How much of the view around the camera each face fills. All of a closed part fills all of it from inside, and none from outside.
            fills = np.arctan2((a * np.cross(b, c)).sum(1), x * y * z + (a * b).sum(1) * z + (b * c).sum(1) * x + (c * a).sum(1) * y).sum() / (2 * np.pi)
            if abs(fills) > 0.5:
                raise Unreadable(INSIDE)
    return spots


def in_front(part, xyz, camera, size):
    """The faces of a part without what reaches behind the camera: where their corners fall, their rows in that, and which face of the part each is a piece
    of. `xyz` has where the part's own points fall, which come first."""
    lost = np.isnan(xyz[:, 2])
    if not lost.any():
        return xyz, part.faces, None
    count, q = lost[part.faces].sum(1), (part.points - camera.center) @ camera.axes()
    # One seen exactly from its edge covers nothing: the camera lies in its plane.
    corners = q[part.faces] - [0, 0, camera.away]
    way = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    flat = np.abs((way * corners[:, 0]).sum(1)) <= 1e-9 * np.linalg.norm(way, axis=1) * np.linalg.norm(corners, axis=2).max(1)
    count[flat & (count > 0)] = 3
    whole = np.flatnonzero(count == 0)
    spots, faces, whose = [xyz], [part.faces[whole]], [whole]
    for some in (1, 2):
        mine = np.flatnonzero(count == some)
        alone = (lost[part.faces[mine]] == (some == 1)).argmax(1)  # the corner with both others on the far side of the cut
        a, b, c = part.faces[mine[:, None], (alone[:, None] + np.arange(3)) % 3].T
        ends = []
        for other in (b, c):
            t = np.clip((NEAREST * camera.away - q[a, 2]) / (q[other, 2] - q[a, 2]), 0, 1)[:, None]
            ends.append(np.arange(len(mine)) + sum(map(len, spots)))
            spots.append(camera.flat(q[a] * (1 - t) + q[other] * t, size))
        faces += [np.stack([ends[0], b, c], 1), np.stack([ends[0], c, ends[1]], 1)] if some == 1 else [np.stack([a, *ends], 1)]
        whose += [mine] * (3 - some)
    return np.concatenate(spots), np.concatenate(faces), np.concatenate(whose)


def seen(parts, camera, size, corner, zoom, shape):
    """What the camera sees at every pixel of an area `zoom` times larger that starts at `corner`: how close it is, -inf where there is nothing, and
    the number of the face, counted through all parts. Also gives where the points of every part fall."""
    near, face, before, spots = np.full(shape[0] * shape[1], -np.inf), np.zeros(shape[0] * shape[1], int), 0, []
    for part, xyz in zip(parts, spots_of(parts, camera, size)):
        xyz, faces, whose = in_front(part, xyz, camera, size)
        xyz[:, :2] = (xyz[:, :2] - corner) * zoom
        spots.append(xyz[:len(part.points)])
        # Along an outline the face turned away is as near as the one in front, which must win.
        for f, pixel, depth in fragments(xyz, faces, shape, 1e-6 * camera.height):
            top = depth >= near[pixel]
            f, pixel, depth = f[top] if whose is None else whose[f[top]], pixel[top], depth[top]
            np.maximum.at(near, pixel, depth)
            top = depth == near[pixel]
            face[pixel[top]] = before + f[top]
        before += len(part.faces)
    return near, face, spots


def edge_on(xyz):
    """How large rounding alone can make a face of this part that is exactly edge-on."""
    return 1e-14 * np.nanmax(np.abs(xyz[:, :2]), initial=0) ** 2


def behind(corners, flat):
    """Which of these faces are seen from behind. `flat` comes from `edge_on`."""
    return twice_area(*corners.transpose(1, 0, 2)) > flat


def reaching_behind(corners, camera, size, crop, x, y):
    """For faces that reach behind the camera, each at one pixel of a `crop`: the weights of its corners there, how many pixels away its sides are, and
    whether it is seen from behind. `corners` are places on the model."""
    left, top, zoom = crop
    q, k = (corners - camera.center) @ camera.axes(), size[1] / camera.height
    w = 1 - q[..., 2] / camera.away  # less than zero behind the camera, where a place in the picture would lie on the wrong side of it
    flat = np.stack([((size[0] / 2 - left) * w + q[..., 0] * k) * zoom, ((size[1] / 2 - top) * w - q[..., 1] * k) * zoom, w], -1)
    slope = np.linalg.inv(flat)
    share = np.einsum("ij,ijk->ik", np.stack([x + 0.5, y + 0.5, np.ones(len(x))], 1), slope)
    return share / share.sum(1, keepdims=True), share / np.linalg.norm(slope[:, :2], axis=1), np.linalg.det(flat) > 0


def draw(parts, camera, size, crop=None, paint=None):
    """The clay on a clear background. Faces seen from behind are red.

    `size` is the whole picture. `crop` draws a piece of it larger: where the piece starts in the whole picture (left and top),
    how many times larger, and the width and height of the finished picture, after zooming. `paint` has a color for every part.
    """
    return draw_each(parts, camera, size, [(LIGHT, None)], crop, paint)[0]


def draw_each(parts, camera, size, looks, crop=None, paint=None, triangles=False, hollows=True):
    """The same picture in several looks: a light, and nothing or a `wear` that lays other colors over the clay. From places on the clay and the
    way it faces there, `wear` gives a color for each and how much of it shows. `triangles` draws the sides of every face. `hollows` darkens what the clay around it covers."""
    left, top, zoom, w, h = crop or (0, 0, 1, *size)
    shows = seen_in((round(w), round(h)), (left, top, zoom), camera, size, parts)
    w, h, zoom = round(w * SMOOTH), round(h * SMOOTH), zoom * SMOOTH
    near, face, spots = seen(parts, camera, size, (left, top), zoom, (w, h))
    hit, axes, before = np.flatnonzero(near > -np.inf), camera.axes(), 0
    (row, column), face = np.divmod(hit, w), face[hit]
    normal, flat, places, tint = np.ones((4, len(hit), 3))
    back, line = np.zeros(len(hit), bool), np.zeros((len(hit), 1))
    for number, part in enumerate(parts):
        every, thin = np.flatnonzero((face >= before) & (face < before + len(part.faces))), edge_on(spots[number])
        for mine in np.split(every, range(FACES, len(every), FACES)):
            rows = face[mine] - before
            corners = spots[number][part.faces[rows]]
            double, longest = twice_area(*corners.transpose(1, 0, 2)), np.hypot(*(corners - corners[:, [1, 2, 0]])[..., :2].transpose(2, 0, 1)).max(1)
            slope, start = weights(corners, double, slice(None), row[mine])
            weight = slope * (column[mine] + 0.5)[:, None] + start
            away, reach = behind(corners, thin), np.flatnonzero(np.isnan(corners[..., 2]).any(1))
            if len(reach):
                weight[reach], apart, away[reach] = reaching_behind(part.points[part.faces[rows[reach]]], camera, size, (left, top, zoom), column[mine[reach]], row[mine[reach]])
                double[reach] = 1e18  # large, as near as it is
            fine = away & part.fine_behind[rows]
            back[mine], side = away & ~fine, np.where(fine, -1, 1)[:, None]  # seen from behind, a two-sided face is lit like its front
            normal[mine] = unit(np.einsum("ij,ijk->ik", weight, part.shading[rows])) * side
            # A sliver thinner than a pixel can face anywhere without a bump to see, so it counts as facing the way it is shaded.
            sliver = np.abs(double) < SMOOTH * longest
            flat[mine] = np.where(sliver[:, None], normal[mine], unit(facing(part.points, part.faces[rows])) * side)
            if any(wear for _, wear in looks):
                places[mine] = np.einsum("ij,ijk->ik", weight, part.points[part.faces[rows]])
            if triangles:  # how many pixels away the nearest side is
                sides = np.hypot(*(corners[:, [1, 2, 0]] - corners[:, [2, 0, 1]])[..., :2].transpose(2, 0, 1))
                off = weight * np.abs(double)[:, None] / np.maximum(sides, 1e-9)
                if len(reach):
                    off[reach] = apart
                off = off.min(1)
                line[mine, 0] = np.clip(LINE + 0.5 - off, 0, 1) * np.clip(np.sqrt(np.abs(double)) / CROWDED, 0.25, 1)
            if paint:
                tint[mine] = np.divide(ImageColor.getrgb(paint[number]), CLAY)
        before += len(part.faces)
    depth = (np.log(near[hit]) if camera.fov else near[hit]) * pixels_deep(camera, size, zoom / SMOOTH)
    light_in = 1
    if hollows:
        one = np.flatnonzero((row % SMOOTH == 0) & (column % SMOOTH == 0))
        spot = camera.place(np.stack([column[one] + 0.5, row[one] + 0.5], 1) / zoom + (left, top), near[hit[one]], size)
        level = np.median(near[hit[one]]) if len(one) else 0  # as deep as most of what is seen: the middle of the frame can lie anywhere before or behind it
        middle = camera.place(np.add((left, top), np.divide((w, h), 2 * zoom)), level, size)
        light = open_at(parts, middle, max(w, h) / zoom * camera.height / size[1] / (level if camera.fov else 1), row[one] // SMOOTH, column[one] // SMOOTH, spot, flat[one], RIM) if len(one) else 1
        light_in = (1 - covered_at(row, column, depth, flat @ axes, (h, w), one, light)[:, None]) ** 2
    pictures = []
    for light, wear in looks:
        over, much = wear(places, normal) if wear else (0, 0)
        clay = np.where(back[:, None], (217, 45, 32), np.minimum(shade(normal @ axes, light) * tint, 255) * light_in * (1 - much) + over * much)
        if triangles:  # paler, so the lines also show where it is dark
            clay = (0.65 * clay + 0.35 * 255) * (1 - line) + INKED * line
        color = np.zeros((w * h, 4), "u1")
        color[hit, :3] = clay.round()
        color[hit, 3] = 255
        picture = Image.fromarray(color.reshape(h, w, 4), "RGBA")
        pictures.append(picture.resize((round(w / SMOOTH), round(h / SMOOTH)), Image.Resampling.BOX))
        pictures[-1].info["views"] = shows
    return pictures


def draw_all(jobs):
    """`draw_each` with each of these lists of options, a few at a time so the computer stays usable."""
    with ThreadPoolExecutor(THREADS) as pool:
        return list(pool.map(lambda job: draw_each(*job), jobs))


def softened(values, reach):
    """Each the mean of what lies about this many pixels around it, with less from farther away."""
    for axis in 0, 1, 0, 1:
        sums = np.cumsum(np.pad(values, [(reach + 1, reach) if n == axis else (0, 0) for n in (0, 1)]), axis)
        ends = np.arange(values.shape[axis]) + 2 * reach + 1
        values = (sums.take(ends, axis) - sums.take(ends - 2 * reach - 1, axis)) / (2 * reach + 1)
    return values


def turning(deep, faces, reach):
    """How far the clay around each pixel turns within `reach` pixels, in radians. Flat clay doesn't, nor does it where it ends at a sharp edge."""
    turns, there = np.zeros(deep.shape), np.isfinite(deep)
    for one, other in ((np.s_[:-1], np.s_[1:]), (np.s_[:, :-1], np.s_[:, 1:])):
        angle = np.linalg.norm(faces[one] - faces[other], axis=2) * (there[one] & there[other])
        angle[angle > CREASE] = 0
        turns[one] += angle / 2
        turns[other] += angle / 2
    return reach * softened(turns, reach) / np.maximum(softened(there * 1.0, reach), 1e-6)


def eased(share):
    """From 0 to 1 without a bend at either end, or a line would show there."""
    return share * share * (3 - 2 * share)


def covered_at(row, column, depth, flat, shape, one, light):
    """How much the clay around them covers these pixels. It is worked out for one of the pixels that are shrunk into one. Beside an edge, the others
    take it from the neighbor that lies about as deep and faces about the same way, so from the same form."""
    low, high = np.divide((row, column), SMOOTH).astype(int), np.ceil(np.divide((row, column), SMOOTH)).astype(int)
    small = [-(-n // SMOOTH) for n in shape]
    deep, faces = np.full(small, -np.inf), np.zeros((*small, 3))
    deep[tuple(low[:, one])], faces[tuple(low[:, one])] = depth[one], flat[one]
    covers = covered(deep, faces)
    dark = np.zeros(small)
    dark[tuple(low[:, one])] = np.clip((OPENING - light) / (OPENING / 2), 0, 1)
    by = softened(dark, round(AWAY * max(small)))[tuple(low[:, one])]
    by = by / (by + 0.06)  # also a narrow one counts
    rim = np.clip(turning(deep, faces, round(AWAY * max(small)))[tuple(low[:, one])] / ROUND, 0, 1)
    by = by * np.maximum(rim, eased(np.clip((BESIDE - light) / (BESIDE - DEEP), 0, 1)))  # flat clay beside an opening stays plain, but not inside one
    lit, shine = np.clip(light / (DEEP + (BESIDE - DEEP) * by), 0, 1), 1 - by * eased(np.clip((RIM - light) / (RIM - BESIDE), 0, 1))
    plain, tone = (shade(n, LIGHT + OTHER_LIGHT)[:, 0] for n in (np.array([(0, 0, 1.0)]), flat[one]))
    too_light = (1 - shine) * np.maximum(1 - plain / tone, 0)
    deeper = 1 - np.sqrt((LEAST + (1 - LEAST) * eased(lit)) * (1 - too_light))
    covers[tuple(low[:, one])] = np.minimum(np.cbrt(covers[tuple(low[:, one])] ** 3 + deeper ** 3), 1)  # the larger of both, but without a line where they cross

    def apart(some, at):
        """In pixels. Facing square to each other counts as 8."""
        return np.abs(depth[some] - deep[at]) + 8 * (1 - (flat[some] * faces[at]).sum(1))
    found, off = covers[tuple(low)], apart(slice(None), tuple(low))
    stray = np.flatnonzero(off > 2)
    for down, right in ((low, high), (high, low), (high, high)):
        at = np.minimum(down[0, stray], small[0] - 1), np.minimum(right[1, stray], small[1] - 1)
        far = apart(stray, at)
        better = far < off[stray]
        found[stray[better]], off[stray[better]] = covers[at][better], far[better]
    return found


def covered(deep, flat):
    """How much of the open space over each pixel the clay around it covers, from 0 on flat or bulging clay to 1 at the bottom of a deep hole.

    Looks `WAYS` ways from each pixel for whatever rises highest above the surface there. `deep` is how near the clay is, in pixels, and `flat` the
    way its faces point. Each pixel in a block of 4 by 4 looks other ways than its neighbors, and the end averages along the surface.
    """
    tall, wide = deep.shape
    reach = max(REACH * max(deep.shape), 4)
    edge, h, w = int(reach) + 4, -(-tall // 4) * 4, -(-wide // 4) * 4
    z = np.full((h + 2 * edge, w + 2 * edge), -1e6, "f4")
    z[edge:edge + tall, edge:edge + wide] = np.maximum(deep, -1e6)
    face = np.zeros((h, w, 3), "f4")
    face[:tall, :wide] = flat * (1, -1, 1)

    def rise(n, up, x, y):
        """How far clay that is `up` nearer some pixels away rises above the surface here."""
        return n[..., 0] * x + n[..., 1] * y + n[..., 2] * up
    found = np.zeros((h, w), "f4")
    for number, (row, column) in enumerate(ORDER):
        n, here = face[row::4, column::4], z[edge + row:edge + h:4, edge + column:edge + w:4]
        for way in range(WAYS):
            turn, highest = 2 * np.pi * (way + number / 16) / WAYS, 0
            for step in range(STEPS):
                far = 1.5 * (reach / 1.5) ** ((step + number * 7 % 16 / 16) / STEPS)
                x, y = round(far * np.cos(turn)), round(far * np.sin(turn))
                up = z[edge + row + y:edge + h + y:4, edge + column + x:edge + w + x:4] - here
                square = x * x + y * y + up * up
                highest = np.maximum(highest, rise(n, up, x, y) / np.sqrt(square) * np.maximum(1 - square / (2 * reach) ** 2, 0))
            found[row::4, column::4] += highest ** 2 / WAYS
    padded, faces = np.zeros_like(z), np.pad(face, ((edge, edge), (edge, edge), (0, 0)))
    for low in (-2, -1):
        padded[edge:edge + h, edge:edge + w] = found
        for top in range(0, h, ROWS):
            n, here = face[top:top + ROWS], z[edge + top:edge + min(top + ROWS, h), edge:edge + w]
            total, count = 0, 1e-6
            for y, x in product(range(low, low + 4), repeat=2):
                there = np.s_[edge + top + y:edge + min(top + ROWS, h) + y, edge + x:edge + w + x]
                same = np.maximum(np.einsum("ijk,ijk->ij", n, faces[there]), 0)
                # how much both lie on one surface and face the same way
                alike = np.maximum(1 - np.abs(rise(n, z[there] - here, x, y)) / 2, 0) * np.square(np.square(same))
                total, count = total + alike * padded[there], count + alike
            found[top:top + ROWS] = total / count
    return found[:tall, :wide]


@contextmanager
def upright(path):
    """A picture turned the way up that its file says. Phones save a photo lying down with a note to turn it, and marks count on what people see. So every
    tool opens pictures here, also when it only needs the size. A problem with one ends in one plain sentence."""
    try:
        with warnings.catch_warnings(action="ignore"), Image.open(path) as picture:
            yield ImageOps.exif_transpose(picture)
    except Image.DecompressionBombError:
        raise Unreadable(f"{path.name} is too large. Make a smaller copy first.") from None
    except (OSError, SyntaxError, ValueError):
        raise Unreadable(f"Could not read the picture {path.name}.") from None


def shown(size, crop, camera=None, whole=None):
    """What a picture shows, kept in its file so a pixel of it can be found on the model, or without a camera in the reference. `whole` is the size of
    the whole picture, or for a reference that was turned back from its mirror image, how wide it is."""
    return [(0, 0, *size, crop, camera, whole)]


def seen_in(size, crop, camera, whole, parts):
    """The same for a picture of the model, with the parts in it and their stamps, which tell a file that was saved over."""
    return [(*view, [p.path for p in parts], any(len(parts) < p.among for p in parts), [p.stamp for p in parts]) for view in shown(size, crop, astuple(camera), whole)]


def pixels_deep(camera, size, zoom):
    """How many pixels one step of closeness is, in a picture this many times larger."""
    return size[1] / camera.height * zoom * (camera.away if camera.fov else 1)


def closeness(parts, camera, size, area, shape):
    """How near the model is at every pixel of an area, in pixels of that area. -inf where there is none."""
    zoom = shape[0] / (area[2] - area[0])
    return (seen(parts, camera, size, area[:2], zoom, shape)[0] * pixels_deep(camera, size, zoom)).reshape(shape[::-1])


def shade(n, light=LIGHT):
    """One soft light over the viewer's left shoulder, or over the right one, so the same form always reads the same."""
    bright = np.clip(n @ (light / np.linalg.norm(light)) * 0.5 + 0.5, 0, 1) ** 1.6
    return CLAY * (0.22 + 0.95 * bright[:, None])


def frame(parts, views, size, margin=1.08):
    """The views as cameras that share one scale, and the size all of them fit in."""
    low, high = bounds(parts)
    center = (low + high) / 2
    points = np.concatenate([p.points[np.unique(p.faces)] for p in parts]) - center
    reach = np.max([np.abs(points @ Camera(*v).axes()[:, :2]).max(0) for v in views], axis=0) * 2 * margin
    if not reach.max() > 0:
        raise Unreadable("The model has no size.")
    reach = np.maximum(reach, reach.max() / 3)
    w, h = np.ceil(reach / reach.max() * size).astype(int)
    return [Camera(*v, tuple(center), reach.max() * h / size) for v in views], (int(w), int(h))


def from_afar(versions, views, meters, around=None):
    """What a player sees from this many meters: for every view a camera, then the size all of them share, in the pixels of a real screen, and how
    many times those have to be enlarged. A model or an area that is larger than the screen from there is cut off at its sides."""
    if not 0 < meters < np.inf:
        raise Unreadable("--distance must be greater than zero.")
    every, dense = sum(versions, []), SCREEN[1] / (2 * meters * np.tan(np.radians(LENS) / 2))  # pixels for each meter there
    if around:
        point, tall, _ = close(every, around)
        size = np.full(2, tall * dense)
    else:
        point = tuple(np.mean(bounds(every), 0))
        spots = np.concatenate([Camera(*v, point, SCREEN[1] / dense, fov=LENS).project(np.concatenate([p.points[np.unique(p.faces)] for p in every]), SCREEN, clay=True) for v in views])
        size = 2 * 1.08 * np.abs(spots[:, :2] - np.divide(SCREEN, 2)).max(0) if np.isfinite(spots).all() else np.array(SCREEN)
        size = np.maximum(size, size.max() / 3)
    size = tuple(np.clip(np.ceil(size - 1e-6), 1, SCREEN if not around else SCREEN[1]).astype(int).tolist())
    tall = size[1] / dense
    cameras = [Camera(*v, point, tall, fov=float(np.degrees(2 * np.arctan(tall / 2 / meters)))) for v in views]
    for camera in cameras:
        for parts in versions:
            try:
                spots_of(parts, camera, size)
            except Unreadable:
                raise Unreadable(f"From {length(meters)} away at {angle(camera.yaw, camera.elevation)}, the camera is inside the model. Use a larger --distance or another --angle, or leave out parts with --only.") from None
    return cameras, size, max(1, ENOUGH // max(size))


def afar(meters, times):
    """How to say that, after the name of the view."""
    return f", {length(meters)} away, {LENS}° field of view" + f", enlarged {times} times" * (times > 1)


def enlarged(picture, times):
    """The same pixels, only larger."""
    if times == 1:
        return picture
    large = picture.resize((picture.width * times, picture.height * times), Image.Resampling.NEAREST)
    large.info["views"] = [(x * times, y * times, w * times, h * times, (left, top, zoom * times), *shows) for x, y, w, h, (left, top, zoom), *shows in picture.info["views"]]
    return large


def packed(groups, across=WIDE):
    """Rows of pictures that belong together, as many in each as fit side by side."""
    rows, full = [], across
    for group in groups:
        wide = sum(max(tile.width, font(14, text).getlength(text)) + 14 for tile, text in group)
        if full + wide > across + 14:
            rows.append([])
            full = 0
        rows[-1] += group
        full += wide
    return rows


def on_paper(picture):
    paper = Image.new("RGB", picture.size, PAPER)
    paper.info.update(picture.info)
    paper.paste(picture, mask=picture.getchannel("A"))
    return paper


def solid(picture):
    """Only the outline, filled in."""
    paper = Image.new("RGB", picture.size, PAPER)
    paper.paste(INK, mask=picture.getchannel("A"))
    return paper


@contextmanager
def pen_over(picture):
    """A pen for smooth lines on a picture. It works on a sheet SMOOTH times larger, laid over the picture at the end."""
    big = Image.new("RGBA", (picture.width * SMOOTH, picture.height * SMOOTH))
    yield ImageDraw.Draw(big)
    big = big.resize(picture.size, Image.Resampling.BOX)
    picture.paste(big, mask=big.getchannel("A"))


def mark(picture, spots, color=TROUBLE, dashed=False):
    """Draw one ring around all these spots, just large enough to hold them."""
    turn = np.linspace(0, 2 * np.pi, 49) % (2 * np.pi)  # ends exactly where it starts
    way = np.stack([np.cos(turn), np.sin(turn)])
    ring = spots[(spots[:, :2] @ way).argmax(0), :2].T + 7 * way
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring), axis=0))]
    steps = np.linspace(0, along[-1], 2 * round(along[-1] / 8) + 1)
    pen = ImageDraw.Draw(picture)
    for a, b in list(pairwise(zip(*(np.interp(steps, along, x) for x in ring))))[::1 + dashed]:
        pen.line([*a, *b], color, 3)


def labels(picture, points, places=(), half=0, found=(), lines=()):
    """A numbered circle at the place of each bend, then the points' names on top. `points` has where each one is.
    A name stands as near its point as it can without covering a ring, a circle, a line or another name. A thin line leads to one that is further off."""
    names, busy = [], []
    full = [(x - r, y - r, x + r, y + r) for some, r in ((points.values(), 10), (places, half + 10), *((line, 2) for line in lines)) for x, y in some]
    pen, (wide, tall) = ImageDraw.Draw(picture), picture.size
    for name, (x, y) in points.items():
        kind, tries = font(14, name), []
        long = kind.getlength(name) + 4
        for away in (11, 24, 40, 60, 85, 115):
            for across, down in ((1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1), (0, -1), (0, 1)):
                left, top = x + across * away + (across - 1) * long / 2, y + down * away + (down - 1) * 8
                over = sum(left < d and left + long > a and top < e and top + 16 > b for a, b, d, e in full)
                tries.append((over + 9 * (left < 0 or top < 0 or left + long > wide or top + 16 > tall), len(tries), away, left, top))
        *_, away, left, top = min(tries)
        left, top = min(max(left, 0), max(wide - long, 0)), min(max(top, 0), tall - 16)
        full.append((left, top, left + long, top + 16))
        names.append((name, kind, left + 2, top + 13))
        busy += [(x, y), *((left + t, top + 8) for t in np.linspace(0, long, int(long // 12) + 2))]
        if away > 11:
            end = np.clip((x, y), (left, top), (left + long, top + 16))
            pen.line([*((x, y) + (end - (x, y)) * 9 / max(np.hypot(*(end - (x, y))), 9)), *end], INK, 1)
    for place, (number, bend) in zip(places, found):
        ring(picture, number, place, half, bend.doubt, busy)
    for name, kind, x, y in names:
        pen.text((x, y), name, INK, kind, "ls", stroke_width=2, stroke_fill=PAPER)


def ring(picture, number, at, half, doubt, busy):
    """The number stands at the first corner that is free of names and other numbers."""
    turn = np.exp(1j * np.linspace(0, 2 * np.pi, 49))
    mark(picture, at + half * np.stack([turn.real, turn.imag], 1), TROUBLE, dashed=bool(doubt))
    spots = np.clip(at + (half + 17) * 0.71 * np.array([(-1, -1), (1, -1), (-1, 1), (1, 1)]), (8, 10), np.subtract(picture.size, (8, 10)))
    free = [min([28, *[np.hypot(*(spot - b)) for b in busy]]) for spot in spots]
    x, y = spots[np.argmax(free)]
    busy.append((x, y))
    ImageDraw.Draw(picture).text((x, y), str(number), TROUBLE, font(20), "mm", stroke_width=3, stroke_fill=PAPER)


def step(tall):
    """How far apart the lines of a ruler are in a picture this tall: 1, 2 or 5 of something."""
    return min((s * 10.0 ** e for e in range(-6, 4) for s in (1, 2, 5)), key=lambda g: abs(np.log(g * 8 / tall)))


def ruler(picture, camera, unit=1, lines=True):
    """Write places along the bottom and up the left of a whole picture without perspective, with thin lines across it."""
    size, gap = picture.size, step(camera.height / unit) * unit
    over = Image.new("RGBA", size)
    pen = ImageDraw.Draw(over)
    for side, ((name, way), sign) in enumerate(zip(camera.ruler(), (1, -1))):
        middle, turn = way @ np.asarray(camera.center), sign * np.sign(way @ camera.axes()[:, side])
        half, free = size[side] / size[1] * camera.height / 2, 0
        for i in range(int(np.ceil((middle - half) / gap)), int(np.floor((middle + half) / gap)) + 1)[::int(turn)]:
            at = size[side] / 2 + turn * (i * gap - middle) * size[1] / camera.height
            if lines:
                pen.line([(at, 0), (at, size[1])] if side == 0 else [(0, at), (size[0], at)], (31, 36, 40, 45))
            text = f"{name} {i * gap / unit:.6g}".strip()
            wide = font(11).getlength(text) if side == 0 else 11
            if max(free, 14) < at < size[side] - 22 and (side or at - wide / 2 > free):
                name, free = "", at + wide / 2 + 4  # the first number says which way the ruler runs
                pen.text((max(at, 4 + wide / 2), size[1] - 3) if side == 0 else (3, at), text, INK, font(11), "ms" if side == 0 else "lm", stroke_width=2, stroke_fill=PAPER)
    picture.paste(over, mask=over)
    return picture


@lru_cache(None)
def font(size, text=""):
    """The built-in font, or the first one on this computer that has every letter in the text."""
    fonts = [ImageFont.load_default(size)]
    for name in FONTS:
        if not lacking(fonts[-1], text):
            return fonts[-1]
        try:
            fonts.append(ImageFont.truetype(name, size))
        except OSError:
            continue
    return min(fonts, key=lambda f: lacking(f, text))


def lacking(kind, text):
    """How many letters the font would draw as its empty box."""
    def shape(letter):
        mask = kind.getmask(letter)
        return mask.size, bytes(mask)
    box = shape("\U0010ffff")
    return sum(shape(letter) == box for letter in set(text) if not letter.isspace())


def wrapped(text, kind, wide):
    """The text as lines that fit. A word that is too long is broken."""
    lines = [""]
    for word in text.split(" "):
        longer = f"{lines[-1]} {word}" if lines[-1] else word
        if kind.getlength(longer) <= wide:
            lines[-1] = longer
            continue
        lines += [""] if lines[-1] else []
        for letter in word:
            if lines[-1] and kind.getlength(lines[-1] + letter) > wide:
                lines.append("")
            lines[-1] += letter
    return lines


def page(title, notes, rows):
    """Rows of (picture, caption) under a title and lines of notes. A note or caption is text, or (text, color)."""
    gap, line = 14, 22
    rows = [[(p, *(c if isinstance(c, tuple) else (c, INK))) for p, c in row] for row in rows]
    widths = [[max(p.width, round(font(14, text).getlength(text))) for p, text, _ in row] for row in rows]
    wide = max([700, *[sum(w) + gap * (len(w) - 1) for w in widths]])
    words = [(title, INK, 20)]
    for note in notes:
        text, color = note if isinstance(note, tuple) else (note, QUIET)
        words += [(piece, color, 15) for piece in wrapped(text, font(15, text), wide)]
    top = gap + 8 + line * len(words)
    tall = top + sum(max(p.height for p, *_ in row) + line + gap for row in rows)
    sheet = Image.new("RGB", (wide + 2 * gap, tall), PAPER)
    pen, views = ImageDraw.Draw(sheet), sheet.info.setdefault("views", [])
    for i, (text, color, size) in enumerate(words):
        pen.text((gap, gap + 16 + i * line + (4 if i else 0)), text, color, font(size, text), "ls")
    y = top
    for row, across in zip(rows, widths):
        x = gap
        for (picture, caption, color), width in zip(row, across):
            pen.text((x, y + 14), caption, color, font(14, caption), "ls")
            sheet.paste(picture, (x, y + line))
            views += [(x + left, y + line + top, *shows) for left, top, *shows in picture.info.get("views", ())]
            x += width + gap
        y += max(p.height for p, *_ in row) + line + gap
    return sheet


def columns(notes, wide):
    """Lines of notes, to read down, side by side if they are many. A line that starts with spaces stays that far in where it is wrapped."""
    lines = [note if isinstance(note, tuple) else (note, QUIET) for note in notes]
    kind, side = font(15, "".join(text for text, _ in lines)), max(1, wide // COLUMN) if len(lines) > 8 else 1
    each = wide // side
    lines = [(16 * text.startswith(" "), piece, color) for text, color in lines for piece in wrapped(text.strip(), kind, each - 46)]
    tall = math.ceil(len(lines) / side)
    sheet = Image.new("RGB", (wide, 22 * tall), PAPER)
    pen = ImageDraw.Draw(sheet)
    for n, (inward, text, color) in enumerate(lines):
        pen.text((n // tall * each + inward, 22 * (n % tall) + 16), text, color, kind, "ls")
    return sheet


def legend(names, paint):
    """Every name after a square of its color, side by side."""
    kind, places, x, y, wide = font(14, "".join(names)), [], 0, 0, 1402
    for name in names:
        long = 20 + round(kind.getlength(name))
        if x and x + long > wide:
            x, y = 0, y + 22
        places.append((x, y))
        x += long + 18
    key = Image.new("RGB", (wide, y + 22), PAPER)
    pen = ImageDraw.Draw(key)
    for name, color, (x, y) in zip(names, paint, places):
        pen.rectangle([x, y + 3, x + 13, y + 16], color)
        pen.text((x + 20, y + 15), name, INK, kind, "ls")
    return key


def in_rows(things, count):
    return [things[i:i + count] for i in range(0, len(things), count)]


def length(meters, digits=3):
    size = abs(meters)
    value, unit = (meters, "m") if size >= 1 or not size else (meters * 100, "cm") if size >= 0.01 else (meters * 1000, "mm")
    whole, _, rest = f"{float(f'{value:.{digits}g}'):,.9f}".partition(".")
    return f"{whole}.{rest.rstrip('0')}".rstrip(".") + f" {unit}"


class Added(argparse.Action):
    """For an option with a list: given twice, the lists add up. The first one replaces the default."""

    def __call__(self, ap, args, values, option=None):
        before = getattr(args, self.dest)
        setattr(args, self.dest, [*(() if before is self.default else before), *values])


class Options(argparse.ArgumentParser):
    """Every option that takes a list is an `Added`, or the last one would drop the others without a word."""

    def add_argument(self, *names, **more):
        if more.get("nargs") == "+" and names[0].startswith("-"):
            more.setdefault("action", Added)
        return super().add_argument(*names, **more)


def options(doc):
    """A tool's help and its options. Its name is what people type to run it, as the help shows it."""
    return Options(re.search(r"^glopper tool [\w-]+", doc, re.M)[0], description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)


def command(doc, models="+"):
    """The options every tool shares."""
    ap = options(doc)
    ap.add_argument("models", type=Path, nargs=models, metavar="MODEL.glb", help="several files are drawn together, in place")
    ap.add_argument("--out", type=Path, required=True, metavar="PICTURE.png")
    ap.add_argument("--only", nargs="+", default=[], metavar="PART", help="leave out every other part. Give a file, group or part, which means everything in it. If a name is in several places, put the names above it before it: GROUP/PART, FILE/GROUP or FILE/GROUP/PART")
    return ap


def close_up(ap):
    """The options to show a small area of the model and to read places off the picture."""
    ap.add_argument("--ruler", action="store_true", help="draw a meter ruler on every view so you can read where to place brush strokes")
    ap.add_argument("--around", type=float, nargs=4, metavar=("X", "Y", "Z", "HEIGHT"),
                    help="show only the area around this point, this many meters tall")


def distance(ap):
    """The option to look as a player does."""
    ap.add_argument("--distance", type=float, metavar="METERS",
                    help=f"show the model as a player sees it from this many meters: in perspective, at its true size on a screen {SCREEN[1]} pixels high with a {LENS}° field of view. Small pictures are enlarged by whole pixels with no detail added; larger ones are cut off at the sides. Measured to --around, or else the middle of the model")


def close(parts, around):
    """The point and height of a close-up, and how to say it."""
    *point, tall = around
    if not tall > 0:
        raise Unreadable("Height after --around must be greater than zero.")
    away = [np.abs(np.clip(point, p.points[p.faces].min(1), p.points[p.faces].max(1)) - point).max(1).min() for p in parts if len(p.faces)]
    if not min(away) <= tall / 2:
        raise Unreadable("No geometry found near that point.")
    return tuple(point), tall, f"Close-up around {' '.join(f'{x:g}' for x in point)}. "


def start(tool, ap, saves=("out", "show")):
    """Run a tool on its options and print what it says. A problem with a file ends in one plain sentence. `saves` has the options that name a file it
    writes. None of those can be a file it reads. A tool that also checks something gives what it says and whether all is fine, and faults it found are
    no failed run: its files stay."""
    for stream in (sys.stdout, sys.stderr):  # Windows cannot pipe every name otherwise
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = ap.parse_args()
        spare(args, saves, {name: path for name in saves if isinstance(path := getattr(args, name, None), Path)})
        with all_or_none():
            said = tool(args)
    except Unreadable as e:
        raise SystemExit(str(e)) from None
    said, fine = said if isinstance(said, tuple) else (said, None)
    print(said)
    if fine is not None:
        raise SystemExit(0 if fine else 1)


BEFORE, FOLDERS = {}, []  # what every file that this run saved or removed held before, None if there was none, and the folders it made


@contextmanager
def all_or_none():
    """What is saved or removed in here stays so only if it gets to its end. However else it ends, every file is as it was before."""
    BEFORE.clear()
    FOLDERS.clear()
    try:
        yield
    except BaseException:
        lost = []
        for file, data in BEFORE.items():
            try:
                if data is None:
                    file.unlink(missing_ok=True)
                elif not file.is_file() or file.read_bytes() != data:
                    file.write_bytes(data)
            except OSError:
                lost.append(file.name)
        for folder in reversed(FOLDERS):
            try:
                folder.rmdir()
            except OSError:  # something else is in it by now
                pass
        if lost:
            print(f"Could not restore {listed(lost)} as {'it was' if len(lost) == 1 else 'they were'} before this run. Check {'it' if len(lost) == 1 else 'them'} before going on.", file=sys.stderr)
        raise
    finally:
        BEFORE.clear()
        FOLDERS.clear()


def remember(file):
    """For `all_or_none`, before a file is changed."""
    if (file := file.absolute()) not in BEFORE:
        BEFORE[file] = file.read_bytes() if file.is_file() else None


def write_file(file, data):
    """Save a file. All tools save every file here and nowhere else, so that none can stay behind from a run that fails."""
    try:
        remember(file)
        for folder in [*file.absolute().parents][::-1]:
            if not folder.exists():
                folder.mkdir()
                FOLDERS.append(folder)
        file.write_bytes(data)
    except OSError as e:
        raise Unreadable(f"Could not save {file.name}: {e.strerror or e}.") from None


def remove_file(file):
    remember(file)
    file.unlink()


def spare(args, saves, wanted):
    """Never save over a file the tool reads. `wanted` has the paths to save to, each with its option."""
    if wanted := {option: out for option, out in wanted.items() if out.exists()}:
        for (one, out), (other, path) in combinations(wanted.items(), 2):
            if one_file(path, out):
                raise Unreadable(f"--{one} and --{other} are the same file. Choose a different output path for one.")
        for path in read_by([value for option, value in vars(args).items() if option not in saves]):
            for option, out in wanted.items():
                if one_file(path, out):
                    raise Unreadable(f"--{option} would overwrite {path.name}. Choose a different output path.")


def one_file(a, b):
    """Whether two paths lead to one file that is there."""
    try:
        return a.samefile(b)
    except (OSError, ValueError):  # there is no such file, or it is no path at all
        return False


def read_by(given, folder=None):
    """Every path in these options, and all that a JSON file among them names, such as the pictures in a marks file. There any text can be one."""
    if isinstance(given, dict | list):
        for value in given.values() if isinstance(given, dict) else given:
            yield from read_by(value, folder)
    elif isinstance(given, str) and folder:
        yield folder / given
    elif isinstance(given, Path):
        yield given
        try:
            with given.open("rb") as file:
                file.seek(3 if file.read(3) == b"\xef\xbb\xbf" else 0)
                while (first := file.read(1)).isspace():
                    pass
                if first in (b"{", b"["):
                    file.seek(0)
                    yield from read_by(json.loads(file.read()), given.parent)
        except (OSError, ValueError, RecursionError):  # the tool says what is wrong with it
            pass


AROUND = {".txt": (b"\n", b"\n"), ".json": (b',\n "made": ', b"\n}\n")}  # what stands before and after the note in a text, where it is the last line
START, NOTED = 33, b"tEXtmade\0"  # where the first piece after the header of a PNG starts, and how one with our note does


def save_sheet(sheet, file, made=()):
    """Save a sheet with the cameras of its views, so places can be marked on it, or a text, which for a JSON file is an object with a line for each of its
    ends. `made` says which run it is from, for `from_before`. All else in the file is counted into it, so that any change shows."""
    if isinstance(sheet, str):
        before, after = AROUND[file.suffix.lower()]
        data = sheet.encode().removesuffix(b"\n}" if before[:1] == b"," else b"")
    else:
        note, held = PngInfo(), io.BytesIO()
        note.add_text("views", json.dumps(sheet.info.get("views", ()), default=float))
        sheet.save(held, "PNG", pnginfo=note)
        data = held.getvalue()
    made = json.dumps({**dict(made), "name": file.name, "holds": zlib.crc32(data)}).encode()
    if isinstance(sheet, str):
        data += before + made + after
    else:
        piece = NOTED + made
        data = data[:START] + (len(piece) - 4).to_bytes(4, "big") + piece + zlib.crc32(piece).to_bytes(4, "big") + data[START:]
    write_file(file, data)


def made_by(file):
    """What `save_sheet` noted in this file of the run it is from. Nothing for any other file, a copy with another name, or one that was changed since."""
    try:
        data = file.read_bytes()
        if file.suffix.lower() == ".png":
            end = START + 8 + int.from_bytes(data[START:START + 4], "big")
            made = data[START + 4:end].removeprefix(NOTED)
            data = data[:START] + data[end + 4:]
        else:
            before, after = AROUND[file.suffix.lower()]
            data, _, made = data.replace(b"\r\n", b"\n").removesuffix(after).rpartition(before)  # Git can change how lines end
        made = json.loads(made)
        return made if made["holds"] == zlib.crc32(data) and os.path.normcase(made["name"]) == os.path.normcase(file.name) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def beside(out):
    """The pictures and texts whose names start with that of --out."""
    return [file for file in out.parent.glob(glob.escape(out.stem) + "-*") if file.suffix.lower() in (".png", *AROUND)]


def from_before(ap, out, files):
    """Those of the files that earlier runs of this tool saved for the same --out, each with a number for every file it was made from."""
    return {file: made["from"] for file in files if (made := made_by(file)).get("tool") == ap.prog and os.path.normcase(made["out"]) == os.path.normcase(out.name)}


def saved_as(out, page):
    """The file of a page, which is what the tool adds to the name after --out. One that ends in a dot and a type is a text."""
    return out.with_name(out.stem + page + out.suffix * (not Path(page).suffix))


def will_save(args, *pages, maybe=None):
    """For a tool to call as soon as it knows the names of its files, so that a run that cannot save them stops before the long work. `maybe` is what else
    it could add to the name, as a pattern: that is only said, as the run can be fine without."""
    if check := getattr(args, "check", None):
        check([saved_as(args.out, page) for page in pages], maybe)


def as_they_are(args):
    """A number for each file these options lead to, which changes with its name and anything in it."""
    numbers = {}
    for path in {*read_by([value for option, value in vars(args).items() if option != "out"])}:
        try:
            path = path.resolve()
            numbers[path] = zlib.crc32(path.read_bytes(), zlib.crc32(path.name.encode()))
        except (OSError, ValueError):  # not a file
            pass
    return sorted(numbers.values())


def run(tool, ap, moves=False):
    """Run a tool that draws a picture, or several, each with what to add to the name of its file, see `saved_as`. `moves` is for
    a tool that says itself how a model moves. A file of an earlier run for the same --out goes once it was made from other files than now, as it shows
    what is no longer so. The rest stays: pages of the same model can be asked for one after the other. Nothing else beside --out is replaced or removed."""
    def drawn(args):
        if args.out.suffix.lower() != ".png":
            raise Unreadable("Name the picture something.png.")
        now = as_they_are(args)

        def taken(files):
            there = [file for file in files if file != args.out and file.exists()]
            mine = from_before(ap, args.out, there)
            return [file.name for file in there if file not in mine]

        def taken_by(others):
            one = len(others) == 1
            return f"Will not overwrite {listed(others)}: {'it was' if one else 'they were'} not made by this version with this --out, or {'was' if one else 'were'} changed since."

        def check(files, maybe=None):
            for file in files:
                spare(args, ["out"], {"out": file})
            if others := taken(files):
                raise Unreadable(f"{taken_by(others)} Choose a different --out path.")
            if maybe and (others := taken([file for file in beside(args.out) if re.fullmatch(maybe, file.name[len(args.out.stem):])])):
                print(f"{taken_by(others)} If this run needs {'that name' if len(others) == 1 else 'any of those names'}, it will stop later and save nothing—"
                      "you can stop now and choose a different --out path.", file=sys.stderr, flush=True)
        args.check = check
        parts = read(args.models, args.only)
        sheets, words, fine = tool(args, parts)
        files = {saved_as(args.out, page): sheet for page, sheet in ([("", sheets)] if isinstance(sheets, Image.Image) else sheets)}
        old = [file for file, made_from in from_before(ap, args.out, [args.out, *beside(args.out)]).items() if file not in files and made_from != now]
        check([*files, *old])
        for file, sheet in files.items():
            save_sheet(sheet, file, {"tool": ap.prog, "out": args.out.name, "from": now})
        for file in old:
            try:
                remove_file(file)
            except OSError as e:
                raise Unreadable(f"Could not remove {file.name} from an earlier run: {e.strerror or e}. Nothing was saved. Delete it (it is out of date) and run again.") from None
        if old:
            words += f"\nRemoved {listed(file.name for file in old)} from an earlier run (input files changed)."
        return "\n".join([words, *([] if moves or getattr(args, "posed", None) else at_rest(parts))]), fine
    start(drawn, ap)
