"""What is behind which door. Every function gets rounded sizes and returns a Plan; bake.py finds the sizes and puts the plans down.
Frame: the front door (or the middle of the shop) at x = 0, z = 0 the outside of the front wall. a: how far the inside goes to -x, b: to +x, d: depth."""
from plan import *
T = .20
FLOORS_H = ('oakfloor', 'pinefloor', 'darkfloor', 'beigecarpet', 'greencarpet', 'greycarpet', 'redcarpet'); WALLS_H = ('cream', 'white', 'sage', 'paleblue', 'peach', 'mustard', 'rose')
def door(p, room, kind, w, top, var=0, plane=0.): p.out(room, 'f', kind, 0, w, 0, top, var, plane)
def art(p, k, n=2, sides='lrb'):
    for _ in range(n): p.wall(k, p.r.choice(sides), 'picture')
# ---------------------------------------------------------------- homes
def closet(p, *K):
    """in the first room that has a wall for it, out of the way"""
    for k in K:
        for q in ('b', 'l', 'r', 'f'):
            for at in (.03, .97, .5):
                if p.wall(k, q, 'closet', at): return True
    return False
def living(p, k, tight=False, nap=False):
    r = p.r; x0, x1, z0, z1 = p.rooms[k]['b']; W, D = x1-x0, z1-z0; s = r.choice('lr') if W > 3.6 else 'b'
    if r.random() < .22 and W > 3.4: p.wall(k, s, 'fireplace', .5)
    else: p.wall(k, s, 'tv', .5)
    o = {'l': 'r', 'r': 'l', 'b': 'f'}[s]; got = p.wall(k, o, 'sofa', .5) or p.wall(k, 'b', 'sofa', .5) or p.wall(k, o, 'armchair', .5)
    if nap and got: x, z, kk = got; dx, dz = R4[kk](0, 1.4); p.pt('sleep', *_in(p, k, x+dx, z+dz), kk*90)      # no bed on this floor: the sofa
    if not tight:
        cx, cz = (x0+x1)/2, (z0+z1)/2; p.mid(k, 'rug', cx, cz, r.choice((0, 1)) if min(W, D) > 2.6 else 0, True) if W > 3 and D > 2.4 else None
        if W > 3.8: p.mid(k, 'coffee_table', cx+(.35 if o == 'r' else -.35), cz, 1)
        p.wall(k, r.choice('lrb'), 'armchair'); p.wall(k, r.choice('lrb'), 'bookshelf'); 
        if W*D > 18: p.wall(k, 'b', 'dresser')
    p.mid(k, 'floor_lamp', x0+.3, z1-.3) or p.mid(k, 'floor_lamp', x1-.3, z1-.3); p.mid(k, 'plant', x1-.35, z0+.4) or p.mid(k, 'plant', x0+.35, z0+.4); p.wall(k, r.choice('lr'), 'coats', .1); art(p, k)
    if got: p.pt('host', cx if not tight else (x0+x1)/2, cz if not tight else (z0+z1)/2, 180)
def kitchen(p, k, table=True):
    x0, x1, z0, z1 = p.rooms[k]['b']; s = p.r.choice('lr') if z1-z0 > 3.3 else 'b'
    o = 'l' if s == 'r' else 'r'; put = lambda n: p.wall(k, 'b', n, .3) or p.wall(k, s, n, .5) or p.wall(k, o, n, .5)
    if not put('kitchen'):                                  # a worktop matters more than a side window
        for q in (s, o):
            for e in [e for e in p.opens if e[8] == k and e[1] == q and e[0] == WINDOW]: p.opens.remove(e); p.rooms[k]['holes'][q].remove((e[2]-e[3]/2, e[2]+e[3]/2, e[4], e[5]))
        put('kitchen') or put('kitchenette')
    for n in ('stove', 'fridge'): p.wall(k, 'b', n, .9) or p.wall(k, s, n, .8) or p.wall(k, 'l', n) or p.wall(k, 'r', n)
    if table: p.mid(k, 'dining', (x0+x1)/2, z0+(z1-z0)*.42, 0) or p.mid(k, 'dining', (x0+x1)/2, z0+(z1-z0)*.35, 1) or p.mid(k, 'cafe_table', (x0+x1)/2, (z0+z1)/2)
    art(p, k, 1)
def bedroom(p, k, big=True):
    x0, x1, z0, z1 = p.rooms[k]['b']; s = p.r.choice('lrb'); got = False
    for q in (s, 'b', 'l', 'r'):
        got = p.wall(k, q, 'bed2' if big and min(x1-x0, z1-z0) > 2.7 else 'bed1', .5)
        if got: break
    if got:                                                 # get in from the side with more room
        x, z, kk = got; w = 1.35 if big and min(x1-x0, z1-z0) > 2.7 else 1.05; S = [(x+R4[kk](a, b)[0], z+R4[kk](a, b)[1]) for a, b in ((w, 1.2), (-w, 1.2), (0, 2.45))]; room = lambda q: min(q[0]-x0, x1-q[0], q[1]-z0, z1-q[1])
        c = next((q for q in S[:2] if room(q) > .45), None) or max(S, key=room); p.pt('sleep', *_in(p, k, *c), kk*90)
    for q in ('b', 'l', 'r', 'f'): 
        if p.wall(k, q, 'nightstand', .3): break
    for n in ('wardrobe', 'dresser', 'desk'): p.wall(k, p.r.choice('lrbf'), n) or p.wall(k, p.r.choice('lrbf'), n)
    art(p, k, 1)
def _in(p, k, x, z, m=.45): x0, x1, z0, z1 = p.rooms[k]['b']; return min(max(x, x0+m), x1-m), min(max(z, z0+m), z1-m)
def bath(p, k):
    p.wall(k, 'b', 'tub', .5) or p.wall(k, 'l', 'tub') or p.wall(k, 'r', 'tub')
    for n in ('toilet', 'basin'): p.wall(k, 'l', n) or p.wall(k, 'r', n) or p.wall(k, 'b', n)
    p.wall(k, 'r', 'washer') or p.wall(k, 'l', 'washer')
STOREY, FL = 2.9, STEPS*RUN                              # from floor to floor; how long a flight of stairs is
def flight(p, k, strip, ze, name='flight'):
    """stairs in room k: strip (x0, x1), going up along +z and arriving at ze"""
    q = (*strip, ze-FL, ze); b = p.rooms[k]['b']
    if q[0] < b[0]-.01 or q[1] > b[1]+.01 or q[2] < b[2] or q[3] > b[3]+.01 or any(q[0] < c[1]-.01 and q[1] > c[0]+.01 and q[2] < c[3]-.01 and q[3] > c[2]+.01 for c in (p.keep if name == 'flight' else [])+p.rects): raise ValueError('no room for the stairs')
    p._add(name, (strip[0]+strip[1])/2, ze, 2, q, False)
    return (*strip, ze-2.6, ze)
