"""What a wheel can stand on in the finished map, read back from the packed files: procedural roads, collision meshes, boxes.
Used by the check scripts, so they measure what the game really loads."""
import numpy as np, re, os, struct, glob, math
def read_mesh(path):
    """Positions and triangles of an Ogre mesh written by ogremesh.py (one array of quads or triangles for all parts)"""
    b = open(path, 'rb').read(); i = 2+b[2:].index(b'\n')+1; V, T, n0 = [], [], 0
    def chunks(i, end):
        while i+6 <= end: k, n = struct.unpack_from('<HI', b, i); yield k, i+6, i+n; i += n
    out = []
    for k, a, e in chunks(i, len(b)):
        if k != 0x3000: continue
        for k2, a2, e2 in chunks(a+1, e):
            if k2 != 0x4000: continue
            j = b.index(b'\n', a2); mat = b[a2:j].decode(); j += 2; nt, big = struct.unpack_from('<I?', b, j); j += 5; t = np.frombuffer(b, '<u4' if big else '<u2', nt, j).reshape(-1, 3); j += nt*(4 if big else 2)
            for k3, a3, e3 in chunks(j, e2):
                if k3 != 0x5000: continue
                nv = struct.unpack_from('<I', b, a3)[0]
                for k4, a4, e4 in chunks(a3+4, e3):
                    if k4 == 0x5200: sz = struct.unpack_from('<2H', b, a4)[1]; v = np.frombuffer(b, np.uint8, nv*sz, a4+4+6).reshape(nv, sz)[:, :12].copy().view('<f4').reshape(nv, 3)
            out.append((mat, v.astype(float), t.astype(int)))
    return out
def road_tris(T):
    """The driving surface of every procedural road in the .tobj, as triangles with a road number"""
    P, I = [], []; cur = None; k = 0
    for l in T:
        s = l.strip()
        if s.startswith('begin_procedural'): cur = []; continue
        if s.startswith('end_procedural'):
            c = np.array(cur); a = np.radians(c[:, 3]); n = np.stack([np.sin(a), 0*a, np.cos(a)], 1); h = c[:, 4]/2; L, R = c[:, :3]+n*h[:, None], c[:, :3]-n*h[:, None]
            for i in range(len(c)-1): P += [(R[i], L[i], L[i+1]), (R[i], L[i+1], R[i+1])]; I += [k, k]
            cur = None; k += 1; continue
        if cur is not None and s.count(',') == 9: q = s.split(','); cur.append((float(q[0]), float(q[1]), float(q[2]), float(q[4]), float(q[6])))
    return np.array(P).reshape(-1, 3, 3), np.array(I, int)
class Surfaces:
    def __init__(s, MAP):
        s.T = open(MAP+'rigit_world.tobj').read().split('\n'); P, I = road_tris(s.T); parts = [P] if len(P) else []; names = ['road']*len(P); s.road = list(I); od = {}
        for l in s.T:
            q = [v.strip() for v in l.split(',')]
            if len(q) != 7: continue
            o = q[6].split()[0]
            if o == 'truck': continue
            if o not in od:
                f = MAP+o+'.odef'; m = re.findall(r'^mesh (\S+)', open(f).read(), re.M) if os.path.exists(f) else []; od[o] = [read_mesh(MAP+v) for v in m]
            for mesh in od[o]:
                a = math.radians(float(q[4])); X = float(q[0]), float(q[1]), float(q[2])
                for mat, V, t in mesh: G = np.stack([X[0]+V[:, 0]*math.cos(a)+V[:, 2]*math.sin(a), X[1]+V[:, 1], X[2]-V[:, 0]*math.sin(a)+V[:, 2]*math.cos(a)], 1); parts.append(G[t]); names += [o+'|'+mat]*len(t); s.road += [-1]*len(t)
        s.P = np.concatenate(parts); s.names = np.array(names); n = np.cross(s.P[:, 1]-s.P[:, 0], s.P[:, 2]-s.P[:, 0]); s.up = np.abs(n[:, 1]) > .5*np.linalg.norm(n, axis=1); s.road = np.array(s.road)
        import shapely; s.k = np.flatnonzero(s.up); s.G = shapely.polygons(s.P[s.k][:, :, [0, 2]][:, [0, 1, 2, 0]]); s.tree = shapely.STRtree(s.G)
    def at(s, p, below=1e9, only=None):
        """The highest surface under points p, not higher than `below`; NaN where there is none"""
        import shapely
        p = np.atleast_2d(p); a, b = s.tree.query(shapely.points(p), predicate='intersects'); T = s.P[s.k[b]]; q = p[a]; out = np.full(len(p), np.nan)
        if only is not None: m = np.char.startswith(s.names[s.k[b]].astype(str), only); a, T, q = a[m], T[m], q[m]
        if not len(a): return out
        v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]; d = (v1[:, 2]-v2[:, 2])*(v0[:, 0]-v2[:, 0])+(v2[:, 0]-v1[:, 0])*(v0[:, 2]-v2[:, 2]); u = ((v1[:, 2]-v2[:, 2])*(q[:, 0]-v2[:, 0])+(v2[:, 0]-v1[:, 0])*(q[:, 1]-v2[:, 2]))/d; w = ((v2[:, 2]-v0[:, 2])*(q[:, 0]-v2[:, 0])+(v0[:, 0]-v2[:, 0])*(q[:, 1]-v2[:, 2]))/d; h = u*v0[:, 1]+w*v1[:, 1]+(1-u-w)*v2[:, 1]
        lim = np.broadcast_to(below, len(p))[a]; m = h < lim; out[:] = -np.inf; np.maximum.at(out, a[m], h[m]); out[np.isinf(out)] = np.nan; return out
def boxes(MAP, T):
    """All solid boxes: middle x, z, yaw of the object, local bounds, own turn"""
    out = []; od = {}
    for l in T:
        q = [v.strip() for v in l.split(',')]
        if len(q) != 7: continue
        o = q[6].split()[0]
        if o not in od:
            f = MAP+o+'.odef'; L = []; r = 0.
            if os.path.exists(f) and not o.startswith(('rigit_det', 'rigit_glow')):
                for s in open(f):
                    if s.startswith('boxcoords'): L.append([*map(float, s[9:].split(',')), 0.])
                    elif s.startswith('rotate') and L: L[-1][6] = float(s.split(',')[1])
            od[o] = L
        for b in od[o]: out.append((float(q[0]), float(q[1]), float(q[2]), math.radians(float(q[4])), *b[:6], math.radians(b[6])))
    return np.array(out)
def in_box(B, p, y):
    X, Z = p[0]-B[:, 0], p[1]-B[:, 2]; c, s_ = np.cos(B[:, 3]), np.sin(B[:, 3]); x, z = X*c-Z*s_, X*s_+Z*c; mx, mz = (B[:, 4]+B[:, 5])/2, (B[:, 8]+B[:, 9])/2; dx, dz = x-mx, z-mz; c, s_ = np.cos(B[:, 10]), np.sin(B[:, 10]); u, v = dx*c-dz*s_, dx*s_+dz*c
    return bool(((np.abs(u) < (B[:, 5]-B[:, 4])/2) & (np.abs(v) < (B[:, 9]-B[:, 8])/2) & (y > B[:, 1]+B[:, 6]) & (y < B[:, 1]+B[:, 7])).any())
