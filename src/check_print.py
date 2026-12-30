"""Printability check for print files, in the orientation they're exported in.

1. Support faces: downward faces flatter than 30 deg from horizontal that aren't on the
   bed. That is Bambu Studio's default auto-support threshold, so these are the faces it
   would put supports under. Grouped into connected patches with their size and height.
2. Layer scan: slices every 0.2 mm from the first layer up and flags new material more
   than 1 mm from the layer below (a cantilever, or a bridge wider than 2 mm), and any
   part of a layer that doesn't touch the layer below at all.
No allowances for the first layers: a face 0.2 mm off the bed counts like any other."""
import sys
import warnings

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

warnings.filterwarnings("ignore")
COS30 = np.cos(np.radians(60))      # normal within 30 deg of straight down -> n_z < -cos(30)
STEP, REACH = 0.2, 1.0


def support_patches(m):
    n, c = m.face_normals, m.triangles_center
    z0 = m.bounds[0][2]
    sel = np.where((n[:, 2] < -np.cos(np.radians(30))) & (c[:, 2] > z0 + 0.05))[0]
    out = []
    if len(sel):
        sub = m.submesh([sel], append=True)
        for p in sub.split(only_watertight=False):
            if p.area < 1.0:
                continue
            e = p.extents
            out.append((round(p.area, 1), round(max(e[0], e[1]), 1), round(min(e[0], e[1]), 1),
                        round(p.bounds[0][2] - z0, 1)))
    return sorted(out, reverse=True)


def _manifold(m):
    """Exact slicer. trimesh's section stitcher drops loops where a break-away strut tab
    joins a panel (2026-12-17: whole struts vanished from single layers), so layers are
    sliced with manifold3d instead. Same flags as before on the known-bad files."""
    from manifold3d import Manifold, Mesh
    t = m.copy()
    t.merge_vertices()
    return Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                         tri_verts=np.asarray(t.faces, np.uint32)))


def layer(m, z):
    polys = [Polygon(p).buffer(0) for p in m.slice(z).to_polygons() if len(p) > 2]
    out = None
    for s in polys:           # loops nest even-odd: holes cancel their outlines
        out = s if out is None else out.symmetric_difference(s)
    return out.buffer(0) if out is not None and out.area > 0.05 else None


def layer_scan(tm):
    m = _manifold(tm)
    z0 = tm.bounds[0][2]
    prev = layer(m, z0 + STEP / 2)
    hits = []
    for z in np.arange(z0 + 1.5 * STEP, tm.bounds[1][2], STEP):
        cur = layer(m, z)
        if cur is None or prev is None:
            prev = cur
            continue
        new = cur.difference(prev.buffer(0.01))
        for g in getattr(new, "geoms", [new]):
            if g.area < 0.5:
                continue
            far = max(prev.distance(Point(xy)) for xy in g.exterior.coords)
            if far > REACH:
                x0, y0, x1, y1 = g.bounds
                hits.append((round(z - z0, 1), round(far, 1), round(g.area, 1),
                             f"x {x0:.0f}..{x1:.0f} y {y0:.0f}..{y1:.0f}"))
        prev = cur
    return hits


if __name__ == "__main__":
    bad = 0
    for f in sys.argv[1:]:
        m = trimesh.load(f)
        sp, ls = support_patches(m), layer_scan(m)
        name = f.split("/")[-1]
        if not sp and not ls:
            print(f"{name:44s} OK")
            continue
        bad += 1
        print(f"{name:44s} {len(sp)} support patches, {len(ls)} flagged layers")
        for p in sp[:6]:
            print(f"     support face {p[0]} mm2, {p[1]} x {p[2]} mm, {p[3]} mm up")
        for h in ls[:6]:
            print(f"     layer {h[0]} mm up: reaches {h[1]} mm, {h[2]} mm2, {h[3]}")
    print("files needing attention:", bad)
