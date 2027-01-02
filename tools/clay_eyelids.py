"""Give a plain clay head lids with a thin rounded edge that touch a separate eyeball all around, both corners included.

glopper tool clay-eyelids MODEL.glb --marks EYES.json --out NEW.glb

Use this on a close animal or creature face once the shape of the head is right and before fur or other details.
Start from the smooth head without cutting an opening first (cutting a hole and setting an eyeball behind it leaves
a wall or a dark pit at the corners when the head turns). It can also replace an old cut and its eyeball. Do not use
it on a head from glopper tool base-person: those lids already have a fold that this tool would flatten; adjust them
with glopper tool fit-to-marks --only instead.

Use the part names from glopper tool file-summary. For example, in EYES.json:

  {"part": "Head", "eyes": [
    {"name": "Eye L", "mirror": true, "other": "Eye R",
     "center": [0.032, 0.12, 0.08], "radius": 0.012,
     "points": {"inner": [0.023, 0.118, 0.091], "outer": [0.041, 0.121, 0.09]},
     "pictures": [{"file": "eye.jpg",
       "points": {"inner": [30, 56], "outer": [130, 45]},
       "lines": {"upper": [[49, 34], [76, 28], [106, 33]],
                 "lower": [[50, 62], [82, 68], [112, 59]]}}]}]}

Give the middle ("center") and "radius" of the eyeball in meters, and mark both corners on the clay as [x, y, z] or
[across, down, "turn.png"] on a turnaround sheet. Trace the opening in a picture that looks straight into the eye:
count pixels from its top left, mark both corners, and trace "upper" and "lower" from inner to outer without repeating
the corners in the lines. Give one picture per eye; only its marks are read, and the photo can show either side.

The traced opening turns and scales to meet the two corner marks as seen along the gaze, and both lids meet the eyeball
at that depth. By default "up" is [0, 1, 0] and "gaze" points out, square to the line between the corners, towards +Z;
give either as [x, y, z] for a tilted head or a side-facing eye. The opening must fit on the front of the eyeball;
looking from the center of the eyeball along the gaze, the gaze must land inside the opening and every ray out from it
must meet the rim just once.

"name" names the new eyeball or an existing eyeball part to replace. With "mirror": true give "other" for the eye
across x = 0; for different eyes, list each one separately. The head needs one clear patch of skin around each opening.

When a corner lies deep under the skin around it (more than 22% of the eyeball's radius), the tool prints its estimated
depth. A deep corner shows as a dark hollow: move the eyeball forward a little (moving it too far can bulge the lower
lid) or bring that corner's mark towards the middle of the eye. A pointed or pinched corner comes from the trace: put a
trace point close beside the corner. Check the result with glopper tool turnaround-sheet from the front, turned 35 and
60 degrees, from above and from below. Earlier marks on the changed head may need placing again.
"""
import hold_back  # noqa: F401, before NumPy

from pathlib import Path

import numpy as np

from brush_clay import confirm_plain, held, pieces, put
from build_clay import as_listed, known, numbers, opened, save
from camera import read_point
from join_parts import tidied
from model import File, Part, Unreadable, facing, named, on_face, unit
from picture import options, start
from soft_clay import Clay, cast, gap, sides
from surface import EXACT, crossings, surface

# Distances in the eye frame are in globe radii.
EDGE = 0.057
CLEARANCE = 0.015
EXTRA = 0.15  # extra reach across the skin at a deep corner
NO_PATCH = "Need a clear stretch of skin around the eye. Check the center, gaze and old opening."
OUTSIDE = "The eyeball sticks out elsewhere. Move it into the head or make it smaller."


