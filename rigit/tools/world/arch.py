"""Building kit: every kind of building as a list of textured quads and collision boxes, in its own frame:
x along the street, y up, z away from the street (the front is at z = 0 and faces -z)."""
import math, numpy as np

class B:
    def __init__(s): s.q = []; s.d = []; s.c = []; s.lamps = []; s.trees = []; s.h = 0.; s.drives = []; s.tilt = []; s.spaces = []; s.p = []                    # p: doors, windows and signs, for the rooms behind them (tools/interiors)
    def quad(s, mat, P, uv, detail=False): (s.d if detail else s.q).append((mat, P, uv))
    def solid(s, *b): s.c.append(b); s.h = max(s.h, b[3])
    def walls(s, mat, x0, x1, y0, y1, z0, z1, tu, tv, faces='fbrl', detail=False, yb=None, off=0.):
        yb = y0 if yb is None else yb; v0, v1 = -(y0-yb)/tv, -(y1-yb)/tv; w, d = (x1-x0)/tu, (z1-z0)/tu
        # corners as seen from outside: bottom left, bottom right, top right, top left
        F = {'f': ((x1, z0), (x0, z0), w), 'b': ((x0, z1), (x1, z1), w), 'l': ((x0, z0), (x0, z1), d), 'r': ((x1, z1), (x1, z0), d)}
        for f in faces:
            a, b, n = F[f]; s.quad(mat, ((a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])), ((off, v0), (off+n, v0), (off+n, v1), (off, v1)), detail)
    def top(s, mat, x0, x1, y, z0, z1, t=8., detail=False, uv=None):
        s.quad(mat, ((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0))[::-1] if False else ((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)), uv or ((x1/t, z0/t), (x0/t, z0/t), (x0/t, z1/t), (x1/t, z1/t)), detail)
    def under(s, mat, x0, x1, y, z0, z1, t=8., detail=False): s.quad(mat, ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)), ((x0/t, z0/t), (x1/t, z0/t), (x1/t, z1/t), (x0/t, z1/t)), detail)
    def box(s, mat, x0, x1, y0, y1, z0, z1, tu=4., tv=4., roof=None, faces='fbrl', detail=False, solid=False, bottom=False):
        s.walls(mat, x0, x1, y0, y1, z0, z1, tu, tv, faces, detail); s.top(roof or mat, x0, x1, y1, z0, z1, 8., detail)
        if bottom: s.under(mat, x0, x1, y0, z0, z1, 8., detail)
        if solid: s.solid(x0, x1, y0, y1, z0, z1)
    def base(s, x0, x1, z0, z1, mat='found', deep=2.2): s.walls(mat, x0-.06, x1+.06, -deep, .32, z0-.06, z1+.06, 4., 4.)
    # a picture from the parts sheet on a wall. face f: front (z), b back, l/r sides. cx along the wall, y bottom
    def pic(s, cell, face, at, c, y, w, h, mat='parts', e=.05):
        if mat == 'signs': mat = getattr(cell, 'sheet', mat)
        u0, v0, u1, v1 = cell; s.p.append((mat, tuple(cell), face, at, c, y, w, h))
        if face == 'f': P = ((c+w/2, y, at-e), (c-w/2, y, at-e), (c-w/2, y+h, at-e), (c+w/2, y+h, at-e))
        elif face == 'b': P = ((c-w/2, y, at+e), (c+w/2, y, at+e), (c+w/2, y+h, at+e), (c-w/2, y+h, at+e))
        elif face == 'l': P = ((at-e, y, c-w/2), (at-e, y, c+w/2), (at-e, y+h, c+w/2), (at-e, y+h, c-w/2))
        else: P = ((at+e, y, c+w/2), (at+e, y, c-w/2), (at+e, y+h, c-w/2), (at+e, y+h, c+w/2))
        s.quad(mat, P, ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), True)
    def gable(s, wall, roof, x0, x1, y, z0, z1, rise, along='x', over=.45, tu=4.):
        """A pitched roof; the ridge runs along x or z."""
        if along == 'x':
            zm = (z0+z1)/2; k = rise/(zm-z0); yo = y-over*k; L = math.hypot(zm-z0+over, rise+over*k)/4; W = (x1-x0+2*over)/4
            s.quad(roof, ((x1+over, yo, z0-over), (x0-over, yo, z0-over), (x0-over, y+rise, zm), (x1+over, y+rise, zm)), ((W, L), (0, L), (0, 0), (W, 0)))
            s.quad(roof, ((x0-over, yo, z1+over), (x1+over, yo, z1+over), (x1+over, y+rise, zm), (x0-over, y+rise, zm)), ((0, L), (W, L), (W, 0), (0, 0)))
            for x, sg in ((x0, -1), (x1, 1)):
                a, b = ((z0, z1) if sg < 0 else (z1, z0)); s.quad(wall, ((x, y, a), (x, y, b), (x, y+rise, zm), (x, y+rise, zm)), ((a/tu, 0), (b/tu, 0), (zm/tu, -rise/tu), (zm/tu, -rise/tu)))
        else:
            xm = (x0+x1)/2; k = rise/(xm-x0); yo = y-over*k; L = math.hypot(xm-x0+over, rise+over*k)/4; W = (z1-z0+2*over)/4
            s.quad(roof, ((x0-over, yo, z0-over), (x0-over, yo, z1+over), (xm, y+rise, z1+over), (xm, y+rise, z0-over)), ((0, L), (W, L), (W, 0), (0, 0)))
            s.quad(roof, ((x1+over, yo, z1+over), (x1+over, yo, z0-over), (xm, y+rise, z0-over), (xm, y+rise, z1+over)), ((0, L), (W, L), (W, 0), (0, 0)))
            for z, sg in ((z0, -1), (z1, 1)):
                a, b = ((x1, x0) if sg < 0 else (x0, x1)); s.quad(wall, ((a, y, z), (b, y, z), (xm, y+rise, z), (xm, y+rise, z)), ((a/tu, 0), (b/tu, 0), (xm/tu, -rise/tu), (xm/tu, -rise/tu)))
    def prism(s, mat, cx, cz, y0, y1, r0, r1, n=6, detail=True, tv=4., cap=False):
        for i in range(n):
            a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; pa, pb = (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))
            s.quad(mat, ((cx+r0*pb[0], y0, cz+r0*pb[1]), (cx+r0*pa[0], y0, cz+r0*pa[1]), (cx+r1*pa[0], y1, cz+r1*pa[1]), (cx+r1*pb[0], y1, cz+r1*pb[1])), ((i, 0), (i+1, 0), (i+1, -(y1-y0)/tv), (i, -(y1-y0)/tv)), detail)
        if cap:
            for i in range(1, n-1, 2):
                P = [(cx+r1*math.cos(2*math.pi*k/n), y1, cz+r1*math.sin(2*math.pi*k/n)) for k in (0, i, i+1, min(i+2, n-1))]; s.quad(mat, P[::-1], ((0, 0), (1, 0), (1, 1), (0, 1)), detail)
    def tree(s, x, z, h, rng, kind=None):
        """A small street or garden tree: only its place; the engine's forest plants it (forests.py, rigit_gardens.bin)."""
        s.trees.append((x, z, h, kind or rng.choice(['leafA', 'leafB', 'leafC']))); [rng.uniform() for _ in range(2)]

    # drives: where cars come in from the road (x0, x1, z, y, what it is paved with), street5.py opens the sidewalk there; tilt: a sloping slab (x0, x1, z from, z to, y from, y to, thickness, how far its top lies above that line); spaces: places to park (x, y, z, the way the nose points: degrees from +z to +x, number)
    def lot(s, x0, x1, z0, z1, mat='asphalt', y=.07): s.quad(mat, ((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)), ((x1/8, z0/8), (x0/8, z0/8), (x0/8, z1/8), (x1/8, z1/8)))
    def bays(s, x0, x1, z0, z1, y=.10):
        """Painted parking bays between x0 and x1, 2.7 m each."""
        n = int((x1-x0)/2.7)
        for i in range(n+1): x = x0+i*2.7; s.quad('paint', ((x+.05, y, z0), (x-.05, y, z0), (x-.05, y, z1), (x+.05, y, z1)), ((0, 0), (1, 0), (1, 1), (0, 1)), True)
    def up(s, mat, P, detail=True):
        """A patch on the ground, whichever way its corners were given."""
        a, b, c = P[:3]; n = (b[2]-a[2])*(c[0]-b[0])-(b[0]-a[0])*(c[2]-b[2]); s.quad(mat, tuple(P if n > 0 else P[::-1]), ((0, 0), (1, 0), (1, 1), (0, 1)), detail)
    def number(s, n, x, z, fx, fz, h=.62, y=.10):
        """A stencilled number on the ground, to be read looking along (fx, fz)."""
        k = NUMS.index(n); u0, v0 = (k % 16*128+3)/2048, (1280+k//16*96+3)/2048; u1, v1 = u0+122/2048, v0+90/2048; rx, rz = -fz, fx; w = h*122/90
        s.quad('parts', tuple((x+rx*a+fx*b, y, z+rz*a+fz*b) for a, b in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)))[::1], ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), True)
    def spot(s, x0, x1, z0, z1, y, nose, n, first=False):
        """One numbered space whose nose points to +x or -x; lines on both sides, the number where you drive in."""
        for z in (z0, z1) if first else (z1,): s.up('paint', [(x0, y+.03, z-.05), (x1, y+.03, z-.05), (x1, y+.03, z+.05), (x0, y+.03, z+.05)])
        s.number(n, x1-.8 if nose < 0 else x0+.8, (z0+z1)/2, nose, 0, y=y+.035); s.spaces.append(((x0+x1)/2, y, (z0+z1)/2, 90 if nose > 0 else -90, n)); a, b = (x0+.35, x0+.50) if nose < 0 else (x1-.50, x1-.35); m, q0, q1 = (z0+z1)/2, y-.05, y+.12; f = b if nose < 0 else a
        s.up('found', [(a, q1, m-.85), (b, q1, m-.85), (b, q1, m+.85), (a, q1, m+.85)]); P = ((f, q0, m+.85), (f, q0, m-.85), (f, q1, m-.85), (f, q1, m+.85)); s.quad('found', P if nose < 0 else P[::-1], ((0, 0), (1, 0), (1, .1), (0, .1)), True)
    def sign(s, cell, face, at, c, y, w, h): s.pic(cell, face, at, c, y, w, h, 'signs', .08)
    def post_sign(s, cell, x, z, y, w, h, n=2, side='l'):
        """A sign on its own posts, both faces."""
        for k in ((-w*.35, w*.35) if n == 2 else (0,)): s.box('metal', x-.12 if side in 'lr' else x+k-.12, x+.12 if side in 'lr' else x+k+.12, -.5, y+.1, z+k-.12 if side in 'lr' else z-.12, z+k+.12 if side in 'lr' else z+.12, detail=True)
        f = ('l', 'r') if side in 'lr' else ('f', 'b')
        for k in f: s.pic(cell, k, x-.15 if k == 'l' else x+.15 if k == 'r' else z-.15 if k == 'f' else z+.15, z if side in 'lr' else x, y, w, h, 'signs', .02)

