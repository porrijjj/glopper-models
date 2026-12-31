"""Read the materials of a model as glTF means them, and look their maps up the way an engine does.

Colors in here are amounts of light. `to_light` and `to_screen` turn a picture's numbers into them and back.
"""
import base64
import io
from dataclasses import dataclass, field
from functools import cached_property, lru_cache

import numpy as np
from PIL import Image

from model import Unreadable, facing, unit

MAPS = {"color": "color", "bumps": "bumps (normal map)", "rough": "roughness and metal", "shade": "shade", "glow": "glow"}  # what we call each
DRAWN = {"KHR_materials_unlit", "KHR_materials_emissive_strength", "KHR_texture_transform"}
SIDEWAYS = 16  # looks along a slanted surface at most, as engines do at their best setting
NO_MAP = 1024  # pixels, for a layout that has no picture yet


def to_light(c):
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0.04045) + 0.055) / 1.055) ** 2.4)


def to_screen(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0.0031308) ** (1 / 2.4) - 0.055)


PLAIN = (np.arange(256) / 255).astype("f4")
LIGHT_OF = to_light(PLAIN).astype("f4")


class Texture:
    """A picture with all its smaller versions in one long row of pixels, each half as large as the one before."""

    def __init__(self, picture, color):
        self.size, self.color = picture.size, color
        self.sizes, rows = [picture.size], [np.asarray(picture)]
        decode, encode = (to_light, to_screen) if color else (lambda c: c,) * 2
        bands = [Image.fromarray(band.astype("f4")) for band in (*np.moveaxis(decode(rows[0][..., :3] / np.float32(255)), 2, 0), rows[0][..., 3] / np.float32(255))]
        while max(self.sizes[-1]) > 1:
            self.sizes.append(tuple(max(n // 2, 1) for n in self.sizes[-1]))
            bands = [band.resize(self.sizes[-1], Image.Resampling.BOX) for band in bands]
            small = np.stack([np.asarray(band) for band in bands], 2)
            small[..., :3] = encode(small[..., :3])
            rows.append((small * 255).round().astype("u1"))
        self.pixels = np.concatenate([np.ascontiguousarray(row).view("u4").ravel() for row in rows])  # four channels in one number, which is faster to look up
        self.sizes = np.array(self.sizes)
        self.starts = np.r_[0, np.cumsum(self.sizes.prod(1))[:-1]]

    def at(self, uv, level, wrap, blocky):
        """The color at these places, mixed from the four pixels around each, in one of the smaller versions for each place."""
        size = self.sizes[level]
        spot = uv * size - 0.5
        if blocky is not None:
            spot = np.where(blocky[:, None], np.floor(spot + 0.5), spot)
        low = np.floor(spot)
        share, low = (spot - low).astype("f4"), low.astype(np.int64)
        (x, y), wide = [[wrapped(low[:, i] + step, size[:, i], wrap[i]) for step in (0, 1)] for i in (0, 1)], size[:, 0]
        total, start = np.zeros((len(uv), 4), "f4"), self.starts[level]
        for i in (0, 1):
            for j in (0, 1):
                some = self.pixels.take(start + y[j] * wide + x[i]).view("u1").reshape(-1, 4)
                part = (share[:, 0] if i else 1 - share[:, 0]) * (share[:, 1] if j else 1 - share[:, 1])
                total[:, :3] += (LIGHT_OF if self.color else PLAIN)[some[:, :3]] * part[:, None]
                total[:, 3] += PLAIN[some[:, 3]] * part
        return total


def wrapped(n, size, mode):
    if mode == 33071:  # the edge goes on
        return np.clip(n, 0, size - 1)
    if mode == 33648:  # every other one is mirrored
        n = n % (2 * size)
        return np.minimum(n, 2 * size - 1 - n)
    return n % size


@lru_cache(None)
def texture(data, color):
    """Kept, as several versions of a model often hold the same pictures."""
    return Texture(Image.open(io.BytesIO(data)).convert("RGBA"), color)


@dataclass
class Map:
    """One picture as a material uses it."""
    texture: Texture
    coordinates: int = 0                                    # which set of them
    turn: np.ndarray = field(default_factory=lambda: np.eye(2))  # with `shift`, from the model's coordinates to the picture's
    shift: np.ndarray = field(default_factory=lambda: np.zeros(2))
    wrap: tuple = (10497, 10497)
    blocky: bool = False                                    # asks for hard pixels up close
    far: int = 9987                                         # what it asks for from afar, in glTF's numbers
    amount: float = 1                                       # how strong bumps or shade are

    def lies_as(self, other):
        return (self.coordinates, self.wrap, self.blocky, self.far) == (other.coordinates, other.wrap, other.blocky, other.far) and np.array_equal(np.c_[self.turn, self.shift], np.c_[other.turn, other.shift])

    @property
    def smaller(self):
        """Whether it may be looked up in its smaller versions, which engines call mipmaps."""
        return self.far not in (9728, 9729)

    def __call__(self, uv, steps, face=slice(None)):
        """The color at each place. `steps` has how far one pixel to the right, and one down, goes in the model's coordinates on every face, (n, 2, 2),
        and `face` which of them each place is on. Looks as far as a pixel reaches, several times along its longer side where the surface is slanted,
        so nothing shimmers and little gets lost."""
        uv, steps = uv @ self.turn.T + self.shift, (steps @ self.turn.T) * self.texture.size
        (a, b), (c, d) = steps[:, 0].T, steps[:, 1].T
        e, f, g = a * a + c * c, a * b + c * d, b * b + d * d
        half = np.sqrt(((e - g) / 2) ** 2 + f * f)
        long, short = np.sqrt((e + g) / 2 + half), np.sqrt(np.maximum((e + g) / 2 - half, 0))
        way = np.where((e >= g)[:, None], np.stack([(e - g) / 2 + half, f], 1), np.stack([f, (g - e) / 2 + half], 1))
        way = unit(way) * long[:, None] / self.texture.size
        level = np.clip(np.log2(np.maximum(np.maximum(short, long / SIDEWAYS), 1e-9)), 0, len(self.texture.sizes) - 1)
        looks = np.where(long > 1, 2 ** np.ceil(np.log2(np.clip(long / np.maximum(short, 1e-9), 1, SIDEWAYS)) - 0.1).astype(int), 1)
        hard = np.where(level > 0, self.far in (9728, 9984, 9986), self.blocky)
        if not self.smaller:
            level, looks = 0 * level, np.ones_like(looks)
        elif self.far in (9984, 9985):  # only the nearest one
            level = np.round(level)
        way, level, looks, hard = way[face], level[face], looks[face], hard[face] if hard.any() else None
        found = np.zeros((len(uv), 4), "f4")
        for count in np.unique(looks):
            some = np.flatnonzero(looks == count)
            for look in range(count):
                place = uv[some] + way[some] * ((look + 0.5) / count - 0.5)
                low = level[some].astype(int)
                share = (level[some] - low).astype("f4")[:, None]
                near = self.texture.at(place, low, self.wrap, hard if hard is None else hard[some])
                between = np.flatnonzero(share)
                near[between] += (self.texture.at(place[between], low[between] + 1, self.wrap, hard if hard is None else hard[some][between]) - near[between]) * share[between]
                found[some] += near / count
        return found


class Material:
    """What a surface is made of, with everything glTF says when the file does not."""

    def __init__(self, file, about, lost=None):
        """`lost` takes a sentence for every map that cannot be read. Without it, the first one is refused."""
        about, base = about or {}, (about or {}).get("pbrMetallicRoughness", {})
        extra = about.get("extensions", {})
        self.name = about.get("name") or ("Unnamed material" if about else "No material")
        self.mode, self.cut, self.two_sided = about.get("alphaMode", "OPAQUE"), about.get("alphaCutoff", 0.5), about.get("doubleSided", False)
        self.color, self.metal, self.rough = np.array(base.get("baseColorFactor", (1, 1, 1, 1)), "f4"), base.get("metallicFactor", 1), base.get("roughnessFactor", 1)
        self.glow = np.array(about.get("emissiveFactor", (0, 0, 0)), "f4") * extra.get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
        self.unlit = "KHR_materials_unlit" in extra
        uses = {"color": base.get("baseColorTexture"), "bumps": about.get("normalTexture"), "rough": base.get("metallicRoughnessTexture"),
                "shade": about.get("occlusionTexture"), "glow": about.get("emissiveTexture")}
        self.maps = {}
        for what, use in uses.items():
            try:
                if use:
                    self.maps[what] = read_map(file, use, what)
            except Unreadable as e:
                if lost is None:
                    raise
                lost.append(f"{self.name}: {e}")
        self.pictures = {what: file.json["textures"][uses[what]["index"]]["source"] for what in self.maps}
        self.left_out = sorted(e.removeprefix("KHR_materials_") for e in extra.keys() - DRAWN)

    @property
    def main(self):
        """The map that sharpness is counted in: the color, or else the largest."""
        return self.maps.get("color") or max(self.maps.values(), key=lambda m: m.texture.size, default=None)


def read_map(file, use, what):
    chosen = file.json["textures"][use["index"]]
    if "source" not in chosen:
        raise Unreadable(f"{file.path.name} keeps its {MAPS[what]} only as {', '.join(chosen.get('extensions', ['nothing']))}. Export its pictures as PNG or JPEG.")
    held = file.json["images"][chosen["source"]]
    if "bufferView" in held:
        view = file.json["bufferViews"][held["bufferView"]]
        data = file.bytes[view.get("byteOffset", 0):][:view["byteLength"]]
    elif held.get("uri", "").startswith("data:"):
        data = base64.b64decode(held["uri"].partition(",")[2])
    else:
        raise Unreadable(f"{file.path.name} keeps its {MAPS[what]} in another file. Export one GLB with its pictures inside.")
    try:
        picture = texture(data, what in ("color", "glow"))
    except (OSError, SyntaxError, ValueError):
        raise Unreadable(f"The {MAPS[what]} in {file.path.name} is not a picture that can be read. Export it as PNG or JPEG.") from None
    how = file.json["samplers"][chosen["sampler"]] if "sampler" in chosen else {}
    moved = use.get("extensions", {}).get("KHR_texture_transform", {})
    turn = moved.get("rotation", 0)
    return Map(picture, moved.get("texCoord", use.get("texCoord", 0)), np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]) * moved.get("scale", (1, 1)),
               np.array(moved.get("offset", (0, 0)), float), (how.get("wrapS", 10497), how.get("wrapT", 10497)), how.get("magFilter") == 9728, how.get("minFilter", 9987), use.get("scale", use.get("strength", 1)))


class Surface:
    """The faces of one part that share a material. Everything about a corner has the shape (faces, 3, ...)."""

    def __init__(self, part, number, first, material):
        self.part, self.points, self.number, self.material = part, part.points, number, material
        self.faces = part.faces[first:first + len(part.surfaces[number][1])]
        self.normals = part.shading[first:first + len(self.faces)]
        self.smooth = part.normals is not None and not np.isnan(part.normals[first:first + len(self.faces)]).any()

    @cached_property
    def corners(self):
        return self.part.points[self.faces]

    def uv(self, coordinates):
        return self.part.corner_values(self.number, f"TEXCOORD_{coordinates}")

    @cached_property
    def paint(self):
        """The vertex colors, or None."""
        paint = self.part.corner_values(self.number, "COLOR_0")
        return paint if paint is None or paint.shape[2] == 4 else np.concatenate([paint, np.ones_like(paint[..., :1])], 2)

    @cached_property
    def missing(self):
        """The maps that have no coordinates to lie on."""
        return [what for what, m in self.material.maps.items() if self.uv(m.coordinates) is None]

    def map(self, what):
        return None if what in self.missing else self.material.maps.get(what)

    @cached_property
    def layout(self):
        """How the main picture lies on every face, as in `laid`, in its pixels. None without coordinates."""
        main = self.material.main
        uv = self.uv(main.coordinates if main else 0)
        return None if uv is None else laid(self.corners, uv @ main.turn.T * main.texture.size if main else uv * NO_MAP)

    @cached_property
    def tangents(self):
        """Which way the bump map's right side points at every corner, and in the fourth number whether its top is mirrored. The file's own, or else
        worked out as MikkTSpace does, which bakers and engines agree on: averaged by angle over the faces that share a corner's place, normal and
        coordinates and are not mirrored to each other."""
        own, bumps = self.part.tangents(self.number) if self.smooth else None, self.map("bumps")
        if own is not None:
            return own
        uv, places, normals = self.uv(bumps.coordinates) @ bumps.turn.T, self.corners, self.normals
        (a, b), (c, d) = np.moveaxis(uv[:, 1:] - uv[:, :1], 0, 2)
        area = a * d - b * c
        way = unit((places[:, 1] - places[:, 0]) * d[:, None] - (places[:, 2] - places[:, 0]) * b[:, None]) * np.sign(area)[:, None]
        sign = np.where((np.cross(facing(self.part.points, self.faces), way) * ((places[:, 2] - places[:, 0]) * a[:, None] - (places[:, 1] - places[:, 0]) * c[:, None]) * np.sign(area)[:, None]).sum(1) > 0, -1.0, 1.0)

        def flat(v):
            """Along the surface at each corner."""
            return unit(v - normals * (v * normals).sum(2, keepdims=True))
        to_next, to_last = flat(np.roll(places, -1, 1) - places), flat(np.roll(places, 1, 1) - places)
        angle = np.arccos(np.clip((to_next * to_last).sum(2), -1, 1))
        rows = np.concatenate([places, normals, uv, np.repeat(sign[:, None, None], 3, 1)], 2).reshape(-1, 9).astype("f4") + 0
        same = np.unique(rows.view(np.dtype((np.void, rows.itemsize * 9))).ravel(), return_inverse=True)[1].ravel()
        pull = (flat(np.repeat(way[:, None], 3, 1)) * angle[..., None]).reshape(-1, 3)
        total = np.stack([np.bincount(same, along)[same] for along in pull.T], 1).reshape(-1, 3, 3)
        lost = np.linalg.norm(total, axis=2) < 1e-9  # a face without area in the picture gives no direction, so any along the surface will do
        total[lost] = np.cross(normals[lost], np.eye(3)[np.abs(normals[lost]).argmin(1)])
        return np.concatenate([unit(total), np.repeat(sign[:, None, None], 3, 1)], 2)


@dataclass
class Laid:
    sharp: np.ndarray    # pixels of the picture for each meter
    stretch: np.ndarray  # how many times more of them one way than the other
    mirrored: np.ndarray
    area: np.ndarray     # in square meters


def laid(corners, uv):
    """How a picture lies on every face, from the coordinates of its corners in pixels."""
    along, across = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    normal = np.cross(along, across)
    double, long = np.linalg.norm(normal, axis=1), np.linalg.norm(along, axis=1)
    whole = double > 1e-12 * long ** 2  # and not squeezed to a line, as at the tip of a ball
    long = np.where(whole, long, 1)
    p, q = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    right = p / long[:, None]
    up = (q - right * ((along * across).sum(1) / long)[:, None]) / np.where(whole, double / long, 1)[:, None]
    total, turned = (right ** 2).sum(1) + (up ** 2).sum(1), right[:, 0] * up[:, 1] - right[:, 1] * up[:, 0]
    most = np.sqrt((total + np.sqrt(np.maximum(total ** 2 - 4 * turned ** 2, 0))) / 2)
    whole &= total > 0
    return Laid(np.where(whole, np.sqrt(np.abs(turned)), 0), np.where(whole, np.minimum(most ** 2 / np.maximum(np.abs(turned), 1e-300), 1e3), 1), whole & (turned > 0), double / 2)


def surfaces(parts, lost=None):
    """Every surface of these parts, with one Material for all that share it. For `lost` see there."""
    found, known = [], {}
    for part in parts:
        first = 0
        for number, (stored, faces) in enumerate(part.surfaces):
            key = id(part.file), stored.get("material")
            if key not in known:
                try:
                    known[key] = Material(part.file, part.materials[number], lost)
                except (KeyError, IndexError, TypeError) as e:
                    raise Unreadable(f"{part.file.path.name} is damaged: {e!r}.") from None
            if len(faces):
                found.append(Surface(part, number, first, known[key]))
            first += len(faces)
    return found
