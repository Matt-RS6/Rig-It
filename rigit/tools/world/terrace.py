"""A little flat ground for towns that had none: Millbrook at the mouth of the gorge, Dunmore, Southport, Elk Ridge."""
import numpy as np, cv2
from common import *
H = np.load('height_v4.npy').astype(np.float64); px = W/(N-1); yy, xx = np.mgrid[0:N, 0:N]*px
def terrace(u, v, r, blend, slope, keep, lo=None):
    d = np.hypot(xx-u*W, yy-v*W); m = d < r; A = np.stack([xx[m]-u*W, yy[m]-v*W, np.ones(m.sum())], 1); land = H[m] > 1.5; c = np.linalg.lstsq(A[land], H[m][land], rcond=None)[0]; g = np.hypot(c[0], c[1])
    if g > slope: c[:2] *= slope/g
    if lo is not None: c[2] = lo
    P = (xx-u*W)*c[0]+(yy-v*W)*c[1]+c[2]; w = np.clip((r+blend-d)/blend, 0, 1); w = w*w*(3-2*w)*(1-keep); T = np.maximum(P, 3.0)
    river = np.clip((H-(-1))/6, 0, 1)                                   # water stays water
    H[:] = np.where(w > 0, H*(1-w*river)+T*w*river, H); print('%.3f,%.3f slope %.3f -> %.3f, height %.0f' % (u, v, g, np.hypot(c[0], c[1]), c[2]))
terrace(.5400, .1330, 430, 420, .045, 0.0, lo=22)
terrace(*CITIES['Dunmore'][:2], 480, 300, .07, .35)
terrace(*CITIES['Southport'][:2], 480, 260, .06, .35)
terrace(*CITIES['Elk Ridge'][:2], 480, 350, .06, .35)
np.save('height.npy', H.astype(np.float32))