from sheets5 import NUMS
# cells of the parts sheet, eighths: (column, row, columns, rows)
def C(c, r, w=1, h=1, e=.004): return (c/8+e, r/8+e, (c+w)/8-e, (r+h)/8-e)
WIN, WINW, WINB, WINSH, DOOR, DOORG, GAR, DOCK = C(0, 0), C(1, 0), C(2, 0), C(3, 0), C(4, 0), C(5, 0), C(6, 0), C(7, 0)
SHOP = [C(0, 1, 2), C(2, 1, 2), C(4, 1, 2), C(6, 1, 2)]; AWN = [C(0, 2, 2), C(2, 2, 2), C(4, 2, 2), C(6, 2, 2)]
LITE = C(4, 4)
GLASSD, VENT, ACU, CLOCK, CROSS, HYD, PHONE, BARN = (C(k, 3) for k in range(8))

def house(rng, w, d, rich=False):
    b = B(); m = 'side'+rng.choice(list('ABCDEF')); rf = 'shing'+rng.choice(list('AAB' 'C')); hw = min(w-2.2, rng.uniform(9, 11.5)); hd = rng.uniform(8, 9.5); two = rng.random() < .55; hgt = 5.7 if two else 3.0; z0 = rng.uniform(5.5, 8.5); x0, x1 = -hw/2, hw/2
    gar = w > 15.5 and rng.random() < .6; 
    if gar: x0, x1 = x0-1.6, x1-1.6
    b.base(x0, x1, z0, z0+hd); b.walls(m, x0, x1, .3, .3+hgt, z0, z0+hd, 4., 4.); b.solid(x0, x1, -1, .3+hgt+1.6, z0, z0+hd); y = .3+hgt; along = 'x' if rng.random() < .6 else 'z'; b.gable(m, rf, x0, x1, y, z0, z0+hd, rng.uniform(1.9, 2.9), along)
    dx = x0+hw*rng.choice([.28, .5, .72]); b.pic(DOOR, 'f', z0, dx, .3, 1.1, 2.2)
    for f in range(2 if two else 1):
        yy = 1.05+f*2.75
        for u in (.2, .5, .8):
            c = x0+hw*u
            if f == 0 and abs(c-dx) < 1.3: continue
            b.pic(WIN, 'f', z0, c, yy, 1.15, 1.5)
            if u == .2: b.pic(WIN, 'b', z0+hd, c, yy, 1.15, 1.5)
        b.pic(WIN, 'l', x0, z0+hd*.5, yy, 1.05, 1.5); b.pic(WIN, 'r', x1, z0+hd*.5, yy, 1.05, 1.5)
    # porch, steps, path, chimney
    if rng.random() < .6:
        px0, px1 = (x0, x1) if rng.random() < .5 else (dx-1.7, dx+1.7); b.walls('deck', px0, px1, -.8, .28, z0-2.0, z0, 4., 4., 'flr', True); b.top('deck', px0, px1, .28, z0-2.0, z0, 8., True); b.quad(rf, ((px1+.2, 2.75, z0-2.3), (px0-.2, 2.75, z0-2.3), (px0-.2, 3.25, z0), (px1+.2, 3.25, z0)), ((1, 1), (0, 1), (0, 0), (1, 0)), True); b.under('trimw', px0-.2, px1+.2, 2.74, z0-2.3, z0, detail=True)
        for x in (px0+.15, px1-.15): b.prism('trimw', x, z0-1.95, .28, 2.8, .1, .1, 3)
    b.quad('walk', ((dx+.6, .04, -.5), (dx-.6, .04, -.5), (dx-.6, .05, z0-.2), (dx+.6, .05, z0-.2)), ((0, 0), (.3, 0), (.3, 2), (0, 2)), True)
    if rng.random() < .5: cx = x0+hw*rng.uniform(.25, .75); b.box('brick', cx-.4, cx+.4, y, y+3.4, z0+hd*.55, z0+hd*.55+.8, detail=True)
    if gar: g0 = x1; g1 = x1+3.6; b.walls(m, g0, g1, 0, 2.7, z0+1.5, z0+hd-.5, 4., 4., 'fbr'); b.gable(m, rf, g0, g1, 2.7, z0+1.5, z0+hd-.5, 1.1, 'z', .3); b.pic(GAR, 'f', z0+1.5, (g0+g1)/2, 0, 2.9, 2.25); b.solid(g0, g1, -1, 3.5, z0+1.5, z0+hd-.5); b.lot(g0+.3, g1-.3, -1.2, z0+1.5, 'walk', .05); b.drives.append((g0+.3, g1-.3, -1.2, .05, 'walk'))
    for _ in range(int(rng.choice([0, 0, 1, 1, 2]))): b.tree(rng.uniform(-w/2+1.2, w/2-1.2), rng.choice([rng.uniform(1.2, z0-3) if z0 > 6.5 else z0+hd+4, z0+hd+rng.uniform(2, 6)]), rng.uniform(4.5, 8.5), rng, 'leafP' if rng.random() < .2 else None)
    return b, (w, z0+hd+6)
