"""The truck, part by part: an original late-80s style American pickup. Low poly, clean edges, one small palette.

    parts = build()      ->  {mesh name: [Blender objects]}
Parts at the front are modelled where they sit; parts named in TAIL are modelled relative to the tail of the frame
(x = 0 there), because that is what moves when the frame gets longer.  Run by export.py.
"""
import bpy, bmesh, math, sys
from mathutils import Vector as V, Matrix
from dims import *
import interior

XF, XH, XC, BELT, RT, AR = -.76, .55, 1.87, 1.15, 1.74, .46
MATS = dict(belt=(.03,.03,.033), paint_main=(.33,.025,.02), paint_lower=(.62,.55,.42), chrome=(.75,.76,.78), black_trim=(.018,.018,.02), steel=(.22,.22,.23), frame_black=(.03,.03,.032),
            rubber=(.014,.014,.015), lamp_clear=(.8,.82,.85), lamp_red=(.5,.01,.01), lamp_amber=(.8,.25,.01), interior=(.16,.085,.06), cast_metal=(.38,.38,.39),
            wheel_paint=(.62,.62,.6), wood=(.33,.19,.09), engine_red=(.42,.05,.03), yellow=(.78,.50,.03), glass=(.04,.06,.065))
PA, PB, CH, BK, ST, FR, RB, LM, RD, AM, IN, AL, WH, WD, ER, YE = PALETTE
GL = 'glass'
TAIL = set()
parts = {}

def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.diffuse_color = (*MATS[n], .35 if n == GL else 1)
    try: m.use_nodes = True
    except Exception: pass
    b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if b: b.inputs['Base Color'].default_value = (*MATS[n], 1); b.inputs['Roughness'].default_value = .45; b.inputs['Alpha'].default_value = .35 if n == GL else 1
    return m

def lerp(a, b, t): return a+(b-a)*t
def pw(x, p):
    for (a, b), (c, d) in zip(p, p[1:]):
        if x <= c: return lerp(b, d, max(0, (x-a)/(c-a)))
    return p[-1][1]
def frange(a, b, n): return [lerp(a, b, i/n) for i in range(n+1)]

class Soup:
    """A pile of simple shapes that becomes one object of a part"""
    def __init__(s): s.v = []; s.f = []; s.m = []
    def add(s, v, f, m=PA):
        n = len(s.v); s.v += [V(x) for x in v]; s.f += [tuple(i+n for i in q) for q in f]; s.m += [m]*len(f); return s
    def box(s, a, b, m=PA):
        (x0, x1), (y0, y1), (z0, z1) = (sorted(q) for q in zip(a, b))
        return s.add([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m)
    def beam(s, p, q, w, h, up=(0,0,1), m=PA):
        p, q = V(p), V(q); d = (q-p).normalized(); u = V(up); a = d.cross(u).normalized()*w/2; b = a.cross(d).normalized()*h/2
        return s.add([p-a-b,p+a-b,p+a+b,p-a+b,q-a-b,q+a-b,q+a+b,q-a+b], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m)
    def tube(s, pts, r, n=8, m=PA, cap=True):
        pts = [V(p) for p in pts]; v = []; f = []
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); a = d.orthogonal().normalized() if i == 0 else (a-d*a.dot(d)).normalized(); c = d.cross(a)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            v += [p+(a*math.cos(t)+c*math.sin(t))*rr for t in (2*math.pi*(k+.5)/n for k in range(n))]
        for i in range(len(pts)-1): f += [(i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k) for k in range(n)]
        if cap: f += [tuple(range(n))[::-1], tuple(range((len(pts)-1)*n, len(pts)*n))]
        return s.add(v, f, m)
    def prism(s, outline, y0, y1, m=PA):
        """(x, z) outline pulled along y"""
        n = len(outline); return s.add([(x, y0, z) for x, z in outline]+[(x, y1, z) for x, z in outline], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1)%n, (i+1)%n) for i in range(n)], m)
    def plate(s, outline, z0, z1, m=PA):
        """(x, y) outline pulled along z"""
        n = len(outline); return s.add([(x, y, z0) for x, y in outline]+[(x, y, z1) for x, y in outline], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1)%n, (i+1)%n) for i in range(n)], m)
    def to(s, part, solid=0, face_dir=None, smooth=False):
        names = sorted(set(s.m), key=lambda n: (n == GL, n)); me = bpy.data.meshes.new(part)
        me.from_pydata([tuple(v) for v in s.v], [], s.f)
        for n in names: me.materials.append(material(n))
        for p, m in zip(me.polygons, s.m): p.material_index = names.index(m)
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(b, dist=1e-5, edges=b.edges)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if face_dir is not None and sum((f.normal*f.calc_area() for f in b.faces), V()).dot(V(face_dir)) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        b.to_mesh(me); b.free()
        o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o)
        if solid: k = o.modifiers.new('Thickness', 'SOLIDIFY'); k.thickness = solid; k.offset = -1
        if smooth:
            for p in me.polygons: p.use_smooth = True
            me.set_sharp_from_angle(angle=math.radians(35))
        parts.setdefault(part, []).append(o); return o

# ---------------------------------------------------------------- body lines
SEC = [(.38,.92),(.47,.945),(.73,.97),(.95,.985),(1.15,.94)]
def hw(x, z): return pw(z, SEC)-.03*max(0, (-x-.1)/.66)
hood_z = lambda x: pw(x, [(XF,1.07),(-.1,1.115),(XH,1.145),(XD,BELT),(9,BELT)])
F = [-1,-.93,-.6,.6,.93,1]; RISE = [0,.006,.025,.025,.006,0]
A0 = math.asin((.47-R)/AR)
def arcpts(cx, r=AR): return [(cx-r*math.cos(t), R+r*math.sin(t)) for t in frange(A0, math.pi-A0, 8)]
TUB = .545                                  # wheel housings inside a bed: bigger than the arch, the tyre comes up a long way when it's loaded
LINER = [(-.545,.47),(-.54,.64),(-.465,.705),(-.24,.80),(-.10,.905),(.14,.905),(.36,.80),(.50,.66),(.545,.47)]      # and behind the front fenders, room to steer
def lower(cx, r=AR):
    P = arcpts(cx, r); P[0] = (P[0][0], .47); P[-1] = (P[-1][0], .47); return lambda x: .47 if x <= P[0][0] or x >= P[-1][0] else pw(x, P)
def crossings(cx, z, r=AR):
    P = arcpts(cx, r); return [a+(c-a)*(z-b)/(d-b) for (a, b), (c, d) in zip(P, P[1:]) if (b-z)*(d-z) < 0]
def side(X, lo, hi, sd, s, wide=0):
    for a, b in zip(X, X[1:]):
        for z0, z1 in ((.47,.73),(.73,.95),(.95,None)):
            def q(x, z): z = hi(x) if z is None else z; z = min(max(z, lo(x)), hi(x)); return (x, sd*(hw(wide or x, z)), z)
            U = []
            for p in (q(a,z0), q(b,z0), q(b,z1), q(a,z1)):
                if not any((V(p)-V(u)).length < 1e-5 for u in U): U.append(p)
            if len(U) > 2: s.add(U, [tuple(range(len(U)))], PB if z1 == .73 else PA)
def colsx(a, b, cx, extra=(), r=AR):
    X = {a, b, *extra}
    if cx is not None: X |= {p[0] for p in arcpts(cx, r)} | set(crossings(cx, .73, r))
    out = []
    for x in sorted(X):
        if a <= x <= b and (not out or x-out[-1] > 1e-4): out.append(x)
    return out
