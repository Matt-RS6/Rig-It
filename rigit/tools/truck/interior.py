"""What is inside the cab and what opens behind it: seats, the fold-down bed, the SUV's hatch. Used by model.py.

Upholstery is drawn in the two paint colours: the seat's own colours, not the body's (see rigit_seats.as).
Coordinates as in model.py: x to the back, y to the right, z up. Narrow benches stand on the floor (z = 0) with their
front at x = 0; build_truck.py puts them where they belong in each body."""
import math

def make(M):
    """M = the model module, for its Soup, its colours and its body lines"""
    Soup, V, PA, PB, CH, BK, ST, FR, IN, LM, WH, GL = M.Soup, M.V, M.PA, M.PB, M.CH, M.BK, M.ST, M.FR, M.IN, M.LM, M.WH, 'glass'; WD = M.WD
    lerp = M.lerp

    def cushion(s, x, y, w, z, m=PA):
        """Seat cushion: x = front edge, z = top at the front; it dips towards the back"""
        s.prism([(x+.03,z-.17),(x,z-.13),(x,z-.035),(x+.035,z),(x+.50,z-.025),(x+.55,z-.06),(x+.55,z-.17)], y-w/2, y+w/2, m)
    def back(s, x, y, w, z, h, m=PA):
        """Backrest: starts at (x, z) and leans back"""
        q = lambda a, u: (x+a+u*.19, z+u*h)
        s.prism([q(0,0),q(0,.93),q(.03,1),q(.085,1),q(.11,.95),q(.115,0)], y-w/2, y+w/2, m)
        return q
    def rest(s, x, y, w, z, h):
        """Head restraint on two posts"""
        a = x+.19; t = z+h
        for d in (-w*.28, w*.28): s.box((a+.045,y+d-.008,t-.03), (a+.061,y+d+.008,t+.08), CH)
        s.prism([(a+.005,t+.06),(a+.01,t+.21),(a+.03,t+.235),(a+.08,t+.235),(a+.095,t+.21),(a+.09,t+.06)], y-w/2, y+w/2, PA)
    def seat(s, x, y, w, z, h=.50, cloth=False, rests=(), ribs=0, deep=.55):
        """One place to sit (or a whole bench): z = top of the cushion"""
        cushion(s, x, y, w, z); q = back(s, x+.46, y, w, z-.04, h)
        k = .006                                         # the insert stands proud of the vinyl by this much
        def top(a, b, m):                                # a strip along the cushion and up the backrest
            s.add([(x+.05,a,z+k-.0007),(x+.44,a,z+k-.0202),(x+.44,b,z+k-.0202),(x+.05,b,z+k-.0007)], [(0,3,2,1)], m)
            P = [(x+.46-k,z+.05),(x+.46-k+.19*.86,z-.04+.86*h)]; dx = .19*((z+.05-(z-.04))/h)
            s.add([(P[0][0]+dx,a,P[0][1]),(P[1][0],a,P[1][1]),(P[1][0],b,P[1][1]),(P[0][0]+dx,b,P[0][1])], [(0,3,2,1)], m)
        if cloth == 'leather':                           # narrow pleats, sewn; bolsters at the edges
            for e in ((y-w/2, y+w/2) if w < .8 else (y-w/2, y, y+w/2)):
                d = .045 if e < y-.01 else -.045 if e > y+.01 else 0.; g = .040 if d else .030
                s.prism([(x+.02,z-.04),(x+.05,z+.030),(x+.30,z+.026),(x+.46,z-.010),(x+.46,z-.06)], e+d-g, e+d+g, PA)
                s.prism([(x+.46+a+u*.19,z-.04+u*h) for a, u in ((0,.10),(-.034,.16),(-.034,.72),(0,.88),(.05,.88),(.05,.10))], e+d-g, e+d+g, PA)
            m = 1 if w < .8 else 2; c = w/m
            for i in range(m):
                a0, b0 = y-w/2+i*c+.090, y-w/2+(i+1)*c-.090 if m == 1 else y-w/2+(i+1)*c-(.090 if i else .035); a0 -= .055 if i else 0; n = max(5, round((b0-a0)/.058)); q_ = (b0-a0)/n
                for j in range(n): top(a0+j*q_+.004, a0+(j+1)*q_-.004, PB)
        elif cloth:                                      # wide soft panels between vinyl bolsters
            n = max(1, round(w/.60)); c = w/n
            for i in range(n): a = y-w/2+i*c; top(a+.07, a+c-.07, PB)
        else:                                            # pleats
            n = ribs or max(3, round(w/.115)); c = (w-.08)/n
            for i in range(n): a = y-w/2+.04+i*c; top(a+.012, a+c-.012, PB)
        for r in rests: rest(s, x+.46, r, .27, z-.04, h)
    def legs(s, x, y, w, z0, z1):
        """What it stands on: a dark box with rails"""
        s.box((x+.05,y-w/2+.05,z0+.02), (x+.50,y+w/2-.05,z1), BK)
        for d in (-w/2+.09, w/2-.09): s.box((x+.0,y+d-.02,z0), (x+.56,y+d+.02,z0+.025), ST)

    # ---- front row: hips at x 1.71, z .86 in all of them
    def front_bench(p, cloth):
        s = Soup(); seat(s, 1.33, 0, 1.56, .805, cloth=cloth, rests=(-.40,.40) if cloth else ()); legs(s, 1.33, 0, 1.56, .47, .635); s.to(p)
    def buckets(p, cloth):
        s = Soup()
        for y in (-.40, .40):
            seat(s, 1.33, y, .53, .805, .53, cloth, (y,), 4); legs(s, 1.33, y, .53, .47, .635)
            for d in (-.265, .265): s.prism([(1.42,.80),(1.44,.835),(1.70,.825),(1.80,.79)], y+d-.028, y+d+.028, PA)       # bolsters
        s.prism([(1.47,.47),(1.47,.70),(1.51,.735),(1.88,.735),(1.90,.70),(1.90,.47)], -.095, .095, BK); s.box((1.64,-.085,.735), (1.87,.085,.765), PA); s.box((1.475,-.097,.690), (1.885,.097,.700), WD) if cloth == 'leather' else None      # console with an armrest lid
        for q in (1.53, 1.60): s.tube([(q,0,.730),(q,0,.741)], .030, 8, ST)                                                          # cup holders
        s.to(p)
    front_bench('seat', False); front_bench('seat_cloth', True); buckets('seat_bucket', False); buckets('seat_bucket_cloth', True); buckets('seat_leather', 'leather')
    # ---- second row, as wide as the cab
    def rear(p, cloth):
        s = Soup(); seat(s, 2.32, 0, 1.56, .805, cloth=cloth, rests=(-.40,.40) if cloth else ()); legs(s, 2.32, 0, 1.56, .47, .635); s.to(p)
    rear('rear_bench', False); rear('rear_bench_cloth', True); rear('rear_bench_leather', 'leather')
    s = Soup()
    for y in (-.42, .42):
        seat(s, 2.32, y, .50, .805, .53, True, (y,)); legs(s, 2.32, y, .50, .47, .635)
        for d in (-.285, .285): s.prism([(2.42,.955),(2.42,1.0),(2.45,1.012),(2.80,1.012),(2.86,.985),(2.86,.955)], y+d-.03, y+d+.03, PA)               # armrests
    s.to('rear_captain')
    s = Soup(); seat(s, 2.10, 0, 1.50, .74, .42, False); legs(s, 2.10, 0, 1.50, .47, .57); s.to('seat_jump')                               # behind the seat of an extended cab
    # ---- narrow benches between the wheel wells, on the floor
    def narrow(p, cloth):
        s = Soup(); seat(s, 0, 0, 1.08, .285, .46, cloth, (-.27,.27) if cloth else ()); legs(s, 0, 0, 1.08, 0, .115); s.to(p)
    narrow('bench_narrow', False); narrow('bench_narrow_cloth', True)

    # ---- the fold-down bed: hinged on the left side, resting on the wheel well. Measured from the tail
    M.TAIL.update(('sleeper','sleeper_legs','hatch')); a, b = -1.93, -.07; o, i = -.72, -.02; s = Soup()                    # folded up, the mattress faces the wall
    for y in (o, i): s.beam((a,y,.957), (b,y,.957), .035, .035, m=ST)
    for x in (a, (a+b)/2, b): s.beam((x,o,.957), (x,i,.957), .035, .035, up=(0,0,1), m=ST)
    s.plate([(a+.01,o+.01),(b-.01,o+.01),(b-.01,i-.01),(a+.01,i-.01)], .970, .982, BK)
    m0, m1 = .982, 1.082                                 # mattress, turned-down blanket, pillow at the front end
    s.prism([(a+.02,m0),(a+.02,m1-.02),(a+.04,m1),(b-.04,m1),(b-.02,m1-.02),(b-.02,m0)], o+.02, i-.02, PA)
    s.prism([(a+.52,m0+.01),(a+.52,m1+.016),(b-.03,m1+.016),(b-.008,m1-.015),(b-.008,m0+.01)], o+.008, i-.008, PB)
    s.prism([(a+.50,m1),(a+.50,m1+.026),(a+.66,m1+.026),(a+.66,m1)], o+.004, i-.004, WH)
    s.prism([(a+.06,m1),(a+.05,m1+.035),(a+.09,m1+.060),(a+.30,m1+.060),(a+.35,m1+.035),(a+.35,m1)], o+.10, i-.10, WH)
    s.to('sleeper')
    s = Soup()
    for x in (a+.10, b-.10): s.beam((x,i-.02,.70), (x,i-.02,.945), .03, .03, up=(1,0,0), m=ST); s.box((x-.04,i-.05,.695), (x+.04,i+.01,.705), BK)
    s.to('sleeper_legs')

