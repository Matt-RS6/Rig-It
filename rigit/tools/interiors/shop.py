"""The furniture catalogue: a picture of every piece that can be carried, and rigit_furn_data.as with names and prices.  python3 shop.py"""
import os, re, math
import numpy as np
from PIL import Image
from kit import KIT, COL, NAMES, GLOW, TEX
from atlas import T as SKIN
from plan import SURF, STEX
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..')
# piece: name, price, shelf of the store
CAT = ['Living room', 'Bedroom', 'Dining', 'Kitchen and bath', 'Light and green', 'Walls and floors', 'Fun and work']
SHOP = dict(sofa=('Sofa', 240, 0), armchair=('Armchair', 130, 0), coffee_table=('Coffee table', 60, 0), tv=('Television', 180, 0), bookshelf=('Bookshelf', 90, 0), coats=('Coat rack', 40, 0), desk=('Desk and chair', 150, 0), boxes=('Moving boxes', 5, 0), bed2=('Double bed', 300, 1), bed1=('Single bed', 180, 1), nightstand=('Nightstand', 45, 1), wardrobe=('Wardrobe', 210, 1), dresser=('Dresser', 160, 1),
    dining=('Dining table, four chairs', 220, 2), cafe_table=('Small table, two chairs', 110, 2), chair=('Chair', 35, 2), stool=('Bar stool', 30, 2), bench=('Bench', 60, 2), fridge=('Refrigerator', 380, 3), stove=('Stove', 320, 3), washer=('Washing machine', 290, 3), floor_lamp=('Floor lamp', 35, 4), plant=('Plant', 20, 4), picture=('Picture', 25, 5), rug=('Rug', 70, 5), piano=('Piano', 900, 6), pool=('Pool table', 1200, 6), jukebox=('Jukebox', 1500, 6), guitars=('Guitars on the wall', 250, 6),
    ceil_lamp=('Ceiling lamp', 45, 4), ceil_fan=('Ceiling fan', 85, 4), sinkunit=('Kitchen sink', 190, 3), vanity=('Bathroom sink and mirror', 170, 3), homebench=('Workbench', 220, 6), computer=('Computer desk', 260, 6))
