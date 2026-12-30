"""The Kumo's engines and gearboxes: they lie across the car, belts on its right side, gearbox on its left. Our own shapes.
build() adds to body.parts: engine_<k>, head_<k>, intake_<k>, manifold_<k>, starter, trans_a4, trans_m5, cv_L, cv_R, radiator, battery, subframe, rack, tierod_*, arm_*, knuckle_*, strut_*, and what is at the back"""
import math, sys
import body as B, model as T
from body import Soup, V, frange, lerp, SIDES
from shape import WB, R
ST, FR, RB, BK, AL, CH, RD, WH, ER = 'steel', 'frame_black', 'rubber', 'black_trim', 'cast_metal', 'chrome', 'lamp_red', 'wheel_paint', 'engine_red'
FAMILY = {'224p': 'i4', '256p': 'v6', '306p': 'v6', '214d': 'd4'}
SPIN = {}                                                                # engine -> pulleys that turn with the crank, see ../truck/engines.py
def bolts(s, P, n, r=.009, h=.010, m=ST):
    for p in P: s.tube([V(p), V(p)+V(n)*h], r, 6, m)
def pulley(s, c, r, w=.022, m=ST, grooves=True):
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
    s = Soup(); C = [((-.005,.335),.070), ((.125,.45),.050), ((-.150,.52),.034), ((-.135,.36),.055)]; [pulley(s, (x,y1+.012,z), r) for (x,z), r in C]; SPIN[k] = [('p%03d' % round(r*1000), x, y1+.034, z, r) for (x,z), r in C]; s.to('engine_'+k)       # crank, power steering, alternator, A/C
    s = Soup(); s.tube([(-.155,y1-.14,.52), (-.155,y1+.012,.52)], .062, 16, AL); s.tube([(-.135,y1-.16,.36), (-.135,y1+.012,.36)], .055, 16, AL); s.tube([(.130,y1-.10,.45), (.130,y1+.012,.45)], .045, 12, ST); s.to('engine_'+k)
    # belt, round the four of them
    s = Soup(); L = [(.0,.262), (-.135,.302), (-.192,.36), (-.186,.52), (-.150,.556), (.125,.503), (.177,.45), (.065,.33)]; L = [V((x, y1+.023, z)) for x, z in L]; [s.beam(a, b, .020, .005, up=(0,1,0), m=RB) for a, b in zip(L, L[1:]+L[:1])]; s.to('engine_'+k)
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
    s = Soup(); C = [((0,.335),.072), ((.135,.40),.048), ((-.185,.52),.034), ((-.165,.35),.055), ((0,.575),.040)]; [pulley(s, (x,y1+.030,z), r) for (x,z), r in C]; SPIN[k] = [('p%03d' % round(r*1000), x, y1+.052, z, r) for (x,z), r in C]
    L = [(.0,.263), (-.165,.295), (-.220,.35), (-.219,.52), (-.185,.554), (0,.615), (.183,.41), (.06,.29)]; L = [V((x, y1+.041, z)) for x, z in L]; [s.beam(a, b, .020, .005, up=(0,1,0), m=RB) for a, b in zip(L, L[1:]+L[:1])]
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
    s.tube([(xh+.120,.07,.830), (xh+.120,.07,.845), (xh+.120,-.03,.845)], .034, 12, ST); s.tube([(xh+.03,.06,.700), (xh+.03,.41,.700)], .011, 8, RD); s.tube([(xh+.120,.40,.775), (xh+.120,y1+.012,.775)], .020, 10, ST); pulley(s, (xh+.120,y1+.012,.775), .042)
    s.beam((xh+.162,y1+.023,.770), (.177,y1+.023,.455), .020, .005, up=(0,1,0), m=RB); s.beam((xh+.085,y1+.023,.750), (.105,y1+.023,.500), .020, .005, up=(0,1,0), m=RB); s.to('intake_224pc', smooth=True)
    for k in ('256p', '306p'):
        s = Soup(); s.box((-.075,.05,.655), (.075,.385,.690), AL); s.prism([(-.085,.690), (.085,.690), (.108,.735), (.090,.790), (.036,.808), (-.036,.808), (-.090,.790), (-.108,.735)], .07, .37, AL)
        for i in range(8): y = lerp(.09, .35, i/7); s.prism([(-.092,.692), (.092,.692), (.116,.735), (.097,.796), (.038,.815), (-.038,.815), (-.097,.796), (-.116,.735)], y-.004, y+.004, AL)
        for b in (-1, 1): [s.tube([(b*.06,lerp(.10,.33,i/2)+.01*b,.665), (P(b,-.075,.29)[0],lerp(.10,.33,i/2)+.01*b,P(b,-.075,.29)[1])], .021, 8, AL) for i in range(3)]; s.tube([(b*.085,.07,.675), (b*.085,.36,.675)], .009, 8, CH)
        s.tube([(0,.07,.745), (0,-.05,.735)], .040, 14, ST); s.tube([(0,.37,.745), (0,.450,.745)], .020, 10, ST); pulley(s, (0,.450,.745), .046); s.beam((-.046,.461,.745), (-.040,.461,.590), .020, .005, up=(0,1,0), m=RB); s.beam((.046,.461,.745), (.040,.461,.590), .020, .005, up=(0,1,0), m=RB); s.to(f'intake_{k}c', smooth=True)
    # headers, and a turbo for the diesel
    for k in ('224p', '214d'):
        s = Soup(); s.box((xe-.008,.055,.622), (xe+.004,.415,.680), ST)
        for i, y in enumerate(Y): o = V((.018*(i % 2)-.009, .018*(i > 1)-.009, 0)); s.tube([(xe, y, .650), (xe-.060, y, .640), (xe-.092-.012*(i % 2), lerp(y,.235,.45), .530), V((xe-.075,.235,.360))+o, V((xe-.055,.225,.270))+o], .0205, 10, CH)
        s.tube([(xe-.060,.228,.290), (xe-.045,.215,.225), (xe-.02,.200,.198)], [.044,.040,.031], 14, CH); s.tube([(xe-.02,.20,.198), (.10,.15,.185), (.30,.12,.185)], .030, 12, ST); s.to(f'manifold_{k}_s', smooth=True)
    for q, m, r_ in (('t', ST, .060), ('t_s', CH, .072)):
        s = Soup()
        for y in Y: s.tube([(xe, y, .650), (xe-.055, y, .645)], .023, 10, ST)
        s.tube([(xe-.060,.06,.645), (xe-.060,.41,.645)], .030, 12, ST); c = V((xe-.085,.20,.735)); s.box((xe-.105,.225,.660), (xe-.055,.275,.700), ST); snail(s, c, (0,-1,0), (.3,0,.95), r_); s.tube([c+V((0,.070,0)), c+V((-.02,.110,-.02)), (xe-.085,.30,.50), (xe-.065,.235,.320), (xe-.02,.20,.205), (.10,.15,.185), (.30,.12,.185)], .028, 12, m)
        e = c+V((0,-.040,0))+V((.3,0,.95))*(r_*.55+.045); s.tube([e, e+V((.03,-.01,.045)), (at(0,.8)[0],.02,.850), (xh+.05,-.045,.830), (xh+.120,-.045,.775), (xh+.120,-.030,.767)], .025, 10, m if m == CH else AL); s.to('manifold_214d'+q, smooth=True)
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
    for k in ('a4', 'm5'):
        s = Soup(); a = k == 'a4'; s.tube([(0,.02,.40), (0,-.05,.40), (0,-.10,.395)], [.185,.180,.135], 20, AL); s.tube([(0,-.10,.395), (0,-.34 if a else -.30,.390), (0,-.38 if a else -.34,.385)], [.130,.115,.060] if a else [.100,.090,.055], 16, AL)
        s.tube([(.135,.06,.315), (.135,-.13,.315)], .095, 16, AL); s.tube([(.135,-.13,.315), (.135,-.17,.315)], [.060,.048], 14, AL)                                 # the differential lives in it
        if a: s.box((-.13,-.35,.225), (.09,-.06,.285), ST); s.tube([(-.06,-.25,.50), (-.06,-.25,.60)], .010, 8, RD)
        else: s.box((-.05,-.24,.48), (.05,-.12,.52), ST); s.tube([(0,-.18,.52), (0,-.18,.55)], .018, 8, BK)
        s.to('trans_'+k, smooth=True)
    s = Soup(); s.tube([(-.13,.03,.47), (-.13,-.12,.47)], .040, 14, BK); s.tube([(-.13,-.02,.515), (-.13,-.11,.515)], .022, 10, ST); s.to('starter', smooth=True)
