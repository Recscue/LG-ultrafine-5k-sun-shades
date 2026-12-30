"""Break-away struts for the tall standing panels.

A standing panel is a thin wall on the tips of its dovetails, so a slicer's brim and mouse
ears only hold the first layer: higher up the nozzle can still push the wall over, which is
what shifted the inner pieces (2026-12-17). These struts are triangular walls standing on
the bed at right angles to the panel, on both faces, at three places along it. Each one
reaches up to STRUT_H_FRAC of the panel's height and holds it through small tabs that snap
off with pliers afterwards.

Printability: every strut stands on the bed. Its face toward the panel only ever steps
AWAY from the panel going up (it follows the panel's widest point so far), so it never
overhangs; its outer edge slopes in steeper than 45 deg; the tabs' undersides rise at
45 deg toward the panel."""
import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

STRUT_T = 2.0          # wall thickness
STRUT_L = 52.0         # reach across the bed from the panel face; 52 lets two panels share a plate
STRUT_H_FRAC = 0.65    # height, as a share of the panel's printed height
STRUT_AT = (0.12, 0.5, 0.88)   # positions along the panel's length
GAP = 0.3              # air between strut and panel
TAB_EVERY = 12.0
TAB_H = 0.8
TAB_BITE = 0.2         # how far a tab reaches into the panel
DZ = 0.4
MAX_BED = 256.0


def _section(tm, a, t):
    """Panel cross-section in the plane axis[a] = t, as a shapely shape in (b, z)."""
    b = 1 - a
    polys = []
    # sample inside the wall, not on its faces: a section on a face only touches the strut
    for dt in (-STRUT_T / 2 + 0.4, 0.0, STRUT_T / 2 - 0.4):
        n = np.zeros(3)
        n[a] = 1.0
        o = np.zeros(3)
        o[a] = t + dt
        s = tm.section(plane_origin=o, plane_normal=n)
        if s is None:
            continue
        for e in s.discrete:
            pts = [(p[b], p[2]) for p in e]
            if len(pts) > 2:
                pg = Polygon(pts).buffer(0)
                if pg.area > 0.01:
                    polys.append(pg)
    # nested loops (holes) don't matter here: only the outermost extent at each height is used
    return unary_union(polys) if polys else None


def _strut_2d(sec, side, H, L):
    zs = np.arange(0.0, H, DZ)
    edge = []
    for z in zs:
        g = sec.intersection(sbox(-1e4, z, 1e4, z + DZ))
        if g.is_empty:
            edge.append(None)
        else:
            x0, _, x1, _ = g.bounds
            edge.append(x1 if side > 0 else x0)
    first = next((e for e in edge if e is not None), None)
    if first is None:
        return None
    edge = [first if e is None else e for e in edge]
    edge = np.array(edge)
    mono = np.maximum.accumulate(edge) if side > 0 else np.minimum.accumulate(edge)
    inner = mono + side * GAP
    outer = first + side * (GAP + L * (1 - zs / H))
    n = 0
    while n < len(zs) and side * (outer[n] - inner[n]) >= 1.0:
        n += 1
    if n < 3:
        return None
    # one clean outline: up the panel side as a staircase, back down the sloped outer edge
    up = []
    for k in range(n):
        up += [(inner[k], zs[k]), (inner[k], zs[k] + DZ)]
    zt = zs[n - 1] + DZ
    down = [(outer[n - 1] - side * 0.0, zt), (outer[0], 0.0)]
    body = Polygon(up + down).buffer(0).simplify(0.02)
    zmax = zt
    tabs = []
    every = int(round(TAB_EVERY / DZ))
    for k, z in enumerate(zs):
        if k == 0 or k % every or z + 3 > zmax:
            continue
        if abs(mono[k] - edge[k]) > 6.0:
            continue      # panel steps far back here; a tab that long would just bend
        si = inner[k]
        pe = edge[k] - side * TAB_BITE
        d = abs(si - pe)
        tabs.append(Polygon([(si, z), (si, z + TAB_H), (pe, z + TAB_H + d), (pe, z + d)]))
    return unary_union([body] + tabs)


def _to_mesh(poly, a, t):
    """Extrude a (b, z) polygon STRUT_T thick along axis a, centred on t."""
    polys = getattr(poly, "geoms", [poly])
    out = []
    for p in polys:
        m = trimesh.creation.extrude_polygon(p, STRUT_T)      # (u=b, v=z, w=a)
        v = m.vertices.copy()
        w = np.zeros_like(v)
        b = 1 - a
        w[:, b] = v[:, 0]
        w[:, 2] = v[:, 1]
        w[:, a] = v[:, 2] + t - STRUT_T / 2
        m = trimesh.Trimesh(w, m.faces, process=True)
        if m.volume < 0:
            m.invert()
        out.append(m)
    return out


def struts_for(tm):
    """Strut meshes for a panel already in print orientation (on the bed at z = 0)."""
    lo, hi = tm.bounds
    ext = hi - lo
    a = 0 if ext[0] >= ext[1] else 1
    b = 1 - a
    H = STRUT_H_FRAC * ext[2]
    L = min(STRUT_L, (MAX_BED - ext[b]) / 2 - 4.0)
    meshes = []
    for f in STRUT_AT:
        t = lo[a] + f * ext[a]
        sec = _section(tm, a, t)
        if sec is None:
            continue
        for side in (1, -1):
            p = _strut_2d(sec, side, H, L)
            if p is not None:
                meshes += _to_mesh(p, a, t)
    return meshes