def tub(s, cx, sd, yi, m, wide=0, P=None):
    in_ = .022 if P else 0; P = P or arcpts(cx); n = len(P)                   # a housing bigger than the arch ends behind the sheet metal
    s.add([(x, sd*(hw(wide or x, max(z,.47))-in_), z) for x, z in P]+[(x, sd*yi, z) for x, z in P], [(i,i+1,n+i+1,n+i) for i in range(n-1)]+[tuple(range(n,2*n))], m)
def row(x, z, k=1): return [(x, f*hw(x, z), z+r*k) for f, r in zip(F, RISE)]
def strip(s, A, B, m=PA): n = len(A); s.add(A+B, [(i,i+1,n+i+1,n+i) for i in range(n-1)], m)
SIDES = ((-1,'L'),(1,'R'))
# raised letters, drawn as strokes: a cell is 1 high, .62 wide
GLYPH = {'C': [(.70,.70),(.70,.84),(.54,1),(.16,1),(0,.84),(0,.16),(.16,0),(.54,0),(.70,.16),(.70,.30)], 'U': [(0,1),(0,.16),(.14,0),(.46,0),(.60,.16),(.60,1)], '1': [(.08,.78),(.30,1),(.30,0)],
         '5': [(.58,1),(.03,1),(.03,.56),(.44,.56),(.58,.42),(.58,.14),(.44,0),(.0,0)], '0': [(.14,0),(0,.16),(0,.84),(.14,1),(.46,1),(.60,.84),(.60,.16),(.46,0),(.14,0)]}
def letters(s, text, at, u, n, h, stroke, depth, m=CH, gap=.30, v=(0,0,1)):
    """text centred on `at`, reading along u, standing out along n"""
    u, n, v, at = V(u), V(n), V(v), V(at); w = [max(x for x, _ in GLYPH[c]) for c in text]; x0 = -(sum(w)+gap*(len(text)-1))/2; k = stroke/2
    for c, cw in zip(text, w):
        P = [V((x, y)) for x, y in GLYPH[c]]; shut = P[0] == P[-1]; P = P[:-1] if shut else P; N = len(P); L, R_ = [], []
        for i, p in enumerate(P):
            a = (p-P[i-1]).normalized() if i or shut else None; b = (P[(i+1) % N]-p).normalized() if i < N-1 or shut else None; a = a or b; b = b or a
            q = V((-(a+b).y, (a+b).x)).normalized(); q = q*(k/max(.35, q.dot(V((-a.y, a.x))))); L.append(p+q); R_.append(p-q)
        def w3(p, d): return at+u*((x0+p.x)*h)+v*((p.y-.5)*h)+n*d
        for i in range(N if shut else N-1):
            j = (i+1) % N; A = [w3(q, d) for d in (-.004, depth) for q in (L[i], L[j], R_[j], R_[i])]
            s.add(A, [(4,5,6,7),(0,1,5,4),(2,3,7,6)]+([] if shut or i else [(3,0,4,7)])+([] if shut or i < N-2 else [(1,2,6,5)]), m)
        x0 += cw+gap
    return s
def quad(s, a, b, c, d, m): s.add([a,b,c,d], [(0,1,2,3)], m)

# ---------------------------------------------------------------- front sheet metal
def front():
    for sd, sn in SIDES:
        p = 'fender_'+sn
        f = Soup(); side(colsx(XF, XD, 0, (-.1, XH)), lower(0), hood_z, sd, f); f.to(p, solid=.012, face_dir=(0,sd,0))
        f = Soup(); tub(f, 0, sd, .58, BK, P=LINER); f.to(p, solid=.006)
        f = Soup(); f.box((-.66, sd*.945-.012, .80), (-.54, sd*.945+.02, .85), AM); f.box((-.70, sd*.86, 1.0), (.60, sd*.885, 1.03), BK); f.to(p)
        f = Soup(); letters(f, 'U1500', (.545, sd*(hw(.545,.90)+.001), .902), (-sd,0,0), (0,sd,0), .060, .185, .006, gap=.36); f.to(p)
        for x0, x1, z0, z1, a0, a1, m in ((XF-.015,XF+.03,.865,1.03,.56,.86,LM), (XF-.015,XF+.03,.775,.845,.56,.86,AM)):
            f = Soup(); f.box((x0, sd*a0, z0), (x1, sd*a1, z1), m); f.to('nose')
            f = Soup(); f.box((x0, sd*a0, z0), (x1, sd*a1, z1), WH if m == AM else m); f.to('nose_x')
        noses(sd)
    h = Soup()
    for a, b in ((XF,-.1),(-.1,XH)): strip(h, row(a, hood_z(a)), row(b, hood_z(b)))
    h.to('hood', solid=.018, face_dir=(0,0,1)); h = Soup(); in_ = lambda x: [(x, f*.80, hood_z(x)+r-.030) for f, r in zip((-1,-.93,-.6,.6,.93,1), RISE)]; strip(h, in_(XF+.10), in_(XH-.10), BK); h.to('hood', solid=.008, face_dir=(0,0,-1))      # and the pad under it
    s = Soup()
    for a, b, m in ((.47,.73,PB),(.73,.95,PA)): strip(s, row(XF,a,0), row(XF,b,0), m)
    strip(s, row(XF,.95,0), row(XF,hood_z(XF))); [s.to(p, solid=.01, face_dir=(-1,0,0)) for p in NOSES]
    grille('nose', CH, 5); grille('nose_x', CH, 9, frame=True); grille('nose_s', BK, 5, back=RB); grille('nose_r', CH, 3, frame=True); grille('nose_q', CH, 12, up=True)
NOSES = ('nose', 'nose_x', 'nose_s', 'nose_r', 'nose_q')
def noses(sd):
    """Other headlights for the same hole: blackout, one round lamp, two small round ones side by side. sd = side"""
    y0, y1 = sd*.56, sd*.86; x0, x1 = XF-.015, XF+.03; yc = sd*.71
    def ring(p, y, z, r, rim, lens, wide=.012):
        s = Soup(); s.tube([(x0+.004, y, z), (x0-.018, y, z)], r+wide, 20, rim); s.tube([(x0-.016, y, z), (x0-.024, y, z), (x0-.031, y, z)], [r, r*.86, r*.45], 20, lens); s.to(p)
    s = Soup(); s.box((x0+.006, y0, .775), (x1, y1, 1.03), BK); s.box((x0-.004, sd*.585, .885), (x0+.01, sd*.835, 1.010), LM); s.box((x0-.007, sd*.575, .940), (x0-.002, sd*.845, .952), BK)
    s.box((x0, sd*.585, .795), (x0+.01, sd*.835, .830), AM); s.to('nose_s')
    s = Soup(); s.box((x0+.004, y0, .775), (x1, y1, 1.03), PA); s.box((x0-.004, sd*.60, .782), (x0+.01, sd*.82, .812), AM); s.to('nose_r'); ring('nose_r', yc, .925, .088, CH, LM, .014)
    s = Soup(); s.box((x0+.004, y0, .775), (x1, y1, 1.03), BK); s.box((x0-.004, sd*.575, .785), (x0+.01, sd*.845, .840), AM); s.to('nose_q'); [ring('nose_q', sd*y, .937, .060, CH, LM) for y in (.640, .782)]
