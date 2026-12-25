"""Terrain v4: eroded relief + Fuji-style volcano with a long foot, rugged north/west coast,
Calder Gorge, river, terrain-following lakes, flattened towns."""
import numpy as np, cv2, math
from common import *
v, u = (np.mgrid[0:N, 0:N]/(N-1)).astype(np.float32)
px = W/(N-1)
R = 1024
up = lambda a: cv2.resize(a.astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC)

# island shape (same warp as the erosion run, so the coast matches)
def bigR(seed, cells):
    z = np.random.default_rng(seed).standard_normal((cells, cells)).astype(np.float32); return up(cv2.resize(z, (R, R), interpolation=cv2.INTER_CUBIC))
U = u + bigR(1, 3)*0.010; V = v + bigR(2, 3)*0.010
ang = np.arctan2(-(V-ISLAND_C[1]), U-ISLAND_C[0])
rr = np.vectorize(island_r)(ang).astype(np.float32) + bigR(3, 7)*0.012
ocean = np.hypot(U-ISLAND_C[0], V-ISLAND_C[1]) > rr
d_coast = cv2.distanceTransform((~ocean).astype(np.uint8), cv2.DIST_L2, 5)*px
d_sea = cv2.distanceTransform(ocean.astype(np.uint8), cv2.DIST_L2, 5)*px

# eroded relief: valleys that drain to the sea, rugged north/west ranges
rel = up(cv2.GaussianBlur(np.load('relief.npy'), (0, 0), 1.3))*2.4
area = up(np.log10(np.maximum(np.load('relief_area.npy'), 1)))

# Mount Utica: concave cone with a long foot that grades down to the sea
dist = np.hypot(U-PEAK[0], V-PEAK[1]); th = np.arctan2(V-PEAK[1], U-PEAK[0])
cone = PEAK_H*np.exp(-(dist/0.145)**1.12)
warp = fbm(31, 6, 4, 0.5)*0.9
g1 = (0.5+0.5*np.cos(th*46 + warp*6.0))**8; g2 = (0.5+0.5*np.cos(th*113 + warp*9.0 + 1.3))**10
fade = S(0.012, 0.04, dist)*S(0.30, 0.12, dist)
cone -= (g1*34 + g2*14)*fade*(0.6+0.4*np.abs(fbm(32, 10, 3)))
cone -= np.exp(-(dist*W/260)**2)*140                                     # summit crater
h = cone*S(0, 3400, d_coast) + rel*(1-0.6*np.exp(-(dist/0.12)**2))      # the cone eases down over the last 3 km to the sea

# Calder Gorge between the volcano and Haldane Ridge
d_main = dist_to_lines([spline(GORGE, 25)])
wq = np.clip(d_main-155, 0, None)/80 + fbm(42, 30, 3)*0.25*np.clip((d_main-155)/200, 0, 1)
h = np.minimum(h, np.where(d_main < 2500, 8.0 + np.clip(wq, 0, None)**1.7*70, 1e9))
# side canyon: its floor climbs gently from the gorge floor up to the plateau (a real side valley,
# not a dead end), so a road can follow it out at highway grade
sc = spline(GORGE_SOUTH, 25)
sc_s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sc, axis=0), axis=1))]
from scipy.spatial import cKDTree
_t = cKDTree(sc); _d, _k = _t.query(np.stack([(u*W).ravel(), (v*W).ravel()], 1), distance_upper_bound=2500); _k = np.minimum(_k, len(sc)-1); _d = _d.reshape(u.shape); _s = sc_s[_k].reshape(u.shape)
end_h = float(h[int(sc[-1,1]/(W/(N-1))), int(sc[-1,0]/(W/(N-1)))])
floor = 8.0 + _s*0.052                     # meets the plateau at the interchange
wq2 = np.clip(_d-120, 0, None)/70
h = np.minimum(h, np.where(_d < 2000, floor + wq2**1.6*60, 1e9))
d_gorge = np.minimum(d_main, _d)

# river valley (outside the gorge) and channel
d_river = dist_to_lines([spline(RIVER, 25), spline(SOUTH_BRANCH, 25)])
basin = np.exp(-(d_river/1400)**2)*S(1500, 3500, d_gorge)
h = h*(1-0.97*basin) + 3.0*basin