HX = lambda M, z: -.17*max(0, z-M.BELT)/(M.RT-M.BELT)    # the SUV's back leans forward above the belt line
LO, TOP = .685, 1.69                                     # hatch opening
def half(M, z): return .80 if z <= M.BELT else M.lerp(.80, .70, (z-M.BELT)/(TOP-M.BELT))
def suv_back(M, c, XB):
    """The body round the hatch: sill, corner posts, header"""
    PA, PB = M.PA, M.PB; hw, yS = M.hw, M.yS
    for a, b in ((.38,.47),(.47,LO)): M.quad(c, (XB,-hw(1,a),a), (XB,hw(1,a),a), (XB,hw(1,b),b), (XB,-hw(1,b),b), PB)
    for sd in (-1, 1):
        for a, b in ((LO,.73),(.73,.95),(.95,M.BELT)): M.quad(c, (XB,sd*.80,a), (XB,sd*hw(1,a),a), (XB,sd*hw(1,b),b), (XB,sd*.80,b), PB if b <= .73 else PA)
        Z = [M.BELT,1.18,1.69]                           # the same heights as the side windows
        for a, b in zip(Z, Z[1:]): M.quad(c, (XB+HX(M,a),sd*half(M,a),a), (XB+HX(M,a),sd*yS(a),a), (XB+HX(M,b),sd*yS(b),b), (XB+HX(M,b),sd*half(M,b),b), PA)
    a, b = TOP, M.RT; M.quad(c, (XB+HX(M,a),-yS(a),a), (XB+HX(M,a),yS(a),a), (XB+HX(M,b),yS(b),b), (XB+HX(M,b),-yS(b),b), PA)