def grille(p, bar, n, back=BK, frame=False, up=False):
    s = Soup(); s.box((XF-.012,-.53,.775), (XF+.03,.53,1.03), back)
    if up: [s.box((XF-.026,y-.008,.79), (XF-.012,y+.008,1.015), bar) for y in frange(-.505, .505, 2*n)]
    else:
        h = .226/n; [s.box((XF-.026,-.53,z), (XF-.012,.53,z+h*.44), bar) for z in ((.80,.845,.8905,.936,.981) if n == 5 else [.796+i*h for i in range(n)])]
        s.box((XF-.030,-.014,.775), (XF-.012,.014,1.03), bar)
    if frame: [s.box((XF-.032,-.545,z), (XF-.010,.545,z+.014), bar) for z in (.770, 1.021)]; [s.box((XF-.032,y-.008,.775), (XF-.010,y+.008,1.03), bar) for y in (-.538, .538)]
    s.box((XF-.038,-.075,.822), (XF-.012,.075,.984), BK); letters(s, 'C', (XF-.038,0,.903), (0,-1,0), (-1,0,0), .118, .21, .012)
    for sd in (-1, 1): s.box((-.66,sd*.50,.52), (-.61,sd*.54,1.04), BK)          # radiator support
    s.box((-.66,-.54,1.02), (-.61,.54,1.05), BK); s.box((-.66,-.54,.50), (-.61,.54,.53), BK); s.to(p)

def bumper(part, x, d, z0, z1):
    P = [(x-d*.16,-.985),(x-d*.02,-.975),(x+d*.035,-.80),(x+d*.035,.80),(x-d*.02,.975),(x-d*.16,.985)]; sec = [(0,z0),(.03*d,z0+.04),(.03*d,z1-.04),(0,z1)]
    s = Soup(); s.add([(a+e,y,z) for a, y in P for e, z in sec], [(4*i+j,4*i+4+j,4*i+5+j,4*i+1+j) for i in range(5) for j in range(3)], CH)
    for z in (z0, z1): s.add([(p[0],p[1],z) for p in P]+[(x-d*.17,-.96,z),(x-d*.17,.96,z)], [(0,1,2,3,4,5,7,6)], CH)
    for y in (-.40,.40): s.beam((x-d*.16,y,(z0+z1)/2), (x,y,(z0+z1)/2), .06, .10, m=FR)
    s.to(part)

# ---------------------------------------------------------------- cabs: one set of lines, three lengths
yS = lambda z: lerp(.94,.76,(z-BELT)/(RT-BELT))
xA = lambda z: lerp(XD,1.17,(z-BELT)/(RT-BELT))
def cab(name, k, wagon=None):
    """wagon = frame number: one closed body from the firewall to the tail, no bed behind it"""
    XB = XBK(k) if wagon is None else XR(wagon); part = 'cab_'+name; c = Soup(); g = Soup(); four = name in ('crew','suv4','suvx'); W = None if wagon is None else AX(wagon)
    xBk = lambda z: lerp(XB, XB-(.13 if wagon is None else .17), (z-BELT)/(RT-BELT))
    corner = XBK(2)-.26 if four else XB-.26                                                                # last vertical seam before the back corner
    Z = [BELT,1.18,1.69,1.715,RT]
    for sd, sn in SIDES:
        for u0, u1 in ([(XD,XB)] if wagon is None else [(XD,arcpts(W)[0][0]),(arcpts(W)[-1][0],XB)]):                              # rocker
            c.add([(u0,sd*hw(1,.38),.38),(u1,sd*hw(1,.38),.38),(u1,sd*hw(1,.47),.47),(u0,sd*hw(1,.47),.47)], [(0,1,2,3)], PB)
            c.add([(u0,sd*hw(1,.38),.38),(u1,sd*hw(1,.38),.38),(u1,sd*.80,.38),(u0,sd*.80,.38)], [(0,1,2,3)], PB)
        body0 = corner if four else XC
        if wagon is None: side([body0, XB], lambda x: .47, lambda x: BELT, sd, c)
        else: side(colsx(body0, XB, W), lower(W), lambda x: BELT, sd, c); t = Soup(); tub(t, W, sd, .58, BK, wide=1); t.to(part, solid=.008)
        L = [xA, lambda z: xA(z)+.065, lambda z: xA(z)+.115, lambda z: 1.82, lambda z: XC]
        if name == 'single': own = [(3+1, xBk)]
        door = Soup(); dg = Soup()
        side([XD, XC], lambda x: .47, lambda x: BELT, sd, door)
        def cell(t, a, b, j, m): z0, z1 = Z[j], Z[j+1]; t.add([(a(z0),sd*yS(z0),z0),(b(z0),sd*yS(z0),z0),(b(z1),sd*yS(z1),z1),(a(z1),sd*yS(z1),z1)], [(0,1,2,3)], m)
        for j in range(4):
            cell(c, L[0], L[1], j, PA)
            for i in (1,2,3):
                if j == 3: cell(c, L[i], L[i+1], j, PA)
                elif i == 2 and j == 1: cell(dg, L[i], L[i+1], j, GL)
                else: cell(door, L[i], L[i+1], j, BK if j == 0 else PA)
        hang(door, dg, 'door_F'+sn, sd, XD, XC, .86)
        if four:
            rd = Soup(); rg = Soup(); side([XC, corner], lambda x: .47, lambda x: BELT, sd, rd)
            Q = [lambda z: XC, lambda z: XC+.05, lambda z: corner-.05, lambda z: corner]
            for j in range(4):
                for i in range(3):
                    if j == 3: cell(c, Q[i], Q[i+1], j, PA)
                    elif i == 1 and j == 1: cell(rg, Q[i], Q[i+1], j, GL)
                    else: cell(rd, Q[i], Q[i+1], j, BK if j == 0 else PA)
                if wagon is None: cell(c, Q[3], xBk, j, PA)
            hang(rd, rg, 'door_R'+sn, sd, XC, corner, None)
        if wagon is not None:                                                     # long windows down the sides, one or two of them
            q0 = corner if four else XC; m = [q0+.05]+([lerp(q0+.05, XB-.36, .5)-.025, lerp(q0+.05, XB-.36, .5)+.025] if XB-q0 > 1.9 else [])+[XB-.36]
            Q = [lambda z, q0=q0: q0]+[lambda z, x=x: x-(.05*(z-BELT)/(RT-BELT) if x == m[-1] else 0) for x in m]+[xBk]
            for j in range(4):
                for i in range(len(Q)-1): w = i % 2 == 1 and j == 1; cell(g if w else c, Q[i], Q[i+1], j, GL if w else PA)
        elif four: pass
        elif name == 'ext':
            Q = [lambda z: XC, lambda z: XC+.07, lambda z: corner, xBk]
            for j in range(4):
                for i in range(3): cell(g if i == 1 and j == 1 else c, Q[i], Q[i+1], j, GL if i == 1 and j == 1 else PA)
        else:
            for j in range(4): cell(c, L[4], xBk, j, PA)
    W0 = row(XD, BELT); W1 = [(1.17,f*.76,RT) for f in F]; Wm = [tuple(V(a).lerp(V(b),.93)) for a, b in zip(W0, W1)]
    for i in range(5): t = c if i in (0,4) else g; t.add([W0[i],W0[i+1],Wm[i+1],Wm[i]], [(0,1,2,3)], PA if t is c else GL)
    strip(c, Wm, W1)
    RR = [0,.035,.05,.05,.035,0]; rr = lambda x, q: [(x,f*.76,RT+r*q) for f, r in zip(F,RR)]
    e = XB-.13
    for a, b in zip([(1.17,0),(1.25,1),(e-.07,1)], [(1.25,1),(e-.07,1),(e,0)]): strip(c, rr(*a), rr(*b))
    RF = [-1,-.86,.86,1]; Zb = [BELT,1.22,1.68,RT]
    if wagon is not None: interior.suv_back(sys.modules[__name__], c, XB); interior.suv_jamb(sys.modules[__name__], part, XB)      # a closed body has a hatch, see interior.py
    for j in range(3) if wagon is None else ():
        for i in range(3):
            z0, z1 = Zb[j], Zb[j+1]; w = i == 1 and j == 1
            quad(g if w else c, (xBk(z0),RF[i]*yS(z0),z0), (xBk(z0),RF[i+1]*yS(z0),z0), (xBk(z1),RF[i+1]*yS(z1),z1), (xBk(z1),RF[i]*yS(z1),z1), GL if w else PA)
    zs = [.38,.47,.73,.95,BELT]
    for a, b in zip(zs, zs[1:]) if wagon is None else (): quad(c, (XB,-hw(1,a),a), (XB,hw(1,a),a), (XB,hw(1,b),b), (XB,-hw(1,b),b), PB if b <= .73 else PA)
    c.to(part, solid=.018); g.to(part)
    s = Soup(); s.box((.68,-.90,.45), (.70,.90,1.12), BK); s.box((.70,-.90,.44), (XB-.02 if wagon is None else W-.62,.90,.47), BK)
    if wagon is not None:                                                         # the load floor climbs over the axle
        x = W-.62; s.box((x-.02,-.90,.44), (x,.90,.70), IN); s.box((x,-.58,.68), (XB-.03,.58,.70), IN)
        for sd in (-1, 1): s.box((x,sd*.58,.68), (W-.47,sd*.90,.70), IN); s.box((W-.47,sd*.568,.68), (W+.47,sd*.90,.94), IN); s.box((W+.47,sd*.58,.68), (XB-.03,sd*.90,.70), IN)
    s.prism([(.70,.47),(.70,.72),(1.0,.67),(1.35,.56),(1.62,.47)], -.18, .18, BK)      # tunnel over the transmission
    for x in ((.86, 1.55, XB-.14) if wagon is None else (.86, 1.55, 2.13)):
        for y in (-.44,.44): s.box((x-.05,y-.05,.435), (x+.05,y+.05,.445), RB)
    s.to(part)
    front_seat_area(part)
    if wagon is not None: wagon_tail(part, XB, name)
