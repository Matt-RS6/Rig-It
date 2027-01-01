"""Rims, tires and which goes on which, for both vehicles. A wheel is a rim with a tire on it: wheel_kc = rim_kc with the tire it comes with, wheel_kc-k14w = the same rim with another one.
Sizes as on the real thing: rims diameter x width in inches, tires by their sidewall. In the game a tire stands on the road with its real radius; the Kumo's a little less, as loaded."""
import math
IN = .0254
# id: vehicle, sidewall, diameter of the rim, radius, width (m), rim widths it takes (in), kg, price, grip, what there is to say
TIRES = {
    'tire':      ('u', '245/75R16',    16, .390, .240, (6.5, 8),    15, 85,  1.00, 'What a U1500 came with. Quiet, lasts.'),
    'tire_33':   ('u', '255/85R16',    16, .420, .255, (6.5, 8.5),  19, 135, 1.00, 'Tall and narrow, 33 inches. Rubs without a 2-inch lift.'),
    'tire_wide': ('u', '315/60R16',    16, .392, .315, (9, 11),     18, 125, 1.08, 'Short and very wide. Needs a rim of 9 inches or more.'),
    'tire_35':   ('u', '315/75R16',    16, .440, .315, (8.5, 11),   24, 180, .96,  'Mud tire, 35 inches. Rubs without a 4-inch lift.'),
    'tire_u15':  ('u', '235/75R15',    15, .367, .235, (6, 8),      13, 78,  .98,  'Small and cheap. The engine turns a little faster on them.'),
    'tire_u15w': ('u', '31x10.50R15',  15, .394, .267, (7, 9),      17, 118, 1.03, 'The all-terrain everybody ran. Stock height.'),
    'tire_u17':  ('u', '265/70R17',    17, .401, .265, (7, 9),      17, 142, 1.06, 'Road tire with some bite.'),
    'tire_u17t': ('u', '285/70R17',    17, .415, .285, (7.5, 9.5),  21, 168, 1.02, 'Just short of 33 inches. Rubs without a 2-inch lift.'),
    'tire_u18':  ('u', '275/60R18',    18, .394, .275, (7.5, 9.5),  16, 172, 1.14, 'Street tire. Sticks to asphalt, hates mud.'),
    'tire_u18w': ('u', '285/60R18',    18, .400, .285, (8, 10),     17, 186, 1.16, 'The same, wider.'),
    'tire_k':    ('k', '205/65R15',    15, .317, .205, (5.5, 7.5),  10, 78,  1.00, 'The size on the sticker in the door.'),
    'tire_k60':  ('k', '205/60R15',    15, .307, .205, (5.5, 7.5),  9,  88,  1.05, 'Lower sidewall, turns in quicker.'),
    'tire_k14':  ('k', '185/70R14',    14, .301, .185, (4.5, 6),    8,  58,  .93,  'Skinny and cheap. Good mileage, little grip.'),
    'tire_k14w': ('k', '195/70R14',    14, .308, .195, (5, 6.5),    9,  64,  .97,  'The wider one for 14-inch rims.'),
    'tire_k16':  ('k', '205/55R16',    16, .309, .205, (5.5, 7.5),  9,  112, 1.10, 'Short sidewall, holds on in turns.'),
    'tire_k16t': ('k', '205/60R16',    16, .319, .205, (5.5, 7.5),  10, 104, 1.05, 'A touch taller, kinder to your back.'),
}
# id: vehicle, name, diameter, width, the tire it comes with, kg, price, what there is to say. Meshes: see MESH
RIMS = {
    'rim':      ('u', 'Steel rim',               16, 7,   'tire',      11, 55,  'White, with slots. The one it came with.'),
    'rim_wide': ('u', 'Deep dish rim',           16, 10,  'tire_wide', 14, 105, 'Chrome. Sticks out of the fenders, wide flares or a step side bed cover it.'),
    'rim_33':   ('u', 'All-terrain rim',         16, 8,   'tire_33',   15, 105, 'Heavy steel with five groups of slots.'),
    'rim_35':   ('u', 'Mud rim',                 16, 10,  'tire_35',   18, 140, 'The big one. Sticks out unless wide flares cover it.'),
    'rim_w':    ('u', 'White wagon rim',         15, 8,   'tire_u15w', 12, 62,  'Eight round-cornered windows, painted white. Cheap and never wrong.'),
    'rim_a':    ('u', 'Five-spoke alloy',        17, 8,   'tire_u17',  12, 195, 'Cast aluminum, thick spokes.'),
    'rim_b':    ('u', 'Black eight-spoke alloy', 17, 9,   'tire_u17t', 13, 215, 'Black, with a bare lip.'),
    'rim_s':    ('u', 'Polished street alloy',   18, 9,   'tire_u18',  13, 260, 'Seven spokes, polished. Not for the quarry.'),
    'rim_k':    ('k', 'Steel rim with cover',    15, 6,   'tire_k',    8,  52,  'The cover pulls off. Seven spokes, plastic.'),
    'rim_ka':   ('k', 'Split-spoke alloy',       15, 6,   'tire_k',    7,  150, 'Five split spokes, a little lighter.'),
    'rim_kt':   ('k', 'Ten-spoke alloy',         16, 7,   'tire_k16',  7,  215, 'Thin spokes, light, easy to scratch.'),
    'rim_ks':   ('k', 'Steel rim',               15, 6,   'tire_k',    8,  40,  'Black. What the cover was hiding.'),
    'rim_kb':   ('k', 'Steel rim',               14, 5.5, 'tire_k14',  7,  34,  'Black, from the cheapest Kumo.'),
    'rim_kbc':  ('k', 'Steel rim with cover',    14, 5.5, 'tire_k14',  7,  44,  'The cover pulls off. Twelve slots, plastic.'),
    'rim_kc':   ('k', 'Machined alloy',          14, 6,   'tire_k14w', 6,  145, 'From the factory: a broad machined face with five windows.'),
    'rim_kd':   ('k', 'Chrome alloy',            15, 6.5, 'tire_k60',  7,  235, 'From the factory, on the dear one: three arches, chromed.'),
    'rim_ke':   ('k', 'Silver alloy',            15, 6.5, 'tire_k',    7,  190, 'From the factory: five wide spokes and a polished lip.'),
}
CAPS = {'rim_k': ('rim_ks', 'hubcap_15', 'Hub cap, 15 inches', 14), 'rim_kbc': ('rim_kb', 'hubcap_14', 'Hub cap, 14 inches', 12)}      # with the cover on: what is under it, the cover as a thing, its name, price
OLD = {'tire_ka': 'tire_k', 'tire_kt': 'tire_k16', 'tire_ks': 'tire_k'}                     # what saves before 0.6.7 may hold
MESH = {'rim_k': 'k_rim', 'rim_ka': 'k_rim_alloy', 'rim_kt': 'k_rim_ten'}         # the rest: k_ and the id for a Kumo's, the id for a truck's
def mesh(r): return MESH.get(r, ('k_' if RIMS[r][0] == 'k' else '')+r)
def fits(r, t): R, T = RIMS[r], TIRES[t]; return R[0] == T[0] and R[2] == T[2] and T[5][0] <= R[3] <= T[5][1]
def wheel_id(r, t): z = r[3:]; own = RIMS[r][4] == t; return 'wheel'+(z if z or own else '_0')+('' if own else '-'+(t[5:] or 'std'))
WHEELS = {wheel_id(r, t): (r, t) for own in (True, False) for r in RIMS for t in TIRES if fits(r, t) and (RIMS[r][4] == t) == own}         # first every rim with the tire it comes with
def inch(w): return f'{w:g}'
def size(r): return f'{RIMS[r][2]}x{inch(RIMS[r][3])}'
def title(w):
    r, t = WHEELS[w]; n = RIMS[r][1].replace(' rim', ' wheel', 1); n = n if 'wheel' in n else n+' wheel'; return ('Kumo ' if RIMS[r][0] == 'k' else '')+(n.lower() if RIMS[r][0] == 'k' else n)+f', {size(r)}, {TIRES[t][1]}'
