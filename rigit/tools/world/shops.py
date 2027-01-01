"""The shops in other towns on the finished map, on the lots shop_site.py found.  shops.py WORLDDIR
Each is the neat version of the big garage (build_places.py) with its lift, and a way from its apron to the road that follows both heights.
Writes rigit_shop_way_<k>.mesh/.odef, the lines in rigit_world.tobj and scripts/rigit_shops_at.as, and takes trees and gardens off the lots. Can be run again."""
import sys, os, re, json, struct, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); RIG = os.path.join(HERE, '..', '..'); MAP = os.path.join(RIG, 'content', 'world')+'/'; WORK = sys.argv[1]; W, N, OFF = 32768., 4097, 50.; PX = W/(N-1)
sys.path.insert(0, os.path.join(RIG, 'tools')); from build_places import Mesh
H = np.fromfile(os.path.join(MAP, 'rigit_world.raw'), '<u2').reshape(N, N)/65535.*float(re.search(r'WorldSizeY=(\d+)', open(os.path.join(MAP, 'rigit_world.otc')).read()).group(1))-50.; S = json.load(open(WORK+'/shops.json'))
def hs(x, z): x, z = x/PX, z/PX; i, j = int(x), int(z); u, v = x-i, z-j; return float(H[j, i]*(1-u)*(1-v)+H[j, i+1]*u*(1-v)+H[j+1, i]*(1-u)*v+H[j+1, i+1]*u*v)
tobj = [l for l in open(MAP+'rigit_world.tobj').read().rstrip('\n').split('\n') if 'rigit_shop_' not in l]; g = open(MAP+'rigit_gardens.bin', 'rb').read(); G = np.frombuffer(g[8:], dtype=[('x', '<f4'), ('z', '<f4'), ('s', '<f4'), ('k', '<u4')]).copy(); gone = np.zeros(len(G), bool)
for k, y in enumerate(S):
    C = np.array((y['x'], y['z'])); n = -np.array(y['n']); r = np.array((-n[1], n[0])); at = lambda a, b: C+n*a+r*b; m = Mesh()      # n: out of the door, to the road
    X = np.linspace(17., 25.6, 9); Z = np.linspace(-5., 5., 5); P = [[None]*5 for _ in X]
    for i, x in enumerate(X):
        t = min(1., (x-17.)/6.2); t = t*t*(3-2*t)
        for j, z in enumerate(Z): land = hs(*at(x, z))-y['y']; line = .02*(1-t)+(y['road']-y['y']+.015)*t; P[i][j] = (float(x), float(max(line, land+.03) if x < 23.5 else line-(x-23.5)*.02), float(z))
    for i in range(len(X)-1):
        for j in range(4): m.quad('rigit_pl_asphalt', P[i][j], P[i][j+1], P[i+1][j+1], P[i+1][j])
        for j, o in ((0, 1), (4, -1)): a, b = P[i][j], P[i+1][j]; q = [(a[0], a[1]-1., a[2]), (b[0], b[1]-1., b[2]), b, a]; m.quad('rigit_pl_asphalt', *(q[::-1] if o > 0 else q))
    v = m.sub['rigit_pl_asphalt'][0]; assert v[0][1][1] > .5, v[0]
    nm = f'rigit_shop_way_{k}'; m.write(MAP+nm+'.mesh'); open(MAP+nm+'.odef', 'w').write(f'{nm}.mesh\n1, 1, 1\nstandard\nbeginmesh\nmesh {nm}.mesh\nstdfriction asphalt\nendmesh\nend\n')
    p = f"{C[0]:.2f}, %.2f, {C[1]:.2f}, 0, {y['yaw']:.2f}, 0, "; tobj += [p % (y['y']+OFF)+f'rigit_garage2 rigit_shop_{k}', p % (y['y']+OFF)+f'{nm} {nm}', p % (y['y']+OFF+.02)+'truck rigit_lift.truck rigit_shop_lift' if False else p % (y['y']+OFF+.02)+'truck rigit_lift.truck']
    Q = np.stack([G['x'], G['z']], -1)-C; a, c = Q@n, Q@r; gone |= (a > -13) & (a < 27) & (abs(c) < 12)
    for f in [q for q in os.listdir(MAP) if q.startswith('rigit_forest_') and q.endswith('.png')]:
        im = cv2.imread(MAP+f, cv2.IMREAD_UNCHANGED); s = im.shape[0]/W; jj, ii = np.mgrid[int((C[1]-45)*s):int((C[1]+45)*s)+1, int((C[0]-45)*s):int((C[0]+45)*s)+1]; q = np.stack([(ii+.5)/s-C[0], (jj+.5)/s-C[1]], -1); e = .75/s; hit = (q@n > -11-e) & (q@n < 24+e) & (abs(q@r) < 10+e)
        if (im[jj, ii][hit] > 0).any(): sub = im[jj, ii]; sub[hit] = 0; im[jj, ii] = sub; cv2.imwrite(MAP+f, im); print('  cleared', f)
    print(k, y['town'], 'floor %+.2f' % (y['y']-y['road']))
L = [l for l in tobj if not (l.rstrip().endswith('truck rigit_lift.truck') and not any(abs(float(l.split(',')[0])-q[0]) < .5 for q in [(21114.20,)]+[(s['x'],) for s in S]))]      # lifts of an earlier run
seen = set(); T = []
for l in L:
    if l.rstrip().endswith('truck rigit_lift.truck'):
        if l in seen: continue
        seen.add(l)
    T.append(l)
G = G[~gone]; open(MAP+'rigit_gardens.bin', 'wb').write(g[:4]+struct.pack('<I', len(G))+G.tobytes()); print(int(gone.sum()), 'garden trees gone,', len(seen), 'lifts'); open(MAP+'rigit_world.tobj', 'w').write('\n'.join(T)+'\n')
f = lambda q: '{'+', '.join(q)+'}'
open(os.path.join(RIG, 'scripts', 'rigit_shops_at.as'), 'w').write('// Written by tools/world/shops.py: garages with a two-post lift that can be bought, where the lift stands. The first one is the old one in Redfield\nconst array<vector3> SHOP_AT = '+f(['G_LIFT']+['vector3(%.2f, %.2f, %.2f)' % (s['x'], s['y']+OFF+.02, s['z']) for s in S])+';\nconst array<float> SHOP_YAW = '+f(['GARAGE_YAW']+['%.2ff' % s['yaw'] for s in S])+';\nconst array<string> SHOP_TOWN = '+f(['"Redfield"']+['"%s"' % s['town'] for s in S])+';\n')
