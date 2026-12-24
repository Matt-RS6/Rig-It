"""Interstate junctions, built from templates instead of drawn by hand.
  trumpet(LINE, S, at_end, M)   S ends at M: S goes over M; right turns are direct, one left turn is a loop, the other sweeps round it
  wye(LINE, S, M)               S splits off M at a small angle: joins on the right, leaves on the right and flies over
Everything is laid out in a frame on M: e metres along it, r metres to its right, with S always coming from the right. Traffic keeps
right. Every ramp begins and ends inside the lanes it leaves and joins, at their height, so there is no gap and no step."""
import numpy as np, math
from roadlib import hsample
EAST = ((28930., 19235.), 18.)               # where I-195 ends near the ocean, and how high
O, LANE, RAMP = 7., 8., 5.6                 # middle of a carriageway from the middle of the interstate, its width, a ramp's width
SIDE = O+(LANE+RAMP)/2                      # a ramp running alongside
IN = O+1.2                                  # and where it has merged
CLEAR = 7.2
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
smooth = lambda t: (lambda q: q*q*(3-2*q))(np.clip(t, 0, 1))

def even(p, step):
    s = arclen(p); n = max(2, int(round(s[-1]/step))); t = np.linspace(0, s[-1], n+1); return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]
class Path:
    """Lines and bends in the (e, r) frame; heading in degrees, 0 = along e, positive turns right"""
    def __init__(s, e, r, h): s.p = [np.array([e, r], float)]; s.h = math.radians(h)
    def go(s, L):
        n = max(1, int(L/4)); d = np.array([math.cos(s.h), math.sin(s.h)]); a = s.p[-1]; s.p += [a+d*L*(i+1)/n for i in range(n)]; return s
    def turn(s, deg, R):
        a = math.radians(deg); n = max(2, int(abs(a)*R/4)); sg = 1 if a > 0 else -1; c = s.p[-1]+sg*R*np.array([-math.sin(s.h), math.cos(s.h)])
        for i in range(1, n+1): q = s.h+a*i/n; s.p.append(c-sg*R*np.array([-math.sin(q), math.cos(q)]))
        s.h += a; return s
    def shift(s, d, L=55.):                  # change lanes: d to the right over L metres
        n = max(4, int(L/4)); f = np.array([math.cos(s.h), math.sin(s.h)]); g = np.array([-f[1], f[0]]); a = s.p[-1]; s.p += [a+f*L*(i+1)/n+g*d*smooth((i+1)/n) for i in range(n)]; return s
    def pts(s): return np.array(s.p)

def fit(p, t, w, lo=None, stiff=60.):
    """A flowing height line through targets t with weights w, not under lo"""
    n = len(p); d = np.linalg.norm(np.diff(p, axis=0), axis=1).clip(.5); D = np.zeros((n-2, n))
    for i in range(n-2): D[i, i:i+3] = 1/d[i], -(1/d[i]+1/d[i+1]), 1/d[i+1]
    lo = np.full(n, -1e9) if lo is None else lo; y = t.copy()
    for _ in range(14):
        m = y < lo; A = np.vstack([D*stiff**2/8, np.diag(np.sqrt(w)), np.diag(np.where(m, 25., 0))]); b = np.r_[np.zeros(n-2), np.sqrt(w)*t, np.where(m, 25.*(lo+.05), 0)]; y = np.linalg.lstsq(A, b, rcond=None)[0]
    return y
def radius(p):
    v = np.diff(p, axis=0); h = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); L = np.linalg.norm(v, axis=1); return 1/np.abs(np.diff(h)/((L[1:]+L[:-1])/2)).clip(1e-6)

def straighten(line, X, reach=300., R=1500., n=400):
    """The main road runs almost straight through a junction"""
    c = line[0].copy(); d = np.linalg.norm(c-np.array(X), axis=1); near = smooth((reach+160-d)/160)
    for _ in range(n):
        v = np.diff(c, axis=0); h = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); k = np.r_[0, np.abs(np.diff(h)), 0]/np.r_[25, (np.linalg.norm(v[1:], axis=1)+np.linalg.norm(v[:-1], axis=1))/2, 25]; w = near*np.convolve((k > 1/R).astype(float), np.ones(9)/3, 'same').clip(0, 1); w[:3] = w[-3:] = 0
        if w.max() < .05: break
        m = c.copy(); m[1:-1] = (c[:-2]+2*c[1:-1]+c[2:])/4; c = c*(1-w[:, None])+m*w[:, None]
    return (c,)+tuple(line[1:])