def flats(rng, w, d):
    b = B(); n = 3 if rng.random() < .75 else 2; H = .5+n*3.2+.5; m = rng.choice(['wbrick', 'wbrick2', 'wbrick3']); z0 = 2.6; z1 = z0+rng.uniform(15, 19); x0, x1 = -w/2+.6, w/2-.6; b.base(x0, x1, z0, z1); b.walls(m, x0, x1, .3, .3+n*3.2, z0, z1, 12.8, 12.8); b.walls('trims', x0-.12, x1+.12, .3+n*3.2, H+.35, z0-.12, z1+.12, 4., 4.); b.top('roof', x0, x1, H, z0, z1); b.solid(x0, x1, -1, H+.3, z0, z1)
    dx = rng.choice([x0+1.6, x1-1.6]); b.pic(DOOR, 'f', z0, dx, .35, 1.2, 2.3); b.box('found', dx-1, dx+1, -.6, .32, z0-1.5, z0, detail=True); b.box('found', dx-1, dx+1, -.6, .16, z0-2.0, z0-1.5, detail=True)
    if rng.random() < .5:                              # a bay window up the front
        c = -np.sign(dx)*1.2; b.walls(m, c-1.5, c+1.5, .3, H-.2, z0-1., z0, 12.8, 12.8, 'flr', off=.1); b.top('roof', c-1.5, c+1.5, H-.2, z0-1., z0)
    if rng.random() < .4: b.tree(rng.uniform(x0+1, x1-1), z1+3, rng.uniform(5, 8), rng)
    return b, (w, z1+4)
def shops(rng, w, d, signs, up=None):
    b = B(); n = int(rng.choice([1, 2, 2, 3])) if up is None else up; z0 = .6; z1 = z0+rng.uniform(13, 17); x0, x1 = -w/2+.05, w/2-.05; m = rng.choice(['wbrick', 'wbrick2', 'wbrick3', 'wstone']); G = 4.0; H = G+n*3.2-3.2+(.9 if n > 1 else .7); b.base(x0, x1, z0, z1); b.walls('brick' if m != 'wstone' else 'trims', x0, x1, 0, G, z0, z1, 4., 4.)
    if n > 1: b.walls(m, x0, x1, G, G+(n-1)*3.2, z0, z1, 12.8, 12.8)
    b.walls('trims', x0-.05, x1+.05, H-.9, H, z0-.15, z1+.05, 4., 4.); b.top('roof', x0, x1, H-.35, z0, z1); b.solid(x0, x1, -1, H, z0, z1); k = max(1, int(w/6.6)); sw = (x1-x0)/k
    for i in range(k):
        c = x0+(i+.5)*sw; b.pic(SHOP[rng.integers(4)], 'f', z0, c, .12, sw-.5, 2.75); b.sign(signs(), 'f', z0, c, 3.02, min(sw-.7, 5.4), .85)
        if rng.random() < .55: a = AWN[rng.integers(4)]; b.quad('parts', ((c+sw*.42, 2.5, z0-1.25), (c-sw*.42, 2.5, z0-1.25), (c-sw*.42, 3.0, z0-.06), (c+sw*.42, 3.0, z0-.06)), ((a[2], a[3]), (a[0], a[3]), (a[0], a[1]), (a[2], a[1])), True)
    b.pic(DOCK, 'b', z1, x0+2, .1, 2.4, 2.6); b.pic(VENT, 'b', z1, x1-1.6, 1.6, 1.1, 1.1)
    for _ in range(rng.integers(0, 3)): q = rng.uniform(x0+2, x1-2); b.box('metal', q-.8, q+.8, H-.35, H+.9, z1-5, z1-3.6, detail=True)
    return b, (w, z1+2.5)
def apartments(rng, w, d, b=None, xc=0., n=None):
    b = b or B(); n = n or int(rng.integers(3, 7)); m = rng.choice(['wbrick', 'wbrick2', 'wconc', 'wbrick3']); z0 = 4.; z1 = z0+rng.uniform(13, 16); x0, x1 = xc-w/2+2, xc+w/2-2; H = .3+n*3.2; b.base(x0, x1, z0, z1); b.walls(m, x0, x1, .3, H, z0, z1, 12.8, 12.8); b.walls('trims', x0-.1, x1+.1, H, H+.7, z0-.1, z1+.1, 4., 4.); b.top('roof', x0, x1, H+.3, z0, z1); b.solid(x0, x1, -1, H+.7, z0, z1)
    b.box('trims', xc-2, xc+2, -.4, 3.1, z0-1.6, z0, detail=True); b.pic(DOORG, 'f', z0-1.6, xc, 0, 2.6, 2.5); b.box('wconc' if m != 'wconc' else 'trims', xc-2.2, xc+2.2, H+.3, H+2.9, z0+4, z0+8, 12.8, 12.8, 'roof'); b.quad('walk', ((xc+1.2, .05, -.5), (xc-1.2, .05, -.5), (xc-1.2, .05, z0-1.6), (xc+1.2, .05, z0-1.6)), ((0, 0), (.6, 0), (.6, 1), (0, 1)), True)
    for s_ in (-1, 1): b.tree(xc+s_*(w/2-rng.uniform(3, 6)), 1.8, rng.uniform(4.5, 6.5), rng)
    return b, (w, z1+5)
LOT_W, DECK_W, DECK_D, TOWN_W = 17.4, 21.8, 37., 6.2
def apart_lot(rng, w, d, cell):
    """Apartments with their own parking lot beside them: numbered spaces on both sides of an aisle."""
    b = B(); bw = w-LOT_W; left = rng.random() < .5; apartments(rng, bw, d, b, LOT_W/2 if left else -LOT_W/2, int(rng.integers(3, 6))); x0 = -w/2+.2 if left else w/2-LOT_W+.2; x1 = x0+LOT_W-.4; n = 6; z = 2.6
    b.lot(x0, x1, -1.4, z+n*2.7+.6); b.drives.append((x0+5.4, x1-5.4, -1.4, .07, 'asphalt'))
    for i in range(n): b.spot(x0+.2, x0+5.3, z+i*2.7, z+(i+1)*2.7, .07, -1, i+1, i == 0); b.spot(x1-5.3, x1-.2, z+i*2.7, z+(i+1)*2.7, .07, 1, 2*n-i, i == 0)
    zb = z+n*2.7+.6; b.box('found', x0, x1, -.4, .22, zb, zb+.18); b.post_sign(cell, x0+1.2 if left else x1-1.2, 1.1, 1.7, 2.6, .65, side='f'); b.lamps += [(x0+.1, z+n*1.35), (x1-.1, z+n*1.35)]
    for k in (.25, .75): b.tree(x0+(x1-x0)*k, zb+1.9, rng.uniform(4.5, 6.5), rng)
    return b, (w, max(d, zb+3.6))
