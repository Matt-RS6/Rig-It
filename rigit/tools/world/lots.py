"""Paved lots that really join the street: a level slab behind the sidewalk with driveways that run down to the road's edge.
The same quads are what you see and what the wheels stand on. Frame of a lot: +x along the road, +z away from it."""
import numpy as np, math
from common import W, N
px = W/(N-1); WALK = 2.6; LOT0 = -15.5                             # room for a sidewalk; where the lot of a gas station begins
STATION = dict(x0=-19., x1=19., z0=LOT0, z1=21., drives=((-17.5, -7.5), (7.5, 17.5)), blend=7.)

def frame(s): a = math.radians(s['yaw']); return np.array([s['x'], s['z']]), np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)])
def along(road, q, p):
    """The road's height next to points p, near distance q along it"""
    xz = road['xz']; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]; u = np.interp(np.arange(q-60, q+60.5, .5), s, xz[:, 0]), np.interp(np.arange(q-60, q+60.5, .5), s, xz[:, 1])
    U = np.stack(u, 1); k = np.argmin(np.linalg.norm(U[None]-np.atleast_2d(p)[:, None], axis=2), 1); return np.interp(np.clip(q-60+k*.5, 0, s[-1]), s, road['y'])
def surface(fr, S, y, edge_y, front):
    """Rows of points (x, z, height): the driveways from `front` (z of the road's edge) up to the lot, the lot itself.
    edge_y(x): height of the road's edge."""
    X = sorted({S['x0'], S['x1'], *[v for d in S['drives'] for v in d], *np.linspace(S['x0'], S['x1'], 7).round(2)}); z0, zb = S['z0'], S['z0']+S['blend']
    e = np.array([edge_y(x) for x in X]); L = zb-front; h = lambda z: e+(y-e)*np.clip((z-front)/L, 0, 1); Q = []
    rows = [(z0, h(z0)), (zb, np.full(len(X), y)), (S['z1'], np.full(len(X), y))]
    for (za, ya), (zc, yc) in zip(rows, rows[1:]):
        for i in range(len(X)-1): Q.append(((X[i], ya[i], za), (X[i+1], ya[i+1], za), (X[i+1], yc[i+1], zc), (X[i], yc[i], zc)))
    f = h(front); m = h(z0)
    for a, b in S['drives']:
        for i in range(len(X)-1):
            if X[i] >= a-1e-6 and X[i+1] <= b+1e-6: Q.append(((X[i], f[i], front), (X[i+1], f[i+1], front), (X[i+1], m[i+1], z0), (X[i], m[i], z0)))
    # sides down into the ground, wherever a quad has no neighbour
    E = {}
    for q in Q:
        for a, b in zip(q, q[1:]+q[:1]): k = (a, b); E[k] = E.get(k, 0)+1
    side = [((b[0], b[1]-1.3, b[2]), (a[0], a[1]-1.3, a[2]), a, b) for (a, b) in E if (b, a) not in E and not (a[2] == b[2] == front)]
    return Q, side
def level(H, fr, S, y, road, q, D, RT, RP, RI, R, keep):
    """The ground under a lot, just below it; round about it runs back to the land. Other roads keep their ground."""
    O, ex, ez = fr; c = O+ez*(S['z0']+S['z1'])/2; r = 60.; i0, i1, j0, j1 = int((c[0]-r)/px), int((c[0]+r)/px)+2, int((c[1]-r)/px), int((c[1]+r)/px)+2
    jj, ii = np.mgrid[j0:j1, i0:i1]; P = np.stack([ii*px, jj*px], -1).reshape(-1, 2).astype(float); x, z = (P-O)@ex, (P-O)@ez
    d = np.hypot(np.maximum(np.maximum(S['x0']-x, x-S['x1']), 0), np.maximum(np.maximum(S['z0']-z, z-S['z1']), 0)); dr, k = RT.query(P); hw = np.array([a['width']/2+a['bwidth'] for a in R])[RI[k]]
    yr = along(road, q, P)+0.; front = -D+road['width']/2; t = np.clip((z-front)/(S['z0']+S['blend']-front), 0, 1); T = yr+(y-yr)*t-.14
    w = np.clip((30-d)/22, 0, 1); w = w*w*(3-2*w); near = dr < hw+1.5; other = (dr < hw+9) & (d > 1); b = H[j0:j1, i0:i1].ravel().copy(); own = d < 8.5
    b = np.where(near, b, np.where(own, T, np.where(other, b, b*(1-w)+T*w))); H[j0:j1, i0:i1] = b.reshape(jj.shape); keep[j0:j1, i0:i1] |= own.reshape(jj.shape)
