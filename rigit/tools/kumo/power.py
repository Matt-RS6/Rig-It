"""The Kumo's engines and gearboxes: they lie across the car, belts on its right side, gearbox on its left. Our own shapes.
build() adds to body.parts: engine_<k>, head_<k>, intake_<k>, manifold_<k>, starter, trans_a4, trans_m5, cv_L, cv_R, radiator, battery, subframe, rack, tierod_*, arm_*, knuckle_*, strut_*, and what is at the back"""
import math, sys
import os, body as B, model as T
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import belt, bpy
def serp(part, y, *C): belt.loop(bpy, T, part, C, y, lambda a, b, c: (a, c, b), .026)      # the belt around these pulleys (x, z, radius), its middle at y
from body import Soup, V, frange, lerp, SIDES
from shape import WB, R
ST, FR, RB, BK, AL, CH, RD, WH, ER = 'steel', 'frame_black', 'rubber', 'black_trim', 'cast_metal', 'chrome', 'lamp_red', 'wheel_paint', 'engine_red'
FAMILY = {'224p': 'i4', '256p': 'v6', '306p': 'v6', '214d': 'd4'}
SPIN = {}                                                                # engine -> pulleys that turn with the crank, see ../truck/engines.py
def bolts(s, P, n, r=.009, h=.010, m=ST):
    for p in P: s.tube([V(p), V(p)+V(n)*h], r, 6, m)
def pulley(s, c, r, w=.030, m=ST, grooves=True):
    c = V(c); s.tube([c, c+V((0,w,0))], r, 22, m); s.tube([c+V((0,w,0)), c+V((0,w+.004,0))], [r*.55, r*.5], 14, BK); s.tube([c+V((0,w*.35,0)), c+V((0,w*.65,0))], r*1.012, 22, BK) if grooves else None
def four(k, diesel):
    """In line: y from .02 to .46, leaning back a little"""
    s = Soup(); y0, y1 = .02, .46; lean = .10; at = lambda x, z: (x+(z-.42)*lean, z)
    def slab(z0, z1, a0, b0, a1, b1, m, ya=y0, yb=y1):
        P = [at(a0,z0), at(b0,z0), at(b1,z1), at(a1,z1)]; s.prism(P, ya, yb, m)
    slab(.235, .315, -.115, .095, -.135, .120, BK); slab(.315, .420, -.135, .120, -.125, .115, FR if diesel else AL); slab(.420, .600, -.110, .100, -.105, .100, FR if diesel else AL)           # pan, crankcase, block
    for i in range(5): y = lerp(y0+.02, y1-.02, i/4); s.box((at(-.125,.5)[0], y-.006, .43), (at(-.105,.5)[0], y+.006, .59), FR if diesel else AL)
    s.to('engine_'+k, smooth=False)
    if not diesel: canister('oilfilter_4', (-.145,.35,.36), (-.215,.35,.35), .040)                                     # screwed on
    s = Soup(); C = [((-.005,.335),.070), ((.125,.45),.050), ((-.150,.52),.034), ((-.135,.36),.055)]; [pulley(s, (x,y1+.012,z), r) for (x,z), r in C]; SPIN[k] = [('p%03d' % round(r*1000), x, y1+.042, z, r) for (x,z), r in C]; serp('belt_'+k, y1+.027, *[(x, z, r) for (x,z), r in C]); s.to('engine_'+k)       # crank, power steering, alternator, A/C
    s = Soup(); s.tube([(-.155,y1-.14,.52), (-.155,y1+.012,.52)], .062, 16, AL); s.tube([(-.135,y1-.16,.36), (-.135,y1+.012,.36)], .055, 16, AL); s.tube([(.130,y1-.10,.45), (.130,y1+.012,.45)], .045, 12, ST); s.to('engine_'+k)
    s = Soup(); slab(.600, .705, -.120, .115, -.125, .120, AL); s.prism([at(-.125,.60), at(.12,.60), at(.12,.76), at(-.125,.76)], y1, y1+.045, BK); s.to('head_'+k)
    s = Soup()                                                             # two camshafts, one cover each
    for xc in (-.066, .060): x = at(xc, .73)[0]; s.prism([(x-.052,.705), (x+.052,.705), (x+.048,.752), (x+.030,.770), (x-.030,.770), (x-.048,.752)], y0+.004, y1-.004, BK if not diesel else AL)
    x = at(0,.72)[0]; s.box((x-.016, y0+.03, .705), (x+.016, y1-.05, .742), AL)
    for i in range(4): y = lerp(.09, .39, i/3); s.tube([(x,y,.74), (x,y,.768)], .014, 8, BK if not diesel else ST)
    s.tube([(at(.06,.77)[0], .40, .768), (at(.06,.77)[0], .40, .792)], .026, 12, BK); s.to('head_'+k, smooth=False)                                     # oil cap
    s = Soup(); xh = at(.12,.66)[0]                                                      # intake at the back, exhaust in front
    for i in range(4): y = lerp(.085, .385, i/3); s.tube([(xh, y, .655), (xh+.075, y, .690), (xh+.115, y, .745)], [.024,.022,.022], 10, AL)
    s.tube([(xh+.120,.04,.765), (xh+.120,.43,.765)], .040, 14, AL); s.tube([(xh+.120,.04,.765), (xh+.120,-.03,.765)], .032, 14, ST)
    if diesel: q = Soup(); q.box((-.02+xh, .10, .60), (xh+.06, .30, .64), ST); q.box((xh-.01,.30,.595), (xh+.05,.36,.645), AL); [q.tube([(xh+.02, .13+i*.05, .64), (at(0,.76)[0], lerp(.09,.39,i/3), .77)], .004, 5, CH) for i in range(4)]; q.to('inj_pump', smooth=True)
    else: s.tube([(xh+.03,.06,.700), (xh+.03,.41,.700)], .011, 8, CH)                      # fuel rail
    s.to('intake_'+k, smooth=True)
    s = Soup(); xe = at(-.125,.65)[0]
    for i in range(4): y = lerp(.085, .385, i/3); s.tube([(xe, y, .650), (xe-.055, y, .635), (xe-.080, lerp(y,.235,.55), .560), (xe-.070, .235, .470)], [.022,.021,.021,.026], 10, ST)
    s.tube([(xe-.070,.235,.49), (xe-.060,.235,.30), (xe-.02,.20,.20), (.10,.15,.185), (.30,.12,.185)], .028, 12, ST); s.to('manifold_'+k, smooth=True)