def upper(seed, x0, x1, z0, d, strip, ze, h=2.4, more=False, second=False, given=None, taste=None):
    """the floor above. It has the outline of the one below; the stairs come up in strip and arrive at ze. more: they go on to another floor; second: the third floor; taste: what the furniture is drawn from, when that is not to change the rooms"""
    p = Plan(seed, given); r = p.r; left = strip[0] < (x0+x1)/2; f = r.choice(FLOORS_H); w1, w2, w3 = r.sample(WALLS_H, 3); z1 = ze+1.05; wide = 2.05 if more else strip[1]-strip[0]; m = lambda a, b: (x0+a, x0+b) if left else (x1-b, x1-a); hole = (*strip, ze-2.6, ze)
    if more: well = p.room(*m(0, wide), z0, ze, h, f, w1); hall = p.room(x0, x1, ze, z1, h, f, w1); p.link(well, hall, None, wide-.17, h)
    else: well = p.room(*m(0, wide), ze-2.6, z1, h, f, w1); hall = p.room(*m(wide+IW, x1-x0), ze, z1, h, f, w1); p.link(well, hall, ze+.53, .85, h)
    p.keep.append((*m(0, wide+.9), ze+.01, z1)); a0 = wide+IW; fw = x1-x0-a0; n = 2 if fw >= 5.5 else 1; F = []
    for i in range(n): w = (fw-IW*(n-1))/n; a = a0+i*(w+IW); F.append(p.room(*m(a, a+w), z0, ze-IW, h, r.choice(FLOORS_H[2:]), (w2, w3)[i]))
    for i, k in enumerate(F): b = p.rooms[k]['b']; p.link(k, hall, (b[0]+b[1])/2 if n == 1 else (b[1]-.65 if (i == 0) == left else b[0]+.65), .85); p.windows(k, 'f', 2 if b[1]-b[0] > 3.2 else 1, 1.15, .65, 2.05, .4); (i == n-1) and p.windows(k, 'r' if left else 'l', 1, 1.1, .65, 2.05)
    dz = d-z1-IW
    if dz < 1.9: raise ValueError('no room behind the stairs')
    bw = 2.2; big = x1-x0-bw-IW; two_ = big > 6.2; u = [(big-IW)*.55, (big-IW)*.45] if two_ else [big]; order = ['b', 'q', 'b'] if two_ else ['b', 'q'] if left else ['q', 'b']; x = x0; B = []
    for t in order: w = bw if t == 'q' else u.pop(0); B.append((t, p.room(x, x+w, z1+IW, d, h, r.choice(('tiles', 'bluetiles', 'checker')) if t == 'q' else r.choice(FLOORS_H[2:]), 'white' if t == 'q' else r.choice(WALLS_H), wains='mint' if t == 'q' else None))); x += w+IW
    for t, k in B:
        q = p.rooms[k]['b']; v = p.rooms[hall]['b']; a, b = max(q[0], v[0]), min(q[1], v[1])
        if b-a > 1.05: p.link(k, hall, (a+b)/2, .85)
        else: p.link(k, well, None, .75)
        if t == 'b': p.windows(k, 'b', 1, 1.2, .65, 2.05); q[0] < x0+.1 and p.windows(k, 'l', 1, 1.1, .65, 2.05); q[1] > x1-.1 and p.windows(k, 'r', 1, 1.1, .65, 2.05)
    p.block.append(hole)
    if more: p.mid(well, 'railing', strip[1]+.03 if left else strip[0]-.03, ze-1.3, 0, True)
    beds = [k for t, k in B if t == 'b']; main = max(beds, key=lambda k: p.rooms[k]['b'][1]-p.rooms[k]['b'][0]); [bath(p, k) for t, k in B if t == 'q']; p.r = r = random.Random(taste) if taste is not None else r; bedroom(p, main); [bedroom(p, k, False) for k in beds if k != main]
    for i, k in enumerate(F):
        if (i > 0 or second) and r.random() < .5: p.wall(k, 'f', 'desk', .5) or p.wall(k, 'l', 'desk'); p.wall(k, 'l', 'bookshelf'); p.wall(k, 'r', 'bookshelf'); p.wall(k, 'b', 'armchair'); q = p.rooms[k]['b']; p.mid(k, 'rug', (q[0]+q[1])/2, (q[2]+q[3])/2, 0 if q[1]-q[0] > 2.7 else 1, True); art(p, k, 1)
        else: bedroom(p, k, second or n == 1)
    p.wall(hall, 'f', 'picture', .7); p.wall(hall, 'b', 'picture', .4); p.start = ((strip[0]+strip[1])/2, ze+.5); return p, hole
def house(seed, a, b, d, two=False, h=2.6, kind=HOUSE, dw=1.1, dt=2.2, wall=None):
    """door somewhere along the front; living room behind it, kitchen beside, bedroom and bath at the back"""
    p = Plan(seed); r = p.r; W = a+b; x0, x1 = -a, b; f = r.choice(FLOORS_H); w1, w2 = r.sample(WALLS_H, 2); w1 = wall or w1; left = a < b; dz = min(4.9, max(3.5, d*.53)); xw = max(W*.56, (a if left else b)+.95); xw = min(xw, W-2.5); wide = W-xw > 2.4
    zi = T
    if left: L, K = (x0, x0+xw), (x0+xw+IW, x1)
    else: L, K = (x1-xw, x1), (x0, x1-xw-IW)
    lv = p.room(*L, zi, zi+dz, h, f, w1); kt = p.room(*K, zi, zi+dz, h, r.choice(('checker', 'lino', 'redtiles', 'tiles')), r.choice(('white', 'mint', 'cream', 'paleblue')), wains=r.choice((None, 'trim')))
    door(p, lv, kind, dw, dt); p.link(lv, kt, zi+dz*.55, min(1.5, dz-1.4), 2.2); z2 = zi+dz+IW; z3 = d
    if z3-z2 > 2.2:
        bw = min(2.4, W*.24); mids = x0+(W-bw)*r.uniform(.44, .56); br = p.room(x0, mids, z2, z3, h, r.choice(FLOORS_H[2:]), w2); ba = p.room(mids+IW, mids+IW+bw, z2, z3, h, r.choice(('tiles', 'bluetiles', 'checker')), 'white', wains='mint' if r.random() < .5 else None); b2 = None
        if x1-(mids+2*IW+bw) > 1.9: b2 = p.room(mids+2*IW+bw, x1, z2, z3, h, r.choice(FLOORS_H[2:]), r.choice(WALLS_H))
        for q in (br, ba, b2):
            if q is None: continue
            c = (p.rooms[q]['b'][0]+p.rooms[q]['b'][1])/2; done = False
            for t in ((lv, kt) if left else (kt, lv)) if q == br else ((lv, kt)):
                try: p.link(q, t, c, .85); done = True; break
                except ValueError: pass
            if not done: raise ValueError('no way into a back room')
        p.windows(br, 'l'); p.windows(br, 'b', 1, 1.2); (p.windows(b2, 'r'), p.windows(b2, 'b', 1, 1.1)) if b2 is not None else None; bedroom(p, br); bath(p, ba)
        if b2 is not None: bedroom(p, b2, False) if r.random() < .6 else (p.wall(b2, 'b', 'desk', .4), p.wall(b2, 'r', 'bookshelf'), p.wall(b2, 'l', 'bookshelf'), p.mid(b2, 'boxes', p.rooms[b2]['b'][1]-.7, p.rooms[b2]['b'][2]+.8), art(p, b2, 1))
    n = 2 if (b if left else a) > 6 else 1
    q = p.rooms[lv]['b']; p.windows(lv, 'f', max(2, round((q[1]-q[0])/2.3)), 1.15); p.windows(kt, 'f', 1 if p.rooms[kt]['b'][1]-p.rooms[kt]['b'][0] < 3.4 else 2, 1.15); sk = lv if min(a, b) >= 1.95 else kt; (two and sk == lv) or p.windows(lv, 'l' if left else 'r'); (two and sk == kt) or p.windows(kt, 'r' if left else 'l', 1, 1.0, 1.0, 2.1)
    if two:                                                 # up along the outer wall of the living room, or of the kitchen when the front door is too near
        strip = (x0, x0+.95) if p.rooms[sk]['b'][0] < x0+.1 else (x1-.95, x1); ze = zi+.27+FL; hole = flight(p, sk, strip, ze); p.stack(upper(seed+5, x0, x1, zi, d, strip, ze)[0], STOREY, hole)
    two or closet(p, lv, kt); kitchen(p, kt); living(p, lv); return p
# ---------------------------------------------------------------- the places with a driveway (build_homes.py makes their shells). x is their z, z is their -x
E_ = .012                                                # inside of the walls of the shell
UPWIN = [('f', E_, a, b, .75, 1.95) for a, b in ((-8.6, -7.2), (-6.3, -4.9), (-3.2, -1.8), (-.9, .5))]+[('b', 8.4-E_, a, b, .75, 1.95) for a, b in ((-7.8, -6.4), (-.5, .9))]+[('l', -9.6+E_, 5.5, 6.9, .75, 1.95), ('l', -9.6+E_, 1.0, 2.4, .75, 1.95)]
def lot_cottage(seed):
    G = [('f', E_, -5.5, -3.9, .85, 2.05), ('f', E_, -.9, .1, 0, 2.12), ('b', 8.4-E_, -5.1, -3.7, .95, 2.05), ('b', 8.4-E_, .75, 1.75, 1.15, 2.05), ('l', -6.6+E_, 5.5, 6.9, .95, 2.05), ('l', -6.6+E_, 1.6, 3., .85, 2.05), ('r', 2.4-E_, 2.2, 3.2, 0, 2.1)]
    p = Plan(7, G); x0, x1, z0, z1 = -6.6+E_, 2.4-E_, E_, 8.4-E_; m = 4.3
    lv = p.room(x0, x1, z0, m, 2.6, 'oakfloor', 'cream'); br = p.room(x0, -2.75, m+IW, z1, 2.6, 'beigecarpet', 'sage'); ba = p.room(-2.75+IW, -.75, m+IW, z1, 2.6, 'tiles', 'white', wains='mint'); kt = p.room(-.75+IW, x1, m+IW, z1, 2.6, 'lino', 'white')
    p.link(br, lv, -3.5, .9); p.link(ba, lv, None, .85); p.link(kt, lv, .8, 1.3, 2.2); kitchen(p, kt, False); bath(p, ba); closet(p, lv); p.r = random.Random(seed); bedroom(p, br); living(p, lv); p.mid(lv, 'dining', .9, 3.0, 1) or p.mid(lv, 'cafe_table', .9, 3.); p.boxes = [(x0, x1, 2.6, 2.72, z0, z1)]; p.start = (-.4, .8); return p
