"""The Skeeter 50: a small scooter of the early nineties with fat tires. A body of our own on the proportions of its day. Every part that comes off is a mesh of its own.
What hangs where is said at the bottom (ON): the frame, what turns with the bars, what goes up and down with the front wheel, and the engine that swings with the back one."""
from shapes import *
L, RF, WF, RR_, WR = 1.19, .230, .115, .235, .125; RAKE = math.tan(math.radians(25)); AX = lambda z: -.080+RAKE*z; LEG = lambda z: RAKE*(z-RF)        # steering axis, fork legs
RIM = .135
def front_xw(z): return pw(z, (.285,.345), (.36,.285), (.46,.215), (.56,.158), (.66,.128), (.76,.160), (.84,.222), (.90,.268)), pw(z, (.285,.120), (.36,.158), (.46,.188), (.56,.190), (.66,.168), (.76,.128), (.84,.090), (.90,.066))
def shield(z, t, back=0.): x, w = front_xw(z); return (x+.085*abs(t)**2.3*min(1, w/.15)+.012*(1-abs(t))*0+back, t*w, z-.018*abs(t)**2)
def plastics():
    Z = [.285,.32,.36,.41,.46,.51,.56,.61,.66,.71,.76,.80,.84,.875,.90]; Tt = frange(-1, 1, 12)
    s = Soup(); grid(s, [[shield(z, t) for t in Tt] for z in Z], lambda i, j: PB if Z[i] < .40 else PA)
    for sd in (-1, 1):                                     # the edge turns back, or it would look like paper
        grid(s, [[shield(z, sd), tuple(V(shield(z, sd))+V((.016, sd*.001, 0))), tuple(V(shield(z, sd))+V((.020, -sd*.006, 0)))] for z in Z], lambda i, j: PB if Z[i] < .40 else PA)
    s.to('shield', smooth=True)
    s = Soup(); grid(s, [[(shield(z, t)[0]+.055-.030*abs(t)**2, shield(z, t)[1]*.965, shield(z, t)[2]) for t in Tt] for z in Z[:-1]], BK)      # the inner panel your knees see
    for sd in (-1, 1): grid(s, [[(shield(z, sd)[0]+.019, shield(z, sd)[1]-sd*.005, shield(z, sd)[2]), (shield(z, sd)[0]+.025, shield(z, sd)[1]*.965, shield(z, sd)[2])] for z in Z[:-1]], BK)
    s.box((AX(.66)+.045, -.060, .610), (AX(.66)+.075, .060, .685), FR); s.tube([(AX(.72)+.050, .055, .735), (AX(.72)+.066, .055, .735)], .013, 12, CH); s.to('knee_panel', smooth=True)
    # the face: a wide lamp behind one clear pane in a black mask
    s = Soup(); q = lambda y, z, o: (shield(z, y/front_xw(z)[1])[0]-o, y, z); A = [(-.118,.700),(-.128,.655),(-.098,.612),(0,.598),(.098,.612),(.128,.655),(.118,.700),(.070,.722),(0,.728),(-.070,.722)]; C0 = (0, .663)
    ring = lambda k, o: [q(C0[0]+(y-C0[0])*k, C0[1]+(z-C0[1])*k, o) for y, z in A+[A[0]]]
    grid(s, [ring(1.0, -.004), ring(1.0, .010), ring(.92, .017), ring(.84, .012)], BK); s.to('mask', smooth=True)
    s = Soup(); grid(s, [ring(.84, .012), ring(.5, .0195), ring(.02, .021)], LM); s.to('lamp_front', smooth=True)
    s = Soup()
    for sd in (-1, 1):
        c = V((shield(.755, sd*.86)[0], sd*.118, .752)); s.tube([c, c+V((-.012, sd*.030, .004))], .006, 6, BK); s.tube([c+V((-.022, sd*.040, .005)), c+V((-.012, sd*.040, .005)), c+V((.016, sd*.040, .005)), c+V((.022, sd*.040, .005))], [.012,.022,.022,.010], 12, AM)
    s.to('blinkers_front', smooth=True)
    # the back half: seat base, side panels, tail
    X = [.625,.66,.70,.76,.84,.93,1.02,1.11,1.20,1.29,1.38,1.44]; zb = lambda x: pw(x, (.625,.300), (.70,.345), (.84,.430), (1.0,.492), (1.2,.553), (1.44,.628)); zt = lambda x: pw(x, (.625,.560), (.66,.625), (.72,.655), (.90,.655), (1.2,.672), (1.44,.716)); w = lambda x: pw(x, (.625,.108), (.70,.138), (.90,.158), (1.1,.152), (1.3,.120), (1.44,.078))
    K = (0,.10,.24,.42,.60,.78,.92,1.); side = lambda x, k: (x, w(x)*(.80+.25*math.sin(math.pi*min(1, k*1.02)**.85)-.10*max(0, k-.8)*5), lerp(zb(x), zt(x), k))
    for sd, n in SIDES:
        s = Soup(); grid(s, KB.mir([[side(x, k) for k in K] for x in X], sd), lambda i, j: PB if j < 2 and i > 2 else PA)
        grid(s, KB.mir([[side(x, 0), (x, side(x, 0)[1]-.010, zb(x)+.002)] for x in X], sd), BK)
        for i in range(3):                                 # slots to let the heat out
            x = .80+i*.042; s.prism([(x, .512), (x+.022, .520), (x+.034, .580), (x+.012, .572)], sd*(side(x, .5)[1]-.004), sd*(side(x, .5)[1]+.0025), BK)
        s.to('side_'+n, smooth=True)
    s = Soup(); grid(s, [[(side(.625, k)[0]-.030*(1-t*t), t*side(.625, k)[1], side(.625, k)[2]) for t in frange(-1, 1, 8)] for k in K], PA); grid(s, [[(x, t*side(x, 1)[1], zt(x)+.004*(1-t*t)) for t in frange(-1, 1, 6)] for x in X[:-4]], BK); grid(s, [[(x, t*side(x, 1)[1], zt(x)+.010*(1-t*t)) for t in frange(-1, 1, 6)] for x in X[-5:]], PA)
    grid(s, [[(1.44+.010*(1-t*t), t*side(1.44, k)[1], side(1.44, k)[2]) for t in frange(-1, 1, 6)] for k in K], BK); s.to('tail', smooth=True)
    s = Soup(); grid(s, [[(1.452+.012*(1-t*t)*(1-abs(2*k-1)**3), t*.066, lerp(.650, .702, k)) for t in frange(-1, 1, 8)] for k in frange(0, 1, 4)], RD); s.to('lamp_rear', smooth=True)
    s = Soup(); pipe(s, [(1.36, 0, .610), (1.47, 0, .560), (1.53, 0, .500)], .010, BK, .04); s.box((1.515, -.055, .455), (1.522, .055, .535), BK); s.box((1.5225, -.050, .460), (1.5245, .050, .530), WH)
    for sd in (-1, 1): s.tube([(1.40, sd*.060, .640), (1.43, sd*.112, .640)], .006, 6, BK); s.tube([(1.412, sd*.122, .641), (1.422, sd*.122, .641), (1.448, sd*.122, .641), (1.454, sd*.122, .641)], [.012,.021,.021,.010], 12, AM)
    s.to('plate', smooth=True)
    # where the feet go
    s = Soup(); O = [(.325,.118),(.36,.150),(.44,.168),(.58,.168),(.64,.140)]; out = O+[(x, -y) for x, y in O[::-1]]; s.plate(out, .278, .300, BK)
    for i in range(7): y = -.126+i*.042; s.box((.395, y-.012, .300), (.600, y+.012, .3045), RB)
    s.to('floor')
