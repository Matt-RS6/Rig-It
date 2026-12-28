"""What a truck wears beside paint and decals (scripts/rigit_custom.as): roof lights, the switches for them, the tubes under the
frame, and the pictures and materials for tinted glass, rims and the light on the ground. All of it is made here, from nothing.
    python3 rigit/tools/build_custom.py        (OgreXMLConverter on the path)
Writes rigit/items/rigit_custom*. Coordinates as in the truck file: x to the back, y up, z to the left; the roof lights stand on y = 0."""
import os, math, subprocess
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); IT = os.path.join(HERE, '..', 'items'); PK = os.path.join(HERE, '..', 'content', 'pickup')
P = 'rigit_custom'

# ---------------------------------------------------------------- shapes
class Mesh:
    def __init__(s): s.sub = {}
    def face(s, mat, pts, n=None):
        """one flat face, corners against the clock as seen from outside"""
        if n is None:
            a = [pts[1][i]-pts[0][i] for i in range(3)]; b = [pts[2][i]-pts[0][i] for i in range(3)]; n = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]); l = math.sqrt(sum(q*q for q in n)); n = tuple(q/l for q in n)
        vs, fs = s.sub.setdefault(mat, ([], [])); k = len(vs); vs += [(p, n) for p in pts]; fs += [(k, k+i, k+i+1) for i in range(1, len(pts)-1)]
    def box(s, mat, lo, hi):
        (a, b, c), (d, e, f) = lo, hi
        for q in (((a,b,c),(a,b,f),(a,e,f),(a,e,c)), ((d,b,f),(d,b,c),(d,e,c),(d,e,f)), ((a,e,c),(a,e,f),(d,e,f),(d,e,c)), ((a,b,f),(a,b,c),(d,b,c),(d,b,f)), ((a,b,f),(d,b,f),(d,e,f),(a,e,f)), ((d,b,c),(a,b,c),(a,e,c),(d,e,c))): s.face(mat, q)
    def tube(s, mat, p, q, r, n=10, caps=True, r2=None, cap=None):
        """round, from p to q; r2: the other end's radius; cap: another material for the end at p"""
        r2 = r if r2 is None else r2; d = [q[i]-p[i] for i in range(3)]; l = math.sqrt(sum(a*a for a in d)); d = [a/l for a in d]; u = (0,1,0) if abs(d[1]) < .9 else (1,0,0)
        a = (d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0]); m = math.sqrt(sum(x*x for x in a)); a = [x/m for x in a]; b = (d[1]*a[2]-d[2]*a[1], d[2]*a[0]-d[0]*a[2], d[0]*a[1]-d[1]*a[0])
        def ring(o, r): return [tuple(o[i]+(a[i]*math.cos(t)+b[i]*math.sin(t))*r for i in range(3)) for t in (2*math.pi*(k+.5)/n for k in range(n))]
        A, B = ring(p, r), ring(q, r2)
        vs, fs = s.sub.setdefault(mat, ([], []))
        for k in range(n):
            j = (k+1) % n; na, nb = (tuple(a[i]*math.cos(t)+b[i]*math.sin(t) for i in range(3)) for t in (2*math.pi*(k+.5)/n, 2*math.pi*(k+1.5)/n)); o = len(vs)
            vs += [(A[k], na), (A[j], nb), (B[j], nb), (B[k], na)]; fs += [(o, o+1, o+2), (o, o+2, o+3)]
        if caps: s.face(cap or mat, A[::-1], tuple(-x for x in d)); s.face(mat, B, tuple(d))
    def write(s, name):
        x = ['<mesh><submeshes>']
        for mat, (vs, fs) in s.sub.items():
            x.append(f'<submesh material="{P}_{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">'); x += ['<face v1="%d" v2="%d" v3="%d"/>' % f for f in fs]
            x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
            x += ['<vertex><position x="%.4f" y="%.4f" z="%.4f"/><normal x="%.4f" y="%.4f" z="%.4f"/><texcoord u="0.5" v="0.5"/></vertex>' % (*p, *n) for p, n in vs]; x.append('</vertexbuffer></geometry></submesh>')
        x.append('</submeshes></mesh>'); f = os.path.join(IT, f'{P}_{name}.mesh'); open(f+'.xml', 'w').write(''.join(x)); subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', f+'.xml', f], check=True); os.remove(f+'.xml')
        return sum(len(f) for _, f in s.sub.values())

