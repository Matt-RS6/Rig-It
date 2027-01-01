"""The Kumo's body, panel by panel. parts = build() -> {mesh name: [Blender objects]}; the same names as in the game."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck')]
import model as T
from model import Soup, V, PA, PB, CH, BK, ST, FR, RB, LM, RD, AM, IN as INT, AL, WH, GL
from shape import *

parts = T.parts; SIDES = ((-1, 'L'), (1, 'R')); SKIN = .010
TRIM = 'lamp_ring'; T.MATS.update(lamp_ring=(.30,.31,.32), shine=(.50,.52,.54), lens=(.92,.94,.96), seam=(.008,.008,.009)); LN, SM = 'lens', 'seam'; GAP = .0022            # clear plastic over the lamps, and the dark line between two panels
T.GLYPH.update({'K': [(0,1),(0,0)], 'M': [(0,0),(0,1),(.38,.35),(.76,1),(.76,0)], 'O': [(.14,0),(0,.16),(0,.84),(.14,1),(.52,1),(.66,.84),(.66,.16),(.52,0),(.14,0)]})
_to = Soup.to
def to(s, part, solid=0, face_dir=None, smooth=False):
    o = _to(s, part, solid, face_dir, False)
    if smooth:
        T.bpy.context.view_layer.update(); me = T.bpy.data.meshes.new_from_object(o.evaluated_get(T.bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(34))
    return o
Soup.to = to
def grid(s, rows, m, skip=()):
    """Quads between lines of points; m: a material, or a function of (row, column)"""
    v = [p for r in rows for p in r]; n = len(rows[0]); f, q = [], []
    for i in range(len(rows)-1):
        for j in range(n-1):
            k = m(i, j) if callable(m) else m
            if k is None: continue
            a = [i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j]; u = []
            for t in a:
                if not any((V(v[t])-V(v[w])).length < 2e-5 for w in u): u.append(t)
            if len(u) > 2: f.append(tuple(u)); q.append(k)
    base = len(s.v); s.v += [V(p) for p in v]; s.f += [tuple(t+base for t in x) for x in f]; s.m += q; return s
def mir(rows, sd): return rows if sd > 0 else [[(x, -y, z) for x, y, z in r] for r in rows]
def heights(c, lo, hi, L=(.36, .48, .60, .70)):
    """The rows of one upright line: the same everywhere, cut off at lo and hi"""
    Z = [SILL, .25, .30, *L]; top = [lerp(L[-1], c.h, t) for t in (.35, .58, .76, .90, 1)]; return [min(max(z, lo), hi) for z in Z+top]
def wall(X, lo, hi=None, m=PA, more=0.):
    C = [Col(x=x) for x in X]; return [[c.at(z, more) for z in heights(c, lo(c.X), hi(c.X) if hi else 9)] for c in C]
def cap(rows): return rows
def xs(a, b, step=.10, *extra):
    X = sorted({a, b, *[e for e in extra if a < e < b]}); out = [X[0]]
    for p, q in zip(X, X[1:]): out += frange(p, q, max(1, math.ceil((q-p)/step-.01)))[1:]
    return out
def near(cx, r=AR+.040): return sorted({cx+k*t for k in (-1, 1) for t in (r, r-.006, r-.018, .378, .374, .362, .345, .322, .295, .262, .225, .185, .145, .10, .05, 0)})
RING = (.44, .42, .4051, .4045, .403, .399, .392, .382, .368, .35, .33, .305, .275, .24, .20, .16, .12)
def lipped(s, X, f, sd, d, m):
    """The edge of a wheel arch, turned in"""
    P = [Col(x=x).at(f(x)) for x in X]; grid(s, mir([[p for p in P], [(x, y-d, z) for x, y, z in P]], sd), m)
def top_front(c): I = c.inn; return (c.X+c.nx*I, c.sd*(c.Y+c.ny*I), hood_z(c.X+c.nx*I, c.Y+c.ny*I))

# ---------------------------------------------------------------- hood, fenders, nose, front bumper
XB_ = math.sqrt(AR*AR-(BUMP_F-R)**2)          # where the bumper meets the wheel arch
XL = -.50                                    # on the side: lamps in front of it, fender behind
YH = .50                                     # the corner of the hood at the nose
def hood_edge():
    """The line between hood and fender, from the nose to the glass"""
    a = Col(y=YH); p = top_front(a); X = frange(p[0], .60, 24); f0 = p[1]-hood_y(p[0]); return [(x, hood_y(x)+f0*max(0, 1-(x-p[0])/.5), None) for x in X]
EDGE = [(x, y, hood_z(x, y)) for x, y, _ in hood_edge()]
def edge_at(x):
    for (a, b, _), (c, d, _) in zip(EDGE, EDGE[1:]):
        if x <= c: y = lerp(b, d, max(0, (x-a)/(c-a))); return (x, y, hood_z(x, y))
    return EDGE[-1]
def hood_part():
    F = [-1, -.94, -.86, -.75, -.62, -.47, -.31, -.15, 0, .15, .31, .47, .62, .75, .86, .94, 1]; rows = []
    for i in range(19):
        r = []
        for f in F:
            c = Col(y=f*YH); a = top_front(c); xb = cowl_x(f*.69)-.045; t = i/18; x = lerp(a[0], xb, t); y = f*(edge_at(x)[1]-GAP)
            crease = .010*math.exp(-((abs(f)-.72)/.16)**2)*min(1, 4*t); r.append((x, y, hood_z(x, y)+(crease if abs(f) < 1 else 0)))
        rows.append(r)
    s = Soup(); grid(s, rows, PA); s.to('hood', solid=SKIN, face_dir=(0,0,1), smooth=True)
    s = Soup(); [s.beam((a, y, hood_z(a, y)-.035), (b, y, hood_z(b, y)-.035), .05, .022, m=PB) for y in (-.36, .36) for a, b in ((-.70,-.35),(-.35,.05),(.05,.28))]; s.beam((-.68,-.40,.775), (-.68,.40,.775), .05, .02, m=PB); s.to('hood')
def fender(sd, n):
    f = arch(0); lo = lambda x: max(f(x), BUMP_F) if x < -XB_ else f(x); s = Soup(); X = xs(XL, D0-GAP, .05, *near(0), -XB_)
    grid(s, mir(wall(X, lo), sd), PA)
    rows = []                                # the top, from the shoulder to the hood
    for x in X: a = Col(x=x).at(Col(x=x).h); b = edge_at(x); m_ = [(a[k]+b[k])/2 for k in range(3)]; rows.append([a, (m_[0], m_[1], m_[2]+.006), b])
    C = [Col(y=y) for y in (YH, .55, .60, .65, .69, .72)]+[Col(x=x) for x in (-.68, -.645, -.61, -.575, -.54, XL) if plan(x) > .73]; C = [c for c in C if c.X <= XL+1e-6]; C.sort(key=lambda c: c.X); e0 = EDGE[0][0]; front = []
    for i, c in enumerate(C): a = top_front(c); b = edge_at(lerp(e0, XL, i/(len(C)-1))) if i else EDGE[0]; front.append([a, tuple((a[k]+b[k])/2+(.004 if k == 2 and 0 < i else 0) for k in range(3)), b])
    grid(s, mir(rows, sd), PA); grid(s, mir(front, sd), PA); lipped(s, near(0), f, sd, .03, PA); s.to('fender_'+n, solid=.004, face_dir=(0,sd,.3), smooth=True)
    s = Soup(); P = [skin(x, .80, sd) for x in (.27, .335)]; s.beam(P[0], P[1], .010, .026, m=AM); s.to('fender_'+n)
def band(C, za, zb, n, more=lambda t: 0.):
    return [[c.at(lerp(za, zb(c) if callable(zb) else zb, t), more(t)) for t in frange(0, 1, n)] for c in C]
def top_z(c): return c.h
def nose():
    # the grille, in line with the lamps; round it the sheet metal goes on
    Y = [-.335, -.318, -.300, -.225, -.15, -.075, 0, .075, .15, .225, .300, .318, .335]; C = [Col(y=y) for y in Y]; ztop = lambda c: lamp_top(c.X)
    s = Soup(); rows = [[c.at(z) for z in (BUMP_F, LAMP0, lerp(LAMP0, ztop(c), .5), ztop(c), *[lerp(ztop(c)+.002, c.h, t) for t in frange(0, 1, 4)])] for c in C]; grid(s, rows, lambda i, j: PA if j in (0, 3, 4, 5, 6, 7) or i in (0, 1, 10, 11) else None); s.to('nose', solid=.010, face_dir=(-1,0,.3), smooth=True)
    C = [Col(y=y) for y in Y[2:-2]]; at = lambda c, k, d: c.at(lerp(LAMP0, ztop(c), k), d); s = Soup(); grid(s, [[at(c, k, .035) for k in (-.02, .5, 1.02)] for c in C], BK)
    for k in (.27, .50, .73): P = [at(c, k, .010) for c in C]; [s.beam(a, b, .022, .006, m=BK) for a, b in zip(P, P[1:])]
    s.to('nose'); s = Soup()
    for k in (.035, .965): s.tube([at(c, k, -.002) for c in C], .0055, 6, CH)
    for c in (C[0], C[-1]): s.tube([at(c, k, -.002) for k in (.035, .35, .65, .965)], .0055, 6, CH)
    emblem(s, at(Col(y=0), .50, -.004), (-1,0,.25), .028); s.to('nose', smooth=True)
    for sd, n in SIDES:
        ys = [.335, .37, .42, .47, .52, .57, .62, .66, .70, .73]; C = [Col(y=y) for y in ys]; C += [Col(x=x) for x in (-.70, -.675, -.65, -.625, -.60, -.575, -.55, -.525, XL) if plan(x) > .735]; C.sort(key=lambda c: (c.X, c.Y)); z0, z1 = LAMP0, lambda c: lamp_top(c.X)
        bulge = lambda t: -.004*math.sin(math.pi*t); s = Soup(); grid(s, mir(band(C, z0, z1, 8, bulge), sd), LN); s.to('nose', smooth=True, face_dir=(-1,sd*.5,0))
        deep = lambda t: .012+.040*math.sin(math.pi*min(1, max(0, t)))**.5; s = Soup(); rows = band(C, z0, z1, 6, deep); k = len(C)-1; side_ = [i for i, c in enumerate(C) if c.X > -.70]; first = k-4
        grid(s, mir(rows, sd), lambda i, j: AM if i >= first else 'shine'); s.to('nose', smooth=True, face_dir=(-1,sd*.5,0))
        s = Soup(); [grid(s, mir([[c.at(lerp(z0, z1(c), t), d) for d in (0, .030, .064)] for t in frange(0, 1, 4)], sd), 'shine') for c in (C[0],)]; grid(s, mir([[c.at(z0, d) for d in (-.001, .02)] for c in C], sd), SM); grid(s, mir([[c.at(z1(c), d) for d in (.0, .02)] for c in C], sd), SM); s.to('nose')
        s = Soup(); grid(s, mir([[c.at(lerp(z1(c)+.002, c.h, t)) for t in frange(0, 1, 4)] for c in C], sd), PA); s.to('nose', solid=.010, face_dir=(-1,sd*.5,.3), smooth=True)      # sheet metal between the lamp and the hood
        for y, r_ in ((.430, .030), (.535, .030)): c = Col(y=y); p = V(c.at((z0+z1(c))/2, .042)); s = Soup(); s.tube([(p.x, sd*p.y, p.z), (p.x-.012, sd*p.y, p.z)], [r_, r_*.96], 24, TRIM); s.tube([(p.x-.0125, sd*p.y, p.z), (p.x-.018, sd*p.y, p.z)], [r_*.84, r_*.55], 24, LM); s.to('nose', smooth=True)
def around(front, x0, step=.045):
    if not front: return around_back(x0, step)
    """The upright lines of a bumper, from one wheel arch round to the other"""
    e = -.62 if front else 3.42; side = xs(e, x0, step) if front else xs(x0, e, step)
    ys = [0, .08, .16, .24, .32, .40, .47, .54, .60, .65, .69, .725, .755]; A = [Col(y=y, front=front) for y in ys]; m = max(c.Y for c in A)
    B = [Col(x=x) for x in side if plan(x) > m+.012]; B.sort(key=lambda c: c.X if front else -c.X); half = A+B; L = []
    for c in reversed(half[1:]): d = Col(x=c.X); d.X, d.Y, d.nx, d.ny, d.h, d.k, d.sd = c.X, c.Y, c.nx, c.ny, c.h, c.k, -1; L.append(d)
    return L+half
def around_back(x0, step):
    A = [Col(y=y, front=False) for y in (0, .10, .20, .30, .40, .49, .57, .63, .68, .72, .755, .785, .81)]; B = [Col(x=x) for x in xs(x0, XR_-.015, step)][::-1]; half = A+B; L = []
    for c in reversed(half[1:]): d = Col(x=c.X); d.__dict__.update(c.__dict__); d.sd = -1; L.append(d)
    return L+half
def bumper(front):
    part = 'bumper_front' if front else 'bumper_rear'; zt = BUMP_F if front else BUMP_R; cx = 0 if front else WB; f = arch(cx); dx = math.sqrt(AR*AR-((zt if front else bump_r(2.87))-R)**2); C = around(front, cx-dx if front else cx+dx)
    more = near(cx); X = [x for x in more if (x < cx-dx if front else x > cx+dx)]
    top = (lambda c: zt) if front else (lambda c: bump_r(c.X)); foot = foot_f if front else foot_r; Z = lambda c: [foot(c.X), foot(c.X)+.022, foot(c.X)+.050, .345, .375, .425, .470, top(c)-.055, top(c)-.018, top(c)]; rows = []; line = lambda c: .505; out = lambda c: -.075*abs(c.nx)**1.6
    def puff(z): return -.016*math.sin(math.pi*max(0, min(1, (z-.36)/(zt-.36))))-.004        # it stands out a little, like a bumper
    def fade(c): return min(1, max(0, (abs(c.X-cx)-dx)/.10))
    H = lambda c: [max(z, f(c.X)) for z in Z(c)]
    hole = (lambda i, j: abs((C[i].sd*C[i].Y+C[i+1].sd*C[i+1].Y)/2) < .44 and j in (2,) ) if front else (lambda i, j: False)
    s = Soup(); rows = [[c.at(z, puff(z)*fade(c)+out(c)*(.80+.20*smooth(foot(c.X), .40, z))) for z in H(c)] for c in C]; grid(s, rows, lambda i, j: None if hole(i, j) else BK if j == 0 else PA); s.to(part, solid=.012, face_dir=(-1 if front else 1,0,0), smooth=True)
    s = Soup(); P = [c.at(line(c), puff(.47)*fade(c)+out(c)-.003) for c in C if f(c.X) < .48]                # the rubbing strip
    n = [(0,0,1)]; grid(s, [[(p[0], p[1], p[2]-.013), (p[0], p[1], p[2]+.013)] for p in P], BK); s.to(part, solid=.006, face_dir=(-1 if front else 1,0,0))
    s = Soup(); grid(s, [[c.at(top(c), d) for d in (puff(zt)*fade(c)+out(c), .06)] for c in C], BK)
    if front:
        D = [c for c in C if c.Y < .48 and c.X < -.6]; grid(s, [[c.at(z, -.02) for z in (.275, .355)] for c in D], BK); [s.beam(a.at(z, -.05), b.at(z, -.05), .02, .008, m=BK) for z in (.315,) for a, b in zip(D, D[1:])]
        for sd in (-1, 1): c = Col(y=sd*.555); p = V(c.at(.315, -.092)); s.tube([p, p+V((.05, 0, 0))], .034, 12, LM); s.tube([p+V((.006,0,0)), p+V((.06, 0, 0))], .044, 12, BK)
        c = Col(y=0); p = c.at(.47, -.100); s.box((p[0]-.004, -.155, .405), (p[0]+.02, .155, .485), BK)
    if BODY == 'coupe':
        if front: s.to(part); s = Soup(); D = [c for c in C if c.X < -.42]; grid(s, [[c.at(z, puff(.36)+out(c)*.86-d) for z, d in ((foot_f(c.X)+.012, .002), (foot_f(c.X)-.014, .020), (foot_f(c.X)-.020, -.004), (foot_f(c.X)+.004, -.034))] for c in D], BK)
    s.to(part)

# ---------------------------------------------------------------- doors
RL = .405                                    # the line of the rear door round the wheel arch
def seams(sd):
    """The dark behind the lines between the panels"""
    s = Soup(); D = .011
    for x in (D0, D1): grid(s, mir([[(p[0], p[1]-D, p[2]) for p in (Col(x=q).at(z) for z in heights(Col(x=q), DOOR_LO, 9))] for q in (x-.02, x+.02)], sd), SM)
    X = xs(D0, D2, .10, *[WB-t for t in RING]) if FOUR else xs(D0, D1, .10); grid(s, mir([[(p[0], p[1]-D, p[2]) for p in (Col(x=x).at(min(max(ring(x)+d*(1 if abs(x-(WB-RL)) > .07 else .30), .2), Col(x=x).h)) for d in (-.02, .02))] for x in X], sd), SM)
    if FOUR: grid(s, mir([[(D2+d, Col(x=D2+d).at(z)[1]-D, z) for z in (.66, .75, .85, .93, belt(D2))] for d in (-.02, .02)], sd), SM); s.to('shell')
def ring(x): d = abs(x-WB); return DOOR_LO if d >= RL else max(DOOR_LO, R+math.sqrt(RL*RL-d*d))
def G(x, z, sd, out=0.): return (x, sd*(side_y(x, z)+out), z)
ARC = []                                     # the window line by its own length: (x, z)
def _arc():
    P = [(W0+(W1-W0)*i/600, 0) for i in range(601)]; P = [(x, max(TOP(x), belt(x)+.004)) for x, _ in P]; L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1]+math.dist(a, b))
    n = 72; k = 0
    for i in range(n+1):
        d = L[-1]*i/n
        while k < len(L)-2 and L[k+1] < d: k += 1
        t = (d-L[k])/max(1e-9, L[k+1]-L[k]); ARC.append((lerp(P[k][0], P[k+1][0], t), lerp(P[k][1], P[k+1][1], t)))
_arc(); NA = len(ARC)-1; TRIM_W = .032
def inner(i):
    a, b = ARC[max(0, i-1)], ARC[min(NA, i+1)]; dx, dz = b[0]-a[0], b[1]-a[1]; n = math.hypot(dx, dz); return (ARC[i][0]+dz/n*TRIM_W, max(belt(ARC[i][0])+.012, ARC[i][1]-dx/n*TRIM_W))
INN = [inner(i) for i in range(NA+1)]
def in_z(x):
    for (a, b), (c, d) in zip(INN, INN[1:]):
        if a <= x <= c: return lerp(b, d, (x-a)/max(1e-9, c-a))
    return belt(x)+.012
def g3(x, z, out=0.): return (x, side_y(x, z)+out, z)
def window(part, F, sd, a=None, b=None):
    """Glass, the black line round it and the pillar between the doors"""
    if F and W1 < D1: return whole_window(part, sd)
    if not F and BODY == 'wagon' and a is None: return mid_window(part, sd)
    a, b = (0, D1-GAP) if F else (D1+GAP if a is None else a, 9); I = [i for i in range(NA+1) if a <= ARC[i][0] <= b]; bar = .042; s = Soup()
    P = [ARC[i] for i in I]; Q = [INN[i] for i in I]; edge = b if F else a; P = P+[(edge, TOP(edge))] if F else [(edge, TOP(edge))]+P; Q = Q+[(edge, in_z(edge))] if F else [(edge, in_z(edge))]+Q
    grid(s, mir([[g3(*p, .002), g3(*q, .002)] for p, q in zip(P, Q)], sd), BK); x0, x1 = (edge-bar, edge) if F else (edge, edge+bar)
    grid(s, mir([[g3(x, lerp(belt(x)+.004, TOP(x)-.004, t), .003) for t in frange(0, 1, 5)] for x in (x0, x1)], sd), BK)
    X = [x for x in frange(ARC[0][0]-.01, edge, 18)] if F else [x for x in frange(edge, ARC[-1][0]+.004, 16)]; grid(s, mir([[g3(x, belt(x)+h, .004) for h in (-.004, .016)] for x in X], sd), BK); s.to(part, solid=.018, face_dir=(0,sd,0), smooth=True)
    s = Soup(); X = [x for x in frange(INN[0][0]+.002, x0+.004, 16)] if F else [x for x in frange(x1-.004, INN[-1][0]-.002, 14)]; grid(s, mir([[g3(x, lerp(belt(x)+.012, max(belt(x)+.0125, in_z(x)), t), -.004) for t in frange(0, 1, 4)] for x in X], sd), GL); s.to(part, face_dir=(0,sd,0), smooth=True)
def whole_window(part, sd):
    """The arch begins and ends in the same door"""
    s = Soup(); grid(s, mir([[g3(*p, .002), g3(*q, .002)] for p, q in zip(ARC, INN)], sd), BK); grid(s, mir([[g3(x, belt(x)+h, .004) for h in (-.004, .016)] for x in frange(W0-.01, W1+.004, 18)], sd), BK); s.to(part, solid=.018, face_dir=(0,sd,0), smooth=True)
    s = Soup(); grid(s, mir([[g3(x, lerp(belt(x)+.012, max(belt(x)+.0125, in_z(x)), t), -.004) for t in frange(0, 1, 4)] for x in frange(INN[0][0]+.002, INN[-1][0]-.002, 18)], sd), GL); s.to(part, face_dir=(0,sd,0), smooth=True)
def mid_window(part, sd):
    """Between two pillars"""
    a, b = D1+GAP, D2-GAP; bar = .042; s = Soup(); X = frange(a, b, 14); grid(s, mir([[g3(x, TOP(x), .002), g3(x, TOP(x)-TRIM_W, .002)] for x in X], sd), BK); grid(s, mir([[g3(x, belt(x)+h, .004) for h in (-.004, .016)] for x in X], sd), BK)
    for x0 in (a, b-bar): grid(s, mir([[g3(x, lerp(belt(x)+.004, TOP(x)-.004, t), .003) for t in frange(0, 1, 5)] for x in (x0, x0+bar)], sd), BK)
    s.to(part, solid=.018, face_dir=(0,sd,0), smooth=True); s = Soup(); grid(s, mir([[g3(x, lerp(belt(x)+.012, TOP(x)-TRIM_W, t), -.004) for t in frange(0, 1, 4)] for x in frange(a+bar-.004, b-bar+.004, 12)], sd), GL); s.to(part, face_dir=(0,sd,0), smooth=True)
def door(row, sd, n):
    part = f'door_{row}{n}'; F = row == 'F'; lo = (lambda x: DOOR_LO+GAP*1.5) if F else (lambda x: ring(x)+GAP*1.5); X = xs(D0+GAP, D1-GAP, .07) if F else xs(D1+GAP, D2-GAP, .07, *[WB-t for t in RING])
    s = Soup(); W = wall(X, lo); grid(s, mir(W, sd), PA); s.to(part, solid=.008, face_dir=(0,sd,0), smooth=True)
    s = Soup(); inner = [[(x, y-.052, z) for x, y, z in r] for r in W]; grid(s, mir(inner, sd), PB)                                    # its inner side, and the edges all round
    for a, b in ((W[0], inner[0]), (W[-1], inner[-1])): grid(s, mir([a, b], sd), PB)
    grid(s, mir([[r[0] for r in W], [r[0] for r in inner]], sd), PB); grid(s, mir([[r[-1] for r in W], [r[-1] for r in inner]], sd), BK); s.to(part)
    window(part, F, sd)
    s = Soup(); hx = (X[-1]-.175, X[-1]-.055) if F else (X[-1]-.235, X[-1]-.115); P = [skin(x, .80, sd) for x in hx]; o = sd*.020                                          # handle, moulding along the side, chrome along the glass
    s.box((hx[0]-.008, P[0][1]-sd*.012, .776), (hx[1]+.008, P[0][1]+sd*.002, .824), BK); s.beam((hx[0], P[0][1]+o*.6, .806), (hx[1], P[1][1]+o*.6, .806), .016, .022, m=PA)
    Q = [skin(x, .505, sd) for x in X if lo(x) < .475]; grid(s, [[(x, y+sd*k, z+h) for k, h in ((0, -.013), (.006, -.011), (.006, .011), (0, .013))] for x, y, z in Q], PA if BODY == 'coupe' else BK)
    s.to(part)
    if F:
        s = Soup(); p = V(skin(.72, belt(.72), sd)); q = p+V((.02, sd*.075, .055)); s.beam(p+V((0,-sd*.02,.02)), q, .05, .03, m=BK); c = q+V((.0, sd*.055, .025))
        o = []                               # the mirror: a rounded box, its glass to the back
        for x, k in ((-.055, .62), (-.020, .95), (.040, 1.0)): o.append([(c.x+x, c.y+sd*k*.098*math.copysign(abs(math.cos(t))**.6, math.cos(t)), c.z+k*.066*math.copysign(abs(math.sin(t))**.6, math.sin(t))) for t in (2*math.pi*i/16 for i in range(16))])
        n_ = 16; s.add(sum(o, []), [(r*n_+i, r*n_+(i+1)%n_, (r+1)*n_+(i+1)%n_, (r+1)*n_+i) for r in range(2) for i in range(n_)]+[tuple(range(n_))], PA)
        s.add([(x, c.y+(y-c.y)*.93, c.z+(z-c.z)*.9) for x, y, z in o[2]], [tuple(range(n_))], CH); s.add(o[2]+[(x, c.y+(y-c.y)*.93, c.z+(z-c.z)*.9) for x, y, z in o[2]], [(i, (i+1)%n_, n_+(i+1)%n_, n_+i) for i in range(n_)], BK); s.to('mirror_'+n, smooth=True)

# ---------------------------------------------------------------- the back: trunk lid, lamps, and what never comes off
XR_ = 3.635 if BODY != 'coupe' else TAIL_-.262                                   # the rear lamps begin here on the side
LZ0, LZ1 = .665, .835                        # lamps
def top_rear(c): I = c.inn; return (c.X+c.nx*I, c.sd*(c.Y+c.ny*I), deck_z(c.X+c.nx*I, c.Y+c.ny*I))
def deck_edge(x):
    if BODY == 'wagon': return top_rear(Col(y=YD, front=False))               # all of it is hatch: the edge is the corner of its glass
    a = top_rear(Col(y=YD, front=False)); t = max(0, min(1, (a[0]-x)/.30)); y = lerp(a[1], deck_y(min(x, 3.55+DT)), t); return (x, y, deck_z(x, y))
def tailgate():
    """The ute's: the back of the bed, hinged at the bottom"""
    F = [-1, -.8, -.6, -.4, -.2, 0, .2, .4, .6, .8, 1]; C = [Col(y=f*(YD-GAP), front=False) for f in F]; s = Soup(); lo = lambda c: bump_r(c.X)+.006
    grid(s, [[c.at(lerp(lo(c), c.h, t)) for t in (0, .20, .40, .60, .76, .88, .95, 1)] for c in C], PA); s.to('trunk', smooth=True, face_dir=(1,0,0)); s = Soup(); x1 = min(c.at(.8)[0] for c in C)-.045
    grid(s, [[c.at(c.h), (x1, c.at(c.h)[1], c.h-.004), (x1, c.at(.8)[1], lo(c))] for c in C], PA); [s.box((x1-.006, y-.02, .60), (x1, y+.02, .95), PA) for y in (-.45, 0, .45)]; s.to('trunk')
    s = Soup(); c = Col(y=0, front=False); p = c.at(.86, -.004); s.box((p[0]-.01, -.09, .835), (p[0]+.010, .09, .885), BK); s.to('trunk'); 
    s = Soup(); p = V(Col(y=0, front=False).at(.70, -.006)); s.box((p.x-.012, -.17, .625), (p.x+.004, .17, .755), BK); s.to('trunk')