def six(k):
    """V6, 60 degrees: a bank towards the radiator, a bank towards the firewall"""
    s = Soup(); y0, y1 = .02, .42; big = k == '306p'; s.prism([(-.120,.235), (.110,.235), (.135,.330), (-.140,.330)], y0, y1, BK); s.prism([(-.140,.330), (.135,.330), (.120,.440), (0,.50), (-.120,.440)], y0, y1, AL)
    P = lambda b, a, h: (b*(math.sin(math.radians(30))*h+math.cos(math.radians(30))*a), .345+math.cos(math.radians(30))*h-math.sin(math.radians(30))*a)       # a across the bank, h along it
    for b in (-1, 1): s.prism([P(b,-.075,.10), P(b,.080,.10), P(b,.080,.245), P(b,-.075,.245)], y0+(.02 if b > 0 else 0), y1-(.0 if b > 0 else .02), AL)
    s.to('engine_'+k); canister('oilfilter_6', (-.150,.33,.32), (-.215,.33,.31), .038) if big else None
    s = Soup(); C = [((0,.335),.072), ((.135,.40),.048), ((-.185,.52),.034), ((-.165,.35),.055), ((0,.575),.040)]; [pulley(s, (x,y1+.030,z), r) for (x,z), r in C]; SPIN[k] = [('p%03d' % round(r*1000), x, y1+.060, z, r) for (x,z), r in C]; serp('belt_'+k, y1+.045, *[(x, z, r) for (x,z), r in C])
    s.tube([(-.185,y1-.13,.52), (-.185,y1+.03,.52)], .060, 16, AL); s.tube([(-.165,y1-.15,.35), (-.165,y1+.03,.35)], .055, 16, AL); s.tube([(.140,y1-.09,.40), (.140,y1+.03,.40)], .045, 12, ST); s.to('engine_'+k)
    s = Soup()
    for b in (-1, 1):
        o = .02 if b > 0 else 0; ya, yb = y0+o, y1-(.02-o); s.prism([P(b,-.078,.245), P(b,.083,.245), P(b,.083,.335), P(b,-.078,.335)], ya, yb, AL); s.prism([P(b,-.070,.335), P(b,.076,.335), P(b,.066,.385), P(b,-.060,.385)], ya+.008, yb-.008, BK if not big else AL)
        s.prism([P(b,-.08,.10), P(b,.085,.10), P(b,.085,.375), P(b,-.08,.375)], yb, yb+.028, BK); bolts(s, [(P(b,.002,.385)[0], lerp(ya+.05,yb-.05,i/2), P(b,.002,.385)[1]) for i in range(3)], (b*.5,0,.87), .012, .012)
    s.tube([(P(-1,.0,.385)[0], .08, P(-1,.0,.385)[1]), (P(-1,.0,.41)[0], .08, P(-1,.0,.41)[1])], .025, 12, BK); s.to('head_'+k)
    s = Soup(); s.box((-.075,.05,.655), (.075,.385,.735), AL if not big else ST); s.tube([(0,.06,.735), (0,.375,.735)], .062, 14, AL if not big else ST); s.tube([(.02,.05,.70), (.02,-.05,.70)], .034, 14, ST)
    for b in (-1, 1):
        for i in range(3): y = lerp(.10,.33,i/2)+.01*b; s.tube([(b*.06,y,.665), (P(b,-.075,.29)[0],y,P(b,-.075,.29)[1])], .021, 8, AL)
        s.tube([(b*.085,.07,.675), (b*.085,.36,.675)], .009, 8, CH)
    s.to('intake_'+k, smooth=True); s = Soup()
    for b in (-1, 1):
        p = lambda y, d=0.: V((P(b,.085+d,.29)[0], y, P(b,.085+d,.29)[1])); [s.tube([p(y), p(y,.045)], .022, 10, ST) for y in (.09,.21,.33)]; s.tube([p(.07,.05), p(.36,.05)], .026, 10, ST); q = p(.20,.05); s.tube([q, V((q.x+b*.012,.19,.36)), V((b*.16,.17,.22)), V((.10,.15,.185))], .025, 10, ST)
    s.tube([(.08,.15,.185), (.30,.12,.185)], .028, 12, ST); s.to('manifold_'+k, smooth=True)
def canister(p, a, b, r):
    s = Soup(); a, b = V(a), V(b); s.tube([a, a+(b-a)*.10, b-(b-a)*.12, b], [r*.8, r, r, r*.80], 16, WH); s.tube([a+(b-a)*.42, a+(b-a)*.58], r*1.015, 16, RD); s.to(p, smooth=True)
def snail(s, c, ax, out, r=.060):
    """a turbo: turbine, bearings, compressor on one shaft"""
    c, ax, out = V(c), V(ax), V(out); s.tube([c-ax*.075,c-ax*.070,c-ax*.026,c-ax*.022], [r*.75,r,r,r*.75], 16, FR); s.tube([c-ax*.03,c+ax*.02], r*.5, 10, ST); s.tube([c+ax*.012,c+ax*.016,c+ax*.062,c+ax*.068], [r*.8,r*1.06,r*1.06,r*.7], 16, AL); s.tube([c+ax*.066,c+ax*.092], r*.56, 12, AL); q = c+ax*.040+out*(r*.55); s.beam(q, q+out*.045, .046, .046, up=ax, m=AL)
