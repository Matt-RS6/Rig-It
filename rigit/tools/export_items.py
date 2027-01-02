"""Loose items (not vehicles): every removable pickup part, cut from the pickup's own meshes, plus crates, cans,
brake pads, drums and so on. Writes the item pack rigit/items/ (meshes, materials, textures) and
scripts/rigit_item_defs.as with each one's shape, size and weight (see source/main/physics/LooseItem.h).
Also writes scripts/rigit_parts_data.as: where each part sits on the truck."""
import os, sys, shutil, subprocess, math, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, '..', 'content')
PK = os.path.join(C, 'pickup'); IT = os.path.join(HERE, '..', 'items'); os.makedirs(IT, exist_ok=True); [os.remove(os.path.join(IT, f)) for f in os.listdir(IT) if not f.startswith(('rigit_car', 'rigit_custom', 'rigit_bike'))]      # the cars come from tools/traffic, rigit_custom from build_custom.py

def load_mesh(name, folder=None):
    p = '/tmp/_m.xml'; subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', os.path.join(folder or PK, name), p], check=True)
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
        U = U or [(.5, .5)]*len(P)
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

DEFS = []
BOX, DRUM, WHEEL = 0, 1, 2
def item(key, mesh, size, kg, shape=BOX): DEFS.append((key, mesh, tuple(size), shape, kg))
REMAP = {'pickup_belt': 'rigit_item_belt', 'pickup_kpal': 'rigit_item_kpal', 'pickup_klens': 'rigit_item_glass', 'pickup_palette': 'rigit_item_palette', 'pickup_glass': 'rigit_item_glass', 'pickup_tire': 'rigit_item_tire', 'rigit_gascan_paint': 'rigit_item_gascan', 'pickup_kface': 'rigit_item_kface', **{f'pickup_lit_{k}': f'rigit_it_lit_{k}' for k in 'wolkgbf'}}
def own(sub): return {REMAP.get(m, m): v for m, v in sub.items()}
for f in ('pickup_palette.png', 'pickup_glass.png', 'pickup_tire.png', 'pickup_kpal.png', 'pickup_kface.png', 'pickup_belt.png'): shutil.copy(os.path.join(PK, f), IT)

# every truck part, from the same list the truck itself is built from
sys.path.insert(0, os.path.join(HERE, 'truck'))
from catalogue import SLOTS, KINDS, KIND, PRESETS, ABOUT, ROOM, HOLD, SEAT_END, PLACE, stock
from dims import FRAMES, WHEELS, LIFTS, WHL
from model_tail import TAIL
sys.path.append(os.path.join(HERE, 'kumo')); import catalogue_kumo as KU
def merged(names):
    out = {}
    for n in names:
        for m, (vs, fs) in load_mesh(f'pickup_{n}.mesh').items():
            V, F = out.setdefault(m, ([], [])); k = len(V); V += vs; F += [(a+k, b+k, c+k) for a, b, c in fs]
    return out
