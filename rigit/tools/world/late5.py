"""Roads that came after the towns were built (0.4.6): exits, an express road, and the west end of 125. They go into the finished net without touching anything
else, so no home, lot or apartment moves. finish5.py calls lines() when the heights of the old net stand, and roads() when all its roads are made; merge() puts the
new ground into the ground the towns stand on.   Everything is given in metres on the map, heights without OFF"""
import numpy as np, math, json, pickle
from roadlib import hsample
import interchange
from interchange import grade_fit, radius
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; unit = lambda v: np.asarray(v, float)/(np.linalg.norm(v)+1e-12)
A = lambda *q: np.array(q, float)
def even(p, step): s = arclen(p); n = max(2, int(round(s[-1]/step))); t = np.linspace(0, s[-1], n+1); return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]
def bez3(a, ha, b, hb, k=.36, n=60): L = np.linalg.norm(b-a); u = np.linspace(0, 1, n)[:, None]; return (1-u)**3*a+3*(1-u)**2*u*(a+unit(ha)*L*k)+3*(1-u)*u*u*(b-unit(hb)*L*k)+u**3*b
def flow(P, step=12., rounds=60, h0=None, h1=None):
    """a flowing line near the points P: corners cut, ends kept (and their direction, if given)"""
    p = even(np.array(P, float), step); a, b = p[0].copy(), p[-1].copy()
    for _ in range(rounds):
        p[1:-1] = (p[:-2]+2*p[1:-1]+p[2:])/4
        if h0 is not None: p[1] = a+unit(h0)*step; p[2] = p[2]*.5+(a+unit(h0)*2*step)*.5
        if h1 is not None: p[-2] = b-unit(h1)*step; p[-3] = p[-3]*.5+(b-unit(h1)*2*step)*.5
    return even(p, step)
def near(r, p): d = np.linalg.norm(r['xz']-np.asarray(p, float), axis=1); return int(d.argmin())
def height_at(r, s): return float(np.interp(s, arclen(r['xz']), r['y']))
def crossing(a, b):
    """where two lines cross: the point, metres along a, metres along b"""
    from shapely.geometry import LineString
    x = LineString(a).intersection(LineString(b)); x = getattr(x, 'geoms', [x])[0]; p = np.array(x.coords[0]); return p, LineString(a).project(x), LineString(b).project(x)
def along(xz, s): q = arclen(xz); return np.array([np.interp(s, q, xz[:, 0]), np.interp(s, q, xz[:, 1])])
REPORT = []
def heights(name, xz, y0, y1, gmax, over=(), under=(), stiff=70., base=None):
    """a height line between two given ends near the ground. over: (metres, half length, at least), under: (metres, half length, at most)"""
    s = arclen(xz); g = hsample(xz) if base is None else base; t = g.copy(); w = np.full(len(s), .004); 
    for m, h, y in over: k = np.abs(s-m) < h; t[k] = y; w[k] = 30.
    for m, h, y in under: k = np.abs(s-m) < h; t[k] = np.minimum(t[k], y); w[k] = 30.
    y = grade_fit(s, t, w, gmax, stiff, [(0, y0), (len(s)-1, y1)]); G = np.abs(np.diff(y)/np.diff(s)).max(); print('  late: %-28s %5.0f m, steepest %4.1f%%, bend %4.0f m, fill %.0f, cut %.0f m' % (name, s[-1], 100*G, radius(xz[::2]).min() if len(xz) > 8 else 0, (y-g).max(), (g-y).max())); return y

