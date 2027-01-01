"""More bodywork for the truck: lift kits, big wheels, wide fenders, step side beds and vans. Fills the same set of parts
as model.py (which calls build() here) and uses its shapes and body lines."""
import math
import model as M
from model import Soup, V, PA, PB, CH, BK, ST, FR, RB, LM, RD, AM, IN, AL, WH, WD, ER, YE, GL, TAIL, SIDES, F, XF, XH, XC, BELT, AR, lerp, frange, hw, side, colsx, lower, tub, row, strip, quad, letters, arcpts, hood_z, lathe
from dims import *

# ---------------------------------------------------------------- lift kits
def lifts():
    for kind, L in LIFTS.items():
        q = '_l'+kind[-1]; six = kind == 'lift_6'; s = Soup()
        s.box((-.13,-.40,.285-L), (.17,.40,.330-L), ST)                                    # crossmember that carries the arms now
        for sd in (-1, 1):
            s.box((-.175,sd*.325,.300-L), (.215,sd*.398,.288), ST)                         # drop brackets, lower arms
            s.box((-.125,sd*.412,.560-L), (.135,sd*.448,.560), ST)                         # and upper arms
            for x in (-.10, .11): s.tube([(x,sd*.447,.575-L/2),(x,sd*.460,.575-L/2)], .013, 6, CH)
            if L > .06: s.beam((.16,sd*.362,.315-L), (.70,sd*.440,.355), .05, .035, m=ST)     # brace back to the frame
        s.to(kind+'_f', smooth=True)
        s = Soup(); TAIL.add(kind+'_r'); x = -1.08; z1 = .418-(.05 if six else 0)
        for sd in (-1, 1): s.box((x-.062,sd*.505,.435-L), (x+.062,sd*.575,z1), AL)          # block between axle and spring
        s.to(kind+'_r')
        for sd, sn in SIDES:
            # rear spring with long U-bolts; the tall one is bent further
            sag = .165 if six else .115; w = -.05 if six else 0; s = Soup(); P = [(x-.68+1.36*t, sd*.54, .56-sag*math.sin(math.pi*t)) for t in frange(0,1,8)]
            for k in range(3):
                Q = P[k:len(P)-k]
                for a, b in zip(Q, Q[1:]): s.beam(V(a)-V((0,0,.013*k)), V(b)-V((0,0,.013*k)), .06, .011, m=ST)
            for e in (-1, 1): s.tube([(x+e*.68,sd*.505,.56),(x+e*.68,sd*.575,.56)], .024, 8, ST)
            s.box((x-.055,sd*.495,.452+w), (x+.055,sd*.585,.466+w), FR)
            for e in (-.045,.045):
                for y in (.50,.58): s.tube([(x+e,sd*y,.34-L),(x+e,sd*y,.47+w)], .008, 4, ST)
            s.to('leaf_'+sn+q, smooth=True); TAIL.add('leaf_'+sn+q)
            s = Soup(); a, b = V((x+.13,sd*.46,.36-L)), V((x+.14,sd*.44,.68)); s.tube([a,a.lerp(b,.42)], .022, 8, CH); s.tube([a.lerp(b,.38),b], .037, 8, YE); s.box((x+.03,sd*.44,.335-L), (x+.15,sd*.48,.37-L), FR); s.to('shock_'+sn+q, smooth=True); TAIL.add('shock_'+sn+q)
            n = 5+round(L*14); z0 = .325-L; s = Soup(); s.tube([(.058*math.cos(t),sd*.53+.058*math.sin(t),z0+(.54-z0)*t/(2*n*math.pi)) for t in frange(0,2*n*math.pi,8*n)], .012, 4, YE)
            s.tube([(0,sd*.53,.31-L),(0,sd*.53,.44-L/2)], .020, 8, CH); s.tube([(0,sd*.53,.42-L/2),(0,sd*.53,.62)], .032, 8, BK); s.box((-.045,sd*.485,.30-L), (.045,sd*.575,.318-L), FR); s.to('coil_'+sn+q, smooth=True)
        for n in range(4):
            xe = AX(n)-.24; s = Soup(); A, B = V((1.31,0,.462)), V((xe,0,.405-L)); d = (B-A).normalized()
            s.tube([A+d*.04,B-d*.04], .042, 10, ST); s.box(A-V((.035,.045,.03)), A+V((.045,.045,.03)), AL); s.box(B-V((.045,.045,.03)), B+V((.035,.045,.03)), AL); s.to(f'driveshaft_{n}{q}', smooth=True)
        kit(kind, L)
