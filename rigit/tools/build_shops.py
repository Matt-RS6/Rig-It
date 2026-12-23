"""More places anyone can walk into: Torque Barn (engines and gearboxes), the Blue Heron Diner, the shop of a gas station and the
sheriff's office. Same frame and same helpers as build_homes.py, which calls build(): +x to the road, the front wall at x = 0."""
import os, math, subprocess, tempfile
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw
from build_places import sign, font, FLOOR
HERE = os.path.dirname(os.path.abspath(__file__)); ITEMS = os.path.join(HERE, '..', 'items')
_read = {}
def item_mesh(name):
    """a part from the item list: middle at 0, 0, its underside at 0"""
    if name not in _read:
        p = tempfile.mktemp('.xml'); subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', os.path.join(ITEMS, f'rigit_item_{name}.mesh'), p], check=True); out = {}
        for sm in ET.parse(p).getroot().find('submeshes'):
            F = [(int(f.get('v1')), int(f.get('v2')), int(f.get('v3'))) for f in sm.find('faces')]; Q = [[], [], []]
            for vb in sm.find('geometry'):
                for v in vb:
                    for k, A, d in (('position', Q[0], 'xyz'), ('normal', Q[1], 'xyz'), ('texcoord', Q[2], 'uv')):
                        e = v.find(k)
                        if e is not None: A.append(tuple(float(e.get(c)) for c in d))
            out[sm.get('material')] = (Q[0], Q[1], Q[2] or [(0, 0)]*len(Q[0]), F)
        os.remove(p); P = np.array([q for v in out.values() for q in v[0]]); _read[name] = (out, P.min(0), P.max(0))
    return _read[name]
def put(p, name, x, y, z, yaw=0., tilt=0.):
    sub, lo, hi = item_mesh(name); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); mx, mz = (lo[0]+hi[0])/2, (lo[2]+hi[2])/2; r = lambda q: (q[0]*c+q[2]*s, q[1], -q[0]*s+q[2]*c)
    for m, (P, N, U, F) in sub.items():
        vs, fs = p.m.sub.setdefault(m, ([], [])); k = len(vs); vs += [(tuple(a+b for a, b in zip(r((q[0]-mx, q[1]-lo[1], q[2]-mz)), (x, y, z))), r(n), t) for q, n, t in zip(P, N, U)]; fs += [(a+k, b+k, d+k) for a, b, d in F]
    return hi-lo

