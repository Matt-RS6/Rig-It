"""The decals for the livery shop: every one drawn here as vector shapes, original work, no real brands.

    python3 rigit/tools/decals.py [preview.png]
writes  rigit/ui/rigit_decals.dds            one sheet, coverage only (white, BC3), with all mip levels
        rigit/scripts/rigit_decal_defs.as    names, groups, sizes, colours, where everything is on the sheet

A decal is a list of layers, drawn in order, each in one of up to three colours the player can change. A layer is any
shapely geometry in the decal's own space (x right, y up, 0..w by 0..h). Side decals are drawn as seen on the left
side of the truck: its front is on the left, so flames and stripes run off to the right.
Letters come from one set of pen strokes, in three styles.  To add a decal: write a function, add a line to DECALS.
"""
import os, sys, math, random, numpy as np, cv2
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box, GeometryCollection
from shapely.ops import unary_union
from shapely import affinity as A
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
SHEET_W, SHEET_H, PAD = 4096, 4096, 8

# ------------------------------------------------------------------ drawing tools
def bez(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2, p3 = (np.array(p, float) for p in (p0, p1, p2, p3))
    return [tuple(q) for q in (1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3]
def path(start, *segs):
    """segs: (x, y) line, or (c1, c2, end) curve"""
    P = [start]
    for s in segs: P += [s] if not isinstance(s[0], (tuple, list)) else bez(P[-1], *s)[1:]
    return P
def poly(P): g = Polygon(P); return g if g.is_valid else g.buffer(0)
def rnd(g, r): return g.buffer(-r).buffer(2*r).buffer(-r) if r else g
def line(P, w, cap='round', join='round'): return LineString(P).buffer(w/2, cap_style=cap, join_style=join, mitre_limit=2.5)
def star(cx, cy, R, r, n=5, a0=90): return poly([(cx+(R if i % 2 == 0 else r)*math.cos(math.radians(a0+180*i/n)), cy+(R if i % 2 == 0 else r)*math.sin(math.radians(a0+180*i/n))) for i in range(2*n)])
def ngon(cx, cy, R, n, a0=90): return poly([(cx+R*math.cos(math.radians(a0+360*i/n)), cy+R*math.sin(math.radians(a0+360*i/n))) for i in range(n)])
def disc(cx, cy, r): return Point(cx, cy).buffer(r, 48)
def U(*g): return unary_union([x for x in g if x is not None])
def tapered(P, w0, w1):
    """A stroke that gets thinner (or fatter) along the way"""
    P = np.array(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]+1e-9; n = np.stack([-d[:, 1], d[:, 0]], 1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = (w0+(w1-w0)*(s/s[-1]))[:, None]/2
    return poly(list(map(tuple, P+n*w))+list(map(tuple, (P-n*w)[::-1])))

# ------------------------------------------------------------------ letters: pen strokes in a cell 1 high
c = .16                                           # corner cut
G = {'A': (.66, [[(0,0),(0,.66),(.17,1),(.49,1),(.66,.66),(.66,0)], [(0,.36),(.66,.36)]]),
 'B': (.62, [[(0,0),(0,1),(.46,1),(.60,.88),(.60,.66),(.48,.53),(0,.53)], [(.48,.53),(.62,.40),(.62,.13),(.48,0),(0,0)]]),
 'C': (.60, [[(.60,.74),(.60,1-c),(.60-c,1),(c,1),(0,1-c),(0,c),(c,0),(.60-c,0),(.60,c),(.60,.26)]]),
 'D': (.62, [[(0,0),(0,1),(.42,1),(.62,.80),(.62,.20),(.42,0),(0,0)]]),
 'E': (.54, [[(.54,1),(0,1),(0,0),(.54,0)], [(0,.51),(.44,.51)]]), 'F': (.54, [[(.54,1),(0,1),(0,0)], [(0,.50),(.44,.50)]]),
 'G': (.62, [[(.62,.76),(.62,1-c),(.62-c,1),(c,1),(0,1-c),(0,c),(c,0),(.62-c,0),(.62,c),(.62,.46),(.36,.46)]]),
 'H': (.62, [[(0,0),(0,1)], [(.62,0),(.62,1)], [(0,.51),(.62,.51)]]), 'I': (0, [[(0,0),(0,1)]]),
 'J': (.54, [[(.54,1),(.54,c),(.54-c,0),(c,0),(0,c),(0,.30)]]), 'K': (.62, [[(0,0),(0,1)], [(.60,1),(.10,.50),(.62,0)]]),
 'L': (.52, [[(0,1),(0,0),(.52,0)]]), 'M': (.80, [[(0,0),(0,1),(.40,.42),(.80,1),(.80,0)]]), 'N': (.64, [[(0,0),(0,1),(.64,0),(.64,1)]]),
 'O': (.62, [[(c,0),(0,c),(0,1-c),(c,1),(.62-c,1),(.62,1-c),(.62,c),(.62-c,0),(c,0)]]),
 'P': (.60, [[(0,0),(0,1),(.60-c,1),(.60,1-c),(.60,.42+c),(.60-c,.42),(0,.42)]]),
 'Q': (.62, [[(c,0),(0,c),(0,1-c),(c,1),(.62-c,1),(.62,1-c),(.62,c),(.62-c,0),(c,0)], [(.34,.32),(.64,0)]]),
 'R': (.62, [[(0,0),(0,1),(.60-c,1),(.60,1-c),(.60,.44+c),(.60-c,.44),(0,.44)], [(.30,.44),(.62,0)]]),
 'S': (.58, [[(.58,.78),(.58,1-c),(.58-c,1),(c,1),(0,1-c),(0,.52+c),(c,.52),(.58-c,.52),(.58,.52-c),(.58,c),(.58-c,0),(c,0),(0,c),(0,.22)]]),
 'T': (.64, [[(0,1),(.64,1)], [(.32,1),(.32,0)]]), 'U': (.62, [[(0,1),(0,c),(c,0),(.62-c,0),(.62,c),(.62,1)]]), 'V': (.66, [[(0,1),(.33,0),(.66,1)]]),
 'W': (.90, [[(0,1),(.20,0),(.45,.62),(.70,0),(.90,1)]]), 'X': (.64, [[(0,0),(.64,1)], [(0,1),(.64,0)]]), 'Y': (.66, [[(0,1),(.33,.48),(.66,1)], [(.33,.48),(.33,0)]]),
 'Z': (.60, [[(0,1),(.60,1),(0,0),(.60,0)]]),
 '0': (.58, [[(c,0),(0,c),(0,1-c),(c,1),(.58-c,1),(.58,1-c),(.58,c),(.58-c,0),(c,0)]]), '1': (.26, [[(0,.80),(.26,1),(.26,0)]]),
 '2': (.56, [[(0,.76),(0,1-c),(c,1),(.56-c,1),(.56,1-c),(.56,.62),(0,.10),(0,0),(.56,0)]]),
 '3': (.56, [[(0,.80),(0,1-c),(c,1),(.56-c,1),(.56,1-c),(.56,.52+c*.8),(.44,.52),(.20,.52)], [(.44,.52),(.56,.52-c*.8),(.56,c),(.56-c,0),(c,0),(0,c),(0,.20)]]),
 '4': (.62, [[(.46,0),(.46,1),(0,.32),(0,.25),(.62,.25)]]), '5': (.56, [[(.54,1),(0,1),(0,.56),(.56-c,.56),(.56,.56-c),(.56,c),(.56-c,0),(c,0),(0,c),(0,.18)]]),
 '6': (.58, [[(.56,.80),(.56,1-c),(.56-c,1),(c,1),(0,1-c),(0,c),(c,0),(.58-c,0),(.58,c),(.58,.54-c),(.58-c,.54),(0,.54)]]), '7': (.56, [[(0,1),(.56,1),(.56,.88),(.20,0)]]),
 '8': (.58, [[(c,.52),(0,.52+c*.8),(0,1-c),(c,1),(.58-c,1),(.58,1-c),(.58,.52+c*.8),(.58-c,.52),(c,.52),(0,.52-c*.8),(0,c),(c,0),(.58-c,0),(.58,c),(.58,.52-c*.8),(.58-c,.52)]]),
 '9': (.58, [[(.02,.20),(.02,c),(.02+c,0),(.58-c,0),(.58,c),(.58,1-c),(.58-c,1),(c,1),(0,1-c),(0,.46+c),(c,.46),(.58,.46)]]),
 '&': (.70, [[(.70,0),(.10,.74),(.10,.88),(.21,1),(.36,1),(.46,.88),(.46,.74),(0,.34),(0,.14),(.14,0),(.40,0),(.68,.36)]]),
 '-': (.36, [[(0,.48),(.36,.48)]]), '.': (0, [[(0,.0),(.001,0)]]), "'": (0, [[(0,1),(0,.80)]]), '!': (0, [[(0,1),(0,.36)], [(0,.0),(.001,0)]]), '/': (.44, [[(0,-.05),(.44,1.05)]]),
 '#': (.66, [[(.16,0),(.24,1)], [(.44,0),(.52,1)], [(0,.33),(.66,.33)], [(.02,.67),(.68,.67)]])}
CHARS = ''.join(G); FONTS = ['Block', 'Round', 'Slab']; PEN = [.215, .165, .17]
def glyph(ch, font):
    """-> geometry with its baseline at 0 and capital height 1, starting at x = 0; its width"""
    w, S = G[ch]; pen = PEN[font]; fit = lambda p: (p[0]*(1.06 if font == 1 else 1)+pen/2, pen/2+p[1]*(1-pen)); g = []
    for s in S:
        shut = s[0] == s[-1]; P = [fit(p) for p in s]
        if font == 1: g.append(line(P if not shut else P+P[1:2], pen))
        elif shut: r = Polygon(P); g.append(r.buffer(pen/2, join_style='mitre', mitre_limit=2.5).difference(r.buffer(-pen/2, join_style='mitre', mitre_limit=2.5)))
        else: g.append(line(P, pen, 'square' if s[0][0] == s[-1][0] == 0 and len(s) == 2 and ch in ".!" else 'flat', 'mitre'))
        if font != 1 and not shut and ch not in ".-'!/#&":
            for a, b, sa in ((P[0], P[1], s[0]), (P[-1], P[-2], s[-1])):
                up = abs(a[0]-b[0]) < .45*abs(a[1]-b[1])
                if sa[1] in (0, 1) and up:                 # run the stroke on to the line the others stand on
                    e = (a[0]+(a[0]-b[0])/abs(a[1]-b[1])*pen/2, a[1]+math.copysign(pen/2, a[1]-b[1])); g.append(line([a, e], pen, 'flat', 'mitre'))
                    if font == 2: g.append(box(e[0]-pen*.98, min(e[1], e[1]-math.copysign(pen*.62, a[1]-b[1])), e[0]+pen*.98, max(e[1], e[1]-math.copysign(pen*.62, a[1]-b[1]))))
                elif abs(a[1]-b[1]) < 1e-6 and sa[0] in (0, w): g.append(line([a, (a[0]+math.copysign(pen/2, a[0]-b[0]), a[1])], pen, 'flat', 'mitre'))
    g = U(*g)
    if font != 1 and ch in ".!'": g = {'.': box(0, 0, pen, pen), "'": box(0, .66, pen, 1), '!': U(box(0, 0, pen, pen), box(0, .34, pen, 1))}[ch]
    elif font != 1 and ch != 'Q': g = g.intersection(box(-9, 0, 9, 1))
    if font == 1: g = rnd(g, .03)
    x0, _, x1, _ = g.bounds; return A.translate(g, -x0, 0), x1-x0
GAP = [.10, .11, .07]
def text(s, x, y, h, font=0, wide=None, slant=0, mid=True, track=0):
    """A line of lettering as one shape, centred on x (or starting there), baseline y; `wide`: squeezed to fit"""
    out, at = [], 0
    for ch in s:
        if ch == ' ': at += .34; continue
        g, w = glyph(ch, font); out.append(A.translate(g, at, 0)); at += w+GAP[font]+track
    g = U(*out); k = h if wide is None else min(h*3, wide/max(1e-6, g.bounds[2]-g.bounds[0]))
    g = A.scale(g, k, h, origin=(0, 0)); g = A.affine_transform(g, [1, slant, 0, 1, 0, 0]) if slant else g; b = g.bounds
    return A.translate(g, x-(b[0]+b[2])/2 if mid else x-b[0], y)

# ------------------------------------------------------------------ the decals
def solid(): return 1, 1, [(0, box(0, 0, 1, 1))]
def racing(): return 40, 60, [(0, U(box(0, 0, 40, 25), box(0, 35, 40, 60)))]
def racing3(): return 40, 60, [(1, U(box(0, 0, 40, 2.5), box(0, 57.5, 40, 60))), (0, U(box(0, 6, 40, 27), box(0, 33, 40, 54)))]
def rally(): return 40, 60, [(0, box(0, 18, 40, 60)), (1, U(box(0, 9, 40, 14), box(0, 0, 40, 5)))]
def band_pin(): return 40, 60, [(0, box(0, 9, 40, 51)), (1, U(box(0, 0, 40, 4), box(0, 56, 40, 60)))]
def band_step():
    """Two-tone edge that steps down towards the front, late eighties style"""
    return 300, 60, [(0, poly([(0,0),(300,0),(300,60),(120,60),(92,34),(0,34)])), (1, poly([(0,38),(90.4,38),(114,60),(107,60),(88,42.5),(0,42.5)]))]
def pin1(): return 40, 10, [(0, box(0, 0, 40, 10))]
def pin2(): return 40, 24, [(0, box(0, 14, 40, 24)), (1, box(0, 0, 40, 5))]
def pin_scroll():
    a = [line(path((0, 22), (210, 22)), 2.0, 'flat'), line(path((210, 22), ((236, 22), (246, 40), (264, 40)), ((280, 40), (284, 24), (270, 22)), ((260, 21), (257, 31), (265, 32))), 2.0)]
    b = [line(path((0, 14), (196, 14)), 1.3, 'flat'), line(path((196, 14), ((222, 14), (232, 2), (252, 2)), ((270, 2), (276, 14), (290, 14))), 1.3), tapered(path((150, 14), ((180, 14), (190, 6), (206, 4))), 1.4, .2), disc(294, 14, 1.8)]
    return 300, 44, [(0, U(*a)), (1, U(*b))]
def sweep():
    """Nineties swoosh: a fat blade that thins out to the rear, with two thin ones under it"""
    a = poly(path((0, 30), ((70, 44), (170, 58), (300, 60)), ((190, 50), (90, 26), (22, 8)), (0, 30)))
    b = poly(path((34, 7), ((110, 28), (200, 44), (292, 50)), ((205, 38), (120, 18), (52, 0)), (34, 7))); c_ = poly(path((66, 0), ((140, 18), (210, 32), (282, 41)), ((215, 27), (150, 12), (92, 0)), (66, 0)))
    return 300, 60, [(0, a), (1, b), (2, c_)]
def fadebars():
    g = []; y = 0
    for i in range(7): h = 11-i*1.45; g.append(poly([(i*9, y), (300-i*4, y), (300-i*4+h*.6, y+h), (i*9+h*.6, y+h)])); y += h+2.2+i*.35
    return 306, y-4.3, [(0, U(*g[:4])), (1, U(*g[4:]))]
def slabs():
    """A band that breaks up into slanted pieces"""
    g = [poly([(0, 0), (118, 0), (142, 40), (0, 40)])]; x = 126
    for i in range(8): w = 25-i*2.9; g.append(poly([(x, 0), (x+w, 0), (x+w+24, 40), (x+24, 40)])); x += w+7+i*.4
    return x+24, 40, [(0, U(*g[:5])), (1, U(*g[5:]))]
def hockey(): return 300, 80, [(0, poly([(0, 8), (228, 8), (282, 80), (300, 80), (240, 0), (0, 0)]).buffer(0)), (1, poly([(0, 13), (224, 13), (274, 80), (279, 80), (227, 11), (0, 11)]))]
def zigzag():
    P = [(0, 20), (70, 20), (92, 44), (112, 6), (134, 50), (156, 12), (176, 40), (192, 24), (300, 24)]
    a = line(P, 9, 'flat', 'mitre'); b = A.translate(line(P, 3, 'flat', 'mitre'), 0, -11)
    return 300, 58, [(0, a.intersection(box(0, 0, 300, 58))), (1, b.intersection(box(0, 0, 300, 58)))]
def ribbon():
    a = line(path((0, 14), ((60, 14), (90, 46), (150, 34)), ((210, 22), (230, 50), (300, 46))), 13, 'flat'); b = line(path((0, 32), ((64, 32), (92, 8), (150, 18)), ((214, 28), (232, 10), (300, 20))), 7, 'flat')
    f = box(0, 0, 300, 58); return 300, 58, [(1, b.intersection(f)), (0, a.intersection(f))]
def licks(H, tips, bays, x0=0, y0=0):
    """Hot rod flames, top to bottom: pointed tips (x, y, how it bends just before the point) with round bays between them (x, y, radius)"""
    P = [(x0, y0+H)]
    for i, (x, y, s) in enumerate(tips):
        fx, fy = P[-1]; d = x-fx; P += bez(P[-1], (fx+d*.42, fy), (x-d*.38, y+s), (x, y), 40)[1:]
        if i == len(tips)-1: P += bez((x, y), (x-(x-x0)*.38, y+s), (x0+(x-x0)*.35, y0), (x0, y0), 40)[1:]; break
        bx, by, r = bays[i]; d = x-bx; P += bez((x, y), (x-d*.40, y+s), (bx+d*.42, by+r), (bx, by+r), 40)[1:]
        P += [(bx-r*1.15*math.sin(t), by+r*math.cos(t)) for t in np.linspace(0, math.pi, 18)[1:]]
    return poly(P)
def flames():
    f = licks(100, [(196, 97, -8), (300, 74, 9), (232, 45, -9), (286, 24, 8), (168, 4, 6)], [(92, 82, 5.5), (128, 57, 4.5), (82, 36, 5.5), (116, 12, 4)])
    core = licks(86, [(124, 88, -6), (206, 73, 6), (150, 46.5, -5), (196, 24.5, 5), (104, 10, 4)], [(44, 80, 6.5), (72, 57, 6), (34, 36, 7), (60, 16, 5)], 0, 7).intersection(f.buffer(-2.6))
    e = box(0, -4, 304, 104); m = lambda g: A.translate(g, 0, 4); return 304, 108, [(1, m(f.buffer(2.8).intersection(e))), (0, m(f)), (2, m(core))]
def flame_low():
    f = licks(48, [(178, 45, -6), (300, 26, 8), (214, 6, 7)], [(84, 33, 4.6), (122, 14, 4)]); m = lambda g: A.translate(g, 0, 3)
    return 304, 54, [(1, m(f.buffer(2.3).intersection(box(0, -3, 304, 51)))), (0, m(f))]
def flame_line():
    f = licks(62, [(190, 58, -7), (300, 34, 9), (226, 7, 8)], [(88, 43, 5.5), (120, 19, 4.6)]); m = lambda g: A.translate(g, 0, 3)
    return 304, 68, [(0, m(f.buffer(1.2).difference(f.buffer(-1.3)).intersection(box(4, -3, 304, 65))))]
def checkers(nx, ny): return nx*10, ny*10, [(0, U(*[box(i*10, j*10, i*10+10, j*10+10) for i in range(nx) for j in range(ny) if (i+j) % 2 == 0])), (1, U(*[box(i*10, j*10, i*10+10, j*10+10) for i in range(nx) for j in range(ny) if (i+j) % 2]))]
def check_fade():
    rs = random.Random(4); g = []
    for i in range(20):
        for j in range(6):
            s = 5*(1-i/21)**.7
            if (i+j) % 2 == 0: g.append(box(i*10+5-s, j*10+5-s, i*10+5+s, j*10+5+s))
    return 200, 60, [(0, U(*g))]
def hazard():
    f = box(0, 0, 400, 30); return 400, 30, [(1, f), (0, U(*[poly([(x, 0), (x+20, 0), (x+50, 30), (x+30, 30)]) for x in range(-40, 401, 40)]).intersection(f))]
def disc_(): return 100, 100, [(0, disc(50, 50, 50))]
def race_disc(): return 100, 100, [(1, disc(50, 50, 50)), (0, disc(50, 50, 45))]
def ring(): return 100, 100, [(0, disc(50, 50, 50).difference(disc(50, 50, 38)))]
def square(): return 100, 100, [(0, box(0, 0, 100, 100))]
def soft_square(): return 100, 100, [(0, box(16, 16, 84, 84).buffer(16))]
def triangle(): return 100, 88, [(0, poly([(0, 0), (100, 0), (50, 88)]))]
def diamond(): return 70, 100, [(0, poly([(35, 0), (70, 50), (35, 100), (0, 50)]))]
def wedge(): return 200, 60, [(0, poly([(0, 0), (200, 0), (200, 60)]))]
def star5(): return 100, 96, [(0, star(50, 43.5, 52.5, 20))]
def star_line(): g = star(50, 43.5, 52.5, 20); return 100, 96, [(0, g), (1, g.buffer(-5, join_style='mitre'))]
def star_nautical():
    a = []; 
    for i in range(5): t, q = math.radians(90+72*i), math.radians(90+72*i+36); a.append(poly([(50, 43.5), (50+52.5*math.cos(t), 43.5+52.5*math.sin(t)), (50+20*math.cos(q), 43.5+20*math.sin(q))]))
    return 100, 96, [(1, star(50, 43.5, 52.5, 20)), (0, U(*a))]
def burst(): return 100, 100, [(0, star(50, 50, 50, 34, 16)), (1, star(50, 50, 40, 27, 16))]
def star_trail():
    g = [star(262, 32, 32, 12.5)]; b = []
    for i, (y, x0) in enumerate(((50, 60), (41, 20), (32, 0), (23, 24), (14, 70))): b.append(poly([(x0, y), (240 if i in (1, 3) else 232 if i == 2 else 244, y-3), (240 if i in (1, 3) else 232 if i == 2 else 244, y+3)]))
    return 294, 64, [(1, U(*b).difference(g[0].buffer(4))), (0, g[0])]
def arrow(): return 160, 80, [(0, poly([(0, 26), (92, 26), (92, 0), (160, 40), (92, 80), (92, 54), (0, 54)]))]
def chevrons(): return 150, 60, [(0, U(*[poly([(x, 0), (x+18, 0), (x+48, 30), (x+18, 60), (x, 60), (x+30, 30)]) for x in (0, 34)])), (1, U(*[poly([(x, 0), (x+18, 0), (x+48, 30), (x+18, 60), (x, 60), (x+30, 30)]) for x in (68, 102)]))]
def bolt(): g = poly([(38, 100), (92, 100), (64, 62), (96, 62), (22, 0), (44, 46), (12, 46)]); return 108, 104, [(1, A.translate(g, 6, -0).buffer(3).intersection(box(0, 0, 108, 104))), (0, g)]
def heart(): return 100, 90, [(0, poly(path((50, 0), ((20, 24), (0, 42), (0, 62)), ((0, 82), (14, 90), (26, 90)), ((38, 90), (46, 82), (50, 74)), ((54, 82), (62, 90), (74, 90)), ((86, 90), (100, 82), (100, 62)), ((100, 42), (80, 24), (50, 0)))))]
def shield_shape(w=100, h=112): return poly(path((w*.5, 0), ((w*.22, h*.12), (0, h*.30), (0, h*.60)), (0, h*.92), ((w*.2, h*.90), (w*.36, h*.94), (w*.5, h)), ((w*.64, h*.94), (w*.8, h*.90), (w, h*.92)), (w, h*.60), ((w, h*.30), (w*.78, h*.12), (w*.5, 0))))
def shield(): g = shield_shape(); return 100, 112, [(0, g), (1, g.buffer(-5)), (0, g.buffer(-8))]
def pine(x, y, h, w=.42):
    g = []; 
    for i in range(4): t = y+h*(.12+.21*i); k = w*h*(1-.21*i)/2; g.append(poly([(x-k, t), (x+k, t), (x, t+h*(.36 if i < 3 else .25))]))
    return U(*g, box(x-h*.03, y, x+h*.03, y+h*.2))
RIDGE = [(0, 40), (22, 58), (34, 52), (62, 86), (72, 78), (104, 118), (122, 96), (132, 104), (158, 70), (170, 78), (196, 100), (214, 80), (228, 88), (262, 52), (274, 58), (300, 42)]
def mountain():
    """Peaks, a low sun and a lake with pines on the shore: the picture every van had"""
    f = box(0, 0, 300, 130); m = poly(RIDGE+[(300, 34), (0, 34)]); sun = disc(238, 98, 20)
    snow = U(poly([(104, 118), (122, 96), (116, 99), (110, 92), (103, 101), (95, 93), (88, 98.5)]), poly([(62, 86), (72, 78), (66, 78), (60, 73), (55, 77.5)]), poly([(196, 100), (214, 80), (205, 85), (197, 78), (190, 88), (184, 90.5)]))
    rays = U(*[box(0, 30.5-i*6, 300, 32.5-i*6) for i in range(0)])
    water = U(*[poly([(a, y), (b, y), (b-9, y+h), (a+9, y+h)]) for a, b, y, h in ((18, 150, 24, 3.2), (170, 290, 26, 2.4), (52, 250, 16.5, 3), (205, 282, 11, 2.4), (30, 128, 9, 2.6), (96, 226, 2, 2.6))])
    trees = U(*[pine(x, 28, h) for x, h in ((8, 34), (22, 44), (38, 30), (52, 36), (262, 32), (276, 46), (291, 36), (246, 24))], box(0, 28, 64, 31.5), box(238, 28, 300, 31.5))
    return 300, 130, [(1, sun.difference(m)), (0, m.difference(snow.buffer(.1)).difference(trees.buffer(1.8))), (2, U(snow, water).intersection(f)), (0, trees)]
def pines():
    rs = random.Random(2); g = [box(0, 0, 300, 6)]; x = 4
    while x < 298: h = rs.uniform(26, 62); g.append(pine(x, 2, h).intersection(box(0, 0, 300, 70))); x += h*rs.uniform(.24, .36)
    return 300, 66, [(0, U(*g))]
def waves():
    def crest(x, y, s): return poly(path((x, y), ((x+s*.5, y), (x+s*.55, y+s*.62), (x+s*1.0, y+s*.60)), ((x+s*1.26, y+s*.58), (x+s*1.24, y+s*.26), (x+s*1.02, y+s*.30)), ((x+s*1.12, y+s*.40), (x+s*1.0, y+s*.50), (x+s*.92, y+s*.38)), ((x+s*.84, y+s*.2), (x+s*1.02, y+.02*s), (x+s*1.3, y)), (x, y)))
    f = box(0, 0, 300, 50); return 300, 50, [(1, U(box(0, 0, 300, 7), *[crest(x-30, 6, 46) for x in range(0, 330, 50)]).intersection(f)), (0, U(box(0, 0, 300, 5), *[crest(x-52, 3, 58) for x in range(0, 380, 58)]).intersection(f))]
def mud(seed, up):
    """Thrown up by a wheel: a ragged pool with drops flying back and up"""
    rs = random.Random(seed); g = []; mid, wide = (26, 13) if up else (7, 9)
    for i in range(46):
        a = math.radians(rs.gauss(mid, wide)); r = abs(rs.gauss(0, 62))+rs.uniform(0, 34); s = max(1.2, rs.uniform(3, 14)*(1-r/230)); x, y = r*math.cos(a), r*math.sin(a); e = r*.12+s*1.4
        g += [tapered([(x-math.cos(a)*e*1.3, y-math.sin(a)*e*1.3), (x-math.cos(a)*e*.6, y-math.sin(a)*e*.6), (x, y)], s*.25, s*1.7), disc(x, y, s*.92)]
    for i in range(80): a = math.radians(rs.gauss(mid+2, wide*1.3)); r = rs.uniform(50, 190); g.append(disc(r*math.cos(a), r*math.sin(a), rs.uniform(.7, 2.8)))
    g += [A.translate(A.scale(disc(0, 0, 1), rs.uniform(12, 30), rs.uniform(6, 12)), rs.uniform(-20, 44), rs.uniform(-10, 18)) for _ in range(12)]
    m = rnd(U(*g), 1.4).intersection(box(-60, -26, 196, 104)); b = m.bounds; return b[2]-b[0], b[3]-b[1], [(0, A.translate(m, -b[0], -b[1]))]
def mud_side():
    rs = random.Random(9); P = [(0, 0)]; x = 0
    while x < 300: h = 14+16*math.exp(-((x-60)/46)**2)+20*math.exp(-((x-236)/40)**2)+rs.uniform(-6, 7); P.append((x, h)); x += rs.uniform(5, 13)
    P += [(300, 14), (300, 0)]; m = rnd(poly(P), 2.2); g = [m]
    for _ in range(90): x = rs.uniform(4, 296); y = 14+20*math.exp(-((x-60)/46)**2)+24*math.exp(-((x-236)/40)**2)+abs(rs.gauss(0, 12)); g.append(A.scale(disc(x, y, rs.uniform(.6, 2.7)), 1.3, 1))
    return 300, 62, [(0, U(*g).intersection(box(0, 0, 300, 62)))]
# ---- companies in Calder County that would pay for lettering
def lg_freight():
    d = poly([(0, 34), (34, 68), (68, 34), (34, 0)]); road = poly([(29, 6), (39, 6), (35.4, 60), (32.6, 60)])
    r = A.translate(glyph('R', 0)[0], 0, 0); r = A.scale(r, 34, 34, origin=(0, 0)); b = r.bounds; r = A.translate(r, 34-(b[0]+b[2])/2, 17)
    w = [poly([(74+i*3, 60-i*12), (232-i*26, 60-i*12), (226-i*26, 52-i*12), (77+i*3, 52-i*12)]) for i in range(0)]
    return 260, 68, [(0, d), (1, r), (0, text('RIGBY', 80, 26, 40, 0, slant=.18, mid=False)), (1, U(text('FREIGHT LINES', 80, 5, 14, 0, slant=.18, mid=False), poly([(80, 21.5), (253, 21.5), (252, 23.5), (80, 23.5)])))]
def lg_timber():
    b = disc(50, 50, 50).difference(disc(50, 50, 45.5)); m = disc(50, 50, 43); g = U(pine(50, 30, 58, .5), pine(29, 30, 38, .5), pine(71, 30, 38, .5)).intersection(m)
    return 212, 100, [(0, U(b, g, m.intersection(box(0, 0, 100, 29)))), (1, text('SINCE 1951', 50, 17, 6.6, 0)), (0, text('HALDANE', 108, 51, 25, 2, mid=False, wide=104)), (0, box(108, 45, 212, 47)), (0, text('TIMBER CO.', 108, 25, 16, 2, mid=False, wide=104))]
def lg_cab():
    n = 26; ch = U(*[box(i*8, j*8+44, i*8+8, j*8+52) for i in range(n) for j in range(2) if (i+j) % 2 == 0])
    return 208, 64, [(0, ch), (1, text('MERRIN CAB CO.', 104, 17, 22, 1, wide=206)), (1, text('ANYWHERE IN THE COUNTY', 104, 2, 9, 1, wide=150))]
def lg_farm():
    barn = poly([(20, 22), (20, 52), (32, 70), (50, 78), (68, 70), (80, 52), (80, 22)]); door = U(box(41, 22, 59, 46)); x = U(line([(41, 22), (59, 46)], 2.2, 'flat'), line([(41, 46), (59, 22)], 2.2, 'flat'), line([(41, 22), (41, 46), (59, 46), (59, 22)], 2.2, 'square', 'mitre'))
    rows = U(*[poly([(50+(i-3.5)*9, 20), (50+(i-2.5)*9-3, 20), (50+(i-2.5)*22-6, 0), (50+(i-3.5)*22, 0)]) for i in range(7)]).intersection(box(-10, 0, 110, 20)); sun = U(*[A.rotate(poly([(48, 92), (52, 92), (50, 108)]), a, origin=(50, 50)) for a in range(-60, 61, 20)], disc(50, 50, 40).difference(disc(50, 50, 37)).intersection(box(0, 55, 100, 100)))
    s = lambda g: A.translate(A.scale(g, .8, .8, origin=(0, 0)), 14, 0)
    return 238, 87, [(1, s(sun)), (0, s(barn.difference(door).difference(disc(50, 60, 5)))), (0, s(x)), (1, s(rows)), (0, text('HALVORSEN', 172, 45, 22, 2, wide=128)), (1, text('FAMILY FARM', 172, 24, 13, 0, wide=128)), (0, box(108, 38.5, 236, 40.5))]
def lg_tow():
    g = shield_shape(92, 100); hook = U(line([(46, 84), (46, 60)], 8, 'flat'), line(path((46, 62), ((46, 54), (66, 52), (66, 36)), ((66, 14), (28, 14), (28, 36))), 9, 'flat'), poly([(20, 36), (37, 36), (30, 50)]), disc(46, 84, 9).difference(disc(46, 84, 4)))
    return 244, 100, [(0, g), (1, g.buffer(-3.5).difference(g.buffer(-6))), (1, hook), (0, text('CALDER', 98, 50, 36, 0, slant=.2, mid=False, wide=140)), (0, text('TOWING', 98, 21, 22, 0, slant=.2, mid=False, wide=96)), (1, text('DAY OR NIGHT', 98, 6, 9.5, 0, slant=.2, mid=False, wide=140))]
def lg_garage():
    a = line([(18, 18), (72, 72)], 12, 'flat'); J = lambda x, y, r: disc(x, y, 17).difference(A.rotate(box(x-5.5, y-1, x+5.5, y+24), r, origin=(x, y))); w = U(a, J(76, 76, -45), J(14, 14, 135)); w2 = A.scale(w, -1, 1, origin=(45, 45))
    return 236, 92, [(0, U(w.difference(w2.buffer(0)), w)), (1, w2.difference(w.buffer(3.4)).difference(box(0, 0, 0, 0))), (0, text('REDFIELD', 102, 45, 27, 0, mid=False, wide=132)), (1, text('GARAGE', 102, 20, 19, 0, mid=False, wide=132)), (0, box(102, 40, 234, 42.2))]
def lg_fish():
    gull = poly(path((0, 40), ((26, 62), (48, 58), (62, 44)), ((74, 58), (98, 64), (126, 46)), ((100, 54), (84, 48), (70, 32)), ((66, 27), (58, 27), (54, 32)), ((40, 48), (22, 50), (0, 40))))
    w = U(*[line(path((x, y), ((x+8, y+7), (x+16, y+7), (x+22, y)), ((x+28, y-7), (x+36, y-7), (x+44, y))), 3.6, 'flat') for x, y in ((8, 20), (52, 20), (30, 9), (74, 9))]).intersection(box(6, 0, 120, 40))
    return 246, 64, [(0, gull), (1, w), (0, text('GULL BAY', 130, 28, 26, 1, mid=False, wide=114)), (1, text('FISH & ICE', 130, 7, 14, 1, mid=False, wide=114))]

S, F_, P_, T_, H_, L_ = 'Stripes', 'Flames', 'Pinstripes', 'Shapes', 'Scenes', 'Companies'; BANDS = 'Two-tone'
W, K, R_, Y, O, B, N_, GR, TN, SV = 0xf2efe6, 0x16181b, 0xc22a22, 0xf4b81f, 0xe8641c, 0x2458a6, 0x14284e, 0x1f5a36, 0x8a6a42, 0xb9bec2
# id, name, group, drawing, height in metres, colours, does it have to read the same way on both sides, pixels per unit of its height
DECALS = [
 ('racing','Racing stripes',S,racing,.62,(W,),0,64), ('racing3','Edged racing stripes',S,racing3,.62,(W,R_),0,96), ('rally','Rally stripe',S,rally,.42,(K,O),0,96), ('sweep','Blade',S,sweep,.44,(N_,B,0x62b0c8),0,300),
 ('fadebars','Fading bars',S,fadebars,.46,(R_,O),0,256), ('slabs','Broken band',S,slabs,.24,(B,0x62b0c8),0,192), ('hockey','Hockey stick',S,hockey,.42,(K,SV),0,288), ('zigzag','Jolt',S,zigzag,.34,(0x1f8f8a,0x7a3f98),0,256), ('ribbon','Ribbon',S,ribbon,.34,(R_,Y),0,256), ('slope','Wedge',S,wedge,.42,(K,),0,160),
 ('band','Plain band',BANDS,solid,.26,(W,),0,16), ('band_pin','Band with pinstripes',BANDS,band_pin,.30,(W,W),0,96), ('band_step','Stepped band',BANDS,band_step,.42,(SV,R_),0,224),
 ('flames','Hot rod flames',F_,flames,.62,(O,R_,Y),0,390), ('flame_low','Low flames',F_,flame_low,.34,(Y,R_),0,256), ('flame_line','Flame outline',F_,flame_line,.40,(W,),0,320),
 ('pin1','Pinstripe',P_,pin1,.012,(W,),0,16), ('pin2','Double pinstripe',P_,pin2,.030,(W,Y),0,48), ('pin_scroll','Scroll end',P_,pin_scroll,.16,(Y,W),0,224),
 ('disc','Disc',T_,disc_,.40,(W,),1,224), ('race_disc','Number disc',T_,race_disc,.46,(W,K),1,256), ('ring','Ring',T_,ring,.40,(W,),1,224), ('square','Square',T_,square,.40,(W,),1,16), ('soft_square','Rounded square',T_,soft_square,.40,(W,),1,160), ('triangle','Triangle',T_,triangle,.36,(Y,),1,160), ('diamond','Diamond',T_,diamond,.40,(Y,),1,160),
 ('star','Star',T_,star5,.40,(W,),1,224), ('star_line','Edged star',T_,star_line,.40,(W,B),1,224), ('star_nautical','Compass star',T_,star_nautical,.40,(W,B),1,224), ('burst','Burst',T_,burst,.44,(Y,R_),1,256), ('star_trail','Shooting star',T_,star_trail,.26,(W,B),0,224), ('arrow','Arrow',T_,arrow,.24,(W,),0,192), ('chevrons','Chevrons',T_,chevrons,.24,(R_,W),0,160),
 ('bolt','Lightning',T_,bolt,.44,(Y,K),0,256), ('heart','Heart',T_,heart,.32,(R_,),1,192), ('shield','Shield',T_,shield,.46,(B,W),1,256), ('checkers','Checkers',T_,lambda: checkers(16, 3),.24,(K,W),1,96), ('check_band','Checker band',T_,lambda: checkers(48, 2),.10,(K,W),1,64), ('check_fade','Fading checkers',T_,check_fade,.34,(K,),0,256), ('hazard','Hazard stripes',T_,hazard,.14,(K,Y),1,96),
 ('mountain','Mountain lake',H_,mountain,.62,(0x274a5e,0xe8893a,0xdce7ea),1,384), ('pines','Pine woods',H_,pines,.30,(0x1c3a2a,),1,224), ('waves','Waves',H_,waves,.22,(0x2f7fa8,N_),0,192), ('mud1','Mud splash',H_,lambda: mud(5, True),.50,(TN,),0,320), ('mud2','Mud spray',H_,lambda: mud(12, False),.36,(TN,),0,256), ('mud_side','Muddy sills',H_,mud_side,.36,(TN,),0,192),
 ('lg_freight','Rigby Freight Lines',L_,lg_freight,.34,(R_,W),1,256), ('lg_timber','Haldane Timber',L_,lg_timber,.48,(W,GR),1,330), ('lg_cab','Merrin Cab Co.',L_,lg_cab,.34,(K,Y),1,256), ('lg_farm','Halvorsen Farm',L_,lg_farm,.44,(W,Y),1,330), ('lg_tow','Calder Towing',L_,lg_tow,.46,(Y,K),1,340), ('lg_garage','Redfield Garage',L_,lg_garage,.40,(W,O),1,300), ('lg_fish','Gull Bay Fish',L_,lg_fish,.32,(W,0x62b0c8),1,256)]
EVEN = ('band', 'band_pin', 'racing', 'racing3', 'rally', 'pin1', 'pin2')     # the same all along: a narrow cell will do, and the ends are cut by the panel mesh
EDGE = 3                                                                       # empty pixels around a picture, so its outline is as soft at the rim as anywhere else
GROUPS = [S, BANDS, F_, P_, T_, H_, L_]
GLYPH_PX = 150

# ------------------------------------------------------------------ onto the sheet
def rings(g):
    if g.is_empty: return
    for p in (g.geoms if isinstance(g, (MultiPolygon, GeometryCollection)) else [g]):
        if isinstance(p, Polygon): yield p.exterior.coords; yield from (i.coords for i in p.interiors)
def raster(g, x0, y0, x1, y1, w, h):
    """Coverage 0..255 of the geometry over a box, h rows from the top"""
    q = 4; im = np.zeros((h*q, w*q), np.uint8); sx, sy = w*q/(x1-x0), h*q/(y1-y0)
    C = [np.round(np.column_stack([(np.array(r)[:, 0]-x0)*sx-.5, (y1-np.array(r)[:, 1])*sy-.5])*16).astype(np.int32) for r in rings(g)]
    if C: cv2.fillPoly(im, C, 255, cv2.LINE_8, 4)
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
def bc3(a):
    """One mip level of coverage -> BC3 blocks with a white colour part"""
    h, w = a.shape; H, W_ = max(4, (h+3)//4*4), max(4, (w+3)//4*4); a = np.pad(a, ((0, H-h), (0, W_-w)), 'edge')
    b = a.reshape(H//4, 4, W_//4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int32); hi, lo = b.max(1), b.min(1); flat = hi == lo
    d = np.maximum(hi-lo, 1)[:, None]; k = np.rint((hi[:, None]-b)*7/d).astype(np.int64); code = np.where(k == 0, 0, np.where(k == 7, 1, k+1)); code[flat] = 0
    bits = (code << (3*np.arange(16))).sum(1).astype(np.uint64); o = np.zeros((len(b), 16), np.uint8); o[:, 0] = hi; o[:, 1] = lo
    for i in range(6): o[:, 2+i] = (bits >> np.uint64(8*i)) & np.uint64(255)
    o[:, 8:12] = 255; return o.tobytes()
def write_dds(path, a):
    import struct
    L = [a]; 
    while max(L[-1].shape) > 1: s = L[-1].shape; L.append(cv2.resize(L[-1], (max(1, s[1]//2), max(1, s[0]//2)), interpolation=cv2.INTER_AREA))
    D = [bc3(x) for x in L]; h, w = a.shape
    head = struct.pack('<4s7I44x', b'DDS ', 124, 0x000A1007, h, w, len(D[0]), 0, len(L))+struct.pack('<2I4s5I', 32, 4, b'DXT5', 0, 0, 0, 0, 0)+struct.pack('<5I', 0x401008, 0, 0, 0, 0)
    open(path, 'wb').write(head+b''.join(D))
def main():
    cells = []                                     # (geometry, box, pixel width, height, keep edges)
    layers, first, count, size = [], [], [], []
    for id_, name, grp, fn, hm, cols, reads, px in DECALS:
        w, h, L = fn(); first.append(len(layers)); size.append((w, h)); even = id_ in EVEN; k = (384 if even else max(px, 64))/h; n = 0; mu = 0 if even else EDGE/k; mv = EDGE/k
        for role, g in L:
            g = g.intersection(box(0, 0, w, h)) if g is not None else g
            if g.is_empty: continue
            x0, y0, x1, y1 = g.bounds; x0 -= mu; x1 += mu; y0 -= mv; y1 += mv; pw, ph = 8 if even else math.ceil((x1-x0)*k), math.ceil((y1-y0)*k)
            layers.append((role, (x0/w, y0/h, x1/w, y1/h), len(cells))); cells.append((g, (x0, y0, x1, y1), pw, ph)); n += 1
        count.append(n)
    glyphs = []
    for f in range(3):
        for ch in CHARS: g, w = glyph(ch, f); x0, y0, x1, y1 = g.bounds; m = EDGE/GLYPH_PX; x0 -= m; y0 -= m; x1 += m; y1 += m; glyphs.append((w, y0, y1, len(cells))); cells.append((g, (x0, y0, x1, y1), max(4, math.ceil((x1-x0)*GLYPH_PX)), max(4, math.ceil((y1-y0)*GLYPH_PX))))
    # shelves, tallest first
    order = sorted(range(len(cells)), key=lambda i: (-cells[i][3], -cells[i][2])); shelves = []; at = {}; used = PAD      # each one: [top, height, next free x]
    for i in order:
        w, h = cells[i][2:4]; s = next((s for s in shelves if s[2]+w+PAD <= SHEET_W and h <= s[1]), None)
        if s is None: s = [used, h, PAD]; shelves.append(s); used += h+2*PAD
        at[i] = (s[2], s[0]); s[2] += w+2*PAD
    H = next(q for q in (1024, 2048, 4096, 8192) if q >= used); sheet = np.zeros((H, SHEET_W), np.uint8)
    for i, (g, b, w, h) in enumerate(cells):
        X, Y_ = at[i]; m = raster(g, *b, w, h); sheet[Y_-PAD:Y_+h+PAD, X-PAD:X+w+PAD] = np.pad(m, PAD, 'edge') if True else 0
    print(f'{len(DECALS)} decals, {len(layers)} layers, {len(glyphs)} letters; sheet {SHEET_W}x{H}, {used} rows used')
    write_dds(os.path.join(ROOT, 'ui', 'rigit_decals.dds'), sheet)
    uv = lambda i: (at[i][0]/SHEET_W, at[i][1]/H, (at[i][0]+cells[i][2])/SHEET_W, (at[i][1]+cells[i][3])/H)
    q = lambda v: '{'+', '.join('"%s"' % s for s in v)+'}'; f_ = lambda v: '{'+', '.join('%.5gf' % s if '.' in '%.5g' % s or 'e' in '%.5g' % s else '%.5g' % s for s in v)+'}'; n_ = lambda v: '{'+', '.join(str(int(s)) for s in v)+'}'
    D = DECALS; O_ = ['// Generated by rigit/tools/decals.py: the decals of the livery shop and where they are on the sheet rigit_decals.dds.', '// DK_: the decals. DL_: their layers, drawn in order: which of the colors, where in the decal (left, bottom, right, top), where on the sheet (left, top, right, bottom). GL_: letters, by font.']
    O_ += ['array<string> DK_ID = '+q(d[0] for d in D)+';', 'array<string> DK_TITLE = '+q(d[1] for d in D)+';', 'array<string> DK_GROUPS = '+q(GROUPS)+';', 'array<int> DK_GROUP = '+n_(GROUPS.index(d[2]) for d in D)+';']
    O_ += ['array<float> DK_H = '+f_(d[4] for d in D)+', DK_ASPECT = '+f_(w/h*(6 if d[0] in EVEN else 1) for d, (w, h) in zip(D, size))+';      // height in meters, width as a multiple of it']
    O_ += ['array<bool> DK_READS = {'+', '.join('true' if d[6] else 'false' for d in D)+'};      // the copy on the other side is not turned around', 'array<int> DK_COLORS = '+n_(len(d[5]) for d in D)+', DK_COL = '+n_(d[5][i] if i < len(d[5]) else 0 for d in D for i in range(3))+';']
    O_ += ['array<int> DL_FIRST = '+n_(first)+', DL_COUNT = '+n_(count)+', DL_ROLE = '+n_(l[0] for l in layers)+';', 'array<float> DL_BOX = '+f_(v for l in layers for v in l[1])+';', 'array<float> DL_UV = '+f_(v for l in layers for v in uv(l[2]))+';']
    O_ += ['const float GL_EDGE = %.5ff;      // rim around a letter in its cell' % (EDGE/GLYPH_PX), 'const string GL_CHARS = "'+CHARS+'"; array<string> GL_FONT = '+q(FONTS)+'; array<float> GL_GAP = '+f_(GAP)+';', 'array<float> GL_W = '+f_(g[0] for g in glyphs)+';', 'array<float> GL_Y = '+f_(v for g in glyphs for v in g[1:3])+';', 'array<float> GL_UV = '+f_(v for g in glyphs for v in uv(g[3]))+';']
    open(os.path.join(ROOT, 'scripts', 'rigit_decal_defs.as'), 'w').write('\n'.join(O_)+'\n')
    if len(sys.argv) > 1:                          # a contact sheet to look at
        cw, ch_ = 330, 170; cols = 6; rows = (len(D)+cols-1)//cols; im = np.zeros((rows*ch_+330, cols*cw, 3), np.float32); im[:] = (120, 128, 134)
        for i, d in enumerate(D):
            w, h, L = d[3](); k = min((cw-24)/w, (ch_-34)/h) if (w, h) != (1, 1) else 100; pw, ph = max(2, int(w*k)), max(2, int(h*k)); ox, oy = (i % cols)*cw+(cw-pw)//2, (i//cols)*ch_+(ch_-22-ph)//2
            for role, g in L:
                m = raster(g, 0, 0, w, h, pw, ph).astype(np.float32)[..., None]/255; c_ = d[5][role]; rgb = np.array((c_ & 255, c_ >> 8 & 255, c_ >> 16 & 255), np.float32); s = im[oy:oy+ph, ox:ox+pw]; s[:] = s*(1-m)+rgb*m
        im = im.astype(np.uint8)
        for i, d in enumerate(D):
            cv2.putText(im, d[1], ((i % cols)*cw+8, (i//cols)*ch_+ch_-8), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
        im = im.astype(np.float32)
        for f in range(3):
            for r, s in enumerate((CHARS[:26], CHARS[26:])):
                g = text(s, 0, 0, 40, f, mid=False); b = g.bounds; w, h = int(b[2])+4, 52; m = raster(g, 0, -6, w, 46, w, h).astype(np.float32)[..., None]/255; y0 = rows*ch_+f*108+r*52; w = min(w, im.shape[1]-10); s_ = im[y0:y0+h, 10:10+w]; s_[:] = s_*(1-m[:, :w])+np.array((240, 240, 240), np.float32)*m[:, :w]
        cv2.imwrite(sys.argv[1], im)
if __name__ == '__main__': main()
