"""Signs along the highways and at the corners of Ashburn: two sheets of their own, and where each sign stands. Used by street5.py; python3 guide.py prints what it found."""
import math, pickle, json, collections, re, numpy as np
from PIL import Image, ImageDraw
from layout import CITIES, W, number
import sheets5
from sheets5 import F, DJ
from scipy.spatial import cKDTree as KD
GREEN, WHITE, BLACK, BROWN = (16, 104, 62), (246, 246, 240), (20, 20, 22), (92, 58, 34)
class GuideCell(sheets5.Cell): sheet = 'guide'
class NameCell(sheets5.Cell): sheet = 'names'
class Sheet:
    """Signs of any size on one picture; the second picture, a quarter as big, is what shines back at night"""
    def __init__(s, kind, night): s.kind = kind; s.im = Image.new('RGB', (2048, 4096), (60, 60, 60)); s.x = s.y = 0; s.rows = {}; s.cells = {}; s.night = night
    def add(s, key, w, h, draw):
        if key in s.cells: return s.cells[key]
        s.x, y = s.rows.get(h, (2048, 0))                  # a row for every height of sign
        if s.x+w > 2048: s.x, y = 0, s.y; s.y += h; assert s.y <= 4096, s.kind.sheet+' sheet full'
        top, s.y = s.y, y; s.rows[h] = (s.x+w, y); t = Image.new('RGB', (w*2, h*2)); draw(ImageDraw.Draw(t), w*2, h*2, t); s.im.paste(t.resize((w, h), Image.LANCZOS), (s.x, s.y)); s.cells[key] = s.kind(((s.x+2)/2048, (s.y+2)/4096, (s.x+w-2)/2048, (s.y+h-2)/4096)); s.y = top; return s.cells[key]
    def save(s, out): s.im.save(out+f'rigit_b_{s.kind.sheet}.png'); s.im.resize((1024, 2048), Image.BOX).point(lambda v: int(v*s.night)).save(out+f'rigit_b_{s.kind.sheet}_n.png')
def fit(d, text, most, size, font=DJ):
    while d.textlength(text, font=F(font, size)) > most: size -= 2
    return F(font, size)
# ---- shields, in a box of z x z at x, y
def shield(d, x, y, z, kind, n):
    P = lambda *q: [(x+a*z, y+b*z) for a, b in q]; n = str(n)
    if kind == 'I':
        body = [(.08, .22), (.14, .06), (.30, .11), (.50, .05), (.70, .11), (.86, .06), (.92, .22), (.96, .46), (.86, .70), (.68, .86), (.50, .97), (.32, .86), (.14, .70), (.04, .46)]; d.polygon(P(*body), fill=WHITE); c = [(.5+(a-.5)*.92, .5+(b-.5)*.93) for a, b in body]; d.polygon(P(*c), fill=(24, 62, 140)); d.polygon(P(*[c[i] for i in (0, 1, 2, 3, 4, 5, 6)], (.925, .30), (.075, .30)), fill=(178, 34, 36)); d.line(P((.075, .30), (.925, .30)), fill=WHITE, width=int(z*.025))
        d.text((x+z*.5, y+z*.58), n, font=fit(d, n, z*.70, int(z*.50)), fill=WHITE, anchor='mm')
    elif kind == 'U':
        d.rounded_rectangle([x+.02*z, y+.02*z, x+.98*z, y+.98*z], int(z*.08), fill=BLACK); d.polygon(P((.10, .20), (.20, .08), (.35, .13), (.50, .08), (.65, .13), (.80, .08), (.90, .20), (.86, .36), (.93, .58), (.80, .80), (.50, .93), (.20, .80), (.07, .58), (.14, .36)), fill=WHITE); d.text((x+z*.5, y+z*.52), n, font=fit(d, n, z*.62, int(z*.60)), fill=BLACK, anchor='mm')
    elif kind == 'S':
        d.rounded_rectangle([x+.02*z, y+.02*z, x+.98*z, y+.98*z], int(z*.08), fill=BLACK); d.ellipse([x+.07*z, y+.07*z, x+.93*z, y+.93*z], fill=WHITE); d.text((x+z*.5, y+z*.50), n, font=fit(d, n, z*.66, int(z*.52)), fill=BLACK, anchor='mm')
    elif kind == 'C':
        d.polygon(P((.50, .02), (.98, .30), (.86, .98), (.14, .98), (.02, .30)), fill=(240, 196, 44)); d.polygon(P((.50, .07), (.93, .32), (.82, .94), (.18, .94), (.07, .32)), fill=(26, 56, 122)); d.text((x+z*.5, y+z*.30), 'COUNTY', font=F(DJ, int(z*.13)), fill=(240, 196, 44), anchor='mm'); d.text((x+z*.5, y+z*.62), n, font=fit(d, n, z*.62, int(z*.46)), fill=(240, 196, 44), anchor='mm')
    else:
        d.polygon(P((.10, .10), (.90, .10), (.78, .92), (.22, .92)), fill=WHITE); d.polygon(P((.145, .135), (.855, .135), (.75, .885), (.25, .885)), fill=BROWN); d.text((x+z*.5, y+z*.27), 'FOREST', font=F(DJ, int(z*.12)), fill=WHITE, anchor='mm'); d.text((x+z*.5, y+z*.58), n, font=fit(d, n, z*.50, int(z*.44)), fill=WHITE, anchor='mm')
