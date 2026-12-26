"""What kind of water is where, for fishing: -> rigit/scripts/rigit_waters.as.  Run in the world folder, after the heights and lakes are done.
Everything below sea level that reaches the edge of the map is the ocean; its narrow arms inland are rivers; what is cut off from it is a lake."""
import sys, pickle, numpy as np, cv2
from common import *
H = np.load('height_roads.npy', mmap_mode='r')[::2, ::2]; px = W/(N-1)*2; wet = (H < -.25).astype(np.uint8); n = len(H)
r = int(170/px); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)); wide = cv2.morphologyEx(cv2.copyMakeBorder(wet, r, r, r, r, cv2.BORDER_REPLICATE), cv2.MORPH_OPEN, k)[r:-r, r:-r]
_, lab = cv2.connectedComponents(wide); edge = set(lab[0])|set(lab[-1])|set(lab[:, 0])|set(lab[:, -1]); sea = np.isin(lab, list(edge-{0})); near = cv2.dilate(sea.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*int(120/px)+1,)*2)) > 0
kind = np.zeros((n, n), np.uint8); kind[wet > 0] = 1; kind[(wide > 0) & ~sea] = 2; kind[(wet > 0) & near] = 3        # 1 river, 2 lake, 3 ocean
_, lab = cv2.connectedComponents(wet); touch = np.unique(lab[kind == 3]); inland = (wet > 0) & ~np.isin(lab, touch); kind[inland & (kind == 1)] = np.where(cv2.distanceTransform(wet, cv2.DIST_L2, 3)[inland & (kind == 1)] > 0, 2, 2)
M = 128; c = n/M; rows = []
for j in range(M):
    s = ''
    for i in range(M):
        q = kind[int(j*c):int((j+1)*c)+1, int(i*c):int((i+1)*c)+1]; b = np.bincount(q.ravel(), minlength=4); s += '.rls'[0] if b[1:].sum() < 3 else '.rls'[1+int(np.argmax(b[1:]*np.array([3., 1.5, 1.])))]
    rows.append(s)
L = pickle.load(open('highland_lakes.pkl', 'rb')); P = W/(N-1); lakes = []
for q in L: js, is_ = np.divmod(np.asarray(q['idx']), N); lakes.append((q['name'], q['level']-.25+50., is_.min()*P, js.min()*P, is_.max()*P, js.max()*P))
o = ['// Written by rigit/tools/world/waters.py: which water is where. r river, l lake, s ocean; a letter is %.0f m; sea level is 50' % (W/M), 'const float WATER_CELL = %.3ff;' % (W/M), 'const array<string> WATER = {'+', '.join('"%s"' % r for r in rows)+'};']
o += ['const array<string> HIGH_LAKE = {'+', '.join('"%s"' % l[0] for l in lakes)+'};', 'const array<float> HIGH_LEVEL = {'+', '.join('%.2ff' % l[1] for l in lakes)+'};', 'const array<vector3> HIGH_LOW = {'+', '.join('vector3(%.0f, 0, %.0f)' % (l[2], l[3]) for l in lakes)+'}, HIGH_UP = {'+', '.join('vector3(%.0f, 0, %.0f)' % (l[4], l[5]) for l in lakes)+'};']
open(sys.argv[1], 'w').write('\n'.join(o)+'\n'); print(M, {k: sum(r.count(k) for r in rows) for k in 'rls.'}, [l[:2] for l in lakes])
if len(sys.argv) > 2: print('\n'.join(r[::2] for r in rows[::4]))
