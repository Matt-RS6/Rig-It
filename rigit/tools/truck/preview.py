"""Pictures of the truck model without starting the game:  python3 preview.py OUT.png SHOT"""
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V, Matrix
from dims import *
import model
P = model.build(); S = bpy.context.scene; TAIL = model.TAIL
for obs in P.values():
    for o in obs: S.collection.objects.unlink(o)

def put(part, at=(0,0,0), n=None, turn=0, axis='Z', about=None):
    """A copy of a part; n = frame length, for parts that sit relative to the tail"""
    d = V(at)+V((XR(n) if n is not None and part in TAIL else 0, 0, 0))
    M = Matrix.Translation(d)
    if turn: a = V(about) if about else V((0,0,0)); M = Matrix.Translation(d) @ Matrix.Translation(a) @ Matrix.Rotation(math.radians(turn), 4, axis) @ Matrix.Translation(-a)
    for o in P[part]:
        c = o.copy(); c.matrix_world = M; S.collection.objects.link(c)
def dress(f):
    """everything on an engine: f = i4, v6, v8, d4, d4t, d6, d6t"""
    if f[-1] == 's': f = f[:-1]; b = f.rstrip('t'); return ['engine_'+b, f'head_{b}_s', f'intake_{b}_s', f'manifold_{f}_s', 'starter']+(['airfilter_'+f] if f in ('d4','d6') else [])      # with every upgrade
    b = f.rstrip('t'); return ['engine_'+b, 'head_'+b, 'intake_'+b, 'manifold_'+f, 'starter']+(['airfilter_'+f] if f in ('d4','d6') else [])
CHASSIS = ['engine_i4','trans','radiator','battery','fuel_tank','axle','diff']+[a+s for a in ('arm_low_','arm_up_','knuckle_','tierod_','coil_','brake_F','brake_R','leaf_','shock_') for s in 'LR']
def chassis(n, at=(0,0,0), skip=(), engine='engine_i4', wheels=True):
    for p in ['frame_%d' % n, 'driveshaft_%d' % n, 'exhaust_%d' % n]+CHASSIS:
        for q in dress(engine[7:]) if p == 'engine_i4' else [p]:
            if q not in skip and p not in skip: put(q, at, n)
    if wheels:
        for x in (0, AX(n)):
            put('wheel', V(at)+V((x,.845,R))); put('wheel', V(at)+V((x,-.845,R)), turn=180)
def truck(n, cab, bed, at=(0,0,0), skip=(), engine='engine_i4'):
    chassis(n, at, skip, engine)
    ps = ['cab_'+cab,'seat','door_FL','door_FR','hood','nose','fender_L','fender_R','bumper_front','bumper_rear']+(['bed_'+bed] if bed else [])
    if cab in ('crew','suv4','suvx'): ps += ['door_RL','door_RR']
    if bed in ('short','long','xlong'): ps.append('tailgate')
    for p in ps:
        if p not in skip: put(p, at, n)

w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.75,.82,.9,1); bg.inputs[1].default_value = .75
l = bpy.data.lights.new('sun','SUN'); l.energy = 3.0; l.angle = .08; o = bpy.data.objects.new('sun',l); o.rotation_euler = (math.radians(48),math.radians(-18),math.radians(-35)); S.collection.objects.link(o)
m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.35,.35,.36,1)
me = bpy.data.meshes.new('g'); me.from_pydata([(-90,-90,0),(90,-90,0),(90,90,0),(-90,90,0)],[],[(0,1,2,3)]); me.materials.append(m); S.collection.objects.link(bpy.data.objects.new('g',me))
S.render.engine = 'CYCLES'; S.cycles.samples = 16; S.cycles.use_denoising = True; S.cycles.max_bounces = 4; S.view_settings.view_transform = 'Standard'; S.render.image_settings.file_format = 'PNG'
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera = co
def shot(path, p, t, f=50, ortho=0, size=(1100,620)):
    co.location = p; co.rotation_euler = (V(t)-V(p)).to_track_quat('-Z','Y').to_euler(); cam.lens = f; cam.type = 'ORTHO' if ortho else 'PERSP'; cam.ortho_scale = ortho or 6; cam.clip_end = 300
    S.render.resolution_x, S.render.resolution_y = size; S.render.filepath = path; bpy.ops.render.render(write_still=True)

out, what = sys.argv[1], sys.argv[2]
if what == 'chassis':
    chassis(1); shot(out, (-3.4,-4.3,2.9), (1.7,0,.35), 46)
elif what == 'suv':
    truck(0,'suv2',None,(0,0,0)); truck(2,'suv4',None,(0,3.4,0)); truck(3,'suvx',None,(0,6.8,0)); shot(out, (-7.5,-8.5,4.6), (3.0,3.2,.5), 46, size=(1300,760))
elif what == 'suvb':
    truck(0,'suv2',None,(0,0,0)); truck(2,'suv4',None,(0,3.4,0)); truck(3,'suvx',None,(0,6.8,0)); shot(out, (13.5,-6.5,4.2), (3.0,3.4,.5), 46, size=(1300,760))
