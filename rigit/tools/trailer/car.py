"""Car hauler, 18 feet: a low deck with a dovetail and two stand-up ramps.

Under the deck runs a second pair of rails, which nobody sees: a vehicle is heavy and the deck is thin. What is solid is wider than what is drawn, so a wheel beside the boards climbs a little
instead of falling through. The ramps are one stiff body on a hinge. A chain from each corner post lifts it (command 3) and lets it out (4) with some to spare, so the toes lie on the ground
wherever that is. Their feet turn down with them and carry the tail while a vehicle climbs.
"""
from common import *
NAME, TITLE, LEN, HALF, DECK, AXLES = 'rigit_haul_car', 'Solide 18 ft Car Hauler', 5.00, 1.06, .60, (4.32, 5.16)
TAIL, DROP, WIDE, RAMP, UP, FOOT, POST, KEEL, BAR, STOP = .50, .14, 1.22, 2.00, math.radians(85), .44, .46, .25, .28, .33      # dovetail, how much it drops, half the solid width, the ramps and how they stand, their feet, the corner posts, height of the lower rails, of the bar in front and of the wedge that stops the wheels: steep enough that they don't climb it, low enough for bumpers
B = R0[0]+LEN; HX, HY = B+TAIL, DECK-DROP
def ramp(along, off=0., a=UP): return HX+along*math.cos(a)-off*math.sin(a), HY+along*math.sin(a)+off*math.cos(a)      # a place on the ramps: from the hinge, and above the side you drive on
TIES = 'hookrange 1.15, speedcoef 0.2, maxforce 5000, timer 0.5, hookgroup -9, lockgroup 7, shortlimit 0.05, nodisable, norope, visible'
def build():
    s, P = chassis(LEN, HALF, DECK, AXLES, kg=(20, 16), springs=105000, damp=5600); X = [P[f'tl_r{i}R'][0] for i in range(6)]; E = {}
    for i, x in enumerate(X):
        for sd, g in SIDE: E[f'tl_u{i}{sd}'] = (x, KEEL, .62*g); E[f'tl_g{i}{sd}'] = (x, DECK+.05, WIDE*g)
    for sd, g in SIDE: E['tl_h'+sd] = (HX, HY, WIDE*g); E['tl_p5'+sd] = (B, DECK+POST, HALF*g); E['tl_w0'+sd] = (R0[0], DECK+STOP, HALF*g); E['tl_v0'+sd] = (R0[0]+STOP*.325, DECK, HALF*g)
    for k, p in E.items(): s.node(k, *p, {'u': 15, 'g': 6, 'h': 18, 'p': 9, 'w': 10, 'v': 10}[k[3]], 'c' if k[3] in 'upwv' else '')
    A = {**P, **E}; near = lambda a, b: math.dist(A[a], A[b])
    for a in E:
        for b in A:
            if a == b or b[3] in 'sCaq' or (a[3] == 'g' and b[3] in 'gpwv') or (a[3] == 'p' and b[3] == 'u'): continue
            if near(a, b) <= {'u': 1.30, 'g': 1.24, 'h': 1.20, 'p': 1.15, 'w': 1.30, 'v': 1.30}[a[3]] or (a[-1] != b[-1] and a[3] == b[3] and a[:-1] == b[:-1] and a[3] != 'g') or (a[3] == 'h' and b in ('tl_r5R', 'tl_r5L', 'tl_e5R', 'tl_e5L', 'tl_u5R', 'tl_u5L')): s.beam(a, b, 'chord' if a[3] == b[3] == 'u' and a[-1] == b[-1] else 'light' if 'g' in (a[3], b[3]) else 'frame')
    for sd in 'RL':
        s.beam('tl_u0'+sd, 'tl_C', 'chord'); s.beam('tl_u0'+sd, 'tl_a'+sd, 'frame')
        x, y, z, kg, _ = s.nodes['tl_s0'+sd]
        for a in range(2): s.beam(f'tl_s{a}{sd}', f'tl_u{3 if a == 0 else 4}{sd}', 'mount')
    # the ramps, standing as they do on the road
    for sd, g in SIDE: s.node('tl_m'+sd, *ramp(RAMP), WIDE*g, 20); s.node('tl_k'+sd, *ramp(FOOT*math.cos(math.radians(77)), -FOOT*math.sin(math.radians(77))), .80*g, 14)
    R = ['tl_hR', 'tl_hL', 'tl_mR', 'tl_mL', 'tl_kR', 'tl_kL']; s.mesh(R, 'frame'); s.contact += ['tl_kR', 'tl_kL', 'tl_mR', 'tl_mL']
    for sd in 'RL':
        s.line('commands2', f'tl_p5{sd}, tl_m{sd}, 0.45, 0.45, 0.997, 1.90, 3, 4, ir, Ramps')
        s.line('ramp_stop', f'tl_p5{sd}, tl_m{sd}, is')
    s.raw['ramp_stop'].insert(0, 'set_beam_defaults 400000, 3000, 1000000, 4000000, 0.02')
    BT.BLOCKS['ramp_stop'] = 'beams'
    for i in range(5):
        for sd, g in SIDE: s.quad(f'tl_e{i}{sd}', f'tl_g{i}{sd}', f'tl_g{i+1}{sd}', f'tl_e{i+1}{sd}')
    s.quad('tl_v0R', 'tl_v0L', 'tl_w0L', 'tl_w0R'); s.quad('tl_e0R', 'tl_e0L', 'tl_w0L', 'tl_w0R')      # two of them: at more than 4 mph a tire goes through one
    s.quad('tl_e5R', 'tl_e5L', 'tl_hL', 'tl_hR'); s.tris += [('tl_e5R', 'tl_hR', 'tl_g5R'), ('tl_e5L', 'tl_g5L', 'tl_hL')]; s.quad('tl_hR', 'tl_hL', 'tl_mL', 'tl_mR')
    # what ties a vehicle down: hooks all along the edge, those that reach its frame take it. Softer than the engine's own, its frame is light where they pull; and when something pulls 30 tons they
    # break (a hundredth of that is written here), or a vehicle that is towed away from the trailer would be shot across the map
    s.ties = ('set_beam_defaults 1500000, 12000, 1000000000, 3000, 0.03', [f'tl_e{i}{sd}' for i in range(6) for sd in 'RL'])
    for i in range(6):
        for sd in 'RL': k = f'tl_e{i}{sd}'; s.nodes[k] = s.nodes[k][:4]+('h',); s.line('hooks', f'{k}, {TIES}')
    s.body('car', [k for k in P if k[3] in 'erCaqs']+['tl_p5R', 'tl_p5L']); s.body('tail', [f'tl_{k}{sd}' for k in ('e4', 'e5', 'r5', 'u5', 'h') for sd in 'RL']); s.body('ramps', R); lights(s, 'tl_e5R', 'tl_e5L', 'tl_p5', -.019, .60)
    for a in range(2): s.body(f'axle_{a}', [f'tx_{a}{sd}{v}' for sd in 'RL' for v in 'IOP']+[f'tx_{a}T'])
    return s
