"""What moves a rigged model: its joints, its clips and its face shapes. Also saves it in one pose as a plain model.

How a joint turns is told by where its far end goes. An arm that points left can go up, down, front and back, and it can twist around its own
line. So every turn is two numbers for the place its end went to, and one for the twist, all in degrees from rest. They ride along with what the
joint hangs on: a forearm that goes 90 up is square to its upper arm wherever that is.
"""
from dataclasses import dataclass, field
from functools import cached_property

import numpy as np

from join_parts import LISTS, moved, tidied
from model import File, Unreadable, listed, many, nearest, placement, unit
from picture import length

WAYS = {"up": (0, 1, 0), "down": (0, -1, 0), "front": (0, 0, 1), "back": (0, 0, -1), "left": (1, 0, 0), "right": (-1, 0, 0)}
STILL = {"translation": (0, 0, 0), "rotation": (0, 0, 0, 1), "scale": (1, 1, 1)}
CLEAR = 0.8    # how much of a word has to lie along one side of a joint. The four that a joint names itself have 0.86 or more at any angle
UNEVEN = 0.02  # how far from 1 the weights of a point may add up to. Rounding in small numbers stays under it


def around(axis, degrees):
    """Matrices that turn around an axis, clockwise for who looks along it. Several axes, several angles or both."""
    axis, turn = np.asarray(axis, float), np.radians(degrees)[..., None, None]
    x, y, z = np.moveaxis(axis, -1, 0)
    cross = np.stack([0 * x, -z, y, z, 0 * x, -x, -y, x, 0 * x], -1).reshape(*axis.shape[:-1], 3, 3)
    return np.eye(3) + np.sin(turn) * cross + (1 - np.cos(turn)) * cross @ cross


def only_turned(matrices):
    """The turn in these matrices, without what they stretch."""
    u, _, v = np.linalg.svd(matrices)
    return u @ v


@dataclass
class Joint:
    node: int
    name: str
    place: np.ndarray   # at rest
    along: np.ndarray   # from there to its far end, one meter long
    long: float         # how far that is
    holds: float        # how many points hang on it, each by its share
    hangs_on: int = None

    @cached_property
    def sides(self):
        """The two ways its end can go, square to its line, and the words for them and for their opposites. Up is the first one wherever it can be."""
        first, second = (k for k in (1, 2, 0) if k != max((0, 2, 1), key=lambda k: round(abs(self.along[k]), 2)))
        one = unit(np.eye(3)[first] - self.along[first] * self.along)
        two = np.cross(self.along, one)
        two = two * np.sign(two[second])
        words = {1: ("up", "down"), 2: ("front", "back"), 0: ("left", "right")}
        return np.stack([one, two]), (words[first][0], words[second][0], words[first][1], words[second][1])

    def side(self, word):
        """Which of its four sides one of the six words means: the nearest. Limits, poses and what is suggested all go by these sides, so a word means
        the same in each, also on a joint that points at an angle."""
        way = np.array(WAYS[word], float)
        across = self.sides[0] @ way
        k = np.abs(across).argmax()
        if np.linalg.norm(across) < 0.3 or abs(unit(across)[k]) < CLEAR:
            why = f"already points {'the other way from ' if way @ self.along < 0 else ''}{word}" if np.linalg.norm(across) < 0.3 else f"points at an angle where {word} is between two of its ways"
            raise Unreadable(f"{self.name} {why}, so it cannot turn {word}. Use {listed(self.sides[1])} or twist.")
        return int(k + 2 * (across[k] < 0))

    def turn(self, state):
        """The matrix for (one way, the other way, twist), or for a row of them: first the twist, then the end goes to its place."""
        state = np.asarray(state, float)
        far = np.linalg.norm(state[..., :2], axis=-1)
        way = np.where(far[..., None] > 0, state[..., :2], (1, 0)) @ self.sides[0]
        return around(np.cross(self.along, unit(way)), far) @ around(np.broadcast_to(self.along, way.shape), state[..., 2])

    def state(self, turns):
        """Those three numbers for every matrix."""
        end = turns @ self.along
        across = end @ self.sides[0].T
        far = np.degrees(np.arctan2(np.linalg.norm(across, axis=-1), end @ self.along))
        place = unit(across) * far[..., None]
        back = np.swapaxes(self.turn(np.concatenate([place, 0 * far[..., None]], -1)), -1, -2) @ turns
        one = self.sides[0][0]
        side = back @ one
        return np.concatenate([place, np.degrees(np.arctan2(side @ np.cross(self.along, one), side @ one))[..., None]], -1)

    def said(self, state):
        """In words, such as: 90° up, 20° front, twist -30°."""
        words = [f"{abs(x):.0f}° {self.sides[1][k + 2 * (x < 0)]}" for k, x in enumerate(state[:2]) if abs(x) >= 0.5]
        return ", ".join(words + [f"twist {state[2]:.0f}°"] * bool(abs(state[2]) >= 0.5)) or "at rest"