def deck(b, x0, z0, levels, cells):
    """A parking garage you can drive through: two rows of spaces with an aisle, and straight ramps up along the +x side. Up the ramp, back along the aisle, up the next one."""
    W, D, h, th = DECK_W, DECK_D, 3.1, .28; X = lambda x: x0+x; Z = lambda z: z0+z; xr = 17.2; zr, ze, zb = 8.6, 28.6, 7.7; C_ = 'trims'; F_ = 'walk'; pr = .95
    b.lot(X(0), X(W), -1.4, Z(D)); b.drives += [(X(5.3), X(11.9), -1.4, .07, 'asphalt'), (X(xr), X(W-.2), -1.4, .07, 'asphalt')]; rail = lambda a, c, y0, y1, p, q, det=False: (b.box(C_, X(a), X(c), y0, y1, Z(p), Z(q), detail=det), b.solid(X(a), X(c), y0, y1, Z(p), Z(q)))
    def slab(a, c, y, p, q): b.top(F_, X(a), X(c), y, Z(p), Z(q)); b.under(C_, X(a), X(c), y-th, Z(p), Z(q)); b.solid(X(a), X(c), y-th, y, Z(p), Z(q))
    b.solid(X(0), X(.2), -1, pr, Z(0), Z(D)); b.box(C_, X(0), X(.2), -.6, pr, Z(0), Z(D)); rail(W-.2, W, -.6, pr, 0, D); rail(.2, W-.2, -.6, pr, D-.2, D); rail(.2, 5.2, -.6, pr, 0, .2); rail(12., 17., -.6, pr, 0, .2); rail(xr-.2, xr, -.4, pr, zr, ze)      # ground floor: a low wall, open where you drive in
    for k in range(1, levels):
        y = k*h; slab(0, xr, y, 0, D); slab(xr, W, y, 0, zr); slab(xr, W, y, ze, D)
        for a, c, p, q in ((0, .2, 0, D), (.2, W, 0, .2), (.2, W, D-.2, D), (W-.2, W, .2, zr), (W-.2, W, ze, D-.2)): rail(a, c, y-th-.12, y+pr, p, q)
        rail(xr-.2, xr, y-th, y+pr, zr, ze)
        for x_, s_ in ((xr, 1),): b.quad(C_, ((X(xr), y-th, Z(zr)), (X(W), y-th, Z(zr)), (X(W), y, Z(zr)), (X(xr), y, Z(zr)))[::-1] if False else ((X(xr), y-th, Z(zr)), (X(W), y-th, Z(zr)), (X(W), y, Z(zr)), (X(xr), y, Z(zr))), ((0, 0), (1, 0), (1, .1), (0, .1)), True)
        a = y-h; L = ze-zr; b.quad(F_, ((X(W-.2), a, Z(zr)), (X(xr), a, Z(zr)), (X(xr), y, Z(ze)), (X(W-.2), y, Z(ze))), ((W/8, 0), (xr/8, 0), (xr/8, L/8), (W/8, L/8))); b.quad(C_, ((X(xr), a-th, Z(zr)), (X(W-.2), a-th, Z(zr)), (X(W-.2), y-th, Z(ze)), (X(xr), y-th, Z(ze))), ((0, 0), (1, 0), (1, 5), (0, 5)))
        b.tilt.append((X(xr), X(W), Z(zr), Z(ze), a, y, th))
        for x_ in (W-.2, W):                                   # the wall beside the ramp climbs with it
            P = ((X(x_), a-th-.12, Z(zr)), (X(x_), y-th-.12, Z(ze)), (X(x_), y+pr, Z(ze)), (X(x_), a+pr, Z(zr))); b.quad(C_, P if x_ < W else (P[1], P[0], P[3], P[2]), ((0, 0), (L/4, 0), (L/4, -.4), (0, -.4)))
        b.quad(C_, ((X(W), a+pr, Z(zr)), (X(W-.2), a+pr, Z(zr)), (X(W-.2), y+pr, Z(ze)), (X(W), y+pr, Z(ze))), ((0, 0), (1, 0), (1, 5), (0, 5))); b.tilt.append((X(W-.2), X(W), Z(zr), Z(ze), a+pr, y+pr, pr+th))
        u = 'paint'; [b.up(u, [(X(xr+.25), a+(t-zr)/L*h+.03, Z(t)), (X(W-.45), a+(t-zr)/L*h+.03, Z(t)), (X(W-.45), a+(t+.12-zr)/L*h+.03, Z(t+.12)), (X(xr+.25), a+(t+.12-zr)/L*h+.03, Z(t+.12))]) for t in (zr+.3, ze-.5)]
        for t in (4., 11., 18.5, 26., 33.): b.quad('parts', ((X(8.6-.6), y-th-.02, Z(t-.25)), (X(8.6+.6), y-th-.02, Z(t-.25)), (X(8.6+.6), y-th-.02, Z(t+.25)), (X(8.6-.6), y-th-.02, Z(t+.25))), ((LITE[0], LITE[1]), (LITE[2], LITE[1]), (LITE[2], LITE[3]), (LITE[0], LITE[3])), True)
    y = (levels-1)*h; rail(xr, W-.2, y-th, y+pr, zr-.2, zr)      # nothing above the roof: no way on at the foot of the last ramp
    for x in (5.35, 11.85, xr-.1):
        for t in range(5): z = zb+t*5.4 if x < 15 else zr+.2+t*(ze-zr-.4)/4; b.walls(C_, X(x-.2), X(x+.2), -.5, y-th, Z(z-.2), Z(z+.2), 4., 4.); b.solid(X(x-.2), X(x+.2), -1, y-th, Z(z-.2), Z(z+.2))
    for k in range(levels):
        for i in range(8): b.spot(X(.3), X(5.1), Z(zb+i*2.7), Z(zb+(i+1)*2.7), k*h if k else .07, -1, (k+1)*100+i+1, i == 0); b.spot(X(12.1), X(16.9), Z(zb+i*2.7), Z(zb+(i+1)*2.7), k*h if k else .07, 1, (k+1)*100+16-i, i == 0)
    b.sign(cells[0], 'f', Z(0), X(8.6), h-th-.06, 5.2, 1.08); b.sign(cells[1], 'f', Z(0), X((xr+W)/2), h-th-.06, 4., .84); b.sign(cells[0], 'f', Z(0), X(8.6), y-.2, 5.6, 1.12) if levels > 2 else None
    b.lamps += [(X(-.9), Z(-1.2))]
def apart_deck(rng, w, d, cells):
    """The big ones: seven floors and up, with a parking garage beside them."""
    b = B(); bw = w-DECK_W-1.; left = rng.random() < .5; o = (DECK_W+1)/2; n = int(rng.integers(6, 10)); apartments(rng, bw, 24., b, o if left else -o, n); deck(b, -w/2 if left else w/2-DECK_W, 1.2, 4 if n > 7 else 3, cells); b.h = max(b.h, n*3.2)
    return b, (w, DECK_D+2.4)
def townhomes(rng, n):
    """A row of homes, each with its own garage under it and a door from the garage into the house."""
    b = B(); u = TOWN_W; x0 = -n*u/2; x1 = -x0; z0 = 6.4; z1 = z0+11.4; pitched = rng.random() < .55; pal = list(rng.permutation(['brick', 'sideA', 'sideB', 'sideC', 'sideD', 'sideE', 'sideF', 'stucco'])); rf = 'shing'+rng.choice(list('AABC')); b.walls('found', x0-.06, x1+.06, -2.2, .02, z0-.06, z1+.06, 4., 4.)
    if rng.random() < .4: pal = [pal[0], pal[1]]*4
    for i in range(n):
        a, c = x0+i*u, x0+(i+1)*u; sd = 1 if i % 2 == 0 else -1; m = pal[i % len(pal)]; H = 8.7 if pitched else 9.1+.35*int(rng.integers(0, 3)); cg = a+1.85 if sd > 0 else c-1.85; cd = cg+2.92*sd
        b.walls(m, a, c, 0, H, z0, z1, 4., 4., 'fb'+('l' if i == 0 or not pitched else '')+('r' if i == n-1 or not pitched else '')); b.solid(a, c, -1, H, z0, z1)
        if pitched: b.gable(m, rf, a, c, H, z0, z1, 2.1, 'z', .28)
        else: b.top('roof', a, c, H-.4, z0, z1); b.walls('trims', a-.02, c+.02, H-.55, H+.05, z0-.14, z1+.05, 4., 4.); b.top('trims', a, c, H+.05, z0-.14, z0+.2)
        b.pic(GAR, 'f', z0, cg, .02, 2.9, 2.25); b.pic(DOOR, 'f', z0, cd, .02, 1.1, 2.2); b.box('trims', cd-.85, cd+.85, 2.42, 2.56, z0-1.0, z0, detail=True, bottom=True); b.box('trims', a+.1, c-.1, 2.78, 2.94, z0-.07, z0, detail=True)
        for f in (1, 2):
            for q in (cg-.8, cg+.8, cd): b.pic(WIN, 'f', z0, q, f*2.9+.95, 1.15, 1.5)
            for q in (a+1.6, c-1.6): b.pic(WIN, 'b', z1, q, f*2.9+.95, 1.15, 1.5)
        for q in (a+1.6, c-1.6): b.pic(WIN, 'b', z1, q, .95, 1.15, 1.3)
        b.lot(cg-1.6, cg+1.6, -1.4, z0, 'walk', .05); b.drives.append((cg-1.6, cg+1.6, -1.4, .05, 'walk')); b.lot(cd-.55, cd+.55, -.6, z0, 'walk', .05); b.spaces.append((cg, .05, z0+3.5, 0, i+1)); b.spaces.append((cg, .05, z0-3.1, 0, i+1))
        if sd > 0 and i < n-1: b.tree(c, 2.4, rng.uniform(4.5, 6.5), rng)
    return b, (n*u, z1+5)
