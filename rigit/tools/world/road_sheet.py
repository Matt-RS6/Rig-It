"""The picture on every road: one sheet with a strip for each kind of road, 12 m long and as wide as that road really is, so a lane on the
map is a lane in the paint.   python3 road_sheet.py  ->  resources/textures/rigit_road.dds, source/main/terrain/RoadPaint.inl
The kinds are given out in paint.py and stand behind the shape in the .tobj: "flat/2"."""
import numpy as np, cv2, os, subprocess, sys
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), '../../..'))
U = 1024; LONG = 12.; ACR = .0219; g = np.random.default_rng(4)           # px along, metres along, metres per px across
WHITE, YELLOW = (206, 206, 200), (206, 158, 46)
def noise(h, w, cells, seed):
    r = np.random.default_rng(seed); cy, cx = max(2, h//cells[0]), max(2, w//cells[1]); a = r.random((cy+1, cx)).astype(np.float32); a = np.hstack([a[:, -2:], a, a[:, :3]]); s = w/cx; b = cv2.resize(a, (int(round((cx+5)*s)), int(h*(cy+1)/cy)), interpolation=cv2.INTER_CUBIC); return b[:h, int(2*s):int(2*s)+w]-.5
def asphalt(h, seed, tone=(56, 59, 61), even=False):
    a = (0 if even else noise(h, U, (60, 180), seed)*7)+noise(h, U, (14, 26), seed+1)*(4 if even else 7); f = np.random.default_rng(seed+2).normal(0, 1, (h, U)).astype(np.float32); f = f*5.5+cv2.GaussianBlur(np.hstack([f, f, f]), (0, 0), 1.1)[:, U:2*U]*9; st = np.random.default_rng(seed+3).random((h, U)); a = a+f+(st > .996)*26-(st < .004)*20
    return np.array(tone, np.float32)+a[..., None]
def wear(im, tracks, w):
    """tyres leave two smoother, darker bands in every lane and a line of oil between them"""
    y = (np.arange(len(im))+.5)*ACR-w/2; k = np.zeros(len(im))
    for c in tracks: k -= 6.5*np.exp(-((y-c-.78)/.30)**2)+6.5*np.exp(-((y-c+.78)/.30)**2)+4*np.exp(-((y-c)/.22)**2)
    im += k[:, None, None]
def line(im, w, at, thick, col, dash=None):
    """dash: (length, period, start) in metres"""
    y0 = (at+w/2-thick/2)/ACR; y1 = y0+thick/ACR; y = np.arange(len(im)); cov = np.clip(np.minimum(y+1, y1)-np.maximum(y, y0), 0, 1)[:, None]; x = (np.arange(U)+.5)*LONG/U
    m = np.ones(U) if dash is None else np.clip((dash[0]/2-np.abs((x-dash[2]) % dash[1]-dash[0]/2))/.03+.5, 0, 1)
    worn = 1-np.clip(noise(len(im), U, (6, 14), int(abs(at)*100)+7)*1.5-.28, 0, .6); a = (cov*m[None]*worn*.93)[..., None]; im[:] = im*(1-a)+(np.array(col, np.float32)+(im-im.mean((0, 1)))*.35)*a
def crack(im, n, seed):
    r = np.random.default_rng(seed); h = len(im); m = np.zeros((h, U*3), np.uint8)
    for _ in range(n):
        x, y = r.uniform(U, 2*U), r.uniform(0, h); a = r.choice([0, np.pi/2])+r.normal(0, .3); p = [(x, y)]
        for _ in range(r.integers(5, 16)): a += r.normal(0, .35); x += np.cos(a)*22; y += np.sin(a)*13; p.append((x, y))
        for o in (-U, 0, U): cv2.polylines(m, [np.round((np.array(p)+[o, 0])*16).astype(np.int32)], False, int(r.integers(120, 255)), int(r.integers(1, 4)), cv2.LINE_AA, 4)
    im *= 1-m[:, U:2*U, None]/255.*.15
def strip(w, tracks, lines, seed, cracks=5, tone=(56, 59, 61)):
    im = asphalt(int(round(w/ACR)), seed, tone); wear(im, tracks, w); crack(im, cracks, seed)
    for l in lines: line(im, w, *l)
    return im
DASH = (3., 12., 4.5); DOT = (1., 4., 1.5); E = .12; ed = lambda w: w/2-.32
def dirt(w, seed):
    """packed gravel, two wheel tracks, a crown of loose stones and weeds between them"""
    h = int(round(w/ACR)); im = asphalt(h, seed, (124, 104, 80)); r = np.random.default_rng(seed); st = cv2.GaussianBlur(r.normal(0, 1, (h, U)).astype(np.float32), (0, 0), 1.6)*46; im += st[..., None]; im += (noise(h, U, (30, 90), seed+5)*16)[..., None]
    y = (np.arange(h)+.5)*ACR-w/2; k = np.zeros(h)
    for c in (-1.5, 1.5): k += 15*(np.exp(-((y-c-.78)/.34)**2)+np.exp(-((y-c+.78)/.34)**2))
    im += k[:, None, None]; g_ = np.clip(np.exp(-(y/.42)**2)+np.clip((np.abs(y)-w/2+.55)/.5, 0, 1), 0, 1)[:, None]*np.clip(noise(h, U, (10, 24), seed+9)*.9+.45, 0, 1); im[:] = im*(1-.62*g_[..., None])+np.array((86, 92, 52), np.float32)*.62*g_[..., None]; return im
KINDS = [  # name, width, picture. Across: the left of the way the points go is at the top; 16 more turns a picture over, for lanes driven against their points
    ('street',         7.8,  strip(7.8, (-1.9, 1.9), [(0, .10, YELLOW, DASH)], 11, 9, (64, 66, 67))),
    ('state',          7.6,  strip(7.6, (-1.8, 1.8), [(0, .11, YELLOW, DASH), (-ed(7.6), E, WHITE), (ed(7.6), E, WHITE)], 21)),
    ('state solid',    7.6,  strip(7.6, (-1.8, 1.8), [(-.12, .11, YELLOW), (.12, .11, YELLOW), (-ed(7.6), E, WHITE), (ed(7.6), E, WHITE)], 31)),
    ('arterial',       13.0, strip(13.0, (-4.75, -1.65, 1.65, 4.75), [(-.12, .11, YELLOW), (.12, .11, YELLOW), (-3.2, .11, WHITE, DASH), (3.2, .11, WHITE, DASH), (-ed(13.), E, WHITE), (ed(13.), E, WHITE)], 41, 8)),
    ('interstate',     8.0,  strip(8.0, (-1.85, 1.85), [(0, .12, WHITE, DASH), (ed(8.), .14, YELLOW), (-ed(8.), .14, WHITE)], 51, 3)),
    ('interstate exit', 8.0, strip(8.0, (-1.85, 1.85), [(0, .12, WHITE, DASH), (ed(8.), .14, YELLOW), (-3.9, .20, WHITE, DOT)], 61, 3)),
    ('ramp',           5.6,  strip(5.6, (0,), [(-2.45, .14, YELLOW), (2.45, .14, WHITE)], 71, 4)),
    ('lane',           5.6,  strip(5.6, (0,), [(2.45, .14, WHITE)], 91, 4)),
    ('dirt',           6.0,  dirt(6.0, 111)),
]
if __name__ == '__main__':
    old = np.asarray(Image.open(os.path.join(ROOT, 'resources/textures/road2.dds')).convert('RGB')).astype(np.float32); PAD = 12; V = []; rows = []; y = 0
    def put(im):
        global y
        im = np.vstack([np.repeat(im[:1], PAD, 0), im, np.repeat(im[-1:], PAD, 0)]); rows.append(im); a = y+PAD; y += len(im); return a, y-PAD
    for n, w, im in KINDS: V.append((n,)+put(im))
    edge = asphalt(40, 121, (60, 61, 61)); gr = asphalt(40, 131, (98, 92, 84)); gr += np.random.default_rng(9).normal(0, 13, gr.shape[:2])[..., None]
    side = {'S1': gr, 'S2': edge, 'S3': edge[::-1], 'S4': gr[::-1]}; ex = {k: put(v) for k, v in side.items()}                                       # hard shoulder, then gravel
    big = lambda a, b: cv2.resize(old[a:b], (U, 200), interpolation=cv2.INTER_CUBIC); ex['concrete'] = put(big(508, 763)*np.array((.80, .785, .755))); ex['blocks'] = put(big(765, 1021))
    im = np.vstack(rows); print(im.shape[0], 'rows used'); H = 4096; assert im.shape[0] <= H; im = np.vstack([im, np.repeat(im[-1:], H-im.shape[0], 0)]); im = np.clip(im, 0, 255).astype(np.uint8)
    Image.fromarray(im).save('/tmp/rigit_road.png'); out = os.path.join(ROOT, 'resources/textures/rigit_road.dds'); subprocess.run(['convert', '/tmp/rigit_road.png', '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=11', out], check=True); Image.fromarray(np.clip(asphalt(512, 141, (62, 64, 65)), 0, 255).astype(np.uint8)[:, :1024]).save('/tmp/rigit_asphalt.png')
    with open(os.path.join(ROOT, 'source/main/terrain/RoadPaint.inl'), 'w') as f:
        f.write('// Rig It: where each kind of road lies on rigit_road.dds. Written by rigit/tools/world/road_sheet.py\nstatic const float ROAD_LONG = %.1ff;\nstatic const float ROAD_PAINT[][2] = {\n' % LONG)
        for n, a, b in V: f.write('    { %.6ff, %.6ff }, // %s\n' % ((a+.5)/H, (b-.5)/H, n))
        f.write('};\n'); f.write(''.join('static const float ROAD_%s[2] = { %.6ff, %.6ff };\n' % (k.upper(), (a+.5)/H, (b-.5)/H) for k, (a, b) in ex.items()))
    print(os.path.getsize(out)//1024, 'KB')