def pictures(out):
    sign(os.path.join(out, 'rigit_sign_barn.png'), ['TORQUE BARN'], (240, 178, 30), (28, 28, 30), (768, 128)); sign(os.path.join(out, 'rigit_sign_diner.png'), ['BLUE HERON DINER'], (24, 58, 92), (250, 246, 235), (768, 128))
    sign(os.path.join(out, 'rigit_sign_sheriff.png'), ['CALDER COUNTY SHERIFF'], (34, 52, 40), (232, 208, 132), (896, 128)); sign(os.path.join(out, 'rigit_sign_mart.png'), ['GAS  +  GOODS'], (178, 32, 30), (250, 246, 235), (768, 128))
    im = Image.new('RGB', (512, 256), (28, 34, 32)); d = ImageDraw.Draw(im); f, g = font(30), font(20); d.text((20, 12), 'TODAY', font=f, fill=(244, 208, 96)); y = 58         # over the counter of the diner
    for a, b in (('COFFEE', '2'), ('CHEESEBURGER, FRIES', '8'), ('APPLE PIE', '4'), ('MEATLOAF', 'sold out'), ('ADVICE', 'free')): d.text((22, y), a, font=g, fill=(238, 236, 226)); w = d.textlength(b, font=g); d.text((490-w, y), b, font=g, fill=(238, 236, 226)); y += 37
    im.save(os.path.join(out, 'rigit_sign_menu.png'))
    im = Image.new('RGB', (512, 256), (150, 112, 74)); d = ImageDraw.Draw(im); r = np.random.default_rng(3)                                                                        # wanted posters on cork
    for i in range(3):
        x = 24+i*164; d.rectangle((x, 18, x+136, 238), fill=(233, 222, 190), outline=(120, 96, 60)); w = d.textlength('WANTED', font=font(27)); d.text((x+68-w/2, 24), 'WANTED', font=font(27), fill=(70, 34, 24)); d.rectangle((x+22, 64, x+114, 164), fill=(206, 190, 152)); cx = x+68; hat = i != 1
        d.ellipse((cx-19, 88, cx+19, 134), fill=(66, 52, 44)); d.pieslice((cx-40, 126, cx+40, 204), 180, 360, fill=(66, 52, 44)); (d.rectangle((cx-30, 92, cx+30, 98), fill=(52, 40, 34)), d.rectangle((cx-17, 74, cx+17, 94), fill=(52, 40, 34))) if hat else d.arc((cx-22, 82, cx+22, 120), 180, 360, fill=(52, 40, 34), width=9)
        d.rectangle((x+22, 165, x+114, 206), fill=(233, 222, 190)); t = ('$420', '$310', '$580')[i]; w = d.textlength(t, font=font(30)); d.text((x+68-w/2, 172), t, font=font(30), fill=(70, 34, 24)); d.line((x+30, 218, x+106, 218), fill=(150, 130, 96), width=3)
    im.save(os.path.join(out, 'rigit_sign_wanted.png'))
SIGNS = ('barn', 'diner', 'sheriff', 'mart', 'menu', 'wanted')

def shelves(i, HI, r, C5, x0, x1, z, sides=(-1, 1), top=1.45):
    i.sol(HI('steel'), x0, x1, .02, top, z-.05, z+.05); i.sol(HI('steel'), x0, x1, .02, .16, z-.45*(-1 in sides), z+.45*(1 in sides)); [i.box(HI('steel'), x0, x1, y, y+.03, z-.42*(-1 in sides), z+.42*(1 in sides)) for y in (.58, 1.0)]
    for y, h in ((.16, .36), (.61, .33), (1.03, .34)):
        for sd in sides:
            x = x0+.1
            while x < x1-.3:
                w = r.uniform(.12, .34); hh = h*r.uniform(.55, .95); m = HI(C5[r.integers(len(C5))])
                for _ in range(int(r.integers(1, 4))):
                    if x+w > x1-.05: break
                    i.box(m, x, x+w-.02, y, y+hh, *sorted((z+sd*.10, z+sd*.40))); x += w
                x += .05