def midrise(rng, w, d, signs, n=None):
    b = B(); n = n or int(rng.integers(5, 14)); m = rng.choice(['wstone', 'wbrick', 'wbrick2', 'wconc', 'wglass']); z0 = 1.2; z1 = z0+d-3; x0, x1 = -w/2+.4, w/2-.4; G = 4.4; H = G+n*3.2; b.base(x0, x1, z0, z1); b.walls('trims', x0, x1, 0, G, z0, z1, 4., 4.); b.walls(m, x0, x1, G, H, z0, z1, 12.8, 12.8); b.walls('trims', x0-.2, x1+.2, H, H+1., z0-.2, z1+.2, 4., 4.); b.top('roof', x0, x1, H+.4, z0, z1); b.solid(x0, x1, -1, H+1, z0, z1)
    k = max(1, int(w/7)); sw = (x1-x0)/k
    for i in range(k):
        c = x0+(i+.5)*sw
        if i == k//2: b.pic(GLASSD, 'f', z0, c, .05, 3.2, 3.2)
        else: b.pic(SHOP[rng.integers(4)], 'f', z0, c, .12, sw-.8, 2.8); b.sign(signs(), 'f', z0, c, 3.1, min(sw-1, 5.2), .8)
    for _ in range(2): q = rng.uniform(x0+3, x1-3); r = rng.uniform(z0+3, z1-4); b.box('metal', q-1.3, q+1.3, H+.4, H+2.2, r-1, r+1)
    if rng.random() < .3: q = x0+3.2; b.prism('deck', q, z1-4, H+2.6, H+6, 1.7, 1.7, 8, False, cap=False); b.prism('roofd', q, z1-4, H+6, H+7.4, 1.9, .05, 8, False); [b.box('metal', q+i*1.1-.1, q+i*1.1+.1, H+.4, H+2.7, z1-4+j*1.1-.1, z1-4+j*1.1+.1, detail=True) for i in (-1, 1) for j in (-1, 1)]
    return b, (w, d)
def tower(rng, w, d, H, signs):
    b = B(); m = rng.choice(['wglass', 'wglass2', 'wstone', 'wconc', 'wglass']); z0 = 2.4; z1 = z0+d-5; x0, x1 = -w/2+1, w/2-1; G = 6.4; b.base(x0, x1, z0, z1); b.walls('stoneb', x0, x1, 0, G, z0, z1, 4., 4.); H = G+round((H-G)/3.2)*3.2; steps = [(0, G, H*rng.uniform(.45, .75))] if H > 60 else [(0, G, H)]
    if H > 60: steps.append((rng.uniform(.10, .16), steps[0][2], H*rng.uniform(.84, .94))); steps.append((steps[1][0]+rng.uniform(.06, .1), steps[1][2], H))
    for f, y0, y1 in steps:
        y0, y1 = G+round((y0-G)/3.2)*3.2, G+round((y1-G)/3.2)*3.2; a, c = f*(x1-x0), f*(z1-z0); b.walls(m, x0+a, x1-a, y0, y1, z0+c, z1-c, 12.8, 12.8, yb=G); b.walls('trims', x0+a-.15, x1-a+.15, y1, y1+1.2, z0+c-.15, z1-c+.15, 4., 4.); b.top('roof', x0+a, x1-a, y1+.4, z0+c, z1-c)
    b.solid(x0, x1, -1, steps[0][2], z0, z1); b.h = H; b.pic(GLASSD, 'f', z0, 0, .05, 6, 4.4); b.sign(signs(), 'f', z0, 0, 4.7, 7, 1.1)
    for u in (.2, .8): b.pic(SHOP[rng.integers(4)], 'f', z0, x0+(x1-x0)*u, .2, (x1-x0)*.28, 3.4)
    if H > 90: b.prism('metal', 0, (z0+z1)/2, H, H+rng.uniform(14, 34), .5, .12, 5, False); b.beacon = (0, H+16, (z0+z1)/2)
    return b, (w, d)
def warehouse(rng, w, d, signs):
    b = B(); m = 'corr'+rng.choice(list('ABCD')); H = rng.uniform(7, 11); z0 = rng.uniform(13, 17); z1 = d-3; x0, x1 = -w/2+3, w/2-3; b.lot(-w/2+1, w/2-1, -1.4, z0+.2); b.drives.append((-w/2+3, w/2-3, -1.4, .07, 'asphalt')); b.base(x0, x1, z0, z1); b.walls(m, x0, x1, .3, H, z0, z1, 4., 4.)
    b.gable(m, 'metalr', x0, x1, H, z0, z1, 2.2, 'x', .3); b.solid(x0, x1, -1, H+1.5, z0, z1); n = max(1, int((x1-x0)/8))
    for i in range(n): c = x0+(i+.5)*(x1-x0)/n; b.pic(DOCK, 'f', z0, c, .3 if i else .1, 3.6, 4.0)
    b.sign(signs(), 'f', z0, 0, H-2.1, min(w*.35, 14), min(w*.35, 14)/4*.62); b.pic(DOOR, 'f', z0, x1-1.4, .3, 1.1, 2.2)
    return b, (w, d)
def factory(rng, w, d, signs):
    b = B(); H = 9.; z0 = 14.; z1 = d-3; x0, x1 = -w/2+3, w/2-3; b.lot(-w/2+1, w/2-1, -1.4, z0+.2); b.drives.append((-w/2+3, w/2-3, -1.4, .07, 'asphalt')); b.base(x0, x1, z0, z1); b.walls('wbrick', x0, x1, .3, H, z0, z1, 12.8, 12.8); b.solid(x0, x1, -1, H+3, z0, z1); n = int((z1-z0)/8)
    for i in range(n):                                 # north-light roof
        a, c = z0+i*(z1-z0)/n, z0+(i+1)*(z1-z0)/n; b.quad('metalr', ((x1, H, a), (x0, H, a), (x0, H+3.2, c), (x1, H+3.2, c)), ((x1/4, 0), (x0/4, 0), (x0/4, 2), (x1/4, 2))); b.quad('wglass', ((x0, H, c), (x1, H, c), (x1, H+3.2, c), (x0, H+3.2, c)), ((0, 0), ((x1-x0)/12.8, 0), ((x1-x0)/12.8, -.25), (0, -.25)))
        for x, s_ in ((x0, 0), (x1, 1)): P = ((x, H, a), (x, H, c), (x, H+3.2, c), (x, H+3.2, c)); b.quad('brick', P if not s_ else (P[1], P[0], P[2], P[3]), ((0, 0), (2, 0), (2, -.8), (2, -.8)) if not s_ else ((2, 0), (0, 0), (2, -.8), (2, -.8)))
    b.prism('brick', x1-5, z1-6, 0, 34, 1.9, 1.2, 10, False); b.solid(x1-6.6, x1-3.4, -1, 34, z1-7.6, z1-4.4)
    for i in range(int((x1-x0)/14)): b.pic(DOCK, 'f', z0, x0+7+i*14, .2, 4, 4.4)
    b.sign(signs(), 'f', z0, 0, 6.2, 12, 2.2); return b, (w, d)
def tanks(rng, w, d):
    b = B(); 
    for i in range(int(w/20)):
        for j in range(max(1, int((d-8)/20))): r = rng.uniform(6, 8.5); x = -w/2+10+i*20; z = 14+j*20; H = rng.uniform(8, 13); b.prism('tankw', x, z, -1, H, r, r, 14, False); b.prism('roofd', x, z, H, H+1.2, r, .1, 14, False); b.solid(x-r*.85, x+r*.85, -1, H, z-r*.85, z+r*.85)
    return b, (w, d)
def strip(rng, w, d, signs):
    b = B(); z0 = 24.; z1 = z0+15; x0, x1 = -w/2+1.5, w/2-1.5; H = 4.6; b.lot(-w/2, w/2, -1.4, z0-1.6); b.drives += [(-w/2+4.5, -w/2+11.5, -1.4, .07, 'asphalt'), (w/2-11, w/2-4, -1.4, .07, 'asphalt')]; b.box('found', x0, x1, -.6, .16, z0-2.6, z0, roof='walk'); b.base(x0, x1, z0, z1); b.walls('stucco', x0, x1, 0, H, z0, z1, 4., 4.); b.top('roof', x0, x1, H-.3, z0, z1); b.solid(x0, x1, -1, H, z0, z1); n = int((x1-x0)/7.5); sw = (x1-x0)/n
    for i in range(n): c = x0+(i+.5)*sw; b.pic(SHOP[rng.integers(4)], 'f', z0, c, .16, sw-.7, 2.8); b.sign(signs(), 'f', z0-2.6, c, 3.35, sw*.72, sw*.72/6.2)
    b.box('trimr', x0-.2, x1+.2, 3.2, 4.6, z0-2.6, z0+.1, bottom=True)
    for i in range(n+1): b.box('trimw', x0+i*sw-.12, x0+i*sw+.12, .1, 3.2, z0-2.5, z0-2.26, detail=True)
    b.bays(x0+2, x1-2, 14.5, 19.8); b.bays(x0+2, x1-2, 2.5, 7.8); b.post_sign(signs(), -w/2+3, 1.2, 4.2, 5, 1.6); b.lamps += [(-w/4, 11), (w/4, 11)]; return b, (w, z1+3)
