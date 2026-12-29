"""Join separate GLB files into one model, or extract selected parts of one GLB into their own file.

glopper tool join-parts BODY.glb COAT.glb --out WHOLE.glb
glopper tool join-parts FITTED.glb --only Head "Eye L" "Eye R" --out Head.glb

Nothing moves or changes: positions, shapes, normals, names and materials stay untouched.

Joining names each part after its file and preserves its contents; place every part in its final position first.

--only extracts named parts from one file (e.g. saving Head, Body, Hands and Feet from a whole fitted person) without
modifying the source file. Use part names from glopper tool file-summary. Marks files pointing "model" at the whole
figure keep working on extracted parts—points on omitted parts are skipped and reported.
"""
import hold_back  # noqa: F401, before NumPy

import re
from pathlib import Path

from build_clay import glb, save
from model import Unreadable, contents, listed, read
from picture import options, start

# Which list in the file a number under each of these names is a place in.
PLACE_IN = {"bufferView": "bufferViews", "camera": "cameras", "children": "nodes", "index": "textures", "indices": "accessors",
            "material": "materials", "mesh": "meshes", "sampler": "samplers", "source": "images",
            "inverseBindMatrices": "accessors", "input": "accessors", "output": "accessors"}
LISTS = sorted(set(PLACE_IN.values()))
MATERIALS = ("anisotropy|clearcoat|diffuse_transmission|dispersion|emissive_strength|ior|iridescence|pbrSpecularGlossiness|retroreflection|sheen|specular|"
             "transmission|unlit|volume")  # a new one can name its pictures in a way we would not find
KNOWN = re.compile(f"KHR_materials_({MATERIALS})|KHR_mesh_quantization|KHR_texture_(transform|basisu)|EXT_texture_(webp|avif)")  # these add no other numbers
HARMLESS = re.compile(KNOWN.pattern + "|KHR_materials_variants|KHR_lights_punctual|EXT_mesh_gpu_instancing")  # all numbers of these are in `PLACE_IN`, or no place in its lists


def moved(thing, to, key=None):
    """A piece of a file's description, with every number that is a place in a list changed to the new place."""
    if isinstance(thing, dict):
        return {k: v if k == "extras" else moved(v, to, "indices" if key in ("attributes", "targets") else k) for k, v in thing.items()}
    if isinstance(thing, list):
        return [moved(v, to, key) for v in thing]
    return to[PLACE_IN[key]][thing] if type(thing) is int and key in PLACE_IN else thing


def in_scene(path, doc, size):
    """What the file shows: its scene and the numbers of all nodes in it. Refuses what cannot come along."""
    extra = {*doc.get("extensionsUsed", []), *doc.get("extensionsRequired", []), *doc.get("extensions", {})}
    for found, what in ((doc.get("animations"), "an animation"), (doc.get("skins"), "a skeleton"), (len(doc.get("scenes", [])) > 1, "several scenes"),
                        (any(not i.get("uri", "data:").startswith("data:") for i in doc.get("images", [])), "a picture in another file"),
                        *((not KNOWN.fullmatch(e), e) for e in sorted(extra))):
        if found:
            raise Unreadable(f"{path.name} has {what}, which cannot be carried over. Re-export without it.")
    if any(v["buffer"] or v.get("byteOffset", 0) + v["byteLength"] > size for v in doc.get("bufferViews", [])):
        raise Unreadable(f"{path.name} is not a complete GLB file.")
    nodes = doc.get("nodes", [])
    below = {c for n in nodes for c in n.get("children", [])}
    scene = doc["scenes"][0] if doc.get("scenes") else {"nodes": [n for n in range(len(nodes)) if n not in below]}
    shown = list(scene.get("nodes", []))
    for at, n in enumerate(shown):  # grows as it goes, until everything in the scene is in it
        if n in shown[:at]:
            raise Unreadable(f"{path.name} lists node {n} twice.")
        shown += nodes[n].get("children", [])
    return scene, shown


