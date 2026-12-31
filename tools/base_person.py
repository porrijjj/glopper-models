"""Write a realistic adult woman or man in plain clay with pre-filled model marks, ready to fit to pictures.

glopper tool base-person woman --height 1.72 --marks marks.json --out woman.glb

Use at the start of Blockout. Outputs a bald, bare figure in neutral pose (open arms, relaxed hands, slightly bent elbows
and knees, flat feet, calm face; meters, Y up, +Z front, on the ground) in 8 closed parts: Head (with neck), Eye L, Eye R,
Body, Hand L, Hand R, Foot L, Foot R (L = person's own left).

The marks file already fills in model points and lines (they follow the reshaped mesh, so the same file works in glopper
tool reference-overlay).

  1. Run this tool and open the point-map picture named in its output.
  2. Add your pictures under "pictures" in marks.json with pixels for every visible named point and line (see glopper tool
     fit-to-marks --help). Unused model names can stay.

       {"file": "side.png", "angle": [90, 0], "points": {"nose tip": [214, 388], "ear lobe L": [402, 431]},
        "lines": {"jaw L": [[398, 440], [371, 497], [240, 561]]}, "outline": [[230, 300], [214, 388], [231, 402]]}

  3. Fit the whole figure at once so the neck stays joined:
     glopper tool fit-to-marks woman.glb --marks marks.json --solid "Eye L" "Eye R" --out fitted.glb --show fit.png
  4. Extract parts from the fitted figure to review each alone:
     glopper tool join-parts fitted.glb --only Head "Eye L" "Eye R" --out Head.glb

Keep the step-1 file unchanged (marks track from it). The same marks file works on both the fitted figure and each
extracted part in glopper tools reference-overlay, turnaround-sheet and hair-mass.

Marking rules:

  - Mix head close-ups and full-figure pictures in the same marks file.
  - Mark arms and legs only when posed like the base; fitting cannot rotate joints, so hanging arms or a wide stance squeeze
    the whole body. In any other pose, mark only head and trunk.
  - Omit head points from a full-figure picture if the head turns relative to the body.
  - Mark "brow ridge" on the bone where forehead turns under toward the eye, never the eyebrow. Skip it if hair hides it:
    even 2 mm off makes a calm face stern.
  - Trace "nose wing" along the crease from the top of the nostril's side, around its back, to its bottom: points alone
    flatten it.
  - Trace "nostril" on the first fit (Blockout too; skipping leaves openings ~2 mm low) in every picture showing it—front,
    side or angled (below helps, not needed; set "angle", e.g. [0, -40]). Front: both; side: near; angled: near, plus far
    if over half shows (follow the visible edge even if the tip hides its inner edge; skip slivers). Upper edge (key): where
    the wing ends above it; lower: the rim where skin turns in, not shadow fade. Order: near nose tip, out along wing, around
    back, back along middle. Trace "nose wing" too where its crease shows (wing sets width; nostril sets opening height).
  - From below, place "chin bottom" and "jaw" where the chin turns under, not on the throat shadow.
  - Set "angle" on high/low views, plus lens for close photos (e.g. [0, -14, 0, 25]). A bent nose means wrong turn; one
    angled view alone leaves the profile guessed.
  - Never mark "shoulder", "elbow", "wrist", "hip", "knee" or "ankle" on pictures: they sit inside the limbs for other tools.

Re-run to change --height: your "pictures" stay, while model points and lines are rewritten.

Limits: two average-build adults only (no hair, brows, lashes or teeth). Children, aged skin, heavy or very muscular
builds, and stylized heads need extra hand shaping.
"""
import hold_back  # noqa: F401, before NumPy

import json
import os
from pathlib import Path

import numpy as np

from build_clay import opened, pack, save
from model import Unreadable, facing, unit
from picture import length, options, start

