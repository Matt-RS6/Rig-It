#!/usr/bin/env python3
"""Does the ground poke through driveways, paths and parking lots? The land has a height every 8 m, the paving lies a few cm above it, and between two of those points the land can be higher.
From afar the land is drawn coarser still, so grass comes and goes on a driveway while you drive past.

    paving.py                    only measures, changes nothing
    paving.py --fix OUT.raw      lowers the land under the paving by as little as it takes and writes it to OUT.raw
Reads only what the game loads (rigit/content/world), so it works on the finished map: the last step after the map is built. Needs numpy and shapely, takes about a minute."""
import glob, os, struct, sys, time
import numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+'/../world'); from world_surfaces import read_mesh
W = os.path.normpath(HERE+'/../../content/world')+'/'; N = 4097; PX = 8.; HIGH = 3550.; CLEAR = .04; MOST = .6; t0 = time.time()
raw = np.fromfile(W+'rigit_world.raw', '<u2').reshape(N, N); H = raw.astype(float)/65535*HIGH

def corners(x, z):
    """The three points of the land's triangle over each place, and their weights. Every other row of squares is cut the other way round"""
    gx, gz = np.clip(x/PX, 0, N-1.001), np.clip(z/PX, 0, N-1.001); i, j = gx.astype(int), gz.astype(int); a, c = gx-i, gz-j; even = j % 2 == 0
    # cut from (0,0) to (1,1), or from (1,0) to (0,1)
    w = np.where(even, np.where(a >= c, [1-a, a-c, 0*a, c], [1-c, 0*a, c-a, a]), np.where(a+c <= 1, [1-a-c, a, c, 0*a], [0*a, 1-c, 1-a, a+c-1]))
    return np.stack([j, j, j+1, j+1]), np.stack([i, i+1, i, i+1]), w
def ground(x, z, h): J, I, w = corners(x, z); return (h[J, I]*w).sum(0)

def paving():
    """Points on everything paved, with its height"""
    b = open(W+'rigit_paved.bin', 'rb').read(); n = struct.unpack_from('<I', b, 4)[0]; Q = np.frombuffer(b, '<f4', n*8, 8).reshape(n, 4, 2).astype(float); P = []
    u, v = np.linalg.norm(Q[:, 1]-Q[:, 0], axis=1), np.linalg.norm(Q[:, 3]-Q[:, 0], axis=1); ku, kv = np.ceil(u/1.5).astype(int)+1, np.ceil(v/1.5).astype(int)+1; ok = (u > .3) & (v > .3)
    for a, c in set(zip(ku[ok], kv[ok])):
        m = ok & (ku == a) & (kv == c); s, t = np.meshgrid(np.linspace(.02, .98, a), np.linspace(.02, .98, c)); s, t = s.ravel()[None, :, None], t.ravel()[None, :, None]; q = Q[m][:, None]
        P.append(((1-s)*(1-t)*q[:, :, 0]+s*(1-t)*q[:, :, 1]+s*t*q[:, :, 2]+(1-s)*t*q[:, :, 3]).reshape(-1, 2))
    P = np.concatenate(P); top = np.full(len(P), -np.inf); near = ground(P[:, 0], P[:, 1], H); cell = 512.; key = (P//cell).astype(int); order = np.lexsort((key[:, 1], key[:, 0])); at = {}
    k = key[order]; cut = np.flatnonzero((np.diff(k, axis=0) != 0).any(1))+1
    for g in np.split(order, cut): at[tuple(key[g[0]])] = g
    place = {}
    for l in open(W+'rigit_world.tobj'):
        q = [s.strip() for s in l.split(',')]
        if len(q) == 7 and q[6].startswith(('rigit_bld_', 'rigit_det_')) and float(q[4]) == 0: place[q[6].split()[0]] = [float(s) for s in q[:3]]
    for name, o in place.items():
        T = [np.array(o)+V[t] for mat, V, t in read_mesh(W+name+'.mesh') if mat in ('rigit_b_flat', 'rigit_b_asph')] if os.path.exists(W+name+'.mesh') else []
        if not T: continue
        T = np.concatenate(T); nn = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); T = T[nn[:, 1] > .9*np.linalg.norm(nn, axis=1)]
        if not len(T): continue
        lo, hi = T[:, :, [0, 2]].min((0, 1)), T[:, :, [0, 2]].max((0, 1)); g = [at[(i, j)] for i in range(int(lo[0]//cell), int(hi[0]//cell)+1) for j in range(int(lo[1]//cell), int(hi[1]//cell)+1) if (i, j) in at]
        if not g: continue
        g = np.concatenate(g); tree = shapely.STRtree(shapely.polygons(T[:, [0, 1, 2, 0]][:, :, [0, 2]])); a, c = tree.query(shapely.points(P[g]), predicate='intersects'); q, t = P[g[a]], T[c]; v0, v1, v2 = t[:, 0], t[:, 1], t[:, 2]
        d = (v1[:, 2]-v2[:, 2])*(v0[:, 0]-v2[:, 0])+(v2[:, 0]-v1[:, 0])*(v0[:, 2]-v2[:, 2]); m = np.abs(d) > 1e-6; a, q, v0, v1, v2, d = a[m], q[m], v0[m], v1[m], v2[m], d[m]
        k1 = ((v1[:, 2]-v2[:, 2])*(q[:, 0]-v2[:, 0])+(v2[:, 0]-v1[:, 0])*(q[:, 1]-v2[:, 2]))/d; k2 = ((v2[:, 2]-v0[:, 2])*(q[:, 0]-v2[:, 0])+(v0[:, 0]-v2[:, 0])*(q[:, 1]-v2[:, 2]))/d; h = k1*v0[:, 1]+k2*v1[:, 1]+(1-k1-k2)*v2[:, 1]
        m = np.abs(h-near[g[a]]) < 1.; np.maximum.at(top, g[a[m]], h[m])
    m = np.isfinite(top); return P[m], top[m]
def tell(what, P, top, h):
    d = top-ground(P[:, 0], P[:, 1], h); print('%s: the ground is above the paving on %.1f%% of it, by more than 2 inches on %.1f%%, more than 6 inches on %.1f%%; at most %.1f ft' % (what, 100*(d < 0).mean(), 100*(d < -.05).mean(), 100*(d < -.15).mean(), max(0., -d.min())/.3048), flush=True)
P, top = paving(); print(len(P), 'points on paving, %.0f s' % (time.time()-t0)); tell('now', P, top, H)
if '--fix' in sys.argv:
    J, I, w = corners(P[:, 0], P[:, 1]); w2 = (w**2).sum(0); F = H.copy()
    for _ in range(60):                               # each point pulls the corners around it down, by what is missing and no more
        d = (F[J, I]*w).sum(0)-(top-CLEAR); m = d > .004
        if not m.any(): break
        np.minimum.at(F, (J[:, m], I[:, m]), F[J[:, m], I[:, m]]-w[:, m]*d[m]/w2[m])
    F = np.maximum(F, H-MOST); new = np.minimum(raw, np.floor(F/HIGH*65535)).astype('<u2'); new[F >= H] = raw[F >= H]; G = new.astype(float)/65535*HIGH; tell('then', P, top, G); low = (H-G)[H-G > .001]
    print('%d of %d points of the land are lower: half of them by less than %.1f inches, one in a hundred by more than %.1f' % (len(low), N*N, np.median(low)/.0254, np.percentile(low, 99)/.0254)); new.tofile(sys.argv[sys.argv.index('--fix')+1])
print('%.0f s' % (time.time()-t0))
