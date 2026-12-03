"""Shared pieces for the WS11 stations: mesh primitives, procedural textures, GLB and MJCF export.

Station frame (same as the rehearsal rig's fridge body): origin on the floor under the closed
door's hinge pin, +x out of the door, +y from the hinge towards the handle, +z up, metres.
Door parts are authored in the same frame with the door closed; the door body's origin is the
station origin, so opening is a rotation about -z.
"""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
INCH = .0254


# ---------------------------------------------------------------- meshes
def mesh(v, n, uv, f):
    return dict(v=np.asarray(v, float).reshape(-1, 3), n=np.asarray(n, float).reshape(-1, 3),
                uv=np.asarray(uv, float).reshape(-1, 2), f=np.asarray(f, int).reshape(-1, 3))


def merge(*meshes):
    offset, parts = 0, []
    for m in meshes:
        parts.append(m["f"] + offset)
        offset += len(m["v"])
    return mesh(np.vstack([m["v"] for m in meshes]), np.vstack([m["n"] for m in meshes]),
                np.vstack([m["uv"] for m in meshes]), np.vstack(parts))


def wound(m):
    """Make every triangle's winding agree with its vertex normals."""
    v, f = m["v"], m["f"]
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    flip = (face * m["n"][f].sum(1)).sum(1) < 0
    f[flip] = f[flip][:, ::-1]
    return m


def box(lo, hi, grain=2):
    """Axis-aligned box. Texture V runs along the `grain` axis wherever that axis lies in the face."""
    lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float)
    v, n, uv, f = [], [], [], []
    for axis in range(3):
        b, c = [a for a in range(3) if a != axis]
        if b == grain:
            b, c = c, b
        for side, value in ((-1, lo[axis]), (1, hi[axis])):
            base = len(v)
            for sb, sc in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.zeros(3)
                p[axis], p[b], p[c] = value, (lo[b], hi[b])[sb], (lo[c], hi[c])[sc]
                v.append(p)
                n.append(side * np.eye(3)[axis])
                uv.append((p[b], -p[c]))
            f += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    return wound(mesh(v, n, uv, f))


def rrect(lo, hi, radius=0., n=8):
    """Counter-clockwise rounded rectangle; radius is one value or (low-low, high-low, high-high, low-high)."""
    radii = np.broadcast_to(np.asarray(radius, float), (4,))
    corners = ((lo[0], lo[1], math.pi), (hi[0], lo[1], 1.5 * math.pi), (hi[0], hi[1], 0.), (lo[0], hi[1], .5 * math.pi))
    signs = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    points = []
    for (x, y, start), (sx, sy), r in zip(corners, signs, radii):
        if r <= 0:
            points.append((x, y))
            continue
        for a in np.linspace(start, start + .5 * math.pi, n + 1):
            points.append((x + sx * r + r * math.cos(a), y + sy * r + r * math.sin(a)))
    return np.array(points)


def circle(centre, radius, n=48):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([centre[0] + radius * np.cos(a), centre[1] + radius * np.sin(a)])


def _loop_normals(loop):
    """Per segment: the outward normals to use at its two ends (smooth across gentle turns, hard across corners)."""
    nxt = np.roll(loop, -1, 0)
    edge = nxt - loop
    edge /= np.linalg.norm(edge, axis=1, keepdims=True) + 1e-12
    normal = np.column_stack([edge[:, 1], -edge[:, 0]])  # outward for a counter-clockwise loop
    before = np.roll(normal, 1, 0)
    smooth = (normal * before).sum(1) > math.cos(math.radians(35))
    start = np.where(smooth[:, None], normal + before, normal)
    after_smooth = np.roll(smooth, -1)
    end = np.where(after_smooth[:, None], normal + np.roll(normal, -1, 0), normal)
    return (start / np.linalg.norm(start, axis=1, keepdims=True), end / np.linalg.norm(end, axis=1, keepdims=True))


