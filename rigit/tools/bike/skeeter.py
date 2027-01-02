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
    s = Soup(); s.box((.655, -.060, .350), (.735, .070, .440), BK); s.box((.655, -.060, .440), (.735, .070, .447), FR); rod(s, (.675, -.035, .447), (.675, -.035, .458), .006, ST); rod(s, (.675, .045, .447), (.675, .045, .458), .006, RD); s.to('battery'); s = Soup(); s.box((.645, -.070, .340), (.745, .080, .349), FR); s.box((.645, -.070, .340), (.651, .080, .385), FR); rod(s, (.742, -.062, .345), (.795, -.085, .400), .006, FR); rod(s, (.742, .072, .345), (.795, .085, .400), .006, FR); s.to('tray')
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
ON = {**{k: FRAME for k in ('shield','knee_panel','mask','lamp_front','blinkers_front','side_L','side_R','tail','lamp_rear','plate','floor','seat','grab_rail','frame','battery','tray','fuel_tank','oil_tank','stand','shock_top')}, **{k: BAR for k in ('fork_top','bars','mirrors','speedo','cables')}, 'fork_low': AXLE+['sp_L','sp_R'], 'fender_front': AXLE+['sp_L','sp_R'],
      **{k: SWING for k in ('engine_case','cylinder','head','fan_cover','belt_cover','kick_lever','carb','airbox','exhaust_pipe','muffler','starter','shock_low')}, 'spring': ['rw_L','en_T','sh_L','st_2']}
RIMS = dict(f=(0, RF), r=(L, RR_))
COLORS = dict(paint_main=(.020,.145,.36), paint_lower=(.60,.61,.60), interior=(.022,.022,.025), wheel_paint=(.62,.62,.61), yellow=(.72,.40,.02))
def build():
    parts.clear(); T.MATS.update(COLORS); plastics(); seat(); frame(); steer(); front_wheel(); rim('f', WF, True); rim('r', WR, False); engine(); shock(); return parts
