"""The Kumo's interior. build('cloth' | 'leather' | 'bench') adds the parts to body.parts. This is the cloth one: gray, plain, honest."""
import math
import body as B, model as T
from body import Soup, V, grid, mir, frange, lerp, Col, BK, CH, ST, LM, RD, AM, belt, side_y, D0, D1, D2
from shape import curve
T.MATS.update(cloth=(.235,.225,.205), cloth_dark=(.130,.128,.122), trim=(.165,.160,.150), trim_dark=(.045,.046,.048), carpet=(.075,.074,.072), headliner=(.42,.41,.385), dial=(.012,.012,.014), needle=(.75,.16,.03), white=(.75,.75,.72), lcd=(.10,.20,.16), wood_trim=(.20,.085,.030))
CL, CD, TR, TD, CA, HL, DI, NE, WT, LC = 'cloth', 'cloth_dark', 'trim', 'trim_dark', 'carpet', 'headliner', 'dial', 'needle', 'white', 'lcd'
YD_ = -.36                                    # the driver's middle
SW = V((1.165, YD_, .800)); SWN = V((math.cos(math.radians(24)), 0, math.sin(math.radians(24))))      # steering wheel: middle, and the way it faces
def rbox(s, c, h, m, p=.45, n=16, axis=0, taper=1., face=None):
    """A box with round corners, lofted along one axis. c middle, h half sizes"""
    c = V(c); u, v = [i for i in range(3) if i != axis]; rows = []
    for a, k in ((-1, .80), (-.72, 1.0), (.72, taper), (1, .80*taper)):
        r = []
        for i in range(n): t = 2*math.pi*(i+.5)/n; q = V((0,0,0)); q[axis] = a*h[axis]; q[u] = k*h[u]*math.copysign(abs(math.cos(t))**p, math.cos(t)); q[v] = k*h[v]*math.copysign(abs(math.sin(t))**p, math.sin(t)); r.append(c+q)
        rows.append(r)
    s.add(sum(rows, []), [(r*n+i, r*n+(i+1)%n, (r+1)*n+(i+1)%n, (r+1)*n+i) for r in range(3) for i in range(n)]+[tuple(range(n)), tuple(range(3*n, 4*n))], m); return s
def disc(s, c, n, r, m, k=20, lift=0.): n = V(n).normalized(); a = V((0,1,0)); b = n.cross(a).normalized(); c = V(c)+n*lift; s.add([c+a*math.cos(t)*r+b*math.sin(t)*r for t in (2*math.pi*i/k for i in range(k))], [tuple(range(k))], m); return s

# ---------------------------------------------------------------- dash
PROF = [(.715,.968), (.80,.975), (.90,.968), (.985,.936), (1.030,.908), (1.040,.885), (1.028,.850), (1.000,.800), (.985,.735), (.975,.660), (.940,.600), (.860,.560)]
def hump(y): return math.exp(-(abs(y-YD_)/.200)**8)
def dash_p(y, i):
    x, z = PROF[i]
    if i < 3: x = lerp(B.cowl_x(y)+.115, .900, (0, .5, 1)[i]); z = (.945, .957, .955)[i]
    h = hump(y); k = (0, .10, .50, 1, 1.25, 1.1, .3, 0, 0, 0, 0, 0)[i]; e = max(0, (abs(y)-.55)/.17)**2; return (x+h*k*.030-e*.035, y, z+h*k*.036-(.012*e if i < 6 else 0)-(.012*(abs(y)/.7)**2 if i < 2 else 0))