@dataclass
class Pose:
    name: str
    turns: dict = field(default_factory=dict)   # joint name: its three numbers
    moves: dict = field(default_factory=dict)   # joint name: meters it slides, X Y Z
    shapes: dict = field(default_factory=dict)  # name of a face or body shape: how far it is on
    clip: str = None
    time: float = 0
    picture: str | list[str] = None
    crop: tuple = None                          # the piece of the picture to show: left, top, right and bottom, in its pixels
    angle: tuple = None


class Rig:
    def __init__(self, file, lines=None):
        """`file` is a path, or a File that was read. `lines` says for some joints which way they point, where the file alone gives a poor answer."""
        self.file = file if isinstance(file, File) else File(file)
        self.doc, self.nodes = self.file.json, self.file.json.get("nodes", [])
        self.clips = {}
        for number, clip in enumerate(self.doc.get("animations", ()), 1):
            name = " ".join(clip.get("name", "").split()) or f"clip {number}"
            self.clips[f"{name} ({number})" if name in self.clips else name] = clip
        self.joints = self._joints(lines or {})
        self.size = np.linalg.norm(np.ptp(np.concatenate([p.points for p in self.file.parts]), 0))

    def _joints(self, lines):
        """What can turn: the joints of every skeleton and what clips move, or without any of those every node that holds something. By name, what
        holds the others first."""
        numbers = {j for skin in self.doc.get("skins", ()) for j in skin["joints"]}
        numbers |= {c["target"]["node"] for clip in self.clips.values() for c in clip["channels"] if "node" in c["target"] and c["target"]["path"] != "weights"}
        numbers = numbers or {number for p in self.file.parts for number, _ in p.above[1:]}
        holds, middle = np.zeros(len(self.nodes)), np.zeros((len(self.nodes), 3))
        for part in self.file.parts:
            for surface, _ in part.surfaces:
                points, held = self.file.posed(part.node, surface)[0], self.file.held(part.node, surface)
                nodes, joints, much = held or (np.array([part.node]), np.zeros((len(points), 1), int), np.ones((len(points), 1)))
                for k in range(joints.shape[1]):
                    np.add.at(holds, nodes[joints[:, k]], much[:, k])
                    np.add.at(middle, nodes[joints[:, k]], much[:, k, None] * points)
        chain = {}

        def above(number):
            """The nearest joint it hangs on."""
            while (number := self.file.holder.get(number)) is not None:
                if number in numbers:
                    return number
        order = []
        for number in sorted(numbers):
            chain[number], path = above(number), [number]
            while path[-1] is not None and path[-1] not in order:
                path.append(above(path[-1]))
            order += [n for n in reversed(path) if n is not None and n not in order]
        for number in range(len(self.nodes) - 1, -1, -1):  # a part without a joint of its own goes with what it hangs on
            if number not in numbers and holds[number] and (to := above(number)) is not None:
                holds[to], middle[to] = holds[to] + holds[number], middle[to] + middle[number]
        below = {n: [k for k in order if chain[k] == n] for n in order}
        many = {}
        for n in reversed(order):
            many[n] = 1 + sum(many[k] for k in below[n])
        own = {n: " ".join(self.nodes[n].get("name", "").split()) or f"joint {n}" for n in order}
        twice = {name for name in own.values() if list(own.values()).count(name) > 1}
        places, found = {n: self.file.world(n)[:3, 3] for n in order}, {}
        least = 1e-4 * max(np.linalg.norm(np.ptp(np.concatenate([p.points for p in self.file.parts]), 0)), 1e-9)
        for n in order:
            name, up = own[n], chain[n]
            if name in twice:
                name = f"{own[up]}/{name}" if up is not None else name
                name = f"{name} ({n})" if name in found else name
            ends = [k for k in below[n] if np.linalg.norm(places[k] - places[n]) > least]
            before = found[next(k for k in found if found[k].node == up)].along if up is not None else np.array((0, 1.0, 0))
            if name in lines:
                to = np.array(lines[name], float)
            elif len(ends) > 1 and up is not None and chain[up] is not None:  # it goes on the way it came
                to = max((places[k] - places[n] for k in ends), key=lambda way: round(float(unit(way) @ before), 3))
            elif ends:
                to = places[max(ends, key=lambda k: many[k])] - places[n]
            else:
                to = middle[n] / holds[n] - places[n] if holds[n] else 0 * before
            far = np.linalg.norm(to)
            found[name] = Joint(n, name, places[n], to / far if far > least else before, far, holds[n], up)
        return found

    def joint(self, name):
        if name not in self.joints:
            near = nearest([name], list(self.joints))
            raise Unreadable(f"No joint named {name}. {'Nearest names' if near else 'Joints'}: {listed(near or self.joints)}. To see all, use --list.")
        return self.joints[name]

    def clip(self, name):
        if name not in self.clips:
            raise Unreadable(f"No clip named {name}. {'Clips: ' + listed(self.clips) if self.clips else 'The file has no clips'}.")
        return self.clips[name]

    def lasts(self, name):
        """When a clip ends, in seconds."""
        return max(float(self.file._values(s["input"]).max()) for s in self.clip(name)["samplers"])

    @cached_property
    def shapes(self):
        """The nodes that have each face or body shape, and its place in their lists."""
        found = {}
        for part in self.file.parts:
            mesh = self.doc["meshes"][self.nodes[part.node]["mesh"]]
            names = mesh.get("extras", {}).get("targetNames", []) if isinstance(mesh.get("extras"), dict) else []
            for k in range(max(len(s.get("targets", ())) for s in mesh["primitives"])):
                found.setdefault(names[k] if k < len(names) else f"shape {k + 1}", []).append((part.node, k))
        return found

    def moments(self, name, times):
        """Where a clip puts every node it moves at each of these seconds, and how far it turns their shapes on."""
        clip, ways, shapes = self.clip(name), {}, {}
        for channel in clip["channels"]:
            node, what = channel["target"].get("node"), channel["target"]["path"]
            if node is None or what not in (*STILL, "weights"):
                continue
            values = keyed(self.file, clip["samplers"][channel["sampler"]], np.asarray(times, float), what)
            if what == "weights":
                shapes[node] = values
            elif "matrix" in self.nodes[node]:
                raise Unreadable(f"{self.file.path.name} cannot be animated: clip {name} moves a joint stored as a single matrix. Export it with separate position, rotation and scale.")
            else:
                ways.setdefault(node, {})[what] = values
        return {node: placed(*(some.get(what, np.array([self.nodes[node].get(what, STILL[what])], float)) for what in STILL), len(times)) for node, some in ways.items()}, shapes

    def frame(self, joint):
        """How what a joint hangs on is turned at rest."""
        up = self.file.holder.get(joint.node)
        return np.eye(3) if up is None else only_turned(self.file.world(up)[:3, :3])

    def stance(self, pose):
        """Where a pose puts the nodes that move, and how far it turns shapes on, as File takes both."""
        places, shapes = self.moments(pose.clip, [pose.time]) if pose.clip else ({}, {})
        places, shapes = {n: m[0] for n, m in places.items()}, {n: w[0] for n, w in shapes.items()}
        for name in dict.fromkeys([*pose.turns, *pose.moves]):
            joint = self.joint(name)
            rest, frame = placement(self.nodes[joint.node]), self.frame(joint)
            place = places.get(joint.node, rest).copy()
            if name in pose.turns:
                place[:3, :3] = frame.T @ joint.turn(pose.turns[name]) @ frame @ rest[:3, :3]
            if name in pose.moves:
                up = self.file.holder.get(joint.node)
                place[:3, 3] = rest[:3, 3] + np.linalg.solve(np.eye(3) if up is None else self.file.world(up)[:3, :3], pose.moves[name])
            places[joint.node] = place
        for name, much in pose.shapes.items():
            if name not in self.shapes:
                raise Unreadable(f"No face or body shape named {name}. {'Shapes: ' + listed(self.shapes) if self.shapes else 'The file has none'}.")
            for node, k in self.shapes[name]:
                mesh = self.doc["meshes"][self.nodes[node]["mesh"]]
                on = np.array(shapes.get(node, self.nodes[node].get("weights", mesh.get("weights", [0.0] * len(mesh["primitives"][0]["targets"])))), float)
                on[k] = much
                shapes[node] = on
        return places, shapes

    def posed(self, pose):
        """The model in a pose."""
        return File(self.file.path, *self.stance(pose))

    def held(self, part, surface):
        """Which nodes hold each point of a surface, and how much: its joints, or the node of the part itself."""
        count = self.file.json["accessors"][surface["attributes"]["POSITION"]]["count"]
        return self.file.held(part.node, surface) or (np.array([part.node]), np.zeros((count, 1), int), 1.0)

    def about(self, turned):
        """What to say about it beside its poses."""
        return []

    def states(self, joint, places):
        """The three numbers of a joint for each matrix in `places`, where they put its node."""
        frame, rest = self.frame(joint), only_turned(placement(self.nodes[joint.node])[:3, :3])
        return joint.state(frame @ only_turned(places[..., :3, :3]) @ rest.T @ frame.T)


