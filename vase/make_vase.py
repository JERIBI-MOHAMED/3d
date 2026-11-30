"""Spiral fluted vase (bulb body, sharp twisted ribs, narrow neck) for vase mode.

python3 vase/make_vase.py      -> stl/vase_spiral.stl, images/vase_spiral_preview.png

A solid of revolution whose radius is modulated by sharp, folded-paper ribs that twist as they rise. It is
exported as a closed solid: slice it in spiral vase mode, so the printer draws only the outer wall in one
continuous spiral (no seam, no top). All sizes are parameters below.
"""
import os
import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HEIGHT = 200.0                     # mm
# body profile: (height fraction, radius mm) through the foot, the bulb and the neck
PROFILE = [(0.0, 34), (0.08, 42), (0.25, 55), (0.42, 60), (0.60, 53), (0.78, 38), (0.92, 26), (1.0, 24)]
RIBS = 32                          # number of ribs
RIB_DEPTH = 3.2                    # rib height at the widest point (mm), scales with the radius
TWIST_DEG = 110.0                  # how far the ribs turn from bottom to top
SHARPNESS = 1.6                    # >1: sharp ridges with rounder valleys, like folded paper
NZ, NT = 400, RIBS * 24            # mesh resolution (height steps, around steps)


def radius(z_frac, theta):
    r0 = PchipInterpolator(*zip(*PROFILE))(z_frac)
    phase = RIBS * (theta + np.radians(TWIST_DEG) * z_frac)
    tri = np.abs(((phase / (2 * np.pi)) % 1.0) * 2 - 1)          # triangle wave 0..1 (1 = ridge)
    rib = tri ** SHARPNESS
    taper = np.clip(np.minimum(z_frac / 0.02, (1 - z_frac) / 0.02), 0, 1)   # ribs fade at the very foot and lip
    return r0 + RIB_DEPTH * (r0 / 60.0) * (rib - 0.5) * taper


def vase_mesh():
    z = np.linspace(0, 1, NZ)
    t = np.linspace(0, 2 * np.pi, NT, endpoint=False)
    Z, T = np.meshgrid(z, t, indexing="ij")
    # twist the grid with the ribs: every ridge and valley then runs exactly along a line of vertices, so the
    # sharp edges are straight smooth lines instead of a sawtooth crossing the triangles diagonally
    T = T - np.radians(TWIST_DEG) * Z
    R = radius(Z, T)
    verts = np.stack([R * np.cos(T), R * np.sin(T), Z * HEIGHT], -1).reshape(-1, 3)
    faces = []
    idx = np.arange(NZ * NT).reshape(NZ, NT)
    a, b = idx[:-1], np.roll(idx[:-1], -1, axis=1)
    c, d = idx[1:], np.roll(idx[1:], -1, axis=1)
    faces.append(np.stack([a, b, d], -1).reshape(-1, 3))
    faces.append(np.stack([a, d, c], -1).reshape(-1, 3))
    # caps: the bottom and top are closed so the slicer sees a solid (vase mode drops the top itself)
    bot, top = len(verts), len(verts) + 1
    verts = np.vstack([verts, [0, 0, 0], [0, 0, HEIGHT]])
    ring0, ring1 = idx[0], idx[-1]
    faces.append(np.stack([np.full(NT, bot), np.roll(ring0, -1), ring0], -1))
    faces.append(np.stack([np.full(NT, top), ring1, np.roll(ring1, -1)], -1))
    m = trimesh.Trimesh(verts, np.vstack(faces), process=True)
    m.fix_normals()
    return m


def preview(m, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # z-buffered point splat of face centers, lit from the front-left
    tri = m.triangles
    c = tri.mean(1)
    n = m.face_normals
    az = np.radians(-60)
    d = np.array([np.cos(az), np.sin(az), 0.25]); d /= np.linalg.norm(d)
    right = np.array([-np.sin(az), np.cos(az), 0]); up = np.cross(d, right)
    u, w, depth = c @ right, c @ up, c @ d
    keep = n @ d > 0                                               # only the side facing the viewer
    tri, c, n = tri[keep], c[keep], n[keep]
    u, w, depth = c @ right, c @ up, c @ d
    px = 0.6
    iu = ((u - u.min()) / px).astype(int); iw = ((w.max() - w) / px).astype(int)
    img = np.ones((iw.max() + 1, iu.max() + 1, 3)) * 0.93
    light = np.array([0.5, -0.7, 0.5]); light /= np.linalg.norm(light)
    shade = np.clip(0.30 + 0.75 * (n @ light), 0.15, 1.05)[:, None]
    col = np.clip(np.array([0.96, 0.86, 0.55]) * shade, 0, 1)
    o = np.argsort(depth)
    img[iw[o], iu[o]] = col[o]
    plt.figure(figsize=(5, 7))
    plt.imshow(img)
    plt.axis("off")
    plt.title(f"Spiral vase  {m.extents[0]:.0f} x {m.extents[1]:.0f} x {m.extents[2]:.0f} mm")
    plt.savefig(path, dpi=110, bbox_inches="tight")


def main():
    m = vase_mesh()
    assert m.is_watertight
    m.export(os.path.join(ROOT, "stl", "vase_spiral.stl"))
    print("vase", np.round(m.extents, 1).tolist(), "mm, watertight", m.is_watertight, "faces", len(m.faces))
    preview(m, os.path.join(ROOT, "images", "vase_spiral_preview.png"))


if __name__ == "__main__":
    main()