def bed():
    s = Soup(); a, b = 2.095, 3.690; w = .650; f = .500; X = xs(a, b, .20)
    s.box((a, -w, f-.02), (b, w, f), PB); [s.box((a+.02, y-.022, f), (b, y+.022, f+.010), PB) for y in (-.52, -.39, -.26, -.13, 0, .13, .26, .39, .52)]                             # ribs
    s.box((a-.02, -w-.03, f-.02), (a, w+.03, belt(a)-.002), PA); s.box((a-.055, -.763, belt(a)-.05), (a+.012, .763, belt(a)+.007), PA)
    for sd in (-1, 1): grid(s, mir([[(x, deck_edge(x)[1], deck_edge(x)[2]), (x, w, .93), (x, w, f)] for x in X], sd), PB); s.box((2.30, min(sd*.47, sd*w), f), (3.04, max(sd*.47, sd*w), .745), PB)       # and room for the wheels
    s.box((b, -.66, f-.06), (b+.03, .66, f), PB); s.to('shell', solid=0)
def trunk():
    if BODY == 'ute': return tailgate()
    F = [-1, -.92, -.8, -.63, -.45, -.22, 0, .22, .45, .63, .8, .92, 1]; s = Soup(); rows = []
    for i in range(13 if BODY != 'wagon' else 0):
        r = []
        for f in F: b = top_rear(Col(y=f*YD, front=False)); x = lerp(back_x(f*YD_)+.040, b[0], i/12); y = f*deck_edge(x)[1]; r.append((x, y, deck_z(x, y)+((.038*(i/12)**4*(1-abs(f)**6) if BODY == 'coupe' else .010*(i/12)**3) if abs(f) < 1 else 0)))
        rows.append(r)
    C = [Col(y=f*YD, front=False) for f in F]
    for t in (*((1, .975) if BODY == 'wagon' else ()), .95, .88, .76, .60, .40, .20, 0): rows.append([c.at(lerp(bump_r(c.X)+.006, c.h, t)) for c in C])
    grid(s, rows, PA); s.to('trunk', solid=SKIN, face_dir=(.6,0,1), smooth=True)
    for sd in (-1, 1):                       # the inner half of the lamps, and the recess for the plate between them
        s = Soup(); D = [Col(y=sd*y, front=False) for y in (.325, .38, .44, .50, .56, .605, *((.650,) if YD > .67 else ()), YD-.004)]; L = [[c.at(z, -.004) for z in (LZ0, LZ0+.055, LZ0+.105, LZ1)] for c in D]; grid(s, L, lambda i, j: (LM if i < 2 else AM) if j == 1 else RD); s.to('trunk', solid=.014, face_dir=(1,0,0), smooth=True)
    s = Soup(); D = [Col(y=y, front=False) for y in (-.325, -.24, -.16, -.08, 0, .08, .16, .24, .325)]; grid(s, [[c.at(z, -.003) for z in (LZ0, LZ1-.03)] for c in D], BK); grid(s, [[c.at(z, -.016) for z in (LZ1-.032, LZ1)] for c in D], CH); s.to('trunk', solid=.006, face_dir=(1,0,0))
    c = Col(y=0, front=False); p = c.at(.74, -.012); s = Soup(); s.box((p[0], -.152, .672), (p[0]+.006, .152, .800), LM); emblem(s, c.at(.905, -.004), (1,0,.35), .028)
    q = Col(y=.47, front=False).at(.905, -.002); word(s, 'KUMO', q, (-.10,1,0), (1,0,.2), .030); s.to('trunk')
    if BODY == 'wagon': hatch()