# dash, column and steering wheel come from tools/person/build_cockpit.py: colours of their own, and axes of their own (x to the left, y up, z to the front, from a point 1 m behind the axle and 1 m up)
CK = dict(dark='black_trim', grey='frame_black', metal='steel', dial='wheel_paint', tan='wood', orange='lamp_amber'); COCKPIT = dict(dash_u='rigit_dash_u', column_u='rigit_column_u', swheel_u='rigit_steer')
from dims import PALETTE
def cockpit(id):
    out = {}; turn = (lambda p, o: p) if id == 'swheel_u' else (lambda p, o: (o-p[2], o+p[1], p[0]))
    for m, (vs, fs) in load_mesh(COCKPIT[id]+'.mesh').items():
        i = PALETTE.index(CK[m[9:]]); V, F = out.setdefault('pickup_palette', ([], [])); k = len(V); V += [(turn(p, 1.), turn(n, 0.), ((i%4)*.25+.125, (i//4)*.25+.125)) for p, n, _ in vs]; F += [(a+k, b+k, c+k) for a, b, c in fs]
    return out
BOUNDS = {}
for k in KINDS:
    if k['id'] in WHEELS or k['id'] == 'pads': continue
    names = [k['id'], 'fan_'+k['id'][7:]] if k['slots'][0] == 'engine' else ['arm_low_L','arm_up_L','knuckle_L','tierod_L'] if k['id'] in ('hub','hub_x') else ['bed_tow','tow_bar'] if k['id'] == 'bed_tow' else ['sleeper','sleeper_legs'] if k['id'] == 'sleeper' else ['bed_fifth','fifth_plate'] if k['id'] == 'bed_fifth' else [k['id'], 'airfilter'+k['id'][6:]] if k['id'] in ('intake_d4','intake_d6') else [k['id'], 'airfilter'+k['id'][6:9]] if k['id'] in ('intake_d4_s','intake_d6_s') else [k['mesh']]
    sub = cockpit(k['id']) if k['id'] in COCKPIT else merged(names); lo, hi = bounds(sub); size = [max(0.08, b-a) for a, b in zip(lo, hi)]; BOUNDS[k['id']] = (lo, hi)
    write_mesh(os.path.join(IT, f"rigit_item_{k['id']}.mesh"), own(shift(sub, lo))); item(k['id'], f"rigit_item_{k['id']}.mesh", size, k['kg'])
for k in KINDS:
    if 'steering_wheel' in k['slots']: BOUNDS[k['id']] = ((1.17, .98, .21), (1.38, 1.32, .59))      # as a prop it has its own axes
for k in LIFTS: BOUNDS[k] = bounds(load_mesh(f'pickup_{k}_f.mesh'))      # on the truck it is not the kit from the box
# wheels: rim + tyre lying on an octagonal prism so it can roll and lie flat. And the two apart: a bare rim, and a tire with nothing in it (scripts/rigit_tires.as takes them off each other)
def tread(sub, tr, hollow=False):
    T = WHL.TIRES[tr]; R, HW = T[3], T[4]/2; i = T[2]*.0127+(.0328 if T[0] == 'u' else -.0005); m = i+(R-i)*.40; e = .04 if T[0] == 'u' else .035
    cyl(sub, 'pickup_tire', R, [(i, .015-HW), (m, -HW), (R-.02, .012-HW), (R, e-HW), (R, HW-e), (R-.02, HW-.012), (m, HW), (i, HW-.015)], 28, 'x')
    if hollow: cyl(sub, 'pickup_tire', R, [(i, HW-.015), (m, HW-.025), (R-.03, HW-e), (R-.03, e-HW), (m, .025-HW), (i, .015-HW)], 28, 'x')
    return sub
for w, (rim, tr) in WHL.WHEELS.items(): R, W = WHL.radius(w), WHL.width(w); write_mesh(os.path.join(IT, f'rigit_item_{w}.mesh'), own(tread(load_mesh(f'pickup_{WHL.mesh(rim)}.mesh'), tr))); item(w, f'rigit_item_{w}.mesh', (W, 2*R, 2*R), WHL.kg(w), WHEEL)
for r, q in WHL.RIMS.items(): D = 2*WHL.bead(r)+.045; write_mesh(os.path.join(IT, f'rigit_item_{r}.mesh'), own(load_mesh(f'pickup_{WHL.mesh(r)}.mesh'))); item(r, f'rigit_item_{r}.mesh', (WHL.TIRES[q[4]][4]-.01, D, D), q[5], WHEEL)
for tr, T in WHL.TIRES.items(): write_mesh(os.path.join(IT, f'rigit_item_{tr}.mesh'), own(tread({}, tr, True))); item(tr, f'rigit_item_{tr}.mesh', (T[4], 2*T[3], 2*T[3]), T[6], WHEEL)
for c, q in (('hubcap_15', .40), ('hubcap_14', .37)):      # covers: drawn from their middle, like wheels
    sub = load_mesh(f'pickup_k_{c}.mesh'); lo, hi = bounds(sub); m = (lo[0]+hi[0])/2; write_mesh(os.path.join(IT, f'rigit_item_{c}.mesh'), own(shift(sub, (m, 0, 0)))); item(c, f'rigit_item_{c}.mesh', (hi[0]-lo[0], q, q), 1, WHEEL)
# everything made for the Kumo. An engine lies across that car: loose, and on a stand, it is turned the way the truck's lie, so stand and hoist need to know nothing about it (LOOSE: its corner and size then)
def kumo(names): return merged(['k_'+n for n in names])
LOOSE = {}; BELL_Z = bounds(kumo(['engine_224p']))[1][2]
def lengthwise(sub): return {m: ([((p[2]+.36-BELL_Z, p[1]+.24, -p[0]), (n[2], n[1], -n[0]), t) for p, n, t in vs], fs) for m, (vs, fs) in sub.items()}
for k in KU.KINDS:
    if k['id'] in WHL.WHEELS: continue
    sub = kumo(k['mesh']); lo, hi = BOUNDS[k['id']] = bounds(sub)
    if k['id'].startswith('cab_'): continue                                                    # the body is the car: it never lies about
    if k['slots'][0] in ('engine', 'head', 'intake', 'manifold', 'inj_pump'): sub = lengthwise(sub); lo, hi = LOOSE[k['id']] = bounds(sub)
    write_mesh(os.path.join(IT, f"rigit_item_{k['id']}.mesh"), own(shift(sub, lo))); item(k['id'], f"rigit_item_{k['id']}.mesh", [max(.08, b-a) for a, b in zip(lo, hi)], k['kg'])
# brake pads: a pair of pads on backing plates
sub = {}; box(sub, 'pickup_palette', (0, .16, 0, .07, 0, .012), (.125, .375)); box(sub, 'pickup_palette', (.02, .14, .008, .062, .012, .026), (.375, .375))
box(sub, 'pickup_palette', (0, .16, 0, .07, .05, .062), (.125, .375)); box(sub, 'pickup_palette', (.02, .14, .008, .062, .036, .05), (.375, .375))
write_mesh(os.path.join(IT, 'rigit_item_pads.mesh'), own(sub)); item('pads', 'rigit_item_pads.mesh', (.16, .07, .062), 3)

# ---- cargo and supplies ----
def mats(L):
    s = ''
    for n, (r, g, b) in L.items(): s += f'material rigit_it_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {r} {g} {b}\n      diffuse {r} {g} {b}\n    }}\n  }}\n}}\n'
    return s
open(os.path.join(IT, 'rigit_items.material'), 'w').write(mats(dict(wood=(.62,.45,.26), slat=(.50,.35,.19), steel=(.6,.62,.65), blue=(.12,.28,.60), red=(.78,.12,.10), yellow=(.95,.76,.1), dark=(.16,.16,.18), white=(.9,.9,.88), green=(.2,.45,.25), orange=(.90,.34,.06), lit_w=(.91,.91,.89), lit_o=(.81,.30,.10), lit_l=(.77,.75,.49), lit_k=(.15,.16,.10), lit_g=(.35,.80,.42), lit_b=(.35,.54,.95), lit_f=(.49,.49,.48)))
  + ''.join(f'''material rigit_item_{n}
{{
  technique
  {{
    pass
    {{
      ambient 1 1 1
      diffuse 1 1 1
      specular {sp} {sp} {sp} 24
      texture_unit
      {{
        texture {t}
      }}
    }}
  }}
}}
''' for n, t, sp in (('palette', 'pickup_palette.png', .25), ('kpal', 'pickup_kpal.png', .10), ('belt', 'pickup_belt.png', .05), ('kface', 'pickup_kface.png', .05), ('tire', 'pickup_tire.png', .05), ('gascan', 'rigit_gascan.png', .2)))
  + '''material rigit_item_glass
{
  technique
  {
    pass
    {
      ambient 1 1 1
      diffuse 1 1 1
      scene_blend alpha_blend
      depth_write off
      cull_hardware none
      texture_unit
      {
        texture pickup_glass.png
      }
    }
  }
}
''')
M = lambda n: 'rigit_it_'+n
def crate(key, title, kg, w, h, d, a, b):
    sub = {}; t = 0.03
    box(sub, M(a), (t, w-t, t, h-t, t, d-t))
    for x in (0, w-2*t):
        for z in (0, d-2*t): box(sub, M(b), (x, x+2*t, 0, h, z, z+2*t))
    for y in (0, h-2*t):
        for z in (0, d-t): box(sub, M(b), (0, w, y, y+2*t, z, z+t))
        for x in (0, w-t): box(sub, M(b), (x, x+t, y, y+2*t, 0, d))
    write_mesh(os.path.join(IT, f'rigit_{key}.mesh'), sub); item(key, f'rigit_{key}.mesh', (w, h, d), kg)
crate('crate', 'Supply crate', 30, .55, .45, .55, 'wood', 'slat')
crate('crate_fragile', 'Fragile crate', 22, .50, .50, .50, 'white', 'red')
crate('crate_heavy', 'Machine parts', 90, .70, .50, .60, 'steel', 'dark')
crate('crate_blast', 'Blasting supplies', 35, .60, .40, .45, 'yellow', 'dark')
sub = {}; cyl(sub, M('blue'), .22, [(0, 0), (.22, 0), (.22, .27), (.23, .28), (.23, .30), (.22, .31), (.22, .60), (0, .60)], 20, 'y', c=(.22, 0, .22))
write_mesh(os.path.join(IT, 'rigit_drum.mesh'), sub); item('drum', 'rigit_drum.mesh', (.46, .60, .46), 60, DRUM)

# fluids: a jug with a handle and a cap, one shape in three colours; a clutch kit in its box, disc on top
def jug(key, body, cap, kg):
    sub = {}; w, h, d = .12, .30, .19
    box(sub, M(body), (0, w, 0, .20, 0, d)); vs, fs = sub[M(body)]                                       # sloped shoulder, spout at the front, handle at the back
    for n, q in [((0,.6,.8),[(0,.20,d),(w,.20,d),(w-.03,.255,.075),(.03,.255,.075)]), ((0,.6,-.8),[(w,.20,0),(0,.20,0),(.03,.255,.025),(w-.03,.255,.025)]), ((.87,.5,0),[(w,.20,d),(w,.20,0),(w-.03,.255,.025),(w-.03,.255,.075)]), ((-.87,.5,0),[(0,.20,0),(0,.20,d),(.03,.255,.075),(.03,.255,.025)]), ((0,1,0),[(.03,.255,.075),(w-.03,.255,.075),(w-.03,.255,.025),(.03,.255,.025)])]:
        k = len(vs); vs += [(p, n, (.5, .5)) for p in q]; fs += [(k, k+1, k+2), (k, k+2, k+3)]
    box(sub, M(body), (.045, .075, .225, .285, .150, .175)); box(sub, M(body), (.047, .073, .262, .283, .060, .172)); cyl(sub, M(cap), .02, [(0, .255), (.020, .255), (.020, .300), (0, .300)], 10, 'y', c=(w/2, 0, .050))
    box(sub, M('white'), (-.001, w+.001, .055, .150, .025, d-.025)); write_mesh(os.path.join(IT, f'rigit_{key}.mesh'), sub); item(key, f'rigit_{key}.mesh', (w, h, d), kg)
jug('oil', 'yellow', 'dark', 5); jug('coolant', 'green', 'dark', 5); jug('atf', 'red', 'dark', 5)
sub = {}; box(sub, M('slat'), (0, .34, 0, .08, 0, .34)); cyl(sub, M('steel'), .15, [(0, .08), (.150, .08), (.150, .092), (0, .092)], 20, 'y', c=(.17, 0, .17)); cyl(sub, M('dark'), .14, [(.075, .093), (.142, .093), (.142, .098), (.075, .098)], 20, 'y', c=(.17, 0, .17)); cyl(sub, M('steel'), .05, [(0, .092), (.045, .092), (.045, .112), (0, .112)], 12, 'y', c=(.17, 0, .17))
write_mesh(os.path.join(IT, 'rigit_clutch_kit.mesh'), sub); item('clutch_kit', 'rigit_clutch_kit.mesh', (.34, .112, .34), 9)

# engine stand: a T on four casters, a mast, and a plate with four arms the back of an engine bolts to (at STAND_AT in rigit_wrench.as)
def bar(sub, mat, p, q, w, h):
    """A square tube between two points that share the same z"""
    L = math.dist(p, q); ux, uy = (q[0]-p[0])/L, (q[1]-p[1])/L; nx, ny = -uy, ux; vs, fs = sub.setdefault(mat, ([], []))
    c = lambda a, n, z: (a[0]+nx*n*h/2, a[1]+ny*n*h/2, a[2]+z*w/2); N = lambda n, z: (nx*n, ny*n, z)
    for nm, F in ((N(1,0), (c(p,1,1),c(q,1,1),c(q,1,-1),c(p,1,-1))), (N(-1,0), (c(p,-1,-1),c(q,-1,-1),c(q,-1,1),c(p,-1,1))), (N(0,1), (c(p,-1,1),c(q,-1,1),c(q,1,1),c(p,1,1))), (N(0,-1), (c(p,1,-1),c(q,1,-1),c(q,-1,-1),c(p,-1,-1)))):
        k = len(vs); vs += [(v, nm, (.5,.5)) for v in F]; fs += [(k, k+1, k+2), (k, k+2, k+3)]
def zcyl(sub, mat, r, z0, z1, c, seg=12):
    t = {}; cyl(t, mat, r, [(0, z0), (r, z0), (r, z1), (0, z1)], seg); V, F = t[mat]; vs, fs = sub.setdefault(mat, ([], [])); k = len(vs)
    vs += [((p[0]+c[0], p[2]*-1+c[1], p[1]+c[2]), (n[0], -n[2], n[1]), u) for p, n, u in V]; fs += [(a+k, b+k, d+k) for a, b, d in F]
sub = {}; B, S_, D = M('blue'), M('steel'), M('dark')
box(sub, B, (.04, 1.03, .10, .17, .365, .435)); box(sub, B, (.04, .11, .10, .17, .14, .66)); box(sub, B, (.95, 1.03, .10, .17, .02, .78)); box(sub, B, (.94, 1.01, .17, .93, .365, .435)); bar(sub, B, (.52, .16, .40), (.95, .60, .40), .05, .05)
for x, z in ((.075, .17), (.075, .63), (.99, .06), (.99, .74)):
    box(sub, S_, (x-.028, x+.028, .078, .10, z-.028, z+.028)); zcyl(sub, D, .045, -.016, .016, (x, .045, z)); box(sub, S_, (x-.012, x+.012, .04, .085, z+.018, z+.024)); box(sub, S_, (x-.012, x+.012, .04, .085, z-.024, z-.018))
cyl(sub, S_, .05, [(0, .80), (.050, .80), (.050, 1.08), (0, 1.08)], 14, 'x', c=(0, .86, .40)); cyl(sub, B, .062, [(.05, .90), (.062, .90), (.062, 1.04), (.05, 1.04)], 14, 'x', c=(0, .86, .40)); cyl(sub, S_, .12, [(0, .775), (.120, .775), (.120, .80), (0, .80)], 16, 'x', c=(0, .86, .40))
box(sub, S_, (1.06, 1.085, .845, .875, .24, .56)); [zcyl(sub, D, .02, a, a+.07, (1.0725, .86, .40), 10) for a in (-.23, .16)]
for y in (-1, 1):
    for z in (-1, 1): box(sub, D, (.76, .785, .86+y*.09-.02, .86+y*.09+.02, .40+z*.09-.05, .40+z*.09+.05)); cyl(sub, S_, .014, [(0, .70), (.014, .70), (.014, .765), (0, .765)], 8, 'x', c=(0, .86+y*.09, .40+z*.125))
lo, hi = bounds(sub); sub = shift(sub, (0, lo[1], 0)); print('stand', lo, hi)
write_mesh(os.path.join(IT, 'rigit_engine_stand.mesh'), sub); item('engine_stand', 'rigit_engine_stand.mesh', (hi[0]+lo[0], hi[1]-lo[1], hi[2]+lo[2]), 45)

# a small compressor you can take along: tank, motor, handle, two feet; and the air hose, a metre of it (the script stretches it)
sub = {}; cyl(sub, M('red'), .12, [(0, .03), (.07, .02), (.12, .06), (.12, .48), (.07, .52), (0, .51)], 16, 'x', c=(0, .17, .14)); box(sub, M('dark'), (.12, .40, .28, .40, .05, .23)); box(sub, M('steel'), (.07, .13, .30, .38, .08, .20)); [box(sub, M('steel'), (.41+i*.018, .418+i*.018, .29, .39, .06, .22)) for i in range(3)]
for x in (.14, .38): box(sub, M('dark'), (x-.02, x+.02, 0, .08, .03, .25)); box(sub, M('steel'), (x-.012, x+.012, .39, .47, .13, .15))
box(sub, M('dark'), (.12, .40, .455, .485, .125, .155)); box(sub, M('white'), (.225, .295, .30, .37, .23, .245)); write_mesh(os.path.join(IT, 'rigit_compressor.mesh'), sub); item('compressor', 'rigit_compressor.mesh', (.52, .485, .28), 14)
sub = {}; cyl(sub, M('red'), .011, [(.011, 0), (.011, 1.)], 8, 'x'); write_mesh(os.path.join(IT, 'rigit_hose.mesh'), sub)

# a rolling jack in pieces the script moves (scripts/rigit_jack.as has the same numbers), and as one thing to roll about or lay in the bed; a jack stand; a creeper; ratchet straps
def rod(sub, mat, p, q, w, h=None):
    """A square bar between any two points"""
    h = h or w; d = [b-a for a, b in zip(p, q)]; L = math.hypot(*d); d = [v/L for v in d]; up = (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)
    cr = lambda a, b: (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]); s = cr(d, up); n = math.hypot(*s); s = [v/n for v in s]; t = cr(s, d); vs, fs = sub.setdefault(mat, ([], []))
    P = lambda e, i, j: tuple(e[k]+s[k]*i*w/2+t[k]*j*h/2 for k in range(3))
    for nm, F in ((s, (P(p,1,-1),P(p,1,1),P(q,1,1),P(q,1,-1))), ([-v for v in s], (P(p,-1,1),P(p,-1,-1),P(q,-1,-1),P(q,-1,1))), (t, (P(p,1,1),P(p,-1,1),P(q,-1,1),P(q,1,1))), ([-v for v in t], (P(p,-1,-1),P(p,1,-1),P(q,1,-1),P(q,-1,-1))), (d, (P(q,1,1),P(q,-1,1),P(q,-1,-1),P(q,1,-1))), ([-v for v in d], (P(p,1,-1),P(p,-1,-1),P(p,-1,1),P(p,1,1)))):
        k = len(vs); vs += [(v, tuple(nm), (.5,.5)) for v in F]; fs += [(k, k+2, k+1), (k, k+3, k+2)]
def add(sub, other, o=(0, 0, 0)):
    for m, (V, F) in other.items(): vs, fs = sub.setdefault(m, ([], [])); k = len(vs); vs += [(tuple(a+b for a, b in zip(p, o)), n, u) for p, n, u in V]; fs += [(a+k, b+k, c+k) for a, b, c in F]
JR, JS, JD = M('red'), M('steel'), M('dark'); JP, JL = .115, .62                                      # height of the arm's pivot, length of the arm
base = {}
for z in (-1, 1):
    rod(base, JR, (-.62, .085, z*.135), (.17, .115, z*.135), .014, .075); zcyl(base, JD, .036, -.014, .014, (.10, .036, z*.135))
zcyl(base, JD, .045, -.120, .120, (-.58, .045, 0)); box(base, JR, (.02, .16, .055, .145, -.128, .128)); cyl(base, JS, .034, [(0, -.30), (.034, -.30), (.034, .03), (0, .03)], 12, 'x', c=(0, .085, 0)); box(base, JD, (.10, .175, .10, .175, -.032, .032))
arm = {}
for z in (-1, 1): rod(arm, JR, (0, 0, z*.075), (-JL, 0, z*.045), .022, .062)
box(arm, JR, (-.20, -.14, -.028, .028, -.07, .07)); zcyl(arm, JS, .020, -.105, .105, (0, 0, 0)); zcyl(arm, JS, .014, -.075, .075, (-JL, 0, 0))
sad = {}; cyl(sad, JD, .058, [(0, -.030), (.030, -.030), (.030, .012), (.058, .018), (.058, .036), (.046, .036), (.046, .026), (0, .026)], 14, 'y')
pole = {}; cyl(pole, JS, .013, [(0, .0), (.013, .0), (.013, 1.02), (0, 1.02)], 10, 'x'); cyl(pole, JD, .018, [(.013, .84), (.018, .84), (.018, 1.04), (0, 1.04)], 10, 'x')
tow = {}; a_ = math.radians(56); [rod(tow, m, (.82+math.cos(a_)*q, .14+math.sin(a_)*q, .149), (.82+math.cos(a_)*w_, .14+math.sin(a_)*w_, .149), r_) for m, q, w_, r_ in ((JS, 0, .86, .024), (JD, .84, 1.04, .034))]; write_mesh(os.path.join(IT, 'rigit_jack_tow.mesh'), tow)
for n, s_ in (('base', base), ('arm', arm), ('saddle', sad), ('pole', pole)): write_mesh(os.path.join(IT, f'rigit_jack_{n}.mesh'), s_)
sub = {}; add(sub, base); add(sub, arm, (0, JP, 0)); add(sub, sad, (-JL, JP, 0))
for z in (-.045, .045): cyl(sub, JS, .013, [(0, -.52), (.013, -.52), (.013, .06), (0, .06)], 10, 'x', c=(0, .168, z)); cyl(sub, JD, .018, [(.013, -.54), (.018, -.54), (.018, -.38), (0, -.38)], 10, 'x', c=(0, .168, z))
lo, hi = bounds(sub); JACK_LO = lo; write_mesh(os.path.join(IT, 'rigit_floor_jack.mesh'), shift(sub, lo)); item('floor_jack', 'rigit_floor_jack.mesh', tuple(b-a for a, b in zip(lo, hi)), 38)
base = {}; SB, SH = .150, .36
for x in (-1, 1):
    for z in (-1, 1): rod(base, JD, (x*SB, .006, z*SB), (x*.034, SH, z*.034), .030)
    rod(base, JD, (x*SB, .010, -SB), (x*SB, .010, SB), .026, .016); rod(base, JD, (-SB, .010, x*SB), (SB, .010, x*SB), .026, .016)
box(base, JD, (-.040, .040, SH-.05, SH, -.040, .040)); rod(base, JR, (.03, SH-.03, .044), (.13, SH-.05, .044), .012)
post = {}; box(post, JS, (-.022, .022, -.375, -.012, -.022, .022)); box(post, JS, (-.055, .055, -.012, 0, -.032, .032)); [box(post, JS, (a, a+.012, 0, .016, -.032, .032)) for a in (-.055, .043)]
write_mesh(os.path.join(IT, 'rigit_stand_base.mesh'), base); write_mesh(os.path.join(IT, 'rigit_stand_post.mesh'), post)
sub = {}; add(sub, base); add(sub, post, (0, .385, 0)); lo, hi = bounds(sub); write_mesh(os.path.join(IT, 'rigit_jack_stand.mesh'), shift(sub, lo)); item('jack_stand', 'rigit_jack_stand.mesh', tuple(b-a for a, b in zip(lo, hi)), 6)
sub = {}; box(sub, JR, (.02, 1.06, .058, .076, .03, .40)); box(sub, JD, (.20, 1.02, .076, .092, .05, .38)); box(sub, JD, (.02, .19, .076, .118, .08, .35))
for x in (.08, .98):
    for z in (.06, .37): cyl(sub, JD, .024, [(0, -.010), (.024, -.010), (.024, .010), (0, .010)], 10, 'x', c=(x, .024, z)); box(sub, JS, (x-.014, x+.014, .044, .058, z-.014, z+.014))
lo, hi = bounds(sub); write_mesh(os.path.join(IT, 'rigit_creeper.mesh'), shift(sub, lo)); item('creeper', 'rigit_creeper.mesh', tuple(b-a for a, b in zip(lo, hi)), 6)
sub = {}; O_ = M('orange'); zcyl(sub, O_, .052, -.024, .024, (.06, .052, .05), 14); zcyl(sub, O_, .044, -.024, .024, (.175, .044, .055), 14); box(sub, JS, (.09, .20, 0, .030, .02, .085)); box(sub, JS, (.10, .24, .030, .040, .035, .070)); rod(sub, JD, (.235, .02, .05), (.275, .035, .05), .014)
lo, hi = bounds(sub); write_mesh(os.path.join(IT, 'rigit_straps.mesh'), shift(sub, lo)); item('straps', 'rigit_straps.mesh', tuple(b-a for a, b in zip(lo, hi)), 3)
# a portable radio: front at -z, two speakers, a dial, buttons, a handle and an antenna
sub = {}; JW = M('white'); box(sub, M('red'), (0, .36, 0, .21, .01, .11)); box(sub, JD, (.012, .348, .012, .198, 0, .012)); box(sub, JS, (.135, .225, .135, .180, -.004, .002)); box(sub, JW, (.142, .218, .145, .172, -.006, -.003)); box(sub, M('orange'), (.176, .180, .145, .172, -.008, -.005))
for x in (.068, .292): zcyl(sub, JS, .056, -.006, .003, (x, .095, 0), 18); zcyl(sub, JD, .049, -.009, .0, (x, .095, 0), 18); zcyl(sub, JS, .014, -.012, .0, (x, .095, 0), 12)
[box(sub, JS, (.142+i*.021, .157+i*.021, .095, .107, -.008, .002)) for i in range(4)]; [zcyl(sub, JW, .013, -.012, .002, (x, .050, 0), 12) for x in (.158, .202)]
rod(sub, JD, (.04, .20, .06), (.04, .262, .06), .012); rod(sub, JD, (.32, .20, .06), (.32, .262, .06), .012); rod(sub, JD, (.034, .262, .06), (.326, .262, .06), .016); rod(sub, JS, (.335, .20, .095), (.255, .42, .095), .005)
sub = {m: ([((-p[0], p[1], -p[2]), (-n[0], n[1], -n[2]), t) for p, n, t in vs], fs) for m, (vs, fs) in sub.items()}      # turned round: the front at +z
lo, hi = bounds(sub); hi = (hi[0], .275, hi[2]); write_mesh(os.path.join(IT, 'rigit_radio.mesh'), shift(sub, lo)); item('radio', 'rigit_radio.mesh', tuple(b-a for a, b in zip(lo, hi)), 3)
open(os.path.join(IT, 'rigit_items.material'), 'a').write('material rigit_it_glow\n{\n  technique\n  {\n    pass\n    {\n      lighting on\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive 1 .93 .76\n    }\n  }\n}\n')
sub = {}; box(sub, M('glow'), (-.064, .064, -.007, .007, -.049, .049)); write_mesh(os.path.join(IT, 'rigit_dome_lens.mesh'), sub)
sub = {}; box(sub, O_, (-.5, .5, -.5, .5, -.5, .5)); write_mesh(os.path.join(IT, 'rigit_strap_band.mesh'), sub)      # a cube, stretched by the script
sub = {}; box(sub, JD, (-.018, .018, -.028, .028, -.26, .26)); cyl(sub, JS, .02, [(0, -.03), (.020, -.03), (.020, -.02), (.008, -.02), (.008, .012), (0, .012)], 10, 'x'); rod(sub, JS, (-.028, -.045, 0), (-.028, .045, 0), .012); write_mesh(os.path.join(IT, 'rigit_spare_bar.mesh'), sub)      # what holds the spare up: a bar across the rim and a wing bolt, axis = the wheel's

# lamps of the starting tree, a camp fire, a tent, fireworks (rigit_fun.as, rigit_camp.as)
GLOW = dict(amber=(1,.58,.05), green=(.10,1,.22), red=(1,.10,.06), flame=(1,.42,.05), ember=(1,.80,.25), fred=(1,.22,.16), fgold=(1,.80,.32), fblue=(.35,.55,1), fgreen=(.40,1,.45), fwhite=(1,.97,.92))
open(os.path.join(IT, 'rigit_items.material'), 'a').write(''.join(f'material rigit_it_g_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive {r} {g} {b}\n      cull_hardware none\n      fog_override true none\n    }}\n  }}\n}}\n' for n, (r, g, b) in GLOW.items()))
for n in ('amber', 'green', 'red'): sub = {}; cyl(sub, 'rigit_it_g_'+n, .1, [(0, -.03), (.10, -.03), (.10, .03), (0, .03)], 16, 'x'); write_mesh(os.path.join(IT, f'rigit_lamp_{n}.mesh'), sub)
sub = {}
for i in range(5):
    a = i*1.2566; c, s = math.cos(a)*.12, math.sin(a)*.12; m = 'rigit_it_g_flame' if i % 2 else 'rigit_it_g_ember'; h = .62+.12*(i % 3)
    cyl(sub, m, .1, [(0, h), (.045, h*.62), (.10, h*.25), (.07, 0), (0, 0)][::-1], 6, 'y', c=(c, 0, s))
cyl(sub, 'rigit_it_g_ember', .1, [(0, .95), (.05, .66), (.13, .24), (.09, 0), (0, 0)][::-1], 7, 'y'); write_mesh(os.path.join(IT, 'rigit_flame.mesh'), sub)
sub = {}
for i in range(4): a = i*.785+.3; rod(sub, M('slat' if i % 2 else 'wood'), (-.42*math.cos(a), .05+.05*i, -.42*math.sin(a)), (.42*math.cos(a), .05+.05*i, .42*math.sin(a)), .10)
write_mesh(os.path.join(IT, 'rigit_firewood.mesh'), sub)
sub = {}; L, W_, H_ = 1.15, .95, 1.25                                                  # an A-frame tent, open at +x
def face(m, P):
    u, w = [[P[k][i]-P[0][i] for i in range(3)] for k in (1, 2)]; n = (u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]); l = math.hypot(*n); vs, fs = sub.setdefault(m, ([], []))
    for s_, o in ((1, 1), (-1, -1)): k = len(vs); vs += [(p, tuple(s_*v/l for v in n), (.5, .5)) for p in P]; fs += [(k, k+i, k+i+1)[::o] for i in range(1, len(P)-1)]
for s_ in (-1, 1): face(M('orange'), [(-L, 0, s_*W_), (L, 0, s_*W_), (L, H_, 0), (-L, H_, 0)][::s_]); face(M('yellow'), [(L, 0, s_*W_), (L+.28, 0, s_*(W_+.35)), (L, H_, 0)])
face(M('yellow'), [(-L, 0, -W_), (-L, 0, W_), (-L, H_, 0)]); box(sub, M('dark'), (-L, L, 0, .02, -W_, W_)); box(sub, M('blue'), (-.95, .85, .02, .12, -.38, .38)); box(sub, M('white'), (-.92, -.55, .12, .20, -.28, .28))
for x in (-L, L): rod(sub, M('steel'), (x, 0, 0), (x, H_+.05, 0), .03)
write_mesh(os.path.join(IT, 'rigit_tent.mesh'), sub)
for n in ('fred', 'fgold', 'fblue', 'fgreen', 'fwhite'):
    sub = {}
    for i in range(170):
        y = 1-2*(i+.5)/170; r = math.sqrt(1-y*y); a = i*2.39996; d = (r*math.cos(a), y, r*math.sin(a)); q = .86+.14*((i*37) % 11)/10; rod(sub, 'rigit_it_g_'+n, tuple(v*q*.90 for v in d), tuple(v*q for v in d), .011)
    write_mesh(os.path.join(IT, f'rigit_marker_{n}.mesh'), sub)
sub = {}; rod(sub, 'rigit_it_g_fgold', (0, -1, 0), (0, 0, 0), .12); write_mesh(os.path.join(IT, 'rigit_marker_rocket.mesh'), sub)

# changing fluids: a drain pan, what stands in it, what runs out of the plug (one unit long, hanging down), what is on the floor when there was no pan, and the drum for the old stuff
FLUID = dict(oil=(.060,.042,.026), coolant=(.10,.46,.20), atf=(.52,.05,.05))
open(os.path.join(IT, 'rigit_items.material'), 'a').write(''.join(f'material rigit_it_wet_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {r} {g} {b}\n      diffuse {r} {g} {b}\n      specular .75 .75 .75 60\n    }}\n  }}\n}}\n' for n, (r, g, b) in FLUID.items()))
sub = {}; D = M('blue'); c = (.27, 0, .27); cyl(sub, D, .26, [(0, 0), (.215, 0), (.235, .02), (.250, .125), (.268, .132), (.268, .142), (.240, .142), (.222, .028), (0, .028)], 24, 'y', c=c)
for z in (-1, 1): box(sub, D, (.21, .33, .118, .134, .27+z*.285-.02, .27+z*.285+.02))
lo, hi = bounds(sub); sub = shift(sub, lo); PAN_C = (.27-lo[0], .27-lo[2]); write_mesh(os.path.join(IT, 'rigit_drain_pan.mesh'), sub); item('drain_pan', 'rigit_drain_pan.mesh', tuple(b-a for a, b in zip(lo, hi)), 2, DRUM)
for n in FLUID:
    w = 'rigit_it_wet_'+n; sub = {}; cyl(sub, w, .23, [(.222, -.004), (0, 0)], 24, 'y', c=(PAN_C[0], 0, PAN_C[1])); write_mesh(os.path.join(IT, f'rigit_panful_{n}.mesh'), sub)
    sub = {}; cyl(sub, w, .01, [(.0075, 0), (.0055, -.25), (.0050, -1)][::-1], 8); write_mesh(os.path.join(IT, f'rigit_stream_{n}.mesh'), sub)
    sub = {}; vs, fs = sub.setdefault(w, ([], [])); q = [(.86+.14*math.sin(3*a+1)*math.cos(2*a), a) for a in [2*math.pi*i/28 for i in range(28)]]; vs.append(((0, .003, 0), (0, 1, 0), (.5, .5)))
    for k, h, n_ in ((.92, .003, (0, 1, 0)), (1., 0., None)): vs += [((r_*k*math.cos(a), h, r_*k*math.sin(a)), n_ or (.5*math.cos(a), .86, .5*math.sin(a)), (.5, .5)) for r_, a in q]
    fs += [(0, 1+(i+1) % 28, 1+i) for i in range(28)]+[t for i in range(28) for t in ((1+i, 1+(i+1) % 28, 29+i), (1+(i+1) % 28, 29+(i+1) % 28, 29+i))]; write_mesh(os.path.join(IT, f'rigit_puddle_{n}.mesh'), sub)
sub = {}; cyl(sub, M('dark'), .29, [(0, 0), (.285, 0), (.285, .28), (.297, .29), (.285, .30), (.285, .57), (.297, .58), (.285, .59), (.285, .87), (.270, .87), (.270, .85), (0, .85)], 20, 'y'); cyl(sub, M('yellow'), .2, [(.05, .85), (.06, .90), (.21, 1.00), (.22, 1.00), (.05, .88)], 16, 'y'); cyl(sub, M('yellow'), .286, [(.2875, .34), (.2875, .52)], 20, 'y')
write_mesh(os.path.join(IT, 'rigit_waste_drum.mesh'), sub)

# gas can: the first item made for the game, its mesh is kept as is
GC = os.path.join(HERE, 'source_gascan')
shutil.copy(os.path.join(GC, 'rigit_gascan.png'), IT); write_mesh(os.path.join(IT, 'rigit_gascan.mesh'), own(load_mesh('rigit_gascan.mesh', GC)))
item('gascan', 'rigit_gascan.mesh', (.18, .47, .35), 17)

L = ['// Generated by rigit/tools/export_items.py (run by truck/export.py): what every loose item is made of.', 'void defineItems()', '{']
L += ['    game.defineItem("%s", "%s", vector3(%.3f, %.3f, %.3f), %d, %g);' % (k, m, *sz, sh, kg) for k, m, sz, sh, kg in DEFS] + ['    workItems();                                          // rigit_workshop.as', '}', 'array<string> ITEM_KINDS = {' + ', '.join('"%s"' % d[0] for d in DEFS) + '};', '']
open(os.path.join(HERE, '..', 'scripts', 'rigit_item_defs.as'), 'w').write('\n'.join(L))

# ---- where everything goes on the truck ----
def middle(names):
    lo, hi = bounds(merged(names)); return tuple((a+b)/2 for a, b in zip(lo, hi))
ENGINE_AT = dict(engine=(.06,.64,0.), head=(.06,.85,0.), intake=(.05,.94,.10), manifold=(.14,.74,-.24), starter=(.25,.52,.19), cams=(.06,.96,0.), oil_filter=(-.08,.58,-.18), air_filter=(.03,1.01,0.), serp_belt=(-.21,.70,-.05), inj_pump=(-.03,.66,.17))      # any engine: about there
def of(slot):
    """(meshes on the truck, where to reach it, measured from the tail?)   '@' = the fitted kind, '#' = frame length, '~' = ending for the lift height"""
    i = slot['id']; ks = [k for k in KINDS if i in k['slots']]; side = i[-1]
    if i in ('dash', 'steering_column', 'steering_wheel'): return '', {'dash': (1.0, 1.06, -.10), 'steering_column': (1.12, 1.02, .40), 'steering_wheel': (1.28, 1.15, .40)}[i], False
    if i == 'headliner': return ' '.join(f'pickup_headliner_{m}_{c}' for m in ('soft', 'quilt') for c in ('single', 'ext', 'crew', 'suv2', 'suv4', 'suvx')), (1.55, 1.69, 0.), False
    if i == 'rack': return 'pickup_rack_u', (.17, .33, 0.), False
    if i == 'roof': return ' '.join('pickup_roof_rack_'+c for c in ('single', 'ext', 'crew')), (1.55, 1.80, 0.), False
    if i == 'topper': return ' '.join(f'pickup_{m}_{b}' for m in ('shell', 'camper') for b in ('short', 'long', 'xlong') if m+b != 'campershort'), (-.75, 1.45, 0.), True
    if i == 'skirts': return ' '.join(f'pickup_steps_{m}_{c}' for m in ('tube', 'board') for c in ('single', 'ext', 'crew', 'suv2', 'suv4', 'suvx')), (1.30, .37, -.92), False
    if i == 'wipers': return '', (.80, 1.20, 0.), False
    if i.startswith('wheel') or i.startswith('pads'): b = of(next(s for s in SLOTS if s['id'] == 'brake_'+i[-2:])); return '', b[1], b[2]
    if i in ('cams', 'serp_belt', 'oil_filter', 'air_filter', 'inj_pump'): return '', ENGINE_AT[i], False
    if i.startswith('hub'): m = [f'{a}_{side}' for a in ('arm_low','arm_up','knuckle','tierod')]
    elif i in ('driveshaft','exhaust'): m = [i+'_#'+('~' if i == 'driveshaft' else '')]+([f'exhaust_{q}_#' for q in 'sdx'] if i == 'exhaust' else [])
    elif i[:-1] in ('coil_','leaf_','shock_'): m = [i+'~']
    elif i == 'lift': return 'pickup_@_f pickup_@_r', (.02, .30, 0.), False
    elif i == 'sleeper': m = ['sleeper', 'sleeper_legs']
    elif len(ks) > 1: m = ['@' if ks[0]['mesh'] == ks[0]['id'] else ks[0]['mesh']]
    else: m = [i] if os.path.exists(os.path.join(PK, f'pickup_{i}.mesh')) else [ks[0]['mesh']]
    real = [q.replace('@', ks[0]['mesh']).replace('#', '1').replace('~', '') for q in m]
    p = middle(real); t = real[0] in TAIL
    if i in ENGINE_AT: p = ENGINE_AT[i]
    if i == 'intake': m += ['airfilter_d4','airfilter_d6']
    if i in ('driveshaft','exhaust','trans'): p = {'driveshaft': (1.9,.44,0.), 'exhaust': (1.5,.36,-.23), 'trans': (.85,.55,0.)}[i]
    if i == 'bed': p = (-1.0, .9, 0.)
    if i == 'cab': p = (1.42, 1.0, 0.)
    if i == 'seat_third': d = PLACE['cab_suvx', i]; p = (p[0]+d[0], p[1]+d[1], p[2])
    if i.startswith('door_R'): p = (2.35, p[1], p[2])
    return ' '.join('pickup_'+q for q in m), p, t
DROP = lambda i: 1 if i.startswith(('wheel','brake','pads','hub')) or i in ('axle','diff') else .5 if i.startswith(('coil','leaf','shock')) or i in ('driveshaft','lift') else 0      # how far a lift kit takes this place down with the wheels
import json
q = lambda L: '{' + ', '.join(json.dumps(x) for x in L) + '}'
MINE = [dict(s, off=[], on=[], ride='', reach='', use='', opt=True) for s in KU.NEW]; TK = KINDS                     # places only the Kumo has come behind the truck's, so that what was saved by number stays right
GROUPS = ['Cab','Beds','Body','Engine bay','Drivetrain','Suspension','Brakes','Wheels','Engines']; REACH = {'': 0, 'up': 1, 'air': 2}; O = [of(s) for s in SLOTS]+[('', (0., 0., 0.), False)]*len(MINE)
LATE = ('serp_belt',); n_ = [j for j, s in enumerate(SLOTS) if s['id'] not in LATE]; l_ = [j for j, s in enumerate(SLOTS) if s['id'] in LATE]; O = [O[j] for j in n_]+O[len(SLOTS):]+[O[j] for j in l_]      # places that came later stand behind all the others, for the same reason
SLOTS = [SLOTS[j] for j in n_]+MINE+[SLOTS[j] for j in l_]; ABOUT = {**ABOUT, **{k['id']: k['about'] for k in KU.KINDS}}; KINDS = KINDS+KU.KINDS
XW = [dict(id=w, title=WHL.title(w), slots='wheel_FR wheel_FL wheel_RR wheel_RL'.split(), kg=WHL.kg(w), price=WHL.price(w), mesh='', units=0, needs=[]) for w in WHL.WHEELS if w not in {k['id'] for k in KINDS}]; TK = TK+XW; KINDS = KINDS+XW; ABOUT.update({w: WHL.about(w) for w in WHL.WHEELS})      # the truck's newer wheels, last
qs = lambda L: '{'+', '.join('"%s"' % x for x in L)+'}'; fl = lambda L: '{'+', '.join('%gf' % x if '.' in '%g' % x else '%g.f' % x for x in L)+'}'
open(os.path.join(HERE, '..', 'scripts', 'rigit_wheel_data.as'), 'w').write('\n'.join(['// Generated by rigit/tools/export_items.py from tools/wheels.py: every rim, every tire, and the wheels they make. Used by rigit_tires.as',
    'array<string> RM_ID = '+qs(WHL.RIMS)+', RM_NAME = '+qs(r[1] for r in WHL.RIMS.values())+', RM_SIZE = '+qs(WHL.size(r) for r in WHL.RIMS)+', RM_TIRE = '+qs(r[4] for r in WHL.RIMS.values())+', RM_ABOUT = '+qs(r[7] for r in WHL.RIMS.values())+';', 'array<int> RM_DIA = {'+', '.join(str(r[2]) for r in WHL.RIMS.values())+'}, RM_COST = {'+', '.join(str(r[6]) for r in WHL.RIMS.values())+'};', 'array<bool> RM_KUMO = {'+', '.join('true' if r[0] == 'k' else 'false' for r in WHL.RIMS.values())+'};',
    'array<string> TR_ID = '+qs(WHL.TIRES)+', TR_SIZE = '+qs(r[1] for r in WHL.TIRES.values())+', TR_ABOUT = '+qs(r[9] for r in WHL.TIRES.values())+';', 'array<int> TR_DIA = {'+', '.join(str(r[2]) for r in WHL.TIRES.values())+'}, TR_COST = {'+', '.join(str(r[7]) for r in WHL.TIRES.values())+'};', 'array<float> TR_R = '+fl(r[3] for r in WHL.TIRES.values())+', TR_W = '+fl(r[4] for r in WHL.TIRES.values())+', TR_MIN = '+fl(r[5][0] for r in WHL.TIRES.values())+', TR_MAX = '+fl(r[5][1] for r in WHL.TIRES.values())+';', 'array<bool> TR_KUMO = {'+', '.join('true' if r[0] == 'k' else 'false' for r in WHL.TIRES.values())+'};',
    'array<string> WH_ID = '+qs(WHL.WHEELS)+', WH_RIM = '+qs(r for r, _ in WHL.WHEELS.values())+', WH_TIRE = '+qs(q_ for _, q_ in WHL.WHEELS.values())+';', 'array<string> HC_ON = '+qs(WHL.CAPS)+', HC_OFF = '+qs(c[0] for c in WHL.CAPS.values())+', HC_ITEM = '+qs(c[1] for c in WHL.CAPS.values())+', HC_NAME = '+qs(c[2] for c in WHL.CAPS.values())+'; array<int> HC_COST = {'+', '.join(str(c[3]) for c in WHL.CAPS.values())+'};      // a rim with its cover on, the one without, the cover',
    'array<string> TR_OLD = '+qs(WHL.OLD)+', TR_NEW = '+qs(WHL.OLD.values())+';      // what the tires were called before 0.6.7', '']))
B0 = lambda k: (BOUNDS[k['id']][0], tuple(b-a for a, b in zip(*BOUNDS[k['id']]))) if k['id'] in BOUNDS else ((0, 0, 0), (.1, .1, .1))
ROOM.update({'cab_kumo_'+b: dict(seat_rear='k_rear_cloth k_rear_leather k_rear_bench') for b in ('sedan', 'coupe', 'wagon')})
HOLD.update(cab_kumo_sedan=([(2.55, 3.66, .38, .48, .93)], 0), cab_kumo_coupe=([(2.55, 3.47, .38, .48, .92)], 0), cab_kumo_wagon=([(2.12, 3.66, .42, .48, 1.30)], 0)); SEAT_END.update({('cab_kumo_wagon', 'seat_rear'): 2.70, ('cab_kumo_sedan', 'seat_rear'): 2.55, ('cab_kumo_coupe', 'seat_rear'): 2.55})
def kumo_tables():
    """What the truck has in SL_*, for the car"""
    T = {s['id']: s for s in KU.SLOTS}; no = dict(title='', off=[], on=[], ride='', reach='', use='', opt=True); K = [T.get(s['id'], no) for s in SLOTS]; box = []; mesh = []
    def names(b, i):
        side = i[-1]
        if i == 'cab': return [b+'_shell']
        if i in ('seat', 'seat_pass'): return ['seat_FL_cloth' if i == 'seat' else 'seat_FR_cloth']
        if i in ('seat_rear', 'dash', 'console'): return [] if i == 'seat_rear' and b == 'ute' else [i+'_cloth']
        if i == 'steering_column': return ['column_cloth']
        if i[:5] == 'door_': return [f'{b}_{i}'] if i[5] == 'F' or b in ('sedan', 'wagon') else []
        if i[:6] == 'panel_': return [f'{b}_{i}_cloth'] if i[6] == 'F' or b != 'ute' else []
        if i == 'trunk': return [b+'_trunk']
        if i in ('engine', 'head', 'intake', 'manifold'): return [i+'_224p', i+'_306p']
        if i == 'trans': return ['trans_a4']
        if i[:3] == 'hub': return ['arm_'+side, 'knuckle_'+side]
        if i[:5] == 'coil_': return ['strut_'+side]
        if i[:5] == 'rhub_': return ['links_'+side, 'rhub_'+side]
        if i[:5] == 'pads_': return ['brake_'+i[-2:]]
        if i == 'cams': return ['head_224p']
        if i in ('skirts', 'roof'): return [('roof_rack_' if i == 'roof' else 'skirts_')+b]
        if i == 'wing': return ['wing_roof'] if b == 'wagon' else [] if b == 'ute' else ['wing_lip_'+b, 'wing_tall_'+b]
        if i == 'headliner': return [f'headliner_soft_{b}', f'headliner_quilt_{b}']
        if i == 'trim': return ['trim_wood']
        if i == 'pa': return ['pa_horn']
        if i == 'topper': return ['topper_ute'] if b == 'ute' else []
        if i == 'chrome': return [f'chrome_FL_{b}']
        if i == 'oil_filter': return ['oilfilter_4']
        if i == 'serp_belt': return ['belt_224p', 'belt_306p']
        if i[:5] == 'sway_': return ['sway_'+i[5].lower()]
        if i in ('air_filter', 'wipers'): return []
        return [i]
    for b in KU.BODIES:
        for s in SLOTS:
            i = s['id']; n = names(b, i) if i in T else []
            if i == 'steering_wheel': lo, hi = (.90, .675, .165), (1.09, 1.015, .555)
            elif i[:6] == 'wheel_': c = (0. if i[6] == 'F' else 2.67, .317, .755*(1 if i[-1] == 'L' else -1)); lo, hi = tuple(a-d for a, d in zip(c, (.317, .317, .10))), tuple(a+d for a, d in zip(c, (.317, .317, .10)))
            elif i[:5] == 'sway_': lo, hi = ((.32,.34,-.48), (.42,.43,.48)) if i[5] == 'F' else ((2.86,.27,-.50), (2.95,.35,.50))           # the bar itself, not its arms
            elif i == 'air_filter': lo, hi = (-.506, .672, .039), (-.264, .752, .251)                     # the air box, in front on the left
            elif i == 'wipers': lo, hi = (.32, .97, -.54), (.58, 1.05, .60)               # they lie along the foot of the windshield
            elif n: lo, hi = bounds(kumo(n))
            else: lo, hi = (0., 0., 0.), (0., 0., 0.)
            box.append((lo, tuple(d-a for a, d in zip(lo, hi)))); n = [i, i+'_sport', i+'_x'] if i[:6] == 'bumper' else [i, i+'_x', i+'_s'] if i == 'nose' else n if i in PAINTED else []; mesh.append(' '.join('pickup_k_'+m for m in n))
    v = lambda a: 'vector3(%.3f, %.3f, %.3f)' % a
    return ['array<bool> KU_HAS = {'+', '.join('true' if s['id'] in T else 'false' for s in SLOTS)+'};', 'array<string> KU_TITLE = '+q(k['title'] for k in K)+';', 'array<string> KU_OFF = '+q(' '.join(k['off']) for k in K)+';', 'array<string> KU_ON = '+q(' '.join(k['on']) for k in K)+';', 'array<string> KU_RIDE = '+q(k['ride'] for k in K)+';', 'array<string> KU_USE = '+q(k['use'] for k in K)+';',
        'array<int> KU_REACH = {'+', '.join(str(REACH[k['reach']]) for k in K)+'};', 'array<bool> KU_OPT = {'+', '.join('true' if k['opt'] else 'false' for k in K)+'};', 'array<string> KU_MESH = '+q(mesh)+';', 'array<vector3> KU_LO = {'+', '.join(v(a) for a, _ in box)+'};', 'array<vector3> KU_SIZE = {'+', '.join(v(a) for _, a in box)+'};',
        'array<vector3> KE_LO = {'+', '.join(v(LOOSE[k['id']][0] if k['id'] in LOOSE else B0(k)[0]) for k in KINDS)+'};      // an engine and what is on it when it is not in the car: the Kumo\'s are turned then', 'array<vector3> KE_SIZE = {'+', '.join(v(tuple(b-a for a, b in zip(*LOOSE[k['id']])) if k['id'] in LOOSE else B0(k)[1]) for k in KINDS)+'};']
PAINTED = {'cab', 'hood', 'trunk', 'nose', 'fender_L', 'fender_R', 'bumper_front', 'bumper_rear', 'mirror_L', 'mirror_R', 'skirts', 'wing', 'topper', 'headliner', *('door_'+c for c, _ in KU.CORNERS)}
S = ['// Generated by rigit/tools/truck/export.py from catalogue.py: every place on the truck and every part that fits there.',
     '// Positions are in the truck file: x to the back from the front axle, y up from the ground, z to the left; SL_TAIL ones are measured from the tail.',
     'array<string> GROUPS = '+q(GROUPS)+';',
     'array<string> SL_ID = '+q(s['id'] for s in SLOTS)+';', 'array<string> SL_TITLE = '+q(s['title'] for s in SLOTS)+';',
     'array<string> SL_OFF = '+q(' '.join(s['off']) for s in SLOTS)+';      // take these off first', 'array<string> SL_ON = '+q(' '.join(s['on']) for s in SLOTS)+';       // needs these to be there',
     'array<int> SL_GROUP = {'+', '.join(str(GROUPS.index(s['group'])) for s in SLOTS)+'};',
     'array<string> SL_RIDE = '+q(s['ride'] for s in SLOTS)+';      // stays on that one when it comes out', 'array<string> SL_USE = '+q(s['use'] for s in SLOTS)+';',
     'array<int> SL_REACH = {'+', '.join(str(REACH[s['reach']]) for s in SLOTS)+'};           // 1 truck raised, 2 that wheel in the air',
     'array<string> SL_MESH = '+q(o[0] for o in O)+';', 'array<vector3> SL_POS = {'+', '.join('vector3(%.3f, %.3f, %.3f)' % o[1] for o in O)+'};', 'array<bool> SL_TAIL = {'+', '.join('true' if o[2] else 'false' for o in O)+'};',
     'array<float> SL_DROP = {'+', '.join('%g' % DROP(s['id']) for s in SLOTS)+'};       // share of a lift kit\'s height that this place moves down', 'array<bool> SL_OPT = {'+', '.join('true' if s['opt'] else 'false' for s in SLOTS)+'};      // extras: nobody misses them',
     'array<string> KD_ID = '+q(k['id'] for k in KINDS)+';', 'array<string> KD_TITLE = '+q(k['title'] for k in KINDS)+';', 'array<string> KD_SLOTS = '+q(' '.join(k['slots']) for k in KINDS)+';',
     'array<string> KD_NEEDS = '+q(' '.join(k['needs']) for k in KINDS)+';      // goes with one of these cabs or beds only',
     'array<int> KD_GROUP = {'+', '.join(str(GROUPS.index(next(s['group'] for s in SLOTS if s['id'] == k['slots'][0]))) for k in KINDS)+'};',
     'array<int> KD_PRICE = {'+', '.join(str(k['price']) for k in KINDS)+'};', 'array<string> KD_ABOUT = {'+', '.join('"%s"' % ABOUT[k['id']] for k in KINDS)+'};', 'array<int> KD_KG = {'+', '.join(str(k['kg']) for k in KINDS)+'};', 'array<int> KD_UNITS = {'+', '.join(str(k['units']) for k in KINDS)+'};   // how much frame a cab or bed takes up',
     'array<vector3> KD_LO = {'+', '.join('vector3(%.3f, %.3f, %.3f)' % B0(k)[0] for k in KINDS)+'};     // the box each part fills on the truck: its low corner, in the same coordinates as SL_POS (left side, middle or tail)',
     'array<vector3> KD_SIZE = {'+', '.join('vector3(%.3f, %.3f, %.3f)' % B0(k)[1] for k in KINDS)+'};',
     '// What each body has room for behind the front seat ("-" = nothing, the first is what it came with), and its cargo floors: front, back, height, half width, ceiling',
     'array<string> KD_ROOM = '+q('; '.join(f'{a} {b}' for a, b in ROOM.get(k['id'], {}).items()) for k in KINDS)+';',
     'array<string> KD_HOLD = '+q('; '.join(' '.join('%.2f' % v for v in f) for f in HOLD[k['id']][0]) if k['id'] in HOLD else '' for k in KINDS)+';',
     'array<float> KD_WELL = {'+', '.join('%.2f' % HOLD.get(k['id'], ((), 0))[1] for k in KINDS)+'};      // axle, where the wheel wells stand in the cargo floor',
     'array<string> KD_PLACE = '+q('; '.join(f'{b} {v[0]:.3f} {v[1]:.3f}' for (a, b), v in PLACE.items() if a == k['id']) for k in KINDS)+';      // where its seats stand, next to where their model has them: back, up',
     'array<string> KD_SEATEND = '+q('; '.join(f'{b} {v:.2f}' for (a, b), v in SEAT_END.items() if a == k['id']) for k in KINDS)+';',
     'array<int> KD_FOR = {'+', '.join('0' if k['id'] in KU.SHARED else '1' if k in TK else '2' for k in KINDS)+'};      // 0 fits both, 1 the U1500, 2 the Kumo',
     '// The Kumo: the same tables once more. KU_LO and KU_SIZE hold the four bodies one after the other (sedan, coupe, wagon, ute), NS places each',
     *kumo_tables(),
     'array<string> FRAME_TITLE = '+q(FRAMES)+';', 'array<string> PRESET_NAME = '+q(p[0].replace('_', ' ') for p in PRESETS+KU.PRESETS)+';', 'array<int> PRESET_FRAME = {'+', '.join([str(p[1]) for p in PRESETS]+['4']*len(KU.PRESETS))+'};',
     'array<string> PRESET_PARTS = '+q(' '.join(f'{a}={b}' for a, b in stock(**p[2]).items()) for p in PRESETS+[]) [:-1]+', '+q(' '.join(f'{a}={b}' for a, b in KU.stock(**ch).items()) for _, ch in KU.PRESETS)[1:]+';', '']
open(os.path.join(HERE, '..', 'scripts', 'rigit_parts_data.as'), 'w').write('\n'.join(S))
# a loose part is drawn from its own corner: where that is on the truck (decals need to know)
C_ = [(k, *b[0]) for k, b in BOUNDS.items()]
open(os.path.join(HERE, '..', 'scripts', 'rigit_part_corner.as'), 'w').write('// Generated by rigit/tools/export_items.py: lowest corner of every part in the coordinates of its mesh on the truck.\narray<string> KC_ID = '+q(c[0] for c in C_)+';\narray<vector3> KC_LO = {'+', '.join('vector3(%.4f, %.4f, %.4f)' % c[1:] for c in C_)+'};\n')
print(len(DEFS), 'items,', len(SLOTS), 'slots')
import subprocess, sys; subprocess.run([sys.executable, os.path.join(HERE, 'build_tools.py'), IT], check=True, stdout=subprocess.DEVNULL)      # generator, lights, lifts, hoist, cradle
