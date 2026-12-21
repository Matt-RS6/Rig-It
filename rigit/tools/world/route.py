"""Terrain-aware routing: runs pathfind.c for a road through its waypoints and returns a smooth polyline
with per-point kinds (0 road, 1 tunnel, 2 viaduct)."""
import numpy as np, subprocess, os, cv2, math
from common import *
H0 = np.load('height.npy')
def _grid(C, blur_m):
    # grade is judged on the land smoothed over blur_m: small bumps are cut and filled, sustained climbs are not
    k = int(C/(W/(N-1))+0.5); M = int(W/C)
    g = cv2.GaussianBlur(H0.astype(np.float32), (0, 0), blur_m/(W/(N-1)))[::k, ::k][:M, :M]
    g.astype(np.float32).tofile(f'pf_h{int(C)}_{int(blur_m)}.f32'); return M
GRID = {}
def _noise(seed, M):
    g = np.random.default_rng(seed); n = np.zeros((M, M), np.float32)
    for cells, amp in ((40, 0.07), (14, 0.04)):
        r = g.random((M//cells+2, M//cells+2)).astype(np.float32)
        n += cv2.resize(r, (M, M), interpolation=cv2.INTER_CUBIC)*amp
    return np.clip(n, 0, None)
PRESET = {
    'interstate': dict(cell=64, blur=150, smax=0.06, turn=2, turn_w=0.6, slope_w=1.5, side_w=1.0, tunnels=1, viaducts=1, tunnel_f=6, tunnel_fix=1500, viaduct_f=4.0, viaduct_max=800, cover=16, kmax=30),
    'mountain_interstate': dict(cell=64, blur=150, smax=0.07, turn=2, turn_w=0.6, slope_w=1.5, side_w=1.0, tunnels=1, viaducts=1, tunnel_f=2.4, tunnel_fix=2500, viaduct_f=4.0, viaduct_max=800, cover=16, kmax=30),
    'state':      dict(cell=32, blur=70, smax=0.08, turn=3, turn_w=0.25, slope_w=2.0, side_w=1.0, tunnels=1, viaducts=1, tunnel_f=7, tunnel_fix=1500, viaduct_f=4.5, viaduct_max=500, cover=16, kmax=35),
    'connector':  dict(cell=32, blur=70, smax=0.08, turn=3, turn_w=0.25, slope_w=2.0, side_w=1.0, tunnels=0, viaducts=1, viaduct_f=4.5, viaduct_max=300, kmax=20),
    'mountain':   dict(cell=32, blur=220, smax=0.08, turn=5, turn_w=0.12, slope_w=1.2, side_w=0.6, tunnels=0, viaducts=0, kmax=20),
}
def route(name, waypoints_m, preset, seed=1, extra=None):
    P_ = dict(PRESET[preset]); C = float(P_.pop('cell')); B = int(P_.pop('blur'))
    if (C, B) not in GRID: GRID[(C, B)] = _grid(C, B)
    M = GRID[(C, B)]
    X = _noise(seed, M) if extra is None else extra
    X.astype(np.float32).tofile('pf_x.f32')
    open('pf_p.txt', 'w').write('\n'.join(f'{k} {v}' for k, v in P_.items()))
    open('pf_w.txt', 'w').write('\n'.join(f'{x:.1f} {z:.1f}' for x, z in waypoints_m))
    r = subprocess.run(['./pathfind', str(M), str(C), f'pf_h{int(C)}_{B}.f32', 'pf_x.f32', 'pf_p.txt', 'pf_w.txt', 'pf_o.txt'], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr)
    cells = []; fails = 0
    for l in open('pf_o.txt'):
        if l.startswith('FAIL'): fails += 1; continue
        i, j, t = map(int, l.split()); cells.append((i*C, j*C, t))
    print(f'  {name}: {len(cells)} cells, {fails} failed legs; ' + r.stderr.strip().replace('\n', '; ')[:300])
    return np.array(cells, np.float64), fails

def smooth_path(cells, step):
    """Round off the grid into a flowing line; tunnel and viaduct spans stay straight."""
    P = cells[:, :2]; T = cells[:, 2].astype(int)
    # a tunnel/viaduct jump lands on its end cell: mark the span between previous point and it
    pts = [P[0]]; kinds = [0]
    for k in range(1, len(P)):
        if T[k] in (1, 2):
            n = max(2, int(np.linalg.norm(P[k]-P[k-1])/step))
            for t in np.linspace(0, 1, n+1)[1:]:
                pts.append(P[k-1]*(1-t)+P[k]*t); kinds.append(T[k])
        else:
            pts.append(P[k]); kinds.append(0)
    P = np.array(pts); K = np.array(kinds)
    # Chaikin on the open-road runs only (keeps spans and their portals in place)
    for _ in range(3):
        Q = [P[0]]; KQ = [K[0]]
        for a in range(len(P)-1):
            if K[a] == 0 and K[a+1] == 0:
                Q += [0.75*P[a]+0.25*P[a+1], 0.25*P[a]+0.75*P[a+1]]; KQ += [0, 0]
            else:
                Q.append(P[a+1]); KQ.append(K[a+1])
        Q.append(P[-1]); KQ.append(K[-1]); P = np.array(Q); K = np.array(KQ)
    # resample to the road step, carrying the kind
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(d[-1]/step)+1); t = np.linspace(0, d[-1], n)
    xz = np.stack([np.interp(t, d, P[:,0]), np.interp(t, d, P[:,1])], 1)
    kind = K[np.clip(np.searchsorted(d, t), 0, len(K)-1)]
    return xz, kind
