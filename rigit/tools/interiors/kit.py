"""Furniture and fittings for the rooms behind ordinary doors. Every piece is a handful of coloured faces plus the boxes you bump into.
Frame of a piece: its back is at z = 0 and it grows towards +z (its front); x is centred; y up from the floor. Free-standing pieces are centred on z too."""
import math, random
COL = dict(white=(.90,.90,.87), cream=(.86,.80,.68), beige=(.78,.70,.58), grey=(.56,.57,.58), dgrey=(.33,.34,.36), dark=(.15,.15,.17), black=(.07,.07,.08), steel=(.64,.66,.69), chrome=(.78,.80,.83), oak=(.52,.36,.21), pine=(.70,.53,.33), walnut=(.33,.21,.13),
    red=(.68,.17,.14), brick=(.55,.27,.20), orange=(.82,.45,.15), yellow=(.88,.72,.20), green=(.22,.45,.24), dgreen=(.13,.27,.18), olive=(.42,.44,.24), teal=(.18,.44,.46), blue=(.20,.33,.56), navy=(.13,.18,.32), sky=(.50,.66,.78), purple=(.40,.27,.48), pink=(.82,.55,.58), rose=(.62,.32,.36),
    sheet=(.88,.87,.82), pillow=(.94,.93,.90), leaf=(.23,.46,.20), soil=(.24,.17,.12), glass=(.55,.68,.74), mirror=(.66,.74,.80), screen=(.28,.55,.62), lamp=(1.,.95,.80), tan=(.66,.52,.36), hay=(.80,.68,.33), concrete=(.58,.57,.55), rubber=(.10,.10,.11), copper=(.68,.40,.24), gold=(.80,.64,.25), paper=(.90,.87,.78), chalk=(.14,.25,.20), meat=(.72,.30,.28), bread=(.78,.56,.30))
NAMES = list(COL); GLOW = {'lamp', 'screen'}
TEX = dict(steel='metal', chrome='metal', copper='metal', gold='metal', oak='wood', pine='wood', walnut='wood', brick='concrete', red='cloth', orange='cloth', green='cloth', dgreen='cloth', olive='cloth', teal='cloth', blue='cloth', navy='cloth', purple='cloth', pink='cloth', rose='cloth', beige='cloth', tan='cloth', sheet='cloth', pillow='cloth', leaf='leaf', soil='carpet', hay='carpet', concrete='concrete', rubber='rubber', paper='paper', bread='concrete')
# what can be bought, carried and put anywhere
MOVABLE = {'sofa', 'armchair', 'coffee_table', 'tv', 'rug', 'bookshelf', 'floor_lamp', 'plant', 'dining', 'fridge', 'stove', 'washer', 'bed2', 'bed1', 'nightstand', 'wardrobe', 'dresser', 'desk', 'picture', 'coats', 'boxes', 'piano', 'pool', 'jukebox', 'stool', 'cafe_table', 'bench', 'guitars', 'chair', 'ceil_lamp', 'ceil_fan', 'sinkunit', 'vanity', 'homebench', 'computer'}
# where somebody sits: x, height of the seat, z, and which way (0 to the front, then quarter turns)
_D = [(x, .46, z, a) for x, z, a in ((-.36, -.62, 0), (.36, -.62, 0), (-.36, .62, 2), (.36, .62, 2))]
SEATS = dict(sofa=[(-.55, .54, .42, 0), (0, .54, .42, 0), (.55, .54, .42, 0)], armchair=[(0, .54, .42, 0)], dining=_D, desk=[(.15, .46, .85, 2)], computer=[(.02, .46, .85, 2)], bed2=[(-.62, .56, 1.3, 3), (.62, .56, 1.3, 1)], bed1=[(-.32, .56, 1.1, 3), (.32, .56, 1.1, 1)], chair=[(0, .46, 0, 0)], stool=[(0, .76, 0, 0)], bench=[(-.4, .45, 0, 0), (.4, .45, 0, 0)], seats=[(-1.02+i*.51+.24, .48, .28, 0) for i in range(4)], pew=[(x, .45, .02, 0) for x in (-1.4, -.7, .7, 1.4)], cafe_table=[(-.62, .46, 0, 1), (.62, .46, 0, 3)], barber=[])
KIT = {}                                                # name -> dict(q=quads, hit=boxes, size=(w, d, h), mid=bool)
class G:
    def __init__(s, full=False): s.q = []; s.hit = []; s.full = full; s.seats = []
    def quad(s, c, *p): s.q.append((NAMES.index(c), tuple(tuple(map(float, v)) for v in p)))
    def box(s, c, x0, x1, y0, y1, z0, z1, hit=False, skip=''):
        """skip: faces nobody sees (b back, d down, u up, l, r, f). What people can carry about has them all"""
        if s.full and len(skip) < 4 and min(x1-x0, y1-y0, z1-z0) > .012: skip = '' if y0 > .02 or 'd' not in skip else 'd'; y0 = max(y0, .0)
        if 'r' not in skip: s.quad(c, (x1,y0,z1), (x1,y0,z0), (x1,y1,z0), (x1,y1,z1))
        if 'l' not in skip: s.quad(c, (x0,y0,z0), (x0,y0,z1), (x0,y1,z1), (x0,y1,z0))
        if 'f' not in skip: s.quad(c, (x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1))
        if 'b' not in skip: s.quad(c, (x1,y0,z0), (x0,y0,z0), (x0,y1,z0), (x1,y1,z0))
        if 'u' not in skip: s.quad(c, (x0,y1,z1), (x1,y1,z1), (x1,y1,z0), (x0,y1,z0))
        if 'd' not in skip and y0 > (.02 if s.full else .3): s.quad(c, (x0,y0,z0), (x1,y0,z0), (x1,y0,z1), (x0,y0,z1))
        if hit: s.hit.append((x0, x1, y0, y1, z0, z1))
    def bar(s, c, x, z, y0, y1, r, n=6, cap=True):
        P = [(x+r*math.cos(2*math.pi*k/n), z+r*math.sin(2*math.pi*k/n)) for k in range(n)]
        for k in range(n): a, b = P[k], P[(k+1) % n]; s.quad(c, (b[0],y0,b[1]), (a[0],y0,a[1]), (a[0],y1,a[1]), (b[0],y1,b[1]))
        if cap:
            for k in range(1, n-1, 2): s.quad(c, *[(P[j % n][0], y1, P[j % n][1]) for j in (0, k+2 if k+2 < n else k+1, k+1, k)])
    def log(s, c, x0, x1, y, z, r, n=8):                 # lying along x
        P = [(y+r*math.cos(2*math.pi*k/n), z+r*math.sin(2*math.pi*k/n)) for k in range(n)]
        for k in range(n): a, b = P[k], P[(k+1) % n]; s.quad(c, (x0,*a), (x0,*b), (x1,*b), (x1,*a))
        for x, o in ((x0, 0), (x1, 1)):
            for k in range(1, n-1, 2): p = [(x, *P[j % n]) for j in (0, k, k+1, k+2 if k+2 < n else k+1)]; s.quad(c, *(p[::-1] if not o else p))
    def solid(s, *b): s.hit.append(b)
    def legs(s, c, x0, x1, z0, z1, h, t=.05):
        for x in (x0, x1-t):
            for z in (z0, z1-t): s.box(c, x, x+t, 0, h, z, z+t, skip='ud')
def piece(mid=False, var=1):
    def deco(f):
        for v in range(var):
            g = G(f.__name__ in MOVABLE); g.v = v; r = random.Random(f.__name__+str(v)); f(g, r) if f.__code__.co_argcount == 2 else f(g); P = [p for _, q in g.q for p in q]; lo = [min(p[k] for p in P) for k in range(3)]; hi = [max(p[k] for p in P) for k in range(3)]
            KIT[f.__name__+(str(v) if v else '')] = dict(q=g.q, hit=g.hit, lo=lo, hi=hi, mid=mid, var=var, move=g.full, seats=SEATS.get(f.__name__, ()))
        return f
    return deco
STUFF = ('red', 'blue', 'yellow', 'green', 'white', 'orange', 'teal', 'cream', 'purple', 'sky', 'pink', 'navy')
def goods(g, r, x0, x1, y, h, z0, z1, cols=STUFF, w=(.10, .26), fill=.93, skip='bd'):
    x = x0+.02
    while x < x1-.08:
        a = r.uniform(*w); c = r.choice(cols); hh = h*r.uniform(.6, .95)
        for _ in range(r.randint(1, 4)):
            if x+a > x1: break
            if r.random() < fill: g.box(c, x, x+a-.015, y, y+hh, z0, z1, skip=skip)
            x += a
        x += .02
# ---------------------------------------------------------------- at home
def _sofa(g, w, c, c2):
    g.box(c, -w/2, w/2, .08, .42, .05, .88, True); g.box(c, -w/2, w/2, .42, .86, 0, .24, True); [g.box(c, *b, .42, .62, 0, .88) for b in ((-w/2, -w/2+.18), (w/2-.18, w/2))]; n = 3 if w > 1.8 else 2 if w > 1.2 else 1; k = (w-.40)/n; [g.box(c2, -w/2+.2+i*k+.01, -w/2+.2+(i+1)*k-.01, .42, .54, .24, .86, skip='d') for i in range(n)]
@piece(var=5)
def sofa(g, r): c = (('teal', 'sky'), ('brick', 'rose'), ('olive', 'beige'), ('navy', 'blue'), ('beige', 'cream'))[g.v]; _sofa(g, 2.05, *c)
@piece(var=5)
def armchair(g, r): c = (('teal', 'sky'), ('brick', 'rose'), ('olive', 'beige'), ('navy', 'blue'), ('beige', 'cream'))[g.v]; _sofa(g, .95, *c)
@piece(mid=True)
def coffee_table(g): g.box('oak', -.55, .55, .36, .41, -.30, .30, True); g.legs('oak', -.52, .52, -.27, .27, .36); g.box('paper', -.2, .08, .41, .425, -.1, .1, skip='d'); g.box('red', .22, .30, .41, .50, .05, .13, skip='d')
@piece(var=2)
def tv(g, r): g.box('walnut', -.70, .70, .05, .48, .02, .46, True); g.box('dark', -.45, .45, .48, 1.08, .06, .40); g.box('screen' if r.random() < .5 else 'dgrey', -.38, .28, .55, 1.02, .40, .405, skip='bdulr'); [g.box('steel', .33, .38, y, y+.04, .40, .42) for y in (.65, .75)]
@piece(mid=True, var=4)
def rug(g, r): a, b = (('brick', 'beige'), ('navy', 'cream'), ('olive', 'tan'), ('rose', 'cream'))[g.v]; g.box(a, -1.2, 1.2, 0, .012, -.8, .8, skip='dlrfb'); g.box(b, -1.05, 1.05, .012, .016, -.65, .65, skip='dlrfb'); g.box(a, -.85, .85, .016, .02, -.45, .45, skip='dlrfb')
@piece(var=3)
def bookshelf(g, r):
    [g.box('oak', *b) for b in ((-.5, -.46, 0, 1.95, 0, .30), (.46, .5, 0, 1.95, 0, .30), (-.46, .46, 1.91, 1.95, 0, .30))]; g.box('walnut', -.46, .46, 0, 1.91, 0, .02, skip='bdulr'); g.solid(-.5, .5, 0, 1.95, 0, .30)
    for y in (.04, .42, .80, 1.18, 1.56): g.box('oak', -.46, .46, y-.03, y, .02, .29); goods(g, r, -.45, .45, y, .30, .05, .24, ('red', 'navy', 'green', 'tan', 'cream', 'brick', 'dark', 'teal'), (.03, .06), .9)