def kit(kind, L):
    """What the shop hands over: the brackets in one piece, blocks, four shocks"""
    s = Soup(); s.box((-.15,-.40,0), (.15,.40,.045), ST)
    for sd in (-1, 1):
        s.box((-.19,sd*.33,.015), (.19,sd*.40,.05+L), ST); s.box((-.07,sd*.22,.045), (.07,sd*.30,.075+L*.8), AL)
        for x in (-.10, .10): z = .085; s.tube([(x,sd*.02,z),(x,sd*.19,z)], .018, 8, CH); s.tube([(x,sd*.05,z),(x,sd*(.12+L*.4),z)], .036, 8, YE)
    s.to(kind, smooth=True)

# ---------------------------------------------------------------- wheels: the hub face stays where it was, all the extra width goes outwards
def wheels():
    for kind, (r, w) in WHEELS.items():
        if kind == 'wheel': continue
        h = w/2-.025; d = .095-(w-.24)/2                                                   # rim half width; where the disc sits
        disc = {'wheel_wide': [(d-.075,.176),(d-.060,.125),(d-.060,.07),(d-.030,.06),(d-.030,0)], 'wheel_33': [(d-.050,.176),(d-.035,.125),(d-.035,.07),(d-.005,.06),(d-.005,0)], 'wheel_35': [(d-.062,.176),(d-.040,.120),(d-.045,.075),(d-.010,.06),(d-.010,0)]}[kind]
        v, f = lathe([(-h,.22),(-.02,.19),(h,.22),(h-.012,.20)]+disc, 1); k = 8; m = []
        for i in range(20):
            for j in range(k):
                hole = j == 4 and (i%2 == 0 if kind == 'wheel_wide' else i%5 in (0, 1) if kind == 'wheel_33' else i%4 in (0, 1))
                m.append(BK if hole else CH if j >= 6 or kind == 'wheel_wide' else AL if kind == 'wheel_35' and j in (3, 4, 5) else ST if kind == 'wheel_35' else WH)
        for part in ('rim'+kind[5:], kind): s = Soup(); s.v = [V(p) for p in v]; s.f = list(f); s.m = list(m); s.to(part, smooth=True)
        e = w/2; v, f = lathe([(-h,.22),(-e,.28),(-e+.008,r-.035),(-e+.035,r),(e-.035,r),(e-.008,r-.035),(e,.28),(h,.22)], 1); s = Soup(); s.add(v, f, RB); s.to(kind, smooth=True)

def rims():
    """The other ones, see ../wheels.py"""
    for r in WHL.RIMS:
        if WHL.RIMS[r][0] == 'u' and 'wheel'+r[3:] not in WHEELS: s = Soup(); WHL.draw(r, s, V, dict(WH=WH, CH=CH, AL=AL, BK=BK, FR=FR, ST=ST, SH=AL)); s.to(r, smooth=True)

# ---------------------------------------------------------------- wide fenders: a flare around each arch, covers the widest wheel
WIDE = 1.085
def ring(r):
    """The arch (see arcpts) at another radius: down to the bottom edge, and with a point where the two colours meet"""
    P = [(-r*math.cos(t), R+r*math.sin(t)) for t in frange(M.A0, math.pi-M.A0, 8)]; b = math.sqrt(r*r-(.47-R)**2); P[0] = (-b, .47); P[-1] = (b, .47)
    for i in range(len(P)-1):
        (a, za), (c, zc) = P[i], P[i+1]
        if (za-.73)*(zc-.73) < 0: P.insert(i+1, (a+(c-a)*(.73-za)/(zc-za), .73)); break
    for i in range(len(P)-1, 0, -1):
        (a, za), (c, zc) = P[i-1], P[i]
        if (za-.73)*(zc-.73) < 0: P.insert(i, (a+(c-a)*(.73-za)/(zc-za), .73)); break
    return P
