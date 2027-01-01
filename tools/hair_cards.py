"""Lay hair cards over closed hair clay, with one matte strand texture and a dark inner layer.

glopper tool hair-cards HEAD.glb HAIR.glb CARDS.json --out CARDS.glb --show cards.png [--marks marks.json] [--bare BARE.glb] [--curves CURVES.json]
glopper tool hair-cards HEAD.glb HAIR.glb CARDS.json --quick look.png [--marks marks.json] [--angle YAW ELEVATION] [--around X Y Z HEIGHT]

HEAD.glb is the head; HAIR.glb is closed hair clay (neither is modified). Clay sets only overall shape and hairline; style
locks (forelock, big curls, tail) come from "curls" or "tail". Cards in --out are matte (shine comes from the game engine).
Use --bare for plain clay in Game mesh, --out for rough strands or Materials.
Cards grow only where the clay covers the skin, and drawn curls will not close a gap—inspect both sides first so the clay
reaches everywhere hair, fur or a mane should cover (such as ears and neck), and mend the clay first if it stops short.

Loose hair (add "curls" after inspecting --show):

    {"color": "#79655d",
     "grows": {"from": "front", "mirror": true, "at": [[0, 1.69], [0.05, 1.68], [0.07, 1.65]]},
     "flow": {"start": [0, -0.05, "top"], "turn": 45, "sweep": 25},
     "wave": [0.056, 0.01],
     "strokes": [{"from": "left", "at": [[0.02, 1.7], [-0.04, 1.68], [-0.08, 1.64]]}],
     "curls": [{"name": "forehead", "at": [[410, 220, "front.png"], [380, 260, "front.png"], [390, 310, "front.png"]], "wide": 0.02, "free": true}]}

Tied hair (runs from hairline to tie, with short hairline hairs):

    {"color": "#674f4c", "flow": {"gather": [0, 1.7, "back"]}, "band": "#c3625a",
     "tail": [[0, 1.7, -0.13, 0.026], [0, 1.68, -0.16, 0.04], [0, 1.5, -0.17, 0.07], [0, 1.3, -0.16, 0.03]]}

Coordinates & places:
  Meters ("unit": 0.01 for cm). +X model's left, +Y up, +Z forward. A place is [a, b, VIEW]: "front"/"back" [x, y],
  "left"/"right" [z, y], "top"/"bottom" [x, z], or [px, py, "front.png"] (--marks). Paths: {"from": VIEW, "at": [[a, b], ...]}
  (3rd entry overrides VIEW per point).

Keys in CARDS.json:
  color    Required. Lit hair color, e.g. "#79655d".
  flow     {"start": [x, z, "top"]} crown, {"start": [[x, z, "top"], ...]} parting, or {"gather": [x, y, "back"]} tied
           (never mix "gather" with "start", "grows" or "curls"). Optional angles (-90..90 deg): "turn" off shortest way down
           (+ counterclockwise from outside; default 40 crown, 0 parting); "sweep" off "grows" (default 0).
  grows    Every hairline stretch hair grows away from, not only front (2+ places; "mirror": true copies other side); unmarked
           edges count as hair ends. Cards near the hairline are narrower with varied lengths; starts/ends stagger and point.
  strokes  Root-to-tip guide paths (2+ places) that nearby hair follows.
  wave     [length, height] of one wave. Omit for straight hair (longer, flatter cards); with "gather", tail gets full wave, head a quarter.
  curls    Root-to-tip locks (3+ places, one view/picture or [x, y, z]), as round 11-card bundles with wisps. Required "wide"
           (whole lock). Rests on hair even from a flat view, sinking up to 12 mm at root; editing one changes only nearby cards.
           Optional: "name", "free": true (only to stand off hair or cross ear/skin), "color" (tints loose cards beside it for
           > 40% of their length), "mirror": true (varied copy, rooted as deep).
  tail     Ponytail path: 3+ rows of [x, y, z, width] from tie to tip. Needs "gather".
  band     Tie band color. Needs "tail".
  part     Part name in HEAD.glb holding the scalp (default: largest part).
  unit     Meters per unit in this file (default: 1).
  seed     Whole number >= 0; a new seed rearranges all cards (default: 1).

Options:
  --out     Textured cards with dark inner layer (.glb). Required unless using --quick.
  --marks   Marks file with cameras for picture pixels.
  --show    Reference pictures beside cards from same camera, then all sides (.png).
  --bare    Plain-clay cards without texture/colors (.glb, different name from --out).
  --curves  Root-to-tip centerline, width, layer and drawn "lock" name (with " (mirrored side)" on copies) per card (.json).
  --quick   Fast rough preview (.png, ~30 s) of only the drawn curls on the dark inner layer—or all hair if none is drawn—to
            check a curl's place and bend. Saves no model and checks no holes; run with --out for finished hair.
  --angle   With --quick only: YAW ELEVATION (repeatable; default: front right, front left, behind; yaw 90 is model's left).
  --around  With --quick only: close-up centered on X Y Z, HEIGHT meters tall.

Warnings (file saves; bare spots are auto-filled—bald spots, shaved sides, partings stay bare—so only leftovers warn; small
gaps right beside an ear can stay open unreported, so look there. Look-through/bare-skin: <= 6 spots with place, area, angle;
curl/card: count, place, name/"(mirrored side)"; extra pieces: count):
  Cards fold over themselves              Drawn curl bends tighter than its width; widen bend or lower "wide".
  You can look through the hair           Empty space behind clay or under a lifted curl (checked where dark backing is added);
                                          lay a lifted curl closer or draw another curl behind/over it.
  Bare skin shows through the hair        Scalp past inner layer (> 4 mm from loose skin edge, > 12 mm from tied edge or ear;
                                          skin behind flat-cut tips ignored up to ~1.5 cm above skin edge); draw a curl.
  Cards over an ear / bare skin           Drawn curl without "free": true crosses ear/skin; move it or set "free": true.
  Drawn curls start in the open           Drawn curl's root is outside skin and hair; start it deeper inside hair.
  Cards the tool laid by itself start...  Auto-placed card starts outside skin/hair; smooth hair clay there.
  Extra closed pieces                     HAIR.glb has multiple closed pieces (only largest gets cards); join them.

Limits (size thresholds scale with head size):
  Straight, short and tied hair come out best (bobs, thick short hair, nape-length hair work; tried on a mane too). Clay must
  be >= 1.1 mm thick in most places and within 6 cm of skin, so long loose hair is refused (use "gather"/"tail"). Solid
  neck-to-shoulder hair runs with messy tips. Tight curls look rough up close; prominent curls must be drawn. Dark backing
  fills lifted gaps up to ~8 mm; higher stays open. No fur or plaits; untried on buns.
"""
from hold_back import THREADS  # before NumPy

import io
import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from manifold3d import Error, Manifold, Mesh
from PIL import Image, ImageColor, ImageFilter

from build_clay import CLAY, curve, glb, known, numbers, opened, save
from camera import open_marks, picture_names
from fit_to_marks import read_views
from hair_curves import PLACES, STEP, Coat, Drift, Locks, Luck, backed, beneath, bundle, drawn_curl, eased, evened, filler, flat, gone, hairline, locks, loose, off_ears, picked, tied, together, ways
from hair_mass import Eyes, Grid, blurred, nearest, pairs, place, read_flow, read_path, rise
from hair_strands import KINDS, TILES, paint_strands
from model import Part, Unreadable, facing, joined, many, named, read, unit
from picture import SMOOTH, VIEWS, Camera, close, fragments, frame, in_rows, length, on_paper, options, page, save_sheet, seen, start
from surface import EXACT, crossings
from textured_views import Piece, draw_views, lights
from textures import surfaces, to_light
from traced import smooth

# For every layer: which strands its cards show, how long a piece of a card is on a grown head, and how light it is
LOOK = {"base": ("dense", 0.012, 0.75), "body": ("lock", 0.011, 0.88), "fill": ("lock", 0.0118, 0.97), "curl": ("lock", 0.009, 1.08), "back": ("dense", 0.0085, 0.6), "hook": ("thin", 0.0056, 1.0),
        "edge": ("edge", 0.006, 1.2), "under": ("soft", 0.016, 0.6), "sleek": ("soft", 0.013, 1.1), "strand": ("thin", 0.012, 1.25), "wisp": ("thin", 0.0115, 1.1), "tail": ("dense", 0.024, 1.0), "lock": ("lock", 0.02, 1.2)}