def hatch():
    """The rest of the wagon's: a frame round the glass that holds it to the lid, and the panel you look at when it is open"""
    def at(f, v, d):                         # d behind the glass
        p = V(screen(f, v, True)); e = .004; n = (V(screen(f, min(1, v+e), True))-V(screen(f, max(0, v-e), True))).cross(V(screen(f+e, v, True))-V(screen(f-e, v, True))); n.normalize(); n = n if n.x > 0 else -n; return tuple(p-n*d)
    m = 14; ring_ = [(lerp(-1, 1, i/m), 0) for i in range(m)]+[(1, i/8) for i in range(8)]+[(lerp(1, -1, i/m), 1) for i in range(m)]+[(-1, 1-i/8) for i in range(8)]; ring_ += ring_[:1]; q = lambda f, v, a, b: (f*(1-a), lerp(b, 1-b, v)); s = Soup()
    grid(s, [[at(f, v, .001), at(*q(f, v, .012, .012), .038), at(*q(f, v, .075, .075), .040), at(*q(f, v, .088, .092), .006)] for f, v in ring_], lambda i, j: PB if j == 0 else INT); s.to('trunk', smooth=False)
    F = [-.965, -.90, -.75, -.5, -.25, 0, .25, .5, .75, .90, .965]; rows = []
    for f in F:
        c = Col(y=f*YD, front=False); lo = bump_r(c.X)+.012; k = 1 if abs(f) < .93 else 0; b = back_x(f*YD_); z = lambda t: lerp(lo, c.h-.030, t); y = c.at(c.h)[1]
        rows.append([c.at(lo, .012), c.at(lo+.006, .026+.010*k), c.at(z(.12), .034+.018*k), c.at(z(.50), .034+.022*k), c.at(z(.86), .034+.022*k), (b-.026, y, deck_z(b, f*YD_)-.046), (b-.022, f*YD_, deck_z(b, f*YD_)-.030), (b-.014, f*YD_, deck_z(b, f*YD_)-.010)])
    s = Soup(); grid(s, rows, INT); s.to('trunk', solid=.004, face_dir=(-1,0,-.3), smooth=False)
    c = Col(y=0, front=False); lo = bump_r(c.X); s = Soup(); p = V(c.at(lo+.10, .060)); s.box((p.x-.010, -.115, p.z-.022), (p.x+.006, .115, p.z+.022), BK); s.beam((p.x-.018, -.100, p.z+.008), (p.x-.018, .100, p.z+.008), .012, .014, m=BK)       # the strap to pull it shut
    p = V(c.at(lo+.020, .040)); s.box((p.x-.012, -.040, p.z-.016), (p.x+.022, .040, p.z+.018), ST); [s.tube([(p.x-.014, y, p.z+.055), (p.x+.004, y, p.z+.055)], .008, 8, BK) for y in (-.42, -.21, .21, .42)]; s.to('trunk')
