"""Box trailer, 7 x 14 feet: a closed body with a rounded nose, two doors at the back, a step under them.

Nodes of its own: bx_t0R .. bx_t5L the edge of the roof above tl_e0R .. tl_e5L, bx_n0, bx_n1 the nose (floor, roof), bx_b0, bx_b1 the step.
The back is two triangles between tl_e5 and bx_t5: the script mutes them while the doors are open (rigit_trailer_doors.as). A person can be inside, see Measure in CharacterBump.cpp."""
from common import *
NAME, TITLE, LEN, HALF, DECK, AXLES = 'rigit_haul_box', 'Solide 7 x 14 ft Box Trailer', 4.27, 1.02, .60, (3.60, 4.42)
TOP, NOSE, NW = 2.62, .52, .32                             # roof, how far the nose sticks out and half its width in front
HINGE = (R0[0]+LEN+.02, HALF+.01)
def build():
    G['wall'] = (1.5e6, 1500, 9.0e4, 1.2e6)
    s, P = chassis(LEN, HALF, DECK, AXLES, kg=(24, 20)); F, B = R0[0], R0[0]+LEN; Q = {}
    for i in range(6):
        for sd, g in SIDE: Q[f'bx_t{i}{sd}'] = (F+LEN*i/5, TOP, HALF*g)
    for sd, g in SIDE:
        Q['bx_n0'+sd] = (F-NOSE, DECK, NW*g); Q['bx_n1'+sd] = (F-NOSE, TOP, NW*g); Q['bx_b0'+sd] = (B+.02, .34, .50*g); Q['bx_b1'+sd] = (B+.34, .34, .50*g)
    for k, p in Q.items(): s.node(k, *p, {'t': 13, 'n': 12, 'b': 6}[k[3]], '')
    for i in range(6):
        for sd, o in (('R', 'L'), ('L', 'R')):
            t = f'bx_t{i}{sd}'; s.beam(t, f'bx_t{i}{o}', 'wall'); s.beam(t, f'tl_e{i}{sd}', 'wall'); s.beam(t, f'tl_e{i}{o}', 'wall'); s.beam(t, f'tl_r{i}{sd}', 'wall')
            for j in (i-1, i+1):
                if 0 <= j < 6: s.beam(t, f'bx_t{j}{sd}', 'wall'); s.beam(t, f'bx_t{j}{o}', 'wall'); s.beam(t, f'tl_e{j}{sd}', 'wall')
    for sd, o in (('R', 'L'), ('L', 'R')):
        for a, L in ((f'bx_n0{sd}', ('bx_n0'+o, 'bx_n1'+sd, 'bx_n1'+o, 'tl_e0'+sd, 'tl_e0'+o, 'bx_t0'+sd, 'tl_r0'+sd, 'tl_r0'+o, 'tl_a'+sd)), (f'bx_n1{sd}', ('bx_n1'+o, 'bx_t0'+sd, 'bx_t0'+o, 'tl_e0'+sd, 'bx_t1'+sd))):
            for b in L: s.beam(a, b, 'wall')
        for a in ('bx_b0', 'bx_b1'):
            for b in ('bx_b0', 'bx_b1'):
                for q in (sd, o): s.beam(a+sd, b+q, 'light')
            for b in ('tl_r5'+sd, 'tl_r5'+o, 'tl_r4'+sd, 'tl_e5'+sd): s.beam(a+sd, b, 'light')
    for i in range(5):
        for sd in 'RL': s.quad(f'tl_e{i}{sd}', f'tl_e{i+1}{sd}', f'bx_t{i+1}{sd}', f'bx_t{i}{sd}')
        s.quad(f'bx_t{i}R', f'bx_t{i}L', f'bx_t{i+1}L', f'bx_t{i+1}R')
    for sd in 'RL': s.quad('bx_n0'+sd, 'tl_e0'+sd, 'bx_t0'+sd, 'bx_n1'+sd)
    s.quad('bx_n0R', 'bx_n0L', 'bx_n1L', 'bx_n1R'); s.quad('bx_n0R', 'bx_n0L', 'tl_e0L', 'tl_e0R'); s.quad('bx_n1R', 'bx_n1L', 'bx_t0L', 'bx_t0R')
    s.quad('tl_e5R', 'tl_e5L', 'bx_t5L', 'bx_t5R'); s.quad('bx_b0R', 'bx_b0L', 'bx_b1L', 'bx_b1R')
    s.body('box', [k for k in P if k[3] in 'erCaq']+[k for k in Q if k[3] in 'tn']); h = TOP-DECK
    for sd in 'RL': s.body('door_'+sd, ['tl_e5R', 'tl_e5L', 'bx_t5R', 'bx_t5L'])
    lights(s, 'tl_e5R', 'tl_e5L', 'bx_t5', .0525, -.082/h)
    for sd, o in (('R', 'L'), ('L', 'R')): lamp(s, 'flares', 'tl_e5'+sd, 'tl_e5'+o, 'bx_t5'+sd, sd == 'L', .06, 1-.055/h, 't')
    for a in range(2): s.body(f'axle_{a}', [f'tx_{a}{sd}{v}' for sd in 'RL' for v in 'IOP']+[f'tx_{a}T'])
    return s