def front_seat_area(part):
    """Cowl and dash, the same in every cab. The steering wheel that turns is a prop of its own (tools/person/build_cockpit.py)"""
    h = Soup(); strip(h, row(XH,hood_z(XH)), row(XD,BELT), BK); h.to(part, solid=.012, face_dir=(0,0,1))
    s = Soup(); s.prism([(.72,.88),(.96,.88),(.93,1.10),(.735,1.160),(.72,1.155)], -.89, .89, IN); s.add([(.952,-.62,.94),(.952,-.20,.94),(.934,-.20,1.07),(.934,-.62,1.07)], [(0,1,2,3)], BK)
    s.to(part); j = Soup(); zs = [.385,.47,.73,.95,1.10,BELT-.006]           # the door jamb: from the firewall out to the fender, with a step for the seal. And the firewall up to the cowl
    for sd in (-1, 1):
        for a, b in zip(zs, zs[1:]):
            m = PB if b <= .73 else PA; P = lambda z: [(XD-.004, sd*(hw(1,z)-.010), z), (XD-.004, sd*(hw(1,z)-.034), z), (XD+.016, sd*(hw(1,z)-.040), z), (XD+.016, sd*.885, z)]; A, B = P(a), P(b); j.add(A+B, [(i,i+1,5+i,4+i) for i in range(3)], m)
            if a > .46: j.add([(.676, sd*.885, a), (.676, sd*(hw(.68,a)-.012), a), (.676, sd*(hw(.68,b)-.012), b), (.676, sd*.885, b)], [(0,1,2,3)], BK)
    for i in range(5): a, b = F[i], F[i+1]; j.add([(.690, a*.90, 1.10), (.690, b*.90, 1.10), (.690, b*(hw(.69,BELT)-.012), BELT+RISE[i+1]-.008), (.690, a*(hw(.69,BELT)-.012), BELT+RISE[i]-.008)], [(0,1,2,3)], BK)
    j.to(part)

def wagon_tail(part, x, name):
    s = Soup()
    for sd in (-1, 1):
        s.box((x-.02,sd*.825,.78), (x+.014,sd*.925,1.10), RD); s.box((x,sd*.837,.90), (x+.02,sd*.913,.96), LM)
        for q in (2.2, x-.35): s.box((q-.03,sd*.60,RT+.03), (q+.03,sd*.64,RT+.095), BK)                     # roof rack
        s.box((2.05,sd*.60,RT+.085), (x-.20,sd*.64,RT+.115), BK)
    for q in frange(2.25, x-.40, 2 if name == 'suv2' else 3): s.box((q-.025,-.62,RT+.09), (q+.025,.62,RT+.115), BK)
    s.to(part)

def hang(d, g, part, sd, x0, x1, mirror):
    if part in parts: return
    d.to(part, solid=.03, face_dir=(0,sd,0)); g.to(part, face_dir=(0,sd,0)); s = Soup()
    s.box((x1-.25,sd*.968-.014,1.02), (x1-.08,sd*.968+.014,1.055), CH)
    q = Soup(); q.box((x0+.04,sd*.885-.02,.52), (x1-.04,sd*.885+.02,1.12), IN); q.box((x0+.25,sd*.845-.025,.80), (x1-.25,sd*.845+.025,.85), IN); q.to(part if 'van' in part else part.replace('door_', 'panel_'))
    s.box((x0+.10,sd*.915-.006,.60), (x1-.10,sd*.915+.006,.64), ST); s.box((x0+.30,sd*.905-.012,.70), (x0+.55,sd*.905+.012,.96), ST)       # what the panel hides: a brace, the window winder
    s.box((x0+.38,sd*.866-.004,.91), (x0+.58,sd*.866+.004,.985), BK); s.box((x0+.42,sd*.856-.010,.932), (x0+.55,sd*.856+.010,.962), CH)      # the lever you open it with from inside (leverOf in rigit_panels.as)
    if mirror:
        m = Soup(); m.box((.86,sd*1.0,1.17), (.93,sd*1.2,1.34), CH); m.add([(.934,sd*1.015,1.185),(.934,sd*1.185,1.185),(.934,sd*1.185,1.325),(.934,sd*1.015,1.325)], [(0,1,2,3)], LM); m.beam((.895,sd*.91,1.19), (.895,sd*1.02,1.21), .03, .025, m=CH); m.to(part if 'van' in part else part.replace('door_F', 'mirror_'))
    s.to(part)

# ---------------------------------------------------------------- beds, measured from the tail
def taillights(s, y0=.825, y1=.925, z0=.78, z1=1.10):
    for sd in (-1, 1):
        s.box((-.02,sd*y0,z0), (.014,sd*y1,z1), RD); s.box((0,sd*(y0+.012),lerp(z0,z1,.38)), (.02,sd*(y1-.012),lerp(z0,z1,.56)), LM)