def upgrades():
    y0, y1 = .02, .46; at = lambda x, z: (x+(z-.42)*.10, z); xh, xe = at(.12,.66)[0], at(-.125,.65)[0]; Y = [lerp(.085, .385, i/3) for i in range(4)]
    P = lambda b, a, h: (b*(math.sin(math.radians(30))*h+math.cos(math.radians(30))*a), .345+math.cos(math.radians(30))*h-math.sin(math.radians(30))*a)
    for k in ('224p', '214d'):                             # heads: the same casting, ported, with other covers
        d = k == '214d'; s = Soup()
        def slab(z0, z1, a0, b0, a1, b1, m, ya=y0, yb=y1): s.prism([at(a0,z0), at(b0,z0), at(b1,z1), at(a1,z1)], ya, yb, m)
        slab(.600, .705, -.120, .115, -.125, .120, AL); s.prism([at(-.125,.60), at(.12,.60), at(.12,.76), at(-.125,.76)], y1, y1+.045, BK)
        for xc in (-.066, .060): x = at(xc, .73)[0]; s.prism([(x-.052,.705), (x+.052,.705), (x+.048,.752), (x+.030,.770), (x-.030,.770), (x-.048,.752)], y0+.004, y1-.004, RD if not d else BK); [s.box((x+q-.003,y0+.02,.768), (x+q+.003,y1-.02,.776), AL) for q in (-.018,0,.018)]
        x = at(0,.72)[0]; s.box((x-.016, y0+.03, .705), (x+.016, y1-.05, .742), CH); s.tube([(at(.06,.77)[0], .40, .768), (at(.06,.77)[0], .40, .796)], .026, 12, CH); s.to(f'head_{k}_s')
    for k in ('256p', '306p'):
        s = Soup()
        for b in (-1, 1):
            o = .02 if b > 0 else 0; ya, yb = y0+o, .42-(.02-o); s.prism([P(b,-.078,.245), P(b,.083,.245), P(b,.083,.335), P(b,-.078,.335)], ya, yb, AL); s.prism([P(b,-.070,.335), P(b,.076,.335), P(b,.066,.385), P(b,-.060,.385)], ya+.008, yb-.008, RD)
            for q in (-.035,.0,.035): s.prism([P(b,q-.003,.384), P(b,q+.003,.384), P(b,q+.003,.393), P(b,q-.003,.393)], ya+.02, yb-.02, AL)
            s.prism([P(b,-.08,.10), P(b,.085,.10), P(b,.085,.375), P(b,-.08,.375)], yb, yb+.028, BK)
        s.tube([(P(-1,.0,.385)[0], .08, P(-1,.0,.385)[1]), (P(-1,.0,.41)[0], .08, P(-1,.0,.41)[1])], .025, 12, CH); s.to(f'head_{k}_s')
    # intakes: a throttle for every cylinder on the petrol fours, bigger plenums on the rest
    s = Soup()
    for y in Y: s.tube([(xh,y,.655), (xh+.065,y,.690), (xh+.100,y,.735)], [.025,.026,.027], 12, AL); s.tube([(xh+.100,y,.735), (xh+.118,y,.765)], .032, 12, ST); s.tube([(xh+.118,y,.765), (xh+.128,y,.785), (xh+.137,y,.800)], [.028,.030,.044], 14, CH)
    s.tube([(xh+.03,.06,.705), (xh+.03,.41,.705)], .012, 8, RD); s.tube([(xh+.135,.06,.752), (xh+.135,.41,.752)], .006, 6, CH); s.to('intake_224p_s', smooth=True)
    s = Soup()
    for y in Y: s.tube([(xh, y, .655), (xh+.075, y, .690), (xh+.115, y, .745)], [.028,.027,.027], 10, CH)
    s.tube([(xh+.125,.03,.775), (xh+.125,.44,.775)], .052, 16, CH); s.tube([(xh+.125,.03,.775), (xh+.125,-.03,.775)], .038, 14, RD); s.to('intake_214d_s', smooth=True)
    for k in ('256p', '306p'):
        s = Soup(); s.box((-.070,.05,.655), (.070,.385,.700), AL)
        for x in (-.045, .045): s.tube([(x,.05,.745), (x,.385,.745)], .048, 14, RD); s.tube([(x,.385,.745), (x,.395,.745)], .050, 14, CH)
        s.tube([(0,.05,.745), (0,-.05,.735)], .046, 14, CH)
        for b in (-1, 1): [s.tube([(b*.06,lerp(.10,.33,i/2)+.01*b,.675), (P(b,-.075,.29)[0],lerp(.10,.33,i/2)+.01*b,P(b,-.075,.29)[1])], .024, 8, CH) for i in range(3)]; s.tube([(b*.088,.07,.682), (b*.088,.36,.682)], .011, 8, RD)
        s.to(f'intake_{k}_s', smooth=True)
    # superchargers
    s = Soup(); [s.tube([(xh, y, .655), (xh+.070, y, .690)], .024, 10, AL) for y in Y]; s.box((xh+.055,.05,.680), (xh+.185,.41,.735), AL); s.prism([(xh+.050,.735), (xh+.190,.735), (xh+.200,.775), (xh+.180,.825), (xh+.060,.825), (xh+.040,.775)], .06, .40, AL)
    for i in range(8): y = lerp(.08, .38, i/7); s.prism([(xh+.044,.735), (xh+.196,.735), (xh+.207,.775), (xh+.184,.832), (xh+.056,.832), (xh+.033,.775)], y-.004, y+.004, AL)
    s.tube([(xh+.120,.07,.830), (xh+.120,.07,.845), (xh+.120,-.03,.845)], .034, 12, ST); s.tube([(xh+.03,.06,.700), (xh+.03,.41,.700)], .011, 8, RD); s.tube([(xh+.120,.40,.775), (xh+.120,y1+.046,.775)], .020, 10, ST); pulley(s, (xh+.120,y1+.046,.775), .042); pulley(s, (.125,y1+.046,.45), .048); serp('intake_224pc', y1+.061, (xh+.120,.775,.042), (.125,.45,.048)); s.to('intake_224pc', smooth=True)
    for k in ('256p', '306p'):
        s = Soup(); s.box((-.075,.05,.655), (.075,.385,.690), AL); s.prism([(-.085,.690), (.085,.690), (.108,.735), (.090,.790), (.036,.808), (-.036,.808), (-.090,.790), (-.108,.735)], .07, .37, AL)
        for i in range(8): y = lerp(.09, .35, i/7); s.prism([(-.092,.692), (.092,.692), (.116,.735), (.097,.796), (.038,.815), (-.038,.815), (-.097,.796), (-.116,.735)], y-.004, y+.004, AL)
        for b in (-1, 1): [s.tube([(b*.06,lerp(.10,.33,i/2)+.01*b,.665), (P(b,-.075,.29)[0],lerp(.10,.33,i/2)+.01*b,P(b,-.075,.29)[1])], .021, 8, AL) for i in range(3)]; s.tube([(b*.085,.07,.675), (b*.085,.36,.675)], .009, 8, CH)
        s.tube([(0,.07,.745), (0,-.05,.735)], .040, 14, ST); s.tube([(0,.37,.745), (0,.484,.745)], .020, 10, ST); pulley(s, (0,.484,.745), .046); pulley(s, (0,.484,.575), .040); serp(f'intake_{k}c', .499, (0,.745,.046), (0,.575,.040)); s.to(f'intake_{k}c', smooth=True)
    # headers, and a turbo for the diesel
    for k in ('224p', '214d'):
        s = Soup(); s.box((xe-.008,.055,.622), (xe+.004,.415,.680), ST)
        for i, y in enumerate(Y): o = V((.018*(i % 2)-.009, .018*(i > 1)-.009, 0)); s.tube([(xe, y, .650), (xe-.060, y, .640), (xe-.092-.012*(i % 2), lerp(y,.235,.45), .530), V((xe-.075,.235,.360))+o, V((xe-.055,.225,.270))+o], .0205, 10, CH)
        s.tube([(xe-.060,.228,.290), (xe-.045,.215,.225), (xe-.02,.200,.198)], [.044,.040,.031], 14, CH); s.tube([(xe-.02,.20,.198), (.10,.15,.185), (.30,.12,.185)], .030, 12, ST); s.to(f'manifold_{k}_s', smooth=True)
    for q, m, r_ in (('t', ST, .060), ('t_s', CH, .072)):                # the compressor breathes through the air box and blows into the intercooler up front, see air()
        for k in ('224p', '214d'):
            s = Soup()
            for y in Y: s.tube([(xe, y, .650), (xe-.055, y, .645)], .023, 10, ST)
            s.tube([(xe-.060,.06,.645), (xe-.060,.41,.645)], .030, 12, ST); c = V(TURBO['i4'][0]); s.box((xe-.105,.225,.660), (xe-.055,.275,.700), ST); snail(s, c, (0,-1,0), TURBO['i4'][1], r_)
            s.tube([c+V((0,.070,0)), c+V((-.02,.110,-.02)), (xe-.085,.30,.50), (xe-.065,.235,.320), (xe-.02,.20,.205), (.10,.15,.185), (.30,.12,.185)], .028, 12, m); s.to(f'manifold_{k}{q}', smooth=True)
        s = Soup(); c = V(TURBO['v6'][0])                                # V6: one turbo for each bank, the second one hangs between the back bank and the firewall
        for b in (-1, 1): p = lambda y, d=0.: V((P(b,.085+d,.29)[0], y, P(b,.085+d,.29)[1])); [s.tube([p(y), p(y,.045)], .022, 10, ST) for y in (.09,.21,.33)]; s.tube([p(.07,.05), p(.36,.05)], .026, 10, ST)
        r2 = r_*.95; c2 = V((.318,.205,.405)); s.box((.245,.190,.470), (.300,.250,.535), ST); s.tube([(.272,.220,.50), (.296,.238,.455), c2+V((0,.050,0))], .025, 10, ST); snail(s, c2, (0,-1,0), (-.25,0,1), r2)
        s.tube(smooth([c2+V((0,-.085,0)), c2+V((.0,-.125,.02)), (.315,.020,.56), (.275,-.085,.66), (.120,-.120,.700), (-.060,-.135,.715)]), .024, 12, BK)      # breathes through the air box, too
        o2 = V((-.25,0,1)).normalized(); e2 = c2+V((0,-.040,0))+o2*(r2*.55+.045); s.tube(smooth([e2, e2+o2*.05, (.240,.100,.640), (.120,-.070,.655), (-.120,-.085,.660), (-.300,-.020,.640), (-.420,.110,.585), (-.455,.215,.566)]), .021, 12, m)      # its air joins that of the first one in front of the intercooler
        s.tube(smooth([c2+V((0,.070,0)), c2+V((-.01,.100,-.05)), (.285,.240,.265), (.262,.150,.200), (.290,.122,.186)]), .025, 12, m); s.box((c.x-.02,.250,.515), (c.x+.075,.300,.555), ST); snail(s, c, (0,-1,0), TURBO['v6'][1], r_)
        s.tube(smooth([c+V((0,.070,0)), c+V((-.015,.105,-.03)), (-.345,.320,.42), (-.300,.270,.285), (-.215,.175,.215), (-.100,.140,.190), (.10,.140,.185), (.30,.12,.185)]), .028, 12, m); s.to('manifold_v6'+q, smooth=True)
    # camshafts: they lie about in the shop, on the engine nobody sees them
    for k, n, kk, pair in (('224p', 8, .050, 2), ('214d', 8, .050, 2), ('256p', 6, .056, 4), ('306p', 6, .056, 4)):
        s = Soup(); L = n*kk
        for j in range(pair):
            c = (j-(pair-1)/2)*.075; s.tube([(c,0,.03), (c,L+.05,.03)], .013, 10, ST); s.tube([(c,L+.045,.03), (c,L+.060,.03)], .036, 16, FR)
            for i in range(n): t = 2*math.pi*(i*3 % n)/n+j; o = V((math.cos(t), 0, math.sin(t)))*.008; y = .02+i*kk; s.tube([V((c,y,.03))+o, V((c,y+.016,.03))+o], .021, 12, AL)
        s.to('cams_'+k, smooth=True)
    s = Soup(); s.box((.405,.300,.640), (.436,.480,.770), FR); s.box((.397,.315,.655), (.405,.465,.755), AL); s.box((.378,.335,.670), (.397,.375,.740), BK); s.box((.378,.400,.670), (.397,.440,.740), BK); s.tube([(.386,.355,.670), (.380,.350,.600), (.330,.290,.560)], .012, 8, BK); s.to('ecu')
    s = Soup(); s.tube([(1.83,.30,.265), (1.97,.30,.265)], .027, 14, ST); s.tube([(1.78,.30,.265), (1.83,.30,.265)], .008, 8, CH); s.tube([(1.97,.30,.265), (2.03,.26,.275)], .008, 8, CH); [s.tube([(x,.30,.265), (x+.016,.30,.265)], .030, 14, RB) for x in (1.855,1.93)]; s.to('fuel_pump', smooth=True)
