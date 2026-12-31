"""What rigit_workshop.as needs: an engine hoist of your own, a generator, a work light on a stand, a two-post lift on its dolly, a wire, and what is in the hand for it. build_tools.py OUTDIR
Every item is seen from its lower corner. Sizes of the boxes: printed, and written down in rigit_workshop.as."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_places import Mesh; import build_crane
from build_crane import beam
P = lambda n: 'rigit_pl_'+n
def corner(m):
    lo = [min(p[k] for v, f in m.sub.values() for p, n, t in v) for k in range(3)]; hi = [max(p[k] for v, f in m.sub.values() for p, n, t in v) for k in range(3)]
    m.sub = {q: ([(tuple(p[k]-lo[k] for k in range(3)), n, t) for p, n, t in v], f) for q, (v, f) in m.sub.items()}; return [round(b-a, 3) for a, b in zip(lo, hi)], lo
def out(m, name, item=True):
    s = corner(m) if item else None; m.write(os.path.join(sys.argv[1], f'rigit_{name}.mesh')); print(name, s)
def wheelz(m, x, y, z, r, w):
    n = 12
    for i in range(n):
        a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; p = lambda t, q, zz: (x+q*math.cos(t), y+q*math.sin(t), zz)
        m.quad(P('dark'), p(a, r, z+w), p(b, r, z+w), p(b, r, z-w), p(a, r, z-w)); m.quad(P('dark'), p(a, r, z+w), p(a, r*.5, z+w), p(b, r*.5, z+w), p(b, r, z+w)); m.quad(P('dark'), p(b, r, z-w), p(b, r*.5, z-w), p(a, r*.5, z-w), p(a, r, z-w)); m.quad(P('white'), (x, y, z+w*.7), p(a, r*.52, z+w*.7), p(b, r*.52, z+w*.7)); m.quad(P('white'), (x, y, z-w*.7), p(b, r*.52, z-w*.7), p(a, r*.52, z-w*.7))
def pipe(m, mat, pts, w=.028):
    for a, b in zip(pts, pts[1:]): beam(m, mat, a, b, w, w, (0, 1, 0) if abs(b[1]-a[1]) < .9*math.dist(a, b) else (1, 0, 0))
def generator():
    m = Mesh(); R, D, S, Y = P('red'), P('dark'), P('steel'), P('yellow')
    for z in (-.24, .24): pipe(m, D, [(-.34, .10, z), (-.34, .56, z), (.34, .56, z), (.34, .10, z), (-.34, .10, z)])
    for x in (-.34, .34):
        for y in (.10, .56): pipe(m, D, [(x, y, -.24), (x, y, .24)])
    m.box(R, -.30, .30, .40, .545, -.20, .20); m.drum(D, -.0, .0, 0, 0, .01) if False else None; m.drum(D, .545, .575, -.08, 0, .035, 10, True)            # the tank and its cap
    m.drum(D, -.29, .02, .245, 0, .135, 14); m.box(D, .05, .28, .13, .37, -.13, .13); [m.box(S, .055+i*.035, .065+i*.035, .15, .37, -.145, .145) for i in range(7)]                # alternator, engine with its fins
    m.drum(S, .10, .13, .25, .145, .085, 12) if False else None; m.box(S, .12, .30, .28, .37, .145, .215); m.drum(D, .30, .335, .325, .18, .018, 8)                               # muffler
    m.box(P('blue'), -.31, -.05, .16, .37, -.232, -.205); [m.box(P('white'), x, x+.05, .19, .24, -.238, -.230) for x in (-.29, -.21, -.13)]; [m.box(D, x+.012, x+.02, .205, .225, -.241, -.236) for x in (-.29, -.21, -.13)]; m.box(R, -.10, -.075, .29, .33, -.242, -.23); m.box(Y, -.28, -.16, .28, .34, -.2345, -.231)
    m.box(D, -.32, .32, .105, .125, -.20, .20); [wheelz(m, .27, .10, z, .10, .025) for z in (-.285, .285)]; [m.box(D, -.33, -.28, 0, .10, z-.02, z+.02) for z in (-.2, .2)]
    pipe(m, D, [(-.34, .50, -.16), (-.52, .52, -.16), (-.52, .52, .16), (-.34, .50, .16)], .024); out(m, 'generator')
def light():
    m = Mesh(); Y, D, S = P('yellow'), P('dark'), P('steel')
    for a in (90, 210, 330): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); pipe(m, Y, [(0, .52, 0), (c*.30, .015, s*.30)], .024); pipe(m, D, [(0, .24, 0), (c*.165, .245, s*.165)], .014)
    m.box(Y, -.016, .016, .22, .95, -.016, .016); m.box(S, -.011, .011, .95, 1.32, -.011, .011); m.box(D, -.026, .026, .92, .98, -.026, .026); m.box(D, -.02, .02, 1.30, 1.34, -.24, .24)
    for z in (-.15, .15):
        m.box(Y, -.05, .06, 1.33, 1.53, z-.125, z+.125); m.box(P('white'), .058, .064, 1.35, 1.51, z-.108, z+.108); [m.box(D, .062, .070, 1.35, 1.51, z+q-.003, z+q+.003) for q in (-.06, 0, .06)]; m.box(D, .062, .070, 1.427, 1.433, z-.108, z+.108); [m.box(D, -.075, -.05, 1.36+i*.04, 1.375+i*.04, z-.10, z+.10) for i in range(4)]
    (s, lo) = corner(m); m.write(os.path.join(sys.argv[1], 'rigit_spotlight.mesh')); print('spotlight', s, 'corner', lo)
    g = Mesh(); [g.quad('rigit_hi_lamp', (.071, 1.35, z+.108), (.071, 1.35, z-.108), (.071, 1.51, z-.108), (.071, 1.51, z+.108)) for z in (-.15, .15)]; g.sub = {q: ([(tuple(p[k]-lo[k] for k in range(3)), n, t) for p, n, t in v], f) for q, (v, f) in g.sub.items()}; g.write(os.path.join(sys.argv[1], 'rigit_spotlight_on.mesh'))
def lift():
    m = Mesh(); B, D, S, W = P('blue'), P('dark'), P('steel'), P('wood')
    [m.box(W, -1.25, 1.25, .12, .16, z-.07, z+.07) for z in (-.33, -.11, .11, .33)]; [m.box(W, x-.05, x+.05, .06, .12, -.40, .40) for x in (-1., 0, 1.)]; [wheelz(m, x, .06, z, .06, .02) for x in (-1., 1.) for z in (-.33, .33)]
    for z, y in ((-.20, .16), (.20, .16)): m.box(B, -1.30, 1.30, y, y+.035, z-.14, z+.14); m.box(B, -1.30, 1.30, y+.035, y+.22, z-.14, z-.105); m.box(B, -1.30, 1.30, y+.035, y+.22, z+.105, z+.14); m.box(B, -1.32, -1.30, y, y+.26, z-.17, z+.17)      # the posts, lying down
    [beam(m, B, (-.55+.02*i, .42+.075*(i % 2), -.27+.18*i), (.62, .42+.075*(i % 2), -.27+.18*i), .10, .07) for i in range(4)]; [m.box(D, .60, .72, .39+.075*(i % 2), .47+.075*(i % 2), -.33+.18*i, -.21+.18*i) for i in range(4)]       # the arms
    m.box(P('yellow'), -1.05, -.72, .39, .66, -.16, .16); m.drum(S, -.70, -.55, .50, 0, .07, 10); m.box(D, -1.08, -1.05, .45, .60, -.10, .10); [m.box(D, x, x+.025, .155, .47, -.36, .36) for x in (-.62, .82)]; out(m, 'postlift')
def cradle():
    m = Mesh(); R, D, S, Y = P('red'), P('dark'), P('steel'), P('yellow')
    for z in (-.40, .40): m.box(R, -.50, .50, .53, .60, z-.035, z+.035); m.box(R, -.50, .50, .10, .16, z-.03, z+.03); beam(m, R, (-.46, .16, z), (.10, .53, z), .035, .035)
    for x in (-.38, .30): m.box(R, x-.035, x+.035, .53, .59, -.40, .40); m.box(R, x-.03, x+.03, .10, .155, -.40, .40)
    for x in (-.46, .46):
        for z in (-.40, .40): m.box(R, x-.035, x+.035, .10, .53, z-.03, z+.03); wheelz(m, x, .055, z+(.0), .055, .022); m.box(S, x-.02, x+.02, .06, .11, z-.035, z+.035)
    for x, z in ((-.42, .40), (-.42, -.40), (.40, .40), (.40, -.40)): m.box(D, x-.06, x+.06, .60, .62, z-.05, z+.05)
    m.box(Y, -.12, .12, .545, .585, .435, .440); m.box(Y, -.12, .12, .545, .585, -.440, -.435); out(m, 'cradle')
def puller():
    m = Mesh(); R, D, S, Y = P('red'), P('dark'), P('steel'), P('yellow')
    m.box(R, -.05, .75, .06, .13, -.05, .05); m.box(R, -.10, 0, .06, .13, -.38, .38); [wheelz(m, x, .055, z, .055, .02) for x, z in ((-.05, -.36), (-.05, .36), (.70, -.07), (.70, .07))]
    m.box(R, -.10, 0, .13, 1.32, -.05, .05); beam(m, R, (.45, .13, 0), (-.02, .75, 0), .05, .05); m.box(D, -.14, .02, 1.18, 1.30, -.07, .07); beam(m, S, (.02, 1.24, 0), (.30, 1.24, 0), .045, .045); beam(m, D, (-.42, 1.24, 0), (-.12, 1.24, 0), .085, .085)
    for i in range(7): q = .32+i*.05; m.box(S, q-.022, q+.022, 1.225-(i % 2)*.0-i*.055, 1.245-i*.055, -.014+(i % 2)*.0, .014) if False else beam(m, S, (.30+.02*i, 1.23-.07*i, 0), (.30+.02*(i+1), 1.23-.07*(i+1), 0), .030 if i % 2 else .014, .014 if i % 2 else .030)
    m.box(D, .42, .50, .66, .74, -.05, .05); m.box(Y, -.106, -.10, .55, .80, -.045, .045)
    m.box(D, .10, .16, .13, .42, .06, .30); m.box(P('wood'), .118, .142, .40, .72, .108, .132); m.box(S, .07, .19, .70, .75, .10, .14); m.box(P('wood'), .118, .142, .40, .66, .228, .252); m.box(S, .06, .17, .64, .68, .22, .26); out(m, 'puller')
def small():
    m = Mesh(); m.drum(P('dark'), 0, 1., 0, 0, .009, 6); m.sub = {'rigit_pl_dark': m.sub['rigit_pl_dark']}; m.write(os.path.join(sys.argv[1], 'rigit_wire.mesh'))
    h = Mesh(); h.box(P('yellow'), -.010, .010, -.05, .03, -.045, .045); h.box(P('dark'), -.016, .016, -.035, .015, -.055, .055); h.box(P('dark'), -.006, .006, .02, .05, -.008, .008); h.write(os.path.join(sys.argv[1], 'rigit_tool_wire.mesh'))
if __name__ == '__main__':
    generator(); light(); lift(); puller(); cradle(); small()
    # the hoist of the junk yard, in blue
    keep = build_crane.P; build_crane.P = lambda n: P({'red': 'blue', 'yellow': 'white'}.get(n, n)); w = Mesh.write; Mesh.write = lambda s, path: w(s, path.replace('rigit_crane', 'rigit_hoist')); build_crane.build(sys.argv[1]); Mesh.write = w; build_crane.P = keep
