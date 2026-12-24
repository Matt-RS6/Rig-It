"""Places you can buy: a cottage and a house with garages, a garage by itself, a warehouse, and the warehouse that goes behind the
first garage. build(outdir) writes for each: rigit_home_<kind>.* (the shell, always there), _shut.* (doors, blinds and the sign while
nobody owns it) and _in.* (floors, inner walls, furniture: placed by scripts/rigit_homes.as when you are near and it is yours).
Frame: +x towards the road, y up, floor at 0.02, the front wall at x = 0 (the annex: the frame of the garage, see build_places.py).
HOMES holds what the scripts need to know (written to scripts/rigit_home_kinds.as). All sizes in metres."""
import os, sys, math
import numpy as np
from PIL import Image
from build_places import Mesh, odef, sign, compressor, FLOOR
import build_shops

HERE = os.path.dirname(os.path.abspath(__file__)); HOMES = {}                                                          # kind -> dict of points, filled while building
T = .20; OUT = 3.0                                               # driveways run on over the shoulder, up to the edge of the road
def pictures(out):
    r = np.random.default_rng(4); n = 256; y, x = np.mgrid[0:n, 0:n]/n
    def noise(c, k=n): g = r.random((c, c)); g = np.pad(g, ((0, 1), (0, 1)), mode='wrap'); i = np.linspace(0, c, k, endpoint=False); a = i.astype(int); f = i-a; f = f*f*(3-2*f); q = g[a][:, a]*(1-f)[:, None]*(1-f)+g[a+1][:, a]*f[:, None]*(1-f)+g[a][:, a+1]*(1-f)[:, None]*f+g[a+1][:, a+1]*f[:, None]*f; return q
    def put(name, c): Image.fromarray((np.clip(c, 0, 1)*255).astype('uint8')).save(os.path.join(out, f'rigit_hx_{name}.png'))
    b = (y*8) % 1; lap = .93-.10*b-.42*np.exp(-((b-.97)/.035)**2)+.05*(noise(32)-.5); put('lap', np.dstack([lap]*3))
    row = np.floor(y*8); u = (x*6+.5*(row % 2)) % 1; b = (y*8) % 1; k = np.floor(x*6+.5*(row % 2)); tone = np.sin(k*12.9+row*78.2)*43758.5 % 1; sh = .60+.22*tone-.25*np.exp(-((b-.98)/.05)**2)-.25*np.exp(-((u-.02)/.03)**2)+.10*(noise(64)-.5); put('shingle', np.dstack([sh]*3))
    row = np.floor(y*16); u = (x*6+.5*(row % 2)) % 1; b = (y*16) % 1; k = np.floor(x*6+.5*(row % 2)); tone = np.sin(k*12.9+row*78.2)*43758.5 % 1; br = .82+.22*tone+.08*(noise(64)-.5); mo = np.maximum(np.exp(-((b-.95)/.07)**2), np.exp(-((u-.97)/.025)**2)); put('brick', np.dstack([br*(1-mo)+m_*mo for m_ in (1.15, 1.3, 1.35)]))
    c = .80+.16*np.sin(x*2*np.pi*12); put('corr', np.dstack([c+.05*(noise(8)-.5)]*3))
    # the first garage has seen better days: paint coming off, rust running down, oil on the floor
    n = 512; y, x = np.mgrid[0:n, 0:n]/n; g = .5*noise(6, n)+.3*noise(18, n)+.2*noise(60, n); boards = np.exp(-(((x*8) % 1-.5)/.485)**60); off = .85/(1+np.exp(-(g+.30*y-.80)*30)); paint = np.array([.70, .69, .62]); wood = np.array([.52, .46, .39]); w = paint*(1-off[..., None])+wood*(.75+.5*noise(90, n))[..., None]*off[..., None]; streak = np.clip(noise(40, n)[:1]*1.6-.75, 0, 1)*np.exp(-y*2.6); w = w*(1-streak[..., None]*.45)+np.array([.45, .28, .16])*streak[..., None]*.45; w *= (.58+.42*boards)[..., None]*(.86+.14*noise(9, n))[..., None]; put('oldwall', w)
    g = .5*noise(5, n)+.5*noise(23, n); rust = np.clip((g-.42)*4, 0, 1)[..., None]; ro = (np.array([.50, .51, .52])*(1-rust*.8)+np.array([.42, .27, .18])*rust*.8)*(.82+.18*np.sin(x*2*np.pi*20))[..., None]; put('oldroof', ro)
    fl = np.ones((n, n, 3))*np.array([.52, .51, .49])*(.86+.22*noise(12, n)*.6+.12*noise(80, n))[..., None]
    for _ in range(7): a, b, s, k = r.random(), r.random(), r.uniform(.02, .09), r.uniform(.25, .6); d = np.hypot((x-a+.5) % 1-.5, ((y-b+.5) % 1-.5)*r.uniform(.8, 1.3))+.03*(noise(14, n)-.5); fl *= 1-k*np.exp(-(d/s)**4)[..., None]
    for _ in range(5):                                             # cracks
        px, py, a = r.random(), r.random(), r.uniform(0, 6.3)
        for _ in range(240): i, j = int(py*n) % n, int(px*n) % n; fl[i, j] *= .45; fl[(i+1) % n, j] *= .7; a += r.normal(0, .10)+(r.normal(0, .9) if r.random() < .05 else 0); px += math.cos(a)/n; py += math.sin(a)/n
    put('oldfloor', fl)
    sign(os.path.join(out, 'rigit_sign_sale.png'), ['FOR SALE'], (200, 40, 32), (250, 246, 235), (512, 192)); sign(os.path.join(out, 'rigit_sign_supply.png'), ['CORNER SUPPLY'], (196, 84, 32), (250, 246, 235), (768, 128)); sign(os.path.join(out, 'rigit_sign_outfit.png'), ['CALDER OUTFITTERS'], (36, 54, 66), (240, 226, 190), (768, 128)); sign(os.path.join(out, 'rigit_sign_flats.png'), ['LAKEVIEW FLATS'], (52, 40, 34), (236, 214, 164), (768, 128)); sign(os.path.join(out, 'rigit_sign_flat.png'), ['FLAT 1', 'FOR SALE'], (200, 40, 32), (250, 246, 235), (256, 192)); sign(os.path.join(out, 'rigit_sign_build.png'), ['ROOM FOR A', 'WAREHOUSE'], (190, 150, 60), (40, 34, 24), (512, 256))
SKIN = {'lap_sage': ('lap', (.66, .72, .60)), 'lap_blue': ('lap', (.55, .63, .72)), 'lap_white': ('lap', (.90, .89, .85)), 'shingle': ('shingle', (.52, .45, .42)), 'shingle_d': ('shingle', (.40, .42, .46)), 'brick': ('brick', (.62, .34, .27)), 'brick_t': ('brick', (.70, .58, .46)), 'corr': ('corr', (.80, .76, .66)), 'corr_r': ('corr', (.62, .30, .24)), 'corr_d': ('corr', (.62, .64, .66)), 'oldwall': ('oldwall', (1, 1, 1)), 'oldroof': ('oldroof', (1, 1, 1)), 'oldfloor': ('oldfloor', (1, 1, 1))}
def materials(out):
    M = ['// Written by rigit/tools/build_homes.py']+[f'material rigit_hx_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]} {c[1]} {c[2]}\n      diffuse {c[0]} {c[1]} {c[2]}\n      texture_unit\n      {{\n        texture rigit_hx_{t}.png\n        filtering trilinear\n      }}\n    }}\n  }}\n}}' for n, (t, c) in SKIN.items()]
    # the inside of the first garage: the shop lights work on it, like on every rigit_gi_ colour
    M += [f'material rigit_gi_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient .55 .55 .55\n      diffuse .25 .25 .25\n      emissive .06 .06 .06\n      texture_unit\n      {{\n        texture rigit_hx_{n}.png\n        filtering trilinear\n      }}\n    }}\n  }}\n}}' for n in ('oldwall', 'oldfloor', 'oldroof')]
    M += [f'material rigit_sign_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient 1 1 1\n      diffuse 1 1 1\n      emissive .12 .12 .12\n      texture_unit\n      {{\n        texture rigit_sign_{n}.png\n      }}\n    }}\n  }}\n}}' for n in ('sale', 'build', 'supply', 'outfit', 'flats', 'flat')+build_shops.SIGNS]
    open(os.path.join(out, 'rigit_homes.material'), 'w').write('\n'.join(M)+'\n')

