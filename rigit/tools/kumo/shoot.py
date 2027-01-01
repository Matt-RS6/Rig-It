"""Pictures of the model: python3 shoot.py out.png [view ...]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import body, model as T
from mathutils import Vector as V, Matrix
T.MATS.update(paint_main=(.115,.155,.165), paint_lower=(.105,.14,.15), interior=(.30,.28,.24), wheel_paint=(.55,.56,.57), glass=(.02,.03,.03), black_trim=(.022,.022,.024))
hide = set(os.environ.get('HIDE', '').split()); P = body.build(); S = bpy.context.scene
try:
    import power; os.environ.get('POWER') and power.build()
    import cabin; cabin.build(os.environ.get('CABIN', 'cloth')); import cluster; cluster.gear_plate(); cabin.shift(['gears'], -.105)
except ImportError: pass
def put():
    w = P.pop('wheel'); 
    for x in (0, body.WB):
        for sd in (-1, 1):
            for o in w: c = o.copy(); S.collection.objects.link(c); c.matrix_world = Matrix.Translation((x, sd*.755, body.R)) @ (Matrix.Identity(4) if sd > 0 else Matrix.Rotation(math.pi, 4, 'Z'))
    for o in w: bpy.data.objects.remove(o)
put()
if os.environ.get('OPEN'):                  # hood and the back stand open, as in the game (rigit_kumo.as, kumoHinge)
    for part, at, turn in (('hood', (.50,0,.950), .95), ('trunk', (3.42,0,1.365) if body.BODY == 'wagon' else (3.0,0,.975), -1.45 if body.BODY == 'wagon' else -1.22)):
        q = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Y') @ Matrix.Translation(-V(at))
        for o in P.get(part, []): o.matrix_world = q @ o.matrix_world
if os.environ.get('OPEN') == '2':           # and the doors, a little over 60 degrees
    for n in ('FR', 'FL', 'RR', 'RL'):
        at = ((.555 if n[0] == 'F' else body.D1+.02), (.80 if n[1] == 'R' else -.80), .6); q = Matrix.Translation(at) @ Matrix.Rotation(1.15*(1 if n[1] == 'R' else -1), 4, 'Z') @ Matrix.Translation(-V(at))
        for p in ('door_'+n, 'panel_'+n, *(['mirror_'+n[1]] if n[0] == 'F' else [])):
            for o in P.get(p, []): o.matrix_world = q @ o.matrix_world
for n in hide:
    for o in P.get(n, []): o.hide_render = True
for n, rough, metal in (('paint_main',.28,.0),('chrome',.12,1),('wheel_paint',.35,.6),('glass',.04,0),('rubber',.85,0),('black_trim',.6,0)):
    b = T.material(n).node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
T.material('shine').node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .35; T.material('shine').node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5
q = T.material('lens').node_tree.nodes['Principled BSDF']; q.inputs['Alpha'].default_value = .12; q.inputs['Roughness'].default_value = .05
b = T.material('paint_main').node_tree.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .05
for n, rough, coat in (('leather',.42,.15),('leather_dark',.42,.15),('wood_trim',.22,1.)):
    b = T.material(n).node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
LIT = float(os.environ.get('LIT', .9))
for n in [m for m in T.MATS if m[:4] == 'lit_' and m not in ('lit_k','lit_f','lit_h')]:
    b = T.material(n).node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*T.MATS[n], 1); b.inputs['Emission Strength'].default_value = LIT
b = T.material('glow').node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (.75,.88,1,1); b.inputs['Emission Strength'].default_value = 1.6
bpy.ops.mesh.primitive_plane_add(size=200, location=(1.4,0,0)); g = bpy.context.object; m = bpy.data.materials.new('ground'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.30,.31,.32,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; g.data.materials.append(m)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62,.70,.80,1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; sun.angle = .08; so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(48), math.radians(-12), math.radians(-60)); S.collection.objects.link(so)
a = bpy.data.lights.new('soft', 'AREA'); a.energy = 260; a.size = 5; ao = bpy.data.objects.new('soft', a); ao.location = (1.4, 0, 5.5); S.collection.objects.link(ao)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; S.render.engine = 'CYCLES'; S.cycles.samples = int(os.environ.get('SPP', 24)); S.cycles.max_bounces = 1 if os.environ.get('HOLES') else 8; S.cycles.use_denoising = os.environ.get('DN', '1') == '1'; S.render.resolution_x, S.render.resolution_y = [int(q) for q in os.environ.get('RES', '960x540').split('x')]; S.view_settings.view_transform = 'Standard'; S.view_settings.exposure = float(os.environ.get('EXP', '-.2'))
VIEW = dict(jambl=((1.25,-2.6,1.25),(.85,-.5,.75),42), jambr=((1.25,2.6,1.25),(.85,.5,.75),42), jambin=((1.15,-1.35,1.0),(.62,-.55,.75),30), jambout=((-.35,-1.75,1.25),(.75,-.6,.75),38), trunkin=((4.9,-.9,1.75),(3.1,.15,.65),36), trunkdown=((3.6,0,2.6),(3.2,0,.5),32), cowl=((-.55,-.5,1.55),(.45,0,.93),34), cowltop=((.35,.55,1.9),(.40,0,.93),36), rearjamb=((2.2,-2.6,1.25),(2.1,-.5,.7),42), baytop=((-1.75,-.25,1.75),(-.12,0,.62),44), bayleft=((-.05,-1.75,1.55),(-.05,0,.66),42), bayright=((-.05,1.75,1.55),(-.05,0,.66),42), hatch=((6.2,1.5,1.35),(3.5,0,1.15),40), hatchup=((5.0,-.5,.75),(3.75,0,1.6),30), hatchside=((3.9,3.3,1.7),(3.6,0,1.2),40), hatchshut=((2.6,.1,1.0),(3.6,0,.95),22), under=((-2.4,1.6,-1.2),(.9,0,.35),32), motor=((-1.5,1.0,1.6),(-.02,.08,.45),50), ute=((6.6,3.6,2.05),(1.75,0,.66),42), corner=((3.0,2.0,1.9),(2.05,.74,.97),110), cluster=((1.40,-.36,1.06),(.92,-.36,.888),42), eyes=((1.46,-.36,1.115),(.80,-.33,.90),24), centre=((1.42,-.05,1.00),(.93,-.02,.77),30), glove=((1.45,.30,1.05),(.90,.36,.80),22), shifter=((1.62,-.15,1.16),(.75,-.30,.78),19), arch=((2.45,5.0,.62),(2.45,0,.55),85), bed=((5.6,2.2,2.3),(2.6,0,.6),45), front=((-4.6,3.9,1.55),(1.25,0,.62),42), rear=((7.3,3.9,1.75),(1.55,0,.66),42), side=((1.42,9.5,1.05),(1.42,0,.70),60), nose=((-6.5,0,1.0),(0,0,.68),60), tail=((9.5,0,1.2),(3,0,.72),60), top=((1.4,.01,9),(1.4,0,0),45), dash=((1.69,-.02,1.14),(.69,-.06,.80),16), driver=((1.50,-.36,1.10),(.80,-.33,.86),19), cabin=((1.0,3.6,1.9),(1.6,0,.75),40), seats=((1.06,.0,1.20),(2.1,0,.66),14), bay=((-2.2,1.2,2.2),(0,0,.7),42), low=((-2.6,2.6,.45),(.1,.3,.55),40))
if os.environ.get('HOLES'):                 # what you can see through glows pink: the world is pink, there is no ground, and a side without a face is open, as in the game
    g.hide_render = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (1, 0, .7, 1); bg.inputs[1].default_value = 1.
out = sys.argv[1]
for v in sys.argv[2:] or ['front']:
    loc, at, lens = VIEW[v]; co.location = loc; co.rotation_euler = (V(at)-V(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.clip_start = .02; S.render.filepath = f'{out}_{v}.png'; bpy.ops.render.render(write_still=True)
t = {n: sum(len(p.vertices)-2 for o in l for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) for n, l in P.items()}; print('TRIS', sum(t.values()), t)
