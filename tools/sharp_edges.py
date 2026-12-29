"""Set which edges of a model look smooth and which look sharp, without moving any point.

glopper tool sharp-edges MODEL.glb --out NEW.glb --angle 35
glopper tool sharp-edges MODEL.glb --out NEW.glb --angle 35 --sharp 0.2 0 0.1 0.2 0.4 0.1 --smooth-in -0.1 0 -0.1 0.1 0.1 0.1
glopper tool sharp-edges MODEL.glb --out NEW.glb --only Lid --angle 50 --replace

Pick edges in three ways, alone or together. A line wins over a box, and both win over --angle:
  --angle                every edge where the surface turns more than this many degrees is sharp, and all others are smooth
  --sharp-in --smooth-in every edge with both ends inside a box, given by two opposite corners
  --sharp --smooth       the edges along a line, from each place to the next. Two places are enough for a straight line.
                         For a loop, give a few places around it and the first one again at the end
Read places from glopper tool turnaround-sheet --ruler --triangles. Each one goes to the nearest point of the mesh.
Repeat an option for more lines or boxes.

If a part already says which edges are smooth or sharp, --angle leaves it alone and names it. Most 3D programs write
this on every export, even when nobody picked anything. Add --replace to choose again by angle, together with --only if
some parts should keep theirs. Lines and boxes always change only the edges they name, leaving the rest untouched.

To try another angle, start again from the first file and give everything at once.

Limits:
  - a sharp line fades out where it ends in the middle of a smooth surface, so a single edge there shows nothing
  - an edge between two faces that lie flat looks the same either way
  - points at one place count as one, so cuts for texture coordinates stay smooth. Points a hair apart are an open edge and cannot be smoothed across
"""
import hold_back  # noqa: F401, before NumPy

import heapq
from pathlib import Path

import numpy as np

from build_clay import glb, save
from join_parts import KNOWN
from model import KINDS, WIDTH, File, Unreadable, bounds, facing, joined, listed, named, spread, unit
from picture import length, options, spare, start

SAME = np.cos(np.radians(1))  # normals closer than this look like one
POINTS, CORNERS = 34962, 34963  # glTF's numbers for the two kinds of lists
REACH = 0.05  # how far a named place can be from the mesh, as a share of the model's size