def placed(move, turn, scale, count):
    """Matrices from rows of the three things glTF stores for a node."""
    x, y, z, w = unit(np.broadcast_to(turn, (count, 4))).T
    m = np.tile(np.eye(4), (count, 1, 1))
    m[:, :3, :3] = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                             2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3) * np.reshape(scale, (-1, 1, 3))
    m[:, :3, 3] = move
    return m


def keyed(file, sampler, times, what):
    """What the keys of a clip say at each of these seconds. Before the first and after the last one, that key holds."""
    keys, values, way = file._values(sampler["input"]).ravel(), file._values(sampler["output"]), sampler.get("interpolation", "LINEAR")
    values = values.reshape(len(keys), *((3,) if way == "CUBICSPLINE" else ()), -1)
    after = np.clip(np.searchsorted(keys, times, "right"), 1, max(len(keys) - 1, 1))
    before, after = after - 1, np.minimum(after, len(keys) - 1)
    long = np.maximum(keys[after] - keys[before], 1e-9)
    part = np.clip((times - keys[before]) / long, 0, 1)[:, None]
    if way == "STEP":
        return values[np.where(part[:, 0] >= 1, after, before)]
    if way == "CUBICSPLINE":
        (_, a, leaves), (arrives, b, _) = (np.moveaxis(values[k], 1, 0) for k in (before, after))
        long, square, cube = long[:, None], part ** 2, part ** 3
        return (2 * cube - 3 * square + 1) * a + (cube - 2 * square + part) * long * leaves + (3 * square - 2 * cube) * b + (cube - square) * long * arrives
    a, b = values[before], values[after]
    if what != "rotation":
        return a + (b - a) * part
    near = (a * b).sum(1, keepdims=True)  # turns go evenly along the shorter way
    turn = np.arccos(np.clip(np.abs(near), 0, 1))
    whole = np.sin(turn)
    even = whole < 1e-6
    whole = np.where(even, 1, whole)
    return np.where(even, 1 - part, np.sin((1 - part) * turn) / whole) * a + np.where(even, part, np.sin(part * turn) / whole) * np.where(near < 0, -b, b)


