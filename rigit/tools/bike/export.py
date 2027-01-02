"""Builds the bikes: models -> meshes and truck files.   python3 rigit/tools/bike/export.py [skeeter ...]"""
import os, sys, math, shutil, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import bpy, shapes, build_bike as BB
import model as M, importlib.util, catalogue_bike as CB
X = importlib.util.module_from_spec(q := importlib.util.spec_from_file_location('truck_export', os.path.join(HERE, '..', 'truck', 'export.py'))); q.loader.exec_module(X)
_uv = X.uvof; X.uvof = lambda m: _uv('black_trim' if m == 'interior' else m)          # nothing on a bike takes the color of a cab
IT = os.path.join(HERE, '..', '..', 'items'); BOX = {}
def loose(n, B, P):
    """every part once more as a thing you can carry, and where it sits on the bike"""
    X.PFX = 'rigit_item_'
    for s in CB.SLOTS[n]:
        for k in s['kinds']:
            obs = [o for m in k['meshes'] for o in P[m]]; sub = X.gather(obs, None); vs = [v for q, _ in sub.values() for v in q]; lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
            X.write(os.path.join(IT, f"rigit_bike_{k['id']}.mesh"), shifted(sub, lo)); hub = (0, 0, 0)
            if k['meshes'][0][:4] == 'rim_': x, y = B.RIMS[k['meshes'][0][4:]]; hub = (x, y, 0)
            BOX[k['id']] = ([a+b for a, b in zip(lo, hub)], [b-a for a, b in zip(lo, hi)])
    X.PFX = BB.PFX
def shifted(sub, o): return {m: ([(*(round(a-b, 5) for a, b in zip(k[:3], o)), *k[3:]) for k in v[0]], v[1]) for m, v in sub.items()}
def bottle():
    """a quart of two-stroke oil"""
    from model import Soup, parts; import skeeter as K; parts.clear(); s = Soup(); w = lambda z, a, b, r=.012: [(x, y, z) for x, y in ((-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r))]
    L = [w(0, .040, .026), w(.006, .045, .031), w(.150, .045, .031), w(.172, .038, .026), w(.190, .018, .016, .006), w(.205, .018, .016, .006)]; K.grid(s, [q+[q[0]] for q in L], K.RD); s.box((-.0455, -.022, .035), (.0455, .022, .125), K.WH); s.tube([(0, 0, .205), (0, 0, .226)], .017, 12, K.BK); s.to('bottle', smooth=True)
    X.PFX = 'rigit_item_'; sub = X.gather(parts['bottle'], None); vs = [v for q, _ in sub.values() for v in q]; lo = [min(v[i] for v in vs) for i in range(3)]; X.write(os.path.join(IT, 'rigit_bike_twostroke.mesh'), shifted(sub, lo)); X.PFX = BB.PFX; print('bottle', [round(max(v[i] for v in vs)-lo[i], 3) for i in range(3)])
def trailer_gear():
    """what a bike needs on a trailer: a wheel chock that is bolted to the deck, a folding ramp. The straps are a part of the bike, see skeeter.py"""
    from model import Soup, parts; import skeeter as K, math; parts.clear(); V = K.V; out = []
    s = Soup(); W = .105                                   # chock: x = 0 is under the front axle, the wheel rolls in from behind (+x)
    s.box((-.33, -.26, 0), (.25, -.21, .035), K.FR); s.box((-.33, .21, 0), (.25, .26, .035), K.FR); s.box((-.33, -.26, 0), (-.28, .26, .035), K.FR); s.box((.10, -.26, 0), (.15, .26, .035), K.FR)
    for sd in (-1, 1): K.pipe(s, [(-.30, sd*.235, .03), (-.285, sd*W, .20), (-.27, sd*W, .47)], .017, K.PA, .05); K.pipe(s, [(.125, sd*.235, .03), (.04, sd*W, .16), (-.27, sd*W, .47)], .014, K.PA, .05); s.beam((-.27, sd*W, .24), (.02, sd*W, .20), .022, .05, (0, 0, 1), K.PA)
    s.beam((-.305, -W-.02, .33), (-.305, W+.02, .33), .06, .016, (1, 0, 0), K.PA); s.beam((-.27, -W, .47), (-.27, W, .47), .03, .03, (0, 0, 1), K.PA); s.add([(.06, -W+.01, .035), (.06, W-.01, .035), (.20, W-.01, .012), (.20, -W+.01, .012), (-.02, -W+.01, .075), (-.02, W-.01, .075)], [(0, 1, 5, 4), (0, 3, 2, 1)], K.ST)
    for x in (-.305, .225):
        for y in (-.235, .235): K.bolt(s, (x, y, .035), (0, 0, 1), .014, .012)
    s.to('chock', smooth=True); out.append('chock'); s = Soup(); L, R = 2.10, .15                  # ramp: from the deck (x = 0) down to the back, flat here
    for sd in (-1, 1): s.beam((.0, sd*R, .0), (L, sd*R, .0), .035, .055, (0, 0, 1), K.AL)
    for i in range(19): x = .06+i*(L-.10)/18; s.beam((x, -R, .016), (x, R, .016), .030, .014, (0, 0, 1), K.AL)
    s.beam((-.09, 0, .030), (.02, 0, .030), 2*R+.03, .008, (0, 0, 1), K.AL); s.beam((L-.02, 0, -.010), (L+.05, 0, -.022), 2*R, .010, (0, 0, 1), K.AL); s.beam((L/2, -R-.02, -.02), (L/2, R+.02, -.02), .05, .03, (0, 0, 1), K.ST); s.to('ramp'); out.append('ramp')
    X.PFX = 'rigit_item_'; size = {}
    for n in out: sub = X.gather(parts[n], None); vs = [v for q, _ in sub.values() for v in q]; lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]; X.write(os.path.join(IT, f'rigit_bike_{n}.mesh'), shifted(sub, lo)); size[n] = (lo, [b-a for a, b in zip(lo, hi)])
    X.PFX = BB.PFX; return size