@piece(mid=True)
def floor_lamp(g): g.bar('dark', 0, 0, 0, .03, .14, 8); g.bar('dark', 0, 0, .03, 1.45, .015, 5); g.bar('lamp', 0, 0, 1.45, 1.72, .17, 8)
@piece(mid=True, var=3)
def plant(g, r):
    g.bar(('brick', 'white', 'dgrey')[g.v], 0, 0, 0, .34, .17, 8); g.bar('soil', 0, 0, .34, .345, .15, 8); g.solid(-.16, .16, 0, 1., -.16, .16)
    for k in range(9): a = k*2.4; h = r.uniform(.7, 1.35); d = r.uniform(.14, .34); x, z = d*math.cos(a), d*math.sin(a); nx, nz = -math.sin(a)*.07, math.cos(a)*.07; g.quad('leaf', (nx*.3, .34, nz*.3), (-nx*.3, .34, -nz*.3), (x-nx, h, z-nz), (x+nx, h, z+nz)); g.quad('green', (-nx*.3, .34, -nz*.3), (nx*.3, .34, nz*.3), (x+nx, h, z+nz), (x-nx, h, z-nz))
def _chair(g, c, x, z, a):
    """a: 0 looks at +z, 1 +x, 2 -z, 3 -x"""
    s = G(); s.box(c, -.21, .21, .42, .46, -.20, .20); s.legs(c, -.20, .20, -.19, .19, .42, .035); s.box(c, -.21, .21, .55, .92, -.20, -.165)
    f = [lambda p: p, lambda p: (p[2], p[1], -p[0]), lambda p: (-p[0], p[1], -p[2]), lambda p: (-p[2], p[1], p[0])][a]; g.q += [(k, tuple((f(p)[0]+x, p[1], f(p)[2]+z) for p in q)) for k, q in s.q]
@piece(mid=True, var=3)
def dining(g, r):
    c = ('oak', 'pine', 'walnut')[g.v]; g.box(c, -.75, .75, .72, .76, -.42, .42, True); g.legs(c, -.70, .70, -.37, .37, .72, .06); [_chair(g, c, x, z, a) for x, z, a in ((-.36, -.62, 0), (.36, -.62, 0), (-.36, .62, 2), (.36, .62, 2))]; g.solid(-.6, .6, 0, .9, -.78, .78); g.bar('white', 0, 0, .76, .84, .13, 8); g.box('red', -.04, .04, .84, .90, -.04, .04, skip='d')
    [g.box('paper', x-.13, x+.13, .76, .765, z-.10, z+.10, skip='dlrfb') for x in (-.36, .36) for z in (-.25, .25)]
def _low(g, c, x0, x1, n):                               # kitchen cupboards with a worktop
    g.box('dark', x0, x1, 0, .08, 0, .54, skip='bdu'); g.box(c, x0, x1, .08, .88, 0, .58, skip='bd'); g.box('dgrey', x0-.01, x1+.01, .88, .92, 0, .62, skip='b'); k = (x1-x0)/n
    for i in range(n): g.box('white' if c != 'white' else 'cream', x0+i*k+.02, x0+(i+1)*k-.02, .12, .70, .58, .592, skip='bd'); g.box('white' if c != 'white' else 'cream', x0+i*k+.02, x0+(i+1)*k-.02, .73, .86, .58, .592, skip='bd'); g.box('steel', x0+(i+.5)*k-.05, x0+(i+.5)*k+.05, .78, .80, .592, .61, skip='b')
@piece(var=3)
def kitchen(g, r):
    c = r.choice(('white', 'sky', 'pine', 'olive')); _low(g, c, -1.2, 1.2, 4); g.solid(-1.2, 1.2, 0, .92, 0, .62); g.box('steel', -.42, .10, .921, .925, .12, .50, skip='dlrfb'); g.box('dgrey', -.38, .06, .925, .927, .16, .46, skip='dlrfb'); g.bar('chrome', -.16, .08, .92, 1.14, .015, 5); g.box('chrome', -.175, -.145, 1.12, 1.14, .08, .28)
    g.box(c, -1.2, 1.2, 1.42, 2.05, 0, .32, skip='b'); [g.box('white' if c != 'white' else 'cream', -1.2+i*.6+.02, -.6+i*.6-.02, 1.45, 2.02, .32, .33, skip='b') for i in range(4)]; g.box('red', .55, .82, .92, 1.12, .12, .30, skip='d'); g.box('bread', .95, 1.12, .92, 1.02, .2, .4, skip='d')
@piece()
def kitchenette(g):
    _low(g, 'white', -.7, .7, 2); g.solid(-.7, .7, 0, .92, 0, .62); g.box('steel', -.25, .25, .921, .925, .12, .50, skip='dlrfb'); g.bar('chrome', 0, .08, .92, 1.14, .015, 5); g.box('white', -.7, .7, 1.42, 2.05, 0, .32, skip='b'); [g.box('cream', a, a+.66, 1.45, 2.02, .32, .33, skip='b') for a in (-.68, .02)]
@piece()
def stove(g): g.box('white', -.38, .38, 0, .92, 0, .62, True, 'bd'); g.box('white', -.38, .38, .92, 1.12, 0, .08, skip='b'); g.box('dark', -.28, .28, .25, .62, .62, .625, skip='b'); [g.bar('dark', x, z, .92, .935, .09, 8) for x in (-.18, .18) for z in (.20, .46)]; [g.box('dark', x, x+.04, .98, 1.02, .08, .10) for x in (-.3, -.2, .16, .26)]; g.box('chrome', -.28, .28, .67, .69, .62, .65)
@piece(var=3)
def fridge(g, r): c = ('white', 'cream', 'sky')[g.v]; g.box(c, -.38, .38, 0, 1.75, 0, .68, True, 'bd'); g.box('dgrey', -.38, .38, 1.22, 1.235, .68, .682, skip='b'); g.box('chrome', .27, .30, .75, 1.15, .68, .72); g.box('chrome', .27, .30, 1.30, 1.55, .68, .72); [g.box(k, x, x+.08, y, y+.10, .68, .684, skip='b') for k, x, y in (('paper', -.2, .95), ('yellow', -.05, 1.0), ('red', -.25, 1.4))]
def _bed(g, r, w, c):
    g.box('walnut', -w/2-.03, w/2+.03, 0, 1.0, 0, .06, True); g.box('walnut', -w/2, w/2, .10, .28, .06, 2.05); g.box('sheet', -w/2+.02, w/2-.02, .28, .52, .06, 2.03); g.solid(-w/2, w/2, 0, .56, 0, 2.05); g.box(c, -w/2-.02, w/2+.02, .30, .56, .72, 2.07); n = 2 if w > 1.3 else 1; k = w/n; [g.box('pillow', -w/2+i*k+.08, -w/2+(i+1)*k-.08, .52, .64, .12, .52, skip='d') for i in range(n)]; g.box('sheet', -w/2-.02, w/2+.02, .56, .575, .72, .98, skip='d')
@piece(var=4)
def bed2(g, r): _bed(g, r, 1.55, ('navy', 'brick', 'olive', 'teal')[g.v])
@piece(var=3)
def bed1(g, r): _bed(g, r, .95, ('red', 'green', 'sky')[g.v])
@piece()
def nightstand(g): g.box('walnut', -.22, .22, 0, .50, 0, .38, True, 'bd'); g.box('oak', -.18, .18, .28, .45, .38, .39, skip='b'); g.bar('dark', 0, .19, .50, .66, .03, 5); g.bar('lamp', 0, .19, .66, .82, .10, 8)
@piece(var=3)
def wardrobe(g, r): c = ('oak', 'walnut', 'white')[g.v]; g.box(c, -.75, .75, 0, 2.05, 0, .58, True, 'bd'); [g.box('oak' if c != 'oak' else 'pine', x, x+.70, .10, 1.98, .58, .595, skip='b') for x in (-.72, .02)]; [g.box('steel', x, x+.02, .95, 1.15, .595, .62) for x in (-.08, .06)]
@piece()
def dresser(g): g.box('oak', -.60, .60, .06, .85, 0, .48, True, 'bd'); [g.box('pine', x, x+.54, y, y+.21, .48, .49, skip='b') for x in (-.57, .03) for y in (.10, .35, .60)]; [g.box('dark', x, x+.08, y, y+.02, .49, .51) for x in (-.34, .26) for y in (.20, .45, .70)]; g.box('mirror', -.35, .35, .95, 1.65, .01, .03, skip='b'); g.box('gold', -.38, .38, .92, 1.68, 0, .01, skip='b')
@piece(var=2)
def desk(g, r): c = ('oak', 'pine')[g.v]; g.box(c, -.65, .65, .70, .74, 0, .60, True); g.box(c, -.63, -.25, .05, .70, .05, .55, skip='u'); g.box(c, .58, .63, 0, .70, .05, .55, skip='u'); g.box('dark', -.5, -.2, .74, .90, .15, .40); _chair(g, 'dark', .15, .85, 2); g.solid(-.1, .4, 0, .9, .62, 1.05); g.box('paper', .1, .32, .74, .75, .2, .48, skip='d'); g.bar('green', .48, .15, .74, 1.02, .03, 5); g.bar('lamp', .48, .15, 1.02, 1.12, .09, 7)
@piece()
def closet(g):
    """the storage closet every home has"""
    g.box('white', -.62, .62, 0, 2.18, 0, .56, True, 'b'); g.box('cream', -.66, .66, 2.18, 2.24, 0, .60, skip='b')
    for x in (-.58, .01):
        g.box('cream', x, x+.57, .06, 2.12, .56, .58, skip='b')
        for i in range(17): g.box('white', x+.07, x+.50, .16+i*.112, .16+i*.112+.07, .58, .592, skip='bd')
    [g.box('chrome', x, x+.02, .95, 1.13, .58, .62) for x in (-.05, .04)]
