"""What you bolt on a Kumo because you like it: skirts, wings, a roof rack with a box, a shell over the ute's bed, a chrome line, other fronts, other wheels.
build() adds parts to body.parts; remap says which parts come again in other colours (export_kumo.py)."""
import math
import body as B
from body import Soup, V, grid, mir, frange, lerp, Col, PA, BK, CH, ST, FR, RB, LM, AM, WH, AL, SIDES, BODY, TRIM, skin, xs
from shape import *
# part -> (made from, {material: other material})
REMAP = {'nose_x': ('nose', {BK: CH, AM: 'lens'}), 'nose_s': ('nose', {CH: BK, 'shine': 'seam', 'lamp_ring': BK}), 'bumper_front_x': ('bumper_front', {BK: CH}), 'bumper_rear_x': ('bumper_rear', {BK: CH})}
def skirts():
    s = Soup(); a, b = AR+.050, WB-AR-.050
    prof = [(.330, .003), (.300, .012), (.255, .030), (.205, .036), (.172, .026), (.168, -.030)]
    for sd in (-1, 1):
        rows = []
        for x in xs(a, b, .12):
            k = min(1, (x-a)/.10, (b-x)/.10); k = .35+.65*max(0, k); c = skin(x, .30, sd); rows.append([(x, c[1]+sd*o*k, lerp(.30, z, k) if z < .30 else z) for z, o in prof])
        grid(s, rows, PA); [s.add([V(p) for p in r], [tuple(range(len(r)))], PA) for r in (rows[0], rows[-1])]
    s.to('skirts_'+BODY, solid=.004, smooth=True)
def lid_z(y): c = Col(y=y, front=False); return c.X, deck_z(c.X-.05, y)
def wings():
    if BODY in ('sedan', 'coupe'):
        F = [-1, -.8, -.5, 0, .5, .8, 1]; s = Soup(); rows = []                                 # a lip along the end of the lid
        for f in F: c = Col(y=f*.60, front=False); x = c.X-.030; z = deck_z(x, f*.60); h = .042*(1-abs(f)**5); rows.append([(x-.085, f*.60, z+.004), (x-.030, f*.60, z+.016+h*.55), (x+.022, f*.60, z+.012+h), (x+.026, f*.60, z+.004+h*.7), (x+.004, f*.60, z-.004)])
        grid(s, rows, PA); s.to('wing_lip_'+BODY, solid=.003, face_dir=(0,0,1), smooth=True)
        s = Soup(); c = Col(y=0, front=False); x0 = c.X-.135; z0 = deck_z(x0, 0)+.128                # and one that stands on two feet
        P = [(-.090, .000), (-.040, .017), (.030, .020), (.090, .010), (.030, .004), (-.050, -.006)]; rows = [[(x0+a+.030*abs(f)**2, f*.64, z0+b-.012*f*f) for a, b in P+P[:1]] for f in frange(-1, 1, 12)]; grid(s, rows, PA); [s.add([V(p) for p in r[:-1]], [tuple(range(len(r)-1))], PA) for r in (rows[0], rows[-1])]
        for sd in (-1, 1): s.prism([(x0-.050, deck_z(x0-.05,.42)-.004), (x0+.045, deck_z(x0+.045,.42)-.004), (x0+.060, z0-.002), (x0-.030, z0-.004)], sd*.42-.010, sd*.42+.010, PA)
        s.box((x0+.052, -.13, z0+.004), (x0+.084, .13, z0+.012), LM); s.to('wing_tall_'+BODY, smooth=True)
    if BODY == 'wagon':
        s = Soup(); P = [(-.140, .004), (-.050, .018), (.070, .010), (.110, -.012), (.060, -.022), (-.050, -.010)]; x0 = 3.455; rows = []
        for f in frange(-1, 1, 12): y = f*.545; z = roof(3.44)-.050*abs(f)**2.4; rows.append([(x0+a-.045*f*f, y, z+b) for a, b in P+P[:1]])
        grid(s, rows, PA); [s.add([V(p) for p in r[:-1]], [tuple(range(len(r)-1))], PA) for r in (rows[0], rows[-1])]; s.box((x0+.086, -.14, roof(3.44)-.016), (x0+.104, .14, roof(3.44)-.004), LM); s.to('wing_roof', smooth=True)
