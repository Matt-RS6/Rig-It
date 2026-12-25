"""Places to spend a day at: the drag strip, the fairground, the campgrounds.
python3 venues.py find   (after stations.py, before city5.py)  ->  venues.json; levels the ground under them and city5.py keeps off
python3 venues.py build  (after street5.py)                     ->  out/rigit_venue_*.mesh, venues.tobj, rigit_venues.as
A venue stands with the middle of its front edge at (x, z); +z in its own frame leads away from the road, x along it."""
import sys, json, pickle, math, os, numpy as np, cv2
from common import *
KINDS = {'dragway': (70, 790), 'fair': (210, 170), 'camp': (72, 56)}                # front, depth
WANT = [  # name, kind, where about, how far from there at most
    ('Calder County Dragway', 'dragway', .528, .668, .045), ('Calder County Fairgrounds', 'fair', .600, .705, .030),
    ('Cascades Camp', 'camp', .790, .374, .022), ('Calder Falls Camp', 'camp', .598, .515, .030), ('Pelican Beach Camp', 'camp', .668, .842, .020), ('Elk Ridge Camp', 'camp', .315, .640, .030),
    ('Sunfield Camp', 'camp', .405, .775, .030), ('Haldane Coast Camp', 'camp', .672, .158, .035), ('Alder Creek Camp', 'camp', .500, .700, .030), ('Dunmore Bay Camp', 'camp', .305, .850, .035),
    ('Timber Gap Camp', 'camp', .684, .298, .040), ('Stony Pass Camp', 'camp', .228, .572, .030), ('Bear Hollow Camp', 'camp', .600, .236, .030), ('Black Sand Camp', 'camp', .118, .420, .040), ('North Cape Camp', 'camp', .300, .127, .040), ('Fern Hollow Camp', 'camp', .752, .345, .030),          # these six: up in the mountains and out on the wild side of the island
    # and these in the middle of nowhere, on the longest stretches of road without a town
    ('Far Shore Camp', 'camp', .152, .239, .030), ('High Meadow Camp', 'camp', .433, .457, .025), ('Lantern Cove Camp', 'camp', .426, .121, .025), ('Long Beach Camp', 'camp', .837, .689, .022), ('Westwind Camp', 'camp', .128, .528, .025),
    ('Old Mill Trail Camp', 'camp', .378, .557, .022), ('Deer Creek Camp', 'camp', .671, .408, .025), ('Two Rocks Camp', 'camp', .207, .158, .030), ('Lost Mile Camp', 'camp', .136, .330, .025), ('Quarry Road Camp', 'camp', .699, .585, .020), ('Tall Pines Camp', 'camp', .510, .502, .022),
    ('Foggy Bottom Camp', 'camp', .687, .493, .022), ('Turtle Pond Camp', 'camp', .652, .762, .020), ('Pilot Hill Camp', 'camp', .583, .832, .020)]
