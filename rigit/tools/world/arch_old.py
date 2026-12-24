"""The old quarter round the capitol of Westfield: limestone and copper, columns, mansard roofs, and the parks between them. Uses the kit of arch.py"""
import math, numpy as np
from arch import B, C, WINW, WIN, GLASSD, DOOR, CLOCK, SHOP
WINT = WINW                                              # a tall window
def slope(b, mat, x0, x1, y0, z0, z1, y1, i, t=4., detail=False):
    """The steep sides of a mansard roof: from the edge at y0 up to y1, i metres further in"""
    a, h = (x0, x1, z0, z1), (x0+i, x1-i, z0+i, z1-i); L = math.hypot(i, y1-y0)/t; w, d = (x1-x0)/t, (z1-z0)/t
    b.quad(mat, ((a[1], y0, a[2]), (a[0], y0, a[2]), (h[0], y1, h[2]), (h[1], y1, h[2])), ((0, 0), (w, 0), (w, -L), (0, -L)), detail)
    b.quad(mat, ((a[0], y0, a[3]), (a[1], y0, a[3]), (h[1], y1, h[3]), (h[0], y1, h[3])), ((0, 0), (w, 0), (w, -L), (0, -L)), detail)
    b.quad(mat, ((a[0], y0, a[2]), (a[0], y0, a[3]), (h[0], y1, h[3]), (h[0], y1, h[2])), ((0, 0), (d, 0), (d, -L), (0, -L)), detail)
    b.quad(mat, ((a[1], y0, a[3]), (a[1], y0, a[2]), (h[1], y1, h[2]), (h[1], y1, h[3])), ((0, 0), (d, 0), (d, -L), (0, -L)), detail)
def cornice(b, x0, x1, y, z0, z1, k=1.):
    """Three steps out, each a little further: what makes an old roof line"""
    for o, h0, h1 in ((.18, 0, .35), (.42, .35, .70), (.75, .70, 1.05)): b.box('trims', x0-o*k, x1+o*k, y+h0*k, y+h1*k, z0-o*k, z1+o*k, bottom=True, roof='trims')
def balusters(b, x0, x1, y, z, step=1.1, h=.95):
    """A stone railing along x"""
    b.box('trims', x0, x1, y, y+.16, z-.16, z+.16, detail=True); b.box('trims', x0, x1, y+h-.16, y+h, z-.18, z+.18, detail=True, bottom=True); n = max(1, int((x1-x0)/step))
    for k in range(n+1): q = x0+(x1-x0)*k/n; w = .20 if k % 5 == 0 else .09; b.box('trims', q-w, q+w, y+.1, y+h, z-w, z+w, detail=True)
def window(b, x, z, y, w=1.5, h=2.4, face='f', hood=None):
    """A tall window with a stone frame and, on the good floors, a little gable or a round over it"""
    b.pic(WINT, face, z, x, y, w, h); s = -1 if face == 'f' else 1; f = lambda a, c: (min(a, c), max(a, c))
    b.box('trims', x-w/2-.22, x+w/2+.22, y-.22, y-.02, *f(z, z+s*.26), detail=True, bottom=True)
    if hood: b.box('trims', x-w/2-.28, x+w/2+.28, y+h+.04, y+h+.24, *f(z, z+s*.34), detail=True, bottom=True)
    if hood == 'gable' and face == 'f': b.quad('trims', ((x+w/2+.28, y+h+.24, z-.34), (x-w/2-.28, y+h+.24, z-.34), (x, y+h+.78, z-.34), (x, y+h+.78, z-.34)), ((0, 0), (.5, 0), (.25, -.2), (.25, -.2)), True)
def column(b, x, z, y0, y1, r=.42):
    b.box('stoneb', x-r*1.45, x+r*1.45, y0, y0+r*.8, z-r*1.45, z+r*1.45, detail=True); b.prism('stoneb', x, z, y0+r*.8, y1-r*1.3, r, r*.84, 10, False); b.prism('trims', x, z, y1-r*1.3, y1-r*.6, r*.86, r*1.35, 10); b.box('trims', x-r*1.45, x+r*1.45, y1-r*.6, y1, z-r*1.45, z+r*1.45, detail=True, bottom=True)