def cross(s, c, r=.026, m=ST): c = V(c); s.tube([c-V((.026,0,0)), c+V((.026,0,0))], r, 12, m); s.tube([c-V((0,r*1.15,0)), c+V((0,r*1.15,0))], r*.36, 8, BK); s.tube([c-V((0,0,r*1.15)), c+V((0,0,r*1.15))], r*.36, 8, BK)
def all_wheel_drive():
    """a bevel box behind the gearbox, a shaft back beside the tank, a coupling and a differential, two shafts out"""
    s = Soup(); s.box((.225,-.050,.232), (.345,.190,.330), AL); s.tube([(.345,.130,.282),(.392,.130,.282)], [.050,.036], 16, AL); s.tube([(.150,.050,.300),(.230,.050,.285)], [.066,.050], 16, AL); [s.box((x-.004,-.056,.238), (x+.004,.196,.336), AL) for x in (.250,.285,.320)]; s.to('coupler', smooth=True)
    s = Soup(); cross(s, (.415,.130,.282)); s.tube([(.440,.130,.282),(1.380,.130,.288)], .024, 14, ST); s.tube([(1.380,.130,.288),(1.440,.130,.288)], .042, 16, RB); s.box((1.390,.075,.312), (1.430,.185,.326), FR); s.tube([(1.440,.130,.288),(2.360,.130,.300)], .024, 14, ST); cross(s, (2.385,.130,.300)); s.to('driveshaft', smooth=True)
    s = Soup(); s.tube([(2.410,.130,.300),(2.425,.130,.300),(2.520,.120,.305),(2.545,.110,.308)], [.050,.072,.072,.050], 18, AL); s.tube([(2.540,.110,.308),(2.590,.080,.314),(2.720,.060,.316),(2.755,.060,.316)], [.052,.088,.088,.055], 18, AL); s.tube([(2.670,-.070,.316),(2.670,.190,.316)], .044, 14, AL); [s.box((2.60+i*.035,.0,.396), (2.607+i*.035,.13,.410), AL) for i in range(4)]; s.to('diff', smooth=True)
    for sd, n in SIDES: y0 = .190 if sd > 0 else -.070; s = Soup(); s.tube([(2.670,y0,.316),(2.670,sd*.610,R)], .014, 12, ST); s.tube([(2.670,y0+sd*.004,.316),(2.670,y0+sd*.070,.316)], [.044,.024], 14, RB); s.tube([(2.670,sd*.520,R),(2.670,sd*.605,R)], [.024,.046], 14, RB); s.to('rcv_'+n, smooth=True)
def gearbox():
    for k in ('a4', 'm5', 'm6'):
        s = Soup(); a = k == 'a4'; s.tube([(0,.02,.40), (0,-.05,.40), (0,-.10,.395)], [.185,.180,.135], 20, AL); s.tube([(0,-.10,.395), (0,-.34 if a else -.30 if k == 'm5' else -.335,.390), (0,-.38 if a else -.34 if k == 'm5' else -.375,.385)], [.130,.115,.060] if a else [.100,.090,.055] if k == 'm5' else [.108,.100,.070], 16, AL)
        s.tube([(.135,.06,.315), (.135,-.13,.315)], .095, 16, AL); s.tube([(.135,-.13,.315), (.135,-.17,.315)], [.060,.048], 14, AL)                                 # the differential lives in it
        if a: s.box((-.13,-.35,.225), (.09,-.06,.285), ST); s.tube([(-.06,-.25,.50), (-.06,-.25,.60)], .010, 8, RD)
        else: s.box((-.05,-.24,.48), (.05,-.12,.52), ST); s.tube([(0,-.18,.52), (0,-.18,.55)], .018, 8, BK)
        if k == 'm6': [s.tube([(0,y-.005,.392), (0,y+.005,.392)], .116, 16, AL) for y in (-.135,-.185,-.235,-.285)]; s.tube([(-.075,-.10,.47), (-.075,-.31,.465)], .034, 12, AL)          # ribs, and a shaft more
        s.to('trans_'+k, smooth=True)
    s = Soup(); s.tube([(-.13,.03,.47), (-.13,-.12,.47)], .040, 14, BK); s.tube([(-.13,-.02,.515), (-.13,-.11,.515)], .022, 10, ST); s.to('starter', smooth=True)
def tail(d): return lambda *P: [(x if x <= 2.95 else 2.95+(x-2.95)*(.85-d)/.85, y, z) for x, y, z in P]              # d: how much shorter, for the coupe
FRONT_PIPE = [(.30,.12,.185), (.60,.05,.200), (1.70,.04,.202), (2.05,.22,.202), (2.50,.38,.204), (2.86,.436,.212)]     # under the rear links and the sway bar, then up
def exhaust(name='exhaust', d=0.):
    s = Soup(); t = tail(d); s.tube(FRONT_PIPE+t((2.98,.44,.292)), .025, 12, ST); s.tube([(.75,.05,.198), (1.02,.05,.198)], [.055,.055], 16, ST); s.tube(t((3.00,.44,.300), (3.36,.44,.310)), .085, 18, ST)
    s.tube(t((2.96,.44,.292), (3.02,.44,.300)), [.03,.085], 16, ST); s.tube(t((3.36,.44,.310), (3.42,.44,.300), (3.80,.46,.262)), .022, 12, ST)
    for y in (.425, .505) if d else (): s.tube([(3.44,.455,.278), (3.52,y,.268), (3.56,y,.262)], .020, 10, ST); s.tube([(3.52,y,.264), (3.664,y,.264)], .034, 18, CH); s.tube([(3.660,y,.264), (3.665,y,.264)], .029, 18, BK)       # the coupe left the factory with two
    s.to(name, smooth=True)
