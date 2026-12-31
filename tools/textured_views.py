"""Draw a model with its textures: in light from four sides, each map alone, how the pictures lie on it, bare bumps on clay, and cut-out edges.

glopper tool textured-views MODEL.glb --out views.png [--angle YAW ELEVATION]
glopper tool textured-views MODEL.glb --show layout --around 0.1 0.45 0.2 0.25 --out squares.png
glopper tool textured-views MODEL.glb --show bumps --earlier CLAY.glb --out bumps.png
glopper tool textured-views LOD1.glb --earlier LOD0.glb --pixels 216 86 --out switch.png
glopper tool textured-views MODEL.glb --around 0 1.6 0 0.36 --distance 0.7 --out talk.png

Without --show, one sheet has a small picture of everything the file holds. With --show, only what you name is drawn, large:

  lights  all maps together, lit from the left, the right, behind and below. Bumps that are the wrong way round look
          pushed in under one light and out under the other. A shadow that stays while the light moves is painted into
          the color. Highlights that look the same everywhere mean the roughness never changes.
  maps    each map alone, without any light, just as the picture has it.
  layout  a checkerboard on the texture coordinates, then stretch and sharpness as colors. All squares have the same
          number of texture pixels, so where they are smaller the surface is sharper. Mirrored places have violet
          squares and a mirrored F. Stretch and mirroring can be on purpose. Works before there is any map.
  bumps   only the normal map, on gray clay, lit from the left and from the right. Add the sculpted clay with
          --earlier to see both side by side.
  edges   cut-out and see-through surfaces on a light and a dark background, then each edge type in color.
          A one-sided surface is not there from behind, edge_on, as in an engine. Vertex colors come last.

Yaw 0 is the front and 90 is the model's own left side. Elevation 90 looks straight down.
--earlier draws other files beside the model, from the same camera at one scale, oldest first and the model last: an
earlier round, the full model beside a lighter level, or the clay. Give it once per version.
--pixels draws the model exactly this many pixels tall, as a game shows it from far away, and below that the same pixels
enlarged. Look at the sheet at its full size, because a shrunken sheet hides what this is for. Without --show it uses light
from the left. With --show edges you see whether thin strands vanish.
--distance METERS shows the model as a player sees it: in perspective, at its true size on a screen 1080 pixels high with a
30° field of view (look at the sheet at full size). Without --show it draws only light from the left and right; without
--angle, front and back, each slightly turned and from slightly above. Measured to --around or else the middle of the model;
small pictures are enlarged by whole pixels with no detail added, and anything larger than the screen is cut off at the sides.
Works with --earlier, not --pixels or --ruler.
From afar, textures use smaller copies (mipmaps), as engines do. Where the file disables them, each pixel samples one spot
of the full image, which flickers in a game as the camera moves.

Metal mirrors a simple room that is the same in every picture and stays with the viewer. Nothing casts a shadow.
"""
from hold_back import THREADS  # before NumPy

from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import cached_property, lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw

from model import FEW, Unreadable, listed, told_apart, unit
from picture import ENOUGH, LIGHT, OTHER_LIGHT, PAPER, SMOOTH, TROUBLE, USUAL, WIDE, Camera, afar, behind, close, close_up, command, distance, edge_on, enlarged, font, fragments, frame, from_afar, in_front, legend, length, packed, page, ruler, run, seen_in, shade, twice_area, weights
from textures import MAPS, NO_MAP, Map, Texture, surfaces, to_light, to_screen
from turnaround_sheet import LARGE, read_earlier

SMALL = 340            # pixels: a picture on the sheet of everything
MOST = 1920 * 1080     # pixels in one of those. A model that fills a whole screen is not far away
FINER = 4              # samples along each side of a pixel in a picture at its true size
LIGHTS = {"left": (-0.65, 0.45, 0.6), "right": (0.65, 0.45, 0.6), "behind": (0.3, 0.6, -0.75), "below": (0.1, -0.8, 0.6)}  # to the light, as the viewer sees it
BRIGHT = 2.6           # that light
ROOM = [((-0.8, 0.2, 0.55), 0.14, 0.6), ((0.8, 0.2, 0.55), 0.14, 0.6), ((0, 0.95, 0.3), 0.32, 0.16)]  # its three bright panels: where, how wide and how tall
NIGHT, GRAY = "#15181b", "#8f959b"  # behind cut-out edges, and behind maps, where both black and white stand out
STRETCHED, FINE, COARSE, MIRRORED, BARE = "#c2570c", "#1668b8", "#8a5a00", "#8b5cf6", "#3b4046"
EVEN = "#d6d5d0"
KINDS = {"OPAQUE": ("Solid", "#bab4ac"), "MASK": ("Cut-out", "#3f8f5b"), "BLEND": ("See-through", "#4a8fd0")}
SQUARES = 24           # about this many of them from the bottom of a picture to its top
# `paint` gives the light that comes from every sample. `firm` draws see-through surfaces solid wherever they show at all, and `backs` what an engine leaves out
Look = namedtuple("Look", "name paint firm backs paper", defaults=(False, False, PAPER))


