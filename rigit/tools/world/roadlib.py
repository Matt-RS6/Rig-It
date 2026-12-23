"""Builds the road network: dense 3D polylines with heights, bridges, carved terrain, and the .tobj road section."""
import numpy as np, math, json, subprocess, cv2
from common import *
from route import route as pf_route, smooth_path
H0 = np.load('height.npy'); px = W/(N-1)

def hsample(xz, H0=H0):
    """Height of the land (before the roads) at points; H0: another height map"""
    p = xz/px; i = np.clip(p[:,0], 0, N-1.001); j = np.clip(p[:,1], 0, N-1.001)
    i0 = i.astype(int); j0 = j.astype(int); fi = i-i0; fj = j-j0
    return (H0[j0,i0]*(1-fi)*(1-fj)+H0[j0,i0+1]*fi*(1-fj)+H0[j0+1,i0]*(1-fi)*fj+H0[j0+1,i0+1]*fi*fj)

def resample(xz, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]
    n = max(2, int(d[-1]/step)+1); t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, xz[:,0]), np.interp(t, d, xz[:,1])], 1)

def offset(xz, off):
    t = np.gradient(xz, axis=0); t /= np.linalg.norm(t, axis=1)[:,None]+1e-9
    n = np.stack([-t[:,1], t[:,0]], 1)
    return xz + n*off

CLASS = {   # lane width set, carriageway width, shoulder, smoothing (m), max grade, bridge clearance
    'interstate': dict(width=8.0, bwidth=1.6, smooth=260, grade=0.06, clear=8.0, blend=28),
    'state':      dict(width=7.4, bwidth=1.2, smooth=140, grade=0.08, clear=6.0, blend=18),
    'arterial':   dict(width=11., bwidth=1.0, smooth=90,  grade=0.08, clear=6.0, blend=10),
    'street':     dict(width=7.4, bwidth=0.8, smooth=60,  grade=0.10, clear=5.0, blend=6),
}

SPANS = []   # (road name, a, b, kind): straight tunnel (1) and viaduct (2) spans from the router
def span_kinds(xz, name):
    k = np.zeros(len(xz), np.int8)
    for nm, a, b, kind in SPANS:
        if nm != name: continue
        ab = b-a; L2 = ab@ab+1e-9; t = ((xz-a)@ab)/L2; e = a+np.clip(t, 0, 1)[:,None]*ab
        k[(np.linalg.norm(xz-e, axis=1) < 4.0) & (t > 0.0) & (t < 1.0)] = kind
    return k

def profile(xz, cls, step, kinds=None):
    c = CLASS[cls]; g = hsample(xz)
    if kinds is not None and kinds.any():
        # across a tunnel or viaduct the road follows a straight line between its two ends, not the land
        g = g.copy(); idx = np.flatnonzero(kinds)
        for run in np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1):
            a, b = max(run[0]-1, 0), min(run[-1]+1, len(g)-1)
            g[a:b+1] = np.linspace(g[a], g[b], b-a+1)
    water = g < 0.5
    k = max(1, int(c['smooth']/step))
    y = cv2.GaussianBlur(np.maximum(g, 0.6).astype(np.float32).reshape(-1,1), (1, 0), sigmaX=1, sigmaY=k, borderType=cv2.BORDER_REPLICATE).ravel() if len(g) > 3 else np.maximum(g, .6)
    # bridges: clearance over water, ramped at the max grade
    req = np.where(water, c['clear'], -1e9).astype(np.float64)
    dg = c['grade']*step
    for i in range(1, len(req)): req[i] = max(req[i], req[i-1]-dg)
    for i in range(len(req)-2, -1, -1): req[i] = max(req[i], req[i+1]-dg)
    # balanced cut and fill: the grade-limited curve between the lowest cut-only and the highest
    # fill-only profiles, leaning to cuts so roads sit in the land instead of on embankments
    U = y.astype(np.float64).copy(); L = np.where(water, 1e9, U)      # rivers and lakes are bridged, not dug down to
    for i in range(1, len(U)): U[i] = max(U[i], U[i-1]-dg); L[i] = min(L[i], L[i-1]+dg)
    for i in range(len(U)-2, -1, -1): U[i] = max(U[i], U[i+1]-dg); L[i] = min(L[i], L[i+1]+dg)
    L = np.minimum(L, U); y = np.maximum(0.8*L + 0.2*U, U - 15.0)        # cuts at most ~15 m; deeper valleys get viaducts
    y = np.maximum(np.maximum(y, req), 0.6)                  # bridge clearance, never below sea level
    # water crossings, and viaducts where a valley would otherwise need a tall embankment
    if kinds is not None and kinds.any():
        idx = np.flatnonzero(kinds)
        for run in np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1):
            a, b = max(run[0]-1, 0), min(run[-1]+1, len(y)-1)
            y[a:b+1] = np.linspace(y[a], y[b], b-a+1)          # dead straight through the bore / over the span
    gl = hsample(xz)
    bridge = water | (req > g + 2.5) | (y - gl > 10)
    if kinds is not None: bridge = (bridge | (kinds == 2)) & (kinds != 1)
    bridge = bridge | np.r_[bridge[1:], False] | np.r_[False, bridge[:-1]]
    return y, bridge

