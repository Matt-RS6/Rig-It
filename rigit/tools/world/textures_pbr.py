"""Turns ambientCG PBR sets (CC0) into the engine's terrain layers:
   *_ds.png = colour (x ambient occlusion) + specular from roughness in alpha
   *_nh.png = OpenGL normal map + displacement in alpha"""
import numpy as np, sys
from PIL import Image
SRC = '/home/claude/assets/acg/'; OUT = 'out/'; S = 1024
SETS = {'grass': 'Grass004', 'field': 'Ground037', 'rock': 'Rock023', 'sand': 'Ground054', 'snow': 'Snow006', 'urban': 'Concrete034'}
L = lambda id_, m, mode='RGB': np.asarray(Image.open(f'{SRC}{id_}/{id_}_2K-JPG_{m}.jpg').convert(mode).resize((S, S), Image.LANCZOS), np.float32)/255
for name, id_ in SETS.items():
    import os
    col = L(id_, 'Color'); rough = L(id_, 'Roughness', 'L')
    ao = L(id_, 'AmbientOcclusion', 'L') if os.path.exists(f'{SRC}{id_}/{id_}_2K-JPG_AmbientOcclusion.jpg') else np.ones((S, S), np.float32)
    if name == 'rock': col = np.clip(col*np.array([1.06, 1.0, .90], np.float32)*.74, 0, 1)           # a warmer gray
    nrm = L(id_, 'NormalGL'); disp = L(id_, 'Displacement', 'L')
    ds = np.dstack([col*(0.55+0.45*ao[..., None]), (1-rough)**2*0.6])
    nh = np.dstack([nrm, disp])
    if name == 'urban': ds[..., :3] *= (.66, .625, .57)      # as it comes it is nearly white in the sun: dusty gravel instead
    Image.fromarray((ds*255+.5).astype(np.uint8), 'RGBA').save(OUT+f'rigit_world_{name}_ds.png')
    Image.fromarray((nh*255+.5).astype(np.uint8), 'RGBA').save(OUT+f'rigit_world_{name}_nh.png')
    print(name, '<-', id_)
open(OUT+'CREDITS_textures.txt', 'w').write('Terrain textures from ambientCG.com (CC0 1.0): ' + ', '.join(SETS.values()) + '\n')
