"""Read a GLB file: its named parts in place, and what its materials use.

Everything here follows glTF: meters, Y up, and the front of the model facing +Z.
"""
import json
import struct
import zlib
from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher
from functools import cached_property
from os.path import commonprefix
from pathlib import Path

import numpy as np

KINDS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
FEW = 12    # names in one message
BLOCKS = 48  # along the longest side of a part, for leaving out what lies outside a picture
ALIKE = 0.7  # of 1, for two names to be near each other
UNNAMED = "Unnamed"  # the same in every file, so a model and its poses still match
CAN_IGNORE = {"KHR_materials_unlit", "KHR_mesh_quantization", "KHR_texture_transform"}


class Unreadable(ValueError):
    """The file cannot be used. The message says why."""


@dataclass
class Part:
    """One node's surface, in world space."""
    name: str
    points: np.ndarray                             # (n, 3)
    faces: np.ndarray                              # (m, 3) rows of points
    materials: list = field(default_factory=list)  # as written in the file, None for the default
    painted: bool = False                          # has vertex colors
    node: int = None                               # where the file keeps it
    matrix: np.ndarray = None                      # (4, 4), from the file's own numbers to these points
    normals: np.ndarray = None                     # (m, 3, 3), how the file shades every corner of every face. NaN where it does not say, 0 where that is no direction
    above: list = ()                               # (number, name) of its file and every node it hangs under, down to itself. The name is what tools print, see `titled`
    group: tuple = None                            # which of those is the part of the asset it belongs to, see `grouped`
    path: tuple = ()                               # their names in the file
    title: str = ""                                # what every tool calls it, which names it again
    among: int = 0                                 # how many parts the model has
    two_sided: np.ndarray = None                   # (m,), which faces have a material marked two-sided
    file: "File" = None                            # where it was read from
    surfaces: list = field(default_factory=list)   # for each material, what the file says about its faces, and the rows of the stored points at their corners

    def __post_init__(self):
        self.path, self.title = self.path or ("", self.name), self.title or self.name

    @cached_property
    def stamp(self):
        """A number that changes with the place of any point."""
        return zlib.crc32(self.points.astype("<f4").tobytes())

    @cached_property
    def places(self):
        """The points with every place listed once, and the faces on them."""
        order = np.lexsort(self.points.T)
        points = self.points[order]
        new = np.r_[True, (points[1:] != points[:-1]).any(1)]
        same = np.empty(len(points), int)
        same[order] = np.cumsum(new) - 1
        return points[new], same[self.faces]

    @cached_property
    def whole(self):
        """Which faces are not squeezed to a line, as at the tip of a ball."""
        faces = self.places[1]
        return (faces != np.roll(faces, 1, 1)).all(1)

    @cached_property
    def welded(self):
        """The same as `places`, with only whole faces."""
        return self.places[0], self.places[1][self.whole]

    @cached_property
    def fine_behind(self):
        """Which faces are fine to see from behind: marked two-sided, on a surface that is open, and turned the way most of that surface is."""
        fine, (points, faces) = np.zeros(len(self.faces), bool), self.welded
        if self.two_sided is None or not self.two_sided.any():
            return fine
        ends = np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2)
        edge, count = np.unique(ends.min(1) * len(points) + ends.max(1), return_inverse=True, return_counts=True)[1:]
        order = np.argsort(edge, kind="stable")
        pairs = order[(count == 2)[edge[order]]].reshape(-1, 2)
        sheet = joined(len(faces), pairs // 3)
        alike = joined(len(faces), pairs[ends[pairs[:, 0], 0] != ends[pairs[:, 1], 0]] // 3)
        area = np.bincount(alike, np.linalg.norm(facing(points, faces), axis=1), len(faces))
        groups, most = np.unique(alike), np.zeros(len(faces), int)
        groups = groups[np.argsort(area[groups], kind="stable")]
        most[sheet[groups]] = groups  # the largest is last, so it stays
        is_open = np.bincount(np.repeat(sheet, 3), count[edge] != 2, len(faces)) > 0
        fine[self.whole] = is_open[sheet] & (alike == most[sheet])
        return fine & self.two_sided

    @cached_property
    def shading(self):
        """The same, but flat where the file says nothing usable, as glTF asks."""
        flat = np.repeat(unit(facing(self.points, self.faces))[:, None], 3, 1)
        return flat if self.normals is None else np.where(np.abs(self.normals).max(2, keepdims=True) > 0, self.normals, flat)

    @cached_property
    def blocks(self):
        """Which block of faces that lie together each face is in, and the middle of every block and how far it reaches from there."""
        corners = self.points[self.faces]
        cell = max(np.ptp(self.points, 0).max() / BLOCKS, 1e-300)
        block = np.unique(np.floor((corners.mean(1) - self.points.min(0)) / cell).astype(int) @ (1, 1 << 20, 1 << 40), return_inverse=True)[1].ravel()
        low, high = np.full((block.max() + 1, 3), np.inf), np.full((block.max() + 1, 3), -np.inf)
        np.minimum.at(low, block, corners.min(1))
        np.maximum.at(high, block, corners.max(1))
        return block, (low + high) / 2, np.linalg.norm(high - low, axis=1) / 2

    def within(self, camera, size):
        """The part with only the blocks that can show in this picture without perspective, however near or far they are. It draws the same, and a close-up
        of a few millimeters of fine clay much sooner."""
        block, middle, reach = self.blocks
        off = np.abs((middle - camera.center) @ camera.axes()[:, :2]) - reach[:, None]
        rows = np.flatnonzero((off < np.array([size[0] / size[1], 1]) * camera.height * 0.501).all(1)[block])
        if 2 * len(rows) > len(self.faces):
            return self
        used = np.zeros(len(self.points), bool)
        used[self.faces[rows]] = True
        some = replace(self, points=self.points[used], faces=(np.cumsum(used) - 1)[self.faces[rows]], normals=None, two_sided=None)
        some.__dict__ |= {"shading": self.shading[rows], "fine_behind": self.fine_behind[rows], "stamp": self.stamp}
        return some

    def corner_values(self, number, name):
        """What the file stores under this name for every corner of the faces of one surface, or None."""
        stored, rows = self.surfaces[number]
        return self.file._values(stored["attributes"][name])[rows] if name in stored["attributes"] else None

    def tangents(self, number):
        """The file's own tangents for them, in world space, or None."""
        stored, rows = self.surfaces[number]
        own = self.file.posed(self.node, stored)[2]
        return None if own is None else own[rows]


def contents(path):
    """The description and the numbers in a GLB, just as they are stored."""
    try:
        data = path.read_bytes()
    except OSError as e:
        raise Unreadable(f"Could not read {path.name}: {e.strerror}.") from None
    try:
        magic, _, length = struct.unpack_from("<4sII", data)
        size, kind = struct.unpack_from("<I4s", data, 12)
        if magic != b"glTF" or kind != b"JSON" or length != len(data):
            raise ValueError
        doc = json.loads(data[20:20 + size])
    except (struct.error, ValueError):
        raise Unreadable(f"{path.name} is not a complete GLB file.") from None
    if any("uri" in b for b in doc.get("buffers", [])):
        raise Unreadable(f"{path.name} keeps its shape in another file. Export one GLB.")
    return doc, data[28 + size:]


class File:
    """A model at rest, or in a pose: `places` has the matrices of the nodes that moved and `shapes` how far the shapes of a node are on."""

    def __init__(self, path, places=None, shapes=None):
        self.path, self.places, self.shapes, self.worlds = Path(path), places or {}, shapes or {}, {}
        self.json, self.bytes = contents(self.path)
        needs = set(self.json.get("extensionsRequired", [])) - CAN_IGNORE
        if needs:
            raise Unreadable(f"{self.path.name} needs {', '.join(sorted(needs))}. Export it without compression.")
        try:
            self.parts = list(self._parts())
        except (KeyError, IndexError, TypeError, ValueError, RecursionError) as e:
            raise e if isinstance(e, Unreadable) else Unreadable(f"{self.path.name} is damaged: {e!r}.") from None
        if not self.parts:
            raise Unreadable(f"{self.path.name} has no surface in it.")
        for p in self.parts:
            p.above = [(0, self.path.stem), *p.above]
            p.path = tuple(name for _, name in p.above)
        holds = {p.path[:last] for p in self.parts for last in range(1, len(p.path))}
        for p in self.parts:
            if p.path in holds:  # other parts hang under it, so it is one of those in there
                p.above, p.path = [*p.above, p.above[-1]], (*p.path, p.name)
        titled(self.parts)
        self.model = self.parts  # with those of the other files that were read together with it, see `read`

    def _values(self, number):
        a = self.json["accessors"][number]
        few, kind, width = a.get("sparse"), np.dtype(KINDS[a["componentType"]]), WIDTH[a["type"]]

        def stored(where, kind, count, width):
            view = self.json["bufferViews"][where["bufferView"]]
            return np.ndarray((count, width), kind, self.bytes, view.get("byteOffset", 0) + where.get("byteOffset", 0), (view.get("byteStride", width * kind.itemsize), kind.itemsize))
        if not few and "bufferView" not in a:
            raise Unreadable(f"{self.path.name} leaves out numbers that it needs. Export it without compression.")
        rows = stored(a, kind, a["count"], width) if "bufferView" in a else np.zeros((a["count"], width), kind)
        if few:  # only some rows differ from the rest
            rows = rows.copy()
            rows[stored(few["indices"], np.dtype(KINDS[few["indices"]["componentType"]]), few["count"], 1)[:, 0]] = stored(few["values"], kind, few["count"], width)
        if a.get("normalized"):
            return np.maximum(rows / np.iinfo(kind).max, -1.0)
        return rows.astype(np.int64 if a["type"] == "SCALAR" and kind.kind in "iu" else float)

    @cached_property
    def holder(self):
        """The node each node hangs on."""
        return {child: number for number, node in enumerate(self.json.get("nodes", [])) for child in node.get("children", [])}

    def world(self, number):
        """Where a node is, with everything it hangs on."""
        if number not in self.worlds:
            own = self.places[number] if number in self.places else placement(self.json["nodes"][number])
            self.worlds[number] = self.world(self.holder[number]) @ own if number in self.holder else own
        return self.worlds[number]

    def held(self, number, surface):
        """Which joints hold each point of a surface, as nodes, and how much. None where no skeleton does."""
        node, has = self.json["nodes"][number], surface["attributes"]
        if "skin" not in node or "JOINTS_0" not in has:
            return None
        sets = [k for k in range(len(has)) if f"JOINTS_{k}" in has]
        joints, much = (np.hstack([self._values(has[f"{what}_{k}"]) for k in sets]) for what in ("JOINTS", "WEIGHTS"))
        nodes = np.array(self.json["skins"][node["skin"]]["joints"])
        joints = np.where(much > 0, joints, 0).astype(int)
        if joints.max() >= len(nodes):
            raise Unreadable(f"{self.path.name} has points that hang on joint number {joints.max()}, but its skeleton has only {len(nodes)} joints, counted from 0.")
        return nodes, joints, much

    def moves(self, number):
        """How each joint of a node's skeleton moves what it holds, from where that is stored to where it is."""
        skin = self.json["skins"][self.json["nodes"][number]["skin"]]
        now = np.array([self.world(joint) for joint in skin["joints"]])
        if "inverseBindMatrices" not in skin:
            return now
        return now @ self._values(skin["inverseBindMatrices"])[:len(now)].reshape(-1, 4, 4).transpose(0, 2, 1)

    def carried(self, number, surface):
        """How the joints together move each point of a surface, as the first three rows of its matrix. None where no skeleton holds it."""
        held = self.held(number, surface)
        if held is None:
            return None
        _, joints, much = held
        moves = self.moves(number)
        total, blend = much.sum(1), np.zeros((len(much), 3, 4))
        for joint, share in zip(joints.T, (much / np.where(total > 0, total, 1)[:, None]).T):
            blend += share[:, None, None] * moves[joint, :3]
        blend[total <= 0] = np.eye(3, 4)  # no joint holds it, so it stays
        return blend

    def shapes_on(self, number):
        """How far each face or body shape of a node is on, or nothing where none is."""
        node = self.json["nodes"][number]
        on = self.shapes.get(number, node.get("weights", self.json["meshes"][node["mesh"]].get("weights", ())))
        return on if np.any(on) else ()

    def posed(self, number, surface):
        """The points of a surface, the way it faces at each and its tangents, in world space as its node, its joints and its shapes put them. The last
        two are None where the file has none. A mesh with a skeleton stays out of its own node's place, as glTF asks."""
        has = surface["attributes"]
        p, n, t = own = [self._values(has[what]) if what in has else None for what in ("POSITION", "NORMAL", "TANGENT")]
        for much, shape in zip(self.shapes_on(number), surface.get("targets", ())):
            for values, what in zip(own, ("POSITION", "NORMAL", "TANGENT")):
                if much and values is not None and what in shape:
                    values[:, :3] += much * self._values(shape[what])
        if n is not None:
            n[~np.isfinite(n).all(1)] = 0
        blend = self.carried(number, surface)
        if blend is None:
            place = self.world(number)
            turn, flip = place[:3, :3], np.sign(np.linalg.det(place[:3, :3]))
            p = p @ turn.T + place[:3, 3]
            n = None if n is None else unit(n @ np.linalg.inv(turn))  # so they still stand off the surface, however the part is scaled
            return p, n, None if t is None else np.c_[unit(t[:, :3] @ turn.T), t[:, 3] * flip]
        turn = blend[..., :3]
        p = np.einsum("nij,nj->ni", turn, p) + blend[..., 3]
        if n is not None:
            a, b, c = turn.transpose(2, 0, 1)
            across = np.stack([np.cross(b, c), np.cross(c, a), np.cross(a, b)], 2)
            n = unit(np.einsum("nij,nj->ni", across, n) * np.sign((a * across[..., 0]).sum(1))[:, None])
        return p, n, None if t is None else np.c_[unit(np.einsum("nij,nj->ni", turn, t[:, :3])), t[:, 3]]

    def _parts(self):
        nodes = self.json.get("nodes", [])
        scenes = self.json.get("scenes")
        below = {c for n in nodes for c in n.get("children", [])}
        roots = self.roots = scenes[self.json.get("scene", 0)].get("nodes", []) if scenes else [n for n in range(len(nodes)) if n not in below]
        waiting, seen = [(n, []) for n in roots], set()
        while waiting:
            number, above = waiting.pop(0)
            if number in seen:
                raise Unreadable(f"{self.path.name} lists node {number} twice.")
            seen.add(number)
            node = nodes[number]
            name = node.get("name") or "mesh" in node and self.json["meshes"][node["mesh"]].get("name") or UNNAMED
            above = [*above, (number, " ".join(name.encode("utf-8", "replace").decode().split()))]
            waiting += [(c, above) for c in node.get("children", [])]
            if "mesh" in node:
                yield self._part(above, self.json["meshes"][node["mesh"]])

    def _part(self, above, mesh):
        number, name = above[-1]
        place = np.eye(4) if any(self.held(number, surface) for surface in mesh["primitives"]) else self.world(number)
        part, points, faces, normals, both = Part(name, None, None, node=number, matrix=place, above=above, file=self), [], [], [], []
        if not np.linalg.det(place[:3, :3]):
            raise Unreadable(f"{name} is scaled to zero and has no volume.")
        for surface in mesh["primitives"]:
            if surface.get("mode", 4) != 4:
                raise Unreadable(f"{name} is not made of plain triangles.")
            has = surface["attributes"]
            p, n, _ = self.posed(number, surface)
            f = (self._values(surface["indices"]).ravel() if "indices" in surface else np.arange(len(p))).reshape(-1, 3)
            if not np.isfinite(p).all() or (len(f) and f.max() >= len(p)):
                raise Unreadable(f"{name} has points that are not numbers or do not exist.")
            if np.linalg.det(place[:3, :3]) < 0:  # glTF turns the faces of a mirrored part around
                f = f[:, ::-1]
            normals.append((np.full_like(p, np.nan) if n is None else n)[f])
            faces.append(f + sum(map(len, points)))
            points.append(p)
            part.materials.append(self.json["materials"][surface["material"]] if "material" in surface else None)
            both.append(np.full(len(f), bool((part.materials[-1] or {}).get("doubleSided"))))
            part.surfaces.append((surface, f))
            part.painted |= any(a.startswith("COLOR_") for a in has)
        part.points, part.faces, normals = map(np.concatenate, (points, faces, normals))
        part.normals, part.two_sided = None if np.isnan(normals).all() else normals, np.concatenate(both)
        return part


def placement(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    m = np.eye(4)
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * node.get("scale", (1, 1, 1))
    m[:3, 3] = node.get("translation", (0, 0, 0))
    return m


def facing(points, faces):
    """The direction each face points. Its length is twice the area."""
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def on_face(points, a, b, c):
    """The place on each face that is nearest to its point: straight below it, or on one of the three sides."""
    across, sides = np.cross(b - a, c - a), ((a, b), (b, c), (c, a))
    flat = points - across * (((points - a) * across).sum(1) / np.maximum((across ** 2).sum(1), 1e-300))[:, None]
    inside = np.all([(np.cross(q - p, flat - p) * across).sum(1) > 0 for p, q in sides], 0)
    places = [p + (q - p) * np.clip(((points - p) * (q - p)).sum(1) / np.maximum(((q - p) ** 2).sum(1), 1e-300), 0, 1)[:, None] for p, q in sides]
    places = np.where(inside[:, None], flat, places)
    return places[np.linalg.norm(places - points, axis=2).argmin(0), np.arange(len(points))]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-300)


def joined(count, pairs):
    """One number for everything that is connected."""
    group = np.arange(count)
    while True:
        a, b = group[pairs].T
        if (a == b).all():
            return group
        np.minimum.at(group, np.maximum(a, b), np.minimum(a, b))
        while (group[group] != group).any():
            group = group[group]


def spread(counts):
    """Row i repeated counts[i] times, and which repeat each one is."""
    rows = np.repeat(np.arange(len(counts)), counts)
    return rows, np.arange(len(rows)) - np.repeat(np.cumsum(counts) - counts, counts)


def read(paths, only=()):
    """Every part in the files, in order. `only` keeps those that these words name, see `named`."""
    files = [File(path) for path in paths]
    parts = [p for file in files for p in file.parts]
    if len(files) > 1:
        for number, (file, name) in enumerate(zip(files, file_names([file.path for file in files]))):
            for p in file.parts:
                p.above[0], p.path = (number, name), (name, *p.path[1:])
        titled(parts)
    for file in files:
        file.model = parts
    return grouped([parts[n] for n in named(only, parts)]) if only else parts


def file_names(paths):
    """What to call each file: its own name, and where two have the same one, what tells them apart."""
    own = [path.stem for path in paths]
    if len(set(own)) == len(own):
        return own
    apart = told_apart([[path] for path in paths])
    names = [longer if own.count(name) > 1 else name for name, longer in zip(own, apart)]
    return names if len(set(names)) == len(names) else apart


def told_apart(versions):
    """A short name for each version, which is one or more files: their folder if that is enough, or else also their own names, then the folders above."""
    ways = [zip(*([p.name or p.anchor for p in (f.with_suffix(""), *f.parents)] for f in map(Path.resolve, files))) for files in versions]
    levels, kept, names = list(zip(*([" + ".join(sorted(set(some))) for some in way] for way in ways))), [], []
    for depth in (1, 0, *range(2, len(levels))):
        if len(set(levels[depth])) > 1:
            kept = sorted([*kept, depth], reverse=True)
        names = ["/".join(levels[d][n] for d in kept) for n in range(len(versions))]
        if len(set(names)) == len(names):
            return names
    twice = next(files for files, name in zip(versions, names) if names.count(name) > 1)
    raise Unreadable(f"{' + '.join(f.name for f in twice)} is given twice. Give every file or version only once.")


def grouped(parts):
    """Find the part of the asset each belongs to: the topmost node above it, leaving out any that holds all of them. With several files, each file is one."""
    shared = len(commonprefix([p.above for p in parts]))
    for p in parts:
        p.group = p.above[min(shared, len(p.above) - 1)]
    return parts


def meanings(parts):
    """Every word that can be said, with each place it can mean and the numbers of the parts there. A place is the start of a path, and a word is the
    last name in it, or that with those right above it. A whole path from the file on means just its place. Also whether there are several files. The name
    of a single file alone says nothing."""
    ways, several = {}, len({p.path[0] for p in parts}) > 1
    for n, p in enumerate(parts):
        for last in range(not several, len(p.path)):
            for first in range(last + 1):
                ways.setdefault("/".join(p.path[first:last + 1]), {}).setdefault(p.path[:last + 1], []).append(n)
    return {word: {place: there for place, there in places.items() if "/".join(place) == word} or places for word, places in ways.items()}, several


def meant(places):
    """The parts a word means: everything in its place, also what has the same name again inside it. None if it fits several places."""
    most = max(places.values(), key=len)
    return most if set(most) == set().union(*places.values()) else None


def titled(parts):
    """Give every part, and everything that holds parts, the name that all tools print: the shortest one that means all of it and nothing else when it is
    pasted back. The file is only in it where it takes that to tell two places apart."""
    (ways, _), names = meanings(parts), {}
    for p in parts:
        for last in range(1, len(p.path) + 1):
            place = p.path[:last]
            if place not in names:
                words = ["/".join(place[first:]) for first in reversed(range(last))]
                names[place] = next((word for word in words if word in ways and meant(ways[word]) == ways[words[-1]].get(place)), words[-1])
        p.above = [(number, names[p.path[:last]]) for last, (number, _) in enumerate(p.above, 1)]
        p.title, p.among = p.above[-1][1], len(parts)
    grouped(parts)


def named(words, parts):
    """The numbers of the parts that these words name. A name means everything in it: a file, a group or a part. A name that is in several places is
    refused, and the names above it say which one is meant, as in GROUP/PART or FILE/GROUP/PART."""
    (ways, several), found = meanings(parts), set()
    names = {p.path[:last]: name for p in parts for last, (_, name) in enumerate(p.above, 1)}
    known_parts(words, ways, dict.fromkeys(p.title for p in parts), dict.fromkeys(p.group[1] for p in parts), [name for place, name in names.items() if several or place[1:]])
    for word in words:
        some = meant(ways[word])
        if some is None:
            some = {tuple(there): names[place] for place, there in ways[word].items()}
            raise Unreadable(f"{word} is in several places. Say which one: {listed(dict.fromkeys(some.values()))}.")
        found.update(some)
    return sorted(found)


def known_parts(only, names, parts=None, larger=None, every=None):
    """Refuse a name that is not there, and say all parts if they are few, or else the nearest names. If none is near, say the largest things that hold
    the parts, `larger`. `every` has the names of all that parts can be in, and their own."""
    if missing := sorted(set(only).difference(names)):
        parts = list(parts or names)
        near = nearest(missing, every or parts) if len(parts) > FEW else []
        some = near or (larger if larger and len(parts) > FEW else parts)
        raise Unreadable(f"No part named {listed(missing)}. {'Nearest names' if near else 'Parts'}: {listed(some)}.")


def nearest(words, names):
    """The names most like any of these words, the best first. The last name in a path counts alone too, and also when it only has the word in it."""
    def alike(*pair):
        (word, _), (_, name) = ends = [(some.lower(), some.lower().rpartition("/")[2]) for some in pair]
        return max(ALIKE * (word in name), *(SequenceMatcher(None, *some).ratio() for some in zip(*ends)))
    found = {name: max(alike(word, name) for word in words) for name in names}
    return sorted((name for name in found if found[name] >= ALIKE), key=lambda name: -found[name])[:FEW // 2]


def listed(names, most=FEW):
    """A list in a message, which stays short with hundreds of names."""
    names = list(names)
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def many(number, thing):
    return f"{number:,} {thing}{'s' * (number != 1)}"


def at_rest(parts):
    """What the files of these parts hold that a picture of them at rest does not show, in words."""
    for file in {id(p.file): p.file for p in parts if p.file}.values():
        joints = len({joint for skin in file.json.get("skins", ()) for joint in skin["joints"]})
        shapes = max(len(surface.get("targets", ())) for p in file.parts for surface, _ in p.surfaces)
        has = [text for number, text in ((joints, f"a skeleton with {many(joints, 'joint')}"), (len(file.json.get("animations", ())), many(len(file.json.get("animations", ())), "clip")),
                                         (shapes, many(shapes, "face or body shape"))) if number]
        if has:
            yield f"{file.path.name} has {' and '.join(filter(None, [', '.join(has[:-1]), has[-1]]))}. It is shown at rest. To see it move, use glopper tool poses."


def bounds(parts):
    used = np.concatenate([p.points[np.unique(p.faces)] for p in parts])
    return used.min(0), used.max(0)