def doubts(file):
    """What is wrong or odd in how the skeletons of a model hold it, in words."""
    said, size = [], np.linalg.norm(np.ptp(np.concatenate([p.points for p in file.parts]), 0))
    for part in file.parts:
        loose, uneven, bent = 0, 0, 0.0
        for surface, _ in part.surfaces:
            held = file.held(part.node, surface)
            if held is None:
                continue
            nodes, joints, much = held
            total = much.sum(1)
            loose, uneven = loose + (total <= 0).sum(), uneven + ((total > 0) & (np.abs(total - 1) > UNEVEN)).sum()
            # At rest every joint should move the points it holds alike, or else the model is not stored in the pose its skeleton was fitted in.
            moves, chief = file.moves(part.node), np.bincount(joints[:, 0], much[:, 0], len(nodes)).argmax()
            stored, points = file._values(surface["attributes"]["POSITION"]), file.posed(part.node, surface)[0]
            bent = max(bent, np.linalg.norm(points - stored @ moves[chief, :3, :3].T - moves[chief, :3, 3], axis=1)[total > 0].max(initial=0))
        if loose:
            said.append(f"{part.title}: {many(int(loose), 'point')} without a joint. They stay behind when the model moves.")
        if uneven:
            said.append(f"{part.title}: the weights of {many(int(uneven), 'point')} do not add up to 1. They are evened out here, but other programs may move these points differently.")
        if bent > 1e-3 * size and not part.file.shapes_on(part.node):
            said.append(f"{part.title}: saved in another pose than its skeleton was fitted in. Points are up to {length(bent)} away from there. Turns count from the saved pose.")
    return said