def tables(names):
    q = lambda a: '{'+', '.join('"%s"' % str(x).replace('"', "'") for x in a)+'}'; S = [(n, i, s) for i, n in enumerate(CB.SLOTS) for s in CB.SLOTS[n]]; K = [(j, k) for j, (_, _, s) in enumerate(S) for k in s['kinds']]; v3 = lambda a: 'vector3(%.3f, %.3f, %.3f)' % tuple(a); N = list(CB.SLOTS)
    L = ['// Generated by rigit/tools/bike/export.py from catalogue_bike.py and build_bike.py: the bikes, every place on them, every part for them.',
         'array<string> BIKE_ID = '+q(N)+', BIKE_TITLE = '+q(BB.BIKES[n]['title'] for n in N)+', BIKE_ABOUT = '+q(BB.BIKES[n]['about'] for n in N)+';', 'array<float> BIKE_COST = {'+', '.join(str(BB.BIKES[n]['price']) for n in N)+'}, BIKE_TANK = {'+', '.join(str(BB.BIKES[n]['tank']) for n in N)+'}, BIKE_BASE = {'+', '.join(str(BB.BIKES[n]['base']) for n in N)+'};',
         'array<string> BIKE_MOTOR = '+q('red=%(red)g low=%(low)g spread=%(spread)g' % BB.BIKES[n]['motor'] for n in N)+';',
         'array<int> BS_BIKE = {'+', '.join(str(i) for _, i, _ in S)+'};', 'array<string> BS_ID = '+q(s['id'] for *_, s in S)+', BS_TITLE = '+q(s['title'] for *_, s in S)+',', '    BS_OFF = '+q(' '.join(s['off']) for *_, s in S)+',', '    BS_NEEDS = '+q(' '.join(s['needs']) for *_, s in S)+',', '    BS_USE = '+q(s['use'] for *_, s in S)+';', 'array<bool> BS_OPT = {'+', '.join('true' if s['opt'] else 'false' for *_, s in S)+'};',
         'array<string> BK_ID = '+q(k['id'] for _, k in K)+',', '    BK_TITLE = '+q(k['title'] for _, k in K)+',', '    BK_ABOUT = '+q(k['about'] for _, k in K)+',', '    BK_MESH = '+q(' '.join(k['meshes']) for _, k in K)+',', '    BK_NUM = '+q(' '.join(f'{a}={b}' for a, b in k['n'].items() if a != 'hands') for _, k in K)+';',
         'array<int> BK_SLOT = {'+', '.join(str(j) for j, _ in K)+'}, BK_COST = {'+', '.join(str(k['price']) for _, k in K)+'};', 'array<float> BK_KG = {'+', '.join('%g' % k['kg'] for _, k in K)+'};', 'array<vector3> BK_LO = {'+', '.join(v3(BOX[k['id']][0]) for _, k in K)+'},', '    BK_SIZE = {'+', '.join(v3(BOX[k['id']][1]) for _, k in K)+'},', '    BK_HANDS = {'+', '.join(v3(k['n'].get('hands', (0, 0, 0))) for _, k in K)+'};', '']
    g = trailer_gear(); L += ['const vector3 CHOCK_LO = '+v3(g['chock'][0])+', CHOCK_SIZE = '+v3(g['chock'][1])+', BRAMP_LO = '+v3(g['ramp'][0])+', BRAMP_SIZE = '+v3(g['ramp'][1])+'; const float BRAMP_LONG = 2.10;      // what it takes to put one on a trailer: rigit_bike_haul.as', '']
    open(os.path.join(HERE, '..', '..', 'scripts', 'rigit_bike_data.as'), 'w').write('\n'.join(L))
def main(names):
    X.PFX = BB.PFX; PK = os.path.join(HERE, '..', '..', 'content', 'pickup')
    for n in names:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        B = importlib.import_module(n); P = B.build(); T = 0; X.palette(os.path.join(BB.OUT, 'bike_palette.png'))
        for p, obs in P.items(): T += X.write(os.path.join(BB.OUT, f'{BB.PFX}{n}_{p}.mesh'), X.gather(obs, (lambda q: (-q[2], q[1], q[0])) if p[:4] == 'rim_' else None)) or 0
        for p in P: assert p[:4] == 'rim_' or p in B.ON, p
        loose(n, B, P); BB.write(n); print(n, len(P), 'parts', T, 'triangles')
    bottle(); tables(names)
if __name__ == '__main__': main(sys.argv[1:] or list(BB.BIKES))
