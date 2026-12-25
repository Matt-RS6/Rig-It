"""The in-game map: background picture, road lines, labels and the road graph for route finding.
Run in the world work folder (needs roads.json, height_roads.npy, masks.npy, buildings.npy, out/rigit_forest_*):  python3 mapdata.py <rigit/ui folder>"""
import os, sys, json, math, heapq, numpy as np, cv2
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
from common import *
DST = sys.argv[1]+'/'
ROADS = json.load(open('roads.json'))
CLS = {'interstate': 0, 'state': 1, 'arterial': 2, 'street': 3, 'ramp': 4}
# the link roads to the towns were generated without a number
NUMBER = {}
label = lambda r: '' if r['name'][:3] == 'FR-' else r['name'] if r['cls'] in ('interstate', 'state') or r['name'] in ('SR-1', 'CR-15') else ''          # Highway 1 keeps its number through the towns and as four lanes by the ocean

# ------------------------------------------------------------------ the picture
def picture(R=4096):
    h = np.load('height_map.npy' if os.path.exists('height_map.npy') else 'height.npy')          # the land before the roads were cut into it, the lines go on top
    hs = cv2.GaussianBlur(cv2.resize(h, (R, R), interpolation=cv2.INTER_LINEAR), (0, 0), 1.0); px = W/R
    def ramp(v, stops):
        x = np.array([s[0] for s in stops], np.float32); out = np.zeros(v.shape+(3,), np.float32)
        for c in range(3): out[..., c] = np.interp(v, x, [s[1][c] for s in stops])
        return out
    land = ramp(hs, [(0, (226, 224, 200)), (60, (219, 222, 193)), (220, (210, 215, 182)), (520, (205, 203, 176)), (950, (199, 189, 168)), (1500, (196, 188, 178)), (2100, (212, 210, 207)), (2900, (232, 234, 238))])
    # woods
    f = np.zeros((R, R), np.float32)
    import glob
    for p in glob.glob('out/rigit_forest_*_near.png'): f = np.maximum(f, cv2.resize(cv2.imread(p, 0).astype(np.float32)/255, (R, R), interpolation=cv2.INTER_LINEAR))
    f = cv2.GaussianBlur(f, (0, 0), 1.2); f = np.clip(f*2.2, 0, 1)[..., None]
    land = land*(1-.62*f) + np.array((158, 184, 138), np.float32)*.62*f
    # towns: a soft built-up tint, then every building
    B = np.load('buildings.npy'); den = np.zeros((R//8, R//8), np.float32)
    for x0, x1, z0, z1, *_ in B: den[min(R//8-1, int((z0+z1)/2/px/8)), min(R//8-1, int((x0+x1)/2/px/8))] += (x1-x0)*(z1-z0)
    den = cv2.GaussianBlur(den, (0, 0), 3.0); t = np.clip(cv2.resize(den, (R, R), interpolation=cv2.INTER_LINEAR)/260, 0, 1)[..., None]
    land = land*(1-.8*t) + np.array((225, 219, 208), np.float32)*.8*t
    gx = cv2.Sobel(hs, cv2.CV_32F, 1, 0, ksize=3)/(8*px); gy = cv2.Sobel(hs, cv2.CV_32F, 0, 1, ksize=3)/(8*px)
    n = np.sqrt(1+(1.6*gx)**2+(1.6*gy)**2); shade = (1.6*gx*.55+1.6*gy*.55+.63)/n/.63           # light from the north-west
    land *= np.clip(1+(shade-1)*.5, .52, 1.12)[..., None]
    sub = np.zeros((R, R), np.uint8)
    for x0, x1, z0, z1, *_ in B: cv2.rectangle(sub, (round(x0/px*16), round(z0/px*16)), (round(x1/px*16)-1, round(z1/px*16)-1), 255, -1, cv2.LINE_AA, 4)
    b = (sub.astype(np.float32)/255)[..., None]; land = land*(1-.55*b) + np.array((186, 175, 160), np.float32)*.55*b
    water = cv2.resize((h < 0).astype(np.float32), (R, R), interpolation=cv2.INTER_LINEAR); lake = np.maximum(water, 0)
    sea = ramp(hs, [(-47, (104, 150, 180)), (-20, (120, 164, 191)), (-5, (141, 182, 204)), (0, (158, 196, 214))])
    a = np.clip((lake-.35)/.3, 0, 1)[..., None]; img = land*(1-a)+sea*a
    edge = cv2.morphologyEx((lake > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); e = cv2.GaussianBlur(edge.astype(np.float32), (0, 0), .8)[..., None]*.45
    img = img*(1-e)+np.array((92, 126, 148), np.float32)*e
    cv2.imwrite(DST+'rigit_ui_map.jpg', np.clip(img, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])

# ------------------------------------------------------------------ lines
def rdp(p, tol): return np.array(LineString(p).simplify(tol, preserve_topology=False).coords)

# ------------------------------------------------------------------ the graph
SPEED = {0: 29, 1: 21, 2: 15, 3: 9.5, 4: 13}       # m/s, for choosing the quicker way
def graph():
    L = [np.array(r['xz'], float) for r in ROADS]; C = [CLS[r['cls']] for r in ROADS]; G = [LineString(p) for p in L]
    cuts = [dict() for _ in L]                       # line -> {distance along: node}
    nodes = []; links = []                           # links: (node, node, cost factor)
    def node(p): nodes.append((float(p[0]), float(p[1]))); return len(nodes)-1
    def cut(i, s):
        for t, n in cuts[i].items():
            if abs(t-s) < 6: return n
        q = G[i].interpolate(s); cuts[i][s] = n = node((q.x, q.y)); return n
    for i in range(len(L)): cut(i, 0.0); cut(i, G[i].length)
    surf = [i for i in range(len(L)) if C[i] in (1, 2, 3)]; hwy = [i for i in range(len(L)) if C[i] == 0]; ramps = [i for i in range(len(L)) if C[i] == 4]
    T = STRtree([G[i] for i in surf])
    def join(a, b, f=1.0):
        if a != b: links.append((a, b, f))
    for a in surf:                                    # crossings on the level
        for k in T.query(G[a]):
            b = surf[k]
            if b <= a: continue
            x = G[a].intersection(G[b])
            for q in getattr(x, 'geoms', [x]):
                if q.is_empty: continue
                q = Point(q.coords[0]); join(cut(a, G[a].project(q)), cut(b, G[b].project(q)))
    def near(p, among, r, skip=-1):
        q = Point(p); best = (r, -1)
        for b in among:
            if b != skip:
                d = G[b].distance(q)
                if d < best[0]: best = (d, b)
        return best[1]
    ends = lambda i: ((L[i][0], 0.0), (L[i][-1], G[i].length))
    for a in surf:                                    # road ends that stop short of the next road
        for p, s in ends(a):
            q = Point(p); c = [surf[k] for k in T.query(q.buffer(70)) if surf[k] != a]; b = near(p, c, 70)
            if b >= 0: join(cut(a, s), cut(b, G[b].project(q)))
    oneway = {i: -1 for i in hwy}                      # traffic keeps right: it runs against the order of the points
    for a in ramps:
        for k, (p, s) in enumerate(ends(a)):
            q = Point(p); h = [b for b in hwy if G[b].distance(q) < 45]; b = near(p, surf, 70)
            inter = ROADS[a]['name'].startswith(('cloverleaf', 'trumpet'))
            if h and (k == 0 or inter):
                for b2 in (h if inter else [near(p, h, 45)]): join(cut(a, s), cut(b2, G[b2].project(q)))
                if not inter:                         # leaving or joining? compare the ramp's start with the traffic
                    b2 = near(p, h, 45); s2 = G[b2].project(q); t0, t1 = G[b2].interpolate(max(0, s2-15)), G[b2].interpolate(s2+15)
                    d = np.array([t0.x-t1.x, t0.y-t1.y]); e = L[a][min(6, len(L[a])-1)]-L[a][0]; oneway[a] = 1 if d@e > 0 else -1
            elif b >= 0: join(cut(a, s), cut(b, G[b].project(q)))
    for a in hwy:                                     # where an interstate ends, it becomes the road ahead
        for p, s in ends(a):
            b = near(p, surf, 420)
            if b >= 0: join(cut(a, s), cut(b, G[b].project(Point(p))), 1.5)
    E = []                                            # from, to, road, along0, along1, one way
    for i in range(len(L)):
        c = sorted(cuts[i].items())
        for (s0, n0), (s1, n1) in zip(c, c[1:]):
            if s1-s0 > .5: E.append((n0, n1, i, s0, s1, oneway.get(i, 0)))
            else: join(n0, n1)
    # islands of road: tie each to the nearest road that is part of the main net
    par = list(range(len(nodes)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, *_ in E: par[find(a)] = find(b)
    for a, b, _ in links: par[find(a)] = find(b)
    from collections import Counter, defaultdict
    from scipy.spatial import cKDTree
    while True:
        cnt = Counter(find(i) for i in range(len(nodes))); main = cnt.most_common(1)[0][0]
        if len(cnt) == 1: break
        P = np.array(nodes); m = np.array([find(i) == main for i in range(len(nodes))]); o = np.where(~m)[0]; mm = np.where(m)[0]
        d, k = cKDTree(P[mm]).query(P[o]); j = int(np.argmin(d)); links.append((int(o[j]), int(mm[k[j]]), 4.0)); par[find(int(o[j]))] = find(int(mm[k[j]]))
    print('graph: %d nodes, %d road pieces, %d joins' % (len(nodes), len(E), len(links)), 'longest off-road join %.0f m' % max(math.dist(nodes[a], nodes[b]) for a, b, f in links))
    # merge joined nodes that are practically the same spot
    rep = list(range(len(nodes)))
    def fr(x):
        while rep[x] != x: x = rep[x]
        return x
    for a, b, f in links:
        if math.dist(nodes[a], nodes[b]) < 25 and f == 1.0: rep[fr(a)] = fr(b)
    ids = {}; NN = []
    def nid(x):
        x = fr(x)
        if x not in ids: ids[x] = len(NN); NN.append(nodes[x])
        return ids[x]
    out = []
    for a, b, i, s0, s1, ow in E:
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(L[i], axis=0).T))]; k = (d > s0+.5) & (d < s1-.5)
        p0, p1 = G[i].interpolate(s0), G[i].interpolate(s1); pts = np.vstack([[p0.x, p0.y], L[i][k], [p1.x, p1.y]]); a, b = nid(a), nid(b)
        if ow < 0: a, b, pts = b, a, pts[::-1]
        if a != b: out.append((a, b, int(ow != 0), C[i], (s1-s0), (s1-s0)/SPEED[C[i]], rdp(pts, 4)))
    for a, b, f in links:
        a, b = nid(a), nid(b); d = math.dist(NN[a], NN[b])
        if a != b: out.append((a, b, 0, 3, d, d*f/SPEED[3], np.array([NN[a], NN[b]])))
    return NN, out

def check(NN, E, pairs):
    adj = [[] for _ in NN]
    for a, b, one, c, d, t, p in E:
        adj[a].append((b, t, d))
        if not one: adj[b].append((a, t, d))
    P = np.array(NN)
    for na, A, nb, B in pairs:
        s, g = [int(np.argmin(np.hypot(*(P-q).T))) for q in (A, B)]; D = {s: 0}; H = [(0, s, 0)]; R = None
        while H:
            t, u, m = heapq.heappop(H)
            if u == g: R = (t, m); break
            if t > D[u]: continue
            for v, w, d in adj[u]:
                if t+w < D.get(v, 1e18): D[v] = t+w; heapq.heappush(H, (t+w, v, m+d))
        print('  %-12s to %-12s' % (na, nb), 'NO ROUTE' if R is None else '%.1f km (straight %.1f), %.0f min' % (R[1]/1000, math.dist(A, B)/1000, R[0]/60))

if __name__ == '__main__':
    if 'data' not in sys.argv[2:]: picture()
    NN, E = graph()
    c = {k: (v[0]*W, v[1]*W) for k, v in CITIES.items()}; k = list(c)
    check(NN, E, [(a, c[a], b, c[b]) for a, b in [('Redfield', 'Ashburn'), ('Ashburn', 'Westfield'), ('Redfield', 'Millbrook'), ('Northshore', 'Southport'), ('Elk Ridge', 'Pinecrest'), ('Westfield', 'Northshore'), ('Cedar Point', 'Dunmore'), ('Millbrook', 'Gull Bay'), ('Fairhaven', 'Redfield')]]+[('Redfield', c['Redfield'], x, c[x]) for x in k if x != 'Redfield'])
    F = lambda v: '%d' % round(v)
    num = lambda r: (number(label(r)) or 0) if label(r) else 0; DIRT = 5
    lines = []; pts = []; tot = 0
    for r in ROADS:
        p = rdp(np.array(r['xz'], float), 2.5 if r['cls'] != 'street' else 3.5); lines += [1 if r['name'] in ('SR-1', 'CR-15') and r['cls'] != 'interstate' else DIRT if r['name'][:3] == 'FR-' else CLS[r['cls']], num(r), tot, len(p), *p.min(0), *p.max(0)]; pts += p.ravel().tolist(); tot += len(p)
    sh = []; done = set()                             # shields: a place for a number every 400 m, the script picks how many of them to show
    for r in ROADS:
        half = (r['name'], r['name'] == 'I-75' and np.mean([p[1] for p in r['xz']]) < .55*W)       # 15 has two halves, and a number on both
        if not label(r) or (r['cls'] == 'interstate' and half in done): continue
        done.add(half); g = LineString(r['xz']); n = max(1, int(g.length//400)) if g.length > 700 else 0
        for i in range(n): q = g.interpolate((i+.5)*g.length/n); sh += [q.x, q.y, num(r), int(r['cls'] == 'interstate'), i, int(i == n//2)]
    # 15 runs with 125 for a mile between its two halves: it keeps its number there
    I = {n: [np.array(r['xz'], float) for r in ROADS if r['name'] == n and r['cls'] == 'interstate'] for n in ('I-75', 'I-195')}; ends = np.vstack([q[[0, -1]] for q in I['I-75']]); g = LineString(I['I-195'][0]); d = [g.project(Point(p)) for p in ends if g.distance(Point(p)) < 500]
    if len(d) > 1: 
        for i, u in enumerate(np.linspace(min(d), max(d), 4)[1:3]): q = g.interpolate(u); sh += [q.x, q.y, number('I-75'), 1, i, 1]
    gp = []; ge = []
    for a, b, one, cl, d, t, p in E: ge += [a, b, one, cl, d, t*10, len(gp)//2, len(p)]; gp += p.ravel().tolist()
    parts = [lines, pts, [v for n in NN for v in n], ge, gp, sh]
    open(DST+'rigit_map.txt', 'w').write('\n'.join([' '.join(F(len(p)) for p in parts)]+[' '.join(F(v) for v in p) for p in parts])+'\n')
    print(len(ROADS), 'lines', tot, 'points;', len(NN), 'nodes', len(E), 'edges', len(gp)//2, 'edge points', len(sh)//6, 'shields')