P = lambda n: 'rigit_pl_'+n; HI = lambda n: 'rigit_hi_'+n; HX = lambda n: 'rigit_hx_'+n
class Part:
    """a mesh with the boxes you bump into"""
    def __init__(s): s.m = Mesh(); s.c = []
    def box(s, mat, *b, tile=None): s.m.box(mat, *b, tile=tile)
    def sol(s, mat, *b, tile=None): s.m.box(mat, *b, tile=tile); s.c.append(b)
    def wall(s, along, t0, t1, a0, a1, opens, mat, h, y0=0., tile=None, hit=True):
        """along 'x' or 'z'; t its two faces; opens = (from, to, sill, top)"""
        def put(b0, b1, u0, u1):
            if b1-b0 < 1e-3 or u1-u0 < 1e-3: return
            q = (b0, b1, u0, u1, t0, t1) if along == 'x' else (t0, t1, u0, u1, b0, b1); s.box(mat, *q, tile=tile)
            if hit: s.c.append(q)
        a = a0
        for o0, o1, s0, s1 in sorted(opens): put(a, o0, y0, h); put(o0, o1, y0, s0); put(o0, o1, s1, h); a = o1
        put(a, a1, y0, h)
    def window(s, along, t0, t1, o, frame=P('white')):
        a, b, s0, s1 = o; w = .06; q0, q1 = t0-.03, t1+.03; c = (t0+t1)/2; f = lambda mat, b0, b1, y0, y1, r0=q0, r1=q1: s.box(mat, *((b0, b1, y0, y1, r0, r1) if along == 'x' else (r0, r1, y0, y1, b0, b1)))
        f(frame, a-w, a+.012, s0-w, s1+w); f(frame, b-.012, b+w, s0-w, s1+w); f(frame, a+.012, b-.012, s0-w, s0+.012); f(frame, a+.012, b-.012, s1-.012, s1+w); f(frame, (a+b)/2-.02, (a+b)/2+.02, s0, s1, c-.02, c+.02); f(frame, a, b, (s0+s1)/2-.02, (s0+s1)/2+.02, c-.02, c+.02); f('rigit_pl_pane', a, b, s0, s1, c-.006, c+.006); s.c.append((a, b, s0, s1, t0, t1) if along == 'x' else (t0, t1, s0, s1, a, b))
    def gable(s, x0, x1, z0, z1, h, rise, roof, side, over=.45, along='z', lift=0.):
        """roof with its ridge along x or z, gables filled"""
        th = .14; W_ = P('white'); e = h-.10+lift; X0, X1, Z0, Z1 = x0-over, x1+over, z0-over, z1+over; yr = e+rise
        q = s.m.quad
        def tq(mat, *p):                                            # with the picture laid along the slope
            q(mat, *p); vs = s.m.sub[mat][0]; u = max(abs(p[0][i]-p[1][i]) for i in (0, 2)); v = math.dist(p[1], p[2]); vs[-4:] = [(a, n, t) for (a, n, _), t in zip(vs[-4:], ((0, v/2.4), (u/2.4, v/2.4), (u/2.4, 0), (0, 0)))]
        if along == 'z':
            m = (x0+x1)/2; tq(roof, (X1, e, Z1), (X1, e, Z0), (m, yr, Z0), (m, yr, Z1)); tq(roof, (X0, e, Z0), (X0, e, Z1), (m, yr, Z1), (m, yr, Z0)); q(W_, (X1, e-th, Z0), (X1, e-th, Z1), (m, yr-th, Z1), (m, yr-th, Z0)); q(W_, (X0, e-th, Z1), (X0, e-th, Z0), (m, yr-th, Z0), (m, yr-th, Z1))
            q(W_, (X1, e-th, Z1), (X1, e-th, Z0), (X1, e, Z0), (X1, e, Z1)); q(W_, (X0, e-th, Z0), (X0, e-th, Z1), (X0, e, Z1), (X0, e, Z0))
            for z, k in ((Z1, 1), (Z0, -1)):
                for p in (((X0, e-th, z), (m, yr-th, z), (m, yr, z), (X0, e, z)), ((m, yr-th, z), (X1, e-th, z), (X1, e, z), (m, yr, z))): q(W_, *(p if k > 0 else p[::-1]))
            for z, k in ((z1, 1), (z0, -1)): p = ((x0, h-.05+lift, z), (x1, h-.05+lift, z), (m, yr-th-.02, z)); q(side, *p); q(side, *p[::-1])
        else:
            m = (z0+z1)/2; tq(roof, (X0, e, Z1), (X1, e, Z1), (X1, yr, m), (X0, yr, m)); tq(roof, (X1, e, Z0), (X0, e, Z0), (X0, yr, m), (X1, yr, m)); q(W_, (X1, e-th, Z1), (X0, e-th, Z1), (X0, yr-th, m), (X1, yr-th, m)); q(W_, (X0, e-th, Z0), (X1, e-th, Z0), (X1, yr-th, m), (X0, yr-th, m))
            q(W_, (X0, e-th, Z1), (X1, e-th, Z1), (X1, e, Z1), (X0, e, Z1)); q(W_, (X1, e-th, Z0), (X0, e-th, Z0), (X0, e, Z0), (X1, e, Z0))
            for x, k in ((X1, 1), (X0, -1)):
                for p in (((x, e-th, Z1), (x, yr-th, m), (x, yr, m), (x, e, Z1)), ((x, yr-th, m), (x, e-th, Z0), (x, e, Z0), (x, yr, m))): q(W_, *(p if k < 0 else p[::-1]))
            for x, k in ((x1, 1), (x0, -1)): p = ((x, h-.05+lift, z1), (x, h-.05+lift, z0), (x, yr-th-.02, m)); q(side, *p); q(side, *p[::-1])
    def write(s, out, name): s.m.write(os.path.join(out, name+'.mesh')); odef(os.path.join(out, name+'.odef'), name+'.mesh', s.c)

# ---------------------------------------------------------------- furniture; (x, z) of a corner, facing says where its front looks
def bed(p, x, z, along='x', quilt='quilt'):
    """2.1 x 1.6 m, the head at the low end"""
    f = (lambda mat, a0, a1, y0, y1, b0, b1, hit=False: (p.sol if hit else p.box)(mat, *((x+a0, x+a1, y0, y1, z+b0, z+b1) if along == 'x' else (x+b0, x+b1, y0, y1, z+a0, z+a1))))
    f(HI('oak'), .05, 2.10, .02, .30, 0, 1.6, True); f(HI('sheet'), .08, 2.07, .30, .52, .03, 1.57, True); f(HI(quilt), .72, 2.09, .50, .545, .01, 1.59); f(HI(quilt), 2.07, 2.10, .28, .54, .01, 1.59); f(HI('oak'), 0, .07, .02, 1.05, -.05, 1.65, True); [f(HI('white'), .14, .50, .52, .62, a, a+.62) for a in (.12, .88)]
def cupboard(p, x0, x1, z0, z1, h, front, doors=2, mat='oak', leaf='door'):
    """a wardrobe or a cabinet; front: 'x+', 'x-', 'z+', 'z-'"""
    p.sol(HI(mat), x0, x1, .02, h, z0, z1); a0, a1 = (z0, z1) if front[0] == 'x' else (x0, x1); w = (a1-a0)/doors; s = 1 if front[1] == '+' else -1; e = (x1 if s > 0 else x0) if front[0] == 'x' else (z1 if s > 0 else z0)
    for i in range(doors):
        for m_, b0, b1, y0, y1, t in ((leaf, a0+i*w+.03, a0+(i+1)*w-.03, .10, h-.06, .02), ('steel', a0+(i+1)*w-.09 if i % 2 == 0 else a0+i*w+.07, a0+(i+1)*w-.07 if i % 2 == 0 else a0+i*w+.09, h*.47, h*.47+.15, .04)): q = sorted((e, e+s*t)); p.box(HI(m_), *((q[0], q[1], y0, y1, b0, b1) if front[0] == 'x' else (b0, b1, y0, y1, q[0], q[1])))
LAMPS = []                                                          # of the kind being built, in the order they matter
def lamp(p, x, z, h, mat='rigit_hi_lamp'): LAMPS.append((x, h-.45, z)); p.box(HI('white'), x-.24, x+.24, h-.05, h, z-.24, z+.24); p.m.box(mat, x-.21, x+.21, h-.09, h-.05, z-.21, z+.21)
def solid(out, name, box):
    """a box you can't walk through, without a picture"""
    open(os.path.join(out, name+'.odef'), 'w').write('none\n1, 1, 1\nstandard\nbeginbox\nboxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f\nstdfriction concrete\nendbox\nend\n' % box)
