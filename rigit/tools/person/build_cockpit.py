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
# place, radius, marks, where red starts, numbers: speed, revs, water, oil, fuel
DIALS = [(.468, .105, .056, 11, 9, ['0', '', '20', '', '40', '', '60', '', '80', '', '100']), (.332, .105, .056, 13, .82, ['0', '', '1', '', '2', '', '3', '', '4', '', '5', '', '6']),
         (.564, .138, .030, 5, .80, ['100', '', '180', '', '260']), (.564, .072, .030, 5, 9, ['0', '', '40', '', '80']), (.236, .105, .030, 5, 9, ['E', '', '', '', 'F'])]
SWEEP = 240                                             # degrees from one end of the scale to the other
# digits as pen strokes on a grid two wide and four high
PEN = {'0': '00 20 24 04 00', '1': '03 14 10', '2': '04 24 22 02 00 20', '3': '04 24 20 00|02 22', '4': '04 02 22|24 20', '5': '24 04 02 22 20 00', '6': '24 04 00 20 22 02', '8': '00 20 24 04 00|02 22', 'E': '24 04 00 20|02 12', 'F': '24 04 00|02 12', '7': '04 24 10', '9': '22 02 04 24 20 00', 'C': '24 04 00 20', 'H': '04 00|24 20|02 22'}
def write(p, mat, text, x, y, z, h, bold=.075):
    """Text facing the driver, centred on x, y; the driver's right is -x"""
    u = h/4; adv = 3.1*u; left = (len(text)*adv-1.1*u)/2; t = h*bold
    for n, ch in enumerate(text):
        for line in PEN[ch].split('|'):
            q = [(int(c[0])*u+n*adv-left, int(c[1])*u-h/2) for c in line.split()]
            for (a, b), (c, d) in zip(q, q[1:]):
                l = math.hypot(c-a, d-b); e = ((c-a)/l, (d-b)/l); p.box(mat, V(-t, -t, -.0004), V(t, l+t, .0004), N, at=(V(x-a, y+b, z), V(e[1], e[0], 0), V(-e[0], e[1], 0), V(0, 0, 1)))
def prop(q): return V(-q[2], q[1], q[0])                 # dashboard axes -> the truck's (x back, y up, z left): props turn about x first, so x has to be the axle
def needle(name, r):
    """Points straight up; turns about x, which points at the driver"""
    p = Piece(); p.box(O, V(.0005, -.16*r, -.0011 if r > .04 else -.0008), V(.0020, r*.84, .0011 if r > .04 else .0008), N); p.loft(D, [oval(V(q, 0, 0), V(0, 0, 1), V(0, 1, 0), r*.12, r*.12, 10, 2.) for q in (0, .0030)], N, close1=True, auto=True); static(p, name)
# the odometer: seven number drums side by side, low in the speedometer. Their front shows through a frame, the rest is behind the dial
ODO = (.468, .0735, 7, .0072, .0108)                    # middle x and y, drums, pitch, height of a digit's face
def drum(name, body, ink):
    """x is the axle; 0 faces the driver (-z), every 36 degrees about +x brings the next digit up from below"""
    h = ODO[4]; ap = h/2/math.tan(math.radians(18)); w = ODO[3]*.47; whole = Piece(); f = Piece(); f.out(body, [V(w, -h/2, -ap), V(-w, -h/2, -ap), V(-w, h/2, -ap), V(w, h/2, -ap)], N, V(0, 0, 0))
    for d in range(10):
        g = Piece(); g.q += f.q; write(g, ink, str(d), 0, 0, -ap-.00012, .0076, .1); a = math.radians(-36*d); c, s_ = math.cos(a), math.sin(a)
        for mat, P, *rest in g.q: whole.q.append((mat, [V(q[0], q[1]*c-q[2]*s_, q[1]*s_+q[2]*c) for q in P], *rest))
    static(whole, name)