def split_on_water(xz, max_bridge):
    """Cut a polyline where it would need a bridge longer than max_bridge metres (lakes, ocean)."""
    g = hsample(xz); w = g < 0.5; parts = []; cur = []; run = []
    for i in range(len(xz)):
        if w[i]: run.append(i); continue
        if run:
            if len(run)*STEP_OF[id(xz)] > max_bridge: 
                if len(cur) > 2: parts.append(xz[cur])
                cur = []
            else: cur += run
            run = []
        cur.append(i)
    if len(cur) > 2: parts.append(xz[cur])
    return parts


CLASS['ramp'] = dict(width=5.6, bwidth=1.0, smooth=0, grade=0.07, clear=6.0, blend=14)

def wiggle(xz, amp, wl, seed, keep=()):
    """Bend a line a little: sums of slow waves sideways, faded out near fixed points (junctions)."""
    if amp <= 0 or len(xz) < 4: return xz
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]
    g = np.random.default_rng(seed); off = np.zeros(len(xz))
    for k in range(3):
        L = wl*(0.55+0.9*g.random()); off += amp*(0.6**k)*np.sin(2*math.pi*s/L + g.random()*6.28)
    off *= np.clip(s/400, 0, 1)*np.clip((s[-1]-s)/400, 0, 1)          # ends stay put
    for p in keep:
        d = np.linalg.norm(xz-np.array(p), axis=1); off *= np.clip((d-300)/700, 0, 1)
    return offset(xz, off[:, None])

def apply_req(xz, y, g, reqs, grade):
    """Raise a profile to meet required heights (overpasses), ramping at the given grade."""
    if not reqs: return y, np.zeros(len(y), bool)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]; held = np.zeros(len(y), bool)
    for (px_, pz_, yreq, span) in reqs:
        d = np.hypot(xz[:,0]-px_, xz[:,1]-pz_); i = int(np.argmin(d))
        if d[i] > 40: continue
        ds = np.abs(s - s[i]); need = np.where(ds < span, yreq, yreq - grade*(ds-span))
        y = np.maximum(y, need); held |= need > g + 0.5
    return y, held

ROADS = []; STEP_OF = {}; CENTER = {}; PARTS = {}
from scipy.spatial import cKDTree as _KD
def overpass_reqs(part):
    """Where a road crosses an interstate, it bridges over it (7.5 m clearance), unless the interstate
    is in a tunnel or up on a viaduct there."""
    out = []
    if len(part) < 2: return out
    t = np.gradient(part, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9
    for nm, (line, yl) in CENTER.items():
        d, k = _KD(line).query(part)
        near = np.flatnonzero(d < 16)
        if not len(near): continue
        lt = np.gradient(line, axis=0); lt /= np.linalg.norm(lt, axis=1)[:, None]+1e-9
        for run in np.split(near, np.flatnonzero(np.diff(near) > 1)+1):
            m = run[np.argmin(d[run])]; kk = k[m]
            if abs(t[m] @ lt[kk]) > 0.85: continue            # running alongside, not across
            gl = hsample(line[kk:kk+1])[0]
            if yl[kk] < gl - 5 or yl[kk] > gl + 8: continue    # tunnel below / viaduct above: no conflict
            out.append((part[m,0], part[m,1], yl[kk] + 7.5, 22.0))
    return out
def add(name, xz, cls, step, divided=False, closed=False, max_bridge=700, reqs=(), fixed=None):
    xz = resample(xz, step); STEP_OF[id(xz)] = step
    parts = [xz] if fixed is not None else split_on_water(xz, max_bridge)
    for part in parts:
        STEP_OF[id(part)] = step
        c = CLASS[cls]
        if fixed is not None:
            y = np.interp(np.linspace(0, 1, len(part)), np.linspace(0, 1, len(fixed)), fixed); g = hsample(part)
            # a ramp is only a bridge where it passes over another highway or water; elsewhere it sits on fill
            near = np.zeros(len(part), bool)
            for ln, _yy in CENTER.values():
                dmin = np.min(np.linalg.norm(part[:, None, :] - ln[None, ::4, :], axis=2), axis=1)
                near |= dmin < 30
            br = ((y - g > 2.5) & near) | (g < 0.5) | (y - g > 10)
            br = br | np.r_[br[1:], False] | np.r_[False, br[:-1]]
        else:
            kd = span_kinds(part, name)
            y, br = profile(part, cls, step, kd)
            rq = list(reqs)
            if not divided and cls != 'ramp':
                rq += overpass_reqs(part)                     # never cross an interstate at grade
            y, held = apply_req(part, y, hsample(part), rq, c['grade']*0.7)
            br = br | (held & ((y - hsample(part)) > 2.5))      # overpasses at interchanges
        tun = span_kinds(part, name) == 1 if fixed is None else np.zeros(len(part), bool)
        br = br & ~tun
        if divided:
            PARTS.setdefault(name, []).append((part, y))
            CENTER[name] = (np.vstack([q for q, _ in PARTS[name]]), np.concatenate([w for _, w in PARTS[name]]))
        lines = [offset(part, -(3+c['width']/2)), offset(part, 3+c['width']/2)[::-1]] if divided else [part]
        ys = [y, y[::-1]] if divided else [y]; brs = [br, br[::-1]] if divided else [br]; tus = [tun, tun[::-1]] if divided else [tun]
        for L, yy, bb, tt in zip(lines, ys, brs, tus):
            ROADS.append(dict(name=name, cls=cls, xz=L, y=yy, bridge=bb, tunnel=tt, width=c['width'], bwidth=c['bwidth'],
                              carve_hw=(6+c['width']+2*c['bwidth'])/2+1 if divided else c['width']/2+c['bwidth']+1, blend=c['blend'], divided=divided))

