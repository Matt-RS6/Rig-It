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
dm = np.hypot(U-PEAK[0], V-PEAK[1])/MOUNTAIN_R            # 0 centre .. 1 edge of the mountains
ridge = (1-np.abs(fbm(5, 7, 6, 0.55)))**2
belt = S(1.15, 0.35, dm + fbm(7, 5, 3)*0.15)
h = h + belt*(260 + 520*ridge) + np.exp(-(dm/0.38)**2)*900 + np.exp(-(dm/0.12)**2)*350
# river valley cut down to sea level, lakes in their basins
basin = np.exp(-(d_river/1500)**2); h = h*(1-0.9*basin) + 3.5*basin
low = S(2200, 0, lake_d); h = h*(1-0.92*low) + 2.0*low

# cities sit on flatter ground
k = cv2.GaussianBlur(h.astype(np.float32), (0,0), 150)
for name,(cu_,cv_,kind,r) in CITIES.items():
    w = S(1.4, 0.7, np.hypot(U-cu_, V-cv_)/r)
    h = h*(1-0.85*w) + np.minimum(k, 40 if kind != 'town' else 400)*0.85*w

# beaches, sea floor
h = np.where(d_coast < 220, np.minimum(h, 1.2+d_coast*0.03), h)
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