px = W/(N-1)
def poly(O, ex, ez, x0, x1, z0, z1): return np.array([O+ex*x0+ez*z0, O+ex*x1+ez*z0, O+ex*x1+ez*z1, O+ex*x0+ez*z1])
def find():
    R = pickle.load(open('roads5.pkl', 'rb')); H = np.load('height_roads.npy').astype(np.float64); import lots
    hs = lambda q: (lambda i, j, a, b: H[j, i]*(1-a)*(1-b)+H[j, i+1]*a*(1-b)+H[j+1, i]*(1-a)*b+H[j+1, i+1]*a*b)(*(lambda q: (q[:, 0].astype(int), q[:, 1].astype(int), q[:, 0] % 1, q[:, 1] % 1))(np.clip(np.atleast_2d(q)/px, 0, N-1.001)))
    Q = 4.; M = int(W/Q); occ = cv2.resize((H < 2).astype(np.uint8), (M, M), interpolation=cv2.INTER_NEAREST)
    for r in R: cv2.polylines(occ, [np.round(r['xz']/Q*16).astype(np.int32)], False, 1, int(np.ceil((r['width']+2*r['bwidth']+7)/Q)), cv2.LINE_8, 4)
    for s in json.load(open('sites.json')): cv2.circle(occ, (int(s['x']/Q), int(s['z']/Q)), int(60/Q), 1, -1)
    for s in json.load(open('stations.json')): O, ex, ez = lots.frame(s); cv2.fillConvexPoly(occ, np.round(np.array([O+ex*a+ez*b for a, b in ((-26, -20), (26, -20), (26, 28), (-26, 28))])/Q*16).astype(np.int32), 1, cv2.LINE_8, 4)
    def free(P): lo = np.floor(P.min(0)/Q).astype(int)-1; hi = np.ceil(P.max(0)/Q).astype(int)+2; m = np.zeros((hi[1]-lo[1], hi[0]-lo[0]), np.uint8); cv2.fillConvexPoly(m, np.round((P/Q-lo)*16).astype(np.int32), 1, cv2.LINE_8, 4); return not (occ[lo[1]:hi[1], lo[0]:hi[0]] & m).any()
    out = []; keep = H.copy()
    for name, kind, u, v, reach in WANT:
        w, d = KINDS[kind]; C = np.array([u, v])*W; best = None
        for k, r in enumerate(R):
            if r['cls'] in ('interstate', 'ramp') or (r['cls'] != 'state' and (r['zone'] or 0) < (3 if kind != 'fair' else 2)): continue
            if np.linalg.norm(r['xz']-C, axis=1).min() > reach*W: continue
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r['xz'], axis=0), axis=1))]
            for q in np.arange(40, s[-1]-40, 28.):
                p, a, b = (np.array([np.interp(t, s, r['xz'][:, 0]), np.interp(t, s, r['xz'][:, 1])]) for t in (q, q-6, q+6)); far = np.linalg.norm(p-C)
                if far > reach*W: continue
                i = int(np.searchsorted(s, q)); yr = float(np.interp(q, s, r['y']))
                if r['bridge'][max(0, i-1):i+1].any() or (r['jn'] is not None and (np.abs(s[r['jn']]-q) < 32).any()): continue
                t = (b-a)/np.linalg.norm(b-a)
                for side in (1, -1):
                    n0 = np.array([-t[1], t[0]])*side
                    for ang in (0, 12, -12, 25, -25, 40, -40, 55, -55) if kind == 'dragway' else (0, 10, -10, 20, -20):
                        c_, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang)); ez = np.array([n0[0]*c_-n0[1]*s_, n0[0]*s_+n0[1]*c_]); ex = np.array([ez[1], -ez[0]]); gap = r['width']/2+r['bwidth']+9+w/2*abs(s_)
                        O = p+ez*gap/max(.5, abs(c_)); P = poly(O, ex, ez, -w/2, w/2, 0, d)
                        if P.min() < 100 or P.max() > W-100: continue
                        X, Z = np.meshgrid(np.linspace(-w/2, w/2, 5), np.linspace(0, d, 13)); g = hs(np.array([O+ex*x+ez*z for x, z in zip(X.ravel(), Z.ravel())])); y0 = float(np.clip(np.median(g), yr-1.8, yr+1.8)); worst = np.abs(g-y0).max()
                        if g.min() < 2.5 or worst > (9 if kind != 'camp' else 5): continue
                        cost = worst+.4*np.abs(g-y0).mean()+far/(reach*W)*3+abs(ang)*.03
                        if best is not None and cost >= best[0]: continue
                        if free(P): best = (cost, O, ex, ez, y0, k, float(q), p, yr, worst)
        if best is None: print('  no room for', name); continue
        cost, O, ex, ez, y0, k, q, p, yr, worst = best; P = poly(O, ex, ez, -w/2, w/2, 0, d); lo, hi = P.min(0)-90, P.max(0)+90; i0, j0 = np.maximum((lo/px).astype(int), 0); i1, j1 = np.minimum((hi/px).astype(int)+2, N); jj, ii = np.mgrid[j0:j1, i0:i1]; X = np.stack([ii*px, jj*px], -1)-O; a = X@ex; b = X@ez
        dd = np.hypot(np.maximum(np.abs(a)-w/2-7, 0), np.maximum(np.maximum(-b-7, b-d-7), 0)); blend = 55 if kind == 'dragway' else 34; e = np.clip(1-dd/blend, 0, 1); e = e*e*(3-2*e)
        near = np.load('keepmask.npy' if os.path.exists('keepmask.npy') else 'roadmask.npy')[j0:j1, i0:i1] > 0; e = np.where(near, 0, e); H[j0:j1, i0:i1] = H[j0:j1, i0:i1]*(1-e)+(y0-.12)*e
        cv2.fillConvexPoly(occ, np.round(P/Q*16).astype(np.int32), 1, cv2.LINE_8, 4)
        out.append(dict(name=name, kind=kind, x=float(O[0]), z=float(O[1]), y=y0, ex=ex.tolist(), ez=ez.tolist(), w=w, d=d, road=int(k), at=q, px=float(p[0]), pz=float(p[1]), py=yr)); print('  %-26s at %.4f %.4f on %s, %.1f m at worst from the land' % (name, O[0]/W, O[1]/W, R[k]['name'], worst))
    json.dump(out, open('venues.json', 'w'), indent=1); np.save('height_roads.npy', H.astype(np.float32))
if __name__ == '__main__':
    if sys.argv[1] == 'find': find()
    else: import venue_models; venue_models.build()