def dash():
    Y = [-.722, -.68, -.60, -.555, -.53, -.45, -.36, -.27, -.19, -.165, -.12, 0, .11, .20, .32, .45, .58, .68, .722]; s = Soup()
    face = lambda i, j: None if j in (4, 5) and 3 <= i <= 7 else TD if j < 7 else TR
    grid(s, [[dash_p(y, i) for i in range(len(PROF))] for y in Y], face); s.to('dash', solid=.006, face_dir=(1,0,.6), smooth=True)
    # the gauges: a black hole with glass in front, four dials
    s = Soup(); a, b = V(dash_p(YD_, 4)), V(dash_p(YD_, 6)); n = (b-a).cross(V((0,1,0))).normalized(); n = n if n.x > 0 else -n; D = .045; p = lambda y, t, d: tuple(V((0, y, 0))+V((lerp(a.x, b.x, t), 0, lerp(a.z, b.z, t)))+n*d)
    Q = [-.53, -.45, -.36, -.27, -.19]; grid(s, [[p(y, t, -D) for t in (-.12, 1.1)] for y in Q], DI)
    for t in (0, 1): grid(s, [[dash_p(y, 4 if t == 0 else 6), p(y, -.12 if t == 0 else 1.1, -D)] for y in Q], TD)
    for y in (-.53, -.19): grid(s, [[dash_p(y, 4), dash_p(y, 5), dash_p(y, 6)], [p(y, 0, -D), p(y, .5, -D), p(y, 1, -D)]], TD)
    mid = lambda y, t=.52: V(p(y, t, -D+.002))
    for y, r, turn, lim in ((-.422, .036, 215, 9), (-.330, .036, 230, 13), (-.500, .019, 150, 5), (-.250, .019, 160, 5)):          # tach, speedometer, temperature, fuel
        c = mid(y); u = V((0,1,0)); w = u.cross(n).normalized(); w = w if w.z > 0 else -w; at = lambda ang, q: c+u*(math.cos(math.radians(ang))*q)+w*(math.sin(math.radians(ang))*q)
        T.quad                                                                                                    # (ring, ticks, needle)
        ring = [at(i*18, r) for i in range(20)]; s.tube(ring+ring[:2], .0012, 4, ST, cap=False)
        for i in range(lim): g = lerp(215, -35, i/(lim-1)); s.beam(at(g, r*.94)+n*.0006, at(g, r*(.74 if i % 2 == 0 else .84))+n*.0006, .0022, .0006, up=tuple(n), m=WT)
        s.beam(c+n*.002, at(turn, r*.80)+n*.002, .0026, .001, up=tuple(n), m=NE); disc(s, c+n*.0028, n, .0055, BK, 10)
    s.to('dash')
    s = Soup(); grid(s, [[p(y, t, -.006) for t in (.04, .96)] for y in Q], T.GL); s.to('dash')
    # vents, and what is in the middle
    s = Soup()
    def plate(y0, y1, z0, z1, d, m, r=.0): x0, x1 = fx(z0), fx(z1); s.add([(x0+d, y0, z0), (x0+d, y1, z0), (x1+d, y1, z1), (x1+d, y0, z1), (x0-.02, y0, z0), (x0-.02, y1, z0), (x1-.02, y1, z1), (x1-.02, y0, z1)], [(0,1,2,3), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)], m)
    fx = lambda z: STACK(z)
    grid(s, [[(STACK(z)-(.05 if abs(y) > .13 else 0), y, z) for z in (.50, .60, .70, .80, .87, .925)] for y in (-.146, -.128, 0, .128, .146)], TR); s.to('dash', solid=.004, face_dir=(1,0,0)); s = Soup()
    for y in (-.066, .066): vent(s, y, .888, .056, .026, STACK(.888)+.001)
    plate(-.112, .112, .775, .850, .002, TD); plate(-.052, .052, .820, .842, .004, LC); [disc(s, (STACK(.80)+.004, y, .805), (1,0,.1), .013, ST, 14, .003) for y in (-.090, .090)]; [plate(y-.0085, y+.0085, .782, .794, .005, BK) for y in (-.055, -.033, -.011, .011, .033, .055)]; plate(-.050, .050, .802, .814, .003, BK)       # radio
    plate(-.112, .112, .672, .762, .002, TD)
    for y in (-.074, 0, .074): c = V((STACK(.717)+.002, y, .717)); s.tube([c, c+V((.014, 0, .001))], [.024, .021], 16, BK); s.beam(c+V((.016, 0, .004)), c+V((.016, 0, .021)), .003, .002, up=(1,0,0), m=WT); s.tube([c+V((.0005,0,0)), c+V((.0015,0,0))], .029, 20, ST)
    plate(-.10, .10, .588, .655, .003, TD); plate(-.018, .018, .612, .640, .006, BK)            # ash tray, lighter
    for y, sd in ((-.645, -1), (.645, 1)): vent(s, y, .888, .045, .026, V(dash_p(y, 5)).x+.001)
    P = [(.24, .645), (.24, .775), (.60, .775), (.60, .645)]; g = Soup(); xg = lambda z: lerp(.975, 1.000, (z-.66)/.14)+.004; g.add([(xg(z), y, z) for y, z in P], [(0,1,2,3)], TR); g.to('dash', solid=.010, face_dir=(1,0,0)); s.box((xg(.76), .39, .752), (xg(.76)+.010, .45, .766), BK)
    s.to('dash')