DATA = dict(id='box', title='7 x 14 ft box trailer', cost=3900, most=1900, lo=(R0[0]+.03, DECK, -HALF+.05), hi=(R0[0]+LEN-.05, TOP-.07, HALF-.05), closed=True, paint=(.80, .81, .80))
def model(m, V):
    from view import tape, lamp as mark, PA, PB, BK, ST, FR, RD, AM, LM, CH, RB, AL
    WD, WH = m.WD, m.WH; s = m.Soup(); F, B, D, T, H = R0[0], R0[0]+LEN, DECK, TOP, HALF; I = H-.04
    V.chassis(s, LEN, HALF, DECK, AXLES)
    def pull(line, x0, x1, mat): n = len(line); s.add([(x0, y, z) for y, z in line]+[(x1, y, z) for y, z in line], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1)%n, (i+1)%n) for i in range(n)], mat)
    half = [(F, H), (F-.17, H-.10), (F-.33, H-.28), (F-.45, .52), (F-.51, .28), (F-NOSE, 0)]; nose = half+[(x, -y) for x, y in half[-2::-1]]                # seen from above, right to left
    inner = [(x+(.03 if x < F-.2 else .0), y*(1-.04/H)) for x, y in nose]
    def skin(line, z0, z1, mat, out=0., t=.008):                                                # a sheet that follows the line, t thick
        at = lambda x, y, o: (x-o*(.3 if abs(y) > .9 else 1), y*(1+o/H)); V.sweep(s, [[(*at(x, y, out), z0), (*at(x, y, out), z1), (*at(x, y, out-t), z1), (*at(x, y, out-t), z0)] for x, y in line], mat)
    # walls, outside sheet metal with a seam at every post, inside plywood with rails to hook straps into
    X = m.frange(F, B-.07, 7); stripe = (D+.66, D+.74)
    for sd in (-1, 1):
        for a, b in zip(X, X[1:]):
            s.box((a, sd*(H-.010), D), (b, sd*H, stripe[0]), PA); s.box((a, sd*(H-.010), stripe[0]), (b, sd*H, stripe[1]), PB); s.box((a, sd*(H-.010), stripe[1]), (b, sd*H, T-.07), PA); s.box((a+.004, sd*I, D), (b-.004, sd*(I+.008), T-.05), WD)
        for x in X: s.box((x-.014, sd*H, D), (x+.014, sd*(H+.005), T-.07), PA)
        s.box((F, sd*(H-.012), D-.105), (B, sd*(H+.006), D+.012), AL); s.box((F, sd*(H-.03), D-.105), (B, sd*(H-.012), D-.04), FR); tape(s, F+.25, AXLES[0]-TIRE-.12, sd*(H+.006), D-.075, sd); tape(s, AXLES[1]+TIRE+.12, B-.26, sd*(H+.006), D-.075, sd)
        pull([(sd*(H+.006), T-.075), (sd*(H+.006), T-.045), (sd*(H-.02), T-.008), (sd*(H-.06), T+.002), (sd*(H-.06), T-.02), (sd*(H-.012), T-.075)], F, B+.003, AL)              # rounded edge of the roof
        for z in (D+.45, D+1.15):
            s.box((F+.03, sd*(I-.009), z-.055), (B-.09, sd*I, z+.055), AL)
            for x in m.frange(F+.20, B-.25, 9): s.box((x-.012, sd*(I-.011), z-.03), (x+.012, sd*(I-.008), z+.03), BK)
        s.box((F+.02, sd*(I-.012), D), (B-.08, sd*I, D+.10), BK)                                                     # scuff strip
        for x in (F+.20, (F+B)/2, B-.20): mark(s, x, sd*(H+.006), T-.115, AM if x < B-1 else RD, sd)
        x, z = (F+.62, D+.34) if sd < 0 else (B-.62, T-.42); s.box((x-.16, sd*H, z-.11), (x+.16, sd*(H+.016), z+.11), WH); [s.beam((x-.13, sd*(H+.018), z-.07+.035*i), (x+.13, sd*(H+.018), z-.07+.035*i), .018, .006, m=ST) for i in range(5)]          # vents: low in front on one side, high at the back on the other
    # nose: stone guard below, the stripe runs around it
    skin(nose, D-.10, D+.012, FR); skin(nose, D+.0, D+.52, AL, .006); skin(nose, D, stripe[0], PA); skin(nose, *stripe, PB); skin(nose, stripe[1], T-.07, PA); skin(nose, T-.075, T-.03, AL, .006); skin(inner, D, T-.045, WD)
    V.sweep(s, [[(x, y, T-.03), (x+.04, y*.94, T+.002), (x+.04, y*.94, T-.03)] for x, y in nose], AL); s.plate([(x+.04, y*.94) for x, y in nose], T-.012, T+.002, WH); s.plate(nose, D-.04, D, WD); s.plate(inner, T-.050, T-.045, WH)
    for x in (1, 2, 3, 5, 6, 7): a, b = nose[x], nose[x]; s.beam((a[0]-.002, a[1], D+(0 if x in (1, 7) else .52)), (b[0]-.002, b[1], T-.07), .016, .010, up=(1, 0, 0), m=AL if x in (1, 7) else PA)
    for y in (-.16, 0, .16): mark(s, F-NOSE+(.03 if y else .0)-.01, y, T-.115, AM, 2)
    for sd in (-1, 1): mark(s, F-.25, sd*(H-.19), T-.115, AM, 2)
    # roof and floor
    s.box((F, -H+.06, T-.012), (B, H-.06, T+.002), WH); s.box((F, -I, T-.050), (B-.07, I, T-.045), WH)
    for x in X[1:-1]: s.box((x-.018, -I, T-.075), (x+.018, I, T-.048), ST)
    for x in (F+1.1, F+3.0): s.box((x-.10, -.06, T-.105), (x+.10, .06, T-.075), BK); s.box((x-.085, -.045, T-.118), (x+.085, .045, T-.105), LM)
    x = (F+B)/2; s.box((x-.19, -.19, T), (x+.19, .19, T+.05), WH); s.add([(x-.20, -.20, T+.05), (x+.20, -.20, T+.05), (x+.20, .20, T+.05), (x-.20, .20, T+.05), (x-.15, -.15, T+.085), (x+.15, -.15, T+.085), (x+.15, .15, T+.085), (x-.15, .15, T+.085)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], WH)
    k = 9; w = 2*I/k; s.box((F, -I, D-.041), (B-.02, I, D-.036), FR)
    for i in range(k): s.box((F, -I+i*w+.003, D-.035), (B-.01, -I+(i+1)*w-.003, D), WD)
    for x in (F+.5, F+1.9, F+3.3):
        for sd in (-1, 1): s.box((x-.05, sd*(I-.20), D-.002), (x+.05, sd*(I-.12), D+.005), ST); s.tube([(x-.03, sd*(I-.16), D+.004), (x-.02, sd*(I-.16), D+.034), (x+.02, sd*(I-.16), D+.034), (x+.03, sd*(I-.16), D+.004)], .007, 6, CH)
    # the frame around the doors
    for sd in (-1, 1): s.box((B-.07, sd*(H-.075), D-.10), (B, sd*(H+.004), T-.03), AL); [s.tube([(B+.02, sd*(H+.01), z-.055), (B+.02, sd*(H+.01), z+.055)], .013, 8, ST) for z in (D+.25, D+1.0, T-.36)]
    s.box((B-.07, -H+.02, T-.125), (B, H-.02, T), AL); s.box((B-.07, -H, D-.155), (B, H, D+.008), FR); s.box((B-.005, -H, D-.155), (B+.004, H, D+.008), AL)
    for y in (-.16, 0, .16): mark(s, B, y, T-.055, RD, 0)
    for sd in (-1, 1): mark(s, B, sd*(H-.12), T-.055, RD, 0)
    # the step
    s.box((B+.01, -.52, .325), (B+.35, .52, .345), ST); [s.box((B+.03+.055*i, -.50, .345), (B+.05+.055*i, .50, .350), BK) for i in range(6)]; s.box((B+.342, -.52, .312), (B+.350, .52, .353), ST); tape(s, -.50, .50, B+.350, .317, 0, .032)
    for sd in (-1, 1): s.beam((B-.10, sd*.45, .47), (B+.28, sd*.45, .305), .05, .05, m=FR)
    s.to('box')
    for sd, name in m.SIDES:
        d = m.Soup(); y0, y1, z0, z1, x = .004, H-.012, D+.018, T-.128, B+.008                                            # a door, shut. Turns about HINGE
        d.box((x, sd*y0, z0), (x+.030, sd*y1, z1), PA); d.box((x-.006, sd*(y0+.02), z0+.03), (x, sd*(y1-.07), z1-.02), WD)
        d.box((x+.030, sd*y0, stripe[0]), (x+.032, sd*y1, stripe[1]), PB)
        for a, b in (((y0, z0), (y0+.045, z1)), ((y1-.045, z0), (y1, z1)), ((y0+.045, z0), (y1-.045, z0+.05)), ((y0+.045, z1-.05), (y1-.045, z1))): d.box((x+.029, sd*a[0], a[1]), (x+.036, sd*b[0], b[1]), AL)
        if sd < 0: d.box((x+.030, -.022, z0), (x+.040, .016, z1), RB)                                                  # the left one covers the gap
        for z in (D+.25, D+1.0, T-.36): d.box((x+.034, sd*(y1-.24), z-.022), (x+.042, sd*(H+.008), z+.022), ST); [d.tube([(x+.042, sd*(y1-q), z), (x+.046, sd*(y1-q), z)], .010, 6, CH) for q in (.07, .20)]
        y = .17; d.tube([(x+.060, sd*y, z0-.012), (x+.060, sd*y, z1+.012)], .014, 8, CH)                                # the bar that holds it shut and its handle
        for z in (z0+.03, z0+.55, z0+1.25, z1-.03): d.box((x+.034, sd*(y-.03), z-.03), (x+.072, sd*(y+.03), z+.03), ST)
        d.beam((x+.066, sd*y, D+.62), (x+.066, sd*(y+.34), D+.60), .030, .012, up=(0, 0, 1), m=CH); d.tube([(x+.066, sd*(y+.34), D+.60), (x+.066, sd*(y+.43), D+.60)], .016, 8, RB); d.box((x+.034, sd*(y+.24), D+.57), (x+.056, sd*(y+.30), D+.63), ST)
        V.tape(d, .06 if sd > 0 else -y1+.05, y1-.05 if sd > 0 else -.06, x+.036, z0+.055, 0)
        d.to('door_'+name)