def flares():
    for part, cx, wide in (('flare_F', 0, 0), ('flare_R', -1.08, 1)):
        for sd, sn in SIDES:
            y = lambda x, z: hw(wide or x, z)-.004; rings = [(.452, None), (.452, WIDE), (.505, WIDE), (.545, WIDE-.025), (.615, None)]; G = []
            for r, w in rings: G.append([(cx+x, sd*((w-.02*max(0, (z-.60)/.40) if w else y(x, z)-(.012 if r < .5 else 0))), z) for x, z in ring(r)])
            s = Soup(); n = len(G[0]); mid = lambda i: PB if max(G[1][i][2], G[1][i+1][2]) < .731 else PA
            for a, b in zip(G, G[1:]):
                for i in range(n-1): s.add([a[i], a[i+1], b[i+1], b[i]], [(0,1,2,3)], mid(i))
            for i in (0, n-1): s.add([g[i] for g in G], [(0,1,2,3,4)], PB)                 # closed at the bottom
            s.to(part+sn, face_dir=(0,sd,0))
            if wide: TAIL.add(part+sn)

# ---------------------------------------------------------------- step side beds
BO, BI = .66, .615                                         # box: outer and inner half width
def stepbed(part, L):
    TAIL.add(part); a, W = -L, -1.08; s = Soup()
    for sd in (-1, 1):
        s.box((a,sd*BI,.47), (0,sd*BO,.73), PB); s.box((a,sd*BI,.73), (0,sd*BO,1.10), PA)
        s.prism([(a,1.10),(0,1.10),(0,1.135),(-.02,1.155),(a+.02,1.155),(a,1.135)], sd*(BI-.012), sd*(BO+.022), PA)       # rolled top rail
        for x in (a+.03, -.03): s.box((x-.03,sd*(BO-.01),.49), (x+.03,sd*(BO+.014),1.10), PA)                                  # corner posts
    s.box((a,-BI,.47), (a+.035,BI,.73), PB); s.box((a,-BI,.73), (a+.035,BI,1.14), PA); s.box((-.05,-BI,.47), (0,BI,.68), PB)
    s.box((a+.03,-BI,.665), (-.045,BI,.680), BK); n = 7; w = 2*(BI-.012)/n                                                      # planks with steel strips between them
    for i in range(n): y = -BI+.012+i*w; s.box((a+.035,y+.010,.678), (-.05,y+w-.010,.692), WD)
    for i in range(1, n): y = -BI+.012+i*w; s.box((a+.035,y-.007,.680), (-.05,y+.007,.695), ST)
    for x in (a+.12, -.25): s.box((x-.04,-BI,.60), (x+.04,BI,.665), FR)
    for sd in (-1, 1):                                                                                                         # lamps on the posts, outside the box
        s.box((-.10,sd*(BO+.012),.74), (-.004,sd*(BO+.125),.97), BK); s.box((-.012,sd*(BO+.020),.80), (.012,sd*(BO+.117),.962), RD); s.box((-.012,sd*(BO+.020),.748), (.012,sd*(BO+.117),.792), LM)
    # steps in front of the fenders
    x1 = W-.52
    for sd in (-1, 1):
        s.plate([(a+.004,sd*BO),(x1+.02,sd*BO),(x1+.02,sd*.985),(a+.024,sd*.985),(a+.004,sd*.965)], .490, .520, PA); s.box((a+.02,sd*(BO+.02),.519), (x1+.01,sd*.965,.526), BK)
        for i in range(4): y = BO+.05+i*.075; s.box((a+.03,sd*y,.525), (x1,sd*(y+.030),.532), ST)
    s.to(part)
    # fenders: outer outline of the top, station by station with the arch
    top = [(-.555,.47),(-.555,.66),(-.505,.85),(-.33,.965),(0,1.0),(.33,.965),(.53,.85),(.605,.66),(.625,.47)]; P = arcpts(0); P[0] = (P[0][0],.47); P[-1] = (P[-1][0],.47); c = (0,.62)
    f = lambda k, y, z0=0: [(W+lerp(x, c[0], k), y, lerp(z, c[1], k) if 0 < i < 8 else z) for i, (x, z) in enumerate(top)]
    for sd, sn in SIDES:
        G = [[(W+x, sd*(WIDE-.03), z) for x, z in P], [(W+x, sd*WIDE, z) for x, z in P], [(x, sd*WIDE, z) for x, _, z in f(.13, 0)], [(x, sd*(WIDE-.045), z) for x, _, z in f(.035, 0)], [(x, sd*(WIDE-.13), z) for x, _, z in f(0, 0)], [(x, sd*(BO-.004), z) for x, _, z in f(0, 0)]]
        s = Soup()
        for u, v in zip(G, G[1:]):
            for i in range(8): s.add([u[i], u[i+1], v[i+1], v[i]], [(0,1,2,3)], PA)
        s.to(part, solid=.010, face_dir=(0,sd,1))
