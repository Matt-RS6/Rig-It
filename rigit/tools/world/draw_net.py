"""draw_net.py <out.png> [x z span]: the road network from above, on the land"""
import pickle, sys
import numpy as np, cv2
from common import W
R = pickle.load(open('roads5.pkl', 'rb')); H = np.load('height.npy'); N = len(H); px = W/(N-1); S = 1500; x, z, span = map(float, sys.argv[2:5]) if len(sys.argv) > 4 else (W/2, W/2, W)
i0, j0, n = int((x-span/2)/px), int((z-span/2)/px), int(span/px); h = cv2.resize(H[max(0, j0):j0+n, max(0, i0):i0+n].astype(np.float32), (S, S)); im = cv2.cvtColor((np.clip(h/400, 0, 1)*110+45).astype(np.uint8), cv2.COLOR_GRAY2BGR); im[h < .5] = (120, 80, 35); k = S/span
for c, col, w in (('street', (190, 190, 190), 8.6), ('arterial', (90, 210, 210), 13), ('state', (60, 160, 240), 8), ('ramp', (230, 80, 230), 5.6), ('interstate', (70, 70, 240), 8)):
    for r in R:
        if r['cls'] == c: cv2.polylines(im, [np.round(((r['xz']-[x, z])*k+S/2)*16).astype(np.int32).reshape(-1, 1, 2)], False, col, max(1, int(w*k)), cv2.LINE_AA, 4)
cv2.imwrite(sys.argv[1], im)
