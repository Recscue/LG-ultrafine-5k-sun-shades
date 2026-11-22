"""Webcam shelf on its rail: slides on from the -X side without hitting anything, stops at
the rail's tapered end, and can't move up, forward or down once it's on."""
import build as B

P = B.pieces(0)
sh, inn = P["webcam-shelf"], P["inner"]
free = max((sh.translate([-d, 0, 0]) ^ inn).volume() for d in range(0, 200, 2)) < 1e-3
stop = (sh.translate([0.5, 0, 0]) ^ inn).volume()
print("slides on from the -X side:", free)
print("at rest overlap mm3:", round((sh ^ inn).volume(), 3), " pushed 0.5 mm further:", round(stop, 2))
print("moved 1 mm up / forward / down, overlap mm3:",
      round((sh.translate([0, 0, 1]) ^ inn).volume(), 1),
      round((sh.translate([0, -1, 0]) ^ inn).volume(), 1),
      round((sh.translate([0, 0, -1]) ^ inn).volume(), 1))
