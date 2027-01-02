"""Model -> meshes of the game.   python3 export_kumo.py [body ...]
Names: pickup_k_<part> for what every Kumo shares, pickup_k_<body>_<part> for the rest, pickup_k_<part>_<trim> for the interior."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'content', 'pickup'); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck')]
BODIES = ('sedan', 'coupe', 'wagon', 'ute'); TRIMS = ('cloth', 'leather', 'bench')
OWN = ('shell', 'trunk', 'door_', 'panel_', 'headliner', 'carpet')                    # different on every body
def main(body_name):
    import bpy
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    import body as B, cabin, power, looks, extras, export as X, model as T
    from dims import PALETTE
    from mathutils import Vector as V
    from PIL import Image
    LIT = ('lit_', 'shee'); import cluster
    KPAL = [m for m in T.MATS if m not in PALETTE and m not in ('glass', 'lens', 'belt') and m[:4] not in LIT]; assert len(KPAL) <= 64, len(KPAL)
    if body_name == 'sedan':
        im = Image.new('RGB', (256, 256))
        for i, m in enumerate(KPAL): im.paste(tuple(X.srgb(c) for c in T.MATS[m]), ((i%8)*32, (i//8)*32, (i%8)*32+32, (i//8)*32+32))
        im.save(os.path.join(OUT, 'pickup_kpal.png')); Image.new('RGBA', (8, 8), (225, 232, 238, 46)).save(os.path.join(OUT, 'pickup_klens.png'))
        lin = lambda c: ' '.join(f'{X.srgb(a)/255:.3f}' for a in c)          # what lights up has materials of its own: GfxActor::UpdateProps switches them
        open(os.path.join(OUT, 'pickup_klit.material'), 'w').write(''.join('material pickup_%s\n{\n\ttechnique\n\t{\n\t\tpass\n\t\t{\n\t\t\tambient %s\n\t\t\tdiffuse %s\n\t\t}\n\t}\n}\n' % (m, lin(c), lin(c)) for m, c in T.MATS.items() if m[:4] == 'lit_')+'material pickup_kface\n{\n\ttechnique\n\t{\n\t\tpass\n\t\t{\n\t\t\ttexture_unit\n\t\t\t{\n\t\t\t\ttexture pickup_kface.png 2d unlimited\n\t\t\t\ttex_address_mode clamp\n\t\t\t\tfiltering anisotropic\n\t\t\t\tmax_anisotropy 8\n\t\t\t\tmipmap_bias -0.6\n\t\t\t}\n\t\t}\n\t}\n}\n'); cluster.paint(os.path.join(OUT, 'pickup_kface.png'))
    from collections import defaultdict
    def gather(objects, xf=None, skip=(), own_side=False, remap={}):
        dg = bpy.context.evaluated_depsgraph_get(); sub = defaultdict(lambda: [{}, []])
        for o in objects:
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); cn = me.corner_normals
            for t in me.loop_triangles:
                m = me.materials[t.material_index].name; m = 'paint_main' if m == 'paint_lower' else m          # one colour all over
                if own_side and m == 'paint_main':                                          # what of the sheet metal you see from the seats above the window line: covered, like in any car
                    c = t.center; w = t.normal
                    if c.z > .925 and .56 < c.x < 3.6 and abs(c.y) < .80 and ((c.y*w.y < 0 and abs(w.y) > .22) or w.z < -.35 or (c.x < 1.35 and w.x > .45) or (c.x > 1.9 and w.x < -.45 and c.z > 1.0)): m = 'headliner'
                m = remap.get(m, m)
                if m in skip: continue
                k = 'kface' if m[:4] == 'shee' else 'belt' if m == 'belt' else m if m[:4] in LIT else 'glass' if m == 'glass' else 'klens' if m == 'lens' else 'palette' if m in PALETTE else 'kpal'; V_, F = sub[k]; idx = []
                if k == 'palette': uv = X.uvof(m)
                elif k == 'kpal': i = KPAL.index(m); uv = ((i%8)*.125+.0625, (i//8)*.125+.0625)
                else: uv = (.5, .5)
                for vi, li in zip(t.vertices, t.loops):
                    p, n = me.vertices[vi].co, cn[li].vector.normalized(); p = (p.x, p.z, -p.y); n = (n.x, n.z, -n.y)
                    if xf: p, n = xf(p, 1), xf(n, 0)
                    if k == 'kface': uv = cluster.uv_of(m, me.vertices[vi].co, [me.vertices[a].co for a in t.vertices])
                    if k == 'belt': uv = (me.uv_layers['belt'].data[li].uv[0], 1-me.uv_layers['belt'].data[li].uv[1])
                    if k == 'glass': uv = (.5, .125) if n[1] > .4 and n[0] < 0 else (.5, .5)
                    q = tuple(round(a, 5)+0. for a in (*p, *n, *uv)); idx.append(V_.setdefault(q, len(V_)))
                if len(set(idx)) == 3: F.append(idx)
            e.to_mesh_clear()
        return {k: v for k, v in sub.items() if v[1]}
    tris = {}
    def out(name, obs, xf=None, skip=(), remap={}): tris[name] = X.write(os.path.join(OUT, f'pickup_k_{name}.mesh'), gather(obs, xf, skip, name.endswith('_shell') or '_door_' in name or name == 'wagon_trunk', remap))
    rim = lambda q, w: (-q[2], q[1], q[0]); P = B.build()
    for p, obs in P.items():
        own = p.startswith(OWN)
        if p == 'wheel':
            if body_name in ('sedan', 'coupe'): out('rim' if body_name == 'sedan' else 'rim_alloy', obs, rim, ('rubber',))
        elif own: out(f'{body_name}_{p}', obs)
        elif body_name == 'sedan': out(p, obs)
        elif body_name == 'coupe' and p.startswith('bumper'): out(p+'_sport', obs)
    if body_name == 'sedan':
        for p, (q, m) in looks.REMAP.items(): out(p, P[q], remap=m)
    P.clear(); looks.build()
    for p, obs in P.items(): out(p, obs, rim if p.startswith(('rim', 'hubcap')) else None)
    P.clear(); extras.build()
    for p, obs in P.items(): out(p, obs)
    P.clear()
    if body_name in ('sedan', 'coupe'):
        import wipers; wipers.build(body_name)
        if body_name == 'coupe': power.exhaust('exhaust', .175); power.loud_exhausts(.175)
        for p, obs in P.items(): out(p if body_name == 'sedan' else 'coupe_'+p, obs)
        P.clear()
    if body_name == 'sedan':
        for p, obs in power.build().items(): out(p, obs)
        P.clear()
    if body_name == 'sedan':                # what moves in the cluster, and the letters that only an automatic has
        cluster.moving(); own = lambda q, w: q
        for p, obs in P.items(): out(p, obs, own)
        P.clear(); cluster.gear_plate(); cabin.shift(['gears'], -.105); out('gears', P['gears']); P.clear()
    cabin.MOVING = True; SW = cabin.SW+V((-.105, 0, 0)); N = cabin.SWN; o_ = (SW.x, SW.z, -SW.y); n_ = (N.x, N.z)
    wheel = lambda q, w: (lambda a: (a[2], a[0]*n_[0]+a[1]*n_[1], -a[0]*n_[1]+a[1]*n_[0]))([q[i]-w*o_[i] for i in range(3)])           # into the wheel's own axes: x left, y to the driver, z up
    for t in TRIMS:
        cabin.build(t)
        for p, obs in P.items():
            if p.startswith(OWN): out(f'{body_name}_{p}_{t}', obs) if p[:5] == 'panel' or t == 'cloth' else None
            elif p in ('selector', 'boot', 'lever') and t != 'cloth': continue
            elif body_name == 'sedan': out(f'{p}_{t}', obs, wheel if p == 'steering_wheel' else None)
        P.clear()
    if body_name == 'sedan': X.write(os.path.join(OUT, 'dashboard_k.mesh'), {'kpal': [{(0.,0.,0., 0.,1.,0., .06,.06): 0, (.0005,0.,0., 0.,1.,0., .06,.06): 1, (0.,0.,.0005, 0.,1.,0., .06,.06): 2}, [[0,1,2]]]})            # the engine wants a dashboard to hang the wheel on; ours is a part
    if body_name == 'sedan': print('wheel', [round(a, 4) for a in o_])
    print(body_name, len(tris), 'meshes', sum(tris.values()), 'triangles')
if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '-': main(sys.argv[2])
    else:
        for b in sys.argv[1:] or BODIES: subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '-', b], check=True, env={**os.environ, 'KUMO_BODY': b})
