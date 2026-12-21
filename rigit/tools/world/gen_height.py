import numpy as np, cv2, math
from common import *
v, u = (np.mgrid[0:N, 0:N]/(N-1)).astype(np.float32)
wu = fbm(1, 3, 4)*0.010; wv = fbm(2, 3, 4)*0.010
U, V = u+wu, v+wv
px = W/(N-1)

# --- island ---
ang = np.arctan2(-(V-ISLAND_C[1]), U-ISLAND_C[0])           # 0 = east, counter-clockwise, north up
rr = np.vectorize(island_r)(ang).astype(np.float32) + fbm(3, 7, 4)*0.012
rad = np.hypot(U-ISLAND_C[0], V-ISLAND_C[1])
ocean = rad > rr
d_coast = cv2.distanceTransform((~ocean).astype(np.uint8), cv2.DIST_L2, 5)*px
d_sea = cv2.distanceTransform(ocean.astype(np.uint8), cv2.DIST_L2, 5)*px

# --- water features ---
d_river = dist_to_lines([spline(RIVER, 25), spline(SOUTH_BRANCH, 25)])
lake_d = np.full((N,N), 1e9, np.float32)
for i,(name,(lu,lv,ru,rv)) in enumerate(LAKES.items()):
    r = np.sqrt(((U-lu)/ru)**2+((V-lv)/rv)**2) + fbm(20+i, 8, 3)*0.12
    lake_d = np.minimum(lake_d, (r-1)*min(ru,rv)*W)

# --- relief: hills everywhere, mountains in the middle ---
inland = S(0, 5000, d_coast)                              # 0 at the coast, 1 five km in
hills = 35 + 70*fbm(4, 6, 5, 0.55) + 55*np.abs(fbm(6, 10, 4, 0.5))
h = 6 + inland*(45 + np.maximum(hills, 0))
# Mount Rigby: one big stratovolcano. Smooth concave cone, gullies down the upper slopes,
# a summit crater, and forested foothill ridges round its base.
dx, dz = U-PEAK[0], V-PEAK[1]
dm = np.hypot(dx, dz)/MOUNTAIN_R                          # 0 summit .. 1 foot
th = np.arctan2(dz, dx)
cone = PEAK_H*np.clip(1-dm, 0, 1)**1.75
# gullies: many fine ravines running down the fall line, deepest on the upper-middle slopes
warp = fbm(31, 6, 4, 0.5)*0.9
g1 = (0.5+0.5*np.cos(th*46 + warp*6.0))**8
g2 = (0.5+0.5*np.cos(th*113 + warp*9.0 + 1.3))**10
fade = np.clip(dm/0.08, 0, 1)*np.clip((0.75-dm)/0.4, 0, 1)
cone -= (g1*55 + g2*22)*fade*(0.6+0.4*np.abs(fbm(32, 10, 3)))
crater = np.exp(-(np.hypot(dx, dz)*W/260)**2); cone -= crater*140
foot = S(0.6, 0.95, dm)*S(1.55, 1.0, dm)                  # foothill ridge belt round the base
h = np.maximum(h, 0) + cone + foot*np.maximum(hills, 0)*1.6
# Haldane Ridge, an older and more worn volcano across the gorge
ru, rv, rr_, rh = RIDGE
dr_ = np.hypot(U-ru, V-rv)/rr_
h = h + rh*np.clip(1-dr_, 0, 1)**1.4*(0.75+0.25*(1-np.abs(fbm(41, 9, 4, 0.55))))
# Calder Gorge: carve a deep, steep-walled canyon down to sea level between the two
d_gorge = dist_to_lines([spline(GORGE, 25)])
floor = 8.0
wq = np.clip(d_gorge-155, 0, None)/80 + fbm(42, 30, 3)*0.25*np.clip((d_gorge-155)/200, 0, 1)
wall = np.clip(wq, 0, None)**1.7*70             # near-vertical rock walls once clear of the floor
h = np.minimum(h, np.where(d_gorge < 2500, floor + wall, 1e9))
np.save('gorge_d.npy', d_gorge.astype(np.float32))
# river valley cut down to sea level, lakes in their basins
gz = dist_to_lines([spline(GORGE, 25)])
basin = np.exp(-(d_river/1200)**2)*S(1500, 3500, gz); h = h*(1-0.9*basin) + 3.5*basin   # no wide valley inside the gorge
low = S(2200, 0, lake_d); h = h*(1-0.92*low) + 2.0*low

# cities sit on flatter ground
k = cv2.GaussianBlur(h.astype(np.float32), (0,0), 150)
for name,(cu_,cv_,kind,r) in CITIES.items():
    w = S(1.4, 0.7, np.hypot(U-cu_, V-cv_)/r)*S(150, 450, d_gorge)   # towns don't fill in the gorge
    h = h*(1-0.85*w) + np.minimum(k, 40 if kind != 'town' else 1200)*0.85*w

# beaches, sea floor
cliff = S(250, 700, h)   # high ground keeps its height to the shore
h = np.where(d_coast < 220, np.minimum(h, (1.2+d_coast*0.03)*(1-cliff) + h*np.minimum(cliff, S(0, 160, d_coast))), h)
h = np.maximum(h, 0.9)
h = np.where(ocean, -2.5-np.minimum(d_sea*0.025, 45), h)
# river channel and lakes
hw = np.where(np.hypot(U-0.84, V-0.515) < 0.05, 55.0, 36.0)
ch = S(hw+70, hw, d_river); h = h*(1-ch) + (-4.5)*ch; h = np.where(d_river < hw, -4.5, h)
lk = S(0, -200, lake_d); h = np.where(lake_d < 300, np.minimum(h, 0.9+np.maximum(lake_d,0)*0.015), h); h = h*(1-lk) + (-7.0)*lk

h = cv2.GaussianBlur(h.astype(np.float32), (0,0), 0.8)
np.save('height.npy', h.astype(np.float32))
np.save('masks.npy', np.stack([ocean, lake_d < 0, d_river < hw]).astype(np.uint8))
np.save('coastdist.npy', d_coast.astype(np.float32))
print('height range %.1f .. %.1f m' % (h.min(), h.max()))