def market(rng, w, d, cell):
    b = B(); z0 = 36.; z1 = z0+26; x0, x1 = -w/2+5, w/2-5; H = 7.; b.lot(-w/2, w/2, -1.4, z0); b.base(x0, x1, z0, z1); b.walls('stucco', x0, x1, 0, H, z0, z1, 4., 4.); b.top('roof', x0, x1, H-.4, z0, z1); b.solid(x0, x1, -1, H, z0, z1); b.box('trimg', -9, 9, 3.4, 8.6, z0-2.4, z0+.1, bottom=True); b.sign(cell, 'f', z0-2.4, 0, 4.5, 14, 3.); b.pic(GLASSD, 'f', z0, 0, .05, 5, 3.1)
    for s_ in (-1, 1):
        b.box('trimw', s_*8.6-.25, s_*8.6+.25, 0, 3.4, z0-2.3, z0-1.8, detail=True)
        for k in (0, 1): b.pic(SHOP[(k+1) % 4], 'f', z0, s_*(8+k*7.5), .15, 7, 3.)
    for q in (4., 15.5, 27.): b.bays(x0+2, x1-2, q, q+5.2)
    b.post_sign(cell, -w/2+4, 1.5, 5.5, 6, 1.7); b.lamps += [(-w/4, 12), (w/4, 12), (-w/4, 25), (w/4, 25)]; return b, (w, z1+4)
def diner(rng, w, d, cell):
    b = B(); z0 = 9.; z1 = z0+8; x0, x1 = -8.5, 8.5; b.lot(-w/2, w/2, -1.4, d-2); b.base(x0, x1, z0, z1); b.walls('chrome', x0, x1, .3, 3.5, z0, z1, 4., 4.); b.top('roof', x0-.3, x1+.3, 3.75, z0-.3, z1+.3); b.walls('trimr', x0-.3, x1+.3, 3.2, 3.75, z0-.3, z1+.3, 4., 4.); b.solid(x0, x1, -1, 3.7, z0, z1)
    for i in range(6): b.pic(WINW, 'f', z0, x0+1.6+i*2.75, 1.2, 2.4, 1.5) if i != 3 else b.pic(GLASSD, 'f', z0, x0+1.6+i*2.75, .3, 2, 2.6)
    for s_, x in (('l', x0), ('r', x1)): b.pic(WINW, s_, x, z0+2.6, 1.2, 2.4, 1.5); b.pic(WINW, s_, x, z0+5.4, 1.2, 2.4, 1.5)
    b.sign(cell, 'f', z0-.3, 0, 3.8, 7, 1.75); b.bays(-w/2+2, w/2-2, 1., 6.2); b.post_sign(cell, w/2-2.5, .8, 4.6, 4.4, 1.3); b.lamps += [(-w/2+2, 8), (w/2-2, 14)]; return b, (w, d)
def motel(rng, w, d, cell):
    b = B(); z0 = 18.; z1 = z0+9; x0, x1 = -w/2+2, w/2-2; b.lot(-w/2, w/2, -1.4, z0-1.8); b.base(x0, x1, z0, z1); b.walls('stucco', x0, x1, .15, 6.0, z0, z1, 4., 4.); b.gable('stucco', 'shingB', x0, x1, 6., z0-1.6, z1, 2., 'x', .4); b.solid(x0, x1, -1, 7, z0, z1); n = int((x1-x0)/4.3); b.box('deck', x0, x1, 2.95, 3.15, z0-1.8, z0, bottom=True); b.box('walk', x0, x1, -.5, .14, z0-1.8, z0); b.walls('rail', x0, x1, 3.15, 4.1, z0-1.8, z0-1.76, 4., 1., 'fb', True)
    for i in range(n):
        c = x0+(i+.5)*(x1-x0)/n
        for y in (.15, 3.15): b.pic(DOOR, 'f', z0, c-1.1, y, 1., 2.15); b.pic(WINW, 'f', z0, c+.8, y+.7, 1.7, 1.3)
        b.box('trimw', c-2.15, c-2.0, 0, 6, z0-1.75, z0-1.6, detail=True)
    b.bays(x0+1, x1-1, 10.4, 15.6); b.post_sign(cell, -w/2+3, 1.5, 5.4, 6, 1.7); b.lamps += [(-w/4, 7), (w/4, 7)]; return b, (w, z1+4)
def civic(rng, w, d, cell, kind):
    """Police, post office, fire station, town hall, library, bank, clinic."""
    b = B(); H = 8.4 if kind in ('police', 'hall', 'library') else 5.4; m = {'police': 'wconc', 'post': 'brick', 'fire': 'wbrick', 'hall': 'wstone', 'library': 'wstone', 'bank': 'stoneb', 'clinic': 'wconc'}[kind]; bw = min(w-(13 if kind in ('police', 'post', 'clinic') else 8), 26); z0 = 7.; z1 = z0+15; x0, x1 = -bw/2, bw/2
    if kind in ('police', 'post', 'clinic'): x0 -= 5.5; x1 -= 5.5; b.lot(x1+.6, w/2-.3, -1.4, z1); b.bays(z0, z1, 0, 0) if False else None; [b.quad('paint', ((w/2-.6, .10, 3+i*2.8+.05), (w/2-5.4, .10, 3+i*2.8+.05), (w/2-5.4, .10, 3+i*2.8-.05), (w/2-.6, .10, 3+i*2.8-.05))[::-1], ((0, 0), (1, 0), (1, 1), (0, 1)), True) for i in range(6)]
    c = (x0+x1)/2; t = 12.8 if m[0] == 'w' else 4.; b.base(x0, x1, z0, z1); b.walls(m, x0, x1, .3, H, z0, z1, t, t); b.walls('trims', x0-.2, x1+.2, H, H+.9, z0-.2, z1+.2, 4., 4.); b.top('roof', x0, x1, H+.4, z0, z1); b.solid(x0, x1, -1, H+.9, z0, z1); b.box('found', c-3, c+3, -.7, .3, z0-2.4, z0, roof='walk'); b.box('found', c-3, c+3, -.7, .15, z0-2.9, z0-2.4, roof='walk')
    b.quad('walk', ((c+1.6, .05, -1), (c-1.6, .05, -1), (c-1.6, .05, z0-2.8), (c+1.6, .05, z0-2.8)), ((0, 0), (.8, 0), (.8, 1.4), (0, 1.4)), True)
    if kind == 'fire':
        for k in (-1, 0, 1): b.pic(GAR, 'f', z0, c+k*5.4, .1, 4.4, 4.2)
        b.lot(x0, x1, -1.4, z0, 'walk', .06); b.box('wbrick', x1-.1, x1+3.4, 0, 13, z1-4, z1-.4, 12.8, 12.8, 'roof', solid=True)
    else: b.pic(GLASSD, 'f', z0, c, .3, 2.8, 2.8)
    if kind in ('hall', 'library', 'bank'):             # columns and a pediment
        for k in (-2.7, -.95, .95, 2.7): b.prism('stoneb', c+k*1.1, z0-1.9, .3, H-1.3, .36, .3, 8)
        b.box('trims', c-3.9, c+3.9, H-1.3, H-.3, z0-2.6, z0, bottom=True); b.gable('trims', 'roofd', c-3.9, c+3.9, H-.3, z0-2.6, z0+1, 1.7, 'z', .25)
    if kind == 'hall': b.box('wstone', c-2.6, c+2.6, H, H+6.5, z0+3, z0+8.2, 12.8, 12.8, 'roof'); b.prism('roofd', c, z0+5.6, H+6.5, H+11, 3.6, .1, 8, False); [b.pic(CLOCK, f, {'f': z0+3, 'b': z0+8.2, 'l': c-2.6, 'r': c+2.6}[f], c if f in 'fb' else z0+5.6, H+3.4, 2.4, 2.4) for f in 'fblr']
    if kind == 'post':
        for k in (-7.5, -4.4, 4.4, 7.5): b.pic(WINW, 'f', z0, c+k, 1.2, 2.4, 2.)
    if kind == 'clinic': b.pic(CROSS, 'f', z0, x0+2.2, 3.0, 2.0, 2.0)
    b.sign(cell, 'f', z0-(2.6 if kind in ('hall', 'library', 'bank') else 0), c if kind != 'fire' else c, H-1.25 if kind in ('hall', 'library', 'bank') else H-1.7, 7.4 if kind != 'post' else 7, 1.0 if kind in ('hall', 'library', 'bank') else 1.35); b.post_sign(cell, x0-2.2, 1.3, .9, 3.6, 1.0)
    # the flag
    if kind in ('police', 'post', 'hall', 'fire'): fx = x0-1.4; b.prism('metal', fx, 4.4, -.4, 9.5, .07, .05, 5); b.quad('flag', ((fx, 7.6, 4.4), (fx+2.6, 7.6, 4.4), (fx+2.6, 9.2, 4.4), (fx, 9.2, 4.4)), ((0, 1), (1, 1), (1, 0), (0, 0)), True); b.quad('flag', ((fx+2.6, 7.6, 4.41), (fx, 7.6, 4.41), (fx, 9.2, 4.41), (fx+2.6, 9.2, 4.41)), ((1, 1), (0, 1), (0, 0), (1, 0)), True)
    b.tree(x0-3.4, 6, 6, rng); b.lamps.append((c+3.6, 3)); return b, (w, z1+4)
