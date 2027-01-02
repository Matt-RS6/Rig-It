"""Builds the truck: model -> meshes, palette, truck file, items, script data.   python3 rigit/tools/truck/export.py"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from collections import defaultdict
from PIL import Image
from dims import *
import model
OUT = os.path.join(HERE, '..', '..', 'content', 'pickup'); PFX = 'pickup_'
KEEP = ('dashboard_rigit.mesh', 'rigit_dash_u.mesh', 'rigit_column_u.mesh', 'rigit_needle_big.mesh', 'rigit_needle_small.mesh', 'rigit_odo_drum.mesh', 'rigit_odo_tenth.mesh', 'rigit_lever_col.mesh', 'rigit_lever_floor.mesh', 'rigit_steer.mesh', 'seat2_rigit.mesh', 'rigit_cockpit.material', 'rigit_pickup-mini.png', 'pickup_hidden.material', 'pickup_clear.png', 'pickup_glass.png', 'pickup_tire.png')

def uvof(m): i = PALETTE.index(m); return ((i%4)*.25+.125, (i//4)*.25+.125)
def srgb(c): return int(255*(12.92*c if c < .0031308 else 1.055*c**(1/2.4)-.055)+.5)
def palette(path):
    im = Image.new('RGB', (256,256))
    for i, m in enumerate(PALETTE): im.paste(tuple(srgb(c) for c in model.MATS[m]), ((i%4)*64, (i//4)*64, (i%4)*64+64, (i//4)*64+64))
    im.save(path)
def gather(objects, xf=None):
    """Blender (x back, y right, z up) -> game (x back, y up, z left)"""
    dg = bpy.context.evaluated_depsgraph_get(); sub = defaultdict(lambda: [{}, []])
    for o in objects:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); cn = me.corner_normals
        for t in me.loop_triangles:
            m = me.materials[t.material_index].name; glass = m == 'glass'; own = me.uv_layers.get('belt') if m == 'belt' else None; V_, F = sub['glass' if glass else 'belt' if own else 'palette']; uv = (.5,.5) if glass or own else uvof(m); idx = []
            for vi, li in zip(t.vertices, t.loops):
                p, n = me.vertices[vi].co, cn[li].vector.normalized(); p = (p.x, p.z, -p.y); n = (n.x, n.z, -n.y)
                if xf: p, n = xf(p), xf(n)
                if own: uv = (own.data[li].uv[0], 1-own.data[li].uv[1])
                if glass: uv = (.5,.125) if n[1] > .4 and n[0] < 0 else (.5,.5)        # windshields look at a part of the picture of their own, so tint leaves them clearer
                k = tuple(round(a, 5)+0. for a in (*p, *n, *uv)); idx.append(V_.setdefault(k, len(V_)))
            if len(set(idx)) == 3: F.append(idx)
        e.to_mesh_clear()
    return sub
def write(path, sub):
    x = ['<mesh><submeshes>']
    for mk, (vs, fs) in sorted(sub.items(), reverse=True):
        x.append(f'<submesh material="{PFX}{mk}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">')
        x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
        x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
        x += [f'<vertex><position x="{a}" y="{b}" z="{c}"/><normal x="{d}" y="{e}" z="{f}"/><texcoord u="{u}" v="{v}"/></vertex>' for a,b,c,d,e,f,u,v in vs]; x.append('</vertexbuffer></geometry></submesh>')
    x.append('</submeshes></mesh>'); open(path+'.xml','w').write(''.join(x))
    subprocess.run(['OgreXMLConverter','-q','-log','/tmp/ogx.log',path+'.xml',path], check=True); os.remove(path+'.xml')
    return sum(len(f) for _, f in sub.values())

if __name__ == '__main__':
    for f in os.listdir(OUT):
        if f not in KEEP and not f.startswith(('pickup_k', 'dashboard_k', 'rigit_kumo')): os.remove(os.path.join(OUT, f))
    parts = model.build(); tris = {}
    palette(os.path.join(OUT, PFX+'palette.png')); import belt; belt.picture(os.path.join(OUT, PFX+'belt.png'))
    # rim: the axle along local X with the outer face at +X; modelled as a right-hand wheel facing Blender +Y
    for p, obs in parts.items():
        if p in WHEELS or p == 'pads': continue
        tris[p] = write(os.path.join(OUT, f'{PFX}{p}.mesh'), gather(obs, (lambda q: (-q[2], q[1], q[0])) if p[:3] == 'rim' else (lambda q: (q[0], -q[2], q[1])) if p[:6] == 'swheel' else None))      # a steering wheel keeps the axes it was drawn in: x left, y to the driver, z up
    print(len(tris), 'meshes,', sum(tris.values()), 'triangles;', {k: v for k, v in tris.items() if v > 900})
    if len(sys.argv) > 1: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
    subprocess.run([sys.executable, os.path.join(HERE, 'build_truck.py')], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'export_items.py')], check=True)