def STACK(z): return lerp(1.010, 1.056, max(0, min(1, (z-.50)/.36)))
def vent(s, y, z, w, h, x):
    s.box((x-.02, y-w, z-h), (x+.0008, y+w, z+h), TD); [s.box((x, y-w*.9, z+k*h), (x+.004, y+w*.9, z+k*h+.004), BK) for k in (-.62, -.24, .14, .52)]; s.box((x+.003, y-.005, z-.008), (x+.008, y+.005, z+.010), TR)
def column():
    s = Soup(); b = SW-SWN*.075; a = SW-SWN*.27; s.tube([a, a+(b-a)*.5, b, b+SWN*.012], [.036, .050, .046, .030], 12, TD); u = V((0,1,0)); w = SWN.cross(u).normalized(); w = w if w.z > 0 else -w
    for sd, m in ((-1, BK), (1, BK)): p = b-SWN*.018; s.tube([p+u*sd*.03, p+u*sd*.11+w*.012, p+u*sd*.165+w*.020], [.006, .0065, .009], 8, m)
    s.tube([b-SWN*.05+u*.045-w*.01, b-SWN*.05+u*.062-w*.01], .014, 12, ST); s.to('column', smooth=True)
    s = Soup(); R_ = .184; k = 30; ring = [SW+u*math.cos(t)*R_+w*math.sin(t)*R_ for t in (2*math.pi*i/k for i in range(k))]; s.tube(ring+ring[:2], .0155, 8, TD, cap=False); s.to('steering_wheel', smooth=True)
    s = Soup(); q = Soup(); hub = SW-SWN*.012; n = 20; f = lambda t, r, d: hub+u*(r*1.12*math.copysign(abs(math.cos(t))**.7, math.cos(t)))+w*(r*.80*math.copysign(abs(math.sin(t))**.7, math.sin(t))-.006)+SWN*d
    rows = [[f(2*math.pi*i/n, r, d) for i in range(n+1)] for r, d in ((.070, -.035), (.080, .000), (.066, .020), (.035, .028), (.001, .029))]; grid(s, rows, TD)
    for y, z in ((-1, -.05), (1, -.05), (-.42, -.95), (.42, -.95)): d = u*y+w*z; d.normalize(); s.beam(hub+d*.055, SW+d*R_*.98, .030, .014, up=tuple(SWN), m=TD)
    B.emblem(s, hub+SWN*.0285-w*.004, tuple(SWN), .015); s.to('steering_wheel', smooth=True)
    s = Soup()                               # pedals: gas, brake
    for y, w_, z, x in ((-.215, .028, .335, .74), (-.355, .052, .395, .755)): s.beam((x, y, z-.045 if w_ < .04 else z-.028), (x-.035, y, z+.055 if w_ < .04 else z+.030), w_*2, .012, up=(1,0,0), m=BK); s.beam((x-.02, y, z+.02), (.655, y, .60), .010, .016, m=ST)
    s.beam((.74, -.60, .30), (.66, -.60, .42), .07, .02, up=(1,0,0), m=BK); s.to('column')
def console():
    s = Soup(); P = [(1.00,.555), (1.10,.485), (1.22,.455), (1.40,.440), (1.44,.450), (1.47,.560), (1.80,.560), (1.86,.52), (1.88,.40)]
    grid(s, [[(x, y*k, z-(0 if k < 1 else .012)) for x, z in P] for y, k in ((-.105, 1), (-.105, .88), (.105, .88), (.105, 1))], TR); [grid(s, [[(x, y, z-.012) for x, z in P], [(x, y*1.06, .262) for x, z in P]], TR) for y in (-.105, .105)]; s.to('console', solid=.004, face_dir=(0,0,1), smooth=True)
    s = Soup(); s.box((1.12, -.052, .440), (1.33, .052, .466), TD); s.beam((1.145, .0, .475), (1.31, .0, .458), .012, .006, m=BK); a = V((1.20, 0, .465)); b = V((1.215, 0, .565)); s.tube([a, b], .006, 8, CH); s.tube([b-V((0,0,.004)), b+V((0,0,.012)), b+V((-.004,0,.040)), b+V((-.006,0,.050))], [.015,.022,.024,.012], 12, TD)       # the selector
    for y in (-.046, .046): s.tube([(1.385, y, .43), (1.385, y, .452)], .038, 16, BK); s.tube([(1.385, y, .4525), (1.385, y, .453)], .034, 16, DI)
    rbox(s, (1.655, 0, .578), (.175, .088, .024), CD, axis=0); s.tube([(1.50, -.075, .50), (1.34, -.082, .56)], [.012, .013], 10, TD); s.to('console', smooth=True)