def pickup_bed(part, L):
    TAIL.add(part); a, W = -L, -1.08
    for sd, _ in SIDES:
        X = colsx(a, 0, W); lo = lower(W); b = Soup(); side(X, lo, lambda x: BELT, sd, b, wide=1)
        b.add([(a,sd*.94,BELT),(0,sd*.94,BELT),(0,sd*.80,BELT),(a,sd*.80,BELT)], [(0,1,2,3)])
        Xi = colsx(a, 0, W, crossings(W,.68,TUB), TUB); lt = lower(W, TUB); li = lambda x: max(.68, lt(x))
        b.add([(x,sd*.80,li(x)) for x in Xi]+[(x,sd*.80,BELT) for x in Xi], [(i,i+1,len(Xi)+i+1,len(Xi)+i) for i in range(len(Xi)-1)])
        for z0, z1, m in ((.47,.73,PB),(.73,.95,PA),(.95,BELT,PA)):
            for x in (0, a): quad(b, (x,sd*.80,z0), (x,sd*hw(1,z0),z0), (x,sd*hw(1,z1),z1), (x,sd*.80,z1), m)
        tub(b, W, sd, .58, PA, wide=1, P=arcpts(W, TUB)); b.to(part, solid=.008, face_dir=(0,sd,0))
    s = Soup(); taillights(s); s.to(part)
    s = Soup(); c0, c1 = crossings(W,.68,TUB)
    for p, q in ((a,c0),(c0,c1),(c1,0)): s.add([(p,-.58,.68),(q,-.58,.68),(q,.58,.68),(p,.58,.68)], [(0,1,2,3)])      # edge to edge with the strips beside the housings, so it is one sheet
    for sd in (-1, 1):
        for p, q in ((a,c0),(c1,0)): s.add([(p,sd*.58,.68),(q,sd*.58,.68),(q,sd*.80,.68),(p,sd*.80,.68)], [(0,1,2,3)])
    s.to(part, solid=.012, face_dir=(0,0,1)); s = Soup()
    for y in frange(-.48,.48,6): s.box((a+.05,y-.03,.68), (-.07,y+.03,.692))
    s.box((a,-.80,.47), (a+.035,.80,BELT)); s.box((-.05,-.80,.47), (0,.80,.68), PB)
    for x in (a+.12, -.25): s.box((x-.04,-.78,.60), (x+.04,.78,.669), FR)
    s.to(part)
def tailgate():
    TAIL.add('tailgate'); s = Soup(); s.box((-.05,-.80,.685), (0,.80,BELT)); s.box((0,-.66,.79), (.008,.66,1.05), PB); s.box((0,-.10,1.075), (.016,.10,1.12), CH); letters(s, 'C', (.008,0,.92), (0,1,0), (1,0,0), .150, .21, .012); s.to('tailgate')

DECK = .96
def deck_under(s, a, top):
    for sd in (-1, 1): s.beam((a+.03,sd*.44,top-.13), (-.02,sd*.44,top-.13), .07, .12, m=FR)
    for x in frange(a+.10, -.12, 5): s.box((x-.03,-.92,top-.10), (x+.03,.92,top-.05), FR)
    for x, z in ((a+.35, .37+.065), (-1.35, .665), (-.80, .665), (-.10,.595)):       # posts down to the frame rails
        for sd in (-1, 1): s.box((x-.05,sd*.405,z), (x+.05,sd*.475,top-.18), FR)
def rack(s, a, top, h=1.70):
    for y in (-.80,-.27,.27,.80): s.box((a,y-.03,top), (a+.05,y+.03,h), BK)
    for z in (top+.25, lerp(top,h,.65), h-.03): s.box((a+.005,-.83,z-.03), (a+.045,.83,z+.03), BK)
def flatbed():
    p = 'bed_flat'; TAIL.add(p); L = BL(1); a = -L; s = Soup(); deck_under(s, a, DECK)
    s.box((a,-.98,DECK-.05), (0,.98,DECK-.015), BK)
    for i in range(11): y = -.93+i*.169; s.box((a+.05,y,DECK-.015), (-.05,y+.155,DECK), WD)
    for sd in (-1, 1):
        s.box((a,sd*.95,DECK-.10), (0,sd*1.0,DECK+.012), PA)
        for x in frange(a+.25,-.25,4): s.box((x-.035,sd*1.0,DECK-.085), (x+.035,sd*1.035,DECK-.005), FR)
        s.box((-.40,sd*.62,.36), (-.385,sd*.94,DECK-.10), RB)                         # mud flap
    s.box((a,-.98,DECK-.10), (a+.05,.98,DECK+.012), PA); s.box((-.05,-.98,DECK-.10), (0,.98,DECK+.012), PA)
    for sd in (-1, 1): s.box((-.02,sd*.62,DECK-.088), (.012,sd*.90,DECK-.012), RD); s.box((-.02,sd*.54,DECK-.088), (.012,sd*.61,DECK-.012), LM)
    rack(s, a, DECK); s.to(p)
def utility_sides(s, a, top, h):
    """Tool boxes down both sides with a wheel arch under them"""
    W = -1.08; P = arcpts(W)
    for sd in (-1, 1):
        o = [(a,.60),(P[0][0],.60)]+[(x,z) for x, z in P if z > .60]+[(P[-1][0],.60),(0,.60),(0,h),(a,h)]
        s.prism(o, sd*.64, sd*.985, PA)
        s.box((a+.06,sd*.985,.66), (P[0][0]-.10,sd*1.0,h-.06), PB); s.box((P[-1][0]+.10,sd*.985,.66), (-.06,sd*1.0,h-.06), PB)
        s.box((W-.40,sd*.985,h-.20), (W+.40,sd*1.0,h-.06), PB)
        for x in ((a+.06+P[0][0]-.10)/2, (P[-1][0]+.04)/2, W): s.box((x-.05,sd*1.0,h-.14), (x+.05,sd*1.012,h-.11), CH)
def towbed():
    p = 'bed_tow'; TAIL.add(p); L = BL(1); a = -L; s = Soup(); h = 1.22; deck_under(s, a, DECK-.03)
    s.box((a,-.66,DECK-.07), (0,.66,DECK-.03), ST); utility_sides(s, a, DECK, h); s.box((a,-.985,.60), (a+.04,.985,h), PA); s.box((-.04,-.66,.60), (0,.66,DECK-.03), PA)
    for sd in (-1, 1): s.box((-.01,sd*.72,.86), (.014,sd*.94,1.00), RD); s.box((-.01,sd*.72,1.02), (.014,sd*.94,1.07), AM)
    # mast, boom, winch
    for sd in (-1, 1):
        s.beam((-1.62,sd*.40,DECK-.03), (-1.02,sd*.17,2.02), .09, .09, m=YE); s.beam((-.55,sd*.40,DECK-.03), (-1.02,sd*.17,2.02), .07, .07, m=YE)
        s.beam((-1.80,sd*.22,1.10), (.42,sd*.10,2.18), .06, .13, m=YE)
    s.box((-1.07,-.20,1.94), (-.97,.20,2.05), YE); s.beam((-1.10,0,1.44), (-1.02,0,1.48), .30, .06, m=YE)
    s.tube([(.40,-.12,2.17),(.40,.12,2.17)], .085, 8, FR); s.tube([(-1.55,-.24,1.16),(-1.55,.24,1.16)], .11, 8, ST); s.tube([(-1.55,-.27,1.16),(-1.55,-.24,1.16)], .16, 8, FR); s.tube([(-1.55,.24,1.16),(-1.55,.27,1.16)], .16, 8, FR)
    s.box((-1.68,-.32,DECK-.03), (-1.42,.32,1.05), FR); s.tube([(-1.55,0,1.27),(-1.02,0,2.08),(.40,0,2.255)], .010, 4, ST)
    s.box((-1.12,-.62,2.05), (-.94,.62,2.09), BK)                                      # light bar
    for sd in (-1, 1): s.box((-1.11,sd*.22,2.09), (-.95,sd*.60,2.17), AM)
    s.beam((-1.02,-.15,2.03), (-1.02,-.60,2.05), .05, .04, m=BK); s.beam((-1.02,.15,2.03), (-1.02,.60,2.05), .05, .04, m=BK)
    s.to(p)