# ---------------------------------------------------------------- what the belt cover hides, and the parts you can buy
def inside():
    X = lambda p, y: (p[0], y, p[1])
    s = Soup(); cone = lambda c, y0, y1, r0, r1, m, n=22: s.tube([X(c, y0), X(c, y1)], [r0, r1], n, m)
    cone(CR, -.100, -.106, .052, .052, AL); cone(CR, -.106, -.116, .050, .024, AL); s.tube([X(CR, -.098), X(CR, -.146)], .009, 10, ST)
    cone(CR, -.140, -.134, .051, .051, AL); cone(CR, -.134, -.124, .049, .024, AL); s.tube([X(CR, -.140), X(CR, -.149)], .014, 6, ST)
    for i in range(12): a = 2*math.pi*i/12; s.beam((CR[0]+.022*math.cos(a), -.1405, CR[1]+.022*math.sin(a)), (CR[0]+.049*math.cos(a), -.1405, CR[1]+.049*math.sin(a)), .005, .003, (0,1,0), AL)
    s.to('variator', smooth=True); s = Soup(); cone = lambda c, y0, y1, r0, r1, m, n=22: s.tube([X(c, y0), X(c, y1)], [r0, r1], n, m)
    cone(CR, -.099, -.106, .054, .054, YE); cone(CR, -.106, -.116, .052, .024, AL); s.tube([X(CR, -.098), X(CR, -.146)], .009, 10, ST); cone(CR, -.140, -.134, .054, .054, AL); cone(CR, -.134, -.124, .052, .024, AL); s.tube([X(CR, -.140), X(CR, -.149)], .015, 6, YE); s.to('variator_sport', smooth=True)
    s = Soup()
    for i in range(6): a = 2*math.pi*(i+.5)/6; p = V((CR[0]+.034*math.cos(a), -.0985, CR[1]+.034*math.sin(a))); t = V((-math.sin(a), 0, math.cos(a)))*.0075; s.tube([p-t, p+t], .0072, 10, WD)
    s.to('rollers', smooth=True)
    s = Soup(); O = stadium(CR[0], CR[1], .030, DR[0], DR[1], .046, 12); I = stadium(CR[0], CR[1], .0225, DR[0], DR[1], .0385, 12); P = [[(x, y, z) for x, z in L] for L, y in ((O, -.1115), (O, -.1290), (I, -.1265), (I, -.1140), (O, -.1115))]; grid(s, [r+[r[0]] for r in P], RB); s.to('belt', smooth=True)
    s = Soup(); cone = lambda c, y0, y1, r0, r1, m, n=24: s.tube([X(c, y0), X(c, y1)], [r0, r1], n, m)
    cone(DR, -.101, -.105, .056, .056, AL); cone(DR, -.105, -.114, .054, .036, AL); cone(DR, -.126, -.133, .036, .054, AL); s.tube([X(DR, -.1335), X(DR, -.1340), X(DR, -.1480), X(DR, -.1495)], [.058,.062,.062,.056], 26, ST); s.tube([X(DR, -.1495), X(DR, -.1535)], .012, 6, ST)
    for i in range(8): a = 2*math.pi*i/8; s.tube([(DR[0]+.040*math.cos(a), -.1494, DR[1]+.040*math.sin(a)), (DR[0]+.040*math.cos(a), -.1500, DR[1]+.040*math.sin(a))], .007, 8, FR)
    s.to('clutch', smooth=True)
    s = Soup(); s.tube([X(DR, -.0985), X(DR, -.1005)], .050, 18, AL); s.tube([X(DR, -.098), X(DR, -.132)], .0085, 10, ST)
    for a in range(5): b = 2*math.pi*a/5; bolt(s, (DR[0]+.042*math.cos(b), -.1005, DR[1]+.042*math.sin(b)), (0,-1,0), .005, .004)
    s.to('gears', smooth=True)
    c = V((CR[0]-.010, 0, CR[1]+.052)); u = V((-.36, 0, 1)).normalized(); e = V((u.z, 0, -u.x)); s = Soup(); s.tube([c-u*.030, c+u*.018], .0075, 8, ST); s.tube([c+u*.010, c+u*.012, c+u*.046, c+u*.0475, c+u*.049], [.018,.020,.020,.018,.006], 18, AL)
    for d in (.037, .042): s.tube([c+u*d, c+u*(d+.0014)], .0206, 18, FR)
    s.to('piston', smooth=True)