def lot_house(seed):
    G = [('f', E_, -8.5, -6.9, .85, 2.05), ('f', E_, -6., -4.4, .85, 2.05), ('f', E_, -.9, .1, 0, 2.12), ('b', 8.4-E_, -8.1, -6.7, .95, 2.05), ('b', 8.4-E_, .75, 1.75, 1.15, 2.05), ('l', -9.6+E_, 5.5, 6.9, .95, 2.05), ('l', -9.6+E_, 1.6, 3., .85, 2.05), ('r', 2.4-E_, 5.6, 6.6, 0, 2.1)]
    p = Plan(7, G); x0, x1, z0, z1 = -9.6+E_, 2.4-E_, E_, 8.4-E_; m = 4.9
    lv = p.room(x0, -3.2, z0, m, 2.6, 'oakfloor', 'cream'); en = p.room(-3.2+IW, x1, z0, m, 2.6, 'oakfloor', 'cream'); st = p.room(x0, -5.4, m+IW, z1, 2.6, 'greencarpet', 'paleblue'); ba = p.room(-5.4+IW, -3.2, m+IW, z1, 2.6, 'tiles', 'white', wains='mint'); kt = p.room(-3.2+IW, x1, m+IW, z1, 2.6, 'checker', 'white')
    p.link(lv, en, 2.6, 1.9, 2.3); p.link(st, lv, None, .9); p.link(ba, lv, None, .85); p.link(kt, en, -1.4, 1.5, 2.3); strip = (x1-.95, x1); ze = .30+FL; hole = flight(p, en, strip, ze); kitchen(p, kt, False); bath(p, ba); p.r = random.Random(seed); p.mid(kt, 'dining', -1.2, 7.0, 1) or p.mid(kt, 'cafe_table', -1.2, 7.)
    living(p, lv); (bedroom(p, st) if p.r.random() < .4 else (p.wall(st, 'b', 'desk', .9), p.wall(st, 'r', 'bookshelf'), p.wall(st, 'l', 'bookshelf', .1), p.wall(st, 'f', 'armchair', .2), p.mid(st, 'plant', x0+.35, z1-.4))); p.wall(en, 'l', 'coats', .1); p.wall(en, 'b', 'dresser', .1); p.mid(en, 'plant', -2.7, 4.4); art(p, en, 1, 'lb')
    u, _ = upper(12, x0, x1, z0, z1, strip, ze, 2.3, given=UPWIN, taste=seed+5); p.stack(u, STOREY, hole); p.boxes = [(a, b, 2.6, STOREY, c, d) for a, b, c, d in cut([(x0, x1, z0, z1)], [hole])]+[(x0, x1, STOREY+2.3, STOREY+2.42, z0, z1)]; p.start = (-.4, .8); return p
def lot_flat(seed):
    G = [('f', E_, 3.1, 4.6, .85, 2.15), ('f', E_, 6.3, 7.8, .85, 2.15), ('b', 11.6-E_, 4.7, 6.2, .85, 2.15), ('r', 9.-E_, 7.2, 8.6, .85, 2.15), ('r', 9.-E_, 2.8, 4.2, .85, 2.15), ('l', 1.37+E_, 2.3, 3.3, 0, 2.12)]
    p = Plan(7, G); x0, x1, z0, z1 = 1.37+E_, 9.-E_, E_, 11.6-E_
    lv = p.room(x0, x1, z0, 5.6, 2.6, 'oakfloor', 'cream'); kt = p.room(x0, 4.6, 5.6+IW, 8.6, 2.6, 'lino', 'white'); ba = p.room(x0, 4.6, 8.6+IW, z1, 2.6, 'tiles', 'white', wains='mint'); br = p.room(4.6+IW, x1, 5.6+IW, z1, 2.6, 'beigecarpet', 'paleblue')
    p.rects.append((x0, 2., .3, 1.6)); p.link(kt, lv, None, 1.4, 2.2); p.link(br, lv, None, .9); p.link(ba, br, 10.6, .85); kitchen(p, kt, False); bath(p, ba); closet(p, lv); p.r = random.Random(seed); bedroom(p, br); living(p, lv); p.mid(lv, 'cafe_table', 3., 1.2); p.boxes = [(x0, x1, 2.6, 2.72, z0, z1)]; p.start = (2.1, 2.8); return p
LOTS = {'lot cottage': lot_cottage, 'lot house': lot_house, 'lot flat': lot_flat}
def garage(seed, w, d, dw=2.9, dt=2.25):
    p = Plan(seed); k = p.room(-w/2, w/2, T, d, 2.55, 'slab', p.r.choice(('white', 'cream', 'grey')), lamps=(1, 2)); p.out(k, 'f', ROLL, 0, dw, 0, dt, 1, 0., 0.); r = p.r
    p.wall(k, 'b', r.choice(('workbench', 'shelving')), .5)
    if r.random() < .5: p.mid(k, 'mower', w/2-.45, d-1.6, 2)
    if r.random() < .6: p.mid(k, 'tires', -w/2+.4, d-1.5)
    if r.random() < .5: p.mid(k, 'toolchest', w/2-.35, d-2.6, 3)
    if r.random() < .35: p.mid(k, 'boxes', -w/2+.65, d-2.6)
    return p
def town(seed, sd):
    """A townhome: garage under it with a door into the hall, stairs, kitchen and living room at the back. sd: the side of the garage the hall is on"""
    p = Plan(seed); r = p.r; m = lambda a, b: (a, b) if sd > 0 else (-b, -a); f = r.choice(FLOORS_H); w = r.choice(WALLS_H)
    g = p.room(-1.65, 1.65, T, 6.6, 2.6, 'slab', r.choice(('white', 'grey', 'cream')), lamps=(1, 2)); p.out(g, 'f', ROLL, 0, 2.9, 0, 2.25, 1, 0., 0.)
    h = p.room(*m(1.65+IW, 4.02), T, 6.6, 2.6, f, w); p.out(h, 'f', HOUSE, 2.92*sd, 1.1, 0, 2.2, 0, 0.); lv = p.room(*m(.9+IW, 4.02), 6.6+IW, 11.1, 2.6, f, r.choice(WALLS_H)); kt = p.room(*m(-1.65, .9), 6.6+IW, 11.1, 2.6, r.choice(('checker', 'lino', 'tiles')), r.choice(('white', 'mint', 'paleblue')))
    p.link(g, h, 5.6, .9); p.link(h, lv, 2.3*sd, 1.0); p.link(lv, kt, 8.4, 1.5, 2.2); p.windows(lv, 'b', 1, 1.15, .95, 2.25); p.windows(kt, 'b', 1, 1.15, .95, 2.25); o = 'l' if sd > 0 else 'r'
    strip = m(3.07, 4.02); ze = 1.55+FL; hole = flight(p, h, strip, ze); X = m(-1.65, 4.02); u, _ = upper(seed+5, *X, T, 11.1, strip, ze, 2.6, True); p.stack(u, STOREY, hole); u.block = []; flight(u, 0, strip, ze, 'flight_up'); u.block = [hole]; p.stack(upper(seed+9, *X, T, 11.1, strip, ze, 2.5, False, True)[0], 2*STOREY, hole)
    p.wall(h, o, 'coats', .3); p.wall(h, o, 'picture', .1); p.wall(g, o, r.choice(('workbench', 'shelving')), .75) if r.random() < .35 else p.mid(g, 'boxes', -1.1*sd, 6.0)
    kitchen(p, kt, False); living(p, lv, True); return p
def cabin(seed):
    p = Plan(seed); k = p.room(-2.4, 5.2, T, 6.2, 2.5, 'pinefloor', 'logs', 'beams'); r = p.r; door(p, k, HOUSE, 1., 2.1); p.windows(k, 'l', 1, 1.2, .8, 2.1); p.windows(k, 'f', 2, 1.2, .8, 2.1); p.wall(k, 'b', 'fireplace', .85); closet(p, k); p.wall(k, 'r', 'bed1', .3) and p.pt('sleep', 3.2, 3.2, 90); p.wall(k, 'l', 'stove', .8); p.wall(k, 'l', 'sofa', .3) if False else None; p.wall(k, 'b', 'kitchen', .2); p.mid(k, 'cafe_table', .8, 3.2); p.mid(k, 'armchair', 3.3, 4.1, 0); p.wall(k, 'r', 'bookshelf', .8); p.mid(k, 'rug', 2., 3.6, 0, True); p.wall(k, 'f', 'coats', .9); return p
