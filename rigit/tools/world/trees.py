"""Trees, bushes and grass: leaf scans (ambientCG, CC0) are put together to twigs, the twigs to trees; far away a picture of the tree stands in.
python3 trees.py [folder with the scans, see SCANS]  ->  out/rigit_trees.dds, rigit_tree_*.mesh, rigit_trees.material      (get_scans() downloads what is missing)"""
import numpy as np, cv2, math, os, subprocess, sys, struct, glob
OUT = 'out/'; SRC = os.environ.get('RIGIT_LEAVES', '/home/claude/leaves'); SCANS = ['LeafSet016', 'LeafSet010', 'LeafSet014', 'LeafSet024', 'LeafSet019', 'LeafSet002', 'PineNeedles001', 'Foliage002', 'Foliage003', 'Foliage006', 'Bark001', 'Bark012', 'Bark014', 'Bark007']
def get_scans():
    for a in SCANS:
        d = f'{SRC}/{a}'
        if glob.glob(d+'/*Color.jpg'): continue
        os.makedirs(d, exist_ok=True); subprocess.run(['curl', '-sSL', '-o', d+'/t.zip', f'https://ambientcg.com/get?file={a}_1K-JPG.zip'], check=True); subprocess.run(['unzip', '-qo', 't.zip', '*Color.jpg', '*Opacity.jpg'], cwd=d); os.remove(d+'/t.zip')
get_scans(); rng = np.random.default_rng(16)
# ---------------------------------------------------------------- pieces: every leaf cut out, premultiplied float RGBA, stalk down
def pieces(name, turn=0, tint=(1, 1, 1), least=900):
    c = cv2.imread(glob.glob(f'{SRC}/{name}/*Color.jpg')[0]).astype(np.float32)/255; a = cv2.imread(glob.glob(f'{SRC}/{name}/*Opacity.jpg')[0], 0).astype(np.float32)/255
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > .3).astype(np.uint8)); o = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < least: continue
        m = a[y:y+h, x:x+w]*(lab[y:y+h, x:x+w] == i); q = np.dstack([c[y:y+h, x:x+w]*np.array(tint[::-1], np.float32)*m[..., None], m]); o.append(np.rot90(q, turn).copy())
    return o
def lay(dst, src, at, size, ang, shade=1., flip=False, anchor=(.5, 1.)):
    """src with its anchor (fraction of its box) at `at`, `size` pixels long (its height), turned by ang (0 = up, clockwise)"""
    h, w = src.shape[:2]; k = size/h; c, s = math.cos(ang)*k, math.sin(ang)*k; fx = -1 if flip else 1; M = np.array([[c*fx, -s, 0], [s*fx, c, 0]], np.float32); a = np.array([w*anchor[0], h*anchor[1]]); M[:, 2] = np.array(at)-M[:, :2]@a
    R = np.array([M@np.array([x, y, 1]) for x in (0, w) for y in (0, h)]); x0, y0 = np.maximum(np.floor(R.min(0)).astype(int)-1, 0); x1, y1 = np.minimum(np.ceil(R.max(0)).astype(int)+1, dst.shape[1::-1])
    if x1 <= x0 or y1 <= y0: return
    M[:, 2] -= (x0, y0); src = src if k > .5 else cv2.GaussianBlur(src, (0, 0), .35/k); g = cv2.warpAffine(src, M, (x1-x0, y1-y0), flags=cv2.INTER_LINEAR); g[..., :3] *= shade; d = dst[y0:y1, x0:x1]; d *= 1-g[..., 3:]; d += g
def stick(dst, a, b, w0, w1, col=(.26, .20, .15)):
    m = np.zeros(dst.shape[:2], np.uint8); a, b = np.array(a, float), np.array(b, float); n = np.array([-(b-a)[1], (b-a)[0]]); n /= np.linalg.norm(n)+1e-9
    cv2.fillConvexPoly(m, np.round(np.array([a+n*w0/2, b+n*w1/2, b-n*w1/2, a-n*w0/2])*16).astype(np.int32), 255, cv2.LINE_AA, 4); f = (m/255.)[..., None].astype(np.float32); dst *= 1-f; dst[..., :3] += f*np.array(col[::-1], np.float32); dst[..., 3:] += f
