"""Dashboard and steering wheel of the U1500, plus the (invisible) mark for where the driver sits. -> content/pickup

Frame of the dashboard: x to the driver's left, y up, z forward; the origin is 1.00 m behind the front axle, 1.00 m up, in the middle.
The steering wheel lies in its own x/z plane with y pointing at the driver and z at the top.
"""
import math, os, subprocess
import numpy as np
import build_person
from build_person import Piece, V, oval, convert
OUT = os.path.join(build_person.HERE, '../../content/pickup/')
N = lambda q: {'root': 1.}
def static(p, name):
    by = {}
    for q in p.q: by.setdefault(q[0], []).append(q)
    x = ['<mesh><submeshes>']
    for mat, L in by.items():
        vs = []; fs = []
        for _, P, _ in L:
            n = -np.cross(P[1]-P[0], P[2]-P[0]); l = np.linalg.norm(n)
            if l < 1e-10: continue
            k = len(vs); vs += [(q, n/l) for q in P]; fs += [(k, k+2, k+1)]+([(k, k+3, k+2)] if len(P) > 3 else [])
        x.append(f'<submesh material="{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">'); x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
        x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true">'); x += [f'<vertex><position x="{q[0]:.4f}" y="{q[1]:.4f}" z="{q[2]:.4f}"/><normal x="{n[0]:.4f}" y="{n[1]:.4f}" z="{n[2]:.4f}"/></vertex>' for q, n in vs]; x.append('</vertexbuffer></geometry></submesh>')
    x.append('</submeshes></mesh>'); convert(name, '\n'.join(x), OUT)
D, G, M, W, T, O = 'rigit_ck_dark', 'rigit_ck_grey', 'rigit_ck_metal', 'rigit_ck_dial', 'rigit_ck_tan', 'rigit_ck_orange'
def prism(p, mat, prof, x0, x1, wrap=None):
    """A profile (z forward, y up), clockwise seen from the driver's right, drawn out along x"""
    c = V(0, np.mean([q[1] for q in prof]), np.mean([q[0] for q in prof])); n = len(prof)
    for i in range(n): (a, b), (e, f) = prof[i], prof[(i+1) % n]; p.out(mat if wrap is None else wrap[i] or mat, [V(x0, b, a), V(x1, b, a), V(x1, f, e), V(x0, f, e)], N, c+V((x0+x1)/2, 0, 0))
    for x in (x0, x1): [p.out(mat, [V(x, prof[0][1], prof[0][0]), V(x, prof[i][1], prof[i][0]), V(x, prof[i+1][1], prof[i+1][0])], N, c+V((x0+x1)/2, 0, 0)) for i in range(1, n-1)]