def flats(seed, side, w, d):
    """a stairwell with mailboxes, one flat open to it. side: 1 the hall is at the -x end (the door is there), -1 at the other"""
    p = Plan(seed); r = p.r; H = 2.75; hw = 1.05; m = lambda a, b: (a, b) if side > 0 else (-b, -a); d = min(d, 9.5); hall = p.room(*m(-hw, hw+.35), T, d, H, r.choice(('greytiles', 'checker', 'redtiles')), r.choice(('cream', 'sage', 'mustard')), wains='panel', lamps=(1, 3)); door(p, hall, HOUSE, 1.2, 2.3)
    fx0 = hw+.35+IW; fx1 = w-1.4; W = fx1-fx0; f = r.choice(FLOORS_H); w1, w2 = r.sample(WALLS_H, 2); dz = d*.52; lk = W*.60
    lv = p.room(*m(fx0, fx0+lk), T, dz, H, f, w1); kt = p.room(*m(fx0+lk+IW, fx1), T, dz, H, r.choice(('checker', 'lino', 'tiles')), r.choice(('white', 'mint', 'paleblue'))); br = p.room(*m(fx0+W*.36+IW, fx1), dz+IW, d, H, r.choice(FLOORS_H[2:]), w2); ba = p.room(*m(fx0, fx0+W*.36), dz+IW, d, H, r.choice(('tiles', 'bluetiles')), 'white')
    p.link(hall, lv, dz*.62, .95); p.link(lv, kt, dz*.55, 1.3, 2.2); p.link(ba, lv, None, .85); p.link(br, lv, side*(fx0+lk-.6), .85)
    p.windows(lv, 'f', 2, 1.2, .8, 2.2); p.windows(kt, 'f', 1, 1.2, .8, 2.2); p.windows(br, 'r' if side > 0 else 'l', 1, 1.2, .8, 2.2)
    p.wall(hall, 'l' if side > 0 else 'r', 'mailboxes', .25); up = p.wall(hall, 'b', 'stairs', .5) or p.wall(hall, 'l' if side > 0 else 'r', 'stairs', .95); q = p.wall(hall, 'l' if side > 0 else 'r', 'planboard', .5)
    if up and up[2] == 2 and q: p.pt('lift', up[0], d-3.45, 0); p.pt('lease', q[0]+side*.95, q[1], 270 if side > 0 else 90)
    closet(p, br, lv); kitchen(p, kt); bedroom(p, br); bath(p, ba); living(p, lv, W < 7.2); return p
def motel(seed):
    p = Plan(seed); k = p.room(-.9, 2.95, T, 5.6, 2.55, p.r.choice(('greencarpet', 'redcarpet', 'beigecarpet')), p.r.choice(('cream', 'peach', 'mustard')), wains='panel'); b = p.room(-.9, 1.3, 5.6+IW, 7.8, 2.5, 'tiles', 'white'); door(p, k, HOUSE, 1., 2.15); p.windows(k, 'f', 1, 1.7, .7, 2.0) if False else p.out(k, 'f', WINDOW, 1.9, 1.7, .7, 2.0, 0, None)
    p.link(k, b, .2, .85); p.wall(k, 'r', 'bed2', .55) and p.pt('sleep', 1.0, 1.9, 270); p.wall(k, 'r', 'nightstand', .95); p.wall(k, 'l', 'tv', .7); p.wall(k, 'l', 'picture'); p.wall(k, 'b', 'dresser', .9); bath(p, b); return p
def aparts(seed, half, d, vest=1.6):
    """lobby in the middle, stairs and elevator, one apartment beside it"""
    p = Plan(seed); r = p.r; H = 2.75; v = p.room(-1.8, 1.8, -vest+.12, -.02, 2.7, 'greytiles', 'cream'); lw = 3.2 if half > 9 else 2.4; L = p.room(-lw, lw, T, 8.2, H, r.choice(('marble', 'checker', 'greytiles')), r.choice(('cream', 'mustard', 'sage')), wains='marble' if r.random() < .5 else 'panel'); p.link(v, L, 0, 3., 2.5); p.porch(v, 3.64, 2.72); p.out(v, 'f', SWING, 0, 2.6, 0, 2.2, 0, -vest)
    p.wall(L, 'b', 'elevator', .3) and p.pt('lift', p.props[-1][1], 7.1, 0); p.wall(L, 'b', 'stairs', .85) or p.wall(L, 'l', 'stairs', .95); q = p.wall(L, 'l', 'planboard', .92) or p.wall(L, 'f', 'planboard', .1); q and (p.pt('lease', q[0]+.9, q[1], 270) if q[2] == 1 else p.pt('lease', q[0], q[1]+.9, 180)); p.wall(L, 'l', 'mailboxes', .3); p.wall(L, 'l', 'seats', .6); p.mid(L, 'planter', lw-.7, .8, 1) or p.mid(L, 'plant', lw-.5, .6); p.mid(L, 'rug', 0, 4., 1, True); art(p, L)
    a, b = lw+IW, min(half-T, lw+IW+9.); dz = 4.6; W = b-a; xl = a+W*.58; lv = p.room(a, xl, T, dz, H, r.choice(FLOORS_H), r.choice(WALLS_H)); kt = p.room(xl+IW, b, T, dz, H, 'lino', 'white'); br = p.room(a+W*.34+IW, b, dz+IW, 8.2, H, r.choice(FLOORS_H[2:]), r.choice(WALLS_H)); ba = p.room(a, a+W*.34, dz+IW, 8.2, H, 'tiles', 'white')
    p.link(L, lv, 3.0, .95); p.link(lv, kt, 2.6, 1.3, 2.2); p.link(ba, lv, None, .85); p.link(br, lv, xl-.6, .85); p.windows(lv, 'f', 2, 1.2, .8, 2.2); p.windows(kt, 'f', 1, 1.2, .8, 2.2); closet(p, br, lv); kitchen(p, kt); bedroom(p, br); bath(p, ba); living(p, lv, W < 7); return p
# ---------------------------------------------------------------- stores
def counter(p, k, side='r', z=2.6, name='till', pub=True):
    """a counter along a side wall near the door, with somebody behind it"""
    x0, x1, z0, z1 = p.rooms[k]['b']; g = 1 if side == 'l' else -1; x = (x0 if side == 'l' else x1)+g*1.25; kk = 1 if side == 'l' else 3; p.keep.append((min(x-g*.35, x-g*1.25), max(x-g*.35, x-g*1.25), z-1., z+1.)); p.rects = [q for q in p.rects]
    if p.mid(k, name, x, z, kk): p.pt('clerk', x-g*.62, z, kk*90); p.pt('till', x+g*.85, z, (kk+2) % 4*90); return True
def rows(p, k, name, x0, x1, z0, z1, dx=2.75, dz=2.0, turn=0):
    n = max(1, int((x1-x0+.25)/dx)); m = max(1, int((z1-z0)/dz)); [p.mid(k, name, (x0+x1)/2+(i-(n-1)/2)*dx, z0+(j+.5)*(z1-z0)/m, turn) for i in range(n) for j in range(m)]
def fill(p, k, names, sides='lrb', n=9):
    for i in range(n): p.wall(k, sides[i % len(sides)], names[i % len(names)])