def tow_bar():
    """The lifting bar under the boom: an A-frame hinged to the frame's end, hung from the winch cable"""
    p = 'tow_bar'; TAIL.add(p); s = Soup()
    for sd in (-1, 1): s.beam((.06,sd*.40,.42), (1.10,sd*.05,.385), .07, .07, m=YE); s.box((.02,sd*.36,.37), (.12,sd*.44,.47), FR)
    s.beam((.55,-.24,.40), (.55,.24,.40), .05, .05, m=YE); s.box((1.06,-.07,.34), (1.20,.07,.42), FR); s.tube([(1.15,0,.40),(1.15,0,.47)], .03, 8, ST)
    s.tube([(.40,0,2.17),(1.12,0,.42)], .011, 4, ST); s.tube([(1.12,0,.42),(1.12,0,.56)], .025, 6, RD); s.to(p)
def trailer():
    """Gooseneck flatbed trailer, measured from its kingpin"""
    s = Soup(); D = 1.0
    for sd in (-1, 1):
        s.beam((2.40,sd*.45,.74), (8.42,sd*.45,.74), .09, .18, m=BK); s.beam((-.22,sd*.24,1.47), (2.10,sd*.45,1.47), .09, .20, m=BK); s.beam((2.10,sd*.45,1.56), (2.44,sd*.45,.68), .09, .22, up=(1,0,0), m=BK)
        s.box((2.38,sd*1.06,D-.12), (8.42,sd*1.12,D+.012), PA)
        for x in frange(2.44, 8.36, 6): s.box((x-.03,sd*1.05,D), (x+.03,sd*1.11,D+.38), BK)
        for z in (D+.17, D+.35): s.box((2.42,sd*1.07,z-.045), (8.38,sd*1.10,z+.045), WD)
        s.box((8.42,sd*.70,D-.105), (8.45,sd*1.04,D-.02), RD); s.box((8.42,sd*.60,D-.105), (8.45,sd*.69,D-.02), LM)
        for x in (2.7, 5.2, 8.1): s.box((x-.05,sd*1.12,D-.08), (x+.05,sd*1.135,D-.04), AM)
        s.box((7.72,sd*.72,.34), (7.735,sd*1.10,D-.12), RB)
    for x in frange(2.46, 8.36, 8): s.box((x-.035,-1.06,D-.10), (x+.035,1.06,D-.04), BK)
    for i in range(13): y = -1.05+i*.1625; s.box((2.44,y,D-.03), (8.38,y+.15,D), WD)
    s.box((2.38,-1.12,D-.12), (2.44,1.12,D+.50), PA); s.box((8.38,-1.12,D-.12), (8.42,1.12,D+.012), PA)
    s.box((-.26,-.30,1.37), (-.14,.30,1.57), BK); s.box((-.20,-.28,1.30), (.24,.28,1.37), ST); s.tube([(0,0,1.31),(0,0,1.17)], .045, 10, ST); s.box((1.0,-.30,1.42), (1.1,.30,1.52), BK)
    for x in (6.20,7.12):
        s.tube([(x,-1.0,R),(x,1.0,R)], .05, 8, FR)
        for sd in (-1, 1): s.beam((x-.42,sd*.45,.60), (x,sd*.62,.45), .06, .08, m=FR); s.tube([(x,sd*.79,R),(x,sd*.83,R)], .14, 12, ST)
    s.to('trailer')
    for sd, sn in SIDES: s = Soup(); s.beam((2.40,sd*.62,.68), (2.40,sd*.62,.06), .08, .08, up=(1,0,0), m=BK); s.box((2.30,sd*.52,.0), (2.50,sd*.72,.05), ST); s.to('trailer_leg_'+sn)
FW_X, FW_Z = -1.12, 1.16                                                                # fifth wheel plate, from the tail
def fifthbed():
    p = 'bed_fifth'; TAIL.add(p); L = BL(1); a = -L; s = Soup(); deck_under(s, a, DECK)
    s.plate([(a,-.98),(-.22,-.98),(0,-.72),(0,.72),(-.22,.98),(a,.98)], DECK-.05, DECK, ST)
    s.plate([(a,-1.0),(-.225,-1.0),(.01,-.735),(.01,-.70),(-.235,-.965),(a,-.965)], DECK-.10, DECK+.012, PA); s.plate([(a,1.0),(-.225,1.0),(.01,.735),(.01,.70),(-.235,.965),(a,.965)], DECK-.10, DECK+.012, PA)
    s.box((-.03,-.72,DECK-.10), (.01,.72,DECK+.012), PA); s.box((a,-.98,DECK-.10), (a+.05,.98,DECK+.012), PA)
    for sd in (-1, 1):
        s.box((a+.05,sd*.50,DECK), (a+.42,sd*.97,DECK+.30), PA); s.box((a+.42,sd*.55,DECK+.05), (a+.428,sd*.92,DECK+.25), PB)
        s.box((-.01,sd*.42,DECK-.088), (.022,sd*.68,DECK-.012), RD); s.box((-.40,sd*.62,.36), (-.385,sd*.94,DECK-.10), RB)
    rack(s, a, DECK, 1.72)
    # plate: a flat octagon with a V throat at the back, on a stand; its own mesh, it sits lower behind a lifted cab
    s.to(p); p = 'fifth_plate'; TAIL.add(p); s = Soup()
    z = FW_Z; x = FW_X
    s.plate([(x-.36,-.22),(x-.22,-.42),(x+.16,-.42),(x+.40,-.26),(x+.40,-.17),(x+.10,-.045),(x-.02,-.045),(x-.05,0),(x-.05,0.0001),(x-.02,.045),(x+.10,.045),(x+.40,.17),(x+.40,.26),(x+.16,.42),(x-.22,.42),(x-.36,.22)], z-.05, z, BK)
    for sd in (-1, 1): s.prism([(x-.26,DECK),(x+.26,DECK),(x+.09,z-.05),(x-.09,z-.05)], sd*.32, sd*.38, FR)
    s.to(p)

# ---------------------------------------------------------------- ladder frames
def frame(n):
    s = Soup(); e = XR(n); P = rail(n)
    for sd in (-1, 1):
        for (a, z), (b, q) in zip(P, P[1:]): s.beam((a-.004,sd*RAIL_Y,z), (b+.004,sd*RAIL_Y,q), .07, .13, m=FR)
    X = [-.66, 1.12, 1.95, e-1.80+.02, e-1.47, e-.62, e-.02]
    if n >= 3: X.insert(3, 2.62)
    if n == 0: X.remove(1.95)
    for x in X: z = rail_z(n, x); s.beam((x,-RAIL_Y,z-.01), (x,RAIL_Y,z-.01), .09, .08, m=FR)
    # front crossmember that carries the suspension, with towers for the springs
    s.box((-.17,-.40,.285), (.21,.40,.34), FR)
    for sd in (-1, 1):
        s.box((-.12,sd*.33,.285), (.16,sd*.41,.56), FR); s.box((-.10,sd*.42,.555), (.10,sd*.61,.585), FR); s.box((.055,sd*.42,.56), (.125,sd*.475,.66), FR)
        s.box((0,sd*.30,.50), (.12,sd*.41,.56), FR)                                  # engine mount
        for x in (.86, XBK(0)-.14): z = rail_z(n, x); s.box((x-.05,sd*.47,z-.03), (x+.05,sd*.84,z+.03), FR)         # cab outriggers
        for q in (-1, 1): x = e-1.08+q*.68; z = rail_z(n, x); s.box((x-.045,sd*.47,.50), (x+.045,sd*.58,max(z,.56)+.03), FR)   # spring hangers
        s.box((e-1.08+.10,sd*.40,.62), (e-1.08+.18,sd*.475,.676), FR)                 # shock mount
    s.box((-.50,.475,.70), (-.22,.74,.725), FR); s.beam((-.36,.44,.54), (-.36,.50,.71), .10, .04, up=(1,0,0), m=FR)       # battery tray
    s.box((-.84,-.05,.41), (-.70,.05,.45), FR); s.box((-.86,-.05,.41), (-.82,.05,.52), YE)                                # front tow eye
    s.box((e-.02,-.10,.44), (e+.12,.10,.52), FR); s.tube([(e+.09,0,.52),(e+.09,0,.56)], .028, 8, CH)                         # hitch ball
    s.to('frame_%d' % n)