def seat():
    s = Soup(); X = [.640,.655,.690,.74,.81,.88,.94,.99,1.04,1.12,1.20,1.27,1.305,1.320]; top = lambda x: pw(x, (.64,.672), (.69,.722), (.78,.733), (.90,.728), (.97,.742), (1.05,.775), (1.18,.782), (1.27,.768), (1.32,.722)); bot = lambda x: pw(x, (.64,.655), (.72,.662), (.90,.662), (1.2,.680), (1.32,.702)); w = lambda x: pw(x, (.64,.062), (.69,.104), (.80,.128), (.98,.140), (1.15,.132), (1.27,.108), (1.32,.070))
    def ring(x): a, b, c = w(x), bot(x), top(x); h = c-b; return [(x, -a*.90, b), (x, -a, b+h*.30), (x, -a*.985, b+h*.62), (x, -a*.90, b+h*.86), (x, -a*.66, c-.003), (x, -a*.33, c), (x, 0, c), (x, a*.33, c), (x, a*.66, c-.003), (x, a*.90, b+h*.86), (x, a*.985, b+h*.62), (x, a, b+h*.30), (x, a*.90, b)]
    R = [ring(x) for x in X]; grid(s, R, lambda i, j: IN); n = len(s.v); s.v += [V(p) for p in R[0]+R[-1]]; s.f += [tuple(range(n, n+13)), tuple(range(n+13, n+26))[::-1]]; s.m += [IN, IN]
    grid(s, [[(p[0], p[1]*1.012, p[2]+d) for p in (r[0], r[-1])] for r in R for d in (0,)], BK); s.to('seat', smooth=True)
    s = Soup(); pipe(s, [(1.16, -.118, .690), (1.30, -.128, .735), (1.475, -.070, .772), (1.475, .070, .772), (1.30, .128, .735), (1.16, .118, .690)], .0095, BK, .06); rod(s, (1.36, -.108, .747), (1.36, .108, .747), .007, BK); rod(s, (1.43, -.088, .762), (1.43, .088, .762), .007, BK)
    s.to('grab_rail', smooth=True)