def store(seed, biz, w, d, var, h=3.2, top=2.6, wide=None, kind=SHOPF):
    """one shop behind one shop window; biz: the name on its sign"""
    p = Plan(seed); r = p.r; x0, x1 = -w/2, w/2; food = biz in ('DINER', 'CAFE', 'PIZZA', 'DONUTS', 'BAKERY', 'TAVERN'); D = min(d, 11. if w > 5 else 9.)
    fl = dict(DINER='checker', PIZZA='redtiles', BUTCHER='tiles', BARBER='checker', LAUNDROMAT='bluetiles', TAVERN='darkfloor', PHARMACY='tiles', GROCERY='lino', FURNITURE='beigecarpet', TAILOR='greencarpet', OPTICIAN='greycarpet').get(biz) or r.choice(('oakfloor', 'pinefloor', 'greytiles', 'lino', 'darkfloor')); wl = dict(TAVERN='darkwood', BUTCHER='white', PHARMACY='mint', LAUNDROMAT='paleblue', DINER='peach', DONUTS='rose').get(biz) or r.choice(('cream', 'white', 'sage', 'mustard', 'paleblue', 'peach'))
    k = p.room(x0, x1, T, D, h, fl, wl, 'ceilt' if biz != 'TAVERN' else 'beams', wains='panel' if food and biz != 'DINER' else None); pw = wide or w-.3
    if kind == SHOPF: p.out(k, 'f', SHOPF, 0, pw, 0, top, var)
    else: door(p, k, kind, wide, top)
    dx = sum(shop_door(0, pw, var))/2 if kind == SHOPF else 0; s = 'l' if dx > .3 else 'r' if dx < -.3 else r.choice('lr'); g = -1 if s == 'l' else 1; ox = x0+.02 if s == 'l' else x1-.02; inner = (x0+2.6, x1-.5) if s == 'l' else (x0+.5, x1-2.6); c = lambda name='till', z=2.7: counter(p, k, s, z, name); o = 'r' if s == 'l' else 'l'
    if biz in ('CAFE', 'DONUTS', 'BAKERY'):
        c('till', 3.0); x = (x0+1.25) if s == 'l' else (x1-1.25); p.mid(k, 'bakecase', x, 5.15, 1 if s == 'l' else 3); p.wall(k, s, 'menu', .45); p.wall(k, s, 'wallshelf', .8); p.wall(k, 'b', 'oven' if biz != 'CAFE' else 'cooler', .8); p.wall(k, 'b', 'cooler', .2); [p.mid(k, 'cafe_table', x_, z_, q) for x_ in ((inner[0]+inner[1])/2,) for z_, q in ((2.2, 0), (4.2, 0), (6.2, 0), (8.2, 0))]; art(p, k, 2, o)
    elif biz in ('DINER', 'PIZZA'):
        c('till', 2.7); x = (x0+1.25) if s == 'l' else (x1-1.25); p.mid(k, 'bar', x, 5.6, 1 if s == 'l' else 3); [p.mid(k, 'stool', x-g*.75, z_) for z_ in (4.4, 5.2, 6.0, 6.8)]; p.wall(k, s, 'menu', .5); p.wall(k, s, 'oven' if biz == 'PIZZA' else 'stove', .7); p.wall(k, s, 'fridge', .95); [p.wall(k, o, 'booth', t) for t in (.3, .6, .9)]; p.wall(k, 'b', 'jukebox', .7); [p.mid(k, 'cafe_table', (inner[0]+inner[1])/2, z_, 1) for z_ in (3., 6.4, 8.4)]; art(p, k, 2, o)
    elif biz == 'TAVERN':
        x = (x0+1.35) if s == 'l' else (x1-1.35); p.keep.append((min(ox, x-g*0), max(ox, x), 2., 6.) if False else (min(x+g*.4, ox-g*.5), max(x+g*.4, ox-g*.5), 2.2, 5.6)); p.mid(k, 'bar', x, 3.9, 1 if s == 'l' else 3) and (p.pt('clerk', x+g*.7, 3.9, 90 if s == 'l' else 270), p.pt('till', x-g*1.0, 3.9, 270 if s == 'l' else 90)); p.wall(k, s, 'bottles', .36); [p.mid(k, 'stool', x-g*.65, z_) for z_ in (2.7, 3.35, 4.5, 5.1)]; p.mid(k, 'pool', (inner[0]+inner[1])/2, D-2.2, 0) or p.mid(k, 'pool', (inner[0]+inner[1])/2, D-2.4, 1); p.wall(k, 'b', 'jukebox', .1) or p.wall(k, o, 'jukebox', .9); [p.wall(k, o, 'booth', t) for t in (.25, .5)]; p.wall(k, 'b', 'dartboard', .7) or p.wall(k, o, 'dartboard', .8) or p.wall(k, s, 'dartboard', .8); art(p, k, 3)
    elif biz == 'LAUNDROMAT': c('till', 2.4); [p.wall(k, q, 'washers') for q in (o, o, 'b', o, s)]; [p.mid(k, 'folding', (inner[0]+inner[1])/2, z_, 1) for z_ in (3.6, 6.2)]; p.wall(k, 'b', 'seats')
    elif biz == 'BARBER': [p.wall(k, o, 'barber', t) for t in (.25, .5, .75)]; c('till', 2.4); p.wall(k, s, 'seats', .75); p.wall(k, 'b', 'coats'); art(p, k, 2, 'b'+s)
    elif biz == 'BUTCHER': x = (x0+x1)/2; p.mid(k, 'meatcase', x+g*.9, D-2.9); p.mid(k, 'till', x-g*1.6, D-2.9, 2) if w > 6.4 else None; p.pt('clerk', x+g*.9, D-2.1, 180); p.pt('till', x+g*.9, D-3.9, 0); p.wall(k, 'b', 'hooks', .5); p.wall(k, o, 'cooler'); p.wall(k, s, 'wallshelf', .3)
    elif biz == 'FURNITURE': c('till', 2.4); names = ['sofa', 'bed2', 'wardrobe', 'dresser', 'bookshelf', 'armchair', 'tv', 'sofa']; fill(p, k, names, o+'b'+s, 9); p.mid(k, 'dining', (x0+x1)/2, 5.4, 1); p.mid(k, 'coffee_table', (x0+x1)/2, 3., 0); p.mid(k, 'floor_lamp', (x0+x1)/2+.9, 7.); p.mid(k, 'rug', (x0+x1)/2, 5.4, 0, True)
    else:
        W_ = dict(HARDWARE=('wallshelf', 'shelving'), PAWN=('guitars', 'tvwall', 'wallshelf', 'sports'), BOOKS=('bookwall',), PHARMACY=('pills', 'pills', 'wallshelf'), RECORDS=('records', 'guitars', 'wallshelf'), SHOES=('shoewall',), FLOWERS=('flowers', 'wallshelf'), GROCERY=('cooler', 'wallshelf'), LIQUOR=('bottles', 'wallshelf', 'cooler'), TAILOR=('rail', 'wardrobe', 'dresser'), CAMERAS=('wallshelf', 'showcase'), TOYS=('wallshelf', 'sports'), OPTICIAN=('glasses', 'glasses', 'desk'), MUSIC=('guitars', 'piano', 'records'), SPORTS=('sports', 'shoewall')); W_['TV REPAIR'] = ('tvwall', 'workbench', 'shelving')
        M_ = dict(HARDWARE='gondola', PAWN='showcase', BOOKS='bookcase', PHARMACY='gondola', RECORDS='records', SHOES='tryon', FLOWERS='flowers', GROCERY='gondola', LIQUOR='gondola', TAILOR='mannequin', CAMERAS='showcase', TOYS='gondola', OPTICIAN='showcase', MUSIC='records', SPORTS='rail'); M_['TV REPAIR'] = 'crates'
        c('till', 2.7); wide_ = M_.get(biz, 'gondola') in ('gondola', 'bookcase'); t = 1 if inner[1]-inner[0] < 3.6 or not wide_ and r.random() < .5 else 0; name = M_.get(biz, 'gondola'); L = KIT[name]['hi'][0]*2
        if t: rows(p, k, name, *inner, 2.2, D-1.6, 1.95, L+.75, 1)
        else: rows(p, k, name, inner[0]+.2, inner[1]-.2, 2.4, D-1.4, L+1.0, 1.95, 0)
        fill(p, k, W_.get(biz, ('wallshelf', 'shelving')), o+'b'+s+o, 10); biz == 'TAILOR' and (p.mid(k, 'sewing', (x0+x1)/2, D-1.6, 2), p.mid(k, 'rail', (x0+x1)/2, 4.4, 0)); biz == 'OPTICIAN' and p.wall(k, 'b', 'eyechart'); biz == 'SHOES' and p.mid(k, 'tryon', (x0+x1)/2, 3.4)
    p.mid(k, 'plant', x0+.35 if s == 'r' else x1-.35, .6); return p
