"""Rig It test level: writes rigit/content/test/ (rigit_test.terrn2 and everything it uses).

Flat 1 km asphalt yard with
  - a garage: 2-post lift (physics actor), control post, workbench, floor guide lines and front wheel stops
    that put the Redhorn pickup's lift points over the pads
  - gas cans by the bench, a gas station outside (refuel works there)
  - one of each building type and tree type
  - a grade course: ramps at 6, 8, 12, 20 and 30 %, and a speed-bump strip
The pickup starts outside the garage door, facing in.
"""
import os, shutil, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, '..', 'content')
OUT = os.path.join(CONTENT, 'test')
YARD = os.path.join(CONTENT, 'yard'); WORLD = os.path.join(CONTENT, 'world')
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)

# ---- terrain: the flat asphalt yard, renamed ----
for f in ('simple2-asphalt_diffusespecular.dds', 'simple2-asphalt_normalheight.dds', 'simple2_groundmodel.cfg', 'simple2_landuse.cfg', 'simple2_traction.png'):
    shutil.copy(os.path.join(YARD, f), OUT)
otc = open(os.path.join(YARD, 'rigit_yard.otc')).read().replace('rigit_yard-page-0-0.otc', 'rigit_test-page-0-0.otc')
open(os.path.join(OUT, 'rigit_test.otc'), 'w').write(otc)
shutil.copy(os.path.join(YARD, 'rigit_yard-page-0-0.otc'), os.path.join(OUT, 'rigit_test-page-0-0.otc'))
shutil.copy(os.path.join(YARD, 'rigit_yard-mini.png'), os.path.join(OUT, 'rigit_test-mini.png'))
# ---- shared assets from the world ----
for pat in ('rigit_gas_station.mesh', 'rigit_buildings.material', 'rigit_bld_office.png', 'rigit_bld_brick.png', 'rigit_bld_house.png',
            'rigit_bld_warehouse.png', 'rigit_bld_roof.png', 'rigit_tree_*.mesh', 'rigit_trees.material', 'rigit_tree_palette.png'):
    for f in glob.glob(os.path.join(WORLD, pat)): shutil.copy(f, OUT)
shutil.copy(os.path.join(WORLD, 'rigit_gas_station.odef'), OUT)

# ---- mesh writer ----
def write_mesh(name, subs):
    x = ['<mesh><submeshes>']
    for mat, (vs, fs) in subs.items():
        if not fs: continue
        x.append(f'<submesh material="{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">')
        x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
        x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
        x += [f'<vertex><position x="{p[0]:.3f}" y="{p[1]:.3f}" z="{p[2]:.3f}"/><normal x="{n[0]:.3f}" y="{n[1]:.3f}" z="{n[2]:.3f}"/><texcoord u="{uv[0]:.3f}" v="{uv[1]:.3f}"/></vertex>' for p, n, uv in vs]
        x.append('</vertexbuffer></geometry></submesh>')
    x.append('</submeshes></mesh>'); p = os.path.join(OUT, name)
    open(p+'.xml', 'w').write(''.join(x))
    subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', p+'.xml', p], check=True); os.remove(p+'.xml')

def box(sub, x0, x1, y0, y1, z0, z1, tile=None):
    """Axis-aligned box, outward faces. tile = (u metres, v metres) per texture repeat."""
    vs, fs = sub
    faces = [((1, 0, 0), [(x1,y0,z0), (x1,y0,z1), (x1,y1,z1), (x1,y1,z0)]), ((-1, 0, 0), [(x0,y0,z1), (x0,y0,z0), (x0,y1,z0), (x0,y1,z1)]),
             ((0, 0, 1), [(x1,y0,z1), (x0,y0,z1), (x0,y1,z1), (x1,y1,z1)]), ((0, 0, -1), [(x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0)]),
             ((0, 1, 0), [(x0,y1,z0), (x1,y1,z0), (x1,y1,z1), (x0,y1,z1)]), ((0, -1, 0), [(x0,y0,z1), (x1,y0,z1), (x1,y0,z0), (x0,y0,z0)])]
    tu, tv = tile or (1e9, 1e9)
    for n, q in faces:
        k = len(vs)
        w = max(abs(q[1][0]-q[0][0]), abs(q[1][2]-q[0][2]), abs(q[1][1]-q[0][1])); h = max(abs(q[2][1]-q[1][1]), abs(q[2][2]-q[1][2]), abs(q[2][0]-q[1][0]))
        uv = [(0, h/tv), (w/tu, h/tv), (w/tu, 0), (0, 0)] if tile else [(0, 1), (1, 1), (1, 0), (0, 0)]
        for p, t in zip(q, uv): vs.append((p, n, t))
        fs += [(k, k+2, k+1), (k, k+3, k+2)]