def beaux(rng, w, d, signs=None):
    """A town palace of the 1890s: a heavy ground floor, tall floors above, half columns, a big cornice and a steep roof with dormers"""
    b = B(); n = int(rng.integers(3, 6)); wall = rng.choice(['stoneb', 'stoneb', 'brickd', 'brick']); roof = rng.choice(['copper', 'slate', 'slate', 'copper']); z0 = 1.5; z1 = z0+d-3.5; x0, x1 = -w/2+.7, w/2-.7; G = 5.0; F = 3.9; H = G+n*F; k = max(3, int(round((x1-x0)/3.6))); k += 1-k % 2; sw = (x1-x0)/k
    b.base(x0, x1, z0, z1, 'stoneb'); b.walls('stoneb', x0, x1, 0, G, z0, z1, 3., 3.); b.walls(wall, x0, x1, G, H, z0, z1, 4., 4.); b.box('trims', x0-.3, x1+.3, G-.1, G+.35, z0-.3, z1+.3, bottom=True, roof='trims'); b.solid(x0, x1, -1, H+1, z0, z1)
    for y in np.arange(.75, G-.3, .75): b.box('trims', x0-.05, x1+.05, y, y+.09, z0-.06, z0+.02, detail=True)                               # the joints of the big stones
    for i in range(k):
        x = x0+(i+.5)*sw
        if i == k//2: b.pic(GLASSD, 'f', z0, x, .05, 2.6, 3.4); b.box('trims', x-1.9, x+1.9, 3.7, 4.05, z0-1.1, z0, detail=True, bottom=True); [column(b, x+s*1.6, z0-.75, .05, 3.7, .24) for s in (-1, 1)]
        elif signs is not None and rng.random() < .45: b.pic(SHOP[rng.integers(4)], 'f', z0, x, .25, sw-.9, 2.9); b.sign(signs(), 'f', z0, x, 3.35, min(sw-.8, 3.0), .62)
        else: window(b, x, z0, .95, 1.6, 2.8, hood='flat')
        for q in range(n): window(b, x, z0, G+q*F+.95, 1.45, 2.5 if q < n-1 else 2.0, hood='gable' if q == 0 else 'flat' if q < n-1 else None); window(b, x, z1, G+q*F+.95, 1.3, 2.0, 'b')
        if i: b.box('trims', x0+i*sw-.24, x0+i*sw+.24, G+.35, H, z0-.26, z0+.02, detail=True)
    for s in (x0+.36, x1-.36): b.box('trims', s-.36, s+.36, G+.35, H, z0-.30, z0+.02)
    if n > 3: b.box('trims', x0-.2, x1+.2, H-F-.1, H-F+.14, z0-.34, z1+.2, detail=True, bottom=True)
    cornice(b, x0, x1, H, z0, z1); y = H+1.05
    if rng.random() < .72:                               # mansard with dormers
        R = 4.4; slope(b, roof, x0+.1, x1-.1, y, z0+.1, z1-.1, y+R, 1.7); b.top('roof', x0+1.8, x1-1.8, y+R, z0+1.8, z1-1.8); b.box('trims', x0+1.6, x1-1.6, y+R-.05, y+R+.22, z0+1.6, z1-1.6, faces='fbrl', detail=True)
        for i in range(k):
            x = x0+(i+.5)*sw; b.box('trims', x-.85, x+.85, y+.35, y+2.6, z0+.15, z0+1.7, detail=True); b.pic(WIN, 'f', z0+.15, x, y+.6, 1.15, 1.75); b.gable('trims', roof, x-.95, x+.95, y+2.6, z0+.05, z0+1.9, .7, 'z', .12)
        if w > 24 and rng.random() < .6:                 # and a round corner tower
            q = x0+2.4; b.prism(wall, q, z0+1.9, G, y+2.4, 2.9, 2.9, 12, False); b.prism('trims', q, z0+1.9, y+2.4, y+3., 3.3, 3.3, 12, False, cap=True); b.prism(roof, q, z0+1.9, y+3., y+7.4, 3.0, .5, 12, False); b.prism('metal', q, z0+1.9, y+7.2, y+10, .12, .03, 5)
            for q_ in range(n): b.pic(WINT, 'f', z0-1.02, q, G+q_*F+.95, 1.3, 2.4)
    else: b.top('roof', x0, x1, y-.35, z0, z1); balusters(b, x0-.4, x1+.4, y, z0-.4); balusters(b, x0-.4, x1+.4, y, z1+.4, 2.2); [b.prism('stoneb', s, z0-.3, y+.9, y+2.2, .34, .20, 8, cap=True) for s in (x0, x1)]
    for s in (-1, 1): q = s*w*.27; b.box('brick', q-.7, q+.7, y+1.5, y+7.2, z1-4.4, z1-3.2)
    return b, (w, d)