def kg(w): r, t = WHEELS[w]; return RIMS[r][5]+TIRES[t][6]
def price(w): r, t = WHEELS[w]; return RIMS[r][6]+TIRES[t][7]
def about(w): return RIMS[WHEELS[w][0]][7]
def native(w): r, t = WHEELS[w]; return RIMS[r][4] == t
def bead(r): return RIMS[r][2]*IN/2
def inner(r): return bead(r)+.0250 if RIMS[r][0] == 'u' else bead(r)-.0005             # where the tire starts, as the truck file wants it
def width(w): return TIRES[WHEELS[w][1]][4]
def radius(w): return TIRES[WHEELS[w][1]][3]

# ---------------------------------------------------------------- the shapes. Axle along y, the outside towards +y, as in body.py and model.py
def window(n, r0, r1, half, taper=0., turn=0., k=2.6, first=0., twist=0., metres=False, m=20):
    """n openings, rounded, from r0 to r1; half: how wide to each side of their middle (degrees, or metres), taper: how much wider outside"""
    out = []
    for i in range(n):
        a0 = math.radians(first)+2*math.pi*i/n; L = []
        for j in range(m):
            t = 2*math.pi*j/m; c, s = math.cos(t), math.sin(t); u = math.copysign(abs(c)**(2/k), c); v = math.copysign(abs(s)**(2/k), s); r = (r0+r1)/2+u*(r1-r0)/2
            w = half*(1+taper*u); a = a0+(w/r if metres else math.radians(w))*v+math.radians(twist)*u; L.append((r*math.cos(a), r*math.sin(a)))
        out.append(L)
    return out