def extrude(loop, low, high, axes=(0, 1, 2), hole=None):
    """Extrude a counter-clockwise convex 2-D loop (plane axes[0], axes[1]) from low to high along axes[2].

    `hole` is an inner loop with the same number of points, matched point for point (a ring).
    """
    loop = np.asarray(loop, float)

    def lift(points, w):
        out = np.zeros((len(points), 3))
        out[:, axes[0]], out[:, axes[1]], out[:, axes[2]] = points[:, 0], points[:, 1], w
        return out

    def direction(points2):
        out = np.zeros((len(points2), 3))
        out[:, axes[0]], out[:, axes[1]] = points2[:, 0], points2[:, 1]
        return out

    v, n, uv, f = [], [], [], []
    count = len(loop)
    for w, side in ((low, -1.), (high, 1.)):
        base = sum(len(x) for x in v)
        cap_normal = np.zeros(3)
        cap_normal[axes[2]] = side
        if hole is None:
            centre = loop.mean(0, keepdims=True)
            points = np.vstack([centre, loop])
            f += [(base, base + 1 + i, base + 1 + (i + 1) % count) for i in range(count)]
        else:
            points = np.vstack([loop, hole])
            for i in range(count):
                j = (i + 1) % count
                f += [(base + i, base + j, base + count + j), (base + i, base + count + j, base + count + i)]
        v.append(lift(points, w))
        n.append(np.tile(cap_normal, (len(points), 1)))
        uv.append(points * (1, -1))
    for ring, outward in ((loop, 1.), (hole, -1.)):
        if ring is None:
            continue
        start, end = _loop_normals(ring)
        nxt = np.roll(ring, -1, 0)
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(nxt - ring, axis=1))])
        for i in range(len(ring)):
            base = sum(len(x) for x in v)
            v.append(np.vstack([lift(ring[i:i + 1], low), lift(nxt[i:i + 1], low), lift(nxt[i:i + 1], high), lift(ring[i:i + 1], high)]))
            n.append(outward * direction(np.vstack([start[i], end[i], end[i], start[i]])))
            uv.append([(along[i], -low), (along[i + 1], -low), (along[i + 1], -high), (along[i], -high)])
            f += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    return wound(mesh(np.vstack(v), np.vstack(n), np.vstack(uv), f))


def fillet(points, radius, n=8):
    """Round the interior corners of a polyline."""
    points = [np.asarray(p, float) for p in points]
    out = [points[0]]
    for before, corner, after in zip(points, points[1:], points[2:]):
        a, b = before - corner, after - corner
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        half = math.acos(np.clip(a @ b, -1, 1)) / 2
        reach = radius / math.tan(half)
        centre = corner + (a + b) / np.linalg.norm(a + b) * radius / math.sin(half)
        p0, p1 = corner + a * reach - centre, corner + b * reach - centre
        sweep = math.acos(np.clip(p0 @ p1 / radius ** 2, -1, 1))
        axis = np.cross(p0, p1)
        axis /= np.linalg.norm(axis)
        for t in np.linspace(0, sweep, n + 1):
            out.append(centre + p0 * math.cos(t) + np.cross(axis, p0) * math.sin(t))
    out.append(points[-1])
    return np.array(out)


def sweep(path, section, side=None):
    """Sweep a counter-clockwise 2-D section along a planar polyline; `side` is the plane normal.

    Section coordinates are (along side, along tangent x side). Ends are capped.
    """
    path = np.asarray(path, float)
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    if side is None:
        side = np.cross(tangent[0], (1, 0, 0) if abs(tangent[0][0]) < .9 else (0, 1, 0))
    side = np.asarray(side, float) / np.linalg.norm(side)
    other = np.cross(tangent, side)
    other /= np.linalg.norm(other, axis=1, keepdims=True)
    start, end = _loop_normals(section)
    nxt = np.roll(section, -1, 0)
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(nxt - section, axis=1))])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    v, n, uv, f = [], [], [], []
    rows = len(path)
    for i in range(len(section)):
        base = len(v)
        for (s, t), (ns, nt), u in ((section[i], start[i], around[i]), (nxt[i], end[i], around[i + 1])):
            for k in range(rows):
                v.append(path[k] + s * side + t * other[k])
                n.append(ns * side + nt * other[k])
                uv.append((u, along[k]))
        for k in range(rows - 1):
            a, b = base + k, base + rows + k
            f += [(a, b, b + 1), (a, b + 1, a + 1)]
    for k, sign in ((0, -1.), (rows - 1, 1.)):
        base = len(v)
        centre = section.mean(0)
        v.append(path[k] + centre[0] * side + centre[1] * other[k])
        for s, t in section:
            v.append(path[k] + s * side + t * other[k])
        n += [sign * tangent[k]] * (len(section) + 1)
        uv += [(0, 0)] + [tuple(p) for p in section]
        f += [(base, base + 1 + i, base + 1 + (i + 1) % len(section)) for i in range(len(section))]
    return wound(mesh(v, n, uv, f))


def cylinder(p0, p1, radius, n=32):
    return sweep([p0, p1], circle((0, 0), radius, n))


def label(centre, right, up, width, height):
    """A flat quad carrying a picture: u runs along `right`, v down along -`up`."""
    centre, right, up = (np.asarray(x, float) for x in (centre, right, up))
    v = [centre + sx * right * width / 2 + sy * up * height / 2 for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    return wound(mesh(v, [np.cross(right, up)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)]))