def fade(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def frame(eye, corners):
    up = unit(numbers("up", eye.get("up", [0, 1, 0]), 3))
    gaze = np.cross(corners[1] - corners[0], up)
    if gaze[2] < 0:
        gaze = -gaze
    if "gaze" in eye:
        gaze = numbers("gaze", eye["gaze"], 3)
    z = unit(gaze)
    x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6:
        raise Unreadable('Give different directions for "gaze" and "up".')
    return np.stack([unit(x), unit(np.cross(z, x)), z], 1)


def opening(eye, folder, parts, center, radius):
    """A similarity in the plane normal to the gaze. The photo may show the opposite eye."""
    pictures = eye.get("pictures")
    if not isinstance(pictures, list) or len(pictures) != 1 or not isinstance(pictures[0], dict):
        raise Unreadable('Give one photo in "pictures" for each eye.')
    photo = pictures[0]
    known("The picture", photo, ["file", "points", "lines"])
    if not isinstance(photo.get("file"), str) or not photo["file"].strip():
        raise Unreadable('Name the photo in "file".')

    def pair(given, model):
        marks = given.get("points")
        if not isinstance(marks, dict) or set(marks) != {"inner", "outer"}:
            raise Unreadable('Mark "inner" and "outer" in "points" on both clay and picture.')
        return np.array([read_point(k, marks[k], folder, parts if model else None) for k in ("inner", "outer")])

    corners = pair(eye, True)
    axes = frame(eye, corners)
    places = ((corners - center) @ axes)[:, :2] / radius
    pixels = pair(photo, False)
    a, b = places[1] - places[0], pixels[1] - pixels[0]
    if min(abs(a[0]), abs(b[0])) < 1e-7:
        raise Unreadable("Mark two different corners across the eye and check the gaze.")
    lines = photo.get("lines")
    if not isinstance(lines, dict) or set(lines) != {"upper", "lower"}:
        raise Unreadable('Trace "upper" and "lower" in the picture’s "lines".')

    def lid(key):
        line = lines[key]
        if not isinstance(line, list) or not 1 <= len(line) <= 256:
            raise Unreadable(f'Trace "{key}" with 1 to 256 points between the corners.')
        off = np.array([read_point(key, p, folder) for p in line]) - pixels[0]
        across = np.outer(off @ b, a)
        above = np.outer(cross(b, off), [a[1], -a[0]]) * np.sign(a[0] * b[0])
        return places[0] + (across + above) / (b @ b)

    p = np.vstack([places[0], lid("upper"), places[1], lid("lower")[::-1]])
    following = np.roll(p, -1, 0)
    if np.any(np.linalg.norm(following - p, axis=1) < 1e-6):
        raise Unreadable("Leave the corners out of the lines and remove repeated points.")
    side = cross((following - p)[:, None], p[None] - p[:, None])
    spans = side * np.roll(side, -1, 1) <= 0
    overlap = np.minimum(np.maximum(p, following)[:, None], np.maximum(p, following)[None])
    overlap -= np.maximum(np.minimum(p, following)[:, None], np.minimum(p, following)[None])
    apart = np.abs(np.arange(len(p))[:, None] - np.arange(len(p)))
    if (spans & spans.T & (overlap >= 0).all(2) & (apart > 1) & (apart < len(p) - 1)).any():
        raise Unreadable("The opening crosses itself. Trace both lids from inner to outer.")
    if a[0] > 0:
        p = np.roll(p[::-1], 1, 0)
    if np.max(np.linalg.norm(p, axis=1)) >= 1:
        raise Unreadable("The opening is bigger than the eyeball. Move the corners closer or use a larger ball.")
    if (cross(p, np.roll(p, -1, 0)) <= 0).any():
        raise Unreadable("The gaze must land inside the opening. Check lid order and move the center or change the gaze.")
    return axes, places, p


def sample(p, count):
    """Keep each mark, including sharp corners. Round between marks without looping back."""
    edge = np.roll(p, -1, 0) - p
    length = np.linalg.norm(edge, axis=1)
    direction = unit(edge)
    slope = (direction + np.roll(direction, 1, 0)) / 2
    steps = np.maximum(1, np.rint(length * count / length.sum()).astype(int))
    index = np.repeat(np.arange(len(p)), steps)
    t = ((np.arange(len(index)) - np.repeat(steps.cumsum() - steps, steps)) / steps[index])[:, None]
    flat = p[index] + t * edge[index]
    change = (1 - t) * slope[index] - t * np.roll(slope, -1, 0)[index] + (2 * t - 1) * direction[index]
    for strength in (1, .5, .25, 0):
        points = flat + strength * length[index, None] * t * (1 - t) * change
        if (cross(points, np.roll(points, -1, 0)) > 0).all() and np.linalg.norm(points, axis=1).max() < 1:
            return points
    raise Unreadable("Space the marks farther apart around the opening.")


def refine(clay, center, radius):
    """A broad flat triangle may span the whole socket. Split it and its neighbors without opening a seam."""
    for _ in range(24):
        # Include triangles whose corners all miss the box.
        q = clay.points[clay.faces] - center
        nearby = ((q.min(1) <= 2.4 * radius) & (q.max(1) >= -2.4 * radius)).all(1)
        rows = np.flatnonzero(nearby)
        if not len(rows):
            raise Unreadable(OUTSIDE)
        v = q[rows]
        longest = np.linalg.norm(v - np.roll(v, 1, 1), axis=2).max(1)
        wanted = rows[longest > .42 * radius]
        if not len(wanted):
            return
        side, edges = sides(clay.faces, len(clay.points))
        long = np.linalg.norm(clay.points[edges[:, 0]] - clay.points[edges[:, 1]], axis=1)
        clay.split(side, edges, long, wanted)
    raise Unreadable("The eyeball is too small for this clay. Check the units.")


def cut(clay, v, size):
    """Clip the old socket. Use the actual intersections on shared edges, including on coarse triangles."""
    d = np.linalg.norm(v[:, :2] / size, axis=1) - 1
    # Avoid cutting through existing vertices, including a previous patch's seam.
    close = np.sort(d[(np.abs(d) < .004) & (v[:, 2] > -2) & (v[:, 2] < 3.3)])
    offsets = np.r_[-.004, close, .004]
    widest = np.argmax(np.diff(offsets))
    d -= offsets[widest:widest+2].mean()
    inside = (d < 0) & (v[:, 2] > -1.9) & (v[:, 2] < 3.2)
    count = inside[clay.faces].sum(1)
    crossing = np.flatnonzero((count > 0) & (count < 3))
    if not len(crossing):
        raise Unreadable(NO_PATCH)
    faces = clay.faces[crossing]
    side, edges = sides(faces, len(v))
    a, b = edges.T
    mark = inside[a] != inside[b]
    a, b = a[mark], b[mark]
    if (d[a] * d[b] > 0).any():
        raise Unreadable(NO_PATCH)
    t = d[a] / (d[a] - d[b])
    extra = v[a] + t[:, None] * (v[b] - v[a])
    # The two new vertices of each clipped triangle form one side of the boundary.
    at = np.full(len(edges), -1)
    at[mark] = np.arange(len(a))
    pair = at[side]
    order = np.argsort(np.arctan2(extra[:, 1], extra[:, 0]))
    if len(order) < 6 or len(pair) != len(order):
        raise Unreadable(NO_PATCH)
    neighbors = np.sort(pair[pair >= 0].reshape(-1, 2), axis=1)
    expected = np.sort(np.c_[order, np.roll(order, -1)], axis=1)
    if set(map(tuple, neighbors)) != set(map(tuple, expected)):
        raise Unreadable(NO_PATCH)
    # Divide just the crossed faces. Reuse their interpolated shading along the seam.
    strip = Clay(v, faces, clay.shading[crossing])
    fraction = np.zeros(len(edges))
    fraction[mark] = t
    strip.divide(side, edges, np.arange(len(edges)), fraction)
    keep = ~np.r_[inside, np.zeros(len(a), bool)][strip.faces].any(1)
    border = strip.faces[keep]
    shading = strip.shading[keep]
    normals = np.zeros_like(strip.points)
    normals[border] = shading
    loop = order + len(v)
    return strip.points, loop, normals[loop], np.vstack([clay.faces[count == 0], border]), np.vstack([clay.shading[count == 0], shading])


def sphere(angle, latitude):
    return np.stack([np.cos(angle) * np.sin(latitude), np.sin(angle) * np.sin(latitude), np.cos(latitude)], -1)


def band(a, b):
    """Join rings with the same number of points."""
    c, d = np.roll(a, -1), np.roll(b, -1)
    return np.vstack([np.c_[a, b, d], np.c_[a, d, c]])


def cap(rows, pole):
    n = rows.shape[1]
    grid = np.arange(len(rows) * n).reshape(-1, n)
    i = grid[-1]
    faces = np.vstack([*(band(a, b) for a, b in zip(grid, grid[1:])), np.c_[np.roll(i, -1), i, np.full(n, grid.size)]])
    return np.vstack([rows.reshape(-1, 3), pole]), faces


def socket(angle, phi, steps):
    """The same edges on both closed surfaces. Leave a little room behind them."""
    front = np.linspace(0, 1, steps // 2 + 1, endpoint=False)[:, None]
    back = np.linspace(0, 1, steps + 1, endpoint=False)[:, None]
    rear = sphere(angle, phi + back * (np.pi - phi))
    globe, outside = cap(rear, [0, 0, -1])
    seat = globe.copy()
    seat[:-1] *= np.repeat(1 + CLEARANCE * fade(back / .11), len(angle), axis=0)
    seat[-1] *= 1 + CLEARANCE
    dome, visible = cap(sphere(angle, phi * (1 - front)), [0, 0, 1])
    n = len(angle)
    ball = np.vstack([globe, dome[n:]])
    faces = np.vstack([outside, np.where(visible < n, visible, visible + len(globe) - n)[:, ::-1]])
    return seat, outside[:, ::-1], ball, faces


def skin(v, places):
    """Sample the face without the old recess. Smooth on a small grid so dense and sparse patches weigh alike."""
    take = (np.abs(v[:, :2]) < 1.9).all(1) & (v[:, 2] > .02) & (v[:, 2] < 3) & (np.linalg.norm(v, axis=1) > 1.04)
    p = v[take]
    if not len(p):
        raise Unreadable(OUTSIDE)
    # Accumulate one height per occupied cell, then convolve in each direction.
    axis = np.linspace(-2, 2, 121)
    indices = np.rint(30 * (p[:, :2] + 2)).astype(int)
    cells = indices[:, 0] * len(axis) + indices[:, 1]
    count, height = (np.bincount(cells, weights, len(axis)**2).reshape(len(axis), -1) for weights in (None, p[:, 2]))
    kernel = np.exp(-((axis[:, None] - axis) / .17)**2)
    smooth = kernel @ (height / np.maximum(1, count)) @ kernel
    smooth /= np.maximum(kernel @ (count > 0) @ kernel, 1e-60)
    x, y = (30 * (places + 2)).reshape(-1, 2).T
    i, j = x.astype(int), y.astype(int)
    low = smooth[i, j] * (1 - x + i) + smooth[i+1, j] * (x - i)
    high = smooth[i, j+1] * (1 - x + i) + smooth[i+1, j+1] * (x - i)
    return (low * (1 - y + j) + high * (y - j)).reshape(places.shape[:-1])


def cheek(v, loop, normals, angle, phi, steps, corners):
    """Roll onto the ball, then return to the depth and slope of the old clay."""
    rim = [sphere(angle, phi + delta) * (1 + height)
           for delta, height in [(-.018, .008), (-.023, .027), (-.014, .046), (.004, .054), (.027, EDGE)]]
    axis = np.c_[np.cos(angle), np.sin(angle)]
    edge = v[loop]
    polar = np.arctan2(edge[:, 1], edge[:, 0])
    i = np.searchsorted(polar, angle) - 1
    j = (i + 1) % len(loop)
    a, shift = edge[i], edge[j] - edge[i]
    share = -cross(axis, a[:, :2]) / cross(axis, shift[:, :2])
    end = a + share[:, None] * shift
    normal = normals[i] + share[:, None] * (normals[j] - normals[i])
    slope = np.clip(-(normal[:, :2] * axis).sum(1) / np.maximum(.12, normal[:, 2]), -2.8, 2.8)
    start = rim[-1]
    r, stop = (np.linalg.norm(p[:, :2], axis=1) for p in (start, end))
    if (stop < r + .05).any():
        raise Unreadable(NO_PATCH)
    t = np.arange(1, steps)[:, None] / steps
    radius = r + (stop - r) * t
    xy = radius[:, :, None] * axis
    heights = skin(v, np.vstack([xy.reshape(-1, 2), corners]))
    old = heights[:-2].reshape(radius.shape)
    # Measure the setback in the viewing direction against nearby outer skin.
    depths = heights[-2:] - np.sqrt(1 - (corners**2).sum(1))
    distances = gap(xy.reshape(-1, 2), start[:, :2])
    near = distances.min(1)
    weight = np.exp(-(distances**2 - near[:, None]**2) / .095**2)
    level = ((weight @ start[:, 2]) / weight.sum(1)).reshape(t.size, -1)
    near = near.reshape(radius.shape)
    safe = np.sqrt(np.maximum(.01, (1 + EDGE + .018 * fade(near / .15))**2 - radius**2))
    target = safe + fade(near / .1) * np.maximum(0, level - .32 * near - safe)
    width = .17 + EXTRA * fade((old - level - .12) / .4)
    fit = old + (target - old) * np.exp(-(near / width)**1.5)
    z = safe + .5 * (fit - safe + np.sqrt((fit - safe)**2 + .001))
    finish = end[:, 2] + slope * (radius - stop)
    z += (finish - z) * fade((t - .53) / .47)
    rows = np.dstack([xy, z])
    return np.vstack([rim, rows]), depths, normal, t


def stitch(points, inner, outer):
    """Walk the two contours, taking the shorter diagonal that keeps the face looking out."""
    outer = np.roll(outer, -np.argmin(np.linalg.norm(points[outer, :2] - points[inner[0], :2], axis=1)))
    inner, outer = np.r_[inner, inner[0]], np.r_[outer, outer[0]]
    a = b = 0
    faces = []
    while a < len(inner) - 1 or b < len(outer) - 1:
        x, y = inner[a], outer[b]
        choices = []
        for k, l in [(1, 0), (0, 1)]:
            if a + k >= len(inner) or b + l >= len(outer):
                continue
            z = inner[a+1] if k else outer[b+1]
            if cross(points[y, :2] - points[x, :2], points[z, :2] - points[x, :2]) > 0:
                choices.append((np.linalg.norm(points[inner[a+k], :2] - points[outer[b+l], :2]), k, l, z))
        if not choices:
            raise Unreadable(NO_PATCH)
        _, k, l, z = min(choices)
        faces.append([x, y, z])
        a, b = a + k, b + l
    return np.array(faces)


def check_room(v, faces):
    """No retained skin, even the back of a thin head, may pass through the new socket."""
    close = faces[(np.abs(v) < 1.5).all(1)[faces].any(1)]
    if len(close):
        nearest = on_face(np.zeros((len(close), 3)), *v[close].transpose(1, 0, 2))
        if (np.linalg.norm(nearest, axis=1) <= 1 + CLEARANCE).any():
            raise Unreadable(OUTSIDE)


def fit(clay, center, radius, axes, corners, trace):
    refine(clay, center, radius)
    original = (clay.points - center) @ axes / radius
    nearby = clay.faces[(np.linalg.norm(original, axis=1) < 1.65)[clay.faces].any(1)]
    if not len(nearby):
        raise Unreadable(OUTSIDE)
    # At the rear of a thin wall there is no room for a complete sphere.
    xy = original[clay.faces, :2]
    through = clay.faces[((xy.min(1) <= 0) & (xy.max(1) >= 0)).all(1)]
    if not len(through):
        raise Unreadable(OUTSIDE)
    z, _ = cast(original[through], np.zeros(2))
    if not len(z) or z[-1] >= -1 - CLEARANCE:
        raise Unreadable(OUTSIDE)
    grain = np.median(np.linalg.norm(original[nearby[:, 0]] - original[nearby[:, 1]], axis=1))
    # About one edge per local triangle, with a floor for a head-filling view and a ceiling for very dense clay.
    count = int(np.clip(5 / max(grain, .05), 52, 92))
    line = sample(trace, count)
    n = len(line)
    angle, phi = np.arctan2(line[:, 1], line[:, 0]), np.arcsin(np.linalg.norm(line, axis=1))
    # A previous socket can extend well behind the visible slit. Enclose
    # that entire pocket without growing a normal patch unnecessarily.
    for size in ((1.32, .88), (1.46, 1.02), (1.6, 1.18)):
        try:
            v, loop, normals, kept, shading = cut(clay, original, size)
            break
        except Unreadable:
            continue
    else:
        raise Unreadable(NO_PATCH)
    check_room(v, kept)
    seat, inside, ball, ball_faces = socket(angle, phi, count // 3)
    rows, depths, limit, t = cheek(v, loop, normals @ axes, angle, phi, count // 5, corners)
    points = np.vstack([v, seat, rows.reshape(-1, 3)])
    grid = np.arange(len(v) + len(seat), len(points)).reshape(-1, n)
    strips = [band(a, b) for a, b in zip([len(v) + np.arange(n), *grid[:-1]], grid)]
    patch = np.vstack([inside + len(v), *strips, stitch(points, grid[-1], loop)])
    if np.linalg.det(axes) < 0:
        patch, ball_faces = patch[:, ::-1], ball_faces[:, ::-1]
    world = np.vstack([clay.points, points[len(original):] @ axes.T * radius + center])
    # Smooth the new faces only. Interpolate the existing shading at the join.
    normal = unit(facing(world, patch))
    new = unit(np.stack([np.bincount(patch.ravel(), np.repeat(col, 3), len(world)) for col in normal.T], 1))
    new[loop] = normals
    blend = fade((t - .52) / .48)[:, :, None]
    raw = new[grid[-len(t):]]
    desired = unit(raw * (1 - blend) + (limit @ axes.T) * blend)
    amount = np.minimum(1, .2 / np.maximum(np.linalg.norm(desired - raw, axis=2), 1e-8))
    new[grid[-len(t):]] = unit(raw + amount[:, :, None] * (desired - raw))
    faces = np.vstack([kept, patch])
    used, remap = np.unique(faces, return_inverse=True)
    made = Clay(world[used], remap.reshape(-1, 3), np.vstack([shading, new[patch]]))
    return made, (ball @ axes.T * radius + center, ball_faces, ball @ axes.T), depths * radius, n


def write_eye(file, name, old, shape, material):
    doc = file.json
    points, faces, normals = shape
    if old is None:
        node = {"name": name}
        if doc.get("scenes"):
            doc["scenes"][doc.get("scene", 0)].setdefault("nodes", []).append(len(doc["nodes"]))
        doc["nodes"].append(node)
    else:
        node = doc["nodes"][old.node]
        transform = old.matrix[:3, :3]
        points = np.linalg.solve(transform, (points - old.matrix[:3, 3]).T).T
        normals = unit(normals @ transform)
        if np.linalg.det(transform) < 0:
            faces = faces[:, ::-1]
        material = pieces(file, old)[0].get("material")
    made, data = as_listed(doc, len(file.bytes), {"POSITION": points, "NORMAL": normals}, faces)
    if material is not None:
        made["material"] = material
    file.bytes += data
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append({"name": node.get("name", name), "primitives": [made]})


def check_result(head, clay, eyes):
    """Check the rounded file coordinates. A second socket can cut into the first one."""
    points = held(head, clay.points) @ head.matrix[:3, :3].T + head.matrix[:3, 3]
    faults, _ = surface(Part(head.name, points, clay.faces))
    if any(len(rows) for rows in faults.values()):
        raise Unreadable("The new head would have open, folded or crossing faces. Check the original clay and leave more room around each eye.")
    exact = EXACT * np.abs(points).max()
    for name, center, radius, old, shape, count in eyes:
        ball, faces, _ = shape
        globe = (held(old, ball) @ old.matrix[:3, :3].T + old.matrix[:3, 3] if old is not None
                 else ball.astype("f4").astype(float))
        faults, _ = surface(Part(name, globe, faces))
        if any(len(rows) for rows in faults.values()):
            raise Unreadable(f"{name}: the ball would have folded or crossing faces. Space the lid marks farther apart.")
        distance = np.linalg.norm(points - center, axis=1)
        rim = points[np.abs(distance - radius) <= 2 * exact]
        if not len(rim) or (gap(globe[:count], rim).min(1) > exact).any():
            raise Unreadable(f"{name}: the lid lost contact with the ball. Leave more room between the eyes.")
        patch = clay.faces[(distance[clay.faces] < 1.2 * radius).any(1)]
        corners = np.vstack([points[patch], globe[faces]])
        normal = unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]))
        same = np.zeros(len(corners), int)
        a, b, _ = crossings(corners, normal, (same, same), exact)
        if ((a < len(patch)) != (b < len(patch))).any():
            raise Unreadable(f"{name}: {OUTSIDE}")


def clay_eyelids(model, marks, out):
    if out.suffix.lower() != ".glb":
        raise Unreadable("Name the new file something.glb.")
    source, file = opened(marks), File(model)
    if not isinstance(source, dict) or not isinstance(source.get("part"), str) or not isinstance(source.get("eyes"), list) or not source["eyes"]:
        raise Unreadable('Give the head’s "part" name and a list of "eyes".')
    known("The marks file", source, ["part", "eyes"])
    selected = named([source["part"]], file.parts)
    if len(selected) != 1:
        raise Unreadable("Name just the part that holds the face.")
    head = file.parts[selected[0]]
    confirm_plain(file, head)
    clay = Clay(*head.welded, head.shading[head.whole])
    jobs, names = [], set()
    for eye in source["eyes"]:
        if not isinstance(eye, dict) or not isinstance(eye.get("mirror", False), bool):
            raise Unreadable('Give one set of marks per eye, with "mirror" true or false.')
        known("An eye", eye, ["name", "center", "radius", "mirror", "other", "gaze", "up", "points", "pictures"])
        center = numbers("center", eye.get("center"), 3)
        radius = numbers("radius", eye.get("radius"), above=0)
        axes, corners, trace = opening(eye, marks.parent, file.parts, center, radius)
        for key in (["name", "other"] if eye.get("mirror") else ["name"]):
            name = eye.get(key)
            if not isinstance(name, str) or not name.strip() or name in names:
                raise Unreadable(f'Give each eyeball a different name in "{key}".')
            names.add(name)
            flip = np.array([-1 if key == "other" else 1, 1, 1])
            old = [part for part in file.parts if name in (part.name, part.title)]
            if len(old) > 1 or any(part is head for part in old):
                raise Unreadable(f"{name} must name one eyeball, separate from the head.")
            if old:
                confirm_plain(file, old[0])
                if np.linalg.norm((old[0].points.min(0) + old[0].points.max(0)) / 2 - center * flip) > radius:
                    raise Unreadable(f"{name} is too far from the requested eye. Check the name and center.")
            if any(np.linalg.norm(center * flip - at) < (radius + r) * (1 + CLEARANCE) for _, _, at, r, *_ in jobs):
                raise Unreadable("The two eyeballs would overlap. Move their centers farther apart.")
            jobs.append((name, old[0] if old else None, center * flip, radius, axes * flip[:, None], corners, trace))
    said, eyes = [], []
    for name, old, center, radius, axes, corners, trace in jobs:
        try:
            clay, shape, depth, count = fit(clay, center, radius, axes, corners, trace)
        except Unreadable as error:
            raise Unreadable(f"{name}: {error}") from None
        write_eye(file, name, old, shape, pieces(file, head)[0].get("material"))
        eyes.append((name, center, radius, old, shape, count))
        line = f"{name}: {'replaced' if old else 'added'} the eyeball and fitted both lids along {count} edges."
        deep = [f"{key} corner {value * 1000:.1f} mm" for key, value in zip(("inner", "outer"), depth) if value > .22 * radius]
        if deep:
            line += f" Estimated depth under nearby skin ({', '.join(deep)}). Move the eyeball forward a little or bring a deep corner's mark towards the middle of the eye."
        said.append(line)
    check_result(head, clay, eyes)
    if head.normals is None:
        head.normals = head.shading
    put(file, head, clay)
    save(out, tidied(file.json, file.bytes), model, marks)
    return "\n".join([f"{out}: fitted {len(jobs)} {'eye' if len(jobs) == 1 else 'eyes'} on {head.title}.", *said])


if __name__ == "__main__":
    ap = options(__doc__)
    ap.add_argument("model", type=Path, metavar="MODEL.glb")
    ap.add_argument("--marks", type=Path, required=True, metavar="EYES.json")
    ap.add_argument("--out", type=Path, required=True, metavar="NEW.glb")
    start(lambda args: clay_eyelids(args.model, args.marks, args.out), ap)