def steptailgate():
    p = 'tailgate_step'; TAIL.add(p); s = Soup(); w = BI-.004; s.box((-.05,-w,.685), (0,w,1.145)); s.box((0,-.50,.79), (.008,.50,1.05), PB); s.box((0,-.10,1.075), (.016,.10,1.12), CH); letters(s, 'C', (.008,0,.92), (0,1,0), (1,0,0), .150, .21, .012); s.to(p)

# ---------------------------------------------------------------- vans: the U1500's nose and lower body, a tall square back, a flat floor
VT, VX = 1.98, 1.25                                        # roof edge; where the windshield meets it
VZ = [BELT, 1.18, 1.80, 1.83, VT]
yV = lambda z: hw(1, z) if z < BELT else lerp(.94,.85,(z-BELT)/(VT-BELT))
xV = lambda z: lerp(XD, VX, (z-BELT)/(VT-BELT))
S0, S1 = XC+.06, XC+1.08                                   # side door, right side only
BD0, BD1, BDY = .685, 1.90, .80                            # back doors: bottom, top, hinge line left and right (on the corner posts)
def cell(t, a, b, j, m, sd): z0, z1 = VZ[j], VZ[j+1]; t.add([(a(z0),sd*yV(z0),z0),(b(z0),sd*yV(z0),z0),(b(z1),sd*yV(z1),z1),(a(z1),sd*yV(z1),z1)], [(0,1,2,3)], m)
def seam(s, sd, x, z0=.47, z1=1.83):
    """A dark line where a door meets the body"""
    Z = [z0]+[z for z in (.73,.95,BELT) if z0 < z < z1]+[z1]
    for a, b in zip(Z, Z[1:]): s.add([(x-.007,sd*(yV(a)+.004),a),(x+.007,sd*(yV(a)+.004),a),(x+.007,sd*(yV(b)+.004),b),(x-.007,sd*(yV(b)+.004),b)], [(0,1,2,3)], BK)
def at(x): return lambda z: x
def windows(t, g, sd, x0, x1, cuts, rows=(0,1,2,3)):
    """Wall above the belt line from x0 to x1; cuts = pairs with glass between them"""
    X = [x0]+[x for c in cuts for x in c]+[x1]
    for j in rows:
        if j == 3 or not cuts: cell(t, at(x0), at(x1), j, PA, sd); continue
        for i, (a, b) in enumerate(zip(X, X[1:])): w = i % 2 == 1; cell(g if w and j == 1 else t, at(a), at(b), j, GL if w and j == 1 else BK if w and j == 0 else PA, sd)