def leasing(seed, w, d, kind, dw, top, h=3.6):
    """The lobby of a house full of apartments: elevators at the back, and a desk where you pick yours"""
    p = Plan(seed); r = p.r; x0, x1 = -w/2, w/2; k = p.room(x0, x1, T, d, h, r.choice(('marble', 'checker', 'darkfloor')), r.choice(('cream', 'sage', 'peach')), wains=r.choice(('marble', 'panel'))); door(p, k, kind, dw, top); g = r.choice((-1, 1)); n = 1 if w < 7 else 2; side = 'r' if g > 0 else 'l'; other = 'l' if g > 0 else 'r'
    if not [p.wall(k, 'b', 'elevator', t) for t in ((.5,) if n == 1 else (.5-g*.12, .5-g*.32))][0]: raise ValueError('no elevator')
    p.pt('lift', next(q[1] for q in p.props if q[0] == 'elevator'), d-1.1, 0); z = min(d*.52, d-3.); x = g*(w/2-1.75)
    if not p.mid(k, 'reception', x, z, 2): raise ValueError('no room for the desk')
    p.pt('clerk', x, z+.75, 180); p.pt('till', x, z-1.0, 0); p.pt('lease', x, z-1.0, 0); (p.wall(k, side, 'leasesign', max(.0, (z-.4)/d)), p.wall(k, side, 'planboard', .12)); p.wall(k, other, 'mailboxes', .85); p.wall(k, other, 'seats', .4); w > 7.2 and p.mid(k, 'scalemodel', -g*(w/2-2.4), 2.4, 0) or p.mid(k, 'plant', -g*(w/2-.5), .6)
    p.wall(k, 'b', 'cabinets', .97 if g > 0 else .03); p.mid(k, 'plant', x1-.4, d-.5) or p.mid(k, 'plant', x0+.4, d-.5); w > 8 and p.mid(k, 'rug', 0, d*.4, 0, True); art(p, k, 3, 'lr'); return p
UP = {'studio': 4.6, 'one bedroom': 7.4, 'two bedroom': 11., 'penthouse': 15., 'walk-up': 7.4}                      # how much of the front each kind takes
def upstairs(seed, kind):
    """An apartment on an upper floor: windows along z = 0, its front door in the wall at the back. The hallway behind that belongs to the whole floor: the game draws it (Interiors::Hallway)"""
    p = Plan(seed); r = p.r; w = UP[kind]-IW; x0, x1 = -w/2, w/2; H = 2.75; f = r.choice(FLOORS_H); w1, w2, w3 = r.sample(WALLS_H, 3); Z = 7.7; kf, kw = r.choice(('checker', 'lino', 'tiles')), r.choice(('white', 'mint', 'paleblue')); tile = r.choice(('tiles', 'bluetiles')); win = dict(y0=.55, y1=2.35, margin=.4)
    def hall(c, p=None):
        p = Plan(0); p.r = r                               # only draws the same lots as ever, so everybody's furniture stays where it was
        k = p.room(c-3.6, c+3.6, Z+IW, Z+1.95, 2.7, r.choice(('greencarpet', 'redcarpet', 'greycarpet', 'beigecarpet')), r.choice(('cream', 'sage', 'mustard')), wains='panel', lamps=(3, 1)); g = r.choice((.12, .88))
        if kind == 'walk-up': p.wall(k, 'l' if g < .5 else 'r', 'stairs', .9); p.pt('lift', c-.2 if g < .5 else c+.2, Z+1.2, 270 if g < .5 else 90); return k
        p.wall(k, 'b', 'elevator', g); x = p.props[-1][1]; p.pt('lift', x, Z+1.0, 0); p.wall(k, 'b', 'picture', .5); p.mid(k, 'plant', c-3.3, Z+.45) or p.mid(k, 'plant', c+3.3, Z+.45); return k
    def entry(k):
        a, b = p.rooms[k]['b'][:2]; c = (a+b)/2; h = (c-.475, c+.475, 0, 2.1); p.rooms[k]['holes']['b'].append(h); p.thru.append(('b', Z, Z+IW, *h)); p._zone(k, 'b', c, .95, 1.05); p.pt('door', c, Z-.45, 180)
    if kind == 'studio':
        dz = 5.0; lv = p.room(x0, x1, T, dz, H, f, w1); ba = p.room(x0, x0+w*.46, dz+IW, Z, H, tile, 'white'); kt = p.room(x0+w*.46+IW, x1, dz+IW, Z, H, kf, kw); h = hall(x0+w*.75)
        entry(kt); p.link(kt, lv, None, 1.5, 2.3); p.link(ba, kt, None, .8); p.windows(lv, 'f', 2, 1.5, **win); closet(p, lv, kt); bedroom(p, lv); p.wall(lv, 'l', 'tv', .1) or p.wall(lv, 'r', 'tv', .1); p.wall(lv, 'r', 'armchair', .2) or p.wall(lv, 'l', 'armchair', .2) or p.mid(lv, 'armchair', 0, 1.4, 2); p.wall(lv, 'l', 'bookshelf') or p.wall(lv, 'r', 'bookshelf'); p.mid(lv, 'rug', 0, 2.4, 1, True); kitchen(p, kt, False); bath(p, ba); art(p, lv); return p
    if kind in ('one bedroom', 'walk-up'):
        m = x0+w*.58; dz = 4.9; lv = p.room(x0, m, T, dz, H, f, w1); br = p.room(m+IW, x1, T, dz, H, r.choice(FLOORS_H[2:]), w2); kt = p.room(x0, x0+w*.36, dz+IW, Z, H, kf, kw); en = p.room(x0+w*.36+IW, x0+w*.60, dz+IW, Z, H, f, w1); ba = p.room(x0+w*.60+IW, x1, dz+IW, Z, H, tile, 'white'); c = x0+w*.48
        h = hall(c); entry(en); p.link(en, lv, None, .95); p.link(kt, lv, None, 1.4, 2.3); p.link(ba, br, None, .8); p.link(lv, br, 3.6, .85); p.windows(lv, 'f', 2, 1.5, **win); p.windows(br, 'f', 1, 1.6, **win)
        closet(p, lv, br); kitchen(p, kt, False); bedroom(p, br); bath(p, ba); living(p, lv); p.wall(en, 'l', 'coats') or p.wall(en, 'r', 'coats'); return p
    big = kind == 'penthouse'; H = 2.9 if big else H; a = x0+w*(.28 if big else .30); b = x0+w*(.74 if big else .72); dz = 4.9; lv = p.room(a+IW, b, T, dz, H, 'darkfloor' if big else f, w1); b1 = p.room(x0, a, T, dz, H, r.choice(FLOORS_H[2:]), w2); b2 = p.room(b+IW, x1, T, dz, H, r.choice(FLOORS_H[2:]), w3); c = a+(b-a)*.72
    ba = p.room(x0, a-.9, dz+IW, Z, H, tile, 'white'); kt = p.room(a-.9+IW, c-.85, dz+IW, Z, H, kf, kw); en = p.room(c-.85+IW, c+.85, dz+IW, Z, H, f, w1); st = p.room(c+.85+IW, x1, dz+IW, Z, H, tile, 'white'); h = hall(c)
    entry(en); p.link(en, lv, None, .95); p.link(kt, lv, None, 1.6, 2.3); p.link(ba, b1, None, .85); p.link(st, b2, None, .85); p.link(lv, b1, 3.9, .85); p.link(lv, b2, 3.9, .85); p.windows(lv, 'f', 3 if big else 2, 1.6, **win); p.windows(b1, 'f', 2 if big else 1, 1.35 if big else 1.6, **win); p.windows(b2, 'f', 2 if big else 1, 1.35 if big else 1.6, **win)
    if big: p.wall(lv, 'l', 'fireplace', .4); p.wall(lv, 'r', 'piano', .3) or p.wall(lv, 'b', 'piano')
    closet(p, b1, lv); kitchen(p, kt); bedroom(p, b1); keep = list(p.pts); (bedroom(p, b2, False) if not big else (p.mid(b2, 'pool', (b+IW+x1)/2, 2.6, 0) or p.mid(b2, 'pool', (b+IW+x1)/2, 2.6, 1), p.wall(b2, 'r', 'bottles'), p.wall(b2, 'b', 'jukebox'), art(p, b2, 2))); p.pts = keep; bath(p, ba); bath(p, st); living(p, lv); p.wall(en, 'l', 'coats') or p.wall(en, 'r', 'coats'); return p
def lobby(seed, w, d, kind, dw, top, h=3.6, tall=False):
    p = Plan(seed); r = p.r; x0, x1 = -w/2, w/2; k = p.room(x0, x1, T, d, h, r.choice(('marble', 'greytiles', 'checker', 'tiles')), r.choice(('cream', 'white', 'sage', 'marble')), wains=r.choice(('marble', 'panel', None))); door(p, k, kind, dw, top); n = 1 if w < 5.5 else 2 if w < 9 else 3
    [p.wall(k, 'b', 'elevator', (i+.5)/n) for i in range(n)]; g = r.choice((-1, 1)); p.pt('lift', 0, d-1.2, 0)
    if w > 5: x = g*(w/2-1.9); (p.mid(k, 'reception', x, d*.55, 2) and (p.pt('clerk', x, d*.55+.75, 180), p.pt('till', x, d*.55-1.0, 0)))
    p.wall(k, 'l', 'mailboxes', .8); p.wall(k, 'l' if g > 0 else 'r', 'seats', .35); w > 7 and p.mid(k, 'planter', -g*(w/2-1.3), 1.2, 0); p.mid(k, 'plant', x1-.4, .6); p.mid(k, 'plant', x0+.4, .6); w > 8 and p.mid(k, 'rug', 0, d*.4, 0, True); w > 9 and p.mid(k, 'bench', 0, d*.45, 1); art(p, k, 3, 'lr'); return p