# lakes: let the water find its own shoreline along the terrain's contours
hs = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 6)
lakes_all = np.zeros((N, N), bool)
highland_lakes = []
land_ok = (d_coast > 1200).astype(np.uint8)
base_ok = lambda name: name != 'Lake Ashby'    # Ashby may wander further to find low ground
for i, (name, (lu, lv, ru, rv)) in enumerate(LAKES.items()):
    target = math.pi*ru*rv*W*W
    ci, cj = int(lu*(N-1)), int(lv*(N-1)); win = 700
    j0, i0 = max(cj-win, 0), max(ci-win, 0); sub = hs[j0:cj+win, i0:ci+win]
    # start from the lowest ground near the chosen spot, then raise the water until it covers the area
    r_ = 200 if base_ok(name) else 400; blk = sub[cj-j0-r_:cj-j0+r_, ci-i0-r_:ci-i0+r_].copy()
    blk[land_ok[j0+cj-j0-r_:j0+cj-j0+r_, i0+ci-i0-r_:i0+ci-i0+r_] == 0] = 1e9     # stay inland
    mj, mi = np.unravel_index(np.argmin(blk), blk.shape)
    sj, si = cj-j0-r_+mj, ci-i0-r_+mi; base = sub[sj, si]; level = base; region = None
    highland = base > 12            # above sea level: gets its own water surface instead of the sea-level plane
    for step in range(400):
        m = (sub < level+0.25).astype(np.uint8); n, lab = cv2.connectedComponents(m)
        reg = lab == lab[sj, si]
        if region is None and reg.sum()*px*px > 1.6*target:
            # flat ground: keep a ragged patch of the right size around the start point
            yy, xx = np.mgrid[0:reg.shape[0], 0:reg.shape[1]]
            rad = math.sqrt(target/math.pi)/px; rag = cv2.resize(np.random.default_rng(60+i).standard_normal((24, 24)).astype(np.float32), (reg.shape[1], reg.shape[0]), interpolation=cv2.INTER_CUBIC)
            reg = reg & (np.hypot(yy-sj, xx-si) < rad*(1+0.35*rag))
            region = reg; break
        if region is not None and (reg.sum()*px*px > 1.6*target or level-base > 25 or reg[[0, -1], :].any() or reg[:, [0, -1]].any()): break
        region = reg; level += 0.25
        if reg.sum()*px*px >= target: break
    lake = np.zeros((N, N), bool); lake[j0:j0+region.shape[0], i0:i0+region.shape[1]] = region
    if highland:
        depth = cv2.distanceTransform(lake.astype(np.uint8), cv2.DIST_L2, 5)*px
        h = np.where(lake, np.minimum(h, level - 0.6 - np.minimum(depth*0.05, 6)), h)
        highland_lakes.append(dict(name=name, level=float(level), mask=lake))
    else:
        dl = cv2.distanceTransform((~lake).astype(np.uint8), cv2.DIST_L2, 5)*px
        h = h - level*S(1200 + 30*level, 0, dl)                   # this contour becomes the waterline at sea level
        h = np.where(lake, np.minimum(h, -1.5 - (level-hs)*0.8), h)
    if not highland: lakes_all |= lake
    print(name, 'level %.1f m, %.2f km2 (wanted %.2f)' % (level, lake.sum()*px*px/1e6, target/1e6))

# towns sit on flatter ground (not inside the gorge)
k = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 150)
for name, (cu_, cv_, kind, r) in CITIES.items():
    w = S(1.4, 0.7, np.hypot(U-cu_, V-cv_)/r)*S(150, 450, d_gorge)
    h = h*(1-0.85*w) + np.clip(k, 6, 40 if kind != 'town' else 1200)*0.85*w

# shoreline: beaches on low coasts, rocky drops where the ground is high (north and west)
high = S(60, 260, h)
h = np.where(d_coast < 260, h*(high*S(0, 260, d_coast)**0.6) + (1-high)*np.minimum(h, 1.2+d_coast*0.03), h)
h = np.maximum(h, np.where(ocean | lakes_all, -999, 0.9))
h = np.where(ocean, -2.5-np.minimum(d_sea*0.03, 45), h)
# river channel
hw = np.where(np.hypot(U-0.84, V-0.515) < 0.05, 55.0, 36.0)
ch = S(hw+70, hw, d_river); h = h*(1-ch) + (-4.5)*ch; h = np.where(d_river < hw, -4.5, h)

h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 0.7)
np.save('height.npy', h.astype(np.float32))
np.save('masks.npy', np.stack([ocean, h < 0, d_river < hw]).astype(np.uint8))
import pickle; pickle.dump([dict(name=l['name'], level=l['level'], idx=np.flatnonzero(l['mask'])) for l in highland_lakes], open('highland_lakes.pkl', 'wb'))
np.save('coastdist.npy', d_coast.astype(np.float32)); np.save('gorge_d.npy', d_gorge.astype(np.float32))
print('height range %.1f .. %.1f m' % (h.min(), h.max()))
