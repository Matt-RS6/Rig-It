#!/usr/bin/env python3
"""Where cars stand parked: rigit/content/world/rigit_parked.bin, read by source/main/gameplay/Parked.cpp.

From what the world tools left in the folder of the last build: the numbered spaces (parking.pkl), the painted bays in front of stores (their lines are in city5.pkl)
and the driveways of the houses (drives.pkl). One record per place, 16 bytes: x, y, z, then which way the nose points (0..255), what kind of place it is, the building it
belongs to (two bytes).
Run it after the world was built:  build_parked.py <folder of the world build>"""
import json, math, os, pickle, struct, sys
import numpy as np
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE+'/../../content/world/rigit_parked.bin'; sys.path.insert(0, HERE+'/../world')
import sheets5
HOME, STORE, GARAGE, DRIVE = 0, 1, 2, 3; OFF = 50.03
rec = []; n_ = 0
def put(x, y, z, deg, kind, b): rec.append((x, y+OFF, z, int(round(deg/360*256)) & 255, kind, b & 65535))
taken = set()
for b, (tag, sp) in enumerate(pickle.load(open(W+'/parking.pkl', 'rb'))):
    low = min(q[1] for q in sp); g = [q for q in sp if q[1] < low+.5]; mine = g[len(g)//2]        # the one that belongs to the player, if he lives there
    floors = max(q[1] for q in sp) > low+2
    for i, q in enumerate(sp):
        if q is mine or tag == "town" and i % 2 == 0: continue        # the first of every pair is inside the garage
        put(q[0], q[1], q[2], q[3], GARAGE if floors else HOME, b)
print(len(rec), 'numbered')
tiles = pickle.load(open(W+'/city5.pkl', 'rb'))[0]; PAINT = sheets5.MAT.index('paint') if isinstance(sheets5.MAT, (list, tuple)) else list(sheets5.MAT).index('paint'); b = 3000; from collections import Counter; gaps = Counter()
have = {(round(r[0]/2), round(r[2]/2)) for r in rec}
for key, t in tiles.items():
    c = np.array([(key[0]+.5)*1024, (key[1]+.5)*1024])
    for M, G, U in t['q']+t['d']:
        q = G[M == PAINT]
        if len(q) < 3: continue
        L = []
        for p in q:
            a = (p[0]+p[1])/2; e = (p[2]+p[3])/2; w = np.linalg.norm(p[0]-p[1]); l = np.linalg.norm(e-a)
            if w > l: a, e = (p[1]+p[2])/2, (p[3]+p[0])/2; w, l = l, w
            if w < .2 and 4 < l < 7 and abs(a[1]-e[1]) < .1: L.append((a, e))
        if len(L) < 3: continue
        b += 1; mid = np.array([(a+e)/2 for a, e in L]); used = 0
        for i in range(len(L)):
            d = (L[i][1]-L[i][0]); d = d/np.linalg.norm(d); s = np.array([-d[2], 0, d[0]])
            for j in range(len(L)):
                v = mid[j]-mid[i]; k = v@s
                if 2.4 < k < 3.1 and abs(v@d) < .3 and abs(v[1]) < .1:
                    m = (mid[i]+mid[j])/2; x, z = m[0]+c[0], m[2]+c[1]; near = any((round(x/2)+u, round(z/2)+w) in have for u in (-1, 0, 1) for w in (-1, 0, 1)); gaps['old' if near else 'new'] += 1
                    if not near: put(x, m[1]-.1, z, math.degrees(math.atan2(d[0], d[2]))+(180 if (i*7+b) % 5 == 0 else 0), STORE, b); used += 1
                    break
print(gaps)
HOMES = [(l['x'], l['z']) for l in json.load(open(W+'/homes.json'))]; H = np.array(HOMES)
for D in pickle.load(open(W+'/drives.pkl', 'rb')):
    O, ex, ez, y, W_ = D[3], D[4], D[5], D[6], D[7]
    for x0, x1, z, dy, mat in W_:
        if not (2.6 < x1-x0 < 4.5): continue
        x = (x0+x1)/2; p = O+ex*x+ez*3.; q = (round(p[0]/2), round(p[1]/2))
        if any((q[0]+u, q[1]+w) in have for u in (-2, -1, 0, 1, 2) for w in (-2, -1, 0, 1, 2)): continue
        if np.min(np.hypot(H[:, 0]-p[0], H[:, 1]-p[1])) < 25: continue
        b += 1; n_ += 1; put(p[0], y+.05, p[1], math.degrees(math.atan2(ez[0], ez[1])), DRIVE, b)
print(n_, 'driveways'); rec.sort(key=lambda r: (int(r[0]//128), int(r[2]//128)))
open(OUT, 'wb').write(struct.pack('<4sI', b'PARK', len(rec))+b''.join(struct.pack('<3fBBH', *r) for r in rec)); print(len(rec), 'places,', os.path.getsize(OUT)//1024, 'KB')