STROKE = dict(K=[((0,0),(0,1)), ((0,.42),(.56,1)), ((.16,.56),(.60,0))], U=[((0,1),(0,.14)), ((0,.14),(.12,0)), ((.12,0),(.46,0)), ((.46,0),(.58,.14)), ((.58,.14),(.58,1))], M=[((0,0),(0,1)), ((0,1),(.37,.30)), ((.37,.30),(.74,1)), ((.74,1),(.74,0))],
    O=[((.12,0),(0,.14)), ((0,.14),(0,.86)), ((0,.86),(.12,1)), ((.12,1),(.50,1)), ((.50,1),(.62,.86)), ((.62,.86),(.62,.14)), ((.62,.14),(.50,0)), ((.50,0),(.12,0))])
def word(s, text, at, u, n, h, m=CH, w=.17, gap=.32):
    """Raised letters, centred on `at`"""
    u, n, at = V(u).normalized(), V(n).normalized(), V(at); v = n.cross(u); v = v if v.z > 0 else -v; L = [max(max(a[0], b[0]) for a, b in STROKE[c]) for c in text]; x = -(sum(L)+gap*(len(text)-1))/2
    for c, l in zip(text, L):
        for a, b in STROKE[c]: p, q = (at+u*((x+t[0])*h)+v*((t[1]-.5)*h)+n*.002 for t in (a, b)); e = (q-p).normalized()*(w*h*.42); s.beam(p-e, q+e, w*h, .005, up=tuple(n), m=m)
        x += l+gap
    return s