PEOPLE = Path(__file__).parent.parent / "people" / "people.npz"
MARKS = PEOPLE.with_name("marks.json")
NAMES = PEOPLE.parent.parent / "explained" / "base-person-names.png"
CREDIT = "Based on Human Base Meshes by the Blender community, CC0 1.0 (https://www.blender.org/download/demo-files/)"
STEP = 5e-6    # meters. Places are stored as whole numbers of these, so neighbors end at the very same places
HEAD = 0.4     # how much of a change in height the head takes part in, as heads of tall and short adults differ little
FLIP = np.array([-1, 1, 1])
SHORT, TALL = 1.45, 2.05
EXAMPLE = [{"file": "front.png", "angle": [0, 0], "points": {}, "lines": {}}]


def stored(who):
    """Every part of a person at the height they were scanned: points, faces, which points lie under a neighbor, and how much each goes along with the head."""
    with np.load(PEOPLE) as data:
        parts = {}
        for name in ("Head", "Eye", "Body", "Hand", "Foot"):
            key = name.lower()
            half, faces = np.cumsum(data[f"{who}_{key}_points"], 0) * STEP, np.cumsum(data[f"{key}_faces"], 0)
            hidden, middle = np.unpackbits(data[f"{key}_hidden"])[:len(half)] > 0, int(data[f"{key}_middle"])
            along = data["head_share"] / 255 if name == "Head" else np.full(len(half), float(name == "Eye"))
            if not middle:  # it comes twice
                parts[f"{name} L"] = half, faces, hidden, along
                parts[f"{name} R"] = half * FLIP, faces[:, ::-1], hidden, along
                continue
            # Only the points in the middle and those on the left are stored. The right side is their mirror image.
            other = np.r_[np.arange(middle), np.arange(len(half), 2 * len(half) - middle)]
            parts[name] = (np.concatenate([half, half[middle:] * FLIP]), np.concatenate([faces, other[faces][:, ::-1]]), *(np.r_[some, some[middle:]] for some in (hidden, along)))
        return parts, data[f"{who}_neck"]


def quads(who, name):
    """The quads that a part was made from, which run around the eyes, the mouth, every finger and every joint. They name its points, and then the few
    more that come with them, inside the nostrils. Also which point each one on the left has for its mirror image."""
    key, right = name.split()[0].lower(), name.endswith(" R")
    with np.load(PEOPLE) as data:
        half, middle, rows = len(data[f"{who}_{key}_points"]), int(data[f"{key}_middle"]), np.cumsum(data[f"{key}_quads"], 0)
        more = np.cumsum(data[f"{who}_{key}_inner"], 0) * STEP if f"{who}_{key}_inner" in data else np.empty((0, 3))
    if not middle:
        return rows[:, [0, 3, 2, 1]] if right else rows, more, np.arange(half)
    whole = 2 * half - middle
    left = np.where(rows < half, rows, rows - half + whole)
    other = np.r_[np.arange(middle), np.arange(half, whole), whole + len(more) + np.arange(len(more))]
    turned = other[rows][:, [0, 3, 2, 1]]
    three = rows[:, 0] == rows[:, 3]  # one with three sides names its first point again at the end
    turned[three] = other[rows[three]][:, [0, 2, 1, 0]]
    return np.concatenate([left, turned]), np.concatenate([more, more * FLIP]), other


def sized(parts, neck, height):
    """The points of every part of a person this tall. The head changes less than the rest, and the neck lies between."""
    def grown(size):
        return {name: size * (points + along[:, None] * (size ** (HEAD - 1) - 1) * (points - neck)) for name, (points, _, _, along) in parts.items()}
    size = 1.0
    for _ in range(30):
        size *= height / grown(size)["Head"][:, 1].max()
    return grown(size)