def van(name, n):
    XB, W = XR(n), AX(n); part = 'cab_'+name; c = Soup(); g = Soup(); glass = 'pass' in name; arch = arcpts(W)
    for sd, sn in SIDES:
        for u0, u1 in ((XD,arch[0][0]),(arch[-1][0],XB)):                                                                       # rocker
            c.add([(u0,sd*hw(1,.38),.38),(u1,sd*hw(1,.38),.38),(u1,sd*hw(1,.47),.47),(u0,sd*hw(1,.47),.47)], [(0,1,2,3)], PB); c.add([(u0,sd*hw(1,.38),.38),(u1,sd*hw(1,.38),.38),(u1,sd*.80,.38),(u0,sd*.80,.38)], [(0,1,2,3)], PB)
        low = lambda a, b, t=c: side(colsx(a, b, W), lower(W), lambda x: BELT, sd, t)
        t = Soup(); tub(t, W, sd, .58, BK, wide=1); t.to(part, solid=.008)
        # front door: hinged at the windshield post, taller than the pickup's
        door, dg = Soup(), Soup(); side([XD, XC], lambda x: .47, lambda x: BELT, sd, door); E = [xV, lambda z: xV(z)+.065, lambda z: xV(z)+.115, at(1.81), at(XC)]
        for j in range(4):
            cell(c, E[0], E[1], j, PA, sd)
            for i in (1,2,3):
                if j == 3: cell(c, E[i], E[i+1], j, PA, sd)
                elif i == 2 and j == 1: cell(dg, E[i], E[i+1], j, GL, sd)
                else: cell(door, E[i], E[i+1], j, BK if j == 0 else PA, sd)
        M.hang(door, dg, f'door_F{sn}_van', sd, XD, XC, .86)
        # the long wall
        e = XB-.30; tail = [(S1+.07,e)] if e-S1 < 1.75 else [(S1+.07,lerp(S1+.07,e,.5)-.03),(lerp(S1+.07,e,.5)+.03,e)]
        if sd < 0: low(XC, XB); windows(c, g, sd, XC, XB, [(XC+.12,S1-.07)]+tail if glass else [])
        else:
            low(XC, S0); low(S1, XB); windows(c, g, sd, XC, S0, []); windows(c, g, sd, S1, XB, tail if glass else []); windows(c, g, sd, S0, S1, [], (3,))
            t = Soup(); seam(t, sd, S0-.006); seam(t, sd, S1+.006); [t.add([(S0-.011,sd*(yV(z)+.004),z) for z in (1.830,1.838)]+[(S1+.011,sd*(yV(z)+.004),z) for z in (1.838,1.830)], [(0,1,2,3)], BK)]
            t.to(part, face_dir=(0,1,0)); t = Soup(); z0, z1 = 1.045, 1.075; t.add([(S1+.02,yV(z0)+.004,z0),(min(XB-.10,2*S1-S0+.06),yV(z0)+.004,z0),(min(XB-.10,2*S1-S0+.06),yV(z1)+.004,z1),(S1+.02,yV(z1)+.004,z1)], [(0,1,2,3)], BK); t.to(part, face_dir=(0,1,0))      # and the rail the side door runs on
        t = Soup(); seam(t, sd, XC+.006); t.to(part, face_dir=(0,sd,0))
        # corner posts beside the back doors
        zs = [BD0,.73,.95,BELT,BD1]
        for a, b in zip(zs, zs[1:]): quad(c, (XB,sd*BDY,a), (XB,sd*yV(a),a), (XB,sd*yV(b),b), (XB,sd*BDY,b), PB if b <= .73 else PA)
    for a, b in ((.38,.47),(.47,BD0)): quad(c, (XB,-hw(1,a),a), (XB,hw(1,a),a), (XB,hw(1,b),b), (XB,-hw(1,b),b), PB)
    quad(c, (XB,-yV(BD1),BD1), (XB,yV(BD1),BD1), (XB,yV(VT),VT), (XB,-yV(VT),VT), PA)
    # windshield and roof
    W0 = row(XD, BELT); W1 = [(VX,f*yV(VT),VT) for f in F]; Wm = [tuple(V(a).lerp(V(b),.94)) for a, b in zip(W0, W1)]
    for i in range(5): t = c if i in (0,4) else g; t.add([W0[i],W0[i+1],Wm[i+1],Wm[i]], [(0,1,2,3)], PA if t is c else GL)
    strip(c, Wm, W1); RR = [0,.035,.055,.055,.035,0]; rr = lambda x, q: [(x,f*yV(VT),VT+r*q) for f, r in zip(F, RR)]
    for a, b in (((VX,0),(VX+.10,1)), ((VX+.10,1),(XB-.08,1)), ((XB-.08,1),(XB,0))): strip(c, rr(*a), rr(*b))
    c.to(part, solid=.018); g.to(part)
    s = Soup()
    for sd in (-1, 1): s.box((VX+.02,sd*(yV(VT)-.012),VT-.012), (XB-.02,sd*(yV(VT)+.018),VT+.010), PA)                          # rain gutter
    if glass: s.box((2.35,-.26,VT+.05), (2.95,.26,VT+.085), BK); s.box((2.32,-.29,VT+.05), (2.98,.29,VT+.066), PA)              # roof hatch
    else:
        for y in (-.60,-.36,-.12,.12,.36,.60): s.box((VX+.22,y-.030,VT+(.044 if abs(y) < .59 else .034)), (XB-.16,y+.030,VT+(.058 if abs(y) < .59 else .046)), PA)         # pressed ribs
    s.to(part)
    s = Soup(); s.box((.68,-.90,.45), (.70,.90,1.12), BK); s.box((.70,-.90,.44), (2.11,.90,.47), BK)                            # firewall, front floor
    x = 2.09; s.box((x,-.90,.44), (x+.02,.90,.70), IN); s.box((x,-.58,.68), (XB-.02,.58,.70), IN)                               # one step up to a flat floor
    for sd in (-1, 1):
        s.box((x,sd*.58,.68), (W-.50,sd*.905,.70), IN); s.box((W+.50,sd*.58,.68), (XB-.02,sd*.905,.70), IN); s.box((W-.50,sd*.575,.68), (W+.50,sd*.905,.95), IN); s.box((x,sd*.885,.47), (W-.50,sd*.905,.69), BK)
    s.prism([(.70,.47),(.70,.72),(1.0,.67),(1.35,.56),(1.62,.47)], -.18, .18, BK)
    for x in (.86, 1.55, XB-.14):
        for y in (-.44,.44): s.box((x-.05,y-.05,.435), (x+.05,y+.05,.445), RB)
    s.to(part); M.front_seat_area(part)
    s = Soup()
    for sd in (-1, 1): s.box((XB-.012,sd*.825,.78), (XB+.014,sd*.925,1.10), RD); s.box((XB,sd*.837,.90), (XB+.02,sd*.913,.96), LM)
    s.to(part)
