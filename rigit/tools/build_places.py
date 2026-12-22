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
            if mat.startswith(('rigit_gi_', 'rigit_hi_')) and max(w, h) > 1.2 and min(w, h) > 0.3:      # indoor walls in small squares, so the flashlight has something to shine on
                a, b = max(1, round(w/0.8)), max(1, round(h/0.8))
                for j in range(b+1):
                    for i in range(a+1): vs.append((tuple(q[0][c]+(q[1][c]-q[0][c])*i/a+(q[3][c]-q[0][c])*j/b for c in range(3)), n, (u*i/a, v*(1-j/b))))
                for j in range(b):
                    for i in range(a): o = k+j*(a+1)+i; fs += [(o, o+1, o+a+2), (o, o+a+2, o+a+1)]
                continue
            for p, t in zip(q, ((0, v), (u, v), (u, 0), (0, 0))): vs.append((p, n, t))
            fs += [(k, k+1, k+2), (k, k+2, k+3)]
    def quad(s, mat, *q):
        """Any flat four-cornered (or three-cornered) face, corners counterclockwise seen from outside"""
        a, b, c = q[:3]; u = [b[i]-a[i] for i in range(3)]; v = [c[i]-a[i] for i in range(3)]; n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); l = sum(k*k for k in n)**.5; n = tuple(k/l for k in n)
        vs, fs = s.sub.setdefault(mat, ([], [])); k = len(vs); vs += [(t, n, (0, 0)) for t in q]; fs += [(k, k+i, k+i+1) for i in range(1, len(q)-1)]
    def write(s, path):
        x = ['<mesh><submeshes>']
        for mat, (vs, fs) in s.sub.items():
            x.append(f'<submesh material="{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">')
            x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
            x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
            x += ['<vertex><position x="%.3f" y="%.3f" z="%.3f"/><normal x="%.3f" y="%.3f" z="%.3f"/><texcoord u="%.3f" v="%.3f"/></vertex>' % (*p, *n, *t) for p, n, t in vs]
            x.append('</vertexbuffer></geometry></submesh>')
        x.append('</submeshes></mesh>'); open(path+'.xml', 'w').write(''.join(x))
        subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', path+'.xml', path], check=True); os.remove(path+'.xml')

def odef(path, mesh, boxes):
    L = [mesh, '1, 1, 1', 'standard']
    for b in boxes: L += ['beginbox', 'boxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f' % b, 'stdfriction concrete', 'endbox']
    open(path, 'w').write('\n'.join(L+['end'])+'\n')

COL = dict(wall=(.72,.73,.75), trim=(.20,.30,.42), roof=(.40,.42,.45), floor=(.50,.50,.49), wood=(.55,.37,.20), dark=(.17,.17,.19), yellow=(.95,.77,.10),
           red=(.80,.13,.10), steel=(.60,.62,.65), screen=(.20,.62,.72), asphalt=(.27,.27,.28), green=(.18,.48,.26), blue=(.15,.30,.62), white=(.9,.9,.88), skin=(.78,.58,.45), siding=(.78,.72,.58), shingle=(.33,.27,.25))
# inside the house: lit by its own switch
HOME = dict(cream=(.86,.79,.66), oak=(.50,.34,.20), carpet=(.42,.33,.30), tile=(.74,.77,.77), sofa=(.24,.36,.42), sheet=(.86,.85,.80), quilt=(.58,.22,.18), white=(.88,.88,.86), dark=(.16,.16,.18), steel=(.62,.64,.67),
            mirror=(.58,.68,.74), plant=(.20,.44,.20), rug=(.58,.32,.20), door=(.44,.29,.17), ceil=(.90,.88,.83), counter=(.34,.32,.31), book1=(.55,.16,.14), book2=(.18,.30,.48), book3=(.72,.60,.28))

