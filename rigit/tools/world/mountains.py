"""Mountains that water made: Mount Rigby, the ranges on the north-west coast, Haldane Ridge and Calder Gorge with its side canyons.
python3 mountains.py  ->  height.npy, from height_v6.npy (the land the roads were laid out on: it stays as it is around roads and towns)"""
import os, subprocess, pickle, shutil
from common import *
HERE = os.path.dirname(os.path.realpath(__file__)); px = W/(N-1)
if not os.path.exists('height_v6.npy'): shutil.copy('height.npy', 'height_v6.npy')
H0 = np.load('height_v6.npy').astype(np.float32); D = 2; n = (N-1)//D+1; cell = px*D; half = lambda a: cv2.GaussianBlur(a, (0, 0), .8)[::D, ::D]
v, u = (np.mgrid[0:n, 0:n]/(n-1)).astype(np.float32); h0 = half(H0); rng = lambda s: np.random.default_rng(s)
def noise(seed, cells, octaves=5, gain=.5, ridged=False, warp=None):
    o = np.zeros((n, n), np.float32); a = 1.; t = 0
    for k in range(octaves):
        c = int(cells*2**k)+3; z = cv2.resize(rng(seed*31+k).standard_normal((c, c)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); z = z/1.0
        if warp is not None: z = cv2.remap(z, warp[0], warp[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        o += a*((1-2*np.abs(np.clip(z*.5, -1, 1))) if ridged else z); t += a; a *= gain
    return o/t
yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); wrp = (xx+noise(3, 9, 3)*70, yy+noise(4, 9, 3)*70)
# where the land may change: not near roads and towns, not on the beach. roads_v6.pkl: the roads as they were on the old land, a copy of roads5.pkl made once
R = pickle.load(open('roads_v6.pkl', 'rb')); m = np.full((n, n), 255, np.uint8); mg = m.copy()
for r in R:
    gorge = r['name'] == 'I-75' and r['xz'][:, 1].min() < 9000
    if gorge: k = r['xz'][:, 1] < 13200; cv2.polylines(mg, [np.round(r['xz'][k]/cell).astype(np.int32).reshape(-1, 1, 2)], False, 0, 1); cv2.polylines(m, [np.round(r['xz'][~k]/cell).astype(np.int32).reshape(-1, 1, 2)], False, 0, 1)
    else: cv2.polylines(m, [np.round(r['xz']/cell).astype(np.int32).reshape(-1, 1, 2)], False, 0, 1)
for t in NEW_TOWNS: cu_, cv__, _k, r_ = CITIES[t]; cv2.circle(m, (int(cu_*W/cell), int(cv__*W/cell)), int(r_*W*1.5/cell), 0, -1)
dist = lambda q: cv2.distanceTransform(q, cv2.DIST_L2, 5)*cell
d_road, d_g = dist(m), dist(mg); land = h0 > .5; d_sea = np.load('coastdist.npy')[::D, ::D].astype(np.float32); d_main = dist_to_lines([spline(GORGE, 25)])[::D, ::D]
S_ = lambda a, b, t: (lambda x: x*x*(3-2*x))(np.clip((t-a)/(b-a), 0, 1))
nw_ = np.clip(S_(.52, .44, u)*S_(.60, .50, v), 0, 1); free = S_(260, 1000, d_road)*S_(95, 170, d_g)*S_(120-85*nw_, 700-420*nw_, d_sea)*S_(70, 140, d_main)
# ---- the raw shapes, before any water
dx, dy = u-PEAK[0], v-PEAK[1]; dp = np.hypot(dx, dy); th = np.arctan2(dy, dx)
lump = noise(7, 5, 4); big_ = noise(19, 11, 3); arms = noise(8, 4, 3); spur = np.interp(th.ravel(), np.linspace(-np.pi, np.pi, 721), np.convolve(np.tile(rng(5).standard_normal(720)*0, 1), np.ones(1), 'same')[np.arange(721) % 720]).reshape(th.shape)
q = np.zeros_like(th)
for a0, wd, s in ((-2.7, .22, 1.), (-1.9, .16, .8), (-1.1, .25, 1.05), (-.35, .18, .75), (.35, .24, 1.), (1.15, .18, .7), (1.85, .26, 1.), (2.6, .17, .8)):       # eight shoulders, crooked, no two alike
    d = np.angle(np.exp(1j*(th-a0-arms*.35-1.4*dp*np.sin(a0*3)))); q = np.maximum(q, s*np.exp(-(d/wd)**2))
cone = (PEAK_H+140)*np.exp(-((dp*(1+.16*lump+.07*big_))/.128)**1.02); cone += q*np.clip(dp/.05, 0, 1)*np.exp(-(dp/.105)**1.6)*430; cone -= np.exp(-(dp*W/330)**2)*230            # summit crater
flank = np.exp(-(dp/.17)**2); rough = noise(11, 26, 5, .55, True, wrp); big = noise(9, 9, 3, .55, True, wrp); cone += (big*430*np.clip(dp/.05, 0, 1)+rough*170)*flank*np.clip(dp/.03, 0, 1)
nw = np.clip(S_(.50, .28, v)*S_(.47, .30, u)+S_(.30, .20, u)*S_(.66, .50, v), 0, 1); range_ = nw*S_(300, 2600, d_sea)*S_(9500, 3500, d_sea)*(420+640*np.clip(noise(15, 11, 5, .5, True, wrp)+.35, 0, 1.2))
ru, rv, rr_, rh = RIDGE; e = np.hypot((u-ru)*.9+(v-rv)*.35, (v-rv)*1.05-(u-ru)*.25); hald = np.exp(-(e/.082)**1.7)*(1050+520*noise(17, 14, 5, .5, True, wrp))*S_(300, 2500, d_sea)
rv_ = [p_ for p_ in RIVER if p_[0] < .80]; side = S_(-.001, .001, u-np.interp(v, [p_[1] for p_ in GORGE], [p_[0] for p_ in GORGE]))*S_(-.012, -.045, v-np.interp(u, [p_[0] for p_ in rv_[5:]], [p_[1] for p_ in rv_[5:]], left=1.))*S_(.775, .70, u)*np.maximum(S_(.425, .395, v), S_(.60, .625, u)); ug = np.interp(v, [p_[1] for p_ in GORGE], [p_[0] for p_ in GORGE])
tilt = (330+640*np.clip((u-ug)/(.672-ug), 0, 1)*S_(.79, .68, u)+230*noise(27, 13, 4, .5, True, wrp)*S_(.0, .03, u-ug)+60)*S_(300, 2600, d_sea)*(1-.45*S_(.34, .42, v))          # the land east of the gorge leans towards it, up to the crest of Haldane Ridge
raw = np.maximum.reduce([cone*S_(0, 3200, d_sea), range_, hald]); raw = raw*(1-side)+tilt*side; raw = np.where(side > .01, raw, np.maximum(raw, h0*S_(0, .3, h0))); raw = np.where((raw > h0) | (side > .01) | (dp < .30), np.maximum(raw, 1.), h0)
# the gorge cuts through whatever is there: the ground beside it is as high as the land behind, water does the rest
wall = 8+np.clip(d_main-110, 0, None)**1.28*.62; raw = np.where(d_main < 2600, np.minimum(raw, np.where(v < .42, np.maximum(wall, h0*0), 1e9)), raw); raw = np.where((d_main < 700) & (v < .40) & (u < ug), np.maximum(raw, np.minimum(wall, 520+90*lump)), raw); raw = np.where((side > .5) & (d_main < 900), np.maximum(raw, np.minimum(wall, 390+70*lump)), raw)
raw = np.where(free > .02, cv2.GaussianBlur(raw.astype(np.float32), (0, 0), 3), raw); raw += noise(21, 120, 3, .5)*9*free*S_(20, 200, raw); raw = np.where(land, np.maximum(raw, .6), h0); raw = h0*(1-free)+raw*free
K = np.full((n, n), .017, np.float32); K *= 1-.70*S_(.56, .62, v)*S_(.27, .34, u); K *= 1-.72*np.exp(-(dp/.055)**2)-.35*np.exp(-(dp/.11)**2); K *= np.exp(noise(23, 18, 4)*.45); K = np.clip(K, .002, .06)
for name, a in (('e_h', np.where(land, raw, -5)), ('e_k', K), ('e_m', free)): a.astype(np.float32).tofile(name+'.f32')
if not os.path.exists('erode') or os.path.getmtime('erode') < os.path.getmtime(HERE+'/erode.c'): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', HERE+'/erode.c', '-o', 'erode', '-lm'], check=True)
subprocess.run(['./erode', str(n), str(cell), '110', 'e_h.f32', 'e_k.f32', 'e_m.f32', 'e_o.f32', 'e_a.f32', '26000', '.10'], check=True)
E = np.fromfile('e_o.f32', np.float32).reshape(n, n); np.save('area.npy', np.fromfile('e_a.f32', np.float32).reshape(n, n))
# ---- back to full size: what changed goes on top of the old land, with beds of rock and rubble in the steep places
up = lambda a, i=cv2.INTER_CUBIC: cv2.resize(cv2.copyMakeBorder(a, 0, 0, 0, 0, cv2.BORDER_REPLICATE), (N, N), interpolation=i)
def grow(a): X, Y = np.meshgrid(np.arange(N, dtype=np.float32)/D, np.arange(N, dtype=np.float32)/D); return cv2.remap(a.astype(np.float32), X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
F = grow(free).clip(0, 1); dH = grow(np.where(land, E-h0, 0)); H = H0+dH*(F > 0); gy, gx = np.gradient(cv2.GaussianBlur(H, (0, 0), 1.2), px); st = np.hypot(gx, gy)
H = H*(1-F*S(.35, .8, st))+cv2.GaussianBlur(H, (0, 0), 1.6)*F*S(.35, .8, st)
bend = fbm(61, 60, 3)*12+fbm(62, 14, 2)*40; T = 46.; z = (H+bend)/T; f = z-np.floor(z); bench = (np.floor(z)+(lambda k: k*k*(3-2*k))(np.clip((f-.2)/.6, 0, 1)))*T-bend
s = S(.60, 1.0, st)*F*S(20, 60, H)*S(-.1, .9, fbm(65, 22, 3)); H = H*(1-.55*s)+bench*.55*s
rib = fbm(63, 180, 4, .6); crag = 1-2*np.abs(np.clip(fbm(64, 420, 3, .6)*.6, -1, 1)); H += (rib*5+crag*4.5)*S(.35, .95, st)*F
H = np.where(H0 < .5, H0, np.maximum(H, .9))
# level enough for a main street
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)*px
for t in NEW_TOWNS:
    cu_, cv__, _k, r_ = CITIES[t]; r_ = r_*W*1.25; d = np.hypot(X-cu_*W, Y-cv__*W); k = (d < r_) & (H > 1.5); A = np.stack([X[k]-cu_*W, Y[k]-cv__*W, np.ones(k.sum())], 1); c = np.linalg.lstsq(A, H[k], rcond=None)[0]; g = np.hypot(c[0], c[1]); f_ = min(1, .055/max(g, 1e-6))
    P = np.maximum((X-cu_*W)*c[0]*f_+(Y-cv__*W)*c[1]*f_+c[2], 4.); w = np.clip((r_+420-d)/420, 0, 1); w = w*w*(3-2*w)*.82*np.clip((H+1)/6, 0, 1); H = H*(1-w)+P*w; print('  %-14s slope %.3f -> %.3f, %.0f m up' % (t, g, g*f_, c[2]))
# a shoulder to turn round on, where SR-7 ends high on the mountain (VIEW in net5.py)
cu_, cv__ = .4320*W, .4560*W; d = np.hypot(X-cu_, Y-cv__); w = np.clip((190-d)/115, 0, 1); w = w*w*(3-2*w); H = H*(1-w)+np.median(H[d < 60])*w
np.save('height.npy', H.astype(np.float32)); print('mountains: up to %.0f m, moved %.1f%% of the land' % (H.max(), 100*(np.abs(H-H0) > 3)[H0 > .5].mean()))