def odef(name, mesh, boxes, extra=()):
    L = [mesh, '1, 1, 1', 'standard'] + list(extra)
    for b in boxes:
        L += ['beginbox', 'boxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f' % b, 'stdfriction concrete', 'endbox']
    open(os.path.join(OUT, name+'.odef'), 'w').write('\n'.join(L+['end'])+'\n')

MAT = open(os.path.join(OUT, 'rigit_test.material'), 'w')
def material(name, amb, dif, spec=(0.1, 0.1, 0.1, 8)):
    MAT.write(f'''material {name}
{{
  technique
  {{
    pass
    {{
      ambient {amb[0]} {amb[1]} {amb[2]}
      diffuse {dif[0]} {dif[1]} {dif[2]}
      specular {spec[0]} {spec[1]} {spec[2]} {spec[3]}
      cull_hardware none
    }}
  }}
}}
''')
material('rigit_test_wall', (0.45, 0.45, 0.47), (0.72, 0.72, 0.74))
material('rigit_test_roof', (0.30, 0.31, 0.33), (0.45, 0.46, 0.48))
material('rigit_test_bench', (0.35, 0.22, 0.10), (0.55, 0.36, 0.18))
material('rigit_test_yellow', (0.50, 0.40, 0.05), (0.95, 0.78, 0.10), (0.4, 0.4, 0.4, 20))
material('rigit_test_dark', (0.12, 0.12, 0.13), (0.20, 0.20, 0.22))
material('rigit_test_red', (0.45, 0.06, 0.05), (0.85, 0.12, 0.10))
MAT.close()

# ---- the garage (local coordinates centred on the lift; x along the bay, door at +x) ----
LX, LZ = 517.0, 470.0                       # lift centre in the yard
X0, X1, Z0, Z1, H, T = -8.0, 8.0, -5.5, 5.5, 5.0, 0.3
DOOR_Z, DOOR_H = 2.5, 4.2
wall, roof, bench, yel, dark, red = ([], []), ([], []), ([], []), ([], []), ([], []), ([], [])
coll = []
def solid(sub, *b, collide=True):
    box(sub, *b);
    if collide: coll.append(b)
solid(wall, X0-T, X0, 0, H, Z0-T, Z1+T)                        # back wall
solid(wall, X0, X1, 0, H, Z0-T, Z0)                            # side walls
solid(wall, X0, X1, 0, H, Z1, Z1+T)
solid(wall, X1, X1+T, 0, H, Z0-T, -DOOR_Z)                     # front wall either side of the door
solid(wall, X1, X1+T, 0, H, DOOR_Z, Z1+T)
solid(wall, X1, X1+T, DOOR_H, H, -DOOR_Z, DOOR_Z, collide=False)  # over the door
solid(roof, X0-T, X1+T, H, H+0.25, Z0-T, Z1+T, collide=False)
solid(bench, X0, X0+0.8, 0, 0.92, -4.0, 4.0)                    # workbench along the back wall
solid(dark, X0+0.05, X0+0.75, 0.92, 0.96, -4.0, 4.0, collide=False)
# lift control post beside the post with the controls (+z side), facing the door
solid(dark, 0.55, 0.75, 0, 1.0, 1.95, 2.15)
solid(yel, 0.45, 0.85, 1.0, 1.6, 1.90, 2.20)
solid(red, 0.86, 0.88, 1.38, 1.48, 1.98, 2.06, collide=False)   # "up" button
solid(dark, 0.86, 0.88, 1.18, 1.28, 1.98, 2.06, collide=False)  # "down" button
# floor guide lines for the wheel tracks, and front wheel stops: park the pickup with its front
# tyres against the stops and its frame lift points are over the pads (front axle 1.42 m ahead of centre)
for s in (-1, 1):
    box(yel, -1.4, X1, 0.004, 0.012, s*0.85-0.05, s*0.85+0.05)
FRONT_AXLE = -1.42; TYRE_R = 0.39
for s in (-1, 1):
    solid(yel, FRONT_AXLE-TYRE_R-0.32, FRONT_AXLE-TYRE_R-0.02, 0, 0.10, s*0.85-0.25, s*0.85+0.25)
write_mesh('rigit_test_garage.mesh', {'rigit_test_wall': wall, 'rigit_test_roof': roof, 'rigit_test_bench': bench,
                                       'rigit_test_yellow': yel, 'rigit_test_dark': dark, 'rigit_test_red': red})
odef('rigit_test_garage', 'rigit_test_garage.mesh', coll)