kind_of = lambda n: 'I' if n[:2] == 'I-' else 'U' if n == 'SR-1' else 'S' if n[:3] == 'SR-' or n == 'CR-15' else 'C' if n[:3] == 'CR-' else 'F'
def arrow(d, x, y, z, how):                              # in a box z x z: l r u (ahead) e (off to the right)
    a = {'r': 0, 'e': -50, 'u': -90, 'l': 180}[how]*math.pi/180; c, s = math.cos(a), math.sin(a); R = lambda p, q: (x+z*(.5+p*c-q*s), y+z*(.5+p*s+q*c)); d.polygon([R(-.42, -.09), (R(.08, -.09)), R(.08, -.28), R(.45, 0), R(.08, .28), R(.08, .09), R(-.42, .09)], fill=WHITE)
def board(d, w, h, bg=GREEN): d.rounded_rectangle([0, 0, w-1, h-1], int(h*.10), fill=bg); d.rounded_rectangle([h*.04, h*.04, w-1-h*.04, h-1-h*.04], int(h*.08), outline=WHITE, width=max(2, int(h*.03)))
G = Sheet(GuideCell, .42); N = Sheet(NameCell, .38)
def c_route(name): z = 128 if name[:2] == 'I-' else 96; return G.add('route '+name, z, z, lambda d, w, h, t: (t.paste((118, 122, 126), (0, 0, w, h)) if kind_of(name) in 'ICF' else None, shield(d, 0, 0, w, kind_of(name), number(name))))
def c_way(name, word, how):                              # 25 NORTH and an arrow
    def f(d, w, h, t): board(d, w, h); z = h*.80; shield(d, h*.12, h*.10, z, kind_of(name), number(name)); d.text((h*1.05+(w-h*2.0)/2, h*.5), word, font=fit(d, word, w-h*2.15, int(h*.46)), fill=WHITE, anchor='mm'); arrow(d, w-h*.92, h*.10, z, how)
    return G.add(f'way {name} {word} {how}', 384, 96, f)
def c_exit(no, text, far, sh=None):                      # a third of a mile before it
    def f(d, w, h, t):
        board(d, w, h); d.text((h*.16, h*.23), 'EXIT '+no, font=F(DJ, int(h*.24)), fill=(250, 220, 70), anchor='lm'); d.text((w-h*.16, h*.23), far, font=F(DJ, int(h*.22)), fill=WHITE, anchor='rm'); x = h*.16
        if sh: shield(d, x, h*.36, h*.58, kind_of(sh), number(sh)); x += h*.72
        d.text(((x+w-h*.16)/2, h*.66), text, font=fit(d, text, w-h*.32-x, int(h*.42)), fill=WHITE, anchor='mm')
    return G.add(f'exit {no} {text} {far} {sh}', 512, 128, f)
def c_gore(no):
    def f(d, w, h, t): board(d, w, h); s = 'EXIT '+no; d.text(((w-h)*.5+h*.1, h*.5), s, font=fit(d, s, w-h*1.25, int(h*.56)), fill=WHITE, anchor='mm'); arrow(d, w-h*.98, h*.08, h*.84, 'e')
    return G.add('gore '+no, 256, 80, f)