def hospital(rng, w, d, cell):
    b = B(); z0 = 26.; b.lot(-w/2, w/2, -1.4, z0); H = .3+3.2*6
    for x0, x1, a, c, h in ((-w/2+14, w/2-14, z0, z0+18, H), (-w/2+4, -w/2+20, z0+10, d-4, .3+3.2*4), (w/2-20, w/2-4, z0+10, d-4, .3+3.2*4)): b.base(x0, x1, a, c); b.walls('wconc', x0, x1, .3, h, a, c, 12.8, 12.8); b.walls('trims', x0-.1, x1+.1, h, h+.9, a-.1, c+.1, 4., 4.); b.top('roof', x0, x1, h+.3, a, c); b.solid(x0, x1, -1, h+.9, a, c)
    b.box('trimw', -7, 7, 3.3, 4.2, z0-8, z0, bottom=True); [b.box('trimw', s_*6.6-.25, s_*6.6+.25, 0, 3.3, z0-7.8, z0-7.3) for s_ in (-1, 1)]; b.pic(GLASSD, 'f', z0, 0, .1, 6, 3.1); b.sign(cell, 'f', z0, 0, H-3.6, 15, 3.); b.pic(CROSS, 'f', z0, -w/2+17.5, H-4.4, 4, 4); b.pic(CROSS, 'f', z0, w/2-17.5, H-4.4, 4, 4); b.bays(-w/2+4, -10, 4, 9.2); b.bays(10, w/2-4, 4, 9.2); b.bays(-w/2+4, -10, 14.5, 19.7); b.bays(10, w/2-4, 14.5, 19.7); b.post_sign(cell, -w/2+4, 1.5, 2, 6, 1.7)
    b.lamps += [(-w/4, 12), (w/4, 12), (0, 16)]; return b, (w, d)
def school(rng, w, d, cell):
    b = B(); z0 = 16.; z1 = z0+16; x0, x1 = -w/2+3, w/2-22; H = .3+6.4; b.base(x0, x1, z0, z1); b.walls('wbrick2', x0, x1, .3, H, z0, z1, 12.8, 12.8); b.walls('trims', x0-.1, x1+.1, H, H+.8, z0-.1, z1+.1, 4., 4.); b.top('roof', x0, x1, H+.3, z0, z1); b.solid(x0, x1, -1, H+.8, z0, z1); g0, g1 = x1, w/2-3; b.base(g0, g1, z0+2, z1+12); b.walls('brick', g0, g1, .3, 9.5, z0+2, z1+12, 4., 4.); b.top('roof', g0, g1, 9.5, z0+2, z1+12); b.solid(g0, g1, -1, 9.5, z0+2, z1+12)
    c = (x0+x1)/2; b.box('trims', c-3.4, c+3.4, -.4, 3.6, z0-2, z0, bottom=False); b.pic(GLASSD, 'f', z0-2, c, .05, 4, 2.9); b.sign(cell, 'f', z0-2, c, 3.7, 9, 1.4); b.lot(x0, x1, 3, 12, 'walk', .06); b.lot(-w/2+3, w/2-24, z1+3, d-3, 'asphalt', .06); [b.tree(x0+6+i*9, 1.6, 6.5, rng) for i in range(int((x1-x0)/9))]; b.lamps += [(c, 6)]; return b, (w, d)
def church(rng, w, d):
    b = B(); m = rng.choice(['sideA', 'brick', 'stoneb']); x0, x1 = -5.5, 5.5; z0 = 10.; z1 = z0+20; b.base(x0, x1, z0, z1); b.walls(m, x0, x1, .3, 6.2, z0, z1, 4., 4.); b.gable(m, 'shingB', x0, x1, 6.2, z0, z1, 5.4, 'z'); b.solid(x0, x1, -1, 10, z0, z1); b.box(m, -2.1, 2.1, -.5, 13.5, z0-3.4, z0+.8, 4., 4., 'roof', solid=True); b.prism('roofd', 0, z0-1.3, 13.5, 23, 2.7, .06, 4 if m == 'sideA' else 8, False); b.pic(DOOR, 'f', z0-3.4, 0, .3, 1.8, 2.8); b.pic(CLOCK if m != 'sideA' else VENT, 'f', z0-3.4, 0, 9.8, 1.8, 1.8)
    for i in range(5): [b.pic(WINB, s_, x, z0+2.6+i*3.7, 1.6, 1.3, 3.4) for s_, x in (('l', x0), ('r', x1))]
    b.quad('walk', ((1, .05, -1), (-1, .05, -1), (-1, .05, z0-3.4), (1, .05, z0-3.4)), ((0, 0), (.6, 0), (.6, 2), (0, 2)), True); [b.tree(s_*9, z, rng.uniform(6, 9), rng) for s_ in (-1, 1) for z in (6, 18)]; return b, (w, z1+4)
def park(rng, w, d):
    b = B(); 
    for x in (-w/4, w/4): b.quad('walk', ((x+1.2, .05, -1), (x-1.2, .05, -1), (x-1.2, .05, d), (x+1.2, .05, d)), ((0, 0), (.6, 0), (.6, d/4), (0, d/4)))
    b.quad('walk', ((w/2, .06, d/2-1.2), (-w/2, .06, d/2-1.2), (-w/2, .06, d/2+1.2), (w/2, .06, d/2+1.2)), ((w/4, 0), (0, 0), (0, .6), (w/4, .6)))
    for _ in range(int(w*d/110)):
        x, z = rng.uniform(-w/2+2, w/2-2), rng.uniform(3, d-2)
        if min(abs(x-w/4), abs(x+w/4), abs(z-d/2)) > 2.4: b.tree(x, z, rng.uniform(6, 11), rng, 'leafP' if rng.random() < .15 else None)
    for x in (-w/4+2, w/4+2): b.box('deck', x-.3, x+.3, .35, .45, d/2-4, d/2-2.2, detail=True); b.box('deck', x+.25, x+.33, .45, .95, d/2-4, d/2-2.2, detail=True)
    b.lamps += [(-w/4+2.4, d/2+2), (w/4-2.4, d/2+2)]; return b, (w, d)