def bar():
    """A 50 inch light bar on two feet; the second mesh is what shines"""
    m, on = Mesh(), Mesh(); W, y0, y1 = .635, .045, .125
    for z in (-.50, .50): m.box('black', (-.025, -.02, z-.02), (.045, y0+.02, z+.02)); m.box('steel', (-.03, y0+.02, z-.012), (.05, y0+.035, z+.012))
    m.box('black', (-.035, y0, -W), (.045, y1, W))
    for z in (-W-.012, W): m.box('steel', (-.042, y0-.004, z), (.05, y1+.004, z+.012))
    for k in range(7): m.box('black', (.045, y0+.006+k*.010, -W+.01), (.062, y0+.010+k*.010, W-.01))        # cooling ribs
    m.box('lens', (-.040, y0+.012, -W+.012), (-.035, y1-.012, W-.012)); n = 20; w = (2*W-.04)/n
    for r in range(2):
        for i in range(n):
            z = -W+.02+w*(i+.5); y = y0+.026+r*.030; h = .0115
            on.face('white', [(-.0415,y-h,z-w*.40),(-.0415,y-h,z+w*.40),(-.0415,y+h,z+w*.40),(-.0415,y+h,z-w*.40)])
    return m, on
def lamps():
    """Four round lamps on a tube"""
    m, on = Mesh(), Mesh()
    for z in (-.56, .56): m.tube('steel', (.01,-.03,z), (.01,.05,z), .014, 8)
    m.tube('steel', (.01,.05,-.60), (.01,.05,.60), .017, 10)
    for z in (-.45,-.15,.15,.45):
        c = .135; m.box('black', (-.005,.05,z-.018), (.025,c-.06,z+.018)); m.tube('black', (-.042,c,z), (.012,c,z), .076, 20); m.tube('black', (.012,c,z), (.050,c,z), .076, 20, r2=.030); m.tube('steel', (-.050,c,z), (-.042,c,z), .080, 20, cap='lens')
        on.tube('warm', (-.0525,c,z), (-.0505,c,z), .070, 20)
        for q in ((0,1), (1,0)): a, b = q; m.box('black', (-.057,c-.004-.076*b,z-.004-.076*a), (-.053,c+.004+.076*b,z+.004+.076*a))                 # stone guard
    return m, on
def cabs():
    """Five amber lights along the front edge of the roof"""
    m, on = Mesh(), Mesh()
    for z in (-.60,-.30,0.,.30,.60):
        w, d = .055, .035; lo, hi = -.012, .040
        for M, e, mat in ((m, 0., 'amber'), (on, .0015, 'orange')):
            A = [(-.065-e,lo,z-w-e),(-.065-e,lo,z+w+e),(.055+e,lo,z+w*.8+e),(.055+e,lo,z-w*.8-e)]; B = [(-.020-e,hi+e,z-d-e),(-.020-e,hi+e,z+d+e),(.030+e,hi*.8+e,z+d*.8+e),(.030+e,hi*.8+e,z-d*.8-e)]
            M.face(mat, B)
            for i in range(4): j = (i+1) % 4; M.face(mat, [A[i], A[j], B[j], B[i]])
        m.box('black', (-.070,lo-.02,z-w-.006), (.060,lo+.008,z+w+.006))
    return m, on
def tube():
    """One yard of light, pulled to length by the script"""
    m = Mesh(); m.tube('tube', (0,0,0), (1,0,0), .013, 8); return m
def switches():
    """Two rockers on a small plate at the headliner, seen from below"""
    m = Mesh(); m.box('black', (-.032,-.010,-.062), (.032,.006,.062))
    for z in (-.030,.030): m.box('steel', (-.021,-.012,z-.017), (.021,-.008,z+.017)); m.face('grip', [(-.018,-.017,z+.014),(-.018,-.017,z-.014),(.018,-.013,z-.014),(.018,-.013,z+.014)]); m.box('grip', (-.018,-.0145,z-.014), (.018,-.010,z+.014))
    return m