def statehouse(rng, w, d, cell, dome=False):
    """A building of the state: steps, a row of columns with a gable over it, wings, a stone railing round the roof"""
    b = B(); z0 = 15.; z1 = d-3.; x0, x1 = -w/2+3, w/2-3; P = min(24., w*.42); S = 1.8; H = S+11.6; F = 5.1; bw = (x1-x0-P)/2
    b.base(x0, x1, z0, z1, 'stoneb'); b.walls('stoneb', x0, x1, 0, H, z0, z1, 4., 4.); b.box('trims', x0-.25, x1+.25, S-.2, S+.12, z0-.25, z1+.25, bottom=True, roof='trims'); b.top('roof', x0, x1, H+.6, z0, z1); b.solid(x0, x1, -1, H+1.1, z0, z1); cornice(b, x0, x1, H, z0, z1, 1.1)
    balusters(b, x0-.5, -P/2, H+1.15, z0-.5); balusters(b, P/2, x1+.5, H+1.15, z0-.5); balusters(b, x0-.5, x1+.5, H+1.15, z1+.5, 2.4)
    for s in (-1, 1):
        k = max(2, int(bw/3.6))
        for i in range(k):
            x = s*(P/2+(i+.5)*bw/k); window(b, x, z0, S+.8, 1.7, 3.0, hood='gable'); window(b, x, z0, S+.8+F, 1.6, 2.7, hood='flat'); window(b, x, z1, S+.8, 1.6, 2.6, 'b'); window(b, x, z1, S+.8+F, 1.5, 2.4, 'b')
            q = s*(P/2+(i+1)*bw/k); b.box('trims', q-.30, q+.30, S+.1, H, z0-.28, z0+.02, detail=True)
        for i in range(4): z = z0+(i+.5)*(z1-z0)/4; b.pic(WINT, 'l' if s < 0 else 'r', x0 if s < 0 else x1, z, S+.8, 1.6, 2.8); b.pic(WINT, 'l' if s < 0 else 'r', x0 if s < 0 else x1, z, S+.8+F, 1.6, 2.6)
        b.prism('stoneb', s*(P/2+1.6), z0-7.6, 0, 1.5, 1.0, .9, 8, False, cap=True); statue(b, s*(P/2+1.6), z0-7.6, 1.5)
    # the portico
    D = 5.2; b.box('stoneb', -P/2, P/2, -.6, S, z0-D, z0, roof='walk'); b.solid(-P/2, P/2, -1, S, z0-D, z0); n = 6 if P < 20 else 8
    for i in range(6): y = S*(5-i)/6; b.box('stoneb', -P/2, P/2, -.6, y, z0-D-(i+1)*.42, z0-D-i*.42, roof='walk')
    b.tilt.append((-P/2, P/2, z0-D-2.6, z0-D, .02, S, .3))
    for i in range(n): column(b, -P/2+1.1+(P-2.2)*i/(n-1), z0-D+1.0, S, H-1.0, .56)
    b.box('trims', -P/2-.3, P/2+.3, H-1.0, H+.5, z0-D-.1, z0+.1, bottom=True); cornice(b, -P/2-.3, P/2+.3, H+.4, z0-D-.1, z0+.4, .8); b.gable('trims', 'copper', -P/2-.9, P/2+.9, H+1.2, z0-D-.6, z0+3, 3.6, 'z', .1); b.sign(cell, 'f', z0-D-.1, 0, H-.72, min(P*.8, 15.), .95); b.pic(GLASSD, 'f', z0, 0, S, 3.0, 3.8); [b.pic(GLASSD, 'f', z0, s*P*.27, S, 2.2, 3.2) for s in (-1, 1)]
    if dome:
        zc = (z0+z1)/2; b.prism('stoneb', 0, zc, H+.6, H+6, 6.6, 6.6, 16, False); [b.pic(WINT, 'f', zc-6.6*math.cos(a), 6.6*math.sin(a), H+2., 1.3, 2.4) for a in (0.,)]
        for a in np.arange(12)*math.pi/6: b.prism('trims', 7.0*math.cos(a), zc+7.0*math.sin(a), H+.6, H+5.6, .34, .30, 6)
        b.prism('trims', 0, zc, H+5.6, H+6.5, 7.6, 7.6, 16, False, cap=True); R = [(6.6, 0), (6.3, 1.9), (5.2, 4.0), (3.4, 5.6), (1.2, 6.4)]; [b.prism('copper', 0, zc, H+6.5+a[1], H+6.5+c[1], a[0], c[0], 16, False) for a, c in zip(R, R[1:])]; b.prism('stoneb', 0, zc, H+12.8, H+15.2, 1.1, 1.0, 8, False); b.prism('copper', 0, zc, H+15.2, H+17.4, 1.3, .06, 8, False)
    # the forecourt
    b.quad('walk', ((3.4, .05, -1), (-3.4, .05, -1), (-3.4, .05, z0-D-2.4), (3.4, .05, z0-D-2.4)), ((0, 0), (1.7, 0), (1.7, 2.6), (0, 2.6)))
    for s in (-1, 1):
        for x in np.arange(6.5, w/2-1.5, 6.8): b.tree(s*x, 3.2, 8.5, rng)
        b.box('leafA', s*w*.30-w*.17, s*w*.30+w*.17, -.2, .75, z0-3.4, z0-2.6, solid=True); fx = s*(P/2+4.6); b.prism('metal', fx, 5.2, -.4, 11.5, .09, .05, 6); b.quad('flag', ((fx, 9.4, 5.2), (fx+2.9, 9.4, 5.2), (fx+2.9, 11.2, 5.2), (fx, 11.2, 5.2)), ((0, 1), (1, 1), (1, 0), (0, 0)), True); b.quad('flag', ((fx+2.9, 9.4, 5.21), (fx, 9.4, 5.21), (fx, 11.2, 5.21), (fx+2.9, 11.2, 5.21)), ((1, 1), (0, 1), (0, 0), (1, 0)), True)
        b.lamps.append((s*5.2, 2.2))
    return b, (w, d)