SHADED = ("curl", "fill", "hook")  # these start dark, are lightest in the middle, and get darker again at the tip
AGREE = 0.12               # and at least with every triangle
LEAST = 0.91               # how much the shading of a card has to face the way the card does, from 0 to 1
# How wide a card can be where it bends to its side, of the radius of that bend. On a wider one the inner edge runs backward, and long before that the
# strands on it run in zigzags, which shows on drawn locks.
NO_BACKWARD, NO_ZIGZAGS = 1.5, {"curl": 0.8, "wisp": 0.8, "back": 1.1}
STRAIGHT = 1e-3            # a card that bends less than this counts as this, so nothing is divided by zero
NO_NOTCH = 3               # places before and after a bend where a card is already as narrow as in it, or its edge has a notch there
# Radians a card turns from one piece to the next, about. With more it has corners, which show most on drawn locks, as they are seen up close, and on what
# lies behind one, which is a single wide card.
NO_CORNERS, NO_CORNERS_DRAWN = 1.15, {"curl": 0.6, "wisp": 0.6, "back": 0.25}
NO_WASTE = 0.7             # how much the length of a card counts beside its turns, or straight ones get more pieces than anybody sees
FEWEST, MOST = 3, 32       # pieces of a card
EASING = (6, 12, 24, 48)   # how much straighter a lock gets whose card would pass through itself, one after the other until it no longer does
SHARP = -0.5               # two pieces of a card that turn away from each other more than this lie on each other
STRAY = 15                 # degrees the shading of a card can lean past the triangles around it
FOLDS = 8                  # how often a card that folds over itself is made narrower
DARK = 0.45                # of the hair's color, the closed layer inside
DEEP, THICK = 0.38, 0.0042  # how far in it lies, of the hair's thickness, where that is at least this
COARSE, ROUGHLY = 0.0155, 0.0009  # how long its triangles are, and how far off the clay they can be
PATCH, ACROSS, ALONG = 0.022, 0.034, 0.13  # how large a patch of strands on it is, and half of how wide and all of how long the picture lies on it
SLOPE = 0.04               # how far from the hairline it is as high as that
EDGE = 0.0085              # how far it stays from where the hair ends
BARED, OVER = 0.03, 0.012  # and how far where no card within this lies over it
CUT, ROUGH = 0.4, 0.95     # opacity below which nothing is drawn, and how rough the hair is
HOLE, THROUGH, UNDER = 9e-6, 2e-5, 3e-5  # square meters of skin, of nothing at all, or of nothing under a lifted curl, that show before it is worth saying
THINS, TIPS = 0.012, 0.004  # how near the edge of the hair, or an ear, that is fine, and how near the edge skin between tips is
BEHIND = 0.015             # how far from where the hair ends on the skin it still shows between the tips of a flat cut
BESIDE = 0.0015            # around a place under a lifted curl that counts as one with it
ROOT = 0.01                # how far from visible hair a drawn curl can start on skin. Those of finished characters start within 0.002
ROOTED = 0.015             # how far the start of a mirrored curl moves, so it is as deep in the hair as the drawn one
FLAT = 1e-6                # meters. A face lower than this has no area in the file
THINNEST, HANGING = 0.0011, 0.06  # how thick hair clay has to be, and how much air can lie between it and the skin
SOFTER = 4                 # how much smaller a copy of the strand picture they are looked for in
FINE = 0.0007              # meters in a pixel where holes are looked for
FILL = 0.1                 # of the size that is worth saying, from which it fills a hole
ROUNDS = 4                 # how often it looks for holes and fills them
ALONGSIDE = 0.7            # how much a card has to be in line with a lock to run along it, from 0 to 1
SAID = 6                   # places named in one message
AROUND = [(yaw, 5) for yaw in range(0, 360, 45)] + [(yaw, 50) for yaw in (0, 120, 240)]  # where holes are looked for from
SHOWN = [("front", 0, 0), ("right", -90, 0), ("left", 90, 0), ("back", 180, 0), ("high behind", 150, 30)]
GLANCE, WIDE = [(-35, 20), (35, 20), (180, 20)], 694  # a quick look: from where, and how many pixels


# What the source says

def color_of(what, given):
    try:
        return to_light(np.array(ImageColor.getrgb(given)[:3]) / 255)
    except (ValueError, AttributeError, TypeError):
        raise Unreadable(f'{what} must be a color such as "#5a4336".') from None


def place_line(what, given, least, more=("mirror",), free=False):
    line = read_path(what, given, more, least, free)
    for n, (one, two) in enumerate(pairwise(line["places"]), 2):
        if one[1] == two[1] and (np.asarray(one[2]) == two[2]).all():
            raise Unreadable(f"{what}: places {n - 1} and {n} are the same. Remove one or move it.")
    return line["places"], line["mirror"]


def load(path):
    given = opened(path)
    if not isinstance(given, dict):
        raise Unreadable(f"{path.name} must hold one object with \"color\" and \"flow\".")
    known(path.name, given, ["unit", "part", "color", "flow", "grows", "strokes", "curls", "tail", "band", "wave", "seed"])
    said = {"unit": numbers('"unit"', given.get("unit", 1), above=0), "part": given.get("part"), "seed": given.get("seed", 1)}
    if type(said["seed"]) is not int or said["seed"] < 0:
        raise Unreadable('"seed" must be a whole number, 0 or more.')
    if said["part"] is not None and not isinstance(said["part"], str):
        raise Unreadable('"part" must be the name of a part in HEAD.glb.')
    if "color" not in given:
        raise Unreadable('Missing "color": add the lit hair color, such as "#79655d".')
    said["color"] = color_of('"color"', given["color"])
    grows = given.get("grows")
    said["grows"] = place_line('"grows"', grows, 2) if grows is not None else None
    flow = given.get("flow", {})
    if isinstance(flow, dict):
        known('"flow"', flow, ["start", "turn", "sweep", "gather"])
    if not isinstance(flow, dict) or not (flow.get("start") or flow.get("gather") or grows is not None):
        raise Unreadable('Missing "flow": add {"start": [x, z, "top"]} for a crown, {"start": [[x, z, "top"], [x, z, "top"]]} for a parting, or {"gather": [x, y, "back"]} for tied hair.')
    if isinstance(start := flow.get("start"), list) and any(isinstance(a, list) and a == b for a, b in pairwise(start)):
        raise Unreadable('"flow": "start" has the same place twice in a row. Remove one or move it.')
    said["flow"] = read_flow(flow, said["unit"], grows is not None)
    if said["flow"]["gather"] and (said["flow"]["start"] or grows is not None or given.get("curls")):
        raise Unreadable('"gather" ties all hair from the whole hairline and cannot be combined with "start", "grows" or "curls". Remove those or remove "gather".')
    for key in ("strokes", "curls"):
        if not isinstance(given.get(key, []), list):
            raise Unreadable(f'"{key}" must be a list.')
    said["strokes"] = [place_line(f"stroke {n}", one, 2) for n, one in enumerate(given.get("strokes", []), 1)]
    said["curls"], names = [], set()
    for n, one in enumerate(given.get("curls", []), 1):
        what = f'curl "{one["name"]}"' if isinstance(one, dict) and isinstance(one.get("name"), str) else f"curl {n}"
        places, mirror = place_line(what, one, 3, ["mirror", "name", "wide", "free", "color"], True)
        if len({view for _, view, _ in places}) > 1:
            raise Unreadable(f"{what}: places mix different views. Put every place of one curl in one view or picture, or give all as [x, y, z].")
        if "wide" not in one:
            raise Unreadable(f'{what} is missing "wide": add the width of the whole lock.')
        if "name" in one and not (isinstance(one["name"], str) and one["name"].strip()):
            raise Unreadable(f'{what}: "name" must be non-empty text, such as "forelock". Leave it out for an unnamed curl.')
        if not isinstance(one.get("free", False), bool):
            raise Unreadable(f'{what}: "free" must be true or false.')
        if what in names:
            raise Unreadable(f"{what} is used twice. Give each curl a unique name.")
        names.add(what)
        said["curls"].append({"name": what, "title": one.get("name", what), "places": places, "mirror": mirror, "wide": numbers(f'{what}: "wide"', one["wide"], above=0) * said["unit"], "free": one.get("free", False), "key": what if "name" in one else f"curl from {places[0][1]} {places[0][2].tolist()}",
                              "color": color_of(f'{what}: "color"', one["color"]) if "color" in one else None})
    said["tail"], said["band"] = None, color_of('"band"', given["band"]) if "band" in given else None
    if "tail" in given:
        if not said["flow"]["gather"]:
            raise Unreadable('"tail" hangs from a tie. Add "gather" to "flow".')
        if not isinstance(given["tail"], list) or len(given["tail"]) < 3:
            raise Unreadable('"tail" needs three or more rows of [x, y, z, width], from the tie to the tip.')
        said["tail"] = np.array([numbers(f'"tail": row {n}', row, 4) for n, row in enumerate(given["tail"], 1)]) * said["unit"]
        if not (said["tail"][:, 3] > 0).all():
            raise Unreadable('"tail": every width must be above 0.')
        if not (np.linalg.norm(np.diff(said["tail"][:, :3], axis=0), axis=1) > 0).all():
            raise Unreadable('"tail" repeats the same place twice in a row. Remove or move the duplicate row.')
    elif said["band"] is not None:
        raise Unreadable('"band" wraps the start of a "tail". Add "tail" or remove "band".')
    wave = given.get("wave")
    said["wave"] = None if wave is None else numbers('"wave"', wave, 2, above=0) * said["unit"]
    return said