def dash():
    p = Piece(); body = [(.265, .135), (.030, .150), (-.035, .125), (-.045, .040), (.020, -.110), (.150, -.150), (.270, -.150)]
    prism(p, D, body, -.80, .80, [G, G, None, None, None, None, None]); prism(p, T, [(-.030, .095), (-.052, .090), (-.053, .062), (-.030, .058)], -.78, .13)
    # cluster in front of the driver
    prism(p, D, [(.02, .195), (-.075, .185), (-.085, .165), (.02, .165)], .185, .615); [p.box(D, V(x, .03, -.080), V(x+.018, .178, .02), N) for x in (.185, .597)]; p.box(D, V(.20, .035, -.052), V(.60, .170, -.040), N)
    for x, r in ((.505, .056), (.345, .056)): p.loft(M, [oval(V(x, .105, -.053), V(-1, 0, 0), V(0, 1, 0), r, r, 16, 2.), oval(V(x, .105, -.059), V(-1, 0, 0), V(0, 1, 0), r, r, 16, 2.)], N, auto=True); p.loft(W, [oval(V(x, .105, -.054), V(-1, 0, 0), V(0, 1, 0), r-.004, r-.004, 16, 2.), oval(V(x, .105, -.0565), V(-1, 0, 0), V(0, 1, 0), r-.004, r-.004, 16, 2.)], N, close1=True, auto=True); a = -.6; p.box(O, V(-.003, 0, 0), V(.003, r*.8, .002), N, at=(V(x, .105, -.0605), V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0), V(0, 0, 1)))
    for x in (.425,): [p.box(W, V(x-.016, y, -.056), V(x+.016, y+.026, -.052), N) for y in (.052, .092, .132)]
    # radio, vents, heater, glove box
    p.box(D, V(-.13, .000, -.060), V(.13, .050, -.030), N); p.box(W, V(-.055, .016, -.0625), V(.055, .040, -.058), N); [p.box(M, V(x-.011, .014, -.074), V(x+.011, .036, -.058), N) for x in (-.095, .095)]
    for x in (-.70, -.20, .70): p.box(D, V(x-.06, .100, -.046), V(x+.06, .135, -.030), N); [p.box(G, V(x-.055, y, -.050), V(x+.055, y+.004, -.040), N) for y in (.105, .114, .123)]
    p.box(G, V(-.66, -.075, -.020), V(-.26, .030, .02), N, at=(V(0, 0, .0), V(1, 0, 0), V(0, .90, .42), V(0, -.42, .90))); p.box(M, V(-.49, .010, -.034), V(-.43, .022, -.020), N, at=(V(0, 0, .0), V(1, 0, 0), V(0, .90, .42), V(0, -.42, .90)))
    # column with its lever, pedals, floor shifter
    ax = V(0, .515, -.857); c = V(.40, .15, -.30); u, v = V(1, 0, 0), np.cross(ax, V(1, 0, 0)); p.loft(D, [oval(c-ax*.34, u, v, .045, .045, 8), oval(c-ax*.13, u, v, .042, .042, 8), oval(c-ax*.03, u, v, .034, .034, 8)], N, auto=True)
    e = c-ax*.10; d = V(-.95, .18, -.12); d /= np.linalg.norm(d); a = np.cross(d, V(0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(d, a); p.loft(M, [oval(e+d*.03, a, b, .006, .006, 6), oval(e+d*.19, a, b, .005, .005, 6)], N, auto=True); p.loft(D, [oval(e+d*.185, a, b, .012, .012, 6), oval(e+d*.225, a, b, .012, .012, 6)], N, True, True, auto=True)
    for x, w, y, h in ((.31, .030, -.46, .11), (.43, .045, -.42, .055), (.57, .038, -.42, .055)): p.box(D, V(x-w, 0, -.008), V(x+w, h, .008), N, at=(V(0, y, .10), V(1, 0, 0), V(0, .82, .57), V(0, -.57, .82))); p.box(M, V(x-.008, y+.05, .13), V(x+.008, y+.30, .145), N)
    static(p, 'dashboard_rigit.mesh')
def wheel():
    p = Piece(); R, r = .190, .0145; n = 24; ring = lambda t: oval(V(R*math.sin(t), 0, R*math.cos(t)), V(math.sin(t), 0, math.cos(t)), V(0, 1, 0), r, r*1.05, 6, 2.1)
    for i in range(n): p.loft(D, [ring(2*math.pi*i/n), ring(2*math.pi*(i+1)/n)], N, auto=True)
    p.loft(D, [oval(V(0, y, 0), V(1, 0, 0), V(0, 0, 1), a, a, 12, 2.4) for y, a in ((-.045, .040), (-.012, .058), (-.004, .050))], N, True, True); p.loft(M, [oval(V(0, y, 0), V(1, 0, 0), V(0, 0, 1), .022, .022, 12, 2.) for y in (-.004, -.001)], N, close1=True)
    for t in (math.pi/2+.18, -math.pi/2-.18, math.pi): d = V(math.sin(t), 0, math.cos(t)); s = V(math.cos(t), 0, -math.sin(t)); p.box(M, V(-.013, -.004, .040), V(.013, .004, R-.004), N, at=(V(0, -.014, 0), s, V(0, 1, 0), d))
    static(p, 'rigit_steer.mesh')
if __name__ == '__main__':
    dash(); wheel(); p = Piece(); p.box('rigit_ck_dark', V(-.002, -.45, -.002), V(.002, -.446, .002), N); static(p, 'seat2_rigit.mesh')
    C = {'dark': (.085, .085, .09), 'grey': (.15, .15, .16), 'metal': (.62, .63, .65), 'dial': (.75, .74, .66), 'tan': (.42, .33, .24), 'orange': (.9, .35, .1)}
    open(OUT+'rigit_cockpit.material', 'w').write('\n'.join(f'material rigit_ck_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]} {c[1]} {c[2]}\n      diffuse {c[0]} {c[1]} {c[2]}\n    }}\n  }}\n}}' for n, c in C.items())+'\n')
