import numpy as np, cv2, math
from layout import *

def spline(pts, step_m=20.0):
    """Catmull-Rom through normalised points -> dense array of world metres (x, z)."""
    P = np.array(pts, float)*W
    P = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]])
    out = []
    for i in range(1, len(P)-2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        n = max(2, int(np.linalg.norm(p2-p1)/step_m))
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t*t, t*t*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    out.append(P[-2])
    return np.array(out)

def circle(c, r_u, step_m=20.0):
    R = r_u*W; n = int(2*math.pi*R/step_m)
    a = np.linspace(0, 2*math.pi, n+1)
    return np.stack([c[0]*W+R*np.cos(a), c[1]*W+R*np.sin(a)], 1)

def to_px(xz):
    return xz/W*(N-1)

def dist_to_lines(lines, thickness_px=1):
    """Distance (metres) from every heightmap sample to the nearest of the given polylines."""
    m = np.full((N, N), 255, np.uint8)
    for L in lines:
        p = np.round(to_px(L)*16).astype(np.int32)
        cv2.polylines(m, [p.reshape(-1,1,2)], False, 0, thickness_px, cv2.LINE_8, shift=4)
    return cv2.distanceTransform(m, cv2.DIST_L2, 5)*(W/(N-1))

def fbm(seed, base_cells, octaves, gain=0.5):
    g = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); a = 1.0; tot = 0
    for k in range(octaves):
        c = int(base_cells*2**k)+3
        z = g.standard_normal((c, c)).astype(np.float32)
        z = cv2.resize(z, (N, N), interpolation=cv2.INTER_CUBIC)
        out += a*z; tot += a*a; a *= gain
    return out/np.sqrt(tot)

S = lambda a, b, t: (lambda x: x*x*(3-2*x))(np.clip((t-a)/(b-a), 0, 1))