def rollup(w, h, mat, name, out, panes=True):
    """a door in panels that runs up on rails and back under the ceiling (rigit_homes.as moves them); each hangs from its lower edge"""
    n = max(4, round(h/.55)); p = h/n
    for tag in ('', '_w'):
        d = Part(); d.box(mat, -.025, .025, .012, p-.012, -w/2, w/2); d.box(P('dark'), -.012, .014, p-.014, p+.014, -w/2, w/2); d.box(mat, .025, .034, p*.18, p*.82, -w/2+.12, w/2-.12) if not (tag and panes) else None
        if tag and panes: k = max(3, round(w/.8)); [(d.box(HI('white'), .025, .033, p*.2, p*.8, -w/2+(i+.13)*w/k, -w/2+(i+.87)*w/k), d.box(P('dark'), .033, .036, p*.28, p*.72, -w/2+(i+.18)*w/k, -w/2+(i+.82)*w/k)) for i in range(k)]
        d.m.write(os.path.join(out, f'rigit_panel_{name}{tag}.mesh'))
    solid(out, f'rigit_roll_{name}', (-.05, .05, 0, h, -w/2, w/2)); return n
def leaf(out):
    """house doors, hinge at the origin, 1 m wide towards +z"""
    for col in ('blue', 'green', 'red'):
        d = Part(); d.box(P(col), .005, .03, .02, 2.10, .005, .995); d.box(HI('door'), -.03, .005, .02, 2.10, .005, .995); [d.box(P('yellow'), a, b, 1.0, 1.06, .88, .94) for a, b in ((.03, .09), (-.09, -.03))]; [d.box(P('white'), .03, .036, y, y+.66, .16, .84) for y in (.25, 1.18)]; d.m.write(os.path.join(out, f'rigit_door_{col}.mesh'))
    solid(out, 'rigit_door_shut', (-.05, .05, 0, 2.10, 0, 1.)); solid(out, 'rigit_door_open', (-1.0, 0, 0, 2.10, -.05, .05))

