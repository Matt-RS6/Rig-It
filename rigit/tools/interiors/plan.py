"""A floor plan: rooms, holes in their walls, furniture that never stands in the way. Frame of a unit: x along the street, z inwards from the
front wall (z = 0 is the outside of the facade), y up from the floor. Everything ends up as flat rectangles, pieces of the kit and boxes to bump into."""
import math, random
import numpy as np
from scipy import ndimage
from kit import KIT, STEPS, RUN, RISE
# surfaces: colour, second colour, pattern (0 plain, 1 planks, 2 tiles, 3 carpet, 4 brick)
SURF = {k: v for k, v in dict(oakfloor=((.56,.39,.23), (.50,.34,.19), 1), pinefloor=((.70,.54,.35), (.64,.48,.30), 1), darkfloor=((.36,.24,.16), (.31,.20,.13), 1), checker=((.86,.86,.82), (.20,.20,.22), 2), tiles=((.80,.82,.80), (.74,.77,.76), 2), redtiles=((.62,.30,.22), (.56,.26,.19), 2), greytiles=((.60,.61,.61), (.55,.56,.57), 2), bluetiles=((.72,.80,.84), (.60,.72,.80), 2), beigecarpet=((.66,.58,.46), (.62,.54,.43), 3), greencarpet=((.28,.38,.30), (.25,.35,.27), 3), redcarpet=((.50,.18,.17), (.46,.16,.15), 3), greycarpet=((.46,.47,.50), (.43,.44,.47), 3), bluecarpet=((.24,.32,.46), (.22,.29,.43), 3),
    slab=((.55,.55,.53), (.51,.51,.50), 3), dirt=((.44,.34,.24), (.40,.31,.21), 3), lino=((.74,.70,.60), (.70,.66,.56), 2),
    cream=((.88,.81,.68), None, 0), white=((.90,.89,.85), None, 0), sage=((.68,.75,.62), None, 0), paleblue=((.66,.75,.82), None, 0), peach=((.90,.72,.58), None, 0), mustard=((.84,.70,.40), None, 0), grey=((.70,.71,.71), None, 0), rose=((.80,.62,.60), None, 0), mint=((.70,.84,.76), None, 0), brickw=((.58,.30,.23), (.52,.26,.20), 4), panel=((.50,.34,.20), (.45,.30,.17), 1), logs=((.60,.43,.26), (.52,.36,.21), 1), sheetm=((.62,.65,.67), None, 0), conc=((.60,.59,.57), None, 0), marble=((.84,.83,.80), (.76,.75,.72), 2), darkwood=((.30,.19,.12), (.26,.16,.10), 1), barnw=((.52,.24,.18), (.47,.21,.16), 1),
    trim=((.92,.91,.87), None, 0), ceil=((.90,.89,.85), None, 0), ceilt=((.86,.86,.84), (.82,.82,.80), 2), beams=((.42,.29,.18), (.37,.25,.15), 1), steelroof=((.50,.52,.54), None, 0), dark=((.16,.16,.18), None, 0), jamb=((.84,.82,.76), None, 0), night=((.10,.12,.16), None, 0),
    # only sold in stores: paint, striped (5) and checked (6) paper, floors
    navyw=((.20,.27,.42), None, 0), forest=((.24,.38,.29), None, 0), wine=((.46,.18,.20), None, 0), charcoal=((.27,.28,.30), None, 0), lilac=((.72,.66,.80), None, 0), lemon=((.93,.86,.55), None, 0),
    str_blue=((.80,.86,.91), (.55,.68,.80), 5), str_green=((.86,.89,.80), (.60,.72,.58), 5), str_red=((.91,.84,.78), (.72,.38,.34), 5), str_gold=((.92,.87,.72), (.80,.66,.40), 5), chk_blue=((.86,.89,.92), (.52,.62,.76), 6), chk_red=((.92,.88,.82), (.74,.36,.32), 6), chk_green=((.88,.90,.84), (.50,.63,.50), 6),
    greyplank=((.56,.54,.51), (.50,.48,.46), 1), cherry=((.50,.22,.15), (.44,.18,.12), 1), blacktile=((.18,.18,.20), (.14,.14,.16), 2), rosecarpet=((.68,.45,.46), (.64,.42,.43), 3)).items()}