def statue(b, x, z, y, s=1., horse=False):
    """Bronze gone green"""
    if horse:
        b.box('copper', x-.35*s, x+.35*s, y+1.0*s, y+1.75*s, z-1.0*s, z+1.0*s, bottom=True); [b.box('copper', x+a*.24*s-.09*s, x+a*.24*s+.09*s, y, y+1.05*s, z+c*.8*s-.1*s, z+c*.8*s+.1*s) for a in (-1, 1) for c in (-1, 1)]
        b.box('copper', x-.16*s, x+.16*s, y+1.5*s, y+2.5*s, z-1.35*s, z-.85*s); b.box('copper', x-.13*s, x+.13*s, y+2.2*s, y+2.55*s, z-1.85*s, z-1.0*s, bottom=True); y += 1.25*s
    b.prism('copper', x, z, y, y+1.0*s, .34*s, .26*s, 7, False); b.prism('copper', x, z, y+1.0*s, y+1.75*s, .30*s, .36*s, 7, False, cap=True); b.prism('copper', x, z, y+1.75*s, y+2.15*s, .15*s, .17*s, 6, False, cap=True); b.box('copper', x+.25*s, x+.95*s, y+1.45*s, y+1.62*s, z-.09*s, z+.09*s, bottom=True)
def fountain(b, x, z, R=5.4):
    """Three basins, one over the other"""
    b.prism('stoneb', x, z, -.4, .62, R, R, 20, False); b.prism('stoneb', x, z, .62, .621, R, R-.45, 20, False); n = 20; P = [(x+(R-.45)*math.cos(2*math.pi*k/n), .46, z+(R-.45)*math.sin(2*math.pi*k/n)) for k in range(n)]
    for i in range(1, n-1, 2): b.quad('pool', tuple([P[0], P[i], P[i+1], P[min(i+2, n-1)]][::-1]), ((0, 0), (1, 0), (1, 1), (0, 1)))
    for k in range(20): a, c = 2*math.pi*k/20, 2*math.pi*(k+1)/20; q = lambda t, r, y: (x+r*math.cos(t), y, z+r*math.sin(t)); b.quad('stoneb', (q(a, R-.45, .62), q(c, R-.45, .62), q(c, R-.45, .3), q(a, R-.45, .3)), ((0, 0), (1, 0), (1, .1), (0, .1)), True)
    h = .3
    for r, y in ((R*.42, 1.7), (R*.22, 3.0)): b.prism('stoneb', x, z, h, y, .5 if r > R*.3 else .3, .4 if r > R*.3 else .24, 8, False); b.prism('stoneb', x, z, y-.35, y, r*.45, r, 14, False); b.prism('pool', x, z, y-.02, y-.02+.001, r, r*.05, 14, False); h = y; b.prism('water', x, z, .46, y-.05, r*1.03+.25, r*1.0, 14)
    b.prism('water', x, z, 3.0, 4.6, .10, .30, 7); b.prism('water', x, z, 3.0, 4.6, .55, .28, 7); b.solid(x-R*.92, x+R*.92, -1, .62, z-R*.92, z+R*.92); b.solid(x-1, x+1, -1, 3, z-1, z+1)