def emblem(s, at, n, r):
    """Morizaki: a cloud in a ring"""
    n = V(n).normalized(); u = V((0,1,0)); w = n.cross(u).normalized(); w = w if w.z > 0 else -w; at = V(at); k = 18; ring_ = [at+u*(math.cos(t)*r*1.35)+w*(math.sin(t)*r) for t in (2*math.pi*i/k for i in range(k))]
    s.tube(ring_+ring_[:2], r*.13, 6, CH, cap=False); P = []
    for cx, cz, q in ((-.55,-.20,.38), (.02,.12,.48), (.58,-.18,.36)): P.append((cx, cz, q))
    for cx, cz, q in P: c = at+u*(cx*r*1.15)+w*(cz*r); s.tube([c-n*.002, c+n*.004], [q*r, q*r*.86], 12, CH)
    s.beam(at+u*(-r*.75)-w*(r*.42), at+u*(r*.78)-w*(r*.42), .006, r*.36, up=tuple(w), m=CH)
def quarter(s, sd):
    if not FOUR:
        lo_ = lambda x: DOOR_LO if x < WB-RL else arch(WB)(x); grid(s, mir(wall(xs(D1+GAP, D2, .07, WB-RL, *[WB-t for t in RING], *[x for x in near(WB) if x < D2]), lo_), sd), PA)
        q = Soup(); grid(q, [[(x, y+sd*k, z+h) for k, h in ((0, -.013), (.006, -.011), (.006, .011), (0, .013))] for x, y, z in (skin(x, .505, sd) for x in xs(D1+GAP, WB-math.sqrt(RL*RL-(.475-R)**2)+.012, .08))], PA if BODY == 'coupe' else BK); q.to('shell')
    f = arch(WB); hi = lambda x: ring(x) if x < D2-1e-6 else 9; X = xs(WB-RL-.0001, XR_, .06, D2, FOOT1, 3.02, XR_-.075, XR_-.035, *near(WB), *[WB-t for t in RING]); lo = lambda x: max(f(x), bump_r(x)) if x > WB+math.sqrt(AR*AR-(bump_r(2.87)-R)**2) else f(x)
    if FOUR: grid(s, mir(wall([x for x in X if x <= D2+1e-6], lo, hi), sd), PA)
    B = wall([x for x in X if x >= D2-1e-6], lo); grid(s, mir(B, sd), PA); lipped(s, near(WB), f, sd, .03, PA)
    # the corner: over, under and beside the lamp
    C = [Col(x=XR_)]+[Col(y=y, front=False) for y in (.812, .796, .775, .75, .72, *((.685,) if YD < .68 else ()), YD)]; C.sort(key=lambda c: c.X)
    grid(s, mir([[c.at(z) for z in (bump_r(c.X), LZ0)] for c in C], sd), PA); grid(s, mir([[c.at(lerp(LZ1, c.h, t)) for t in frange(0, 1, 6)] for c in C], sd), PA)
    # the top, from the shoulder to the trunk lid
    side = [top_rear(Col(x=x)) for x in (X if BODY != 'ute' else xs(FOOT1, WB-RL, .06)+[x for x in X if x > WB-RL+.004]) if x >= FOOT1-1e-6]+[top_rear(c) for c in C[1:]]; e1 = side[-1][0]; x0 = side[0][0]; rows = []
    for a in side: b = deck_edge(lerp(x0, e1, (a[0]-x0)/(e1-x0))) if a is not side[0] else screen(1, 0, True); rows.append([a, tuple((a[k]+b[k])/2+(.003 if k == 2 else 0) for k in range(3)), b])
    grid(s, mir(rows, sd), PA); return C
