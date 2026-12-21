"""Tileable ground textures (original, procedurally made) and the layer blend maps."""
import numpy as np, cv2
from PIL import Image
from common import *
T = 512; OUT = 'out/'

def tnoise(seed, cells, octaves, gain=0.55):
    """Seamless fractal noise: random grid, wrapped cubic upscale."""
    g = np.random.default_rng(seed); out = np.zeros((T, T), np.float32); a = 1; tot = 0
    for k in range(octaves):
        c = cells*2**k; z = g.standard_normal((c, c)).astype(np.float32)
        z = np.tile(z, (3, 3)); z = cv2.resize(z, (T*3, T*3), interpolation=cv2.INTER_CUBIC)[T:2*T, T:2*T]
        out += a*z; tot += a*a; a *= gain
    return out/np.sqrt(tot)

def save_layer(name, rgb, spec, height):
    return   # layers now come from textures_pbr.py (ambientCG)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.clip(spec*255, 0, 255)]).astype(np.uint8)
    Image.fromarray(rgba, 'RGBA').save(OUT+f'rigit_world_{name}_ds.png')
    hgt = (height-height.min())/(np.ptp(height)+1e-6)
    gy, gx = np.gradient(hgt*6); n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    nh = np.dstack([(n*0.5+0.5)*255, hgt*255]).astype(np.uint8)
    Image.fromarray(nh, 'RGBA').save(OUT+f'rigit_world_{name}_nh.png')

def mix(base, var, n, *cols):
    c = np.array(cols, np.float32); t = np.clip(n*0.5+0.5, 0, 1)[..., None]
    return c[0]*(1-t) + c[1]*t
n1, n2, n3 = tnoise(1, 4, 6), tnoise(2, 16, 4), tnoise(3, 64, 3)
save_layer('grass', mix(0, 0, n1*0.8+n2*0.5, (64, 92, 40), (104, 128, 58)) + n3[..., None]*10, 0.05+0*n1, n2+n3*0.6)
save_layer('field', mix(0, 0, n1*0.7+n3*0.4, (122, 118, 68), (160, 148, 92)) + n2[..., None]*8, 0.06+0*n1, n3)
rk = tnoise(4, 6, 6, 0.6); cr = np.abs(tnoise(5, 12, 4))
save_layer('rock', mix(0, 0, rk, (88, 84, 78), (140, 134, 124)) - (cr < 0.08)[..., None]*25, 0.15+0*rk, rk-(cr < .08)*0.5)
sd = tnoise(6, 32, 3)
save_layer('sand', mix(0, 0, sd*0.6+n1*0.4, (186, 168, 124), (214, 198, 156)), 0.08+0*sd, sd)
sn = tnoise(7, 8, 5)
save_layer('snow', mix(0, 0, sn, (214, 220, 230), (246, 248, 252)), 0.35+0*sn, sn)
ur = tnoise(8, 32, 4); joints = ((np.arange(T) % 128 < 2)[None, :] | (np.arange(T) % 128 < 2)[:, None])
save_layer('urban', mix(0, 0, ur*0.7, (112, 110, 106), (146, 144, 138)) - joints[..., None]*28, 0.10+0*ur, ur-joints*0.5)

# ---- blend maps (2048) ----
B = 2048
h = np.load('height_roads.npy'); M = np.load('masks.npy')
hb = cv2.resize(h, (B, B), interpolation=cv2.INTER_AREA); px = W/B
gy, gx = np.gradient(hb, px); slope = np.hypot(gx, gy)
v, u = (np.mgrid[0:B, 0:B]/(B-1)).astype(np.float32)
def big(seed, cells):
    g = np.random.default_rng(seed); z = g.standard_normal((cells, cells)).astype(np.float32)
    return cv2.resize(z, (B, B), interpolation=cv2.INTER_CUBIC)
nb = big(11, 40)*0.6 + big(12, 160)*0.4
field = S(0.2, 0.7, big(13, 70)) * S(500, 200, hb) * S(0.25, 0.1, slope)                      # farm fields in the lowlands
rock = np.maximum(S(0.55, 0.9, slope), S(1700, 2100, hb+nb*150))
sand = S(4.0, 1.5, hb) * (hb > -0.5)
sand = np.maximum(sand, (hb < 0.5).astype(np.float32))
snow = S(1800, 2100, hb+nb*220) * S(1.2, 0.8, slope)
urban = np.zeros((B, B), np.float32)
# farmland rings round every place
for name, (cu, cv, kind, r) in CITIES.items():
    f_u, f_s, f_r = FADE[kind]; d = np.hypot(u-cu, v-cv)/r
    field = np.maximum(field, S(f_u, f_s*1.05, d)*S(f_r*1.15, f_r*0.9, d)*S(0.35, 0.15, slope)*(0.55+0.45*S(-0.3, 0.3, nb)))
for name, (cu, cv, kind, r) in CITIES.items():
    d = np.hypot(u-cu, v-cv)/r
    urban = np.maximum(urban, S(FADE[kind][0]*1.05, FADE[kind][0]*0.7, d+nb*0.08) * (0.85 if kind == 'town' else 1.0))
urban *= (hb > 1.0)
roadm = cv2.resize(np.load('roadmask.npy').astype(np.float32), (B, B), interpolation=cv2.INTER_AREA)
urban = np.maximum(urban, np.clip(roadm*1.5, 0, 1))      # gravel/concrete under road edges hides seams
import json as _js
for _s in _js.load(open('sites.json')): urban = np.maximum(urban, S(44, 30, np.hypot(u*W-_s['x'], v*W-_s['z'])))
# layer i (1..5) blends over the result of the layers below it
layers = [field, rock, sand, snow, urban]
img = lambda a: (np.clip(a, 0, 1)*255).astype(np.uint8)
Image.fromarray(np.dstack([img(field), img(rock), img(sand), img(snow)]), 'RGBA').save(OUT+'rigit_world_blend_a.png')
Image.fromarray(np.dstack([img(urban)]*3), 'RGB').save(OUT+'rigit_world_blend_b.png')
print('textures and blend maps written')