def read_clay(path):
    """The largest closed piece of the hair, with places all over it, and how many others there are."""
    points, faces = [], []
    for part in read([path]):
        p, f = part.welded
        faces.append(f + sum(map(len, points)))
        points.append(p)
    points, faces = np.concatenate(points), np.concatenate(faces)
    if not len(faces):
        raise Unreadable(f"{path.name} has no mesh surface. Export closed hair clay first.")
    if len(ends := np.unique(np.sort(np.stack([faces, np.roll(faces, -1, 1)], 2).reshape(-1, 2), 1), axis=0, return_counts=True)[1]) and (ends % 2).any():
        raise Unreadable(f"{path.name} is not a closed surface. Use the clay from glopper tool hair-mass, or close it first (glopper tool file-summary shows open edges).")
    group = joined(len(points), np.concatenate([faces[:, :2], faces[:, 1:]]))[faces[:, 0]]
    area = np.bincount(group, np.linalg.norm(facing(points, faces), axis=1))
    used, corners = np.unique(faces[group == area.argmax()], return_inverse=True)
    return points[used], corners.reshape(-1, 3), len(np.unique(group)) - 1


def finer(points, faces, step, off):
    """The same clay with places all over it, `off` from it at most. Fine clay has far more points than a lock can follow."""
    solid = Manifold(Mesh(points.astype("f4"), faces.astype("u4")))
    if solid.status() != Error.NoError or not solid.volume() > 0:
        raise Unreadable("The hair clay is inside out or crosses itself. Fix it (glopper tool file-summary marks faults) or rebuild it with glopper tool hair-mass.")
    mesh = solid.simplify(off).refine_to_length(step).to_mesh()
    return mesh.vert_properties.astype(float), mesh.tri_verts.astype(int)


# Curls drawn in a picture

def lay_curl(coat, eyes, one, parts):
    """The line of a curl in space, and which way it faces: where it was drawn, at the depth of the hair there. The last of these parts can hide it."""
    places = one["places"]
    if places[0][1] == "space":
        line = np.array([at for _, _, at in places]) * eyes.unit
        line = evened(smooth(line)[None])[0]
        return line, unit(eased(unit(coat.hair.mixed(line, coat.flow.out)[0])[None], 10))[0]
    views = [eyes.look(*spot) for spot in places]
    camera, size, _ = views[0]
    pixels = np.array([pixel for *_, pixel in views], float)
    pixels = evened(np.c_[smooth(pixels), np.zeros(len(smooth(pixels)))][None])[0][:, :2]
    meters = camera.height / size[1]
    spots, out = np.concatenate([coat.flow.points, coat.skin]), np.concatenate([coat.flow.out, coat.skin_out])
    xyz = camera.project(spots, size)
    every = np.hypot(*(pixels[:, None] - xyz[:, :2]).transpose(2, 0, 1)) * meters
    away = ((out * camera.toward(spots)).sum(1) < -0.1) | eyes.hidden(spots[None], pixels, camera, size, parts[-1:])
    count = len(coat.flow.points)
    far, clay = np.where(away, np.inf, every), every[:, :count].min(0)
    if far.min() > 0.03 * coat.k or np.isinf(far.min(1)).any():
        if clay.min() > 0.03 * coat.k:
            raise Unreadable(f"{one['name']} misses the hair clay by {length(clay.min(), 2)}. Check its pixels or coordinates.")
        raise eyes.unseen(places[0][0], places[0][1], "the hair", spots[clay.argsort()[:200]], parts)
    if (off := far[0, :count].min()) > max(ROOT * coat.k, far[0].min()):  # on skin. It can run over that, but hair grows out of hair
        if np.isinf(off) or every[0, :count].min() <= ROOT * coat.k:
            raise eyes.unseen(places[0][0], places[0][1], "the hair", spots[every[0, :count].argsort()[:200]], parts)
        raise Unreadable(f"{places[0][0]}: starts {length(off, 2)} off the hair in {places[0][1]}. A curl can run over skin, but must start on the hair.")
    on = far < np.maximum(0.0035 * coat.k, far.min(1, keepdims=True) + 1e-12)
    row = np.where(on, xyz[:, 2], -np.inf).argmax(1)
    deep, wide = xyz[row, 2], 2
    if not one["free"]:  # it lies on the hair, also where that turns away from the picture
        line = np.array([camera.place(pixel, z, size) for pixel, z in zip(pixels, deep)])
        for times in (6, 4, 3, 2):
            line = coat.landed(eased(line[None], times)[0])
        return line, unit(eased(unit(coat.hair.mixed(line, coat.flow.out)[0])[None], 10))[0]
    top = np.max([np.pad(deep, wide, mode="edge")[n:n + PLACES] for n in range(2 * wide + 1)], 0)
    deep = np.mean([np.pad(top, wide, mode="edge")[n:n + PLACES] for n in range(2 * wide + 1)], 0)
    line = np.array([camera.place(pixel, z, size) for pixel, z in zip(pixels, deep)])
    return line, unit(eased(out[row][None], 10)[0] * 0.6 + camera.toward(line) * 0.7)