def lamp_rear(sd):
    C = [Col(x=XR_)]+[Col(y=y, front=False) for y in (.812, .796, .775, .75, .72, *((.685,) if YD < .68 else ()), YD)]; C.sort(key=lambda c: c.X); s = Soup()
    grid(s, mir([[c.at(z, .002) for z in (LZ0, LZ0+.055, LZ0+.105, LZ1)] for c in C], sd), lambda i, j: AM if j == 1 and i >= 3 else RD); s.to('shell', solid=.012, face_dir=(.5,sd,0), smooth=True)

# ---------------------------------------------------------------- glass and roof
FR_ = [-1, -.96, -.88, -.76, -.62, -.47, -.31, -.15, 0, .15, .31, .47, .62, .76, .88, .96, 1]
def head_x(f): return .985+.095*abs(f)**2.2
def tail_x(f): return TX-TK*abs(f)**2.2
def ry(x): t = max(0, min(1, (x-1.08)/(TX-TK-1.08))); return lerp(YT, YR, t)+.022*math.sin(math.pi*t)
def roof_p(x, f): return (x, f*ry(x), roof(x)-.050*abs(f)**2.4)
def screen(f, v, back=False):
    if back: a = (back_x(f*YD_), f*YD_, deck_z(back_x(f*YD_), f*YD_)+(.004 if BODY != 'wagon' else .001)); b = roof_p(tail_x(f), f)
    else: a = (cowl_x(f*YB), f*YB, hood_z(cowl_x(f*YB), f*.69)+.002); b = roof_p(head_x(f), f)
    k = (.030 if back else .042)*4*v*(1-v)*(1-.55*f*f); return tuple(lerp(a[i], b[i], v)+k*((.45 if back else -.52), 0, .85)[i] for i in range(3))
W_ = [0, .035, .12, .24, .36, .48, .60, .72, .84, .965, 1]; U_ = [-1, -.968, -.88, -.76, -.62, -.47, -.31, -.15, 0, .15, .31, .47, .62, .76, .88, .968, 1]
def at_x(x): return min(range(NA+1), key=lambda i: abs(ARC[i][0]-x))
IA, IC = at_x(1.02), at_x(HX)             # where the roof begins and ends above the windows
def upper(i):
    """The edge of windshield, roof and rear glass that belongs to a point of the window line"""
    if i <= IA: return screen(1, i/IA)
    if i >= IC: return screen(1, 1-(i-IC)/(NA-IC), True)
    return roof_p(lerp(head_x(1), tail_x(1), (i-IA)/(IC-IA)), 1)
def over(i, n=6):
    """From the window line up and over to the glass or the roof: round, like pressed steel"""
    p, u = V(g3(*ARC[i])), V(upper(i)); w = min(1, i/IA, (NA-i)/(NA-IC)*1.0+.25) if i <= IA or i >= IC else 1; c = V(((p.x+u.x)/2, lerp(u.y, p.y, .78), lerp(p.z, u.z, .62+.20*w)))
    return [tuple(p*(1-t)**2+c*2*t*(1-t)+u*t*t) for t in frange(0, 1, n)]
