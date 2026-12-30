"""What you bolt on the U1500 because you like it, or because the work asks for it: bumpers, a roof rack, what goes on a bed (shell, ladder rack,
roll bar, a camper to sleep in), side steps, other exhausts, wipers. Used by model.py. Coordinates as there: x to the back, y to the right, z up;
what stands on the bed is measured from the tail."""
import math
from dims import *

def make(M):
    Soup, V, PA, PB, CH, BK, ST, FR, RB, LM, RD, AM, AL, WH = M.Soup, M.V, M.PA, M.PB, M.CH, M.BK, M.ST, M.FR, M.RB, M.LM, M.RD, M.AM, M.AL, M.WH; GL = M.GL; lerp, frange, TAIL = M.lerp, M.frange, M.TAIL; BELT, RT = M.BELT, M.RT
    mir = lambda P, sd: [(x, sd*y, z) for x, y, z in P]
    # ---------------------------------------------------------------- bumpers. They hang on the same brackets as the plain ones
    def brackets(s, x, d, z):
        for y in (-.40, .40): s.beam((x-d*.16, y, z), (x, y, z), .06, .10, m=FR)
    s = Soup(); x = -.86; brackets(s, x, -1, .58); s.prism([(x, .50), (x-.05, .52), (x-.05, .66), (x, .68)], -.90, .90, BK)
    for sd in (-1, 1): s.tube(mir([(x-.02, .34, .56), (x-.10, .36, .62), (x-.115, .38, .84), (x-.10, .38, 1.02), (x-.08, .33, 1.08), (x-.075, .20, 1.09), (x-.075, 0, 1.09)], sd), .027, 10, BK, cap=False); s.tube(mir([(x-.112, .38, .74), (x-.10, .60, .735), (x-.07, .84, .74), (x-.02, .93, .76), (x+.03, .945, .74), (x+.03, .935, .60), (x-.02, .90, .56)], sd), .022, 8, BK)
    s.tube([(x-.115, -.38, .86), (x-.115, .38, .86)], .020, 8, BK); s.tube([(x-.114, -.38, .74), (x-.114, .38, .74)], .020, 8, BK); s.to('bumper_front_bull', smooth=True)
    s = Soup(); brackets(s, x, -1, .58)                                             # plate steel, a light bar in the middle, two round lamps
    P = [(x+.02, .46), (x-.09, .53), (x-.13, .62), (x-.12, .70), (x-.02, .74), (x+.02, .74)]; s.prism(P, -.55, .55, BK)
    for sd in (-1, 1):
        s.add([(a, sd*.55, b) for a, b in P]+[(a+.16, sd*.985, b+.03) for a, b in P], [(i, (i+1) % 6, 6+(i+1) % 6, 6+i) for i in range(6)]+[tuple(range(6, 12))], BK)
        s.tube([(x-.115, sd*.44, .665), (x-.150, sd*.44, .665)], .062, 18, CH); s.tube([(x-.150, sd*.44, .665), (x-.158, sd*.44, .665), (x-.163, sd*.44, .665)], [.054, .046, .024], 18, LM)
        s.beam((x-.10, sd*.22, .57), (x-.17, sd*.22, .575), .05, .028, m=RD); s.beam((x-.165, sd*.22, .545), (x-.165, sd*.22, .605), .05, .028, up=(1, 0, 0), m=RD)
    s.box((x-.150, -.30, .635), (x-.10, .30, .705), BK); s.box((x-.156, -.29, .643), (x-.149, .29, .697), LM); [s.box((x-.159, y-.003, .643), (x-.149, y+.003, .697), BK) for y in frange(-.29, .29, 10)]; s.to('bumper_front_bar', smooth=False)
    s = Soup(); x = .13; TAIL.update(('bumper_rear_step', 'bumper_rear_tube')); brackets(s, x, 1, .56)          # work truck: a tread along the top, a step down in the middle
    s.prism([(x-.14, .64), (x+.05, .64), (x+.05, .50), (x+.02, .47), (x-.14, .47)], .34, .985, CH); s.prism([(x-.14, .64), (x+.05, .64), (x+.05, .50), (x+.02, .47), (x-.14, .47)], -.985, -.34, CH); s.prism([(x-.14, .55), (x+.05, .55), (x+.05, .47), (x+.02, .44), (x-.14, .44)], -.34, .34, CH)
    for y0, y1, z in ((.37, .95, .641), (-.95, -.37, .641), (-.31, .31, .551)): s.box((x-.12, y0, z), (x+.035, y1, z+.005), BK); [s.box((x-.11, y, z+.004), (x+.025, y+.012, z+.010), ST) for y in frange(y0+.03, y1-.04, 8)]
    s.box((x+.045, -.09, .475), (x+.056, .09, .535), BK); [s.box((x+.048, sd*.66-.05, .535), (x+.058, sd*.66+.05, .565), RD) for sd in (-1, 1)]; s.to('bumper_rear_step')
    s = Soup(); brackets(s, x, 1, .56); s.tube([(x-.16, -.95, .62), (x-.05, -.93, .61), (x+.02, -.82, .60), (x+.03, -.70, .60), (x+.03, .70, .60), (x+.02, .82, .60), (x-.05, .93, .61), (x-.16, .95, .62)], .042, 12, BK); s.tube([(x+.02, -.62, .60), (x+.02, -.52, .49), (x+.02, .52, .49), (x+.02, .62, .60)], .030, 10, BK)
    s.box((x-.02, -.11, .44), (x+.03, .11, .60), BK); [s.tube([(x+.028, sd*.33, .60), (x+.074, sd*.33, .60)], .034, 12, RD) for sd in (-1, 1)]; s.to('bumper_rear_tube', smooth=True)
    # ---------------------------------------------------------------- roof rack: a basket on four feet
    for c, k in CABS.items():
        a, b = 1.30, XBK(k)-.24; s = Soup(); w = .60; z = RT+.055
        for x in ([a+.06, b-.06] if k < 2 else [a+.06, (a+b)/2, b-.06]): [s.beam((x, sd*w, RT+.005), (x, sd*w, z), .05, .03, up=(1, 0, 0), m=BK) for sd in (-1, 1)]; s.tube([(x, -w, z), (x, w, z)], .014, 8, BK)
        for h, r in ((z, .016), (z+.13, .016)): s.tube([(a, -w, h), (a-.0, w, h), (b, w, h), (b, -w, h), (a, -w, h)], r, 8, BK)
        for y in frange(-w+.12, w-.12, 5): s.beam((a, y, z+.004), (b, y, z+.004), .035, .012, m=BK)
        for x, y in [(a, y) for y in (-w, 0, w)]+[(b, y) for y in (-w, 0, w)]+[(x, sd*w) for x in frange(a, b, 2+k)[1:-1] for sd in (-1, 1)]: s.tube([(x, y, z), (x, y, z+.13)], .010, 6, BK)
        s.prism([(a-.10, z+.02), (a-.085, z+.02), (a+.01, z+.14), (a-.005, z+.14)], -w+.02, w-.02, BK); s.to('roof_rack_'+c, smooth=True)
    # ---------------------------------------------------------------- on the bed
    for b in PICKUP:
        L = BL(BEDS[b]); a = -L+.012; e = -.012; Z = [BELT+.004, 1.30, 1.655, 1.745]; Y = lambda z: lerp(.925, .765, (z-BELT)/.595); T = {'shell_'+b, 'rack_ladder_'+b, 'rollbar_'+b, 'camper_'+b}; TAIL.update(T)
        s, g = Soup(), Soup(); X = [a, a+.16]+([lerp(a+.16, e-.20, .5)-.03, lerp(a+.16, e-.20, .5)+.03] if L > 2 else [])+[e-.20, e]
        for sd in (-1, 1):
            o = Soup()
            for i in range(len(X)-1):
                for j in range(3):
                    q = [(X[i], sd*Y(Z[j]), Z[j]), (X[i+1], sd*Y(Z[j]), Z[j]), (X[i+1], sd*Y(Z[j+1]), Z[j+1]), (X[i], sd*Y(Z[j+1]), Z[j+1])]
                    (g if j == 1 and i % 2 == 1 else o).add(q, [(0, 1, 2, 3)], GL if j == 1 and i % 2 == 1 else PA)
            o.to('shell_'+b, solid=.012, face_dir=(0, sd, 0)); s.box((a, sd*.93-.012, BELT-.004), (e, sd*.93+.012, BELT+.022), BK)
        s.to('shell_'+b); r = Soup(); R_ = [(-Y(Z[3]), Z[3]), (-.70, 1.775), (-.35, 1.795), (.35, 1.795), (.70, 1.775), (Y(Z[3]), Z[3])]
        r.add([(x, y, z) for x in (a, e) for y, z in R_], [(i, i+1, 7+i, 6+i) for i in range(5)], PA); r.to('shell_'+b, solid=.012, face_dir=(0, 0, 1))
        for x, d in ((a, -1), (e, 1)):                                              # both ends: a frame with glass in it, the back one opens (well, it looks like it)
            w = Soup(); h = Z[1] if d < 0 else 1.215; t = 1.66; yy = lambda z: Y(z)-.10; o_ = [(-Y(Z[0]), Z[0]), (Y(Z[0]), Z[0]), (Y(Z[3]), Z[3]), (.35, 1.795), (-.35, 1.795), (-Y(Z[3]), Z[3])]; i_ = [(-yy(h), h), (yy(h), h), (yy(t), t), (.30, t), (-.30, t), (-yy(t), t)]
            w.add([(x, y, z) for y, z in o_]+[(x, y, z) for y, z in i_], [(i, (i+1) % 6, 6+(i+1) % 6, 6+i) for i in range(6)], PA); w.to('shell_'+b, solid=.012, face_dir=(d, 0, 0)); g.add([(x, y, z) for y, z in i_], [tuple(range(6))], GL)
        g.to('shell_'+b); s = Soup(); s.box((e+.002, -.09, 1.225), (e+.030, .09, 1.262), BK); s.box((e+.002, -.10, 1.712), (e+.020, .10, 1.738), RD); s.to('shell_'+b)
        s = Soup(); top = 1.90; f = a-.95; w = .80                                       # ladder rack: reaches over the cab
        for x in (a+.10, e-.12): [s.tube([(x, sd*.86, BELT), (x, sd*.86, 1.62), (x, sd*w, top-.03)], .024, 8, BK) for sd in (-1, 1)]; [s.box((x-.07, sd*.86-.05, BELT-.004), (x+.07, sd*.86+.05, BELT+.012), BK) for sd in (-1, 1)]; s.tube([(x, -w, top-.03), (x, w, top-.03)], .024, 8, BK)
        for sd in (-1, 1): s.tube([(f, sd*w, top), (e+.02, sd*w, top)], .024, 8, BK); s.tube([(a+.10, sd*.86, 1.30), (a+.55, sd*w, top)], .016, 6, BK); s.tube([(e-.12, sd*.86, 1.30), (e-.57, sd*w, top)], .016, 6, BK)
        for x in (f+.03, lerp(f, a, .55)): s.tube([(x, -w, top), (x, w, top)], .024, 8, BK)
        for sd in (-1, 1): s.tube([(f+.03, sd*(w-.02), top), (f+.03, sd*(w-.02), top+.09)], .016, 6, BK)
        s.to('rack_ladder_'+b, smooth=True)
        s = Soup()                                                                       # roll bar: two hoops, braced towards the tail
        for x, q in ((a+.16, .0), (a+.34, .05)): s.tube([(x, -.72, .70), (x, -.72, 1.55), (x, -.66, 1.72-q), (x, -.52, 1.80-q), (x, .52, 1.80-q), (x, .66, 1.72-q), (x, .72, 1.55), (x, .72, .70)], .034, 12, BK if q else CH)
        for sd in (-1, 1): s.tube([(a+.34, sd*.70, 1.62), (a+1.02, sd*.72, .78)], .028, 10, BK); s.box((a+.10, sd*.72-.06, .69), (a+.42, sd*.72+.06, .705), BK); s.box((a+.95, sd*.72-.05, .69), (a+1.09, sd*.72+.05, .80), BK); [s.tube([(a+.12, sd*y, 1.865), (a+.20, sd*y, 1.865)], .055, 14, BK) for y in (.18, .42)]; [s.tube([(a+.115, sd*y, 1.865), (a+.105, sd*y, 1.865)], [.048, .036], 14, LM) for y in (.18, .42)]
        s.to('rollbar_'+b, smooth=True)
        if b == 'short': continue
        s, g = Soup(), Soup(); W = .985; H = 2.32; lo = BELT+.012; nose = a-1.12; ov = 1.86            # camper: over the sides of the bed, and a berth above the cab
        S = [(a, lo), (e, lo), (e, H-.04), (e-.05, H), (nose+.12, H), (nose, H-.12), (nose, ov+.05), (nose+.05, ov), (a, ov)]
        for sd in (-1, 1): s.add([(x, sd*W, z) for x, z in S], [(0, 1, 2, 3, 4, 8), (4, 5, 6, 7, 8)] if sd > 0 else [(8, 4, 3, 2, 1, 0), (8, 7, 6, 5, 4)], WH)
        for i in range(len(S)):
            (x0, z0), (x1, z1) = S[i], S[(i+1) % len(S)]; s.add([(x0, -W, z0), (x1, -W, z1), (x1, W, z1), (x0, W, z0)], [(0, 1, 2, 3)], WH)
        s.to('camper_'+b, solid=.018, face_dir=None); s = Soup()                       # walls with an inside; in there a bunk, a kitchen cabinet and a curtain rail
        s.box((-1.98, -.74, .70), (-.09, -.03, 1.05), M.WD); s.box((-1.98, -.75, 1.05), (-.08, -.02, 1.165), PB); s.box((-1.96, -.70, 1.165), (-1.66, -.08, 1.225), WH); s.box((-1.98, .33, .70), (-1.02, .75, 1.52), M.WD); s.box((-2.0, .31, 1.52), (-1.0, .96, 1.55), ST); s.tube([(-1.60, .62, 1.55), (-1.60, .62, 1.59)], .09, 14, BK); s.box((a+.03, -.95, 1.84), (a+.05, .95, 1.87), CH)
        for sd in (-1, 1):
            y = sd*(W+.004); s.box((a+.01, y-.004, 1.30), (e-.01, y+.004, 1.42), PA); s.box((nose+.10, y-.004, 1.93), (a+.02, y+.004, 1.99), PA)
            for x0, x1, z0, z1 in ((a+.30, a+.92, 1.62, 2.02), (nose+.34, a-.22, 2.05, 2.22)): s.box((x0-.025, y-.006, z0-.025), (x1+.025, y+.006, z1+.025), BK); g.box((x0, y-.008, z0), (x1, y+.008, z1), GL)
            for x in (nose+.09, e-.08): s.box((x-.03, y-.010, H-.10), (x+.03, y+.010, H-.07), AM if x < a else RD)
            [s.beam((x, sd*.88, BELT-.02), (x, sd*.88, lo+.01), .05, .05, up=(1, 0, 0), m=ST) for x in (a+.2, e-.2)]
        s.box((e, -.32, lo+.02), (e+.012, .30, 2.17), BK); s.box((e+.010, -.29, lo+.04), (e+.020, .27, 2.14), WH); g.box((e+.018, -.16, 1.72), (e+.024, .14, 2.02), GL); s.box((e+.018, .19, 1.62), (e+.045, .23, 1.70), CH); s.tube([(e+.012, -.42, 1.40), (e+.045, -.42, 1.42), (e+.045, -.42, 1.90), (e+.012, -.42, 1.92)], .012, 6, CH)
        s.box((nose-.004, -.60, 2.02), (nose+.01, .60, 2.17), BK); g.box((nose-.008, -.57, 2.04), (nose+.006, .57, 2.15), GL); s.box((a+.55, -.20, H), (a+.95, .20, H+.05), WH); s.box((a+.53, -.22, H), (a+.97, .22, H+.012), BK)
        s.to('camper_'+b); g.to('camper_'+b)
    # ---------------------------------------------------------------- side steps, as long as the doors
    for c, x1 in [(c, XBK(k)-.05) for c, k in CABS.items()]+[(c, AX(n)-.53) for c, n in SUVS.items()]:
        x0 = .62; s = Soup(); t = Soup(); doors = [1.30]+([2.35] if c in ('crew', 'suv4', 'suvx') else [])
        for sd in (-1, 1):
            s.tube(mir([(x0, .80, .40), (x0+.05, .90, .355), (x0+.14, .945, .345), (x1-.14, .945, .345), (x1-.05, .90, .355), (x1, .80, .40)], sd), .034, 12, CH); [s.box((x-.20, sd*.945-.030, .374), (x+.20, sd*.945+.030, .383), BK) for x in doors]
            t.box((x0+.02, sd*.80, .350), (x1-.02, sd*.985, .372), BK); t.box((x0+.05, sd*.83, .371), (x1-.05, sd*.965, .377), AL); [t.box((x0+.06, sd*y, .376), (x1-.06, sd*(y+.008), .381), BK) for y in (.855, .885, .915, .945)]
            for x in frange(x0+.18, x1-.18, 2): [q.beam((x, sd*.60, .43), (x, sd*.88, .35), .045, .02, m=FR) for q in (s, t)]
        s.to('steps_tube_'+c, smooth=True); t.to('steps_board_'+c)
    # ---------------------------------------------------------------- exhausts. The plain and the sport one are in model.py
    for n in range(4):
        e = XR(n); s = Soup(); s.tube([(.66, .24, .352), (1.30, .23, .31), (e-2.12, .23, .31)], .032, 8, ST); s.tube([(e-2.13, .23, .315), (e-2.09, .23, .315), (e-1.70, .23, .315), (e-1.66, .23, .315)], [.04, .088, .088, .04], 12, AL)
        r = [(e-1.66, .23, .315), (e-1.38, .25, .42), (e-1.24, .26, .52), (e-.92, .27, .53), (e-.66, .45, .45), (e-.38, .78, .41), (e-.29, .975, .405)]; s.tube(r, .028, 8, ST)
        s.tube([(e-1.67, .22, .30), (e-1.62, .05, .285), (e-1.55, -.17, .30)]+[(x, -y, z) for x, y, z in r[1:]], .028, 8, ST)                                                         # over to the other side, below the driveshaft
        for sd in (-1, 1): s.tube([(e-.36, sd*.82, .409), (e-.27, sd*1.00, .404)], [.034, .040], 12, CH); s.tube([(e-.2702, sd*.9995, .404), (e-.2695, sd*1.0015, .404)], .034, 12, BK)
        s.to('exhaust_d_%d' % n, smooth=True)
        s = Soup(); s.tube([(.66, .24, .352), (1.30, .23, .31), (e-2.24, .23, .31)], .034, 8, ST); s.tube([(e-2.25, .23, .313), (e-2.22, .23, .313), (e-1.90, .23, .313), (e-1.87, .23, .313)], [.036, .066, .066, .036], 12, CH); s.tube([(e-1.88, .23, .313), (e-1.80, .27, .30), (e-1.72, .48, .275), (e-1.66, .80, .275)], .034, 10, CH)
        for d in (-.048, .048): s.tube([(e-1.70+d*.4, .70, .276), (e-1.655+d, .84, .276), (e-1.63+d, 1.00, .276)], [.030, .036, .040], 12, CH); s.tube([(e-1.6302+d, .9995, .276), (e-1.6295+d, 1.0015, .276)], .034, 12, BK)
        s.to('exhaust_x_%d' % n, smooth=True)
    for k in range(3):                                                              # stacks: up through the front corners of the bed
        x = XBK(k)+.17; s = Soup(); s.tube([(.66, .24, .352), (1.10, .23, .29), (x-.30, .23, .275)], .036, 8, ST); s.tube([(1.20, .23, .285), (1.23, .23, .285), (1.60, .23, .280), (1.63, .23, .280)], [.036, .075, .075, .036], 12, AL)
        for sd in (-1, 1):
            s.tube([(x-.32, .22, .275), (x-.16, lerp(.22, sd*.66, .45), .268), (x-.04, sd*.60, .275), (x, sd*.665, .34), (x, sd*.665, .72)], .036, 10, ST); s.tube([(x, sd*.665, .70), (x, sd*.665, 1.02)], .040, 14, CH); s.tube([(x, sd*.665, 1.00), (x, sd*.665, 1.03), (x, sd*.665, 1.66), (x, sd*.665, 1.69)], [.042, .064, .064, .042], 16, CH)
            for z in frange(1.10, 1.60, 7): s.tube([(x, sd*.665, z), (x, sd*.665, z+.014)], .0655, 16, BK)
            s.tube([(x, sd*.665, 1.68), (x, sd*.665, 1.96), (x+.03, sd*.665, 2.03), (x+.11, sd*.665, 2.09)], .044, 14, CH); s.tube([(x+.1095, sd*.665, 2.0896), (x+.1125, sd*.665, 2.0918)], .038, 14, BK); s.box((x-.09, sd*.665-.09, .690), (x+.09, sd*.665+.09, .700), BK)
        s.to('exhaust_k_%d' % k, smooth=True)
    # ---------------------------------------------------------------- one wiper, as it turns on its spindle: local x = to the left, z = into the cab, -y = up the glass. It lies to the right
    for p, L in (('wiper_L', .56), ('wiper_R', .50)):
        s = Soup(); s.tube([(0, 0, .030), (0, 0, -.034)], .016, 10, BK); s.beam((0, 0, -.026), (-L*.50, .012, -.030), .018, .010, up=(0, 0, 1), m=BK); s.beam((-L*.50, .012, -.030), (-L*.60, .030, -.020), .012, .008, up=(0, 0, 1), m=ST)
        s.box((-L*1.02, .024, -.020), (-L*.10, .034, -.010), BK); s.box((-L*1.02, .0265, -.011), (-L*.10, .0315, .002), RB); s.to(p)
    s = Soup()                                                                      # and what comes in the box: both of them side by side
    for y in (0, .09): s.beam((0, y, .02), (.30, y+.012, .024), .018, .010, m=BK); s.box((.03, y+.030, .010), (.56, y+.040, .020), BK); s.box((.03, y+.0325, .0), (.56, y+.0375, .011), RB)
    s.to('wipers')