def tip(s, t, y, r, n=.14): z = .322-r; s.tube(t((3.90-n,y,z+.004), (3.90,y,z)), r, 18, CH); s.tube(t((3.896,y,z), (3.901,y,z)), r*.86, 18, BK)        # just past the bumper, right under it
def loud_exhausts(d=0.):
    """What you can hang under it instead: sport (one small muffler, big tip), dual (one on each side), straight (none)"""
    t = tail(d); cat = lambda s: s.tube([(.75,.05,.198), (1.00,.05,.198)], .052, 16, ST)
    s = Soup(); s.tube(FRONT_PIPE+t((2.98,.44,.292)), .031, 14, ST); cat(s); s.tube(t((2.96,.44,.290), (3.03,.44,.300), (3.26,.44,.306), (3.32,.44,.304)), [.031,.068,.068,.031], 18, CH); s.tube(t((3.30,.44,.304), (3.45,.445,.290), (3.79,.46,.278)), .031, 14, ST); tip(s, t, .46, .046); s.to('exhaust_s', smooth=True)
    s = Soup(); s.tube(FRONT_PIPE+t((2.98,.44,.288)), .028, 14, ST); cat(s); s.tube(t((2.970,.43,.280), (3.02,.34,.290), (3.02,-.36,.296), (3.09,-.44,.298)), .024, 12, ST)
    for g in (1, -1): s.tube(t((2.97 if g > 0 else 3.07,g*(.44 if g > 0 else .425),.290 if g > 0 else .298), (3.08,g*.44,.300), (3.13,g*.44,.300), (3.36,g*.44,.306), (3.42,g*.44,.302)), [.026,.030,.070,.070,.026], 18, ST); s.tube(t((3.40,g*.44,.302), (3.79,g*.46,.286)), .026, 12, ST); tip(s, t, g*.46, .038)
    s.to('exhaust_d', smooth=True)
    s = Soup(); s.tube(FRONT_PIPE+t((2.98,.44,.292), (3.40,.44,.290), (3.82,.46,.272)), .034, 14, ST); [s.tube([(x,y,z), (x+.012,y,z)], .044, 14, FR) for x, y, z in ((1.20,.045,.203), (3.02,.44,.293))]; tip(s, t, .46, .052, .10); s.to('exhaust_x', smooth=True)
def sway_bars():
    """A bent rod from wheel to wheel, two clamps on the body, a link up to each strut. Thicker ones are painted, so that you see what is on"""
    for q, r, m in (('f', .0114, BK), ('f1', .0135, RD), ('f2', .0159, WH), ('r', .0083, BK), ('r1', .0110, RD), ('r2', .0127, WH)):
        s = Soup(); f = q[0] == 'f'; X, Z, Y = (.372, .380, .42) if f else (WB+.235, .314, .47); ax, az = (.075, .372) if f else (WB+.045, .385); sx, sy, sz = (.008, .590, .490) if f else (WB+.004, .592, .500)
        q_ = (X-.045, Y+.045 if f else .545)                 # the arm stays clear of a tire on full lock
        s.tube([(ax,-.560,az), (q_[0],-q_[1],Z+.004), (X,-Y-.012,Z), (X,-Y+.05,Z), (X,Y-.05,Z), (X,Y+.012,Z), (q_[0],q_[1],Z+.004), (ax,.560,az)], r, 12, m)
        for g in (1, -1): c = .30 if f else .36; s.box((X-.026, g*c-.024, Z-.022), (X+.026, g*c+.024, Z+.024), RB); s.box((X-.034, g*c-.016, Z-.028), (X+.034, g*c+.016, Z-.018), ST); s.tube([(ax,g*.572,az-.012), (sx,g*sy,sz)], .0065, 8, ST); s.tube([(ax,g*.556,az), (ax,g*.584,az)], .013, 10, RB); s.tube([(sx,g*(sy-.012),sz), (sx,g*(sy+.012),sz)], .013, 10, RB)
        s.to('sway_'+q, smooth=True)