W, H = 192, 160; S = 3
def picture(q):
    P = np.array([p for _, f in q['q'] for p in f]); lo, hi = np.array(q['lo']), np.array(q['hi']); c = (lo+hi)/2; a, e = math.radians(-32), math.radians(24); ca, sa, ce, se = math.cos(a), math.sin(a), math.cos(e), math.sin(e)
    def view(p): p = np.asarray(p, float)-c; x = p[..., 0]*ca+p[..., 2]*sa; z = -p[..., 0]*sa+p[..., 2]*ca; y = p[..., 1]; return np.stack([x, y*ce-z*se, y*se+z*ce], -1)
    v = view(P); w, h = np.ptp(v[:, 0]), np.ptp(v[:, 1]); k = min((W*S-24)/w, (H*S-24)/h, 260*S/1.0); ox = W*S/2-k*(v[:, 0].max()+v[:, 0].min())/2; oy = H*S/2+k*(v[:, 1].max()+v[:, 1].min())/2; im = np.zeros((H*S, W*S, 4)); zb = np.full((H*S, W*S), -1e9); light = np.array([.35, .80, .50]); light /= np.linalg.norm(light)
    for col, f in q['q']:
        f = [np.array(p) for p in f]; f += [f[-1]]*(4-len(f)); n = np.cross(f[1]-f[0], f[2]-f[0]); l = np.linalg.norm(n)
        if l < 1e-9: n = np.cross(f[2]-f[0], f[3]-f[0]); l = np.linalg.norm(n)
        if l < 1e-9: continue
        n /= l; name = NAMES[col]; sh = 1. if name in GLOW else .62+.45*max(0, float(n@light)); base = np.array(COL[name])*sh; tex = SKIN[TEX.get(name, 'plain')]; vv = view(np.array(f)); X = ox+k*vv[:, 0]; Y = oy-k*vv[:, 1]; lu, lv = np.linalg.norm(f[1]-f[0]), np.linalg.norm(f[3]-f[0]); U = [(0, 0), (lu, 0), (lu, lv), (0, lv)]
        if TEX.get(name) in ('wood', 'metal') and lv > lu: U = [(b, a_) for a_, b in U]
        for t in ((0, 1, 2), (0, 2, 3)):
            x, y = X[list(t)], Y[list(t)]; d = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
            if d > -1e-6: continue
            x0, x1, y0, y1 = max(0, int(x.min())), min(W*S-1, int(x.max())+1), max(0, int(y.min())), min(H*S-1, int(y.max())+1)
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1+1)+.5, np.arange(y0, y1+1)+.5); b1 = ((gx-x[0])*(y[2]-y[0])-(x[2]-x[0])*(gy-y[0]))/d; b2 = ((x[1]-x[0])*(gy-y[0])-(gx-x[0])*(y[1]-y[0]))/d; b0 = 1-b1-b2; m = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6); z = b0*vv[t[0], 2]+b1*vv[t[1], 2]+b2*vv[t[2], 2]; m &= z > zb[y0:y1+1, x0:x1+1]
            uu = b0*U[t[0]][0]+b1*U[t[1]][0]+b2*U[t[2]][0]; ww = b0*U[t[0]][1]+b1*U[t[1]][1]+b2*U[t[2]][1]; tx = tex[(ww*230).astype(int) % 256, (uu*230).astype(int) % 256]*2
            zb[y0:y1+1, x0:x1+1][m] = z[m]; im[y0:y1+1, x0:x1+1][m] = np.concatenate([np.clip(base*tx[..., None], 0, 1), np.ones_like(tx)[..., None]], -1)[m]
    im = im.reshape(H, S, W, S, 4); al = im[..., 3].mean((1, 3)); rgb = im[..., :3].sum((1, 3))/np.maximum(im[..., 3:].sum((1, 3)), 1e-6); return np.dstack([rgb, al])
COVER = dict(wall=[('cream', 'Cream paint', 30), ('white', 'White paint', 30), ('sage', 'Sage paint', 30), ('paleblue', 'Pale blue paint', 30), ('peach', 'Peach paint', 30), ('mustard', 'Mustard paint', 30), ('rose', 'Rose paint', 30), ('mint', 'Mint paint', 30), ('lemon', 'Lemon paint', 30), ('lilac', 'Lilac paint', 30), ('grey', 'Gray paint', 30), ('charcoal', 'Charcoal paint', 35), ('navyw', 'Navy paint', 35), ('forest', 'Forest green paint', 35), ('wine', 'Wine red paint', 35), ('str_blue', 'Blue striped wallpaper', 55), ('str_green', 'Green striped wallpaper', 55), ('str_red', 'Red striped wallpaper', 55), ('str_gold', 'Gold striped wallpaper', 55), ('chk_blue', 'Blue checked wallpaper', 55), ('chk_red', 'Red checked wallpaper', 55), ('chk_green', 'Green checked wallpaper', 55), ('panel', 'Wood paneling', 90), ('brickw', 'Bare brick', 120), ('logs', 'Log cabin boards', 110)],
    floor=[('oakfloor', 'Oak floor', 140), ('pinefloor', 'Pine floor', 120), ('darkfloor', 'Dark wood floor', 150), ('cherry', 'Cherry wood floor', 180), ('greyplank', 'Gray plank floor', 130), ('beigecarpet', 'Beige carpet', 90), ('greencarpet', 'Green carpet', 90), ('redcarpet', 'Red carpet', 90), ('greycarpet', 'Gray carpet', 90), ('bluecarpet', 'Blue carpet', 90), ('rosecarpet', 'Rose carpet', 90), ('checker', 'Checkerboard tiles', 110), ('tiles', 'White tiles', 100), ('bluetiles', 'Blue tiles', 100), ('redtiles', 'Terracotta tiles', 110), ('blacktile', 'Black tiles', 120), ('marble', 'Marble', 260)])
