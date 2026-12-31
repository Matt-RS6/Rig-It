"""The Kumo's dash: padded top with its defroster grille, hood and cluster (cluster.py), vents with real slats, radio, heater, hazard switch, glove box, airbag door, knee pad. cabin.py says which colours (K.KIND, K.TR ...)."""
import math
import body as B, model as T, cluster as CL
from body import Soup, V, grid, frange, lerp, BK, CH, ST, RD, AM
def spline(a, b, c, d, t): return tuple(.5*((2*q)+(r-p)*t+(2*p-5*q+4*r-s)*t*t+(3*q-p-3*r+s)*t**3) for p, q, r, s in zip(a, b, c, d))
def dash(K):
    TR, TD, WT = K.TR, K.TD, K.WT; lit = CL.LW; N_ = len(K.PROF); SK = K.STACK; YD = CL.YD
    # ---- the skin
    def at(y, s):
        i = min(int(s), N_-2); q = lambda j: K.dash_p(y, max(0, min(N_-1, j))); return spline(q(i-1), q(i), q(i+1), q(i+2), s-i)
    R = [0, .5, 1, 1.5, 2, 2.4, 2.8, 3.2, 3.5, 3.75, 4, 4.25, 4.5, 4.75, 5, 5.3, 5.6, 5.85, 6, 6.35, 6.7, 6.92, 7, 7.08, 7.5, 8, 8.5, 9, 9.35, 9.7, 10, 10.5, 11]; w = CL.HW+.004
    Y = sorted({*frange(-.722, YD-w, 9), *frange(YD-w, YD+w, 10), *frange(YD+w, -.10, 3), *frange(-.10, .722, 22)}); rows = []
    for y in Y: rows.append([(lambda p, s: (p[0]-(.0030 if abs(s-7) < .01 else 0), p[1], p[2]))(at(y, s), s) for s in R])         # a sewn line all along where the pad ends
    mid = lambda j: (R[j]+R[j+1])/2
    hole = lambda i, j: abs((Y[i]+Y[i+1])/2-YD) < w and 3.2 < mid(j) < 6.0
    s = Soup(); grid(s, rows, lambda i, j: None if hole(i, j) else TD if mid(j) < 7 else TR); s.to('dash', solid=.006, face_dir=(1,0,.6), smooth=True)
    # ---- hood and gauges
    s = Soup(); CL.hood(s, TD, BK); s.to('dash', face_dir=(0,0,0), smooth=True); CL.plate()
    st = CL.P(.1500, -.0560, .012); s = Soup(); s.tube([st-CL.N*.012, st+CL.N*.016, st+CL.N*.020], [.0024, .0024, .0016], 10, BK); s.tube([st+CL.N*.010, st+CL.N*.024, st+CL.N*.0265], [.0040, .0040, .0028], 14, BK); s.to('dash', smooth=True)       # sets the trip back
    # ---- helpers: something with round corners on a face. X(z) -> x of the face
    fan = lambda s, pts, m: s.add(pts, [tuple(range(len(pts)))], m)
    def pane(s, y0, y1, z0, z1, X, d, m, r=.006, bev=.0025, cap=None, k=4, deep=.012):
        """stands out by d, its edge rounded. d < 0: a hollow"""
        yc, zc, hw, hh = (y0+y1)/2, (z0+z1)/2, (y1-y0)/2, (z1-z0)/2; L = []; g = 1 if d > 0 else -1
        for in_, out in ((0, -deep if d > 0 else .0), (0, d-g*bev), (bev*.30, d-g*bev*.30), (bev, d)): L.append([(X(zc+b)+out, yc+a, zc+b) for a, b in CL.rounded(hw-in_, hh-in_, max(.0008, min(r, hw, hh)-in_), k)])
        grid(s, [q+q[:1] for q in L], m); fan(s, L[-1], cap or m)
    def rim(s, y0, y1, z0, z1, X, d, t, m, r=.006, k=4):
        """a frame: round section, t wide"""
        yc, zc, hw, hh = (y0+y1)/2, (z0+z1)/2, (y1-y0)/2, (z1-z0)/2; L = [[(X(zc+b)+o, yc+a, zc+b) for a, b in CL.rounded(hw-i*t, hh-i*t, max(.0008, r-i*t), k)] for i, o in ((0, -.004), (0, d*.6), (.25, d), (.75, d), (1, d*.6), (1, -.012))]; grid(s, [q+q[:1] for q in L], m)
    face = lambda X: (lambda u, w, d=0.: V((X(w)+d, u, w)))
    def knob(s, y, z, X, r, h, m, mark=True, n=30, ring=ST):
        c = V((X(z), y, z)); a = lambda q, rr, i: c+V((q, math.cos(2*math.pi*i/n)*rr, math.sin(2*math.pi*i/n)*rr)); L = []
        for q, rr, rib in ((0, 1.10, 0), (.14, 1.08, 0), (.20, 1., 1), (.80, .92, 1), (.95, .86, 0), (1., .74, 0)): L.append([a(q*h, r*rr*(1-(.055 if rib and i % 2 else 0)), i) for i in range(n)])
        grid(s, [q+q[:1] for q in L], m); fan(s, L[-1], m); s.tube([c-V((.002,0,0)), c+V((.0012,0,0))], r*1.22, 32, ring)
        if mark: s.box((c.x+h, y-r*.07, z+r*.10), (c.x+h+.0006, y+r*.07, z+r*.70), lit)
    def vent(s, y0, y1, z0, z1, X, tab=0., deep=.026):
        """frame, a dark hole, five slats that lean, four vanes behind them, a tab to turn it and a wheel to shut it"""
        rim(s, y0, y1, z0, z1, X, .0050, .0052, TD, .009); a, b, c, d = y0+.005, y1-.005, z0+.005, z1-.005; e = b-.0085; g = deep/.026; F = lambda z: X(z)-deep
        s.add([(F(c), a, c), (F(c), b, c), (F(d), b, d), (F(d), a, d)], [(0,1,2,3)], 'dial'); [s.add([(X(p[1])+.001, *p), (X(q[1])+.001, *q), (F(q[1]), *q), (F(p[1]), *p)], [(0,1,2,3)], BK) for p, q in (((a,c),(b,c)), ((b,c),(b,d)), ((b,d),(a,d)), ((a,d),(a,c)))]
        for i in range(5): z = lerp(c, d, (i+.5)/5); x = X(z); s.prism([(x-.013*g, z+.0036), (x-.0005, z-.0006), (x+.0012, z+.0002), (x+.0010, z+.0014), (x-.0125*g, z+.0052)], a, e-.002, BK)
        for i in range(4): y = lerp(a, e, (i+.5)/4); s.box((X((c+d)/2)-.024*g, y-.0007, c), (X((c+d)/2)-.0145*g, y+.0007, d), BK)
        z = (c+d)/2; y = (a+e)/2+tab; x = X(z); s.prism([(x-.006, z-.0055), (x+.0045, z-.0048), (x+.0062, z), (x+.0045, z+.0048), (x-.006, z+.0055)], y-.0045, y+.0045, TR); [s.box((x+.0040, y-.0045, z+q-.0004), (x+.0068, y+.0045, z+q+.0004), TD) for q in (-.0022, 0, .0022)]
        s.box((x-.006, e-.0010, c), (x+.0006, e, d), TD); L = [(x-.0075+math.cos(t)*.0105*(1 if i % 2 else .95), z+math.sin(t)*.0105*(1 if i % 2 else .95)) for i in range(30) for t in (2*math.pi*i/30,)]; s.prism(L, e+.0014, b-.0008, TD)
    def button(s, y, z, X, w, h, m=BK, d=.0050, sheet=None): pane(s, y-w/2, y+w/2, z-h/2, z+h/2, X, d, m, min(.0022, h*.3), .0011, sheet, k=2)
    # ---- the middle
    s = Soup(); X = SK; Zs = [.50, .56, .62, .68, .74, .80, .8675, .9095, .925]; Ys = ((-.146, .05), (-.1405, .006), (-.1370, .0015), (-.1310, 0.), (-.1085, 0.), (-.0180, 0.), (.0180, 0.), (.1085, 0.), (.1310, 0.), (.1370, .0015), (.1405, .006), (.146, .05))
    grid(s, [[(SK(z)-o, y, z) for z in Zs] for y, o in Ys], lambda i, j: None if j == 6 and i in (4, 6) else TR); s.to('dash', solid=.004, face_dir=(1,0,0), smooth=True)
    s = Soup(); lid = [(.0, .925), (-.0015, .9290), (-.0055, .9320), (-.020, .9345), (-.050, .9415), (-.080, .9490), (-.110, .9560)]
    grid(s, [[(SK(.925)+min(a, -o), y, z if a <= -o else .925) for a, z in lid] for y, o in ((-.146, .05), (-.1405, .006), (-.1370, .0015), (-.1310, 0.), (-.0655, 0.), (0, 0.), (.0655, 0.), (.1310, 0.), (.1370, .0015), (.1405, .006), (.146, .05))], TD); s.to('dash', face_dir=(0,0,1), smooth=True)
    s = Soup(); vent(s, -.112, -.0145, .864, .913, X); vent(s, .0145, .112, .864, .913, X)
    pane(s, -.0100, .0100, .872, .902, X, .0040, BK, .003, .0014); f = face(X); L = [(math.cos(math.radians(90+120*i))*.0066, .8855+math.sin(math.radians(90+120*i))*.0066) for i in range(3)]
    for k, m, d in ((1., RD, .0043), (.62, BK, .0045), (.34, RD, .0047)): s.add([f(a*k, .8855+(b-.8855)*k, d) for a, b in L], [(0,1,2)], m)                      # hazard lights
    s.to('dash', smooth=True)
    s = Soup(); pane(s, -.1120, .1120, .7765, .8490, X, .0030, TD, .005, .0016, 'sheet_r')                                           # radio: a window, two knobs, the presets, a slot for discs. What is printed on it: cluster.radio
    pane(s, -.0560, .0560, .8160, .8420, X, .0042, BK, .003, .0010, 'sheet_r'); pane(s, -.0560, .0560, .8065, .8115, X, .0036, BK, .0014, .0006, k=2); s.box((X(.809)+.0030, -.0530, .8083), (X(.809)+.0040, .0530, .8097), 'dial')
    for i in range(6): button(s, -.0465+i*.0186, .7950, X, .0168, .0098, BK, .0062, 'sheet_r'); button(s, -.0465+i*.0186, .7838, X, .0168, .0072, BK, .0054, 'sheet_r')
    for y in (-.0860, .0860): knob(s, y, .8190, X, .0145, .0160, BK); button(s, y-.0095, .7852, X, .0160, .0066, BK, .0050); button(s, y+.0095, .7852, X, .0160, .0066, BK, .0050)
    s.to('dash', smooth=True)
    s = Soup(); pane(s, -.1120, .1120, .6735, .7605, X, .0030, TD, .005, .0016, 'sheet_h')                                           # heater: how warm, how strong, where to (cluster.heater)
    for y in (-.0745, 0, .0745): knob(s, y, .7225, X, .0190, .0175, BK)
    for y in (-.0372, .0372): button(s, y, .6830, X, .0240, .0088, BK, .0056, 'sheet_h')
    s.to('dash', smooth=True)
    s = Soup(); pane(s, -.1040, .1040, .5850, .6545, X, .0030, TD, .005, .0016); pane(s, -.0960, .0300, .5930, .6470, X, .0062, TR, .004, .0018); pane(s, -.0540, -.0120, .6360, .6415, X, .0080, TD, .002, .0008, k=2)      # ash tray, and the lighter next to it
    c = V((X(.62)+.003, .0640, .620)); n = V((1, 0, 0)); s.tube([c, c+n*.0045, c+n*.0060], [.0165, .0165, .0150], 28, CH); s.tube([c+n*.0050, c+n*.0090, c+n*.0100], [.0135, .0130, .0110], 28, BK); s.box((c.x+.0100, c.y-.0050, c.z-.0010), (c.x+.0106, c.y+.0050, c.z+.0010), lit); s.to('dash', smooth=True)
    # ---- left and right end, passenger's side
    s = Soup()
    for sd in (-1, 1): X5 = lambda z: V(at(.645, 5)).x+.0070+(z-.885)*(.10 if z < .885 else -.35); y0, y1 = sorted((sd*.598, sd*.700)); vent(s, y0, y1, .858, .908, X5, 0., .0095); y0, y1 = y0-.002, y1+.002; pane(s, y0, y1, .856, .910, lambda z: X5(z)-.0100, .0002, TD, .010, .0001)
    s.to('dash', smooth=True); s = Soup(); xg = lambda z: lerp(.975, 1.000, (z-.66)/.14)+.0025
    pane(s, .215, .625, .632, .782, lambda z: xg(z)-.0010, .0020, TD, .014, .0010); pane(s, .2185, .6215, .6355, .7785, xg, .0080, TR, .012, .0050, k=6)                 # glove box in its gap
    pane(s, .376, .464, .748, .771, xg, .0100, TD, .004, .0020); pane(s, .384, .456, .7520, .7600, xg, .0125, BK, .003, .0015); s.tube([V((xg(.759)+.0100, .420, .7655)), V((xg(.759)+.0118, .420, .7655))], .0036, 16, CH)
    s.to('dash', smooth=True)
    s = Soup(); line = lambda y, q: V(at(y, q))+V((.0012, 0, .0012)); q0, q1 = 2.6, 4.6                                                 # the airbag's door in the pad: only its gap shows
    loop = [line(y, q0) for y in frange(.235, .605, 10)]+[line(.612, q) for q in frange(q0+.12, q1-.12, 8)]+[line(y, q1) for y in frange(.605, .235, 10)]+[line(.228, q) for q in frange(q1-.12, q0+.12, 8)]; s.tube(loop+loop[:2], .0014, 5, 'dial', cap=False)
    s.to('dash')
    # ---- on top: where the air for the windshield comes out, and two loudspeakers
    s = Soup()
    for y0, y1 in ((-.50, -.075), (.075, .50)):
        for i in range(26): a, b = lerp(y0, y1, i/26), lerp(y0, y1, (i+.62)/26); p = [V(at(a, .75)), V(at(b, .75)), V(at(b, 1.15)), V(at(a, 1.15))]; s.add([q+V((0, 0, .0010)) for q in p], [(0,1,2,3)], 'dial')
    for y in (-.590, .590):
        for i in range(-4, 5):
            for j in range(-4, 5):
                if i*i+j*j < 18: q = V(at(y+i*.0095, 1.55+j*.055)); s.add([q+V((math.cos(t)*.0030, math.sin(t)*.0030, .0012)) for t in (math.pi/3*k for k in range(6))], [tuple(range(6))], 'dial')
    s.to('dash', face_dir=(0,0,1))
    # ---- under the wheel: the pad for the knees, switches for lamps and mirrors, the lever that opens the hood
    s = Soup(); xk = lambda z: V(at(YD, 8+(.735-z)/.075)).x+.0015 if z < .735 else V(at(YD, 7+(.80-z)/.065)).x+.0015
    pane(s, -.560, -.170, .612, .775, xk, .0060, TR, .018, .0045, k=6); [s.tube([V((xk(z)+.0055, y, z)), V((xk(z)+.0072, y, z))], .0050, 12, TD) for y in (-.545, -.185) for z in (.628, .759)]
    xs = lambda z: V(at(-.635, 7)).x+.0020+(z-.80)*.30; pane(s, -.692, -.590, .775, .838, xs, .0040, TD, .005, .0016); [button(s, -.671+i*.0300, .8135, xs, .0250, .0330, BK, .0085) for i in range(3)]; 
    pane(s, -.690, -.610, .640, .676, lambda z: V(at(-.65, 9)).x+.004, .0100, BK, .005, .0025); s.to('dash', smooth=True)
    if K.KIND == 'leather':                  # real wood
        s = Soup(); X = lambda z: SK(z)+.0035
        for y0, y1, z0, z1 in ((-.128, -.1145, .580, .925), (.1145, .128, .580, .925), (-.128, .128, .7625, .7745), (-.128, .128, .851, .8615), (-.128, .128, .657, .6715)): grid(s, [[(X(z), y, z) for z in frange(z0, z1, 4)] for y in (y0, y1)], K.WD)
        grid(s, [[(V(K.dash_p(y, 7)).x+.004+(.0045 if 0 < k < 3 else 0), y, lerp(.796, .832, k/3)) for k in range(4)] for y in frange(.165, .690, 14)], K.WD); s.to('dash', solid=.004, face_dir=(1,0,0), smooth=True)