def frame():
    s = Soup(); s.tube([(AX(.495), 0, .495), (AX(.505), 0, .505), (AX(.855), 0, .855), (AX(.865), 0, .865)], [.027,.030,.030,.027], 14, FR)
    for sd in (-1, 1):
        pipe(s, [(AX(.60), sd*.012, .60), (.262, sd*.045, .40), (.330, sd*.085, .262), (.62, sd*.085, .262), (.735, sd*.082, .330), (.90, sd*.085, .560), (1.36, sd*.060, .640)], .0135, FR, .07, 10)
        rod(s, (.735, sd*.082, .335), (1.10, sd*.074, .598), .009, FR); s.prism([(.765,.235), (.835,.240), (.825,.345), (.745,.345)], sd*.072, sd*.080, FR); bolt(s, (.80, sd*.080, .27), (0, sd, 0), .011, .010)
        s.prism([(1.065,.585), (1.115,.590), (1.105,.640), (1.075,.640)], sd*.070, sd*.078, FR)
    for x, z in ((.345,.262),(.60,.262),(.90,.560),(1.14,.604),(1.34,.637)): rod(s, (x, -.085, z), (x, .085, z), .010, FR)
    s.prism([(AX(.80)-.005,.80), (AX(.62)-.005,.62), (.265,.52), (.292,.60)], -.004, .004, FR); s.to('frame', smooth=True)
    s = Soup(); s.box((.655, -.060, .350), (.735, .070, .440), BK); s.box((.655, -.060, .440), (.735, .070, .447), FR); rod(s, (.675, -.035, .447), (.675, -.035, .458), .006, ST); rod(s, (.675, .045, .447), (.675, .045, .458), .006, RD); s.to('battery')
    s = Soup(); O = [(1.02,.560),(1.30,.612),(1.33,.655),(1.04,.640)]; s.prism(O, -.092, .050, BK); s.tube([(1.22, -.03, .645), (1.22, -.03, .674)], .024, 14, BK); s.to('fuel_tank')
    s = Soup(); s.prism([(.905,.575),(1.005,.600),(1.005,.642),(.905,.630)], -.100, -.020, LM); s.tube([(.955, -.060, .632), (.955, -.060, .656)], .019, 12, BK); s.to('oil_tank')        # two-stroke oil has a tank of its own: see-through, so you can tell how much is in it
    s = Soup(); pipe(s, [(.80, -.055, .225), (.795, -.090, .200), (.90, -.125, .135)], .008, ST, .03); pipe(s, [(.76, .10, .24), (.76, -.10, .24)], .009, ST, .02); s.to('stand')
    # side stand, folded down it would reach the ground: the bike leans on it