class Mesh:
    """One part's faces in place, and every two of them that meet at an edge. A corner is a number in the flattened faces."""

    def __init__(self, part):
        self.part, (self.points, self.faces) = part, part.places
        out = facing(self.points, self.faces)
        self.way = unit(out)
        a, b, c = self.points[self.faces].transpose(1, 0, 2)
        turn = np.stack([np.arccos(np.clip((unit(q - p) * unit(r - p)).sum(1), -1, 1)) for p, q, r in ((a, b, c), (b, c, a), (c, a, b))], 1)
        # A large face counts more, so flat areas stay flat. A wide corner does too, so it makes no difference how a flat side is split.
        self.weighted = (out[:, None] * turn[..., None]).reshape(-1, 3)
        place, start = self.faces.ravel(), np.arange(self.faces.size)
        stop = start - start % 3 + (start + 1) % 3
        low, high = np.sort([place, place[stop]], 0)
        edge = np.unique(low * len(self.points) + high, return_inverse=True)[1]
        count, order = np.bincount(edge), np.argsort(edge, kind="stable")
        row, step = spread(count[edge])
        other = order[(np.cumsum(count) - count)[edge[row]] + step]
        some = (row < other) & (low[row] != high[row])
        row, other = row[some], other[some]
        along = place[row] == place[other]  # both run the same way, as where one of them is flipped
        self.ends = np.stack([low[row], high[row]], 1)
        self.edge, self.level = edge[row], (self.way[row // 3] * self.way[other // 3]).sum(1)
        self.corners = np.stack([np.stack([row, np.where(along, other, stop[other])], 1), np.stack([stop[row], np.where(along, stop[other], other)], 1)], 1)

    def alike(self, shading):
        """For both ends of every edge, whether its two faces are shaded the same there."""
        return (shading[self.corners[..., 0]] * shading[self.corners[..., 1]]).sum(2) > SAME

    def shade(self, shading, smooth):
        """Shading for every corner where only these ends of edges are smooth, and which corners now share theirs with others than before."""
        count, own = self.faces.size, np.repeat(self.way, 3, 0)
        before, after = (joined(count, self.corners[some]) for some in (self.alike(shading), smooth))
        both = np.unique(before * count + after, return_inverse=True)[1]
        size = [np.bincount(some)[some] for some in (before, after, both)]

        def total(group):
            return np.stack([np.bincount(group, along)[group] for along in self.weighted.T], 1)
        mean, most = total(after), np.bincount(after, np.linalg.norm(self.weighted, axis=1))[after]
        # Where faces cancel out, such as both sides of a sheet, each keeps its own way. A face without a size takes the way of those around it.
        mean = np.where((np.linalg.norm(mean, axis=1) > 1e-6 * most)[:, None], mean, own)
        for other in (total(self.faces.ravel()), np.array([0.0, 1, 0])):
            mean = np.where(mean.any(1)[:, None], mean, other)
        return unit(mean), (size[0] != size[2]) | (size[1] != size[2])

    def line(self, spots):
        """The edges from each of these points to the next, the shortest way along the mesh. An edge where it is flat counts as three times as long, so the way goes around a flat end and not across it."""
        long = np.linalg.norm(np.subtract(*self.points[self.ends].transpose(1, 0, 2)), axis=1) * np.where(self.level > SAME, 3, 1)
        beside = {}
        for n, ((a, b), far) in enumerate(zip(self.ends.tolist(), long.tolist())):
            beside.setdefault(a, []).append((b, far, n))
            beside.setdefault(b, []).append((a, far, n))
        found = []
        for begin, end in zip(spots, spots[1:]):
            waiting, came, done = [(0.0, begin, None, None)], {}, set()
            while waiting:
                far, at, back, edge = heapq.heappop(waiting)
                if at in done:
                    continue
                done.add(at)
                came[at] = back, edge
                if at == end:
                    break
                for there, more, n in beside.get(at, ()):
                    if there not in done:
                        heapq.heappush(waiting, (far + more, there, at, n))
            if end not in came:
                return None
            while end != begin:
                end, edge = came[end]
                found.append(edge)
        return np.isin(self.edge, self.edge[found])

    def box(self, low, high):
        """The edges with both ends in this box."""
        return ((self.points >= low) & (self.points <= high)).all(1)[self.ends].all(1)


def line_at(meshes, places, reach):
    """The mesh that this line lies on, and its edges."""
    if len(places) < 6 or len(places) % 3 or not np.isfinite(places).all():
        raise Unreadable("Give two or more places after --sharp or --smooth, each as X Y Z.")
    places, best = np.reshape(places, (-1, 3)), (np.inf, None, None)
    for mesh in meshes:
        far = np.linalg.norm(mesh.points[:, None] - places, axis=2)
        if far.min(0).max() < best[0]:
            best = far.min(0).max(), mesh, far.argmin(0)
    far, mesh, spots = best
    said = " to ".join(" ".join(f"{x:g}" for x in place) for place in places)
    if far > reach:
        raise Unreadable(f"The line {said} is {length(far)} away from the nearest points of the mesh. Read the places again with glopper tool turnaround-sheet --ruler --triangles.")
    if (spots[1:] == spots[:-1]).any():
        raise Unreadable(f"Two places on the line {said} go to the same point of the mesh. Give places farther apart.")
    found = mesh.line(spots.tolist())
    if found is None:
        raise Unreadable(f"No edges of {mesh.part.title} lead along {said}, because those points lie on separate shapes. Give a separate line for each shape.")
    return mesh, found


def chosen_by_hand(args, meshes, reach):
    """What the lines and boxes say for every mesh: 1 for smooth, -1 for sharp and 0 for nothing. Lines win."""
    boxes, lines = ([np.zeros(len(mesh.ends), int) for mesh in meshes] for _ in range(2))

    def put(says, n, edges, what):
        if (says[n][edges] == -what).any():
            raise Unreadable(f"An edge of {meshes[n].part.title} is named as both sharp and smooth. Name it only once.")
        says[n][edges] = what
    for what, some, spans in ((-1, args.sharp, args.sharp_in), (1, args.smooth, args.smooth_in)):
        for places in some:
            mesh, edges = line_at(meshes, places, reach)
            put(lines, meshes.index(mesh), edges, what)
        for span in spans:
            low, high = np.sort(np.reshape(span, (2, 3)), 0)
            inside = [mesh.box(low, high) for mesh in meshes]
            if not any(edges.any() for edges in inside):
                raise Unreadable(f"No edge lies inside the box {' '.join(f'{x:g}' for x in span)}. Widen the box so both ends of the edge sit inside it.")
            for n, edges in enumerate(inside):
                put(boxes, n, edges, what)
    return [np.where(line, line, box) for line, box in zip(lines, boxes)]


def stored(file, surface):
    """The normals a file has for every corner of a surface, NaN where it says none, and which point of the file each corner is."""
    has = surface["attributes"]
    count = file.json["accessors"][has["POSITION"]]["count"]
    rows = file._values(surface["indices"]).ravel() if "indices" in surface else np.arange(count)
    normals = file._values(has["NORMAL"]) if "NORMAL" in has else np.full((count, 3), np.nan)
    normals[~(np.linalg.norm(normals, axis=1) > 0)] = np.nan
    return normals[rows], rows


def across(ways, turn):
    """Rows of directions through one matrix, or each through its own."""
    return ways @ turn if turn.ndim == 2 else np.einsum("ni,nij->nj", ways, turn)


def rewritten(doc, data, surface, normals, rows):
    """Give a surface these normals, one for every corner. A point is split where they differ, along with everything it holds."""
    normals = normals.astype("<f4") + 0  # leaves only one kind of zero
    key = np.concatenate([rows.astype(">u4").view("u1").reshape(-1, 4), normals.view("u1").reshape(-1, 12)], 1)
    _, first, corner = np.unique(key.view("V16"), return_index=True, return_inverse=True)

    def add(values, target, **more):
        """A new list of numbers in the file. Every row is filled up to a multiple of 4 bytes, as glTF asks."""
        view = {"buffer": 0, "byteOffset": len(data), "byteLength": 0, "target": target}
        held = values.view("u1").reshape(len(values), -1)
        if target == POINTS:
            held = np.pad(held, ((0, 0), (0, -held.shape[1] % 4)))
            view["byteStride"] = held.shape[1]
        data.extend(held.tobytes())
        view["byteLength"] = len(data) - view["byteOffset"]
        data.extend(b"\0" * (-len(data) % 4))
        doc["bufferViews"].append(view)
        doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "count": len(values), **more})
        return len(doc["accessors"]) - 1
    has = {}
    for name, number in surface["attributes"].items():
        if name in ("NORMAL", "TANGENT"):  # tangents belong to the old normals, and a viewer works them out where there are none
            continue
        like = {k: v for k, v in doc["accessors"][number].items() if k not in ("bufferView", "byteOffset", "count", "min", "max")}
        values = numbers(doc, data, number)[rows[first]]
        has[name] = add(values, POINTS, **like, **({"min": values.min(0).tolist(), "max": values.max(0).tolist()} if name == "POSITION" else {}))
    has["NORMAL"] = add(normals[first], POINTS, componentType=5126, type="VEC3")
    small = len(first) < 65535
    surface |= {"attributes": has, "indices": add(corner.astype("<u2" if small else "<u4"), CORNERS, componentType=5123 if small else 5125, type="SCALAR")}