@piece(mid=True)
def chair(g): _chair(g, 'oak', 0, 0, 0); g.solid(-.2, .2, 0, .5, -.2, .2)
@piece()
def toilet(g): g.box('white', -.22, .22, .38, .80, 0, .20, True); g.box('white', -.13, .13, 0, .36, .15, .55, True); g.box('white', -.20, .20, .36, .42, .18, .68); g.box('cream', -.17, .17, .42, .44, .20, .66, skip='d')
@piece()
def basin(g): g.box('white', -.30, .30, .70, .86, 0, .45, True); g.box('grey', -.22, .22, .861, .863, .10, .38, skip='dlrfb'); g.box('white', -.09, .09, 0, .70, .06, .26, skip='u'); g.box('chrome', -.02, .02, .86, .98, .04, .14); g.box('mirror', -.30, .30, 1.15, 1.80, .005, .02, skip='b'); g.box('white', -.33, .33, 1.12, 1.83, 0, .005, skip='b')
@piece()
def tub(g): [g.box('white', *b) for b in ((-.80, .80, 0, .52, 0, .08), (-.80, .80, 0, .52, .66, .74), (-.80, -.70, 0, .52, .08, .66), (.70, .80, 0, .52, .08, .66), (-.70, .70, 0, .14, .08, .66))]; g.solid(-.8, .8, 0, .52, 0, .74); g.box('chrome', -.74, -.66, .52, .62, .32, .42); g.quad('sky', (.80, .30, .75), (.25, .30, .75), (.25, 2.0, .75), (.80, 2.0, .75)); g.quad('sky', (.25, .30, .75), (.80, .30, .75), (.80, 2.0, .75), (.25, 2.0, .75)); g.box('chrome', -.80, .80, 2.0, 2.02, .74, .76)
@piece()
def washer(g): g.box('white', -.34, .34, 0, .92, 0, .62, True, 'bd'); g.box('white', -.34, .34, .92, 1.05, 0, .12, skip='b'); g.box('grey', -.24, .24, .921, .925, .16, .56, skip='dlrfb'); [g.box('dark', x, x+.05, .96, 1.01, .12, .14) for x in (-.2, 0, .2)]
RISE, RUN, STEPS = 2.9/14, .24, 13                       # a flight: 13 steps, the floor above is the 14th. y is stretched to the storey by nobody: storeys are 2.9
def _flight(g, w, closed):
    """its top at z = 0, the first step at z = STEPS*RUN"""
    L = STEPS*RUN; h = w/2-.01                             # a hair off the wall
    for i in range(1, STEPS+1):
        y, z1 = i*RISE, L-(i-1)*RUN; z0 = z1-RUN; g.box('oak', -h+.03, h-.03, y-.035, y, z0, z1+.02, skip='b' if closed else ''); g.box('cream', -h+.03, h-.03, y-RISE, y-.035, z1-.02, z1, skip='udlr' if closed else 'udlr'); g.solid(-h, h, 0 if closed else max(0, y-.20), y, z0, z1)
        for x, s_ in ((-h, 1), (h, -1)):                  # the cheeks, down to the floor or a board along the steps
            lo = 0 if closed else y-RISE-.12; g.box('white', *sorted((x, x+s_*.03)), max(0, lo), y+.05, z0, z1, skip='bd' if closed else 'b')
    for x in (-h+.015, h-.015):
        for i in (1, 4, 7, 10, 13): z = L-(i-.5)*RUN; g.box('white', x-.02, x+.02, i*RISE, i*RISE+.88, z-.02, z+.02, skip='d')
        a, b = (L-.5*RUN, RISE+.86), (.5*RUN, STEPS*RISE+.86); t = .05; p = lambda q, dx, dy: (x+dx, q[1]+dy, q[0])
        for q in (((-.03, t), (.03, t)), ((.03, 0), (-.03, 0)), ((.03, t), (.03, 0)), ((-.03, 0), (-.03, t))): (d0, e0), (d1, e1) = q; g.quad('walnut', p(a, d0, e0), p(a, d1, e1), p(b, d1, e1), p(b, d0, e0))
@piece(mid=True)
def flight(g):
    _flight(g, .95, True); L = STEPS*RUN
    for s_ in (-1, 1): x = s_*.465; q = sorted((x, x+s_*.008)); g.box('oak', *q, .02, 1.52, .16, .90, skip='b'); k = sorted((x, x+s_*.045)); g.box('chrome', *k, .82, .92, .78, .81)       # the closet under it
@piece(mid=True)
def flight_up(g): _flight(g, .95, False)
@piece(mid=True)
def railing(g):
    """along the hole of the stairs; 2.6 m along z"""
    g.box('walnut', -.03, .03, .88, .94, -1.3, 1.3); [g.box('white', -.018, .018, 0, .88, z-.018, z+.018, skip='ud') for z in [-1.28+i*.2133 for i in range(13)]]; g.solid(-.05, .05, 0, 1.0, -1.3, 1.3)
@piece()
def fireplace(g): g.box('brick', -.85, -.45, 0, 1.15, 0, .42, True, 'bd'); g.box('brick', .45, .85, 0, 1.15, 0, .42, True, 'bd'); g.box('brick', -.45, .45, .75, 1.15, 0, .42, True, 'b'); g.box('black', -.45, .45, 0, .75, 0, .05, skip='bdulr'); g.box('walnut', -.95, .95, 1.15, 1.23, 0, .50, True); g.box('brick', -.55, .55, 1.23, 2.6, 0, .28, skip='bdu'); g.log('walnut', -.30, .28, .10, .22, .07, 6); g.log('oak', -.24, .30, .21, .24, .06, 6); g.box('orange', -.12, .10, .24, .40, .16, .18); g.box('gold', -.7, -.6, 1.23, 1.45, .18, .28); g.box('blue', .55, .67, 1.23, 1.38, .16, .28)
@piece(var=5)
def picture(g, r):
    """mountains, the sea at night, blocks of color, flowers, a red truck"""
    w, h = ((.9, .55), (.9, .55), (.5, .65), (.5, .65), (.7, .5))[g.v]; y = 1.39; g.box(('walnut', 'dark', 'dark', 'gold', 'walnut')[g.v], -w/2-.04, w/2+.04, y-.04, y+.04+h, 0, .025, skip='b'); k = [.026]
    def poly(c, *p): k[0] += .0008; P = [(-w/2+u*w, y+v*h, k[0]) for u, v in p]; g.quad(c, *P)
    full = ((0, 0), (1, 0), (1, 1), (0, 1))
    if g.v == 0: poly('sky', *full); poly('yellow', (.72, .74), (.80, .68), (.88, .74), (.80, .88)); poly('blue', (0, .25), (.55, .25), (.30, .85), (.22, .70)); poly('navy', (.35, .22), (1, .22), (.78, .62), (.66, .78)); poly('white', (.24, .70), (.35, .70), (.30, .85), (.29, .85)); poly('dgreen', (0, 0), (1, 0), (1, .30), (0, .26))
    elif g.v == 1: poly('navy', *full); poly('paper', (.60, .66), (.68, .58), (.76, .66), (.68, .82)); poly('blue', (0, 0), (1, 0), (1, .42), (0, .42)); [poly('sky', (.68-q, y_), (.68+q, y_), (.68+q*.8, y_+.03), (.68-q*.8, y_+.03)) for q, y_ in ((.05, .34), (.08, .24), (.12, .13))]; poly('dark', (.12, .38), (.38, .38), (.42, .46), (.08, .46)); poly('white', (.25, .48), (.40, .48), (.25, .84), (.25, .84))
    elif g.v == 2: poly('cream', *full); poly('orange', (.08, .55), (.60, .55), (.60, .93), (.08, .93)); poly('teal', (.40, .10), (.92, .10), (.92, .62), (.40, .62)); poly('dark', (.08, .08), (.30, .08), (.30, .44), (.08, .44)); poly('yellow', (.66, .70), (.92, .70), (.92, .93), (.66, .93))
    elif g.v == 3:
        poly('beige', *full); poly('walnut', (0, 0), (1, 0), (1, .22), (0, .22)); poly('teal', (.40, .14), (.60, .14), (.66, .42), (.34, .42))
        for u, v, c in ((.30, .70, 'red'), (.52, .82, 'pink'), (.72, .68, 'yellow')): poly('dgreen', (.49, .40), (.52, .40), (u+.015, v), (u-.015, v)); poly(c, (u-.10, v), (u, v-.075), (u+.10, v), (u, v+.075)); poly('cream', (u-.035, v), (u, v-.027), (u+.035, v), (u, v+.027))
    else:
        poly('sky', *full); poly('tan', (0, 0), (1, 0), (1, .34), (0, .34)); poly('red', (.12, .30), (.88, .30), (.88, .52), (.12, .52)); poly('red', (.42, .52), (.66, .52), (.62, .76), (.44, .76)); poly('sheet', (.46, .54), (.62, .54), (.60, .71), (.47, .71))
        for u in (.27, .74): poly('dark', *[(u+.085*math.cos(a), .28+.12*math.sin(a)) for a in (-2.6, -.54, .54, 2.6)]); poly('dark', *[(u+.07*math.cos(a), .28+.10*math.sin(a)) for a in (-1.9, -1.2, 1.2, 1.9)]); poly('steel', *[(u+.035*math.cos(a), .28+.05*math.sin(a)) for a in (-2.4, -.7, .7, 2.4)])
@piece()
def stairs(g):                                           # up to a door that is shut
    n = 11
    for i in range(n): g.box('oak', -.50, .50, i*.235, (i+1)*.235, 3.0-(i+1)*.27, 3.0-i*.27, skip='bd')
    g.solid(-.5, .5, 0, 2.6, 0, 2.2); g.solid(-.5, .5, 0, .8, 2.2, 3.); [g.box('white', x, x+.05, 0, .95, 2.93, 2.98) for x in (-.5,)]
@piece()
def coats(g): g.box('oak', -.55, .55, 1.62, 1.74, 0, .03, skip='b'); [g.box('dark', x-.01, x+.01, 1.60, 1.63, .03, .10) for x in (-.4, -.13, .13, .4)]; g.box('navy', -.55, -.27, .85, 1.62, .03, .16); g.box('brick', -.02, .27, .95, 1.62, .03, .15); g.box('oak', -.5, .5, .42, .46, 0, .32, True); g.legs('oak', -.48, .48, .02, .30, .42); [g.box('dark', x, x+.10, 0, .09, .05, .30) for x in (-.4, -.28, .1, .22)]
@piece(mid=True, var=3)
def boxes(g, r):
    for x, z, n in ((-.3, -.2, 2), (.25, -.25, 3), (0, .3, 1)):
        for k in range(n): a = r.uniform(.20, .27); g.box('tan', x-a, x+a, k*.40, k*.40+.39, z-a, z+a, skip='d'); g.box('bread', x-.03, x+.03, k*.40+.39, k*.40+.392, z-a, z+a, skip='dlrfb')
    g.solid(-.55, .55, 0, .8, -.5, .55)