def under():
    s = Soup()                                             # the front subframe: a cradle that carries engine, rack and arms
    for sd in (-1, 1): L = [V(p) for p in ((-.42,sd*.40,.225), (-.20,sd*.40,.200), (.22,sd*.38,.200), (.40,sd*.44,.255))]; [s.beam(a, b, .070, .050, m=FR) for a, b in zip(L, L[1:])]; [s.tube([(x,sd*y,z-.005), (x,sd*y,z+.055)], .030, 12, ST) for x, y, z in ((-.42,.40,.225), (.40,.44,.255))]
    s.beam((-.38,-.42,.215), (-.38,.42,.215), .075, .045, m=FR); s.beam((.27,-.42,.215), (.27,.42,.215), .11, .045, m=FR); s.beam((-.36,.08,.225), (.27,.08,.225), .06, .04, m=FR); [s.tube([(x,.08,.235), (x,.08,.295)], .036, 12, RB) for x in (-.34,.25)]; s.to('subframe')
    s = Soup(); s.tube([(.205,-.33,.300), (.205,.33,.300)], .026, 14, AL); [s.tube([(.205,sd*.33,.300), (.205,sd*.42,.300)], [.032,.022], 12, RB) for sd in (-1, 1)]; s.tube([(.205,-.24,.300), (.235,-.26,.39)], .022, 12, AL); [s.box((.185,y-.02,.235), (.225,y+.02,.328), ST) for y in (-.17,.20)]; s.to('rack', smooth=True)
    for sd, n in SIDES:
        s = Soup(); s.tube([(.205,sd*.40,.300), (.170,sd*.585,.300)], .008, 8, ST); s.tube([(.170,sd*.560,.300), (.170,sd*.600,.300)], .012, 8, ST); s.tube([(.165,sd*.600,.270), (.165,sd*.600,.312)], [.017,.012], 10, BK); s.to('tierod_'+n, smooth=True)
        s = Soup(); s.beam((-.17,sd*.36,.205), (.01,sd*.655,.195), .055, .028, m=FR); s.beam((.20,sd*.36,.205), (.01,sd*.655,.195), .060, .028, m=FR); [s.tube([(x-.035,sd*.36,.205), (x+.035,sd*.36,.205)], .028, 12, RB) for x in (-.17,.20)]; s.tube([(0,sd*.655,.180), (0,sd*.655,.240)], [.026,.014], 12, BK); s.to('arm_'+n, smooth=True)
        s = Soup(); s.prism([(-.05,.22), (.05,.22), (.075,.33), (.045,.44), (.030,.52), (-.030,.52), (-.045,.44), (-.075,.33)], sd*.615, sd*.655, FR); s.tube([(0,sd*.60,R), (0,sd*.70,R)], [.060,.052], 16, ST); s.beam((.05,sd*.632,.33), (.168,sd*.600,.300), .035, .020, m=FR); s.to('knuckle_'+n)
        s = Soup(); s.tube([(.004,sd*.605,.44), (.018,sd*.565,.62)], .030, 12, BK); s.tube([(.018,sd*.565,.62), (.030,sd*.540,.80)], .011, 8, CH); s.tube([(.016,sd*.575,.585), (.017,sd*.572,.598)], [.080,.084], 18, ST); s.tube([(.030,sd*.541,.795), (.031,sd*.538,.815)], [.078,.060], 18, BK)
        H = [V((.017+.013*t, sd*(.572-.032*t), .600+.195*t))+V((math.cos(2*math.pi*5*t), math.sin(2*math.pi*5*t), 0))*.068 for t in frange(0, 1, 60)]; s.tube(H, .0062, 5, BK); s.to('strut_'+n, smooth=True)
        s = Soup(); y0 = .10 if sd > 0 else -.17; s.tube([(.135,y0,.315), (.10,sd*.30,.315)], .014, 10, ST); s.tube([(.135,y0+sd*.01,.315), (.128,y0+sd*.09,.315)], [.046,.026], 14, RB); s.tube([(.10,sd*.28,.315), (0,sd*.60,R)], .014, 10, ST); s.tube([(.03,sd*.505,R), (0,sd*.60,R)], [.026,.050], 14, RB); s.to('cv_'+n, smooth=True)
        # at the back: two links across, one along, a strut
        s = Soup(); [s.beam((WB+x, sd*.20, .265), (WB+x*.9, sd*.615, .250), .035, .022, m=FR) for x in (-.13,.10)]; s.beam((WB-.55,sd*.60,.290), (WB-.02,sd*.620,.265), .030, .026, m=FR); [s.tube([(x-.02,sd*y,z), (x+.02,sd*y,z)], .022, 10, RB) for x, y, z in ((WB-.13,.20,.265), (WB+.10,.20,.265), (WB-.55,.60,.29))]; s.to('links_'+n, smooth=True)
        s = Soup(); s.prism([(WB-.06,.235), (WB+.06,.235), (WB+.07,.33), (WB+.035,.47), (WB-.035,.47), (WB-.07,.33)], sd*.610, sd*.650, FR); s.tube([(WB,sd*.60,R), (WB,sd*.69,R)], [.055,.048], 16, ST); s.to('rhub_'+n)
        s = Soup(); s.tube([(WB,sd*.605,.42), (WB+.010,sd*.575,.62)], .028, 12, BK); s.tube([(WB+.010,sd*.575,.62), (WB+.018,sd*.555,.85)], .010, 8, CH); s.tube([(WB+.008,sd*.580,.585), (WB+.009,sd*.578,.598)], [.076,.080], 18, ST); s.tube([(WB+.018,sd*.556,.835), (WB+.019,sd*.553,.855)], [.074,.058], 18, BK)
        H = [V((WB+.009+.009*t, sd*(.577-.021*t), .600+.235*t))+V((math.cos(2*math.pi*5.5*t), math.sin(2*math.pi*5.5*t), 0))*.064 for t in frange(0, 1, 64)]; s.tube(H, .0058, 5, BK); s.to('rstrut_'+n, smooth=True)
        s = Soup(); s.tube([(0,sd*.690,R), (0,sd*.700,R)], .135, 26, ST); s.tube([(0,sd*.688,R), (0,sd*.704,R)], .075, 18, BK); s.box((.07,sd*.655,R-.055), (.145,sd*.725,R+.055), AL); s.to('brake_F'+n)
        s = Soup(); s.tube([(WB,sd*.665,R), (WB,sd*.705,R)], .115, 24, FR); s.to('brake_R'+n)
    s = Soup(); s.beam((WB-.14,-.24,.275), (WB-.14,.24,.275), .05, .045, m=FR); s.beam((WB+.11,-.24,.275), (WB+.11,.24,.275), .05, .045, m=FR); [s.beam((WB-.14,y,.28), (WB+.11,y,.28), .04, .04, m=FR) for y in (-.22,.22)]; [s.beam((WB-.14,sd*.22,.28), (WB-.20,sd*.46,.33), .05, .04, m=FR) for sd in (-1, 1)]; [s.beam((WB+.11,sd*.22,.28), (WB+.16,sd*.46,.34), .05, .04, m=FR) for sd in (-1, 1)]; s.to('subframe_rear')
    s = Soup(); s.box((-.640,-.36,.270), (-.600,.36,.640), BK); s.box((-.645,-.39,.265), (-.595,-.36,.645), AL); s.box((-.645,.36,.265), (-.595,.39,.645), AL); s.beam((-.62,-.36,.655), (-.62,.36,.655), .045, .030, m=BK); s.tube([(-.62,.28,.665), (-.62,.28,.690)], .022, 12, CH)
    for y in (-.17,.17): s.tube([(-.575,y,.455), (-.572,y,.455)], .150, 20, BK); s.tube([(-.590,y,.455), (-.555,y,.455)], .040, 12, BK)
    s.to('radiator'); s = Soup(); s.box((-.52,-.52,.56), (-.34,-.29,.745), BK); s.box((-.525,-.525,.550), (-.335,-.285,.575), FR); [s.tube([(-.43,y,.745), (-.43,y,.762)], .010, 8, ST) for y in (-.47,-.34)]; s.box((-.525,-.42,.747), (-.335,-.40,.753), ST); s.to('battery')
    exhaust(); loud_exhausts(); sway_bars()
    s = Soup(); s.box((2.02,-.60,.205), (2.44,.10,.375), FR); [s.beam((2.00,y,.200), (2.46,y,.200), .04, .006, m=ST) for y in (-.45,-.05)]; s.to('fuel_tank')
def smooth(P, n=5):
    """A hose through these points, without corners"""
    P = [V(p) for p in P]; o = []; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for i in range(n): t = i/n; o.append(((b*2)+(c-a)*t+(a*2-b*5+c*4-d)*t*t+(b*3-a-c*3+d)*t**3)*.5)
    return o+[P[-1]]
def hose(s, P, r, m=RB, n=9, clamps=True):
    L = smooth(P); s.tube(L, r, n, m)
    for a, b in ((L[0], L[1]), (L[-1], L[-2])) if clamps else (): d = (b-a).normalized(); s.tube([a+d*.012, a+d*.022], r*1.18, 10, ST)