elif what == 'seats':
    for i, k in enumerate(('seat','seat_cloth','seat_bucket','seat_bucket_cloth')): put(k, (0,i*1.9,0))
    for i, k in enumerate(('rear_bench','rear_bench_cloth','rear_captain','seat_jump')): put(k, (.6,i*1.9,0))
    for i, k in enumerate(('bench_narrow','bench_narrow_cloth')): put(k, (4.4,i*1.6,.1))
    put('sleeper', (7.6,4.6,-.6)); put('sleeper_legs', (7.6,4.6,-.6)); shot(out, (-3.2,-3.6,3.6), (2.9,2.8,.5), 40, size=(1400,800))
elif what.startswith('suvopen'):                      # the back of the SUVs with the hatch up
    n, c = {'2': (0,'suv2'), '4': (2,'suv4'), 'x': (3,'suvx')}[what[7]]; x = XR(n); truck(n, c, None, skip=('hood',) if what[8:9] else ())
    put('hatch', n=n, turn=-98, axis='Y', about=(-.156,0,1.69)); put('hood', turn=52, axis='Y', about=(.55,0,1.15))
    if what[7] == '4': put('rear_bench')
    elif what[7] == 'x': put('rear_captain'); put('bench_narrow', (AX(n)-.58,0,.70))
    else: put('sleeper', n=n); put('sleeper_legs', n=n)
    shot(out, (x+3.0,-2.4,2.0), (x-1.6,.1,.95), 52) if what[8:9] != 'f' else shot(out, (-3.4,-2.6,2.2), (.6,0,.95), 50)
elif what == 'badge':
    truck(1,'single','long'); shot(out, (-2.6,-2.5,1.4), (.05,-.45,.85), 60)
elif what == 'badge2':
    truck(1,'single','long'); shot(out, (6.9,1.9,1.7), (3.6,.1,.8), 60)
elif what == 'under':
    chassis(1); shot(out, (6.6,4.6,2.6), (1.9,0,.4), 46)
elif what == 'engine':                                # all of them, or  engine <f,f..> <side: front, left, right, back, top>
    fs = sys.argv[3].split(',') if len(sys.argv) > 3 else ['i4','v6','v8','d4','d4t','d6','d6t']; sd = sys.argv[4] if len(sys.argv) > 4 else 'front'
    for i, f in enumerate(fs): [put(p, (0, i*1.15, 0) if sd in ('front','back') else (i*1.35, 0, 0)) for p in dress(f)]
    m_ = (len(fs)-1)/2; W = max(1.5, 1.2*len(fs)); d = dict(front=(-2.4,-1.9,1.5), back=(2.6,1.7,1.4), left=(-.5,-2.8,1.3), right=(.5,2.8,1.1), top=(.02,0,4))[sd]; t = V((.05, m_*1.15, .72)) if sd in ('front','back') else V((m_*1.35+.05, 0, .72))
    if sd in ('front','back'): d = (d[0]*2.2, d[1]*.5, d[2]*1.6)
    shot(out, t+V(d), t, 50, W*1.02, size=(1500, max(420, int(1500/len(fs)*1.05)) if len(fs) > 1 else 1100))
elif what == 'baylook':                               # baylook <f> <view>: engine in the truck, sheet metal off
    f = sys.argv[3]; vw = sys.argv[4]; truck(1,'single','long',skip=('hood','fender_L','fender_R','door_FL','nose','bumper_front') if vw != 'over' else ('hood',), engine='engine_'+f)
    P_ = dict(left=((-1.6,-2.4,1.7),(.15,0,.68)), right=((-1.5,2.4,1.6),(.15,0,.68)), over=((-1.7,-1.0,2.6),(.05,0,.8)), low=((.9,2.2,.12),(.35,0,.5)), side=((.1,-6,.8),(.1,0,.75)), front=((-6,0,.8),(.1,0,.75)))[vw]
    shot(out, *P_, 50, size=(1100,800)) if vw not in ('side','front') else shot(out, *P_, 50, 1.9, size=(1100,800))
elif what == 'range':
    truck(0,'single','short',(0,0,0)); truck(1,'single','long',(0,3.2,0), engine='engine_v8'); truck(1,'ext','short',(0,6.4,0)); truck(2,'crew','short',(0,9.6,0)); truck(3,'crew','long',(0,12.8,0)); truck(2,'ext','long',(0,16,0))
    shot(out, (-10.5,-9.5,6.4), (3.6,7.2,.4), 42, size=(1300,760))
elif what == 'work':
    truck(1,'single','flat',(0,0,0)); truck(1,'single','tow',(0,3.4,0)); truck(3,'crew','fifth',(0,6.8,0)); truck(2,'single','xlong',(0,10.2,0))
    shot(out, (12.5,-7.5,6.2), (2.6,4.6,.6), 40, size=(1300,760))
elif what == 'parts':
    y = 0; x = 0
    for i, p in enumerate(sorted(P)):
        put(p, (0,0,0) ); 
elif what == 'side':
    truck(1,'single','long'); shot(out, (1.85,-15,.95), (1.85,0,.95), 50, 6.2)