class Frame:
    def __init__(s, line, s0, flip):
        c, y = line[0], line[1]
        if flip: c, y = c[::-1], y[::-1]; s0 = arclen(c)[-1]-s0
        s.c, s.y, s.s, s.s0 = c, y, arclen(c), s0; s.X = s.at(np.array([0.]))[0]; a = s.at(np.array([-12., 12.])); s.t = (a[1]-a[0])/np.linalg.norm(a[1]-a[0]); s.n = np.array([-s.t[1], s.t[0]])
    def at(s, e): q = s.s0+np.asarray(e); return np.c_[np.interp(q, s.s, s.c[:, 0]), np.interp(q, s.s, s.c[:, 1])]
    def height(s, e): return np.interp(s.s0+np.asarray(e), s.s, s.y)
    def world(s, q):
        e, r = q[:, 0], q[:, 1]; a, b = s.at(e-8), s.at(e+8); t = b-a; t /= np.linalg.norm(t, axis=1)[:, None]; bent = s.at(e)+np.c_[-t[:, 1], t[:, 0]]*r[:, None]; straight = s.X+e[:, None]*s.t+r[:, None]*s.n
        w = smooth((95-np.abs(r))/75)[:, None]; w[np.abs(e) < 12] = 0; return bent*w+straight*(1-w)
def approach(c, y, X, n, straight):
    """Bend the last part of c so that it comes in along -n and reaches X squarely. Returns the kept part's length and the new points up to X"""
    s = arclen(c); P1 = X+n*straight; best = None
    for keep in range(4, len(c)-1):
        P0 = c[-1-keep]; L = np.linalg.norm(P1-P0)
        if L < 150 or L > 1100: continue
        h0 = c[-keep]-c[-2-keep]; h0 = h0/np.linalg.norm(h0); u = np.linspace(0, 1, 60)[:, None]
        for ha in (.30, .42, .55):
            for hb in (.30, .42, .55):
                q = (1-u)**3*P0+3*(1-u)**2*u*(P0+h0*L*ha)+3*(1-u)*u*u*(P1+n*L*hb)+u**3*P1; R = radius(q).min(); cost = L*.35+(max(0, 380-R)*3 if R > 200 else 2000+(200-R)*20)
                if best is None or cost < best[0]: best = (cost, keep, q, R)
    _, keep, q, R = best; tail = np.vstack([q, X+n*np.linspace(straight, 0, max(2, int(straight/20)))[1:, None]]); return keep, tail, R

def ramp(F, name, path, yS, S_e=None):
    q = path if isinstance(path, np.ndarray) else path.pts(); s = arclen(q); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e, r = q[:, 0], q[:, 1]; p = F.world(q)
    onM = (np.abs(r) < SIDE+.4) & (np.abs(d[:, 0]) > .97); onS = (np.abs(e) < SIDE+.4) & (np.abs(d[:, 1]) > .97) & ~onM & (yS is not None)
    t = np.zeros(len(q)); w = np.full(len(q), 1e-4); t[onM] = F.height(e[onM]); w[onM] = 80.
    if yS is not None: t[onS] = yS(r[onS]); w[onS] = 80.
    k = w > 1; t = np.interp(s, s[k], t[k])
    # until there is some grass between them it stays at the height of the road it leaves: no wall beside the lane
    g1 = ~k & (np.abs(r) < SIDE+8) & (np.abs(d[:, 0]) > .85); t[g1] = F.height(e[g1]); w[g1] = .6*np.clip((SIDE+8-np.abs(r[g1]))/6, .05, 1)
    if yS is not None: g2 = ~k & ~g1 & (np.abs(e) < SIDE+8) & (np.abs(d[:, 1]) > .85) & ((r > 0) == (r[onS].mean() > 0) if onS.any() else False); t[g2] = yS(r[g2]); w[g2] = .6*np.clip((SIDE+8-np.abs(e[g2]))/6, .05, 1)
    y = fit(p, t, w); g = np.abs(np.gradient(y)/np.gradient(s)).max(); print('    %-14s %4.0f m, steepest %.1f%%, tightest %3.0f m' % (name, s[-1], 100*g, radius(p[::3]).min())); gg = hsample(p)
    return dict(name=name, cls='ramp', xz=p, y=y, bridge=(gg < .5) | (y-gg > 9) | (onS & (np.abs(r) < 36) & (y-F.height(e) > 3)), tunnel=np.zeros(len(p), bool))