def farmstead(rng, w, d):
    b, _ = house(rng, 17, 30); q = B(); q.q, q.d, q.c = [], [], []
    def add(o, dx, dz):
        b.trees += [(x+dx, z+dz, h, k) for x, z, h, k in o.trees]
        for L, src in ((b.q, o.q), (b.d, o.d)): L += [(m, tuple((p[0]+dx, p[1], p[2]+dz) for p in P), uv) for m, P, uv in src]
        b.c.extend((c[0]+dx, c[1]+dx, c[2], c[3], c[4]+dz, c[5]+dz) for c in o.c); b.p.extend((m, k, f, at+(dz if f in 'fb' else dx), c+(dx if f in 'fb' else dz), y, w, h) for m, k, f, at, c, y, w, h in o.p)
    o = B(); m = rng.choice(['barnr', 'barnr', 'barnw']); x0, x1, z1 = -6.5, 6.5, 19.; o.base(x0, x1, 0, z1); o.walls(m, x0, x1, .3, 5., 0, z1, 4., 4.); o.solid(x0, x1, -1, 8, 0, z1)      # a barn with a broken roof line
    for s_ in (-1, 1):
        P = ((s_*6.9, 4.6, -.4), (s_*6.9, 4.6, z1+.4), (s_*4.2, 8.0, z1+.4), (s_*4.2, 8.0, -.4)); Q = ((s_*4.2, 8.0, -.4), (s_*4.2, 8.0, z1+.4), (0, 9.8, z1+.4), (0, 9.8, -.4))
        for R in (P, Q): o.quad('metalr', R if s_ < 0 else R[::-1], ((0, 1), (5, 1), (5, 0), (0, 0)))
    for z, s_ in ((0, 1), (z1, -1)):
        P = ((6.5, 5, z), (-6.5, 5, z), (-4.2, 8, z), (4.2, 8, z)); Q = ((4.2, 8, z), (-4.2, 8, z), (0, 9.8, z), (0, 9.8, z)); 
        for R in (P, Q): o.quad(m, R if s_ > 0 else (R[1], R[0], R[3], R[2]), ((R[0][0]/4, -R[0][1]/4), (R[1][0]/4, -R[1][1]/4), (R[2][0]/4, -R[2][1]/4), (R[3][0]/4, -R[3][1]/4)))
    o.pic(BARN, 'f', 0, 0, .1, 4.6, 4.6); add(o, w/2-9, 26); 
    if rng.random() < .75: s1 = B(); r = 2.3; H = rng.uniform(11, 15); s1.prism('tankw', 0, 0, -1, H, r, r, 12, False); s1.prism('roofd', 0, 0, H, H+1.8, r, .1, 12, False); s1.solid(-r*.85, r*.85, -1, H, -r*.85, r*.85); add(s1, w/2-19, 32)
    if rng.random() < .6: s2 = B(); s2.base(-5, 5, 0, 7); s2.walls('corrB', -5, 5, 0, 3.4, 0, 7, 4., 4., 'blr'); s2.quad('metalr', ((5.4, 4.2, -.6), (-5.4, 4.2, -.6), (-5.4, 3.3, 7.3), (5.4, 3.3, 7.3)), ((3, 0), (0, 0), (0, 2), (3, 2))); s2.solid(-5, 5, -1, 3.4, 5, 7); add(s2, -w/2+8, 44)
    for _ in range(rng.integers(2, 6)): x, z = rng.uniform(-w/2+3, w/2-20), rng.uniform(38, d-6); h = B(); h.prism('hay', 0, 0, -.1, 1.25, .75, .75, 8, True, cap=True); add(h, x, z)
    for _ in range(4): b.tree(rng.uniform(-w/2+2, 0), rng.uniform(24, d-4), rng.uniform(7, 11), rng)
    b.quad('dirt', ((w/2-6, .05, -2), (w/2-12, .05, -2), (w/2-12, .05, 26), (w/2-6, .05, 26)), ((0, 0), (1, 0), (1, 4), (0, 4))); return b, (w, d)
def cabin(rng, w, d):
    b = B(); x0, x1, z0, z1 = -4, 4, 8., 14.5; b.base(x0, x1, z0, z1); b.walls('logs', x0, x1, .3, 2.9, z0, z1, 4., 4.); b.gable('logs', 'shingB', x0, x1, 2.9, z0, z1, 2.6, 'x', .6); b.solid(x0, x1, -1, 4.5, z0, z1); b.pic(DOOR, 'f', z0, -1.4, .3, 1., 2.1); b.pic(WIN, 'f', z0, 1.8, 1.1, 1.2, 1.3); b.pic(WIN, 'l', x0, z0+3, 1.1, 1.2, 1.3); b.box('stoneb', 2.2, 3.2, 2.5, 6.4, z1-1.8, z1-.8, detail=True); [b.tree(rng.uniform(-w/2, w/2), rng.choice([2.5, 18, 21]), rng.uniform(8, 13), rng, 'leafP') for _ in range(4)]; return b, (w, d)
def watertower(rng, cell):
    b = B(); r = 6.; H = 30.
    for a in range(6): x, z = 5.2*math.cos(a*math.pi/3), 5.2*math.sin(a*math.pi/3); b.prism('tankw', x, z, -1.5, H, .4, .3, 5, False)
    b.prism('tankw', 0, 0, -1.5, H, .9, .9, 8, False); b.prism('tankw', 0, 0, H-3, H, 1.5, r, 16, False); b.prism('tankw', 0, 0, H, H+7, r, r, 16, False); b.prism('roofd', 0, 0, H+7, H+10, r+.2, .2, 16, False); b.solid(-5.5, 5.5, -1, 3, -5.5, 5.5)
    for f, at in (('f', -r), ('b', r), ('l', -r), ('r', r)): b.pic(cell, f, at-.0 if f in 'fl' else at, 0, H+2., 8.4, 2.1, 'signs', .25)
    b.lamps = []; b.beacon = (0, H+10.6, 0); return b, (14, 14)
def gas(rng, cell):
    """The gas station. The scripts know its places: canopy x +-11, z -9..3, pumps at x +-4, room for the shop at z 6..18. The paved lot comes from lots.py."""
    b = B()
    b.box('found', -9.2, 9.2, -.5, .16, 4.4, 5.8, roof='walk'); b.solid(-9.2, 9.2, -1, .16, 4.4, 5.8)      # the shop itself is a place you can walk into: tools/build_shops.py, put here by scripts/rigit_shops.as
    b.walls('trimw', -11, 11, 5.2, 6.1, -9, 3, 4., 4.); b.walls('trimr', -11.04, 11.04, 5.5, 5.8, -9.04, 3.04, 4., 4.); b.top('roof', -11, 11, 6.05, -9, 3); b.under('trimw', -11, 11, 5.2, -9, 3); b.solid(-11, 11, 5.2, 6.1, -9, 3); L_ = C(4, 4); [b.quad('parts', ((x-1.6, 5.17, z-.7), (x+1.6, 5.17, z-.7), (x+1.6, 5.17, z+.7), (x-1.6, 5.17, z+.7)), ((L_[0], L_[1]), (L_[2], L_[1]), (L_[2], L_[3]), (L_[0], L_[3])), True) for x in (-6, 0, 6) for z in (-6, 0)]
    for x in (-9.6, 9.6):
        for z in (-6, 0): b.walls('trimw', x-.3, x+.3, -.4, 5.2, z-.3, z+.3, 4., 4.); b.box('trimr', x-.52, x+.52, -.4, 1.0, z-.52, z+.52); b.solid(x-.52, x+.52, -1, 1.0, z-.52, z+.52); b.solid(x-.3, x+.3, 1.0, 5.2, z-.3, z+.3)
    for x in (-4, 4):
        b.box('found', x-.8, x+.8, -.4, .18, -5.4, -.6, roof='walk'); b.solid(x-.8, x+.8, -1, .18, -5.4, -.6); b.walls('trimw', x-.42, x+.42, .15, 1.75, -3.35, -2.65, 4., 4.); b.top('trimr', x-.42, x+.42, 1.75, -3.35, -2.65); b.pic(PHONE, 'l', x-.42, -3., .5, .62, 1.15); b.pic(PHONE, 'r', x+.42, -3., .5, .62, 1.15); b.solid(x-.55, x+.55, -1, 1.75, -3.45, -2.55)
        for z in (-5.1, -.9): [b.prism('trimr', x+k, z, 0, 1.05, .09, .09, 6) for k in (-.5, .5)]; b.box('trimr', x-.5, x+.5, .92, 1.05, z-.05, z+.05, detail=True); b.solid(x-.6, x+.6, -1, 1.05, z-.15, z+.15)
    b.post_sign(cell, -15.5, -13.4, 5.0, 4.6, 1.4); [b.solid(-15.5-.25, -15.5+.25, -1, 5, z-.25, z+.25) for z in (-13.4-1.61, -13.4+1.61)]; b.bays(10.8, 18.8, 6.4, 11.6); b.lamps = []; return b, (38, 40)
