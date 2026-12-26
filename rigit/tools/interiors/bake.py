"""Puts rooms behind the doors of the island. Reads rooms_src.pkl (every building with its doors, windows and signs, written by world/city5.py) and
the land; writes rigit_rooms.bin for source/main/gameplay/Interiors.cpp.   python3 bake.py WORLDDIR OUTDIR   (a few minutes)"""
import sys, os, math, pickle, struct, collections, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layouts as L
from plan import *
from kit import KIT, COL, NAMES, GLOW, TEX
from atlas import TILES
T0 = time.time(); F = lambda v, q: math.floor(v/q+1e-6)*q; C = lambda v, q: math.ceil(v/q-1e-6)*q
KINDS = ['house', 'garage', 'cabin', 'flats', 'motel', 'apartments', 'lobby', 'store', 'market', 'diner', 'warehouse', 'factory', 'barn', 'school', 'church', 'police', 'fire station', 'library', 'bank', 'post office', 'town hall', 'clinic', 'hospital', 'townhome', 'leasing', 'studio', 'one bedroom', 'two bedroom', 'penthouse', 'walk-up', 'lot cottage', 'lot house', 'lot flat']; PTS = ['clerk', 'till', 'sleep', 'host', 'lift', 'lease', 'door']
cache = {}; MISS = collections.Counter(); TWO = []
def template(key, make):
    if key not in cache:
        cache[key] = None
        for t in range(3):
            try: p = make(abs(hash(str(key)))%100000 if False else sum(ord(c)*(i+7) for i, c in enumerate(str(key)))+t*977)
            except ValueError as e: MISS[f'{key[0]}: {e}'] += 1; continue
            o = [q for q in p.opens if q[4] < .1 and q[0] not in (WINDOW, PORCH)][0]; x = sum(shop_door(o[2], o[3], o[6]))/2 if o[0] == SHOPF else o[2]
            if p.reach((x, (o[7] or 0)+.75 if o[7] is None or o[7] > -1 else o[7]+.75)) and all(q.reach(q.start) for _, q in p.levels[1:]): cache[key] = p; break
            MISS[f'{key[0]}: blocked'] += 1
    return cache[key]