def bed(b, x0, x1, z0, z1, rng):
    """Flowers behind a low hedge"""
    b.box('leafA', x0, x1, -.2, .42, z0, z1, detail=False); cols = ['flowR', 'flowY', 'flowW']; n = max(1, int((x1-x0)/1.1)); m = max(1, int((z1-z0)/1.1))
    for i in range(n):
        for j in range(m): q = x0+.35+(x1-x0-.7)*(i+.5)/n; r = z0+.35+(z1-z0-.7)*(j+.5)/m; b.box(cols[(i//2+j) % 3], q-.32, q+.32, .40, .62, r-.32, r+.32, detail=True)
def bench(b, x, z, along='x'):
    f = (lambda a, c, p, q: (x+a, x+c, z+p, z+q)) if along == 'x' else (lambda a, c, p, q: (x+p, x+q, z+a, z+c))
    for a, c, p, q, y0, y1, m in ((-.9, .9, -.22, .22, .40, .48, 'deck'), (-.9, .9, .20, .27, .48, .95, 'deck'), (-.8, -.7, -.2, .2, 0, .40, 'metal'), (.7, .8, -.2, .2, 0, .40, 'metal')): u = f(a, c, p, q); b.box(m, u[0], u[1], y0, y1, u[2], u[3], detail=True, bottom=True)
def mallpark(rng, w, d, k=0):
    """A quarter of the park at the capitol: rows of trees round a lawn, paths from corner to corner, and something in the middle. k: fountain, horseman, flowers, statue"""
    b = B(); m = min(w, d)/2; cz = d/2
    def path(p, q, wd):
        (x0, z0), (x1, z1) = p, q; L = math.hypot(x1-x0, z1-z0); nx, nz = -(z1-z0)/L*wd/2, (x1-x0)/L*wd/2; b.up('walk', [(x0+nx, .05, z0+nz), (x1+nx, .05, z1+nz), (x1-nx, .05, z1-nz), (x0-nx, .05, z0-nz)], False)
    path((-w/2, cz), (w/2, cz), 3.0); path((0, -1), (0, d), 3.0)
    for s in (-1, 1): path((-w/2+1, cz-s*(d/2-1)), (w/2-1, cz+s*(d/2-1)), 2.0)
    n = 18; P = [(9.5*math.cos(2*math.pi*i/n), .065, cz+9.5*math.sin(2*math.pi*i/n)) for i in range(n)]
    for i in range(1, n-1, 2): b.up('walk', [P[0], P[i], P[i+1], P[min(i+2, n-1)]], False)
    if k % 4 == 0: fountain(b, 0, cz)
    elif k % 4 == 1: b.box('stoneb', -1.3, 1.3, -.3, .5, cz-2.4, cz+2.4, solid=True); b.box('stoneb', -.9, .9, .5, 2.6, cz-1.9, cz+1.9, solid=True); b.box('trims', -1.1, 1.1, 2.6, 2.85, cz-2.1, cz+2.1, bottom=True); statue(b, 0, cz, 2.85, 1.35, True)
    elif k % 4 == 2: [bed(b, x-2., x+2., cz+z-2., cz+z+2., rng) for x in (-3.4, 3.4) for z in (-3.4, 3.4)]; b.prism('stoneb', 0, cz, -.3, 1.0, .5, .4, 8, False); b.prism('stoneb', 0, cz, 1.0, 1.5, .5, 1.1, 10, False, cap=True); b.prism('leafA', 0, cz, 1.5, 2.5, .9, .3, 8)
    else: b.prism('stoneb', 0, cz, -.3, .6, 2.0, 2.0, 12, False, cap=True); b.prism('stoneb', 0, cz, .6, 6.6, .75, .6, 12, False); b.prism('trims', 0, cz, 6.6, 7.2, .62, 1.05, 12, False, cap=True); statue(b, 0, cz, 7.2, 1.1); b.solid(-1.6, 1.6, -1, 3, cz-1.6, cz+1.6)
    for a in range(4):                                   # benches and lamps round the middle
        t = math.pi/4+a*math.pi/2+.35; bench(b, 10.6*math.cos(t), cz+10.6*math.sin(t), 'x' if a % 2 else 'z')
    b.lamps += [(9.8, cz+9.8*.7), (-9.8, cz-9.8*.7)]
    for x in np.arange(-w/2+3.2, w/2-2, 7.2):            # an avenue of trees all round
        for z in (2.8, d-2.8): (b.tree(x, z, float(rng.uniform(8.5, 10.5)), rng, 'leafB') if abs(x) > 2.6 else None)
    for z in np.arange(10.2, d-8, 7.2):
        for x in (-w/2+3.2, w/2-3.2): (b.tree(x, z, float(rng.uniform(8.5, 10.5)), rng, 'leafB') if abs(z-cz) > 2.6 else None)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for _ in range(2):
                x, z = sx*rng.uniform(.24, .36)*w, cz+sz*rng.uniform(.10, .36)*d
                if abs(abs(x)/(w/2)-abs(z-cz)/(d/2)) > .16: b.tree(float(x), float(z), float(rng.uniform(9, 13)), rng, 'leafP' if rng.random() < .4 else None)
            bed(b, sx*w*.33-1.6, sx*w*.33+1.6, cz+sz*3.1-.7, cz+sz*3.1+.7, rng)
    return b, (w, d)
def capitol(rng):
    """The capitol: two wings, a portico on either side, the dome; round it the gardens. x along the wings, z towards the avenues"""
    b = B(); b.base(-62, 62, -22, 22, 'stoneb', 4.); b.walls('stoneb', -62, 62, .3, 3.2, -22, 22, 3., 3.); b.walls('trimw', -62, 62, 3.2, 14.2, -22, 22, 4., 4.); b.box('trims', -62.3, 62.3, 3.0, 3.4, -22.3, 22.3, roof='trims', bottom=True); cornice(b, -62, 62, 14.2, -22, 22, 1.2); b.top('roof', -62, 62, 14.9, -22, 22); b.solid(-62, 62, -2, 15.4, -22, 22)
    b.walls('trimw', -20, 20, .3, 19.5, -28, 28, 4., 4.); b.base(-20, 20, -28, 28, 'stoneb', 4.); cornice(b, -20, 20, 19.5, -28, 28, 1.3); b.top('roof', -20, 20, 20.4, -28, 28); b.solid(-20, 20, -2, 21, -28, 28)
    for s in (-1, 1):
        f = 'f' if s < 0 else 'b'
        for x in np.arange(-59.4, 60, 4.4):
            if abs(x) < 21.5: continue
            window(b, x, s*22, .75, 1.5, 1.7, f); window(b, x, s*22, 4.3, 1.8, 3.4, f, 'gable'); window(b, x, s*22, 9.4, 1.7, 3.0, f, 'flat'); q = x+2.2; b.box('trims', q-.34, q+.34, 3.4, 14.2, min(s*22, s*22.36), max(s*22, s*22.36))
        for x in np.arange(-17.6, 18, 4.4): window(b, x, s*28, 2.6, 1.9, 4.2, f, 'flat'); window(b, x, s*28, 9.2, 1.9, 3.6, f, 'flat'); b.pic(WINT, f, s*28, x, 14.6, 1.6, 2.8)
        for a, c in ((-62.8, -20.9), (20.9, 62.8)): balusters(b, a, c, 15.5, s*22.9, 1.6, 1.15)
        # the ends of the wings: pavilions with a steep copper roof
        e = s*52.; b.box('trimw', e-9.5, e+9.5, .3, 16.4, -24.5, 24.5, solid=True, roof='roof'); b.base(e-9.5, e+9.5, -24.5, 24.5, 'stoneb', 4.); cornice(b, e-9.5, e+9.5, 16.4, -24.5, 24.5, 1.1); slope(b, 'copper', e-9.3, e+9.3, 17.5, -24.3, 24.3, 23.2, 4.2); b.top('copper', e-5.1, e+5.1, 23.2, -20.1, 20.1); balusters(b, e-5., e+5., 23.2, -20., 1.4, 1.); balusters(b, e-5., e+5., 23.2, 20., 1.4, 1.)
        for z_, f_ in ((-24.5, 'f'), (24.5, 'b')):
            for x in (e-5.6, e, e+5.6): window(b, x, z_, .75, 1.6, 1.8, f_); window(b, x, z_, 4.4, 2.0, 3.8, f_, 'gable'); window(b, x, z_, 10.0, 1.9, 3.6, f_, 'flat')
            for x in (e-8.4, e-2.8, e+2.8, e+8.4): b.box('trims', x-.4, x+.4, 3.4, 16.4, min(z_, z_*1.018), max(z_, z_*1.018))
        for z in np.arange(-19.6, 20, 5.6): b.pic(WINT, 'l' if s < 0 else 'r', e+s*9.5, z, 4.4, 2.0, 3.8); b.pic(WINT, 'l' if s < 0 else 'r', e+s*9.5, z, 10.0, 1.9, 3.4)
        # portico: eight columns in front, four behind, a gable, broad steps
        for k in range(8): column(b, -15.4+k*4.4, s*36.2, 3.0, 17.0, .86)
        for k in (0, 7): column(b, -15.4+k*4.4, s*31.8, 3.0, 17.0, .86)
        z = (min(s*28, s*37.6), max(s*28, s*37.6)); b.box('stoneb', -17.4, 17.4, -4, 3.0, *z, roof='walk'); b.solid(-17.4, 17.4, -4, 3.0, *z); b.box('trims', -17.4, 17.4, 17.0, 19.2, *z, bottom=True); cornice(b, -17.4, 17.4, 19.2, *z, 1.); b.gable('trimw', 'copper', -18.1, 18.1, 20.2, min(s*24, s*38.3), max(s*24, s*38.3), 6.2, 'z', .2); b.pic(GLASSD, f, s*28, 0, 3.0, 4.2, 5.4); [b.pic(GLASSD, f, s*28, q, 3.0, 3.0, 4.4) for q in (-7.4, 7.4)]
        for i in range(12): y = 3.0*(11-i)/12; a, c = s*(37.6+i*.5), s*(37.6+(i+1)*.5); b.box('stoneb', -15.4, 15.4, -1.5, y, min(a, c), max(a, c), roof='walk')
        b.tilt.append((-15.4, 15.4, 43.6, 37.6, .02, 3.0, .3) if s > 0 else (-15.4, 15.4, -43.6, -37.6, .02, 3.0, .3))
        for q in (-1, 1): z_ = (min(s*37.6, s*44.2), max(s*37.6, s*44.2)); b.box('stoneb', q*16.9-1.5, q*16.9+1.5, -2, 2.4, *z_, solid=True); statue(b, q*16.9, s*42.4, 2.4, 1.5, True)
    # drum, dome, lantern
    b.box('trims', -15.8, 15.8, 20.4, 23.4, -15.8, 15.8, roof='roof'); b.prism('stoneb', 0, 0, 23.4, 33.6, 12.4, 12.4, 32, False); b.prism('trims', 0, 0, 23.4, 24.4, 15.6, 15.6, 32, False, cap=True)
    for a in np.arange(24)*math.pi/12+math.pi/24: b.prism('trimw', 14.6*math.cos(a), 14.6*math.sin(a), 24.4, 32.4, .55, .46, 8, False)
    for a in np.arange(24)*math.pi/12: x, z = 12.46*math.cos(a), 12.46*math.sin(a); t = (-math.sin(a)*.62, math.cos(a)*.62); u0, v0, u1, v1 = WINT; P = ((x-t[0], 26., z-t[1]), (x+t[0], 26., z+t[1]), (x+t[0], 30.4, z+t[1]), (x-t[0], 30.4, z-t[1])); b.quad('parts', P[::-1] if False else (P[1], P[0], P[3], P[2]), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
    b.prism('trims', 0, 0, 32.4, 33.6, 15.4, 15.9, 32, False, cap=True); b.prism('stoneb', 0, 0, 33.6, 37.4, 12.8, 12.8, 32, False); b.prism('trims', 0, 0, 37.4, 38.2, 13.6, 13.6, 32, False, cap=True); R = [(12.6, 38.2), (12.3, 41.4), (11.3, 45.0), (9.5, 48.6), (7.0, 51.6), (4.3, 53.8), (2.7, 54.6)]
    for (r0, h0), (r1, h1) in zip(R, R[1:]):
        b.prism('copper', 0, 0, h0, h1, r0, r1, 32, False)
        for a in np.arange(16)*math.pi/8:                # ribs
            c0, s0 = math.cos(a), math.sin(a); w = .22; q = lambda r, y, o: (r*c0-o*s0, y, r*s0+o*c0); e = .16; b.quad('gold', (q(r0+e, h0, w), q(r0+e, h0, -w), q(r1+e, h1, -w), q(r1+e, h1, w)), ((0, 0), (.1, 0), (.1, 1), (0, 1)), True)
    b.prism('trims', 0, 0, 54.6, 55.2, 3.3, 3.3, 12, False, cap=True); [b.prism('trimw', 2.3*math.cos(a), 2.3*math.sin(a), 55.2, 59.2, .26, .24, 6, False) for a in np.arange(8)*math.pi/4]; b.prism('stoneb', 0, 0, 55.2, 59.2, 1.5, 1.5, 8, False); b.prism('trims', 0, 0, 59.2, 59.9, 2.8, 2.8, 12, False, cap=True); b.prism('gold', 0, 0, 59.9, 62.6, 2.4, .5, 12, False); b.prism('gold', 0, 0, 62.6, 67.4, .28, .05, 6, False); b.h = 67.
    # ---- the gardens, out to the circle
    for s in (-1, 1):
        b.up('walk', [(-5, .06, s*43.4), (5, .06, s*43.4), (5, .06, s*138), (-5, .06, s*138)], False); b.up('walk', [(s*62, .06, -2.4), (s*138, .06, -2.4), (s*138, .06, 2.4), (s*62, .06, 2.4)], False)
        for q in (-1, 1):                                # long pools beside the walk, with a hedge, flowers and benches
            x0, x1 = sorted((q*8.5, q*17.5)); z0, z1 = sorted((s*56., s*108.)); b.box('stoneb', x0-.6, x1+.6, -.5, .42, z0-.6, z1+.6, roof='stoneb'); b.solid(x0-.6, x1+.6, -1, .42, z0-.6, z1+.6); b.lot(x0, x1, z0, z1, 'pool', .43)
            for z in (s*68., s*82., s*96.): b.prism('water', (x0+x1)/2, z, .43, 2.4, .10, .55, 7); b.prism('water', (x0+x1)/2, z, .43, 2.2, .9, .5, 7)
            for z in (s*50., s*114.): bed(b, x0, x1, z-2., z+2., rng)
            for z in (s*62., s*76., s*90., s*104.): bench(b, q*6.0, z, 'z')
            h0, h1 = sorted((q*20.6, q*21.6)); b.box('leafA', h0, h1, -.3, 1.0, z0-3, z1+3, solid=True); b.lamps += [(q*5.6, s*58.), (q*5.6, s*86.), (q*5.6, s*112.)]
            for z in np.arange(52., 122., 8.): b.tree(q*25., s*z, float(rng.uniform(9, 11)), rng, 'leafB')
            for z in np.arange(56., 116., 8.): b.tree(q*33.5, s*z, float(rng.uniform(9, 11)), rng, 'leafB')
        fountain(b, 0, s*124., 5.6) if False else None
        bed(b, *sorted((s*70., s*76.)), 5., 13., rng); bed(b, *sorted((s*70., s*76.)), -13., -5., rng); [b.tree(s*x, z, float(rng.uniform(9, 12)), rng, 'leafB') for x in np.arange(82., 128., 8.) for z in (-6.5, 6.5)]
        b.prism('stoneb', s*96., 0, -.3, .7, 2.6, 2.6, 14, False, cap=True); b.prism('stoneb', s*96., 0, .7, 3.6, 1.2, 1.0, 10, False, cap=True); statue(b, s*96., 0, 3.6, 1.6); b.solid(s*96.-2, s*96.+2, -1, 3.6, -2, 2)
    for r, n in ((117., 52), (128., 60)):                # two rings of trees along the circle, open where the walks come in
        for k in range(n):
            a = 2*math.pi*(k+.5*(r > 120))/n; x, z = r*math.cos(a), r*math.sin(a)
            if min(abs(x), abs(z)) > 9 and not (abs(x) < 38 and abs(z) < 122): b.tree(x, z, float(rng.uniform(9, 12.5)), rng, 'leafB' if k % 3 else 'leafP')
    for k in range(26):                                  # and the lawns between: a few big old ones
        a = rng.uniform(0, 2*math.pi); r = rng.uniform(58, 106); x, z = r*math.cos(a), r*math.sin(a)
        if abs(x) > 40 and abs(z) > 32: b.tree(float(x), float(z), float(rng.uniform(12, 16)), rng, 'leafA')
    return b