S = 512
def twig(leaves, size, nside, sprays, seed, width=1., droop=0.):
    """a bough: twigs fanning out from the lower middle, leaves along them; those underneath are darker"""
    g = np.random.default_rng(seed); im = np.zeros((S, S, 4), np.float32); root = np.array([S/2, S*.97])
    for layer, dark in ((0, .50), (1, .72), (2, 1.)):
        for j in range(sprays):
            f = (j+.5+g.uniform(-.3, .3))/sprays*2-1; ang = f*1.15*width; L = S*(.84-.22*abs(f)**1.5)*g.uniform(.66, 1.); p = root.copy(); a = ang*.45; n = nside
            for i in range(n):
                q = p+np.array([math.sin(a), -math.cos(a)])*L/n; stick(im, p, q, 5*(1-i/n)+1.5, 5*(1-(i+1)/n)+1.5, (.24*dark, .19*dark, .14*dark)); a += (ang-ang*.45)/n+g.uniform(-.12, .12)+droop*math.copysign(1, ang)/n
                if i > 0:
                    for sd in (-1, 1):
                        t = p+(q-p)*g.uniform(.2, .9); lay(im, leaves[g.integers(len(leaves))], t, size*g.uniform(.75, 1.12), a+sd*g.uniform(.55, 1.25), dark*g.uniform(.86, 1.08), g.random() < .5)
                p = q
            lay(im, leaves[g.integers(len(leaves))], p, size*g.uniform(.8, 1.1), a+g.uniform(-.3, .3), dark*g.uniform(.9, 1.08), g.random() < .5)
    return im
def conifer(sprays, seed):
    """one branch of a spruce, seen from above: trunk below, tip above"""
    g = np.random.default_rng(seed); im = np.zeros((S, S, 4), np.float32)
    for dark in (.55, .78, 1.):
        stick(im, (S/2, S), (S/2, S*.1), 9, 2, (.25*dark, .18*dark, .13*dark))
        for i in range(15):
            f = (i+g.uniform(0, .8))/15; y = S*(.97-.80*f); L = S*(.47*(1-f)**.75+.12)*g.uniform(.8, 1.05)
            for sd in (-1, 1): lay(im, sprays[g.integers(len(sprays))], (S/2, y), L, sd*g.uniform(.75, 1.15), dark*g.uniform(.85, 1.05), sd < 0)
        lay(im, sprays[0], (S/2, S*.22), S*.22, g.uniform(-.1, .1), dark)
    return im
def pine(needles, seed):
    g = np.random.default_rng(seed); im = np.zeros((S, S, 4), np.float32); T = [(S/2+g.uniform(-.36, .36)*S, S*g.uniform(.16, .74)) for _ in range(17)]
    for x, y in T: stick(im, (S/2, S*.97), (x, y), 7, 3, (.27, .19, .13))
    for dark in (.50, .74, 1.):
        for x, y in T:
            for k in range(30): a = g.uniform(-2.5, 2.5); lay(im, needles[g.integers(len(needles))], (x+g.uniform(-7, 7), y+g.uniform(-7, 7)), S*g.uniform(.13, .185), a+math.atan2(x-S/2, S*.97-y)*.6, dark*g.uniform(.8, 1.1), g.random() < .5)
    return im
def tuft(kinds, n, seed, lean=.5, w=256, h=256, hi=(.55, 1.)):
    g = np.random.default_rng(seed); im = np.zeros((h, w, 4), np.float32)
    for i in range(n):
        k = kinds[g.integers(len(kinds))]; d = .55+.5*i/n; x = w/2+g.normal(0, .15)*w; lay(im, k, (x, h*.995), h*g.uniform(*hi), (x-w/2)/w*lean*2+g.normal(0, .13), d*g.uniform(.85, 1.1), g.random() < .5)
    return im