def levers():
    # on the steering column: x runs along the column towards the driver
    p = Piece(); d = V(.03, .10, -.99); d /= np.linalg.norm(d); a = np.cross(d, V(1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a); L = lambda t, r, n=6: oval(d*t, a, b, r, r, n)
    p.loft(M, [L(.03, .006), L(.19, .005)], N, auto=True); p.loft(D, [L(.185, .012), L(.225, .013), L(.232, .008)], N, True, True, auto=True); static(p, 'rigit_lever_col.mesh')
    # on the floor, for the manual: rubber boot, bent stick, ball
    p = Piece(); up = lambda x, y, r, n=8: oval(V(x, y, 0), V(1, 0, 0), V(0, 0, 1), r, r, n, 2.)
    p.loft(D, [up(0, 0, .055), up(0, .025, .045), up(0, .035, .030), up(0, .055, .026), up(0, .062, .014)], N, auto=True); p.loft(M, [up(0, .05, .007, 6), up(.012, .22, .006, 6), up(.045, .36, .0055, 6)], N, auto=True)
    p.loft(D, [up(.045, .350, .010), up(.047, .362, .021), up(.050, .378, .024), up(.053, .394, .018), up(.054, .402, .006)], N, True, True, auto=True); static(p, 'rigit_lever_floor.mesh')
def dash():
    p = Piece(); body = [(.265, .135), (.030, .150), (-.035, .125), (-.045, .040), (.020, -.110), (.150, -.150), (.270, -.150)]
    prism(p, D, body, -.80, .80, [G, G, None, None, None, None, None]); prism(p, T, [(-.030, .095), (-.052, .090), (-.053, .062), (-.030, .058)], -.78, .13)
    # cluster in front of the driver
    prism(p, D, [(.02, .195), (-.075, .185), (-.085, .165), (.02, .165)], .185, .615); [p.box(D, V(x, .03, -.080), V(x+.018, .178, .02), N) for x in (.185, .597)]; p.box(D, V(.20, .035, -.052), V(.60, .170, -.040), N)
    for x, y, r, marks, red, nums in DIALS:                    # bezel, dark face, tick marks; the needles are props of their own, see needle()
        ring = lambda z, q: oval(V(x, y, z), V(-1, 0, 0), V(0, 1, 0), q, q, 20 if r > .04 else 14, 2.)
        p.loft(M, [ring(-.050, r), ring(-.0600, r)], N, auto=True); p.loft(M, [ring(-.0600, r), ring(-.0600, r*.93)], N, auto=True); p.loft(G, [ring(-.054, r*.93), ring(-.0562, r*.93)], N, close1=True, auto=True)
        for k in range(marks):
            a = math.radians(SWEEP*(k/(marks-1)-.5)); big = k % 2 == 0; e = r*.90; f = r*(.76 if big else .81); w = .0011 if big else .0006
            p.box(O if k/(marks-1) >= red else W, V(-w, f, -.0008), V(w, e, .0008), N, at=(V(x, y, -.0568), V(-math.cos(a), -math.sin(a)*1, 0), V(-math.sin(a), math.cos(a), 0), V(0, 0, 1)))
            if nums[k]: q = r*(.55 if r > .04 else .50); write(p, O if k/(marks-1) >= red else W, nums[k], x-math.sin(a)*q, y+math.cos(a)*q, -.0566, .0105 if r > .04 else .0080)
    ox, oy, on, op, oh = ODO; hw = on*op/2+.0006; hh = oh/2-.0004; zf = -.0588         # frame of the odometer
    for a_, b_ in ((V(-hw-.0016, hh, zf), V(hw+.0016, hh+.0026, -.0560)), (V(-hw-.0016, -hh-.0016, zf), V(hw+.0016, -hh, -.0560)), (V(-hw-.0016, -hh, zf), V(-hw, hh, -.0560)), (V(hw, -hh, zf), V(hw+.0016, hh, -.0560))): p.box(D, a_+V(ox, oy, 0), b_+V(ox, oy, 0), N)
    # radio, vents, heater, glove box
    p.box(D, V(-.13, .000, -.060), V(.13, .050, -.030), N); p.box(W, V(-.055, .016, -.0625), V(.055, .040, -.058), N); [p.box(M, V(x-.011, .014, -.074), V(x+.011, .036, -.058), N) for x in (-.095, .095)]
    p.loft(M, [oval(V(.160, .024, z), V(1, 0, 0), V(0, 1, 0), q, q, 12, 2.) for z, q in ((-.045, .017), (-.060, .017), (-.062, .012))], N, close1=True, auto=True); p.box(M, V(.1582, .010, -.090), V(.1618, .038, -.060), N); p.box(D, V(.1560, .008, -.104), V(.1640, .040, -.088), N)      # ignition switch with the key in it
    for x in (-.70, -.20, .70): p.box(D, V(x-.06, .100, -.046), V(x+.06, .135, -.030), N); [p.box(G, V(x-.055, y, -.050), V(x+.055, y+.004, -.040), N) for y in (.105, .114, .123)]
    p.box(G, V(-.66, -.075, -.020), V(-.26, .030, .02), N, at=(V(0, 0, .0), V(1, 0, 0), V(0, .90, .42), V(0, -.42, .90))); p.box(M, V(-.49, .010, -.034), V(-.43, .022, -.020), N, at=(V(0, 0, .0), V(1, 0, 0), V(0, .90, .42), V(0, -.42, .90)))
    static(p, 'rigit_dash_u.mesh'); whole = p; p = Piece()
    # column with its lever, pedals, floor shifter
    ax = V(0, .515, -.857); c = V(.40, .15, -.30); u, v = V(1, 0, 0), np.cross(ax, V(1, 0, 0)); p.loft(D, [oval(c-ax*.34, u, v, .045, .045, 8), oval(c-ax*.13, u, v, .042, .042, 8), oval(c-ax*.03, u, v, .034, .034, 8)], N, auto=True)
    for x, w, y, h in ((.31, .030, -.46, .11), (.43, .045, -.42, .055), (.57, .038, -.42, .055)): p.box(D, V(x-w, 0, -.008), V(x+w, h, .008), N, at=(V(0, y, .10), V(1, 0, 0), V(0, .82, .57), V(0, -.57, .82))); p.box(M, V(x-.008, y+.05, .13), V(x+.008, y+.30, .145), N)
    static(p, 'rigit_column_u.mesh'); whole.q += p.q; static(whole, 'dashboard_rigit.mesh')
def wheel():
    p = Piece(); R, r = .190, .0145; n = 24; ring = lambda t: oval(V(R*math.sin(t), 0, R*math.cos(t)), V(math.sin(t), 0, math.cos(t)), V(0, 1, 0), r, r*1.05, 6, 2.1)
    for i in range(n): p.loft(D, [ring(2*math.pi*i/n), ring(2*math.pi*(i+1)/n)], N, auto=True)
    p.loft(D, [oval(V(0, y, 0), V(1, 0, 0), V(0, 0, 1), a, a, 12, 2.4) for y, a in ((-.045, .040), (-.012, .058), (-.004, .050))], N, True, True); p.loft(M, [oval(V(0, y, 0), V(1, 0, 0), V(0, 0, 1), .022, .022, 12, 2.) for y in (-.004, -.001)], N, close1=True)
    for t in (math.pi/2+.18, -math.pi/2-.18, math.pi): d = V(math.sin(t), 0, math.cos(t)); s = V(math.cos(t), 0, -math.sin(t)); p.box(G, V(-.013, -.004, .040), V(.013, .004, R-.004), N, at=(V(0, -.014, 0), s, V(0, 1, 0), d))
    static(p, 'rigit_steer.mesh')
if __name__ == '__main__':
    dash(); wheel(); needle('rigit_needle_big.mesh', .056); needle('rigit_needle_small.mesh', .030); levers(); drum('rigit_odo_drum.mesh', D, W); drum('rigit_odo_tenth.mesh', W, D); p = Piece(); p.box('rigit_ck_dark', V(-.002, -.45, -.002), V(.002, -.446, .002), N); static(p, 'seat2_rigit.mesh')
    C = {'dark': (.085, .085, .09), 'grey': (.15, .15, .16), 'metal': (.36, .37, .39), 'dial': (.75, .74, .66), 'tan': (.42, .33, .24), 'orange': (.9, .35, .1)}
    open(OUT+'rigit_cockpit.material', 'w').write('\n'.join(f'material rigit_ck_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]} {c[1]} {c[2]}\n      diffuse {c[0]} {c[1]} {c[2]}\n    }}\n  }}\n}}' for n, c in C.items())+'\n')