def barn(out, H_):
    """engines you can walk round, gearboxes in the rack, a counter that orders straight from the store's own page"""
    HI, P, HOMES = H_.HI, H_.P, H_.HOMES; z0, z1, x0, H = -8.6, 8.6, -14., 4.2; s, i, r, C5, cx, cz = H_.shopfront(out, 'barn', z0, z1, x0, H, 'corr_r', 'barn')
    for n, (name, x, z, yaw) in enumerate((('engine_i4', -3.9, 3.3, 200), ('engine_v6', -3.9, 6.4, 165), ('engine_v8', -8.0, 3.3, 205), ('engine_d6t', -8.0, 6.4, 160))):
        i.sol(HI('dark'), x-.56, x+.56, .02, .12, z-.48, z+.48); i.sol(HI('book2'), x-.48, x+.48, .12, .62, z-.40, z+.40); i.box(HI('steel'), x-.50, x+.50, .62, .65, z-.42, z+.42); d = put(i, name, x, .65, z, yaw); i.c.append((x-.45, x+.45, .65, .65+float(d[1]), z-.38, z+.38))
        i.box(HI('steel'), x+.80, x+.83, .02, .95, z-.02, z+.02); i.box(HI('white'), x+.80, x+.84, .95, 1.25, z-.22, z+.22); i.box(P('yellow'), x+.841, x+.845, 1.16, 1.23, z-.20, z+.20); i.box(HI('dark'), x+.841, x+.845, 1.02, 1.10, z-.15, z+.15)
    for z in (1.75, 4.85, 7.95): i.box(P('yellow'), -9.4, -2.6, FLOOR+.003, FLOOR+.006, z-.03, z+.03)
    # two tool chests and a pile of wheels in the middle of the floor
    for x in (-5.0, -6.6):
        i.sol(HI('quilt'), x-.62, x+.62, .14, .98, -1.75, -1.25); i.box(HI('dark'), x-.64, x+.64, .98, 1.02, -1.78, -1.22); [i.box(HI('steel'), x-.52, x+.52, y, y+.02, sd, sd+.012) for y in (.30, .46, .62, .78, .90) for sd in (-1.762, -1.25)]; [i.box(HI('dark'), x+a, x+a+.08, .02, .14, b, b+.08) for a in (-.58, .50) for b in (-1.72, -1.36)]
    for x, z, n in ((-9.0, -1.5, 3), (-10.0, -1.5, 4), (-9.0, -2.5, 4), (-10.0, -2.5, 2)):
        for k in range(n): i.m.drum(HI('dark'), .02+k*.25, .25+k*.25, x, z, .37, n=16, up=True); i.m.drum(HI('steel'), .04+k*.25, .255+k*.25, x, z, .20, n=12, up=True)
        i.c.append((x-.36, x+.36, 0, .02+n*.25, z-.36, z+.36))
    # the rack along the left wall: gearboxes and axles on three levels
    for x in (-12.6, -10.4): i.sol(HI('book2'), x-.04, x+.04, .02, 2.7, z1-1.05, z1-.97); i.sol(HI('book2'), x-.04, x+.04, .02, 2.7, z1-.10, z1-.02)
    have = lambda n: os.path.exists(os.path.join(ITEMS, f'rigit_item_{n}.mesh')); L = [n for n in ('trans', 'trans_m5', 'radiator', 'starter', 'battery', 'head_v8', 'intake_v8', 'manifold_v8', 'head_i4', 'intake_v6', 'exhaust') if have(n)]
    for y in (.50, 1.35, 2.20): i.sol(HI('quilt'), -12.7, -10.3, y-.10, y, z1-1.05, z1-.02)
    for n, (name, x, y) in enumerate((('trans', -12.0, .50), ('trans_m5', -11.0, .50), ('radiator', -12.1, 1.35), ('head_v8', -11.1, 1.35), ('starter', -12.3, 2.20), ('battery', -11.7, 2.20), ('head_i4', -10.9, 2.20))):
        if have(name): put(i, name, x, y, z1-.55, 90 if name in ('radiator',) else 0)
    # a bench with the small stuff, boxes behind the counter
    i.sol(HI('oak'), -6.6, -3.0, .02, .82, z0+.02, z0+.75); i.box(HI('counter'), -6.65, -2.95, .82, .86, z0+.02, z0+.80); x = -6.1
    for name in ('intake_v8', 'manifold_v8', 'intake_v6', 'starter'):
        if have(name): put(i, name, x, .86, z0+.42, 90); x += .92
    [i.box(HI(C5[(k*2+int(y*3)) % len(C5)]), x0+.04, x0+.42, y, y+.32, z0+.35+k*.42, z0+.70+k*.42) for y in (.9, 1.3, 1.7) for k in range(9)]; [i.box(HI('steel'), x0+.02, x0+.46, y-.03, y, z0+.3, z0+4.2) for y in (.9, 1.3, 1.7)]; i.c.append((x0, x0+.46, 0, 2.1, z0+.3, z0+4.2))
    for k in range(3): H_.ring(i, x0+.30, .40, -1.6+k*.85, .37, .21, .24)
    HOMES['barn'].update(out=(3.4, z0+2.4)); [q.write(out, 'rigit_home_barn'+t) for q, t in ((s, ''), (i, '_in'))]

