"""Things you fit inside a cab because you want them, for both makes: gauges on the dash, a navigation unit, a CB radio, its antenna, a loudspeaker under the hood, trim, a new headliner, stickers, other
steering wheels. Each function takes the place where it goes. make_truck() places them in the U1500; kumo/extras.py does the same for the car. Model coordinates: x back, y right, z up."""
import math
PEN = {'R': '00 04 24 22 02|12 20', 'I': '10 14', 'G': '24 04 00 20 22 12', 'T': '10 14|04 24', 'C': '24 04 00 20', 'B': '00 04 24 22 02|22 20 00', 'N': '00 04 20 24', 'O': '00 04 24 20 00', 'A': '00 04 24 20|02 22', 'S': '24 04 02 22 20 00', 'H': '00 04|20 24|02 22', 'V': '04 10 24', '1': '03 14 10', '8': '00 20 24 04 00|02 22', '9': '22 02 04 24 20 00'}      # strokes on a grid two wide and four high
POD = ((-.066, 'engine_boost'), (0., 'engine_oil_pressure'), (.066, 'engine_water'))      # boost, oil, water
def shapes(T):
    Soup, V = T.Soup, T.V; BK, CH, ST, AL, RD, AM, LM, WD, YE, RB, FR = T.BK, T.CH, T.ST, T.AL, T.RD, T.AM, T.LM, T.WD, T.YE, T.RB, T.FR
    class S: pass
    S = S()
    def ring(c, r, n=18): return [(c[0], c[1]+r*math.cos(t), c[2]+r*math.sin(t)) for t in (2*math.pi*i/n for i in range(n))]
    def disc(s, c, r, m, n=18): s.add(ring(c, r, n), [tuple(range(n))], m)
    def nav(part, c, k=1.):
        """a screen on a foot; the map on it is drawn in the script when you sit behind it"""
        s = Soup(); x, y, z = c; w, h = .078*k, .050*k; s.box((x-.018, y-w-.008, z-h-.008), (x, y+w+.008, z+h+.008), BK); s.box((x-.001, y-w, z-h), (x+.0012, y+w, z+h), T.FR)
        P = [(-.9,-.55),(-.30,-.40),(-.10,.15),(.45,.35),(.9,.80)]; s_ = [(-.60,.9),(-.42,.1),(-.20,-.9)]; t = [(.15,-.9),(.30,.32),(.20,.9)]
        for L, m, b in ((s_, ST, .0035), (t, ST, .0035), (P, YE, .0055)): [s.beam((x+.0016, y+p[0]*w*.95, z+p[1]*h*.9), (x+.0016, y+q[0]*w*.95, z+q[1]*h*.9), b, .0006, up=(1,0,0), m=m) for p, q in zip(L, L[1:])]
        s.add([(x+.0026, y-.10*w-.006, z+.10*h-.006), (x+.0026, y-.10*w+.006, z+.10*h-.006), (x+.0026, y-.10*w, z+.10*h+.010)], [(0,1,2)], RD)
        s.beam((x-.010, y, z-h-.005), (x-.030, y, z-h-.045), .022, .012, up=(1,0,0), m=BK); s.box((x-.060, y-.035, z-h-.052), (x+.004, y+.035, z-h-.040), BK); [s.box((x, y+w+.0015, z+q-.004), (x+.0025, y+w+.0065, z+q+.004), LM) for q in (-.02, 0, .02)]; s.to(part)
    def cb(part, c):
        """hangs under the dash; c = the middle of its face"""
        s = Soup(); x, y, z = c; s.box((x-.150, y-.082, z-.024), (x, y+.082, z+.024), BK); s.box((x, y-.080, z-.022), (x+.003, y+.080, z+.022), ST); s.box((x+.003, y-.018, z-.006), (x+.0045, y+.030, z+.014), BK); [s.box((x+.0045, y-.012+i*.018, z-.001), (x+.0052, y-.000+i*.018, z+.010), RD) for i in range(2)]
        for q, r in ((-.060, .012), (-.036, .008), (.058, .012)): s.tube([(x+.003, y+q, z), (x+.018, y+q, z)], [r, r*.86], 12, BK)
        for q in (-.075, .075): s.box((x-.10, y+q-.004, z+.020), (x-.06, y+q+.004, z+.050), ST)
        m = (x+.030, y+.108, z-.020); s.prism([(m[0]-.014, m[2]-.036), (m[0]-.014, m[2]+.030), (m[0]+.010, m[2]+.034), (m[0]+.016, m[2]+.010), (m[0]+.010, m[2]-.036)], m[1]-.026, m[1]+.026, BK); s.box((m[0]+.012, m[1]-.014, m[2]+.006), (m[0]+.0175, m[1]+.014, m[2]+.024), ST); s.box((m[0]-.006, m[1]-.031, m[2]-.004), (m[0]+.006, m[1]-.026, m[2]+.018), RD)
        L = [(x+.008, y+.040, z-.012), (x+.030, y+.045, z-.060), (x+.040, y+.062, z-.108), (x+.040, y+.088, z-.108), (m[0], m[1]-.004, m[2]-.036)]; Q = []
        for a, b in zip(L, L[1:]):
            for i in range(9): t = i/9; k = i*2.1; Q.append(V(a).lerp(V(b), t)+V((.0045*math.cos(k), .0045*math.sin(k), .0)))
        s.tube(Q+[V(L[-1])], .0026, 5, RB, cap=False); s.to(part)
    def antenna(part, c, back=.22, h=1.25):
        s = Soup(); x, y, z = c; s.tube([(x, y, z-.012), (x, y, z+.010), (x, y, z+.026)], [.026, .024, .012], 12, BK); s.tube([(x, y, z+.024), (x, y, z+.075)], .0095, 10, ST); [s.tube([(x, y, z+.030+i*.0085), (x, y, z+.034+i*.0085)], .0125, 10, CH) for i in range(5)]
        s.tube([(x+back*(t**1.6), y, z+.075+(h-.075)*t) for t in (0, .25, .5, .75, 1)], [.0042, .0036, .0030, .0026, .0022], 6, BK); e = (x+back, y, z+h); s.tube([(e[0]-.002, y, e[2]-.004), (e[0]+.002, y, e[2]+.010)], .006, 8, RD); s.to(part, smooth=True)
    def horn(part, c, turn=0.):
        """a loudspeaker, its mouth to the front"""
        s = Soup(); x, y, z = c; s.tube([(x-.105, y, z), (x-.100, y, z), (x-.050, y, z), (x+.005, y, z), (x+.030, y, z)], [.082, .080, .048, .026, .026], 18, YE if turn else LM, cap=False); s.tube([(x-.085, y, z), (x-.050, y, z)], [.030, .020], 12, BK); s.tube([(x+.020, y, z), (x+.030, y, z), (x+.085, y, z), (x+.095, y, z)], [.030, .048, .048, .036], 14, BK)
        s.beam((x+.055, y, z-.045), (x+.055, y, z-.115), .040, .008, up=(1,0,0), m=ST); s.box((x+.030, y-.040, z-.120), (x+.080, y+.040, z-.112), ST); s.to(part, smooth=True)
    def pod(part, c, r=.026):
        """three round ones on a bar. Their needles are props: see the truck files"""
        s = Soup(); x, y, z = c; s.box((x-.045, y-.098, z-r-.016), (x-.010, y+.098, z-r-.004), BK)
        for q, _ in POD:
            p = (x, y+q, z); s.tube([(x-.040, p[1], z), (x-.034, p[1], z), (x+.004, p[1], z)], [r*.7, r+.004, r+.005], 18, BK); s.tube([(x+.002, p[1], z), (x+.0060, p[1], z)], [r+.003, r+.001], 18, CH, cap=False); disc(s, (x+.0045, p[1], z), r, T.FR)
            for i in range(7):
                a = math.radians(-120+i*40); u = (math.sin(a), math.cos(a)); b = i % 3 == 0; s.beam((x+.0052, p[1]+u[0]*r*.92, z+u[1]*r*.92), (x+.0052, p[1]+u[0]*r*(.62 if b else .74), z+u[1]*r*(.62 if b else .74)), .0022 if b else .0014, .0004, up=(1,0,0), m=RD if i == 6 else LM)
        s.to(part)
    def wheels():
        """In the wheel's own axes, like tools/person/build_cockpit.py: here x = the driver's left, y towards the driver, z up; the axle is y"""
        def rim(s, R, r, m, a0=0., a1=360., n=30, k=8): s.tube([(R*math.sin(t), 0, R*math.cos(t)) for t in (math.radians(a0+(a1-a0)*i/n) for i in range(n+(2 if a1-a0 >= 360 else 1)))], r, k, m, cap=a1-a0 < 360)
        def hub(s, m, cap, r=.040): s.tube([(0,-.045,0), (0,-.016,0), (0,-.008,0)], [.034,.036,r+.012], 16, BK); s.tube([(0,-.008,0), (0,.006,0), (0,.010,0)], [r+.006,r,r*.7], 18, m); s.tube([(0,.009,0), (0,.0125,0)], [r*.62,r*.5], 14, cap)
        def spoke(s, a, R, m, w0, w1, holes=True, d=.012):
            a = math.radians(a); u, w = V((math.sin(a), 0, math.cos(a))), V((math.cos(a), 0, -math.sin(a))); q = lambda t, e, y: tuple(u*t+w*e+V((0, y, 0)))
            s.add([q(.036, -w0, -d), q(.036, w0, -d), q(R, w1, 0), q(R, -w1, 0), q(.036, -w0, -d+.004), q(.036, w0, -d+.004), q(R, w1, .004), q(R, -w1, .004)], [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], m)
            if holes:
                for t in (.40, .60, .78): c = u*(R*t)+V((0, -d*(1-(R*t-.036)/(R-.036))+.0046, 0)); rr = lerp(w0, w1, t)*.42; s.add([tuple(c+(u*math.cos(g)+w*math.sin(g))*rr) for g in (2*math.pi*i/12 for i in range(12))], [tuple(range(12))[::-1]], BK)
        lerp = T.lerp
        s = Soup(); rim(s, .168, .0175, BK); [rim(s, .168, .0190, FR, g-22, g+22, 5) for g in (68, 292)]; [spoke(s, g, .160, AL, .020, .013) for g in (90, 180, 270)]; hub(s, BK, RD); s.box((-.007, -.004, .150), (.007, .0195, .187), RD); s.to('swheel_sport', smooth=True)
        s = Soup(); rim(s, .186, .0140, WD); [spoke(s, g, .180, CH, .017, .011) for g in (100, 180, 260)]; hub(s, CH, BK, .036); [s.tube([(.186*math.sin(t), .012, .186*math.cos(t)), (.186*math.sin(t), .0150, .186*math.cos(t))], .0035, 8, CH) for t in (2*math.pi*i/12 for i in range(12))]; s.to('swheel_wood', smooth=True)
    def quilt(s, P, m, n, k, depth=.012):
        """a padded cover: P(u, v) gives the point, sewn in diamonds"""
        N, K = n*2, k*2; rows = [[tuple(V(P(i/N, j/K))-V((0, 0, 0 if (i+j) % 2 == 0 else depth))) for j in range(K+1)] for i in range(N+1)]; v = [p for r in rows for p in r]; f = []
        for i in range(N):
            for j in range(K): a = i*(K+1)+j; q = [a, a+1, a+K+2, a+K+1]; f += [(q[0], q[1], q[3]), (q[1], q[2], q[3])] if (i+j) % 2 else [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        s.add(v, f, m)
    def smooth(s, P, m, n, k):
        v = [P(i/n, j/k) for i in range(n+1) for j in range(k+1)]; s.add(v, [(i*(k+1)+j, i*(k+1)+j+1, (i+1)*(k+1)+j+1, (i+1)*(k+1)+j) for i in range(n) for j in range(k)], m)
    def stickers(part, P, X, h=.030):
        """a row of small ones. P(y, z) -> point on the panel, X the way it faces"""
        s = Soup(); X = V(X).normalized(); U = V((0,1,0)); W = U.cross(X).normalized(); W = W if W.z > 0 else -W
        def plate(c, a, b, m, turn=0., lift=.0010):
            u = U*math.cos(turn)+W*math.sin(turn); w = W*math.cos(turn)-U*math.sin(turn); c = V(c)+X*lift; s.add([tuple(c-u*a-w*b), tuple(c+u*a-w*b), tuple(c+u*a+w*b), tuple(c-u*a+w*b)], [(0,1,2,3)], m); return c, u, w
        def word(c, u, w, t, hh, m):
            q = hh/4; x0 = -(len(t)*2.9-.9)*q/2
            for i, ch in enumerate(t):
                for line in PEN.get(ch, '').split('|') if ch != ' ' else ():
                    L = [V(c)+X*.0005+u*(x0+(i*2.9+int(g[0]))*q)+w*((int(g[1])-2)*q) for g in line.split()]
                    for a, b in zip(L, L[1:]): d = (b-a).normalized()*q*.22; s.beam(a-d, b+d, q*.52, .0004, up=tuple(X), m=m)
        c, u, w = plate(P(0, 0), .052, .017, RD, .07); word(c, u, w, 'RIG IT', .017, LM); c, u, w = plate(P(.115, .005), .036, .019, LM, -.10); word(c, u, w, 'CB 19', .015, BK); c, u, w = plate(P(.205, -.004), .024, .024, YE, .0); word(c, u, w, 'V8', .022, BK)
        c, u, w = plate(P(.285, .003), .045, .016, BK, -.07); word(c, u, w, 'NO CRASH', .0115, YE); s.to(part)
    S.__dict__.update(nav=nav, cb=cb, antenna=antenna, horn=horn, pod=pod, wheels=wheels, quilt=quilt, smooth=smooth, stickers=stickers, disc=disc); return S
# where the needles of the three gauges turn, in both cars (model coordinates; build_truck.py and build_kumo.py hang them there)
POD_TRUCK, NAV_TRUCK = (1.020, .240, 1.182), (1.035, .020, 1.222)
def make_truck(T, cabs):
    """cabs: {name: x of the cab's back} for the headliners"""
    S = shapes(T); Soup, V = T.Soup, T.V; S.wheels(); S.nav('nav', NAV_TRUCK); S.cb('cb', (1.030, .270, .848)); S.pod('gauges', POD_TRUCK); S.antenna('antenna', (.600, .800, 1.135)); S.horn('pa_horn', (-.40, .620, .860))
    for n, m in (('wood', T.WD), ('silver', T.AL), ('black', T.FR)):
        s = Soup()
        for a, b in ((-.13, .785), (-.785, -.625)): s.prism([(1.030, 1.054), (1.0560, 1.0555), (1.0575, 1.076), (1.0555, 1.0965), (1.030, 1.0975)], a, b, m)
        s.prism([(1.0530, .905), (1.0555, .925), (1.0555, 1.015), (1.0530, 1.022), (1.040, 1.022), (1.040, .905)], -.135, -.128, m); s.box((1.0560, -.180, 1.036), (1.0605, .178, 1.0400), m); s.to('trim_'+n, smooth=True)
    for c, xb in cabs.items():
        x0, x1 = 1.235, xb-.215; P = lambda u, v: (T.lerp(x0, x1, u), T.lerp(-.735, .735, v), 1.702-.030*abs(2*v-1)**4-.012*(1-min(1, u*6)))
        s = Soup(); S.smooth(s, P, T.PA, 4, 8); s.to('headliner_soft_'+c, smooth=True); s = Soup(); S.quilt(s, P, T.PA, max(3, round((x1-x0)/.17)), 8); s.to('headliner_quilt_'+c)
    S.stickers('stickers', lambda y, z: (1.0275+(.990-.966-z)*.466, .325+y, .966+z), (.9, 0, .42)); return S
