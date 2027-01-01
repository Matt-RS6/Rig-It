"""The Kumo's instrument cluster: one wide black face behind a hood. From the left: water, engine speed, a column with the gears, speed with the odometer under it, fuel.
Everything is drawn in the face's own axes: u to the driver's right, w up, d towards him; the middle is C. Numbers are real outlines (Inter, SIL Open Font License), not strokes.
The faces are pictures (paint() draws them with the same calls as a mesh: a line a millimetre thick would crumble in the distance, a picture stays smooth), the needles, lamps and the hood are meshes.
What is lit has materials of its own (pickup_lit_*, pickup_kface, in pickup_klit.material): the game switches them on with the ignition (GfxActor::UpdateProps)."""
import math, os
import bpy
import body as B, model as T
from body import Soup, V, grid, frange, lerp, BK, CH, ST
from cluster_at import *
C = V(MID); N = V(NORMAL); W = V((-N.z, 0, N.x)); U = V((0, 1, 0))
P = lambda u, w, d=0.: C+U*u+W*w+N*d
LW, LO, LL, LK, LG, LB = 'lit_w', 'lit_o', 'lit_l', 'lit_k', 'lit_g', 'lit_b'      # white, orange red, the display, what stands on the display, green, blue
T.MATS.update(lit_w=(.80,.80,.77), lit_o=(.62,.075,.010), lit_l=(.55,.52,.20), lit_k=(.02,.022,.010), lit_g=(.10,.60,.15), lit_b=(.10,.25,.90))
FONT = next((f for f in ('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(f)), None)
_text = {}
# ---------------------------------------------------------------- pictures: one file, a corner for each face. name: (left, top, pixels a metre, (x0, x1, y0, y1) in metres)
PIC = (2048, 1024); SHEETS = dict(sheet_c=(0, 0, 5818, (-HW, HW, -HH, HH)), sheet_r=(0, 694, 3700, (-.1130, .1130, .7755, .8500)), sheet_h=(900, 694, 3700, (-.1130, .1130, .6725, .7615)), sheet_g=(1800, 694, 3700, (-.0072, .0072, -.0450, .0425)), sheet_d=(1900, 694, 8800, (-.0052, .0052, -.0175, .0175)))
T.MATS.update({k: (.012,.012,.014) for k in SHEETS})
class Sheet:
    """Takes what a Soup takes, and paints it"""
    def __init__(s, img, name, ss): from PIL import ImageDraw; s.d = ImageDraw.Draw(img); s.name, s.ss = name, ss; s.x, s.y, s.k, s.r = SHEETS[name]
    def add(s, v, f, m):
        c = tuple(int(255*(12.92*a if a < .0031308 else 1.055*a**(1/2.4)-.055)+.5) for a in T.MATS[m]); q = [((s.x+(p[0]-s.r[0])*s.k)*s.ss, (s.y+(s.r[3]-p[1])*s.k)*s.ss) for p in v]; [s.d.polygon([q[i] for i in g], fill=c) for g in f]; return s
def uv(name, a, b): x, y, k, r = SHEETS[name]; return (x+(a-r[0])*k)/PIC[0], (y+(r[3]-b)*k)/PIC[1]
def uv_of(name, p, tri):
    """p: a corner in the finished car (or in a digit's own axes), tri: the three of them"""
    if name in ('sheet_c', 'sheet_g'): d = V(p)-V(spot(0, 0, 0)); return uv(name, d.y, d.dot(W))
    if name in ('sheet_r', 'sheet_h'): return uv(name, p[1], p[2])
    c = sum((V(q) for q in tri), V())/3; i = round(math.degrees(math.atan2(-c.z, c.x))/36) % 10; t = math.radians(-36*i); w = -p[0]*math.sin(t)+p[2]*math.cos(t)       # which digit, and how far up on it
    return uv(name, (-.0026 if i < 5 else .0026)+p[1]*.96, .0140-(i % 5)*.0070+w*.0070/(DIG_H*DIG_F)*.97)
def paint(path):
    from PIL import Image
    ss = 3; img = Image.new('RGB', (PIC[0]*ss, PIC[1]*ss), (6, 6, 7)); s = Sheet(img, 'sheet_c', ss); face(s); s = Sheet(img, 'sheet_g', ss); gears(s); s = Sheet(img, 'sheet_r', ss); radio(s); s = Sheet(img, 'sheet_h', ss); heater(s)
    s = Sheet(img, 'sheet_d', ss); s.add([(-.0085, -.0180), (.0085, -.0180), (.0085, .0180), (-.0085, .0180)], [(0,1,2,3)], LL); [digit(s, i, -.0026 if i < 5 else .0026, .0140-(i % 5)*.0070, .0070/(DIG_H*DIG_F)*DIG_H) for i in range(10)]
    img.resize(PIC, Image.LANCZOS).save(path)
def outline(t, h, res=2):
    """The letters as flat triangles, h high, the middle at 0"""
    if (t, res) not in _text:
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = 1.; c.resolution_u = res
        if FONT: c.font = bpy.data.fonts.load(FONT, check_existing=True)
        o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        v = [(p.co.x, p.co.y) for p in me.vertices]; f = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
        x0, x1 = min(a for a, _ in v), max(a for a, _ in v); _text[t, res] = ([(a-(x0+x1)/2, b-.364) for a, b in v], f)      # Inter: capitals are .727 high
    v, f = _text[t, res]; k = h/.727; return [(a*k, b*k) for a, b in v], f
def text(s, t, u, w, h, m, d=.0006, wide=1., at=None, lean=0., res=5): at = at or axes(s); v, f = outline(t, h, res); s.add([at(u+a*wide+b*lean, w+b, d) for a, b in v], f, m)
def axes(s): return (lambda u, w, d=0.: (u, w)) if isinstance(s, Sheet) else P
def poly(s, pts, m, d=.0006, at=None): at = at or axes(s); s.add([at(a, b, d) for a, b in pts], [tuple(range(len(pts)))], m)
def bar(s, a, b, t, m, d=.0006, at=None):
    """A flat line from a to b, t thick"""
    l = math.hypot(b[0]-a[0], b[1]-a[1]); x, y = -(b[1]-a[1])/l*t/2, (b[0]-a[0])/l*t/2; poly(s, [(a[0]-x, a[1]-y), (b[0]-x, b[1]-y), (b[0]+x, b[1]+y), (a[0]+x, a[1]+y)], m, d, at)
def ring(s, c, r0, r1, a0, a1, n, m, d=.0006, at=None):
    p = lambda r, a: (c[0]+math.cos(math.radians(a))*r, c[1]+math.sin(math.radians(a))*r); A = frange(a0, a1, n)
    for a, b in zip(A, A[1:]): poly(s, [p(r0, a), p(r1, a), p(r1, b), p(r0, b)], m, d, at)
def rounded(hw, hh, r, k=5):
    """Corner points of a rounded rectangle, counterclockwise from the lower right"""
    return [(sx*(hw-r)+r*math.cos(a), sy*(hh-r)+r*math.sin(a)) for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for a in (math.radians(a0+90*i/k) for i in range(k+1))]
def on(c, r, a): return (c[0]+math.cos(math.radians(a))*r, c[1]+math.sin(math.radians(a))*r)
# ---------------------------------------------------------------- the face
def big(s, c, top, major, minor, label, red=None, hot=None):
    """One of the two big ones. major: a number every so much, minor: a line every so much"""
    n = round(top/minor)
    for i in range(n+1):
        v = i*minor; a = A0-SWEEP*v/top; whole = abs(v/major-round(v/major)) < 1e-6; half = abs(v/major*2-round(v/major*2)) < 1e-6; m = 'red_' if red is not None and v >= red-1e-6 else LW
        bar(s, on(c, BIG, a), on(c, BIG*(.875 if whole else .905 if half else .935), a), .0016 if whole else .0011 if half else .0007, m)
    for i in range(round(top/major)+1): v = i*major; a = A0-SWEEP*v/top; q = on(c, BIG*(.765 if len(label(v)) < 3 else .735), a); text(s, label(v), *q, .0082, LW, wide=.95)
def small(s, c, sd):
    """Water and fuel: the needle turns at the outer end, the scale bows towards the middle. sd 1: to the right"""
    f = lambda t: ARC*(2*t-1) if sd > 0 else 180-ARC*(2*t-1)
    for i in range(21): bar(s, on(c, SMALL*1.02, f(i/20)), on(c, SMALL*(.90 if i % 10 == 0 else .95), f(i/20)), .0011 if i % 10 == 0 else .0007, 'red_' if sd > 0 and i > 18 else LW)
def icon_water(s, u, w, k, m):
    bar(s, (u, w-.1*k), (u, w+1.*k), .30*k, m); poly(s, [(u+math.cos(t)*.32*k, w-.2*k+math.sin(t)*.32*k) for t in (2*math.pi*i/12 for i in range(12))], m); [bar(s, (u+.1*k, w+q*k), (u+.48*k, w+q*k), .16*k, m) for q in (.42, .80)]
    for q in (-.62, -.98): L = [(u+x*k, w+(q+.10*math.sin(x*6))*k) for x in frange(-.85, .85, 10)]; [bar(s, a, b, .13*k, m) for a, b in zip(L, L[1:])]
def icon_pump(s, u, w, k, m, bg='dial'):
    poly(s, [(u-.62*k, w-.9*k), (u+.30*k, w-.9*k), (u+.30*k, w+.9*k), (u-.62*k, w+.9*k)], m); poly(s, [(u-.44*k, w+.15*k), (u+.12*k, w+.15*k), (u+.12*k, w+.70*k), (u-.44*k, w+.70*k)], bg, .0009); poly(s, [(u-.78*k, w-1.05*k), (u+.46*k, w-1.05*k), (u+.46*k, w-.86*k), (u-.78*k, w-.86*k)], m)
    L = [(.30,-.05), (.55,-.05), (.58,-.55), (.76,-.62), (.86,-.45), (.84,.35), (.55,.72)]; [bar(s, (u+a*k, w+b*k), (u+c*k, w+d*k), .14*k, m) for (a, b), (c, d) in zip(L, L[1:])]
T.MATS.update(dim=(.030,.030,.034), red_=(.80,.050,.020))
def face(s):
    for c in (TACH, SPEED): ring(s, c, BIG*1.045, BIG*1.065, A0-SWEEP, A0, 96, 'dim', .0004); poly(s, [on(c, BIG*.36, 360*i/28) for i in range(28)], 'dim', .0002)
    big(s, TACH, 8., 1., .2, lambda v: f'{v:.0f}', red=6.4); text(s, 'x1000RPM', TACH[0], TACH[1]-.0268, .0034, LW)
    big(s, SPEED, MPH, 20., 5., lambda v: f'{v:.0f}'); text(s, 'MPH', SPEED[0]-.0375, SPEED[1]-.0420, .0036, LW)
    for i in range(23):                      # inside, small: kilometres an hour
        v = i*10; a = A0-SWEEP*v/1.609344/MPH; bar(s, on(SPEED, BIG*.555, a), on(SPEED, BIG*(.515 if i % 2 == 0 else .535), a), .0006, LW)
        if i % 2 == 0: text(s, f'{v}', *on(SPEED, BIG*.450, a), .0030, LW)
    text(s, 'km/h', SPEED[0]-.0085, SPEED[1]-.0255, .0026, LW)
    small(s, WATER, 1); text(s, 'H', *on(WATER, SMALL*.80, 47), .0050, LW); text(s, 'C', *on(WATER, SMALL*.80, -47), .0050, LW); icon_water(s, WATER[0]+.0300, WATER[1]-.0400, .0032, LW)
    small(s, FUEL, -1); text(s, 'F', *on(FUEL, SMALL*.80, 133), .0050, LW); text(s, 'E', *on(FUEL, SMALL*.80, 227), .0050, LW); icon_pump(s, FUEL[0]-.0300, FUEL[1]-.0400, .0034, LW); [text(s, t, FUEL[0]-.0245, FUEL[1]+q, .0027, LW) for t, q in (('UNLEADED', .0465), ('FUEL ONLY', .0425))]
    u, w, a, b = LCD; poly(s, [(u+x, w+y) for x, y in rounded(a/2+.0012, b/2+.0012, .0018, 3)], 'seam', .0004); poly(s, [(u+x, w+y) for x, y in rounded(a/2, b/2, .0010, 3)], LL, .0008); text(s, 'ODO', u-a/2+.0068, w-.0008, .0034, LK, .0011)
def gears(s):
    """The letters of an automatic, each in a frame"""
    for i, ch in enumerate(GEARS): w = GTOP-i*GSTEP; frame(s, 0., w, 'lit_f', .0007); text(s, ch, 0., w, .0066, LW, .0010)
def frame(s, u, w, m, d, t=.0007, at=None, k=1.):
    at = at or axes(s); a = rounded(.0062*k, .0056*k, .0016, 3); b = rounded(.0062*k-t, .0056*k-t, .0011, 3); n = len(a); s.add([at(u+x, w+y, d) for x, y in a+b], [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], m)
T.MATS['lit_f'] = (.20,.20,.19)
def hood(s, m, dark):
    """The binnacle: comes out of the dash, turns round its lip and goes in to the face"""
    rows = []
    def loop(hw, hh, r, d, up=0., rake=0.): return [tuple(P(a, b+up, d-rake*(b/HH))) for a, b in rounded(hw, hh, r, 8)]
    for g, d, up, rk in ((.004, -.080, -.010, .0), (.018, -.040, -.004, .0), (.0235, -.004, .001, .004), (.0245, .014, .002, .007), (.0225, .0215, .002, .008), (.0185, .0245, .002, .008), (.0145, .0235, .002, .008), (.0125, .0190, .002, .007)): rows.append(loop(HW+g, HH+g*.80, CUT+g*.9, d, up, rk))
    rows = [r+r[:1] for r in rows]; grid(s, rows, m)
    rows = [loop(HW+g, HH+g*.80, CUT+g*.9, d, up, rk) for g, d, up, rk in ((.0125, .0190, .002, .007), (.0060, .0080, .001, .003), (.0, .0, 0., 0.))]; grid(s, [r+r[:1] for r in rows], dark)
# ---------------------------------------------------------------- what moves: x to the driver, y up, z left, as the game hangs it (build_kumo.py)
Q = lambda u, w, d=0.: (d, w, -u)
def flat(u, w, d=0.): return V((d, u, w))                  # (Blender's axes: the export turns them into the game's)
def needle(part, r, tail=.22, w=.0021):
    s = Soup(); d0, d1 = .0030, .0042; L = [(-w*.62, -tail*r), (w*.62, -tail*r), (w*.60, 0), (w*.30, r*.90), (0, r*.93), (-w*.30, r*.90), (-w*.60, 0)]; n = len(L)
    s.add([flat(a, b, d0) for a, b in L]+[flat(a*.55, b, d1) for a, b in L], [tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], LO); q = .0088 if r > .045 else .0100
    s.tube([(.0012, 0, 0), (.0046, 0, 0), (.0062, 0, 0)], [q, q*.96, q*.70], 24, BK); s.to(part, smooth=True)
SEG = dict(zip('0123456789', ('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg')))
def digit(s, i, x0, y0, h):
    a, b, t, g = h*.27, h*.5, h*.115, h*.035; H = lambda y: [(-a+g, y), (-a+g+t*.5, y+t*.5), (a-g-t*.5, y+t*.5), (a-g, y), (a-g-t*.5, y-t*.5), (-a+g+t*.5, y-t*.5)]; Z = lambda x, y0, y1: [(x, y0+g), (x+t*.5, y0+g+t*.5), (x+t*.5, y1-g-t*.5), (x, y1-g), (x-t*.5, y1-g-t*.5), (x-t*.5, y0+g+t*.5)]
    S = dict(a=H(b), g=H(0), d=H(-b), b=Z(a, 0, b), c=Z(a, -b, 0), f=Z(-a, 0, b), e=Z(-a, -b, 0)); [poly(s, [(x0+x+y*.14, y0+y) for x, y in S[k]], LK) for k in SEG[str(i)]]
def drum(part):
    """Ten faces, each with one digit: 0 faces the driver, every 36 degrees brings the next. The display snaps (DD_ODOMETER_LCD), so it never shows two halves"""
    s = Soup(); h = DIG_H*DIG_F; ap = h/2/math.tan(math.radians(18)); w = DIG_STEP/2
    for i in range(10): t = math.radians(-36*i); c, q = math.cos(t), math.sin(t); s.add([V((ap*c-b*q, a, b*c+ap*q)) for a, b in ((-w, -h/2), (w, -h/2), (w, h/2), (-w, h/2))], [(0,1,2,3)], 'sheet_d')
    flat_to(s, part, None)
def flat_to(s, part, way=(1,0,0)):
    """A pile of flat things that all face one way (None: away from the axle)"""
    f = []
    for q in s.f: a, b, c = (s.v[i] for i in q[:3]); n = (b-a).cross(c-a); g = V(way) if way else V((a.x, 0, a.z)); f.append(q if n.dot(g) > 0 else q[::-1])
    names = sorted(set(s.m)); me = bpy.data.meshes.new(part); me.from_pydata([tuple(v) for v in s.v], [], f); [me.materials.append(T.material(n)) for n in names]
    for p, m in zip(me.polygons, s.m): p.material_index = names.index(m)
    o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o); B.parts.setdefault(part, []).append(o); return o
def lamps():
    """Telltales: each hides behind the face and comes forward when it's on (an offset of LAMP_D)"""
    at = lambda u, w, d=0.: flat(u, w, d)
    s = Soup(); poly(s, [(-.0042, 0), (.0002, .0040), (.0002, .0017), (.0040, .0017), (.0040, -.0017), (.0002, -.0017), (.0002, -.0040)][::-1], LG, 0., at); flat_to(s, 'lamp_left'); s = Soup(); poly(s, [(.0042, 0), (.0002, .0040), (.0002, .0017), (-.0040, .0017), (-.0040, -.0017), (.0002, -.0017), (.0002, -.0040)], LG, 0., at); flat_to(s, 'lamp_right')
    s = Soup(); poly(s, [(math.cos(t)*.0026-.0000, math.sin(t)*.0026) for t in (math.radians(-90+180*i/8) for i in range(9))], LB, 0., at); [bar(s, (-.0008, q), (-.0045, q), .0007, LB, 0., at) for q in (-.0021, -.0007, .0007, .0021)]; flat_to(s, 'lamp_high')
    s = Soup(); [bar(s, a, b, .0007, LO, 0., at) for a, b in (((-.004,-.0024),(.004,-.0024)), ((.004,-.0024),(.004,.0016)), ((.004,.0016),(-.004,.0016)), ((-.004,.0016),(-.004,-.0024)), ((-.0026,.0016),(-.0026,.0028)), ((.0026,.0016),(.0026,.0028)), ((-.0030,-.0004),(-.0014,-.0004)), ((.0014,-.0004),(.0030,-.0004)), ((.0022,-.0012),(.0022,.0004)))]; flat_to(s, 'lamp_battery')
    s = Soup(); L = [(-.0044,.0004), (-.0022,-.0018), (.0018,-.0018), (.0040,.0014), (.0010,.0006), (-.0022,.0006), (-.0044,.0004)]; [bar(s, a, b, .0007, LO, 0., at) for a, b in zip(L, L[1:])]; poly(s, [(.0046+math.cos(t)*.0008, -.0010+math.sin(t)*.0010) for t in (2*math.pi*i/8 for i in range(8))], LO, 0., at); bar(s, (-.0006,.0006), (-.0006,.0020), .0007, LO, 0., at); bar(s, (-.0018,.0020), (.0006,.0020), .0007, LO, 0., at); flat_to(s, 'lamp_oil')
    s = Soup(); ring(s, (0, 0), .0024, .0031, 0, 360, 18, LO, 0., at); [ring(s, (0, 0), .0038, .0045, a-32, a+32, 5, LO, 0., at) for a in (0, 180)]; bar(s, (0, -.0002), (0, .0015), .0008, LO, 0., at); bar(s, (0, -.0014), (0, -.0007), .0008, LO, 0., at); flat_to(s, 'lamp_brake')
def gear_mark(part): s = Soup(); frame(s, 0, 0, LO, .0, .0014, flat, 1.08); flat_to(s, part)
def moving(): needle('needle_big', BIG); needle('needle_small', SMALL*.98, .16, .0019); drum('lcd_drum'); lamps(); gear_mark('gear_mark')
# ---------------------------------------------------------------- radio and heater, seen from the front: y to the right, z up, as they stand in the car
T.MATS['btn'] = (.045,.046,.050)
def radio(s):
    poly(s, [(a, .829+b) for a, b in rounded(.0520, .0105, .0016, 3)], LL)
    for t, y, z, h in (('FM1', -.0400, .8340, .0052), ('101.5', .0030, .8290, .0125), ('ST', .0415, .8342, .0042), ('VOL 12', .0380, .8236, .0040), ('10:45', -.0375, .8240, .0062)): text(s, t, y, z, h, LK)
    for i in range(6): text(s, str(i+1), -.0465+i*.0186, .7950, .0056, LW); text(s, ('AM', 'FM', 'SEEK', 'TAPE', 'CD', 'AUX')[i], -.0465+i*.0186, .7838, .0036, LW)
    text(s, 'PWR  VOL', -.0860, .7960, .0036, LW); text(s, 'TUNE', .0860, .7960, .0036, LW)
def heater(s):
    for j, y in enumerate((-.0745, 0, .0745)):
        z = .7225
        for i in range(11): a = 220-26*i; bar(s, on((y, z), .0262, a), on((y, z), .0305, a), .0019, (LB if i < 5 else LO if i > 5 else LW) if j == 0 else LW)
        text(s, ('TEMP', 'FAN', 'MODE')[j], y, .6935, .0044, LW)
    text(s, 'A/C', -.0372, .6830, .0046, LW); text(s, 'REAR', .0372, .6830, .0046, LW)
def gear_plate(): s = Soup(); a, b, c, d = SHEETS['sheet_g'][3]; s.add([P(a, c, .0005), P(b, c, .0005), P(b, d, .0005), P(a, d, .0005)], [(0,1,2,3)], 'sheet_g'); flat_to(s, 'gears', tuple(N))
def plate():
    s = Soup(); s.add([P(a, b) for a, b in rounded(HW, HH, CUT)], [tuple(range(24))], 'sheet_c'); flat_to(s, 'dash', tuple(N))
    s = Soup(); u, w, a, b = LCD; L = [[P(u+x, w+y, d) for x, y in rounded(a/2+g, b/2+g, max(.0006, .0010+g), 3)] for g, d in ((.0034, 0), (.0030, OUT+.0004), (.0024, OUT+.0010), (.0006, OUT+.0010), (0, OUT+.0004), (0, 0))]; grid(s, [q+q[:1] for q in L], BK); s.to('dash', smooth=True)      # the frame of the display hides the digits above and below
