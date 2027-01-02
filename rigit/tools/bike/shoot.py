"""Pictures of a bike:  python3 shoot.py skeeter /tmp/out [view ...]    HIDE="seat tail" leaves parts out"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpy, importlib
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
from mathutils import Vector as V, Matrix; import shapes; import model as T
B = importlib.import_module(sys.argv[1]); P = B.build(); S = bpy.context.scene
for n, (x, z) in B.RIMS.items():
    for o in P['rim_'+n]: o.matrix_world = Matrix.Translation((x, 0, z)) @ o.matrix_world
for n in os.environ.get('HIDE', '').split():
    for k in P:
        if k == n or (n[-1] == '*' and k.startswith(n[:-1])): [setattr(o, 'hide_render', True) for o in P[k]]
for n, rough, metal in (('paint_main',.25,0),('chrome',.10,1),('cast_metal',.45,.85),('steel',.35,.9),('wheel_paint',.35,.3),('rubber',.85,0),('black_trim',.55,0),('interior',.6,0),('lamp_clear',.1,0)): b = T.material(n).node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
T.material('paint_main').node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .8
bpy.ops.mesh.primitive_plane_add(size=60, location=(.6,0,0)); g = bpy.context.object; m = bpy.data.materials.new('ground'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.36,.37,.38,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; g.data.materials.append(m)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.66,.72,.80,1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
for loc, e, sz in (((-.8,-2.2,2.6),75,1.6), ((2.4,2.0,2.2),45,1.5), ((.6,0,3.2),40,2)): a = bpy.data.lights.new('a','AREA'); a.energy = e; a.size = sz; o = bpy.data.objects.new('a', a); o.location = loc; o.rotation_euler = (V((.6,0,.4))-V(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; S.render.engine = 'CYCLES'; S.cycles.samples = int(os.environ.get('SPP', 40)); S.cycles.use_denoising = False; S.view_settings.view_transform = 'Standard'
try: S.cycles.use_denoising = True
except Exception: pass
S.render.resolution_x, S.render.resolution_y = (int(v) for v in os.environ.get('RES', '1100x760').split('x'))
VIEW = dict(left=((.60,-4.2,.75),(.60,0,.56),75), right=((.60,4.2,.75),(.60,0,.56),75), front34=((-1.9,-1.9,1.25),(.50,0,.53),58), back34=((2.9,1.9,1.25),(.66,0,.50),58), frontal=((-3.4,0,.9),(.3,0,.60),80), engine=((1.25,-1.5,.62),(.98,0,.34),62), engine_r=((1.15,1.5,.60),(.98,0,.34),62), rider=((1.05,-.05,1.55),(.20,0,.82),30), rear34=((2.7,-1.9,1.15),(.68,0,.50),58))
for v in sys.argv[3:] or ['left']:
    loc, at, lens = VIEW[v]; co.location = loc; co.rotation_euler = (V(at)-V(loc)).to_track_quat('-Z','Y').to_euler(); cam.lens = lens; cam.clip_start = .02; S.render.filepath = f'{sys.argv[2]}_{v}.png'; bpy.ops.render.render(write_still=True)
t = {n: sum(len(p.vertices)-2 for o in l for p in o.data.polygons) for n, l in P.items()}; print('TRIS', sum(t.values()), t)
