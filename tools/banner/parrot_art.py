"""Render animated vanilla Minecraft flying parrot strips from official Java Edition textures.

Uses the vanilla Java Edition 1.21.4 parrot_red_blue.png and parrot_blue.png textures
from MC Assets projected with the vanilla ParrotModel box layout and wing-flap motion.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image


def _rot_x(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c])


def _rot_y(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c])


def _rot_z(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])


def _transform(pts, transforms):
    out = pts.copy()
    for kind, val in transforms:
        if kind == "rx":
            out = np.array([_rot_x(p, val) for p in out])
        elif kind == "ry":
            out = np.array([_rot_y(p, val) for p in out])
        elif kind == "rz":
            out = np.array([_rot_z(p, val) for p in out])
        elif kind == "pos":
            out = out + np.array(val, dtype=float)
    return out


def _box_quads(u, v, x, y, z, dx, dy, dz, transforms):
    x0, x1, y0, y1, z0, z1 = x, x + dx, y, y + dy, z, z + dz
    faces = []
    if dz > 0 and dx > 0:
        faces.append(([(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)], (u + dz, v, u + dz + dx, v + dz), 1.0))
        faces.append(([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (u + dz + dx, v, u + dz + 2 * dx, v + dz), 0.64))
    if dx > 0 and dy > 0:
        faces.append(([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (u + dz, v + dz, u + dz + dx, v + dz + dy), 0.96))
        faces.append(([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (u + 2 * dz + dx, v + dz, u + 2 * dz + 2 * dx, v + dz + dy), 0.74))
    if dz > 0 and dy > 0:
        faces.append(([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (u, v + dz, u + dz, v + dz + dy), 0.88))
        faces.append(([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (u + dz + dx, v + dz, u + 2 * dz + dx, v + dz + dy), 0.80))
    if dx == 0 and dz > 0 and dy > 0:
        faces.append(([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (u, v + dz, u + dz, v + dz + dy), 0.96))
    return [(_transform(np.array(c, dtype=float), transforms), uv, sh) for c, uv, sh in faces]


def _render_frame(tx, flap, size=180):
    body_t = [("rx", 0.50), ("pos", (0, 16.5, -3.0))]
    head_t = [("pos", (0, 15.69, -2.76))]
    tail_t = [("rx", 1.15 + 0.15 * math.sin(flap)), ("pos", (0, 21.07, 1.16))]
    lwing_t = [("rx", -0.68), ("rz", -flap), ("pos", (1.5, 16.94, -2.76))]
    rwing_t = [("rx", -0.68), ("rz", flap), ("pos", (-1.5, 16.94, -2.76))]
    lleg_t = [("rx", 0.72), ("pos", (1.0, 22.0, -1.05))]
    rleg_t = [("rx", 0.72), ("pos", (-1.0, 22.0, -1.05))]
    feath_t = [("rx", -0.2214), ("pos", (0, -2.15, 0.15))] + head_t

    quads = []
    quads += _box_quads(2, 8, -1.5, 0.0, -1.5, 3, 6, 3, body_t)
    quads += _box_quads(22, 1, -1.5, -1.0, -1.0, 3, 4, 1, tail_t)
    quads += _box_quads(19, 8, -0.5, 0.0, -1.5, 1, 5, 3, lwing_t)
    quads += _box_quads(19, 8, -0.5, 0.0, -1.5, 1, 5, 3, rwing_t)
    quads += _box_quads(14, 18, -0.5, 0.0, -0.5, 1, 2, 1, lleg_t)
    quads += _box_quads(14, 18, -0.5, 0.0, -0.5, 1, 2, 1, rleg_t)
    quads += _box_quads(2, 2, -1.0, -1.5, -1.0, 2, 3, 2, head_t)
    quads += _box_quads(10, 0, -1.0, -0.5, -2.0, 2, 1, 4, head_t)
    quads += _box_quads(11, 7, -0.5, -1.0, -2.0, 1, 2, 1, head_t)
    quads += _box_quads(16, 7, -0.5, -1.75, -2.95, 1, 2, 1, head_t)
    quads += _box_quads(2, 18, 0.0, -4.0, -2.0, 0, 5, 4, feath_t)

    yaw, pitch = 1.12, 0.16
    cx, cy = size // 2, size // 2
    scale = size / 17.5
    center = np.array([0.0, 17.8, -1.4])

    fb = np.zeros((size, size, 4), dtype=np.uint8)
    zbuf = np.full((size, size), -1e9, dtype=float)
    for pts, (u0, v0, u1, v1), shade in quads:
        cpts = np.array([_rot_x(_rot_y(p - center, yaw), pitch) for p in pts])
        sx = cx + cpts[:, 0] * scale
        sy = cy + cpts[:, 1] * scale
        sz = -cpts[:, 2]
        lu = max(math.hypot(sx[1] - sx[0], sy[1] - sy[0]), math.hypot(sx[2] - sx[3], sy[2] - sy[3]))
        lv = max(math.hypot(sx[3] - sx[0], sy[3] - sy[0]), math.hypot(sx[2] - sx[1], sy[2] - sy[1]))
        nu = max(8, int(lu * 2.2) + 2)
        nv = max(8, int(lv * 2.2) + 2)
        us = (np.arange(nu) + 0.5) / nu
        vs = (np.arange(nv) + 0.5) / nv
        uu, vv = np.meshgrid(us, vs)
        px = np.round((1 - uu) * (1 - vv) * sx[0] + uu * (1 - vv) * sx[1] + uu * vv * sx[2] + (1 - uu) * vv * sx[3]).astype(int)
        py = np.round((1 - uu) * (1 - vv) * sy[0] + uu * (1 - vv) * sy[1] + uu * vv * sy[2] + (1 - uu) * vv * sy[3]).astype(int)
        pz = (1 - uu) * (1 - vv) * sz[0] + uu * (1 - vv) * sz[1] + uu * vv * sz[2] + (1 - uu) * vv * sz[3]
        tu = np.clip((u0 + uu * (u1 - u0)).astype(int), int(u0), max(int(u0), int(u1) - 1))
        tv = np.clip((v0 + vv * (v1 - v0)).astype(int), int(v0), max(int(v0), int(v1) - 1))
        col = tx[tv, tu]
        valid = (col[:, :, 3] > 200) & (px >= 0) & (px < size) & (py >= 0) & (py < size)
        for ix, iy, iz, c in zip(px[valid], py[valid], pz[valid], col[valid]):
            if iz > zbuf[iy, ix]:
                zbuf[iy, ix] = iz
                fb[iy, ix, :3] = np.clip(c[:3] * shade, 0, 255).astype(np.uint8)
                fb[iy, ix, 3] = 255
    return Image.fromarray(fb, "RGBA")


def build_flying_parrot_gif(texture_path, output_path, frame_count=8, frame_ms=65):
    output_path = Path(output_path)
    with Image.open(texture_path) as raw:
        tx = np.asarray(raw.convert("RGBA"))
    frames = [
        _render_frame(tx, 1.0 + 0.85 * math.sin(i * 2 * math.pi / frame_count), size=160)
        for i in range(frame_count)
    ]
    bounds = Image.new("L", (160, 160))
    for fr in frames:
        bounds.paste(255, mask=fr.getchannel("A"))
    bb = bounds.getbbox()
    cropped = [fr.crop(bb) for fr in frames]
    cropped[0].save(
        output_path,
        save_all=True,
        append_images=cropped[1:],
        duration=frame_ms,
        loop=0,
        disposal=2,
    )
    return output_path
