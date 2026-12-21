"""Physical items: every removable pickup part (cut from the pickup's own meshes) plus crates, batteries,
brake pads, fuel drums and so on. Writes <item>.load files and meshes.
Parts go into content/pickup (they share its textures), everything else into content/items.
Also writes scripts/rigit_parts_data.as: where each part sits on the truck."""
import os, subprocess, math, itertools, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, '..', 'content')
PK = os.path.join(C, 'pickup'); IT = os.path.join(C, 'items'); os.makedirs(IT, exist_ok=True)

def load_mesh(name):
    p = '/tmp/_m.xml'; subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', os.path.join(PK, name), p], check=True)
    out = {}
    for sm in ET.parse(p).getroot().find('submeshes'):
        F = [(int(f.get('v1')), int(f.get('v2')), int(f.get('v3'))) for f in sm.find('faces')]; V = []
        P, N, U = [], [], []
        for vb in sm.find('geometry'):
            for v in vb:
                for k, a, d in (('position', P, 3), ('normal', N, 3)):
                    e = v.find(k)
                    if e is not None: a.append(tuple(float(e.get(c)) for c in 'xyz'))
                e = v.find('texcoord')
                if e is not None: U.append((float(e.get('u')), float(e.get('v'))))
        out[sm.get('material')] = (list(zip(P, N, U)), F)
    return out

def write_mesh(path, sub):
    x = ['<mesh><submeshes>']
    for mat, (vs, fs) in sub.items():
        x.append(f'<submesh material="{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">')
        x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
        x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
        x += ['<vertex><position x="%.4f" y="%.4f" z="%.4f"/><normal x="%.4f" y="%.4f" z="%.4f"/><texcoord u="%.4f" v="%.4f"/></vertex>' % (*p, *n, *t) for p, n, t in vs]
        x.append('</vertexbuffer></geometry></submesh>')
    x.append('</submeshes></mesh>'); open(path+'.xml', 'w').write(''.join(x))
    subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', path+'.xml', path], check=True); os.remove(path+'.xml')

def shift(sub, o): return {m: ([(tuple(a-b for a, b in zip(p, o)), n, t) for p, n, t in vs], fs) for m, (vs, fs) in sub.items()}
def bounds(sub):
    P = [p for vs, _ in sub.values() for p, _, _ in vs]
    return tuple(min(p[i] for p in P) for i in range(3)), tuple(max(p[i] for p in P) for i in range(3))

def box(sub, mat, b, uv=(.5, .5), tile=False):
    x0, x1, y0, y1, z0, z1 = b; vs, fs = sub.setdefault(mat, ([], []))
    for n, q in [((1,0,0),[(x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1)]), ((-1,0,0),[(x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)]), ((0,0,1),[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]),
                 ((0,0,-1),[(x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0)]), ((0,1,0),[(x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(x0,y1,z0)]), ((0,-1,0),[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)])]:
        k = len(vs)
        for p, t in zip(q, ((0,1),(1,1),(1,0),(0,0))): vs.append((p, n, t if tile else uv))
        fs += [(k, k+1, k+2), (k, k+2, k+3)]

def cyl(sub, mat, r, prof, seg=20, axis='y', uv=(.5, .5), c=(0, 0, 0)):
    """Surface of revolution: prof = [(radius, height)...]."""
    vs, fs = sub.setdefault(mat, ([], []))
    for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
        dl = math.hypot(r1-r0, h1-h0) or 1; nr, nh = (h1-h0)/dl, -(r1-r0)/dl
        for i in range(seg):
            a0, a1 = 2*math.pi*i/seg, 2*math.pi*(i+1)/seg; k = len(vs)
            for (rr, hh, a) in ((r0, h0, a0), (r0, h0, a1), (r1, h1, a1), (r1, h1, a0)):
                p = (rr*math.cos(a), hh, rr*math.sin(a)); n = (nr*math.cos(a), nh, nr*math.sin(a))
                if axis == 'x': p = (p[1], p[0], p[2]); n = (n[1], n[0], n[2])
                vs.append((tuple(x+y for x, y in zip(p, c)), n, uv))
            fs += [(k, k+2, k+1), (k, k+3, k+2)] if axis == 'y' else [(k, k+1, k+2), (k, k+2, k+3)]