# ------------------------------------------------------------------ the west end of 125: the tunnel bends inside the mountain and comes out facing the town
TOWN_END = A(5377.2, 19619.0)                             # the avenue of Cape Ironwood
def lines(LINE, ENDS, TERM):
    c, y, br, tu = (v.copy() for v in LINE['I-195']); h1 = unit((.50, .866)); R = 215.; T = TOWN_END-h1*62.; p_end = T-h1*120.           # T: from here on one road
    left = A(h1[1], -h1[0]); O = p_end-h1*14.+left*R; hin = unit((-.975, -.222)); lin = A(hin[1], -hin[0]); a0 = math.atan2(*(-lin)[::-1]); a1 = math.atan2(*(-left)[::-1])
    while a1 > a0: a1 -= 2*math.pi                         # to the left as you drive: against the clock on a map whose z runs down
    if a0-a1 > math.pi: raise SystemExit('the bend goes the long way round')
    arc = O+R*np.array([[math.cos(q), math.sin(q)] for q in np.linspace(a0, a1, 40)]); k = int(np.argmin(np.abs(c[:, 0]-8450.))); h0 = unit(c[k+1]-c[k-2]); join = bez3(c[k], h0, arc[0], hin, .33, 160)
    line = np.vstack([c[:k], even(np.vstack([join, arc[1:], p_end[None]]), 20.)]); s = arclen(line); g = hsample(line); y1 = float(hsample((p_end)[None])[0])+.6
    n0 = k-4; t = np.interp(s[n0:], [s[n0], s[-1]], [y[n0], y1]); w = np.full(len(t), .002); w[:4] = 60.; t[:4] = y[n0:k]; z = np.r_[y[:n0], grade_fit(s[n0:], t, w, .056, 120., [(len(t)-1, y1), (len(t)-3, y1+.8)])]
    deep = g-z > 9.; m = np.flatnonzero(~deep[k:]); last = k+int(m[m > 20][0])-1 if (m > 20).any() else len(line)-3; tun = np.r_[tu[:k], np.arange(k, len(line)) <= last]; LINE['I-195'] = (line, z, np.r_[br[:k], np.zeros(len(line)-k, bool)], tun)
    print('  late: 125 comes out at %.0f, %.0f, %.0f m before one road takes over; bend %.0f m, steepest %.1f%%; cover at least %.0f m' % (*line[last], np.linalg.norm(line[last]-T), radius(line[k-5:]).min(), 100*np.abs(np.diff(z)/np.diff(s))[n0:].max(), (g-z)[k:last-3].min()))
    j = next(i for i, (n, p, _) in enumerate(TERM) if n == 'I-195' and p[0] < 9000); ENDS[:] = [e for e in ENDS if e['term'] != j]; h = unit(p_end-line[-3]); nn = A(-h[1], h[0]); n1 = A(-h1[1], h1[0]); u = np.linspace(0, 1, 24)[:, None]
    for sg in (1, -1): e = line[-1]+nn*7*sg; ENDS.append(dict(name='I-195 end', cls='ramp', xz=(1-u)**3*e+3*(1-u)**2*u*(e+h*48)+3*(1-u)*u*u*(T+n1*1.9*sg-h1*48)+u**3*(T+n1*1.9*sg), y0=float(z[-1]), term=j, yT=y1-.4))
    lines.stub = (T, y1-.4)

# ------------------------------------------------------------------ exits
def ramps(LINE, hw, C, sides):
    """Ramps between an interstate and points on other roads. sides: (which side of the line -1/1, which way along it -1/1, the point, its height, how far off it leaves, how long the lane beside it is)"""
    line, yl, *_ = LINE[hw]; sl = arclen(line); tl = np.gradient(line, axis=0); tl /= np.linalg.norm(tl, axis=1)[:, None]; nl = np.stack([-tl[:, 1], tl[:, 0]], 1); i = int(np.argmin(np.linalg.norm(line-C, axis=1))); s0 = sl[i]+(C-line[i])@tl[i]; out = []
    def on(ds, off): s_ = np.clip(s0+ds, 0, sl[-1]); return np.array([np.interp(s_, sl, line[:, 0]+nl[:, 0]*off), np.interp(s_, sl, line[:, 1]+nl[:, 1]*off)])
    for sg, eps, pT, yT, far_, tap, *bend in sides:
        pT = np.asarray(pT, float); ctl = bend[0] if bend else (.32, 34); f = lambda t: t*t*(3-2*t); tp = np.array([on(eps*q, sg*(9.0+4.6*f(min(1., (far_+tap-q)/75.)))) for q in np.linspace(far_+tap, far_, 24)]); t = np.linspace(0, 1, 50)[:, None]; a, b = on(eps*far_, sg*13.6), on(eps*far_*ctl[0], sg*ctl[1])
        out.append(dict(name=hw.rstrip('N')+' exit ramp', cls='ramp', xz=even(np.vstack([tp, ((1-t)**2*a+2*(1-t)*t*b+t**2*pT)[1:]]), 8.), hw=hw, ds=eps, x=C, pT=pT, yT=float(yT), town='', zone=5))
        print('  late: ramp of %-6s to %.0f, %.0f: %.0f m, %.1f m to climb' % (hw, *pT, arclen(out[-1]['xz'])[-1], yT-np.interp(s0+eps*far_, sl, yl)))
    return out