SN = list(SURF); STEX = {**{k: 'plaster' for k in SURF}, **{k: ('plaster', 'plank', 'tile', 'carpet', 'brick', 'plain', 'plain')[v[2]] for k, v in SURF.items()}, **dict(slab='concrete', conc='concrete', dirt='carpet', sheetm='sheet', steelroof='sheet', marble='marble', trim='plain', jamb='plain', dark='plain', night='plain')}
HOUSE, SHOPF, SLIDE, SWING, ROLL, BARN, WINDOW, STAIN, PORCH = 1, 2, 3, 4, 5, 6, 7, 8, 9          # PORCH: no door, only a sheet that hides the old front wall behind a porch
R4 = (lambda x, z: (x, z), lambda x, z: (z, -x), lambda x, z: (-x, -z), lambda x, z: (-z, x)); SIDE_K = dict(f=0, l=1, b=2, r=3)
IW = .12
class Plan:
    def __init__(s, seed, given=None):
        """given: windows and doors that somebody else has made, [(side, where the wall is, from, to, sill, top)]. cutf, cutc: holes in the floor and in the ceiling, for stairs"""
        s.given = given; s.r = random.Random(seed); s.rooms = []; s.props = []; s.pts = []; s.lamps = []; s.opens = []; s.rects = []; s.keep = []; s.extra = []; s.links = []; s.thru = []; s.levels = [(0., s)]; s.cutf = []; s.cutc = []; s.block = []
    def room(s, x0, x1, z0, z1, h, floor='oakfloor', wall='cream', ceil='ceil', wains=None, lamps=None):
        s.rooms.append(dict(b=(x0, x1, z0, z1), h=h, floor=floor, wall=wall, ceil=ceil, wains=wains, holes=dict(f=[], b=[], l=[], r=[]))); k = len(s.rooms)-1
        for sd, at, a, b, y0, y1 in s.given or ():
            if abs(dict(f=z0, b=z1, l=x0, r=x1)[sd]-at) < .05 and (a > (x0 if sd in 'fb' else z0)-.01) and b < (x1 if sd in 'fb' else z1)+.01:
                s.rooms[k]['holes'][sd].append((a, b, y0, y1)); y0 < .1 and s._zone(k, sd, (a+b)/2, b-a, 1.1)
        nx, nz = lamps if lamps else (max(1, round((x1-x0)/5.5)), max(1, round((z1-z0)/5.5)))
        for i in range(nx):
            for j in range(nz): s.lamps.append((x0+(x1-x0)*(i+.5)/nx, h-.12, z0+(z1-z0)*(j+.5)/nz))
        return k
    def link(s, i, j, c=None, w=.95, top=2.1):
        """a doorway between two rooms that lie side by side"""
        a, b = s.rooms[i]['b'], s.rooms[j]['b']; top = min(top, s.rooms[i]['h'], s.rooms[j]['h'])
        for si, sj, d, lo, hi in (('r', 'l', b[0]-a[1], max(a[2], b[2]), min(a[3], b[3])), ('l', 'r', a[0]-b[1], max(a[2], b[2]), min(a[3], b[3])), ('b', 'f', b[2]-a[3], max(a[0], b[0]), min(a[1], b[1])), ('f', 'b', a[2]-b[3], max(a[0], b[0]), min(a[1], b[1]))):
            if -.01 < d < .8 and hi-lo > w+.1:
                c_ = (lo+hi)/2 if c is None else min(max(c, lo+w/2+.08), hi-w/2-.08); h = (c_-w/2, c_+w/2, 0, top); s.rooms[i]['holes'][si].append(h); s.rooms[j]['holes'][sj].append(h); s.links.append((i, si, j, sj, h))
                for k, sd in ((i, si), (j, sj)): s._zone(k, sd, c_, w, .75)
                return True
        raise ValueError('rooms do not touch')
    def _zone(s, k, side, c, w, d):
        x0, x1, z0, z1 = s.rooms[k]['b']; s.keep.append({'f': (c-w/2, c+w/2, z0, z0+d), 'b': (c-w/2, c+w/2, z1-d, z1), 'l': (x0, x0+d, c-w/2, c+w/2), 'r': (x1-d, x1, c-w/2, c+w/2)}[side])
    def out(s, k, side, kind, c, w, y0, y1, var=0, plane=0., free=1.1):
        """a way out or a window. plane: where the outside of the wall is"""
        s.rooms[k]['holes'][side].append((c-w/2, c+w/2, y0, y1)); s.opens.append((kind, side, c, w, y0, y1, var, plane, k))
        if y0 < .3 and free: s._zone(k, side, c, w if kind != SHOPF else w*.3, free) if kind != SHOPF else None
        if kind == SHOPF: a, b = shop_door(c, w, var); s._zone(k, side, (a+b)/2, b-a+.3, 1.3)
    def porch(s, k, w, h): s.opens.append((PORCH, 'f', 0, w, 0, h, 0, 0., k))
    def windows(s, k, side, n=1, w=1.1, y0=.75, y1=2.2, margin=.9, kind=WINDOW):
        if s.given is not None: return
        x0, x1, z0, z1 = s.rooms[k]['b']; a, b = (x0, x1) if side in 'fb' else (z0, z1); L = b-a
        for i in range(n):
            c = a+L*(i+.5)/n
            if all(c+w/2+.25 < h[0] or c-w/2-.25 > h[1] for h in s.rooms[k]['holes'][side]) and c-w/2 > a+.2 and c+w/2 < b-.2: s.out(k, side, kind, c, w, y0, y1, 0, None)
    def _rect(s, name, x, z, k):
        p = KIT[name]; a, b = R4[k](p['lo'][0], p['lo'][2]), R4[k](p['hi'][0], p['hi'][2]); return (x+min(a[0], b[0]), x+max(a[0], b[0]), z+min(a[1], b[1]), z+max(a[1], b[1]))
    def _ok(s, q, room, top, flat=False, gap=.03):
        x0, x1, z0, z1 = s.rooms[room]['b']
        if q[0] < x0-.005 or q[1] > x1+.005 or q[2] < z0-.005 or q[3] > z1+.005: return False
        if flat: return True
        hit = lambda a, b, g: a[0] < b[1]+g and a[1] > b[0]-g and a[2] < b[3]+g and a[3] > b[2]-g
        return not any(hit(q, b, 0) for b in s.keep) and not any(hit(q, b, gap) for b in s.rects) and not any(hit(q, b, 0) for b in s.block)
    def pick(s, name):
        n = KIT[name]['var']; v = s.r.randrange(n) if n > 1 else 0; return name+(str(v) if v else '')
    def wall(s, room, side, name, at=None, gap=.03, high=None):
        """against a wall; at: 0..1 along it (the nearest free place), None: anywhere"""
        name = s.pick(name); p = KIT[name]; k = SIDE_K[side]; x0, x1, z0, z1 = s.rooms[room]['b']; a, b = (x0, x1) if side in 'fb' else (z0, z1); hw = (p['hi'][0]-p['lo'][0])/2; m = (p['hi'][0]+p['lo'][0])/2; low, top = (p['lo'][1], p['hi'][1])
        if b-a < 2*hw: return False
        L = [a+hw+.01+i*.1 for i in range(int((b-a-2*hw-.01)/.1)+1)]+[b-hw-.01]; t = s.r.uniform(a, b) if at is None else a+(b-a)*at; L.sort(key=lambda c: abs(c-t))
        for c in L:
            if any(c-hw < h[1]+.04 and c+hw > h[0]-.04 and top > h[2] and low < h[3] for h in s.rooms[room]['holes'][side]): continue
            sh = {0: -m, 1: m, 2: m, 3: -m}[k]; x, z = {'f': (c+sh, z0), 'b': (c+sh, z1), 'l': (x0, c+sh), 'r': (x1, c+sh)}[side]; q = s._rect(name, x, z, k)
            if low > 1.: q2 = q; ok = not any(q[0] < r[1]+.12 and q[1] > r[0]-.12 and q[2] < r[3]+.12 and q[3] > r[2]-.12 for r in s.extra+[s._rect(n_, a_, b_, k_) for n_, a_, b_, k_ in s.props if KIT[n_]['hi'][1] > low+.1 and KIT[n_]['lo'][1] < 1.])
            else: ok = s._ok(q, room, top, gap=gap)
            if ok: s._add(name, x, z, k, q, low > 1.); return (x, z, k)
        return False
    def mid(s, room, name, x, z, k=0, flat=False, gap=.03):
        name = s.pick(name); q = s._rect(name, x, z, k)
        if not s._ok(q, room, 1, flat, gap): return False
        s._add(name, x, z, k, q, flat); return (x, z, k)
    def _add(s, name, x, z, k, q, nohit): s.props.append((name, x, z, k)); (s.extra if nohit else s.rects).append(q)
    def pt(s, kind, x, z, yaw): s.pts.append((kind, x, z, yaw))
    # ---------------------------------------------------------------- more than one floor
    def stack(s, q, y, hole):
        """q: the plan of the floor above, y its height, hole (x0, x1, z0, z1): where the stairs come through"""
        s.levels[-1][1].cutc.append(hole); q.cutf.append(hole); s.levels.append((y, q)); s.seams = getattr(s, 'seams', [])+[(s.levels[-2][0]+s.levels[-2][1].rooms[0]['h'], y, hole)]
    def whole(s):
        """all floors as one: rectangles, boxes, furniture (name, x, y, z, turn), lamps, openings, points and rooms"""
        Q, X, P, L, O, T, R = [], [], [], [], [], [], []
        for y, q in s.levels:
            a, b = q.walls(); Q += [(o, pl+(y if o in (2, 3) else 0), u0, u1, *((v0, v1) if o in (2, 3) else (v0+y, v1+y)), m) for o, pl, u0, u1, v0, v1, m in a]; X += [(*c[:2], c[2]+y, c[3]+y, *c[4:]) for c in b]; P += [(n, x, y, z, k) for n, x, z, k in q.props]; L += [(x, h+y, z) for x, h, z in q.lamps]
            O += [(kd, sd, c, w, y0+y, y1+y, var, dict(f=q.rooms[k]['b'][2], b=q.rooms[k]['b'][3], l=q.rooms[k]['b'][0], r=q.rooms[k]['b'][1])[sd], plane) for kd, sd, c, w, y0, y1, var, plane, k in q.opens]; T += [(k, x, y, z, a_) for k, x, z, a_ in q.pts]; R += [(*r['b'], r['h'], y) for r in q.rooms]
        X += getattr(s, 'boxes', [])
        for y0, y1, (a, b, c, d) in getattr(s, 'seams', []): Q += [(0, a, c, d, y0, y1, 'trim'), (1, b, c, d, y0, y1, 'trim'), (4, c, a, b, y0, y1, 'trim'), (5, d, a, b, y0, y1, 'trim')]
        return Q, X, P, L, O, T, R
    # ---------------------------------------------------------------- results
    def walls(s):
        """(orientation, plane, a0, a1, y0, y1, surface): 0 looks +x, 1 -x, 2 up, 3 down, 4 +z, 5 -z"""
        Q = []; B = []; ex = dict(f=0., b=0., l=0., r=0.)
        for k, r in enumerate(s.rooms):
            x0, x1, z0, z1 = r['b']; h = r['h']; Q += [(2, 0., *c, r['floor']) for c in cut([(x0, x1, z0, z1)], s.cutf)]+[(3, h, *c, r['ceil']) for c in cut([(x0, x1, z0, z1)], s.cutc)]
            for sd, o, pl, a, b in (('f', 4, z0, x0, x1), ('b', 5, z1, x0, x1), ('l', 0, x0, z0, z1), ('r', 1, x1, z0, z1)):
                H = sorted(r['holes'][sd]); H = [q for q in H]; bands = [(0, h, r['wall'])] if not r['wains'] else [(0, .95, r['wains']), (.95, h, r['wall'])]
                def solidpart(u0, u1, v0, v1):
                    if u1-u0 < 1e-3 or v1-v0 < 1e-3: return
                    for y0, y1, m in bands:
                        q0, q1 = max(v0, y0), min(v1, y1)
                        if q1-q0 > 1e-3: Q.append((o, pl, u0, u1, q0, q1, m))
                    B.append((sd, pl, u0, u1, v0, v1))
                u = a
                for h0, h1, y0, y1 in H: solidpart(u, h0, 0, h); solidpart(h0, h1, 0, y0); solidpart(h0, h1, y1, h); u = h1
                solidpart(u, b, 0, h)
                for h0, h1, y0, y1 in ([(a, a, 0, 0)] if not H else [(q[0], q[1], q[2], q[3]) for q in H if q[2] < .1]): pass
                u = a                                        # skirting board
                for h0, h1, y0, y1 in [q for q in H if q[2] < .1]+[(b, b, 0, 0)]:
                    if h0-u > .05 and r['floor'] not in ('slab', 'dirt'): Q.append((o, pl+(.012 if o in (0, 4) else -.012), u, h0, 0, .10, 'trim'))
                    u = h1
        for i, si, j, sj, (a, b, y0, y1) in s.links:             # the thickness of a wall seen in a doorway
            r0, r1 = s.rooms[i]['b'], s.rooms[j]['b']; p0, p1 = sorted((dict(f=r0[2], b=r0[3], l=r0[0], r=r0[1])[si], dict(f=r1[2], b=r1[3], l=r1[0], r=r1[1])[sj])); Q += s.reveal(si, p0, p1, a, b, y0, y1, 'trim')
        for q in s.thru: Q += s.reveal(*q, 'trim')               # a hole into something that isn't in this plan
        for kind, sd, c, w, y0, y1, var, plane, k in s.opens:
            if kind == PORCH: continue
            b = s.rooms[k]['b']; inner = dict(f=b[2], b=b[3], l=b[0], r=b[1])[sd]; outer = plane if plane is not None else inner+(-.16 if sd in 'fl' else .16); Q += s.reveal(sd, *sorted((inner, outer)), c-w/2, c+w/2, y0, y1, 'jamb')
        # boxes: walls are IW thick, outwards from each room
        X = []
        for sd, pl, u0, u1, v0, v1 in B:
            t = IW; q = {'f': (u0, u1, v0, v1, pl-t, pl), 'b': (u0, u1, v0, v1, pl, pl+t), 'l': (pl-t, pl, v0, v1, u0, u1), 'r': (pl, pl+t, v0, v1, u0, u1)}[sd]
            if not any(all(abs(a-b) < .02 for a, b in zip(q, p)) for p in X): X.append(q)
        return Q, X
    @staticmethod
    def reveal(sd, p0, p1, a, b, y0, y1, m):
        if sd in 'fb': return [(0, a, p0, p1, y0, y1, m), (1, b, p0, p1, y0, y1, m), (3, y1, a, b, p0, p1, m), (2, y0, a, b, p0, p1, m)]
        return [(4, a, p0, p1, y0, y1, m), (5, b, p0, p1, y0, y1, m), (3, y1, p0, p1, a, b, m), (2, y0, p0, p1, a, b, m)]
    def hitboxes(s):
        o = []
        for name, x, z, k in s.props:
            for b in KIT[name]['hit']:
                a, c = R4[k](b[0], b[4]), R4[k](b[1], b[5]); o.append((x+min(a[0], c[0]), x+max(a[0], c[0]), b[2], b[3], z+min(a[1], c[1]), z+max(a[1], c[1])))
        return o
    def _stuck(s, start):
        """the first place nobody can get to, or None"""
        if True:
            g = .15; b = np.array([r['b'] for r in s.rooms]); X0, Z0 = b[:, 0].min()-.5, b[:, 2].min()-.5; nx, nz = int((b[:, 1].max()+.5-X0)/g)+1, int((b[:, 3].max()+.5-Z0)/g)+1; free = np.zeros((nz, nx), bool); R = .27
            def fill(x0, x1, z0, z1, v): i0, i1, j0, j1 = [int(math.ceil((q-o)/g)) for q, o in ((x0, X0), (x1, X0), (z0, Z0), (z1, Z0))]; free[max(j0, 0):max(j1, 0), max(i0, 0):max(i1, 0)] = v
            for x0, x1, z0, z1 in b: fill(x0+R, x1-R, z0+R, z1-R, True)
            for i, si, j, sj, (u, v, _, _) in s.links: q, p = s.rooms[i]['b'], s.rooms[j]['b']; e0, e1 = sorted((dict(f=q[2], b=q[3], l=q[0], r=q[1])[si], dict(f=p[2], b=p[3], l=p[0], r=p[1])[sj])); fill(*((u+R, v-R, e0-R-.1, e1+R+.1) if si in 'fb' else (e0-R-.1, e1+R+.1, u+R, v-R)), True)
            H = s.hitboxes()+[(a_, b_, 0, 1., c_, d_) for a_, b_, c_, d_ in s.block]
            for q in H:
                if q[2] < 1.7 and q[3] > .35: fill(q[0]-R, q[1]+R, q[4]-R, q[5]+R, False)
            lab, n = ndimage.label(free); at = lambda x, z: lab[min(max(int(round((z-Z0)/g)), 0), nz-1), min(max(int(round((x-X0)/g)), 0), nx-1)]; near = lambda x, z: {at(x+a*g, z+c*g) for a in (-2, -1, 0, 1, 2) for c in (-2, -1, 0, 1, 2)}-{0}; me = near(*start)
            bad = None
            for k, (x0, x1, z0, z1) in enumerate(b):
                i0, i1, j0, j1 = int((x0-X0)/g), int((x1-X0)/g), int((z0-Z0)/g), int((z1-Z0)/g); q = lab[j0:j1+1, i0:i1+1]; tot = (q > 0).sum(); mine = sum((q == m).sum() for m in me)
                if mine < max(4, .5*tot): bad = (x0, x1, z0, z1); break
            if bad is None:
                for kind, x, z, _ in s.pts:
                    if kind != 'clerk' and not (near(x, z) & me): bad = (x-1.6, x+1.6, z-1.6, z+1.6); break
            return bad
    def reach(s, start):
        """can you get from the front door into every room, and to every counter? Drops what is in the way: the smallest thing that helps"""
        while True:
            bad = s._stuck(start)
            if bad is None: return True
            size = lambda i: (s.props[i][0][:4] in ('kitc', 'bed2', 'bed1'), (KIT[s.props[i][0]]['hi'][0]-KIT[s.props[i][0]]['lo'][0])*(KIT[s.props[i][0]]['hi'][2]-KIT[s.props[i][0]]['lo'][2]))
            c = sorted((i for i, (n_, x, z, k) in enumerate(s.props) if KIT[n_]['hit'] and bad[0]-.3 < x < bad[1]+.3 and bad[2]-.3 < z < bad[3]+.3 and n_ not in ('till', 'reception', 'bar', 'flight', 'flight_up', 'railing')), key=size)
            if not c: return False
            for i in c:
                q = s.props.pop(i)
                if s._stuck(start) != bad: break
                s.props.insert(i, q)
            else: q = s.props.pop(c[-1])
            if q[0][:3] == 'bed':                            # nobody sleeps where no bed is
                t = min((p for p in s.pts if p[0] == 'sleep'), key=lambda p: math.hypot(p[1]-q[1], p[2]-q[2]), default=None)
                if t: s.pts.remove(t)
def cut(R, Q):                                              # rectangles left of R when all of Q are taken out
    for q in Q:
        o = []
        for x0, x1, z0, z1 in R:
            a, b, c, d = max(x0, q[0]), min(x1, q[1]), max(z0, q[2]), min(z1, q[3])
            if a >= b or c >= d: o.append((x0, x1, z0, z1)); continue
            o += [r for r in ((x0, a, z0, z1), (b, x1, z0, z1), (a, b, z0, c), (a, b, d, z1)) if r[1]-r[0] > .02 and r[3]-r[2] > .02]
        R = o
    return R
def shop_door(c, w, var):
    """where the door is in the picture of a shop front; seen from outside, left is +x"""
    a, b = ((.41, .595), (.752, .932))[var % 2]; return c+w/2-b*w, c+w/2-a*w