def numbers(doc, data, number):
    """A list of numbers as it is stored."""
    a = doc["accessors"][number]
    view, kind, width = doc["bufferViews"][a["bufferView"]], np.dtype(KINDS[a["componentType"]]), WIDTH[a["type"]]
    return np.ndarray((a["count"], width), kind, bytes(data), view.get("byteOffset", 0) + a.get("byteOffset", 0), (view.get("byteStride", width * kind.itemsize), kind.itemsize))


def tidied(doc, data):
    """The file without the lists that nothing uses any more."""
    def keep(name, uses):
        used = sorted({holder[key] for holder, key in uses})
        for holder, key in uses:
            holder[key] = used.index(holder[key])
        doc[name] = [doc[name][n] for n in used]
    surfaces = [surface for mesh in doc["meshes"] for surface in mesh["primitives"]]
    keep("accessors", [*((s["attributes"], name) for s in surfaces for name in s["attributes"]), *((s, "indices") for s in surfaces if "indices" in s),
                       *((skin, "inverseBindMatrices") for skin in doc.get("skins", []) if "inverseBindMatrices" in skin),
                       *((s, key) for a in doc.get("animations", []) for s in a["samplers"] for key in ("input", "output"))])
    keep("bufferViews", [(thing, "bufferView") for thing in [*doc["accessors"], *doc.get("images", [])] if "bufferView" in thing])
    kept = bytearray()
    for view in doc["bufferViews"]:
        start = view.get("byteOffset", 0)
        view["byteOffset"] = len(kept)
        kept += data[start:start + view["byteLength"]]
        kept += b"\0" * (-len(kept) % 4)
    return glb(doc, bytes(kept))