def diner(out, H_):
    """a counter with stools, booths at the windows, a jukebox"""
    HI, P, HOMES = H_.HI, H_.P, H_.HOMES; z0, z1, x0, H = -6.4, 6.4, -9.2, 3.3; s, i, r, C5, cx, cz = H_.shopfront(out, 'diner', z0, z1, x0, H, 'lap_blue', 'diner', desk=False); red, st, W_ = HI('quilt'), HI('steel'), HI('white')
    [i.box(HI('dark'), x0+a*.8, x0+a*.8+.8, FLOOR+.002, FLOOR+.004, z0+b*.8, z0+b*.8+.8) for a in range(11) for b in range(16) if (a+b) % 2 and x0+a*.8+.8 <= 0]
    a0, a1 = -4.6, 3.4; i.sol(red, -6.05, -5.55, .02, .96, a0, a1); i.box(st, -5.56, -5.53, .30, .36, a0, a1); i.box(st, -5.56, -5.53, .62, .68, a0, a1); i.box(HI('sheet'), -6.12, -5.35, .96, 1.01, a0-.05, a1+.05); i.box(st, -5.36, -5.33, .955, 1.012, a0-.06, a1+.06)
    for k in range(8):                                             # stools
        z = a0+.5+k*1.0
        if abs(z+1.6) < .3: continue
        i.box(st, -4.92, -4.88, .02, .62, z-.02, z+.02); i.box(st, -5.05, -4.75, .02, .05, z-.15, z+.15); i.box(red, -5.07, -4.73, .62, .72, z-.17, z+.17); i.c.append((-5.07, -4.73, 0, .72, z-.17, z+.17))
    for k, z in enumerate((-3.4, -.2, 1.3, 2.7)): i.box(HI('dark'), -5.95, -5.87, 1.01, 1.13, z, z+.08); i.box(W_, -5.93, -5.85, 1.01, 1.10, z+.13, z+.21); i.box(red, -5.95, -5.88, 1.01, 1.16, z+.27, z+.34)
    i.box(HI('dark'), -5.98, -5.62, 1.01, 1.20, -2.35, -1.95); i.box(HI('mirror'), -5.72, -5.68, 1.20, 1.40, -2.32, -1.98); i.box(HI('mirror'), -5.95, -5.60, 1.01, 1.34, 2.2, 2.6); [i.box(HI('book3'), -5.9, -5.65, y, y+.06, 2.24, 2.56) for y in (1.06, 1.18)]      # till, pies under glass
    # back counter, coffee, the hatch to the kitchen, the board over it
    i.sol(W_, x0+.02, x0+.62, .02, .90, -5.6, 4.4); i.box(st, x0+.01, x0+.65, .90, .94, -5.65, 4.45)
    for z in (-4.6, -3.9): i.box(HI('dark'), x0+.12, x0+.46, .94, 1.42, z, z+.42); i.box(st, x0+.46, x0+.48, 1.30, 1.38, z+.05, z+.37); i.box(HI('book1'), x0+.30, x0+.42, 1.0, 1.14, z+.14, z+.28)
    i.box(st, x0+.012, x0+.05, 1.10, 2.10, -2.6, 1.4); i.box(HI('dark'), x0+.05, x0+.055, 1.18, 2.02, -2.5, 1.3); i.box(st, x0+.02, x0+.40, 1.10, 1.14, -2.6, 1.4); [i.box(W_, x0+.12, x0+.34, 1.14, 1.16, z, z+.22) for z in (-2.2, -1.2, .4)]; [i.box(HI('sheet'), x0+.06, x0+.07, 1.72, 1.94, -2.3+k*.35, -2.12+k*.35) for k in range(8)]
    i.m.box('rigit_sign_menu', x0+.055, x0+.09, 2.22, 3.12, -1.5, .3); i.box(st, x0+.012, x0+.055, 2.18, 3.16, -1.54, .34)
    for k in range(5): i.box(W_, x0+.10, x0+.32, 1.0+k*.02, 1.015+k*.02, 2.2, 2.42); i.box(W_, x0+.10, x0+.30, 1.0+k*.02, 1.015+k*.02, 2.7, 2.9)
    i.box(W_, x0+.03, x0+.72, .02, 1.95, 4.7, 5.5); i.c.append((x0, x0+.72, 0, 1.95, 4.7, 5.5)); i.box(st, x0+.72, x0+.75, .9, 1.5, 4.78, 4.82)
    # booths: bench, table, bench, against the windows
    for q0 in (1.35, 3.75, -3.55, -5.95):
        for b0, back in ((q0, q0), (q0+1.55, q0+2.0)): i.sol(red, -1.75, -.22, .02, .46, b0, b0+.50); i.sol(red, -1.75, -.22, .46, 1.12, back-.0 if back == q0 else back, back+.12); i.box(st, -1.77, -1.75, .05, 1.10, b0 if back == q0 else b0, b0+.52)
        i.box(HI('sheet'), -1.65, -.24, .74, .78, q0+.68, q0+1.42); i.box(st, -1.66, -1.64, .735, .785, q0+.67, q0+1.43); i.box(st, -.98, -.90, .02, .74, q0+1.01, q0+1.09); i.c.append((-1.65, -.24, 0, .78, q0+.68, q0+1.42)); i.box(red, -.42, -.36, .78, .93, q0+.98, q0+1.04); i.box(HI('book3'), -.42, -.36, .78, .91, q0+1.08, q0+1.14)
    # jukebox
    jx, jz = -3.2, z0+.42; i.sol(HI('oak'), jx-.45, jx+.45, .02, 1.15, jz-.36, jz+.22); i.box(HI('book3'), jx-.40, jx+.40, 1.15, 1.42, jz-.34, jz+.20); i.box(st, jx-.28, jx+.28, .22, .72, jz+.22, jz+.235); [i.box('rigit_hi_lamp', jx+q, jx+q+.05, .20, 1.40, jz+.205, jz+.235) for q in (-.42, .37)]; i.box('rigit_hi_lamp', jx-.36, jx+.36, 1.36, 1.41, jz+.19, jz+.225); i.box(HI('dark'), jx-.30, jx+.30, .82, 1.10, jz+.22, jz+.24)
    for z in (-3.2, 0., 2.4): i.box(HI('dark'), -5.72, -5.70, 2.45, H, z-.01, z+.01); i.box(red, -5.86, -5.56, 2.25, 2.45, z-.15, z+.15); i.box('rigit_hi_lamp', -5.82, -5.60, 2.23, 2.25, z-.11, z+.11)
    HOMES['diner'].update(counter=(-4.75, -1.6), till=(-5.8, -1.6)); [q.write(out, 'rigit_home_diner'+t) for q, t in ((s, ''), (i, '_in'))]