up = lambda L: [np.rot90(p, 1).copy() if p.shape[1] > p.shape[0] else p for p in L]
oak, maple, elm, beech = pieces('LeafSet016', tint=(.80, .84, .66)), pieces('LeafSet010', tint=(.88, .82, .74)), pieces('LeafSet014', tint=(.84, .88, .62)), pieces('LeafSet024', tint=(.92, .92, .86)); spray = [np.rot90(p, 1).copy() for p in pieces('LeafSet019', tint=(.92, .94, .84))]; box = pieces('LeafSet002', tint=(.80, .86, .70))
needle = [cv2.resize(np.dstack([p[..., :3]*0+np.array([.17, .40, .27], np.float32)*p[..., 3:], p[..., 3:]]), None, fx=1.6, fy=1) for p in up(pieces('PineNeedles001', least=120))]; blade = up(pieces('Foliage006', least=300, tint=(1.05, .95, .75))); seed_ = up(pieces('Foliage002', least=6000, tint=(1.1, 1.02, .82))); wild = up(pieces('Foliage003', least=300, tint=(1.05, 1.05, .8)))
A = np.zeros((2048, 2048, 4), np.float32); CELL = {}
def put(name, im, x, y): h, w = im.shape[:2]; A[y:y+h, x:x+w] = im; CELL[name] = (x/2048, y/2048, (x+w)/2048, (y+h)/2048)
put('oak', twig(oak, 50, 9, 11, 1), 0, 0); put('oak2', twig(oak, 46, 9, 12, 2, 1.1), 512, 0); put('maple', twig(maple, 54, 9, 11, 3), 1024, 0); put('elm', twig(beech, 42, 10, 12, 4, 1.05), 1536, 0)
put('spruce', conifer(spray, 5), 0, 512); put('pine', pine(needle, 6), 512, 512); put('birch', twig(elm, 34, 11, 11, 7, .85, .5), 1024, 512); put('bush', twig(box, 74, 7, 11, 8, 1.1), 1536, 512)
def bark(n, bright, tint=(1, 1, 1), zoom=1.): im = cv2.imread(glob.glob(f'{SRC}/{n}/*Color.jpg')[0]).astype(np.float32)/255; k = int(1024/zoom); im = cv2.resize(im[:k, :k//2], (128, 256), interpolation=cv2.INTER_AREA)*bright*np.array(tint[::-1], np.float32); return np.dstack([np.clip(im, 0, 1), np.ones(im.shape[:2], np.float32)])
put('b_oak', bark('Bark001', .85), 0, 1024); put('b_pine', bark('Bark014', 1.0, (1.1, .95, .85)), 128, 1024); put('b_spruce', bark('Bark012', .72, (.98, .92, .92)), 256, 1024)
bi = bark('Bark007', 1.25, (1.02, 1., 1.06))
for _ in range(26): x, y, w = rng.integers(0, 110), rng.integers(4, 250), rng.integers(8, 34); cv2.ellipse(bi, (int(x), int(y)), (int(w), int(rng.integers(1, 4))), 0, 0, 360, (.16, .16, .17, 1), -1, cv2.LINE_AA)
put('b_birch', bi, 384, 1024)
ROCK_SRC = '/home/claude/assets/acg/Rock023/Rock023_2K-JPG_Color.jpg'; rk = cv2.resize(cv2.imread(ROCK_SRC).astype(np.float32)/255, (256, 256), interpolation=cv2.INTER_AREA)*np.array([.50, .555, .59], np.float32); put('rock', np.dstack([rk, np.ones((256, 256), np.float32)]), 0, 1280)
put('grass', tuft(blade, 44, 11), 512, 1024); put('grass2', tuft(blade+wild, 40, 12, .7), 768, 1024); put('dry', tuft(seed_+wild+seed_, 26, 13, .45, hi=(.6, 1.)), 1024, 1024); put('weed', tuft(box+blade, 20, 14, .9, hi=(.4, .85)), 1280, 1024)
# ---------------------------------------------------------------- the trees: (points, normals, uv) of quads and triangles
class T:
    def __init__(s): s.v = []; s.f = []; s.cards = []
    def quad(s, P, cell, N, flip=False, inset=.004):
        u0, v0, u1, v1 = CELL[cell]; u0, v0, u1, v1 = u0+inset*.5, v0+inset*.5, u1-inset*.5, v1-inset*.5; u0, u1 = (u1, u0) if flip else (u0, u1); k = len(s.v); UV = ((u0, v1), (u1, v1), (u1, v0), (u0, v0))       # P: lower left, lower right, upper right, upper left of the picture
        for p, n, q in zip(P, N, UV): s.v.append((*p, *n, *q))
        s.f += [(k, k+1, k+2), (k, k+2, k+3)]; s.cards.append((np.array(P), np.array(UV), np.mean(N, 0)))
    def limb(s, a, b, r0, r1, cell, sides=5, vlen=3.):
        a, b = np.array(a, float), np.array(b, float); d = (b-a)/np.linalg.norm(b-a); x = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); y = np.cross(d, x); u0, v0, u1, v1 = CELL[cell]; e = .002
        for i in range(sides):
            t0, t1 = 2*math.pi*i/sides, 2*math.pi*(i+1)/sides; n0, n1 = x*math.cos(t0)+y*math.sin(t0), x*math.cos(t1)+y*math.sin(t1); k = len(s.v); ua, ub = u0+e+(u1-u0-2*e)*i/sides, u0+e+(u1-u0-2*e)*(i+1)/sides; vb = v1-e-(v1-v0-2*e)*min(1, np.linalg.norm(b-a)/vlen); P = [a+n0*r0, a+n1*r0, b+n1*r1, b+n0*r1]; UV = ((ua, v1-e), (ub, v1-e), (ub, vb), (ua, vb))
            for p, n, q in zip(P, (n0, n1, n1, n0), UV): s.v.append((*p, *n, *q))
            s.f += [(k, k+2, k+1), (k, k+3, k+2)]; s.cards.append((np.array(P), np.array(UV), (n0+n1)/2))
    def trunk(s, H, r0, r1, cell, bend, sides=7):
        P = [np.array([0, -.4, 0])]; n = max(2, int(round(H/3.2)))
        for i in range(1, n+1): P.append(np.array([bend[0]*(i/n)**2, H*i/n, bend[1]*(i/n)**2]))
        for i in range(n): f0, f1 = i/n, (i+1)/n; s.limb(P[i], P[i+1], (r0+(r1-r0)*f0)*(1.35 if i == 0 else 1), r0+(r1-r0)*f1, cell, sides, 3.6)
        return lambda y: np.array([bend[0]*(y/H)**2, y, bend[1]*(y/H)**2])
    def write(s, name):
        x = [f'<mesh><submeshes><submesh material="rigit_leaf" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(s.f)}">']+['<face v1="%d" v2="%d" v3="%d"/>' % f for f in s.f]+[f'</faces><geometry vertexcount="{len(s.v)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">']
        x += ['<vertex><position x="%.3f" y="%.3f" z="%.3f"/><normal x="%.3f" y="%.3f" z="%.3f"/><texcoord u="%.5f" v="%.5f"/></vertex>' % v for v in s.v]+['</vertexbuffer></geometry></submesh></submeshes></mesh>']; p = OUT+f'rigit_tree_{name}.mesh'; open(p+'.xml', 'w').write(''.join(x)); subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', p+'.xml', p], check=True, stdout=subprocess.DEVNULL); os.remove(p+'.xml')
unit = lambda v: np.array(v, float)/(np.linalg.norm(v)+1e-9)
def crown(t, lobes, cells, size, n, g, core, soft=.35, hang=0.):
    """twigs on the skin of some balloons: root inside, tip outside; lit as if the crown were one round thing"""
    w = np.array([r**2 for _, r, _ in lobes]); w = w/w.sum()
    for i in range(n):
        c, r, sq = lobes[g.choice(len(lobes), p=w)]; z = g.uniform(-.55, 1.); a = 2*math.pi*(i*.618+g.uniform(-.06, .06)); o = np.array([math.sqrt(1-min(1, z*z))*math.cos(a), z, math.sqrt(1-min(1, z*z))*math.sin(a)]); at = np.array(c)+o*np.array([r, r*sq, r])*g.uniform(.50, .84); k = size*g.uniform(.82, 1.18)
        tip = unit(o+np.array([0, .30-hang, 0])+g.normal(0, .22, 3)); side = unit(np.cross(tip, g.normal(0, 1, 3)+np.array([0, .9, 0]))); base = at-tip*k*.28; P = [base-side*k/2, base+side*k/2, base+side*k/2+tip*k, base-side*k/2+tip*k]; N = [unit(unit(p-np.array(core))+np.array([0, soft, 0])) for p in P]; t.quad(P, cells[i % len(cells)], N, g.random() < .5)
def broad(seed, H, crown_r, cells, size, n, barkc, r0, bend=.5, tall=1., clear=.30, limbs=6, hang=0.):
    g = np.random.default_rng(seed); t = T(); b = g.normal(0, bend, 2); P = t.trunk(H*.72, r0, r0*.38, barkc, b); lobes = [(P(H*.72)+np.array([0, crown_r*.12, 0]), crown_r*.74, tall), (P(H*.55), crown_r*.66, tall)]
    for i in range(limbs):
        a = 2*math.pi*(i/limbs)+g.uniform(-.35, .35); y0 = H*(clear+.30*g.random()); L = crown_r*g.uniform(.55, .82); e = P(y0)+np.array([math.cos(a)*L, L*g.uniform(.35, .85)*tall, math.sin(a)*L]); t.limb(P(y0), e, r0*.36, r0*.12, barkc, 4); lobes.append((e, crown_r*g.uniform(.46, .60), tall))
    top = max(c[1]+r*q for c, r, q in lobes); low = min(c[1]-r*q for c, r, q in lobes); core = P((top+low)/2*.96)*np.array([1, 1, 1]); core[1] = (top+low)/2-crown_r*.2; crown(t, lobes, cells, size, n, g, core, hang=hang); return t
def spruce(seed, H, R, r0, low=.9, levels=17, per=6):
    g = np.random.default_rng(seed); t = T(); t.trunk(H*.96, r0, .03, 'b_spruce', (0, 0), 6)
    for i in range(levels):
        f = i/(levels-1); y = low+(H-low-.7)*f**.92; L = R*(1-f)**.72+.40; n = max(4, int(round(per*(1-f*.35)))); step = (H-low)/levels
        for j in range(n):
            a = 2*math.pi*(j+.5*(i % 2)+g.uniform(-.18, .18))/n; d = np.array([math.cos(a), 0, math.sin(a)]); s_ = np.array([-d[2], 0, d[0]]); l = L*g.uniform(.78, 1.14); droop = .50-.80*f+g.uniform(-.12, .12); root = np.array([0, y+g.uniform(-.55, .55)*step, 0]); tip = root+d*l*math.cos(droop)-np.array([0, l*math.sin(droop), 0]); w = l*.50; fall = np.array([0, -w*.62-.10, 0]); u0, v0, u1, v1 = CELL['spruce']; um = (u0+u1)/2; e = .002
            for sd in (-1, 1):
                k = len(t.v); P = [root, root+s_*sd*w+fall, tip+s_*sd*w+fall, tip]; UV = [(um, v1-e), ((u1-e) if sd > 0 else (u0+e), v1-e), ((u1-e) if sd > 0 else (u0+e), v0+e), (um, v0+e)]; N = [unit(d*.35+np.array([0, 1, 0])+s_*sd*q) for q in (0, .45, .45, 0)]
                for p, m, q in zip(P, N, UV): t.v.append((*p, *m, *q))
                t.f += [(k, k+1, k+2), (k, k+2, k+3)]; t.cards.append((np.array(P), np.array(UV), np.mean(N, 0)))
    for a in (0, math.pi/2): d = np.array([math.cos(a), 0, math.sin(a)])*.55; q = np.array([0, H-1.5, 0]); t.quad([q-d, q+d, q+d+np.array([0, 1.7, 0]), q-d+np.array([0, 1.7, 0])], 'spruce', [np.array([0, 1, 0])]*4)
    return t
def pinetree(seed, H, R, r0):
    g = np.random.default_rng(seed); t = T(); b = g.normal(0, .5, 2); P = t.trunk(H*.95, r0, r0*.25, 'b_pine', b); lobes = []
    for i in range(9): f = i/8; y = H*(.50+.44*f); a = i*2.4+g.uniform(-.4, .4); L = R*(1-.62*f)*g.uniform(.6, 1.); e = P(y)+np.array([math.cos(a)*L, L*.22, math.sin(a)*L]); t.limb(P(y), e, r0*.28, r0*.10, 'b_pine', 3); lobes.append((e, R*(.50-.16*f), .62))
    lobes.append((P(H*.95), R*.42, .8)); crown(t, lobes, ['pine'], R*.95, 52, g, P(H*.66), .6); return t
def shrub(seed, r, h, cells, n):
    g = np.random.default_rng(seed); t = T(); lobes = [((g.normal(0, r*.35), h*.48, g.normal(0, r*.35)), r*.72, h/r*.62) for _ in range(3)]; crown(t, lobes, cells, r*1.05, n, g, (0, 0, 0), .5); return t
def boulder(seed, r, flat_=.75, cuts=11, fine=1):
    """a lump with corners knocked off: a ball pressed against planes, a third of it under the ground"""
    g = np.random.default_rng(seed); q = (1+5**.5)/2; V = [unit(p) for p in ((-1,q,0),(1,q,0),(-1,-q,0),(1,-q,0),(0,-1,q),(0,1,q),(0,-1,-q),(0,1,-q),(q,0,-1),(q,0,1),(-q,0,-1),(-q,0,1))]
    F = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for _ in range(fine):
        mid = {}; G = []
        def m_(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: mid[k] = len(V); V.append(unit(V[a]+V[b]))
            return mid[k]
        for a, b, c in F: x, y, z = m_(a, b), m_(b, c), m_(c, a); G += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        F = G
    P = np.array(V)*g.uniform(.94, 1.06, (len(V), 1))
    for _ in range(cuts): n = unit(g.normal(0, 1, 3)*np.array([1, .8, 1])); d = g.uniform(.52, .86); over = np.maximum(P@n-d, 0); P -= over[:, None]*n
    P *= np.array([r*g.uniform(.8, 1.15), r*flat_, r*g.uniform(.8, 1.15)]); P[:, 1] += r*flat_*.32; t = T(); u0, v0, u1, v1 = CELL['rock']; w = u1-u0
    for f in F:
        a, b, c = (P[i] for i in f); n = np.cross(b-a, c-a); n /= np.linalg.norm(n)+1e-9; n = n if n@(a+b+c-3*np.array([0, r*flat_*.32, 0])) > 0 else -n; ax = [(2, 1), (0, 2), (0, 1)][int(np.argmax(np.abs(n)))]; k = len(t.v)
        for p in (a, b, c): t.v.append((*p, *unit(n+unit(p)*.35), u0+w*(.5+.46*p[ax[0]]/(r*1.25)), v0+w*(.5-.46*(p[ax[1]]-(r*flat_*.32 if ax[1] == 1 else 0))/(r*1.25))))
        t.f.append((k, k+1, k+2) if np.cross(b-a, c-a)@n > 0 else (k, k+2, k+1))
    return t
def pebble(seed, r, flat_):
    """the same from far away: eleven points"""
    g = np.random.default_rng(seed); t = T(); u0, v0, u1, v1 = CELL['rock']; w = u1-u0; h = r*flat_
    for y, q in ((-.6*h, .80), (.75*h, .78)):
        for i in range(5): a = i*2*math.pi/5+g.uniform(-.2, .2); x, z = math.cos(a), math.sin(a); k = r*q*g.uniform(.85, 1.1); t.v.append((x*k, y*g.uniform(.8, 1.1), z*k, *unit((x, .45 if y > 0 else .1, z)), u0+w*(.1+.16*i), v0+w*(.2 if y > 0 else .8)))
    t.v.append((g.uniform(-.2, .2)*r, h*1.12, g.uniform(-.2, .2)*r, 0, 1, 0, u0+w*.5, v0+w*.05))
    for i in range(5): j = (i+1) % 5; t.f += [(i, 5+i, j), (j, 5+i, 5+j), (5+i, 10, 5+j)]
    return t
ROCKS = {'rock': (71, 1.25, .78), 'rock_2': (72, .85, .62), 'rock_3': (74, 1.7, .95)}
KIND = {'oak': broad(21, 11.0, 4.8, ['oak', 'oak2'], 2.7, 104, 'b_oak', .36, .4, .92, .24, 7), 'oak_2': broad(22, 13.5, 4.2, ['elm'], 2.6, 104, 'b_spruce', .33, tall=1.25), 'oak_3': broad(23, 10.5, 3.9, ['maple'], 2.5, 92, 'b_oak', .29, tall=1.12), 'oak_4': broad(24, 9.0, 4.9, ['oak2', 'oak'], 2.6, 100, 'b_oak', .40, .8, .80, .20, 8),
        'birch': broad(31, 12.0, 2.7, ['birch'], 2.1, 78, 'b_birch', .17, .6, 1.5, .28, 7, .6), 'birch_2': broad(32, 10.0, 2.4, ['birch'], 1.9, 66, 'b_birch', .14, .9, 1.45, .26, 6, .6), 'spruce': spruce(41, 15.0, 3.0, .26), 'spruce_2': spruce(42, 12.0, 2.7, .22, .5, 15), 'spruce_3': spruce(43, 17.5, 2.8, .28, 1.4, 20),
        'pine': pinetree(51, 14.5, 3.6, .30), 'pine_2': pinetree(52, 12.0, 3.3, .27), 'bush': shrub(61, 1.25, 1.7, ['bush'], 15), 'bush_2': shrub(62, 1.5, 2.2, ['elm', 'bush'], 16), 'bush_3': shrub(63, .95, 1.1, ['bush'], 11)}
# ---------------------------------------------------------------- pictures of them for far away
def portrait(t, yaw, w=256, h=512, big=2):
    V = np.array([v[:3] for v in t.v]); H = V[:, 1].max()*1.01; R = np.abs(V[:, [0, 2]]).max()*1.03; W_, H_ = w*big, h*big; im = np.zeros((H_, W_, 4), np.float32); c, s = math.cos(yaw), math.sin(yaw); cards = []
    for P, UV, N in t.cards: X = P[:, 0]*c+P[:, 2]*s; Z = -P[:, 0]*s+P[:, 2]*c; cards.append((Z.mean(), np.c_[(X/R*.5+.5)*W_, (1-P[:, 1]/H)*H_], UV*2048, N, P))
    lo = min(P[:, 1].min() for *_, P in cards)
    for z, q, uv, n, P in sorted(cards, key=lambda k: k[0]):
        shade = .60+.40*np.clip((z/R+1)*.5, 0, 1)*np.clip(.55+.6*P[:, 1].mean()/H, 0, 1); u0, v0 = np.floor(uv.min(0)).astype(int); u1, v1 = np.ceil(uv.max(0)).astype(int); src = A[v0:v1, u0:u1]; src = cv2.GaussianBlur(src, (0, 0), 1.0); M = cv2.getAffineTransform((uv[[0, 1, 3]]-(u0, v0)).astype(np.float32), q[[0, 1, 3]].astype(np.float32))
        if abs(np.linalg.det(M[:, :2])) < 1e-3: continue
        x0, y0 = np.maximum(np.floor(q.min(0)).astype(int)-1, 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int)+1, (W_, H_))
        if x1 <= x0 or y1 <= y0: continue
        M[:, 2] -= (x0, y0); g = cv2.warpAffine(src, M, (x1-x0, y1-y0)); g[..., :3] *= shade; d = im[y0:y1, x0:x1]; d *= 1-g[..., 3:]; d += g
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), R, H
FAR = [('oak', 0, 1536), ('oak_2', 256, 1536), ('oak_3', 512, 1536), ('oak_4', 768, 1536), ('birch', 1024, 1536), ('birch_2', 1280, 1536), ('spruce', 1536, 1536), ('spruce_3', 1792, 1536), ('pine', 1536, 1024), ('pine_2', 1792, 1024)]; SIZE = {}
for n, x, y in FAR: im, R, H = portrait(KIND[n], .4); put('far_'+n, im, x, y); SIZE[n] = (R, H)
def far(n, pic=None):
    pic = pic or n; R, H = SIZE[n]; t = T()
    for a in (.4, .4+math.pi/2): d = np.array([math.cos(a), 0, math.sin(a)])*R; u = np.array([0, H, 0]); N = [unit(np.array(p)*np.array([.5/R, 0, .5/R])+np.array([0, .8, 0])) for p in (-d, d, d, -d)]; t.quad([-d, d, d+u, -d+u], 'far_'+pic, N, inset=.001)
    return t