def sharp_edges(args):
    if args.out.suffix.lower() != ".glb":
        raise Unreadable("Name the model something.glb.")
    spare(args.out, args.model)
    by_hand = [args.sharp, args.smooth, args.sharp_in, args.smooth_in]
    if args.angle is None and not any(by_hand):
        raise Unreadable("Say which edges to set: --angle for all of them, or --sharp, --smooth, --sharp-in or --smooth-in for some.")
    if args.angle is not None and not 0 <= args.angle < 180:
        raise Unreadable("--angle must be from 0 to less than 180 degrees.")
    if args.replace and args.angle is None:
        raise Unreadable("--replace chooses every edge again by angle, so it needs --angle.")
    file = File(args.model)
    doc, data = file.json, bytearray(file.bytes)
    if other := [e for e in doc.get("extensionsUsed", []) if not KNOWN.fullmatch(e)] + ["sparse data"] * any("sparse" in a for a in doc["accessors"]):
        raise Unreadable(f"{args.model.name} has {listed(other)}, which this tool cannot carry over. Export it again without that.")
    if any("targets" in surface for mesh in doc["meshes"] for surface in mesh["primitives"]):
        raise Unreadable(f"{args.model.name} has shape keys, which belong to its old edges. Set the edges first and add the shape keys afterwards.")
    meshes = [Mesh(file.parts[n]) for n in (named(args.only, file.parts) if args.only else range(len(file.parts)))]
    says = chosen_by_hand(args, meshes, REACH * np.ptp(bounds([mesh.part for mesh in meshes]), 0).max())

    held, touched, kept, quiet, words = {}, {}, [], [], []
    for mesh, hand in zip(meshes, says):
        part, number = mesh.part, doc["nodes"][mesh.part.node]["mesh"]
        surfaces = doc["meshes"][number]["primitives"]
        if number not in held:
            held[number], rows = (np.concatenate(some) for some in zip(*(stored(file, surface) for surface in surfaces)))
            touched[number] = np.zeros(len(rows), bool)
        way, turn = part.matrix[:3, :3], np.arange(mesh.faces.size)
        carried = [file.carried(part.node, surface) for surface in surfaces]
        if any(some is not None for some in carried):  # the joints put each point in its place, so its normals turn with it
            way = np.concatenate([np.broadcast_to(file.world(part.node)[:3, :3], (3 * len(rows), 3, 3)) if some is None else some[rows.ravel(), :, :3] for some, (_, rows) in zip(carried, part.surfaces)])
        elif np.linalg.det(way) < 0:  # the reader turned these faces around
            turn = turn.reshape(-1, 3)[:, ::-1].ravel()
        local = held[number][turn]
        free = np.isnan(local).any(1).reshape(-1, 3).any(1) | (args.replace and not touched[number].any())
        shading = np.where(np.repeat(free, 3)[:, None] & np.isnan(local), np.repeat(mesh.way, 3, 0), unit(across(local, np.linalg.inv(way))))
        was = mesh.alike(shading)
        smooth = was.copy()
        if args.angle is not None:
            both = free[mesh.corners[:, 0] // 3].all(1)
            smooth[both] = (mesh.level[both] > np.cos(np.radians(args.angle)) - 1e-9)[:, None]
            if not free.all() and not touched[number].any():
                kept.append(part.title)
        smooth[hand != 0] = hand[hand != 0, None] > 0
        made, change = mesh.shade(shading, smooth)
        change |= np.repeat(free, 3) & (args.angle is not None or hand.any())
        shading = np.where(change[:, None], made, shading)
        held[number][turn[change]] = unit(across(shading[change], way if way.ndim == 2 else way[change]))
        touched[number][turn[change]] = True

        def edges(some):
            return len(np.unique(mesh.edge[some]))
        now, was = mesh.alike(shading).all(1), was.all(1)
        if (now == was).all() and change.any() and not hand.any():
            quiet.append(part.title)
        elif change.any() or hand.any():
            unseen = edges(now & (hand < 0)) + edges(~now & (hand > 0))
            words.append(f"{part.title}: {edges(was & ~now):,} became sharp and {edges(~was & now):,} smooth. Now {edges(~now):,} are sharp and {edges(now):,} smooth."
                         + f" Named edges with no visible change: {unseen:,} (a sharp line fades out where it ends, and flat places have no edge to see)." * bool(unseen))
    changed = {number for number, some in touched.items() if some.any()}
    asked = f"--angle left these alone, because the file already says which of their edges are smooth or sharp: {listed(kept)}. Add --replace to choose again by angle."
    if not changed:
        raise Unreadable(asked if kept else "Nothing changed, so no file was written. " + " ".join(words))
    for number in changed:
        start = 0
        for surface in doc["meshes"][number]["primitives"]:
            normals, rows = stored(file, surface)
            some = slice(start, start + len(rows))
            start += len(rows)
            if touched[number][some].any():
                rewritten(doc, data, surface, held[number][some], rows)
    save(args.out, tidied(doc, data))
    if quiet:
        words.append(f"No edge looks different in {listed(quiet)}.")
    along = [p.title for p in file.parts if doc["nodes"][p.node]["mesh"] in changed and p.node not in [mesh.part.node for mesh in meshes]]
    if along:
        words.append(f"Also changed, because they share the same mesh: {listed(along)}.")
    return "\n".join([f"{args.out}:", *words, *([asked] if kept else [])])


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("model", type=Path, metavar="MODEL.glb")
    ap.add_argument("--out", type=Path, required=True, metavar="NEW.glb")
    ap.add_argument("--angle", type=float, metavar="DEGREES", help="make every edge sharp where the surface turns more than this, and all others smooth. Try 30 to 40 first")
    for name in ("sharp", "smooth"):
        ap.add_argument(f"--{name}", type=float, nargs="+", action="append", default=[], metavar="X Y Z", help=f"make the edges from each of these places to the next {name} (repeat for more lines)")
        ap.add_argument(f"--{name}-in", type=float, nargs=6, action="append", default=[], metavar=("X", "Y", "Z", "X", "Y", "Z"), help=f"make every edge with both ends inside this box {name} (repeat for more boxes)")
    ap.add_argument("--only", nargs="+", default=[], metavar="PART", help="change only these parts. Give a group or part, or GROUP/PART if a name is in several places")
    ap.add_argument("--replace", action="store_true", help="also choose again by angle where the file already says which edges are smooth or sharp")
    start(sharp_edges, ap)