def market(seed, w, d, fronts):
    p = Plan(seed); W = min(w, 34.); D = min(d, 20.); k = p.room(-W/2, W/2, T, D, 4.4, 'lino', 'cream', 'ceilt', wains='mint', lamps=(6, 4)); door(p, k, SLIDE, 5., 2.95)
    for c, fw, v in fronts:
        if abs(c)+fw/2 < W/2-.1: p.out(k, 'f', SHOPF, c, fw, 0, 2.9, v)
    for i, x in enumerate((-9.5, -6.5, 5., 8.)): p.mid(k, 'till', x, 3.4, 1); i == 1 and (p.pt('clerk', x-.65, 3.4, 90), p.pt('till', x+.9, 3.4, 270))
    for z in (7., 9.1, 11.2, 13.3): [p.mid(k, 'gondola', x, z, 0) for x in [s_*(1.9+i*2.55+.0) for s_ in (-1, 1) for i in range(5)]]
    [p.wall(k, 'b', n) for n in ('meatcase',) if False]; [p.wall(k, 'b', 'cooler', t) for t in (.05, .15, .25, .75, .85, .95)]; [p.mid(k, 'meatcase', x, D-1.9, 0) for x in (-2.6, 0, 2.6)]; p.wall(k, 'b', 'hooks', .5); [p.wall(k, 'l', 'cooler', t) for t in (.5, .65, .8)]; [p.wall(k, 'r', 'wallshelf', t) for t in (.45, .6, .75, .9)]; p.mid(k, 'bakecase', W/2-2., 5.2, 0); p.mid(k, 'flowers', -3.3, 1.3); p.mid(k, 'flowers', 3.3, 1.3); return p
def dinercar(seed):
    p = Plan(seed); k = p.room(-9.6, 6.9, T, 7.7, 2.8, 'checker', 'white', wains='redtiles', lamps=(5, 1)); door(p, k, SLIDE, 2., 2.6); [p.out(k, 'f', WINDOW, x, 2.4, .9, 2.4, 0, None) for x in (-8.25, -5.5, -2.75, 2.75, 5.5)]; [p.out(k, s, WINDOW, z, 2.2, .9, 2.4, 0, None) for s in 'lr' for z in (2.6, 5.4)]
    [p.mid(k, 'bar', x, 4.7) for x in (-5.4, -1.9, 1.6)]; p.pt('clerk', -1.9, 5.5, 180); p.pt('till', -1.9, 3.7, 0); [p.mid(k, 'stool', -7.+i*.8, 3.95) for i in range(13)]; [p.wall(k, 'f', 'booth', t) for t in (.02, .2, .34, .8, .98)]; p.wall(k, 'b', 'kitchen', .3); p.wall(k, 'b', 'stove', .5); p.wall(k, 'b', 'fridge', .6); p.wall(k, 'b', 'menu', .45); p.wall(k, 'b', 'jukebox', .97); p.wall(k, 'b', 'bakecase', .8) if False else None; return p
# ---------------------------------------------------------------- work
def hall(seed, w, d, h, docks, dw, dt, side_door=None, factory=False):
    """docks: middles of the big doors along the front"""
    p = Plan(seed); r = p.r; W = w; k = p.room(-W/2, W/2, T, d, h, 'slab', 'sheetm' if not factory else 'brickw', 'steelroof', lamps=(max(2, round(W/9)), max(2, round(d/9))))
    for c in docks: p.out(k, 'f', ROLL, c, dw, 0, dt, 0, 0., 0.); p.keep.append((c-dw/2-.3, c+dw/2+.3, T, 8.5))
    if side_door is not None: p.out(k, 'f', HOUSE, side_door, 1.1, 0, 2.2)
    p.keep.append((-W/2, W/2, 5.5, 8.5))                                       # the aisle along the doors
    if factory:
        n = int((W-3)/5.4); L = ('lathe', 'press', 'lathe', 'conveyor', 'workbench')
        for j, z in enumerate(np.arange(10., d-2.5, 3.6)): [p.mid(k, r.choice(L[:4]), -W/2+3.2+i*(W-6.4)/max(1, n-1), z, r.choice((0, 0, 2))) for i in range(n)]
        [p.wall(k, s, q) for s, q in (('b', 'workbench'), ('b', 'lockers'), ('l', 'workbench'), ('l', 'shelving'), ('r', 'lockers'), ('r', 'workbench'), ('b', 'shelving'))]; [p.mid(k, 'drums', r.uniform(-W/2+1, W/2-1), r.uniform(9., d-1)) for _ in range(5)]
    else:
        turn = 1; n = int((W-2)/4.4); m = int((d-9.5)/3.0)
        for i in range(n): [p.mid(k, 'pallets', -W/2+2.2+i*(W-4.4)/max(1, n-1), 10.6+j*3.0, turn) for j in range(m)]
        [p.wall(k, s, q) for s, q in (('b', 'workbench'), ('l', 'lockers'), ('r', 'shelving'))]
        for c in docks[::2]: p.mid(k, 'crates', c+dw/2+.95, 1.6) 
        [p.mid(k, 'crates', r.uniform(-W/2+1, W/2-1), r.uniform(9., d-1)) for _ in range(4)]; p.keep = [q for q in p.keep if q[2] != 5.5]; p.mid(k, 'forklift', docks[-1]-dw/2-1.2, 4.2, r.choice((0, 2))) or p.mid(k, 'forklift', docks[0]+dw/2+1.2, 4.2, 0)
    p.mid(k, 'drums', W/2-.9, 2.2); return p
def barn(seed):
    p = Plan(seed); r = p.r; k = p.room(-6.3, 6.3, T, 18.7, 4.9, 'dirt', 'barnw', 'beams', lamps=(1, 3)); p.out(k, 'f', BARN, 0, 4.6, 0, 4.4, 0, 0., 5.); [p.wall(k, s, 'stall', t) for s, t in (('l', .55), ('l', .8), ('r', .8))]; p.mid(k, 'tractor', 3.6, 6.2, r.choice((0, 2))) if r.random() < .7 else p.mid(k, 'mower', 3.6, 6.2); [p.mid(k, 'hay', x, z, r.choice((0, 1))) for x, z in ((-4.6, 2.), (4.9, 2.), (0, 17.6), (-2.2, 17.6), (2.2, 17.6), (0, 16.4))]; p.wall(k, 'l', 'workbench', .2); p.wall(k, 'r', 'shelving', .35); p.mid(k, 'drums', 5.4, 10.); return p