# ---------------------------------------------------------------- in a store
@piece()
def till(g): g.box('oak', -.95, .95, 0, .96, -.30, .30, True, 'd'); g.box('dgrey', -1.0, 1.0, .96, 1.0, -.35, .35); g.box('dark', -.75, -.38, 1.0, 1.18, -.18, .18); g.box('mirror', -.72, -.41, 1.18, 1.36, -.02, .02); g.box('white', .1, .4, 1.0, 1.02, -.1, .12, skip='d'); g.box('red', .6, .72, 1.0, 1.14, -.05, .07); g.box('yellow', .75, .84, 1.0, 1.10, -.05, .07)
KIT['till']['mid'] = True
def _gondola(g, r, cols, w=(.10, .26), both=True):
    g.box('steel', -1.25, 1.25, 0, 1.45, -.03, .03); g.box('dgrey', -1.25, 1.25, 0, .14, -.42 if both else 0, .42); g.solid(-1.25, 1.25, 0, 1.45, -.42 if both else 0, .42)
    for y in (.14, .56, .98):
        if y > .2: g.box('steel', -1.25, 1.25, y-.03, y, -.40 if both else 0, .40)
        for s in ((-1, 1) if both else (1,)): goods(g, r, -1.22, 1.22, y, .36, *sorted((s*.08, s*.37)), cols, w, .93, 'bd' if s > 0 else 'fd')
@piece(mid=True, var=6)
def gondola(g, r): _gondola(g, r, STUFF)
@piece(var=4)
def wallshelf(g, r):
    g.box('steel', -1.2, 1.2, 0, 2.05, 0, .03, skip='bd'); g.solid(-1.2, 1.2, 0, 2.05, 0, .45); g.box('dgrey', -1.2, 1.2, 0, .12, .03, .45)
    for y in (.12, .55, .98, 1.41): g.box('steel', -1.2, 1.2, y-.03, y, .03, .42); goods(g, r, -1.17, 1.17, y, .37, .08, .38)
@piece(var=2)
def bookwall(g, r):
    g.box('walnut', -1.2, 1.2, 0, 2.2, 0, .03, skip='bd'); g.solid(-1.2, 1.2, 0, 2.2, 0, .34); [g.box('walnut', x-.02, x+.02, 0, 2.2, .03, .34) for x in (-1.18, 0, 1.18)]
    for y in (.08, .50, .92, 1.34, 1.76): g.box('walnut', -1.2, 1.2, y-.03, y, .03, .33); goods(g, r, -1.15, -.03, y, .32, .08, .28, ('red', 'navy', 'green', 'tan', 'cream', 'brick', 'dark', 'teal', 'gold'), (.035, .07)); goods(g, r, .03, 1.15, y, .32, .08, .28, ('red', 'navy', 'green', 'tan', 'cream', 'brick', 'dark', 'teal', 'gold'), (.035, .07))
@piece(mid=True, var=2)
def bookcase(g, r): _gondola(g, r, ('red', 'navy', 'green', 'tan', 'cream', 'brick', 'dark', 'teal', 'gold'), (.035, .08))
@piece(mid=True, var=3)
def rail(g, r): [g.bar('chrome', x, 0, 0, 1.45, .02, 5) for x in (-.85, .85)]; [g.box('chrome', x-.03, x+.03, .0, .04, -.28, .28) for x in (-.85, .85)]; g.box('chrome', -.85, .85, 1.43, 1.46, -.015, .015); g.solid(-.88, .88, 0, 1.45, -.25, .25); [g.box(r.choice(STUFF), -.78+k*.105, -.72+k*.105, .55+.12*r.random(), 1.38, -.21, .21) for k in range(15)]
@piece(var=2)
def shoewall(g, r):
    g.box('beige', -1.2, 1.2, 0, 2.1, 0, .03, skip='bd'); g.solid(-1.2, 1.2, 0, 2.1, 0, .35)
    for y in (.3, .7, 1.1, 1.5, 1.9):
        g.box('oak', -1.2, 1.2, y-.03, y, .03, .33)
        for k in range(8): c = r.choice(('dark', 'walnut', 'red', 'white', 'tan', 'navy')); x = -1.08+k*.30; [g.box(c, x+d, x+d+.08, y, y+.07, .06, .30, skip='d') for d in (0, .10)]; g.box(c, x, x+.18, y+.07, y+.12, .06, .15, skip='d')
@piece(mid=True)
def tryon(g): g.box('brick', -.75, .75, .38, .46, -.22, .22, True); g.legs('dark', -.72, .72, -.2, .2, .38)
@piece(mid=True, var=4)
def showcase(g, r):
    g.box('walnut', -.9, .9, 0, .55, -.3, .3, True, 'd'); g.box('sheet', -.87, .87, .55, .57, -.28, .28, skip='d'); [g.box('chrome', x-.012, x+.012, .55, 1.0, z-.012, z+.012, skip='ud') for x in (-.89, .89) for z in (-.29, .29)]; g.box('chrome', -.9, .9, .99, 1.0, -.3, -.28); g.box('chrome', -.9, .9, .99, 1.0, .28, .3); g.solid(-.9, .9, .55, 1.0, -.3, .3)
    for k in range(9): c = r.choice(('gold', 'chrome', 'dark', 'gold', 'red', 'copper')); x = -.78+k*.19; a = r.uniform(.03, .06); g.box(c, x-a, x+a, .57, .57+r.uniform(.04, .16), -.1, .1, skip='d')
@piece()
def cooler(g):
    r = random.Random(3); g.box('white', -1.1, 1.1, 0, 2.15, 0, .72, True, 'bd')
    for i in range(3):
        x = -1.06+i*.71; g.box('dark', x, x+.68, .18, 2.0, .72, .722, skip='b'); g.box('chrome', x+.63, x+.65, .8, 1.3, .73, .76)
        for y in (.24, .60, .96, 1.32, 1.68): goods(g, r, x+.02, x+.60, y, .27, .722, .74, STUFF, (.05, .10))
@piece(mid=True, var=2)
def bakecase(g, r):
    g.box('pine', -1.0, 1.0, 0, .75, -.35, .35, True, 'd'); g.box('white', -1.0, 1.0, .75, .78, -.35, .35); g.box('chrome', -1.0, 1.0, 1.20, 1.24, -.35, .15); [g.box('chrome', x-.015, x+.015, .78, 1.2, -.35, -.32) for x in (-.98, 0, .98)]; g.solid(-1., 1., .75, 1.24, -.35, .35); g.box('chrome', -.97, .97, .98, .99, -.32, .12)
    for y, z0, z1 in ((.78, -.25, .28), (.99, -.27, .08)):
        for k in range(11): x = -.88+k*.176; c = r.choice(('bread', 'bread', 'tan', 'pink', 'walnut', 'cream')); g.box(c, x-.06, x+.06, y, y+.07, z0, z0+.12, skip='d'); g.box(c, x-.06, x+.06, y, y+.07, z1-.12, z1, skip='d')
@piece(mid=True, var=3)
def flowers(g, r):
    for x in (-.5, -.17, .17, .5):
        for z in (-.18, .18):
            g.bar(r.choice(('steel', 'dgreen')), x, z, 0, .32, .12, 7); c = r.choice(('red', 'pink', 'yellow', 'purple', 'white', 'orange'))
            for k in range(6): a = k*1.05; dx, dz = .10*math.cos(a), .10*math.sin(a); h = r.uniform(.5, .72); g.box('green', x+dx*.7-.01, x+dx*.7+.01, .32, h, z+dz*.7-.01, z+dz*.7+.01, skip='ud'); g.box(c, x+dx-.04, x+dx+.04, h, h+.07, z+dz-.04, z+dz+.04)
    g.solid(-.62, .62, 0, .6, -.3, .3)
@piece(mid=True, var=2)
def records(g, r): g.box('oak', -.9, .9, .35, .80, -.38, .38, True); g.legs('dark', -.88, .88, -.36, .36, .35); [g.box(r.choice(STUFF), -.86+i*.35, -.55+i*.35, .72, 1.02, z+k*.035, z+k*.035+.008, skip='d') for i in range(5) for z in (-.33, .04) for k in range(8)]
@piece(var=2)
def tvwall(g, r):
    g.solid(-1.2, 1.2, 0, 1.9, 0, .5)
    for y in (.05, .68, 1.31): g.box('steel', -1.2, 1.2, y-.03, y, 0, .5); [(g.box(r.choice(('walnut', 'dark', 'oak')), x, x+.66, y, y+.52, .02, .44), g.box('screen' if r.random() < .6 else 'dgrey', x+.05, x+.48, y+.06, y+.46, .44, .445, skip='b')) for x in (-1.15, -.37, .41)]
    [g.box('steel', x-.02, x+.02, 0, 1.9, 0, .04) for x in (-1.18, 1.18)]
@piece()
def washers(g):
    for k in range(4): x = -1.35+k*.70; g.box('white', x, x+.67, 0, .95, 0, .66, skip='bd'); g.bar('chrome', x+.335, .72, .30, .72, .01, 4) if False else None; g.box('chrome', x+.13, x+.54, .28, .70, .66, .675, skip='b'); g.box('dark', x+.18, x+.49, .33, .65, .675, .68, skip='b'); g.box('white', x, x+.67, 1.0, 1.95, 0, .62, skip='b'); g.box('chrome', x+.10, x+.57, 1.15, 1.70, .62, .635, skip='b'); g.box('dark', x+.16, x+.51, 1.22, 1.63, .635, .64, skip='b')
    g.solid(-1.35, 1.45, 0, 1.95, 0, .66)
@piece(mid=True)
def folding(g): g.box('white', -.9, .9, .82, .87, -.4, .4, True); g.legs('steel', -.87, .87, -.37, .37, .82); [g.box(c, x, x+.3, .87, .87+h, -.15, .2, skip='d') for c, x, h in (('sky', -.7, .18), ('white', -.3, .10), ('rose', .35, .22))]
@piece()
def barber(g): g.box('mirror', -.55, .55, 1.0, 1.9, .01, .03, skip='b'); g.box('oak', -.62, .62, .80, .86, 0, .32, True); [g.box(c, x, x+.06, .86, 1.02, .08, .14) for c, x in (('blue', -.4), ('red', -.3), ('white', -.2), ('green', .3))]; g.bar('chrome', 0, 1.2, 0, .08, .28, 10); g.bar('chrome', 0, 1.2, .08, .45, .07, 6); g.box('red', -.28, .28, .45, .57, .95, 1.45); g.box('red', -.28, .28, .57, 1.15, 1.40, 1.52); [g.box('chrome', x, x+.06, .57, .75, 1.0, 1.42) for x in (-.33, .27)]; g.solid(-.33, .33, 0, 1.1, .95, 1.52)
@piece()
def oven(g): g.box('steel', -.95, .95, .05, 1.55, 0, .85, True, 'bd'); [g.box('dark', -.80, .80, y, y+.28, .85, .855, skip='b') for y in (.50, .98)]; [g.box('chrome', -.80, .80, y, y+.03, .87, .90) for y in (.82, 1.30)]; g.box('dgrey', -.35, .35, 1.55, 2.8, .2, .6, skip='u')
@piece()
def bar(g): g.box('walnut', -1.6, 1.6, 0, 1.05, -.25, .25, True, 'd'); g.box('oak', -1.68, 1.68, 1.05, 1.11, -.36, .34); g.box('gold', -1.55, 1.55, .20, .23, .32, .35); [g.bar('gold', x, 0, 1.11, 1.38, .025, 5) for x in (-.6, -.45, -.3)]; g.box('gold', -.66, -.24, 1.36, 1.40, -.03, .03); [g.box('glass', x, x+.07, 1.11, 1.25, .05, .12) for x in (.2, .7, 1.2)]
KIT['bar']['mid'] = True
@piece(var=2)
def bottles(g, r):
    g.box('walnut', -1.4, 1.4, 0, .90, 0, .45, True, 'bd'); g.box('mirror', -1.3, 1.3, 1.0, 2.0, .01, .02, skip='b'); g.box('oak', -1.4, 1.4, .90, .94, 0, .48)
    for y in (.94, 1.32, 1.70): (g.box('oak', -1.3, 1.3, y-.03, y, .02, .24) if y > 1 else None); [g.box(r.choice(('green', 'copper', 'gold', 'dgreen', 'red', 'glass', 'walnut')), x, x+.06, y, y+r.uniform(.2, .3), .08, .15, skip='d') for x in [-1.25+k*.115 for k in range(22)]]
