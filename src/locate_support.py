"""List support faces (down-facing, flatter than 30 deg from horizontal, not on the bed)
of the left-monitor pieces in the panel's own frame (X along the monitor, Y through the
panel, Z up), so each flagged patch can be traced to the feature that makes it. The left
pieces print with +X up."""
import sys

import numpy as np

import build as B

names = sys.argv[1:] or ["extension", "outer", "middle-camera", "inner"]
P = B.pieces(0)
for n in names:
    t = B.to_trimesh(P[n])
    nn, c = t.face_normals, t.triangles_center
    x0 = t.bounds[0][0]
    sel = np.where((nn[:, 0] < -np.cos(np.radians(30))) & (c[:, 0] > x0 + 0.05))[0]
    print(n, "bed at x =", round(x0, 2))
    if not len(sel):
        continue
    sub = t.submesh([sel], append=True)
    for p in sorted(sub.split(only_watertight=False), key=lambda q: -q.area)[:8]:
        if p.area < 1:
            continue
        lo, hi = p.bounds
        print(f"   {p.area:6.1f} mm2  x {lo[0]:7.2f}..{hi[0]:7.2f}  y {lo[1]:6.2f}..{hi[1]:6.2f}  z {lo[2]:7.2f}..{hi[2]:7.2f}")