def left_behind(file):
    """What does not follow the skeleton of a finished rig, in words: a part has to be held by joints, or hang under one."""
    joints = {joint for skin in file.json.get("skins", ()) for joint in skin["joints"]}
    if not joints:
        return [f"{file.path.name} has no skeleton, so nothing can bend it."]

    def hangs(number):
        while number is not None and number not in joints:
            number = file.holder.get(number)
        return number is not None
    loose = [part.title for part in file.parts if any(file.held(part.node, surface) is None for surface, _ in part.surfaces) and not hangs(part.node)]
    return [f"{listed(loose)} {'does' if len(loose) == 1 else 'do'} not follow the skeleton: no weights, and not under a joint."] * bool(loose)


def rigged(file):
    """What a file holds to move its model with, a sentence for each. One about a skeleton comes first."""
    rig, joints = Rig(file), len({joint for skin in file.json.get("skins", ()) for joint in skin["joints"]})
    held = [file.held(part.node, surface) for part in file.parts for surface, _ in part.surfaces]
    most = max((int((some[2] > 0).sum(1).max(initial=0)) for some in held if some), default=0)
    said = [f"The file has a skeleton with {many(joints, 'joint')}{f', at most {most} on one point' if most else ''}."] if joints else []
    said += [f"{'Clips' if len(rig.clips) > 1 else 'Clip'}: {listed(f'{name} ({rig.lasts(name):.2f} s)' for name in rig.clips)}."] if rig.clips else []
    said += [f"Face or body {'shapes' if len(rig.shapes) > 1 else 'shape'}: {listed(rig.shapes)}."] if rig.shapes else []
    return said