# ---------------------------------------------------------------- public buildings; W wide, D deep
def civic(seed, kind, W, D=14.6):
    p = Plan(seed); r = p.r; x0, x1 = -W/2, W/2; H = 3.8 if kind in ('police', 'town hall', 'library') else 3.4
    if kind == 'fire station':
        k = p.room(x0, x1, T, D, 4.8, 'slab', 'brickw', 'steelroof', lamps=(3, 2)); [p.out(k, 'f', ROLL, c, 4.4, 0, 4.2, 2, 0., 0.) for c in (-5.4, 0, 5.4)]; p.mid(k, 'firetruck', -5.4, 6.2, 2); p.mid(k, 'firetruck', 5.4, 6.2, 2) if r.random() < .5 else p.mid(k, 'pool', 5.4, 9., 1); [p.wall(k, 'b', n, t) for n, t in (('lockers', .15), ('lockers', .3), ('coats', .5), ('workbench', .7), ('kitchen', .9))]; p.wall(k, 'l', 'coats', .4); p.wall(k, 'r', 'coats', .5); p.wall(k, 'r', 'tires', .8) if False else None; return p
    if kind == 'library':
        k = p.room(x0, x1, T, D, H, 'redcarpet', 'cream', wains='panel'); door(p, k, SLIDE, 2.8, 2.8); p.mid(k, 'reception', -W/2+2.6, 2.6, 1) and (p.pt('clerk', -W/2+1.8, 2.6, 90), p.pt('till', -W/2+3.7, 2.6, 270)); [p.mid(k, 'bookcase', s*x, z, 0) for s in (-1, 1) for x in [2.6+i*2.7 for i in range(int((W/2-1.6)/2.7))] for z in (6., 7.9, 9.8, 11.7)]; [p.wall(k, s, 'bookwall') for s in 'bbbbblrlrlr']; p.mid(k, 'readtable', 3.2, 3.2); p.mid(k, 'readtable', W/2-2.2, 3.2); p.mid(k, 'plant', 1.9, .7); return p
    if kind == 'bank':
        k = p.room(x0, x1, T, D, 4.2, 'marble', 'cream', wains='marble'); door(p, k, SLIDE, 2.8, 2.8); n = max(1, int((W-6)/3.2)); [p.mid(k, 'teller', (i-(n-1)/2)*3.2, 8.6, 0) for i in range(n)]; p.pt('clerk', 0, 9.4, 180) if n % 2 else p.pt('clerk', 1.6, 9.4, 180); p.pt('till', 0 if n % 2 else 1.6, 7.6, 0); p.wall(k, 'b', 'vault', .5); p.mid(k, 'office', -W/2+2.2, 4., 1); p.mid(k, 'office', W/2-2.2, 4., 3); p.mid(k, 'bench', 0, 4.2); p.mid(k, 'planter', -3., 1.2); p.mid(k, 'planter', 3., 1.2); p.wall(k, 'l', 'cabinets', .9); p.wall(k, 'r', 'cabinets', .9); p.mid(k, 'rug', 0, 4.2, 0, True); art(p, k, 4, 'lr'); return p
    if kind == 'post office':
        k = p.room(x0, x1, T, D, H, 'greytiles', 'white', 'ceilt', wains='panel'); door(p, k, SLIDE, 2.8, 2.8); [p.out(k, 'f', WINDOW, c, 2.4, .9, 2.9, 0, None) for c in (-7.5, -4.4, 4.4, 7.5) if abs(c)+1.4 < W/2]; [p.mid(k, 'teller', x, 7., 0) for x in (-3.2, 0, 3.2)]; p.pt('clerk', 0, 7.8, 180); p.pt('till', 0, 6., 0); [p.wall(k, s, 'mailboxes', t) for s in 'lr' for t in (.1, .22, .34)]; p.mid(k, 'folding', -4.5, 2.6, 0); p.mid(k, 'bench', 4.5, 2.6); [p.mid(k, 'crates', x, 11.5) for x in (-6, -2, 2, 6)]; [p.wall(k, 'b', 'shelving') for _ in range(5)]; return p
    if kind == 'police':
        k = p.room(x0, x1, T, 8.4, H, 'greytiles', 'white', 'ceilt', wains='paleblue'); b = p.room(x0, x1, 8.4+IW, D, H, 'slab', 'grey', lamps=(3, 1)); door(p, k, SLIDE, 2.8, 2.8); p.link(k, b, W/2-1.6, 1.1); p.mid(k, 'reception', 0, 5.4, 2) and (p.pt('clerk', 0, 6.2, 180), p.pt('till', 0, 4.3, 0)); [p.mid(k, 'office', x, 6.2, 2) for x in (-W/2+2.4, -W/2+5., W/2-5.)]; p.wall(k, 'l', 'seats', .3); p.wall(k, 'r', 'seats', .3); p.wall(k, 'l', 'cabinets', .9); p.wall(k, 'r', 'watercooler', .6); art(p, k, 2, 'lr')
        n = int((W-3.4)/2.7); [(p.mid(b, 'cellbars', x0+1.35+i*2.7, 11.6, 0), p.wall(b, 'b', 'bed1', (1.35+i*2.7)/W)) for i in range(n)]; p.wall(b, 'f', 'bench', .3) if False else None; p.wall(b, 'f', 'lockers', .5); return p
    if kind == 'town hall':
        k = p.room(x0, x1, T, 6.8, H, 'marble', 'cream', wains='panel'); c = p.room(x0, x1, 6.8+IW, D, H, 'redcarpet', 'cream', wains='panel'); door(p, k, SLIDE, 2.8, 2.8); p.link(k, c, 0, 1.8, 2.5); p.mid(k, 'reception', W/2-3.4, 3.6, 3) and (p.pt('clerk', W/2-2.6, 3.6, 270), p.pt('till', W/2-4.5, 3.6, 90)); p.wall(k, 'l', 'cabinets', .5); p.mid(k, 'bench', -W/2+3.4, 3.4, 1); p.mid(k, 'planter', -2.8, 1.); p.mid(k, 'planter', 2.8, 1.); art(p, k, 5, 'lrb'); [p.mid(c, 'pew', s*2.9, z, 0) for s in (-1, 1) for z in (8.4, 9.6)]; p.mid(c, 'readtable', 0, 12.6); p.wall(c, 'b', 'board', .5); p.wall(c, 'l', 'bookwall'); p.wall(c, 'r', 'bookwall'); return p
    # clinic, hospital
    k = p.room(x0, x1, T, 6.6, H, 'tiles', 'white', 'ceilt', wains='mint'); door(p, k, SLIDE, 2.8 if kind == 'clinic' else 6., 2.8); p.mid(k, 'reception', 0, 4.6, 2) and (p.pt('clerk', 0, 5.4, 180), p.pt('till', 0, 3.5, 0)); [p.wall(k, s, 'seats', t) for s in 'lr' for t in (.3, .6)]; p.wall(k, 'l', 'watercooler', .9); p.mid(k, 'plant', x0+.4, .6); p.mid(k, 'plant', x1-.4, .6); art(p, k, 3, 'lrb')
    n = max(2, int(W/4.6)); w = (W-IW*(n-1))/n; q = [p.room(x0+i*(w+IW), x0+i*(w+IW)+w, 6.6+IW, min(D, 12.4), H, 'bluetiles', 'white') for i in range(n)]
    for i, z in enumerate(q): p.link(z, k, None, 1.2, 2.2); [p.wall(z, 'b', 'wardbed', t) for t in ((.25, .75) if w > 4.2 else (.4,))]; p.wall(z, 'l', 'basin', .3); p.wall(z, 'r', 'pills', .3) if i % 2 else p.wall(z, 'r', 'cabinets', .3)
    return p
def school(seed, W, D=15.6):
    p = Plan(seed); r = p.r; H = 3.0; v = p.room(-3.2, 3.2, -1.86, -.02, 2.95, 'greytiles', 'cream'); W = min(W, 32.); k = p.room(-W/2, W/2, T, 5.2, H, 'lino', 'cream', 'ceilt', wains='sage', lamps=(6, 1)); p.link(v, k, 0, 4.4, 2.7); p.porch(v, 6.44, 2.97); p.out(v, 'f', SLIDE, 0, 4., 0, 2.89, 0, -2.); n = 3 if W > 24 else 2; w = (W-IW*(n-1))/n
    [p.wall(k, 'f', 'lockers', t) for t in (.05, .15, .25, .75, .85, .95)]; p.mid(k, 'plant', -W/2+.5, 1.)
    for i in range(n):
        x = -W/2+i*(w+IW); c = p.room(x, x+w, 5.2+IW, 13., H, 'pinefloor', r.choice(('paleblue', 'mint', 'peach', 'sage')), 'ceilt', lamps=(2, 2)); p.link(c, k, x+1.1, 1.); p.wall(c, 'b', 'board', .5); p.mid(c, 'office', x+w*.75, 11.4, 2); [p.mid(c, 'pupil', x+w*.2+a*(w*.65/3), 7.2+b*1.15, 0) for a in range(4) for b in range(3)]; p.wall(c, 'l', 'bookshelf', .8); p.wall(c, 'r', 'bookshelf', .5); art(p, c, 2, 'lr')
    p.pt('host', 0, 3., 180); return p
def church(seed, wood):
    p = Plan(seed); r = p.r; v = p.room(-1.85, 1.85, -3.2, .6, 3.6, 'darkfloor', 'panel' if wood else 'conc'); k = p.room(-5.3, 5.3, .8, 19.7, 6.0, 'darkfloor', 'white' if wood else 'conc', 'beams', wains='panel', lamps=(2, 5)); p.link(v, k, 0, 1.9, 2.7); p.porch(v, 3.74, 3.62); p.out(v, 'f', HOUSE, 0, 1.8, 0, 2.8, 1, -3.4); [p.out(k, s, STAIN, 2.6+i*3.7, 1.3, 1.3, 4.7, i, None) for s in 'lr' for i in range(5)]
    [p.mid(k, 'pew', s*2.95, 4.2+i*1.25, 2) for s in (-1, 1) for i in range(8)]; p.mid(k, 'altar', 0, 17.2, 2); p.wall(k, 'b', 'cross', .5); p.wall(k, 'l', 'organ', .97); p.mid(k, 'plant', 4.6, 18.8); p.mid(k, 'rug', 0, 15., 1, True); p.pt('host', 1.4, 15.4, 180); return p
