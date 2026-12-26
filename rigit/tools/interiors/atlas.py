"""The surfaces of everything indoors, 4 x 4 of them in one grey picture (middle grey leaves a colour as it is).  python3 atlas.py OUT.png"""
import sys, math
import numpy as np
from PIL import Image
from scipy import ndimage
TILES = ['plain', 'wood', 'cloth', 'metal', 'plaster', 'carpet', 'tile', 'plank', 'brick', 'concrete', 'leaf', 'paper', 'marble', 'rubber', 'boards', 'sheet']; N = 256
R = np.random.default_rng(11); y, x = np.mgrid[0:N, 0:N]/N
def noise(cx, cy, k=1.):
    g = R.random((cy, cx)); i, j = np.arange(N)*cx/N, np.arange(N)*cy/N; return ndimage.map_coordinates(np.pad(g, 2, mode='wrap'), np.meshgrid(j+2, i+2, indexing='ij'), order=3)*k-.5*k
def fine(s, k): q = ndimage.gaussian_filter(R.random((N, N)), s, mode='wrap'); return (q-q.mean())/q.std()*k
def grain(): d = noise(3, 9, 1.)+.5*noise(7, 24, 1.); return .045*np.sin((y*26+d*5)*2*math.pi)*(.5+noise(4, 6, 1.))+ndimage.gaussian_filter1d(fine(.6, .05), 14, axis=1, mode='wrap')*1.6+.05*noise(2, 8, 1.)
def edge(w, *lines): return sum(np.exp(-(np.minimum(np.abs(q-a), 1-np.abs(q-a))/w)**2) for q, a in lines)
T = dict(plain=.5+fine(1.2, .008)+.02*noise(5, 5), wood=.5+grain(), metal=.5+ndimage.gaussian_filter1d(fine(.5, .06), 20, axis=1, mode='wrap')*1.5+.03*noise(3, 3), plaster=.5+fine(1.1, .013)+.008*noise(9, 9), concrete=.5+fine(1., .025)+.05*noise(7, 7)+.04*noise(23, 23), rubber=.5+fine(.8, .02), sheet=.5+.04*np.sin(x*2*math.pi*8)+fine(1.5, .01))
w = np.sin(x*2*math.pi*32)*np.sin(y*2*math.pi*32); T['cloth'] = .5+.055*w+fine(1., .02)+.04*noise(9, 9); T['carpet'] = .5+fine(.9, .06)+.04*noise(8, 8)
m = np.abs(noise(4, 4)+.6*noise(9, 9)+.3*noise(21, 21)); T['marble'] = .53-.16*np.exp(-(m/.035)**2)+.04*noise(5, 5); T['tile'] = np.clip(.51+.03*noise(4, 4)-.26*edge(.013, (x, 0), (y, 0))+.05*(1-y)-.02, 0, 1)
T['plank'] = .51+grain()-.25*edge(.012, (y, 0))-.16*edge(.003, (x, 0)); q = (y*5) % 1; T['boards'] = .51+grain()*.9-.22*np.exp(-(np.minimum(q, 1-q)/.05)**2)
row = np.floor(y*8); u = (x*4+.5*(row % 2)) % 1; v = (y*8) % 1; k = np.floor(x*4+.5*(row % 2)) % 4; tone = (np.sin(k*12.9+row*78.2)*43758.5) % 1; mo = np.maximum(np.exp(-(np.minimum(v, 1-v)/.07)**2), np.exp(-(np.minimum(u, 1-u)/.035)**2)); T['brick'] = (.44+.13*tone+fine(1., .02))*(1-mo)+.70*mo
T['leaf'] = .5+fine(1.5, .03)-.10*np.exp(-((x-.5)/.03)**2)-.05*np.maximum(0, np.sin((y*7+np.abs(x-.5)*5)*2*math.pi))**6; li = np.floor(y*14); T['paper'] = .53-.12*((y*14 % 1 < .42) & (x > .1) & (x < .55+.35*((np.sin(li*91.7)*437.5) % 1)) & (li > 1) & (li < 12))+fine(1.2, .008)
def main(out):
    P = np.zeros((4*N, 4*N))
    for i, n in enumerate(TILES): P[i//4*N:i//4*N+N, i % 4*N:i % 4*N+N] = T[n]-(T[n].mean()-.5)*(n not in ('brick',))
    Image.fromarray((np.clip(P, 0, 1)*255).astype('uint8')).save(out, optimize=True)
if __name__ == '__main__': main(sys.argv[1])
