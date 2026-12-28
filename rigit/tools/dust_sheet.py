"""Draws resources/particles/rigit_dust.png, the one picture of everything in source/main/gfx/GroundFx: python3 rigit/tools/dust_sheet.py
1024 x 512. Eight squares of 256: four of dust, two of smoke, one of drops, and one with four small ones: three clods and a chip.
Everything stays inside .70 of its square: the cards turn, and a corner must not reach into the next picture. Self made, nothing in it from anywhere else."""
import os
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); r = np.random.default_rng(53)
def grid(n): c = (np.arange(n)+.5)/n*2-1; return np.meshgrid(c, c)
def smooth(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def noise(n, cells, octaves=4):
    """soft lumps of falling size, 0..1"""
    o = np.zeros((n, n)); a = 1.; s = 0.
    for k in range(octaves):
        c = cells*2**k; g = r.random((c+3, c+3)); p = (np.arange(n)+.5)/n*c; i = p.astype(int); f = smooth(p-i); y, x = i[:, None], i[None, :]; fy, fx = f[:, None], f[None, :]
        o += a*((g[y, x]*(1-fx)+g[y, x+1]*fx)*(1-fy)+(g[y+1, x]*(1-fx)+g[y+1, x+1]*fx)*fy); s += a; a *= .55
    return o/s
def cloud(n, lumps, size, soft, wisps):
    """many round lumps that hide each other a little, eaten into by noise, thin towards the outside"""
    X, Y = grid(n); left = np.ones((n, n)); tone = np.zeros((n, n))+.93
    for _ in range(lumps):
        a = r.random()*6.283; d = .56*np.sqrt(r.random()); x, y = np.cos(a)*d, np.sin(a)*d; q = r.uniform(*size)*(1.15-d*.8); h = 1-np.hypot(X-x, Y-y)/q; w = smooth(h)*r.uniform(.25, .6); left *= 1-w; tone = tone*(1-w)+(.84+.16*smooth(h*1.4)*r.uniform(.7, 1.))*w
    R = np.hypot(X, Y)/.70; a = (1-left)*(1-wisps+wisps*smooth(noise(n, 5)*2.2-.6))*smooth((1-R)*soft); return tone*(.95+.1*(noise(n, 9, 3)-.5)), a
def drops(n):
    X, Y = grid(n); a = np.zeros((n, n))
    for _ in range(210):
        t = r.random()*6.283; d = .60*np.sqrt(r.random()); x, y = np.cos(t)*d, np.sin(t)*d; q = r.uniform(.008, .032)*(1.25-d); dx, dy = X-x, Y-y; a = np.maximum(a, smooth((1-np.hypot(dx/q, dy/(q*r.uniform(1., 2.2))))*1.6)*r.uniform(.5, 1.))
    v, m = cloud(n, 50, (.15, .36), 1.6, .7); return np.ones((n, n))*.98, np.maximum(a*smooth((1-np.hypot(X, Y)/.70)*4), m*.35)
def lump(n, edges, rough):
    """a clod or a splinter, lit from above"""
    X, Y = grid(n); t = np.arctan2(Y, X); R = np.full((n, n), .52)
    for k in range(edges): R = np.minimum(R, r.uniform(.30, .52)/np.maximum(.05, np.cos(t-6.283*k/edges-r.uniform(-.3, .3))))
    R += rough*(noise(n, 7, 3)-.5); d = np.hypot(X, Y); a = np.clip((R-d)*n/5, 0, 1); return np.clip(.75-.45*Y+.55*(noise(n, 9, 3)-.5)-.25*(d/R)**3, .2, 1), a
S = np.zeros((512, 1024, 4))
def put(x, y, va): v, a = va; n = v.shape[0]; S[y:y+n, x:x+n, :3] = v[..., None]; S[y:y+n, x:x+n, 3] = a
for i in range(4): put(i*256, 0, cloud(256, 95, (.13, .36), 1.9, .55))
for i in range(2): put(i*256, 256, cloud(256, 60, (.22, .50), 1.5, .40))
put(512, 256, drops(256))
for i, (e, k) in enumerate(((9, .30), (7, .34), (8, .26), (4, .05))): put(768+128*(i % 2), 256+128*(i//2), lump(128, e, k))
Image.fromarray((np.clip(S, 0, 1)*255+.5).astype(np.uint8), 'RGBA').save(os.path.join(ROOT, 'resources', 'particles', 'rigit_dust.png'), optimize=True)