def draw_curls(coat, eyes, said, parts):
    """Every drawn curl as a round lock with what goes behind it, and the gaps under all of them. The number of a lock is twice that of its curl, and one
    more on the mirrored side."""
    found, under, flip = [], [np.zeros((0, 6))], np.array([-1, 1, 1])
    for number, one in enumerate(said["curls"]):
        first = lay_curl(coat, eyes, one, parts)
        for side, (line, out) in enumerate([first, (first[0] * flip, first[1] * flip)][:1 + one["mirror"]]):
            number = number // 2 * 2 + side if side else number * 2
            rng = Luck.at(said["seed"], np.zeros((1, 3)), one["key"] + " (mirrored side)" * side)
            if side:  # never quite the same on both sides, but it starts at the same place, as deep in the hair as the other
                a, up = rng.normal(3)[0] * 0.1, coat.on(np.stack([first[0][0], line[0]]))
                turn = np.array([[1, -a[2], a[1]], [a[2], 1, -a[0]], [-a[1], a[0], 1]])
                line = line[0] + (line - line[0]) @ turn.T * rng.uniform(0.92, 1.08)
                move = np.clip(up[0][0] - up[0][1], -ROOTED * coat.k, ROOTED * coat.k)
                line = line + coat.flow.out[up[2][1]] * move * (1 - rise(np.linspace(0, 1, PLACES), 0, 0.5))[:, None]
            near, far = coat.of_skin.closest(line)
            over_skin = (~coat.covered[near] & (coat.to_edge[near] > 0.004 * coat.k)).mean() > 0.3
            line = drawn_curl(coat, line, out, one["wide"], one["free"], over_skin)
            begins = (coat.on(line)[0] > -0.3 * one["wide"])[:PLACES // 3].argmax() / (PLACES - 1)  # where it comes out of the hair
            made = bundle(line[None], out[None], one["wide"], "curl", rng, 11, 0.12, 80 if over_skin else 74, 0 if over_skin else 0.62, one["color"], number, 3, begins)
            back = locks(picked((line - out * 0.22 * one["wide"])[None], np.linspace(0.14, 0.94, PLACES)[None] * (PLACES - 1)), out, 0.8 * one["wide"], ([0, 0.12, 0.35, 0.72, 1], [0.1, 0.6, 1, 0.65, 0.08]), "back", rng.new(), 0.0, one["color"], number)
            both = together([made, back])
            both = together([both, backed(coat, line, one["wide"], number, one["color"], rng)])
            found.append(both if one["free"] else off_ears(coat, both))
            under.append(beneath(coat, line, one["wide"], BESIDE * coat.k))
    return together(found), np.concatenate(under)


# Cards

def frames(some, k):
    """Along, across and out of every card. It rolls with its curl, so it bends over its flat side and not over its edge."""
    step = np.linalg.norm(np.gradient(some.path, axis=1), axis=2, keepdims=True)
    along = ways(some.path)
    bend = np.gradient(along, axis=1) / np.maximum(step, 1e-9)
    out = some.out - bend * 0.003 * k * ~np.isin(some.layer, ["hook"])[:, None, None]
    out = eased(out - along * (out * along).sum(2, keepdims=True), 3)
    out = unit(out - along * (out * along).sum(2, keepdims=True))
    side = np.cross(out, along)
    c, s = np.cos(some.roll)[:, None, None], np.sin(some.roll)[:, None, None]
    return along, side * c - out * s, out * c + side * s, bend


def lay(coat, some, said):
    """The points and faces of a card along every lock."""
    rng = Luck(some.key, "card")
    k, n, t = coat.k, len(some), np.linspace(0, 1, PLACES)
    along, side, out, bend = frames(some, k)
    own_limit = lambda drawn, other: np.array([drawn[layer] if lock >= 0 else other for layer, lock in zip(some.layer, some.drawn)])[:, None]
    most = own_limit(NO_ZIGZAGS, NO_BACKWARD) / np.maximum(np.abs((bend * side).sum(2)), STRAIGHT)
    most = np.min([np.pad(most, ((0, 0), (NO_NOTCH, NO_NOTCH)), mode="edge")[:, i:i + PLACES] for i in range(2 * NO_NOTCH + 1)], 0)
    wide = np.minimum(some.wide[:, None] * some.shape, most)
    turn = np.arccos(np.clip((along[:, 1:] * along[:, :-1]).sum(2), -1, 1)) / own_limit(NO_CORNERS_DRAWN, NO_CORNERS)
    step = np.diff(gone(some.path), axis=1) / (np.array([LOOK[layer][1] for layer in some.layer])[:, None] * k)
    need = np.pad(np.cumsum(step * NO_WASTE + turn, 1), ((0, 0), (1, 0)))  # how many pieces it takes up to every place
    pieces = np.clip(np.round(need[:, -1]), FEWEST, MOST).astype(int)
    light = np.array([LOOK[layer][2] for layer in some.layer])
    base = np.where(np.isfinite(some.color), some.color, said["color"])
    calm = 1 - 0.7 * np.clip((base @ (0.2126, 0.7152, 0.0722) - 0.15) / 0.35, 0, 1)  # light hair differs less from lock to lock
    own = base * np.stack([np.ones(n), rng.uniform(0.94, 1.04), rng.uniform(0.92, 1.08)], 1)
    tone = np.where(np.isin(some.layer, SHADED)[:, None], np.interp(t, [0, 0.2, 0.45, 0.75, 1], [0.45, 0.8, 1.12, 1.05, 0.95]), (0.55 + 0.45 * rise(t, 0, 0.3)) * (1 + 0.25 * t))
    tone = np.where((some.layer == "edge")[:, None], np.interp(t, [0, 0.5, 1], [1.8, 1.3, 1]), tone)  # single hairs on skin look lighter than many together
    slowly = 1 + 0.2 * Drift(0.5 * k)(some.path[:, PLACES // 2])  # hair gets lighter and darker from lock to lock, not from card to card
    tone = tone * (slowly * rng.uniform(0.93, 1.07) * light ** calm)[:, None]
    tile = np.array([KINDS[LOOK[layer][0]][int(x * len(KINDS[LOOK[layer][0]]))] for layer, x in zip(some.layer, rng.random())])
    hand = np.where(rng.random() < 0.5, -1, 1)
    soft = np.isin(some.layer, ["base", "body", "edge", "hook"])
    found, faces, count, folds = {key: [] for key in ("points", "normals", "uv", "colors", "lock")}, [], 0, []
    for m in np.unique(pieces):
        i = np.flatnonzero(pieces == m)
        at = np.array([np.interp(np.linspace(0, a[-1], m + 1), a, np.arange(PLACES)) for a in need[i]])
        get = lambda values: picked(values[i], at)
        x, along_, side_, out_ = get(some.path), unit(get(along)), unit(get(side)), unit(get(out))
        w, t_ = get(wide[..., None])[..., 0], at / (PLACES - 1)
        for _ in range(FOLDS + 1):
            ends = np.stack([x - side_ * w[..., None] / 2, x + side_ * w[..., None] / 2], 2)
            ahead = np.diff(ends, axis=1)
            over = ((ahead * (along_[:, :-1] + along_[:, 1:])[:, :, None]).sum(3) < 0).any((1, 2))
            if not over.any():
                break
            w[over] *= 0.7
        folds.append(i[over])
        a, b = np.where(soft[i], 0.5, 1)[:, None, None, None], np.where(soft[i], 0.9, 0.45)[:, None, None, None]
        normal = out_[:, :, None] * a + get(some.out)[:, :, None] * b + side_[:, :, None] * (np.array([-0.35, 0.35])[:, None])
        if (hook := some.layer[i] == "hook").any():
            normal[hook] = unit(normal[hook]) * 0.25 + coat.flow.out[coat.hair.closest(ends[hook])[0]]
        normal = unit(normal)
        turned = (normal.mean((1, 2)) * out_.mean(1)).sum(1) < 0
        front = np.where(turned[:, None, None], -1, 1) * out_
        up = (normal * front[:, :, None]).sum(3, keepdims=True)
        normal = np.where(up < LEAST, front[:, :, None] * LEAST + unit(normal - front[:, :, None] * up) * (1 - LEAST ** 2) ** 0.5, normal)
        across = 0.5 + hand[i][:, None, None] * np.array([-0.5, 0.5])
        uv = np.stack(np.broadcast_arrays((tile[i][:, None, None] + across) / TILES, (0.002 + 0.985 * t_)[..., None]), 3)
        color = own[i][:, None] * get(tone[..., None])
        rows = count + np.arange(len(i) * (m + 1) * 2).reshape(len(i), m + 1, 2)
        a, b, c, d = rows[:, :-1, 0], rows[:, :-1, 1], rows[:, 1:, 1], rows[:, 1:, 0]
        new = np.stack([np.stack([a, c, b], 2), np.stack([a, d, c], 2)], 2)
        # The front of a face is the side its normals are on, or viewers turn them around.
        new[turned] = new[turned][..., ::-1]
        faces.append(new.reshape(-1, 3))
        count += rows.size
        for key, values in (("points", ends), ("normals", normal), ("uv", uv),
                            ("colors", np.broadcast_to(color[:, :, None], ends.shape)), ("lock", np.broadcast_to(i[:, None, None, None], (*ends.shape[:3], 1)))):
            found[key].append(values.reshape(-1, values.shape[-1]))
    made = {key: np.concatenate(values) for key, values in found.items()}
    made["lock"], faces = made["lock"][:, 0].astype(int), np.concatenate(faces)
    return agreeing({**made, "faces": faces}), np.concatenate(folds)


def tangled(cards):
    """Which locks have a card that passes through itself or lies on itself."""
    points, faces = cards["points"].astype("f4").astype(float), cards["faces"]
    lock, front = cards["lock"][faces[:, 0]], unit(facing(points, faces))
    i, *_ = crossings(points[faces], front, (lock, lock), EXACT * np.abs(points).max())
    folded = (lock[1:] == lock[:-1]) & ((front[1:] * front[:-1]).sum(1) < SHARP)
    return np.unique(np.r_[lock[i], lock[1:][folded]])


def laid(coat, some, said):
    """The locks with their cards, and which of those still lie on themselves. A lock that winds too tightly for its card gets straighter first."""
    for times in (*EASING, 0):
        cards, folded = lay(coat, some, said)
        tight = tangled(cards)
        if not times or not len(tight):
            return some, cards, np.union1d(folded, tight).astype(int)
        path = some.path.copy()
        path[tight] = eased(path[tight], times)
        some = replace(some, path=path)


def has_area(points, faces):
    """Which faces still have an area once the points are rounded as the file rounds them."""
    points = points.astype("f4").astype(float)
    corners = points[faces]
    return np.linalg.norm(facing(points, faces), axis=1) > FLAT * np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1)


def agreeing(cards):
    """The cards with normals that face the way every triangle at their point does, bent as little as needed. A card that twists turns them over
    otherwise. A triangle in a fold too sharp for that gets corners of its own."""
    points, normals = cards["points"], cards["normals"]
    faces = cards["faces"][has_area(points, cards["faces"])]
    front = unit(facing(points, faces))
    for _ in range(60):
        short = AGREE - (normals[faces] * front[:, None]).sum(2)
        if not (short > 1e-6).any():
            break
        push = np.maximum(short, 0)[..., None] * front[:, None] * 1.1
        normals = unit(normals + np.stack([np.bincount(faces.ravel(), x, len(points)) for x in push.reshape(-1, 3).T], 1))
    # Nor does any lean farther from the middle of the triangles around it than they do, but for a little.
    corner = np.unique(np.c_[points.astype("f4"), cards["lock"]], axis=0, return_inverse=True)[1].reshape(-1)
    middle = unit(np.stack([np.bincount(corner[faces].ravel(), np.repeat(x, 3), corner.max() + 1) for x in front.T], 1))
    most, lean = np.zeros(len(middle)), lambda some, n: np.arccos(np.clip((some * middle[n]).sum(-1), -1, 1))
    np.maximum.at(most, corner[faces].ravel(), lean(np.repeat(front, 3, 0), corner[faces].ravel()))
    past = np.flatnonzero(lean(normals, corner) > most[corner] + np.radians(STRAY))
    if len(past):
        way, angle = middle[corner[past]], (most[corner[past]] + np.radians(STRAY))[:, None]
        normals[past] = way * np.cos(angle) + flat(normals[past], way) * np.sin(angle)
    sharp = np.flatnonzero(((normals[faces] * front[:, None]).sum(2) < AGREE / 2).any(1))
    rows = np.r_[np.arange(len(points)), faces[sharp].ravel()]
    faces[sharp] = len(points) + np.arange(3 * len(sharp)).reshape(-1, 3)
    cards = {key: values[rows] for key, values in {**cards, "normals": normals}.items() if key != "faces"}
    cards["normals"][len(points):] = np.repeat(front[sharp], 3, 0)
    return {**cards, "faces": faces}


def with_tangents(cards):
    """The cards with which way the picture runs to its right at every point, and in the fourth number -1 where it is mirrored, as MikkTSpace has it. Where a
    mirrored face meets one that is not, each gets points of its own. Points without a face are gone."""
    points, faces, uv = cards["points"], cards["faces"], cards["uv"].astype("f4").astype(float)
    a, b, c = points[faces].transpose(1, 0, 2)
    (u1, v1), (u2, v2) = ((uv[faces[:, n]] - uv[faces[:, 0]]).T for n in (1, 2))
    turned = np.sign(u1 * v2 - u2 * v1)  # the picture runs down, so this is 1 where it is mirrored, and 0 on a face that lies on one spot of it
    votes = np.bincount(faces.ravel(), np.repeat(turned, 3), len(points))
    mirrored = np.where(turned == 0, votes[faces].sum(1), turned) > 0
    used, faces = np.unique(faces * 2 + mirrored[:, None], return_inverse=True)
    faces = faces.reshape(-1, 3)
    cards = {key: values[used // 2] for key, values in cards.items() if key != "faces"}
    right = unit(((b - a) * v2[:, None] - (c - a) * v1[:, None]) * turned[:, None])
    total = np.stack([np.bincount(faces.ravel(), np.repeat(x, 3), len(used)) for x in right.T], 1)
    total -= cards["normals"] * (total * cards["normals"]).sum(1, keepdims=True)
    lost = np.linalg.norm(total, axis=1) < 1e-6
    total[lost] = np.cross(cards["normals"][lost], np.eye(3)[np.abs(cards["normals"][lost]).argmin(1)])
    return {**cards, "faces": faces, "tangents": np.c_[unit(total), np.where(used % 2, -1.0, 1.0)]}


def without(some, cards, folded, gone_):
    """The locks and their cards without some of them."""
    keep = ~np.isin(np.arange(len(some)), gone_)
    points, new = keep[cards["lock"]], np.cumsum(keep) - 1
    faces = (np.cumsum(points) - 1)[cards["faces"][points[cards["faces"][:, 0]]]]
    cards = {key: values[points] for key, values in cards.items() if key != "faces"}
    return some.take(keep), {**cards, "lock": new[cards["lock"]], "faces": faces}, new[folded[keep[folded]]]


def added(cards, points, normals, faces, color, spot):
    """The cards with a plain surface, which lies on one spot of the picture that is all hair, or on one for each point."""
    more = agreeing({"points": points, "normals": normals, "uv": np.broadcast_to(spot, (len(points), 2)), "colors": np.tile(color, (len(points), 1)), "lock": np.full(len(points), -1), "faces": faces})
    return {**{key: np.concatenate([cards[key], more[key]]) for key in more if key != "faces"}, "faces": np.concatenate([cards["faces"], more["faces"] + len(cards["points"])])}


def inside(coat, color, curls, some=None):
    """A dark closed layer inside the hair, from its own clay, so nobody looks through between the cards. It keeps away from where the hair ends, and
    farther where none of these locks lies over it, or its straight edge would show."""
    k = coat.k
    points, faces = finer(coat.clay, coat.faces, COARSE * k * max(coat.thin, 0.5), ROUGHLY * k * coat.thin)
    out = unit(np.stack([np.bincount(faces.ravel(), np.repeat(n, 3), len(points)) for n in facing(points, faces).T], 1))
    over, begins, thin = coat.over(points), coat.flow.points[coat.flow.begin & coat.flow.rim], coat.thin
    far, start = (nearest(points, some, most=0.05 * k)[1] if len(some) else np.full(len(points), np.inf) for some in (coat.edge, begins))
    up = coat.skin_out[coat.of_skin.closest(points)[0]]
    use = (over > THICK * thin * k) & (far > EDGE * k) & coat.outward(points, out, np.where(start < 0.02 * k, 0.6, -0.3))  # the clay can stand up like a wall where it starts
    down = unit(up + (out - up) * rise(start, 0.01 * k, 0.03 * k)[:, None])
    deep = over * (1 - (1 - DEEP) * rise(start, 0, SLOPE * k)) + 0.002 * k * (1 - rise(start, 0.006 * k, 0.02 * k))  # it comes out of the skin where the locks do
    deep = np.where(over > 0.05 * k, DEEP * 0.05 * k, deep)
    deep = np.minimum(deep + coat.hair.mixed(points, coat.bed(curls))[0], np.maximum(deep, over - 0.0015 * k))
    if thin < 1:  # there is hardly room, so it lies just over the skin
        deep = np.minimum(deep, 0.55 * over)
    faces = faces[use[faces].all(1)]
    if not len(faces):
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int), DARK * color, np.zeros((0, 2))
    used, corners = np.unique(faces, return_inverse=True)
    points, out, down, deep, corners = points[used], out[used], down[used], deep[used], corners.reshape(-1, 3)
    for _ in range(30):  # less deep wherever a face would turn over, as in a narrow valley
        moved = points - down * deep[:, None]
        front = unit(facing(moved, corners))
        wrong = (front * unit(facing(points, corners))).sum(1) < 0.3
        wrong[crossings(moved[corners], front, (np.zeros(len(corners)),) * 2, EXACT * np.abs(moved).max())[0]] = True
        if not wrong.any():
            break
        deep[np.unique(corners[wrong])] *= 0.7
    corners = corners[~wrong]
    if some is not None:
        near, bare = np.flatnonzero(far[used] < BARED * k), np.zeros(len(moved), bool)
        if len(near):
            bare[near] = ~hidden(some, moved[near], out[near], k)
        for _ in range(12):  # from its edge inward
            ends, count = np.unique(np.sort(np.stack([corners, np.roll(corners, -1, 1)], 2).reshape(-1, 2), 1), axis=0, return_counts=True)
            shown = bare & np.isin(np.arange(len(moved)), ends[count == 1])
            if not shown[corners].any():
                break
            corners = corners[~shown[corners].any(1)]
        if not len(corners):
            return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int), DARK * color, np.zeros((0, 2))
    # Strands along the flow, laid on in patches. Each has its own piece of the picture.
    spots = [0]
    apart = np.linalg.norm(moved - moved[0], axis=1)
    while apart.max() > PATCH * k:
        spots.append(apart.argmax())
        apart = np.minimum(apart, np.linalg.norm(moved - moved[spots[-1]], axis=1))
    patch = nearest(moved[corners].mean(1), moved[spots])[0]
    along = flat(coat.hair.mixed(moved[spots], coat.flow.ways)[0], out[spots])
    over = (facing(moved, corners) * out[spots][patch]).sum(1) < 0  # where it turns away from the middle of its patch, the picture is mirrored on it
    pairs_, corners = np.unique(np.stack([np.repeat(patch, 3), np.repeat(over, 3), corners.ravel()], 1), axis=0, return_inverse=True)
    patch, _, own = pairs_.T
    away = moved[own] - moved[spots][patch]
    across = [(away * way[patch]).sum(1) / (size * k) for way, size in ((np.cross(out[spots], along), ACROSS), (along, ALONG))]
    uv = np.stack([(KINDS["solid"][0] + 1 + 0.97 * np.tanh(across[0])) / TILES, 0.5 + 0.48 * np.tanh(across[1] / 0.48)], 1)
    return moved[own], out[own], corners.reshape(-1, 3), DARK * color, uv


def hidden(some, places, out, k):
    """Which of these places have a card over them."""
    under, half = np.zeros(len(places), bool), (some.wide[:, None] * some.shape / 2).ravel()
    for row, spot in pairs(places, some.path.reshape(-1, 3), OVER * k):
        away = some.path.reshape(-1, 3)[spot] - places[row]
        up = (away * out[row]).sum(1)
        aside = np.sqrt(np.maximum((away ** 2).sum(1) - up ** 2, 0))
        under[row[(up > 0) & (aside < np.maximum(0.8 * half[spot], 0.0015 * k))]] = True
    return under


def ring(path, wide, k):
    """The band around the start of a tail."""
    axis = unit(path[2] - path[0])
    x = unit(np.cross(axis, np.eye(3)[np.abs(axis).argmin()]))
    y, large, small = np.cross(axis, x), 0.63 * wide, 0.18 * wide
    a, b = (x_.ravel() for x_ in np.meshgrid(np.linspace(0, 2 * np.pi, 16, False), np.linspace(0, 2 * np.pi, 7, False), indexing="ij"))
    away = np.outer(np.cos(a), x) + np.outer(np.sin(a), y)
    normal = away * np.cos(b)[:, None] + np.outer(np.sin(b), axis)
    i, j = (x_.ravel() for x_ in np.meshgrid(np.arange(16), np.arange(7), indexing="ij"))
    at = lambda i, j: i % 16 * 7 + j % 7
    faces = np.concatenate([np.stack([at(i, j), at(i + 1, j), at(i + 1, j + 1)], 1), np.stack([at(i, j), at(i + 1, j + 1), at(i, j + 1)], 1)])
    points = path[0] + axis * 0.01 * k + away * large + normal * small
    if (facing(points, faces) * normal[faces].mean(1)).sum() < 0:
        faces = faces[:, ::-1]
    return points, normal, faces


def shade(coat, cards):
    """How much open air each point sees through the cards around it: dark between and under locks. Kept in the colors, as games do."""
    points, faces, cell, k = cards["points"], cards["faces"], 0.003 * coat.k, coat.k
    grid = Grid(points.min(0) - 0.01 * k, points.max(0) + 0.01 * k, cell)
    a, b, c = points[faces].transpose(1, 0, 2)
    area, full = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2, np.zeros(grid.size.prod())
    for u, v in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
        at = np.round((a + (b - a) * u + (c - a) * v) / cell).astype(int) - grid.first
        full += np.bincount(np.ravel_multi_index(np.clip(at, 0, grid.size - 1).T, grid.size), area / 5 / cell ** 2, len(full))
    full = blurred(full.reshape(grid.size).astype("f4"), 0.6)
    near, far = coat.hair.closest(points)
    out = unit(coat.flow.out[near] * 0.8 * np.exp(-(far / (0.03 * k)) ** 2)[:, None] + cards["normals"] * 0.5)
    x = unit(np.cross(out, [0.3, 0.9, 0.2]))
    y, total = np.cross(out, x), 0
    rays = [out] + [unit(out * 0.75 + (x * np.cos(w) + y * np.sin(w)) * 0.66) for w in np.arange(6) * np.pi / 3]

    def open_(ray):
        met = 0
        for far in np.arange(0.0045 * k, 0.034 * k, cell):
            met = met + grid.at(full, points + ray * far)
        return np.exp(-met)
    with ThreadPoolExecutor(THREADS) as pool:
        total = sum(pool.map(open_, rays)) / len(rays)
    return 0.05 + 0.95 * np.clip(1.35 * total, 0, 1) ** 0.95


# The file

def write(out, cards, picture=None):
    """One mesh. Without a picture it is plain clay, for a stage that hands in shape alone."""
    held = {"POSITION": cards["points"], "NORMAL": cards["normals"], "TEXCOORD_0": cards["uv"]}
    if picture:
        held |= {"TANGENT": cards["tangents"], "COLOR_0": np.clip(cards["colors"], 0, 1)}
    views, accessors, data = [], [], b""
    for rows, kind in [*((rows.astype("<f4"), 5126) for rows in held.values()), (cards["faces"].astype("<u4").reshape(-1, 1), 5125)]:
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": rows.nbytes, "target": 34962 if kind == 5126 else 34963})
        accessors.append({"bufferView": len(views) - 1, "componentType": kind, "count": len(rows), "type": "SCALAR" if rows.shape[1] == 1 else f"VEC{rows.shape[1]}", "min": rows.min(0).tolist(), "max": rows.max(0).tolist()})
        data += rows.tobytes()
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "Hair cards", "mesh": 0}],
           "meshes": [{"name": "Hair cards", "primitives": [{"attributes": {name: i for i, name in enumerate(held)}, "indices": len(held), "material": 0}]}],
           "accessors": accessors, "bufferViews": views, "materials": [{**CLAY, "doubleSided": True}]}
    if picture:
        file = io.BytesIO()
        picture.save(file, "PNG")
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(file.getvalue())})
        data += file.getvalue() + b"\0" * (-len(file.getvalue()) % 4)
        doc |= {"images": [{"bufferView": len(views) - 1, "mimeType": "image/png"}], "textures": [{"source": 0}],
                "materials": [{"name": "Hair", "doubleSided": True, "alphaMode": "MASK", "alphaCutoff": CUT, "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": ROUGH}}]}
    save(out, glb(doc, data))