@piece(mid=True)
def stool(g): g.bar('chrome', 0, 0, 0, .03, .16, 8); g.bar('chrome', 0, 0, .03, .68, .025, 5); g.bar('red', 0, 0, .68, .76, .17, 10); g.solid(-.14, .14, 0, .76, -.14, .14)
@piece(mid=True, var=2)
def cafe_table(g, r): c = r.choice(('oak', 'white', 'walnut')); g.bar(c, 0, 0, .70, .74, .38, 10); g.bar('dark', 0, 0, 0, .70, .035, 6); g.bar('dark', 0, 0, 0, .03, .22, 8); [_chair(g, 'walnut', x, 0, a) for x, a in ((-.62, 1), (.62, 3))]; g.solid(-.8, .8, 0, .9, -.3, .3); g.box('red', -.03, .03, .74, .86, .12, .18, skip='d'); g.box('white', .08, .14, .74, .84, .12, .18, skip='d')
@piece()
def booth(g):                                            # against a wall with its short end
    for z0, k in ((0, 0), (1.45, 1)): pass
    for x0, b in ((-1.0, -1.0), (.52, .88)): g.box('red', x0, x0+.48, 0, .46, 0, 1.45, True, 'd'); g.box('red', b, b+.12, .46, 1.12, 0, 1.45, True, 'd')
    g.box('sheet', -.36, .36, .74, .78, .02, 1.35, True); g.box('chrome', -.05, .05, 0, .74, .6, .7, skip='u'); g.box('red', -.05, .02, .78, .92, .08, .15, skip='d'); g.box('yellow', .05, .11, .78, .90, .08, .15, skip='d')
@piece()
def menu(g): g.box('oak', -1.0, 1.0, 1.55, 2.45, 0, .03, skip='b'); g.box('chalk', -.95, .95, 1.60, 2.40, .03, .035, skip='b'); [g.box('white', x, x+w, y, y+.035, .035, .037, skip='b') for x, w, y in ((-.8, .55, 2.22), (-.8, .45, 2.10), (-.8, .5, 1.98), (-.8, .38, 1.86), (.1, .5, 2.22), (.1, .6, 2.10), (.1, .42, 1.98), (.1, .55, 1.86))]; g.box('yellow', -.35, .35, 2.31, 2.36, .035, .037, skip='b')
@piece()
def jukebox(g): g.box('walnut', -.42, .42, 0, 1.10, 0, .55, True, 'bd'); g.box('orange', -.38, .38, 1.10, 1.42, 0, .50, skip='b'); g.box('lamp', -.40, -.34, .2, 1.35, .55, .57); g.box('lamp', .34, .40, .2, 1.35, .55, .57); g.box('screen', -.28, .28, .80, 1.05, .55, .56, skip='b'); g.box('dark', -.28, .28, .2, .65, .55, .56, skip='b')
@piece()
def dartboard(g):
    g.box('walnut', -.40, .40, 1.30, 2.16, 0, .03, skip='b'); g.box('black', -.36, .36, 1.34, 2.12, .03, .035, skip='b')
    P = lambda a, r: (r*math.cos(a), 1.73+r*math.sin(a), .045); w = math.pi/10
    for k in range(20):
        a, b = (k-.5)*w, (k+.5)*w; d = k % 2
        for r0, r1, c in ((.02, .13, ('bread', 'black')), (.13, .145, ('green', 'red')), (.145, .215, ('bread', 'black')), (.215, .23, ('green', 'red'))): g.quad(c[d], P(a, r0), P(a, r1), P(b, r1), P(b, r0))
    g.box('red', -.018, .018, 1.712, 1.748, .045, .05, skip='b'); [g.box(c, x, x+.012, 1.78, 1.92, .05, .062, skip='b') for c, x in (('yellow', .05), ('yellow', .075), ('sky', -.09))]
@piece(mid=True)
def pool(g): g.box('walnut', -1.25, 1.25, .55, .80, -.70, .70, True); g.legs('walnut', -1.15, 1.15, -.60, .60, .55, .14); g.box('green', -1.12, 1.12, .80, .805, -.57, .57, skip='dlrfb'); [g.box('oak', *b, .80, .86, *z) for b, z in (((-1.25, 1.25), (-.70, -.57)), ((-1.25, 1.25), (.57, .70)), ((-1.25, -1.12), (-.57, .57)), ((1.12, 1.25), (-.57, .57)))]; [g.box(c, x, x+.05, .805, .855, z, z+.05, skip='d') for c, x, z in (('white', -.6, 0), ('red', .3, .1), ('yellow', .42, -.1), ('blue', .5, .05), ('black', .7, 0), ('orange', .1, -.3), ('green', -.2, .32))]
@piece(var=2)
def guitars(g, r):
    g.box('pine', -1.2, 1.2, .9, 2.3, 0, .02, skip='b')
    for k in range(5): x = -.95+k*.475; c = r.choice(('red', 'copper', 'walnut', 'black', 'yellow', 'sky')); g.box(c, x-.15, x+.15, 1.0, 1.42, .04, .09); g.box('walnut', x-.025, x+.025, 1.42, 2.0, .05, .07); g.box('black', x-.04, x+.04, 2.0, 2.14, .05, .07)
@piece()
def piano(g): g.box('walnut', -.75, .75, 0, 1.18, 0, .38, True, 'bd'); g.box('walnut', -.75, .75, .62, .74, .38, .68, True); g.box('white', -.68, .68, .74, .755, .48, .66, skip='d'); [g.box('black', -.66+k*.075, -.63+k*.075, .755, .775, .48, .58, skip='d') for k in range(18) if k % 7 not in (2, 6)]; g.box('walnut', -.4, .4, .42, .48, .90, 1.22, True); g.legs('walnut', -.38, .38, .92, 1.2, .42); [g.box('walnut', x, x+.07, 0, .62, .60, .67, skip='u') for x in (-.74, .67)]
@piece(var=2)
def sports(g, r):
    g.box('steel', -1.2, 1.2, 0, 2.0, 0, .03, skip='bd'); g.solid(-1.2, 1.2, 0, 2., 0, .4)
    for y in (.25, .75): g.box('steel', -1.2, 1.2, y-.03, y, .03, .40); [g.bar(r.choice(('orange', 'white', 'brick', 'yellow', 'red')), -1.02+k*.29, .21, y+.01, y+.23, .115, 8) for k in range(8)]
    [g.box(r.choice(('pine', 'oak', 'red', 'dark')), x-.03, x+.03, 1.0, 1.9, .05, .10) for x in [-1.1+k*.16 for k in range(8)]]; [g.box(r.choice(('red', 'blue', 'green')), x-.14, x+.14, 1.35, 1.85, .04, .10) for x in (.45, .85)]
@piece()
def eyechart(g): g.box('white', -.28, .28, 1.2, 2.05, 0, .02, skip='b'); [g.box('black', -w/2+k*w/n, -w/2+(k+.62)*w/n, y, y+h, .02, .022, skip='b') for y, h, w, n in ((1.85, .13, .14, 1), (1.70, .09, .28, 2), (1.58, .07, .34, 3), (1.47, .05, .36, 5), (1.38, .035, .36, 7), (1.30, .025, .36, 9)) for k in range(n)]
@piece(var=2)
def glasses(g, r): g.box('white', -1.1, 1.1, .7, 2.0, 0, .03, skip='b'); [g.box('sheet', -1.05, 1.05, y-.02, y, .03, .16) for y in (.85, 1.1, 1.35, 1.6, 1.85)]; [g.box(r.choice(('dark', 'gold', 'walnut', 'red', 'chrome')), x, x+.12, y, y+.05, .08, .10, skip='d') for y in (.85, 1.1, 1.35, 1.6, 1.85) for x in [-.98+k*.2 for k in range(10)]]
@piece(mid=True)
def sewing(g): g.box('oak', -.55, .55, .70, .74, -.28, .28, True); g.legs('dark', -.52, .52, -.25, .25, .70); g.box('black', -.25, .15, .74, .80, -.09, .09); g.box('black', .07, .15, .80, 1.02, -.06, .06); g.box('black', -.22, .15, .96, 1.05, -.05, .05); g.box('rose', -.5, -.2, .741, .75, -.2, .25, skip='d'); _chair(g, 'oak', 0, .55, 2)
@piece(mid=True, var=4)
def mannequin(g, r): c = r.choice(('navy', 'dgrey', 'rose', 'olive', 'white', 'red')); g.bar('chrome', 0, 0, 0, .03, .16, 8); g.bar('chrome', 0, 0, .03, .80, .02, 5); g.box(c, -.20, .20, .80, 1.42, -.10, .10); g.box(c, -.27, -.20, .95, 1.40, -.07, .07); g.box(c, .20, .27, .95, 1.40, -.07, .07); g.box('beige', -.05, .05, 1.42, 1.52, -.05, .05); g.box('beige', -.09, .09, 1.52, 1.76, -.10, .10); g.solid(-.2, .2, 0, 1.7, -.15, .15)
@piece(mid=True)
def meatcase(g):
    r = random.Random(8); g.box('white', -1.2, 1.2, 0, .78, -.40, .40, True, 'd'); g.box('sheet', -1.15, 1.15, .78, .80, -.36, .36); g.box('chrome', -1.2, 1.2, 1.18, 1.22, -.40, .05); [g.box('chrome', x-.015, x+.015, .78, 1.18, -.40, -.37) for x in (-1.18, 1.18)]; g.solid(-1.2, 1.2, .78, 1.22, -.40, .40)
    for k in range(10): x = -1.05+k*.23; [g.box(r.choice(('meat', 'rose', 'brick', 'pink')), x-.08, x+.08, .80, .80+r.uniform(.04, .09), z, z+.20, skip='d') for z in (-.28, .02)]
