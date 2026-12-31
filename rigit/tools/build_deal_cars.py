"""The cars you see through a dealer's window: each body as one simple shape, no physics, no engine, no underside.   python3 build_deal_cars.py <content/world>

rigit_low_<body>.mesh is everything but the paint, rigit_low_<body>_p.mesh the paint, so that rigit_dealers.as can give it one of ten colors
(TRADE_PAINT, materials rigit_low_p0 to p9). Made from the meshes of the real vehicles, so run it after them."""
import os, sys, math, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'truck'), os.path.join(HERE, 'kumo')]
OUT = os.path.abspath(sys.argv[1]); PK = os.path.join(HERE, '..', 'content', 'pickup')
import subprocess, xml.etree.ElementTree as ET
import build_truck as bt, catalogue as CT, export as EX
from dims import PALETTE
src = open(os.path.join(HERE, 'export_items.py')).read(); ns = dict(os=os, subprocess=subprocess, ET=ET, PK=PK)
for f in ('load_mesh', 'write_mesh'): exec(src[src.index(f'def {f}('):].split('\n\n')[0], ns)       # the loader, without exporting anything
load_mesh, write_mesh = ns['load_mesh'], ns['write_mesh']
import bpy
TRADE = [0, 1, 2, 3, 4, 9, 10, 11, 13, 14, 15, 16, 6]                      # TRADE_KIND in rigit_trade.as
INSIDE = re.compile(r'^(frame|axle|engine|head_|intake|manifold|starter|trans|shaft|driveshaft|diff|exhaust|fuel|radiator|battery|brake|coil|leaf|shock|arm|knuckle|tie|hub|cv|oilfilter|airfilter|inj|ecu|spin|props|carpet|gauges|panel_|k_(engine|sway|head_|intake|manifold|starter|trans|driveshaft|diff|coupler|exhaust|fuel|radiator|battery|brake|strut|rstrut|arm|knuckle|tierod|links|rhub|rcv|cv|rack|subframe|oilfilter|inj|ecu|spin|bay|hoses|harness|top_mount|steer|carpet|panel|headliner|console|swheel|column)|k_\w+_(carpet|panel|headliner))')
def simple(tris, target):
    """[(3 points, 3 normals)] -> fewer of them"""
    if len(tris) <= target: return tris
    V, F = {}, []
    for P, _ in tris:
        q = [V.setdefault(tuple(round(c, 3) for c in p), len(V)) for p in P]
        if len(set(q)) == 3: F.append(q)
    me = bpy.data.meshes.new('m'); me.from_pydata(list(V), [], F); me.update(); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target/max(1, len(F)); d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); m.calc_loop_triangles(); m.set_sharp_from_angle(angle=math.radians(38)) if hasattr(m, 'set_sharp_from_angle') else None; cn = m.corner_normals
    out = [([tuple(m.vertices[v].co) for v in t.vertices], [tuple(cn[l].vector) for l in t.loops]) for t in m.loop_triangles]; e.to_mesh_clear(); bpy.data.objects.remove(o); return out