def on_roof():
    x0, x1 = dict(sedan=(1.20, 2.02), coupe=(1.18, 1.86), wagon=(1.20, 2.95), ute=(1.16, 1.72))[BODY]; top = lambda x, y: B.roof_p(x, y/B.ry(x))[2]
    s = Soup(); bars = (x0+.06, x1-.06) if BODY != 'wagon' else (x0+.06, (x0+x1)/2, x1-.06)
    for sd in (-1, 1): L = [(x, sd*(B.ry(x)-.045), top(x, B.ry(x)-.045)+.050) for x in frange(x0, x1, 6)]; s.tube(L, .013, 10, BK); [s.tube([(x, sd*(B.ry(x)-.045), top(x, B.ry(x)-.045)-.004), (x, sd*(B.ry(x)-.045), top(x, B.ry(x)-.045)+.050)], [.024,.013], 10, BK) for x in bars]
    for x in bars: z = top(x, B.ry(x)-.045)+.062; s.beam((x, -(B.ry(x)-.03), z), (x, B.ry(x)-.03, z), .045, .022, m=ST)
    s.to('roof_rack_'+BODY, smooth=True)
    s = Soup(); a, b = (x0-.02, min(x1+.10, x0+1.35)); z = max(top(x, B.ry(x)-.045) for x in bars)+.071; w = .42; rows = []
    for t, k in ((0,.62), (.06,.86), (.16,1), (.50,1.03), (.84,1), (.95,.88), (1,.70)):
        x = lerp(a, b, t); h = .285*(k**.8); rows.append([(x, w*k*math.copysign(abs(math.cos(q))**.45, math.cos(q)), z+h*.42+h*.58*math.copysign(abs(math.sin(q))**.45, math.sin(q))*(1 if math.sin(q) > 0 else .72)) for q in (2*math.pi*(i+.5)/20 for i in range(20))])
    n = 20; s.add(sum(rows, []), [(r*n+i, r*n+(i+1)%n, (r+1)*n+(i+1)%n, (r+1)*n+i) for r in range(len(rows)-1) for i in range(n)]+[tuple(range(n)), tuple(range((len(rows)-1)*n, len(rows)*n))], BK)
    [s.beam((lerp(a,b,.18), sd*(w*1.0), z+.115), (lerp(a,b,.82), sd*(w*1.0), z+.115), .010, .012, m=ST) for sd in (-1, 1)]; [s.box((x-.02, w*1.0, z+.085), (x+.02, w*1.035, z+.135), ST) for x in (lerp(a,b,.3), lerp(a,b,.7))]; s.to('roof_box_'+BODY, smooth=True)
def shell():
    if BODY != 'ute': return
    s = Soup(); a, b = 2.085, 3.735; w0, w1 = .745, .600; z0 = lambda x: belt(x)+.018; h = 1.330
    sec = lambda x, k=1.: [(x, sd*lerp(w0, w1, t), lerp(z0(x), h*k+(1-k)*z0(x), t)) for sd, T_ in ((-1, (0,.18,.70,.92)), (1, (.92,.70,.18,0))) for t in T_]
    X = [a, a+.03, 2.60, 3.15, b-.12, b]; rows = [[(x+(.10*(p[2]-z0(x)) if x == b else 0)*-1, p[1], p[2]) for p in sec(x)] for x in X]
    win = lambda i, j: None if j in (1, 5) and 1 <= i <= 3 else PA
    grid(s, rows, win); [s.add([V((x, y, z)) for x, y, z in r], [tuple(range(len(r)))], PA) for r in (rows[0],)]; s.to('topper_ute', solid=.012, smooth=True, face_dir=(0,0,1))
    s = Soup()
    for i in (1, 2, 3):
        for j in (1, 5): q = [rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j]]; m = sum((V(p) for p in q), V((0,0,0)))/4; s.add([m+(V(p)-m)*.995-V((0, math.copysign(.006, m.y), 0)) for p in q], [(0,1,2,3)], B.GL)
    r = rows[-1]; m = sum((V(p) for p in r), V((0,0,0)))/8; s.add([m+(V(p)-m)*.80 for p in r], [tuple(range(8))], B.GL); s.to('topper_ute')
    s = Soup(); [s.beam(V(r[i]), V(r[i+1]), .06, .02, up=(1,0,0), m=PA) for i in range(7)]; s.beam(V(r[0]), V(r[7]), .05, .02, up=(1,0,0), m=PA); s.box((r[3][0]+.012, -.05, z0(b)+.030), (r[3][0]+.05, .05, z0(b)+.055), BK); s.to('topper_ute')