# What the camera sees

class Piece:
    """The samples of a picture that show one surface."""

    def __init__(self, surface, camera, size, fine):
        self.surface, self.fine = surface, fine
        # `faces` are those of the surface, or what is in front of the camera of those that reach behind it. `whose` has the face each is a piece of.
        self.spots, self.faces, self.whose = in_front(surface, camera.project(surface.points, size, clay=True), camera, size)
        self.corners = self.spots[self.faces]
        self.double, self.back = twice_area(*self.corners.transpose(1, 0, 2)), behind(self.corners, edge_on(self.spots))
        self.wide, self.far = size[0], bool(camera.fov)
        if self.whose is not None:  # how much of each corner of the whole face is in each corner of its piece
            eye = camera.center + camera.axes()[:, 2] * camera.away
            self.whole = np.count_nonzero(np.isfinite(self.spots[surface.faces, 2]).all(1))  # those come first
            places = camera.place(self.corners[self.whole:, :, :2].reshape(-1, 2), self.corners[self.whole:, :, 2].ravel(), size).reshape(-1, 3, 3)
            self.mix = (places - eye) @ np.linalg.inv(surface.corners[self.whose[self.whole:]] - eye)

    def put(self, rows, faces, pixels):
        self.rows, self.piece, self.pixels = rows, faces, pixels
        self.on = faces if self.whose is None else self.whose[faces]
        self.weight = self.weights(pixels % self.wide, pixels // self.wide)
        return self

    def weights(self, x, y):
        slope, start = weights(self.corners[self.piece], self.double[self.piece], slice(None), y)
        weight = slope * (x + 0.5)[:, None] + start
        if self.far:  # what is nearer takes more of the picture
            weight *= self.corners[self.piece, :, 2]
            weight /= weight.sum(1, keepdims=True)
        return weight.astype("f4")

    def have(self, values, pieces=None):
        """What each corner of these pieces has, or of all of them."""
        if self.whose is None:
            return values if pieces is None else values[pieces]
        pieces = np.arange(len(self.faces)) if pieces is None else pieces
        found, cut = values[self.whose[pieces]], np.flatnonzero(pieces >= self.whole)
        if len(cut):
            found[cut] = self.mix[pieces[cut] - self.whole] @ found[cut]
        return found

    @property
    def once(self):
        """The weights in the middle of the pixel of the finished picture that each sample is in. A graphics card looks a map up only there."""
        middle = (self.fine - 1) / 2
        return self.weights(*(n // self.fine * self.fine + middle for n in (self.pixels % self.wide, self.pixels // self.wide)))

    def at(self, values, weight=None):
        """What lies at every sample, from what the corners have."""
        return np.einsum("ij,ijk->ik", self.weight if weight is None else weight, self.have(values, self.piece))

    def look(self, m, uv, coarser=1):
        """A map there. Several looks for each pixel would hide how one without smaller versions flickers, so it gets one, as in a game."""
        b, c = self.corners[:, [1, 2, 0]], self.corners[:, [2, 0, 1]]
        across = np.stack([(b - c)[..., 1], (c - b)[..., 0]], 1) / np.where(self.double, self.double, 1)[:, None, None]
        return m(self.at(uv), across @ self.have(uv) * coarser, self.piece) if m.smaller else m(self.at(uv, self.once), across @ self.have(uv) * self.fine, self.piece)

    def sample(self, what, coarser=1):
        m = self.surface.map(what)
        return self.look(m, self.surface.uv(m.coordinates), coarser)

    def opacity(self, coarser=1):
        s, found = self.surface, np.full((len(self.on), 1), self.surface.material.color[3])
        found *= 1 if s.map("color") is None else self.sample("color", coarser)[:, 3:]
        return found * (1 if s.paint is None else self.at(s.paint)[:, 3:])


class Seen:
    """All samples that show, `fine` times `fine` for each pixel, and what the surface is like at each."""

    def __init__(self, found, camera, size, fine, firm=False, backs=False):
        self.size, self.fine, self.axes = size, fine, camera.axes()
        big = size[0] * fine, size[1] * fine
        near, top, clear = np.full(big[0] * big[1], -np.inf), np.full(big[0] * big[1], -1), []
        pieces = [Piece(surface, camera, big, fine) for surface in found]
        pieces = list(zip(pieces, np.cumsum([0, *(len(piece.faces) for piece in pieces)]).tolist()))
        # What hides others comes first, and the nearest before the rest, so nobody looks up the maps of cut-out surfaces where they do not show.
        kinds = [{"OPAQUE": 0, "MASK": 1}.get(surface.material.mode, 1 if firm else 2) for surface in found]
        close = [piece.corners[..., 2].mean() if kind == 1 and len(piece.corners) else 0 for kind, (piece, _) in zip(kinds, pieces)]
        for n in np.lexsort((np.negative(close), kinds)):
            (piece, first), surface, material = pieces[n], found[n], found[n].material
            shown = np.flatnonzero(~piece.back | material.two_sided | backs)
            if kinds[n] == 1:  # the nearest faces first
                shown = shown[np.argsort(-piece.corners[shown, :, 2].mean(1), kind="stable")]
            for f, pixel, depth in fragments(piece.spots, piece.faces[shown], big, 1e-6 * camera.height):
                kept = np.flatnonzero(depth >= near[pixel])
                if material.mode != "OPAQUE" and (firm or material.mode == "MASK"):  # an engine decides this once for a whole pixel, from its size
                    kept = kept[piece.put(None, shown[f[kept]], pixel[kept]).opacity(fine)[:, 0] >= (material.cut if material.mode == "MASK" else 0.02)]
                f, pixel, depth = first + shown[f[kept]], pixel[kept], depth[kept]
                if material.mode == "BLEND" and not firm:
                    clear.append((f, pixel, depth))
                    continue
                before = near[pixel]
                np.maximum.at(near, pixel, depth)
                front = depth == near[pixel]
                top[pixel[front & (depth > before)]] = -1
                np.maximum.at(top, pixel[front], f[front])  # where two meet, the later one in the files shows, whichever came first here
        pixel = np.flatnonzero(top >= 0)
        self.solid, face, self.layers = len(pixel), top[pixel], []
        if clear:
            f, p, depth = map(np.concatenate, zip(*clear))
            kept = depth > near[p]
            f, p, depth = f[kept], p[kept], depth[kept]
            order = np.lexsort((depth, p))  # the furthest first
            f, p, depth = f[order], p[order], depth[order]
            # Where two faces of one surface meet, both cover the pixel, and it would count twice.
            once = np.r_[True, (np.diff(p) > 0) | (np.diff(depth) > 1e-9 * camera.height)][:len(p)]
            f, p = f[once], p[once]
            start = np.flatnonzero(np.r_[True, p[1:] != p[:-1]][:len(p)])
            layer = np.arange(len(p)) - np.repeat(start, np.diff(np.r_[start, len(p)]))
            by = np.argsort(layer, kind="stable")
            self.layers = [self.solid + some for some in np.split(by, np.cumsum(np.bincount(layer))[:-1])] if len(p) else []
            pixel, face = np.r_[pixel, p], np.r_[face, f]
        self.pixel, self.pieces = pixel, []
        for piece, first in pieces:
            rows = np.flatnonzero((face >= first) & (face < first + len(piece.faces)))
            if len(rows):
                self.pieces.append(piece.put(rows, face[rows] - first, pixel[rows]))

    def each(self, width, get):
        """What `get` finds for each piece, in one table. Nothing where it finds None."""
        table = np.zeros((len(self.pixel), width), "f4")
        for piece in self.pieces:
            found = get(piece)
            if found is not None:
                table[piece.rows] = found
        return table

    @cached_property
    def alpha(self):
        return self.each(1, lambda p: p.opacity() if p.surface.material.mode == "BLEND" else 1)

    @cached_property
    def color(self):
        return self.each(3, lambda p: p.surface.material.color[:3] * (1 if p.surface.map("color") is None else p.sample("color")[:, :3]))

    @cached_property
    def paint(self):
        return self.each(3, lambda p: 1 if p.surface.paint is None else p.at(p.surface.paint)[:, :3])

    @cached_property
    def packed(self):
        """Shade, roughness and metal, which most files keep in one picture, so it is looked up once."""
        def get(p):
            rough, shade = (p.surface.map(what) for what in ("rough", "shade"))
            found = np.ones((len(p.on), 3), "f4") if rough is None else p.sample("rough")[:, :3]
            if shade is not None and not (rough and p.surface.material.pictures["rough"] == p.surface.material.pictures["shade"] and rough.lies_as(shade)):
                found[:, 0] = p.sample("shade")[:, 0]
            return found
        return self.each(3, get)

    @cached_property
    def rough_metal(self):
        return self.packed[:, 1:3] * self.each(2, lambda p: (p.surface.material.rough, p.surface.material.metal))

    @cached_property
    def shade(self):
        return 1 + self.each(1, lambda p: (m := p.surface.map("shade")) and m.amount) * (self.packed[:, :1] - 1)

    @cached_property
    def glow(self):
        return self.each(3, lambda p: p.surface.material.glow * (1 if p.surface.map("glow") is None else p.sample("glow")[:, :3]))

    @cached_property
    def bumps(self):
        return self.each(3, lambda p: (0.5, 0.5, 1) if p.surface.map("bumps") is None else p.sample("bumps")[:, :3])

    @cached_property
    def normal(self):
        """Which way the surface faces with its bumps, as the viewer sees it. The back of a two-sided surface faces the other way."""
        def bumped(p):
            n, m = p.at(p.surface.normals), p.surface.map("bumps")
            if m is not None:
                side = p.at(p.surface.tangents)
                across, up, out = (self.bumps[p.rows] * 2 - 1).T[:, :, None]
                n = side[:, :3] * across * m.amount + np.cross(n, side[:, :3]) * np.sign(side[:, 3:]) * up * m.amount + n * out
            return unit(n) @ self.axes * np.where(p.back[p.piece], -1, 1)[:, None]
        return self.each(3, bumped)

    @cached_property
    def form(self):
        """A little darkness where the bare surface turns away, so flat colors still show its shape."""
        return self.each(1, lambda p: 0.45 + 0.55 * np.abs(unit(p.at(p.surface.normals)) @ self.axes[:, 2:]))

    def picture(self, look):
        """Lay the samples over the paper, the see-through ones from the furthest to the nearest, and shrink them to pixels."""
        paper = to_light(np.divide(ImageColor.getrgb(look.paper), 255)).astype("f4")
        wide, tall = self.size
        light, color = np.tile(paper, (wide * tall * self.fine ** 2, 1)), look.paint(self).astype("f4")
        light[self.pixel[:self.solid]] = color[:self.solid]
        for some in self.layers:
            light[self.pixel[some]] += (color[some] - light[self.pixel[some]]) * self.alpha[some]
        light = light.reshape(tall, self.fine, wide, self.fine, 3).mean((1, 3))
        return Image.fromarray((to_screen(np.clip(light, 0, 1)) * 255).round().astype("u1"))


# Light

def room(way, rough):
    """What a surface mirrors: a dark floor, a wall that gets lighter toward the ceiling, and three bright panels. The rougher, the more they blur."""
    soft = 0.015 + 0.5 * rough ** 1.5

    def past(x):
        return 1 / (1 + np.exp(np.clip(-x / soft, -40, 40)))
    light = 0.07 + 0.25 * past(way[:, 1] + 0.12) + 0.25 * past(way[:, 1] - 0.5)
    for center, wide, tall in ROOM:
        center = unit(np.array(center, "f4"))
        across = unit(np.cross((0, 0, 1) if center[1] > 0.7 else (0, 1, 0), center)).astype("f4")
        x, y = way @ across, way @ np.cross(center, across).astype("f4")
        light += 2.2 * (past(x + wide) - past(x - wide)) * (past(y + tall) - past(y - tall)) * past(way @ center)
    return light[:, None]


def lit(seen, light):
    """The usual way engines light a rough or smooth, metal or other surface: one lamp and the room."""
    n, color = seen.normal, seen.color * seen.paint
    lamp = unit(np.array(light)).astype("f4")
    half = unit(lamp + (0, 0, 1)).astype("f4")
    rough, metal = np.clip(seen.rough_metal, 0, 1).T[:, :, None]
    mirrors, body = 0.04 * (1 - metal) + color * metal, color * (1 - metal)
    facing, to_lamp = np.maximum(np.abs(n[:, 2:]), 1e-3), np.maximum(n @ lamp, 0)[:, None]
    a = np.maximum(rough, 0.06) ** 4
    spot = a / (np.pi * (np.maximum(n @ half, 0)[:, None] ** 2 * (a - 1) + 1) ** 2)
    seen_of_it = 0.5 / np.maximum(to_lamp * np.sqrt(facing ** 2 * (1 - a) + a) + facing * np.sqrt(to_lamp ** 2 * (1 - a) + a), 1e-4)
    edge = mirrors + (1 - mirrors) * (1 - half[2]) ** 5
    direct = ((1 - edge) * body / np.pi + spot * seen_of_it * edge) * to_lamp * BRIGHT
    # How much of the room a surface mirrors, in the short form by Brian Karis that phones use
    x, y, z, w = (rough * c + d for c, d in ((-1, 1), (-0.0275, 0.0425), (-0.572, 1.04), (0.022, -0.04)))
    grazing = np.minimum(x * x, 2 ** (-9.28 * facing)) * x + y
    much = mirrors * (z - 1.04 * grazing) + w + 1.04 * grazing
    around = body * room(n, np.ones(len(n), "f4")) + much * room(2 * n[:, 2:] * n - np.array((0, 0, 1), "f4"), rough[:, 0])
    done = on_film(direct + around * seen.shade + seen.glow)
    for p in seen.pieces:
        if p.surface.material.unlit:
            done[p.rows] = color[p.rows]
    return done


def on_film(light):
    """What is brighter than a screen can show fades to white and keeps its hue, and all other colors stay as they are, as in Khronos PBR Neutral."""
    top, start = light.max(1, keepdims=True), 0.76
    pressed = 1 - (1 - start) ** 2 / np.maximum(top + 1 - 2 * start, 1e-6)
    much = 1 - 1 / (0.15 * (top - pressed) + 1)
    return np.where(top < start, light, light * pressed / np.maximum(top, 1e-6) * (1 - much) + pressed * much)


# What can be shown

def ink(color):
    return to_light(np.divide(ImageColor.getrgb(color), 255)).astype("f4")


def lights(_):
    return [Look(f"lit from {'the ' * (side in ('left', 'right'))}{side}", lambda seen, light=light: lit(seen, light)) for side, light in LIGHTS.items()]


def maps(about):
    """Numbers that are no colors are shown as they are in the picture, so half is half gray."""
    has = {what for s in about.all for what in s.material.maps}
    return [Look("Color", lambda seen: seen.color, True, paper=GRAY),
            *[Look(*look, True, paper=GRAY) for what, look in (
                ("rough", ("Roughness: white is rough", lambda seen: to_light(seen.rough_metal[:, :1]).repeat(3, 1))),
                ("rough", ("Metal: white is metal", lambda seen: to_light(seen.rough_metal[:, 1:]).repeat(3, 1))),
                ("bumps", ("Bumps (normal map)", lambda seen: to_light(seen.bumps))),
                ("shade", ("Shade: dark is hidden", lambda seen: to_light(seen.shade).repeat(3, 1))),
                ("glow", ("Glow", lambda seen: np.minimum(seen.glow, 1)))) if what in has],
            *[Look("Opacity: white is solid", lambda seen: to_light(seen.each(1, Piece.opacity)).repeat(3, 1), True, paper=GRAY)] * any(s.material.mode != "OPAQUE" for s in about.all)]


@lru_cache(None)
def checkers(dark):
    """Two by two squares, with an F on the light ones."""
    picture = Image.new("RGBA", (256, 256), EVEN)
    pen = ImageDraw.Draw(picture)
    for x, y in ((0, 0), (128, 128)):
        pen.rectangle((x + 128 & 128, y, (x + 128 & 128) + 127, y + 127), dark)
        pen.text((x + 64, y + 64), "F", "#8d9197", font(96), "mm")
    return Map(Texture(picture, True))


def layout(about):
    def squares(p):
        uv, main = p.surface.uv(p.surface.material.main.coordinates if p.surface.material.main else 0), p.surface.material.main
        if uv is None:
            return ink(BARE)
        uv = (uv @ main.turn.T + main.shift) * main.texture.size if main else uv * NO_MAP
        plain, turned = (p.look(checkers(dark), uv / (2 * about.square))[:, :3] for dark in ("#5b636b", MIRRORED))
        return np.where(p.surface.layout.mirrored[p.on][:, None], turned, plain)

    def tinted(get):
        def tint(p):
            if p.surface.layout is None:
                return ink(BARE)
            much = get(p.surface.layout)[p.on][:, None]
            return ink(EVEN) + (np.where(much > 0, ink(STRETCHED if get is stretch else FINE), ink(COARSE)) - ink(EVEN)) * np.minimum(np.abs(much), 1)
        return lambda seen: seen.each(3, tint) * seen.form
    stretch = lambda laid: np.log2(laid.stretch) / 2  # noqa: E731
    sharp = lambda laid: np.log2(np.maximum(laid.sharp, 1e-9) / about.usual) / 2  # noqa: E731
    return [Look(f"Squares of {about.square} × {about.square} texture pixels", lambda seen: seen.each(3, squares) * seen.form, True),
            Look("Stretch", tinted(stretch), True), Look("Sharpness", tinted(sharp), True)]


def bumps(_):
    return [Look(f"Bumps on clay, lit from the {side}", lambda seen, light=light: to_light(shade(seen.normal, light) / 255), True) for side, light in (("left", LIGHT), ("right", OTHER_LIGHT))]


def edges(about):
    def kind(p):
        return np.where((p.back[p.piece] & (not p.surface.material.two_sided))[:, None], ink(TROUBLE), ink(KINDS[p.surface.material.mode][1]))
    front = lambda seen: lit(seen, LIGHTS["left"])  # noqa: E731
    return [Look("on light", front), Look("on dark", front, paper=NIGHT),
            Look("Edge types", lambda seen: seen.each(3, kind) * seen.form, True, True),
            *[Look("Vertex colors", lambda seen: seen.paint, True)] * any(s.paint is not None for s in about.all)]


SHOWS = {"lights": lights, "maps": maps, "layout": layout, "bumps": bumps, "edges": edges}
KEYS = {"layout": (["Even", "Stretched 4 times or more", "4 times sharper than usual", "4 times coarser", "Mirrored", "No texture coordinates"], [EVEN, STRETCHED, FINE, COARSE, MIRRORED, BARE]),
        "edges": ([*[name for name, _ in KINDS.values()], "Back of a one-sided surface, not there in an engine"], [*[color for _, color in KINDS.values()], TROUBLE])}


# In words

def share(part):
    return "under 1%" if 0 < part < 0.01 else f"{part:.0%}"


def material_said(m):
    """Its maps with their sizes, those in one picture together, and what it asks for."""
    by = {}
    for what, picture in m.pictures.items():
        by.setdefault(picture, []).append(what)
    said = [f"{' with '.join(MAPS[what] for what in some)} {m.maps[some[0]].texture.size[0]} × {m.maps[some[0]].texture.size[1]}" for some in by.values()]
    said += ["no maps, one plain color"] if not by else ["no color map"] if "color" not in m.maps else []
    said += [] if "rough" in m.maps or m.unlit else [f"roughness {m.rough:g} and metal {m.metal:g} all over"]
    said += ["no smaller texture copies from afar, so it flickers there"] * any(not one.smaller for one in m.maps.values())
    said += [{"OPAQUE": "solid", "MASK": f"cut out where opacity is under {m.cut:g}", "BLEND": "see-through"}[m.mode], *["two-sided"] * m.two_sided, *["ignores light"] * m.unlit]
    return f"{m.name}: {', '.join(said)}."


def part_said(name, some):
    """How sharp its texture is, and how it lies on it."""
    laid = [s.layout for s in some if s.layout]
    if not laid:
        return f"{name}: no texture coordinates."
    sharp, stretch, mirrored, area = (np.concatenate([getattr(one, what) for one in laid]) for what in ("sharp", "stretch", "mirrored", "area"))
    least, usual, most = weighted(sharp, area, (0.05, 0.5, 0.95))
    said = [f"{usual:,.0f} texture pixels per meter" + (f", from {least:,.0f} to {most:,.0f} on most of it" if most > 1.1 * least else "")]
    said += [f"{share(area[some].sum() / area.sum())} {what}" for some, what in ((stretch > 2, "stretched more than 2 times"), (mirrored, "mirrored")) if some.any()]
    without = " Part of it has no texture coordinates." if len(laid) < len(some) else ""
    unmade = "" if any(s.material.main for s in some) else f" There is no map yet, so this assumes a {NO_MAP} × {NO_MAP} map."
    return f"{name}: {', '.join(said)}.{unmade}{without}"


def weighted(values, area, shares):
    order = np.argsort(values)
    return values[order][np.minimum(np.searchsorted(np.cumsum(area[order]), np.multiply(shares, area.sum())), len(values) - 1)]


def cannot(found):
    """What these pictures leave out or cannot place."""
    missing, left = {}, {}
    for s in found:
        for what in s.missing:
            missing.setdefault((what, s.material.maps[what].coordinates), []).append(s.part.title)
        for what in s.material.left_out:
            left.setdefault(what, []).append(s.material.name)
    said = [f"No texture coordinates (set {number}) for the {MAPS[what]}, so it is left out: {listed(dict.fromkeys(names))}." for (what, number), names in missing.items()]
    said += [f"Not drawn: {what}, which {listed(dict.fromkeys(names))} asks for." for what, names in left.items()]
    return said


# The sheet

def true_size(cameras, size, parts, tall):
    """The same views, with the model just this many pixels tall in each."""
    for camera in cameras:
        up = np.concatenate([p.points[np.unique(p.faces)] for p in parts]) @ camera.axes()[:, 1]
        meters, whole = np.ptp(up) / tall, np.multiply(size, camera.height / size[1])
        if whole.prod() > MOST * meters ** 2:  # as for a flat part from its edge, which has no height to go by
            raise Unreadable(f"At {tall} pixels tall from {camera.label}, the picture would be too large: the model is {length(np.ptp(up))} tall in that view, in a frame {length(whole[0])} wide. "
                             "Choose another --angle or fewer --pixels.")
        fits = [int(np.ceil(n / meters)) for n in whole]
        yield replace(camera, height=fits[1] * meters), tuple(fits)


def draw_views(jobs, looks):
    """Every look at every one of these: surfaces, camera, size, how many samples along each pixel."""
    def drawn(job):
        found, camera, size, fine = job
        seen, clear, pictures = {}, any(s.material.mode == "BLEND" for s in found), []
        for look in looks:
            kind = look.firm and clear, look.backs
            if kind not in seen:
                seen[kind] = Seen(found, camera, size, fine, *kind)
            pictures.append(seen[kind].picture(look))
            pictures[-1].info["views"] = seen_in(size, (0, 0, 1), camera, size, list({id(s.part): s.part for s in found}.values()))
        return pictures
    with ThreadPoolExecutor(THREADS) as pool:
        return list(pool.map(drawn, jobs))


def strip(pictures):
    """Pictures of one size right beside each other."""
    wide = pictures[0].width
    whole = Image.new("RGB", (wide * len(pictures), pictures[0].height))
    for n, picture in enumerate(pictures):
        whole.paste(picture, (n * wide, 0))
    whole.info["views"] = [(x + n * wide, *more) for n, picture in enumerate(pictures) for x, *more in picture.info["views"]]
    return whole


About = namedtuple("About", "all usual square")


def textured_views(args, parts):
    if args.pixels and (args.around or args.ruler):
        raise Unreadable("--pixels shows the whole model without lines on it. Leave out --around and --ruler.")
    if args.distance is not None and (args.pixels or args.ruler):
        raise Unreadable("--distance already sets the size and draws in perspective, where a ruler does not hold. Leave out --pixels and --ruler.")
    if min(args.pixels, default=1) < 1:
        raise Unreadable("--pixels needs a height of 1 or more.")
    names = told_apart([*args.earlier, args.models]) if args.earlier else [""]
    versions = [*(read_earlier(n, files, args.only) for n, files in zip(names, args.earlier)), parts]
    found, every = [surfaces(version) for version in versions], sum(versions, [])
    views = [tuple(a) for a in args.angle] or (USUAL[:1] if args.pixels else USUAL)
    large, times, seen_from = LARGE if args.show else SMALL, 1, ""
    if args.distance is not None:
        cameras, size, times = from_afar(versions, views, args.distance, args.around)
        tall, words, seen_from = cameras[0].height, close(every, args.around)[2] if args.around else "", afar(args.distance, times)
    elif args.around:
        point, tall, words = close(every, args.around)
        cameras, size = [Camera(*v, point, tall) for v in views], (large, large)
    else:
        cameras, size = frame(every, views, large)
        tall, words = cameras[0].height, ""

    laid = [s.layout for s in found[-1] if s.layout] or [s.layout for s in sum(found, []) if s.layout]
    usual = max(weighted(*(np.concatenate([getattr(one, what) for one in laid]) for what in ("sharp", "area")), (0.5,))[0], 1e-9) if laid else 1
    about = About(sum(found, []), usual, 2 ** int(np.clip(np.round(np.log2(tall / SQUARES * usual)), 0, 12)))
    has = {"lights": True, "maps": True, "layout": bool(laid), "bumps": any(s.map("bumps") for s in about.all),
           "edges": any(s.material.mode != "OPAQUE" or s.material.two_sided or s.paint is not None for s in about.all)}
    chosen = args.show or (["lights"] if args.pixels or seen_from else [name for name in SHOWS if has[name]])
    looks = {name: SHOWS[name](about)[:1 if args.pixels and name == "lights" else 2 if seen_from and name == "lights" else None] for name in dict.fromkeys(chosen)}
    every_look = sum(looks.values(), [])

    rows, rest, across = [], [], max(WIDE, 2 * size[0] * times + 14 if seen_from else 0)  # two of these always fit beside each other
    for pixels in args.pixels or [None]:
        shots = list(true_size(cameras, size, every, pixels)) if pixels else [(c, size) for c in cameras]
        drawn = draw_views([(some, camera, fits, FINER if pixels or seen_from and np.prod(fits) * FINER ** 2 <= (LARGE * SMOOTH) ** 2 else SMOOTH) for camera, fits in shots for some in found], every_look)
        first = 0
        for name, some in looks.items():
            for number, (camera, fits) in enumerate(shots):
                if number and not args.show and name != "lights":
                    continue  # the sheet of everything shows the rest from one side
                both = drawn[number * len(found):][:len(found)]
                if pixels:
                    times = max(2, ENOUGH // max(fits))
                    strips = [(strip([pictures[first + i] for pictures in both]), look.name) for i, look in enumerate(some)]
                    rows += packed([[(tile, ", ".join(filter(None, (*names, f"{pixels} pixels tall", camera.label, name))))] for tile, name in strips])
                    rows += packed([[(enlarged(tile, times), f"{times} times larger, {name}")] for tile, name in strips])
                    continue
                groups = [[(ruler(pictures[first + i], camera) if args.ruler else enlarged(pictures[first + i], times), f"{title}  {camera.label}{seen_from}, {look.name}".strip()) for title, pictures in zip(names, both)] for i, look in enumerate(some)]
                if args.show or name == "lights":
                    rows += packed(groups, across)
                else:
                    rest += groups
            if name in KEYS and args.show and pixels == (args.pixels or [None])[-1]:
                rows.append([(legend(*KEYS[name]), "Colors")])
            first += len(some)
    rows += packed(rest)
    if not args.show and not args.pixels and not seen_from:
        rows += [[(legend(*KEYS[name]), f"Colors of the {name}")] for name in looks if name in KEYS]

    said = [f"{title}: " * bool(title) + f"{sum(len(s.faces) for s in some):,} triangles." for title, some in zip(names, found)]
    materials, groups = {id(s.material): s.material for s in found[-1]}.values(), {}
    for s in found[-1]:
        groups.setdefault(s.part.group, []).append(s)
    for lines in ([material_said(m) for m in materials], [part_said(name, some) for (_, name), some in groups.items()]):
        said += lines[:FEW] + [f"And {len(lines) - FEW} more. Name parts with --only to read about them."] * (len(lines) > FEW)
    wrong = [f"{title}: " * bool(title) + text for title, some in zip(names, found) for text in cannot(some)]
    how = f"{words}One scale. Each frame is {length(tall)} tall{' in its middle' * bool(seen_from)}." if not args.pixels else ""
    how = " ".join(filter(None, (how, "Look at this sheet at its full size." * bool(args.pixels or seen_from))))
    sheet = page("Textured views", [how, *said, *((text, TROUBLE) for text in wrong)], rows)
    return sheet, "\n".join([f"{args.out}: {', '.join(looks)}", *said, *wrong]), True


if __name__ == "__main__":
    ap = command(__doc__)
    ap.add_argument("--show", nargs="+", choices=SHOWS, default=[], metavar="WHAT", help="draw only this, large: lights, maps, layout, bumps or edges. Name one or more")
    ap.add_argument("--earlier", type=Path, nargs="+", action="append", default=[], metavar="MODEL.glb",
                    help="another version, the full model or the clay, drawn beside the model in the same frame (repeat once per version, oldest first; several files after one --earlier are parts of that one version)")
    ap.add_argument("--angle", type=float, nargs=2, action="append", default=[], metavar=("YAW", "ELEVATION"), help="choose a view (replaces the two usual ones; repeat for several)")
    ap.add_argument("--pixels", type=int, nargs="+", default=[], metavar="TALL", help="draw the model this many pixels tall, as on a screen, and the same enlarged. Give one or more heights")
    close_up(ap)
    distance(ap)
    run(textured_views, ap)