def car(name, cfg, prefix_wheels):
    S = bt.chosen(cfg); G = collections.defaultdict(list); N = {}
    for s in S: N.update(s.nodes)
    def add(mesh, dx=0., dy=0., at=None, flip=False):
        for mat, (vs, fs) in load_mesh(mesh).items():
            for f in fs:
                P = [vs[i][0] for i in f]; n = [vs[i][1] for i in f]; u = vs[f[0]][2]
                if at: P = [(p[0]+at[0], p[1]+at[1], (-p[2] if flip else p[2])+at[2]) for p in P]; n = [(a, b, -c if flip else c) for a, b, c in n]
                else: P = [(p[0]+dx, p[1]+dy, p[2]) for p in P]
                if flip and at: P.reverse(); n.reverse()
                k = (mat, tuple(round(c, 3) for c in vs[f[0]][2])); G[k+(('rim',) if at else ())].append((P, n))
    for s in S:
        for mesh, nodes, dx, dy in s.flex:
            if INSIDE.match(mesh if s.kumo_ is False else 'k_'+mesh): continue
            f = ('pickup_k_' if s.kumo_ else 'pickup_')+mesh+'.mesh'
            if os.path.exists(os.path.join(PK, f)): add(f, dx, dy)
        for l in s.raw.get('wheels', ()):
            q = [x.strip() for x in l.split(',')]; r = float(q[0]); a, b = (x for x in q if x in N) if sum(x in N for x in q) == 2 else [x for x in q if x in N][:2]; A, Bb = N[a][:3], N[b][:3]; c = tuple((x+y)/2 for x, y in zip(A, Bb)); w = float(q[2]); sd = 1 if c[2] > 0 else -1
            T = G[('pickup_palette', tuple(round(x, 3) for x in EX.uvof('rubber')), 'tire')]; n_ = 18
            for i in range(n_):
                t0, t1 = 2*math.pi*i/n_, 2*math.pi*(i+1)/n_; e = lambda t, R, z: (c[0]+R*math.cos(t), c[1]+R*math.sin(t), c[2]+z); o = lambda t: (math.cos(t), math.sin(t), 0)
                z0, z1 = -w/2, w/2; T += [([e(t0, r, z0), e(t1, r, z0), e(t1, r, z1)], [o(t0), o(t1), o(t1)]), ([e(t0, r, z0), e(t1, r, z1), e(t0, r, z1)], [o(t0), o(t1), o(t0)])]
                zz = sd*w/2; tri = [e(t0, r*.62, zz-sd*.02), e(t0, r, zz), e(t1, r, zz)]; tr2 = [e(t0, r*.62, zz-sd*.02), e(t1, r, zz), e(t1, r*.62, zz-sd*.02)]; nn = [(0, 0, sd)]*3
                T += [(tri if sd > 0 else tri[::-1], nn), (tr2 if sd > 0 else tr2[::-1], nn)]
            rim = next(x for x in q if x.endswith('.mesh')).replace('{PFX}', ''); add(rim if rim.startswith('pickup_') else 'pickup_'+rim, at=c, flip=sd < 0)
    total = sum(len(v) for v in G.values()); paint = [('pickup_palette', tuple(round(x, 3) for x in EX.uvof(m))) for m in ('paint_main', 'paint_lower') if m in PALETTE]
    out, col = {}, {}; done = 0
    for k, T in sorted(G.items(), key=lambda q: str(q[0])):
        p = k[:2] in paint; want = len(T) if len(k) > 2 and (k[2] == 'tire' or len(T) < 400) else 1700 if p else max(24, min(900, int(len(T)*(.55 if 'glass' in k[0] else .16)))); T = simple(T, want); done += len(T)
        vs, fs = (col.setdefault('rigit_low_p0', ([], [])) if p else out.setdefault({'pickup_palette': 'rigit_low_palette', 'pickup_kpal': 'rigit_low_kpal'}.get(k[0], 'rigit_low_glass'), ([], []))); seen = {}
        for P, n in T:
            f = []
            for a, b in zip(P, n):
                q = (tuple(round(c, 3) for c in a), tuple(round(c, 2) for c in b))
                if q not in seen: seen[q] = len(vs); vs.append((a, b, k[1]))
                f.append(seen[q])
            fs.append(tuple(f))
    write_mesh(os.path.join(OUT, f'rigit_low_{name}.mesh'), out); write_mesh(os.path.join(OUT, f'rigit_low_{name}_p.mesh'), col); print(name, total, '->', done, sorted(out), sum(len(f) for _, f in col.values()))
def materials():
    PAINT = [int(x, 16) for x in re.search(r'TRADE_PAINT = \{([^}]*)\}', open(os.path.join(HERE, '..', 'scripts', 'rigit_trade.as')).read()).group(1).replace(' ', '').split(',')]; M = []
    for i, c in enumerate(PAINT): r, g, b = ((c >> s & 255)/255 for s in (16, 8, 0)); M.append(f'material rigit_low_p{i}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {r:.3f} {g:.3f} {b:.3f}\n      diffuse {r:.3f} {g:.3f} {b:.3f}\n      specular .35 .35 .35 40\n      emissive {r*.10:.3f} {g*.10:.3f} {b*.10:.3f}\n    }}\n  }}\n}}\n')
    for n in ('palette', 'kpal'): M.append(f'material rigit_low_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient 1 1 1\n      diffuse 1 1 1\n      emissive .06 .06 .06\n      texture_unit\n      {{\n        texture rigit_low_{n}.png\n      }}\n    }}\n  }}\n}}\n')
    M.append('material rigit_low_glass\n{\n  technique\n  {\n    pass\n    {\n      ambient .10 .12 .13\n      diffuse .12 .14 .15\n      specular .5 .5 .5 60\n    }\n  }\n}\n'); open(os.path.join(OUT, 'rigit_low.material'), 'w').write('\n'.join(M))
    import shutil; [shutil.copy(os.path.join(PK, f'pickup_{n}.png'), os.path.join(OUT, f'rigit_low_{n}.png')) for n in ('palette', 'kpal')]
if __name__ == '__main__':
    materials(); seen = set()
    for s in bt.SEC: s.kumo_ = False
    for i in TRADE:
        n, f, ch = CT.PRESETS[i]; st = CT.stock(**ch); key = st['cab'][4:]+('_'+st['bed'][4:] if st.get('bed') else '')+f'_{f}'
        if key in seen: continue
        seen.add(key); car(key, CT.config(f, st), 'pickup_')
    import build_kumo as bk, catalogue_kumo as KU                            # it clears the list of the truck's sections
    for s in bt.SEC: s.kumo_ = True
    for b in ('sedan', 'coupe', 'wagon', 'ute'): car('kumo_'+b, KU.config(KU.stock(b)), 'pickup_k_')
