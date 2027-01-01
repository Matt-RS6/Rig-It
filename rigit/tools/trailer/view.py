"""The parts every trailer's model shares. Blender coordinates: x back, y right, z up"""
from common import R0, TIRE
import model as M
BK, ST, FR, CH, PA, RD, LM, AM = 'black_trim', 'steel', 'frame_black', 'chrome', 'paint_main', 'lamp_red', 'lamp_clear', 'lamp_amber'
def chassis(s, length, half, deck, axles, lamps=True):
    F, B = R0[0], R0[0]+length
    for sd in (-1, 1):
        s.beam((F-.02, sd*.45, .52), (B, sd*.45, .52), .07, .14, m=FR); s.beam((.12, sd*.03, .48), (F+.02, sd*.45, .48), .07, .12, m=FR)
        a, b = axles[0]-TIRE-.08, axles[-1]+TIRE+.08; z = TIRE*2+.11                                             # one fender over both wheels
        pts = [(a, z-.34), (a+.06, z-.10), (a+.20, z), (b-.20, z), (b-.06, z-.10), (b, z-.34)]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]): s.beam((x0, sd*(half+.165), z0), (x1, sd*(half+.165), z1), .28, .012, up=(0, 0, 1) if abs(x1-x0) > abs(z1-z0) else (1, 0, 0), m=PA)
        if lamps: s.box((B, sd*(half-.22), deck-.13), (B+.03, sd*(half-.02), deck-.03), RD); s.box((B, sd*(half-.31), deck-.13), (B+.03, sd*(half-.225), deck-.03), LM)
        for x in (F+.10, B-.10): s.box((x-.05, sd*half, deck-.08), (x+.05, sd*(half+.015), deck-.04), AM)
    n = max(4, int(length/.6))
    for x in M.frange(F+.03, B-.03, n): s.box((x-.03, -half+.01, deck-.10), (x+.03, half-.01, deck-.035), FR)
    s.box((-.06, -.06, .46), (.20, .06, .55), ST); s.box((.02, -.035, .55), (.16, .035, .60), CH); s.tube([(.55, 0, .44), (.55, 0, .98)], .035, 8, ST); s.tube([(.55, 0, .96), (.55, .13, .96)], .012, 6, BK)     # coupler, jack and its crank
    for sd in (-1, 1): s.tube([(.20, sd*.05, .47), (.45, sd*.10, .40), (.70, sd*.14, .46)], .012, 5, ST)           # safety chains, hung up
def common(axles, half, n=2):
    s = M.Soup(); s.tube([(.55, 0, .45), (.55, 0, .05)], .028, 8, ST); s.box((.47, -.08, .0), (.63, .08, .03), ST); s.to('jack')
    for a, x in enumerate(axles):
        s = M.Soup(); s.tube([(x, -half-.06, TIRE), (x, half+.06, TIRE)], .04, 8, FR)
        for sd in (-1, 1):
            s.beam((x-.40, sd*.62, .44), (x+.34, sd*.62, .44), .06, .05, m=FR); s.box((x-.05, sd*.57, TIRE), (x+.05, sd*.67, .46), FR); s.tube([(x, sd*(half+.02), TIRE), (x, sd*(half+.07), TIRE)], .13, 12, ST)
        s.to(f'axle_{a}')