def suv_jamb(M, part, XB):
    """Rubber round the opening, so there is no looking in between the panels"""
    s = M.Soup(); O = [(0,-.80,LO),(0,.80,LO),(0,.80,M.BELT),(HX(M,TOP),.70,TOP),(HX(M,TOP),-.70,TOP),(0,-.80,M.BELT)]; mid = M.V((0,0,1.18))
    for p, q in zip(O, O[1:]+O[:1]):
        f = lambda v, dx, k: (XB+v[0]+dx, v[1]*(1+k), mid.z+(v[2]-mid.z)*(1+k*1.6))
        s.add([f(p,-.016,.002), f(q,-.016,.002), f(q,-.075,.002), f(p,-.075,.002), f(p,-.016,.035), f(q,-.016,.035), f(q,-.075,.035), f(p,-.075,.035)], [(0,1,2,3),(3,2,6,7),(0,4,5,1)], M.BK)
    s.to(part)
def hatch(M):
    """One-piece liftgate, hinged under the roof. Measured from the tail"""
    Soup, PA, PB, CH, BK, IN = M.Soup, M.PA, M.PB, M.CH, M.BK, M.IN; g = .004
    s = Soup(); s.box((-.045,-.80+g,LO+g), (0,.80-g,M.BELT)); s.to('hatch')
    s = Soup(); gl = Soup(); Z = [M.BELT,1.20,1.63,TOP-g]
    for j in range(3):
        a, b = Z[j], Z[j+1]; A, B = [(HX(M,z), half(M,z)-g) for z in (a, b)]; Y = lambda w: (-w, -w+.075, w-.075, w)
        for i in range(3):
            w = i == 1 and j == 1; M.quad(gl if w else s, (A[0],Y(A[1])[i],a), (A[0],Y(A[1])[i+1],a), (B[0],Y(B[1])[i+1],b), (B[0],Y(B[1])[i],b), 'glass' if w else PA)
    s.to('hatch', solid=.035, face_dir=(1,0,0)); gl.to('hatch', face_dir=(1,0,0))
    s = Soup(); s.box((0,-.66,.79), (.012,.66,1.05), PB); s.box((0,-.10,1.075), (.020,.10,1.12), CH); M.letters(s, 'C', (.012,0,.92), (0,1,0), (1,0,0), .150, .21, .012)
    s.box((-.056,-.72,.74), (-.045,.72,1.10), IN); s.box((-.075,-.16,.98), (-.056,.16,1.01), BK); s.to('hatch')