def c_mile(n):
    def f(d, w, h, t): board(d, w, h); d.text((w/2, h*.22), 'MILE', font=F(DJ, int(w*.30)), fill=WHITE, anchor='mm'); d.text((w/2, h*.62), str(n), font=fit(d, str(n), w*.8, int(w*.62)), fill=WHITE, anchor='mm')
    return G.add('mile %d' % n, 64, 96, f)
def c_name(n):
    def f(d, w, h, t): d.rectangle([0, 0, w, h], fill=(14, 92, 56)); d.rectangle([2, 2, w-3, h-3], outline=WHITE, width=3); d.text((w/2, h*.52), n, font=fit(d, n, w*.92, int(h*.70)), fill=WHITE, anchor='mm')
    return N.add(n, 256, 56, f)
def c_house(n): return N.add('house '+n, 256, 64, lambda d, w, h, t: (d.rectangle([0, 0, w, h], fill=(32, 34, 38)), d.text((w/2, h/2), n, font=fit(d, n, w*.90, int(h*.62), sheets5.ANT), fill=(222, 206, 160), anchor='mm')))
def c_next(name, word, town, far):                        # 15 NORTH, to the next town, and how far
    def f(d, w, h, t):
        board(d, w, h); z = h*.78; shield(d, h*.11, h*.11, z, kind_of(name), number(name)); x = h*1.0; d.text((x, h*.27), word, font=F(DJ, int(h*.25)), fill=(250, 220, 70), anchor='lm'); d.text((w-h*.16, h*.27), '%d MI' % far, font=F(DJ, int(h*.22)), fill=WHITE, anchor='rm'); s = 'To '+town; d.text((x, h*.68), s, font=fit(d, s, w-h*.16-x, int(h*.42)), fill=WHITE, anchor='lm')
    return G.add(f'next {name} {word} {town} {far}', 384, 96, f)
def c_text(key, a, b, bg=GREEN):
    def f(d, w, h, t): board(d, w, h, bg); d.text((w/2, h*(.5 if not b else .38)), a, font=fit(d, a, w*.92, int(h*.44)), fill=WHITE, anchor='mm'); b and d.text((w/2, h*.76), b, font=fit(d, b, w*.92, int(h*.24)), fill=WHITE, anchor='mm')
    return G.add(key, 512, 128, f)
# ---- which way the ramps go
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; unit = lambda v: v/(np.linalg.norm(v)+1e-9)
def heading(road, d):                                    # the word on the sign: odd numbers run north and south, even ones and the rest east and west
    n = number(road); ns = n in (15, 25); return ('SOUTH' if d[1] > 0 else 'NORTH') if ns else ('EAST' if d[0] > 0 else 'WEST')
class X: pass
def flips(R):
    """ramps that are driven against their points: at an interstate a ramp goes the way the traffic does (the same rule as in traffic.py)"""
    I = [k for k, r in enumerate(R) if r['cls'] == 'interstate']; P = np.vstack([R[k]['xz'] for k in I]); Y = np.concatenate([R[k]['y'] for k in I]); D = -np.vstack([np.gradient(R[k]['xz'], axis=0) for k in I]); T = KD(P); o = {}
    for k, r in enumerate(R):
        if r['cls'] != 'ramp': continue
        for e in (0, -1):
            d, i = T.query(r['xz'][e], 6); ok = (d < 24) & (abs(Y[i]-r['y'][e]) < 3)
            if not ok.any(): continue
            i = i[ok][0]; p = r['xz'] if e == 0 else r['xz'][::-1]; j = min(3, len(p)-1); q = unit(p[j]-p[0])*(1 if e == 0 else -1)
            if q@D[i] < 0: o[k] = True
    return o
