"""The Calder Coastal: Highway 1 from Millbrook round the coast to Dunmore.   python3 coastal.py WORLDDIR [-n]
Gateways over the road at both ends, route markers for both directions, and boards that tell what happened there. Our own history of a county that does not exist.
Draws the signs (rigit_coast_a.jpg, rigit_coast_b.jpg), writes meshes and odefs, puts them into rigit_world.tobj. Runs after warehouse_site.py, can be run again."""
import sys, os, re, math, json, heapq, pickle, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); RIG = os.path.join(HERE, '..', '..'); MAP = os.path.join(RIG, 'content', 'world')+'/'; WORK = sys.argv[1]; W, N, OFF = 32768., 4097, 50.; PX = W/(N-1); MI = 1609.344
sys.path.insert(0, os.path.join(RIG, 'tools')); from build_places import Mesh
TOP = float(re.search(r'WorldSizeY=(\d+)', open(MAP+'rigit_world.otc').read()).group(1)); H = np.fromfile(MAP+'rigit_world.raw', '<u2').reshape(N, N)/65535.*TOP-OFF; RM = np.load(WORK+'/roadmask.npy') > 0; B = np.load(WORK+'/buildings.npy')
def hs(x, z): x, z = x/PX, z/PX; i, j = int(x), int(z); u, v = x-i, z-j; return float(H[j, i]*(1-u)*(1-v)+H[j, i+1]*u*(1-v)+H[j+1, i]*(1-u)*v+H[j+1, i+1]*u*v)
# ---------------------------------------------------------------- the way from end to end
q = [r for r in pickle.load(open(WORK+'/roads5.pkl', 'rb')) if r['name'] == 'SR-1']; X = [np.array(r['xz'], float) for r in q]; E = [float(np.linalg.norm(np.diff(x, axis=0), axis=1).sum()) for x in X]; P = np.array([p for x in X for p in (x[0], x[-1])]); n = len(P)
s0, s1 = (int(np.argmin(np.hypot(*(P-c).T))) for c in ((17856, 4181), (10112, 27298))); D = np.full(n, 1e18); D[s0] = 0; prev = {}; hq = [(0, s0)]
while hq:
    d, i = heapq.heappop(hq)
    if d > D[i]: continue
    for j, w in [(i ^ 1, E[i//2])]+[(j, np.hypot(*(P[i]-P[j]))*3+.1) for j in range(n) if j != i and np.hypot(*(P[i]-P[j])) < 260]:
        if d+w < D[j]: D[j] = d+w; prev[j] = i; heapq.heappush(hq, (d+w, j))
way = [s1]
while way[-1] != s0: way.append(prev[way[-1]])
way = way[::-1]; L = []; d = 0.                      # pieces in order: points, heights, metres from the start, kind
for a, b in zip(way, way[1:]):
    if b != a ^ 1: continue
    r = q[a//2]; x, y = (X[a//2], np.array(r['y'])) if a % 2 == 0 else (X[a//2][::-1], np.array(r['y'])[::-1]); s = d+np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]; L.append((x, y, s, r)); d = s[-1]
LONG = d; print('%.1f miles' % (LONG/MI))
def at(s):
    x, y, t, r = min(L, key=lambda l: 0 if l[2][0] <= s <= l[2][-1] else min(abs(l[2][0]-s), abs(l[2][-1]-s))); s = min(max(s, t[0]+.1), t[-1]-.1); f = lambda v: np.array([np.interp(v, t, x[:, 0]), np.interp(v, t, x[:, 1])]); a, b = f(max(t[0], s-12)), f(min(t[-1], s+12)); u = (b-a)/np.linalg.norm(b-a)
    c, e = f(max(t[0], s-45)), f(min(t[-1], s+45)); p = f(s); v1, v2 = p-c, e-p; bend = 1-float(v1@v2)/max(1e-6, np.linalg.norm(v1)*np.linalg.norm(v2)); w = r['w'] if np.ndim(r.get('w', 0)) else None; return p, u, float(np.interp(s, t, y)), r['width']/2+r['bwidth'], bend, r, s
T = []
for l in open(MAP+'rigit_world.tobj'):
    p = l.split(',')
    if len(p) >= 7 and re.match(r'\s*[\d.]+$', p[0]) and 'rigit_' in p[6] and not re.search(r'rigit_(bld|det|glow|tunnel|coast)', p[6]): T.append((float(p[0]), float(p[2])))
T = np.array(T)
def free(p, r=5., road=True):
    bx = np.maximum(np.maximum(B[:, 0]-p[0], p[0]-B[:, 1]), 0); bz = np.maximum(np.maximum(B[:, 2]-p[1], p[1]-B[:, 3]), 0); return np.hypot(bx, bz).min() > r and np.hypot(*(T-p).T).min() > r+2 and not (road and RM[int(p[1]/PX+.5), int(p[0]/PX+.5)])
def seek(s, side, out, reach, rise=1.4, r=5.):
    """The best spot near s: beside the road, free, about as high as the road, not in a bend"""
    best = None
    for k in range(-int(reach/15), int(reach/15)+1):
        v = s+k*15
        if not 60 < v < LONG-60: continue
        p, u, y, hw, bend, rd, v = at(v)
        if rd.get('bridge') is not None and np.ndim(rd['bridge']) and len(rd['bridge']) == len(rd['xz']) and np.any(np.asarray(rd['bridge'])[np.argmin(np.hypot(*(np.array(rd['xz'])-p).T))]): continue
        n_ = np.array([-u[1], u[0]])*side; o = p+n_*(hw+out); g = hs(*o)
        if abs(g-y) > rise or g < 1. or not free(o, r): continue
        c = abs(g-y)*2+bend*300+abs(k)*.15
        if best is None or c < best[0]: best = (c, o, g, u, n_, v)
    return best
# ---------------------------------------------------------------- what the boards say: mile, heading, text
BOARDS = [(.35, 'Where it begins', 'In 1926 the county paved the old mail trail from Millbrook to the sea with forty men, nine mules and one steam roller. The roller is still in the lake.'),
    (2.0, 'The mail trail', 'Before the highway the mail came by horse, twice a week if the tide allowed. Riders changed horses near here and sat out the storms.'),
    (5.2, 'The washout of 1938', 'One night in March the sea took half a mile of this road. Neighbors laid planks over the gap. The milk was only two hours late.'),
    (8.2, 'Lookout Cove', 'From this bend the Coast Watch kept an eye on the water for four years. They logged 3,112 ships, 41 whales and not one enemy.'),
    (11.2, 'Ocean Drive', 'Ashburn widened the Coastal to four lanes in 1951. On a summer Sunday it still took an hour to drive five miles of beach.'),
    (14.3, 'The ferry road', 'Until the river bridge opened in 1934 the Coastal stopped right here. A raft took you across, four cars at a time, for a dime.'),
    (17.9, 'Cannery shore', 'Six canneries once stood along this water. A truck left for the city every twenty minutes, day and night, and nobody locked a door.'),
    (20.2, 'The longest tow', 'In 1957 a Southport garage pulled a stalled bus 19 miles to Ashburn, all passengers aboard. They sang the whole way. Nobody paid.'),
    (22.1, 'Pelican Light', 'The lamp on the point burned from 1889 to 1962. Its last keeper, Ada Finch, never learned to drive and never missed a night.'),
    (24.0, 'Cedar cut', 'The road crews found cedar trunks five feet thick across their line. Most of Cedar Point is built from what they pulled out.'),
    (25.7, 'The sand races', 'From 1932 to 1941 cars raced on the beach below at low tide. The record belongs to a bakery van, 94 miles an hour, still loaded.'),
    (27.7, 'Painters mile', 'Half the postcards of this coast were painted from this shoulder. The other half were painted from the bar across the road.'),
    (29.9, 'End of the line', 'Thirty miles from Millbrook the Coastal comes to rest. Most people who get this far turn around and drive it all again.')]
CREAM, BROWN, TEAL, SAND, INK, GOLD = (243, 233, 208), (82, 52, 30), (24, 74, 84), (214, 178, 118), (52, 40, 30), (228, 168, 62)
def font(name, style, px): return ImageFont.truetype(subprocess.run(['fc-match', '-f', '%{file}', f'{name}:style={style}'], capture_output=True, text=True).stdout, px)
def fit(d, t, name, style, w, px):
    while px > 8 and d.textlength(t, font=font(name, style, px)) > w: px -= 1
    return font(name, style, px)
def coastline(d, x, y, w, h, sky=TEAL):
    """Sun over the sea, a headland with pines: the mark of the road"""
    d.rectangle((x, y, x+w, y+h), fill=sky); r = h*.30; cx, cy = x+w*.62, y+h*.56; d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=GOLD); d.rectangle((x, y+h*.60, x+w, y+h), fill=(38, 112, 122)); d.polygon([(x, y+h*.36), (x+w*.16, y+h*.40), (x+w*.30, y+h*.58), (x+w*.44, y+h*.66), (x+w*.34, y+h*.80), (x, y+h*.86)], fill=(40, 54, 38))
    for k, t in ((.05, .30), (.13, .26), (.21, .20)): d.polygon([(x+w*k-h*.07, y+h*.44), (x+w*k+h*.07, y+h*.44), (x+w*k, y+h*(.44-t))], fill=(30, 44, 32))
    for j in range(3):
        L_ = [(x+w*.42+w*.58*i/24, y+h*(.72+.09*j)+math.sin(i*1.05+j)*h*.018) for i in range(25)]; d.line(L_, fill=CREAM, width=max(2, int(h*.014)))
A = Image.new('RGB', (2048, 2048), BROWN); d = ImageDraw.Draw(A); CW, CH = 680, 408
for i, (mile, head, text) in enumerate(BOARDS):
    x, y = (i % 3)*683, (i//3)*409; d.rectangle((x, y, x+CW, y+CH), fill=BROWN); d.rectangle((x+10, y+10, x+CW-10, y+CH-10), fill=CREAM); d.rectangle((x+16, y+16, x+CW-16, y+CH-16), outline=BROWN, width=3); coastline(d, x+28, y+28, 150, 100)
    d.text((x+200, y+28), 'THE CALDER COASTAL', font=font('Archivo Black', 'Regular', 25), fill=TEAL); d.text((x+CW-32, y+28), f'MILE {max(0, int(mile))}', font=font('Archivo Black', 'Regular', 25), fill=BROWN, anchor='ra'); f = fit(d, head, 'Caladea', 'Bold', CW-235, 58); d.text((x+198, y+62), head, font=f, fill=INK)
    px = 37
    while True:
        f = font('Caladea', 'Bold', px); rows = ['']
        for w in text.split(): rows = rows[:-1]+[(rows[-1]+' '+w).strip()] if d.textlength((rows[-1]+' '+w).strip(), font=f) < CW-70 else rows+[w]
        if len(rows)*px*1.24 < CH-175: break
        px -= 1
    for k, t in enumerate(rows): d.text((x+35, y+150+k*px*1.24), t, font=f, fill=INK)
M = Image.new('RGB', (2048, 2048), BROWN); d = ImageDraw.Draw(M); GATE = [('THE CALDER COASTAL', 'MILLBROOK  TO  DUNMORE   ·   30 MILES BY THE SEA   ·   SINCE 1926'), ('WELCOME TO MILLBROOK', 'THE CALDER COASTAL ENDS HERE. OR BEGINS, IF YOU TURN AROUND'), ('THE CALDER COASTAL', 'DUNMORE  TO  MILLBROOK   ·   30 MILES BY THE SEA   ·   SINCE 1926'), ('WELCOME TO DUNMORE', 'THE CALDER COASTAL ENDS HERE. OR BEGINS, IF YOU TURN AROUND')]
for i, (a, b) in enumerate(GATE):
    y = i*344; d.rectangle((0, y, 2047, y+340), fill=TEAL); d.rectangle((14, y+14, 2033, y+326), outline=CREAM, width=7); coastline(d, 40, y+40, 300, 260, (17, 56, 64)); coastline(d, 1708, y+40, 300, 260, (17, 56, 64)); d.text((1024, y+132), a, font=fit(d, a, 'Archivo Black', 'Regular', 1300, 150), fill=CREAM, anchor='mm'); d.text((1024, y+262), b, font=fit(d, b, 'Archivo Black', 'Regular', 1300, 40), fill=GOLD, anchor='mm')
x, y = 0, 1380; d.rectangle((x, y, x+520, y+660), fill=CREAM); d.rectangle((x+14, y+14, x+506, y+646), fill=BROWN); coastline(d, x+34, y+34, 452, 230); d.text((x+260, y+318), 'THE CALDER', font=fit(d, 'THE CALDER', 'Archivo Black', 'Regular', 440, 74), fill=CREAM, anchor='mm'); d.text((x+260, y+392), 'COASTAL', font=fit(d, 'COASTAL', 'Archivo Black', 'Regular', 440, 92), fill=CREAM, anchor='mm')
d.line((x+50, y+452, x+470, y+452), fill=GOLD, width=6); d.text((x+260, y+504), 'HISTORIC HIGHWAY', font=fit(d, 'HISTORIC HIGHWAY', 'Archivo Black', 'Regular', 420, 50), fill=GOLD, anchor='mm'); d.text((x+260, y+586), '1', font=font('Archivo Black', 'Regular', 104), fill=CREAM, anchor='mm')
A.save(MAP+'rigit_coast_a.jpg', quality=90); M.save(MAP+'rigit_coast_b.jpg', quality=90)
open(MAP+'rigit_coastal.material', 'w').write(''.join('material rigit_coast_%s\n{\n  technique\n  {\n    pass\n    {\n      ambient 0.9 0.9 0.9\n      diffuse 0.75 0.75 0.75\n      emissive 0.10 0.10 0.10\n      texture_unit\n      {\n        texture rigit_coast_%s.jpg\n        filtering anisotropic\n        max_anisotropy 8\n      }\n    }\n  }\n}\n' % (k, k) for k in 'ab')+''.join('material rigit_coast_%s\n{\n  technique\n  {\n    pass\n    {\n      ambient %.3f %.3f %.3f\n      diffuse %.3f %.3f %.3f\n    }\n  }\n}\n' % (k, *c, *c) for k, c in dict(stone=(.50, .45, .38), stone2=(.42, .38, .33), cap=(.62, .58, .50), timber=(.34, .22, .13), iron=(.13, .14, .15), glass=(.95, .80, .48)).items()))
# ---------------------------------------------------------------- shapes. +x is where it looks; seen from there +z is left
def pic(m, mat, x, y0, y1, z0, z1, uv, back=False):
    """A picture on a plane across x; z0 left, z1 right as seen from +x (from behind: the other way round)"""
    u0, v0, u1, v1 = uv; vs, fs = m.sub.setdefault(mat, ([], [])); k = len(vs); s = -1 if back else 1; vs += [((x, y0, z0*s), (s, 0, 0), (u0, v1)), ((x, y0, z1*s), (s, 0, 0), (u1, v1)), ((x, y1, z1*s), (s, 0, 0), (u1, v0)), ((x, y1, z0*s), (s, 0, 0), (u0, v0))]; fs += [(k, k+1, k+2), (k, k+2, k+3)]
def odef(name, boxes): open(MAP+name+'.odef', 'w').write('\n'.join([name+'.mesh', '1, 1, 1', 'standard']+[t for b in boxes for t in ('beginbox', 'boxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f' % b, 'stdfriction concrete', 'endbox')]+['end'])+'\n')
for i in range(len(BOARDS)):                        # a board on two timber posts under a little roof
    m = Mesh(); [m.box('rigit_coast_timber', -.09, .09, -1.2, 2.55, z-.09, z+.09) for z in (-1.42, 1.42)]; m.box('rigit_coast_timber', -.05, .045, .78, 2.38, -1.33, 1.33); x, y = (i % 3)*683, (i//3)*409; pic(m, 'rigit_coast_a', .05, .82, 2.34, 1.27, -1.27, (x/2048, y/2048, (x+CW)/2048, (y+CH)/2048))
    m.quad('rigit_coast_timber', (-.34, 2.50, -1.75), (-.34, 2.50, 1.75), (0, 2.78, 1.75), (0, 2.78, -1.75)); m.quad('rigit_coast_timber', (.34, 2.50, 1.75), (.34, 2.50, -1.75), (0, 2.78, -1.75), (0, 2.78, 1.75)); m.quad('rigit_coast_timber', (.34, 2.47, -1.75), (.34, 2.47, 1.75), (-.34, 2.47, 1.75), (-.34, 2.47, -1.75))
    for z, s in ((1.75, 1), (-1.75, -1)): t = [(.34, 2.49, z), (0, 2.78, z), (-.34, 2.49, z)]; m.quad('rigit_coast_timber', *(t if s > 0 else t[::-1]))
    [m.box('rigit_coast_stone', -.24, .24, -1., .22, z-.24, z+.24) for z in (-1.42, 1.42)]; m.write(MAP+f'rigit_coast_board_{i}.mesh'); odef(f'rigit_coast_board_{i}', [(-.12, .12, 0, 2.5, -1.5, -1.3), (-.12, .12, 0, 2.5, 1.3, 1.5)])
m = Mesh(); m.box('rigit_coast_timber', -.07, .07, -1.2, 2.95, -.07, .07); m.box('rigit_coast_iron', -.005, .075, 1.62, 2.93, -.515, .515); pic(m, 'rigit_coast_b', .08, 1.64, 2.91, .5, -.5, (0, 1380/2048, 520/2048, 2040/2048)); m.write(MAP+'rigit_coast_marker.mesh'); odef('rigit_coast_marker', [])
def gate(name, span, front, back):
    m = Mesh(); boxes = []
    for s in (-1, 1):
        z = s*span; m.box('rigit_coast_stone2', -1.05, 1.05, -2.2, .55, z-1.05, z+1.05); m.box('rigit_coast_cap', -1.10, 1.10, .55, .68, z-1.10, z+1.10)
        for k in range(8): e = .86-.012*k-(.03 if k % 2 else 0); m.box('rigit_coast_stone' if k % 2 == 0 else 'rigit_coast_stone2', -e, e, .68+k*.66, .68+(k+1)*.66, z-e, z+e)
        m.box('rigit_coast_cap', -1.0, 1.0, 5.96, 6.16, z-1.0, z+1.0); m.box('rigit_coast_cap', -.72, .72, 6.16, 6.30, z-.72, z+.72); m.box('rigit_coast_iron', -.24, .24, 6.30, 6.36, z-.24, z+.24); m.box('rigit_coast_glass', -.17, .17, 6.36, 6.82, z-.17, z+.17); m.box('rigit_coast_iron', -.25, .25, 6.82, 6.90, z-.25, z+.25); m.box('rigit_coast_iron', -.10, .10, 6.90, 7.04, z-.10, z+.10); boxes.append((-1.05, 1.05, -2., 6.3, z-1.05, z+1.05))
    L_ = span-.7
    for y0, y1, e in ((5.18, 5.34, .16), (7.42, 7.58, .14)): m.box('rigit_coast_timber', -e, e, y0, y1, -L_ if y0 < 6 else -L_*.66, L_ if y0 < 6 else L_*.66)                 # two beams, the board between them, struts
    w = min(5.35, L_*.66); m.box('rigit_coast_iron', -.07, .07, 5.40, 7.38, -w-.06, w+.06); h = w*2*340/2048/2; c = 6.39; h = min(h, .95); w_ = h*2048/340
    pic(m, 'rigit_coast_b', .085, c-h, c+h, w_, -w_, (0, front*344/2048, 1, (front*344+340)/2048)); pic(m, 'rigit_coast_b', -.085, c-h, c+h, w_, -w_, (0, back*344/2048, 1, (back*344+340)/2048), True)
    for s in (-1, 1): m.box('rigit_coast_timber', -.10, .10, 5.30, 7.44, s*(w+.14)-.10, s*(w+.14)+.10)
    m.write(MAP+name+'.mesh'); odef(name, boxes+[(-.2, .2, 5.18, 7.6, -L_, L_)])
# ---------------------------------------------------------------- where they go
out = []; yaw = lambda n: math.degrees(math.atan2(-n[1], n[0])); put = lambda p, y, n, name: out.append('%.2f, %.2f, %.2f, 0, %.2f, 0, %s %s_%d' % (p[0], y+OFF, p[1], yaw(n), name, name, len(out)))
for name, a, b, way_, f, k in (('rigit_coast_gate_m', 90, 700, 1, 0, 1), ('rigit_coast_gate_d', LONG-700, LONG-90, -1, 2, 3)):       # the picture in front is the one you see on your way out of town
    best = None
    for s in np.arange(a, b, 10.):
        p, u, y, hw, bend, rd, v = at(s); n_ = np.array([-u[1], u[0]]); span = hw+2.1; o = [p+n_*t*span for t in (1, -1)]; g = [hs(*t) for t in o]
        if not all(free(t, 3.5, False) for t in o): continue
        c = bend*400+sum(abs(t-y) for t in g)*2+abs(s-(a if way_ > 0 else b))/250
        if best is None or c < best[0]: best = (c, p, u, y, span, v)
    c, p, u, y, span, v = best; gate(name, span, f, k); put(p, y, -u*way_, name); print(name, p.round(), 'mile %.2f' % (v/MI), 'span %.1f' % span, 'cost %.2f' % c)
used = []
for i, (mile, head, _) in enumerate(BOARDS):
    b = min((t for side in (1, -1) for t in [seek(mile*MI, side, 3.6, 700)] if t), key=lambda t: t[0], default=None)
    if not b: print('no place for', head); continue
    _, o, g, u, n_, v = b; put(o, g, -n_, f'rigit_coast_board_{i}'); used.append(v); print('%-22s mile %.2f  %s' % (head, v/MI, o.round()))
for side, way_ in ((1, 1), (-1, -1)):              # right of the road for both directions: with z to the south a right turn of the way is +90 degrees here
    for s in np.arange(1100 if side > 0 else 1900, LONG-600, 1750.):
        b = seek(s, side, 2.3, 400, 1.2, 3.)
        if not b or any(abs(b[5]-t) < 90 for t in used): continue
        _, o, g, u, n_, v = b; put(o, g, -u*way_, 'rigit_coast_marker'); used.append(v)
print(sum('marker' in t for t in out), 'markers')
if '-n' not in sys.argv: t = [l for l in open(MAP+'rigit_world.tobj').read().rstrip('\n').split('\n') if 'rigit_coast_' not in l]; open(MAP+'rigit_world.tobj', 'w').write('\n'.join(t+out)+'\n')