def dwelling(out, kind, hz0, gz1, door_w, siding, roof, trim, storey2, price):
    """hz0 .. 2.4 the rooms, 2.4 .. gz1 the garage"""
    X0, Z0, ZM, Z1, H = -8.4, hz0, 2.4, gz1, 2.65; s, k, i = Part(), Part(), Part(); S = HX(siding); D = 11.5; mid = (ZM+T+Z1)/2; far_ = Z0-T
    front = [(Z0+1.1, Z0+2.7, .85, 2.05), (-.90, .10, 0, 2.12)]+([(Z0+3.6, Z0+5.2, .85, 2.05)] if hz0 < -8 else []); back = [(Z0+1.5, Z0+2.9, .95, 2.05), (.75, 1.75, 1.15, 2.05)]; side = [(-6.9, -5.5, .95, 2.05), (-3.0, -1.6, .85, 2.05)]; gside = [(-5.4, -4.2, 1.2, 2.0)]; gd = (mid-door_w/2, mid+door_w/2, 0, 2.55)
    s.sol(P('wall'), X0-T, 0, -.5, FLOOR-.004, Z0-T, Z1+T); s.box(P('wall'), X0-T-.02, T+.02, -.5, .22, Z0-T-.02, Z1+T+.02) if False else None
    [s.box(P('wall'), *b) for b in ((X0-T-.02, X0-T, -.5, .22, Z0-T, Z1+T), (X0-T, 0, -.5, .22, Z0-T-.02, Z0-T), (X0-T, 0, -.5, .22, Z1+T, Z1+T+.02))]
    s.wall('z', 0, T, Z0-T, Z1+T, front+[gd], S, H, tile=3.); s.wall('z', X0-T, X0, Z0-T, Z1+T, back, S, H, tile=3.); s.wall('x', Z0-T, Z0, X0, 0, side, S, H, tile=3.); s.wall('x', Z1, Z1+T, X0, 0, gside, S, H, tile=3.)
    [s.window('z', 0, T, o) for o in front if o[2] > .1]; [s.window('z', X0-T, X0, o) for o in back]; [s.window('x', Z0-T, Z0, o) for o in side]; [s.window('x', Z1, Z1+T, o) for o in gside]
    for a, b in ((-.97, -.90), (.10, .17)): s.box(P('white'), -.03, T+.03, 0, 2.19, a, b)
    s.box(P('white'), -.03, T+.03, 2.12, 2.19, -.90, .10)
    for a, b in ((gd[0]-.12, gd[0]), (gd[1], gd[1]+.12)): s.box(P('white'), T, T+.05, 0, 2.67, a, b)
    s.box(P('white'), T, T+.05, 2.55, 2.67, gd[0], gd[1])
    # steps and porch, driveway, path
    s.sol(P('floor'), T, 1.75, -.5, .015, -1.7, .9); [s.sol(P('white'), 1.55, 1.67, 0, 2.45, z, z+.12) for z in (-1.65, .75)]; s.box(P('white'), T, 1.85, 2.45, 2.55, -1.75, .95); s.m.quad(HX(roof), (1.95, 2.56, 1.05), (1.95, 2.56, -1.85), (T, 2.95, -1.85), (T, 2.95, 1.05)); s.m.quad(P('white'), (T, 2.94, 1.05), (T, 2.56, 1.05), (1.95, 2.55, 1.05)); s.m.quad(P('white'), (1.95, 2.55, -1.85), (T, 2.56, -1.85), (T, 2.94, -1.85))
    s.sol(P('asphalt'), 0, D+OUT, -.5, .015, gd[0]-.3, gd[1]+.3); s.sol(P('floor'), 1.75, D+OUT-.9, -.5, .012, -.95, .15)
    if storey2:
        zt = ZM+.35; up_ = [(Z0+1.3, Z0+2.7, H+.95, H+2.15), (Z0+4.6, Z0+6.0, H+.95, H+2.15), (Z0+8.2, Z0+9.6, H+.95, H+2.15)]; H2 = H+2.65
        for w_ in (('z', 0, T, Z0-T, zt, up_), ('z', X0-T, X0, Z0-T, zt, up_), ('x', Z0-T, Z0, X0, 0, [(-6.0, -4.6, H+.95, H+2.15)]), ('x', zt-T, zt, X0, 0, [])): s.wall(*w_[:5], w_[5], S, H2, H, 3.); [s.window(w_[0], w_[1], w_[2], o) for o in w_[5]]
        s.box(P('white'), X0-.05, .05, H-.02, H+.02, Z0-T-.02, zt); up2 = Part(); s.gable(X0-T, T, Z0-T, zt, H2, 2.3, HX(roof), S); s.gable(X0-T, T, zt-.6, Z1+T, H, 1.75, HX(roof), S); [s.box(HI('sheet'), x, x+.02, H+.9, H+2.2, Z0, zt-T) for x in (-.40, X0+.40)]; s.box(HI('sheet'), X0, 0, H+.9, H+2.2, Z0+.38, Z0+.40)
    else: s.gable(X0-T, T, Z0-T, Z1+T, H, 2.05, HX(roof), S)
    s.box(P('red'), -6.6, -5.9, H+.4, (H+2.65 if storey2 else H)+2.75, Z0+1.2, Z0+1.8)
    # ---- inside
    c = HI('cream'); e = .012; i.sol(HI('oak'), X0, 0, 0, FLOOR, Z0, ZM); i.box(HI('tile'), X0, -5.9, FLOOR, FLOOR+.004, -2.0, .2); i.box(HI('carpet'), X0, -4.36, FLOOR, FLOOR+.004, Z0, -2.0); i.sol('rigit_hi_ceil', X0, 0, H-.02, H+.05, Z0, ZM); i.sol(HI('white'), X0, 0, H-.02, H+.05, ZM+.12, Z1); i.sol(P('wall'), X0, 0, 0, FLOOR, ZM, Z1)
    for w_ in (('z', -e, 0, Z0, ZM, front), ('z', X0, X0+e, Z0, ZM, back), ('x', Z0, Z0+e, X0, 0, side)): i.wall(*w_, c, H, hit=False)
    gz = ZM+.12; i.wall('x', ZM, gz, X0, 0, [(-3.2, -2.2, 0, 2.1)], c, H); w_ = HI('white'); [i.wall(*q, w_, H, hit=False) for q in (('z', -e, 0, gz, Z1, [gd]), ('z', X0, X0+e, gz, Z1, []), ('x', Z1-e, Z1, X0, 0, gside))]
    i.wall('z', -4.36, -4.24, Z0, -2.0, [(-3.15, -2.20, 0, 2.1)], c, H); i.wall('x', -2.06, -1.94, X0, -4.24, [], c, H); i.wall('x', .14, .26, X0, -5.84, [], c, H); i.wall('z', -5.96, -5.84, -2.0, .2, [(-1.35, -.50, 0, 2.1)], c, H)
    for x, a, b in ((-4.30, -3.15, -2.20), (-5.90, -1.35, -.50)): [i.box(w_, x-.09, x+.09, 0, 2.17, q, q+.06) for q in (a-.05, b-.01)]; i.box(w_, x-.09, x+.09, 2.09, 2.17, a, b)
    [i.box(w_, q, q+.06, 0, 2.17, ZM-.03, gz+.03) for q in (-3.25, -2.21)]; i.box(w_, -3.2, -2.2, 2.09, 2.17, ZM-.03, gz+.03); i.box(HI('door'), -4.24, -3.32, .03, 2.08, -3.20, -3.16)
    bed(i, X0+.10, Z0+.35); i.sol(HI('oak'), X0+.05, X0+.50, .02, .50, Z0+2.15, Z0+2.60); i.box(HI('sheet'), X0+.16, X0+.40, .62, .86, Z0+2.26, Z0+2.50); i.box(HI('steel'), X0+.27, X0+.29, .50, .62, Z0+2.37, Z0+2.39)
    cupboard(i, -6.9, -4.95, -2.68, -2.08, 2.12, 'z-', 3); i.box(HI('white'), -5.0, -4.375, .02, .80, Z0+.05, Z0+1.3) if False else None
    # living room: sofa under the side window, television on the inner wall, table by the front
    lz = Z0; i.box(HI('rug'), -3.6, -1.0, FLOOR, FLOOR+.012, lz+.9, lz+3.2); so = [(-3.4, -1.2, .02, .44, lz+.10, lz+.96), (-3.4, -1.2, .44, .88, lz+.08, lz+.36), (-3.4, -3.18, .44, .62, lz+.10, lz+.96), (-1.42, -1.2, .44, .62, lz+.10, lz+.96)]; [i.sol(HI('sofa'), *b) for b in so]; i.sol(HI('oak'), -2.9, -1.7, .36, .41, lz+1.7, lz+2.3); [i.sol(HI('oak'), a, a+.05, .02, .36, b, b+.05) for a in (-2.87, -1.78) for b in (lz+1.73, lz+2.22)]; i.box(HI('book2'), -2.6, -2.3, .41, .44, lz+1.85, lz+2.1)
    i.sol(HI('oak'), -4.23, -3.80, .02, .50, lz+1.0, lz+2.6); i.box(HI('dark'), -4.10, -4.04, .56, 1.20, lz+1.15, lz+2.45); i.box(HI('mirror'), -4.04, -4.034, .59, 1.17, lz+1.18, lz+2.42)
    tz = -3.9 if hz0 < -8 else -2.0
    if hz0 < -8: i.sol(HI('oak'), -2.6, -1.2, .70, .75, -3.3, -2.3); [i.sol(HI('oak'), a, a+.06, .02, .70, b, b+.06) for a in (-2.56, -1.30) for b in (-3.26, -2.40)]; [i.sol(HI('door'), a, a+.42, .42, .46, b, b+.42) or [i.box(HI('door'), a+u, a+u+.04, .02, .42, b+v, b+v+.04) for u in (0, .38) for v in (0, .38)] or i.box(HI('door'), a, a+.42, .46, .95, q, q+.04) for a, b, q in ((-2.45, -3.85, -3.85), (-1.75, -3.85, -3.85), (-2.1, -2.15, -1.77))]
    # kitchen along the back and the garage wall
    i.sol(HI('white'), X0+e, X0+.60, .02, .88, .27, ZM); i.box(HI('counter'), X0+e, X0+.63, .88, .92, .27, ZM); [i.box(HI('cream'), X0+.60, X0+.612, .14, .84, b, b+.62) for b in (.32, 1.0, 1.68)]; i.box(HI('steel'), X0+.14, X0+.52, .905, .925, .95, 1.5); i.sol(HI('white'), X0+.63, -6.0, .02, .88, ZM-.60, ZM-e); i.box(HI('counter'), X0+.63, -6.0, .88, .92, ZM-.63, ZM-e); i.box(HI('dark'), -7.35, -6.75, .14, .84, ZM-.615, ZM-.60); [i.box(HI('steel'), a-.08, a+.08, .92, .927, b-.08, b+.08) for a in (-7.2, -6.9) for b in (ZM-.45, ZM-.18)]
    i.sol(HI('white'), -5.95, -5.25, .02, 1.78, ZM-.70, ZM-.02); i.box(HI('steel'), -5.88, -5.86, .75, 1.10, ZM-.74, ZM-.70); i.box(HI('dark'), -5.95, -5.25, 1.18, 1.195, ZM-.705, ZM-.695); i.box(w_, X0+.63, -6.0, 1.45, 2.15, ZM-.34, ZM-e)
    # bathroom
    i.sol(w_, X0+.05, X0+1.75, .02, .55, -1.92, -1.18); i.box(HI('mirror'), X0+.12, X0+1.68, .52, .56, -1.85, -1.25); i.sol(w_, X0+.03, X0+.70, .02, .40, -.60, -.22); i.sol(w_, X0+.03, X0+.22, .40, .80, -.62, -.20); i.sol(w_, -6.70, -6.20, .72, .84, -.12, .13); i.box(HI('mirror'), -6.75, -6.15, 1.15, 1.85, .125, .13)
    # garage: shelf, cabinet, bench
    cupboard(i, X0+.05, X0+.60, gz+.15, gz+1.45, 1.95, 'x+', 2, 'steel', 'counter'); [i.sol(HI('steel'), X0+.02, X0+.62, y, y+.04, gz+1.7, Z1-.10) for y in (.30, .95, 1.60)]; [i.sol(HI('dark'), X0+.02+a, X0+.07+a, 0, 1.9, b, b+.05) for a in (0, .55) for b in (gz+1.7, Z1-.15)]
    # light, switch, blinds while it is nobody's
    for x, z in ((-2.2, lz+2.2), (-6.4, Z0+1.6), (-6.6, 1.3), (-7.1, -.9), (-2.2, .4)): lamp(i, x, z, H-.02)
    for x in (-6.4, -3.6): i.m.box('rigit_hi_lamp', x-.6, x+.6, H-.10, H-.03, mid-.08, mid+.08)
    LAMPS.insert(2, (-5., H-.5, mid))
    i.box(HI('steel'), -.03, -e, 1.15, 1.32, .30, .42); i.box(w_, -.05, -.03, 1.20, 1.27, .34, .38)
    bl = HI('sheet'); [k.box(bl, -.05, -.035, o[2]-.1, o[3]+.1, o[0]-.1, o[1]+.1) for o in front if o[2] > .1]; [k.box(bl, X0+.035, X0+.05, o[2]-.1, o[3]+.1, o[0]-.1, o[1]+.1) for o in back]; [k.box(bl, o[0]-.1, o[1]+.1, o[2]-.1, o[3]+.1, Z0+.035, Z0+.05) for o in side]; [k.box(bl, o[0]-.1, o[1]+.1, o[2]-.1, o[3]+.1, Z1-.05, Z1-.035) for o in gside]
    sale(k, 4.6, -2.6); [q.write(out, f'rigit_home_{kind}'+t) for q, t in ((s, ''), (k, '_shut'), (i, '_in'))]
    HOMES[kind] = dict(price=price, back=17.5, door=(.10, -.90), roll=[(.08, mid)], rollw=door_w, rollh=2.55, sign=(4.6, -2.6), bed=(X0+1.15, Z0+2.35), bedhead=(X0+.35, Z0+1.15), ward=(-5.95, -3.55), wardlook=(-5.95, -2.4), store=(X0+1.35, gz+.8), storelook=(X0+.3, gz+.8), light=(-.35, .36), box=(X0-T, T, Z0-T, Z1+T), size=(max(D, 8), max(-Z0, Z1)+2), drives=[(gd[0]-.3, gd[1]+.3)])
    HOMES[kind]['panels'] = rollup(door_w, 2.55, P('white'), kind, out)
def sale(k, x, z): k.sol(P('white'), x-.05, x+.05, -.3, 1.75, z-.05, z+.05); k.box('rigit_sign_sale', x+.05, x+.08, .95, 1.60, z-.95, z+.95); k.box(P('white'), x-.02, x+.05, .90, 1.65, z-1.0, z+1.0); k.box('rigit_sign_sale', x-.06, x-.02, .95, 1.60, z-.95, z+.95)

