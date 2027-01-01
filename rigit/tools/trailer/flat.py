"""Flatbed, 16 feet: a wood deck between the wheels, low stake rails you can strap to."""
from common import *
NAME, TITLE, LEN, HALF, DECK, AXLES = 'rigit_haul_flat', 'Solide 16 ft Flatbed Trailer', 4.90, 1.00, .66, (4.12, 4.94)
def build():
    s, P = chassis(LEN, HALF, DECK, AXLES); B = R0[0]+LEN
    for sd, g in SIDE:                                     # stakes at the back corners carry the lamps
        s.node('tl_t5'+sd, B, DECK+.30, HALF*g, 8)
        for q in ('tl_e5', 'tl_e4', 'tl_r5'): s.beam('tl_t5'+sd, q+sd, 'light')
        s.beam('tl_t5'+sd, 'tl_e5'+('L' if sd == 'R' else 'R'), 'light')
    s.body('flat', [k for k in P if k[3] in 'erCaqs']); lights(s, 'tl_e5R', 'tl_e5L', 'tl_t5', .07, -.25)
    for a in range(2): s.body(f'axle_{a}', [f'tx_{a}{sd}{v}' for sd in 'RL' for v in 'IOP']+[f'tx_{a}T'])
    return s
DATA = dict(id='flat', title='16 ft flatbed trailer', cost=1850, most=3200, lo=(1.55, DECK, -HALF), hi=(R0[0]+LEN-.03, DECK+2.2, HALF), closed=False)
def model(m, V):
    PA, BK, ST, WD, RD, AM, LM, RB, FR = (m.PALETTE[m.PALETTE.index(k)] for k in ('paint_main','black_trim','steel','wood','lamp_red','lamp_amber','lamp_clear','rubber','frame_black'))
    s = m.Soup(); F, B, D, H = R0[0], R0[0]+LEN, DECK, HALF
    V.chassis(s, LEN, HALF, DECK, AXLES)
    for i in range(12): y = -H+.03+i*.1625; s.box((F+.02, y, D-.035), (B-.02, y+.15, D), WD)
    for sd in (-1, 1):
        s.box((F, sd*(H-.03), D-.10), (B, sd*H, D+.012), PA)
        for x in m.frange(F+.08, B-.08, 6): s.box((x-.03, sd*(H-.01), D), (x+.03, sd*(H+.03), D+.16), PA)
        s.box((F, sd*(H-.01), D+.16), (B, sd*(H+.03), D+.20), PA)
    s.box((F, -H, D-.10), (F+.05, H, D+.34), PA); s.box((B-.04, -H, D-.10), (B, H, D+.012), PA); s.to('flat')
