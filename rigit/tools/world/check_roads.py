"""Checks that the ground never pokes up through a road surface (both edges and the centre of every point)."""
import json, numpy as np, re
from common import *
H = np.load('height_roads.npy'); px = W/(N-1)
def hs(x, z):
    i = np.clip(x/px, 0, N-1.001); j = np.clip(z/px, 0, N-1.001); i0 = i.astype(int); j0 = j.astype(int); fi = i-i0; fj = j-j0
    return H[j0,i0]*(1-fi)*(1-fj)+H[j0,i0+1]*fi*(1-fj)+H[j0+1,i0]*(1-fi)*fj+H[j0+1,i0+1]*fi*fj
pts = []
for l in open('roads.tobj'):
    p = l.strip().split(',')
    if len(p) == 10 and p[9].strip() != 'both': pts.append([float(p[0]), float(p[1]), float(p[2]), float(p[4]), float(p[6])])
P = np.array(pts); bad = 0; worst = 0
for side in (-0.5, 0, 0.5):
    a = np.radians(P[:,3]); nx, nz = np.sin(a), np.cos(a)          # road's sideways direction for yaw a
    x = P[:,0] + nx*P[:,4]*side*0.95; z = P[:,2] + nz*P[:,4]*side*0.95
    d = hs(x, z) - (P[:,1]-0.05)
    bad += (d > 0.05).sum(); worst = max(worst, d.max())
print('%d road points checked x3; %d samples with ground above the surface; worst %.2f m' % (len(P), bad, worst))