def steer():
    s = Soup(); u = V((RAKE, 0, 1)).normalized(); p = lambda z: V((AX(z), 0, z)); s.tube([p(.455), p(.495)], .020, 12, FR); s.box((LEG(.475)-.030, -.112, .462), (AX(.475)+.026, .112, .492), FR)
    for sd in (-1, 1): s.tube([(LEG(.495), sd*.088, .495), (LEG(.300), sd*.088, .300)], .0155, 12, CH); s.tube([(LEG(.425), sd*.088, .425), (LEG(.395), sd*.088, .395)], .0215, 12, RB)
    s.to('fork_top', smooth=True)
    s = Soup(); s.tube([p(.862), p(.935)], .016, 12, FR); c = p(.938); s.tube([c-u*.018, c-u*.016, c+u*.016, c+u*.018], [.022,.026,.026,.022], 12, AL)
    H = [(c.x, 0, .944), (c.x, .060, .944), (c.x-.020, .130, 1.000), (c.x+.020, .200, 1.010), (c.x+.050, .315, .985)]; pipe(s, [(x, -y, z) for x, y, z in H[:0:-1]]+H, .0112, BK, .05, 10, 4); rod(s, (c.x-.014, -.128, .996), (c.x-.014, .128, .996), .0065, BK, 8); s.tube([(c.x-.014, -.070, .996), (c.x-.014, .070, .996)], .019, 12, PA)
    for sd in (-1, 1):
        a, b = V((c.x+.0275, sd*.222, 1.0035)), V((c.x+.054, sd*.325, .982)); s.tube([a, a+(b-a)*.06, b-(b-a)*.05, b], [.021,.0165,.0165,.019], 12, RB)
        q = V((c.x+.022, sd*.198, 1.008)); s.tube([q-V((.003, sd*.014, 0)), q+V((.003, sd*.012, -.002))], .020, 10, BK); pipe(s, [q+V((-.028, 0, -.004)), q+V((-.052, sd*.045, -.010)), q+V((-.030, sd*.125, -.024))], .0055, AL, .03, 6)
        pipe(s, [q+V((-.006, -sd*.008, .014)), q+V((-.020, sd*.030, .085)), q+V((-.006, sd*.085, .135))], .0048, BK, .03, 6)
    s.box((c.x-.018, .150, 1.020), (c.x+.018, .188, 1.044), BK); s.to('bars', smooth=True)
    s = Soup()
    for sd in (-1, 1):
        m = V((c.x+.016, sd*.300, 1.158)); d = V((1, -sd*.12, .03)).normalized(); s.tube([m-d*.016, m-d*.010, m, m+d*.002], [.030,.050,.053,.050], 18, BK); s.tube([m+d*.0022, m+d*.0032], .047, 18, CH)
    s.to('mirrors', smooth=True)
    s = Soup(); g = V((c.x-.055, 0, .985)); d = V((.55, 0, .84)).normalized(); s.tube([g-d*.040, g-d*.034, g, g+d*.006], [.030,.041,.045,.043], 20, BK); s.tube([g+d*.0062, g+d*.0070], .038, 20, LM); rod(s, g-d*.03, c, .008, BK); s.to('speedo', smooth=True)
    s = Soup(); pipe(s, [(c.x-.010, .168, 1.020), (c.x-.060, .100, .940), (AX(.80)-.060, .060, .800), (AX(.50)-.030, .085, .520), (LEG(.30)-.030, .100, .300)], .0042, BK, .08, 6); pipe(s, [(c.x-.010, -.168, 1.005), (c.x-.060, -.090, .930), (AX(.78)-.020, -.050, .800), (AX(.60)+.045, -.045, .600)], .0042, BK, .08, 6); s.to('cables', smooth=True)