BOXN = [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1)]
def truck(folder, name, title, mass, size, mesh, mm, nodes=None, uid=0):
    """nodes 0,1,4 must be origin, +x, +z."""
    P = nodes or [tuple(a*b for a, b in zip(n, size)) for n in BOXN]
    k = max(60000, mass*30000)     # stiff enough to carry its weight, soft enough for its mass at the 0.5 ms step
    k = min(k, mass/len(P)*0.12/(0.0005**2)/len(P)*2)
    L = [title, '', 'globals', f'{mass}, 0, {"pickup_hidden" if folder == PK else "rigit_item_hidden"}', '', 'minimass', f'{mass/len(P)*0.8:.2f}', '', f'guid 5e1b7c40-2f6a-4c1d-9a3b-7d0e5f1a{uid:04x}', f'fileinfo RGI{uid:03d}, 0, 1', 'author design -1 Rig_It', '',
         'set_node_defaults -1, 1.2, -1, -1', 'nodes']
    L += [f'{i}, {x:.3f}, {y:.3f}, {z:.3f}, n' for i, (x, y, z) in enumerate(P)]
    L += ['', f'set_beam_defaults {k:.0f}, {max(20, k*0.0006):.0f}, 50000000, 1500000000, 0.02', 'beams'] + [f'{a}, {b}, i' for a, b in itertools.combinations(range(len(P)), 2)]
    if mm: L += ['', 'managedmaterials', 'set_managedmaterials_options 1'] + mm
    L += ['', 'flexbodies', f'0, 1, 4, 0, 0, 0, 0, 0, 0, {mesh}', f'forset 0-{len(P)-1}', '', 'end', '']
    open(os.path.join(folder, name+'.load'), 'w').write('\n'.join(L))

PAL = ['pickup_palette flexmesh_standard pickup_palette.png - -']; GL = ['pickup_glass flexmesh_transparent pickup_glass.png - -']; TI = ['pickup_tire mesh_standard pickup_tire.png -']
#        key          title                 meshes on the truck            kg   price  shop name
PARTS = [('hood',        'Hood',                ['pickup_hood.mesh'],          22, 180), ('door_L', 'Left door', ['pickup_door_L.mesh'], 28, 210), ('door_R', 'Right door', ['pickup_door_R.mesh'], 28, 210),
         ('tailgate',    'Tailgate',            ['pickup_tailgate.mesh'],      24, 150), ('fender_L', 'Left fender', ['pickup_fender_L.mesh'], 12, 120), ('fender_R', 'Right fender', ['pickup_fender_R.mesh'], 12, 120),
         ('bumper_front','Front bumper',        ['pickup_bumper_front.mesh'],  18, 110), ('bumper_rear', 'Rear bumper', ['pickup_bumper_rear.mesh'], 18, 110),
         ('radiator',    'Radiator and battery',['pickup_radiator.mesh'],      14, 160),
         ('spring_L',    'Front left spring and shock', ['pickup_spring_L.mesh'], 9, 95), ('spring_R', 'Front right spring and shock', ['pickup_spring_R.mesh'], 9, 95),
         ('shock_rear_L','Rear left shock',     ['pickup_shock_rear_L.mesh'],   4, 60), ('shock_rear_R', 'Rear right shock', ['pickup_shock_rear_R.mesh'], 4, 60)]
data = []; uid = 1
for key, title, meshes, kg, price in PARTS:
    sub = load_mesh(meshes[0]); lo, hi = bounds(sub); size = [max(0.08, b-a) for a, b in zip(lo, hi)]
    write_mesh(os.path.join(PK, f'rigit_item_{key}.mesh'), shift(sub, lo))
    truck(PK, f'rigit_item_{key}', title, kg, size, f'rigit_item_{key}.mesh', PAL+(GL if 'pickup_glass' in sub else []), uid=uid); uid += 1
    data.append((key, title, meshes[0], tuple((a+b)/2 for a, b in zip(lo, hi)), price))
# wheel: rim + tyre lying on an octagonal prism so it can roll and lie flat
sub = load_mesh('pickup_rim.mesh'); R, HW = 0.39, 0.12
cyl(sub, 'pickup_tire', R, [(0.236, -0.105), (0.30, -HW), (0.37, -0.108), (R, -0.08), (R, 0.08), (0.37, 0.108), (0.30, HW), (0.236, 0.105)], 28, 'x')
P = [(-HW, 0, 0), (HW, 0, 0)]                     # node 0/1 on the axle, node 4 toward +z: fixes the mesh frame
ring = [(R*math.cos(math.pi*i/4), R*math.sin(math.pi*i/4)) for i in range(8)]
P = [(-HW, 0.0, 0.0), (HW, 0.0, 0.0), (-HW, R, 0.0), (HW, R, 0.0), (-HW, 0.0, R), (HW, 0.0, R)] + [(s*HW, y, z) for s in (-1, 1) for z, y in ring if not (abs(z) < 1e-6 and y > 0) and not (abs(y) < 1e-6 and z > 0)]
write_mesh(os.path.join(PK, 'rigit_item_wheel.mesh'), shift(sub, (-HW, 0, 0)))
truck(PK, 'rigit_item_wheel', 'Wheel', 26, None, 'rigit_item_wheel.mesh', PAL+TI, nodes=[(x+HW, y+R, z) for x, y, z in P], uid=uid); uid += 1
# brake pads: a pair of pads on backing plates
sub = {}; box(sub, 'pickup_palette', (0, .16, 0, .07, 0, .012), (.125, .375)); box(sub, 'pickup_palette', (.02, .14, .008, .062, .012, .026), (.375, .375))
box(sub, 'pickup_palette', (0, .16, 0, .07, .05, .062), (.125, .375)); box(sub, 'pickup_palette', (.02, .14, .008, .062, .036, .05), (.375, .375))
write_mesh(os.path.join(PK, 'rigit_item_pads.mesh'), sub); truck(PK, 'rigit_item_pads', 'Brake pads', 3, (.16, .08, .08), 'rigit_item_pads.mesh', PAL, uid=uid); uid += 1