def units(tag, pics, solids, lm, seed):
    """[(key, maker, x, z, floor, kind, name, solids used)]"""
    U = []; P = collections.defaultdict(list); signs = []
    for m, cell, f, at, c, y, w, h in pics:
        if m == 'signs':
            if cell in SIGN: signs.append((c, y, SIGN[cell]))
        elif cell in PART and f == 'f' and y < 1: P[PART[cell][0]].append((at, c, y, w, h, PART[cell][1]))
    def sol(at, c, tol=.12): return next((s for s in solids if abs(s[4]-at) < tol and s[0]-.01 <= c <= s[1]+.01), None)
    def fl(*opts):
        return next((q for q in opts if q >= lm+.012), None)
    v = seed % 8
    if tag in ('house', 'farm'):
        for at, c, y, w, h, _ in P['DOOR'][:1]:
            s = sol(at, c)
            if s is None or fl(.3, .33) is None: continue
            a, b, d = F(c-s[0]-T_, .5), F(s[1]-T_-c, .5), F(s[5]-s[4]-T_, .5); two = s[3] > 6
            if a+b < 7 or min(a, b) < .85 or d < 6: MISS['house too small'] += 1; continue
            U.append((('house', a, b, d, two, v), lambda sd, a=a, b=b, d=d, two=two: L.house(sd, a, b, d, two), c, at, fl(.3, .33), 'house', '', [s])); two and TWO.append(a+b)
        for at, c, y, w, h, _ in P['GAR']:
            s = sol(at, c)
            if s is None or fl(.05, .15, .28, .33) is None: continue
            w_, d = F(s[1]-s[0]-.3, .25), F(s[5]-s[4]-T_, .5); U.append((('garage', w_, d, v), lambda sd, w_=w_, d=d: L.garage(sd, w_, d), c, at, fl(.05, .15, .28, .33), 'garage', '', [s]))
        for at, c, y, w, h, _ in P['BARN']:
            s = sol(at, c)
            if s is not None and fl(.12, .28, .33) is not None: U.append((('barn', v), L.barn, c, at, fl(.12, .28, .33), 'barn', '', [s]))
    elif tag == 'town' and fl(.05, .15):
        for i, (at, c, *_) in enumerate(sorted(P['GAR'], key=lambda q: q[1])):
            sd = 1 if any(abs(q[1]-c-2.92) < .1 for q in P['DOOR']) else -1; U.append((('town', sd, (v+i) % 8), lambda k, sd=sd: L.town(k, sd), c, at, fl(.05, .15), 'townhome', str(i+1), [sol(at, c)]))
    elif tag == 'cabin' and fl(.3, .33) and P['DOOR']:
        at, c = P['DOOR'][0][:2]; U.append((('cabin', v), L.cabin, c, at, fl(.3, .33), 'cabin', '', [sol(at, c)]))
    elif tag == 'flats' and fl(.33) and P['DOOR']:
        at, c = P['DOOR'][0][:2]; s = sol(at, c); side = 1 if c < (s[0]+s[1])/2 else -1; w, d = F(s[1]-s[0]-.4, .5), F(min(s[5]-s[4]-T_, 9.5), .5); U.append((('flats', side, w, d, v), lambda sd: L.flats(sd, side, w, d), c, at, .33, 'flats', '', [s]))
    elif tag == 'apart' and fl(.28, .31) and P['DOORG']:
        at, c = P['DOORG'][0][:2]; s = sol(at+1.6, c); half = min(F(s[1]-c-T_, .5), 12.5); U.append((('aparts', half, v), lambda sd: L.aparts(sd, half, 14.), c, at+1.6, fl(.28, .31), 'apartments', '', [s]))
    elif tag == 'motel' and fl(.17, .26):
        for i, (at, c, *_) in enumerate(P['DOOR']): U.append((('motel', (v+i) % 8), L.motel, c, at, fl(.17, .26), 'motel', str(i+1), [sol(at, c)]))
    elif tag == 'church' and fl(.31, .33):
        at, c = P['DOOR'][0][:2]; wood = any(m == 'parts' and SRC['VENT'] == cell for m, cell, *_ in pics) if 'VENT' in SRC else v % 2 == 0; U.append((('church', wood, v % 4), lambda sd: L.church(sd, wood), c, at+3.4, fl(.31, .33), 'church', '', list(solids[:2])))
    elif tag in ('shops', 'strip', 'mid', 'tower'):
        f = fl(.17, .28, .33) if tag == 'strip' else fl(.06, .28, .33) if tag == 'tower' else fl(.28, .33)
        if f is None: return U
        for i, (at, c, y, w, h, var) in enumerate(P['SHOP']):
            s = sol(at, c); near = min((q for q in signs if q[1] > 2.4), key=lambda q: abs(q[0]-c), default=None); biz = near[2][5:] if near and near[2].startswith('shop ') and abs(near[0]-c) < 2 else ('CAFE', 'BOOKS', 'BAKERY', 'FLOWERS', 'RECORDS', 'CAMERAS', 'OPTICIAN', 'SHOES')[(seed+i) % 8]; gap = {'shops': .5, 'strip': .7, 'mid': .8, 'tower': 0}[tag]
            iw = F(w+gap-.4, .25); iw = max(iw, 4.) if tag != 'tower' else F(w, .25); d = F(min(s[5]-s[4]-T_, 11.), 1.); pw = min(C(w, .25), iw-.1); top = round(y+h-f, 2); hh = 3.2 if top < 3 else 3.7; g = {'shops': 4., 'strip': 4.3, 'mid': 4.4, 'tower': 6.4}[tag]
            if iw < 3.9: MISS['shop too narrow'] += 1; continue
            U.append((('store', biz, iw, d, var, pw, top, (v+i) % 4), lambda sd, b=biz, iw=iw, d=d, var=var, pw=pw, top=top, hh=hh: L.store(sd, b, iw, d, var, hh, top, pw), c, at, f, 'store', biz, [s]))
        for at, c, y, w, h, _ in P['GLASSD']:
            s = sol(at, c); S = s[1]-s[0]
            if tag == 'mid': k = max(1, round((S+.8)/7)) if False else len(P['SHOP'])+1; iw = F(S/k-.4, .25)
            else: iw = F(max(.27*S, 6.4), .25)
            top = round(y+h-f, 2); d = F(min(s[5]-s[4]-T_, 10. if tag == 'mid' else 12.), 1.); hh = max(3.6, top+.3)
            if iw < w+.2: MISS['lobby too narrow'] += 1; continue
            sign = next((q[2].split(' ', 1)[1] for q in signs if abs(q[0]-c) < 2), '') if tag == 'tower' else ''
            if (sign in LIVE_IN if tag == 'tower' else seed*2654435761 % 4294967296 / 4294967296 < .38) and iw >= 6.4: U.append((('leasing', iw, d, w, top, v), lambda sd: L.leasing(sd, iw, d, SLIDE, w, top, hh), c, at, f, 'leasing', sign or HOUSES[seed*7919 % 104729 % len(HOUSES)], [s]))
            else: U.append((('lobby', iw, d, w, top, v), lambda sd: L.lobby(sd, iw, d, SLIDE, w, top, hh), c, at, f, 'lobby', next((q[2].split(' ', 1)[1] for q in signs if abs(q[0]-c) < 2), ''), [s]))
    elif tag in ('warehouse', 'factory'):
        f = fl(.08, .2, .33)
        if f is None or not P['DOCK']: return U
        D = sorted(P['DOCK'], key=lambda q: q[1]); at = D[0][0]; s = max(solids, key=lambda q: (q[1]-q[0])*(q[5]-q[4])); m = (s[0]+s[1])/2; W = s[1]-s[0]-.4; d = s[5]-s[4]-T_-(9. if tag == 'factory' else 0); docks = [round(q[1]-m, 2) for q in D]; sd_ = [round(q[1]-m, 2) for q in P['DOOR']]; h = (s[3]-1.5 if tag == 'warehouse' else 9.)-.5-f
        if d < 12: return U
        U.append(((tag, round(W, 1), round(d, 1), tuple(docks), v), lambda sd: L.hall(sd, W, d, h, docks, D[0][3], 4.0 if tag == 'warehouse' else 4.4, sd_[0] if sd_ and sd_[0]-.6 > docks[-1]+D[0][3]/2 else None, tag == 'factory'), m, at, f, tag, next((q[2].split(' ', 1)[1] for q in signs), ''), [s]))
    elif tag == 'market':
        f = fl(.06, .2, .33)
        if f is None: return U
        at, c, y, w, h, _ = P['GLASSD'][0]; s = sol(at, c); fr = [(q[1], q[3], q[5]) for q in P['SHOP']]; W, d = F(s[1]-s[0]-.4, .5), F(s[5]-s[4]-T_, .5); U.append((('market', W, d, tuple(fr), v % 3), lambda sd: L.market(sd, W, d, fr), c, at, f, 'market', '', [s]))
    elif tag == 'diner' and fl(.32) and P['GLASSD']: at, c = P['GLASSD'][0][:2]; U.append((('dinercar', v % 3), L.dinercar, c, at, .32, 'diner', '', [sol(at, c)]))
    elif tag == 'school' and fl(.06, .2) and P['GLASSD']: at, c = P['GLASSD'][0][:2]; s = sol(at+2, c); W = F(s[1]-s[0]-.4, .5); U.append((('school', W, v % 3), lambda sd: L.school(sd, W), c, at+2, fl(.06, .2), 'school', '', [s]))
    elif tag in ('police', 'post office', 'bank', 'town hall', 'library', 'clinic') and fl(.32) and P['GLASSD']: at, c = P['GLASSD'][0][:2]; s = sol(at, c); W = F(s[1]-s[0]-.4, .5); U.append(((tag, W, v % 3), lambda sd: L.civic(sd, tag, W), c, at, .32, tag, '', [s]))
    elif tag == 'fire station' and fl(.12, .28) and P['GAR']: g = sorted(P['GAR'], key=lambda q: q[1]); at, c = g[1][:2]; s = sol(at, c); W = F(s[1]-s[0]-.4, .5); U.append(((tag, W, v % 3), lambda sd: L.civic(sd, tag, W), c, at, fl(.12, .28), tag, '', [s]))
    elif tag == 'hospital' and fl(.12, .28) and P['GLASSD']: at, c = P['GLASSD'][0][:2]; s = sol(at, c); W = min(34., F(s[1]-s[0]-.4, .5)); U.append(((tag, W), lambda sd: L.civic(sd, tag, W), c, at, fl(.12, .28), tag, '', [s]))
    return [u for u in U if u[7] and all(q is not None for q in u[7])]
