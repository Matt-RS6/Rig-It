"""What people hold: wrench, spray can, brush, flashlight. -> rigit/person/rigit_tool_*.mesh

Modelled as they lie in a right fist: x along the thumb, y the way the fingers point, z out of the palm; the fist is round the origin.
"""
import os, math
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
def hex_():
    """the furniture tool: a yellow grip with a long hex key in it"""
    p = Piece(); rod(p, YE, [(-.060, .010), (-.055, .016), (.045, .016), (.055, .010)], 8); rod(p, DK, [(-.040, .0168), (-.030, .0168)], 8); rod(p, DK, [(.020, .0168), (.030, .0168)], 8); rod(p, ME, [(.050, .0055), (.190, .0055)], 6); p.box(ME, V(.182, -.005, -.005), V(.192, .045, .005), N); static(p, 'rigit_tool_hex.mesh')
def phone():
    p = Piece(); p.box(DK, V(-.034, -.040, -.005), V(.112, .034, .005), N); p.box(CL, V(-.028, -.035, .0045), V(.106, .029, .0062), N); static(p, 'rigit_tool_phone.mesh')
def rod_():
    p = Piece(); p.loft(DK, [oval(V(y, 0, 0), V(0, 1, 0), V(0, 0, 1), r, r, 8, 2.) for y, r in ((-.32, .013), (.10, .012))], N, True, True, auto=True); p.loft(WD, [oval(V(y, 0, 0), V(0, 1, 0), V(0, 0, 1), r, r, 8, 2.) for y, r in ((.10, .008), (1.0, .0055), (1.95, .0025))], N, True, True, auto=True); p.box(ME, V(.09, -.055, -.03), V(.15, -.012, .03), N); static(p, 'rigit_tool_rod.mesh')
def bobber():
    p = Piece(); [p.loft(m, [oval(V(0, y, 0), Zx, V(1, 0, 0), r, r, 10, 2.) for y, r in q], N, True, True, auto=True) for m, q in ((RD, ((0, .055), (.035, .045), (.055, .012))), (WH, ((-.055, .012), (-.035, .045), (0, .055))))]; static(p, 'rigit_bobber.mesh')
def ball():
    p = Piece(); c = np.cos; s = np.sin; A = [math.pi*k/9-math.pi/2 for k in range(10)]; p.loft('rigit_an_red', [oval(V(0, .12*s(a), 0), Zx, V(1, 0, 0), max(.004, .12*c(a)), max(.004, .12*c(a)), 14, 2.) for a in A], N, True, True, auto=True)
    p.loft(DK, [oval(V(0, y, 0), Zx, V(1, 0, 0), .1212, .1212, 14, 2.) for y in (-.004, .004)], N, False, False, auto=True); [p.box(DK, V(-.1212, -.004, -.05) if i else V(.112, -.05, -.004), V(-.112, .004, .05) if i else V(.1212, .05, .004), N) for i in (0, 1)]; static(p, 'rigit_ball.mesh')
def spray():
    p = Piece(); rod(p, 'rigit_ps_spraycan', [(-.095, .030), (.062, .030)], 12); rod(p, ME, [(-.098, .031), (-.092, .031)], 12); rod(p, ME, [(.062, .030), (.080, .016)], 12); rod(p, WH, [(.080, .009), (.100, .008)], 8); p.box(DK, V(.090, .006, -.002), V(.095, .010, .002), N); static(p, 'rigit_tool_spray.mesh')
def brush():
    p = Piece(); p.box(WD, V(-.085, -.034, -.004), V(.085, .034, .018), N); p.box(YE, V(-.078, -.028, .018), V(.078, .028, .046), N); static(p, 'rigit_tool_brush.mesh')
def light():
    p = Piece(); rod(p, DK, [(-.085, .015), (.070, .015), (.085, .025), (.115, .026)], 10); rod(p, ME, [(.112, .027), (.120, .027)], 10); rod(p, WH, [(.1195, .022), (.1215, .022)], 10); static(p, 'rigit_tool_light.mesh')
# things to aim with point their barrel along y, the way the knuckles point; the thumb is up
def bar(p, mat, prof, x, z=0., n=10): p.loft(mat, [oval(V(x, y, z), Zx, V(1, 0, 0), r, r, n, 2.) for y, r in prof], N, True, True, auto=True)
def bat():
    p = Piece(); rod(p, WD, [(-.075, .017), (-.066, .017), (-.062, .012), (.10, .0125), (.30, .020), (.46, .031), (.60, .034), (.64, .030), (.655, .018)], 12); rod(p, DK, [(-.055, .0135), (.075, .0135)], 12); static(p, 'rigit_tool_bat.mesh')