def shaded(parts, points):
    """Which way every corner of every face is shaded: smooth, and running on from part to part where they meet."""
    count = np.cumsum([0, *(len(some) for some in points.values())])
    every = np.concatenate(list(points.values()))
    faces, hidden = np.concatenate([part[1] + first for part, first in zip(parts.values(), count)]), np.concatenate([part[2] for part in parts.values()])
    place = np.unique(np.round(every / STEP), axis=0, return_inverse=True)[1].ravel()
    push, under = facing(every, faces), hidden[faces].any(1)

    def ways(rows):
        return np.stack([np.bincount(place[faces[rows]].ravel(), np.repeat(push[rows, k], 3), place.max() + 1) for k in range(3)], 1)
    seen, all_of = ways(~under), ways(slice(None))
    way = unit(np.where(np.abs(seen).max(1, keepdims=True) > 0, seen, all_of))[place]
    return {name: way[part[1] + first] for (name, part), first in zip(parts.items(), count)}


def marked(points):
    """The named places on a person this tall: points, and lines of them. Both sides are alike, so those stored for the left are mirrored for the right."""
    def both(name, places):
        left, right = places.round(5).tolist(), (places * FLIP).round(5).tolist()
        return {name: left} if left == right else {f"{name} L": left, f"{name} R": right}
    named, found = json.loads(MARKS.read_text("utf-8")), {"points": {}, "lines": {}}
    for name, (part, i) in named["points"].items():
        found["points"] |= both(name, points[part][i])
    for name, skin in named["joints"].items():  # inside a limb, halfway between the skin before and behind it
        found["points"] |= both(name, np.mean([points[part][i] for part, i in skin], 0))
    for name, spots in named["lines"].items():
        line = np.array([points[part][i] for part, i in spots])
        if not line[0, 0]:  # half of one that runs across the middle
            line = np.concatenate([line[:0:-1] * FLIP, line])
            found["lines"][name] = line.round(5).tolist()
        else:
            found["lines"] |= both(name, line)
    return found


def way_to(file, folder):
    """How a file in this folder names another file."""
    try:
        return Path(os.path.relpath(file, folder)).as_posix()
    except ValueError:  # on another drive
        return file.resolve().as_posix()


def base_person(args):
    if args.out.suffix.lower() != ".glb" or args.marks.suffix.lower() != ".json":
        raise Unreadable("Output --out must end in .glb and --marks must end in .json.")
    if not SHORT <= args.height <= TALL:
        raise Unreadable(f"Set --height between {SHORT} and {TALL} m (adult builds only; children or giants have different proportions).")
    old = opened(args.marks) if args.marks.exists() else None
    pictures = old.get("pictures") if isinstance(old, dict) else None
    parts, neck = stored(args.who)
    points = sized(parts, neck, args.height)
    shading, marks = shaded(parts, points), marked(points)
    save(args.out, pack({name: (points[name], part[1], shading[name]) for name, part in parts.items()}, copyright=CREDIT))
    def rows(named):
        return ",\n".join(f"  {json.dumps(name)}: {json.dumps(at)}" for name, at in named.items())
    listed = ",\n".join(f"  {json.dumps(picture)}" for picture in pictures or EXAMPLE)
    save(args.marks, f'{{"model": {json.dumps(way_to(args.out, args.marks.parent))},\n"pictures": [\n{listed}],\n"points": {{\n{rows(marks["points"])}}},\n"lines": {{\n{rows(marks["lines"])}}}}}\n'.encode())
    return (f"{args.out}: {args.who}, {length(args.height)} tall, {len(parts)} closed parts ({', '.join(parts)}), {sum(len(part[1]) for part in parts.values()):,} triangles.\n"
            f"{args.marks}: {len(marks['points'])} named points (12 joints) and {len(marks['lines'])} lines. " + ('Kept your "pictures".' if pictures else 'Add your pictures under "pictures".') + f"\nPoint map: {NAMES.as_posix()}")


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("who", choices=["woman", "man"])
    ap.add_argument("--height", type=float, required=True, metavar="METERS", help="adult height in meters (1.45 to 2.05)")
    ap.add_argument("--marks", type=Path, required=True, metavar="MARKS.json", help='output marks JSON (if it exists, keeps "pictures" and rewrites model marks)')
    ap.add_argument("--out", type=Path, required=True, metavar="PERSON.glb")
    start(base_person, ap, saves=("out", "marks"))