def trumpet(LINE, S, at_end, M, X, R=50., Rd=130., phi=36., R3=150.):
    c, y, br, tu = (v if at_end else v[::-1] for v in LINE[S]); m = LINE[M] = straighten(LINE[M], X); sM = arclen(m[0]); s0 = sM[np.argmin(np.linalg.norm(m[0]-np.array(X), axis=1))]
    F = Frame(m, s0, False)
    if (c[-20]-F.X)@F.n < 0: F = Frame(m, s0, True)            # S comes from the right
    over = SIDE+R; keep, tail, Rr = approach(c, y, F.X, F.n, 235.); far_ = F.X-F.n*np.linspace(20, over, max(2, int(over/16)))[:, None]; new = even(np.vstack([tail, far_]), 20.); a = c[:-1-keep]; line = np.vstack([a, new]); r_ = (line-F.X)@F.n
    yM = float(F.height(0.)); g = hsample(line); n0 = max(0, len(a)-36); t = np.r_[y[:len(a)], g[len(a):]]; w = np.r_[np.full(n0, 0.), np.full(len(line)-n0, .004)]; w[n0:len(a)] = .10; w[n0:n0+4] = 60.; lo = np.where(np.abs(r_) < 24, yM+CLEAR, -1e9); lo[:len(a)] = -1e9
    q = slice(n0, None); near = np.abs(r_) < 24; near[:len(a)] = False; t[near] = yM+CLEAR; w[near] = 6.; z = np.r_[y[:n0], fit(line[q], t[q], w[q], lo[q], 110.)]; pad = len(line)-len(a); bridge = np.r_[br[:len(a)], np.zeros(pad, bool)] | (np.abs(r_) < 40) & (np.arange(len(line)) >= len(a)) | np.r_[np.zeros(len(a), bool), (z-g)[len(a):] > 10]; tun = np.r_[tu[:len(a)], np.zeros(pad, bool)]
    s = arclen(line); print('  %s onto %s at %.0f, %.0f: bend %.0f m, S steepest %.1f%%, up to %.0f m over the land' % (S, M, *F.X, Rr, 100*np.abs(np.diff(z)/np.diff(s))[n0:].max(), (z-g)[len(a):].max()))
    LINE[S] = tuple(v if at_end else v[::-1] for v in (line, z, bridge, tun)); o = np.argsort(r_[len(a):]); yS = lambda r: np.interp(r, r_[len(a):][o], z[len(a):][o])
    A = math.radians(phi); L1 = (R+(R+2*O)*math.cos(A)-R3*(1-math.cos(A)))/math.sin(A); out = []
    out.append(ramp(F, 'trumpet ramp', Path(-(Rd+SIDE+235), IN, 0).shift(SIDE-IN).go(180).turn(90, Rd).go(60).shift(IN-SIDE), yS))                              # M forward -> S out: right turn
    out.append(ramp(F, 'trumpet ramp', Path(IN, SIDE+Rd+115, -90).shift(SIDE-IN).go(60).turn(90, Rd).go(250).shift(IN-SIDE, 80), yS))                                # S in -> M forward: right turn
    out.append(ramp(F, 'trumpet loop', Path(175, -IN, 180).shift(SIDE-IN).go(175-55+O+R).turn(270, R).go(14), yS))                                                # M back -> S out: the loop
    out.append(ramp(F, 'trumpet ramp', Path(O, -(over-14), -90).go(14).turn(-(90+phi), R+2*O).go(max(L1, 1)).turn(phi, R3).go(250).shift(IN-SIDE, 80), yS))           # S in -> M back: round the loop
    return out