# ---- cargo and supplies ----
def mats(L):
    s = ''
    for n, (r, g, b) in L.items(): s += f'material rigit_it_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {r} {g} {b}\n      diffuse {r} {g} {b}\n    }}\n  }}\n}}\n'
    return s
open(os.path.join(IT, 'rigit_items.material'), 'w').write(mats(dict(wood=(.62,.45,.26), slat=(.50,.35,.19), steel=(.6,.62,.65), blue=(.12,.28,.60), red=(.78,.12,.10), yellow=(.95,.76,.1), dark=(.16,.16,.18), white=(.9,.9,.88), green=(.2,.45,.25)))
  + 'material rigit_item_hidden\n{\n  technique\n  {\n    pass\n    {\n      colour_write off\n      depth_write off\n    }\n  }\n}\n')
M = lambda n: 'rigit_it_'+n
def crate(key, title, kg, w, h, d, a, b, uid):
    sub = {}; t = 0.03
    box(sub, M(a), (t, w-t, t, h-t, t, d-t))
    for x in (0, w-2*t):
        for z in (0, d-2*t): box(sub, M(b), (x, x+2*t, 0, h, z, z+2*t))
    for y in (0, h-2*t):
        for z in (0, d-t): box(sub, M(b), (0, w, y, y+2*t, z, z+t))
        for x in (0, w-t): box(sub, M(b), (x, x+t, y, y+2*t, 0, d))
    write_mesh(os.path.join(IT, f'rigit_{key}.mesh'), sub); truck(IT, f'rigit_{key}', title, kg, (w, h, d), f'rigit_{key}.mesh', None, uid=uid)
crate('crate', 'Supply crate', 30, .55, .45, .55, 'wood', 'slat', uid); uid += 1
crate('crate_fragile', 'Fragile crate', 22, .50, .50, .50, 'white', 'red', uid); uid += 1
crate('crate_heavy', 'Machine parts', 90, .70, .50, .60, 'steel', 'dark', uid); uid += 1
crate('crate_blast', 'Blasting supplies', 35, .60, .40, .45, 'yellow', 'dark', uid); uid += 1
sub = {}; cyl(sub, M('blue'), .22, [(0, 0), (.22, 0), (.22, .27), (.23, .28), (.23, .30), (.22, .31), (.22, .60), (0, .60)], 20, 'y', c=(.22, 0, .22))
write_mesh(os.path.join(IT, 'rigit_drum.mesh'), sub); truck(IT, 'rigit_drum', 'Chemical drum', 60, (.44, .60, .44), 'rigit_drum.mesh', None, uid=uid); uid += 1

S = ['// Generated by rigit/tools/export_items.py: removable body parts of the Redhorn pickup.', '// Positions are in the truck\'s own frame (x back, y up, z left), relative to node 9.',
     'array<string> PT_KEY   = {' + ', '.join(f'"{d[0]}"' for d in data) + '};', 'array<string> PT_TITLE = {' + ', '.join(f'"{d[1]}"' for d in data) + '};', 'array<string> PT_MESH  = {' + ', '.join(f'"{d[2]}"' for d in data) + '};',
     'array<vector3> PT_POS  = {' + ', '.join('vector3(%.3f, %.3f, %.3f)' % (d[3][0]-.71, d[3][1]-.5, d[3][2]+.45) for d in data) + '};', 'array<int> PT_PRICE = {' + ', '.join(str(d[4]) for d in data) + '};', '']
open(os.path.join(HERE, '..', 'scripts', 'rigit_parts_data.as'), 'w').write('\n'.join(S))
print(uid-1, 'items'); print('\n'.join(S))
