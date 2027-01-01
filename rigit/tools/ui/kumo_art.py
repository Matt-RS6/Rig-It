"""The Kumo's pictures for the shop computer, made like the truck's (shop_art.py):  python3 kumo_art.py [layers]
  ui/rigit_ui_parts_k.png, ui/rigit_ui_layers_k.png, scripts/rigit_kumo_art.as"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, 'shop_art.py')).read(); src = src[:src.index('# ---------------------------------------------------------------- products')]
src = src.replace("            else: m = mat(mn, itmat", "            elif 'kface' in mn or '_lit_' in mn: m = mat('clay', (.47,.47,.47), .8) if clay else mat('dark_face', (.008,.008,.010), .35) if 'kface' in mn else mat('lit_face', (.75,.75,.72), .6)\n            elif mn.endswith('kpal'): cc_ = kpal[int(v*8)*32+16, int(u*8)*32+16]; m = mat('clay', (.47,.47,.47), .8) if clay else mat('k%d_%d' % (int(u*8), int(v*8)), lin(cc_), .7)\n            elif mn.endswith('klens'): m = mat('clay2', (.16,.16,.16), .8) if clay else mat('glass', (.05,.08,.10), .1, 0, .55)\n            else: m = mat(mn, itmat")
exec(compile(src, 'shop_art.py', 'exec')); kpal = cv2.imread(os.path.join(PK, 'pickup_kpal.png'))[..., ::-1]
sys.path.insert(0, os.path.join(HERE, '..', 'kumo')); import catalogue_kumo as KU
CW, CH, COLS = 290, 193, 7; import wheels as WHL; ids = [k['id'] for k in KU.KINDS if not k['id'].startswith('cab_') and (k['id'] not in WHL.WHEELS or WHL.native(k['id']))]+[w for w in WHL.WHEELS if WHL.native(w) and w in ('wheel_w', 'wheel_a', 'wheel_b', 'wheel_s')]+[t for t in WHL.TIRES if t not in ('tire', 'tire_wide', 'tire_33', 'tire_35')]+['hubcap_15', 'hubcap_14']; rows = math.ceil(len(ids)/COLS); SHEET = math.ceil(rows*CH/128)*128
if 'layers' not in sys.argv:
    ground = bpy.data.meshes.new('g'); ground.from_pydata([(-50,-50,0),(50,-50,0),(50,50,0),(-50,50,0)], [], [(0,1,2,3)]); g = bpy.data.objects.new('g', ground); g.is_shadow_catcher = True; S.collection.objects.link(g); A = np.zeros((SHEET, 2048, 4), np.uint8)
    for i, k in enumerate(ids):
        o = load(os.path.join(IT, f'rigit_item_{k}.mesh')); g.location.z = min(v.co.z for v in o.data.vertices)-.002; d = (-1.0, -1.25, .85)
        if k.startswith(('k_seat', 'k_bench', 'k_rear', 'k_nose', 'k_bumper_front', 'k_radiator')): d = (-1.5, -.8, .7)
        if k.startswith(('k_dash', 'k_console', 'k_column', 'k_trunk', 'k_bumper_rear')): d = (1.5, -.7, .9)
        if k.startswith('k_swheel'): d = (.3, -.5, 1.4)
        if k.startswith('k_panel'): d = (-.5, 1.4, .5)
        if k.startswith(('k_door_FR', 'k_door_RR', 'k_fender_R', 'k_mirror_R')): d = (-.8, 1.35, .7)
        if k.startswith(('wheel', 'hubcap')): d = (1.1, -1.0, .75)
        if k.startswith('k_exhaust'): d = (-.55, -1.25, .9) if k == 'k_exhaust' else (.95, -1.15, .75)                  # from the end with the tips
        if k.startswith('k_sway'): d = (-1.35, .55, 1.0)
        im, _, _ = shoot([o], d, (CW, CH), .07); A[(i//COLS)*CH:(i//COLS)*CH+CH, (i%COLS)*CW:(i%COLS)*CW+CW] = lift(im); clear([o]); print(k, flush=True)
    cv2.imwrite(os.path.join(UI, 'rigit_ui_parts_k.png'), A); bpy.data.objects.remove(g)
PPM = 150; key.rotation_euler = [math.radians(v) for v in (52, 0, -24)]
names = {f'{b}_{p}': [f'{b}_{p}'] for b in KU.BODIES for p in ('shell', 'door_FL', 'trunk')}; names.update({f'{b}_door_RL': [f'{b}_door_RL'] for b in ('sedan', 'wagon')})
names.update({n: [n] for n in ('hood', 'nose', 'fender_L', 'bumper_front', 'bumper_rear', 'bumper_rear_sport', 'mirror_L', 'radiator', 'battery', 'starter', 'exhaust', 'sway_f', 'sway_r', 'fuel_tank', 'trans_a4', 'trans_m5', 'trans_m6', 'rack', 'cv_L', 'brake_FL', 'brake_RL', *[f'{p}_{e}' for p in ('engine', 'head', 'intake', 'manifold') for e in KU.ENGINES])})
names.update(hub=['arm_L', 'knuckle_L'], coil=['strut_L'], rhub=['links_L', 'rhub_L'], rstrut=['rstrut_L'], seat=['seat_FL_cloth'], seat_rear=['seat_rear_cloth'], dash=['dash_cloth'], console=['console_cloth'], steering_column=['column_cloth'], subframe=['subframe', 'subframe_rear'], **{w: None for w in WHL.WHEELS if WHL.native(w) and w[:7] == 'wheel_k'})
tiles = []
for n, ms in names.items():
    if ms is None: os_ = [load(os.path.join(IT, f'rigit_item_{n}.mesh'), True)]; os_[0].rotation_euler[2] = -math.pi/2; bpy.context.view_layer.update()
    else: os_ = [load(os.path.join(PK, f'pickup_k_{m}.mesh'), True) for m in ms]
    im, x0, y0 = shoot(os_, (0, -1, 0), None, ppm=PPM); clear(os_); a = im[..., 3]; e = cv2.subtract(a, cv2.erode(a, np.ones((3, 3), np.uint8))).astype(np.float32)[..., None]/255; im[..., :3] = (im[..., :3]*(1-.6*e)).astype(np.uint8); tiles.append((n, im, x0, y0)); print(n, im.shape, flush=True)
AW, AH = 2048, 4096; B = np.zeros((AH, AW, 4), np.uint8); x = y = rowh = 0; out = {}
for n, im, x0, y0 in sorted(tiles, key=lambda t: -t[1].shape[0]):
    h, w_ = im.shape[:2]
    if x+w_+2 > AW: x = 0; y += rowh+2; rowh = 0
    B[y:y+h, x:x+w_] = im; out[n] = (x, y, w_, h, x0, y0, 0); x += w_+2; rowh = max(rowh, h)
AH = math.ceil((y+rowh)/128)*128; cv2.imwrite(os.path.join(UI, 'rigit_ui_layers_k.png'), B[:AH]); q = lambda L: '{'+', '.join('"%s"' % v for v in L)+'}'
open(os.path.join(R, 'scripts', 'rigit_kumo_art.as'), 'w').write(f'''// Generated by rigit/tools/ui/kumo_art.py: where the Kumo's pictures are on their sheets, as in rigit_shop_art.as
const float KART_SHEET = {SHEET}, KLAY_H = {AH};
array<string> KART = {q(ids)};
array<string> KLAY = {q(out)};
array<float> KLAYR = {{{', '.join('%g' % round(float(v), 4) for t in out.values() for v in t)}}};
''')