class Taken(dict):
    """The new place of everything in a list that is still used. It is copied when it is first asked for."""

    def __init__(self, copy):
        self.copy = copy

    def __missing__(self, old):
        self[old] = self.copy(old)
        return self[old]


def still(file, by=None):
    """The bytes of a plain model of this file as it stands: no skeleton, clips or shapes, but the same parts, names, materials and pictures. `by` is what it says made it."""
    doc, data, views, lists = file.json, [], [], []

    def store(raw, **more):
        views.append({**more, "buffer": 0, "byteOffset": sum(map(len, data)), "byteLength": len(raw)})
        data.append(bytes(raw) + b"\0" * (-len(raw) % 4))
        return len(views) - 1

    def view(old):
        held = doc["bufferViews"][old]
        start = held.get("byteOffset", 0)
        return store(file.bytes[start:start + held["byteLength"]], **{k: v for k, v in held.items() if k not in ("buffer", "byteOffset", "byteLength")})

    def listed_again(old):
        lists.append(moved(doc["accessors"][old], to))
        return len(lists) - 1
    to = {k: range(1 << 40) for k in LISTS} | {"bufferViews": Taken(view), "accessors": Taken(listed_again)}

    def numbers(rows, shape, kind=5126):
        rows = np.asarray(rows, {5126: "<f4", 5125: "<u4"}[kind])
        lists.append({"bufferView": store(rows.tobytes()), "componentType": kind, "count": len(rows), "type": shape,
                      **({"min": rows.min(0).tolist(), "max": rows.max(0).tolist()} if shape == "VEC3" else {})})
        return len(lists) - 1
    kept, nodes, meshes = {n for p in file.parts for n, _ in p.above[1:]}, [], []

    def surface(part, stored, rows):
        has = {what: number for what, number in stored["attributes"].items() if what not in ("POSITION", "NORMAL", "TANGENT") and not what.startswith(("JOINTS_", "WEIGHTS_"))}
        new = moved({k: v for k, v in stored.items() if k != "targets"} | {"attributes": has}, to)
        for what, shape, own in zip(("POSITION", "NORMAL", "TANGENT"), ("VEC3", "VEC3", "VEC4"), file.posed(part.node, stored)):
            if own is not None:
                new["attributes"][what] = numbers(own, shape)
        if np.linalg.det(part.matrix[:3, :3]) < 0:  # its faces are turned around, since the place that mirrored it is gone
            new["indices"] = numbers(rows.ravel(), "SCALAR", 5125)
        return new

    def add(number):
        node = doc["nodes"][number]
        nodes.append({k: v for k, v in node.items() if k in ("name", "extras")})
        own = nodes[-1]
        at = len(nodes) - 1
        for part in (p for p in file.parts if p.node == number):
            mesh = doc["meshes"][node["mesh"]]
            meshes.append({**{k: v for k, v in mesh.items() if k == "name"}, "primitives": [surface(part, *one) for one in part.surfaces]})
            own["mesh"] = len(meshes) - 1
        below = [add(child) for child in node.get("children", []) if child in kept]
        return at if not below else own.update(children=below) or at
    roots = [add(number) for number in file.roots if number in kept]
    same = {k: moved(doc[k], to) for k in ("images", "samplers", "textures", "materials") if k in doc}
    more = {k: doc[k] for k in ("asset", "extensionsUsed", "extensionsRequired", "extensions", "extras") if k in doc}
    more |= {"asset": {**more["asset"], "generator": by}} if by else {}
    return tidied({**more, "scene": 0, "scenes": [{"nodes": roots}], "nodes": nodes, "meshes": meshes, **same, "accessors": lists, "bufferViews": views}, b"".join(data))
