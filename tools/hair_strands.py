"""Paint the picture that hair cards share: tiles of single strands on nothing, side by side, with the roots at the top."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TILES, WIDE, TALL = 16, 128, 1024  # how many tiles, and the pixels of one
FINER = 3                  # drawn this much larger, then made smaller, for soft sides
KINDS = {"dense": (0, 1), "solid": (2,), "lock": (4, 5, 6, 7), "thin": (8, 9), "soft": (10, 11, 12), "edge": (13, 14, 15)}  # which tiles each kind of card can have. The solid one is as wide as two
# For each kind: strands, tufts they gather in, how far they spread around the middle of theirs, and pixels across
STRANDS = {"dense": (180, 5, 0.15, 1.9), "solid": (420, 9, 0.12, 1.9), "lock": (125, 3, 0.17, 1.9), "thin": (30, 4, 0.1, 1.7), "soft": (190, 5, 0.13, 1.9), "edge": (22, 22, 0, 2.6)}
STAGGERED = {"dense": (0.1, 0.4), "lock": (0.08, 0.5), "thin": (0.1, 0.5), "soft": (0.14, 0.35), "edge": (0.45, 0.4)}  # over how much of a card its strands start one by one, and end
OPEN = 0.3                 # of a tile on both sides, where the strands thin out
STEPS = 40                 # places along a strand
FULL = 250                 # how covered a pixel is, of 255, to count as all hair


def tile(kind, rng):
    """One tile: how light its strands are, and where they are. They lie close in the middle and leave gaps toward the sides, and end one after another,
    so no card shows its own outline."""
    wide_ = WIDE * (1 + (kind == "solid"))
    size = wide_ * FINER, TALL * FINER
    light, cover = Image.new("L", size), Image.new("L", size)
    pens = ImageDraw.Draw(light), ImageDraw.Draw(cover)
    count, tufts, wide, thick = STRANDS[kind]
    middle = 0.12 + 0.76 * (np.arange(tufts) + 0.5) / tufts + rng.uniform(-0.03, 0.03, tufts)
    meet = np.clip(0.55 * middle + 0.225 + rng.uniform(-0.13, 0.13, tufts), 0.15, 0.85)
    lean, (starts, ends) = rng.choice([-1, 1]), STAGGERED.get(kind, (0, 0))
    for n in range(count):
        tuft, off = rng.integers(tufts), rng.normal() * wide
        root = middle[tuft] + off if kind not in ("soft", "solid") else rng.uniform(0.02, 0.98)
        while kind != "solid" and not rng.random() < np.clip(min(root, 1 - root) / OPEN, 0, 1) ** 1.3:  # fewer toward the sides
            root = rng.uniform(0.03, 0.97)
        first, last = starts * rng.random(), 1 - ends * np.clip(rng.random() ** 1.2 * 0.75 + abs(root - 0.5) * 0.5, 0.02, 1) if ends else 1
        down, here = np.linspace(first, last, STEPS), np.linspace(0, 1, STEPS)
        if kind == "edge":  # single short hairs that start and end anywhere, and bend over each other
            across = rng.uniform(0.12, 0.88) + lean * rng.normal(0.16, 0.16) * (here - 0.5) + rng.normal() * 0.52 * (here - 0.5) ** 2
        elif kind in ("soft", "solid"):
            across = root + (0.5 - root) * 0.12 * down * (kind == "soft") + 0.012 * np.sin(6 * down + n)
        else:
            close = 0.8 * down ** 1.4
            across = root * (1 - close) + (meet[tuft] + 0.3 * off) * close
            across = across + 0.018 * np.sin(down * rng.uniform(3, 7) + rng.uniform(0, 6)) + 0.035 * np.sin(6.3 * down + 2.1 * tuft) * down
            if rng.random() < 0.15:
                across = across + rng.normal() * 0.16 * down ** 2  # a few leave their tuft
        tone = np.clip(0.5 + 0.36 * n / count + rng.normal() * 0.13, 0.22, 1)
        thin = np.minimum(1 - 0.5 * np.maximum(here - 0.45, 0) / 0.55 * (ends > 0), 0.4 + 3 * here if kind == "edge" else 1)
        xy = np.stack([np.clip(across, 0.02, 0.98) * size[0], down * size[1]], 1)
        for i in range(STEPS - 1):
            shine = round(255 * tone * (0.85 + 0.15 * np.sin(9 * down[i] + n)))
            for pen, value in zip(pens, (shine, 255)):
                pen.line([*xy[i], *xy[i + 1]], value, max(round(thick * FINER * thin[i]), 1))
    small = [np.asarray(p.resize((wide_, TALL), Image.Resampling.BOX), "f4") / 255 for p in (light, cover)]
    return filled(small[0] / np.maximum(small[1], 0.02), small[1]), np.ones_like(small[1]) if kind == "solid" else small[1]


def filled(light, cover):
    """The strands' own shades carried on into the space between them, so no dark rim shows where a smaller copy of the picture mixes both."""
    known, found = np.where(cover > 0.3, 1.0, 0.0), np.where(cover > 0.3, light, 0.0)
    done = found.copy(), known.copy()
    for wide in (1, 4, 13, 40):
        soft = [np.asarray(Image.fromarray(np.round(255 * x).astype("u1")).filter(ImageFilter.BoxBlur(wide)), "f4") for x in done]
        new = (done[1] == 0) & (soft[1] > 8)
        done[0][new], done[1][new] = np.minimum(soft[0][new] / soft[1][new], 1), 1
    return np.where(done[1] > 0, done[0], done[0].sum() / max(done[1].sum(), 1))


def paint_strands(seed=1):
    """The whole picture, gray, and a spot in it that is all hair."""
    rng, whole = np.random.default_rng(seed), np.zeros((TALL, TILES * WIDE, 2), "f4")
    for kind, some in KINDS.items():
        for n in some:
            made = np.stack(tile(kind, rng), 2)
            whole[:, n * WIDE:n * WIDE + made.shape[1]] = made
    whole = np.round(np.clip(whole, 0, 1) * 255).astype("u1")
    picture = Image.fromarray(np.dstack([whole[..., 0]] * 3 + [whole[..., 1]]))
    full = np.asarray(Image.fromarray(np.where(whole[..., 1] >= FULL, 255, 0).astype("u1")).filter(ImageFilter.MinFilter(9))).copy()
    full[:40] = full[-40:] = 0  # away from the border, where the picture starts over
    y, x = np.unravel_index(np.where(full > 0, whole[..., 0].astype(int), -1).argmax(), full.shape)
    return picture, np.array([(x + 0.5) / picture.width, (y + 0.5) / picture.height])
