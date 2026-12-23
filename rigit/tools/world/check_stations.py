"""Measures every gas station in the finished map (rigit/content/world): python3 check_stations.py
Lot flush with the road at both driveways, land just below the lot everywhere, solid shop, pumps and posts, free lanes in between."""
import numpy as np, json, math, re, sys, os
from common import *
import lots, ogremesh
MAP = RIGIT+'/rigit/content/world/'; px = W/(N-1); TOP = float(re.search(r'WorldSizeY=(\d+)', open(MAP+'rigit_world.otc').read()).group(1)); H = np.fromfile(MAP+'rigit_world.raw', '<u2').reshape(N, N)/65535.*TOP
def hs(p): q = np.clip(np.atleast_2d(p)/px, 0, N-1.001); i = q[:, 0].astype(int); j = q[:, 1].astype(int); a = q[:, 0]-i; b = q[:, 1]-j; return H[j, i]*(1-a)*(1-b)+H[j, i+1]*a*(1-b)+H[j+1, i]*(1-a)*b+H[j+1, i+1]*a*b
import world_surfaces as WS
S = WS.Surfaces(MAP); T = open(MAP+'rigit_world.tobj').read().split('\n'); bad = 0; worst = [0, 0, 0]; boxes = WS.boxes(MAP, T)
for l in T:
    if 'rigit_gas_station station_' not in l: continue
    q = [v.strip() for v in l.split(',')]; s = dict(x=float(q[0]), z=float(q[2]), yaw=float(q[4])); y = float(q[1]); O, ex, ez = lots.frame(s); nm = q[6].split()[1]; at = lambda x, z: O+ex*x+ez*z; prob = []
    # out of both driveways to the lane of the road: steps along the way
    step = 0
    for x in (-15, -12.5, -10, 10, 12.5, 15):
        P = np.array([at(x, z) for z in np.arange(-26, -4, .1)]); h = S.at(P, y+1.5); h = np.maximum(np.where(np.isnan(h), -1e9, h), hs(P)); step = max(step, np.abs(np.diff(h)).max())
    G = np.array([at(x, z) for x in np.arange(-18.5, 19, 1.) for z in np.arange(-15, 20.6, 1.)]); g = hs(G); top = S.at(G, y+1.5, 'rigit_gas_lot'); d = top-g; rd = S.at(np.array([at(0, z) for z in (-24, -23)]), y+3)
    if step > .04: prob.append('step of %.2f m in a driveway' % step)
    if np.isnan(top).any(): prob.append('hole in the lot')
    if np.nanmin(d) < .01: prob.append('land sticks out %.2f m' % -np.nanmin(d))
    if np.nanmax(d) > 1.2: prob.append('lot hangs %.2f m over the land' % np.nanmax(d))
    inside = lambda x, z, h: any(b[0]-b[3] < x*1. < b[0]+b[3] for b in ()) or WS.in_box(boxes, at(x, z), y+h)
    for what, x, z in (('shop', 0, 12), ('pump', -4, -3), ('pump', 4, -3), ('post', -9.6, -6), ('post', 9.6, -6), ('post', -9.6, 0), ('post', 9.6, 0)):
        if not inside(x, z, .8): prob.append(what+' not solid')
    for x, z in [(a, b) for a in (-14, -12, -8.4, -5.6, -1.5, 0, 1.5, 5.6, 8.4, 12, 14) for b in (-14, -10, -6, -3, 0, 3)]:
        if inside(x, z, .8): prob.append('something in the way at %.0f, %.0f' % (x, z)); break
    worst = [max(worst[0], step), max(worst[1], float(np.nanmax(d))), min(worst[2], float(np.nanmin(d)))]; bad += bool(prob)
    if prob or '-v' in sys.argv: print(nm, 'step %.3f, land %.2f..%.2f under the lot, road %+.2f' % (step, np.nanmin(d), np.nanmax(d), np.nanmean(rd)-y), '; '.join(prob) or 'good')
print('stations with a problem: %d; largest step %.3f m, land at most %.2f m and at least %.2f m under the lot' % (bad, worst[0], worst[1], worst[2]))
sys.exit(bad > 0)
