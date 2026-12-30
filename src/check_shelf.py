"""Webcam shelf, now part of the left inner piece: swing the right inner piece about the
hinge from flat to PHI_MAX between the monitors, both ways, and report any overlap with
the left inner piece (shelf included). Overlap at every angle should be ~0."""
import numpy as np

import build as B

left = B.pieces(0)["inner"]
right = B.mirror_right(B.pieces(1)["inner"])
ax, ay = B.AXIS_X, B.FIN_MID
worst = []
for sgn in (1, -1):
    for phi in np.linspace(0, B.PHI_MAX, 11):
        r = right.translate([-ax, -ay, 0]).rotate([0, 0, sgn * phi]).translate([ax, ay, 0])
        v = (r ^ left).volume()
        worst.append((v, sgn * phi))
bad = [(round(v, 2), round(p, 1)) for v, p in worst if v > 0.05]
print("shelf piece is one body:", len(left.decompose()) == 1)
print("overlap with the right inner piece, by angle (mm3, deg):", bad or "none at any angle")