@piece()
def hooks(g): g.box('steel', -1.2, 1.2, 2.1, 2.14, .25, .29); [(g.box('meat', x-.10, x+.10, 1.1, 1.9, .18, .36), g.box('white', x-.11, x-.06, 1.15, 1.85, .19, .35), g.box('steel', x-.01, x+.01, 1.9, 2.1, .26, .28)) for x in (-.9, -.3, .3, .9)]
@piece(var=2)
def pills(g, r):
    g.box('white', -1.2, 1.2, 0, 2.1, 0, .03, skip='bd'); g.solid(-1.2, 1.2, 0, 2.1, 0, .35)
    for y in (.10, .45, .80, 1.15, 1.50, 1.85): g.box('white', -1.2, 1.2, y-.03, y, .03, .33); goods(g, r, -1.17, 1.17, y, .2, .10, .28, ('white', 'orange', 'white', 'sky', 'green', 'white', 'red'), (.05, .11))
# ---------------------------------------------------------------- offices, halls, public places
@piece(mid=True)
def reception(g): g.box('walnut', -1.3, 1.3, 0, 1.08, .10, .30, True, 'd'); g.box('dgrey', -1.35, 1.35, 1.08, 1.12, .02, .36); g.box('oak', -1.3, 1.3, .70, .74, -.45, .10, True); g.box('dark', -.6, -.2, .74, 1.02, -.15, -.05); g.box('paper', .3, .55, .74, .76, -.3, -.1, skip='d'); g.box('gold', -.4, .4, .5, .7, .30, .305, skip='b')
@piece()
def elevator(g): g.box('steel', -.75, .75, 0, 2.35, 0, .04, skip='bd'); [g.box('chrome', x, x+.52, .02, 2.12, .04, .05, skip='b') for x in (-.53, .01)]; g.box('dark', -.004, .004, .02, 2.12, .05, .052, skip='b'); g.box('dark', -.18, .18, 2.17, 2.30, .04, .05, skip='b'); g.box('lamp', -.04, .04, 2.20, 2.27, .05, .055, skip='b'); g.box('gold', .60, .68, 1.0, 1.18, .04, .05, skip='b')
FONT3 = dict(L='100100100100111', E='111100110100111', A='010101111101101', S='011100010001110', I='111010010010111', N='110101101101101', G='011100101101011', O='010101101101010', F='111100110100100', C='011100100100011')
def letters(g, c, text, x, y, u, z):
    """square letters on a wall; who looks at it has +x on his right"""
    for ch in text:
        if ch in FONT3:
            for row in range(5):
                bits = FONT3[ch][row*3:row*3+3]; k = 0
                while k < 3:
                    n = k
                    while n < 3 and bits[n] == '1': n += 1
                    if n > k: g.box(c, x+k*u, x+n*u, y+(4-row)*u, y+(5-row)*u, z, z+.004, skip='bdulr')
                    k = max(n, k+1)
        x += 4*u if ch != ' ' else 2.5*u
@piece()
def leasesign(g): g.box('dgreen', -1.15, 1.15, 2.12, 2.48, 0, .04, skip='b'); g.box('gold', -1.11, 1.11, 2.16, 2.165, .04, .043, skip='b'); g.box('gold', -1.11, 1.11, 2.435, 2.44, .04, .043, skip='b'); letters(g, 'cream', 'LEASING OFFICE', -1.0125, 2.215, .0375, .041)
@piece()
def planboard(g):                                        # the floors on paper, green dots where somebody moved out
    r = random.Random(11); g.box('walnut', -1.05, 1.05, .95, 2.05, 0, .03, skip='b'); g.box('paper', -1.0, 1.0, 1.0, 2.0, .03, .033, skip='b')
    for x0 in (-.92, .06):
        g.box('navy', x0, x0+.86, 1.9, 1.94, .033, .036, skip='b')
        for i in range(5):
            for j in range(4):
                if 0 < i < 4 and 0 < j < 3: continue
                x, y = x0+i*.175, 1.08+j*.195; g.box('navy', x, x+.16, y, y+.18, .033, .035, skip='b'); g.box(r.choice(('paper', 'paper', 'paper', 'sky', 'green')), x+.012, x+.148, y+.012, y+.168, .035, .037, skip='b')
@piece(mid=True)
def scalemodel(g):                                       # what the architect promised
    g.box('walnut', -.55, .55, 0, .80, -.45, .45, True, 'd'); g.box('sheet', -.53, .53, .80, .82, -.43, .43, skip='d'); g.box('green', -.48, .48, .82, .825, -.38, .38, skip='dlrfb'); g.box('white', -.17, .17, .82, 1.62, -.15, .15, skip='d'); g.box('white', -.11, .11, 1.62, 1.86, -.10, .10, skip='d')
    [g.box('glass', *b, y, y+.035, *z, skip='ud') for y in [.90+k*.075 for k in range(9)] for b, z in (((-.155, .155), (.15, .153)), ((-.155, .155), (-.153, -.15)), ((.17, .173), (-.13, .13)), ((-.173, -.17), (-.13, .13)))]; [g.box('leaf', x-.03, x+.03, .825, .91, z-.03, z+.03, skip='d') for x, z in ((-.38, .28), (-.36, -.24), (.36, .26), (.40, -.10), (.30, -.30), (-.40, .02))]; g.solid(-.5, .5, .8, 1.8, -.4, .4)
@piece()
def mailboxes(g): g.box('steel', -.75, .75, .75, 1.65, 0, .16, skip='b'); [g.box('chrome', -.71+k*.24, -.50+k*.24, .79+m*.21, .97+m*.21, .16, .165, skip='b') for k in range(6) for m in range(4)]
@piece(mid=True)
def bench(g): g.box('oak', -.8, .8, .40, .45, -.22, .22, True); g.legs('dark', -.76, .76, -.2, .2, .40)
@piece()
def seats(g): [(g.box('teal', x, x+.48, .42, .48, .08, .52), g.box('teal', x, x+.48, .52, .92, .04, .09)) for x in (-1.02, -.51, 0, .51)]; g.box('steel', -1.02, .99, .36, .40, .25, .33); [g.box('steel', x, x+.05, 0, .36, .1, .5, skip='u') for x in (-.9, .85)]; g.solid(-1.02, .99, 0, .9, .04, .52)
@piece(mid=True, var=2)
def office(g, r): g.box('pine', -.75, .75, .70, .74, -.38, .38, True); g.box('grey', -.73, -.33, 0, .70, -.35, .30, skip='u'); g.box('grey', .68, .73, 0, .70, -.35, .30, skip='u'); g.box('cream', -.25, .20, .74, 1.10, -.28, .05); g.box(r.choice(('screen', 'dgrey')), -.20, .15, .79, 1.05, .05, .055, skip='b'); g.box('grey', -.25, .20, .74, .77, .12, .28, skip='d'); g.box('paper', .35, .60, .74, .74+r.uniform(.02, .12), -.2, .1, skip='d'); _chair(g, 'dgrey', 0, .75, 2); g.solid(-.25, .25, 0, .9, .5, 1.)
@piece()
def cabinets(g): [(g.box('grey', x, x+.46, 0, 1.32, 0, .60, skip='bd'), [g.box('steel', x+.03, x+.43, y, y+.29, .60, .605, skip='b') for y in (.04, .36, .68, 1.0)], [g.box('dark', x+.17, x+.29, y+.2, y+.22, .605, .62) for y in (.04, .36, .68, 1.0)]) for x in (-.70, -.23, .24)]; g.solid(-.7, .7, 0, 1.32, 0, .6)
@piece(mid=True)
def planter(g): r = random.Random(5); g.box('concrete', -.8, .8, 0, .45, -.3, .3, True, 'd'); g.box('soil', -.75, .75, .44, .455, -.25, .25, skip='dlrfb'); [g.box(r.choice(('leaf', 'green', 'dgreen')), x-.13, x+.13, .45, .45+r.uniform(.3, .65), z-.12, z+.12, skip='d') for x in (-.6, -.3, 0, .3, .6) for z in (-.12, .12)]
@piece()
def watercooler(g): g.box('white', -.17, .17, 0, 1.0, 0, .34, True, 'bd'); g.bar('sky', 0, .17, 1.0, 1.40, .13, 8); g.box('red', -.08, -.04, .78, .82, .34, .37); g.box('blue', .04, .08, .78, .82, .34, .37)
@piece(mid=True)
def teller(g):
    g.box('walnut', -1.5, 1.5, 0, 1.05, -.25, .25, True, 'd'); g.box('dgrey', -1.55, 1.55, 1.05, 1.10, -.32, .32); [g.box('gold', x-.03, x+.03, 1.10, 2.1, -.03, .03) for x in (-1.5, -.5, .5, 1.5)]; g.box('gold', -1.53, 1.53, 2.1, 2.16, -.04, .04); [g.box('gold', x-.012, x+.012, 1.35, 2.1, -.01, .01, skip='ud') for x in [-1.42+k*.13 for k in range(23)]]; g.solid(-1.5, 1.5, 1.05, 2.1, -.1, .1)