def van_doors():
    for q, glass in (('vanp', 0), ('van', 1)):                                                                                  # side door: slides back along its rail
        p = 'door_RR_'+q; d, g = Soup(), Soup(); side([S0, S1], lambda x: .47, lambda x: BELT, 1, d); windows(d, g, 1, S0, S1, [(S0+.08,S1-.08)] if glass else [], (0,1,2)); d.to(p, solid=.03, face_dir=(0,1,0))
        if glass: g.to(p, face_dir=(0,1,0))
        s = Soup(); s.box((S0+.05,.954,1.02), (S0+.20,.982,1.055), CH); s.box((S0+.03,.865,.52), (S1-.03,.905,1.12), IN); s.box((S0+.05,.80,1.10), (S0+.09,.87,1.18), CH); s.box((S1-.10,.930,1.045), (S1-.02,.962,1.075), BK); s.to(p)
    for sd, n in ((-1,'L'), (1,'R')):                                                                                           # back doors, measured from the tail
        p = f'door_B{n}_van'; TAIL.add(p); d, g = Soup(), Soup(); y = [.004,.085,.715,BDY-.004]; z = [BD0+.004,1.22,1.79,BD1-.004]
        for i in range(3):
            for j in range(3): w = i == 1 and j == 1; quad(g if w else d, (0,sd*y[i],z[j]), (0,sd*y[i+1],z[j]), (0,sd*y[i+1],z[j+1]), (0,sd*y[i],z[j+1]), GL if w else PA)
        d.to(p, solid=.03, face_dir=(1,0,0)); g.to(p, face_dir=(1,0,0)); s = Soup()
        s.box((0,sd*.075,.79), (.008,sd*.725,1.05), PB); s.box((-.045,sd*.05,.74), (-.028,sd*.75,1.16), IN)
        if sd < 0: letters(s, 'C', (.008,-.40,.92), (0,1,0), (1,0,0), .150, .21, .012); s.box((0,-.13,1.095), (.016,-.02,1.130), CH)
        else: letters(s, 'U1500', (.008,.40,.92), (0,1,0), (1,0,0), .085, .185, .008, gap=.36); s.box((0,.02,1.095), (.016,.13,1.130), CH)
        for h in (.84, 1.45, 1.82): s.box((-.004,sd*(BDY-.055),h-.022), (.016,sd*(BDY+.018),h+.022), BK)                         # hinges
        s.box((-.004,sd*.0,z[0]), (.003,sd*.005,z[3]), BK); s.to(p)

def build():
    lifts(); wheels(); rims(); flares()
    for n in STEPSIDE: stepbed('bed_'+n, BL(BEDS[n]))
    steptailgate()
    for v, n in VANS.items(): van(v, n)
    van_doors()