elif what == 'bay':
    truck(1,'single','long',skip=('hood','fender_L','door_FL')); shot(out, (-2.6,-3.0,2.4), (.3,-.1,.75), 42)
elif what == 'tow':
    truck(1,'single','tow'); shot(out, (8.6,-4.4,3.2), (2.4,0,.95), 46)
elif what == 'fifth':
    truck(1,'single','fifth'); shot(out, (8.0,-4.4,3.6), (2.4,0,.85), 46)
elif what == 'crew':
    truck(2,'crew','short'); shot(out, (-5.6,-6.2,2.5), (2.2,0,.85), 46)
elif what == 'rig':
    truck(3,'crew','fifth')
    for p in ('trailer','trailer_leg_L','trailer_leg_R'): put(p, (XR(3)-1.12,0,0))
    for x in (6.20,7.12):
        for sd in (-1,1): put('wheel', (XR(3)-1.12+x,sd*.93,R), turn=0 if sd > 0 else 180)
    shot(out, (13.8,-9.2,4.6), (6.2,0,.7), 42)
elif what == 'towbar':
    truck(1,'single','tow'); put('tow_bar', n=1); shot(out, (9.2,-4.6,2.6), (3.6,0,.95), 46)
elif what == 'wall':                                  # desktop picture for the shop computer
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.055,.105,.115,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
    bg.inputs[0].default_value = (.055,.105,.115,1); bg.inputs[1].default_value = 1.15; l.energy = 3.4; l.color = (1,.80,.58); o.rotation_euler = (math.radians(58),math.radians(-24),math.radians(-62))
    truck(1,'single','long'); S.cycles.samples = 48; cam.shift_x = -.10; cam.shift_y = .06; shot(out, (-6.6,-6.3,1.75), (1.85,0,.80), 52, size=(1920,1080))
elif what == 'codes':                                 # bare blocks, both sides
    fs = ['i4','v6s','v6','v8','d4','d4t','d6']
    for i, f in enumerate(fs): put('engine_'+f, (i*.95, 0, 0))
    for k, y in (('', -4), ('b', 4)): shot(out.replace('.png', k+'.png'), (2.9,y,.45), (2.9,0,.62), 50, 6.9, size=(2600,420))
if what in ('gear', 'gearb'):                          # what gear.py makes, on three trucks
    A, B, C = (0,0,0), (0,3.6,0), (0,7.2,0); no = ('bumper_front','bumper_rear','exhaust_1','exhaust_2')
    truck(1,'single','long',A,no); [put(p,A,1) for p in ('bumper_front_bull','bumper_rear_step','shell_long','steps_tube_single','exhaust_d_1','roof_rack_single')]
    truck(2,'ext','long',B,no); [put(p,B,2) for p in ('bumper_front_bar','bumper_rear_tube','rollbar_long','steps_board_ext','exhaust_k_1','roof_rack_ext')]
    truck(1,'single','long',C,no); [put(p,C,1) for p in ('bumper_front_bar','bumper_rear_tube','camper_long','exhaust_x_1')]; truck(2,'crew','short',(0,10.8,0),no); [put(p,(0,10.8,0),2) for p in ('bumper_front','bumper_rear_step','rack_ladder_short','steps_tube_crew','exhaust_d_2')]
    if what == 'gear': shot(out, (-8.5,-6.8,4.4), (2.2,5.0,.6), 42, size=(1500,900))
    else: shot(out, (13.8,-6.2,3.6), (2.6,5.0,.6), 42, size=(1500,900))
if what == 'holes':                                    # holes <cab> <view,view..>: hood and doors open, what you can see through glows pink
    n, c = dict(single=(1,'single'), ext=(2,'ext'), crew=(3,'crew'), suv2=(0,'suv2'), suv4=(2,'suv4'), suvx=(3,'suvx'))[sys.argv[3]]; truck(n, c, 'long' if c in ('single','ext','crew') else None, skip=('hood','door_FL','door_FR','door_RL','door_RR','seat')); put('hood', turn=52, axis='Y', about=(.55,0,1.15)); S.objects['g'].hide_render = True
    bg.inputs[0].default_value = (1,0,.7,1); bg.inputs[1].default_value = 1.; S.cycles.samples = 6; S.cycles.max_bounces = 1; E_ = dict(cowl=((-.75,-.6,1.75),(.55,0,1.05),34), cowl2=((-.3,1.3,1.6),(.6,.5,1.0),34), jambl=((1.5,-3.0,1.35),(1.0,-.6,.85),36), jambf=((1.6,-1.7,1.2),(.7,-.7,.85),30), jambr=((1.5,3.0,1.35),(1.0,.6,.85),36), in_=((1.7,0,1.35),(.6,0,.9),18), back=((5.4,-2.6,1.9),(2.6,0,.9),40), rear=((2.6,-3.2,1.4),(2.2,-.6,.85),36))
    for v in sys.argv[4].split(','): p, t, f = E_[v]; shot(out.replace('.png', f'_{v}.png'), p, t, f, size=(900,560))