def front_wheel():
    s = Soup()
    for sd in (-1, 1):
        s.tube([(LEG(.395), sd*.088, .395), (LEG(.390), sd*.088, .390), (LEG(.245), sd*.088, .245), (LEG(.215), sd*.088, .215)], [.0195,.0225,.0225,.019], 12, AL); s.box((-.022, sd*.072, RF-.020), (.020, sd*.101, RF+.022), AL); s.tube([(0, sd*.100, RF), (0, sd*.112, RF)], .012, 6, ST)
    s.box((.052, .066, RF+.030), (.098, .100, RF+.092), FR); s.to('fork_low', smooth=True)
    s = Soup(); P = [(-.074,-.012), (-.070,.012), (-.050,.024), (0,.030), (.050,.024), (.070,.012), (.074,-.012)]; R = moved(arc_strip(RF, 28, 158, P, 16), 0, RF+.012); grid(s, R, PA); grid(s, [[(x*.985, y*.96, RF+(z-RF)*.975) for x, y, z in r] for r in R][::-1], BK)
    for sd in (-1, 1): s.beam((LEG(.40)-.004, sd*.076, .400), (LEG(.50)-.030, sd*.070, .470), .004, .036, (1,0,0), BK)
    s.to('fender_front', smooth=True)
def rim(n, W, disc):
    s = Soup(); k = .052 if W < .12 else .057                # a cast wheel with three split spokes
    s.tube([(0, -k, 0), (0, -k+.006, 0), (0, -k*.5, 0), (0, k*.5, 0), (0, k-.006, 0), (0, k, 0)], [RIM+.004, RIM-.004, RIM-.016, RIM-.016, RIM-.004, RIM+.004], 30, WH, cap=False)
    s.tube([(0, k*.5, 0), (0, k*.5+.0005, 0)], RIM-.016, 30, WH, cap=False); s.tube([(0, -.045, 0), (0, -.040, 0), (0, .040, 0), (0, .045, 0)], [.022,.030,.030,.022], 16, WH)
    for i in range(3):
        for q in (-.20, .20):
            a = 2*math.pi*i/3+math.pi/2; d = V((math.cos(a), 0, math.sin(a))); e = V((-d.z, 0, d.x)); p0, p1 = d*.022+e*q*.045, d*(RIM-.014)+e*q*.36*RIM/.135*.6; s.beam(p0, p1, .030, .017, (0,1,0), WH)
    tire(s, RF if n == 'f' else RR_, W, RIM)
    if disc:
        r0, r1, y = .050, .088, .058; N = 30; ring = lambda r, yy: [(r*math.cos(a), yy, r*math.sin(a)) for a in frange(0, 2*math.pi, N)]; grid(s, [ring(r0, y), ring(r1, y), ring(r1, y+.004), ring(r0, y+.004), ring(r0, y)], ST)
        for i in range(5): a = 2*math.pi*i/5; s.beam((.018*math.cos(a), y-.004, .018*math.sin(a)), (.054*math.cos(a), y+.001, .054*math.sin(a)), .014, .005, (0,1,0), BK)
    else: s.tube([(0, .020, 0), (0, .050, 0), (0, .056, 0)], [.060,.060,.052], 24, AL)
    s.to('rim_'+n, smooth=True)