def shed(out, kind, x0, x1, z0, z1, H, rolls, siding, roof, price, racks, frame_door=None, D=13., rise=1.2, side_roll=False):
    """a hall with doors that go up. rolls = [(middle, width, height)] in the front wall (side_roll: in the wall at z1)"""
    s, k, i = Part(), Part(), Part(); S = HX(siding); gd = [(c-w/2, c+w/2, 0, h) for c, w, h in rolls]; gi = 'corr_d'
    s.sol(P('wall'), x0-T, x1, -.5, FLOOR, z0-T, z1+T)
    front = [] if side_roll else gd; hole = [frame_door] if frame_door else []
    if not frame_door: s.wall('z', x1, x1+T, z0-T, z1+T, front, S, H, tile=2.4)
    s.wall('z', x0-T, x0, z0-T, z1+T, [], S, H, tile=2.4); s.wall('x', z0-T, z0, x0, x1, [], S, H, tile=2.4); s.wall('x', z1, z1+T, x0, x1, gd if side_roll else [], S, H, tile=2.4)
    if frame_door: [s.wall('z', x1-T, x1, a, b, [], S, H, y, tile=2.4) for a, b, y in ((z0-T, -6.98, 0.), (6.98, z1+T, 0.), (-6.98, 6.98, 4.72))]
    if frame_door: s.box(HX(roof), x0-T-.3, x1, H, H+.18, z0-T-.3, z1+T+.3, tile=2.4); s.c.append((x0-T, x1, H, H+.18, z0-T, z1+T))
    else: s.gable(x0-T, x1+T, z0-T, z1+T, H, rise, HX(roof), S, .3, 'x')
    for a, b, _, h in gd:
        for q0, q1, y0, y1 in ((a-.15, a, 0, h+.15), (b, b+.15, 0, h+.15), (a, b, h, h+.15)): s.box(P('yellow' if len(gd) > 1 or side_roll else 'white'), *((q0, q1, y0, y1, z1+T, z1+T+.05) if side_roll else (x1+T, x1+T+.05, y0, y1, q0, q1)))
        s.sol(P('asphalt'), *((a-1.2, 24.0, -.5, .014, z1+T, z1+5.6) if side_roll else (x1, D+OUT, -.5, .015, a-.5, b+.5)))
    lh = H-.35 if not frame_door else H-.02
    LAMPS.extend((float(x0+(x1-x0)*f), lh-.5, float((z0+z1)/2)) for f in ((.5,) if x1-x0 < 12 else (.2, .5, .8)))
    for x in np.arange(x0+2.5, x1-1.5, 5.): i.m.box('rigit_hi_lamp', x-.09, x+.09, lh-.10, lh-.02, z0+1.2, z1-1.2); i.box(HI('white'), x-.14, x+.14, lh-.02, lh+.02, z0+1.0, z1-1.0)
    for x in np.arange(x0+.4, x1, 4.6): i.box(HI('steel'), x-.08, x+.08, H-.30, H-.06, z0, z1) if not frame_door else None
    for z, a, b in racks:                                            # shelves for parts, each board solid
        zz = (z0+.02, z0+1.12) if z < 0 else (z1-1.12, z1-.02)
        for y in (.30, 1.25, 2.20)[:3 if H > 3.5 else 2]: i.sol(HI('steel'), a, b, y, y+.05, *zz); i.box(HI('sofa'), a, b, y-.05, y+.05, *((zz[1], zz[1]+.02) if z < 0 else (zz[0]-.02, zz[0])))
        for x in np.linspace(a, b-.08, max(2, round((b-a)/3)+1)): [i.sol(HI('dark'), x, x+.08, 0, 2.7 if H > 3.5 else 1.7, q, q+.08) for q in (zz[0], zz[1]-.08)]
    bz = (z0+z1)/2; i.sol(HI('oak'), x0+.02, x0+.82, .86, .94, bz-1.6, bz+1.6); i.sol(HI('dark'), x0+.02, x0+.74, .02, .86, bz-1.5, bz+1.5); [i.box(HI(c), x0+.02, x0+.06, 1.45, 1.6+.1*(n % 3), bz-1.3+n*.5, bz-1.2+n*.5) for n, c in enumerate(('quilt', 'steel', 'sofa', 'steel', 'book3', 'steel'))]
    cz = bz+2.1 if z1-z0 > 8 else bz+1.75; cupboard(i, x0+.05, x0+.65, cz, cz+1.3, 2.0, 'x+', 2, 'steel', 'counter')
    ax = -2.35 if z1-z0 < 8 else -12.6 if frame_door else x0+1.4; compressor(i.m, i.c, lambda n: HI({'red': 'quilt', 'blue': 'book2', 'yellow': 'book3'}.get(n, n)), ax, z0+.02)
    lz = (gd[0][0]-.75) if not side_roll else z0+.6; lx = x1 if not frame_door else x1-.01
    i.box(HI('steel'), lx-.035, lx-.012, 1.15, 1.32, lz, lz+.12); i.box(HI('white'), lx-.055, lx-.03, 1.20, 1.27, lz+.04, lz+.08)
    if frame_door:                                                  # a boarded door in the garage, with a note
        a, b, _, h = frame_door; [k.box(P('wood'), x1-.02, x1+.31, y, y+.30, a-.05, b+.05) for y in np.arange(.02, h-.1, .33)]; k.box('rigit_sign_build', x1+.31, x1+.33, 1.15, 1.65, a-.0, b+.0); k.c.append((x1-.05, x1+.32, 0, h, a, b))
    else: sale(k, 3.2, (gd[-1][1]+1.6))
    [q.write(out, f'rigit_home_{kind}'+t) for q, t in ((s, ''), (k, '_shut'), (i, '_in'))]
    c, w, h = rolls[0]; HOMES[kind] = dict(price=price, back=D+5.5, door=None, roll=[(c, z1+.08) if side_roll else (x1+.08, c) for c, _, _ in rolls], rollw=w, rollh=h, air=(ax+.75, z0+1.2), sign=(x1+.6, (frame_door[0]+frame_door[1])/2) if frame_door else (3.2, gd[-1][1]+1.6), bed=None, ward=None, store=(x0+1.35, cz+.65), storelook=(x0+.3, cz+.65), light=(lx-.35, lz+.06), box=(x0-T, x1+T, z0-T, z1+T), size=(D, max(-z0, z1)+2), sideroll=side_roll, drives=[(a-.5, b+.5) for a, b, _, _ in gd])
    HOMES[kind]['panels'] = rollup(w, h, P('steel') if len(rolls) > 1 or side_roll else P('white'), kind, out, len(rolls) == 1 and not side_roll)

TITLE = dict(cottage='Cottage', house='House', garage='Garage', warehouse='Warehouse', annex='Warehouse behind the garage', supply='Corner Supply', outfit='Calder Outfitters', flats='Apartment', barn='Torque Barn', diner='Blue Heron Diner', mart='Gas station shop', sheriff="Sheriff's office")
def write_as(path):
    """what rigit_homes.as has to know, in each building's own frame"""
    K = list(HOMES); v = lambda q: 'vector3(%.2ff, 0, %.2ff)' % tuple(q) if q else 'vector3(0, 0, 0)'; L = ['// Written by rigit/tools/build_homes.py: the kinds of places you can buy, in their own frame: +x to the road, the front wall at x = 0. All zero: it has none.', '']
    L += ['const int '+', '.join(f'HK_{k.upper()} = {i}' for i, k in enumerate(K))+';', 'const array<string> HK_ID = {'+', '.join(f'"{k}"' for k in K)+'}, HK_NAME = {'+', '.join(f'"{TITLE[k]}"' for k in K)+'};', 'const array<int> HK_PRICE = {'+', '.join(str(HOMES[k]['price']) for k in K)+'}, HK_ROLLS = {'+', '.join(str(len(HOMES[k]['roll'])) for k in K)+'}, HK_PANELS = {'+', '.join(str(HOMES[k]['panels']) for k in K)+'}, HK_SIDE = {'+', '.join(str(int(HOMES[k].get('sideroll', False))) for k in K)+'}, HK_PUBLIC = {'+', '.join(str(HOMES[k].get('public', 0)) for k in K)+'}, HK_TURN = {'+', '.join(str(HOMES[k].get('turn', 0)) for k in K)+'};']
    L += ['const array<float> HK_ROLLW = {'+', '.join('%.2ff' % HOMES[k]['rollw'] for k in K)+'}, HK_ROLLH = {'+', '.join('%.2ff' % HOMES[k]['rollh'] for k in K)+'};']
    for f in ('door', 'sign', 'bed', 'bedhead', 'ward', 'wardlook', 'store', 'storelook', 'light', 'counter', 'till', 'paint', 'air', 'out'): L.append(f'const array<vector3> HK_{f.upper()} = {{'+', '.join(v(HOMES[k].get(f)) for k in K)+'};')
    L.append('// lamps, three for each'); L.append('const array<vector3> HK_LAMP = {'+', '.join('vector3(%.2ff, %.2ff, %.2ff)' % tuple(q) for k in K for q in (HOMES[k]['lamps']+[(0, 0, 0)]*3)[:3])+'};')
    L.append('const array<vector3> HK_ROLL1 = {'+', '.join(v(HOMES[k]['roll'][0] if HOMES[k]['roll'] else None) for k in K)+'}, HK_ROLL2 = {'+', '.join(v(HOMES[k]['roll'][-1] if HOMES[k]['roll'] else None) for k in K)+'};'); L.append('const array<float> '+', '.join('HK_%s = {' % n+', '.join('%.2ff' % HOMES[k]['box'][i] for k in K)+'}' for i, n in enumerate(('X0', 'X1', 'Z0', 'Z1')))+';')
    open(path, 'w').write('\n'.join(L)+'\n')