def bounds(m):
    return m["v"].min(0), m["v"].max(0)


# ---------------------------------------------------------------- textures
def srgb(text):
    return np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)]) / 255.


def linear(text):
    c = srgb(text)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def noise(size, sx, sy, seed):
    """Tileable noise in roughly [-1, 1], correlation lengths sx (across) and sy (down) in pixels."""
    rng = np.random.default_rng(seed)
    spectrum = np.fft.fft2(rng.standard_normal((size, size)))
    fy, fx = np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size), indexing="ij")
    field = np.fft.ifft2(spectrum * np.exp(-2 * (math.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))).real
    return field / (3 * field.std())


def _save(rgb, path):
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(path)


def texture(kind, colour, path, seed=0):
    """Colour textures; the grain runs down the image (texture V)."""
    size, base = 1024, srgb(colour)
    if kind == "stained_wood":  # blotchy stain over a faint straight grain, 1 m tile
        tone = 1 + .13 * noise(size, 70, 150, seed) + .06 * noise(size, 18, 60, seed + 1) \
            + .08 * noise(size, 1.2, 90, seed + 2) + .06 * noise(size, 3, 220, seed + 3)
        rgb = base * tone[..., None] ** np.array([1., 1.15, 1.35])
    elif kind == "plywood":  # pale rotary-cut face veneer: broad soft figure
        warp = 40 * noise(size, 50, 260, seed)
        rows = np.arange(size)[None, :] + warp
        figure = np.sin(2 * math.pi * rows / 128 * 3)
        tone = 1 + .035 * figure + .03 * noise(size, 1.5, 120, seed + 1) + .04 * noise(size, 90, 200, seed + 2)
        rgb = base * tone[..., None] ** np.array([1., 1.1, 1.3])
    elif kind == "butcher_block":  # 16 staves across a 0.72 m tile, butt joints at random
        rng = np.random.default_rng(seed)
        stave = size // 16
        tone = np.ones((size, size))
        for i in range(16):
            cuts = np.sort(rng.integers(0, size, 3))
            shades = 1 + rng.uniform(-.12, .06, 4)
            column = np.select([np.arange(size) < cuts[0], np.arange(size) < cuts[1], np.arange(size) < cuts[2]], shades[:3], shades[3])
            tone[:, i * stave:(i + 1) * stave] = column[:, None]
            tone[:, i * stave:i * stave + 2] *= .86
            for cut in cuts:
                tone[cut, i * stave:(i + 1) * stave] *= .9
        tone *= 1 + .03 * noise(size, 1.5, 140, seed + 1) + .02 * noise(size, 6, 300, seed + 2)
        rgb = base * tone[..., None] ** np.array([1., 1.1, 1.4])
    elif kind == "marble_tile":  # 67 x 33 mm tiles, running bond, white grout, 0.8 m tile
        rng = np.random.default_rng(seed)
        veins = np.abs(noise(size, 14, 10, seed + 1) + .5 * noise(size, 5, 4, seed + 2))
        cloud = noise(size, 40, 25, seed + 3)
        rgb = np.ones((size, size, 3))
        tile_w, tile_h, grout = size / 12, size / 24, 2
        for row in range(24):
            for column in range(12):
                x0, x1 = (int(round((column + (.5 if row % 2 else 0) + k) * tile_w)) for k in (0, 1))
                y0, y1 = int(round(row * tile_h)), int(round((row + 1) * tile_h))
                ox, oy = rng.integers(0, size, 2)
                ys = (np.arange(y1 - y0)[:, None] + oy) % size
                xs = (np.arange(x1 - x0)[None, :] + ox) % size
                shade = rng.choice([.96, .92, .86, .78, .7, .62], p=[.3, .25, .2, .13, .08, .04])
                tint = np.array([1., 1.01, 1.]) if rng.random() < .7 else np.array([.95, 1., .98])
                tile = shade * (1 + .08 * cloud[ys, xs]) * (1 - .25 * np.exp(-veins[ys, xs] / .12))
                tile = tile[..., None] * tint * base
                tile[:grout], tile[:, :grout] = .96, .96
                rgb[y0:y1, np.arange(x0, x1) % size] = tile
    elif kind == "concrete":  # polished slab: soft mottling and fine aggregate
        tone = 1 + .05 * noise(size, 120, 120, seed) + .035 * noise(size, 20, 20, seed + 1) + .02 * noise(size, 1.5, 1.5, seed + 2)
        rgb = base * tone[..., None]
    elif kind in ("perforated", "smoked_screen"):  # microwave door screen: staggered holes, 64 mm tile; fainter behind the glass
        y, x = np.mgrid[:size, :size]
        pitch = size / 40
        row = np.floor(y / (pitch * .866))
        dx = (x + (row % 2) * pitch / 2) % pitch - pitch / 2
        dy = y % (pitch * .866) - pitch * .433
        hole = (dx ** 2 + dy ** 2) < (.3 * pitch) ** 2
        rgb = np.where(hole[..., None], base * 2.2 + .05, base) if kind == "perforated" else np.where(hole[..., None], base * .55, base)
    else:
        raise ValueError(kind)
    _save(rgb, path)


