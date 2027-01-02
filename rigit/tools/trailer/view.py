"""The parts every trailer's model shares. Blender coordinates: x back, y right, z up"""
import math
from common import R0, TIRE
import model as M
BK, ST, FR, CH, PA, PB, RD, LM, AM, RB, AL = 'black_trim', 'steel', 'frame_black', 'chrome', 'paint_main', 'paint_lower', 'lamp_red', 'lamp_clear', 'lamp_amber', 'rubber', 'cast_metal'
class Soup(M.Soup):
    """Shapes that touch at a corner would be sewn together there, and then nobody knows which side is out: each one sits a hair to the side of the last"""
    def add(s, v, f, m=PA): k = s.k = getattr(s, 'k', 0)+1; o = M.V(((k % 8)*4e-5, (k//8 % 8)*4e-5, (k//64 % 8)*4e-5)); return super().add([M.V(p)+o for p in v], f, m)
M.Soup = Soup
def tape(s, a, b, at, z, sd=0, h=.05):
    """Red and white reflective tape from a to b. sd = -1, 1: along the side wall at y = at; 0: across the back at x = at"""
    x, red = a, True
    while x < b-.05:
        e = min(b, x+(.28 if red else .18)); m = RD if red else LM
        if sd: s.box((x, at, z), (e-.004, at+sd*.004, z+h), m)
        else: s.box((at, x, z), (at+.004, e-.004, z+h), m)
        x = e; red = not red
def lamp(s, x, y, z, m, sd=0, w=.10, h=.045):
    """A marker lamp on a black foot. sd as in tape, sd = 2: it looks forward"""
    if sd == 2: s.box((x-.012, y-w/2-.012, z-h/2-.012), (x, y+w/2+.012, z+h/2+.012), BK); s.box((x-.028, y-w/2, z-h/2), (x-.012, y+w/2, z+h/2), m)
    elif sd: s.box((x-w/2-.012, y, z-h/2-.012), (x+w/2+.012, y+sd*.010, z+h/2+.012), BK); s.box((x-w/2, y+sd*.010, z-h/2), (x+w/2, y+sd*.026, z+h/2), m)
    else: s.box((x, y-w/2-.012, z-h/2-.012), (x+.010, y+w/2+.012, z+h/2+.012), BK); s.box((x+.010, y-w/2, z-h/2), (x+.026, y+w/2, z+h/2), m)
def chain(s, pts, r=.010, link=.046):
    """Links, every other one turned"""
    P = [M.V(p) for p in pts]; n = 0
    for a, b in zip(P, P[1:]):
        k = max(1, round((b-a).length/link))
        for i in range(k): p, q = a.lerp(b, i/k), a.lerp(b, (i+1)/k); d = (q-p)*.12; s.beam(p-d, q+d, r*3 if n % 2 else r, r if n % 2 else r*3, m=ST); n += 1
def sweep(s, rows, m):
    """A closed skin over cross-sections with the same number of points each. Open sheets are drawn from one side only"""
    n = len(rows[0]); k = len(rows); s.add([p for r in rows for p in r], [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(k-1) for j in range(n)]+[tuple(range(n))[::-1], tuple(range((k-1)*n, k*n))], m)
def ring(s, prof, n, m):
    """A profile (y, r) turned about the y axis, closed"""
    k = len(prof); s.add([(r*math.cos(2*math.pi*i/n), y, r*math.sin(2*math.pi*i/n)) for i in range(n) for y, r in prof], [(i*k+j, i*k+(j+1)%k, (i+1)%n*k+(j+1)%k, (i+1)%n*k+j) for i in range(n) for j in range(k)], m)
def fender(s, axles, half, top=None):
    """One over both wheels, rounded, with a lip that stands down outside"""
    a, b = axles[0]-TIRE-.09, axles[-1]+TIRE+.09; z = top or TIRE*2+.11; y0, y1 = half, half+.30
    arc = [(a, z-.36), (a+.03, z-.20), (a+.10, z-.08), (a+.22, z-.015), (a+.36, z)]; pts = arc+[(a+b-x, h) for x, h in arc[::-1]]
    for sd in (-1, 1):
        mid = (a+b)/2; rows = []
        for x, h in pts: k = .035 if x < mid-.3 else -.035 if x > mid+.3 else 0; rows.append([(x, sd*y0, h), (x, sd*y1, h), (x+k, sd*y1, h-.040), (x+k, sd*(y1-.008), h-.040), (x, sd*(y1-.008), h-.008), (x, sd*y0, h-.008)])
        sweep(s, rows, PA)
        lamp(s, a+.02, sd*(y1-.03), z-.26, AM, 2, .035, .06); lamp(s, b-.02, sd*(y1-.03), z-.26, RD, 0, .035, .06)
        for x in (a+.05, b-.05): s.box((x-.02, sd*(half-.06), z-.30), (x+.02, sd*(half+.02), z-.25), FR)
def coupler(s, z=.50):
    """Ball coupler with its latch, safety chains, the plug for the lights and its cable"""
    s.beam((.06, 0, z-.005), (.42, 0, z-.01), .085, .095, m=ST); s.tube([(0, 0, z-.045), (0, 0, z+.02), (0, 0, z+.055)], [.062, .062, .035], 10, ST); s.box((0, -.055, z-.045), (.10, .055, z+.03), ST)
    s.beam((.05, 0, z+.06), (.17, 0, z+.075), .035, .022, m=CH); s.beam((.17, 0, z+.075), (.235, 0, z+.125), .03, .016, m=CH); s.tube([(.11, -.055, z+.05), (.11, .055, z+.05)], .009, 6, CH)
    for sd in (-1, 1): chain(s, [(.34, sd*.075, z-.03), (.25, sd*.10, z-.13), (.14, sd*.09, z-.17), (.05, sd*.075, z-.10), (.03, sd*.075, z-.02)]); s.box((.31, sd*.05, z-.055), (.37, sd*.09, z-.005), ST)
    s.tube([(1.20, .02, z+.03), (.60, .035, z+.085), (.36, .03, z+.07), (.20, .05, z+.13), (.06, .07, z+.12), (.0, .07, z+.10)], .009, 6, BK); s.tube([(.03, .07, z+.115), (-.05, .07, z+.085)], [.016, .022], 8, BK)
def chassis(s, length, half, deck, axles, lamps=True):
    F, B = R0[0], R0[0]+length; z0, z1 = .45, deck-.10
    for sd in (-1, 1):
        s.beam((F-.02, sd*.45, (z0+z1)/2), (B, sd*.45, (z0+z1)/2), .05, z1-z0, m=FR)                                      # rail: a web and two flanges
        for z in (z0+.005, z1-.005): s.box((F-.02, sd*.405, z-.005), (B, sd*.475, z+.005), FR)
        s.beam((.20, sd*.05, .48), (F+.25, sd*.47, .48), .055, .10, m=FR)
        s.beam((F-.02, sd*.45, z1-.02), (F-.02, sd*(half-.03), z1-.02), .05, .06, m=FR)
        m = (axles[0]+axles[-1])/2; s.prism([(m-.07, .47), (m+.07, .47), (m, .395)], sd*.445-.012, sd*.445+.012, ST)                # the springs hang on the rails, this evens them out
        for x in [axles[0]-.345, axles[-1]+.345]+([m-.005] if len(axles) > 1 else []): s.box((x-.03, sd*.445-.03, .415), (x+.03, sd*.445+.03, .47), FR)
        if lamps:
            y = lambda q: sd*(half-q)
            s.box((B-.005, y(.33), deck-.145), (B+.016, y(.01), deck-.02), BK); s.box((B+.012, y(.20), deck-.135), (B+.034, y(.02), deck-.03), RD); s.box((B+.012, y(.315), deck-.135), (B+.030, y(.215), deck-.03), LM)
            lamp(s, F+.12, sd*half, deck-.055, AM, sd); lamp(s, B-.12, sd*half, deck-.055, RD, sd)
    if lamps: s.box((B, half-.64, deck-.155), (B+.012, half-.345, deck-.01), BK); s.box((B+.010, half-.63, deck-.15), (B+.016, half-.355, deck-.018), LM); [s.box((B+.016, half-.60+i*.042, deck-.11), (B+.018, half-.575+i*.042, deck-.055), BK) for i in range(6) if i != 3]; s.box((B+.005, half-.51, deck-.012), (B+.035, half-.47, deck+.004), BK)
    fender(s, axles, half)
    n = max(4, round(length/.42))
    for x in M.frange(F+.03, B-.03, n): s.box((x-.006, -half+.01, deck-.10), (x+.006, half-.01, deck-.035), FR); s.box((x-.006, -half+.01, deck-.10), (x+.035, half-.01, deck-.092), FR)
    s.tube([(1.20, .02, .53), (1.9, .40, .53), (B-.25, .40, .53)], .009, 5, BK)
    coupler(s)
    for sd in (-1, 1): s.box((.50, sd*.065, .43), (.60, sd*(.10+.06), .55), ST)                 # what the jack turns in
    s.tube([(.55, -.16, .48), (.55, .16, .48)], .022, 8, ST)
def jack():
    """Turns about the pipe between the two halves of the tongue, all of it in one piece"""
    s = M.Soup(); s.tube([(.55, 0, .30), (.55, 0, .80)], .034, 10, ST); s.tube([(.55, 0, .36), (.55, 0, .05)], .027, 8, CH); s.tube([(.55, 0, .80), (.55, 0, .825)], .040, 10, BK); s.tube([(.55, 0, .44), (.55, 0, .52)], .046, 10, BK)
    s.box((.46, -.085, .02), (.64, .085, .032), ST); s.tube([(.55, 0, .03), (.55, 0, .07)], [.06, .034], 8, ST); s.tube([(.55, 0, .775), (.505, 0, .775), (.43, 0, .80), (.43, .0, .86)], .010, 6, CH); s.tube([(.43, 0, .835), (.43, 0, .91)], .016, 8, RB); return s
def common(axles, half, n=2):
    jack().to('jack')
    for a, x in enumerate(axles):
        s = M.Soup(); s.tube([(x, -half-.04, TIRE), (x, half+.04, TIRE)], .038, 10, FR)
        for sd in (-1, 1):
            y = sd*.445
            for i, (l, z) in enumerate(((.345, .445), (.27, .436), (.19, .427))):                                    # leaf spring, three leaves
                d = (.445-z); pts = [(-l, z), (-l*.45, .412-d*.9), (l*.45, .412-d*.9), (l, z)]
                for (x0, h0), (x1, h1) in zip(pts, pts[1:]): s.beam((x+x0, y, h0+.004), (x+x1, y, h1+.004), .045, .009, m=ST)
            s.box((x-.055, y-.045, .305), (x+.055, y+.045, .318), ST)
            for q in (-1, 1):
                for g in (-1, 1): s.tube([(x+q*.042, y+g*.033, .295), (x+q*.042, y+g*.033, .432)], .007, 5, CH)
            s.tube([(x, sd*(half-.005), TIRE), (x, sd*(half+.012), TIRE)], .135, 14, FR); s.tube([(x, sd*(half+.012), TIRE), (x, sd*(half+.085), TIRE)], [.128, .122], 14, ST)      # back plate and drum
            s.tube([(x-.05, sd*(half-.02), TIRE+.03), (x-.05, y*1.1, TIRE+.045), (x-.12, y, .47)], .006, 5, BK)
        s.to(f'axle_{a}')