def extras():
    """things to buy"""
    c = V((CR[0]-.010, 0, CR[1]+.052)); u = V((-.36, 0, 1)).normalized(); e = V((u.z, 0, -u.x)); sq = lambda d, a, b, r=.012: [tuple(c+u*d+e*x+V((0, y, 0))) for x, y in [(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r),(-a+r,-b)]]
    def fin(s, d, h, a, b, m): P = sq(d, a, b)+sq(d+h, a, b); s.add(P, [tuple(range(8))[::-1], tuple(range(8, 16))]+[(i, (i+1)%8, 8+(i+1)%8, 8+i) for i in range(8)], m)
    s = Soup(); s.tube([c, c+u*.072], .030, 14, AL); [fin(s, .005+i*.0115, .0042, .049, .050, AL) for i in range(6)]; s.to('cylinder_al', smooth=True)
    s = Soup(); s.tube([c+u*.072, c+u*.112], .031, 12, ER); fin(s, .072, .008, .049, .050, ER); [fin(s, .0845+i*.0085, .0036, .048, .049-.0015*i, ER) for i in range(5)]; p = c+u*.122; s.tube([p, p+u*.012, p+u*.0125, p+u*.030], [.009,.009,.006,.006], 6, WH); s.tube([p+u*.026, p+u*.046, p+u*.050+e*.018, p+u*.050+e*.040], .0095, 8, RD); s.to('head_race', smooth=True)
    a = c+u*.030+e*.046; f = V((1, 0, .10)).normalized(); s = Soup(); s.tube([a, a+f*.028], .019, 10, FR); b = a+f*.028; s.tube([b, b+f*.050], .024, 14, AL); s.tube([b+f*.025-V((0,0,.046)), b+f*.025-V((0,0,.012))], [.018,.022], 12, AL); s.tube([b+f*.025, b+f*.025+V((0,0,.056)), b+f*.025+V((0,0,.060))], [.019,.019,.013], 14, AL); s.tube([b+f*.025+V((0,0,.060)), b+f*.025+V((0,0,.072))], .006, 6, YE); pipe(s, [b+f*.025+V((0,0,.066)), b+f*.025+V((-.01,-.005,.105)), (.86,-.045,.540)], .0042, BK, .03, 6); s.to('carb_big', smooth=True)
    s = Soup(); q = b+f*.048; d = V((1, -.25, .16)).normalized(); s.tube([q, q+d*.014, q+d*.018, q+d*.085, q+d*.090], [.022,.024,.036,.027,.020], 16, RD); s.tube([q+d*.088, q+d*.096], .024, 14, CH); [s.tube([q+d*(.024+i*.010), q+d*(.027+i*.010)], .0362-.0013*i, 16, BK) for i in range(6)]; s.to('podfilter', smooth=True)
    a = c+u*.020-e*.046
    for n, P0, R0, can, m in (('pipe_sport', [a, a+V((-.040,.004,-.030)), (.755,.050,.205), (.86,.112,.172), (.97,.134,.196), (1.07,.140,.262), (1.17,.144,.345)], ((0,.0125),(.22,.014),(.42,.022),(.60,.042),(.74,.044),(.90,.026),(1,.012)), .20, ST), ('pipe_race', [a, a+V((-.042,.004,-.034)), (.752,.052,.195), (.87,.116,.158), (.99,.140,.185), (1.09,.146,.262), (1.16,.148,.360)], ((0,.0135),(.16,.016),(.36,.030),(.54,.052),(.68,.055),(.88,.030),(1,.011)), .15, FR)):
        s = Soup(); s.box(tuple(a-V((.006,.024,.018))), tuple(a+V((.006,.024,.018))), ST); P = bend(P0, .06, 6); N = len(P); s.tube(P, [pw(i/(N-1), *R0) for i in range(N)], 16, m); d = (P[-1]-P[-3]).normalized(); d = V((d.x*1.6, d.y, d.z*.7)).normalized(); p = P[-1]; s.tube([p, p+d*.020, p+d*.024, p+d*(.024+can), p+d*(.040+can)], [.014,.016,.031,.031,.016], 16, AL if n == 'pipe_race' else BK); s.tube([p+d*(.036+can), p+d*(.062+can)], .011, 10, ST)
        for k in (.030, .012+can): s.tube([p+d*k, p+d*(k+.010)], .0325, 16, ST)
        w = P[N*3//5]; s.beam(w+V((0,-.040,.040)), w+V((0,-.060,.090)), .005, .026, (0,1,0), FR); s.to(n, smooth=True)
    # bars
    cx = AX(.938); cc = V((cx, 0, .938)); uu = V((RAKE, 0, 1)).normalized()
    def bar(n, H, pad, tip):
        s = Soup(); s.tube([(AX(.862), 0, .862), (AX(.935), 0, .935)], .016, 12, FR); s.tube([cc-uu*.018, cc-uu*.016, cc+uu*.016, cc+uu*.018], [.022,.026,.026,.022], 12, AL); pipe(s, [(x, -y, z) for x, y, z in H[:0:-1]]+H, .0112, ST if pad else BK, .05, 10, 4)
        if pad: z = H[2][2]-.014; x = H[2][0]; rod(s, (x, -H[2][1]-.004, z), (x, H[2][1]+.004, z), .0065, ST, 8); s.tube([(x, -.085, z), (x, .085, z)], .024, 14, YE)
        for sd in (-1, 1):
            a_, b_ = V(H[-2]), V(H[-1]); a_ = b_+(a_-b_).normalized()*.108; b_ = b_+(b_-a_).normalized()*.012; a_.y *= sd; b_.y *= sd; s.tube([a_, a_+(b_-a_)*.06, b_-(b_-a_)*.05, b_], [.021,.0165,.0165,.019], 12, RB); q = a_+(a_-b_).normalized()*.020; s.tube([q-(b_-a_).normalized()*.012, q+(b_-a_).normalized()*.012], .020, 10, BK); pipe(s, [q+V((-.028,0,-.004)), q+V((-.052,sd*.045,-.010)), q+V((-.030,sd*.125,-.024))], .0055, AL, .03, 6)
        q = V(H[-2]); s.box((q.x-.030, .150, q.z+.010), (q.x+.006, .188, q.z+.036), BK); s.to(n, smooth=True)
    bar('bars_mx', [(cx, 0, .944), (cx, .070, .944), (cx+.010, .150, 1.062), (cx+.030, .215, 1.078), (cx+.070, .350, 1.052)], True, 0); bar('bars_drag', [(cx, 0, .944), (cx, .060, .944), (cx-.022, .110, .936), (cx-.020, .200, .922), (cx+.012, .300, .900)], False, 0)
    # seats, racks and boxes
    s = Soup(); X = [.645,.665,.70,.80,.90,1.0,1.10,1.20,1.29,1.315,1.325]; w = lambda x: pw(x, (.645,.075), (.70,.112), (.90,.128), (1.15,.122), (1.29,.098), (1.325,.075)); top = lambda x: pw(x, (.645,.676), (.70,.700), (.90,.704), (1.20,.716), (1.29,.732), (1.325,.722)); bot = lambda x: pw(x, (.645,.657), (.80,.662), (1.2,.680), (1.325,.702))
    R = [[(x, -w(x)*.92, bot(x)), (x, -w(x), lerp(bot(x), top(x), .5)), (x, -w(x)*.93, top(x)-.003), (x, -w(x)*.5, top(x)), (x, 0, top(x)), (x, w(x)*.5, top(x)), (x, w(x)*.93, top(x)-.003), (x, w(x), lerp(bot(x), top(x), .5)), (x, w(x)*.92, bot(x))] for x in X]; grid(s, R, IN); n = len(s.v); s.v += [V(p) for p in R[0]+R[-1]]; s.f += [tuple(range(n, n+9)), tuple(range(n+9, n+18))[::-1]]; s.m += [IN, IN]; s.to('seat_flat', smooth=True)
    s = Soup(); z = .792; pipe(s, [(1.14, -.112, .690), (1.22, -.125, z), (1.56, -.125, z), (1.56, .125, z), (1.22, .125, z), (1.14, .112, .690)], .0085, BK, .03); [rod(s, (1.25, y, z), (1.56, y, z), .006, BK, 8) for y in (-.062, 0, .062)]
    for x in (1.27, 1.42): rod(s, (x, -.125, z), (x, .125, z), .007, BK, 8)
    for sd in (-1, 1): rod(s, (1.34, sd*.066, .655), (1.46, sd*.120, z), .0075, BK, 8)
    s.to('rack', smooth=True)
    s = Soup(); a, b, z0, z1, W = 1.255, 1.565, .802, 1.050, .155; m = YE; s.box((a, -W, z0), (b, W, z0+.010), m)
    for z in (z0, z0+.085, z0+.165, z1-.022):
        for p, q in (((a, -W, z), (a+.010, W, z+.022)), ((b-.010, -W, z), (b, W, z+.022)), ((a, -W, z), (b, -W+.010, z+.022)), ((a, W-.010, z), (b, W, z+.022))): s.box(p, q, m)
    for x in frange(a, b-.012, 5): s.box((x, -W, z0), (x+.012, -W+.009, z1), m); s.box((x, W-.009, z0), (x+.012, W, z1), m)
    for y in frange(-W, W-.012, 5): s.box((a, y, z0), (a+.009, y+.012, z1), m); s.box((b-.009, y, z0), (b, y+.012, z1), m)
    s.to('crate')
    s = Soup(); a, b, z0, z1, W = 1.235, 1.595, .800, 1.075, .185; rr = lambda z, g: [(x*1., y, z) for x, y in [(a+.05-g,-W-g),(b-.05+g,-W-g),(b+g,-W+.05-g),(b+g,W-.05+g),(b-.05+g,W+g),(a+.05-g,W+g),(a-g,W-.05+g),(a-g,-W+.05-g)]]; L = [rr(z0, -.02), rr(z0+.02, 0), rr(z0+.150, .004), rr(z0+.152, .010), rr(z0+.172, .010), rr(z0+.174, .004), rr(z1-.03, -.004), rr(z1, -.035)]; grid(s, [r+[r[0]] for r in L], lambda i, j: FR if i in (2, 3, 4) else PA if i > 4 else BK); n = len(s.v); s.v += [V(p) for p in L[-1]+L[0]]; s.f += [tuple(range(n, n+8)), tuple(range(n+8, n+16))[::-1]]; s.m += [PA, BK]; s.box((a-.016, -.030, z0+.125), (a-.004, .030, z0+.190), CH) if 0 else None; s.box((b+.004, -.085, z0+.060), (b+.010, .085, z0+.100), RD); s.to('topbox', smooth=True)
    s = Soup(); x0, x1, z0, z1 = -.115, .125, .800, .985; W = .165; ring = lambda z, k: [((x0+x1)/2+(x-(x0+x1)/2)*k, y*k, z) for x, y in [(x0,-W+.04),(x0+.04,-W),(x1,-W),(x1,W),(x0+.04,W),(x0,W-.04)]]
    for z, k, r in ((z1, 1., .0055), (z1-.06, .96, .003), (z1-.12, .92, .003), (z0, .88, .004)): q = ring(z, k); s.tube(q+[q[0]], r, 6, ST)
    q, p = ring(z1, 1.), ring(z0, .88)
    for i in range(6):
        for t in frange(0, 1, 5)[:-1]: rod(s, V(q[i]).lerp(V(q[(i+1) % 6]), t), V(p[i]).lerp(V(p[(i+1) % 6]), t), .0022, ST, 4)
    for y in frange(-.10, .10, 5): rod(s, (p[0][0], y, z0), (p[2][0], y, z0), .0022, ST, 4)
    for sd in (-1, 1): rod(s, (x1-.01, sd*.060, z0+.02), (AX(.84)+.004, sd*.020, .845), .0055, BK, 8)
    s.to('basket', smooth=True)
    a, b = V((1.190, -.084, .330)), V((1.090, -.084, .612)); d = (b-a).normalized(); s = Soup(); s.tube([a+d*.110, b], .0068, 8, CH); s.tube([b-d*.052, b-d*.042, b-d*.020], [.031,.031,.014], 16, AL); s.tube([b-d*.012, b+d*.012], .013, 10, FR); g = b-d*.03+V((.045, 0, .012)); s.tube([g-V((.0,0,.040)), g-V((0,0,.037)), g+V((0,0,.037)), g+V((0,0,.040))], [.013,.017,.017,.013], 14, YE); rod(s, g+V((-.012,0,0)), b-d*.02, .006, ST, 6); s.to('shock_gas', smooth=True)
    s = Soup(); coil(s, a+d*.040, b-d*.052, .0265, .0048, 7, YE); s.to('spring_gas', smooth=True)
    for n, W in (('f', WF), ('r', WR)): street(n, W)
def ties():
    s = Soup()
    for a, b in (((.365, .245, .958), (.02, .46, .02)), ((1.16, .100, .640), (1.42, .46, .02))):
        for sd in (-1, 1):
            p, q = V((a[0], sd*a[1], a[2])), V((b[0], sd*b[1], b[2])); d = (q-p).normalized(); s.beam(p, q, .026, .003, (1, 0, 0), YE); m = p.lerp(q, .55); s.beam(m-d*.055, m+d*.055, .040, .030, (1, 0, 0), ST); s.beam(m-d*.02, m+d*.09, .012, .046, (1, 0, 0), BK); s.beam(q-d*.05, q+d*.01, .014, .020, (1, 0, 0), ST)
    s.to('ties')
def street(n, W):
    s = Soup(); k = .052 if W < .12 else .057; R = (RF if n == 'f' else RR_)-.002
    s.tube([(0, -k, 0), (0, -k+.006, 0), (0, -k*.5, 0), (0, k*.5, 0), (0, k-.006, 0), (0, k, 0)], [RIM+.004, RIM-.004, RIM-.016, RIM-.016, RIM-.004, RIM+.004], 30, FR, cap=False); s.tube([(0, k*.5, 0), (0, k*.5+.0005, 0)], RIM-.016, 30, FR, cap=False); s.tube([(0, -.045, 0), (0, -.040, 0), (0, .040, 0), (0, .045, 0)], [.022,.030,.030,.022], 16, FR)
    for i in range(6): a = 2*math.pi*i/6+math.pi/2; d = V((math.cos(a), 0, math.sin(a))); s.beam(d*.022, d*(RIM-.014), .020, .016, (0,1,0), FR)
    h = R-RIM; prof = [(-.40,RIM-.002), (-.47,RIM+h*.20), (-.50,RIM+h*.50), (-.46,RIM+h*.76), (-.34,R-h*.10), (-.18,R-h*.024), (0,R), (.18,R-h*.024), (.34,R-h*.10), (.46,RIM+h*.76), (.50,RIM+h*.50), (.47,RIM+h*.20), (.40,RIM-.002)]; grid(s, [[(r*math.cos(a), y*W, r*math.sin(a)) for y, r in prof] for a in frange(0, 2*math.pi, 36)], RB)
    if n == 'f':
        r0, r1, y = .050, .088, .058; ring = lambda r, yy: [(r*math.cos(a), yy, r*math.sin(a)) for a in frange(0, 2*math.pi, 30)]; grid(s, [ring(r0, y), ring(r1, y), ring(r1, y+.004), ring(r0, y+.004), ring(r0, y)], ST)
        for i in range(5): a = 2*math.pi*i/5; s.beam((.018*math.cos(a), y-.004, .018*math.sin(a)), (.054*math.cos(a), y+.001, .054*math.sin(a)), .014, .005, (0,1,0), BK)
    else: s.tube([(0, .020, 0), (0, .050, 0), (0, .056, 0)], [.060,.060,.052], 24, AL)
    s.to(f'rim_{n}s', smooth=True)
ON.update({k: SWING for k in ('variator','variator_sport','rollers','belt','clutch','gears','piston','cylinder_al','head_race','carb_big','podfilter','pipe_sport','pipe_race')}); ON.update({k: BAR for k in ('bars_mx','bars_drag')}); ON.update({k: FRAME for k in ('seat_flat','rack','crate','topbox','shock_gas')}); ON['basket'] = BAR; ON['ties'] = FRAME; ON['spring_gas'] = ON['spring']
RIMS.update(fs=RIMS['f'], rs=RIMS['r']); COLORS.pop('wheel_paint'); COLORS.pop('yellow')
_base = build
def build(): _base(); inside(); extras(); ties(); return parts
EXTRA = ['variator_sport','cylinder_al','head_race','carb_big','podfilter','pipe_sport','pipe_race','bars_mx','bars_drag','seat_flat','rack','crate','topbox','basket','shock_gas','spring_gas','rim_fs','rim_rs']
