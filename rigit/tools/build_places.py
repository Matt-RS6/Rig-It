"""Buildings the player works in: the home garage and the town depots.

build(outdir) writes rigit_garage.* and rigit_depot.* (mesh, odef) and rigit_places.material + textures.
Local frame of both: +x points out of the door towards the road, y up, floor at y = 0.02.
Garage: the lift stands at the origin. GARAGE / DEPOT hold the interaction points; the site exporter
turns them into world positions for the scripts.
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont

GARAGE = dict(control=(0.65, 2.05), shop=(4.0, -5.3), board=(4.0, 5.4), keys=(-7.7, 4.0), paint=(-3.6, -5.3),
              wash=(13.0, 6.3), bench=(-7.4, -1.5), start=(-5.6, 2.6), truck=(-0.36, -0.95), outside=(16.0, 0.0), wheel=(-4.2, 4.0), can=(-7.0, -4.6), parts=(-3.0, 5.0), air=(-1.0, -5.5))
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
            if mat.startswith(('rigit_gi_', 'rigit_hi_', 'rigit_hx_old')) and max(w, h) > 1.2 and min(w, h) > 0.3:      # indoor walls in small squares, so the flashlight has something to shine on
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
    def drum(s, mat, x0, x1, y, z, r, n=12, up=False):
        """A tank lying along x (or standing: x0..x1 is its height, y and z where it stands)"""
        import math
        c = [(r*math.cos(a*2*math.pi/n), r*math.sin(a*2*math.pi/n)) for a in range(n)]; P = (lambda h, q: (y+q[0], h, z-q[1])) if up else (lambda h, q: (h, y+q[0], z+q[1])); e = min(r*.35, (x1-x0)*.2); ring = [(x0, .55), (x0+e, 1.), (x1-e, 1.), (x1, .55)]
        for (h0, k0), (h1, k1) in zip(ring, ring[1:]):
            for i in range(n): a, b = c[i], c[(i+1) % n]; s.quad(mat, P(h0, (a[0]*k0, a[1]*k0)), P(h0, (b[0]*k0, b[1]*k0)), P(h1, (b[0]*k1, b[1]*k1)), P(h1, (a[0]*k1, a[1]*k1)))
        for h, o in ((x0, -1), (x1, 1)): q = [P(h, (a[0]*.55, a[1]*.55)) for a in c]; s.quad(mat, *(q if o > 0 else q[::-1]))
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
# inside the houses (build_homes.py): lit by their own switches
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
    S = dict(garage=(['REDFIELD GARAGE'], (28,46,70), (240,236,220)), shop=(['AUTO REPAIR'], (28,46,70), (240,236,220)), depot=(['FREIGHT DEPOT'], (122,34,28), (245,240,225)),
             jobs=(['JOB BOARD'], (120,84,48), (250,244,226)), parts=(['PARTS & SUPPLIES'], (30,80,48), (245,240,225)), paint=(['PAINT'], (50,50,56), (250,200,60)))
    for n, (t, bg, fg) in S.items():
        sign(os.path.join(out, f'rigit_sign_{n}.png'), t, bg, fg)
        M.append(f'material rigit_sign_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient 1 1 1\n      diffuse 1 1 1\n      emissive 0.15 0.15 0.15\n      texture_unit\n      {{\n        texture rigit_sign_{n}.png\n      }}\n    }}\n  }}\n}}\n')
    P = 'pass%s\n    {\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive %s\n      scene_blend dest_colour one\n      depth_write off\n      depth_bias 6 3\n      cull_hardware none\n      fog_override true none\n      texture_unit\n      {\n        texture %s\n        tex_address_mode clamp\n      }\n    }\n'
    for n, tex, em in (('beam', 'rigit_beam.png', 'vertexcolour'), ('spot', 'rigit_spot.png', 'vertexcolour'), ('lamp_pool', 'rigit_lamp_spot.png', '0 0 0'), ('gas_pool', 'rigit_spot.png', '0 0 0')):               # street lamps are sodium: orange. Under a gas station's roof it is white
        M.append(f'material rigit_{n}\n{{\n  receive_shadows off\n  technique\n  {{\n' + (('    '+P % ('', em, tex.replace('.png', '_low.png'))).replace('dest_colour one', 'add') if em[0] == 'v' else '') + ''.join('    '+P % ('' if em[0] == 'v' else ' glow%d' % i, em, tex) for i in range(3)) + ('    '+(P % (' glow3', em, 'rigit_lampglow.png' if n == 'lamp_pool' else 'rigit_gasglow.png')).replace('dest_colour one', 'add') if n[-5:] == '_pool' else '') + '  }\n}\n')
    M.append('material rigit_lamp_halo\n{\n  receive_shadows off\n  technique\n  {\n    '+(P % (' glow0', '0 0 0', 'rigit_lamp_halo.png')).replace('dest_colour one', 'add').replace('      depth_bias 6 3\n', '')+'  }\n}\n')           # the shine around the lamp itself, see world/halos.py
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
    save = lambda n, *c: Image.fromarray((np.clip(np.dstack(c), 0, 1)*255).astype('uint8')).save(os.path.join(out, n+'.png')); save('rigit_lamp_spot', b, b*.60, b*.17)
    b = np.clip(1-r, 0, 1)**1.6; save('rigit_gasglow', b*.40, b*.30, b*.17); save('rigit_lampglow', b*.46, b*.225, b*.045)
    q = np.clip(1-r, 0, 1); w = np.exp(-(r/.085)**2); g = .50*q**2.6+.55*np.exp(-(r/.20)**2)*q; save('rigit_lamp_halo', w+g, w*.86+g*.50, w*.52+g*.10)

def compressor(m, C, IN, x, z):
    """1.5 m long, 0.6 deep, its back against a wall at z"""
    m.drum(IN('red'), x, x+1.45, .50, z+.30, .25); [m.box(IN('dark'), a, a+.06, .02, .32, z+.10, z+.50) for a in (x+.18, x+1.20)]; m.box(IN('dark'), x+.10, x+1.30, .75, .79, z+.08, z+.52); m.box(IN('blue'), x+.12, x+.60, .79, 1.06, z+.14, z+.46); m.box(IN('steel'), x+.72, x+1.22, .79, 1.18, z+.12, z+.48); [m.box(IN('dark'), x+.76+i*.09, x+.80+i*.09, 1.18, 1.26, z+.16, z+.44) for i in range(5)]; m.box(IN('yellow'), x+.60, x+.72, .82, 1.10, z+.10, z+.50)
    m.box(IN('white'), x+1.27, x+1.38, .80, .91, z+.40, z+.44); C.append((x, x+1.45, 0, 1.2, z, z+.6))
    n = 14; import math                                              # the hose, wound up on the wall
    for r in (.17, .20): [m.quad(IN('dark'), *[(x+1.85+q*math.cos(b), 1.45+q*math.sin(b), z+.02) for q, b in ((r-.014, a), (r+.014, a), (r+.014, a+2*math.pi/n), (r-.014, a+2*math.pi/n))]) for a in [i*2*math.pi/n for i in range(n)]]
    m.box(IN('steel'), x+1.80, x+1.90, 1.60, 1.64, z-.05, z+.10)

def corner(m, C, IN):
    """Where the player lives to begin with: a narrow bed and a tired wardrobe in the back corner of the garage, and a steel cabinet by the door"""
    def sol(mat, *b): m.box(IN(mat), *b); C.append(b)
    def box(mat, *b): m.box(IN(mat), *b)
    sol('wood', -8.97, -8.02, .20, .30, 4.52, 6.62); [box('dark', x, x+.05, .02, .20, z, z+.05) for x in (-8.95, -8.09) for z in (4.55, 6.54)]; sol('white', -8.95, -8.04, .30, .46, 4.54, 6.60); box('blue', -8.97, -8.02, .44, .49, 4.52, 6.02); box('blue', -8.03, -8.01, .27, .48, 4.52, 6.02); box('white', -8.80, -8.20, .46, .56, 6.10, 6.55); sol('dark', -8.98, -8.00, .20, .85, 6.62, 6.67)
    box('trim', -8.90, -8.10, .49, .53, 4.60, 5.10)                                                                                            # a folded blanket at the foot
    sol('wood', -7.92, -6.72, .02, 1.95, 6.10, 6.67); box('dark', -7.33, -7.31, .10, 1.88, 6.085, 6.10); [box('siding', x, x+.54, .10, 1.88, 6.08, 6.10) for x in (-7.88, -7.30)]; [box('steel', x, x+.02, .95, 1.10, 6.06, 6.08) for x in (-7.40, -7.26)]; box('wood', -7.95, -6.69, 1.95, 1.99, 6.05, 6.67); box('red', -7.80, -7.30, 1.99, 2.22, 6.20, 6.55)
    sol('steel', 8.36, 8.985, .02, 1.95, 4.95, 6.25); [box('trim', 8.345, 8.36, .10, 1.88, z, z+.60) for z in (4.98, 5.62)]; [box('steel', 8.32, 8.345, .95, 1.12, z, z+.02) for z in (5.53, 5.65)]                  # storage

def garage(out, name, sgn, neat=False):
    """the big garage with the lift at the origin. The first one has seen better days, the ones in other towns are neat"""
    m = Mesh(); C = []; P = lambda n: 'rigit_pl_'+n; IN = (lambda n: 'rigit_gi_'+{'oldwall': 'wall', 'oldfloor': 'floor', 'oldroof': 'white'}.get(n, n)) if neat else lambda n: 'rigit_gi_'+n
    def solid(mat, *b): m.box(P(mat), *b); C.append(b)
    X0, X1, Z, H, T, DZ, DH = -9.0, 9.0, 6.7, 4.75, 0.3, 3.0, 4.15
    def solid_in(mat, *b): m.box(IN(mat), *b); C.append(b)
    HD0, HD1, HDH = -6.6, -5.65, 2.15                               # boarded up, until there is a warehouse behind it (build_homes.py)
    m.box(IN('oldfloor'), X0, X1, -0.4, FLOOR, -Z, Z, tile=6.); C.append((X0, X1, -0.4, FLOOR, -Z, Z)); e = 0.012
    for b in ((X0, X0+e, 0, H, -Z, HD0), (X0, X0+e, 0, H, HD1, Z), (X0, X0+e, HDH, H, HD0, HD1), (X0, X1, 0, H, -Z, -Z+e), (X0, X1, 0, H, Z-e, Z), (X1-e, X1, 0, H, -Z, -DZ), (X1-e, X1, 0, H, DZ, Z), (X1-e, X1, DH, H, -DZ, DZ)): m.box(IN('oldwall'), *b, tile=4.)
    m.box(IN('oldroof'), X0, X1, H-e, H, -Z, Z, tile=5.)
    for x in (-7.2, -3.6, 0., 3.6, 7.2): m.box(IN('wood'), x-.06, x+.06, H-.24, H-e, -Z, Z)
    if neat: solid('asphalt', X1, 17.0, -1.3, FLOOR, -9.0, 9.0); solid('wall', X0-T, X1, -1.3, -.4, -Z-T, Z+T)      # on other ground: a foundation, and world/shops.py lays the way to the road
    else:
        solid('asphalt', X1, 37.0, -0.4, FLOOR, -5.0, 5.0)          # apron and driveway to the road
        solid('asphalt', X1, 24.0, -0.4, FLOOR, -9.0, -5.0); solid('asphalt', X1, 24.0, -0.4, FLOOR, 5.0, 9.0)
    OW, OR = ('rigit_hx_corr', 'rigit_hx_corr_d') if neat else ('rigit_hx_oldwall', 'rigit_hx_oldroof')
    for b in ((X0-T, X0, 0, H, -Z-T, HD0), (X0-T, X0, 0, H, HD1, Z+T), (X0-T, X0, HDH, H, HD0, HD1), (X0, X1, 0, H, -Z-T, -Z), (X0, X1, 0, H, Z, Z+T), (X1, X1+T, 0, H, -Z-T, -DZ), (X1, X1+T, 0, H, DZ, Z+T)): m.box(OW, *b, tile=4.); C.append(b)
    m.box(OW, X1, X1+T, DH, H, -DZ, DZ, tile=4.); corner(m, C, IN)
    m.box(OR, X0-0.5, X1+0.8, H, H+0.16, -Z-0.5, Z+0.5, tile=5.); m.box(P('wood'), X1+0.62, X1+0.80, H-.12, H, -Z-0.5, Z+0.5)
    if not neat:
        m.box(P('blue'), -5.2, -1.4, H+.16, H+.20, -6.9, -2.6); [m.box(P('dark'), x, x+.22, H+.20, H+.36, z, z+.22) for x, z in ((-5.1, -6.8), (-1.7, -6.6), (-5.0, -2.95), (-1.8, -3.0), (-3.3, -4.6))]              # a tarp where it leaks, bricks on top
    if not neat:
        m.box(P('white'), 5.9, 7.5, 1.35, 2.45, Z+T, Z+T+.04); m.box(P('dark'), 6.0, 7.4, 1.45, 2.35, Z+T+.03, Z+T+.05); [m.quad(P('wood'), (5.8, y, Z+T+.07), (7.6, y+d, Z+T+.07), (7.6, y+d+.22, Z+T+.07), (5.8, y+.22, Z+T+.07)) for y, d in ((1.42, .14), (1.92, -.10), (2.20, .05))]      # the side window went long ago
    m.box(P('dark'), 9.45, 10.05, 0.02, .88, -6.2, -5.6); m.box(P('red'), 9.42, 10.08, .28, .32, -6.23, -5.57); C.append((9.45, 10.05, 0.02, .88, -6.2, -5.6))                    # a barrel, some planks
    if not neat:
        for i, (dx, w) in enumerate(((0, .28), (.05, .24), (.16, .20))): m.quad(P('wood'), (9.55+dx, .02, 4.2+i*.5), (9.55+dx, .02, 4.2+i*.5+w), (9.32, 2.3-.2*i, 4.2+i*.5+w), (9.32, 2.3-.2*i, 4.2+i*.5))
    m.box(P('trim'), X1+T, X1+T+0.05, 0, 0.5, -Z-T, -DZ); m.box(P('trim'), X1+T, X1+T+0.05, 0, 0.5, DZ, Z+T)
    m.box('rigit_sign_'+sgn, X1+T, X1+T+0.08, DH+0.05, DH+0.75, -2.8, 2.8)
    # workbench, vice, drawers
    solid_in('wood', X0, X0+0.85, 0.86, 0.94, -5.5, 2.0); solid_in('dark', X0, X0+0.75, 0, 0.86, -5.4, 1.9)
    for b in ((.42, .70, .94, .99, .88, 1.16), (.48, .64, .99, 1.10, .94, 1.10), (.36, .56, 1.08, 1.20, .93, 1.11), (.62, .74, 1.08, 1.20, .93, 1.11), (.56, .62, 1.11, 1.15, 1.00, 1.04), (.74, .90, 1.12, 1.15, 1.005, 1.035), (.89, .92, 1.03, 1.24, 1.00, 1.04)): m.box(IN('steel'), X0+b[0], X0+b[1], *b[2:])      # the vise
    for i, c in enumerate(('red', 'steel', 'blue', 'steel', 'yellow')): m.box(IN(c), X0+0.02, X0+0.06, 1.5, 1.5+0.12*(1+i % 3), -4.6+i*0.9, -4.5+i*0.9)  # tools on the wall
    solid_in('red', X0, X0+0.58, .10, 1.10, 2.4, 3.5)                      # tool chest: six drawers, a lid, wheels
    for i, h_ in enumerate((.10, .27, .44, .61, .76, .91)): t_ = (.16, .16, .16, .14, .14, .14)[i]; m.box(IN('red'), X0+.58, X0+.60, h_+.01, h_+t_, 2.44, 3.46); m.box(IN('steel'), X0+.60, X0+.625, h_+t_-.045, h_+t_-.015, 2.56, 3.34)
    m.box(IN('dark'), X0+.01, X0+.60, 1.10, 1.13, 2.38, 3.52); [m.box(IN('dark'), X0+a, X0+a+.08, .02, .10, z, z+.08) for a in (.05, .46) for z in (2.45, 3.37)]
    m.box(IN('wood'), X0+0.01, X0+0.05, 1.35, 1.75, 3.6, 4.4)         # key hooks
    for z in (3.75, 4.0, 4.25): m.box(IN('steel'), X0+0.05, X0+0.10, 1.55, 1.58, z-0.01, z+0.01)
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
    # the shop's air compressor: a tank on feet, motor and pump on top, the hose on a hook beside it
    compressor(m, C, IN, -1.75, -Z+.08)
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
    for x, a, b in ((-5, -4, 4), (0, -4, 4), (5, -4, 1.2)): m.box('rigit_gi_lamp', x-0.1, x+0.1, H-0.36, H-0.28, a, b); m.box(IN('steel'), x-0.13, x+0.13, H-0.28, H-0.24, a-.1, b+.1)
    m.box(P('dark'), X1+T, X1+T+0.55, H+0.02, H+0.10, -0.35, 0.35); m.box('rigit_yard_lamp', X1+T+0.15, X1+T+0.52, H-0.06, H+0.02, -0.30, 0.30)
    m.box(IN('steel'), X1-0.035, X1-e, 1.15, 1.40, 3.50, 3.86)
    for z in (3.59, 3.77): m.box(IN('white'), X1-0.055, X1-0.03, 1.24, 1.31, z-0.025, z+0.025)
    m.write(os.path.join(out, name+'.mesh')); odef(os.path.join(out, name+'.odef'), name+'.mesh', C)

def garage_shut(out):
    """what closes one that isn't yours: the door down, and a sign with the price out front"""
    m = Mesh(); C = [(9.0, 9.3, 0, 4.15, -3.0, 3.0)]; P = lambda n: 'rigit_pl_'+n; n = 9
    for i in range(n): y0, y1 = 4.15*i/n, 4.15*(i+1)/n; m.box(P('white'), 9.06, 9.20, y0+.015, y1-.015, -3.0, 3.0); m.box(P('dark'), 9.08, 9.18, y1-.015, y1+.015, -3.0, 3.0)
    m.box(P('dark'), 9.20, 9.24, .55, .62, -.25, .25)
    x, z = 12.4, -4.3; m.box(P('white'), x-.05, x+.05, 0, 1.75, z-.05, z+.05); m.box(P('white'), x-.02, x+.05, .90, 1.65, z-1.0, z+1.0); m.box('rigit_sign_sale', x+.05, x+.08, .95, 1.60, z-.95, z+.95); m.box('rigit_sign_sale', x-.06, x-.02, .95, 1.60, z-.95, z+.95); C.append((x-.06, x+.06, 0, 1.75, z-1.0, z+1.0))
    m.write(os.path.join(out, 'rigit_garage_shut.mesh')); odef(os.path.join(out, 'rigit_garage_shut.odef'), 'rigit_garage_shut.mesh', C)

def build(out):
    materials(out)
    P = lambda n: 'rigit_pl_'+n
    garage(out, 'rigit_garage', 'garage'); garage(out, 'rigit_garage2', 'shop', True); garage_shut(out)

    # ------------------------------------------------------------ depot
    m = Mesh(); C = []; P = lambda n: 'rigit_pl_'+n
    def solid(mat, *b): m.box(P(mat), *b); C.append(b)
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