CR = (.885, .288); DR = (1.175, .250)                       # the front and the back pulley
def engine():
    """50 cc two-stroke: the cylinder stands up and leans forward, the belt case is the arm the back wheel hangs on. Left side = belt, right side = fan"""
    s = Soup(); O = stadium(*CR, .088, *DR, .076, 10); slab(s, O, -.060, -.098, AL, .006)                       # inner half of the belt case
    s.tube([(CR[0], -.062, CR[1]), (CR[0], .062, CR[1]), (CR[0], .066, CR[1])], [.066,.066,.060], 20, AL); s.tube([(DR[0]+.015, -.062, .235), (DR[0]+.015, -.045, .235)], .048, 18, AL)
    s.prism([(.775,.245), (.84,.225), (.86,.335), (.80,.315)], -.066, .066, AL); s.tube([(.80, -.072, .270), (.80, .072, .270)], .018, 12, AL); s.tube([(.80, -.0725, .270), (.80, .0725, .270)], .011, 12, RB)
    s.prism([(1.135,.300), (1.205,.305), (1.215,.345), (1.175,.350)], -.090, -.072, AL); bolt(s, (1.190, -.090, .330), (0,-1,0), .009, .010); s.to('engine_case', smooth=True)
    # cylinder and head: fins. u = along the bore
    c = V((CR[0]-.010, 0, CR[1]+.052)); u = V((-.36, 0, 1)).normalized(); e = V((u.z, 0, -u.x)); sq = lambda d, a, b, r=.012: [tuple(c+u*d+e*x+V((0, y, 0))) for x, y in [(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r),(-a+r,-b)]]
    def fin(s, d, h, a, b, m): P = sq(d, a, b)+sq(d+h, a, b); s.add(P, [tuple(range(8))[::-1], tuple(range(8, 16))]+[(i, (i+1)%8, 8+(i+1)%8, 8+i) for i in range(8)], m)
    s = Soup(); s.tube([c, c+u*.072], .029, 14, FR); [fin(s, .006+i*.0115, .0038, .046, .047, FR) for i in range(6)]; s.to('cylinder', smooth=True)
    s = Soup(); s.tube([c+u*.072, c+u*.108], .030, 12, AL); fin(s, .072, .007, .047, .048, AL); [fin(s, .084+i*.0095, .0036, .045-.002*i, .046-.002*i, AL) for i in range(4)]; p = c+u*.112; s.tube([p, p+u*.012, p+u*.0125, p+u*.030], [.009,.009,.006,.006], 6, WH); s.tube([p+u*.026, p+u*.046, p+u*.050+e*.018, p+u*.050+e*.040], .0095, 8, BK)
    for a in (-1, 1):
        for b in (-1, 1): bolt(s, c+u*.118+e*a*.030+V((0, b*.031, 0)), u, .006, .006)
    s.to('head', smooth=True)
    s = Soup(); C_ = (CR[0], CR[1]); O = [(CR[0]+.078*math.cos(a), CR[1]+.078*math.sin(a)) for a in frange(0, 2*math.pi, 24)[:-1]]; slab(s, O, .066, .104, BK, .010)
    for r in (.022, .038, .054): s.tube([(CR[0]+r*math.cos(a), .1045, CR[1]+r*math.sin(a)) for a in frange(0, 2*math.pi, 20)], .0022, 4, FR, cap=False)
    for i in range(6): a = math.pi*i/3; s.beam((CR[0]+.012*math.cos(a), .1045, CR[1]+.012*math.sin(a)), (CR[0]+.060*math.cos(a), .1045, CR[1]+.060*math.sin(a)), .004, .004, (0,1,0), FR)
    P = [tuple(c+u*d+e*x+V((0, .050+o, 0))) for d, x, o in ((.0,-.052,.030), (.0,.052,.030), (.112,.050,.010), (.112,-.050,.010))]; Q = [tuple(V(q)-V((0,.030 if i < 2 else .012,0))) for i, q in enumerate(P)]; s.add(P+Q, [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)], BK); s.to('fan_cover', smooth=True)
    # outside of the belt case, with a shallow panel and its bolts; the kick lever
    s = Soup(); O = stadium(*CR, .090, *DR, .078, 10); slab(s, O, -.098, -.150, BK, .016, 3); O2 = stadium(CR[0]+.012, CR[1], .052, DR[0]-.010, DR[1], .044, 8); slab(s, O2, -.149, -.1525, FR, .003)
    for a, b in ((CR[0]-.058, CR[1]+.056), (CR[0]-.048, CR[1]-.064), (CR[0]+.062, CR[1]+.074), (CR[0]+.10, CR[1]-.084), (DR[0]-.085, DR[1]+.084), (DR[0]+.045, DR[1]+.052), (DR[0]+.046, DR[1]-.050), (DR[0]-.07, DR[1]-.079)): s.tube([(a, -.096, b), (a, -.108, b)], .0105, 8, BK); bolt(s, (a, -.108, b), (0,-1,0), .006, .005)
    KB.word(s, 'SKEETER', (DR[0]-.065, -.1526, DR[1]-.012), (-1,0,0), (0,-1,0), .020, AL) if 0 else None; s.to('belt_cover', smooth=True)
    s = Soup(); k = V((1.015, -.152, .262)); s.tube([k, k+V((0,-.022,0))], .013, 12, ST); pipe(s, [k+V((0,-.018,0)), k+V((.040,-.020,.030)), k+V((.125,-.026,.055))], .0075, ST, .03, 8); pipe(s, [k+V((.122,-.018,.054)), k+V((.124,-.066,.056))], .0085, RB, .01, 8); s.to('kick_lever', smooth=True)
    # behind the cylinder: carburetor, rubber boot, air filter box over the belt case
    a = c+u*.030+e*.046; f = V((1, 0, .10)).normalized(); s = Soup(); s.tube([a, a+f*.030], .016, 10, FR); b = a+f*.030; s.tube([b, b+f*.044], .019, 12, AL); s.tube([b+f*.022-V((0,0,.036)), b+f*.022-V((0,0,.010))], [.016,.019], 12, AL); s.tube([b+f*.022, b+f*.022+V((0,0,.040)), b+f*.022+V((0,0,.044))], [.0145,.0145,.010], 12, AL); s.tube([b+f*.022+V((0,.012,.010)), b+f*.022+V((0,.030,.010))], .009, 8, ST); pipe(s, [b+f*.022+V((0,0,.042)), b+f*.022+V((-.01,-.005,.085)), (.86,-.045,.530)], .0042, BK, .03, 6); s.to('carb', smooth=True)
    s = Soup(); q = b+f*.044; pipe(s, [q, q+f*.030, (1.045, -.050, .408), (1.060, -.080, .405)], .0175, RB, .03, 10); O = [(1.035,.352), (1.245,.335), (1.272,.370), (1.255,.438), (1.190,.452), (1.050,.440)]; slab(s, O, -.085, -.148, BK, .010); [bolt(s, (x, -.148, z), (0,-1,0), .005, .004, ST) for x, z in ((1.055,.365),(1.245,.352),(1.070,.428),(1.235,.430))]; s.prism([(1.245,.380), (1.300,.392), (1.300,.412), (1.250,.415)], -.125, -.100, BK); s.to('airbox', smooth=True)
    # exhaust: out of the front of the cylinder, under the engine and along the right side
    a = c+u*.020-e*.046; s = Soup(); s.box(tuple(a-V((.006,.024,.018))), tuple(a+V((.006,.024,.018))), ST); P = bend([a, a+V((-.040,.004,-.030)), (.755, .050, .205), (.86, .112, .175), (.98, .132, .205), (1.06, .136, .255), (1.14, .138, .300)], .05, 5); n_ = len(P); R = [pw(i/(n_-1), (0,.0125), (.30,.0135), (.48,.017), (.72,.031), (.86,.032), (1,.020)) for i in range(n_)]; s.tube(P, R, 14, ST); s.to('exhaust_pipe', smooth=True)
    s = Soup(); d = V((1, .03, .25)).normalized(); p = V((1.135, .140, .298)); s.tube([p-d*.010, p, p+d*.018, p+d*.235, p+d*.250, p+d*.252], [.020,.034,.041,.041,.034,.018], 18, BK); s.tube([p+d*.250, p+d*.285], .0115, 10, ST); s.beam(p+d*.030+V((0,-.030,.030)), p+d*.110+V((0,-.012,.010)), .005, .030, (0,1,0), FR)
    for k in (.045, .205): s.tube([p+d*k, p+d*(k+.014)], .0422, 18, ST)
    s.to('muffler', smooth=True)
    s = Soup(); s.tube([(CR[0]+.085, .050, CR[1]+.045), (CR[0]+.165, .050, CR[1]+.035)], .021, 14, ST); s.box((CR[0]+.070, .036, CR[1]+.020), (CR[0]+.090, .064, CR[1]+.070), AL); s.to('starter', smooth=True)