@piece()
def vault(g): g.box('steel', -1.2, 1.2, 0, 2.6, 0, .10, True, 'bd'); g.box('dgrey', -.90, .90, .15, 2.25, .10, .14, skip='b'); n = 14; [g.quad('chrome', (0, 1.2, .30), (.82*math.cos(2*math.pi*k/n), 1.2+.95*math.sin(2*math.pi*k/n), .28), (.82*math.cos(2*math.pi*(k+1)/n), 1.2+.95*math.sin(2*math.pi*(k+1)/n), .28), (.82*math.cos(2*math.pi*(k+1)/n), 1.2+.95*math.sin(2*math.pi*(k+1)/n), .28)) for k in range(n)]; [g.box('gold', *b, .30, .36) for b in ((-.38, .38, 1.17, 1.23), (-.03, .03, .82, 1.58))]; g.solid(-.9, .9, 0, 2.2, .1, .36)
@piece(mid=True)
def readtable(g): g.box('oak', -1.1, 1.1, .72, .77, -.5, .5, True); g.legs('oak', -1.05, 1.05, -.45, .45, .72, .08); [_chair(g, 'oak', x, z, a) for x in (-.6, .6) for z, a in ((-.72, 0), (.72, 2))]; g.solid(-.9, .9, 0, .9, -.9, .9); [(g.bar('gold', x, 0, .77, 1.05, .02, 5), g.box('dgreen', x-.16, x+.16, 1.05, 1.13, -.07, .07)) for x in (-.5, .5)]; g.box('red', .1, .3, .77, .80, .15, .4, skip='d')
@piece(mid=True)
def pew(g): g.box('oak', -1.9, 1.9, .40, .45, -.20, .22, True); g.box('oak', -1.9, 1.9, .45, .95, -.26, -.20, True); [g.box('walnut', x, x+.07, 0, .95, -.28, .24, skip='d') for x in (-1.93, -.03, 1.86)]
@piece(mid=True)
def altar(g): g.box('walnut', -2.4, 2.4, 0, .22, -1.2, 1.2, True, 'd'); g.box('sheet', -.9, .9, .22, 1.18, -.32, .32, True, 'd'); g.box('gold', -.95, .95, 1.18, 1.22, -.36, .36); [(g.bar('gold', x, 0, 1.22, 1.42, .03, 6), g.box('sheet', x-.02, x+.02, 1.42, 1.62, -.02, .02), g.box('lamp', x-.012, x+.012, 1.62, 1.67, -.012, .012)) for x in (-.7, .7)]; g.box('red', -.18, .18, 1.22, 1.26, -.12, .12, skip='d'); g.box('oak', 1.5, 1.95, .22, 1.35, .3, .6, True); g.box('red', 1.45, 2.0, 1.35, 1.38, .25, .65)
@piece()
def organ(g): g.box('walnut', -1.3, 1.3, 0, 1.2, 0, .6, True, 'bd'); g.box('white', -.6, .6, .80, .83, .6, .85); [g.box('gold', -1.2+k*.16, -1.09+k*.16, 1.2, 1.9+.9*math.sin(k/15*math.pi), .12, .28, skip='d') for k in range(16)]
@piece()
def cross(g): g.box('gold', -.05, .05, 1.8, 3.3, .02, .08); g.box('gold', -.42, .42, 2.75, 2.86, .02, .08)
@piece()
def wardbed(g): g.box('steel', -.48, .48, .35, .42, .05, 2.05); g.legs('steel', -.46, .46, .08, 2.02, .35, .04); g.box('sheet', -.45, .45, .42, .60, .08, 2.02); g.box('sky', -.47, .47, .44, .625, .75, 2.03); g.box('pillow', -.32, .32, .60, .72, .12, .50, skip='d'); g.box('steel', -.48, .48, .6, 1.0, .02, .05); g.solid(-.48, .48, 0, .62, .02, 2.05); g.box('grey', .62, 1.0, 0, .78, .05, .45, True); g.box('screen', .66, .96, .95, 1.2, .1, .15); g.bar('steel', .81, .12, .78, .95, .02, 5)
@piece(mid=True)
def pupil(g): g.box('pine', -.32, .32, .66, .70, .02, .48); g.box('steel', -.3, .3, .5, .53, .05, .4); g.legs('steel', -.3, .3, .04, .46, .66, .03); _chair(g, 'pine', 0, -.28, 0); g.solid(-.32, .32, 0, .75, -.45, .48); g.box('paper', -.12, .10, .70, .71, .12, .35, skip='d')
@piece()
def board(g): g.box('oak', -1.6, 1.6, .85, 2.15, 0, .03, skip='b'); g.box('chalk', -1.53, 1.53, .92, 2.08, .03, .035, skip='b'); g.box('oak', -1.6, 1.6, .82, .85, 0, .10); [g.box('white', x, x+w, y, y+.025, .035, .037, skip='b') for x, w, y in ((-1.3, .8, 1.85), (-1.3, 1.1, 1.70), (-1.3, .6, 1.55), (.2, .9, 1.85), (.2, .5, 1.70))]; g.box('yellow', .9, 1.0, .85, .87, .04, .07)
@piece(var=2)
def lockers(g, r): [(g.box(('blue', 'grey')[r.random() < .5], -1.05+k*.35, -.71+k*.35, 0, 1.85, 0, .42, skip='bd'), g.box('dark', -.95+k*.35, -.81+k*.35, 1.55, 1.70, .42, .422, skip='b'), g.box('steel', -.76+k*.35, -.74+k*.35, .9, 1.02, .42, .44)) for k in range(6)]; g.solid(-1.05, 1.05, 0, 1.85, 0, .42)
@piece(mid=True)
def firetruck(g):                                        # nose towards +z
    g.box('red', -1.2, 1.2, .55, 1.45, -3.9, 3.7, True); g.box('red', -1.2, 1.2, 1.45, 2.55, 1.9, 3.6, True); g.box('red', -1.2, 1.2, 1.45, 2.35, -3.9, 1.6, True); g.box('glass', -1.05, 1.05, 1.65, 2.35, 3.60, 3.61, skip='b'); [g.box('glass', x, x+.01, 1.65, 2.35, 2.2, 3.3) for x in (-1.21, 1.20)]; g.box('chrome', -1.25, 1.25, .45, .75, 3.7, 3.95); g.box('white', -1.21, 1.21, 1.05, 1.15, -3.91, 3.71, skip='ud'); g.box('lamp', -.8, -.4, 2.55, 2.70, 2.8, 3.1); g.box('red', .4, .8, 2.55, 2.70, 2.8, 3.1); [g.box('chrome', x, x+.06, 2.45, 2.55, -3.7, 1.4) for x in (-.5, .44)]; [g.box('chrome', -.5, .5, 2.47, 2.52, -3.6+k*.45, -3.55+k*.45) for k in range(12)]
    for z in (-2.5, 2.4): [g.log('rubber', x, x+.32, .52, z, .52, 12) for x in (-1.22, .90)]; [g.log('chrome', x, x+.02, .52, z, .26, 10) for x in (-1.24, 1.22)]
    [g.box('steel', x, x+.01, 1.5, 2.2, z, z+1.1) for x in (-1.21, 1.20) for z in (-3.7, -2.4, -1.1)]
# ---------------------------------------------------------------- work
@piece(mid=True, var=3)
def pallets(g, r):
    for y in (0, 2.0):
        for x in (-1.45, 1.35): g.box('blue', x, x+.10, y, y+2.0, -.55, -.45, skip='ud'); g.box('blue', x, x+.10, y, y+2.0, .45, .55, skip='ud')
    for y in (.0, 1.55, 3.10):
        if y: [g.box('orange', -1.35, 1.35, y-.12, y, z, z+.06) for z in (-.55, .49)]
        for x in (-.70, .70):
            if r.random() < .12: continue
            g.box('pine', x-.55, x+.55, y, y+.13, -.5, .5); c = r.choice(('tan', 'bread', 'blue', 'white', 'dgreen', 'tan')); h = r.uniform(.6, 1.15); g.box(c, x-.52, x+.52, y+.13, y+.13+h, -.47, .47, skip='d'); g.box('sheet', x-.3, x+.1, y+.3, y+.55, .47, .475, skip='b')
    g.solid(-1.45, 1.45, 0, 4.2, -.55, .55)
@piece(mid=True, var=3)
def crates(g, r): g.box('pine', -.6, .6, 0, .13, -.5, .5, True, 'd'); [g.box(r.choice(('tan', 'oak', 'bread')), x-.28, x+.28, .13+k*.45, .13+k*.45+.43, z-.23, z+.23, skip='d') for x in (-.29, .29) for z in (-.24, .24) for k in range(r.randint(1, 3))]; g.solid(-.58, .58, 0, 1.0, -.48, .48)
@piece(mid=True, var=2)
def drums(g, r): c = r.choice(('blue', 'dgreen', 'red')); [(g.bar(c, x, z, 0, .88, .29, 10), g.bar('dark', x, z, .30, .33, .295, 10, False), g.bar('dark', x, z, .58, .61, .295, 10, False)) for x, z in ((-.32, -.3), (.32, -.3), (0, .28))]; g.solid(-.6, .6, 0, .88, -.58, .56)
@piece()
def workbench(g): g.box('oak', -1.1, 1.1, .84, .92, 0, .70, True); g.legs('oak', -1.05, 1.05, .04, .66, .84, .09); g.box('oak', -1.0, 1.0, .22, .26, .06, .62); g.box('pine', -1.1, 1.1, 1.1, 2.0, 0, .02, skip='b'); [g.box(c, x, x+w, y, y+h, .02, .05) for c, x, w, y, h in (('steel', -.9, .05, 1.3, .4), ('red', -.7, .06, 1.35, .35), ('steel', -.5, .04, 1.25, .5), ('walnut', -.2, .06, 1.3, .3), ('steel', -.28, .22, 1.6, .09), ('dark', .3, .3, 1.4, .2), ('steel', .8, .05, 1.3, .45))]; g.box('red', .4, .8, .92, 1.15, .15, .45, skip='d'); g.box('blue', -.95, -.75, .92, 1.12, .35, .6, skip='d'); g.box('steel', -.35, 0, .92, .97, .2, .5, skip='d')
@piece(mid=True)
def lathe(g): g.box('dgreen', -1.2, 1.2, .55, .80, -.30, .30, True); g.box('dgreen', -1.15, -.75, 0, .55, -.28, .28, skip='u'); g.box('dgreen', .75, 1.15, 0, .55, -.28, .28, skip='u'); g.box('dgreen', -1.2, -.55, .80, 1.35, -.28, .28); g.log('chrome', -.55, -.35, 1.08, 0, .16, 10); g.log('steel', -.35, .55, 1.08, 0, .04, 6); g.box('dgreen', .55, .95, .80, 1.18, -.16, .16); g.box('steel', -.1, .2, .80, .98, -.25, .38); g.box('red', -1.0, -.92, 1.15, 1.23, .28, .31)
@piece(mid=True)
def press(g): g.box('blue', -.7, .7, 0, .9, -.6, .6, True, 'd'); [g.box('blue', x, x+.22, .9, 2.6, -.45, .45, True) for x in (-.7, .48)]; g.box('blue', -.75, .75, 2.6, 3.2, -.6, .6); g.box('steel', -.35, .35, 1.9, 2.6, -.3, .3); g.box('steel', -.45, .45, .9, 1.0, -.45, .45); g.box('yellow', -.76, .76, 2.75, 2.85, .6, .61, skip='b'); g.box('red', .74, .80, 1.2, 1.3, .1, .2)
@piece(mid=True)
def conveyor(g): r = random.Random(4); g.box('steel', -2.4, 2.4, .72, .84, -.42, -.34); g.box('steel', -2.4, 2.4, .72, .84, .34, .42); g.box('rubber', -2.4, 2.4, .74, .80, -.34, .34); [g.box('steel', x, x+.08, 0, .72, z, z+.08, skip='ud') for x in (-2.3, -.8, .7, 2.2) for z in (-.42, .34)]; [g.box('tan', x-.18, x+.18, .80, 1.08, -.2, .2, skip='d') for x in (-1.9, -1.0, -.1, .9, 1.7)]; g.solid(-2.4, 2.4, 0, .95, -.42, .42)
@piece(mid=True)
def forklift(g): g.box('yellow', -.5, .5, .25, 1.0, -1.1, .55, True); g.box('dark', -.42, .42, 1.0, 1.15, -.45, .05); g.box('dark', -.42, .42, 1.15, 1.6, -.5, -.42); [g.box('dark', x, x+.05, 1.0, 2.15, z, z+.05) for x in (-.5, .45) for z in (-.75, .48)]; g.box('yellow', -.52, .52, 2.15, 2.21, -.78, .56); [g.box('steel', x, x+.09, 0, 2.3, .60, .70) for x in (-.40, .31)]; g.box('steel', -.45, .45, .15, .30, .70, .76); [g.box('steel', x, x+.12, .10, .15, .76, 1.75) for x in (-.36, .24)]; [g.log('rubber', x, x+.18, .28, z, .28, 10) for x in (-.55, .37) for z in (-.8, .3)]; g.solid(-.5, .5, 0, 1.8, -1.1, 1.7)
@piece(mid=True)
def toolchest(g): g.box('red', -.45, .45, .14, 1.02, -.25, .25, True); [g.box('steel', -.38, .38, y, y+.02, .25, .265) for y in (.28, .45, .62, .78, .92)]; [g.box('dark', x, x+.07, 0, .14, z, z+.07, skip='u') for x in (-.42, .35) for z in (-.22, .15)]
@piece(mid=True, var=2)
def tires(g, r): [(g.bar('rubber', 0, 0, k*.22, k*.22+.21, .34, 12), g.bar('dgrey', 0, 0, k*.22+.21, k*.22+.212, .18, 8)) for k in range(r.randint(2, 5))]; g.solid(-.32, .32, 0, .9, -.32, .32)
@piece(mid=True, var=2)
def hay(g, r): [g.box(r.choice(('hay', 'hay', 'tan')), x-.48+r.uniform(-.03, .03), x+.48, k*.46, k*.46+.45, z-.24, z+.24, skip='d') for k in range(3) for x in (-.5, .5) for z in (-.25, .25) if k < 2 or r.random() < .5]; g.solid(-1., 1., 0, .92, -.5, .5)
@piece()
def stall(g): [g.box('oak', x-.06, x+.06, 0, 1.9, z-.06, z+.06) for x in (-1.5, 1.5) for z in (.1, 2.6)]; [g.box('pine', x-.03, x+.03, y, y+.18, .1, 2.6) for x in (-1.5, 1.5) for y in (.3, .7, 1.1)]; [g.box('pine', -1.5, .1, y, y+.18, 2.57, 2.63) for y in (.3, .7, 1.1)]; g.box('hay', -1.4, 1.4, 0, .06, .1, 2.5, skip='d'); g.box('oak', -1.3, -.3, .5, .85, .1, .5); [g.solid(x-.06, x+.06, 0, 1.4, .1, 2.6) for x in (-1.5, 1.5)]; g.solid(-1.5, .1, 0, 1.4, 2.55, 2.65)
@piece(mid=True)
def tractor(g):                                          # nose towards +z
    g.box('red', -.32, .32, .75, 1.35, .1, 1.75, True); g.box('dark', -.30, .30, .85, 1.25, 1.75, 1.77); g.box('red', -.45, .45, .55, .95, -1.0, .1, True); g.box('dark', -.25, .25, 1.0, 1.1, -.75, -.3); g.box('dark', -.25, .25, 1.1, 1.45, -.8, -.72); g.box('steel', .10, .15, 1.35, 1.95, 1.2, 1.25); g.box('dark', -.16, .16, 1.45, 1.49, -.12, .16)
    [g.log('rubber', x, x+.34, .72, -.65, .72, 14) for x in (-.92, .58)]; [g.log('yellow', x, x+.02, .72, -.65, .36, 10) for x in (-.94, .92)]; [g.log('rubber', x, x+.18, .38, 1.35, .38, 12) for x in (-.62, .44)]; [g.box('red', x, x+.36, 1.42, 1.48, -1.2, -.1) for x in (-.93, .57)]; g.solid(-.92, .92, 0, 1.4, -1.35, .1)