def materials(out):
    M = []
    for n, c in COL.items():
        glow = f'\n      emissive {c[0]*.7:.2f} {c[1]*.7:.2f} {c[2]*.7:.2f}' if n == 'screen' else f'\n      emissive {c[0]*.10:.3f} {c[1]*.10:.3f} {c[2]*.10:.3f}'
        M.append(f'material rigit_pl_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]} {c[1]} {c[2]}\n      diffuse {c[0]} {c[1]} {c[2]}{glow}\n    }}\n  }}\n}}\n')
        # the same colours for the inside of the garage, which the sun doesn't reach and the scripts light up
        M.append(f'material rigit_gi_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]*.55:.3f} {c[1]*.55:.3f} {c[2]*.55:.3f}\n      diffuse {c[0]*.25:.3f} {c[1]*.25:.3f} {c[2]*.25:.3f}{glow}\n    }}\n  }}\n}}\n')
    for n, c in HOME.items(): M.append(f'material rigit_hi_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]*.60:.3f} {c[1]*.60:.3f} {c[2]*.60:.3f}\n      diffuse {c[0]*.25:.3f} {c[1]*.25:.3f} {c[2]*.25:.3f}\n      emissive {c[0]*.1:.3f} {c[1]*.1:.3f} {c[2]*.1:.3f}\n    }}\n  }}\n}}\n')
    M.append('material rigit_pl_pane\n{\n  technique\n  {\n    pass\n    {\n      ambient .55 .65 .72 .22\n      diffuse .55 .65 .72 .22\n      scene_blend alpha_blend\n      depth_write off\n      cull_hardware none\n    }\n  }\n}\n')
    for n in ('gi_lamp', 'yard_lamp', 'hi_lamp'): M.append(f'material rigit_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient .6 .6 .58\n      diffuse 1 1 .96\n      emissive .1 .1 .1\n    }}\n  }}\n}}\n')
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