def swatch(n, floor):
    a, b, pt = SURF[n]; b = b or a; h, w = 128, 192; y, x = np.mgrid[0:h, 0:w]/100.*1.25; t = SKIN[STEX[n]]; R = np.random.default_rng(5)
    if pt == 1: i, u, v = (np.floor(y/.2) if floor else np.floor(x/.22)).astype(int), (x/2.4 if floor else y/1.3) % 1, (y/.2 if floor else x/.22) % 1; m = R.random(64)[i % 64]
    elif pt == 2: i = np.floor(x/.5)+np.floor(y/.5); u, v, m = (x/.5) % 1, (y/.5) % 1, i % 2
    elif pt == 5: u, v, m = x % 1, y % 1, np.floor(x/.16) % 2
    elif pt == 6: u, v, m = x % 1, y % 1, (np.floor(x/.22)+np.floor(y/.22)) % 2
    elif pt == 4: u, v, m = x % 1, y % 1, np.full_like(x, .3)
    else: u, v, m = (x/1.2) % 1, (y/1.2) % 1, np.zeros_like(x)
    c = np.array(a)*(1-m[..., None])+np.array(b)*m[..., None]; return np.clip(c*2*t[(v*255).astype(int), (u*255).astype(int)][..., None], 0, 1)
def covers():
    L = [(*q, 0) for q in COVER['wall']]+[(*q, 1) for q in COVER['floor']]; C = 7; R_ = math.ceil(len(L)/C); sh = np.zeros((R_*128, C*192, 3)); q = lambda z: '{'+', '.join(z)+'}'
    for i, (n, _, _, f) in enumerate(L): sh[i//C*128:i//C*128+128, i % C*192:i % C*192+192] = swatch(n, f)
    Image.fromarray((sh*255).astype('uint8')).save(os.path.join(OUT, 'ui', 'rigit_cover_art.png'), optimize=True); s = chr(34)
    return f'// paint, wallpaper and floors, enough for one room\nconst array<string> CV = {q([s+l[0]+s for l in L])};\nconst array<string> CV_NAME = {q([s+l[1]+s for l in L])};\nconst array<int> CV_COST = {q([str(l[2]) for l in L])}, CV_FLOOR = {q([str(l[3]) for l in L])};\nconst int CV_COLS = {C}, CV_ROWS = {R_};\n'
def main():
    base = lambda n: n if n in SHOP else n[:4] if n[:4] in SHOP else re.sub(r'\d+$', '', n); names = [n for n in KIT if KIT[n]['move'] and base(n) in SHOP]; names.sort(key=lambda n: (SHOP[base(n)][2], list(SHOP).index(base(n)), n)); C = 1024//W+ (0); C = 10; R = math.ceil(len(names)/C); sheet = np.zeros((R*H, C*W, 4))
    for i, n in enumerate(names): sheet[i//C*H:i//C*H+H, i % C*W:i % C*W+W] = picture(KIT[n])
    Image.fromarray((np.clip(sheet, 0, 1)*255).astype('uint8'), 'RGBA').save(os.path.join(OUT, 'ui', 'rigit_furn_art.png'), optimize=True); q = lambda L: '{'+', '.join(L)+'}'
    open(os.path.join(OUT, 'scripts', 'rigit_furn_data.as'), 'w').write('// Written by rigit/tools/interiors/shop.py: every piece of furniture, what it is called and what it costs\n'+f'const array<string> FU = {q([chr(34)+n+chr(34) for n in names])};\nconst array<string> FU_NAME = {q([chr(34)+SHOP[base(n)][0]+chr(34) for n in names])};\nconst array<int> FU_COST = {q([str(SHOP[base(n)][1]) for n in names])}, FU_CAT = {q([str(SHOP[base(n)][2]) for n in names])};\nconst array<string> FU_CATS = {q([chr(34)+c+chr(34) for c in CAT])};\nconst int FU_COLS = {C}, FU_W = {W}, FU_H = {H}, FU_SHEETW = {C*W}, FU_SHEETH = {R*H};\n'+covers()); print(len(names), 'pieces', sheet.shape)
if __name__ == '__main__': main()