def wye(LINE, S, M, j):
    """S leaves M at a small angle, in the direction of M. Only the two natural movements, as real ones in the mountains: S in -> M back joins from the
    right, M forward -> S out leaves on the right and flies over. S starts where its halves are clear of M; j = the first point of S to keep"""
    c, y, br, tu = (v[j:] for v in LINE[S]); m = LINE[M]; sM = arclen(m[0]); s0 = sM[np.argmin(np.linalg.norm(m[0]-c[0], axis=1))]; F = Frame(m, s0, False); LINE[S] = (c, y, br, tu); h = c[1]-c[0]; h = h/np.linalg.norm(h); F = F if h@F.t > 0 else Frame(m, s0, True); rt = np.array([-h[1], h[0]]); inn, out_ = c[0]-rt*O, c[0]+rt*O                 # where S's incoming and outgoing halves begin; it lies to M's left
    def local(p): d = p-F.X; return np.array([d@F.t, d@F.n])
    def bez(a, ha, b, hb, k): L = np.linalg.norm(b-a); u = np.linspace(0, 1, max(8, int(L/5)))[:, None]; return (1-u)**3*a+3*(1-u)**2*u*(a+ha*L*k)+3*(1-u)*u*u*(b-hb*L*k)+u**3*b
    hl = np.array([h@F.t, h@F.n]); E = np.array([1., 0]); res = []; z0 = float(y[0])
    a, b = local(inn), np.array([-560., -SIDE]); q = bez(a, -hl, b, -E, .36); path = Path(*b, 180); path.p = [np.array(v) for v in q]; path.go(230).shift(IN-SIDE, 80); res.append((path.pts(), 'wye ramp', None))
    b = local(out_); st = Path(-700, IN, 0).shift(SIDE-IN).go(190); a = st.p[-1]; q = bez(a, E, b, hl, .38); st.p += [np.array(v) for v in q[1:]]; res.append((st.pts(), 'wye flyover', CLEAR)); out = []
    for q, name, over in res[::-1]:
        p = F.world(q); far_ = 24 if over else 0; nq = len(q)
        if far_: p = np.vstack([p, c[1:far_+1]+rt*O]); q = np.vstack([q, [local(v) for v in c[1:far_+1]+rt*O]])
        s = arclen(q); e, r = q[:, 0], q[:, 1]; d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; on = (np.abs(r) < SIDE+.4) & (np.abs(d[:, 0]) > .985) & (np.minimum(s, s[-1]-s) < 200) & ((s < 200) if over else (s > s[-1]-200))
        t = np.where(on, F.height(e), 0.); w = np.where(on, 80., 1e-4); k = -1 if over else 0; t[k] = y[far_] if over else y[0]; w[k] = 80.; kk = w > 1; t = np.interp(s, s[kk], t[kk]) if s[kk][0] < s[kk][-1] else t
        lo = np.where((np.abs(r) < 13.4) & ~on & (s > 200), F.height(e)+CLEAR, -1e9) if over else None; z = fit(p, t, w, lo, 70.); gg = hsample(p); g = np.abs(np.gradient(z)/np.gradient(s)).max()
        print('    %-14s %4.0f m, steepest %.1f%%, tightest %3.0f m' % (name, s[-1], 100*g, radius(p[:nq:3]).min()))
        if far_: y = y.copy(); y[:far_+1] = z[nq-1:]; LINE[S] = (c, y, br, tu)
        p, z, gg, s, r, on = (v[:nq] for v in (p, z, gg, s, r, on)); out.append(dict(name=name, cls='ramp', xz=p, y=z, bridge=(gg < .5) | (z-gg > 9) | ((np.abs(r) < 34) & ~on & (over is not None) & (s > 200)), tunnel=np.zeros(len(p), bool)))
    return out

def grade_fit(s, t, w, gmax, stiff=120., fixed=()):
    """A height line through targets t with weights w, nowhere steeper than gmax; fixed: (index, height)"""
    n = len(s); d = np.diff(s).clip(.5); D = np.zeros((n-2, n)); G = np.zeros((n-1, n)); y = t.copy()
    for i in range(n-2): D[i, i:i+3] = 1/d[i], -(1/d[i]+1/d[i+1]), 1/d[i+1]
    for i in range(n-1): G[i, i:i+2] = -1/d[i], 1/d[i]
    F_ = np.zeros((len(fixed), n)); f_ = np.zeros(len(fixed))
    for k, (i, v) in enumerate(fixed): F_[k, i] = 300.; f_[k] = 300.*v
    for it in range(40):
        g = G@y; m = np.abs(g) > gmax*.985; A = np.vstack([D*stiff**2/8, np.diag(np.sqrt(w)), G[m]*2500.*(1+it/8), F_]); b = np.r_[np.zeros(n-2), np.sqrt(w)*t, np.sign(g[m])*gmax*.98*2500.*(1+it/8), f_]; y = np.linalg.lstsq(A, b, rcond=None)[0]
    return y
