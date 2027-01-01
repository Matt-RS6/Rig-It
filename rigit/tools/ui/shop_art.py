"""Pictures for the shop computer, rendered from the game's own meshes:  python3 shop_art.py
  ui/rigit_ui_parts.png   one product picture per kind (+ gas can and the four frames)
  ui/rigit_ui_layers.png  every part from the left side, in grey, to build the picture of your truck in 'My U1500'
  scripts/rigit_shop_art.as  where everything is on them"""
import os, sys, math, subprocess, tempfile, xml.etree.ElementTree as ET, numpy as np, cv2, bpy
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..'); PK = os.path.join(R, 'content', 'pickup'); IT = os.path.join(R, 'items'); UI = os.path.join(R, 'ui')
sys.path.insert(0, os.path.join(HERE, '..', 'truck'))
from catalogue import KINDS
from model_tail import TAIL
from dims import WHEELS, LIFTS, VANS, STEPSIDE
TMP = tempfile.mkdtemp()
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.cycles.max_bounces = 3; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.92,.95,1,1); w.node_tree.nodes['Background'].inputs[1].default_value = .62
def sun(rx, ry, rz, e, a=.12): l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.angle = a; o = bpy.data.objects.new('s', l); o.rotation_euler = [math.radians(v) for v in (rx, ry, rz)]; S.collection.objects.link(o); return o
key = sun(42, -14, -38, 2.7)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.clip_end = 200; co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
MATS = {}
def mat(name, rgb, rough=.55, metal=0., alpha=1.):
    if name not in MATS:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha; MATS[name] = m
    return MATS[name]