def _text(draw, xy, text, size, fill, font=BOLD, anchor="mm", spacing=2):
    # DejaVu ships with most Linux desktops; fall back to Pillow's bundled font elsewhere.
    face = ImageFont.truetype(font, size) if Path(font).exists() else ImageFont.load_default(size)
    draw.multiline_text(xy, text, font=face, fill=fill, anchor=anchor, align="center", spacing=spacing)


def picture(kind, path, spec=None):
    """Label pictures. Transparent ones are used through a masked material (ink colour from the YAML)."""
    if kind == "badge":
        image = Image.new("RGB", (256, 256), (236, 236, 234))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle([92, 40, 164, 112], 8, fill=(28, 44, 92))
        for k in range(3):
            a = k * math.pi / 3
            draw.line([128 - 24 * math.cos(a), 76 - 24 * math.sin(a), 128 + 24 * math.cos(a), 76 + 24 * math.sin(a)], fill=(255, 255, 255), width=5)
        _text(draw, (128, 176), "Arctic Chef", 34, (60, 60, 64), SERIF)
    elif kind == "logo":
        image = Image.new("RGBA", (512, 128), (0, 0, 0, 0))
        _text(ImageDraw.Draw(image), (256, 64), "comfee", 100, (255, 255, 255, 255))
    elif kind == "panel":  # spec: pixel size and [(u, v, text, relative size)]
        width, height = spec["size"]
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        for u, v, text, scale in spec["texts"]:
            _text(draw, (u * width, v * height), text, int(scale * width), (255, 255, 255, 255))
    elif kind == "lock_sticker":  # the white instruction sticker on the top; layout only, no real text
        image = Image.new("RGB", (512, 300), (244, 244, 242))
        draw = ImageDraw.Draw(image)
        _text(draw, (20, 26), "TWO STEP DOOR LOCK", 22, (20, 20, 20), anchor="lm")
        _text(draw, (440, 26), "comfee", 24, (20, 20, 20))
        for y in (50, 58):
            draw.line([20, y, 380, y], fill=(120, 120, 120), width=2)
        for row in (100, 215):
            draw.rectangle([20, row - 26, 250, row - 16], fill=(20, 20, 20))
            for x in (30, 110, 190, 300, 390):
                draw.rectangle([x, row, x + 56, row + 40], outline=(40, 40, 40), width=2)
            for x in (92, 172, 262, 362):
                draw.line([x, row + 20, x + 14, row + 20], fill=(20, 20, 20), width=4)
    elif kind == "warning":  # burn-hazard strip above the cavity; layout only
        image = Image.new("RGB", (1024, 112), (246, 246, 244))
        draw = ImageDraw.Draw(image)
        for x0 in (0, 512):
            draw.rectangle([x0 + 4, 4, x0 + 506, 30], fill=(214, 60, 40))
            _text(draw, (x0 + 256, 17), "WARNING" if x0 == 0 else "ADVERTENCIA", 20, (255, 255, 255))
            for y in (46, 64, 82, 100):
                draw.line([x0 + 60, y, x0 + 490, y], fill=(70, 70, 70), width=3)
            draw.rectangle([x0 + 10, 40, x0 + 48, 104], fill=(30, 30, 30))
    else:
        raise ValueError(kind)
    image.save(path)