# ---------------------------------------------------------------- gearboxes, driveshaft, exhaust (the engines are in engines.py)
def driveline():
    s = Soup(); s.tube([(.36,0,.60),(.50,0,.585),(.55,0,.57),(.98,0,.53),(1.03,0,.52),(1.20,0,.485),(1.27,0,.47)], [.185,.15,.115,.108,.078,.058,.045], 10, AL)
    s.box((.58,-.12,.405), (.95,.12,.435), BK); s.box((.60,-.11,.43), (.93,.11,.50), AL); s.box((1.06,-.07,.385), (1.18,.07,.45), RB); s.beam((.70,-.10,.56), (.70,-.17,.56), .10, .05, m=ST); s.to('trans', smooth=True)
    # five-speed manual: bellhousing with the fork poking out, ribbed case, tail housing, shift tower
    s = Soup(); s.tube([(.36,0,.60),(.40,0,.598),(.52,0,.575),(.56,0,.565)], [.185,.185,.125,.11], 10, AL); s.box((.56,-.085,.455), (.92,.085,.635), AL); s.box((.60,-.10,.47), (.88,.10,.60), AL)
    for x in (.62,.70,.78,.86): s.box((x,-.108,.475), (x+.014,.108,.605), AL)
    s.tube([(.92,0,.545),(1.00,0,.53),(1.20,0,.485),(1.27,0,.47)], [.080,.066,.055,.045], 10, AL); s.box((.72,-.05,.635), (.88,.05,.665), AL); s.tube([(.80,0,.665),(.80,0,.70)], .032, 8, BK)
    s.beam((.46,.10,.56), (.46,.198,.55), .035, .012, up=(1,0,0), m=ST); s.box((1.06,-.07,.385), (1.18,.07,.45), RB); s.to('trans_m5', smooth=True)
    for n in range(4):
        x = AX(n)-.24; s = Soup(); A, B = V((1.31,0,.462)), V((x,0,.405)); d = (B-A).normalized()
        s.tube([A+d*.04,B-d*.04], .042, 10, ST); s.box(A-V((.035,.045,.03)), A+V((.045,.045,.03)), AL); s.box(B-V((.045,.045,.03)), B+V((.035,.045,.03)), AL); s.to('driveshaft_%d' % n, smooth=True)
        e = XR(n); s = Soup(); s.tube([(.66,.24,.352),(1.30,.23,.31),(e-2.12,.23,.31)], .028, 6, ST); s.tube([(e-2.13,.23,.315),(e-2.09,.23,.315),(e-1.62,.23,.315),(e-1.58,.23,.315)], [.04,.085,.085,.04], 10, AL)
        s.tube([(e-1.58,.23,.315),(e-1.38,.25,.42),(e-1.24,.26,.52),(e-.92,.27,.53),(e-.66,.45,.45),(e-.38,.78,.41),(e-.30,.97,.41)], .026, 6, ST); s.to('exhaust_%d' % n, smooth=True)
        s = Soup(); s.tube([(.66,.24,.352),(1.30,.23,.31),(e-1.98,.23,.31)], .034, 8, CH); s.tube([(e-2.00,.23,.313),(e-1.97,.23,.313),(e-1.63,.23,.313),(e-1.60,.23,.313)], [.036,.062,.062,.036], 12, CH); s.tube([(e-1.90,.23,.313),(e-1.88,.23,.313)], .0635, 12, RD)      # the sport one: wider, straight through, two tips
        s.tube([(e-1.60,.23,.315),(e-1.38,.25,.42),(e-1.24,.26,.52),(e-.92,.27,.53),(e-.66,.45,.45),(e-.42,.74,.41)], .032, 8, CH)
        for d in (-.036, .036): s.tube([(e-.46,.70,.415),(e-.41+d,.80,.412),(e-.33+d,.985,.408)], [.028,.030,.034], 10, CH); s.tube([(e-.331+d,.983,.408),(e-.3295+d,.9875,.408)], .027, 10, BK)
        s.to('exhaust_s_%d' % n, smooth=True)

def rear_end():
    """Axle, differential, springs: measured from the tail of the frame"""
    x = -1.08; TAIL.update(('axle','diff','bumper_rear','fuel_tank','leaf_L','leaf_R','shock_L','shock_R','brake_RL','brake_RR'))
    s = Soup(); s.tube([(x,-.74,R),(x,.74,R)], .042, 8, FR); s.tube([(x-.045,0,R),(x+.03,0,R),(x+.10,0,R),(x+.125,0,R)], [.15,.15,.125,.06], 10, FR); s.tube([(x-.052,0,R),(x-.045,0,R)], .115, 10, BK)
    for sd in (-1, 1): s.tube([(x,sd*.13,R),(x,sd*.26,R)], [.10,.042], 8, FR); s.box((x-.05,sd*.50,R+.02), (x+.05,sd*.58,R+.05), FR); s.tube([(x,sd*.70,R),(x,sd*.72,R)], .085, 8, FR)
    s.to('axle', smooth=True)
    s = Soup(); s.tube([(x-.075,0,R),(x-.05,0,R)], .148, 10, AL); s.tube([(x-.075,0,R),(x-.13,0,R+.002),(x-.19,0,R+.01),(x-.215,0,R+.012)], [.118,.085,.055,.05], 10, AL); s.box((x-.235,-.045,R-.02), (x-.21,.045,R+.045), ST)
    for i in range(5): t = i*2*math.pi/5; s.tube([(x-.085,.128*math.cos(t),R+.128*math.sin(t)),(x-.07,.128*math.cos(t),R+.128*math.sin(t))], .012, 6, ST)
    s.to('diff', smooth=True)
    for sd, sn in SIDES:
        s = Soup(); P = [(x-.68+1.36*t, sd*.54, .56-.115*math.sin(math.pi*t)) for t in frange(0,1,8)]
        for k in range(3):
            Q = P[k:len(P)-k]
            for p, q in zip(Q, Q[1:]): s.beam(V(p)-V((0,0,.013*k)), V(q)-V((0,0,.013*k)), .06, .011, m=ST)
        for q in (-1, 1): s.tube([(x+q*.68,sd*.505,.56),(x+q*.68,sd*.575,.56)], .024, 8, ST)
        s.box((x-.055,sd*.495,.452), (x+.055,sd*.585,.466), FR)
        for q in (-.045,.045): s.tube([(x+q,sd*.50,.34),(x+q,sd*.50,.47)], .008, 4, ST); s.tube([(x+q,sd*.58,.34),(x+q,sd*.58,.47)], .008, 4, ST)
        s.to('leaf_'+sn, smooth=True)
        s = Soup(); s.tube([(x+.13,sd*.46,.36),(x+.135,sd*.45,.50)], .022, 8, CH); s.tube([(x+.135,sd*.45,.48),(x+.14,sd*.44,.68)], .034, 8, BK); s.box((x+.03,sd*.44,.335), (x+.15,sd*.48,.37), FR); s.to('shock_'+sn, smooth=True)
        s = Soup(); s.tube([(x,sd*.725,R),(x,sd*.735,R),(x,sd*.79,R),(x,sd*.80,R)], [.12,.152,.152,.10], 12, ST); s.to('brake_R'+sn, smooth=True)
    bumper('bumper_rear', .08, 1, .49, .67); s = Soup(); s.box((.14,-.16,.525), (.152,.16,.635), LM); s.to('bumper_rear')
    s = Soup(); s.box((-2.20,-.40,.29), (-1.55,-.06,.46), ST); s.prism([(-2.20,.46),(-1.55,.46),(-1.60,.50),(-2.15,.50)], -.38, -.08, ST)
    for q in (-2.06,-1.69): s.box((q-.02,-.407,.283), (q+.02,-.053,.50), FR)
    s.tube([(-1.75,-.36,.46),(-1.75,-.50,.60),(-1.75,-.62,.64)], .024, 6, BK); s.to('fuel_tank')