lin = lambda c: tuple((v/255/12.92 if v <= 10 else ((v/255+.055)/1.055)**2.4) for v in c)
pal = cv2.imread(os.path.join(PK, 'pickup_palette.png'))[..., ::-1]
def cellmat(i, clay):
    if clay: return mat('clay', (.47,.47,.47), .8) if i not in (3, 6) else mat('clay2', (.16,.16,.16), .8)
    if i in (0, 1): return mat('primer', (.30,.31,.33), .7)          # new panels come in primer
    c = pal[(i//4)*64+32, (i%4)*64+32]; return mat('p%d' % i, lin(c), .35 if i in (2, 4, 11) else .6, .55 if i in (2, 11) else 0.)
itmat = {}
name = None
for l in [*open(os.path.join(IT, 'rigit_items.material')), *open(os.path.join(R, 'content', 'world', 'rigit_places.material'))]:
    t = l.split()
    if t[:1] == ['material']: name = t[1]
    if t[:1] == ['diffuse'] and name: itmat[name] = tuple(float(v) for v in t[1:4])
def load(path, clay=False):
    """An Ogre mesh as a Blender object, z up: (x, -z, y)"""
    p = os.path.join(TMP, 'm.xml'); subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', path, p], check=True)
    P, F, M, N = [], [], [], []; slots = []
    for sm in ET.parse(p).getroot().find('submeshes'):
        mn = sm.get('material'); k = len(P); U = []
        for vb in sm.find('geometry'):
            for v in vb:
                e = v.find('position'); n = v.find('normal'); t = v.find('texcoord')
                if e is not None: P.append((float(e.get('x')), -float(e.get('z')), float(e.get('y'))))
                if n is not None: N.append((float(n.get('x')), -float(n.get('z')), float(n.get('y'))))
                if t is not None: U.append((float(t.get('u')), float(t.get('v'))))
        for f in sm.find('faces'):
            a, b, c = (int(f.get(x)) for x in ('v1', 'v2', 'v3')); u, v = U[a] if U else (.5, .5)
            if mn.endswith('palette'): m = cellmat(min(3, int(u*4))+4*min(3, int(v*4)), clay)
            elif mn.endswith('glass'): m = mat('clayglass', (.10,.12,.14), .3) if clay else mat('glass', (.05,.08,.10), .1, 0, .55)
            elif mn.endswith('tire'): m = mat('clay2', (.16,.16,.16), .8) if clay else mat('tire', (.022,.022,.024), .85)
            elif mn.endswith('gascan') or mn.endswith('gascan_paint'): m = mat('can', (.62,.045,.035), .4)
            else: m = mat(mn, itmat.get(mn, (.5,.5,.5)))
            if m not in slots: slots.append(m)
            F.append((a+k, b+k, c+k)); M.append(slots.index(m))
    me = bpy.data.meshes.new('m'); me.from_pydata(P, [], F); [me.materials.append(m) for m in slots]; me.polygons.foreach_set('material_index', M); me.update()
    if len(N) == len(P): me.normals_split_custom_set_from_vertices([V(n).normalized() for n in N])
    o = bpy.data.objects.new('m', me); S.collection.objects.link(o); return o
def shoot(objs, d, size, margin=.06, ppm=None, least=0):
    """Orthographic picture along -d. Fixed scale (ppm) returns the picture cut to the object and its lower left corner."""
    q = V(d).to_track_quat('Z', 'Y'); X, Y = q @ V((1,0,0)), q @ V((0,1,0)); P = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    x0, x1 = min(p.dot(X) for p in P), max(p.dot(X) for p in P); y0, y1 = min(p.dot(Y) for p in P), max(p.dot(Y) for p in P)
    if ppm: pad = 3/ppm; x0 -= pad; x1 += pad; y0 -= pad; y1 += pad; size = (max(4, math.ceil((x1-x0)*ppm)), max(4, math.ceil((y1-y0)*ppm))); x1 = x0+size[0]/ppm; y0 = y1-size[1]/ppm; cam.ortho_scale = max(size)/ppm
    else: s = max((x1-x0)/size[0], (y1-y0)/size[1])*(1+2*margin); s = max(s, least); cam.ortho_scale = s*max(size)
    mid = X*((x0+x1)/2)+Y*((y0+y1)/2); co.rotation_euler = q.to_euler(); co.location = mid+V(d).normalized()*40
    S.render.resolution_x, S.render.resolution_y = size; f = os.path.join(TMP, 'r.png'); S.render.filepath = f; bpy.ops.render.render(write_still=True); shoot.s = cam.ortho_scale/max(size); return cv2.imread(f, cv2.IMREAD_UNCHANGED), x0, y0
def lift(im):
    """The shadow catcher leaves a faint veil over the whole picture; take it off so only the shadow is left"""
    a = im[..., 3].astype(np.float32); base = max(a[0, 0], a[0, -1], a[-1, 0], a[-1, -1])+2; dark = im[..., :3].max(2) < 14; a = np.where(dark, np.clip((a-base)/(255-base), 0, 1)*255, a); im[..., 3] = a.astype(np.uint8); return im
def clear(objs):
    for o in objs: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)

# ---------------------------------------------------------------- products
CW, CH, COLS = 290, 193, 7
PLAIN = ('gascan', 'oil', 'coolant', 'atf', 'clutch_kit', 'engine_stand', 'floor_jack', 'jack_stand', 'creeper', 'straps')                       # items that aren't truck parts
WORK = {'shop_hoist': 'hoist', 'postlift': 'postlift', 'generator': 'generator', 'spotlight': 'spotlight', 'body_puller': 'puller', 'cradle': 'cradle'}      # tools/build_tools.py
ids = [k['id'] for k in KINDS]+[*PLAIN, 'frame_0', 'frame_1', 'frame_2', 'frame_3', 'tire', 'tire_wide', 'tire_33', 'tire_35', 'compressor', 'drain_pan', 'radio', *WORK]; SHEET = max(4096, math.ceil(math.ceil(len(ids)/COLS)*CH/128)*128); assert SHEET <= 8192, 'picture sheet is full'
if 'layers' not in sys.argv:            # 'layers' as an argument redoes only the side view
    ground = bpy.data.meshes.new('g'); ground.from_pydata([(-50,-50,0),(50,-50,0),(50,50,0),(-50,50,0)], [], [(0,1,2,3)]); g = bpy.data.objects.new('g', ground); g.is_shadow_catcher = True; S.collection.objects.link(g)
    only = [q[5:] for q in sys.argv if q.startswith('only=')]; A = cv2.imread(os.path.join(UI, 'rigit_ui_parts.png'), cv2.IMREAD_UNCHANGED) if only else np.zeros((SHEET, 2048, 4), np.uint8)      # only=bed_ redoes the pictures of the beds
    if only:                            # new products in the list: move the old pictures to where they belong now, then run it again with 'layers'
        import re; old = re.search(r'ART = \{(.*?)\}', open(os.path.join(R, 'scripts', 'rigit_shop_art.as')).read()).group(1).replace('"', '').split(', '); O = A; A = np.zeros((SHEET, 2048, 4), np.uint8)
        for i, k in enumerate(ids):
            if k in old: j = old.index(k); A[(i//COLS)*CH:(i//COLS)*CH+CH, (i%COLS)*CW:(i%COLS)*CW+CW] = O[(j//COLS)*CH:(j//COLS)*CH+CH, (j%COLS)*CW:(j%COLS)*CW+CW]
    fam = lambda k: k[:7] if k.startswith(('cab_suv', 'cab_van')) else k[:4]
    GROUP = {'cab_suv': 'cab_suvx', 'cab_van': 'cab_van_passx', 'whee': 'wheel_35', 'lift': 'lift_6', 'cab_': 'cab_crew', 'bed_': 'bed_xlong', 'fram': 'frame_3'}; least = {}      # cabs, beds and frames are shown to the same scale
    for i, k in sorted(enumerate(ids), key=lambda t: t[1] not in GROUP.values()):
        if only and not k.startswith(tuple(only)): continue
        o = load(os.path.join(PK, 'pickup_%s.mesh' % k) if k.startswith('frame') else os.path.join(IT, ('rigit_%s.mesh' if k in PLAIN or k in ('compressor', 'drain_pan', 'radio') else 'rigit_item_%s.mesh') % k)) if k not in WORK else load(os.path.join(IT, f'rigit_{WORK[k]}.mesh'))
        g.location.z = min(v.co.z for v in o.data.vertices)-.002
        d = (-1.0, -1.25, .85) if not k.startswith(('exhaust', 'driveshaft', 'leaf', 'frame')) else (-.55, -1.25, .9)
        if k.startswith('nose') or k in ('radiator', 'bumper_front', 'seat', 'axle', 'tailgate', 'bumper_rear') or k.startswith(('seat_', 'rear_', 'bench_')): d = (-1.5, -.8, .7)
        if k == 'hatch': d = (1.4, -.9, .6)
        if k in ('dash_u', 'gauges', 'nav', 'cb', 'mirror_uL', 'mirror_uR', 'stickers', 'trim_wood', 'trim_silver', 'trim_black'): d = (1.4, -.7, .6)      # these look back at the driver
        if k.startswith('manifold_') and k.endswith('_s'): d = (-1.0, 1.25, .75)                # headers: the pipes, not the flange
        if k == 'sleeper': d = (.9, 1.3, 1.0)
        if k.startswith('door_B') or k == 'tailgate_step': d = (1.5, -.9, .7)                      # their good side faces back
        if k.startswith('door_RR_van'): d = (.8, 1.35, .7)
        im, _, _ = shoot([o], d, (CW, CH), .07, least=0 if k in GROUP.values() or k in ('bed_tow', 'bed_flat', 'bed_fifth') else least.get(fam(k), 0)); least.update({fam(k): shoot.s} if k in GROUP.values() else {}); A[(i//COLS)*CH:(i//COLS)*CH+CH, (i%COLS)*CW:(i%COLS)*CW+CW] = lift(im); clear([o]); print(k, flush=True)
    cv2.imwrite(os.path.join(UI, 'rigit_ui_parts.png'), A); bpy.data.objects.remove(g)
    if only: sys.exit(0)

# ---------------------------------------------------------------- the truck from the side, part by part
PPM = 150; key.rotation_euler = [math.radians(v) for v in (52, 0, -24)]
import wheels as WHL; WN = [w for w in WHL.WHEELS if WHL.native(w) and WHL.RIMS[WHL.WHEELS[w][0]][0] == 'u']
names = ['frame_%d' % n for n in range(4)]+['driveshaft_%d' % n for n in range(4)]+['exhaust_%d' % n for n in range(4)]+['exhaust_s_%d' % n for n in range(4)]+[
    'axle', 'diff', 'leaf_L', 'shock_L', 'fuel_tank', 'trans', 'trans_m5', *[k['id'] for k in KINDS if k['slots'][0] in ('engine','head','intake','manifold','starter')], 'radiator', 'battery', 'hub', 'coil_L', 'brake_FL', 'brake_RL', *WN, 'seat', *[k['id'] for k in KINDS if k['slots'][0] in ('seat','seat_rear','sleeper') and k['id'] != 'seat'], 'hatch',
    *[l+q for l in LIFTS for q in ('_f', '_r')], *['cab_'+v for v in VANS], *['bed_'+b for b in STEPSIDE], 'tailgate_step', 'door_FL_van', 'door_RR_van', 'door_BL_van', 'flare_FL', 'flare_RL',
    'cab_single', 'cab_ext', 'cab_crew', 'cab_suv2', 'cab_suv4', 'cab_suvx', 'bed_short', 'bed_long', 'bed_xlong', 'bed_flat', 'bed_tow', 'bed_fifth', 'tailgate', 'nose', 'hood', 'fender_L', 'bumper_front', 'bumper_rear', 'door_FL', 'door_RL']
tiles = []
for n in names:
    ms = {**{f'engine_{f}': [f'engine_{f}', f'fan_{f}'] for f in ('i4', 'v6s', 'v6', 'v8', 'd4', 'd6')}, 'hub': ['arm_low_L', 'arm_up_L', 'knuckle_L', 'tierod_L'], 'bed_tow': ['bed_tow', 'tow_bar'], 'bed_fifth': ['bed_fifth', 'fifth_plate'], 'intake_d4': ['intake_d4', 'airfilter_d4'], 'intake_d6': ['intake_d6', 'airfilter_d6'], 'intake_d4_s': ['intake_d4_s', 'airfilter_d4'], 'intake_d6_s': ['intake_d6_s', 'airfilter_d6']}.get(n, [n])
    if n in WN: os_ = [load(os.path.join(IT, f'rigit_item_{n}.mesh'), True)]; os_[0].rotation_euler[2] = -math.pi/2; bpy.context.view_layer.update()
    else: os_ = [load(os.path.join(PK, 'pickup_%s.mesh' % m), True) for m in ms]
    im, x0, y0 = shoot(os_, (0, -1, 0), None, ppm=PPM); clear(os_)
    a = im[..., 3]; e = cv2.subtract(a, cv2.erode(a, np.ones((3, 3), np.uint8))).astype(np.float32)[..., None]/255; im[..., :3] = (im[..., :3]*(1-.6*e)).astype(np.uint8)      # a darker rim so parts read apart
    tiles.append((n, im, x0, y0)); print(n, im.shape, flush=True)
AW, AH = 2048, 4096; B = np.zeros((AH, AW, 4), np.uint8); x = y = rowh = 0; out = {}
for n, im, x0, y0 in sorted(tiles, key=lambda t: -t[1].shape[0]):
    h, w_ = im.shape[:2]
    if x+w_+2 > AW: x = 0; y += rowh+2; rowh = 0
    assert y+h <= AH, 'layer sheet is full'
    B[y:y+h, x:x+w_] = im; out[n] = (x, y, w_, h, x0, y0, n in TAIL or n in ('leaf_L', 'shock_L')); x += w_+2; rowh = max(rowh, h)
AH = math.ceil((y+rowh)/128)*128; cv2.imwrite(os.path.join(UI, 'rigit_ui_layers.png'), B[:AH])
q = lambda L: '{'+', '.join('"%s"' % v for v in L)+'}'
open(os.path.join(R, 'scripts', 'rigit_shop_art.as'), 'w').write(f'''// Generated by rigit/tools/ui/shop_art.py: where the pictures are on their sheets.
const float ART_W = {CW}, ART_H = {CH}, ART_SHEET = {SHEET}; const int ART_COLS = {COLS}; const float ART_PPM = {PPM}, LAY_W = {AW}, LAY_H = {AH};
array<string> ART = {q(ids)};
array<string> LAY = {q(out)};
// x, y, width, height on the sheet (pixels); left and bottom edge on the truck (metres, from the tail for parts that sit there); 1 = from the tail
array<float> LAYR = {{{', '.join('%g' % round(float(v), 4) for t in out.values() for v in t)}}};
''')