# What is wrong with it

def patches(mask, whole):
    """Every patch of pixels that touch: how many of it are in `mask`, one in the middle of those, and all of them. What `whole` has beside the mask only joins them,
    and a patch that reaches the border of the picture is no hole."""
    if not mask.any():
        return
    rows = np.full(mask.shape, -1)
    rows[whole] = np.arange(whole.sum())
    beside = [np.stack([a[(a >= 0) & (b >= 0)], b[(a >= 0) & (b >= 0)]], 1) for a, b in ((rows[1:], rows[:-1]), (rows[:, 1:], rows[:, :-1]))]
    group, spots = joined(int(whole.sum()), np.concatenate(beside)), np.argwhere(whole)
    outside = group[((spots == 0) | (spots == np.array(mask.shape) - 1)).any(1)]
    use = mask[whole] & ~np.isin(group, outside)
    for one, count in zip(*np.unique(group[use], return_counts=True)):
        mine = spots[use & (group == one)]
        yield count, mine[np.linalg.norm(mine - mine.mean(0), axis=1).argmin()][::-1], mine[:, ::-1]


class Around:
    """The hair seen from all around, to find where its clay hides everything but the cards do not: skin that shows, or nothing at all behind them.
    Between a lifted curl and the hair, at the places `under` it, nothing at all is a hole too, unless one looks `along` the curl. Skin within `tips` of
    where the hair ends is fine, and so is the neck behind a flat cut."""

    def __init__(self, coat, head, clay, picture, under, along, tips):
        self.coat, self.under, self.along, self.tips = coat, under, along, tips
        low, high = coat.flow.points.min(0), coat.flow.points.max(0)
        low[1] = max(low[1], high[1] - 1.3 * coat.size)  # long hair hangs in the open below that
        self.middle, self.tall = (low + high) / 2, 1.15 * np.linalg.norm(high - low)
        self.n = int(min(self.tall / (FINE * coat.k), 900))
        small = picture.getchannel("A")
        self.small = np.asarray(small.resize((small.width // SOFTER, small.height // SOFTER), Image.Resampling.BOX)) / 255  # about as a viewer sees it from there
        self.cut = coat.cut_ends()

        def look(angle):
            camera, n = Camera(*angle, tuple(self.middle), self.tall), self.n
            skin, over = (seen(parts, camera, (n, n), (0, 0), 1, (n, n))[0] for parts in (head, [clay]))
            hair = np.asarray(Image.fromarray((over > skin).reshape(n, n).astype("u1") * 255).filter(ImageFilter.MinFilter(9))) > 0
            return angle, camera, skin, over, hair, np.where(skin > -np.inf, 1, 0)
        with ThreadPoolExecutor(THREADS) as pool:
            self.views = list(pool.map(look, AROUND))

    def add(self, cards):
        """Put these cards in every view."""
        surface, uv, small = SimpleNamespace(points=cards["points"], faces=cards["faces"]), cards["uv"][cards["faces"]], self.small

        def put(view):
            _, camera, skin, _, _, what = view
            piece = Piece(surface, camera, (self.n, self.n), 1)
            for face, pixel, depth in fragments(piece.spots, piece.faces, (self.n, self.n), 0):
                front = (depth > skin[pixel]) & (what[pixel] < 2)
                face, pixel = face[front], pixel[front]
                x, y = (piece.put(None, face, pixel).at(uv) * small.shape[::-1]).astype(int).T
                what[pixel[small[np.clip(y, 0, small.shape[0] - 1), np.clip(x, 0, small.shape[1] - 1)] >= CUT]] = 2
        with ThreadPoolExecutor(THREADS) as pool:
            list(pool.map(put, self.views))

    def holes(self, share=1.0, beside=THINS):
        """Every hole that is worth saying, or that large a `share` of it, and not right `beside` an ear or the outline, largest first: its area, whether skin
        shows in it, where it is, from which angle, and places all over it, on the skin or on the clay."""
        coat, n, one_pixel, k = self.coat, self.n, (self.tall / self.n) ** 2, self.coat.k
        ear = coat.skin[coat.ear]  # hair is meant to thin out there, and at its edge

        def off(ends, spots):
            return np.linalg.norm(spots[:, None] - ends, axis=2).min(initial=1)

        def look(view):
            angle, camera, skin, over, hair, what = view
            what, found = what.reshape(n, n).copy(), []
            put = lambda spots, deep: np.array([camera.place((x + 0.5, y + 0.5), deep[y * n + x], (n, n)) for x, y in spots]).reshape(-1, 3)
            y, x = np.nonzero((what == 1) & hair)
            bare = coat.of_skin.closest(put(zip(x, y), skin))[0]
            shown = ~coat.covered[bare]
            what[y[shown], x[shown]] = 3  # skin beyond the hair, past its edge
            for kind, least in ((0, THROUGH), (1, HOLE)):
                for count, pixel, all_ in patches((what == kind) & hair, (what == kind) & (hair | (kind == 0))):
                    ends = np.concatenate([put([pixel], deep) for deep in ((over, skin) if kind else (over,))])  # on the clay and on the skin
                    if count * one_pixel > share * least * k ** 2 and off(ends, ear) > beside * k and (off(ends[:1], self.cut) > THINS * k or off(ends[-1:], coat.shore) > BEHIND * k) and off(ends, coat.edge) > (self.tips if kind else beside) * k and not (kind and off(ends[-1:], coat.shore) < self.tips * k):
                        found.append((count * one_pixel, kind, ends[-1], angle, put(all_, skin if kind else over)))
            mine = self.under[np.abs((self.along * camera.toward(self.under)).sum(1)) < 0.7]
            if len(mine):
                at = np.clip(camera.project(mine, (n, n))[:, :2].astype(int), 0, n - 1)
                mask = np.zeros((n, n), "u1")
                mask[at[:, 1], at[:, 0]] = 255
                mask = (np.asarray(Image.fromarray(mask).filter(ImageFilter.MaxFilter(2 * round(BESIDE * n / self.tall * k) + 1))) > 0) & (what == 0)
                for count, pixel, _ in patches(mask, mask):
                    if count * one_pixel > UNDER * k ** 2:
                        found.append((count * one_pixel, 0, mine[np.abs(at - pixel).sum(1).argmin()], angle, np.zeros((0, 3))))
            return found
        with ThreadPoolExecutor(THREADS) as pool:
            return sorted(sum(pool.map(look, self.views), []), key=lambda one: -one[0])


def apart(found, k):
    """The same hole seen from several sides counts once."""
    once = []
    for one in found:
        if all(np.linalg.norm(one[2] - other[2]) > 0.012 * k or one[1] != other[1] for other in once):
            once.append(one)
    return once


def filled(coat, around, some, cards, said):
    """The cards with short ones in every hole that `around` finds, and what is still open after a few rounds."""
    for turn in range(ROUNDS):
        found = around.holes(FILL, 0.4 * THINS)
        more = [filler(coat, np.concatenate(places), kind, said["seed"], turn) for kind in (0, 1) if (places := [one[4] for one in found if one[1] == kind and len(one[4])])]
        more = together(more)
        if not len(more):
            break
        more, new, folded = laid(coat, more, said)
        more, new, _ = without(more, new, folded, folded)
        around.add(new)
        cards = {**{key: np.concatenate([cards[key], new[key] + (len(some) if key == "lock" else 0)]) for key in new if key != "faces"}, "faces": np.concatenate([cards["faces"], new["faces"] + len(cards["points"])])}
        some = together([some, more])
    return some, cards, around.holes()


def on_face(coat, some, cards):
    """The cards that lie over an ear, and those over bare skin away from the hair, with a place where each does. Curls that hang free are meant to."""
    points = cards["points"]
    use = cards["lock"] >= 0
    near, far = coat.of_skin.closest(points)
    ear = use & coat.over_ear(points, 0.012)
    skin = use & ~coat.ear[near] & ~coat.covered[near] & (coat.to_edge[near] > 0.025 * coat.k) & (far < 0.01 * coat.k)
    return [(who, points[mask][first]) for mask in (ear, skin) for who, first in [np.unique(cards["lock"][mask], return_index=True)]]


def rooted(coat, some):
    """Which locks start neither in the skin nor under the hair."""
    root = some.path[:, 0]
    in_open = (coat.above(root) > 0.004 * coat.k) & (coat.on(root)[0] > -0.001 * coat.k)
    held = np.isin(some.drawn, some.drawn[(some.drawn >= 0) & (some.layer == "curl") & ~in_open])  # one card of a lock hides the roots of the others
    return np.flatnonzero(in_open & ~held & ~np.isin(some.layer, ["back", "hook", "tail", "lock", "strand", "wisp"]))


# The picture

def sheet(head, cards, coat, views, notes, title):
    low, high = coat.flow.points.min(0), coat.flow.points.max(0)
    every = np.concatenate([p.points for p in cards])
    low, high = np.minimum(low, every.min(0)), np.maximum(high, every.max(0))
    middle, tall, size = (low + high) / 2, 1.12 * max(np.ptp(np.stack([low, high]), 0).max(), 1.2 * coat.size), 460
    cameras = [(Camera(yaw, up, tuple(middle), tall), f"Cards  {name}") for name, yaw, up in SHOWN]
    close_up = (coat.flow.points.min(0) + coat.flow.points.max(0)) / 2
    if tall > 1.5 * coat.size * 1.2:
        close_up = np.array([close_up[0], coat.flow.points[:, 1].max() - 0.5 * coat.size, close_up[2]])
    cameras.append((Camera(-50, 10, tuple(close_up + unit(np.array([[-1, 0.2, 0.8]]))[0] * 0.2 * coat.size), 0.62 * coat.size), "Cards  close"))
    pictures = []
    for view in views:
        xyz = view.camera.project(close_up[None], view.size)[0]
        scale = view.size[1] / view.camera.height * (xyz[2] if view.camera.fov else 1)  # pixels in a meter there
        wide = 1.45 * coat.size * scale
        cut = view.picture.convert("RGBA").crop([round(v) for v in (xyz[0] - wide / 2, xyz[1] - wide / 2, xyz[0] + wide / 2, xyz[1] + wide / 2)]).resize((size, size), Image.Resampling.LANCZOS)
        pictures.append((on_paper(cut), view.name))
        cameras.append((replace(view.camera, center=tuple(close_up), height=wide / scale, fov=0), f"Cards as in {view.name}"))
    found = surfaces([*head, *cards])
    drawn = [(tiles[0], name) for tiles, (_, name) in zip(draw_views([(found, camera, (size, size), SMOOTH) for camera, _ in cameras], lights(None)[:1]), cameras)]
    beside = [tile for pair in zip(pictures, drawn[len(SHOWN) + 1:]) for tile in pair]
    return page("Hair cards", [title, *notes], [*in_rows(beside, 4), *in_rows(drawn[:len(SHOWN) + 1], 3)])


def hair_cards(args):
    begun = time.perf_counter()
    if args.quick and (args.out or args.bare or args.curves or args.show):
        raise Unreadable("--quick only draws a picture. Leave out --out, --bare, --curves and --show.")
    if not args.quick and (args.angle or args.around):
        raise Unreadable("--angle and --around only work with --quick.")
    if not args.quick and not args.out:
        raise Unreadable("Pass --out CARDS.glb to save the hair cards, or --quick look.png for a quick preview.")
    for path, end in ((args.out, ".glb"), (args.bare, ".glb"), (args.curves, ".json"), (args.show, ".png"), (args.quick, ".png")):
        if path and path.suffix.lower() != end:
            raise Unreadable(f"{path.name} must end in {end}.")
    if args.bare and args.bare.resolve() == args.out.resolve():
        raise Unreadable("--out and --bare need different names.")
    said = load(args.source)
    parts = read([args.model])
    chosen = named([said["part"]], parts) if said["part"] else [max(range(len(parts)), key=lambda n: np.ptp(parts[n].points, 0).prod())]
    if len(chosen) != 1:
        raise Unreadable(f'"part" must match one part in {args.model.name}, but "{said["part"]}" matched {len(chosen)}. Use a more specific part name.')
    skin = parts[chosen[0]]
    points, faces, others = read_clay(args.hair)
    rough = np.ptp(points, 0).max()
    if not (nearest(points[::max(len(points) // 200, 1)], skin.welded[0])[1].min() < 0.1 * rough):
        raise Unreadable(f"{args.hair.name} is nowhere near {skin.title}. Both need the same place and size.")
    coat = Coat(skin.welded, finer(points, faces, rough / 60, rough / 700))
    if not coat.covered.any() or coat.outer.sum() < 50:
        raise Unreadable(f"{args.hair.name} covers no skin of {skin.title}. Check that both share the same place and size and that the clay sits on the scalp.")
    if coat.usual < THINNEST * coat.k:
        raise Unreadable(f"{args.hair.name} is only {' thick in most places. Cards need '.join(told_apart(coat.usual, THINNEST * coat.k))} or more: make the clay thicker.")
    if (open_ := coat.hangs()).max() > HANGING * coat.k:
        far, most = told_apart(open_.max(), HANGING * coat.k)
        raise Unreadable(f"{args.hair.name} hangs free of the skin by up to {far}, e.g. at {place(coat.clay[open_.argmax()])}. Long loose hair is not supported: keep the clay within {most} of the head and neck, or tie it with \"gather\" and \"tail\".")
    notes = [f"{args.hair.name} has {many(others, 'extra closed piece')} that got no cards (only the largest piece is covered). Join them into one piece if they should have cards."] if others else []

    given = [places for places, _ in said["strokes"]] + [one["places"] for one in said["curls"]] + [(said["grows"] or ([],))[0], said["flow"]["start"] or [], said["flow"]["gather"] or []]
    asked = {view for _, view, _ in sum(given, []) if isinstance(view, str) and view != "space" and view not in VIEWS}
    views = []
    if args.marks:
        marks = open_marks(args.marks, twice=True)
        names = picture_names([args.marks.parent / given["file"] for given in marks["pictures"]])
        views = read_views(args.marks, marks, parts, set(names) & asked or set(names[:2]))
    eyes = Eyes(args.source.parent, views, coat.size, said["unit"])
    flip = np.array([-1, 1, 1])
    body = [Part("Hair", coat.clay, coat.faces)]
    land = lambda places: eyes.land(places, body, "the hair", [skin])
    flow, starts = said["flow"], []
    if flow["start"]:
        spots = land(flow["start"])
        starts.append((spots if len(spots) == 1 else smooth(spots), flow["turn"]))
    if said["grows"]:
        line = smooth(eyes.land(said["grows"][0], [skin], skin.title))
        starts.append((np.concatenate([line, line * flip]) if said["grows"][1] else line, flow["sweep"]))
    strokes, spots = [], land(sum((places for places, _ in said["strokes"]), []))  # all at once, which is much faster
    for (places, mirror), own in zip(said["strokes"], np.split(spots, np.cumsum([len(places) for places, _ in said["strokes"]])[:-1])):
        line = curve(np.c_[own], STEP * coat.k)
        strokes += [(line * side, 0.006 * coat.k) for side in (1, flip)[:1 + mirror]]
    gather = land(flow["gather"]) if flow["gather"] else None
    coat.comb(starts, gather, strokes)

    under = np.zeros((0, 6))
    if gather is not None:
        tail = None
        if said["tail"] is not None:
            rows = smooth_rows(said["tail"])
            tail = rows[:, :3], rows[:, 3]
        made = tied(coat, said["seed"], gather[0], tail, said["wave"])
        hangs = np.isin(made.layer, ["tail", "lock", "strand"])
        some = together([made.take(hangs), off_ears(coat, made.take(~hangs), True), off_ears(coat, hairline(coat, said["seed"]))])
    else:
        curls, under = draw_curls(coat, eyes, said, [*body, skin])
        some = curls if args.quick and len(curls) else together([curls, tint(coat, off_ears(coat, loose(coat, said, said["seed"], curls)), curls)])
    if not len(some):
        raise Unreadable("No card fits on this hair clay; it may be too thin. Make the clay thicker and run again.")

    picture, spot = paint_strands()
    some, cards, folded = laid(coat, some, said)
    wrong = np.concatenate([folded, *(who for who, _ in on_face(coat, some, cards))]).astype(int)
    some, cards, folded = without(some, cards, folded, wrong[some.drawn[wrong] < 0])  # nobody misses one of those
    p, n, f, color, uv = inside(coat, said["color"], some.take(some.drawn >= 0), None if args.quick else some)
    if len(f):
        cards = added(cards, p, n, f, color, uv)
    if args.quick:
        return glance(args, said, coat, parts, some, cards, folded, picture, spot, begun)
    around = Around(coat, parts, body[0], picture, under[:, :3], under[:, 3:], TIPS if gather is None else THINS)  # the fine hairs around tied hair are meant to let skin through
    around.add(cards)
    some, cards, found = filled(coat, around, some, cards, said)
    cards = finished(coat, said, some, cards, spot)
    write(args.out, cards, picture)
    if args.bare:
        write(args.bare, cards)
    if args.curves:
        save(args.curves, json.dumps({"unit": "m", "order": "root to tip", "curves": [{"layer": str(some.layer[i]), **({"lock": whose(said, some.drawn[i], "title")} if some.drawn[i] >= 0 else {}), "wide": round(float(some.wide[i]), 5), "points": np.round(some.path[i], 5).tolist()} for i in range(len(some))]}).encode())

    done = read([args.out])
    title = f"{args.out.name}: {many(len(some), 'card')}, {many(len(cards['faces']), 'triangle')}, {len(cards['points']):,} vertices"
    notes += folds(said, some, folded)
    found = apart(found, coat.k)
    other = " Draw a curl over the spot." if gather is None else ""
    for kind, words, fix in ((0, "You can look through the hair", " Lay any lifted curl closer to the hair or draw another curl behind it." if len(under) else other),
                             (1, "Bare skin shows through the hair", other)):
        if mine := [one for one in found if one[1] == kind]:
            where = "; ".join(f"{place(spot)} ({area * 1e6:.0f} mm², from {angle[0]}°, {angle[1]}° up)" for area, _, spot, angle, _ in mine[:SAID])
            notes.append(f"{words} at {many(len(mine), 'place')}: {where}{' and more' if len(mine) > SAID else ''}.{fix}")
    notes += misplaced(coat, said, some, cards)
    if args.show:
        save_sheet(sheet(parts, done, coat, views, notes, title + "."), args.show)
    return "\n".join([f"{title}, in {time.perf_counter() - begun:.0f} s.", *notes])


def finished(coat, said, some, cards, spot):
    """With the shadow of other hair, the band and what a picture of bumps needs. Shadow counts less on single hairs."""
    fine = np.r_[some.layer == "edge", False][cards["lock"]]
    cards["colors"] = cards["colors"] * (shade(coat, cards) ** np.where(fine, 0.35, 1))[:, None]
    if said["band"] is not None:
        cards = added(cards, *ring(*tail_start(said["tail"]), coat.k), said["band"], spot)
    return with_tangents(cards)


def glance(args, said, coat, parts, some, cards, folded, picture, spot, begun):
    """A quick picture of the drawn locks on the dark layer, or of all hair where none is drawn. No holes are looked for and no model is saved."""
    cards = finished(coat, said, some, cards, spot)
    views = [tuple(a) for a in args.angle] or GLANCE
    with tempfile.TemporaryDirectory() as held:
        file = Path(held) / "cards.glb"
        write(file, cards, picture)
        hair = read([file])
        if args.around:
            point, tall, _ = close([*hair, *parts], args.around)
            cameras, size = [Camera(*v, point, tall) for v in views], (WIDE, WIDE)
        else:
            cameras, size = frame(hair, views, WIDE)
        drawn = draw_views([(surfaces([*parts, *hair]), camera, size, 1) for camera in cameras], lights(None)[:1])
    locks_ = len(np.unique(some.drawn[some.drawn >= 0]))
    what = f"only the {many(locks_, 'drawn lock')}" if locks_ else "all hair, with no locks drawn"
    title = f"Quick look—{what}, not the finished hair"
    notes = ["No holes were checked and no model was saved.", *folds(said, some, folded), *misplaced(coat, said, some, cards)]
    save_sheet(page("Hair cards, quick look", [title + ".", *notes], in_rows([(tiles[0], camera.label) for tiles, camera in zip(drawn, cameras)], 2)), args.quick)
    return "\n".join([f"{args.quick.name}: {title}, in {time.perf_counter() - begun:.0f} s.", *notes])


def whose(said, n, what="name"):
    """The name of the curl a card belongs to."""
    return said["curls"][n // 2][what] + " (mirrored side)" * (n % 2)


def names(said, some, rows):
    return ": " * bool(who := sorted({whose(said, n) for n in some.drawn[rows] if n >= 0})) + ", ".join(who)


def folds(said, some, folded):
    if not len(folded):
        return []
    return [f'Cards fold over themselves: {len(folded)}, e.g. at {place(some.path[folded[0], PLACES // 2])}{names(said, some, folded)}. Widen the bend on that curl or lower its "wide".']


def misplaced(coat, said, some, cards):
    """What to say about cards over an ear or the face, and those that start in the open."""
    notes = []
    free = np.array([one["free"] for one in said["curls"] for _ in range(2)] + [False])
    for (some_, spots), words in zip(on_face(coat, some, cards), ("an ear", "bare skin away from the hair")):
        meant = free[some.drawn[some_]]
        if len(some_ := some_[~meant]):
            notes.append(f'Cards over {words}: {len(some_)}, e.g. at {place(spots[~meant][0])}{names(said, some, some_)}. Move the curl away or set "free": true if it should hang there.')
    in_open = rooted(coat, some)
    for loose_, words, fix in ((in_open[some.drawn[in_open] >= 0], "Drawn curls", "Start that curl deeper inside the hair."), (in_open[some.drawn[in_open] < 0], "Cards the tool laid by itself", "Smooth the hair clay at that spot.")):
        if len(loose_):
            notes.append(f"{words} start in the open: {many(len(loose_), 'card')}, e.g. at {place(some.path[loose_[0], 0])}{names(said, some, loose_)}. {fix}")
    return notes


def told_apart(one, other):
    """Two different lengths in as few digits as show that they differ."""
    return next(pair for digits in range(2, 18) if (pair := (length(one, digits), length(other, digits)))[0] != pair[1] or digits == 17)


def smooth_rows(rows):
    """The path of a tail with its widths, close together and at even steps."""
    line = curve(rows, np.linalg.norm(np.diff(rows[:, :3], axis=0), axis=1).sum() / 240)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, far[-1], 121), far, x) for x in line.T], 1)


def tail_start(tail):
    rows = smooth_rows(tail)
    return rows[:, :3], rows[0, 3]


def tint(coat, some, curls):
    """Cards that run along a drawn lock with a color of its own take that color, each from a little farther or nearer. Every lock is judged by itself, so
    one that only crosses a card or touches it changes nothing."""
    if not len(some):
        return some
    places, whole = some.path[:, ::6], unit(some.path[:, -1] - some.path[:, 0])[:, None]  # from end to end, since waves turn it here and there
    reach = 0.007 * coat.k * Luck(some.key, "tint").uniform(0.7, 1.3, 1)
    most, least = np.full(len(some), 0.4), np.full(len(some), np.inf)  # of a card that has to run along a lock, and how far away the best one is
    for lock in np.unique(curls.drawn[np.isfinite(curls.color[:, 0])]):
        own = curls.take(curls.drawn == lock)
        far = nearest(places.reshape(-1, 3), own.path[:, ::3].reshape(-1, 3), most=0.05 * coat.k)[1].reshape(places.shape[:2])
        middle = own.path.mean(0)
        way = ways(middle[None])[0][nearest(places.reshape(-1, 3), middle)[0]].reshape(places.shape)
        share, far = ((far < reach) & (np.abs((whole * way).sum(2)) > ALONGSIDE)).mean(1), np.minimum(far, reach).mean(1)
        better = (share > most) | (share == most) & (far < least)
        some.color[better], most[better], least[better] = own.color[0], share[better], far[better]
    return some


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("model", type=Path, metavar="HEAD.glb")
    ap.add_argument("hair", type=Path, metavar="HAIR.glb")
    ap.add_argument("source", type=Path, metavar="CARDS.json")
    ap.add_argument("--marks", type=Path, metavar="MARKS.json")
    ap.add_argument("--out", type=Path, metavar="CARDS.glb")
    ap.add_argument("--bare", type=Path, metavar="BARE.glb")
    ap.add_argument("--curves", type=Path, metavar="CURVES.json")
    ap.add_argument("--show", type=Path, metavar="PICTURE.png")
    ap.add_argument("--quick", type=Path, metavar="PICTURE.png")
    ap.add_argument("--angle", type=float, nargs=2, action="append", default=[], metavar=("YAW", "ELEVATION"))
    ap.add_argument("--around", type=float, nargs=4, metavar=("X", "Y", "Z", "HEIGHT"))
    start(hair_cards, ap, ("out", "show", "bare", "curves", "quick"))