def house(m, C, P):
    """The player's house, behind the garage. Same frame; its door is in the garage's back wall."""
    HI = lambda n: 'rigit_hi_'+n; X0, X1, Z0, Z1, H, T = -20.3, -9.3, -3.0, 8.0, 2.7, .22
    def sol(mat, *b): m.box(HI(mat), *b); C.append(b)
    def box(mat, *b): m.box(HI(mat), *b)
    def wall(along, t0, t1, a0, a1, opens, outer, skins, h=H, y0=0):
        """A wall with holes in it. along 'x' or 'z'; t = its two faces; opens = (from, to, sill, top); skins = [(t0, t1)] of inner paint"""
        def put(b0, b1, y0, y1, hit=True):
            if b1-b0 < 1e-3 or y1-y0 < 1e-3: return
            f = lambda t, mat: m.box(mat, *((b0, b1, y0, y1)+t if along == 'x' else t+(y0, y1, b0, b1)))
            f((t0, t1), outer); [f(q, HI('cream')) for q in skins]
            if hit: C.append((b0, b1, y0, y1, t0, t1) if along == 'x' else (t0, t1, y0, y1, b0, b1))
        a = a0
        for o0, o1, s0, s1 in sorted(opens): put(a, o0, y0, h); put(o0, o1, y0, s0); put(o0, o1, s1, h); a = o1
        put(a, a1, y0, h)
    def window(along, t0, t1, o):
        """Frame, cross and glass; you can see through but not climb"""
        f = lambda mat, b0, b1, y0, y1, q0=t0-.03, q1=t1+.03: m.box(mat, *((b0, b1, y0, y1, q0, q1) if along == 'x' else (q0, q1, y0, y1, b0, b1)))
        a, b, s0, s1 = o; w = .06; W = P('white'); f(W, a-w, a+.012, s0-w, s1+w); f(W, b-.012, b+w, s0-w, s1+w); f(W, a+.012, b-.012, s0-w, s0+.012); f(W, a+.012, b-.012, s1-.012, s1+w); c = (t0+t1)/2; f(W, (a+b)/2-.02, (a+b)/2+.02, s0, s1, c-.02, c+.02); f(W, a, b, (s0+s1)/2-.02, (s0+s1)/2+.02, c-.02, c+.02); f('rigit_pl_pane', a, b, s0, s1, c-.004, c+.004)
        C.append((a, b, s0, s1, t0, t1) if along == 'x' else (t0, t1, s0, s1, a, b))
    e = .012; S = P('siding')
    # shell
    C.append((X0-T, X1, -.4, FLOOR, Z0-T, Z1+T)); m.box(P('wall'), X0-T, X1, -.4, FLOOR-.004, Z0-T, Z1+T); m.box(P('wall'), X0-T-.02, X0-T, -.4, .30, Z0-T, Z1+T); m.box(P('wall'), X0-T, X1, -.4, .30, Z1+T, Z1+T+.02); m.box(P('wall'), X0-T, X1, -.4, .30, Z0-T-.02, Z0-T)
    n = [(-14.6, -13.2, .95, 2.05)]; k = [(-13.0, -11.5, 1.10, 2.05)]; b = [(4.1, 5.5, .95, 2.05)]
    wall('x', Z1, Z1+T, X0-T, X1, n+[(-12.45, -11.45, 0, 2.1)], S, [(Z1-e, Z1)]); wall('x', Z0-T, Z0, X0-T, X1, k, S, [(Z0, Z0+e)]); wall('z', X0-T, X0, Z0, Z1, b+[(-.6, .2, 1.4, 2.05)], S, [(X0, X0+e)])
    window('x', Z1, Z1+T, n[0]); window('x', Z0-T, Z0, k[0]); window('z', X0-T, X0, b[0]); window('z', X0-T, X0, (-.6, .2, 1.4, 2.05))
    for q in ((-3.0, 5.5, 0, H), (6.5, 8.0, 0, H), (5.5, 6.5, 2.15, H)): m.box(HI('cream'), X1-e, X1, q[2], q[3], q[0], q[1])
    m.box(P('white'), -12.52, -12.45, 0, 2.17, Z1-.03, Z1+T+.03); m.box(P('white'), -11.45, -11.38, 0, 2.17, Z1-.03, Z1+T+.03); m.box(P('white'), -12.45, -11.45, 2.1, 2.17, Z1-.03, Z1+T+.03)        # front door, shut
    m.box(P('blue'), -12.45, -11.45, 0, 2.1, Z1+.10, Z1+.15); m.box(HI('door'), -12.45, -11.45, 0, 2.1, Z1+.05, Z1+.10); C.append((-12.45, -11.45, 0, 2.1, Z1, Z1+T)); m.box(P('yellow'), -11.60, -11.54, 1.0, 1.06, Z1+.15, Z1+.21); m.box(HI('steel'), -11.60, -11.54, 1.0, 1.06, Z1, Z1+.05)
    m.box(P('wall'), -13.2, -10.7, -.4, .02, Z1+T, Z1+2.0); C.append((-13.2, -10.7, -.4, .02, Z1+T, Z1+2.0)); m.box(P('white'), -13.1, -10.8, 2.42, 2.50, Z1+T, Z1+1.7); [m.box(P('white'), x-.05, x+.05, 0, 2.42, Z1+1.55, Z1+1.65) for x in (-13.0, -10.9)]; m.box(P('shingle'), -13.2, -10.7, 2.50, 2.58, Z1+T, Z1+1.8)
    m.box(HI('ceil'), X0, X1, H, H+.05, Z0, Z1); C.append((X0, X1, H, H+.15, Z0, Z1))
    # roof
    zm, yr, ye, x0, x1, z0, z1 = (Z0+Z1)/2, H+2.05, H-.10, X0-T-.45, X1, Z0-T-.55, Z1+T+.55; R = P('shingle'); th = .14
    m.quad(R, (x0, ye, z1), (x1, ye, z1), (x1, yr, zm), (x0, yr, zm)); m.quad(R, (x1, ye, z0), (x0, ye, z0), (x0, yr, zm), (x1, yr, zm)); m.quad(P('white'), (x1, ye-th, z1), (x0, ye-th, z1), (x0, yr-th, zm), (x1, yr-th, zm)); m.quad(P('white'), (x0, ye-th, z0), (x1, ye-th, z0), (x1, yr-th, zm), (x0, yr-th, zm))
    m.quad(P('white'), (x0, ye-th, z1), (x1, ye-th, z1), (x1, ye, z1), (x0, ye, z1)); m.quad(P('white'), (x1, ye-th, z0), (x0, ye-th, z0), (x0, ye, z0), (x1, ye, z0)); m.quad(P('white'), (x0, yr-th, zm), (x0, ye-th, z1), (x0, ye, z1), (x0, yr, zm)); m.quad(P('white'), (x0, ye-th, z0), (x0, yr-th, zm), (x0, yr, zm), (x0, ye, z0))
    m.quad(S, (X0-T, H-.05, Z0-T), (X0-T, H-.05, Z1+T), (X0-T, yr-th-.02, zm)); m.box(P('red'), -16.2, -15.5, H+.6, yr+.75, zm+.9, zm+1.5)
    # floors
    m.box(HI('oak'), -15.0, X1, 0, FLOOR, Z0, Z1); m.box(HI('oak'), -17.4, -15.0, 0, FLOOR, Z0, 2.2); m.box(HI('carpet'), X0, -15.0, 0, FLOOR, 2.2, Z1); m.box(HI('tile'), X0, -17.4, 0, FLOOR, Z0, 2.2); m.box(HI('oak'), X1, X1+.3, 0, FLOOR+.002, 5.5, 6.5)
    # inner walls
    c = HI('cream'); wall('z', -15.06, -14.94, 2.2, Z1, [(2.75, 3.70, 0, 2.1)], c, []); wall('x', 2.14, 2.26, X0, -14.94, [], c, []); wall('z', -17.46, -17.34, Z0, 2.14, [(.75, 1.60, 0, 2.1)], c, [])
    for x, a, b_ in ((-15.0, 2.75, 3.70), (-17.4, .75, 1.60), (X1+.15, 5.5, 6.5)):
        w = .09 if x < -10 else .17; box('white', x-w, x+w, 0, 2.16, a-.05, a+.012); box('white', x-w, x+w, 0, 2.16, b_-.012, b_+.05); box('white', x-w, x+w, 2.088 if x < -10 else 2.138, 2.18, a+.012, b_-.012)
    box('door', -15.95, -15.06, .02, 2.08, 3.72, 3.76); box('door', -18.25, -17.46, .02, 2.08, 1.62, 1.66); box('door', -10.30, -9.34, .02, 2.12, 6.53, 6.57)   # doors stand open
    # living room
    box('rug', -13.7, -10.9, FLOOR, FLOOR+.012, 3.4, 6.4); sol('sofa', -14.88, -14.02, .02, .44, 3.95, 6.25); sol('sofa', -14.90, -14.62, .44, .88, 3.95, 6.25); sol('sofa', -14.88, -14.02, .44, .62, 3.95, 4.17); sol('sofa', -14.88, -14.02, .44, .62, 6.03, 6.25); box('sheet', -14.60, -14.45, .46, .74, 4.25, 4.65)
    sol('oak', -13.0, -12.3, .36, .41, 4.4, 5.8); [sol('oak', x, x+.05, .02, .36, z, z+.05) for x in (-12.97, -12.38) for z in (4.45, 5.70)]; box('book2', -12.8, -12.55, .41, .44, 4.7, 5.0)
    sol('oak', -9.88, -9.36, .02, .50, 3.0, 4.9); box('dark', -9.62, -9.54, .56, 1.24, 3.25, 4.65); box('mirror', -9.628, -9.62, .59, 1.21, 3.28, 4.62); box('dark', -9.7, -9.45, .50, .56, 3.7, 4.2)
    sol('oak', -11.20, -9.95, .02, 2.0, 7.46, 7.985); [box('door', -11.17+i*.61, -10.59+i*.61, .10, 1.94, 7.44, 7.46) for i in (0, 1)]; [box('steel', x, x+.02, .95, 1.10, 7.42, 7.44) for x in (-10.64, -10.54)]                                   # the storage cabinet
    sol('white', -14.75, -14.35, .02, .40, 7.35, 7.75); [box('plant', -14.55+dx-.10, -14.55+dx+.10, y, y+.32, 7.55+dz-.10, 7.55+dz+.10) for dx, dz, y in ((0, 0, .75), (.13, .06, .55), (-.12, .08, .60), (.03, -.14, .50), (-.05, .05, 1.0))]; box('door', -14.57, -14.53, .4, .8, 7.53, 7.57)
    [box(('book1', 'book2', 'book3')[i % 3], -14.94, -14.76, 1.52, 1.72+.03*(i % 4), 4.3+i*.07, 4.36+i*.07) for i in range(18)]; box('oak', -14.94, -14.70, 1.48, 1.52, 4.2, 5.7)
    # kitchen
    sol('white', -14.6, -9.36, .02, .88, Z0+.012, Z0+.60); box('counter', -14.62, -9.34, .88, .92, Z0+.012, Z0+.63); [box('cream', x+.02, x+.56, .14, .84, Z0+.60, Z0+.612) for x in (-14.58, -14.0, -13.42, -11.4, -10.82, -10.24)]
    box('dark', -12.80, -12.20, .14, .84, Z0+.60, Z0+.615); box('dark', -12.78, -12.22, .92, .93, Z0+.08, Z0+.56); [box('steel', x-.07, x+.07, .93, .936, z-.07, z+.07) for x in (-12.64, -12.36) for z in (Z0+.2, Z0+.42)]
    box('steel', -11.95, -11.40, .905, .925, Z0+.14, Z0+.52); box('steel', -11.70, -11.66, .92, 1.14, Z0+.09, Z0+.13); box('steel', -11.70, -11.66, 1.10, 1.14, Z0+.09, Z0+.28)
    sol('white', -15.40, -14.70, .02, 1.78, Z0+.02, Z0+.70); box('steel', -15.33, -15.31, .75, 1.10, Z0+.70, Z0+.74); box('steel', -15.33, -15.31, 1.28, 1.55, Z0+.70, Z0+.74); box('dark', -15.40, -14.70, 1.18, 1.195, Z0+.695, Z0+.703)
    for x0_, x1_ in ((-14.6, -13.2), (-11.3, -9.36)): box('white', x0_, x1_, 1.45, 2.15, Z0+.012, Z0+.34); [box('cream', x0_+.03+i*(x1_-x0_)/2, x0_-.03+(i+1)*(x1_-x0_)/2, 1.49, 2.11, Z0+.34, Z0+.352) for i in (0, 1)]
    box('steel', -10.2, -9.9, .92, 1.14, Z0+.15, Z0+.38); box('dark', -10.17, -9.93, .95, 1.08, Z0+.38, Z0+.385)
    sol('oak', -13.1, -11.5, .70, .75, -.35, .65); [sol('oak', x, x+.06, .02, .70, z, z+.06) for x in (-13.05, -11.61) for z in (-.30, .54)]
    for x, z, back in ((-12.75, -.95, -1), (-12.05, -.95, -1), (-12.4, .80, 1)): sol('door', x, x+.42, .42, .46, z, z+.42); [box('door', x+a, x+a+.04, .02, .42, z+b_, z+b_+.04) for a in (0, .38) for b_ in (0, .38)]; box('door', x, x+.42, .46, .95, z if back < 0 else z+.38, z+.04 if back < 0 else z+.42)
    # bedroom
    sol('oak', -20.25, -18.10, .02, .30, 5.70, 7.35); sol('sheet', -20.22, -18.13, .30, .52, 5.73, 7.32); box('quilt', -19.55, -18.11, .50, .545, 5.71, 7.34); box('quilt', -18.13, -18.10, .28, .54, 5.71, 7.34); sol('oak', -20.28, -20.20, .02, 1.05, 5.65, 7.40); [box('white', -20.15, -19.78, .52, .62, z, z+.62) for z in (5.82, 6.62)]
    sol('oak', -20.25, -19.80, .02, .50, 7.45, 7.95); box('white', -20.10, -19.95, .50, .56, 7.62, 7.77); box('sheet', -20.14, -19.91, .66, .90, 7.58, 7.81); box('steel', -20.03, -20.02, .56, .66, 7.69, 7.70)
    sol('oak', -19.90, -17.90, .02, 2.12, 2.27, 2.88); [box('door', -19.86+i*.655, -19.24+i*.655, .10, 2.06, 2.88, 2.90) for i in range(3)]; [box('steel', x, x+.02, 1.0, 1.18, 2.90, 2.92) for x in (-19.30, -18.62, -17.98)]      # the wardrobe
    box('white', -17.32, -16.38, .25, 2.05, 2.26, 2.285); box('mirror', -17.27, -16.43, .30, 2.00, 2.285, 2.29); sol('oak', -16.9, -15.5, .02, .82, 7.50, 7.98); [box('door', -16.87+i*.69, -16.22+i*.69, .08+j*.25, .29+j*.25, 7.485, 7.50) for i in (0, 1) for j in (0, 1, 2)]
    # bathroom
    sol('white', -20.25, -19.55, .02, .40, -1.15, -.75); sol('white', -20.28, -20.08, .40, .80, -1.18, -.72); sol('white', -20.28, -18.58, .02, .55, -2.98, -2.15); box('mirror', -20.20, -18.66, .52, .56, -2.90, -2.23); sol('white', -20.28, -19.80, .72, .84, .95, 1.55); sol('white', -20.20, -20.0, .02, .72, 1.15, 1.35); box('mirror', -20.285, -20.28, 1.15, 1.85, .95, 1.55); box('steel', -20.22, -20.12, .84, .96, 1.23, 1.27)
    box('rug', -19.5, -18.5, FLOOR, FLOOR+.012, -2.0, -1.4)
    # lamps and the switch beside the garage door
    for x, z in ((-12.2, 5.0), (-12.4, .1), (-17.7, 5.0), (-18.8, -.4)): box('white', x-.24, x+.24, H-.05, H, z-.24, z+.24); m.box('rigit_hi_lamp', x-.21, x+.21, H-.09, H-.05, z-.21, z+.21)
    box('steel', X1-.035, X1-e, 1.15, 1.32, 6.66, 6.78); box('white', X1-.055, X1-.03, 1.20, 1.27, 6.70, 6.74)