# ---------------------------------------------------------------- station
class Station:
    def __init__(self, name, config, door_body, hinge_joint):
        self.name, self.config = name, config
        self.door_body, self.hinge_joint = door_body, hinge_joint
        self.parts, self.sites = [], {}
        self.materials = config["materials"]

    def add(self, name, body, material, shape, geoms="box"):
        """body: 'fixed' or 'door'. geoms: 'box' (the bounding box), a list of MJCF geom attribute dicts, or None."""
        if material not in self.materials:
            raise KeyError(f"{name}: no material {material}")
        if geoms == "box":
            lo, hi = bounds(shape)
            geoms = [dict(type="box", pos=(lo + hi) / 2, size=(hi - lo) / 2)]
        self.parts.append(dict(name=name, body=body, material=material, mesh=shape, geoms=geoms or []))

    # --- outputs
    def mjcf(self, hinge_range_deg=120.):
        root = ET.Element("mujoco", model=self.name)
        ET.SubElement(root, "compiler", angle="radian")
        fixed = ET.SubElement(ET.SubElement(root, "worldbody"), "body", name=self.name)
        door = ET.SubElement(fixed, "body", name=self.door_body)
        ET.SubElement(door, "joint", name=self.hinge_joint, type="hinge", axis="0 0 -1", pos="0 0 0",
                      range=f"0 {math.radians(hinge_range_deg):.4f}")
        fmt = lambda values: " ".join(f"{x:.5f}" for x in np.atleast_1d(values))
        for part in self.parts:
            parent = door if part["body"] == "door" else fixed
            colour = self.materials[part["material"]]
            rgba = fmt([*srgb(colour["srgb"]), colour.get("opacity", 1.)])
            for index, geom in enumerate(part["geoms"]):
                attributes = {k: v if isinstance(v, str) else fmt(v) for k, v in geom.items()}
                suffix = "" if len(part["geoms"]) == 1 else f"_{index}"
                ET.SubElement(parent, "geom", name=part["name"] + suffix, rgba=rgba, **attributes)
        for name, (body, position) in self.sites.items():
            ET.SubElement(door if body == "door" else fixed, "site", name=name, pos=fmt(position), size=".004")
        ET.indent(root)
        return ET.tostring(root, encoding="unicode") + "\n"

    def export(self, directory, content):
        """Write GLB meshes, textures and manifest.json for the Unreal import (content: /Game/... folder)."""
        import trimesh
        directory = Path(directory)
        for sub in ("meshes", "textures"):
            (directory / sub).mkdir(parents=True, exist_ok=True)
        materials = {}
        for index, (name, spec) in enumerate(self.materials.items()):
            entry = dict(base=linear(spec["srgb"]).round(5).tolist(), srgb=spec["srgb"],
                         roughness=spec["roughness"], metallic=spec.get("metallic", 0.), specular=spec.get("specular", .5),
                         kind=spec.get("kind", "opaque"), opacity=spec.get("opacity", 1.), reflect=spec.get("reflect", 0.), asset=f"{content}/Materials/M_{name}")
            if "texture" in spec:
                file = directory / "textures" / f"T_{name}.png"
                texture(spec["texture"], spec["srgb"], file, seed=7 * index)
                entry.update(texture=str(file), texture_asset=f"{content}/Textures/T_{name}")
            if "picture" in spec:
                file = directory / "textures" / f"T_{name}.png"
                picture(spec["picture"], file, spec.get("picture_spec"))
                entry.update(texture=str(file), texture_asset=f"{content}/Textures/T_{name}")
            materials[name] = entry
        parts = []
        rng = np.random.default_rng(3)
        for part in self.parts:
            m, spec = part["mesh"], self.materials[part["material"]]
            uv = m["uv"] if "picture" in spec else m["uv"] / spec.get("tile_m", 1.) + rng.random(2)
            # Station frame (x, y, z) -> glTF (x, z, -y): Unreal's importer then yields (x, -y, z) cm, the
            # same left-handed mapping the replay renderer uses for poses.
            swap = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
            out = trimesh.Trimesh(vertices=m["v"] @ swap.T, faces=m["f"], vertex_normals=m["n"] @ swap.T, process=False,
                                  visual=trimesh.visual.TextureVisuals(uv=uv * (1, -1) + (0, 1), material=trimesh.visual.material.PBRMaterial()))
            scene = trimesh.Scene()
            asset = f"SM_{part['name']}"
            scene.add_geometry(out, node_name=asset, geom_name=asset)
            (directory / "meshes" / f"{asset}.glb").write_bytes(scene.export(file_type="glb", include_normals=True))
            lo, hi = bounds(m)
            parts.append(dict(name=part["name"], body=part["body"], material=part["material"], asset=f"{content}/Meshes/{asset}/StaticMeshes/{asset}",
                              file=str(directory / "meshes" / f"{asset}.glb"), lo=lo.round(5).tolist(), hi=hi.round(5).tolist()))
        manifest = dict(station=self.name, content=content, door_body=self.door_body, hinge_joint=self.hinge_joint,
                        frame="origin on the floor under the hinge pin; +x out of the door; +y hinge to handle; +z up; metres",
                        materials=materials, parts=parts, sites={k: [b, np.round(p, 5).tolist()] for k, (b, p) in self.sites.items()},
                        views=self.config.get("views", {}), room=self.config.get("room", {}))
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=1))
        return manifest
