"""Base relief from a stream-power erosion simulation, so valleys drain naturally to the sea."""
import numpy as np, cv2, subprocess
from common import *
R = 1024; px = W/R
v, u = (np.mgrid[0:R, 0:R]/(R-1)).astype(np.float32)
def big(seed, cells):
    z = np.random.default_rng(seed).standard_normal((cells, cells)).astype(np.float32); return cv2.resize(z, (R, R), interpolation=cv2.INTER_CUBIC)
U_ = u + big(1, 3)*0.010; V_ = v + big(2, 3)*0.010
import math
ang = np.arctan2(-(V_-ISLAND_C[1]), U_-ISLAND_C[0]); rr = np.vectorize(island_r)(ang).astype(np.float32) + big(3, 7)*0.012
ocean = np.hypot(U_-ISLAND_C[0], V_-ISLAND_C[1]) > rr
d_coast = cv2.distanceTransform((~ocean).astype(np.uint8), cv2.DIST_L2, 5)*px
dist_peak = np.hypot(U_-PEAK[0], V_-PEAK[1])
volcano = np.exp(-(dist_peak/0.20)**1.25)                                   # long, gently flattening foot
ru, rv, rr_, rh = RIDGE
ridge = 0.5*np.exp(-(np.hypot(U_-ru, V_-rv)/0.11)**1.5)
nw = np.clip(S(0.55, 0.25, V_) + S(0.45, 0.15, U_), 0, 1)                  # north and west
rough = np.abs(big(4, 18))*0.6 + np.abs(big(5, 40))*0.4
coastal_ranges = nw*S(9000, 1500, d_coast)*(0.18 + 0.35*rough)
hills = 0.10 + 0.08*np.abs(big(6, 25))
up = np.maximum.reduce([volcano, ridge, coastal_ranges, hills])
up *= S(0, 2200, d_coast)**0.7                                              # everything grades down to sea level at the shore
U = np.where(ocean, -1, up*1.0).astype(np.float32)
K = (np.full((R, R), 2.5e-3, np.float32) * (1 + 1.5*nw*S(2000, 200, d_coast*0+dist_peak*W) ) ).astype(np.float32)
K = np.where(dist_peak < 0.14, K*0.35, K)                                    # young volcanic rock on the cone erodes slowly
h0 = np.where(ocean, 0, np.random.default_rng(7).random((R, R))*2).astype(np.float32)
U.tofile('U.bin'); K.tofile('K.bin'); h0.tofile('h0.bin')
subprocess.run(['./erode', str(R), '400', str(W)], check=True)
h = np.fromfile('h.bin', np.float32).reshape(R, R)
A = np.fromfile('A.bin', np.float32).reshape(R, R)
print('raw eroded max', h.max())
np.save('relief.npy', h); np.save('relief_area.npy', A); np.save('relief_ocean.npy', ocean)