LIVE_IN = ('MERIDIAN HOUSE', 'LAKE STREET TOWER')         # towers people live in; the other four are offices
HOUSES = ('THE ALDER', 'HARBOR ARMS', 'REDFIN COURT', 'THE WHITCOMB', 'CANAL HOUSE', 'THE BEACON', 'STERLING FLATS', 'THE CORONET', 'PIER POINT', 'THE ASHBY', 'UNION TERRACE', 'THE MARLOWE', 'GRANITE HOUSE', 'THE LINDEN', 'FOUNDRY LOFTS', 'THE PARAMOUNT')
T_ = .20
def subtract(R, q):                                       # rectangles left of R when q is taken out
    o = []
    for x0, x1, z0, z1 in R:
        a, b, c, d = max(x0, q[0]), min(x1, q[1]), max(z0, q[2]), min(z1, q[3])
        if a >= b or c >= d: o.append((x0, x1, z0, z1)); continue
        for r in ((x0, a, z0, z1), (b, x1, z0, z1), (a, b, z0, c), (a, b, d, z1)):
            if r[1]-r[0] > .02 and r[3]-r[2] > .02: o.append(r)
    return o
if __name__ == '__main__':
    WD, OUT = sys.argv[1], sys.argv[2]; sys.path.insert(0, WD); os.chdir(WD); from common import W, N
    SRCB, cells, SRC = pickle.load(open('rooms_src.pkl', 'rb')); H = np.load('height_roads.npy'); px = W/(N-1); SIGN = {tuple(v): k for k, v in cells.items()}; PART = {tuple(SRC[k]): (k, 0) for k in ('DOOR', 'DOORG', 'GLASSD', 'DOCK', 'GAR', 'BARN')}; PART.update({tuple(c): ('SHOP', i) for i, c in enumerate(SRC['SHOP'])})
    def hs(x, z): a = np.asarray(x)/px; b = np.asarray(z)/px; i = a.astype(int); j = b.astype(int); a = a-i; b = b-j; return H[j, i]*(1-a)*(1-b)+H[j, i+1]*a*(1-b)+H[j+1, i]*(1-a)*b+H[j+1, i+1]*a*b
    import housenames; TALL_, LOW_ = housenames.of(SRCB, cells); TI = {}; TL = []; INST = []; BLD = []; done = collections.Counter(); left = collections.Counter(); names = ['']; units_n = collections.Counter()
    for n, (tag, O, ex, ez, y0, pics, solids) in enumerate(SRCB):
        if not solids or tag in ('tanks', 'water tower', 'park', 'capitol'): continue
        big = max(solids, key=lambda s: (s[1]-s[0])*(s[5]-s[4])); X, Z = np.meshgrid(np.linspace(big[0]+.1, big[1]-.1, 6), np.linspace(big[4]+.1, big[5]-.1, 6)); lm = float(hs(O[0]+X*ex[0]+Z*ez[0], O[1]+X*ex[1]+Z*ez[1]).max()-y0)
        U = units(tag, pics, solids, lm, int(O[0]*7+O[1]*13)); got = []
        for key, make, x, z, f, kind, name, S in U:
            p = template(key, make)
            if p is None: continue
            o = [q for q in p.opens if q[4] < .1 and q[0] not in (WINDOW, PORCH)][0]; ox = sum(shop_door(o[2], o[3], o[6]))/2 if o[0] == SHOPF else o[2]; pz = z+(o[7] or 0); g = float(hs([O[0]+(x+ox)*ex[0]+(pz-.9)*ez[0]], [O[1]+(x+ox)*ex[1]+(pz-.9)*ez[1]])[0])-y0
            if not -.35 < f-g < 2.5: MISS[f'{tag}: ground at the door {"too low" if f > g else "too high"}'] += 1; continue
            if key not in TI: TI[key] = len(TL); TL.append((kind, p))
            if kind == 'leasing': name = TALL_.get(n) or next(LOW_)
            if name not in names: names.append(name)
            got.append((TI[key], x, z, f, names.index(name), S, p)); units_n[kind] += 1
        if not got: left[tag] += 1; continue
        done[tag] += 1; used = []; rest = []
        for *_, S, p in got: used += [s for s in S if s not in used]
        for s in used:
            R = [(s[0], s[1], s[4], s[5])]
            for t, x, z, f, nm, S, p in got:
                if s not in S: continue
                for i, (Y, lv) in enumerate(p.levels):
                    for r in lv.rooms:
                        b = r['b']; q = (x+b[0]-IW, x+b[1]+IW, z+b[2]-T_-.05, z+b[3]+IW); R = subtract(R, q) if i == 0 else R; a, c, d, e = max(q[0], s[0]), min(q[1], s[1]), max(q[2], s[4]), min(q[3], s[5]); top = f+p.levels[i+1][0] if i+1 < len(p.levels) else s[3]
                        if a < c and d < e and top-(f+Y+r['h']) > .05: rest += [(u0, u1, f+Y+r['h'], top, u2, u3) for u0, u1, u2, u3 in cut([(a, c, d, e)], [(x+h_[0], x+h_[1], z+h_[2], z+h_[3]) for h_ in lv.cutc])]
            rest += [(a, b, s[2], s[3], c, d) for a, b, c, d in R]
        for t, x, z, f, nm, S, p in got:                                       # the floor
            for r in p.rooms: b = r['b']; rest.append((x+b[0]-IW, x+b[1]+IW, -1., f, z+b[2]-(T_ if b[2] >= 0 else .15), z+b[3]+IW))
        if tag == 'flats': d_ = next(q for q in pics if q[1] == tuple(SRC['DOOR'])); rest += [(d_[4]-1, d_[4]+1, -.9, .32, d_[3]-1.5, d_[3]-.02), (d_[4]-1, d_[4]+1, -.9, .16, d_[3]-2., d_[3]-1.5)]      # its stoop
        BLD.append((O, ex, y0, [(O[0]+(s[0]+s[1])/2*ex[0]+(s[4]+s[5])/2*ez[0], O[1]+(s[0]+s[1])/2*ex[1]+(s[4]+s[5])/2*ez[1]) for s in used], rest, len(INST), len(got))); INST += [(t, x, z, f, nm) for t, x, z, f, nm, *_ in got]
    print('%.0f s: %d buildings of %d, %d units, %d plans' % (time.time()-T0, len(BLD), len(SRCB), len(INST), len(TL))); print(' in:', dict(done)); print(' out:', dict(left)); print(' units:', dict(units_n)); print(' why not:', dict(MISS.most_common(14)))
    n0 = len(TL)
    for kind in L.UP:                                       # what the elevator goes to: put into a building by the game when somebody rides up
        for v in range({'studio': 8, 'one bedroom': 10, 'two bedroom': 8, 'penthouse': 4, 'walk-up': 8}[kind]):
            for t in range(5):
                try: p = L.upstairs(v*131+t*977+17, kind)
                except ValueError: continue
                lift = next(q for q in p.pts if q[0] == 'door')
                if p.reach((lift[1], lift[2])): TL.append((kind, p)); break
    for kind, f in L.LOTS.items():                         # behind the walls of build_homes.py; the first is what the place looks like, the others are more ways to furnish it
        n = 0; first = None; fixed = lambda p: [q for _, l in p.levels for q in l.props if not KIT[q[0]]['move']]
        for t in range(200):
            try: p = f(400+t)
            except ValueError: continue
            if p.reach(p.start) and all(q.reach(q.start) for _, q in p.levels[1:]) and n < 4 and (first is None or fixed(p) == first): TL.append((kind, p)); n += 1; first = first or fixed(p)
        assert n == 4, (kind, n)
    print(' upstairs: %d plans' % (len(TL)-n0)); assert len(TL) < 65536
    # and a list of the towers people live in, for the map
    lease = [(names[nm], O, y0, ex, z, x) for O, ex, y0, S, rest, first, cnt in BLD for t, x, z, f, nm in INST[first:first+cnt] if TL[t][0] == 'leasing']; T__ = set(TALL_.values()); big = [q for q in lease if q[0] in T__]
    V = lambda q: 'vector3(%.1f, %.1f, %.1f)' % (q[1][0]+q[5]*q[3][0]-(q[4]-1.5)*q[3][1], q[2]+50, q[1][1]+q[5]*q[3][1]+(q[4]-1.5)*q[3][0])
    P2 = lambda q: (q[1][0]+q[5]*q[3][0]-q[4]*q[3][1], q[1][1]+q[5]*q[3][1]+q[4]*q[3][0]); furn = []        # one for every 300 m will do, Ashburn has hundreds
    for q in [(names[nm], O, y0, ex, z, x) for O, ex, y0, S, rest, first, cnt in BLD for t, x, z, f, nm in INST[first:first+cnt] if names[nm] == 'FURNITURE']:
        if all(math.dist(P2(q), P2(o)) > 300 for o in furn): furn.append(q)
    open(os.path.join(OUT, 'rigit_lease_at.as'), 'w').write('// Written by tools/interiors/bake.py: the front doors of the apartment towers, and the motels, for the map\nconst array<vector3> LEASE_AT = {'+', '.join(V(q) for q in big)+'};\nconst array<string> LEASE_NAME = {'+', '.join('"%s"' % q[0] for q in big)+'};\n// and the motels\nconst array<vector3> MOTEL_AT = {'+', '.join('vector3(%.1f, %.1f, %.1f)' % (B[1][0], B[4]+50, B[1][1]) for B in SRCB if B[0] == 'motel')+'};\n// and the furniture stores\nconst array<vector3> FURN_AT = {'+', '.join(V(q) for q in furn)+'};\n'); print(' leasing offices: %d, %d of them in towers' % (len(lease), len(big)))
    # ---------------------------------------------------------------- the file
    o = bytearray(b'RIRM'+struct.pack('<I', 2)); cm = lambda *v: struct.pack('<%dh' % len(v), *[max(-32767, min(32767, round(q*100))) for q in v]); mm = lambda *v: struct.pack('<%dh' % len(v), *[round(q*1000) for q in v]); st = lambda s: struct.pack('<B', len(s))+s.encode()
    o += struct.pack('<B', len(COL)); 
    for n_, c in COL.items(): o += struct.pack('<4B', *[round(v*255) for v in c], n_ in GLOW)+struct.pack('<B', TILES.index(TEX.get(n_, 'plain')))
    o += struct.pack('<B', len(SN))
    for n_ in SN: a, b, pt = SURF[n_]; o += struct.pack('<7B', *[round(v*255) for v in a], *[round(v*255) for v in (b or a)], pt)+struct.pack('<B', TILES.index(STEX[n_]))
    PN = list(KIT); assert len(PN) < 256; o += struct.pack('<H', len(PN))
    for n_ in PN:
        q = KIT[n_]; o += struct.pack('<H', len(q['q'])); o += b''.join(struct.pack('<B', c)+mm(*[v for p_ in (P if len(P) == 4 else (*P, P[-1])) for v in p_]) for c, P in q['q']); o += struct.pack('<B', len(q['hit']))+b''.join(mm(*h) for h in q['hit'])+struct.pack('<BB', q['move'], len(q['seats']))+b''.join(mm(*e[:3])+struct.pack('<B', e[3]) for e in q['seats'])
    o += struct.pack('<B', len(KINDS))+b''.join(st(k) for k in KINDS); o += struct.pack('<H', len(names))+b''.join(st(n_) for n_ in names); o += struct.pack('<I', len(TL))
    for kind, p in TL:
        Q, X, P_, L_, O_, T_s, R_ = p.whole(); o += struct.pack('<BH', KINDS.index(kind), len(Q)); o += b''.join(struct.pack('<BB', q[0], SN.index(q[6]))+cm(*q[1:6]) for q in Q); o += struct.pack('<H', len(X))+b''.join(cm(*q) for q in X); o += struct.pack('<H', len(P_))+b''.join(struct.pack('<BB', PN.index(n_), k)+cm(x, z, y) for n_, x, y, z, k in P_)
        o += struct.pack('<B', len(L_))+b''.join(cm(*q) for q in L_); o += struct.pack('<B', len(O_))
        for kind_, sd, c, w, y_0, y_1, var, inner, plane in O_: o += struct.pack('<BBB', kind_, 'fblr'.index(sd), var)+cm(c, w, y_0, y_1, inner+(-.16 if sd in 'fl' else .16) if plane is None else plane, inner)
        o += struct.pack('<B', len(T_s))+b''.join(struct.pack('<BB', PTS.index(k), int(yaw/90) % 4)+cm(x, z, y) for k, x, y, z, yaw in T_s)
        o += struct.pack('<B', len(R_))+b''.join(cm(*q) for q in R_)
    o += struct.pack('<I', len(BLD))
    for O, ex, y0, S, rest, first, cnt in BLD: o += struct.pack('<5fIB', O[0], y0+50., O[1], ex[0], ex[1], first, cnt)+struct.pack('<B', len(S))+b''.join(struct.pack('<2f', *q) for q in S)+struct.pack('<H', len(rest))+b''.join(cm(*q) for q in rest)
    o += struct.pack('<I', len(INST))+b''.join(struct.pack('<HHfff', t, nm, x, f, z) for t, x, z, f, nm in INST); o += b''.join(st(n_) for n_ in PN)+b''.join(st(n_) for n_ in SN); open(os.path.join(OUT, 'rigit_rooms.bin'), 'wb').write(o); import zlib; print('%.1f MB, packed %.1f' % (len(o)/1e6, len(zlib.compress(bytes(o), 6))/1e6))
