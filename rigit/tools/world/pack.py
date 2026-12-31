"""Writes the map files into rigit/content/world."""
import numpy as np, shutil, os, glob, uuid
from common import *
DST = RIGIT+'/rigit/content/world/'; os.makedirs(DST, exist_ok=True)
for f in glob.glob(DST+'*'): os.remove(f)
OFF = 50.0          # the heightmap can't go below 0, so the whole world sits 50 m up; sea level is y = 50
h = np.load('height_roads.npy') + OFF
top = float(np.ceil(h.max()/10)*10)
raw = np.clip(h/top*65535, 0, 65535).round().astype('<u2'); raw.tofile(DST+'rigit_world.raw')
for f in glob.glob('out/*'): shutil.copy(f, DST)
open(DST+'rigit_world.os','w').write('caelum_sky_system rigit_world.os\n{\n    point_starfield {\n        magnitude_scale 2.51189\n        mag0_pixel_size 14\n        min_pixel_size 3\n        max_pixel_size 6\n    }\n\n    sun {\n        ambient_multiplier 0.5 0.5 0.5\n        diffuse_multiplier 1.38 1.31 1.16\n        specular_multiplier 0.35 0.35 0.35\n\n        auto_disable_threshold 0.05\n        auto_disable true\n    }\n\n    moon {\n        ambient_multiplier 0.2 0.2 0.2\n        diffuse_multiplier 1 1 .9\n        specular_multiplier 0.1 0.1 0.1\n\n        auto_disable_threshold 0.05\n        auto_disable true\n    }\n\n    sky_dome {\n        haze_enabled yes\n        sky_gradients_image EarthClearSky2.png\n        atmosphere_depth_image AtmosphereDepth.png\n    }\n\n    cloud_system\n    {\n        cloud_layer\n        {\n            height 3000\n            coverage 0.3\n        }\n    }\n}\n')
road = open('roads.tobj').read()
# roads in the .tobj are in metres above the raw world; shift them up by OFF
lines = []
for l in road.split('\n'):
    p = l.strip().split(',')
    if len(p) == 10: p[1] = ' %.2f' % (float(p[1])+OFF); l = '  '+','.join(x.strip() for x in p).replace(',', ', ')
    lines.append(l)
extra = ''.join(open(f).read() for f in ('objects.tobj', 'forests.tobj', 'lakes.tobj', 'tunnels.tobj', 'venues.tobj') if os.path.exists(f))
open(DST+'rigit_world.tobj', 'w').write('\n'.join(lines)+'\n'+extra)
import json as _j, math as _m
_g = _j.load(open("sites.json"))[0]; _a = _m.radians(_g["yaw"])
sx = _g["x"]-5.6*_m.cos(_a)+2.6*_m.sin(_a); sz = _g["z"]+5.6*_m.sin(_a)+2.6*_m.cos(_a); sy = _g["y"]  # inside the garage
open(DST+'rigit_world.terrn2', 'w').write(f"""[General]
Name = Calder County
GeometryConfig = rigit_world.otc
Water = 1
WaterLine = {OFF}
AmbientColor = 1, 1, 1
CaelumConfigFile = rigit_world.os
StartPosition = {sx:.1f} {OFF+sy+0.1:.2f} {sz:.1f}
Gravity = -9.81
CategoryID = 129
Version = 2
GUID = {uuid.uuid5(uuid.NAMESPACE_URL, 'rigit-world')}

[Authors]
terrain = Rig It

[Objects]
rigit_world.tobj=
""")
open(DST+'rigit_world.otc', 'w').write(f"""Pages_X=0
Pages_Y=0
Flat=0
PageSize={N}
WorldSizeX={W:.0f}
WorldSizeZ={W:.0f}
WorldSizeY={top:.0f}
PageFileFormat=rigit_world-page-0-0.otc
Heightmap.0.0.raw.size={N}
Heightmap.0.0.raw.bpp=2
LayerBlendMapSize=2048
disableCaching=0
minBatchSize=33
maxBatchSize=65
LightmapEnabled=0
NormalMappingEnabled=1
SpecularMappingEnabled=1
ParallaxMappingEnabled=0
GlobalColourMapEnabled=0
ReceiveDynamicShadowsDepth=0
CompositeMapSize=4096
CompositeMapDistance=1500
SkirtSize=30
CastsDynamicShadows=0
MaxPixelError=2
""")
L = [('grass',None,None),('field','a','R'),('rock','a','G'),('sand','a','B'),('snow','a','A'),('urban','b','R')]
ws = dict(grass=8, field=10, rock=12, sand=8, snow=10, urban=6)
page = ['rigit_world.raw', str(len(L)), '; worldSize, diffusespecular, normalheight, blendmap, blendmapmode, alpha']
for name, bm, ch in L:
    s = f'{ws[name]}, rigit_world_{name}_ds.png, rigit_world_{name}_nh.png'
    if bm: s += f', rigit_world_blend_{bm}.png, {ch}, 1.0'
    page.append(s)
open(DST+'rigit_world-page-0-0.otc', 'w').write('\n'.join(page)+'\n')
from PIL import Image
Image.open('preview.png').resize((320, 320)).save(DST+'rigit_world-mini.png')
print('packed, top', top)
print('Last step: rigit/tools/check/paving.py --fix OUT.raw, and OUT.raw in place of rigit_world.raw. Without it the ground pokes through driveways')
