"""What people hold: wrench, spray can, brush, flashlight. -> rigit/person/rigit_tool_*.mesh

Modelled as they lie in a right fist: x along the thumb, y the way the fingers point, z out of the palm; the fist is round the origin.
"""
import os
import numpy as np
from build_person import V, oval, OUT, Piece
import build_cockpit
from build_cockpit import static, N
build_cockpit.OUT = OUT
P_ = 'rigit_ps_'; ME, DK, WH, RE, CL, RD, YE, WD = (P_+n for n in ('metal', 'dark', 'white', 'reflect', 'glass', 'red', 'yellow', 'wood'))
Yx, Zx = V(0, 1, 0), V(0, 0, 1)
def rod(p, mat, prof, n=10): p.loft(mat, [oval(V(x, 0, 0), Yx, Zx, r, r, n, 2.) for x, r in prof], N, True, True, auto=True)
def wrench():
    p = Piece(); p.box(ME, V(-.055, -.006, -.0035), V(.135, .006, .0035), N); p.loft(ME, [oval(V(-.066, 0, z), V(1, 0, 0), Yx, .017, .017, 10, 2.) for z in (-.005, .005)], N, True, True, auto=True); p.loft(DK, [oval(V(-.066, 0, z), V(1, 0, 0), Yx, .009, .009, 6, 2.) for z in (-.0055, .0055)], N, True, True, auto=True)
    p.box(ME, V(.128, -.018, -.005), V(.146, .018, .005), N); [p.box(ME, V(.140, y-.006, -.005), V(.172, y+.006, .005), N) for y in (-.0145, .0145)]; static(p, 'rigit_tool_wrench.mesh')
def spray():
    p = Piece(); rod(p, 'rigit_ps_spraycan', [(-.095, .030), (.062, .030)], 12); rod(p, ME, [(-.098, .031), (-.092, .031)], 12); rod(p, ME, [(.062, .030), (.080, .016)], 12); rod(p, WH, [(.080, .009), (.100, .008)], 8); p.box(DK, V(.090, .006, -.002), V(.095, .010, .002), N); static(p, 'rigit_tool_spray.mesh')
def brush():
    p = Piece(); p.box(WD, V(-.085, -.034, -.004), V(.085, .034, .018), N); p.box(YE, V(-.078, -.028, .018), V(.078, .028, .046), N); static(p, 'rigit_tool_brush.mesh')
def light():
    p = Piece(); rod(p, DK, [(-.085, .015), (.070, .015), (.085, .025), (.115, .026)], 10); rod(p, ME, [(.112, .027), (.120, .027)], 10); rod(p, WH, [(.1195, .022), (.1215, .022)], 10); static(p, 'rigit_tool_light.mesh')
if __name__ == '__main__': wrench(); spray(); brush(); light()