# ---------------------------------------------------------------- pictures
TINT = [(48,60,66,132), (28,34,38,172), (14,17,19,208), (6,7,8,240)]; CLEAR = [(70,90,95,90), (66,84,90,92), (52,66,72,104), (40,50,55,122)]      # sides and back, windshield (which stays easy to see through)
RIM = [('gloss black',(26,27,29),.8), ('gunmetal',(82,87,94),.6), ('white',(234,234,230),.4), ('bronze',(142,98,56),.6), ('gold',(206,164,66),.8), ('red',(168,30,26),.5), ('blue',(34,80,164),.5), ('polished',(222,226,232),1.)]
GLOW = [('white',(235,240,255)), ('red',(255,24,18)), ('orange',(255,112,10)), ('green',(30,255,60)), ('teal',(0,235,215)), ('blue',(20,70,255)), ('purple',(150,30,255)), ('pink',(255,40,170))]
def pictures():
    for i, (t, c) in enumerate(zip(TINT, CLEAR)):
        im = Image.new('RGBA', (32,32), t); im.paste(c, (0,0,32,10)); im.save(os.path.join(IT, f'{P}_tint_{i+1}.png'))       # windshields look at the top, all other glass at the middle, see truck/export.py
    pal = Image.open(os.path.join(PK, 'pickup_palette.png')).convert('RGB')
    for i, (_, c, s) in enumerate(RIM):
        im = pal.copy()
        for k, f in ((12,1.), (11,.86), (4,.72), (2,1.12)): im.paste(tuple(min(255, int(q*f)) for q in c), ((k%4)*64, (k//4)*64, (k%4)*64+64, (k//4)*64+64))
        im.resize((64,64), Image.NEAREST).save(os.path.join(IT, f'{P}_rim_{i+1}.png'))
    W, H = 64, 128
    for i, (_, c) in enumerate(GLOW):
        im = Image.new('RGB', (W,H)); px = im.load()
        for y in range(H):
            for x in range(W):
                u, v = abs((x+.5)/W-.5)*2*1.9, abs((y+.5)/H-.5)*2*3.7; d = math.hypot(max(0, u-.62), max(0, v-2.3)); k = max(0., 1-d/1.25); k = k*k*(3-2*k); k *= .72+.28*min(1., math.hypot(u/.62, 0) if u < .62 else 1.)        # metres from the middle; brightest under the tubes
                px[x,y] = tuple(int(q*k) for q in c)
        im.save(os.path.join(IT, f'{P}_glow_{i+1}.png'))

# ---------------------------------------------------------------- materials
def plain(n, c, spec=0., shine=30, tex=''):
    return f'material {P}_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c}\n      diffuse {c}\n'+(f'      specular {spec} {spec} {spec} {shine}\n' if spec else '')+(f'      texture_unit\n      {{\n        texture {tex}\n      }}\n' if tex else '')+'    }\n  }\n}\n'
def shining(n, c): return f'material {P}_{n}\n{{\n  receive_shadows off\n  technique\n  {{\n    pass\n    {{\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive {c}\n    }}\n  }}\n}}\n'
def materials():
    f3 = lambda c: ' '.join('%.3f' % (q/255) for q in c)
    o = ['// Written by rigit/tools/build_custom.py\n', plain('black', '0.05 0.05 0.055', .25), plain('steel', '0.55 0.56 0.58', .5), plain('grip', '0.13 0.13 0.14', .2), plain('lens', '0.42 0.45 0.48', .9, 60), plain('amber', '0.52 0.24 0.03', .6, 40),
         shining('white', '1 1 1'), shining('warm', '1 0.95 0.80'), shining('orange', '1 0.56 0.10'), shining('tube', '1 1 1')]
    for i, (_, c, s) in enumerate(RIM): o.append(plain(f'rim_{i+1}', '1 1 1', s, 48, f'{P}_rim_{i+1}.png'))
    for i in range(len(TINT)): o.append(f'material {P}_glass_{i+1}\n{{\n  technique\n  {{\n    pass\n    {{\n      scene_blend alpha_blend\n      depth_write off\n      cull_hardware none\n      texture_unit\n      {{\n        texture {P}_tint_{i+1}.png\n      }}\n    }}\n  }}\n}}\n')
    for i, (_, c) in enumerate(GLOW):
        o.append(shining(f'tube_{i+1}', f3([q+(255-q)*.45 for q in c])))
        # once by what the ground is like, once by itself: black asphalt shows it as well
        pas = lambda blend: f'    pass\n    {{\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive vertexcolour\n      scene_blend {blend}\n      depth_write off\n      depth_bias 6 3\n      cull_hardware none\n      fog_override true none\n      texture_unit\n      {{\n        texture {P}_glow_{i+1}.png\n        tex_address_mode clamp\n      }}\n    }}\n'
        o.append(f'material {P}_pool_{i+1}\n{{\n  receive_shadows off\n  technique\n  {{\n'+pas('dest_colour one')*2+pas('src_colour one')+'  }\n}\n')
    open(os.path.join(IT, P+'.material'), 'w').write(''.join(o))

if __name__ == '__main__':
    n = {}
    for k, f in (('bar', bar), ('lamps', lamps), ('cabs', cabs)): a, b = f(); n[k] = a.write(k); n[k+'_on'] = b.write(k+'_on')
    n['tube'] = tube().write('tube'); n['switches'] = switches().write('switches'); pictures(); materials(); print(n)