@piece(mid=True)
def mower(g): g.box('green', -.28, .28, .12, .30, -.35, .30, True); g.bar('dark', 0, 0, .30, .46, .13, 8); [g.box('steel', x, x+.025, .25, .95, -.9+0, -.87) for x in ()]; [g.quad('steel', (x+.02, .28, -.35), (x-.02, .28, -.35), (x-.02, .98, -.95), (x+.02, .98, -.95)) for x in (-.22, .22)]; [g.quad('steel', (x-.02, .28, -.35), (x+.02, .28, -.35), (x+.02, .98, -.95), (x-.02, .98, -.95)) for x in (-.22, .22)]; g.box('dark', -.24, .24, .96, 1.0, -.98, -.94); [g.log('rubber', x, x+.06, .11, z, .11, 8) for x in (-.33, .27) for z in (-.28, .22)]
@piece()
def shelving(g):
    r = random.Random(12); [g.box('steel', x-.02, x+.02, 0, 2.0, z, z+.04, skip='ud') for x in (-1.0, 1.0) for z in (.02, .44)]; g.solid(-1., 1., 0, 2.0, 0, .5)
    for y in (.15, .70, 1.25, 1.80): g.box('steel', -1.0, 1.0, y-.03, y, .02, .48); goods(g, r, -.96, .96, y, .42, .06, .42, ('tan', 'red', 'blue', 'dgrey', 'white', 'yellow', 'tan', 'dgreen'), (.14, .34), .8)
@piece()
def cellbars(g): [g.box('dark', -1.25+k*.13, -1.225+k*.13, 0, 2.6, 0, .025, skip='ud') for k in range(20)]; [g.box('dark', -1.27, 1.27, y, y+.05, -.01, .035) for y in (.02, 1.05, 2.1)]; g.solid(-1.27, 1.27, 0, 2.6, -.02, .05)
if __name__ == '__main__': print(len(KIT), 'pieces,', sum(len(k['q']) for k in KIT.values())*2, 'triangles;', 'largest', sorted(((len(k['q'])*2, n) for n, k in KIT.items()), reverse=True)[:8])
# ---------------------------------------------------------------- what the home store sells beside furniture. ceil_: hangs from the ceiling, its top is where that is
@piece(mid=True, var=4)
def ceil_lamp(g, r):
    v = g.v
    if v == 0: g.bar('white', 0, 0, 2.37, 2.40, .17, 12); g.bar('lamp', 0, 0, 2.28, 2.37, .15, 12)
    elif v == 1: g.bar('dark', 0, 0, 2.38, 2.40, .07, 8); g.bar('dark', 0, 0, 1.98, 2.38, .008, 4); g.bar('dgreen', 0, 0, 1.86, 1.98, .19, 12); g.bar('lamp', 0, 0, 1.845, 1.86, .15, 12)
    elif v == 2: g.box('dark', -.45, .45, 2.37, 2.40, -.04, .04); [(g.bar('chrome', x, 0, 2.26, 2.37, .012, 5), g.bar('lamp', x, 0, 2.14, 2.26, .06, 8)) for x in (-.36, 0, .36)]
    else:
        g.bar('gold', 0, 0, 2.38, 2.40, .08, 8); g.bar('gold', 0, 0, 1.96, 2.38, .012, 5); g.bar('gold', 0, 0, 1.92, 1.98, .05, 8)
        for i in range(6): a = i*math.pi/3; x, z = .30*math.cos(a), .30*math.sin(a); [g.box('gold', x*t-.012, x*t+.012, 1.94, 1.96, z*t-.012, z*t+.012) for t in (.25, .4, .55, .7, .85, 1.)]; g.bar('white', x, z, 1.96, 2.03, .014, 5); g.bar('lamp', x, z, 2.03, 2.08, .018, 5)
@piece(mid=True, var=2)
def ceil_fan(g, r):
    c, m = (('walnut', 'gold'), ('white', 'chrome'))[g.v]; g.bar(m, 0, 0, 2.37, 2.40, .07, 8); g.bar(m, 0, 0, 2.20, 2.37, .014, 5); g.bar(m, 0, 0, 2.08, 2.20, .10, 10); g.bar('lamp', 0, 0, 1.97, 2.08, .085, 10)
    for i in range(5):
        a = i*2*math.pi/5+.2; ca, sa = math.cos(a), math.sin(a); P = lambda u, v, y: (u*ca-v*sa, y, u*sa+v*ca); top, low = [P(u, v, 2.155) for u, v in ((.12, -.05), (.62, -.075), (.62, .075), (.12, .05))], [P(u, v, 2.14) for u, v in ((.12, -.05), (.62, -.075), (.62, .075), (.12, .05))]
        g.quad(c, *top[::-1]); g.quad(c, *low); [g.quad(c, low[j], low[(j+1) % 4], top[(j+1) % 4], top[j]) for j in range(4)]; [g.quad(c, top[j], top[(j+1) % 4], low[(j+1) % 4], low[j]) for j in range(4)]
@piece(var=2)
def sinkunit(g, r): c, t = (('white', 'dgrey'), ('oak', 'white'))[g.v]; g.box(c, -.60, .60, .08, .88, 0, .58, True); g.box('dark', -.58, .58, 0, .08, .04, .52); g.box(t, -.62, .62, .88, .92, 0, .62); [g.box('chrome', x-.05, x+.05, .60, .62, .58, .60) for x in (-.15, .15)]; g.box('dark', -.004, .004, .12, .84, .58, .583); g.box('steel', -.34, .34, .921, .925, .10, .50); g.box('grey', -.30, .30, .925, .928, .14, .46); g.box('chrome', -.02, .02, .925, 1.18, .04, .08); g.box('chrome', -.015, .015, 1.16, 1.19, .06, .26); [g.box('chrome', x-.03, x+.03, .925, .96, .04, .08) for x in (-.12, .12)]
@piece(var=2)
def vanity(g, r): c = ('white', 'walnut')[g.v]; g.box(c, -.45, .45, .06, .80, 0, .48, True); g.box('dark', -.43, .43, 0, .06, .04, .42); g.box('white', -.47, .47, .80, .85, 0, .52); g.box('sky', -.26, .26, .851, .854, .12, .42); g.box('chrome', -.018, .018, .85, .99, .05, .085); g.box('chrome', -.014, .014, .97, .99, .06, .20); g.box('dark', -.004, .004, .10, .76, .48, .483); g.box(c, -.42, .42, 1.12, 1.88, 0, .02); g.box('mirror', -.38, .38, 1.16, 1.84, .02, .025)
@piece()
def homebench(g): workbench.__wrapped__(g) if hasattr(workbench, '__wrapped__') else workbench(g)
@piece(var=2)
def computer(g, r):
    """a desk with a computer on it: the parts shop at home, see rigit_furn.as"""
    c, t = (('oak', 'dark'), ('white', 'white'))[g.v]; g.box(c, -.65, .65, .70, .74, 0, .62, True); [g.box(c, x, x+.05, 0, .70, .05, .57, skip='u') for x in (-.63, .58)]; g.box(c, -.58, .58, .40, .68, .05, .07, skip='u')
    g.box(t, .36, .56, .06, .50, .10, .54); g.box('steel', .40, .52, .40, .42, .54, .545, skip='b'); g.box('lamp', .45, .47, .34, .36, .54, .545, skip='b')      # the box under the desk
    g.box('dark', -.30, .34, .86, 1.24, .13, .17); g.box('screen', -.28, .32, .885, 1.22, .17, .173, skip='bdulr'); g.box('dark', -.02, .06, .76, .90, .11, .14); g.box('dark', -.12, .16, .74, .76, .06, .24, skip='d')
    g.box(t, -.22, .22, .74, .765, .34, .49, skip='d'); g.box('paper', -.20, .20, .765, .768, .355, .475, skip='d'); g.box(t, .29, .35, .74, .77, .38, .48, skip='d'); g.box('red', -.52, -.44, .74, .84, .30, .38, skip='d'); g.box('paper', -.56, -.36, .74, .745, .42, .58, skip='d')
    _chair(g, 'dark', .02, .85, 2); g.solid(-.23, .27, 0, .9, .64, 1.05)