def side(LINE, hw, C, p):
    """on which side of the line the point lies"""
    line = LINE[hw][0]; i = int(np.clip(np.argmin(np.linalg.norm(line-C, axis=1)), 2, len(line)-3)); t = unit(line[i+2]-line[i-2]); return 1 if (np.asarray(p)-C)@A(-t[1], t[0]) > 0 else -1
def way(LINE, hw, C, d):
    """which way along the line leads towards the direction d"""
    line = LINE[hw][0]; i = int(np.clip(np.argmin(np.linalg.norm(line-C, axis=1)), 2, len(line)-3)); return 1 if (line[i+2]-line[i-2])@np.asarray(d, float) > 0 else -1
def highway_y(LINE, hw, p): line, y, *_ = LINE[hw]; s = arclen(line); from_ = int(np.argmin(np.linalg.norm(line-p, axis=1))); return float(y[from_])

def roads(ROADS, LINE, RAMPS, EXITS, put):
    def add(name, cls, xz, y, zone=5, town='', over=None): g = hsample(xz); b = (y-g > 9.) if over is None else over | (y-g > 9.); put(name, cls, xz, y, b | np.r_[b[1:], False] | np.r_[False, b[:-1]], np.zeros(len(xz), bool), zone, town, np.isin(np.arange(len(xz)), (0, len(xz)-1))); return ROADS[-1]
    def split_in(r, p):
        """a crossing in an existing road at p: the point becomes one of its points"""
        s = arclen(r['xz']); i = near(r, p); i0 = max(0, i-1); best = None
        for a in range(i0, min(i0+2, len(s)-1)):
            v = r['xz'][a+1]-r['xz'][a]; q = np.clip((np.asarray(p)-r['xz'][a])@v/(v@v), 0, 1); x = r['xz'][a]+v*q; d = np.linalg.norm(x-p)
            if best is None or d < best[0]: best = (d, a, q, x)
        _, a, q, x = best; y = r['y'][a]*(1-q)+r['y'][a+1]*q
        if min(q, 1-q)*np.linalg.norm(r['xz'][a+1]-r['xz'][a]) < 3.: k = a+int(q > .5); x = r['xz'][k]; y = r['y'][k]; r['jn'][k] = True; return x.copy(), float(y)
        r['xz'] = np.insert(r['xz'], a+1, x, axis=0); r['y'] = np.insert(r['y'], a+1, y); r['bridge'] = np.insert(r['bridge'], a+1, r['bridge'][a]); r['tunnel'] = np.insert(r['tunnel'], a+1, r['tunnel'][a]); r['jn'] = np.insert(r['jn'], a+1, True); return x.copy(), float(y)
    find = lambda name, p: min((r for r in ROADS if r['name'] == name), key=lambda r: np.linalg.norm(r['xz']-np.asarray(p, float), axis=1).min())
    def diamond(hw, C, r, d1, town, far_=380, tap=230, gap=66., only=None, **own):
        """All four ramps between an interstate and a road that crosses it at C"""
        s = arclen(r['xz']); m = crossing(r['xz'], LINE[hw][0])[1]; sides = []
        for g in (-gap, gap):
            q = along(r['xz'], np.clip(m+g, 0, s[-1])); q, yq = split_in(r, q) if 12 < m+g < s[-1]-12 else (r['xz'][0 if m+g < 12 else -1].copy(), float(r['y'][0 if m+g < 12 else -1])); sg = side(LINE, hw, C, q)
            for eps in (-1, 1):
                f = float(np.clip(abs(yq-highway_y(LINE, hw, C+unit(d1)*eps*far_))/.052+70, far_, 560)); e = eps*way(LINE, hw, C, d1); sides.append((sg, e, q, yq, *own.get(('m' if eps < 0 else 'p')+('w' if sg < 0 else 'e'), (f, tap))))
        RAMPS.extend(ramps(LINE, hw, C, sides)); EXITS.append(dict(road=hw, x=float(C[0]), z=float(C[1]), town=town, connectors=[]))
    # --- 125 west: one road from where the two halves meet to the avenue
    T, yT = lines.stub; r = find('SR-19', (5300., 19550.)); xz = even(np.vstack([T, TOWN_END]), 12.); r.update(xz=xz, y=heights('125 to Cape Ironwood', xz, yT, float(r['y'][-1]), .09), bridge=np.zeros(len(xz), bool), tunnel=np.zeros(len(xz), bool), jn=np.isin(np.arange(len(xz)), (0, len(xz)-1)))
    # --- 125 at Elk Ridge: the country road east of the town goes over it already
    r = min((q for q in ROADS if q['name'] == 'Elk Ridge farm roads'), key=lambda q: np.linalg.norm(q['xz']-A(10430., 20190.), axis=1).min()); C, m, _ = crossing(r['xz'], LINE['I-195'][0]); print('  late: Elk Ridge road %.1f m over 125' % (height_at(r, m)-highway_y(LINE, 'I-195', C))); diamond('I-195', C, r, (1, 0), 'Elk Ridge')
    # --- 80 west of Fairhaven: the avenue at the edge of town goes on over it
    P0 = A(14969.1, 26688.5); av = [q for q in ROADS if q['name'] == 'Fairhaven avenue' and np.linalg.norm(q['xz'][0]-P0) < 3]; y0 = float(av[0]['y'][0]); h = unit(P0-min(av, key=lambda q: abs(q['xz'][-1, 0]-P0[0]))['xz'][6]); L80 = LINE['I-80'][0]; far_ = P0+h*600; C, m, _ = crossing(np.vstack([P0, far_]), L80); xz = even(np.vstack([P0, P0+h*(m+66.)]), 11.); s = arclen(xz); yh = highway_y(LINE, 'I-80', C)
    y = heights('Fairhaven avenue over 80', xz, y0, max(float(hsample(xz[-1:])[0]), yh+4.5), .075, over=[(m, 16., yh+7.7)]); r = add('Fairhaven avenue', 'arterial', xz, y, 3, 'Fairhaven', over=np.abs(s-m) < 24); diamond('I-80', C, r, (1, 0), 'Fairhaven')
    # --- 15 at 21, for Sunfield: the forest road becomes a county road and goes straight over; the northbound ramps lie on 21 itself
    fr = find('FR-18', (15700., 24330.)); c21 = find('CR-21', (16060., 24040.)); i = near(fr, (15640., 24365.)); keep = slice(i, None); E0, yE = split_in(c21, (16058., 24040.)); hE = A(-1., .0); a, b = fr['xz'][i], fr['xz'][i+2]; hW = unit(b-a); C = crossing(np.vstack([E0, E0+hE*200]), LINE['I-75'][0])[0]
    xz = np.vstack([even(np.vstack([E0, C+hE*62.]), 11.), even(bez3(C+hE*62., hE, a, hW, .38), 11.)[1:]]); s = arclen(xz); m = float(np.linalg.norm(C-E0)); yh = highway_y(LINE, 'I-75', C); y = heights('18 over 15', xz, yE, float(fr['y'][i]), .115, over=[(m, 15., yh+7.7)], stiff=45.)
    q = np.vstack([xz, fr['xz'][keep][1:]]); yy = np.r_[y, fr['y'][keep][1:]]; br = np.r_[np.abs(s-m) < 24, np.zeros(len(q)-len(xz), bool)] | (yy-hsample(q) > 9.); jn = np.r_[np.arange(len(xz)) == 0, fr['jn'][keep][1:]]; fr.update(name='CR-18', xz=q, y=yy, bridge=br | np.r_[br[1:], False] | np.r_[False, br[:-1]], tunnel=np.zeros(len(q), bool), jn=jn, width=7.6, carve_hw=7.6/2+fr['bwidth']+1.2)
    W0, yW = split_in(fr, along(fr['xz'], m+66.)); E1, y1 = split_in(fr, along(fr['xz'], m-58.)); north = way(LINE, 'I-75', C, (0, -1)); e, w = side(LINE, 'I-75', C, E1), side(LINE, 'I-75', C, W0)
    RAMPS.extend(ramps(LINE, 'I-75', C, [(w, north, W0, yW, 360, 110), (w, -north, W0, yW, 400, 190), (e, -north, E1, y1, 430, 170), (e, north, E1, y1, 360, 110)])); EXITS.append(dict(road='I-75', x=float(C[0]), z=float(C[1]), town='Sunfield', connectors=[]))
    # --- 21 at the mouth of the gorge. North half: onto the Gorge Express, and off it for Calder Falls
    r = find('SR-21', (20440., 17720.)); C, m, _ = crossing(r['xz'][:near(r, (20560., 17830.))], LINE['I-75N'][0]); print('  late: 21 and the Gorge Express at %.0f, %.0f: %.1f m apart' % (*C, highway_y(LINE, 'I-75N', C)-height_at(r, m))); north = way(LINE, 'I-75N', C, (.4, -1)); W0, yW = split_in(r, along(r['xz'], m-58.)); m = crossing(r['xz'][:near(r, (20560., 17830.))], LINE['I-75N'][0])[1]; E0, yE = split_in(r, along(r['xz'], m+58.))
    RAMPS.extend(ramps(LINE, 'I-75N', C, [(side(LINE, 'I-75N', C, W0), north, W0, yW, 470, 170, (.30, 36)), (side(LINE, 'I-75N', C, E0), north, E0, yE, 400, 170, (.36, 38))])); EXITS.append(dict(road='I-75N', x=float(C[0]), z=float(C[1]), town='Calder Falls', connectors=[]))
    # a short road from 21 over 125, with all four ramps
    P0, y0 = split_in(r, (20815., 17742.)); L5 = LINE['I-195'][0]; k = int(np.argmin(np.linalg.norm(L5-A(20900., 17995.), axis=1))); C = L5[k]; t = unit(L5[k+2]-L5[k-2]); n = A(-t[1], t[0]); n = n if n[1] > 0 else -n; j = near(r, P0); tr = unit(r['xz'][j+1]-r['xz'][j-1]); nr = A(-tr[1], tr[0]); nr = nr if nr@(C-P0) > 0 else -nr
    head = even(np.vstack([bez3(P0, nr, C-n*70., n, .36), C[None]-n*0]), 11.); xz = np.vstack([head, C+n*np.linspace(11, 66, 6)[:, None]]); s = arclen(xz); m = arclen(head)[-1]; yh = highway_y(LINE, 'I-195', C); y = heights('21 over 125', xz, y0, max(float(hsample(xz[-1:])[0]), yh+4.5), .085, over=[(m, 16., yh+7.7)]); q = add('SR-21', 'state', xz, y, over=np.abs(s-m) < 24); diamond('I-195', C, q, (1, 0), 'Calder Falls', mw=(330, 120), me=(330, 120), pw=(760, 120), pe=(700, 120))
    # --- the express road: from 21 and 125 along the foot of the hills, over 125 and 15, and onto 15 south
    P0, y0 = split_in(r, (20089., 18030.)); G15 = LINE['I-75'][0]; k = int(np.argmin(np.abs(G15[:, 1]-19660.)+(np.abs(G15[:, 0]-18400.) > 300)*1e4)); t = unit(G15[k+1]-G15[k-1]); t = t if t[1] > 0 else -t; wn = A(-t[1], t[0]); wn = wn if wn[0] < 0 else -wn      # wn: to the west of 15, where southbound runs
    way_ = [P0, (20040., 18047.), (19960., 18112.), (19860., 18172.), (19720., 18236.), (19580., 18290.), (19460., 18335.), (19350., 18395.), (19250., 18470.), (19140., 18565.), (19000., 18670.), (18870., 18775.), (18740., 18880.), (18600., 18985.), (18475., 19078.), (18400., 19150.), (18350., 19245.), (18330., 19350.), (18338., 19460.)]
    sg = arclen(G15); fw = 1. if (G15[k+1]-G15[k-1])@t > 0 else -1.; tg = np.gradient(G15, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; tg *= fw
    def beside(m, off): u = unit([np.interp(m, sg, tg[:, 0]), np.interp(m, sg, tg[:, 1])]); return along(G15, m)+unit(np.sign(wn@A(-u[1], u[0]))*A(-u[1], u[0]))*off
    f_ = lambda q: q*q*(3-2*q); tail = np.array([beside(sg[k]+fw*q, 13.6-4.6*f_(np.clip((q-190.)/75., 0, 1))) for q in np.arange(-90., 270., 10.)])
    way_ = np.array([np.asarray(q, float) for q in way_]+[tail[0]]); xz = np.vstack([flow(way_, 10., 150, h0=(-1., .05), h1=tail[1]-tail[0]), tail[1:]]); s = arclen(xz); p1, m1, _ = crossing(xz, LINE['I-195'][0]); p2, m2, _ = crossing(xz, G15); yh1, yh2 = highway_y(LINE, 'I-195', p1), highway_y(LINE, 'I-75', p2)
    from shapely.geometry import LineString, Point; G_ = LineString(G15); d = np.array([G_.distance(Point(q)) for q in xz]); on = (d < 14.2) & (np.arange(len(s)) > len(s)-len(tail)); base = hsample(xz); yon = np.interp([G_.project(Point(q)) for q in xz], sg, LINE['I-75'][1]); base[on] = yon[on]
    over = [(m1, 34., yh1+7.9), (m2, 34., yh2+7.9)]; g_ = base.copy(); w = np.full(len(s), .05); t_ = g_.copy()
    for m, h_, v in over: k_ = np.abs(s-m) < h_; t_[k_] = v; w[k_] = 30.
    w[on] = 40.; y = grade_fit(s, t_, w, .066, 38., [(0, y0), (len(s)-1, float(yon[-1]))]); print('  late: express road %.0f m, steepest %.1f%%, bend %.0f m, fill %.0f, cut %.0f m, over 125 by %.1f, over 15 by %.1f m, joins over %.0f m' % (s[-1], 100*np.abs(np.diff(y)/np.diff(s)).max(), radius(xz[::3]).min(), (y-base).max(), (base-y).max(), y[np.argmin(np.abs(s-m1))]-yh1, y[np.argmin(np.abs(s-m2))]-yh2, on.sum()*10))
    b = (np.abs(s-m1) < 46) | (np.abs(s-m2) < 46) | (y-hsample(xz) > 9.); put('I-75 express flyover', 'ramp', xz, y, b, np.zeros(len(xz), bool))

def heal(H, keep, natural, px):
    """Straight walls in the land, left where a leveled area used to stop: the ground on both sides is drawn together over 130 m. Roads, lots and houses (keep) stay as they are"""
    import cv2
    from scipy.sparse import coo_matrix, csr_matrix
    from scipy.sparse.linalg import spsolve
    dx, dz = np.abs(np.diff(natural, axis=1)), np.abs(np.diff(natural, axis=0)); a, b = np.zeros(H.shape, np.uint8), np.zeros(H.shape, np.uint8); a[:, 1:-2] = (dx[:, 1:-1] > 3.5) & (dx[:, :-2] < 1.2) & (dx[:, 2:] < 1.2); b[1:-2] = (dz[1:-1] > 3.5) & (dz[:-2] < 1.2) & (dz[2:] < 1.2)
    n, L, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(a | b, np.ones((5, 5), np.uint8))); out = 0
    for q in range(1, n):
        if max(st[q, 2], st[q, 3])*px < 150: continue
        x, z, w, h = st[q, :4]; m = 24; x0, x1, z0, z1 = max(1, x-m), min(H.shape[1]-1, x+w+m), max(1, z-m), min(H.shape[0]-1, z+h+m); sl = (slice(z0, z1), slice(x0, x1)); e = np.hypot(*np.mgrid[-16:17, -16:17]) <= 16; band = cv2.dilate((L[sl] == q).astype(np.uint8), e.astype(np.uint8)) > 0; band[[0, -1]] = False; band[:, [0, -1]] = False; free = band & ~keep[sl]; G = H[sl]; ix = -np.ones(G.shape, int); jj, ii = np.nonzero(free); ix[jj, ii] = np.arange(len(jj))
        if not len(jj) or G[free].min() < 3.: continue
        r, c, v, rhs = [np.arange(len(jj))], [np.arange(len(jj))], [np.full(len(jj), 4.)], np.zeros(len(jj))
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = ix[jj+dj, ii+di]; o = k >= 0; r.append(np.flatnonzero(o)); c.append(k[o]); v.append(np.full(o.sum(), -1.)); rhs[~o] += G[jj+dj, ii+di][~o]
        G = G.copy(); G[jj, ii] = spsolve(csr_matrix(coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(len(jj),)*2)), rhs); H[sl] = G; out += 1; print('  late: a wall in the land at %.0f, %.0f (%.0f x %.0f m) is gone' % ((x+w/2)*px, (z+h/2)*px, w*px, h*px))
    return out