SIZE['spruce_2'] = tuple(np.array([[np.abs(np.array([v[:3] for v in KIND['spruce_2'].v])[:, [0, 2]]).max()], [max(v[1] for v in KIND['spruce_2'].v)]]).ravel())
if __name__ == '__main__':
    for n, (s_, r_, f_) in ROCKS.items(): boulder(s_, r_, f_).write(n); pebble(s_, r_, f_).write(n+'_far')
    c_ = boulder(71, 1.25, .78, 11, 0); c_.write('rock_coll')
    for n, t in KIND.items(): t.write(n); print('%-9s %4d triangles' % (n, len(t.f)))
    for n, *_ in FAR: far(n).write(n+'_far')
    far('spruce_2', 'spruce').write('spruce_2_far')
    e = T(); e.v = [(x, y, 0, 0, 1, 0, 0, 0) for x, y in ((0, 0), (.01, 0), (0, .01))]; e.f = [(0, 1, 2)]; [e.write(n+'_far') for n in ('bush', 'bush_2', 'bush_3')]
    # colour under the holes, so nothing dark bleeds in; and smaller pictures that keep as much leaf as the big one
    a = A[..., 3]; rgb = A[..., :3]/np.maximum(a, 1e-3)[..., None]; w = (a > .02).astype(np.float32); fill = rgb*w[..., None]; acc, aw = fill.copy(), w.copy()
    for s_ in (2, 6, 20): b, bw = cv2.GaussianBlur(fill, (0, 0), s_), cv2.GaussianBlur(w, (0, 0), s_); k = aw < .5; acc[k] = (b/np.maximum(bw, 1e-4)[..., None])[k]; aw[k & (bw > .003)] = 1
    acc[aw < .5] = (.12, .22, .16); rgb = np.where((w > 0)[..., None], rgb, acc); L = [np.dstack([rgb, a])]
    while L[-1].shape[0] > 4: q = L[-1]; m = q[..., 3:]+.02; s_ = q.shape[0]//2; L.append(np.dstack([cv2.resize(q[..., :3]*m, (s_, s_), interpolation=cv2.INTER_AREA)/cv2.resize(m, (s_, s_), interpolation=cv2.INTER_AREA)[..., None], cv2.resize(q[..., 3], (s_, s_), interpolation=cv2.INTER_AREA)]))
    want = [(L[0][y:y+256, x:x+256, 3] > .43).mean() for y in range(0, 2048, 256) for x in range(0, 2048, 256)]; data = []
    for i, q in enumerate(L):
        c = q.shape[0]//8
        if i and c >= 4:
            for k in range(64):
                y, x = k//8*c, k % 8*c; b = q[y:y+c, x:x+c, 3]
                if want[k] in (0., 1.) or b.max() < .01: continue
                th = np.quantile(b, 1-want[k]); b *= np.clip(.43/max(th, 1e-3), .5, 6)
        data.append((np.clip(q, 0, 1)*255+.5).astype(np.uint8))
    hd = struct.pack('<4s7I44x', b'DDS ', 124, 0x2100F, 2048, 2048, 8192, 0, len(data))+struct.pack('<8I', 32, 0x41, 0, 32, 0xff0000, 0xff00, 0xff, 0xff000000)+struct.pack('<5I', 0x401008, 0, 0, 0, 0); open(OUT+'rigit_trees.dds', 'wb').write(hd+b''.join(d.tobytes() for d in data))
    _m = "// Written by rigit/tools/world/trees.py. Leaf and bark scans: ambientCG.com (CC0)\nmaterial rigit_leaf\n{\n  technique\n  {\n    pass\n    {\n      ambient vertexcolour\n      diffuse vertexcolour\n      cull_hardware none\n      cull_software none\n      alpha_rejection greater 110\n      texture_unit\n      {\n        texture rigit_trees.dds\n        alpha_op_ex source1 src_texture src_current\n        tex_address_mode clamp\n        filtering trilinear\n      }\n    }\n  }\n}\n"; open(OUT+'rigit_trees.material', 'w').write(_m+_m[_m.index('material'):].replace('rigit_leaf', 'rigit_grass'))
    cv2.imwrite('/tmp/trees_atlas.png', np.clip((A[..., :3]+(1-A[..., 3:])*.8)*255, 0, 255).astype(np.uint8)); print('atlas', len(data), 'levels')
    if len(sys.argv) > 1:                                                  # a row of them as they are, for a look
        row = [portrait(KIND[n], .9, int(2*max(np.abs(np.array([v[:3] for v in KIND[n].v])[:, [0, 2]]).max(), .1)*46), int(max(v[1] for v in KIND[n].v)*46), 2)[0] for n in KIND]; H_ = max(q.shape[0] for q in row); im = np.hstack([np.vstack([np.zeros((H_-q.shape[0], q.shape[1], 4), np.float32), q]) for q in row]); im = im[..., :3]+(1-im[..., 3:])*np.array([.93, .86, .78]); cv2.imwrite(sys.argv[1], np.clip(im*255, 0, 255).astype(np.uint8))