def shopfront(out, kind, z0, z1, x0, H, skin, sgn, D=11.5, desk=True, pad=True):
    """a shop anyone can walk into: glass on both sides of the door, a sign over it, a few parking places in front"""
    s, i = Part(), Part(); S = HX(skin); W_ = HI('white'); mid = (z0+z1)/2; do = (mid-.5, mid+.5, 0, 2.12); w = [(z0+.6, mid-1.1, .55, 2.45), (mid+1.1, z1-.6, .55, 2.45)]; e = .012
    s.sol(P('wall'), x0-T, T, -.5, FLOOR, z0-T, z1+T); s.wall('z', 0, T, z0-T, z1+T, w+[do], S, H, tile=2.4); s.wall('z', x0-T, x0, z0-T, z1+T, [], S, H, tile=2.4); s.wall('x', z0-T, z0, x0, 0, [], S, H, tile=2.4); s.wall('x', z1, z1+T, x0, 0, [], S, H, tile=2.4)
    for a, b, y0, y1 in w:                                            # big panes, thin bars
        n = max(2, round((b-a)/1.5)); s.c.append((0, T, y0, y1, a, b)); s.box('rigit_pl_pane', .09, .11, y0, y1, a, b); [s.box(P('dark'), .05, .15, y0, y1, a+(b-a)*k/n-.03, a+(b-a)*k/n+.03) for k in range(n+1)]; [s.box(P('dark'), .05, .16, y, y+.06, a, b) for y in (y0, y1-.06)]
    for a, b in ((do[0]-.07, do[0]), (do[1], do[1]+.07)): s.box(P('white'), -.03, T+.03, 0, 2.19, a, b)
    s.box(P('white'), -.03, T+.03, 2.12, 2.19, do[0], do[1]); s.box(P('roof'), x0-T, T, H, H+.12, z0-T, z1+T); s.c.append((x0-T, T, H, H+.12, z0-T, z1+T))
    for b in ((x0-T, T+.02, z0-T-.02, z0), (x0-T, T+.02, z1, z1+T+.02), (x0-T-.02, x0, z0, z1), (0, T+.02, z0, z1)): s.box(P('white'), b[0], b[1], H+.12, H+.55, b[2], b[3])
    s.box(P('dark'), T, T+.12, H-.62, H+.32, mid-3.1, mid+3.1); s.m.box(f'rigit_sign_{sgn}', T+.12, T+.16, H-.55, H+.25, mid-3.0, mid+3.0); col = {'supply': 'red', 'barn': 'yellow', 'mart': 'red', 'sheriff': 'green'}.get(sgn, 'blue')
    for a, b, _, y1 in w: s.m.quad(P(col), (T, y1+.35, b+.1), (T+1.1, y1+.02, b+.1), (T+1.1, y1+.02, a-.1), (T, y1+.35, a-.1)); s.m.quad(P('white'), (T, y1+.34, a-.1), (T+1.1, y1+.01, a-.1), (T+1.1, y1+.01, b+.1), (T, y1+.34, b+.1))
    if pad: s.sol(P('floor'), T, 1.7, -.5, .015, z0-T, z1+T); s.sol(P('asphalt'), 1.7, D+OUT, -.5, .010, z0-1.6, z1+1.6); [s.box(P('white'), 2.0, 6.8, .010, .014, z-.05, z+.05) for z in np.arange(z0-1.2, z1+1.3, 3.0)]; [s.sol(P('yellow'), 2.05, 2.25, 0, .14, z+.6, z+2.4) for z in np.arange(z0-1.2, z1-1.5, 3.0)]
    c = HI('cream'); i.sol(HI('tile'), x0, 0, FLOOR-.002, FLOOR+.002, z0, z1); i.box('rigit_hi_ceil', x0, 0, H-e, H, z0, z1); [i.wall(*q, c, H, hit=False) for q in (('z', -e, 0, z0, z1, w+[do]), ('z', x0, x0+e, z0, z1, []), ('x', z0, z0+e, x0, 0, []), ('x', z1-e, z1, x0, 0, []))]
    LAMPS.extend((x0*f, H-.5, mid+d) for f, d in ((.3, 2.), (.7, 0.), (.3, -2.5)))
    for x in (x0*.28, x0*.72): i.m.box('rigit_hi_lamp', x-.10, x+.10, H-.09, H-.03, z0+1.2, z1-1.2); i.box(W_, x-.15, x+.15, H-.03, H, z0+1., z1-1.)
    # counter with a till, at the right when you come in
    cx, cz = x0+1.9, z0+1.5; r = np.random.default_rng(len(kind)); C5 = ('quilt', 'sofa', 'book2', 'book3', 'plant', 'white', 'rug', 'book1')
    if desk: i.sol(HI('oak'), cx-.35, cx+.35, .02, .98, z0+.4, z0+3.4); i.box(HI('counter'), cx-.40, cx+.40, .98, 1.02, z0+.35, z0+3.45); i.box(HI('dark'), cx-.22, cx+.12, 1.02, 1.20, cz-.55, cz-.15); i.box(HI('mirror'), cx+.02, cx+.06, 1.20, 1.42, cz-.52, cz-.18); i.box(W_, cx-.1, cx+.2, 1.02, 1.06, cz+.4, cz+.7)
    HOMES[kind] = dict(price=0, back=D+5.5, door=(.10, do[0]), roll=[], rollw=0., rollh=H, sign=None, bed=None, ward=None, store=None, light=None, box=(x0-T, T, z0-T, z1+T), size=(D, max(-z0, z1)+2.4), panels=0, public=1, drives=[(z0-1.6, z1+1.6)], counter=(cx+1.0, cz), till=(cx, cz)); return s, i, r, C5, cx, cz
def supply(out):
    """tools, oil, tires and paint"""
    z0, z1, x0, H = -6.4, 6.4, -10., 3.5; s, i, r, C5, cx, cz = shopfront(out, 'supply', z0, z1, x0, H, 'brick_t', 'supply')
    for z in (.2, 2.6):                                             # two rows of shelves with things on both sides
        i.sol(HI('steel'), -8.2, -2.2, .02, 1.45, z-.05, z+.05); i.sol(HI('steel'), -8.2, -2.2, .02, .16, z-.45, z+.45); [i.box(HI('steel'), -8.2, -2.2, y, y+.03, z-.42, z+.42) for y in (.58, 1.0)]
        for y, h in ((.16, .36), (.61, .33), (1.03, .34)):
            for sd in (-1, 1):
                x = -8.1
                while x < -2.5:
                    w = r.uniform(.12, .34); hh = h*r.uniform(.55, .95); n = int(r.integers(1, 4)); m = HI(C5[r.integers(len(C5))])
                    for _ in range(n):
                        if x+w > -2.25: break
                        i.box(m, x, x+w-.02, y, y+hh, *sorted((z+sd*.10, z+sd*.40))); x += w
                    x += .05
    for k in range(4): i.sol(HI('dark'), x0+.05, x0+.32, .25, 2.6, 5.9-k*.9-.32, 5.9-k*.9+.32) if False else None
    for z in (3.9, 4.7, 5.5):                                       # tires on the back wall
        for y in (.42, 1.22): i.m.sub.setdefault(HI('dark'), ([], [])); ring(i, x0+.30, y+.02, z, .36, .20, .24)
    i.sol(HI('steel'), x0+.02, x0+.60, .02, .05, 3.4, 6.0)
    for y in (.5, 1.1, 1.7): i.box(HI('steel'), -6.6, -2.4, y, y+.04, z1-.46, z1-.02); [i.box(HI(C5[(k*3+int(y*5)) % len(C5)]), -6.5+k*.21, -6.38+k*.21, y+.04, y+.30, z1-.34, z1-.20) for k in range(19)]
    i.c.append((-6.6, -2.4, 0, 1.75, z1-.46, z1)); i.sol(HI('white'), -2.0, -.35, .02, 2.05, z0+.03, z0+.75); [i.box(HI('mirror'), a, a+.72, .25, 1.92, z0+.75, z0+.765) for a in (-1.93, -1.14)]      # drinks
    HOMES['supply'].update(paint=(-4.5, z1-1.1)); [q.write(out, 'rigit_home_supply'+t) for q, t in ((s, ''), (i, '_in'))]