def front_end():
    r = Soup(); r.tube([(.17,-.33,.325),(.17,.33,.325)], .021, 10, AL); r.tube([(.17,-.20,.325),(.17,-.33,.325)], [.028,.024], 10, RB); r.tube([(.17,.20,.325),(.17,.33,.325)], [.028,.024], 10, RB); r.tube([(.17,-.13,.330),(.215,-.145,.420)], [.036,.026], 12, AL); [r.box((.140,y-.022,.300), (.200,y+.022,.350), ST) for y in (-.17, .15)]; r.to('rack_u', smooth=True)      # the steering rack between the tie rods
    for sd, sn in SIDES:
        s = Soup(); s.beam((-.14,sd*.36,.33), (0,sd*.70,.27), .06, .035, m=FR); s.beam((.16,sd*.36,.33), (0,sd*.70,.27), .06, .035, m=FR); s.tube([(-.17,sd*.36,.33),(.19,sd*.36,.33)], .026, 6, RB); s.to('arm_low_'+sn, smooth=True)
        s = Soup(); s.beam((-.11,sd*.46,.58), (0,sd*.68,.53), .045, .025, m=FR); s.beam((.12,sd*.46,.58), (0,sd*.68,.53), .045, .025, m=FR); s.to('arm_up_'+sn, smooth=True)
        s = Soup(); s.beam((0,sd*.70,.25), (0,sd*.70,.55), .06, .05, up=(1,0,0), m=AL); s.tube([(0,sd*.69,R),(0,sd*.80,R)], .038, 8, AL); s.tube([(0,sd*.775,R),(0,sd*.785,R)], .085, 10, ST); s.beam((0,sd*.70,.39), (.17,sd*.70,.39), .05, .03, m=AL); s.to('knuckle_'+sn, smooth=True)
        s = Soup(); s.tube([(.17,sd*.33,.325),(.17,sd*.70,.39)], .014, 6, ST); s.to('tierod_'+sn, smooth=True)
        s = Soup(); s.tube([(.058*math.cos(t),sd*.53+.058*math.sin(t),.325+.215*t/(10*math.pi)) for t in frange(0,10*math.pi,40)], .011, 4, YE)
        s.tube([(0,sd*.53,.31),(0,sd*.53,.42)], .020, 8, CH); s.tube([(0,sd*.53,.41),(0,sd*.53,.62)], .032, 8, BK); s.box((-.045,sd*.485,.30), (.045,sd*.575,.318), FR); s.to('coil_'+sn, smooth=True)
        s = Soup(); s.tube([(0,sd*.735,R),(0,sd*.755,R)], .148, 14, ST); s.tube([(0,sd*.755,R),(0,sd*.775,R)], .07, 10, ST); s.box((.075,sd*.70,.30), (.155,sd*.785,.48), ER); s.to('brake_F'+sn, smooth=True)
    s = Soup(); s.box((-.60,-.38,.56), (-.54,.38,.99), BK); s.box((-.605,-.42,.57), (-.535,-.38,.98), AL); s.box((-.605,.38,.57), (-.535,.42,.98), AL); s.box((-.605,-.42,.975), (-.535,.42,1.0), AL); s.tube([(-.57,.25,1.0),(-.57,.25,1.02)], .03, 8, CH)
    for z in frange(.62,.93,5): s.box((-.608,-.375,z-.004), (-.598,.375,z+.004), ST)
    s.tube([(-.535,-.28,.93),(-.44,-.28,.93)], .024, 6, RB); s.tube([(-.535,.28,.61),(-.44,.28,.61)], .024, 6, RB)
    s.box((-.535,-.33,.60), (-.50,.33,.63), BK); s.box((-.535,-.33,.92), (-.50,.33,.95), BK); s.box((-.535,-.33,.60), (-.50,-.30,.95), BK); s.box((-.535,.30,.60), (-.50,.33,.95), BK); s.to('radiator')
    s = Soup(); s.box((-.48,.52,.725), (-.24,.70,.895), BK); s.box((-.485,.515,.895), (-.235,.705,.915), YE)
    for x, m in ((-.44,RD),(-.28,BK)): s.tube([(x,.57,.915),(x,.57,.94)], .016, 6, CH); s.box((x-.022,.545,.935), (x+.022,.60,.955), m)
    s.to('battery')

def lathe(prof, sd, n=20):
    v = []; f = []; k = len(prof)
    for i in range(n): t = 2*math.pi*(i+.5)/n; v += [(r*math.cos(t),y*sd,r*math.sin(t)) for y, r in prof]
    for i in range(n):
        for j in range(k-1): f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1))
    return v, f
RIM = [(-.095,.22),(-.02,.19),(.095,.22),(.085,.20),(.045,.175),(.06,.125),(.06,.07),(.09,.06),(.09,0)]
TYRE = [(-.095,.22),(-.12,.28),(-.112,.355),(-.085,R),(.085,R),(.112,.355),(.12,.28),(.095,.22)]
def wheel():
    """Right-hand wheel at the origin: the rim (which the game puts a physics tyre on) and a whole one for the floor"""
    v, f = lathe(RIM, 1); k = len(RIM)-1; m = [BK if j == 4 and i%2 == 0 else CH if j >= 6 else WH for i in range(20) for j in range(k)]
    for part in ('rim','wheel'): s = Soup(); s.v = [V(p) for p in v]; s.f = list(f); s.m = list(m); s.to(part, smooth=True)
    v, f = lathe(TYRE, 1); s = Soup(); s.add(v, f, RB); s.to('wheel', smooth=True)
def small():
    s = Soup()
    for y in (-.055,.055): s.box((-.07,y-.009,0), (.07,y+.009,.075), ST); s.box((-.06,y-.028 if y < 0 else y+.009,.008), (.06,y-.009 if y < 0 else y+.028,.067), RB)
    s.to('pads')

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); parts.clear(); TAIL.clear()
    front(); bumper('bumper_front', -.86, -1, .49, .69)
    for n, k in CABS.items(): cab(n, k)
    for n, f in SUVS.items(): cab(n, None, f)
    interior.make(sys.modules[__name__]); interior.hatch(sys.modules[__name__])
    for n in ('short','long','xlong'): pickup_bed('bed_'+n, BL(BEDS[n]))
    tailgate(); flatbed(); towbed(); tow_bar(); fifthbed(); trailer()
    for n in range(4): frame(n)
    import engines; engines.build(); driveline(); rear_end(); front_end(); wheel(); small()
    import model_body; model_body.build()
    import gear; gear.make(sys.modules[__name__])
    import cabin_mods; cabin_mods.make_truck(sys.modules[__name__], {n: XBK(k) for n, k in CABS.items()} | {n: XR(k) for n, k in SUVS.items()})
    for p in [p for p in parts if p.startswith('cab_')]:                          # dome light on the headliner; the glow comes from scripts/rigit_lights.as
        y = 2.017 if 'van' in p else 1.773; s = Soup(); s.box((1.38,-.075,y-.020), (1.54,.075,y+.004), IN); s.box((1.40,-.045,y-.032), (1.52,.045,y-.018), WH); s.box((1.45,.052,y-.028), (1.47,.066,y-.018), BK); s.to(p)
    return parts