def chrome():
    """round the windows and along the doors: in pieces, so it opens with them"""
    for sd, n in SIDES:
        S = {}; at = lambda x: 'F'+n if x < D1 else 'R'+n if FOUR and x < D2 else 'Q'+n
        L = [V((p[0], sd*p[1], p[2])) for p in (B.g3(x, max(z, belt(x)+.006), .005) for x, z in B.ARC[2:-2:2])]; a, b = AR+.055, WB-AR-.055; P = [skin(x, .505, sd) for x in xs(a, b, .08)]
        for p, q in zip(L, L[1:]): S.setdefault(at((p.x+q.x)/2), Soup()).tube([p, q], .0055, 6, CH, cap=False)
        for p, q in zip(P, P[1:]):
            if D0 < (p[0]+q[0])/2 < (D2 if FOUR else D1): S.setdefault(at((p[0]+q[0])/2), Soup()).beam(V((p[0], p[1]+sd*.009, p[2])), V((q[0], q[1]+sd*.009, q[2])), .008, .007, up=(0,sd,0), m=CH)
        [s.to(f'chrome_{k}_{BODY}', smooth=True) for k, s in S.items()]
def tyre_and_barrel(s):
    prof = [(.098,.206), (.090,.196), (.060,.188), (-.095,.195)]; n = 28; v = [(r*math.cos(t), y, r*math.sin(t)) for y, r in prof for t in (2*math.pi*i/n for i in range(n))]; s.add(v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(3) for i in range(n)], WH); s.tube([(0,.045,0),(0,.050,0)], .19, n, BK)
def wheels():
    """rims only, outside towards +y"""
    s = Soup(); tyre_and_barrel(s)                         # ten thin spokes
    for k in range(10):
        a = 2*math.pi*(k+.5)/10; c, d = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))); q = []
        for r, w, y in ((.040,.014,.072), (.110,.011,.084), (.196,.015,.088)): q += [c*r-d*w+V((0,y-.030,0)), c*r-d*w*.55+V((0,y,0)), c*r+d*w*.55+V((0,y,0)), c*r+d*w+V((0,y-.030,0))]
        s.add(q, [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(2) for j in range(3)], WH)
    s.tube([(0,.060,0),(0,.084,0)], [.050,.042], 16, WH); s.tube([(0,.084,0),(0,.088,0)], [.026,.022], 12, BK); s.to('rim_ten', smooth=True)
    s = Soup(); tyre_and_barrel(s); n = 28                 # bare steel with a chrome cap
    prof = [(.048,.190), (.052,.150), (.080,.120), (.074,.070), (.062,.050)]; v = [(r*math.cos(t), y, r*math.sin(t)) for y, r in prof for t in (2*math.pi*i/n for i in range(n))]; s.add(v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(4) for i in range(n)], FR)
    for k in range(8): a = 2*math.pi*k/8; c = V((math.cos(a), 0, math.sin(a))); s.tube([c*.152+V((0,.050,0)), c*.150+V((0,.0605,0))], .015, 10, BK)
    s.tube([(0,.055,0),(0,.085,0),(0,.096,0)], [.058,.056,.030], 18, CH); s.to('rim_steel', smooth=True)
def build():
    skirts(); wings(); on_roof(); shell(); chrome()
    if BODY == 'sedan': wheels()