def ring(p, x, y, z, r1, r0, w, n=14):
    """a tire on its side against a wall, axle along x"""
    c = [(math.cos(a*2*math.pi/n), math.sin(a*2*math.pi/n)) for a in range(n+1)]; m = HI('dark')
    for a, b in zip(c, c[1:]):
        A, B, C_, D_ = [(y+r_*q[1], z+r_*q[0]) for r_, q in ((r1, a), (r1, b), (r0, b), (r0, a))]; p.m.quad(m, (x, *D_), (x, *C_), (x, *B), (x, *A)); p.m.quad(m, (x, *A), (x, *B), (x-w, *B), (x-w, *A)); p.m.quad(HI('counter'), (x, *C_), (x, *D_), (x-w, *D_), (x-w, *C_))
def outfit(out):
    """clothes"""
    z0, z1, x0, H = -5.4, 5.4, -9., 3.5; s, i, r, C5, cx, cz = shopfront(out, 'outfit', z0, z1, x0, H, 'brick', 'outfit')
    for z in (.4, 2.4):                                             # rails with shirts
        for x in (-6.6, -3.4):
            [i.box(HI('steel'), a-.02, a+.02, .02, 1.50, z-.02, z+.02) for a in (x-1.1, x+1.1)]; i.box(HI('steel'), x-1.1, x+1.1, 1.48, 1.52, z-.015, z+.015); i.c.append((x-1.1, x+1.1, 0, 1.5, z-.25, z+.25)); [i.box(HI('steel'), a-.03, a+.03, .02, .06, z-.28, z+.28) for a in (x-1.1, x+1.1)]
            for k in range(22): i.box(HI(C5[(k//3+int(x*2)) % len(C5)]), x-1.02+k*.093, x-.96+k*.093, .62+.10*(k % 2), 1.44, z-.22, z+.22)
    for y in (.45, .95, 1.45): i.sol(HI('oak'), -6.8, -2.0, y, y+.04, z1-.55, z1-.02); [i.box(HI(C5[(k+int(y*7)) % len(C5)]), -6.7+k*.48, -6.32+k*.48, y+.04, y+.14+.05*(k % 3), z1-.46, z1-.10) for k in range(10)]
    i.box(HI('white'), x0+.012, x0+.05, .25, 2.25, 1.3, 2.7); i.box(HI('mirror'), x0+.05, x0+.055, .32, 2.18, 1.37, 2.63); i.box(HI('rug'), x0+.2, x0+1.7, FLOOR, FLOOR+.012, 1.2, 2.8); i.sol(HI('sofa'), x0+.05, x0+.65, .02, .45, 3.4, 5.0); i.box(HI('sofa'), x0+.05, x0+.20, .45, .85, 3.4, 5.0)
    HOMES['outfit'].update(ward=(x0+1.1, 2.0), wardlook=(x0, 2.0)); [q.write(out, 'rigit_home_outfit'+t) for q, t in ((s, ''), (i, '_in'))]
def flats(out):
    """three floors of flats around a hallway; the one behind the first door is for sale"""
    X0, Z0, Z1, F, H = -11.6, -9., 9., 2.85, 2.65; s, k, i = Part(), Part(), Part(); S = HX('brick'); D = 9.; top = 3*F+.1; hz = 1.25; e = .012; W_ = HI('white'); c = HI('cream'); far_ = [-7.8, -4.6, 3.1, 6.3]
    wins = lambda y, z: (z, z+1.5, y+.85, y+2.15); en = (-.75, .75, 0, 2.35); front = [wins(f*F, z) for f in range(3) for z in far_]+[wins(f*F, -.75) for f in (1, 2)]; sd = [(-8.6, -7.2, f*F+.85, f*F+2.15) for f in range(3)]+[(-4.2, -2.8, f*F+.85, f*F+2.15) for f in range(3)]
    s.sol(P('wall'), X0-T, T, -.5, FLOOR, Z0-T, Z1+T)
    def tall(along, t0, t1, a0, a1, opens):                          # floor by floor, so windows can stand over each other
        for f in range(3): s.wall(along, t0, t1, a0, a1, [(o[0], o[1], o[2], o[3]) for o in opens if f*F <= o[2]+.01 < (f+1)*F], S, (f+1)*F+(.1 if f == 2 else 0), f*F, tile=2.4)
    tall('z', 0, T, Z0-T, Z1+T, front+[en]); tall('z', X0-T, X0, Z0-T, Z1+T, [(z, z+1.5, f*F+.85, f*F+2.15) for f in range(3) for z in (-6.2, 4.7)]); tall('x', Z0-T, Z0, X0, 0, sd); tall('x', Z1, Z1+T, X0, 0, sd)
    [s.window('z', 0, T, o, HI('white') if False else P('white')) for o in front]; [s.window('z', X0-T, X0, (z, z+1.5, f*F+.85, f*F+2.15)) for f in range(3) for z in (-6.2, 4.7)]; [s.window('x', *q, o) for q in ((Z0-T, Z0), (Z1, Z1+T)) for o in sd]
    s.box(P('roof'), X0-T, T, top, top+.12, Z0-T, Z1+T); [s.box(P('siding'), *b) for b in ((X0-T-.05, T+.08, top+.1, top+.7, Z0-T-.05, Z0), (X0-T-.05, T+.08, top+.1, top+.7, Z1, Z1+T+.05), (X0-T-.05, X0, top+.1, top+.7, Z0, Z1), (0, T+.08, top+.1, top+.7, Z0, Z1))]
    for f in (1, 2): s.box(P('siding'), T, T+.05, f*F-.12, f*F+.02, Z0-T, Z1+T)
    for a, b in ((en[0]-.12, en[0]), (en[1], en[1]+.12)): s.box(P('siding'), -.03, T+.10, 0, 2.5, a, b)
    s.box(P('siding'), T, 1.7, 2.55, 2.72, -1.9, 1.9); s.m.box('rigit_sign_flats', 1.70, 1.74, 2.40, 2.88, -1.9, 1.9); [s.box(P('dark'), 1.55, 1.62, 0, 2.55, z, z+.07) for z in (-1.85, 1.78)]; s.sol(P('floor'), T, D+OUT-.9, -.5, .012, -1.3, 1.3); [s.sol(P('dark'), 1.9, 2.3, 0, .45, z, z+1.4) for z in (-3.2, 1.8)]
    [s.box(HI('sheet'), *b) for f in range(1, 3) for z in far_+[-.75] for b in ((-.06, -.05, f*F+.7, f*F+2.3, z-.1, z+(.45 if (f+int(z)) % 2 else 1.6)),)]
    [s.box(HI('sheet'), -.06, -.05, .75, 2.25, z-.1, z+1.6) for z in far_ if z < 0]; [s.box(HI('sheet'), o[0]-.1, o[1]+.1, o[2]-.1, o[3]+.1, Z0+.05, Z0+.06) for o in sd]; s.box(HI('sheet'), X0+.05, X0+.06, .75, 2.25, -6.3, -4.6)      # the neighbours keep theirs shut
    # the hallway, for everyone
    s.box(HI('tile'), X0, 0, FLOOR, FLOOR+.004, -hz, hz); s.box('rigit_hi_ceil', X0, 0, H-.02, H, Z0, Z1); s.c.append((X0, 0, H-.02, H+.1, Z0, Z1)); d1 = (-3.3, -2.3, 0, 2.12); s.wall('x', hz, hz+.12, X0, 0, [d1], c, H); s.wall('x', -hz-.12, -hz, X0, 0, [], c, H); s.box(c, X0, X0+e, 0, H, -hz, hz)
    for x, z, o in ((-3.3, -hz, 1), (-7.6, -hz, 1), (-7.6, hz, -1)): s.box(HI('door'), x, x+1., .02, 2.10, *sorted((z, z+o*.04))); s.box(HI('steel'), x+.86, x+.92, 1.0, 1.06, *sorted((z+o*.04, z+o*.09))); [s.box(W_, a, a+.07, 0, 2.19, *sorted((z, z+o*.03))) for a in (x-.07, x+1.)]
    [s.box(W_, a, b, y0, y1, hz-.03, hz+.15) for a, b, y0, y1 in ((-3.37, -3.3, 0, 2.19), (-2.3, -2.23, 0, 2.19), (-3.3, -2.3, 2.12, 2.19))]; [s.box(HI('steel'), -1.75+n*.24, -1.54+n*.24, 1.05+m*.24, 1.26+m*.24, -hz, -hz+.10) for n in range(4) for m in range(3)]; s.sol(HI('plant'), X0+.2, X0+.55, .4, 1.3, -.95, -.6); s.sol(HI('white'), X0+.2, X0+.55, .02, .4, -.95, -.6)
    for x in (-2.4, -8.2): s.box(W_, x-.24, x+.24, H-.06, H-.02, -.24, .24); s.m.box('rigit_gi_lamp' if False else 'rigit_hi_lamp', x-.2, x+.2, H-.10, H-.06, -.2, .2)
    # the flat: one long room, bed at the back, bath in the corner
    f0 = hz+.12; i.sol(HI('oak'), X0, 0, FLOOR, FLOOR+.004, f0, Z1); [i.wall(*q, c, H, hit=False) for q in (('z', -e, 0, f0, Z1, [o for o in front if o[2] < 2 and o[0] > 0]), ('z', X0, X0+e, f0, Z1, [(4.7, 6.2, .85, 2.15)]), ('x', Z1-e, Z1, X0, 0, [o for o in sd if o[2] < 2]), ('x', f0, f0+e, X0, 0, [d1]))]
    i.wall('x', 3.70, 3.82, X0, -8.7, [], c, H); i.wall('z', -8.82, -8.70, f0, 3.82, [(2.3, 3.2, 0, 2.1)], c, H); i.box(HI('tile'), X0, -8.82, FLOOR+.004, FLOOR+.008, f0, 3.70); [i.box(W_, -8.85, -8.67, 0, 2.17, q, q+.06) for q in (2.25, 3.19)]; i.box(W_, -8.85, -8.67, 2.09, 2.17, 2.3, 3.2)
    i.sol(W_, X0+.03, X0+.73, .02, .40, 1.75, 2.13); i.sol(W_, X0+.03, X0+.22, .40, .80, 1.73, 2.15); i.sol(W_, X0+.03, X0+1.0, .02, .10, 2.7, 3.68); i.box(HI('mirror'), X0+1.0, X0+1.02, .10, 1.95, 2.7, 3.68); i.sol(W_, -9.6, -9.1, .72, .84, f0+.02, f0+.42); i.box(HI('mirror'), -9.65, -9.05, 1.15, 1.85, f0+e, f0+.02)
    bed(i, X0+.12, 6.75, 'x', 'sofa'); i.box(HI('carpet'), X0+.4, X0+3.4, FLOOR+.004, FLOOR+.014, 5.0, 8.6); i.sol(HI('oak'), X0+.05, X0+.50, .02, .50, 6.15, 6.60); cupboard(i, -8.3, -6.4, 1.42, 2.0, 2.1, 'z+', 3)
    so = [(-5.2, -3.1, .02, .44, 7.95, 8.80), (-5.2, -3.1, .44, .88, 8.55, 8.82), (-5.2, -4.98, .44, .62, 7.95, 8.80), (-3.32, -3.1, .44, .62, 7.95, 8.80)]; [i.sol(HI('quilt'), *b) for b in so]; i.sol(HI('oak'), -4.7, -3.6, .36, .41, 6.7, 7.2); [i.sol(HI('oak'), a, a+.05, .02, .36, b, b+.05) for a in (-4.67, -3.68) for b in (6.73, 7.12)]; i.sol(HI('oak'), -5.0, -3.4, .02, .5, 4.9, 5.25); i.box(HI('dark'), -4.9, -3.5, .56, 1.3, 5.04, 5.09); i.box(HI('mirror'), -4.87, -3.53, .59, 1.27, 5.09, 5.095)
    i.sol(W_, -.62, -e, .02, .88, 5.0, 8.4); i.box(HI('counter'), -.65, -e, .88, .92, 5.0, 8.4); [i.box(c, -.632, -.62, .14, .84, b, b+.62) for b in (5.05, 5.73, 7.1, 7.75)]; i.box(HI('steel'), -.52, -.14, .905, .925, 6.45, 6.95); i.sol(W_, -.72, -e, .02, 1.78, 4.25, 4.95); i.box(HI('oak'), -2.4, -1.5, .70, .75, 6.0, 6.9); [i.sol(HI('oak'), a, a+.06, .02, .70, b, b+.06) for a in (-2.36, -1.60) for b in (6.04, 6.80)]
    cupboard(i, -1.55, -.35, f0+.02, f0+.55, 1.9, 'z+', 2)
    for x, z in ((-2.6, 5.2), (-7.4, 5.2), (-10.1, 2.6)): lamp(i, x, z, H-.02)
    i.box(HI('steel'), -2.12, -2.0, 1.15, 1.32, f0+e, f0+.035); i.box(W_, -2.08, -2.04, 1.20, 1.27, f0+.035, f0+.055)
    [k.box(HI('sheet'), -.05, -.035, o[2]-.1, o[3]+.1, o[0]-.1, o[1]+.1) for o in front if o[2] < 2 and o[0] > 0]; [k.box(HI('sheet'), o[0]-.1, o[1]+.1, o[2]-.1, o[3]+.1, Z1-.05, Z1-.035) for o in sd if o[2] < 2]; k.box(HI('sheet'), X0+.035, X0+.05, .75, 2.25, 4.6, 6.3); k.box('rigit_sign_flat', -2.05, -1.35, 1.35, 1.85, hz-.02, hz-.005)
    [q.write(out, 'rigit_home_flats'+t) for q, t in ((s, ''), (k, '_shut'), (i, '_in'))]
    HOMES['flats'] = dict(price=4600, back=D+5.5, door=(-3.3, hz+.04), turn=90, roll=[], rollw=0., rollh=3*F, sign=(-1.7, .75), bed=(X0+1.2, 6.3), bedhead=(X0+.37, 7.55), ward=(-7.35, 2.95), wardlook=(-7.35, 1.7), store=(-.95, 2.75), storelook=(-.95, 1.6), light=(-2.06, 1.75), box=(X0-T, T, hz, Z1+T), size=(D, 11.4), panels=0)

def build(out):
    pictures(out); materials(out); leaf(out)
    LAMPS.clear(); dwelling(out, 'cottage', -6.6, 7.1, 3.1, 'lap_sage', 'shingle', 'white', False, 8500); HOMES['cottage']['lamps'] = LAMPS[:3]
    LAMPS.clear(); dwelling(out, 'house', -9.6, 9.6, 5.4, 'lap_blue', 'shingle_d', 'white', True, 19500); HOMES['house']['lamps'] = LAMPS[:3]
    LAMPS.clear(); shed(out, 'garage', -9.2, 0, -3.7, 3.7, 3.0, [(0, 3.4, 2.65)], 'lap_white', 'corr_d', 2800, [(1, -7.0, -2.5)]); HOMES['garage']['lamps'] = LAMPS[:3]
    LAMPS.clear(); shed(out, 'warehouse', -26., 0, -10., 10., 6.4, [(-4.6, 4.6, 4.6), (4.6, 4.6, 4.6)], 'corr', 'corr_d', 48000, [(-1, -23., -6.), (1, -23., -6.)], D=16., rise=1.9); HOMES['warehouse']['lamps'] = LAMPS[:3]
    LAMPS.clear(); shed(out, 'annex', -31., -9.3, -9.0, 9.0, 5.0, [(-19., 4.6, 4.3)], 'corr_r', 'corr_d', 60000, [(-1, -29., -13.)], frame_door=(-6.6, -5.65, 0, 2.15), side_roll=True); HOMES['annex']['lamps'] = LAMPS[:3]
    for f, n in ((supply, 'supply'), (outfit, 'outfit'), (flats, 'flats')): LAMPS.clear(); f(out); HOMES[n]['lamps'] = LAMPS[:3]
    build_shops.pictures(out)
    for n in ('barn', 'diner', 'mart', 'sheriff'): LAMPS.clear(); getattr(build_shops, n)(out, sys.modules[__name__]); HOMES[n]['lamps'] = LAMPS[:3]
    write_as(os.path.join(HERE, '..', 'scripts', 'rigit_home_kinds.as')); return HOMES
if __name__ == '__main__':
    import sys; [print(k, v) for k, v in build(sys.argv[1]).items()]