def cap(s, c, r, m=BK): c = V(c); s.tube([c, c+V((0,0,.016))], r, 14, m); s.tube([c+V((0,0,.016)), c+V((0,0,.022))], [r*.7, r*.6], 12, m)
def small_things():
    """What the subframe hangs on besides bolts (rigit_drop.as takes it off step by step), and what else is under the hood"""
    # coolant: to the radiator and back, and two for the heater
    s = Soup(); hose(s, [(-.597,.30,.605), (-.53,.285,.645), (-.43,.19,.705), (-.34,.07,.715), (-.23,-.015,.700), (-.12,-.030,.670), (-.055,.010,.655)], .0185); hose(s, [(-.597,-.33,.315), (-.50,-.31,.312), (-.38,-.17,.310), (-.27,-.02,.335), (-.15,.045,.385)], .0185)
    for d in (0, .042): hose(s, [(.045,-.030-d*.4,.655-d*.3), (.14,-.075-d*.6,.700), (.28,-.100-d,.705), (.405,-.110-d,.690)], .0105)
    s.tube([(-.075,.030,.655), (-.040,.010,.655)], .030, 12, AL); s.to('hoses', smooth=True)
    # fuel: two hard lines up the firewall, rubber from there to the rail. And the cables for throttle and gears
    s = Soup(); [s.tube([(.40,y,.28), (.392,y,.40), (.388,y,.690)], .0048, 6, ST) for y in (.185,.215)]; [s.box((.383,.172,z), (.396,.228,z+.012), BK) for z in (.44,.60)]; s.to('bay')
    s = Soup(); [hose(s, [(.388,y,.690), (.380,y,.735), (.330,y+.004,.768), (.270,y+.010,.765), (.215,y+.030,.735)], .0072) for y in (.185,.215)]; [s.tube([(.300,y+.006,.769), (.276,y+.008,.767)], .0115, 8, CH) for y in (.185,.215)]
    hose(s, [(.400,.090,.735), (.345,.080,.785), (.270,.020,.800), (.215,-.035,.780)], .0045, BK, 6, False); hose(s, [(.400,-.045,.560), (.330,-.090,.610), (.180,-.150,.630), (.040,-.185,.605), (-.010,-.200,.565)], .0062, BK, 6, False); s.to('fuel_line', smooth=True)
    s = Soup(); [hose(s, [(.388,y,.690), (.378,y,.735), (.364,y+.020,.760), (.352,y+.060,.745)], .0072, RB, 8, False) for y in (.185,.215)]; hose(s, [(.400,.090,.735), (.372,.060,.770), (.362,.000,.765)], .0045, BK, 6, False); s.to('fuel_line_off', smooth=True)
    # the engine's harness: from the computer over the engine to everything that has a plug
    s = Soup(); s.box((.352,.352,.674), (.380,.448,.728), BK); s.box((.346,.362,.684), (.353,.438,.718), WH); hose(s, [(.350,.400,.702), (.310,.408,.752), (.235,.425,.792), (.150,.420,.806), (.085,.350,.812), (.050,.210,.814), (.030,.070,.806), (-.012,-.020,.785), (-.055,-.100,.700), (-.075,-.170,.600)], .0125, BK, 8, False)
    for P in ([(.110,.390,.809), (.020,.425,.790), (-.080,.425,.700), (-.135,.400,.590)], [(.045,.180,.813), (.110,.160,.800), (.175,.160,.760)], [(.040,.120,.812), (.110,.090,.800), (.180,.075,.760)]): hose(s, P, .0065, BK, 6, False); q = V(P[-1]); s.box(q-V((.012,.012,.010)), q+V((.012,.012,.010)), WH)
    [s.tube([V(p)-V((0,.006,0)), V(p)+V((0,.006,0))], .0142, 8, ER) for p in ((.050,.210,.814), (.066,.290,.814), (.036,.110,.810))]; s.to('harness', smooth=True)
    s = Soup(); s.box((.336,.420,.752), (.364,.512,.796), BK); hose(s, [(.350,.415,.774), (.365,.330,.790), (.372,.230,.800), (.366,.130,.798), (.360,.050,.785)], .0125, BK, 8, False); s.to('harness_off', smooth=True)
    # a rod between the top of the engine and the strut tower keeps it from rocking
    s = Soup(); a, b = V((-.085,.350,.800)), V((-.085,.520,.812)); s.beam(a, b, .030, .018, m=AL); [(s.tube([p-V((0,0,.018)), p+V((0,0,.018))], .030, 14, AL), s.tube([p-V((0,0,.020)), p+V((0,0,.020))], .020, 12, RB), s.tube([p-V((0,0,.024)), p+V((0,0,.026))], .009, 6, ST)) for p in (a, b)]; s.to('top_mount')
    s = Soup(); s.box((-.125,.495,.735), (-.045,.560,.792), FR); s.to('bay')
    # steering shaft with its joint on the rack
    s = Soup(); j = V((.238,-.262,.405)); s.tube([j-V((.004,-.002,.030)), j], .017, 10, ST); s.beam(j-V((0,.024,0)), j+V((0,.024,0)), .012, .030, m=ST); s.beam(j-V((.020,0,-.012)), j+V((.020,0,.012)), .012, .030, m=ST); s.tube([j-V((.030,0,.012)), j-V((-.030,0,.012))], .007, 6, CH); s.tube([j+V((.006,-.004,.016)), (.415,-.340,.640)], .0105, 10, ST); s.to('steer_shaft', smooth=True)
    s = Soup(); s.tube([(.285,-.283,.468), (.415,-.340,.640)], .0105, 10, ST); s.beam((.285,-.303,.468), (.285,-.263,.468), .012, .030, m=ST); s.to('steer_shaft_off', smooth=True)
    for sd, n in SIDES:                      # strut to knuckle: a bracket, two big bolts
        s = Soup(); [s.beam((x,sd*.602,.440), (x+.006,sd*.594,.532), .055, .005, up=(1,0,0), m=BK) for x in (-.030,.036)]; s.to('strut_'+n)
        s = Soup()
        for z in (.462,.508): y = sd*(.625-.03*(z-.462)/.046); s.tube([(-.050,y,z), (.058,y,z)], .0075, 8, CH); s.tube([(-.058,y,z), (-.046,y,z)], .0145, 6, CH); s.tube([(.046,y,z), (.060,y,z)], .0145, 6, CH)
        s.to('strut_bolts_'+n)
    # ---- the rest of the bay
    s = Soup(); s.tube([(.405,-.385,.700), (.385,-.385,.700), (.335,-.385,.700), (.300,-.385,.700)], [.060,.098,.098,.045], 22, BK); s.tube([(.300,-.385,.700), (.165,-.385,.696)], .020, 12, AL); s.tube([(.165,-.385,.696), (.150,-.385,.696)], .024, 10, ST); s.box((.175,-.415,.718), (.285,-.355,.762), WH); cap(s, (.230,-.385,.762), .022); s.to('bay', smooth=True)     # brake booster, master cylinder and its tank
    s = Soup(); L = [(.200,-.385,.678), (.200,-.340,.650), (.340,-.320,.630), (.388,-.300,.620)]; s.tube(smooth(L+[(.390,-.05,.622), (.390,.24,.622), (.385,.50,.622), (.300,.555,.600), (.150,.565,.560), (.130,.590,.470)], 4), .0036, 5, ST); s.tube(smooth([(.250,-.385,.678), (.250,-.430,.650), (.240,-.520,.610), (.160,-.560,.560), (.130,-.590,.470)], 4), .0036, 5, ST); s.tube(smooth([(.225,-.385,.678), (.235,-.330,.640), (.350,-.310,.612), (.388,-.300,.590), (.392,-.290,.300)], 4), .0036, 5, ST)      # brake lines
    [s.box((.382,y-.010,.612), (.398,y+.010,.632), BK) for y in (-.20,.0,.32)]; s.to('bay')
    s = Soup(); s.box((-.325,-.555,.640), (-.160,-.450,.706), BK); s.box((-.330,-.560,.706), (-.155,-.445,.730), BK); s.box((-.300,-.535,.730), (-.190,-.470,.7325), WH); hose(s, [(-.16,-.50,.67), (-.10,-.44,.66), (-.02,-.40,.64), (.20,-.44,.60), (.39,-.46,.60)], .011, BK, 7, False); s.to('bay', smooth=True); s = Soup(); hose(s, [(-.40,-.47,.762), (-.36,-.50,.770), (-.31,-.51,.745), (-.28,-.505,.72)], .0068, ER, 7, False); hose(s, [(-.44,-.34,.762), (-.46,-.40,.785), (-.50,-.53,.745), (-.52,-.57,.66)], .0068, BK, 7, False); s.to('battery_cables', smooth=True)       # fuse box, battery cables
    s = Soup(); s.box((-.565,.420,.430), (-.430,.545,.640), WH); s.tube([(-.500,.485,.640), (-.505,.480,.705)], [.030,.022], 12, WH); cap(s, (-.505,.480,.705), .027, 'lamp_amber' if 'lamp_amber' in T.MATS else RD); s.tube([(-.440,.470,.455), (-.415,.470,.455)], .016, 10, BK); s.to('bay')                    # washer bottle
    s = Soup(); s.box((-.400,.455,.560), (-.275,.555,.680), WH); s.box((-.392,.4535,.570), (-.283,.4552,.612), RD); cap(s, (-.337,.505,.680), .026); s.to('bay'); s = Soup(); hose(s, [(-.400,.500,.665), (-.450,.440,.690), (-.560,.340,.692), (-.618,.285,.676)], .0058, RB, 6, False); s.to('hoses')                                              # what the radiator pushes over
    s = Soup(); s.box((-.690,-.050,.690), (-.640,.050,.722), ST); s.box((-.676,-.012,.722), (-.654,.012,.734), BK); [(s.tube([(-.655,y,.545), (-.672,y,.545)], [.016,.050], 16, BK)) for y in (.455,-.455)]; s.tube([(.402,.13,.735), (.372,.13,.735)], .040, 14, AL); s.box((.352,.10,.715), (.374,.20,.755), ST); s.to('bay')        # hood latch, horns, wiper motor