def revolver():
    p = Piece(); p.box(WD, V(-.075, -.030, -.013), V(.012, .014, .013), N, taper=None); p.box(ME, V(.006, -.022, -.011), V(.052, .070, .011), N); bar(p, ME, [(.020, .0205), (.064, .0205)], .036, n=8); bar(p, ME, [(.066, .0095), (.185, .0085)], .046); p.box(ME, V(.028, .066, -.005), V(.040, .120, .005), N)
    p.box(DK, V(.052, .170, -.0015), V(.062, .182, .0015), N); p.box(DK, V(.040, -.038, -.004), V(.066, -.020, .004), N); p.box(DK, V(-.012, .040, -.003), V(-.007, .066, .003), N); p.box(DK, V(-.010, .062, -.003), V(.010, .066, .003), N); static(p, 'rigit_tool_revolver.mesh')
def shotgun():
    p = Piece(); p.box(WD, V(-.030, -.300, -.016), V(.040, -.090, .016), N); p.box(DK, V(-.034, -.306, -.017), V(.044, -.300, .017), N); p.box(WD, V(-.030, -.095, -.014), V(.018, .020, .014), N); p.box(ME, V(.004, -.030, -.017), V(.062, .160, .017), N)
    bar(p, ME, [(.150, .0125), (.640, .0115)], .050, n=10); bar(p, DK, [(.150, .0115), (.480, .0115)], .024, n=10); bar(p, WD, [(.270, .021), (.285, .024), (.425, .024), (.440, .021)], .026, n=10); p.box(YE, V(.062, .626, -.002), V(.069, .634, .002), N); static(p, 'rigit_tool_shotgun.mesh')
def ring(p, mat, c, r, w, t=.004, n=14):
    for i in range(n):
        a, b = 2*np.pi*i/n, 2*np.pi*(i+1)/n; q = lambda g, k, z: V(c[0]+np.cos(g)*k, c[1]+np.sin(g)*k, c[2]+z); p.loft(mat, [[q(g, r-t, -w), q(g, r+t, -w), q(g, r+t, w), q(g, r-t, w)] for g in (a, b)], N, True, True, auto=True)
def cuffs():
    p = Piece(); ring(p, ME, (.012, .020, 0), .030, .005); ring(p, ME, (-.088, .030, .004), .030, .005); [ring(p, ME, (-.030-.011*i, .026, .002*i), .007, .0016, .0016, 8) for i in range(3)]; p.box(ME, V(-.018, .008, -.006), V(-.002, .036, .006), N); static(p, 'rigit_tool_cuffs.mesh')
def keys():
    p = Piece(); ring(p, ME, (.004, .012, 0), .016, .0012, .0012, 12); p.box(ME, V(.016, .030, -.001), V(.024, .078, .001), N); p.box(ME, V(.012, .020, -.0012), V(.030, .036, .0012), N); p.box(ME, V(.012, .060, -.001), V(.017, .074, .001), N); p.box(YE, V(-.040, .010, -.0018), V(-.010, .034, .0018), N); static(p, 'rigit_tool_keys.mesh')
def flash():
    p = Piece(); [p.loft(YE, [oval(V(0, 0, 0), V(1, 0, 0), Zx, .012, .012, 6, 2.), oval(V(0, .07, 0), V(1, 0, 0), Zx, .045, .045, 6, 2.), oval(V(0, .20, 0), V(1, 0, 0), Zx, .004, .004, 6, 2.)], N, True, True, auto=True)]; static(p, 'rigit_fx_flash.mesh')
    p = Piece(); [p.box('rigit_ps_white', V(x-.05, y-.05, z-.05), V(x+.05, y+.05, z+.05), N) for x, y, z in ((0, 0, 0), (.06, .05, .02), (-.05, .07, -.03), (.01, .10, .05))]; static(p, 'rigit_fx_puff.mesh')
if __name__ == '__main__': wrench(); hex_(); phone(); rod_(); bobber(); ball(); spray(); brush(); light(); bat(); revolver(); shotgun(); cuffs(); keys(); flash()