def cloverleaf(LINE, S, M, X, end, yend, R=50., Ro=130., D=158.):
    """S, which used to stop at M, goes over it and on to `end`. Right turns are direct and swing round the four loops"""
    c, y, br, tu = (v[::-1] for v in LINE[S]); m = LINE[M] = straighten(LINE[M], X); sM = arclen(m[0]); s0 = sM[np.argmin(np.linalg.norm(m[0]-np.array(X), axis=1))]
    F = Frame(m, s0, False); F = F if (c[-20]-F.X)@F.n > 0 else Frame(m, s0, True); k90 = math.sqrt(.5); reach = SIDE+Ro+k90*D+190
    keep, tail, Rr = approach(c, y, F.X, F.n, reach); a = c[:-1-keep]; end = np.array(end, float); p0 = F.X-F.n*reach; L = np.linalg.norm(end-p0); u = np.linspace(0, 1, 50)[:, None]; h1 = np.array([1., .0])
    go = (1-u)**3*p0+3*(1-u)**2*u*(p0-F.n*L*.36)+3*(1-u)*u*u*(end-h1*L*.36)+u**3*end; new = even(np.vstack([tail, F.X-F.n*np.linspace(20, reach, int(reach/16))[:, None], go[1:]]), 20.); line = np.vstack([a, new]); r_ = (line-F.X)@F.n; s = arclen(line); na = len(a)
    yM = float(F.height(0.)); g = hsample(line); n0 = max(0, na-36); near = np.abs(r_) < 40; near[:na] = False; t = np.r_[y[:na], g[na:]-3.]; east = (r_ < -60) & (np.arange(len(line)) >= na); t[east] = g[east]-7.5; w = np.full(len(line), .004); w[n0:na] = .10; w[n0:n0+4] = 60.; w[east] = .05; t[near] = yM+CLEAR+.4; w[near] = 90.
    z = np.r_[y[:n0], grade_fit(s[n0:], t[n0:], w[n0:], .062, 90., [(len(line)-1-n0, yend), (len(line)-4-n0, yend+1.2)])]
    pad = len(line)-na; bridge = np.r_[br[:na], np.zeros(pad, bool)] | near | ((z-g > 10) & (np.arange(len(line)) >= na)); tun = np.r_[tu[:na], np.zeros(pad, bool)]
    print('  %s over %s at %.0f, %.0f and on to %.0f, %.0f: bend %.0f m, steepest %.1f%%, %.1f m clear, cut at most %.0f m' % (S, M, *F.X, *end, Rr, 100*np.abs(np.diff(z)/np.diff(s))[n0:].max(), z[near].min()-yM, (g-z)[na:].max()))
    LINE[S] = tuple(v[::-1] for v in (line, z, bridge, tun)); o = np.argsort(r_[na:]); yS = lambda r: np.interp(r, r_[na:][o], z[na:][o]); out = []
    for q in range(4):                               # the same two ramps from each of the four directions
        rot = lambda P: P@np.array([[[1, 0], [0, 1]], [[0, 1], [-1, 0]], [[-1, 0], [0, -1]], [[0, -1], [1, 0]]][q], float)
        e0 = SIDE+Ro+k90*D; out.append(ramp(F, 'cloverleaf ramp', rot(Path(-(e0+115), IN, 0).shift(SIDE-IN).go(60).turn(45, Ro).go(D).turn(45, Ro).go(60).shift(IN-SIDE, 70).pts()), yS))
        out.append(ramp(F, 'cloverleaf loop', rot(Path(8, IN, 0).shift(SIDE-IN, 50).go(SIDE+R-58).turn(270, R).go(6).shift(IN-SIDE, 50).pts()), yS))
    return out

def build(LINE):
    """The five junctions of the island. I-75 comes up from the south onto I-195, runs with it for a mile and leaves again into the gorge"""
    c, y, br, tu = LINE['I-75']; k = int(np.argmin(np.linalg.norm(c-np.array([18600., 18760.]), axis=1))); n = int(np.argmin(np.linalg.norm(c-np.array([20260., 17925.]), axis=1)))
    LINE['I-75N'] = tuple(v[n:] for v in LINE['I-75']); LINE['I-75'] = tuple(v[:k] for v in LINE['I-75']); R = []
    R += trumpet(LINE, 'I-75', False, 'I-80', (17060., 26431.)); R += trumpet(LINE, 'I-75', True, 'I-195', (18600., 18548.)); R += wye(LINE, 'I-75N', 'I-195', 0)
    R += cloverleaf(LINE, 'I-195', 'I-95', (27180., 18990.), EAST[0], EAST[1]); R += trumpet(LINE, 'I-80', True, 'I-95', (26640., 22920.)); return R