def shell():
    s = Soup(); rows = [[roof_p(lerp(head_x(f), tail_x(f), t), f) for f in FR_] for t in frange(0, 1, 14)]; grid(s, rows, PA); s.to('shell', solid=.012, face_dir=(0,0,1), smooth=True)
    for back in (0, 1):
        s = Soup(); rows = [[screen(f, v, back) for f in U_] for v in W_]; n = len(U_)-2; grid(s, rows, lambda i, j: BK if i in (0, len(W_)-2) or j in (0, n) else GL); s.to('trunk' if back and BODY == 'wagon' else 'shell', face_dir=(1 if back else -1,0,.6), smooth=True)
    for sd, n in SIDES:
        s = Soup(); X = xs(D0, WB-RL-.0001, .10); grid(s, mir([[Col(x=x).at(z) for z in (SILL, .27, DOOR_LO)] for x in X], sd), PA); quarter(s, sd)
        grid(s, mir([over(i) for i in range(NA+1)], sd), PA)                                                                            # both pillars and the edge of the roof
        t0 = over(NA); low = [Col(x=x) for x in frange(FOOT0, FOOT1, len(t0)-1)]; low = [c.at(c.h) for c in low]; grid(s, mir([[a, tuple((a[k]+b[k])/2+(0, .004, .002)[k] for k in range(3)), b] for a, b in zip(low, t0)], sd), PA)      # its foot, down to the shoulder
        P = [Col(x=x) for x in xs(D0-GAP, .60, .03)]; e0 = screen(1, 0); grid(s, mir([[c.at(c.h), tuple(lerp(edge_at(c.X)[k], e0[k], smooth(D0, .60, c.X)) for k in range(3))] for c in P], sd), PA)              # beside the hood, up to the pillar
        P = [Col(x=x) for x in frange(.560, .75, 5)]
        s.to('shell', solid=.005, face_dir=(0,sd,.2), smooth=True); lamp_rear(sd); seams(sd)
        if BODY in ('coupe', 'wagon'): window('shell', False, sd, D1+GAP if BODY == 'coupe' else D2+GAP)
        s = Soup(); grid(s, mir([[(D1+x, side_y(D1, lerp(belt(D1), min(1.29, TOP(D1)-.012), v))-.030, lerp(belt(D1), min(1.29, TOP(D1)-.012), v)) for x in (-.045, .045)] for v in (0, .33, .66, 1)], sd), BK); grid(s, mir([[(D1+x, Col(x=D1).at(z)[1]-.062, z) for x in (-.06, .06)] for z in (DOOR_LO, .5, .7, belt(D1))], sd), PB); s.to('shell', solid=.02, face_dir=(0,sd,0))
    s = Soup(); grid(s, [[(cowl_x(f*YB)-.045+d, f*YB, hood_z(cowl_x(f*YB)-.045+d, f*.69)-(.010 if d < .03 else .001)) for f in FR_] for d in (0, .025, .046)], BK)
    if BODY != 'wagon': grid(s, [[(back_x(f*YD_)+d, f*YD_*(1+.02*d/.04), deck_z(back_x(f*YD_)+d, f*YD_)-(.008 if d > .01 else -.003)) for f in FR_] for d in (-.002, .022, .044)], BK)
    s.to('shell'); structure(); jambs()
def structure():
    """What the panels hang on: floor, aprons, firewall, trunk"""
    s = Soup(); f = .24; w = .70
    if BODY == 'ute': return structure_ute(s, f, w)
    s.box((.44,-w,f), (2.02,w,f+.02), PB); s.box((2.02,-w,f), (2.08,w,.42), PB); s.box((2.02,-w,.40), (2.47,w,.42), PB); (s.box((2.47,-.62,.40), (2.52,.62,.90), PB) if BODY != 'wagon' else None); s.box((2.52,-.50,.36), (3.68+DT,.50,.38), PB); s.box((.47,-.15,f), (2.04,.15,.40), PB)                    # floor, seat pan, trunk
    s.box((.40,-.72,f), (.46,.72,.86), PB); s.box((3.65+DT,-.60,.36), (3.69+DT,.60,.60), PB); (s.box((2.47,-.60,.90), (2.95,.60,.925), INT) if BODY != 'wagon' else s.box((2.47,-.62,.38), (3.68,.62,.52), INT)); s.box((-.70,-.56,.62), (-.62,.56,.665), PB); s.box((-.70,-.52,.24), (-.63,.52,.30), PB)
    sides(s)
def structure_ute(s, f, w):
    s.box((.44,-w,f), (2.04,w,f+.02), PB); s.box((2.04,-w,f), (2.07,w,1.0), PB); s.box((.47,-.15,f), (2.04,.15,.40), PB); s.box((.40,-.72,f), (.46,.72,.86), PB); s.box((-.70,-.56,.62), (-.62,.56,.665), PB); s.box((-.70,-.52,.24), (-.63,.52,.30), PB); [s.box((2.07, sd*.36, .30), (3.68, sd*.44, .42), PB) for sd in (-1, 1)]; sides(s); bed()
def sides(s):
    for sd in (-1, 1):
        s.box((-.70, sd*.52, .24), (-.62, sd*.60, .645), PB); s.box((-.62, sd*.56, .58), (.42, sd*.60, .72), PB); s.box((-.62, sd*.42, .26), (.47, sd*.50, .36), PB); s.box((.48, sd*.70, .22), (2.30, sd*.77, .34), PB)
        P = [(-.392,.25), (-.385,.45), (-.27,.66), (0,.755), (.27,.66), (.385,.45), (.392,.25)]; s.add([(x, sd*y, z) for y in (.60, .845) for x, z in P], [(i, i+1, 7+i+1, 7+i) for i in range(6)]+[(0,1,2,4,5,6)], BK)
        s.tube([(0, sd*.60, .55), (0, sd*.56, .80)], [.13, .11], 16, PB); P = [(WB+x, z) for x, z in P]; s.add([(x, sd*y, z) for y in (.52, .845) for x, z in P], [(i, i+1, 7+i+1, 7+i) for i in range(6)]+[tuple(range(7))], BK)
        if BODY == 'wagon': grid(s, mir([[*((x, Col(x=x).at(z)[1]-.075, z) for z in (lerp(max(.50, ring(x)+.03), belt(x)-.012, t) for t in (0, .5, 1))), (x, Col(x=x).at(belt(x))[1]-.030, belt(x)-.002)] for x in xs(2.47, 3.62, .06)], sd), INT)
    s.to('shell')