# ---------------------------------------------------------------- seats
F7 = [-1, -.93, -.74, -.60, -.30, 0, .30, .60, .74, .93, 1]
def pad(path, w, bol, m, side_m, th=.075, split=None):
    """A cushion along a line of (x, z, half width factor), with bolsters on its sides"""
    s = Soup(); rows = []
    for i, (x, z, k) in enumerate(path):
        a, b = path[max(0, i-1)], path[min(len(path)-1, i+1)]; dx, dz = b[0]-a[0], b[1]-a[1]; n = math.hypot(dx, dz); nx, nz = -dz/n, dx/n; e = min(1, i/1., (len(path)-1-i)/1.)
        rows.append([(x+nx*h, f*w*k, z+nz*h) for f in F7 for h in [bol*(.0 if abs(f) > .95 else 1 if abs(f) > .85 else .72 if abs(f) > .7 else .05 if abs(f) > .5 else .0)*(.35+.65*e)+(.012*math.cos(f*2.2) if abs(f) < .65 else 0)-(.030 if abs(f) > .95 else 0)]])
    grid(s, rows, lambda i, j: side_m if j in (0, 1, 2, 7, 8, 9) else m); return s, rows
def flip(p): return p
def seat(part, y0, w=.255, m=CL, side_m=CD, bol=.040):
    s = Soup(); C = [(1.335,.385,.94), (1.325,.430,.97), (1.360,.468,1), (1.48,.470,1), (1.62,.448,1), (1.74,.430,1), (1.80,.440,.96)]; K = [(1.735,.420,.94), (1.765,.470,1), (1.800,.60,1.0), (1.838,.75,1.0), (1.875,.88,.92), (1.900,.965,.80), (1.935,.985,.70)]
    for path, d in ((C, (0,0,1)), (K, (-1,0,.2))):
        q, rows = pad(path if d[2] == 1 else path, w, bol if d[2] == 1 else -bol*0+bol, m, side_m)
        for o in (q,): o.v = [V((v.x, v.y+y0, v.z)) for v in o.v]
        q.to(part, solid=.085, face_dir=d, smooth=True)
    s = Soup(); rbox(s, (1.945, y0, 1.075), (.040, .125, .072), side_m, axis=0); [s.tube([(1.930, y0+k, .97), (1.940, y0+k, 1.03)], .006, 8, CH) for k in (-.055, .055)]
    s.to(part, smooth=True); s = Soup(); s.box((1.36, y0-.21, .262), (1.80, y0-.17, .30), ST); s.box((1.36, y0+.17, .262), (1.80, y0+.21, .30), ST); s.box((1.38, y0-.215, .30), (1.80, y0+.215, .37), BK); s.to(part)
def rear_seat(part='seat_rear', m=CL, side_m=CD):
    w = .665; C = [(2.150,.36,.99), (2.135,.415,1), (2.17,.458,1), (2.30,.462,1), (2.45,.440,1), (2.55,.425,1), (2.60,.44,1)]; K = [(2.505,.415,1), (2.525,.47,1), (2.560,.60,1), (2.600,.75,.985), (2.635,.86,.965), (2.665,.905,.95), (2.72,.910,.93)]; F = [-1, -.95, -.70, -.40, -.25, -.22, 0, .22, .25, .40, .70, .95, 1]
    for path, d in ((C, (0,0,1)), (K, (-1,0,.2))):
        s = Soup(); rows = []
        for i, (x, z, k) in enumerate(path):
            a, b = path[max(0, i-1)], path[min(len(path)-1, i+1)]; dx, dz = b[0]-a[0], b[1]-a[1]; n = math.hypot(dx, dz); nx, nz = -dz/n, dx/n
            rows.append([(x+nx*h, f*w*k, z+nz*h) for f in F for h in [{1: -.02, .95: .012, .70: .0, .40: -.004, .25: .012, .22: .020, 0: .022}[abs(f)]]])
        grid(s, rows, lambda i, j: side_m if j in (0, 11) else m); s.to(part, solid=.08, face_dir=d, smooth=True)
    s = Soup(); [rbox(s, (2.735, y, .965), (.036, .115, .052), side_m, axis=0) for y in (-.36, .36)]; s.to(part, smooth=True)

