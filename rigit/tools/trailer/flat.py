"""Flatbed, 16 feet: a wood deck between the wheels, low stake rails you can strap to."""
from common import *
NAME, TITLE, LEN, HALF, DECK, AXLES = 'rigit_haul_flat', 'Solide 16 ft Flatbed Trailer', 4.90, 1.00, .66, (4.12, 4.94)
def build():
    s, P = chassis(LEN, HALF, DECK, AXLES); B = R0[0]+LEN
    for sd, g in SIDE:                                     # stakes at the back corners carry the lamps
        s.node('tl_t5'+sd, B, DECK+.30, HALF*g, 8)
        for q in ('tl_e5', 'tl_e4', 'tl_r5'): s.beam('tl_t5'+sd, q+sd, 'light')
        s.beam('tl_t5'+sd, 'tl_e5'+('L' if sd == 'R' else 'R'), 'light')
    s.body('flat', [k for k in P if k[3] in 'erCaqs']); lights(s, 'tl_e5R', 'tl_e5L', 'tl_t5', .0525, -.28)
    for a in range(2): s.body(f'axle_{a}', [f'tx_{a}{sd}{v}' for sd in 'RL' for v in 'IOP']+[f'tx_{a}T'])
    return s
DATA = dict(id='flat', title='16 ft flatbed trailer', cost=1850, most=3200, lo=(1.55, DECK, -HALF), hi=(R0[0]+LEN-.03, DECK+2.2, HALF), closed=False)
def model(m, V):
    from view import tape, lamp, PA, BK, ST, FR, RD, AM, LM, CH
    WD = m.WD; s = m.Soup(); F, B, D, H = R0[0], R0[0]+LEN, DECK, HALF
    V.chassis(s, LEN, HALF, DECK, AXLES)
    n = 12; w = (2*H-.14)/n
    for i in range(n): y = -H+.07+i*w; s.box((F+.055, y+.004, D-.037), (B-.045, y+w-.004, D), WD)
    for x in (F+1.25, F+2.45, F+3.65): s.box((x-.03, -H+.065, D-.004), (x+.03, H-.065, D+.003), ST)                    # steel strips hold the boards down
    for sd in (-1, 1):
        s.box((F+.01, sd*(H-.065), D-.10), (B-.01, sd*(H-.005), D+.005), PA)
        X = [F+.85, F+1.67, F+2.49, F+3.31, F+4.09, B-.03]
        for x in X: s.box((x-.028, sd*(H-.062), D-.02), (x+.028, sd*(H-.008), D+.27), PA)
        for z in (D+.155, D+.27): s.box((F+.01, sd*(H-.060), z-.022), (B-.01, sd*(H-.010), z+.022), PA)
        fa, fb = AXLES[0]-TIRE-.09, AXLES[1]+TIRE+.09
        for a, b in ((F+.20, fa-.03), (fb+.03, B-.20)):                                                              # stake pockets and the rail outside of them, for straps
            k = max(1, round((b-a)/.55))
            for x in m.frange(a+.05, b-.05, k): s.box((x-.035, sd*(H-.005), D-.095), (x+.035, sd*(H+.030), D-.005), PA)
            s.box((a, sd*(H+.030), D-.070), (b, sd*(H+.040), D-.020), PA); tape(s, a+.03, b-.03, sd*(H+.040), D-.068, sd, .046)
        for x in (F+.45, F+1.9, F+3.2, B-.35): s.box((x-.05, sd*(H-.13), D-.002), (x+.05, sd*(H-.075), D+.006), ST); s.tube([(x-.03, sd*(H-.10), D+.006), (x-.02, sd*(H-.10), D+.038), (x+.02, sd*(H-.10), D+.038), (x+.03, sd*(H-.10), D+.006)], .008, 6, CH)      # rings to tie things to
    # in front a rack that keeps the load off the truck
    s.box((F, -H, D-.10), (F+.055, H, D+.006), PA)
    for y in (-H+.03, -.33, .33, H-.03): s.box((F+.004, y-.027, D), (F+.054, y+.027, D+.52), PA)
    for z in (D+.15, D+.27, D+.39): s.box((F+.018, -H+.05, z-.012), (F+.040, H-.05, z+.012), PA)
    s.box((F, -H+.002, D+.50), (F+.058, H-.002, D+.55), PA); lamp(s, F, -H+.15, D-.04, AM, 2); lamp(s, F, H-.15, D-.04, AM, 2)
    s.box((B-.045, -H, D-.16), (B, H, D+.006), PA); tape(s, -H+.37, H-.70, B, D-.09, 0, .046)
    for y in (-.07, 0, .07): lamp(s, B, y-.0, D-.125, RD, 0, .045, .022)
    s.to('flat')