def exhaust(name='exhaust', d=0.):
    """d: how much shorter, for the tail of the coupe"""
    s = Soup(); L = [(.30,.12,.185), (.60,.05,.200), (1.70,.04,.205), (2.05,.22,.215), (2.62,.42,.260), (2.95-d,.44,.300)]; s.tube(L, .025, 12, ST); s.tube([(.75,.05,.198), (1.02,.05,.198)], [.055,.055], 16, ST); s.tube([(2.98-d,.44,.300), (3.36-d,.44,.310)], .085, 18, ST)
    s.tube([(2.93-d,.44,.300), (3.00-d,.44,.300)], [.03,.085], 16, ST); s.tube([(3.36-d,.44,.310), (3.42-d,.44,.300), (3.80-d,.46,.262)], .022, 12, ST); s.to(name, smooth=True)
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
    exhaust()
    s = Soup(); s.box((2.02,-.60,.205), (2.44,.10,.375), FR); [s.beam((2.00,y,.200), (2.46,y,.200), .04, .006, m=ST) for y in (-.45,-.05)]; s.to('fuel_tank')
def build():
    for k in ('224p', '214d'): four(k, k[-1] == 'd')
    for k in ('256p', '306p'): six(k)
    gearbox(); under(); upgrades(); all_wheel_drive()
    import json, os; from engines import spin_marks; [spin_marks(q[4], 'y').to('spin_'+q[0]) for q in {q[0]: q for l in SPIN.values() for q in l}.values()]; json.dump(SPIN, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spin.json'), 'w'), indent=0); return B.parts