def find(R, flip, LINE):
    """every way from one road onto another over ramps: from (road, metres along it), to (road, word)"""
    P = np.vstack([r['xz'] for r in R]); O = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(R)]); I = np.concatenate([np.arange(len(r['xz'])) for r in R]); T = KD(P); ramps = [k for k, r in enumerate(R) if r['cls'] == 'ramp' and not r['name'].endswith(' end')]; fwd = {k: R[k]['xz'][::-1] if flip.get(k) else R[k]['xz'] for k in ramps}
    def at(k, p, d):                                     # what a ramp's end lies on: a road before another ramp
        b = None
        for q in T.query_ball_point(p, 22.):
            j = int(O[q])
            if j == k or R[j]['name'].endswith(' end'): continue
            c = np.linalg.norm(P[q]-p)+(0 if R[j]['cls'] != 'ramp' else 9)
            if b is None or c < b[0]: b = (c, j, int(I[q]))
        return b and b[1:]
    S = {k: at(k, fwd[k][0], None) for k in ramps}; E = {k: at(k, fwd[k][-1], None) for k in ramps}; o = []
    for k in ramps:
        if S[k] is None or R[S[k][0]]['cls'] == 'ramp': continue
        todo = [(k, 0)]; seen = {k}
        while todo:
            c, n = todo.pop(); e = E[c]; nxt = [j for j in ramps if j not in seen and S[j] and S[j][0] == c]
            for j in nxt: seen.add(j); todo.append((j, n+1))
            if e is None: continue
            if R[e[0]]['cls'] == 'ramp':
                if e[0] not in seen and n < 5: seen.add(e[0]); todo.append((e[0], n+1))
                continue
            x = X(); x.k = k; x.a, i = S[k]; x.sa = float(arclen(R[x.a]['xz'])[i]); x.b = e[0]; x.start = fwd[k][0]; x.d0 = unit(fwd[k][min(6, len(fwd[k])-1)]-fwd[k][0]); x.toi = R[x.b]['cls'] == 'interstate'; x.fromi = R[x.a]['cls'] == 'interstate'
            if x.toi: q = R[x.b]['xz']; j = e[1]; x.word = heading(R[x.b]['name'], -unit(q[min(j+3, len(q)-1)]-q[max(j-3, 0)]))      # traffic runs against the points
            o.append(x)
    return o
def miles(LINE):
    """for every interstate: points of its middle and the mile each is at, from the south or the west end"""
    o = {}
    for name in ('I-95', 'I-75', 'I-195', 'I-80'):
        L = [LINE[name][0]]
        if name == 'I-75':                               # both halves, and the mile they run with 125
            a, b = LINE['I-75'][0], LINE['I-75N'][0]; L = [a if a[0][1] > a[-1][1] else a[::-1], b if b[0][1] > b[-1][1] else b[::-1]]
        c = np.vstack(L); s = arclen(c); ns = number(name) in (15, 25); back = c[0][1] < c[-1][1] if ns else c[0][0] > c[-1][0]; o[name] = (c, (s[-1]-s if back else s)/1609.344, KD(c))
    return o
def mile_at(M, name, p): c, m, t = M[name]; return float(m[t.query(p)[1]])
def crossings(R, one):
    """where streets of two names meet in Ashburn: the point, the two directions, widths and names"""
    P, K, D = [], [], []
    for k, r in enumerate(R):
        if r['town'] != 'Ashburn' or r['cls'] not in ('street', 'arterial'): continue
        x = r['xz']; t = np.gradient(x, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9
        for i in np.flatnonzero(r['jn']): P.append(x[i]); K.append(k); D.append(t[i])
    P = np.array(P); T = KD(P); done = np.zeros(len(P), bool); o = []
    for i in range(len(P)):
        if done[i]: continue
        g = T.query_ball_point(P[i], 11.5); done[g] = True; best = None
        for a in g:
            for b in g:
                if one[K[a]] != one[K[b]] and one[K[a]] >= 0 and one[K[b]] >= 0:
                    c = abs(D[a]@D[b])
                    if best is None or c < best[0]: best = (c, a, b)
        if best and best[0] < .75: _, a, b = best; o.append((P[g].mean(0), D[a], D[b], K[a], K[b]))
    return o
if __name__ == '__main__':
    R = pickle.load(open('roads5.pkl', 'rb')); fl = flips(R); old = pickle.load(open('paint.pkl', 'rb'))['flip']; print('driven backwards:', len(fl), 'traffic says', len(old), 'different:', [(R[k]['name'], R[k]['xz'][0].round().tolist()) for k in set(fl) ^ set(old)]); LINE = pickle.load(open('stage3.pkl', 'rb'))[1]; M = miles(LINE)
    for x in find(R, fl, LINE): print(R[x.a]['name'], R[x.a]['cls'], '->', R[x.b]['name'], getattr(x, 'word', ''), 'mile %.1f' % mile_at(M, R[x.a]['name'], x.start) if x.fromi else '', x.start.round())
    print({k: round(float(v[1].max()), 1) for k, v in M.items()}); print(len(crossings(R, pickle.load(open('names.pkl', 'rb'))['one'])), 'crossings with two names')