def mart(out, H_):
    """the shop behind the pumps. The station (world/arch.py) leaves the place open: 18 m wide, 12 deep, 4.2 high"""
    HI, P, HOMES = H_.HI, H_.P, H_.HOMES; z0, z1, x0, H = -8.8, 8.8, -11.8, 3.9; s, i, r, C5, cx, cz = H_.shopfront(out, 'mart', z0, z1, x0, H, 'lap_white', 'mart', pad=False)
    for z in (-.9, 1.7, 4.3): shelves(i, HI, r, C5, -8.6, -2.4, z)
    W_, st = HI('white'), HI('steel'); i.sol(W_, x0+.02, x0+.80, .02, 2.25, -3.4, 7.0)                     # coolers all along the back
    for k in range(9): z = -3.32+k*1.14; i.box(HI('dark'), x0+.80, x0+.805, .22, 2.08, z, z+1.06); [i.box(HI(C5[(k*2+n+int(y*4)) % len(C5)]), x0+.805, x0+.812, y, y+.26, z+.05+n*.125, z+.14+n*.125) for y in (.30, .74, 1.18, 1.62) for n in range(8)]; i.box('rigit_pl_pane', x0+.83, x0+.835, .22, 2.08, z, z+1.06); i.box(st, x0+.83, x0+.86, .9, 1.4, z+.98, z+1.02)
    i.sol(HI('oak'), -6.4, -3.4, .02, .90, z1-.72, z1-.02); i.box(HI('counter'), -6.45, -3.35, .90, .94, z1-.76, z1-.02); [i.box(HI('dark'), x, x+.34, .94, 1.44, z1-.50, z1-.14) for x in (-6.1, -5.6)]; i.box(HI('book1'), -4.9, -4.5, .94, 1.35, z1-.5, z1-.14); [i.box(W_, -4.2+k*.12, -4.12+k*.12, .94, 1.10+.05*(k % 2), z1-.4, z1-.3) for k in range(5)]          # coffee corner
    i.sol(HI('mirror'), -1.6, -.4, .02, .95, z1-1.0, z1-.1); i.box(W_, -1.65, -.35, .95, 1.0, z1-1.05, z1-.05); [i.box(HI(m), x0+.05, x0+.40, y, y+.30, z0+.35+k*.36, z0+.66+k*.36) for y in (1.0, 1.4, 1.8) for k, m in enumerate(C5+C5)]; [i.box(st, x0+.02, x0+.44, y-.03, y, z0+.3, z0+4.0) for y in (1.0, 1.4, 1.8)]
    HOMES['mart'].update(paint=None); [q.write(out, 'rigit_home_mart'+t) for q, t in ((s, ''), (i, '_in'))]