def jambs():
    """What closes the holes behind doors, trunk lid and hood: the pressed edges the doors shut against, kick panels, the tray under the windshield, the sides of the trunk"""
    up = lambda a, b, n=6: frange(a, b, n); tail = 3.60+DT
    s = Soup(); q = Soup()                    # s painted, q trimmed
    for sd in (-1, 1):
        rows = []                             # the front jamb: in from the fender, a step for the seal, in to the kick panel
        for z in up(SILL+.004, Col(x=D0).h-.003, 9): y = Col(x=D0).at(z)[1]; rows.append([(D0-.003, y-.002, z), (D0-.003, y-.058, z), (D0+.030, y-.068, z), (D0+.030, .690, z)])
        grid(s, mir(rows, sd), PB); zt = Col(x=D0).h-.003; grid(q, mir([[(D0+.030, .690, z), (.44, .690, z)] for z in up(SILL+.004, zt)], sd), BK)
        grid(s, mir([[(.462, .66, z), (.462, Col(x=.462).at(z)[1]-.007, z)] for z in up(SILL+.01, Col(x=.462).h-.006)], sd), PB)                     # behind the wheel, out to the fender
        if FOUR:                              # the rear jamb follows the door round the wheel arch and up
            E = [(x, ring(x), (x-WB, ring(x)-R)) for x in xs(WB-RL+.001, D2, .05, *[WB-t for t in RING])]+[(D2, z, (-1, 0)) for z in up(ring(D2), belt(D2)-.002)[1:]]; rows = []
            for x, z, (a, b) in E:
                n = math.hypot(a, b); a, b = a/n*.026, b/n*.026; y = Col(x=x).at(z)[1]; g = .003/.026; rows.append([(x-a*g, y-.002, z-b*g), (x-a*g, y-.056, z-b*g), (x+a, y-.066, z+b), (x+a, .585, z+b)])
            grid(s, mir(rows, sd), PB)
            if BODY == 'sedan': grid(q, mir([[(2.515, .585, z), (D2+.01, Col(x=D2+.01).at(z)[1]-.012, z)] for z in up(.44, belt(D2)-.004)], sd), BK)
        if BODY != 'ute': grid(q, mir([[(x, .692, z) for x in (2.02, WB-.395)] for z in (.235, .425)], sd), BK)                                 # beside the seat pan
    F = [-1, -.97, *FR_[1:-1], .97, 1]; r = []                                   # the tray under the wipers, from the edge of the glass down to the firewall
    for f in F:
        x = cowl_x(f*YB)-.041; y = f*YB; z = hood_z(x, f*.69)-.011; r.append([(x, y, z), (max(x-.004, .300), y*.985, min(z-.012, .925)), (max(x-.004, .345), y*.965, .888), (max(.402, min(x-.002, .455)), y*.95, .856)])
    grid(s, r, PB)
    if BODY in ('sedan', 'coupe'):
        for sd in (-1, 1):
            X = xs(2.505 if BODY == 'sedan' else 2.50, tail, .08, WB-.40, WB+.40, WB+.47); rows = []
            for x in X:
                h = deck_edge(max(x, BX-.10)); out_ = Col(x=min(x, TAIL_-.02)).at(.60)[1]-.050; d = lerp(.512, max(.512, min(out_, .70)), smooth(WB+.395, WB+.50, x)); ye = h[1]; top = min(h[2]-.004, .955 if x < BX-.10 else 9)
                rows.append([(x, ye+.001, top), (x, ye+.006, top-.030), (x, max(d, min(ye+.006, .66)), .800), (x, d, .768), (x, d, .56), (x, d-.012, .381), (x, .46, .381)])
            grid(q, mir(rows, sd), BK); l = rows[-1]                             # and the corner behind the lamp
            c = Col(y=YD, front=False); grid(q, mir([[a, (c.at(a[2])[0]-.016, c.at(a[2])[1], a[2])] for a in l if a[2] > .55]+[[(tail, l[4][1], .56), (c.at(.56)[0]-.016, c.at(.56)[1], .56)]], sd), BK)
            if BODY == 'sedan': grid(q, mir([[(x, .585, .916), (x, Col(x=x).at(.90)[1]-.010, .916)] for x in xs(2.50, 2.97, .12)], sd), INT)          # the shelf, out to the pillars
        D = [Col(y=f*YD, front=False) for f in (-1, -.8, -.6, -.4, -.2, 0, .2, .4, .6, .8, 1)]; grid(s, [[(c.at(.57)[0]-.004, c.at(.57)[1], bump_r(c.X)-.004), (c.at(.57)[0]-.030, c.at(.57)[1], .604), (3.652+DT, c.at(.57)[1], .604), (3.648+DT, c.at(.57)[1], .385)] for c in D], PB)
    if BODY in ('wagon', 'ute'):              # the corner behind the lamp, and the sill
        [s.box((3.59, min(sd*.56, sd*.735), .47), (3.705, max(sd*.56, sd*.735), .502), PB) for sd in (-1, 1)]
        for sd in (-1, 1):
            c = Col(y=YD, front=False); i = (lambda z: (3.62, Col(x=3.62).at(z)[1]-.075, z)) if BODY == 'wagon' else (lambda z: (3.690, .650, z)); grid(q if BODY == 'wagon' else s, mir([[i(z), (c.at(z)[0]-.016, c.at(z)[1], z)] for z in up(.50, c.h-.006)], sd), INT if BODY == 'wagon' else PB)
        D = [Col(y=f*YD, front=False) for f in (-1, -.8, -.6, -.4, -.2, 0, .2, .4, .6, .8, 1)]; grid(s, [[(c.at(.57)[0]-.004, c.at(.57)[1], bump_r(c.X)-.004), (3.640, c.at(.57)[1], .560), (3.640, c.at(.57)[1], .47)] for c in D], PB)
    s.to('shell', smooth=False); q.to('shell', smooth=False)

# ---------------------------------------------------------------- wheels
def spokes5(s):
    """An alloy wheel: five split spokes that swell towards the rim"""
    for k in range(5):
        a = 2*math.pi*(k+.25)/5
        for side in (-1, 1):
            q = []
            for r, off, w, y in ((.040, .030, .022, .078), (.105, .034, .015, .086), (.160, .046, .015, .094), (.196, .062, .019, .088)):
                c, d = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))); p = c*r+d*(off*side); q += [p-d*w+V((0,y-.034,0)), p-d*w*.62+V((0,y,0)), p+d*w*.62+V((0,y,0)), p+d*w+V((0,y-.034,0))]
            s.add(q, [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(3) for j in range(3)], WH)
def wheel(sd=1):
    """205/65 R15 with a cover, seven spokes. Outside towards +y"""
    s = Soup(); prof = [(-.095,.205), (-.103,.235), (-.100,.290), (-.080,.316), (-.040,R), (.040,R), (.080,.316), (.100,.290), (.103,.235), (.095,.205)]; n = 28
    v = [(r*math.cos(t), y, r*math.sin(t)) for y, r in prof for t in (2*math.pi*i/n for i in range(n))]; s.add(v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(len(prof)-1) for i in range(n)], RB); s.to('wheel', smooth=True)
    s = Soup(); prof = [(.098,.206), (.090,.196), (.060,.188), (-.095,.195)]; v = [(r*math.cos(t), y, r*math.sin(t)) for y, r in prof for t in (2*math.pi*i/n for i in range(n))]; s.add(v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(3) for i in range(n)], WH); s.tube([(0,.045,0),(0,.050,0)], .19, n, BK)
    if BODY == 'coupe': spokes5(s)
    for k in range(7 if BODY != 'coupe' else 0):
        a = 2*math.pi*k/7; c, d = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))); P = [(.045, .034, .088), (.11, .030, .092), (.190, .048, .084)]; q = []
        for r, w, y in P: q += [c*r-d*w+V((0,y-.022,0)), c*r-d*w*.72+V((0,y,0)), c*r+d*w*.72+V((0,y,0)), c*r+d*w+V((0,y-.022,0))]
        s.add(q, [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(2) for j in range(3)], WH)
    s.tube([(0,.070,0),(0,.094,0)], [.052,.046], 14, WH); s.tube([(0,.094,0),(0,.097,0)], [.030,.026], 12, CH); s.to('wheel', smooth=True)

def one_shine(reach=.008):
    """Where two painted panels meet, they share the way they face: the light runs across the line instead of breaking at it"""
    from mathutils.kdtree import KDTree
    J = []
    for p, l in parts.items():
        for o in l:
            me = o.data; ids = {i for i, m in enumerate(me.materials) if m and m.name in (PA,)}
            if o.modifiers or not ids: continue
            cn = me.corner_normals; use = {li for f in me.polygons if f.use_smooth and f.material_index in ids for li in f.loop_indices}; J.append((me, cn, use, [cn[i].vector.copy() for i in range(len(me.loops))]))
    pts = [(me.vertices[me.loops[li].vertex_index].co, N[li]) for me, _, use, N in J for li in use]; t = KDTree(len(pts)); [t.insert(p, i) for i, (p, _) in enumerate(pts)]; t.balance()
    for me, _, use, N in J:
        new = list(N); seen = {}
        for li in use:
            co = me.vertices[me.loops[li].vertex_index].co; k = (tuple(round(a, 4) for a in co), tuple(round(a, 2) for a in N[li]))
            if k not in seen:
                q = V((0,0,0))
                for _, i, _ in t.find_range(co, reach): q += pts[i][1] if pts[i][1].dot(N[li]) > .86 else V((0,0,0))
                seen[k] = q.normalized() if q.length > 1e-6 else N[li]
            new[li] = seen[k]
        me.normals_split_custom_set([tuple(v) for v in new])
def build():
    hood_part(); nose(); bumper(True); bumper(False); trunk(); shell(); wheel()
    for sd, n in SIDES: fender(sd, n); door('F', sd, n); FOUR and door('R', sd, n)
    one_shine(); return parts
