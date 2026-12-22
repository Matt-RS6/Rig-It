"""Buildings the player works in: the home garage and the town depots.

build(outdir) writes rigit_garage.* and rigit_depot.* (mesh, odef) and rigit_places.material + textures.
Local frame of both: +x points out of the door towards the road, y up, floor at y = 0.02.
Garage: the lift stands at the origin. GARAGE / DEPOT hold the interaction points; the site exporter
turns them into world positions for the scripts.
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont

GARAGE = dict(control=(0.65, 2.05), shop=(4.0, -6.6), board=(4.0, 6.7), keys=(-7.7, 4.6), paint=(-3.6, -6.6),
              wash=(13.0, 6.3), bench=(-7.4, -1.5), start=(-5.6, 2.6), truck=(-0.36, -0.95), outside=(16.0, 0.0), wheel=(-4.2, 4.6), can=(-7.0, -4.6), parts=(-3.0, 6.3))
DEPOT = dict(board=(-3.2, 6.4), zone=(8.0, 0.0), stock=(-1.4, -4.2), park=(16.0, 0.0))
FLOOR = 0.02

def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def sign(path, lines, bg, fg, size=(512, 128)):
    im = Image.new('RGB', size, bg); d = ImageDraw.Draw(im); n = len(lines)
    d.rectangle([4, 4, size[0]-5, size[1]-5], outline=fg, width=4)
    for i, t in enumerate(lines):
        sz = int(size[1]*0.62/n)
        while d.textlength(t, font=font(sz)) > size[0]*0.9: sz -= 2
        d.text((size[0]/2, size[1]*(i+0.5)/n), t, font=font(sz), fill=fg, anchor='mm')
    im.save(path)

class Mesh:
    def __init__(s): s.sub = {}
    def box(s, mat, x0, x1, y0, y1, z0, z1, tile=None):
        vs, fs = s.sub.setdefault(mat, ([], []))
        F = [((1,0,0),[(x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1)]), ((-1,0,0),[(x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)]),
             ((0,0,1),[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]), ((0,0,-1),[(x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0)]),
             ((0,1,0),[(x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(x0,y1,z0)]), ((0,-1,0),[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)])]
        for n, q in F:
            w = sum(abs(a-b) for a, b in zip(q[0], q[1])); h = sum(abs(a-b) for a, b in zip(q[1], q[2]))
            u, v = (w/tile, h/tile) if tile else (1, 1); k = len(vs)
            if mat.startswith('rigit_gi_') and max(w, h) > 1.2 and min(w, h) > 0.3:      # indoor walls in small squares, so the flashlight has something to shine on
                a, b = max(1, round(w/0.8)), max(1, round(h/0.8))
                for j in range(b+1):
                    for i in range(a+1): vs.append((tuple(q[0][c]+(q[1][c]-q[0][c])*i/a+(q[3][c]-q[0][c])*j/b for c in range(3)), n, (u*i/a, v*(1-j/b))))
                for j in range(b):
                    for i in range(a): o = k+j*(a+1)+i; fs += [(o, o+1, o+a+2), (o, o+a+2, o+a+1)]
                continue
            for p, t in zip(q, ((0, v), (u, v), (u, 0), (0, 0))): vs.append((p, n, t))
            fs += [(k, k+1, k+2), (k, k+2, k+3)]
    def write(s, path):
        x = ['<mesh><submeshes>']
        for mat, (vs, fs) in s.sub.items():
            x.append(f'<submesh material="{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">')
            x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
            x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
            x += ['<vertex><position x="%.3f" y="%.3f" z="%.3f"/><normal x="%d" y="%d" z="%d"/><texcoord u="%.3f" v="%.3f"/></vertex>' % (*p, *n, *t) for p, n, t in vs]
            x.append('</vertexbuffer></geometry></submesh>')
        x.append('</submeshes></mesh>'); open(path+'.xml', 'w').write(''.join(x))
        subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', path+'.xml', path], check=True); os.remove(path+'.xml')

def odef(path, mesh, boxes):
    L = [mesh, '1, 1, 1', 'standard']
    for b in boxes: L += ['beginbox', 'boxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f' % b, 'stdfriction concrete', 'endbox']
    open(path, 'w').write('\n'.join(L+['end'])+'\n')

COL = dict(wall=(.72,.73,.75), trim=(.20,.30,.42), roof=(.40,.42,.45), floor=(.50,.50,.49), wood=(.55,.37,.20), dark=(.17,.17,.19), yellow=(.95,.77,.10),
           red=(.80,.13,.10), steel=(.60,.62,.65), screen=(.20,.62,.72), asphalt=(.27,.27,.28), green=(.18,.48,.26), blue=(.15,.30,.62), white=(.9,.9,.88), skin=(.78,.58,.45))

def materials(out):
    M = []
    for n, c in COL.items():
        glow = f'\n      emissive {c[0]*.7:.2f} {c[1]*.7:.2f} {c[2]*.7:.2f}' if n == 'screen' else f'\n      emissive {c[0]*.10:.3f} {c[1]*.10:.3f} {c[2]*.10:.3f}'
        M.append(f'material rigit_pl_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]} {c[1]} {c[2]}\n      diffuse {c[0]} {c[1]} {c[2]}{glow}\n    }}\n  }}\n}}\n')
        # the same colours for the inside of the garage, which the sun doesn't reach and the scripts light up
        M.append(f'material rigit_gi_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]*.55:.3f} {c[1]*.55:.3f} {c[2]*.55:.3f}\n      diffuse {c[0]*.25:.3f} {c[1]*.25:.3f} {c[2]*.25:.3f}{glow}\n    }}\n  }}\n}}\n')
    for n in ('gi_lamp', 'yard_lamp'): M.append(f'material rigit_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient .6 .6 .58\n      diffuse 1 1 .96\n      emissive .1 .1 .1\n    }}\n  }}\n}}\n')
    S = dict(garage=(['REDFIELD GARAGE'], (28,46,70), (240,236,220)), depot=(['FREIGHT DEPOT'], (122,34,28), (245,240,225)),
             jobs=(['JOB BOARD'], (120,84,48), (250,244,226)), parts=(['PARTS & SUPPLIES'], (30,80,48), (245,240,225)), paint=(['PAINT'], (50,50,56), (250,200,60)))
    for n, (t, bg, fg) in S.items():
        sign(os.path.join(out, f'rigit_sign_{n}.png'), t, bg, fg)
        M.append(f'material rigit_sign_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient 1 1 1\n      diffuse 1 1 1\n      emissive 0.15 0.15 0.15\n      texture_unit\n      {{\n        texture rigit_sign_{n}.png\n      }}\n    }}\n  }}\n}}\n')
    P = 'pass%s\n    {\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive %s\n      scene_blend dest_colour one\n      depth_write off\n      depth_bias 6 3\n      cull_hardware none\n      fog_override true none\n      texture_unit\n      {\n        texture %s\n        tex_address_mode clamp\n      }\n    }\n'
    for n, tex, em in (('beam', 'rigit_beam.png', 'vertexcolour'), ('spot', 'rigit_spot.png', 'vertexcolour'), ('lamp_pool', 'rigit_spot.png', '0 0 0')):
        M.append(f'material rigit_{n}\n{{\n  receive_shadows off\n  technique\n  {{\n' + ''.join('    '+P % ('' if em[0] == 'v' else ' glow%d' % i, em, tex) for i in range(3)) + ('    '+(P % (' glow3', em, 'rigit_lampglow.png')).replace('dest_colour one', 'add') if n == 'lamp_pool' else '') + '  }\n}\n')
    pools(out)
    M.append('material rigit_marker\n{\n  technique\n  {\n    pass\n    {\n      lighting off\n      scene_blend alpha_blend\n      depth_write off\n      cull_hardware none\n      texture_unit\n      {\n        colour_op_ex source1 src_manual src_current 1.0 0.80 0.25\n        alpha_op_ex source1 src_manual src_current 0.35\n      }\n    }\n  }\n}\n')
    M.append('material rigit_marker_way\n{\n  technique\n  {\n    pass\n    {\n      lighting off\n      scene_blend alpha_blend\n      depth_write off\n      cull_hardware none\n      texture_unit\n      {\n        colour_op_ex source1 src_manual src_current 0.25 0.55 1.0\n        alpha_op_ex source1 src_manual src_current 0.35\n      }\n    }\n  }\n}\n')
    open(os.path.join(out, 'rigit_places.material'), 'w').write('\n'.join(M))

def pools(out):
    """What a headlight beam and a lamp paint on the ground: brightest in the middle, black at every edge."""
    import numpy as np
    y, x = np.mgrid[0:256, 0:256]/255.0; far = 1-y; sx = (x-0.5)*2
    def beam(cx): return np.exp(-((sx-cx)/0.36)**2*1.3)
    a = np.clip(beam(-0.16)+beam(0.16), 0, 1.25)*np.clip(far/0.06, 0, 1)*np.clip((1-far)/0.75, 0, 1)**0.8*np.clip((1-abs(sx))/0.25, 0, 1)*0.9
    r = np.sqrt(sx**2+((y-0.5)*2)**2); b = np.clip(1-r, 0, 1); b = b*b*(3-2*b)
    for n, k in (('beam', a), ('spot', b)):
        k = np.clip(k, 0, 1); Image.fromarray((np.dstack([k, k*0.96, k*0.86])*255).astype('uint8')).save(os.path.join(out, f'rigit_{n}.png'))
    b = np.clip(1-r, 0, 1)**1.6; Image.fromarray((np.dstack([b*.40, b*.30, b*.17])*255).astype('uint8')).save(os.path.join(out, 'rigit_lampglow.png'))

def build(out):
    materials(out)
    P = lambda n: 'rigit_pl_'+n
    # ------------------------------------------------------------ garage
    m = Mesh(); C = []; P = lambda n: 'rigit_pl_'+n; IN = lambda n: 'rigit_gi_'+n
    def solid(mat, *b): m.box(P(mat), *b); C.append(b)
    X0, X1, Z, H, T, DZ, DH = -9.0, 9.0, 8.0, 5.0, 0.3, 3.0, 4.2
    def solid_in(mat, *b): m.box(IN(mat), *b); C.append(b)
    solid_in('floor', X0, X1, -0.4, FLOOR, -Z, Z); e = 0.012
    for b in ((X0, X0+e, 0, H, -Z, Z), (X0, X1, 0, H, -Z, -Z+e), (X0, X1, 0, H, Z-e, Z), (X1-e, X1, 0, H, -Z, -DZ), (X1-e, X1, 0, H, DZ, Z), (X1-e, X1, DH, H, -DZ, DZ)): m.box(IN('wall'), *b)
    m.box(IN('roof'), X0, X1, H-e, H, -Z, Z)
    solid('asphalt', X1, 37.0, -0.4, FLOOR, -5.0, 5.0)              # apron and driveway to the road
    solid('asphalt', X1, 24.0, -0.4, FLOOR, -9.0, -5.0); solid('asphalt', X1, 24.0, -0.4, FLOOR, 5.0, 9.0)
    solid('wall', X0-T, X0, 0, H, -Z-T, Z+T)
    solid('wall', X0, X1, 0, H, -Z-T, -Z); solid('wall', X0, X1, 0, H, Z, Z+T)
    solid('wall', X1, X1+T, 0, H, -Z-T, -DZ); solid('wall', X1, X1+T, 0, H, DZ, Z+T)
    m.box(P('wall'), X1, X1+T, DH, H, -DZ, DZ)
    m.box(P('roof'), X0-0.6, X1+0.9, H, H+0.3, -Z-0.6, Z+0.6)
    m.box(P('trim'), X1+T, X1+T+0.05, 0, 0.5, -Z-T, -DZ); m.box(P('trim'), X1+T, X1+T+0.05, 0, 0.5, DZ, Z+T)
    m.box('rigit_sign_garage', X1+T, X1+T+0.08, DH+0.05, DH+0.75, -2.8, 2.8)
    # workbench, vice, drawers
    solid_in('wood', X0, X0+0.85, 0.86, 0.94, -5.5, 2.0); solid_in('dark', X0, X0+0.75, 0, 0.86, -5.4, 1.9)
    m.box(IN('steel'), X0+0.45, X0+0.75, 0.94, 1.16, 0.9, 1.15)
    for i, c in enumerate(('red', 'steel', 'blue', 'steel', 'yellow')): m.box(IN(c), X0+0.02, X0+0.06, 1.5, 1.5+0.12*(1+i % 3), -4.6+i*0.9, -4.5+i*0.9)  # tools on the wall
    solid_in('red', X0, X0+0.6, 0, 1.15, 2.4, 3.5)                      # tool cabinet
    m.box(IN('wood'), X0+0.01, X0+0.05, 1.35, 1.75, 4.2, 5.0)         # key hooks
    for z in (4.35, 4.6, 4.85): m.box(IN('steel'), X0+0.05, X0+0.10, 1.55, 1.58, z-0.01, z+0.01)
    # shop computer on a desk
    solid_in('wood', 3.0, 5.0, 0.72, 0.78, -Z, -Z+0.8); solid_in('dark', 3.05, 3.2, 0, 0.72, -Z, -Z+0.75); solid_in('dark', 4.8, 4.95, 0, 0.72, -Z, -Z+0.75)
    m.box(IN('dark'), 3.65, 4.35, 0.92, 1.40, -Z+0.25, -Z+0.32); m.box(IN('screen'), 3.69, 4.31, 0.96, 1.36, -Z+0.32, -Z+0.33); m.box(IN('dark'), 3.75, 4.25, 0.78, 0.80, -Z+0.42, -Z+0.62)
    m.box('rigit_sign_parts', 2.8, 5.2, 1.9, 2.5, -Z+0.01, -Z+0.05)
    # job board
    m.box(IN('wood'), 2.9, 5.1, 0.95, 2.15, Z-0.08, Z-0.01); m.box('rigit_sign_jobs', 3.0, 5.0, 2.2, 2.65, Z-0.06, Z-0.01)
    for i in range(6): m.box(IN(('white', 'yellow', 'white')[i % 3]), 3.05+(i % 3)*0.68, 3.55+(i % 3)*0.68, 1.05+(i//3)*0.55, 1.5+(i//3)*0.55, Z-0.10, Z-0.08)
    # paint shelf
    for y in (0.5, 1.1, 1.7): m.box(IN('steel'), -5.0, -2.2, y, y+0.04, -Z, -Z+0.5)
    C.append((-5.0, -2.2, 0, 1.75, -Z, -Z+0.5))
    for i in range(12): m.box(IN(('red', 'blue', 'green', 'yellow', 'white', 'dark')[i % 6]), -4.8+(i % 6)*0.45, -4.6+(i % 6)*0.45, 0.54+(i//6)*0.6, 0.80+(i//6)*0.6, -Z+0.12, -Z+0.32)
    m.box('rigit_sign_paint', -4.5, -2.7, 2.0, 2.45, -Z+0.01, -Z+0.05)
    # parts rack: three shelves deep enough for body panels, each one solid by itself so parts can lie on them
    for y in (0.30, 1.10, 1.90): solid_in('steel', -6.4, -0.4, y, y+0.05, Z-1.0, Z); m.box(IN('yellow'), -6.4, -0.4, y-0.05, y+0.05, Z-1.02, Z-1.0)
    for x in (-6.44, -3.43, -0.42):
        solid_in('dark', x, x+0.06, 0, 2.6, Z-1.0, Z-0.94); m.box(IN('dark'), x, x+0.06, 0, 2.6, Z-0.06, Z); m.box(IN('dark'), x+0.01, x+0.05, 2.5, 2.56, Z-1.0, Z)
    # lift control post
    solid_in('dark', 0.55, 0.75, 0, 1.0, 1.95, 2.15); solid_in('yellow', 0.45, 0.85, 1.0, 1.6, 1.90, 2.20)
    m.box(IN('red'), 0.86, 0.88, 1.38, 1.48, 1.98, 2.06); m.box(IN('dark'), 0.86, 0.88, 1.18, 1.28, 1.98, 2.06)
    # floor lines and front wheel stops
    for s in (-1, 1): m.box(IN('yellow'), -1.4, X1, FLOOR, FLOOR+0.008, s*0.85-0.05, s*0.85+0.05); solid_in('yellow', -2.13, -1.83, 0, 0.12, s*0.85-0.25, s*0.85+0.25)
    # wash point outside: tap post, bucket
    solid('blue', 12.9, 13.1, 0, 1.1, 7.0, 7.2); m.box(P('steel'), 12.95, 13.05, 0.9, 0.96, 6.8, 7.0); solid('steel', 13.4, 13.75, 0, 0.35, 6.9, 7.25)
    # strip lights, a lamp over the door for the yard, and the switches for both beside the door
    for x in (-5, 0, 5): m.box('rigit_gi_lamp', x-0.1, x+0.1, H-0.12, H-0.04, -5, 5)
    m.box(P('dark'), X1+T, X1+T+0.55, H+0.02, H+0.10, -0.35, 0.35); m.box('rigit_yard_lamp', X1+T+0.15, X1+T+0.52, H-0.06, H+0.02, -0.30, 0.30)
    m.box(IN('steel'), X1-0.035, X1-e, 1.15, 1.40, 3.50, 3.86)
    for z in (3.59, 3.77): m.box(IN('white'), X1-0.055, X1-0.03, 1.24, 1.31, z-0.025, z+0.025)
    m.write(os.path.join(out, 'rigit_garage.mesh')); odef(os.path.join(out, 'rigit_garage.odef'), 'rigit_garage.mesh', C)

    # ------------------------------------------------------------ depot
    m = Mesh(); C = []; P = lambda n: 'rigit_pl_'+n
    solid('asphalt', -4.0, 31.0, -0.4, FLOOR, -11.0, 11.0)
    solid('wall', -18.0, -4.0, -0.4, 6.5, -11.0, 11.0); m.box(P('roof'), -18.5, -3.4, 6.5, 6.9, -11.5, 11.5)
    m.box(P('trim'), -4.0, -3.95, 0, 0.8, -11, 11)
    for z in (-4.5, 0.0): m.box(P('steel'), -4.0, -3.92, 0.0, 3.8, z-1.7, z+1.7); m.box(P('yellow'), -4.0, -3.9, 3.8, 3.95, z-1.85, z+1.85)
    m.box('rigit_sign_depot', -3.98, -3.88, 4.7, 5.8, -4.4, 4.4)
    m.box(P('wood'), -3.98, -3.9, 0.95, 2.15, 5.3, 7.5); m.box('rigit_sign_jobs', -3.98, -3.89, 2.2, 2.65, 5.4, 7.4)
    for i in range(6): m.box(P(('white', 'yellow', 'white')[i % 3]), -3.9, -3.88, 1.05+(i//3)*0.55, 1.5+(i//3)*0.55, 5.45+(i % 3)*0.68, 5.95+(i % 3)*0.68)
    # delivery zone outline
    for a in ((4.0, 12.0, -3.0, -2.85), (4.0, 12.0, 2.85, 3.0), (4.0, 4.15, -3.0, 3.0), (11.85, 12.0, -3.0, 3.0)): m.box(P('yellow'), a[0], a[1], FLOOR, FLOOR+0.01, a[2], a[3])
    m.write(os.path.join(out, 'rigit_depot.mesh')); odef(os.path.join(out, 'rigit_depot.odef'), 'rigit_depot.mesh', C)

    m = Mesh(); C = []
    solid('asphalt', -4.0, 37.0, -0.4, FLOOR, -5.0, 5.0)
    solid('red', -18.0, -4.0, -0.4, 5.0, -7.0, 7.0)
    for i in range(7): w = 7.4-i*1.05; m.box(P('dark'), -18.4, -3.5, 5.0+i*0.45, 5.45+i*0.45, -w, w)
    m.box(P('white'), -4.0, -3.95, 0, 3.6, -2.0, 2.0); m.box(P('red'), -3.95, -3.92, 0.2, 3.4, -1.8, -0.1); m.box(P('red'), -3.95, -3.92, 0.2, 3.4, 0.1, 1.8)
    solid('steel', -14.0, -9.0, -0.4, 11.0, 9.0, 14.0); m.box(P('dark'), -13.5, -9.5, 11.0, 12.0, 9.5, 13.5)      # grain bin
    for a in ((4.0, 12.0, -3.0, -2.85), (4.0, 12.0, 2.85, 3.0), (4.0, 4.15, -3.0, 3.0), (11.85, 12.0, -3.0, 3.0)): m.box(P('yellow'), a[0], a[1], FLOOR, FLOOR+0.01, a[2], a[3])
    m.write(os.path.join(out, 'rigit_farm.mesh')); odef(os.path.join(out, 'rigit_farm.odef'), 'rigit_farm.mesh', C)

    # ------------------------------------------------------------ small props the scripts place
    m = Mesh(); m.box('rigit_marker', -0.35, 0.35, 0, 60, -0.35, 0.35)
    for a in ((-1.6, 1.6, -1.6, -1.45), (-1.6, 1.6, 1.45, 1.6), (-1.6, -1.45, -1.6, 1.6), (1.45, 1.6, -1.6, 1.6)): m.box('rigit_marker', a[0], a[1], 0.05, 0.12, a[2], a[3])
    m.write(os.path.join(out, 'rigit_marker.mesh'))
    m = Mesh(); m.box('rigit_marker_way', -0.35, 0.35, 0, 60, -0.35, 0.35)
    for a in ((-1.6, 1.6, -1.6, -1.45), (-1.6, 1.6, 1.45, 1.6), (-1.6, -1.45, -1.6, 1.6), (1.45, 1.6, -1.6, 1.6)): m.box('rigit_marker_way', a[0], a[1], 0.05, 0.12, a[2], a[3])
    m.write(os.path.join(out, 'rigit_marker_way.mesh'))
    m = Mesh(); m.box(P('steel'), -0.01, 0.01, -0.16, 0, -0.01, 0.01); m.box(P('steel'), -0.01, 0.01, -0.13, -0.02, 0.03, 0.05); m.box(P('yellow'), -0.02, 0.02, -0.24, -0.14, -0.04, 0.03); m.write(os.path.join(out, 'rigit_keys.mesh'))
    m = Mesh()                                                     # 2.4 m of hoist chain, stands on what it carries
    for i in range(24): y = i*0.1; w, d = (0.022, 0.008) if i % 2 else (0.008, 0.022); m.box(P('steel'), -w, w, y, y+0.115, -d, d)
    m.box(P('dark'), -0.05, 0.05, 0, 0.10, -0.02, 0.02); m.write(os.path.join(out, 'rigit_chain.mesh'))
    m = Mesh()                                                     # waiting passenger
    for z in (-0.11, 0.11): m.box(P('dark'), -0.09, 0.09, 0, 0.82, z-0.08, z+0.08); m.box(P('dark'), -0.09, 0.20, 0, 0.08, z-0.08, z+0.08)
    m.box(P('green'), -0.13, 0.13, 0.80, 1.42, -0.22, 0.22)
    for z in (-0.28, 0.28): m.box(P('green'), -0.07, 0.07, 0.86, 1.40, z-0.06, z+0.06); m.box(P('skin'), -0.05, 0.05, 0.76, 0.87, z-0.05, z+0.05)
    m.box(P('skin'), -0.10, 0.11, 1.44, 1.72, -0.10, 0.10); m.box(P('wood'), -0.12, 0.10, 1.66, 1.78, -0.12, 0.12); m.box(P('red'), -0.30, 0.10, 0, 0.42, 0.45, 0.65); m.write(os.path.join(out, 'rigit_npc.mesh'))

if __name__ == '__main__':
    import sys; build(sys.argv[1])