def shock():
    a, b = V((1.190, -.084, .330)), V((1.090, -.084, .612)); d = (b-a).normalized(); s = Soup(); s.tube([a-d*.014, a+d*.012], .013, 10, FR); s.tube([a+d*.010, a+d*.120], .016, 12, FR); s.tube([a+d*.030, a+d*.038], .031, 16, FR); s.to('shock_low', smooth=True)
    s = Soup(); s.tube([a+d*.110, b], .0068, 8, CH); s.tube([b-d*.052, b-d*.042, b-d*.020], [.031,.031,.014], 16, FR); s.tube([b-d*.012, b+d*.012], .013, 10, FR); s.to('shock_top', smooth=True)
    s = Soup(); coil(s, a+d*.040, b-d*.052, .0265, .0042, 8, RD); s.to('spring', smooth=True)
# What each mesh hangs on: names of nodes in build_bike.py
FRAME = ['fr_A3Rd','fr_A3Ld','fr_A5Rd','fr_A5Ld','fr_B1Rd','fr_B1Ld','ls_L','ls_R','hd_B','hd_T','st_0','st_1','st_2','st_3']; BAR = ['bk_GL','bk_GR','su_L','su_R','sp_L','sp_R','hd_B','hd_T']; AXLE = ['fw_L','fw_R','fw_T']; SWING = ['rw_L','rw_R','en_T','en_F']
ON = {**{k: FRAME for k in ('shield','knee_panel','mask','lamp_front','blinkers_front','side_L','side_R','tail','lamp_rear','plate','floor','seat','grab_rail','frame','battery','fuel_tank','oil_tank','stand','shock_top')}, **{k: BAR for k in ('fork_top','bars','mirrors','speedo','cables')}, 'fork_low': AXLE+['sp_L','sp_R'], 'fender_front': AXLE+['sp_L','sp_R'],
      **{k: SWING for k in ('engine_case','cylinder','head','fan_cover','belt_cover','kick_lever','carb','airbox','exhaust_pipe','muffler','starter','shock_low')}, 'spring': ['rw_L','en_T','sh_L','st_2']}
RIMS = dict(f=(0, RF), r=(L, RR_))
COLORS = dict(paint_main=(.020,.145,.36), paint_lower=(.60,.61,.60), interior=(.022,.022,.025), wheel_paint=(.62,.62,.61), yellow=(.72,.40,.02))
def build():
    parts.clear(); T.MATS.update(COLORS); plastics(); seat(); frame(); steer(); front_wheel(); rim('f', WF, True); rim('r', WR, False); engine(); shock(); return parts