def count_triangles(path, doc, shown):
    nodes, triangles = doc.get("nodes", []), 0
    for surface in (s for n in shown if "mesh" in nodes[n] for s in doc["meshes"][nodes[n]["mesh"]]["primitives"]):
        count = doc["accessors"][surface["indices"] if "indices" in surface else surface["attributes"]["POSITION"]]["count"]
        triangles += {4: count // 3, 5: count - 2, 6: count - 2}.get(surface.get("mode", 4), 0)
    if not triangles:
        raise Unreadable(f"{path.name} has no surface in it.")
    return triangles


def add(whole, start, path, doc, size):
    """Put one file's description into the whole. Its numbers go in from `start` on. Returns how many triangles it has."""
    scene, shown = in_scene(path, doc, size)
    triangles = count_triangles(path, doc, shown)
    to = {k: range(len(whole[k]), len(whole[k]) + len(doc.get(k, []))) for k in LISTS}
    materials = moved(doc.get("materials", []), to)
    for material in materials:  # the same material in several files is listed once
        whole["materials"] += [material] if material not in whole["materials"] else []
    to["materials"] = [whole["materials"].index(m) for m in materials]
    doc["bufferViews"] = [{**v, "byteOffset": start + v.get("byteOffset", 0)} for v in doc["bufferViews"]]
    for k in set(LISTS) - {"materials"}:
        whole[k] += moved(doc.get(k, []), to)
    asset = doc.get("asset", {})
    extras = {k: v["extras"] for k, v in (("file", doc), ("asset", asset), ("scene", scene)) if "extras" in v}
    whole["scenes"][0]["nodes"].append(len(whole["nodes"]))
    whole["nodes"].append({"name": path.stem, "children": moved(scene["nodes"], to, "children"), **({"extras": extras} if extras else {})})
    rights = dict.fromkeys(line for a in (whole["asset"], asset) for line in a.get("copyright", "").splitlines())
    whole["asset"] |= {"copyright": "\n".join(rights)} if rights else {}
    for k in ("extensionsUsed", "extensionsRequired"):
        whole[k] = sorted({*whole[k], *doc.get(k, [])})
    return triangles


def join_parts(paths, out):
    """Join the files, save the whole, and say what was made."""
    if out.suffix.lower() != ".glb":
        raise Unreadable("Output --out must end in .glb.")
    whole, data, triangles = {k: [] for k in (*LISTS, "extensionsUsed", "extensionsRequired")} | {"asset": {"version": "2.0"}, "scenes": [{"nodes": []}]}, b"", 0
    for number, path in enumerate(paths):
        if path.stem in [p.stem for p in paths[:number]]:
            raise Unreadable(f"Two files are named {path.stem}. Rename one (each part takes its file name).")
        doc, numbers = contents(path)
        try:
            triangles += add(whole, len(data), path, doc, len(numbers))
        except (AttributeError, KeyError, IndexError, TypeError, ValueError) as e:
            raise e if isinstance(e, Unreadable) else Unreadable(f"{path.name} is damaged: {e!r}.") from None
        data += numbers + b"\0" * (-len(numbers) % 4)
    save(out, tidied({"scene": 0, **{k: v for k, v in whole.items() if v}}, data), *paths)
    return f"{out}: {len(paths)} {'part' if len(paths) == 1 else 'parts'}, {triangles:,} triangles."


def used(thing, key=None):
    """Every number in a piece of a file's description that is a place in a list, with the list."""
    if isinstance(thing, dict):
        for k, v in thing.items():
            if k != "extras":
                yield from used(v, "indices" if key in ("attributes", "targets") else k)
    elif isinstance(thing, list):
        for v in thing:
            yield from used(v, key)
    elif type(thing) is int and key in PLACE_IN:
        yield PLACE_IN[key], thing


def needed(lists, waiting, numbers):
    """What these places in the lists need, and all that needs in turn: the lists with nothing else in them, where each place went, and the bytes."""
    found, waiting = {k: set() for k in LISTS}, list(waiting)
    while waiting:
        what, n = waiting.pop()
        if n not in found[what]:
            found[what].add(n)
            waiting += used(lists[what][n])
    to = {k: {n: i for i, n in enumerate(sorted(some))} for k, some in found.items()}
    whole, data = {k: moved([lists[k][n] for n in sorted(found[k])], to) for k in LISTS}, bytearray()
    for view in whole["bufferViews"]:
        start = view.get("byteOffset", 0)
        view["byteOffset"] = len(data)
        data += numbers[start:start + view["byteLength"]]
        data += b"\0" * (-len(data) % 4)
    return whole, to, bytes(data)


def tidied(doc, numbers):
    """The bytes of a GLB without what nothing in it uses, such as the meshes from before a change. Some programs load those as well."""
    if not all(HARMLESS.fullmatch(e) for e in doc.get("extensionsUsed", [])):  # another one can name places we would not find
        return glb(doc, numbers)
    skins, moves = doc.get("skins", []), [a["samplers"] for a in doc.get("animations", [])]
    whole, to, data = needed({k: doc.get(k, []) for k in LISTS}, [*(("nodes", n) for n in range(len(doc["nodes"]))), *used(skins), *used(moves)], numbers)
    more = {"skins": moved(skins, to), "animations": [{**a, "samplers": moved(some, to)} for a, some in zip(doc.get("animations", []), moves)]}
    return glb({**{k: v for k, v in doc.items() if k not in (*whole, *more)}, **{k: v for k, v in {**whole, **more}.items() if v}}, data)


def take_parts(path, only, out):
    """Save the parts that these words name as a file of their own, with the nodes above them, which hold their places."""
    if out.suffix.lower() != ".glb":
        raise Unreadable("Output --out must end in .glb.")
    doc, numbers = contents(path)
    parts = read([path], only)
    try:
        scene, shown = in_scene(path, doc, len(numbers))
        taken, above = {part.node for part in parts}, {c: n for n in shown for c in doc["nodes"][n].get("children", [])}
        kept = set(taken)
        for n in taken:
            while n in above:
                kept.add(n := above[n])
        nodes = {n: {**doc["nodes"][n], "children": [c for c in doc["nodes"][n].get("children", []) if c in kept]} for n in sorted(kept)}
        nodes = {n: {k: v for k, v in node.items() if (k != "children" or v) and (k != "mesh" or n in taken)} for n, node in nodes.items()}
        lists = {**{k: dict(enumerate(doc.get(k, []))) for k in LISTS}, "nodes": nodes}
        whole, to, data = needed(lists, [("nodes", n) for n in nodes], numbers)
        whole["scenes"] = [{**scene, "nodes": [to["nodes"][n] for n in scene["nodes"] if n in kept]}]
        rest = {k: v for k, v in doc.items() if k not in (*whole, "buffers")}
        triangles = count_triangles(path, whole, range(len(whole["nodes"])))
    except (AttributeError, KeyError, IndexError, TypeError, ValueError) as e:
        raise e if isinstance(e, Unreadable) else Unreadable(f"{path.name} is damaged: {e!r}.") from None
    save(out, glb({**rest, "scene": 0, **{k: v for k, v in whole.items() if v}}, data), path)
    return f"{out}: {listed([part.title for part in parts])} from {path.name}, {triangles:,} triangles."


def run(args):
    if args.only and len(args.models) > 1:
        raise Unreadable("Pass only one model file with --only.")
    return take_parts(args.models[0], args.only, args.out) if args.only else join_parts(args.models, args.out)


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("models", type=Path, nargs="+", metavar="PART.glb")
    ap.add_argument("--only", nargs="+", default=[], metavar="PART", help="extract only these parts from one file instead of joining")
    ap.add_argument("--out", type=Path, required=True, metavar="WHOLE.glb")
    start(run, ap)