DATA = dict(id='car', title='18 ft car hauler', cost=3400, most=3200, lo=(1.55, DECK, -HALF), hi=(B-.03, DECK+2.2, HALF), closed=False)
BRAKES = 5200
def model(m, V):
    PA, BK, ST, WD, RD, AM, LM, FR = (m.PALETTE[m.PALETTE.index(k)] for k in ('paint_main','black_trim','steel','wood','lamp_red','lamp_amber','lamp_clear','frame_black'))
    s = m.Soup(); F, D, H = R0[0], DECK, HALF
    V.chassis(s, LEN, HALF, DECK, AXLES, lamps=False)
    for i in range(12): y = -H+.05+i*.164; s.box((F+.02, y, D-.035), (B-.02, y+.152, D), WD)                       # boards, a steel edge, a bar in front that stops the wheels
    for sd in (-1, 1):
        s.box((F, sd*(H-.045), D-.10), (B, sd*H, D+.012), PA); s.box((F, sd*(H-.045), D-.10), (F+.05, sd*H, D+BAR), PA)
        for x in m.frange(F+.45, B-.45, 6): s.box((x-.045, sd*H, D-.07), (x+.045, sd*(H+.02), D-.01), ST); s.box((x-.02, sd*(H+.018), D-.055), (x+.02, sd*(H+.022), D-.025), BK)       # stake pockets, where the chains go
        s.box((B-.07, sd*(H+.005), D-.10), (B, sd*(H+.075), D+POST), PA); s.box((B, sd*(H+.01), D+.20), (B+.02, sd*(H+.07), D+.35), RD); s.box((B, sd*(H+.01), D+.12), (B+.02, sd*(H+.07), D+.19), LM); s.box((B-.06, sd*(H+.075), D+.24), (B-.01, sd*(H+.085), D+.31), AM)
    s.box((F, -H, D-.10), (F+.05, H, D+.012), PA); s.tube([(F+.025, -H+.02, D+BAR-.03), (F+.025, H-.02, D+BAR-.03)], .025, 8, PA)
    for y in (-.78, .78): s.prism([(F+.05, D), (F+STOP*.325, D), (F+.05, D+STOP*.72)], y-.20, y+.20, BK)
    for y in (-.5, 0, .5): s.tube([(F+.025, y, D), (F+.025, y, D+BAR-.03)], .018, 6, PA)
    s.to('car')
    s = m.Soup()
    for sd in (-1, 1):
        for y in (.08, .44, .76, H-.03): s.beam((B-.02, sd*y, D-.05), (HX, sd*y, HY-.05), .06, .07, m=PA)
    s.beam((B-.01, 0, D-.006), (HX, 0, HY-.006), 2*H, .012, up=(0, 0, 1), m=ST); s.tube([(HX, -H-.06, HY-.03), (HX, H+.06, HY-.03)], .028, 8, BK)
    for x in m.frange(.08, TAIL-.06, 4): z = D-DROP*x/TAIL; s.box((B+x-.012, -H+.02, z-.004), (B+x+.012, H-.02, z+.010), BK)
    s.to('tail')
    s = m.Soup(); q = lambda al, y, off=0.: (ramp(al, off)[0], y, ramp(al, off)[1]); n = (ramp(0, 1.)[0]-HX, 0, ramp(0, 1.)[1]-HY)
    for sd in (-1, 1):
        for y in (.47, 1.13): s.beam(q(.03, sd*y, -.035), q(RAMP, sd*y, -.012), .045, .06, up=n, m=PA)                 # two angle irons with bars across
        for i in range(13): a = .09+i*(RAMP-.12)/12.6; s.beam(q(a, sd*.47, -.014), q(a, sd*1.13, -.014), .05, .022, up=n, m=ST)
        s.beam(q(.03, sd*.80, -.03), q(RAMP-.05, sd*.80, -.022), .035, .035, up=n, m=PA)
        k = (FOOT*math.cos(math.radians(77)), -FOOT*math.sin(math.radians(77))); s.beam(q(.04, sd*.80, -.03), q(k[0], sd*.80, k[1]), .05, .05, up=(0, 1, 0), m=PA); s.beam(q(.42, sd*.80, -.03), q(k[0], sd*.80, k[1]+.06), .03, .03, up=(0, 1, 0), m=PA); s.beam(q(k[0], sd*.80, k[1]+.006), q(k[0], sd*.80, k[1]-.012), .14, .12, up=(0, 1, 0), m=ST)
    s.to('ramps')
