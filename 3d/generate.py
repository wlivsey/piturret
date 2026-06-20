#!/usr/bin/env python3
"""
PiTurret 3D hardware generator.

Builds the pan/tilt turret hardware and three airsoft gun variants as triangle
meshes, exports printable parts + full assemblies to STL, and renders PNG
previews (printed hardware view + final assembled setup) for each variant.

All dimensions in millimetres. Coordinate frame:
  +Z up, pan rotates about Z, tilt rotates about X, gun barrel points +Y.

No external CAD dependency: geometry is generated with numpy and rendered with
matplotlib so it runs anywhere Python does.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
REND_DIR = os.path.join(HERE, "renders")

# ----------------------------------------------------------------------------
# Mesh primitives -> each returns an (N,3,3) array of triangles
# ----------------------------------------------------------------------------

def box(size, center=(0, 0, 0)):
    sx, sy, sz = (s / 2.0 for s in size)
    cx, cy, cz = center
    v = np.array([
        [cx - sx, cy - sy, cz - sz], [cx + sx, cy - sy, cz - sz],
        [cx + sx, cy + sy, cz - sz], [cx - sx, cy + sy, cz - sz],
        [cx - sx, cy - sy, cz + sz], [cx + sx, cy - sy, cz + sz],
        [cx + sx, cy + sy, cz + sz], [cx - sx, cy + sy, cz + sz],
    ])
    faces = [
        (0, 1, 2), (0, 2, 3),  # bottom
        (4, 6, 5), (4, 7, 6),  # top
        (0, 5, 1), (0, 4, 5),  # -y
        (2, 6, 7), (2, 7, 3),  # +y
        (1, 6, 2), (1, 5, 6),  # +x
        (0, 3, 7), (0, 7, 4),  # -x
    ]
    return np.array([[v[a], v[b], v[c]] for a, b, c in faces])


def cylinder(radius, length, center=(0, 0, 0), axis="z", seg=40):
    """Cylinder centred on `center`, length along `axis`."""
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    ring = np.column_stack([np.cos(ang), np.sin(ang)]) * radius
    h = length / 2.0
    tris = []
    for i in range(seg):
        j = (i + 1) % seg
        # local coords: ring in plane, length along local-z
        p0 = [ring[i, 0], ring[i, 1], -h]
        p1 = [ring[j, 0], ring[j, 1], -h]
        p2 = [ring[j, 0], ring[j, 1], h]
        p3 = [ring[i, 0], ring[i, 1], h]
        tris.append([p0, p1, p2])
        tris.append([p0, p2, p3])
        # caps
        tris.append([[0, 0, -h], p1, p0])
        tris.append([[0, 0, h], p3, p2])
    tris = np.array(tris, dtype=float)
    # reorient local-z onto requested axis
    if axis == "x":
        tris = tris[:, :, [2, 0, 1]]
    elif axis == "y":
        tris = tris[:, :, [0, 2, 1]]
    tris += np.array(center)
    return tris


def tube(outer, inner, length, center=(0, 0, 0), axis="z", seg=48):
    """Ring/pulley: annulus extruded along axis."""
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    co, si = np.cos(ang), np.sin(ang)
    h = length / 2.0
    tris = []
    for i in range(seg):
        j = (i + 1) % seg
        oi = [outer * co[i], outer * si[i]]
        oj = [outer * co[j], outer * si[j]]
        ii = [inner * co[i], inner * si[i]]
        ij = [inner * co[j], inner * si[j]]
        # outer wall
        tris += [[[*oi, -h], [*oj, -h], [*oj, h]], [[*oi, -h], [*oj, h], [*oi, h]]]
        # inner wall
        tris += [[[*ii, -h], [*ij, h], [*ij, -h]], [[*ii, -h], [*ii, h], [*ij, h]]]
        # top & bottom rings
        tris += [[[*oi, h], [*oj, h], [*ij, h]], [[*oi, h], [*ij, h], [*ii, h]]]
        tris += [[[*oi, -h], [*ij, -h], [*oj, -h]], [[*oi, -h], [*ii, -h], [*ij, -h]]]
    tris = np.array(tris, dtype=float)
    if axis == "x":
        tris = tris[:, :, [2, 0, 1]]
    elif axis == "y":
        tris = tris[:, :, [0, 2, 1]]
    tris += np.array(center)
    return tris


# ----------------------------------------------------------------------------
# Part library
# ----------------------------------------------------------------------------

COLORS = {
    "printed": "#E8772E",   # PLA/PETG filament orange
    "printed2": "#F0A35E",
    "motor": "#3a3f44",
    "metal": "#9aa0a6",
    "belt": "#222428",
    "gun": "#20241f",
    "gun_olive": "#5a5f3a",
    "board": "#1f7a3f",
    "bearing": "#b8bcc2",
}


def gun_mesh(length, color, x0=0.0):
    """Simplified AEG rifle pointing +Y, centred (in Y) on barrel, body at x0."""
    parts = {}
    rec_l = 0.30 * length
    barrel_l = 0.42 * length
    stock_l = 0.22 * length
    bz = 0.0  # gun centre-line z handled by caller via offset
    # receiver
    parts.setdefault(color, [])
    parts[color].append(box((34, rec_l, 34), (x0, 0, bz)))
    # barrel
    parts[color].append(cylinder(7, barrel_l, (x0, rec_l / 2 + barrel_l / 2, bz + 6), axis="y", seg=24))
    # outer barrel / handguard
    parts[color].append(cylinder(13, barrel_l * 0.55,
                                 (x0, rec_l / 2 + barrel_l * 0.30, bz + 6), axis="y", seg=24))
    # stock
    parts[color].append(box((26, stock_l, 26), (x0, -(rec_l / 2 + stock_l / 2), bz + 2)))
    # magazine (curved mag approximated by angled box, points down/forward)
    parts[color].append(box((20, 26, 60), (x0, rec_l * 0.10, bz - 44)))
    # pistol grip
    parts[color].append(box((18, 22, 46), (x0, -rec_l * 0.20, bz - 30)))
    # optic/rail block on top
    parts[color].append(box((16, rec_l * 0.6, 12), (x0, 0, bz + 25)))
    return parts


def merge(dst, src):
    for k, v in src.items():
        dst.setdefault(k, [])
        if isinstance(v, list):
            dst[k].extend(v)
        else:
            dst[k].append(v)


# ----------------------------------------------------------------------------
# Variant definitions
# ----------------------------------------------------------------------------

VARIANTS = {
    "scout": dict(
        title="Variant A - SCOUT  (single compact SMG, e.g. MP5K / Scorpion EVO AEG)",
        gun_len=420, n_guns=1, spacing=0, cradle_w=70, gun_color=COLORS["gun"],
        yoke_h=95, note="Lightest/fastest. Single narrow cradle, 1 relay.",
    ),
    "carbine": dict(
        title="Variant B - CARBINE  (single full-size M4 / AR15 AEG)",
        gun_len=780, n_guns=1, spacing=0, cradle_w=80, gun_color=COLORS["gun_olive"],
        yoke_h=110, note="Balanced general purpose. Counterweighted tilt, 1 relay.",
    ),
    "sentry": dict(
        title="Variant C - SENTRY  (dual M4 / AR15 AEG - original concept)",
        gun_len=780, n_guns=2, spacing=78, cradle_w=190, gun_color=COLORS["gun"],
        yoke_h=120, note="Max firepower/heaviest. Wide dual cradle, geared tilt, 2 relays.",
    ),
}


def build_turret(cfg, with_guns=True):
    """Return dict: color/partclass -> list of (N,3,3) triangle arrays."""
    P = {}
    cw = cfg["cradle_w"]
    yoke_h = cfg["yoke_h"]
    gun_len = cfg["gun_len"]

    # ----- Pan base (printed) -----
    merge(P, {"printed": cylinder(78, 10, (0, 0, 5), seg=56)})          # base plate
    merge(P, {"bearing": cylinder(56, 8, (0, 0, 14), seg=56)})         # lazy-susan bearing
    merge(P, {"printed": cylinder(70, 10, (0, 0, 23), seg=56)})        # turntable
    merge(P, {"belt": tube(60, 56, 7, (0, 0, 14), seg=56)})           # big pan pulley/belt ring

    # pan stepper (NEMA17) on base plate, shaft up, with small pulley
    merge(P, {"motor": box((42, 42, 40), (-100, 0, 30))})
    merge(P, {"metal": cylinder(9, 10, (-100, 0, 55), seg=24)})        # pan drive pulley
    merge(P, {"belt": box((6, 2, 26), (-30, 56, 14))})                 # belt run (suggested)

    # ----- Yoke / fork (printed) on turntable -----
    base_z = 28
    merge(P, {"printed": box((150, 110, 10), (0, 0, base_z + 5))})     # yoke base
    up_x = cw / 2 + 12
    for sx in (-up_x, up_x):
        merge(P, {"printed": box((14, 70, yoke_h), (sx, 0, base_z + 10 + yoke_h / 2))})
    axle_z = base_z + 10 + yoke_h - 12

    # ----- Tilt axle + pulley (metal) -----
    merge(P, {"metal": cylinder(5, cw + 40, (0, 0, axle_z), axis="x", seg=24)})
    merge(P, {"metal": cylinder(9, 8, (up_x - 4, 0, axle_z), axis="x", seg=24)})  # tilt pulley
    # tilt stepper mounted outboard on +x upright
    merge(P, {"motor": box((42, 42, 40), (up_x + 35, 0, axle_z))})
    merge(P, {"belt": box((2, 6, 22), (up_x - 4, 0, axle_z - 13))})

    # ----- Cradle (printed) on axle -----
    cradle_y = gun_len * 0.55
    merge(P, {"printed2": box((cw, cradle_y, 8), (0, 0, axle_z + 14))})         # cradle plate
    # two saddle blocks (front + rear) that cup the gun bodies
    for sy in (cradle_y * 0.32, -cradle_y * 0.30):
        if cfg["n_guns"] == 1:
            xs = [0]
        else:
            xs = [-cfg["spacing"] / 2, cfg["spacing"] / 2]
        for gx in xs:
            merge(P, {"printed": box((40, 22, 40), (gx, sy, axle_z + 14 + 24))})
    # axle clamp hub connecting cradle to axle
    merge(P, {"printed2": box((40, 40, 26), (0, 0, axle_z + 7))})

    # ----- Guns -----
    if with_guns:
        gz = axle_z + 14 + 44  # sit on saddle blocks
        if cfg["n_guns"] == 1:
            xs = [0]
        else:
            xs = [-cfg["spacing"] / 2, cfg["spacing"] / 2]
        for gx in xs:
            g = gun_mesh(gun_len, cfg["gun_color"], x0=gx)
            # lift gun to gz
            for k in g:
                g[k] = [t + np.array([0, 0, gz]) for t in g[k]]
            merge(P, g)
        # relay module(s) + Pi board on base for the assembled view
        merge(P, {"board": box((85, 56, 6), (60, -60, 12))})            # Raspberry Pi
        for i in range(cfg["n_guns"]):
            merge(P, {"board": box((50, 26, 18), (60 + i * 0, 30 + i * 30, 14))})  # relay

    return P


# ----------------------------------------------------------------------------
# STL export (binary)
# ----------------------------------------------------------------------------

def to_tris(partdict, keys=None):
    out = []
    for k, lst in partdict.items():
        if keys is not None and k not in keys:
            continue
        for t in lst:
            out.append(t)
    return np.concatenate(out, axis=0) if out else np.zeros((0, 3, 3))


def write_stl(path, tris):
    import struct
    n = len(tris)
    with open(path, "wb") as f:
        f.write(b"PiTurret generated mesh".ljust(80, b"\0"))
        f.write(struct.pack("<I", n))
        for tri in tris:
            v0, v1, v2 = tri
            nrm = np.cross(v1 - v0, v2 - v0)
            ln = np.linalg.norm(nrm)
            nrm = nrm / ln if ln else nrm
            f.write(struct.pack("<3f", *nrm))
            for v in (v0, v1, v2):
                f.write(struct.pack("<3f", *v))
            f.write(struct.pack("<H", 0))


# ----------------------------------------------------------------------------
# Rendering
# ----------------------------------------------------------------------------

def set_equal(ax, tris_all):
    pts = tris_all.reshape(-1, 3)
    mn, mx = pts.min(0), pts.max(0)
    ctr = (mn + mx) / 2
    rng = (mx - mn).max() / 2
    ax.set_xlim(ctr[0] - rng, ctr[0] + rng)
    ax.set_ylim(ctr[1] - rng, ctr[1] + rng)
    ax.set_zlim(ctr[2] - rng, ctr[2] + rng)
    ax.set_box_aspect((1, 1, 1))


def render(partdict, path, title, keys=None, elev=22, azim=-58):
    fig = plt.figure(figsize=(11, 8.5), dpi=120)
    ax = fig.add_subplot(111, projection="3d")
    all_tris = []
    for color, lst in partdict.items():
        if keys is not None and color not in keys:
            continue
        tris = np.concatenate(lst, axis=0)
        all_tris.append(tris)
        face = COLORS.get(color, color)
        pc = Poly3DCollection(tris, facecolor=face, edgecolor="#00000022",
                              linewidths=0.15, alpha=1.0)
        ax.add_collection3d(pc)
    set_equal(ax, np.concatenate(all_tris, axis=0))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, fontsize=12, fontweight="bold", color="#222")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


PRINTED_KEYS = {"printed", "printed2"}


def main():
    index = []
    for name, cfg in VARIANTS.items():
        full = build_turret(cfg, with_guns=True)
        hw = build_turret(cfg, with_guns=False)

        # STL: full assembly + printed-parts-only
        write_stl(os.path.join(STL_DIR, f"{name}_assembly.stl"), to_tris(full))
        write_stl(os.path.join(STL_DIR, f"{name}_printed_parts.stl"),
                  to_tris(hw, keys=PRINTED_KEYS))

        # Renders
        r1 = os.path.join(REND_DIR, f"{name}_hardware.png")
        r2 = os.path.join(REND_DIR, f"{name}_assembled.png")
        render(hw, r1, cfg["title"] + "\nHardware (printed mount + drivetrain)")
        render(full, r2, cfg["title"] + "\nFinal assembled setup\n" + cfg["note"])
        index += [r1, r2]
        print(f"[ok] {name}: STL + 2 renders")
    print("Renders:", *index, sep="\n  ")


if __name__ == "__main__":
    main()