# ---- one of each building type ----
bld = {}
def building(name, mat, w, d, h, tile):
    sub = ([], []); box(sub, -w/2, w/2, 0, h, -d/2, d/2, tile)
    r = ([], []); box(r, -w/2-0.2, w/2+0.2, h, h+0.3, -d/2-0.2, d/2+0.2, (4, 4))
    write_mesh(name+'.mesh', {mat: sub, 'rigit_bld_roof': r})
    odef(name, name+'.mesh', [(-w/2, w/2, 0, h, -d/2, d/2)])
building('rigit_test_house', 'rigit_bld_house', 10, 8, 6.5, (5, 3.2))
building('rigit_test_shop', 'rigit_bld_brick', 14, 10, 7.5, (5, 3.5))
building('rigit_test_office', 'rigit_bld_office', 16, 16, 28, (4, 3.5))
building('rigit_test_warehouse', 'rigit_bld_warehouse', 24, 16, 9, (6, 4.5))

# ---- trees: each tree mesh with a trunk collision box ----
for kind in ('pine', 'spruce', 'oak'):
    odef(f'rigit_test_tree_{kind}', f'rigit_tree_{kind}.mesh', [(-0.25, 0.25, 0, 4, -0.25, 0.25)])

# ---- speed bump ----
b = ([], []); box(b, -3, 3, 0, 0.10, -0.25, 0.25)
write_mesh('rigit_test_bump.mesh', {'rigit_test_yellow': b}); odef('rigit_test_bump', 'rigit_test_bump.mesh', [(-3, 3, -0.2, 0.10, -0.25, 0.25)])

# ---- object list ----
T = ['// Rig It test level (generated by rigit/tools/export_test_level.py)', '']
T += [f'{LX}, 0, {LZ}, 0, 0, 0, rigit_test_garage', f'{LX}, 0, {LZ}, 0, 0, 0, truck rigit_lift.truck']
for k in range(4):                                             # gas cans by the bench
    T.append(f'{LX+X0+1.4:.1f}, 0.35, {LZ-3.0+k*1.6:.1f}, 0, {k*25}, 0, load rigit_gascan.load')
T += ['560, 0, 500, 0, 0, 0, rigit_gas_station']
T += ['480, 0, 535, 0, 0, 0, rigit_test_house', '462, 0, 535, 0, 0, 0, rigit_test_shop',
      '440, 0, 535, 0, 0, 0, rigit_test_office', '412, 0, 535, 0, 0, 0, rigit_test_warehouse']
for k, kind in enumerate(['pine', 'spruce', 'oak']*3):
    T.append(f'{565+k*7}, 0, 432, 0, {k*40}, 0, rigit_test_tree_{kind}')
for k in range(10):                                            # bump strip, 8 m apart
    T.append(f'600, 0, {520+k*8}, 0, 0, 0, rigit_test_bump')
# grade course: five lanes heading north, each up to 4 m at its grade, flat top, back down
T += ['']
for k, g in enumerate((0.06, 0.08, 0.12, 0.20, 0.30)):
    x = 630 + k*14; z = 300.0; L = 4.0/g
    pts = [(x, 0.0, z), (x, 0.0, z+15)]
    n = max(4, int(L/6))
    for i in range(1, n+1): pts.append((x, 4.0*i/n, z+15+L*i/n))
    pts += [(x, 4.0, z+15+L+25)]
    for i in range(1, n+1): pts.append((x, 4.0-4.0*i/n, z+15+L+25+L*i/n))
    pts += [(x, 0.0, z+15+2*L+25+15)]
    T += [f'// grade test lane: {int(g*100)} %', 'begin_procedural_roads', 'smoothing_num_splits 0', 'collision_enabled true']
    T += ['  %.2f, %.2f, %.2f, 0, -90, 0, 6.0, 0.5, 0.5, flat' % p for p in pts]
    T += ['end_procedural_roads']
open(os.path.join(OUT, 'rigit_test.tobj'), 'w').write('\n'.join(T)+'\n')

open(os.path.join(OUT, 'rigit_test.terrn2'), 'w').write('''[General]
Name = Rig It Test Level
GeometryConfig = rigit_test.otc
Water=0
AmbientColor = 1, 1, 1
StartPosition = 548 0 470
SandStormCubeMap = tracks/skyboxcol
Gravity = -9.81
CategoryID = 129
Version = 2
GUID = 3c8d2e71-5a94-4b0e-8f26-1d7e9a4c0b58
TractionMap = simple2_landuse.cfg

[Authors]
terrain = Rig It

[Objects]
rigit_test.tobj=
''')
print('test level written:', len(os.listdir(OUT)), 'files')