# ---------------------------------------------------------------- doors from inside, roof, floor
def panel(row, sd, n):
    part = f'panel_{row}{n}'; F = row == 'F'; a, b = (D0+.05, D1-.05) if F else (D1+.05, 2.40); zl = (lambda x: .325) if F else (lambda x: max(.325, B.ring(x)+.02)); X = B.xs(a, b, .14); off = .064
    lay = lambda x, z, d=0.: (x, sd*(Col(x=x).at(min(z, .70))[1]-off-d-(.0 if z < .72 else .012*(z-.72)/.2)), z)
    s = Soup(); grid(s, [[lay(x, max(z, zl(x))) for z in (.325, .44, .56, .68, .80, .90, belt(x)+.004)] for x in X], lambda i, j: TR if j != 3 else CL); s.to(part, solid=.006, face_dir=(0,-sd,0), smooth=True)
    s = Soup(); ax, bx = (1.02, 1.48) if F else (1.74, 2.20); P = [(ax,.640), (ax+.05,.668), (bx-.10,.690), (bx,.690), (bx,.640), (ax+.08,.600)]; y0, y1 = lay(1.4, .65)[1], lay(1.4, .65, .062)[1]; s.prism(P, y0, y1, TR); s.box((ax+.09, y1-sd*.0, .686), (bx-.12, y0, .6905), TD)
    if F:
        for i in range(2): s.box((ax+.12+i*.055, y1+sd*.012, .690), (ax+.155+i*.055, y1+sd*.034, .697), BK)
        c = V(lay(.68, .43, .004)); s.tube([c, c+V((0,-sd*.006,0))], .078, 20, TD)                  # speaker
    hx = ax+.02; s.box((hx, lay(hx, .77)[1], .745), (hx+.11, lay(hx, .77, .006)[1], .795), TD); s.beam((hx+.02, lay(hx, .77, .014)[1], .772), (hx+.09, lay(hx, .77, .014)[1], .772), .012, .022, m=CH); s.to(part)
def ceiling():
    s = Soup(); f = [-1, -.6, -.3, 0, .3, .6, 1]; grid(s, [[tuple(V(B.roof_p(lerp(B.head_x(k)+.02, B.tail_x(k)-.02, t), k*.985))-V((0,0,.026))) for k in f] for t in frange(0, 1, 6)], HL); s.to('headliner', solid=.006, face_dir=(0,0,-1), smooth=True)
    s = Soup()
    for sd in (-1, 1): p = V(B.roof_p(1.40, sd*.55)); s.beam((1.135, sd*.17, 1.318), (1.135, sd*.45, 1.300), .135, .012, up=(-.30,0,1), m=HL)            # visors, mirror, light
    s.box((1.50, -.07, 1.352), (1.62, .07, 1.366), WT); c = V((1.015, -.0, 1.250)); rbox(s, c, (.014, .115, .032), BK, axis=0); s.add([(c.x+.0145, y, z+c.z) for y, z in ((-.10,-.024),(.10,-.024),(.10,.024),(-.10,.024))], [(0,1,2,3)], CH); s.tube([c+V((-.012,0,.02)), c+V((-.03,0,.062))], .008, 8, BK); s.to('headliner')
    s = Soup(); s.box((.495, -.695, .258), (2.05, .695, .266), CA); grid(s, [[(x, y, z+.006) for y, z in ((-.17,.262), (-.13,.395), (.13,.395), (.17,.262))] for x in (.50, 2.05)], CA); s.box((.492, -.70, .262), (.500, .70, .62), CA); s.add([(.50,-.70,.34), (.50,.70,.34), (.68,.70,.267), (.68,-.70,.267)], [(0,1,2,3)], CA)
    for sd in (-1, 1): s.box((.52, sd*.695, .262), (2.04, sd*.71, .345), TR)
    s.to('carpet')
def shift(names, d):
    for n in names:
        for o in B.parts[n]:
            for v in o.data.vertices: v.co.x += d
def build(kind='cloth'):
    dash(); column(); console(); [seat(p, y) for p, y in (('seat_FL', YD_), ('seat_FR', -YD_))]; rear_seat(); ceiling(); [panel(r, sd, n) for r in 'FR' for sd, n in B.SIDES]; shift(('dash', 'column', 'steering_wheel', 'console', 'seat_FL', 'seat_FR'), -.105); shift(('seat_rear',), -.085); return B.parts