def merge():
    """The ground of the towns, and the new ground wherever the late roads changed it. Files: height_net_base.npy and height_roads.npy (without and with the late roads), height_town.npy, keep_town.npy, city5_town.pkl"""
    import cv2
    from common import W, N
    px = W/(N-1); B, new, T = np.load('height_net_base.npy'), np.load('height_roads.npy'), np.load('height_town.npy').astype(np.float64); d = np.abs(new-B) > .02; RM = np.load('roadmask.npy') > 0; K = (np.load('keep_town.npy') > 0) | RM; np.save('keepmask.npy', K.astype(np.uint8)); b = np.load('buildings.npy'); bm = np.zeros(T.shape, np.uint8)
    for x0, x1, z0, z1, *_ in b: cv2.rectangle(bm, (int(x0/px)-1, int(z0/px)-1), (int(x1/px)+2, int(z1/px)+2), 1, -1)
    d &= bm == 0; H = np.where(d, new, T); D_ = np.abs(H-T); low = [tuple(q[:4].round().tolist()) for q in b if (D_[int(q[2]/px):int(q[3]/px)+2, int(q[0]/px):int(q[1]/px)+2] > .25).any()]; print('  late: new ground on %.1f hectares; houses on changed ground:' % (d.sum()*px*px/1e4), low)
    fixed = (cv2.dilate(K.astype(np.uint8), np.ones((3, 3), np.uint8)) | cv2.dilate(bm, np.ones((5, 5), np.uint8))) > 0; heal(H, fixed, np.load('height.npy'), px); np.save('height_roads.npy', H.astype(np.float32)); h0 = np.load('height.npy').astype(np.float64); heal(h0, np.zeros(h0.shape, bool), np.load('height.npy'), px); np.save('height_map.npy', h0.astype(np.float32))      # the relief on the map
    # trees of the gardens that would stand on a new road, and the bare ground in front of the tunnels
    from scipy.spatial import cKDTree as KD
    R = pickle.load(open('roads5.pkl', 'rb')); P = np.vstack([r['xz'] for r in R]); w = np.concatenate([np.full(len(r['xz']), r['width']/2+3.) for r in R]); t = KD(P); g = pickle.load(open('gardens_town.pkl', 'rb')); q = t.query(np.array([[a[0], a[1]] for a in g]))[1]; k = [a for a, i in zip(g, q) if math.hypot(a[0]-P[i, 0], a[1]-P[i, 1]) > w[i]]; print('  late: %d garden trees made way' % (len(g)-len(k))); pickle.dump(k, open('gardens.pkl', 'wb'))
    pv = np.frombuffer(open('paved_town.bin', 'rb').read()[8:], np.float32).reshape(-1, 8); old = A(5190., 19340.); pv = [v for v in pv if np.linalg.norm(v.reshape(4, 2).mean(0)-old) > 70.]
    for b_ in json.load(open('tunnels.json')):
        p_ = np.array(b_['xz'], float); w_ = b_['width']/2+4.4
        for e_, g_ in ((p_[0], p_[2]), (p_[-1], p_[-3])):
            if e_[0] < 5400.: d_ = unit(g_-e_); n_ = A(-d_[1], d_[0]); pv.append(np.array([e_-d_*2+n_*w_, e_+d_*42+n_*w_, e_+d_*42-n_*w_, e_-d_*2-n_*w_], np.float32).ravel())
    pv = np.array(pv, np.float32); [open(f, 'wb').write(b'RITP'+np.uint32(len(pv)).tobytes()+pv.tobytes()) for f in ('out/rigit_paved.bin', 'paved_city.bin')]
if __name__ == '__main__': merge()