def sheriff(out, H_):
    """a desk, a bench, wanted posters and two cells"""
    HI, P, HOMES = H_.HI, H_.P, H_.HOMES; z0, z1, x0, H = -6.4, 6.4, -9.6, 3.3; s, i, r, C5, cx, cz = H_.shopfront(out, 'sheriff', z0, z1, x0, H, 'brick_t', 'sheriff', desk=False); st, dk, W_, oak = HI('steel'), HI('dark'), HI('white'), HI('oak')
    # front desk across the right half
    i.sol(oak, -4.7, -4.1, .02, 1.05, z0+.02, -.9); i.box(HI('counter'), -4.78, -4.02, 1.05, 1.09, z0+.02, -.82); i.sol(oak, -4.7, -4.1, .02, 1.05, -.9, -.86); i.box(HI('book3'), -4.09, -4.085, .45, .85, -4.2, -3.8); i.box(dk, -4.62, -4.42, 1.09, 1.13, -3.3, -2.95); i.box(HI('mirror'), -4.70, -4.66, 1.13, 1.43, -3.4, -2.85); i.box(W_, -4.35, -4.10, 1.09, 1.11, -2.3, -2.0); i.box(HI('book1'), -4.6, -4.3, 1.09, 1.16, -5.3, -4.9)
    # desks and files behind it
    i.sol(oak, -8.6, -7.0, .70, .75, -5.6, -4.7); [i.box(oak, a, a+.06, .02, .70, b, b+.06) for a in (-8.58, -7.08) for b in (-5.58, -4.78)]; i.box(dk, -8.1, -7.7, .75, 1.10, -5.4, -5.35); i.box(HI('plant'), -7.3, -7.15, .75, 1.0, -5.0, -4.85); i.box(dk, -8.0, -7.5, .42, .48, -4.5, -4.0); i.box(dk, -8.0, -7.5, .48, .95, -4.05, -4.0)
    for k in range(4): i.sol(st, x0+.02, x0+.62, .02, 1.35, -3.6+k*.52, -3.12+k*.52); [i.box(dk, x0+.62, x0+.64, y, y+.03, -3.44+k*.52, -3.28+k*.52) for y in (.35, .78, 1.2)]
    # bench, posters, flag, a gun rack that is locked
    i.sol(oak, -2.9, -.9, .40, .46, z0+.05, z0+.50); [i.box(oak, a, a+.06, .02, .40, z0+.1, z0+.45) for a in (-2.8, -1.06)]; i.box(oak, -2.9, -.9, .70, .95, z0+.02, z0+.06); i.m.box('rigit_sign_wanted', -3.3, -1.1, 1.25, 2.35, z0+.012, z0+.03); [i.box(oak, *b) for b in ((-3.36, -1.04, 1.19, 1.25, z0+.01, z0+.05), (-3.36, -1.04, 2.35, 2.41, z0+.01, z0+.05), (-3.36, -3.3, 1.25, 2.35, z0+.01, z0+.05), (-1.1, -1.04, 1.25, 2.35, z0+.01, z0+.05))]
    i.box(oak, -.42, -.38, .02, 2.45, -1.55, -1.51); i.box(HI('book1'), -.41, -.39, 1.55, 2.35, -1.51, -.95); i.box(HI('book2'), -.415, -.385, 1.98, 2.35, -1.51, -1.25)
    i.sol(dk, -8.9, -7.3, 1.1, 2.1, z0+.02, z0+.12); [i.box(oak, x, x+.05, 1.2, 2.0, z0+.12, z0+.17) for x in (-8.7, -8.4, -8.1, -7.8, -7.5)]; [i.box(st, x+.01, x+.03, 1.5, 2.05, z0+.17, z0+.19) for x in (-8.7, -8.4, -8.1, -7.8, -7.5)]
    # two cells at the back left, bars all the way up
    bx = -5.4; zc = (1.0, 3.7, z1); i.wall('x', 1.0-.10, 1.0, x0, bx-.0, [], HI('cream'), H); i.wall('x', 3.65, 3.75, x0, bx, [], HI('cream'), H)
    for a, b in ((1.0, 3.65), (3.75, z1)):
        n = int((b-a)/.13); [i.box(dk, bx-.015, bx+.015, .02, H, a+(b-a)*(k+.5)/n-.013, a+(b-a)*(k+.5)/n+.013) for k in range(n)]; [i.box(dk, bx-.02, bx+.02, y, y+.05, a, b) for y in (.02, 1.05, 2.15, H-.05)]; i.c.append((bx-.05, bx+.05, 0, H, a, b)); d0 = a+.35; [i.box(st, bx-.025, bx+.025, .05, 2.15, q, q+.04) for q in (d0, d0+.95)]; i.box(st, bx-.05, bx+.06, 1.0, 1.22, d0+.80, d0+.96)
        i.sol(st, x0+.05, x0+2.0, .42, .50, b-.80, b-.05); i.box(HI('sheet'), x0+.1, x0+1.95, .50, .60, b-.78, b-.08); i.box(HI('sofa'), x0+.7, x0+1.96, .60, .63, b-.79, b-.07); i.box(W_, x0+.12, x0+.50, .60, .70, b-.65, b-.2); i.sol(st, x0+.05, x0+.50, .02, .42, a+.25, a+.62); i.box(st, x0+.03, x0+.12, .42, .85, a+.2, a+.67)
    i.box(HI('counter'), x0, bx, FLOOR+.003, FLOOR+.006, 1.0, z1); i.box(P('yellow'), bx+.5, bx+.56, FLOOR+.003, FLOOR+.006, 1.0, z1)
    HOMES['sheriff'].update(counter=(-3.1, -2.6), till=(-4.4, -2.6)); [q.write(out, 'rigit_home_sheriff'+t) for q, t in ((s, ''), (i, '_in'))]