def build(out):
    materials(out)
    P = lambda n: 'rigit_pl_'+n
    # ------------------------------------------------------------ garage
    m = Mesh(); C = []; P = lambda n: 'rigit_pl_'+n; IN = lambda n: 'rigit_gi_'+n
    def solid(mat, *b): m.box(P(mat), *b); C.append(b)
    X0, X1, Z, H, T, DZ, DH = -9.0, 9.0, 8.0, 5.0, 0.3, 3.0, 4.2
    def solid_in(mat, *b): m.box(IN(mat), *b); C.append(b)
    HD0, HD1, HDH = 5.5, 6.5, 2.15                                  # the door to the house
    solid_in('floor', X0, X1, -0.4, FLOOR, -Z, Z); e = 0.012
    for b in ((X0, X0+e, 0, H, -Z, HD0), (X0, X0+e, 0, H, HD1, Z), (X0, X0+e, HDH, H, HD0, HD1), (X0, X1, 0, H, -Z, -Z+e), (X0, X1, 0, H, Z-e, Z), (X1-e, X1, 0, H, -Z, -DZ), (X1-e, X1, 0, H, DZ, Z), (X1-e, X1, DH, H, -DZ, DZ)): m.box(IN('wall'), *b)
    m.box(IN('roof'), X0, X1, H-e, H, -Z, Z)
    solid('asphalt', X1, 37.0, -0.4, FLOOR, -5.0, 5.0)              # apron and driveway to the road
    solid('asphalt', X1, 24.0, -0.4, FLOOR, -9.0, -5.0); solid('asphalt', X1, 24.0, -0.4, FLOOR, 5.0, 9.0)
    solid('wall', X0-T, X0, 0, H, -Z-T, HD0); solid('wall', X0-T, X0, 0, H, HD1, Z+T); solid('wall', X0-T, X0, HDH, H, HD0, HD1); house(m, C, P)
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