def face(s, V, R0, R1, y, holes, m, edge, depth=.030, n=48, soft=.006, rings=(.35, .62, .85)):
    """A plate from R0 to R1 with openings in it. y(r): its outer surface; edge: what the sides of the openings are made of"""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector as V2
    pts, edges = [], []
    def loop(L): a = len(pts); pts.extend(L); edges.extend((a+i, a+(i+1) % len(L)) for i in range(len(L))); return range(a, a+len(L))
    circle = lambda r, q: [(r*math.cos(2*math.pi*(i+.5)/q), r*math.sin(2*math.pi*(i+.5)/q)) for i in range(q)]
    loop(circle(R1, n)); loop(circle(R0, max(16, n//3))); rim_ = [list(loop(L)) for L in holes]; grown = []
    for L in holes:
        cx, cy = sum(p[0] for p in L)/len(L), sum(p[1] for p in L)/len(L); G = []
        for i, p in enumerate(L):
            a, b = L[i-1], L[(i+1) % len(L)]; dx, dy = b[0]-a[0], b[1]-a[1]; l = math.hypot(dx, dy) or 1; nx, ny = dy/l, -dx/l
            if nx*(p[0]-cx)+ny*(p[1]-cy) < 0: nx, ny = -nx, -ny
            G.append((p[0]+nx*soft, p[1]+ny*soft))
        grown.append(G); loop([q for q in G if R0+.002 < math.hypot(*q) < R1-.001]) if all(R0+.002 < math.hypot(*q) < R1-.001 for q in G) else pts.extend(q for q in G if R0+.002 < math.hypot(*q) < R1-.001)
    def inside(p, L):
        c = False
        for i in range(len(L)):
            (x0, y0), (x1, y1) = L[i-1], L[i]
            if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1-x0)*(p[1]-y0)/(y1-y0)+x0: c = not c
        return c
    for k in rings:
        r = R0+(R1-R0)*k; pts.extend(p for p in circle(r, n//2) if not any(inside(p, G) for G in grown))
    vo, _, fa, ov, *_ = delaunay_2d_cdt([V2(p) for p in pts], edges, [], 0, 1e-6); low = {i for L in rim_ for i in L}; P = []
    for i, p in enumerate(vo): r = p.length; P.append((p.x, y(r)-(.55*soft if low & set(ov[i]) else 0), p.y))
    F = [f for f in fa if R0-1e-4 < math.hypot(*(sum(vo[i][k] for i in f)/len(f) for k in (0, 1))) < R1 and not any(inside([sum(vo[i][k] for i in f)/len(f) for k in (0, 1)], L) for L in holes)]
    s.add(P, [tuple(f) for f in F], m)
    for L in holes:
        q = len(L); A = [(x, y(math.hypot(x, z))-.55*soft, z) for x, z in L]; cx, cz = sum(p[0] for p in L)/q, sum(p[1] for p in L)/q; B = [(cx+(x-cx)*.93, y(math.hypot(x, z))-depth, cz+(z-cz)*.93) for x, z in L]; s.add(A+B, [(i, (i+1) % q, q+(i+1) % q, q+i) for i in range(q)], edge)
def lathe(s, prof, m, n=32): k = len(prof); s.add([(r*math.cos(2*math.pi*(i+.5)/n), y, r*math.sin(2*math.pi*(i+.5)/n)) for y, r in prof for i in range(n)], [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(k-1) for i in range(n)], m)
def barrel(s, r, h, lip, m, lipm): b = bead(r); lathe(s, [(-h, b+.0155), (-h+.012, b+.002), (-.02, b-.022), (h-.030, b-.012), (h-.020, b-.006)], m); lathe(s, [(h-.020, b-.006), (h-.006, b+.004), (h, b+.0155), (h-.008, b+.0160)], lipm)
def nuts(s, n, at, y, m, r=.0105, first=0., seat=None):
    for i in range(n):
        a = math.radians(first)+2*math.pi*i/n; c = (math.cos(a)*at, math.sin(a)*at)
        if seat: s.tube([(c[0], y-.004, c[1]), (c[0], y+.0015, c[1])], r*1.5, 14, seat)
        s.tube([(c[0], y-.004, c[1]), (c[0], y+.012, c[1]), (c[0], y+.016, c[1])], [r, r, r*.55], 6, m)
def cap(s, y, r, m, badge=None, ring=None):
    s.tube([(0, y-.012, 0), (0, y+.004, 0), (0, y+.008, 0)], [r, r, r*.80], 22, m)
    if ring: s.tube([(0, y+.0078, 0), (0, y+.0086, 0)], r*.74, 22, ring)
    if badge:                                # the Kumo's cloud
        for cx, cz, q in ((-.55, -.20, .38), (.02, .12, .48), (.58, -.18, .36)): s.tube([(cx*r*.62, y+.0084, cz*r*.62), (cx*r*.62, y+.0105, cz*r*.62)], q*r*.60, 12, badge)
        s.box((-.50*r, y+.0084, -.36*r), (.50*r, y+.0103, -.12*r), badge)
def half(r):
    """Half the rim's width, as drawn: it stays inside of the tire it comes with"""
    w = TIRES[RIMS[r][4]][4]; return w/2-(.025 if RIMS[r][0] == 'u' else .0055)
def draw(r, s, V, M):
    """One rim into the soup s. M: the materials by name"""
    b = bead(r); h = half(r); hub = .090-(TIRES[RIMS[r][4]][4]-.24)/2; WH, CH, AL, BK, FR, ST, SH = (M[k] for k in ('WH', 'CH', 'AL', 'BK', 'FR', 'ST', 'SH'))
    line = lambda y0, y1, r0, r1, bow=0.: (lambda q: y0+(y1-y0)*max(0, min(1, (q-r0)/(r1-r0)))+bow*math.sin(math.pi*max(0, min(1, (q-r0)/(r1-r0)))))
    if r in ('rim_kb', 'rim_kbc', 'rim_ks'):
        barrel(s, r, h, 0, FR, FR); y = lambda q: .050+.030*math.exp(-((q-.118)/.030)**2)-.006*(q > .150); face(s, V, .034, b-.016, y, window(10, b-.050, b-.028, 7.5, k=2.2), FR, FR, .008, soft=.002, rings=(.2, .35, .5, .62, .74, .9)); s.tube([(0, .030, 0), (0, .058, 0)], .034, 18, ST); nuts(s, 5, .057, .056, ST)
        if r == 'rim_kbc': cover14(s, V, M)
    elif r == 'rim_kc':                      # machined face, five windows out at the edge, each with a step beside it
        barrel(s, r, h, 0, WH, SH); y = line(.082, h-.009, .030, b-.008, .005); W = window(5, b*.60, b*.925, 19.5, .12, k=2.5, first=54, twist=-5); face(s, V, .030, b-.007, y, W, SH, WH, .034, soft=.008)
        [s.add(*step(L, y, .30), WH) for L in window(5, b*.565, b*.948, 25, .06, k=2.8, first=52.5, twist=-5)]; nuts(s, 5, .057, .083, CH, seat=BK); cap(s, .084, .030, CH, WH, BK)
    elif r == 'rim_kd':                      # three arches: a straight gap between two of them, a round one under each
        barrel(s, r, h, 0, CH, CH); y = line(.074, h-.014, .030, b-.010, .012); face(s, V, .029, b-.009, y, window(3, b*.44, b*.90, b*.185, .02, k=5, first=90, metres=True)+window(3, b*.46, b*.86, 24, .22, k=2.3, first=30), CH, CH, .034, soft=.007); nuts(s, 5, .057, .077, ST, first=18, seat=BK); cap(s, .078, .029, CH, WH, BK)
    elif r == 'rim_ke':                      # five wide spokes that open towards the rim
        barrel(s, r, h, 0, WH, CH); y = line(.066, h-.022, .030, b-.012, .010); face(s, V, .029, b-.011, y, window(5, b*.47, b*.875, 20.5, .24, k=2.5, first=54), WH, WH, .034, soft=.009); nuts(s, 5, .057, .069, ST, first=90, seat=BK); cap(s, .070, .029, WH, CH, BK)
    elif r == 'rim_w':
        barrel(s, r, h, 0, WH, WH); y = lambda q: hub-.030+.022*math.exp(-((q-.118)/.026)**2)+.004*(q > .15); face(s, V, .048, b-.016, y, window(8, .112, .158, 13.5, .05, k=3.2, first=22.5), WH, WH, .012, soft=.004, rings=(.2, .35, .5, .62, .74, .9)); s.tube([(0, hub-.050, 0), (0, hub+.004, 0), (0, hub+.012, 0)], [.050, .047, .036], 20, CH); nuts(s, 6, .070, hub-.030, ST)
    elif r == 'rim_a':
        barrel(s, r, h, 0, AL, AL); y = line(hub-.012, h-.026, .050, b-.014, .010); face(s, V, .040, b-.013, y, window(5, b*.44, b*.90, 23, .26, k=3.4, first=54), AL, FR, .045, soft=.009); nuts(s, 6, .068, hub-.010, CH, first=30, seat=FR); cap(s, hub-.006, .040, AL, None, BK)
    elif r == 'rim_b':
        barrel(s, r, h, 0, BK, AL); y = line(hub-.016, h-.030, .050, b-.014, .006); face(s, V, .040, b-.013, y, window(8, b*.46, b*.89, 14, .22, k=3.6, first=22.5), BK, BK, .045, soft=.006); nuts(s, 6, .068, hub-.014, CH, first=0); nuts(s, 16, b-.019, h-.031, AL, r=.0055, first=11); cap(s, hub-.010, .040, BK, None, AL)
    elif r == 'rim_s':
        barrel(s, r, h, 0, CH, CH); y = line(hub-.014, h-.018, .050, b-.012, .016); face(s, V, .038, b-.011, y, window(7, b*.40, b*.93, 18, .30, k=3.0, first=12, twist=4), CH, AL, .045, soft=.007); nuts(s, 6, .066, hub-.012, CH, first=30, seat=BK); cap(s, hub-.008, .038, CH, None, AL)
    return s
def step(L, y, k):
    """The pressed border round an opening: a ring that lies a little under the face"""
    n = len(L); cx, cz = sum(p[0] for p in L)/n, sum(p[1] for p in L)/n; A = [(x, y(math.hypot(x, z))+.0012, z) for x, z in L]; B = [(cx+(x-cx)*.80, y(math.hypot(x, z))-.0045, cz+(z-cz)*.80) for x, z in L]; return A+B, [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
def cover14(s, V, M):
    b = bead('rim_kb'); h = half('rim_kb'); y = lambda q: .086+.010*max(0, 1-q/.06)-.012*(max(0, q-.10)/.07)**2; face(s, V, .006, b+.002, y, window(12, .112, .152, 6.2, .18, k=3.0, first=15), M['WH'], M['BK'], .014, soft=.004); cap(s, .092, .030, M['CH'], M['WH'])
def cover15(s, V, M):
    """The seven-spoke cover of the 15-inch rim, by itself"""
    b = bead('rim_k'); s.tube([(0, .052, 0), (0, .056, 0)], b-.006, 28, M['BK']); lathe(s, [(.058, b-.030), (.080, b-.016), (.086, b-.002), (.076, b+.002)], M['WH'], 28)
    for k in range(7):
        a = 2*math.pi*k/7; c, d = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))); q = []
        for r, w, y in ((.045, .034, .088), (.11, .030, .092), (.184, .048, .084)): q += [c*r-d*w+V((0, y-.022, 0)), c*r-d*w*.72+V((0, y, 0)), c*r+d*w*.72+V((0, y, 0)), c*r+d*w+V((0, y-.022, 0))]
        s.add(q, [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(2) for j in range(3)], M['WH'])
    s.tube([(0, .070, 0), (0, .094, 0)], [.052, .046], 14, M['WH']); s.tube([(0, .094, 0), (0, .097, 0)], [.030, .026], 12, M['CH'])