TURBO = {'i4': ((-.187,.20,.735), (-.75,0,.66)), 'v6': ((-.335,.215,.575), (-1,0,-.12))}                       # where it sits, which way it blows
BOX = (-.500, -.270, -.245, -.045)                                          # the air box: in front on the left, between battery and engine
THROTTLE = {'i4': [(.05,-.145,.785), (.180,-.140,.790), (.258,-.110,.774), (.264,-.030,.765)], 'itb': [(.05,-.150,.800), (.190,-.140,.825), (.268,-.060,.830), (.281,.045,.828)], 'i4c': [(.05,-.150,.815), (.180,-.145,.845), (.255,-.115,.848), (.264,-.030,.845)],
            'v6': [(-.110,-.165,.728), (-.030,-.160,.712), (.012,-.125,.702), (.020,-.050,.700)], 'v6h': [(-.110,-.165,.742), (-.040,-.160,.742), (-.006,-.125,.737), (0,-.050,.735)]}      # the last bit of the way into each intake
def bellows(s, a, b, r, n=4):
    a, b = V(a), V(b); [s.tube([a.lerp(b, (i+.2)/n), a.lerp(b, (i+.5)/n), a.lerp(b, (i+.8)/n)], [r*1.02,r*1.16,r*1.02], 14, RB) for i in range(n)]
def plenum(s):
    """The four throttles get their air out of one long box"""
    s.box((.232,.045,.796), (.330,.430,.850), BK); s.box((.228,.041,.812), (.334,.434,.820), CH); [s.box((.236,y,.850), (.326,y+.006,.854), BK) for y in (.12,.20,.28,.36)]
def air():
    """From the grille through the box with the filter to the throttle, or to the turbo; from there through the intercooler in front of the radiator"""
    x0, x1, y0, y1 = BOX; s = Soup()                                        # the lower half stays in the car, with its snorkel over the radiator
    for a, b in (((x0,y0,.575), (x1,y1,.582)), ((x0,y0,.575), (x0+.006,y1,.690)), ((x1-.006,y0,.575), (x1,y1,.690)), ((x0,y0,.575), (x1,y0+.006,.690)), ((x0,y1-.006,.575), (x1,y1,.690))): s.box(a, b, BK)
    s.beam((x0+.01,-.165,.655), (-.560,-.165,.708), .100, .034, up=(0,0,1), m=BK); s.beam((-.555,-.165,.708), (-.690,-.165,.708), .110, .032, up=(0,0,1), m=BK); s.box((-.694,-.225,.690), (-.688,-.105,.726), RB)
    [s.box((x,y0+.02,.545), (x+.03,y1-.02,.576), ST) for x in (x0+.03, x1-.06)]; s.to('bay')
    s = Soup(); s.box((x0-.006,y0-.006,.690), (x1+.006,y1+.006,.704), BK); s.prism([(x0+.004,.704), (x1-.004,.704), (x1-.014,.748), (x0+.030,.748)], y0+.004, y1-.004, BK); [s.box((lerp(x0+.045,x1-.04,i/4)-.004,y0+.02,.747), (lerp(x0+.045,x1-.04,i/4)+.004,y1-.02,.752), BK) for i in range(5)]
    [s.box((x-.010,y-.004,.676), (x+.010,y+.004,.712), CH) for x in (x0+.05, x1-.05) for y in (y0-.006, y1+.006)]; s.to('airlid')      # lid and clips
    for k, W in THROTTLE.items():
        r = .034; s = Soup(); a = V((x1-.012,-.150,.722)); m = V((x1+.050,-.150,.724)); s.tube([a, m], r*1.10, 16, AL); s.box((x1+.012,-.168,.755), (x1+.040,-.132,.772), BK)                   # the air meter
        L = [m, (-.150,-.150,.730 if k[0] == 'v' else .750)]+W; L_ = smooth(L); s.tube(L_, r, 14, BK); bellows(s, L_[1], L_[5], r); [s.tube([V(q)-d*.006, V(q)+d*.006], r*1.08, 14, ST) for q, d in ((L_[-2], (L_[-1]-L_[-2]).normalized()), (L_[1], (L_[2]-L_[1]).normalized()))]; plenum(s) if k == 'itb' else None; s.to('air_'+k, smooth=True)
        s = Soup(); L = [(-.722,-.335,.520), (-.715,-.330,.630), (-.670,-.315,.722), (-.560,-.285,.775), (-.420,-.268,.806), (-.260,-.255,.806), (-.140,-.215,.790)]+W; L_ = smooth(L); s.tube(L_, .025, 14, AL)                                              # cold side of the intercooler to the throttle
        for i in (6, 7, 26, 27, len(L_)-3): d = (L_[i+1]-L_[i]).normalized(); s.tube([L_[i], L_[i]+d*.036], .0285, 14, ER if i not in (7, 27) else ST) if i not in (7, 27) else None
        s.tube([L_[-2], L_[-1]], [.027, .034], 14, RB); plenum(s) if k == 'itb' else None; s.to('boost_'+k, smooth=True)
    for k, W in (('i4', [(-.385,-.040,.722), (-.372,.000,.745), (-.320,.030,.772), (-.245,.055,.772), (-.195,.080,.748), (-.187,.112,.735)]), ('v6', [(-.400,-.040,.716), (-.402,.000,.700), (-.385,.050,.640), (-.350,.085,.590), (-.335,.127,.575)])):       # to the turbo
        s = Soup(); L_ = smooth(W); s.tube(L_, .031, 14, BK); bellows(s, L_[1], L_[5], .031); s.tube([L_[-2], L_[-1]], .036, 14, ST); s.to('air_t'+k, smooth=True)
    for k, (c, o) in TURBO.items():
        for q, m, z0, z1, d, r_ in (('', AL, .375, .505, .040, .060), ('_s', CH, .335, .530, .058, .072)):
            s = Soup(); X0, X1 = -.700-d, -.700; s.box((X0+.006,-.300,z0+.006), (X1-.006,.300,z1-.006), BK); n = round((z1-z0)/.018)
            for i in range(n+1): z = lerp(z0, z1-.007, i/n); s.box((X0,-.300,z), (X1,.300,z+.007), AL)
            for g in (-1, 1): s.prism([(X0-.004,z0-.004), (X1+.004,z0-.004), (X1+.004,z1+.004), (X0-.004,z1+.004)], min(g*.300,g*.375), max(g*.300,g*.375), AL)
            [s.box((X1,y-.012,z1-.02), (-.640,y+.012,z1-.012), ST) for y in (-.25,.25)]; c_ = V(c); o_ = V(o).normalized(); e = c_+V((0,-.040,0))+o_*(r_*.55+.045)       # brackets; then the hot side
            W = [e, (-.330,.180,.800), (-.450,.300,.772), (-.560,.380,.745)] if k == 'i4' else [e, (-.455,.225,.565), (-.492,.330,.600), (-.520,.392,.690), (-.565,.396,.738)]; L_ = smooth(W+[(-.660,.380,.735), (-.712,.345,.660), (-.722,.338,.520)]); s.tube(L_, .025, 14, m)
            for i in (0, len(L_)-6): s.tube([L_[i], L_[i+1], L_[i+2]], .0285, 14, ER)
            s.to(f'ic_{k}{q}', smooth=False)
def build():
    for k in ('224p', '214d'): four(k, k[-1] == 'd')
    for k in ('256p', '306p'): six(k)
    gearbox(); under(); small_things(); upgrades(); all_wheel_drive(); air()
    import json, os; from engines import spin_marks; [spin_marks(q[4], 'y').to('spin_'+q[0]) for q in {q[0]: q for l in SPIN.values() for q in l}.values()]; json.dump(SPIN, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spin.json'), 'w'), indent=0); return B.parts
