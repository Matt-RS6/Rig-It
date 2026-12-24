"""What stands on the drag strip, the fairground and the campgrounds: build() -> out/rigit_venue_<k>.mesh/.odef, rigit_v.png, rigit_venues.material, venues.tobj, rigit_venues.as"""
import json, math, os, numpy as np
from PIL import Image, ImageDraw
from common import *
import arch, sheets5, ogremesh
from arch import B, C
OUT = 'out/'; OFF = 50.
# ---- its own sheet: signs, striped canvas, dirt, bunting. Cells on a grid of 8 x 8
S = 1024; c8 = S//8
def cell(x, y, w=1, h=1, e=.0035): return (x/8+e, y/8+e, (x+w)/8-e, (y+h)/8-e)
SIGN = {}; BLACK, CREAM = (24, 24, 26), (246, 240, 220)
def sheet():
    im = Image.new('RGB', (S, S), (120, 120, 120)); ni = Image.new('RGB', (S, S)); d = ImageDraw.Draw(im); n = ImageDraw.Draw(ni); rng = np.random.default_rng(8)
    def sign(key, at, text, bg, fg, sub=None, glow=.8, font=sheets5.ANT):
        x, y, w, h = at; X, Y, W_, H_ = x*c8, y*c8, w*c8, h*c8; t = Image.new('RGB', (W_*2, H_*2), bg); q = ImageDraw.Draw(t); q.rectangle([10, 10, W_*2-11, H_*2-11], outline=fg, width=6); z = H_*2-40 if not sub else int(H_*1.15)
        while q.textlength(text, font=sheets5.F(font, z)) > W_*2-60: z -= 2
        q.text((W_, H_ if not sub else H_*.78), text, font=sheets5.F(font, z), fill=fg, anchor='mm')
        if sub:
            z = int(H_*.5)
            while q.textlength(sub, font=sheets5.F(sheets5.DJ, z)) > W_*2-60: z -= 2
            q.text((W_, H_*1.55), sub, font=sheets5.F(sheets5.DJ, z), fill=fg, anchor='mm')
        t = t.resize((W_, H_), Image.LANCZOS); im.paste(t, (X, Y)); ni.paste(t.point(lambda v: int(v*glow)), (X, Y)); SIGN[key] = cell(x, y, w, h)
    sign('drag', (0, 0, 4, 1), 'CALDER COUNTY DRAGWAY', (150, 26, 24), CREAM, '1/4 MILE.  RUN WHAT YOU BRUNG')
    sign('fair', (4, 0, 4, 1), 'CALDER COUNTY FAIR', (34, 92, 60), CREAM, 'HOGS, RIDES, FUNNEL CAKE')
    sign('derby', (0, 1, 4, 1), 'DEMOLITION DERBY', (226, 170, 34), BLACK, 'LAST ONE ROLLING WINS')
    sign('tickets', (4, 1, 2, 1), 'TICKETS', (40, 70, 130), CREAM); sign('show', (6, 1, 2, 1), 'CAR SHOW', (30, 34, 44), (236, 190, 60))
    sign('pits', (0, 2, 2, 1), 'PITS', (236, 190, 40), BLACK); sign('fire', (2, 2, 2, 1), 'CAMP FIRES ONLY IN THE RINGS', (96, 60, 34), (240, 222, 176), glow=.2, font=sheets5.DJ); sign('food', (4, 2, 2, 1), 'FUNNEL CAKE', (214, 80, 110), CREAM); sign('games', (6, 2, 2, 1), 'RING TOSS', (60, 110, 160), CREAM)
    for i, (a, b_) in enumerate((((196, 40, 36), (240, 234, 220)), ((34, 84, 150), (240, 234, 220)), ((236, 178, 40), (240, 234, 220)), ((40, 120, 80), (240, 234, 220)))):       # striped canvas
        for k in range(8): d.rectangle([i*2*c8+k*c8//4, 3*c8, i*2*c8+k*c8//4+c8//4-1, 4*c8-1], fill=a if k % 2 else b_)
        n.rectangle([i*2*c8, 3*c8, (i+1)*2*c8-1, 4*c8-1], fill=(40, 34, 26))
    def ground(at, tone, spread, seed):
        x, y, w, h = at; q = np.random.default_rng(seed); z = sheets5.noise((h*c8, w*c8), seed, (4, spread), (32, spread*.8))
        im.paste(Image.fromarray(np.clip(np.array(tone, np.float32)+np.asarray(z, np.float32)[..., None]+q.normal(0, 5, (h*c8, w*c8, 1)), 0, 255).astype(np.uint8)), (x*c8, y*c8))
    ground((0, 4, 2, 2), (122, 92, 62), 16, 3); ground((2, 4, 2, 2), (134, 128, 116), 12, 4)                                             # arena dirt, gravel
    d.rectangle([4*c8, 4*c8, 6*c8, 5*c8], fill=(214, 212, 204))                                                                            # start line squares
    for i in range(16):
        for k in range(8):
            if (i+k) % 2: d.rectangle([4*c8+i*c8//8, 4*c8+k*c8//8, 4*c8+(i+1)*c8//8-1, 4*c8+(k+1)*c8//8-1], fill=(24, 24, 26))
    d.rectangle([6*c8, 4*c8, 8*c8, 5*c8], fill=(255, 236, 190)); n.rectangle([6*c8, 4*c8, 8*c8, 5*c8], fill=(255, 226, 160))                 # lamps
    d.rectangle([4*c8, 5*c8, 8*c8, 6*c8], fill=(30, 32, 36))
    for k in range(5): d.ellipse([4*c8+k*c8//1.4+10, 5*c8+20, 4*c8+k*c8//1.4+70, 5*c8+80], fill=(70, 62, 40))
    im.save(OUT+'rigit_v.png'); ni.save(OUT+'rigit_v_n.png')
    glow = "    pass glow\n    {\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive 0 0 0\n      scene_blend add\n      depth_write off\n      depth_func equal\n      fog_override true none\n      texture_unit\n      {\n        texture rigit_v_n.png\n        filtering trilinear\n      }\n    }\n"
    open(OUT+'rigit_venues.material', 'w').write("material rigit_b_v\n{\n  technique\n  {\n    pass\n    {\n      ambient vertexcolour\n      diffuse vertexcolour\n      texture_unit\n      {\n        texture rigit_v.png\n        tex_address_mode clamp\n        filtering trilinear\n      }\n    }\n"+glow+"  }\n}\n")
DIRT, GRAVEL, CHECK, LAMP = cell(0, 4, 2, 2), cell(2, 4, 2, 2), cell(4, 4, 2, 1), cell(6, 4, 2, 1); CANVAS = [cell(i*2, 3, 2, 1) for i in range(4)]
def uv4(c, turn=False): u0, v0, u1, v1 = c; q = ((u0, v1), (u1, v1), (u1, v0), (u0, v0)); return q
def patch(b, c, x0, x1, z0, z1, y, tile=8.):
    """Ground out of a cell of the sheet, repeated"""
    nx, nz = max(1, round((x1-x0)/tile)), max(1, round((z1-z0)/tile)); X, Z = np.linspace(x0, x1, nx+1), np.linspace(z0, z1, nz+1)
    for i in range(nx):
        for k in range(nz): b.quad('v', ((X[i+1], y, Z[k]), (X[i], y, Z[k]), (X[i], y, Z[k+1]), (X[i+1], y, Z[k+1])), uv4(c))
def flat(b, mat, x0, x1, z0, z1, y): b.quad(mat, ((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)), ((x1/8, z0/8), (x0/8, z0/8), (x0/8, z1/8), (x1/8, z1/8)))
def board(b, key, x, z, y, w, h, face='f', legs=True):
    """A sign on two posts, read from the front (f) or the back too"""
    if legs: [b.box('metal', x+k-.1, x+k+.1, -.6, y+h, z-.1, z+.1, detail=True) for k in (-w*.42, w*.42)]
    u0, v0, u1, v1 = SIGN[key]; b.quad('v', ((x+w/2, y, z-.14), (x-w/2, y, z-.14), (x-w/2, y+h, z-.14), (x+w/2, y+h, z-.14)), uv4(SIGN[key]))
    if face == 'fb': b.quad('v', ((x-w/2, y, z+.14), (x+w/2, y, z+.14), (x+w/2, y+h, z+.14), (x-w/2, y+h, z+.14)), uv4(SIGN[key]))
    else: b.quad('metal', ((x-w/2, y, z+.13), (x+w/2, y, z+.13), (x+w/2, y+h, z+.13), (x-w/2, y+h, z+.13)), ((0, 0), (1, 0), (1, 1), (0, 1)))
def wall(b, x0, z0, x1, z1, h=.95, t=.45):
    """A concrete barrier"""
    if abs(x1-x0) < .01: b.box('found', x0-t/2, x0+t/2, -.4, h, min(z0, z1), max(z0, z1), solid=True)
    else: b.box('found', min(x0, x1), max(x0, x1), -.4, h, z0-t/2, z0+t/2, solid=True)
def stand(b, x0, z0, x1, z1, side, rows=8):
    """Rows of benches along z, climbing away towards side (-1 or +1 in x)"""
    for r in range(rows):
        a = r*.8; xa, xb = (x0+a, x0+a+.8) if side > 0 else (x0-a-.8, x0-a); b.box('found' if r % 2 else 'trims', xa, xb, 0, .45+r*.42, z0, z1); b.box('deck', xa+(.42 if side > 0 else .06), xb-(.06 if side > 0 else .42), .45+r*.42, .52+r*.42, z0+.2, z1-.2, detail=True)
    L = rows*.8; k = 4
    for i in range(k): xa, xb = sorted((x0+side*L*i/k, x0+side*L*(i+1)/k)); b.solid(xa, xb, 0, .45+(i+1)*rows/k*.42-.2, z0, z1)
def pole(b, x, z, h=9., arms=((1, 0),)):
    b.prism('metal', x, z, -.5, h, .13, .08, 5)
    for ax, az in arms: b.box('metal', min(x, x+ax*1.6)-.05, max(x, x+ax*1.6)+.05, h-.1, h, min(z, z+az*1.6)-.05, max(z, z+az*1.6)+.05, detail=True); b.quad('v', ((x+ax*1.6-.35, h-.13, z+az*1.6-.2), (x+ax*1.6+.35, h-.13, z+az*1.6-.2), (x+ax*1.6+.35, h-.13, z+az*1.6+.2), (x+ax*1.6-.35, h-.13, z+az*1.6+.2)), uv4(LAMP), True); b.lamps.append((x+ax*1.6, h-.2, z+az*1.6))
def tent(b, x0, x1, z0, z1, k, h=2.5, rise=1.6, open_=True):
    c = CANVAS[k]; xm, zm = (x0+x1)/2, (z0+z1)/2
    for (ax, az), (bx, bz) in (((x1, z0), (x0, z0)), ((x0, z0), (x0, z1)), ((x0, z1), (x1, z1)), ((x1, z1), (x1, z0))): b.quad('v', ((ax, h, az), (bx, h, bz), (xm, h+rise, zm), (xm, h+rise, zm)), ((c[0], c[3]), (c[2], c[3]), ((c[0]+c[2])/2, c[1]), ((c[0]+c[2])/2, c[1]))); b.quad('v', ((ax, h-.45, az), (bx, h-.45, bz), (bx, h, bz), (ax, h, az)), uv4(c), True)
    for x in (x0+.1, x1-.1):
        for z in (z0+.1, z1-.1): b.prism('trimw', x, z, -.3, h, .06, .06, 4)
def booth(b, x, z, k, key=None, w=4., d=3., face=1):
    z0, z1 = (z, z+d); b.box('deck', x-w/2, x+w/2, 0, 1.0, z0 if face > 0 else z1-.5, z0+.5 if face > 0 else z1, solid=True); b.walls('sideA', x-w/2, x+w/2, 0, 2.4, z0, z1, 4., 4., 'brl' if face > 0 else 'frl'); b.solid(x-w/2, x+w/2, 0, 2.4, z1-.15 if face > 0 else z0, z1 if face > 0 else z0+.15); tent(b, x-w/2-.4, x+w/2+.4, z0-.5, z1+.5, k, 2.6, 1.1)
    L = arch.LITE; uvl = ((L[0], L[1]), (L[2], L[1]), (L[2], L[3]), (L[0], L[3])); f_ = -1 if face > 0 else 1; ze = (z0-.52) if face > 0 else (z1+.52); zi = (z0+z1)/2       # bulbs along the edge, a lamp inside
    for i in range(int(w/.55)+1):
        xb = x-w/2+i*.55; Q = ((xb+.07, 2.02, ze+f_*.01), (xb-.07, 2.02, ze+f_*.01), (xb-.07, 2.14, ze+f_*.01), (xb+.07, 2.14, ze+f_*.01)); b.quad('parts', Q if face > 0 else tuple((2*xb-a, y, z_) for a, y, z_ in Q), uvl, True)
    b.quad('parts', ((x-.5, 2.38, zi-.12), (x+.5, 2.38, zi-.12), (x+.5, 2.38, zi+.12), (x-.5, 2.38, zi+.12)), uvl, True)
    if key:
        zf = z0-.6 if face > 0 else z1+.6; q = ((x+1.6, 2.7, zf), (x-1.6, 2.7, zf), (x-1.6, 3.4, zf), (x+1.6, 3.4, zf)); b.quad('v', q if face > 0 else tuple((2*x-a, y, z_) for a, y, z_ in q), uv4(SIGN[key]))
def table(b, x, z, turn=False):
    P = lambda a, c, e, f: (x+a, x+c, z+e, z+f) if not turn else (x+e, x+f, z+a, z+c)
    for a, c, e, f, y0, y1 in ((-1, 1, -.4, .4, .70, .76), (-1, 1, -.85, -.6, .40, .45), (-1, 1, .6, .85, .40, .45)): x0, x1, z0, z1 = P(a, c, e, f); b.box('deck', x0, x1, y0, y1, z0, z1, bottom=True)
    for a in (-.75, .75): x0, x1, z0, z1 = P(a-.05, a+.05, -.75, .75); b.box('deck', x0, x1, 0, .70, z0, z1, detail=True)
    x0, x1, z0, z1 = P(-1, 1, -.8, .8); b.solid(x0, x1, 0, .74, z0, z1)
def ring(b, x, z):
    b.prism('found', x, z, 0, .32, .62, .55, 8, False, cap=False); b.prism('found', x, z, .32, .02, .52, .42, 8, False); patch(b, DIRT, x-.45, x+.45, z-.45, z+.45, .10, 1.)
def dragway():
    b = B(); flat(b, 'asphalt', -30, 30, 3, 78, .06); flat(b, 'asphalt', -7.2, 7.2, 78, 772, .06); flat(b, 'asphalt', 20, 27, 78, 772, .055); flat(b, 'asphalt', 7.2, 20, 742, 772, .055)
    for x0, x1, z0, z1 in ((-7.05, -6.9, 78, 760), (6.9, 7.05, 78, 760), (-.12, .12, 108, 520)): flat(b, 'paint', x0, x1, z0, z1, .085)
    for z in range(130, 512, 20): flat(b, 'paint', -.35, .35, z, z+.3, .09)
    for z in (110., 512.34):                                                       # start and finish
        for x in range(-7, 7, 2): b.quad('v', ((x+2, .09, z-.6), (x, .09, z-.6), (x, .09, z+.6), (x+2, .09, z+.6)), uv4(CHECK))
    wall(b, -8.6, 100, -8.6, 700); wall(b, 8.6, 100, 8.6, 700); wall(b, -8.6, 772.5, 27.5, 772.5); wall(b, 28.2, 90, 28.2, 772)
    for x in (-3.5, 3.5): flat(b, 'found', x-2, x+2, 88, 98, .08)                   # where they warm the tires
    b.box('metal', -.16, .16, 0, 1.0, 120.8, 121.1); b.box('metal', -.34, .34, 1.0, 3.3, 120.85, 121.05); b.solid(-.3, .3, 0, 3.3, 120.8, 121.1)                       # the tree; the lamps are the script's
    stand(b, -11, 118, -11, 190, -1); stand(b, 11, 118, 11, 190, 1, 8) if False else None
    b.box('sideB', -23, -16, 0, 6.4, 98, 106, solid=True, roof='roof'); b.pic(C(0, 0), 'r', -16, 100.5, 3.6, 1.6, 1.8); b.pic(C(0, 0), 'r', -16, 103.5, 3.6, 1.6, 1.8); b.pic(arch.DOOR, 'f', 98, -19.5, .05, 1.1, 2.2); b.quad('v', ((-15.9, 5.3, 99), (-15.9, 5.3, 105), (-15.9, 6.2, 105), (-15.9, 6.2, 99))[::-1], ((SIGN['drag'][2], SIGN['drag'][1]), (SIGN['drag'][0], SIGN['drag'][1]), (SIGN['drag'][0], SIGN['drag'][3]), (SIGN['drag'][2], SIGN['drag'][3])))
    for s in (-1, 1): b.box('trims', s*13-2.6, s*13+2.6, 2.2, 5.4, 517, 517.5, bottom=True); [b.box('metal', s*13+k-.12, s*13+k+.12, -.5, 2.3, 517.1, 517.4, detail=True) for k in (-2, 2)]
    board(b, 'drag', 0, 1.6, 4.6, 14, 3.5); [b.box('metal', x-.25, x+.25, -.6, 8.3, 1.4, 1.9, solid=True) for x in (-7.6, 7.6)]; board(b, 'pits', 22, 30, 2.4, 3.6, 1.8)
    booth(b, -14, 8, 0, 'tickets'); booth(b, -22, 60, 2, 'food', 5., 3.4, 1); b.bays(-29, -9, 20, 25.4); b.bays(-29, -9, 40, 45.4); b.bays(9, 27, 45, 50.4)
    for z in range(100, 700, 60): pole(b, 10.2, z, 10., ((-1, 0),))
    for x, z in ((-28, 34), (28, 34), (-28, 72), (28, 72)): pole(b, x, z, 9., ((1 if x < 0 else -1, 0),))
    return b, dict(start=(0., 110.), finish=(0., 512.34), lane=3.5, end=(0., 740.), tree=(0., 120.7), desk=(-14., 6.4), drive=8.)
def ferris(b, x, z, R=11.):
    n = 12; y = R+2.6
    for s in (-1.3, 1.3):
        for k in range(n):
            a, a2 = 2*math.pi*k/n, 2*math.pi*(k+1)/n; p, q = (x+R*math.cos(a), y+R*math.sin(a)), (x+R*math.cos(a2), y+R*math.sin(a2)); w = .12
            for (ax, ay), (bx, by) in ((p, q), ((x, y), p)):
                L = math.hypot(bx-ax, by-ay); nx, ny = -(by-ay)/L*w, (bx-ax)/L*w; Q = ((ax-nx, ay-ny, z+s), (bx-nx, by-ny, z+s), (bx+nx, by+ny, z+s), (ax+nx, ay+ny, z+s)); m = 'trimr' if k % 2 else 'trimw'; b.quad(m, Q, ((0, 0), (1, 0), (1, .1), (0, .1))); b.quad(m, Q[::-1], ((0, 0), (1, 0), (1, .1), (0, .1)))
        for sx in (-1, 1): b.quad('metal', ((x+sx*6-.2, 0, z+s*1.5), (x+sx*6+.2, 0, z+s*1.5), (x+.2, y, z+s*1.25), (x-.2, y, z+s*1.25)), ((0, 0), (1, 0), (1, 1), (0, 1))); b.quad('metal', ((x+sx*6-.2, 0, z+s*1.5), (x+sx*6+.2, 0, z+s*1.5), (x+.2, y, z+s*1.25), (x-.2, y, z+s*1.25))[::-1], ((0, 0), (1, 0), (1, 1), (0, 1)))
    for k in range(n):
        a = 2*math.pi*k/n; cx, cy = x+R*math.cos(a), y+R*math.sin(a)-1.1; b.box(('trimr', 'trimg', 'trimw')[k % 3], cx-.8, cx+.8, cy-.5, cy+.25, z-.9, z+.9, bottom=True); tent(b, cx-.9, cx+.9, z-1., z+1., k % 4, cy+1.5, .4)
        b.quad('v', ((cx-.2, cy+2.1, z-1.45), (cx+.2, cy+2.1, z-1.45), (cx+.2, cy+2.5, z-1.45), (cx-.2, cy+2.5, z-1.45))[::-1], uv4(LAMP), True); b.quad('v', ((cx-.2, cy+2.1, z+1.45), (cx+.2, cy+2.1, z+1.45), (cx+.2, cy+2.5, z+1.45), (cx-.2, cy+2.5, z+1.45)), uv4(LAMP), True)
    b.box('deck', x-7, x+7, 0, .5, z-3, z+3, solid=True); b.solid(x-6.4, x+6.4, .5, 4., z-1.6, z+1.6)
def fair():
    b = B(); patch(b, GRAVEL, -102, 102, 2, 44, .05); patch(b, GRAVEL, -6, 6, 44, 62, .05); patch(b, GRAVEL, -98, 34, 62, 98, .05); board(b, 'fair', 0, 46.2, 4.8, 18, 4.5, 'fb'); [b.box('trimr', x-.4, x+.4, -.6, 9.6, 45.8, 46.6, solid=True) for x in (-9.6, 9.6)]
    for z in (8, 30): b.bays(-98, -14, z, z+5.4); b.bays(14, 98, z, z+5.4)
    booth(b, -13, 47, 1, 'tickets'); booth(b, 13, 47, 1, 'tickets'); g = np.random.default_rng(3)
    for i, x in enumerate(range(-88, 26, 9)):
        if -52 < x < -38: continue
        booth(b, x, 66, i % 4, ('food', 'games', None)[i % 3], 5., 3.2, 1); 
        if x > -30: booth(b, x, 91, (i+2) % 4, ('games', 'food', None)[i % 3], 5., 3.2, -1)
    ferris(b, -66, 84); tent(b, -30, -8, 104, 126, 0, 4., 5.); [table(b, x, z) for x in (-26, -20, -14) for z in (109, 115, 121)]
    # the derby: a dirt ring behind concrete
    x0, x1, z0, z1 = 44, 100, 58, 142; patch(b, DIRT, x0, x1, z0, z1, .07, 9.); wall(b, x0, z0, x0, z1, 1.05); wall(b, x1, z0, x1, z1, 1.05); wall(b, x0, z1, x1, z1, 1.05); wall(b, x0, z0, 66, z0, 1.05); wall(b, 78, z0, x1, z0, 1.05); stand(b, 42.5, 70, 42.5, 130, -1, 7); board(b, 'derby', 72, 56.4, 5., 14, 3.5); [b.box('metal', x-.25, x+.25, -.6, 8.6, 56.2, 56.7, solid=True) for x in (64.6, 79.4)]
    # the show field and the stage
    patch(b, GRAVEL, -100, -36, 108, 164, .045); board(b, 'show', -68, 104.5, 2.4, 6, 3); b.box('deck', -78, -58, 0, 1.0, 156, 164, solid=True); tent(b, -79, -57, 155, 165, 2, 5.2, 2.)
    for x in (-94, -80, -56, -42):
        for z in (114, 128, 142): b.up('paint', [(x-2.6, .075, z), (x-2.5, .075, z), (x-2.5, .075, z+6), (x-2.6, .075, z+6)]); b.up('paint', [(x+2.5, .075, z), (x+2.6, .075, z), (x+2.6, .075, z+6), (x+2.5, .075, z+6)])
    b.box('found', -4, 4, 0, .3, 156, 162, solid=True)                                  # where the fireworks go up
    for x, z in ((-60, 45), (60, 45), (-98, 62), (-40, 78), (0, 78), (36, 78), (-98, 100), (44, 146), (100, 146), (-34, 146), (30, 100)): pole(b, x, z, 9.5, ((1, 0), (-1, 0)))
    return b, dict(desk=(72., 54.), ring=(72., 100.), ring_half=(26., 40.), show=(-68., 131.), fire=(0., 159.), gate=(0., 46.), drive=8.)
def camp(k):
    b = B(); patch(b, GRAVEL, -4, 4, -2, 20, .05, 4.); patch(b, GRAVEL, -30, 30, 18, 26, .05, 4.); spots = []
    board(b, 'fire', -9, 3, 1.3, 3.2, 1.6); 
    for i, (x, z) in enumerate(((-24, 36), (0, 40), (24, 36))): ring(b, x, z); table(b, x+(4.2 if i != 1 else -4.2), z, i == 1); flat(b, 'found', x-7.2, x-3.2, z+3, z+7, .05) if False else patch(b, DIRT, x-7.4, x-3.4, z+2.5, z+6.5, .05, 4.); spots += [(x, z), (x-5.4, z+4.5)]
    b.box('deck', 29.4, 31.2, 0, 2.3, 9.4, 11.2, solid=True); b.gable('deck', 'shingB', 29.4, 31.2, 2.3, 9.4, 11.2, .6, 'x', .25); b.pic(arch.DOOR, 'f', 9.4, 30.3, .02, .9, 2.0)
    b.prism('trimg', -30, 12, 0, 1.1, .11, .09, 6); b.box('trimg', -30.4, -29.6, 1.0, 1.1, 11.95, 12.05, detail=True)
    return b, dict(rings=spots, drive=6.)
def build():
    FLAT = []; V = json.load(open('venues.json')); sheet(); MAT = dict(sheets5.MAT); MAT['v'] = ('v', (1., 1., 1.)); tobj = ['', '// the drag strip, the fair, the campgrounds (venues.py)', 'set_default_rendering_distance 2600']; R = []; n_c = 0
    import pickle; RO = pickle.load(open('roads5.pkl', 'rb'))
    for k, v in enumerate(V):
        b, info = {'dragway': dragway, 'fair': fair}[v['kind']]() if v['kind'] != 'camp' else camp(k); O = np.array([v['x'], v['z']]); ex, ez = np.array(v['ex']), np.array(v['ez']); p = np.array([v['px'], v['pz']]); to = np.array([(p-O)@ex, (p-O)@ez]); hw = info['drive']/2; r = RO[v['road']]; edge = r['width']/2-.2
        # the way in, from the asphalt of the road
        q = np.array([to[0], to[1]]); u = -q/np.linalg.norm(q); a = q+u*edge*1.02; m = 6; g = np.linspace(0, 1, m+1); C0 = np.array([a*(1-t)+np.array([0, 4.])*t for t in g]); Y = (v['py']-v['y']+.03)*(1-g*g*(3-2*g))+.05; nn = np.array([-u[1], u[0]])
        for i in range(m): P = [C0[i]+nn*(hw+2.5*(1-g[i])**2), C0[i]-nn*(hw+2.5*(1-g[i])**2), C0[i+1]-nn*(hw+2.5*(1-g[i+1])**2), C0[i+1]+nn*(hw+2.5*(1-g[i+1])**2)]; b.up('asphalt' if v['kind'] == 'dragway' else 'v', [(P[0][0], Y[i], P[0][1]), (P[1][0], Y[i], P[1][1]), (P[2][0], Y[i+1], P[2][1]), (P[3][0], Y[i+1], P[3][1])], False)
        for i, (mt, P, uv) in enumerate(b.q):
            if mt == 'v' and uv == ((0, 0), (1, 0), (1, 1), (0, 1)): b.q[i] = (mt, P, uv4(GRAVEL))
        for mt, P, uv in b.q:
            P = np.array(P); h = P[:, 1]
            if mt in ('asphalt', 'v', 'found') and np.ptp(h) < .5 and h.max() < 1. and (mt != 'found' or h.max() < .12) and np.ptp(P[:, 0])*np.ptp(P[:, 2]) > 2.: FLAT.append([float(c) for p in P for c in (O[0]+p[0]*ex[0]+p[2]*ez[0], v['y']+OFF+p[1], O[1]+p[0]*ex[1]+p[2]*ez[1])])
        L = b.q+b.d; by = {}
        for mt, P, uv in L: s, c = MAT[mt]; by.setdefault(s, []).append((P, uv, c))
        subs = []
        for s, Q in by.items():
            P = np.array([q[0] for q in Q], np.float32); U = np.array([q[1] for q in Q], np.float32); c = np.array([q[2] for q in Q], np.float32); nr = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); bad = np.linalg.norm(nr, axis=1) < 1e-5; nr[bad] = np.cross(P[bad, 2]-P[bad, 0], P[bad, 3]-P[bad, 0]); nr /= np.linalg.norm(nr, axis=1)[:, None]+1e-9; i = np.arange(len(Q))*4
            subs.append(('rigit_b_'+s, np.round(P.reshape(-1, 3)*64)/64, np.repeat(nr, 4, 0), np.repeat(c, 4, 0), U.reshape(-1, 2), np.stack([i, i+1, i+2, i, i+2, i+3], 1).reshape(-1, 3)))
        n = f'rigit_venue_{k}'; ogremesh.write(OUT+n+'.mesh', subs); o = [n+'.mesh', '1, 1, 1', 'standard']
        for c in b.c: o += ['beginbox', 'boxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f' % tuple(c[:6]), 'stdfriction concrete', 'endbox']; n_c += 1
        open(OUT+n+'.odef', 'w').write('\n'.join(o+['end'])+'\n'); yaw = math.degrees(math.atan2(-ex[1], ex[0])); tobj.append(f"{O[0]:.2f}, {v['y']+OFF:.3f}, {O[1]:.2f}, 0, {yaw:.2f}, 0, {n} {n}"); v['yaw'] = yaw; v['info'] = info; R.append((len(L), n))
    # flat ground: it carries tires, and no grass grows through it
    g = open('ground_city.bin', 'rb').read(); n, t = np.frombuffer(g[4:12], '<u4'); G = np.frombuffer(g[12:], '<f4').reshape(-1, 12); G = np.concatenate([G[:t], np.array(FLAT, '<f4').reshape(-1, 12), G[t:]]); open(OUT+'rigit_ground.bin', 'wb').write(b'RITG'+np.uint32([len(G), t+len(FLAT)]).tobytes()+G.tobytes())
    g = open('paved_city.bin', 'rb').read(); A = np.frombuffer(g[8:], '<f4').reshape(-1, 8); A = np.concatenate([A, np.array([[c for p in np.reshape(q, (4, 3)) for c in (p[0], p[2])] for q in FLAT], '<f4')]); open(OUT+'rigit_paved.bin', 'wb').write(b'RITP'+np.uint32(len(A)).tobytes()+A.tobytes())
    tobj.append('set_default_rendering_distance 0'); open('venues.tobj', 'w').write('\n'.join(tobj)+'\n')
    w = lambda v, q: 'vector3(%.2ff, %.2ff, %.2ff)' % (v['x']+q[0]*v['ex'][0]+q[1]*v['ez'][0], v['y']+OFF, v['z']+q[0]*v['ex'][1]+q[1]*v['ez'][1]); D = next(v for v in V if v['kind'] == 'dragway'); F_ = next(v for v in V if v['kind'] == 'fair'); K = [v for v in V if v['kind'] == 'camp']; q = lambda n, L: 'const array<vector3> %s = {%s};' % (n, ', '.join(L))
    o = ['// The drag strip, the fairground and the campgrounds, written by the world tools (venue_models.py)', '',
         'const array<string> VENUE = {%s};' % ', '.join('"%s"' % v['name'] for v in V), q('VENUE_AT', [w(v, (0, 4)) for v in V]), 'const array<float> VENUE_YAW = {%s};' % ', '.join('%.2ff' % v['yaw'] for v in V),
         'const vector3 DRAG_START = %s, DRAG_END = %s, DRAG_STOP = %s, DRAG_TREE = %s, DRAG_DESK = %s, DRAG_ACROSS = vector3(%.5ff, 0.f, %.5ff);' % (*(w(D, D['info'][k]) for k in ('start', 'finish', 'end', 'tree', 'desk')), *D['ex']),
         'const vector3 FAIR_GATE = %s, DERBY_AT = %s, DERBY_DESK = %s, SHOW_AT = %s, FIREWORKS_AT = %s, FAIR_ACROSS = vector3(%.5ff, 0.f, %.5ff);' % (*(w(F_, F_['info'][k]) for k in ('gate', 'ring', 'desk', 'show', 'fire')), *F_['ex']),
         q('CAMP_RING', [w(v, p) for v in K for p in v['info']['rings'][0::2]]), q('CAMP_PAD', [w(v, p) for v in K for p in v['info']['rings'][1::2]]), 'const array<string> CAMP = {%s};' % ', '.join('"%s"' % v['name'] for v in K), '']
    open('rigit_venues.as', 'w').write('\n'.join(o)); json.dump(V, open('venues_built.json', 'w')); print('venues:', ', '.join('%s %d quads' % (b_, a) for a, b_ in R), n_c, 'boxes')
