"""The engines, part by part: bare long block, cylinder head(s), intake, exhaust manifold(s), starter.

Five families: i4, v6, v8 burn gas, d4 and d6 are diesels. A V engine's heads and manifolds are one part, both sides together.
A turbo is a manifold that carries the turbo and its pipes, for the block as it is; everything else stays.
Called by model.py. Same axes: x to the back, y to the right, z up. The gearbox bolts on at x = .36, every manifold
ends at the exhaust pipe's flange (.64, .24, .36), the starter sits low on the left.
"""
from model import *
import os, sys, model as T
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import belt as B

SPIN = {}                                                                # engine -> what turns with the crank: (what, x, y, z, radius); build_truck.py hangs it there
def fan(p, x, z, n, r, x1, pulleys=()):
    """fan, its hub and the shaft back to x1: a part of its own, because it turns. pulleys: (y, z, radius) of those the belts run over, at x1"""
    for q, c in (('fan_'+p, (x,0,z)), ('spin_fan%d' % n, (0,0,0))):
        if q in parts: continue
        s = Soup(); cx, cy, cz = c; s.tube([(cx-.012,cy,cz),(cx+x1-x,cy,cz)], .028, 8, BK)
        for i in range(n):
            t = i*2*math.pi/n+.3; d = V((0,math.cos(t),math.sin(t))); o = V(c); s.beam(o+d*.02, o+d*r, .075, .006, up=(1,.45*math.sin(t),-.45*math.cos(t)), m=BK)
        s.to(q, smooth=True)
    SPIN[p] = [('fan%d' % n, x, 0, z, pulleys[0][2])]+[('p%03d' % round(q*1000), x1, y, h, q) for y, h, q in pulleys]
def spin_marks(r, axis='x'):
    """what makes you see a pulley turn: three holes and a dab of paint, a hair in front of it"""
    s = Soup(); e = .0008
    for i in range(3):
        t = 2*math.pi*i/3; c = (r*.70*math.cos(t), r*.70*math.sin(t)); k = [(c[0]+r*.17*math.cos(g), c[1]+r*.17*math.sin(g)) for g in (2*math.pi*j/8 for j in range(8))]; s.add([(-e, a, b) if axis == 'x' else (a, e, b) for a, b in k], [tuple(range(8)) if axis != 'x' else tuple(range(8))[::-1]], RB)
    t = math.pi/3; u, w = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t)); P = [(u[0]*r*a+w[0]*r*b, u[1]*r*a+w[1]*r*b) for a, b in ((.72,-.05), (.97,-.05), (.97,.05), (.72,.05))]; s.add([(-e*1.2, a, b) if axis == 'x' else (a, e*1.2, b) for a, b in P], [(0,1,2,3) if axis != 'x' else (3,2,1,0)], WH); return s
def serp(part, x, *C):
    """the belt around these pulleys (y, z, radius), its middle at x"""
    B.loop(bpy, T, part, C, x, lambda a, b, c: (c, a, b))
def flywheel(s, b): s.tube([(b+.012,0,.60),(b+.035,0,.60)], .165, 12, ST)
def xprism(s, outline, x0, x1, m):
    """(y, z) outline pulled along x"""
    n = len(outline); return s.add([(x0,y,z) for y, z in outline]+[(x1,y,z) for y, z in outline], [tuple(range(n)), tuple(range(2*n-1,n-1,-1))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)], m)

# the engine code on the block: strokes on a grid 2 wide, 4 high
GLYPH = {'2': '04 24 22 02 00 20', '4': '04 02 22|24 20', '6': '24 04 00 20 22 02', '8': '00 04 24 20 00|02 22', 'P': '00 04 24 22 02', 'S': '24 04 02 22 20 00', 'D': '00 04 14 23 21 10 00', 'L': '04 00 20', 'T': '04 24|14 10'}
def stamp(s, text, at, right, up, h=.042, pad=True):
    """a machined pad with the engine code on it. at = its middle, right and up = the way it reads"""
    at, X, Z = V(at), V(right).normalized(), V(up).normalized(); N = X.cross(Z); g = h/4; step = h*.74; w = step*len(text); t = h*.17
    if pad: c = at+N*.0025; s.beam(c-X*(w/2+h*.16), c+X*(w/2+h*.16), h*1.5, .005, up=N, m=WH)
    for i, ch in enumerate(text):
        o = at+X*((i-(len(text)-1)/2)*step)-X*g-Z*(h/2)+N*.0062
        for line in GLYPH[ch].split('|'):
            p = [o+X*(int(q[0])*g)+Z*(int(q[1])*g) for q in line.split()]
            for a, b in zip(p, p[1:]): d = (b-a).normalized()*(t/2); s.beam(a-d, b+d, t, .0035, up=N, m=BK)
from catalogue import CODE

def canister(f, a, b, r, m):
    """the oil filter: screwed onto the block, so it is a part of its own"""
    s = Soup(); a, b = V(a), V(b); s.tube([a, a+(b-a)*.10, b-(b-a)*.10, b], [r*.8, r, r, r*.82], 12, m); s.tube([a+(b-a)*.42, a+(b-a)*.58], r*1.015, 12, WH if m == RD else RD); s.to('oilfilter_'+f, smooth=True)

# ---------------------------------------------------------------- four in a row
def inline4():
    p = 'engine_i4'; a, b = -.20, .32; X = [a+.075+i*.125 for i in range(4)]; s = Soup()
    s.box((a,-.125,.52), (b,.125,.735), AL); s.box((a-.012,-.135,.52), (b+.012,.135,.545), AL)                                                # block, rail
    for x in X: s.tube([(x,0,.73),(x,0,.737)], .047, 12, BK)                                                                                   # bores, seen when the head is off
    s.prism([(a+.02,.52),(b-.02,.52),(b-.03,.375),(b-.24,.375),(b-.30,.44),(a+.03,.44)], -.105, .105, BK)                                       # oil pan
    s.tube([(b-.06,-.12,.60),(b-.06,-.18,.70)], .035, 8, BK); s.tube([(b-.06,-.18,.70),(b-.06,-.195,.735)], .045, 8, RD)                        # distributor
    canister('i4', (a+.12,.12,.60), (a+.12,.215,.585), .045, RD)
    s.box((a-.045,-.10,.50), (a,.10,.735), AL); s.tube([(a-.045,0,.755),(a+.004,0,.755)], .066, 10, AL)                                         # timing cover, water pump
    s.tube([(a-.085,0,.56),(a-.045,0,.56)], .075, 10, FR); s.tube([(a-.085,0,.755),(a-.045,0,.755)], .058, 10, FR)
    s.tube([(a-.085,-.185,.70),(a-.06,-.185,.70)], .034, 8, FR); s.tube([(a-.055,-.185,.70),(a+.09,-.185,.70)], .062, 8, AL); s.beam((a-.02,-.10,.66), (a-.02,-.185,.70), .04, .03, up=(1,0,0), m=ST)
    serp('belt_i4', a-.068, (0,.755,.058), (0,.56,.075), (-.185,.70,.034)); fan('i4', a-.14, .755, 5, .185, a-.085, ((0,.755,.058), (0,.56,.075), (-.185,.70,.034))); flywheel(s, b)
    for sd in (-1, 1): s.box((0,sd*.125,.56), (.12,sd*.40,.585), FR); s.box((.02,sd*.12,.545), (.10,sd*.19,.64), FR)
    stamp(s, CODE['i4'], (.070,-.1255,.690), (1,0,0), (0,0,1), .046); stamp(s, CODE['i4'], (.215,.1255,.665), (-1,0,0), (0,0,1), .046)
    s.to(p, smooth=True)
    s = Soup(); s.box((a+.005,-.115,.735), (b-.005,.115,.84), ST); s.box((a+.02,-.085,.84), (b-.02,.085,.895), ER); s.box((a+.035,-.065,.895), (b-.035,.065,.912), ER)      # head, valve cover, plug leads
    s.tube([(a+.10,0,.91),(a+.10,0,.935)], .026, 8, BK)
    for x in X: s.tube([(b-.06,-.19,.735),(lerp(x,b-.06,.4),-.155,.90),(x,-.07,.925),(x,-.05,.905)], .007, 4, BK)
    s.to('head_i4', smooth=True)
    s = Soup()                                                                                                                                 # log, carburettor, air cleaner
    for x in X: s.tube([(x,-.115,.79),(x,-.19,.80)], .022, 6, AL)
    s.box((a+.05,-.25,.77), (b-.04,-.185,.84), AL); s.box((a+.19,-.27,.84), (a+.33,-.17,.92), ST); s.tube([(a+.26,-.20,.92),(a+.26,-.20,.94)], .06, 8, BK); s.tube([(a+.26,-.18,.94),(a+.26,-.18,1.01)], .155, 12, BK); s.tube([(a+.26,-.18,1.01),(a+.26,-.18,1.022)], .135, 12, CH)
    s.to('intake_i4', smooth=True)
    s = Soup()                                                                                                                                 # four runners into one pipe
    for x in X: s.tube([(x,.115,.79),(x+.01,.175,.785),(x+.03,.20,.73)], .024, 6, ST)
    s.beam((a+.07,.205,.72), (b+.0,.205,.70), .06, .07, m=ST); s.tube([(b-.08,.21,.70),(b+.06,.235,.60),(.55,.24,.42),(.64,.24,.36)], .028, 6, ST)
    s.to('manifold_i4', smooth=True)

def turbo(s, c, ax, out, r=.070):
    """turbine, bearing housing and compressor on one shaft along ax (compressor at the far end), each housing with its snail"""
    c, ax, out = V(c), V(ax), V(out)
    s.tube([c-ax*.085,c-ax*.080,c-ax*.030,c-ax*.025], [r*.75,r,r,r*.75], 12, ST); s.tube([c-ax*.03,c+ax*.02], r*.5, 8, FR); s.tube([c+ax*.015,c+ax*.02,c+ax*.072,c+ax*.078], [r*.8,r*1.06,r*1.06,r*.7], 12, AL)
    s.tube([c+ax*.075,c+ax*.105], r*.56, 10, AL); s.tube([c+ax*.105,c+ax*.112,c+ax*.180,c+ax*.186], [r*.6,r*.78,r*.62,r*.45], 10, BK)            # inlet with a cone filter on it
    q = c+ax*.046+out*(r*.55); s.beam(q, q+out*.050, .054, .054, up=ax, m=AL)
def diesel4():
    a, b = -.22, .32; X = [a+.085+i*.127 for i in range(4)]
    for p in ('engine_d4',):
        t = True; s = Soup()
        s.box((a,-.140,.52), (b,.140,.755), ST); s.box((a-.012,-.142,.505), (b+.012,.142,.545), ST)                                             # block with ribs: it has to take twice the pressure
        for i in range(5):
            x = a+.022+i*.127
            for sd in (-1, 1) if i != 3 else (-1,): s.box((x-.011,sd*.138,.545), (x+.011,sd*.152,.740), ST)
        for x in X: s.tube([(x,0,.75),(x,0,.757)], .047, 12, BK)
        s.prism([(a+.02,.505),(b-.02,.505),(b-.03,.365),(b-.26,.365),(b-.32,.43),(a+.03,.43)], -.115, .115, BK)
        s.box((a-.045,-.12,.49), (a,.12,.745), AL); s.tube([(a-.045,0,.765),(a+.004,0,.765)], .066, 10, AL); s.tube([(a-.045,-.185,.630),(a,-.185,.630)], .055, 10, AL)      # timing case with the pump's gear beside it
        s.box((a-.041,-.185,.585), (a-.004,-.10,.675), AL)
        s.tube([(a-.085,0,.56),(a-.045,0,.56)], .085, 10, FR); s.tube([(a-.085,0,.765),(a-.045,0,.765)], .058, 10, FR)
        s.tube([(a-.085,.20,.72),(a-.06,.20,.72)], .034, 8, FR); s.tube([(a-.055,.20,.72),(a+.055,.20,.72)], .058, 8, AL); s.beam((a-.02,.11,.68), (a-.02,.20,.72), .04, .03, up=(1,0,0), m=ST)
        serp('belt_d4', a-.068, (0,.765,.058), (0,.56,.085), (.20,.72,.034)); fan('d4', a-.13, .765, 6, .185, a-.085, ((0,.765,.058), (0,.56,.085), (.20,.72,.034))); flywheel(s, b)
        # injection pump, driven off the front, one outlet per cylinder; fuel filter behind it
        q = Soup(); q.tube([(a,-.185,.630),(a+.115,-.185,.630)], .020, 8, ST); q.box((a+.110,-.232,.592), (a+.300,-.145,.672), AL); q.box((a+.300,-.240,.582), (a+.355,-.145,.690), AL); q.box((a+.125,-.220,.672), (a+.285,-.156,.684), FR)
        for i in range(4): q.tube([(a+.145+i*.040,-.188,.684),(a+.145+i*.040,-.188,.704)], .011, 6, CH)
        q.to('inj_d4', smooth=True)
        s.tube([(b-.065,-.200,.625),(b-.065,-.200,.715)], .036, 8, WH); s.box((b-.105,-.235,.715), (b-.025,-.135,.735), ST)
        canister('d4', (a+.20,.14,.60), (a+.20,.235,.585), .048, WH)
        if t: s.tube([(.135,.14,.66),(.135,.20,.665),(.135,.225,.72)], .012, 6, ST); s.box((a+.03,.135,.545), (b-.03,.160,.575), ST)               # oil return from the turbo, girdle
        for sd in (-1, 1): s.box((0,sd*.14,.56), (.12,sd*.40,.585), FR); s.box((.02,sd*.135,.545), (.10,sd*.20,.64), FR)
        stamp(s, CODE[p[7:]], (.222,.1405,.655), (-1,0,0), (0,0,1), .038)
        s.to(p, smooth=True)
    s = Soup(); s.box((a+.005,-.128,.755), (b-.005,.128,.862), AL); s.box((a+.02,-.080,.862), (b-.02,.080,.925), YE)                            # head, tall cover with ribs across it, injectors down one side
    for i in range(6): x = lerp(a+.055, b-.055, i/5); s.box((x-.007,-.074,.925), (x+.007,.074,.934), YE)
    s.tube([(a+.105,0,.925),(a+.105,0,.955)], .028, 8, BK)
    for i, x in enumerate(X):
        s.tube([(x,-.104,.862),(x,-.104,.892)], .012, 6, CH); q = x+.062 if i < 3 else x-.050; u = a+.145+i*.040
        s.tube([(u,-.188,.700),(u,-.182,.735),(q,-.160,.775),(q,-.160,.872),(x,-.120,.905),(x,-.104,.890)], .0065, 4, CH)
    s.to('head_d4', smooth=True)
    s = Soup()
    for x in X: s.beam((x,-.124,.815), (x,-.200,.825), .050, .042, m=AL)
    s.box((a+.05,-.268,.785), (b-.03,-.195,.862), AL); s.tube([(a+.05,-.231,.824),(a+.025,-.231,.824)], .031, 8, AL); s.tube([(a+.025,-.231,.824),(a+.018,-.231,.824)], .038, 8, ST)
    s.to('intake_d4', smooth=True)
    s = Soup(); z = .945; s.tube([(a+.11,-.232,z),(a+.375,-.232,z)], .070, 12, BK)                                                             # air filter for the ones without a turbo: a canister over the log
    for x in (a+.15, a+.335): s.tube([(x-.008,-.232,z),(x+.008,-.232,z)], .073, 12, CH)
    s.tube([(a+.11,-.232,z),(a+.045,-.232,z),(a-.010,-.232,z-.020),(a-.025,-.231,z-.065),(a-.010,-.231,.832),(a+.018,-.231,.824)], .030, 8, RB)
    s.box((a+.22,-.250,.862), (a+.26,-.214,.880), ST); s.to('airfilter_d4', smooth=True)
    def runners(s):
        for x in X: s.tube([(x,.124,.815),(x+.01,.185,.808),(x+.02,.212,.758)], .026, 6, ST)
        s.beam((a+.075,.215,.745), (b-.02,.215,.735), .066, .074, m=ST)
    s = Soup(); runners(s); s.tube([(b-.09,.218,.735),(b+.06,.245,.62),(.55,.243,.42),(.64,.24,.36)], .031, 8, ST); s.to('manifold_d4', smooth=True)
    s = Soup(); runners(s); c = V((.105,.262,.905)); s.box((.135,.225,.770), (.195,.290,.850), ST); turbo(s, c, (-1,0,0), (0,.0,1), .074)
    s.tube([c+V((.080,0,0)),c+V((.110,0,0)),(.265,.275,.860),(.325,.280,.735),(.43,.272,.55),(.55,.246,.42),(.64,.24,.36)], .032, 8, ST)          # down to the exhaust
    s.tube([c+V((-.046,0,.075)),c+V((-.046,-.010,.105)),(.045,.200,1.030),(-.02,.110,1.030),(-.12,.0,1.028),(-.20,-.110,1.015),(-.245,-.205,.960),(-.250,-.231,.880),(-.230,-.231,.832),(a+.018,-.231,.824)], .027, 8, AL)      # boost over the top to the intake
    s.to('manifold_d4t', smooth=True)

# ---------------------------------------------------------------- V engines, ninety degrees
class Vee:
    """Cross-section of a V: `up` measures along a bank from the crank, `off` across it to the outside. sd = -1 left, 1 right"""
    def __init__(v, x0, x1, n, deck, head, cover, wide, crank=.585):
        v.x0, v.x1, v.n, v.deck, v.top, v.lid, v.w, v.c = x0, x1, n, deck, deck+head, deck+head+cover, wide, crank; k = (x1-x0)/n
        v.X = {sd: [x0+k*(i+.5)+sd*.008 for i in range(n)] for sd in (-1, 1)}; v.k = k
    def at(v, sd, up, off): k = math.sqrt(.5); return sd*(up+off)*k, v.c+(up-off)*k
    def p(v, x, sd, up, off): return V((x, *v.at(sd, up, off)))
    def bank(v, s, sd, x0, x1, up0, up1, w0, w1, m): xprism(s, [v.at(sd, up0, w0), v.at(sd, up1, w1), v.at(sd, up1, -w1), v.at(sd, up0, -w0)], x0, x1, m)
def vee_block(p, s, v, m, ribs, pan, front, sump):
    d, w = v.deck, v.w-.005; o = [(-.130,.50),(.130,.50),(.148,.60)]+[v.at(1,d,w),v.at(1,d,-w),(.045,v.c+.155)]; o += [(-.045,v.c+.155),v.at(-1,d,-w),v.at(-1,d,w),(-.148,.60)]
    xprism(s, o, v.x0, v.x1, m); s.box((v.x0-.008,-.140,.50), (v.x1+.010,.140,.528), m)
    for sd in (-1, 1):
        for x in v.X[sd]: s.tube([v.p(x,sd,d-.003,0),v.p(x,sd,d+.002,0)], min(.052, v.k*.42), 12, BK)
        if ribs:
            for i in range(v.n+1): x = lerp(v.x0+.02, v.x1-.02, i/v.n); s.beam((x,sd*.140,.53), v.p(x,sd,d-.012,w-.004), .022, .030, up=(1,0,0), m=m)
        s.box((0,sd*.13,.555), (.12,sd*.40,.585), FR)
    s.prism([(v.x0+.02,.50),(v.x1-.02,.50),(v.x1-.03,sump),(v.x1-.25,sump),(v.x1-.31,.43),(v.x0+.03,.43)], -.112, .112, BK)
    # timing cover, water pump, pulleys, alternator, belts, fan
    f = v.x0; zc, zp = .575, .770; xprism(s, [(-.11,.49),(.11,.49),(.125,.66),(.075,.80),(-.075,.80),(-.125,.66)], f-.035, f, AL); s.tube([(f-.050,0,zp),(f,0,zp)], .068, 10, AL)
    s.tube([(f-.090,0,zc),(f-.035,0,zc)], .085, 12, FR); s.tube([(f-.090,0,zp),(f-.050,0,zp)], .066, 12, FR); s.tube([(f-.090,.205,.820),(f-.062,.205,.820)], .034, 8, FR); s.tube([(f-.060,.205,.820),(f+.002,.205,.820)], .058, 10, AL)
    s.beam((f-.020,.09,.72), (f-.020,.205,.820), .035, .030, up=(1,0,0), m=ST)
    serp('belt_'+p, f-.074, (0,zp,.066), (0,zc,.085), (.205,.820,.034)); fan(p, front, zp, 6, .185, f-.090, ((0,zp,.066), (0,zc,.085), (.205,.820,.034))); flywheel(s, v.x1-.01)
def vee_stamp(s, v, text, x, h):
    for sd in (-1, 1):
        a, b = V((x,sd*.148,.60)), V((x,*v.at(sd,v.deck,v.w-.005))); up = (b-a).normalized(); n = V((0,up.z*sd,-up.y*sd)); stamp(s, text, a+(b-a)*.5+n*.0006, V((-sd,0,0)), up, h)
def vee_heads(p, v, m, cover, cap, leads=None, pump=None):
    s = Soup()
    for sd in (-1, 1):
        x0, x1 = v.x0+.006, v.x1-.006; v.bank(s, sd, x0, x1, v.deck, v.top, v.w, v.w, m); v.bank(s, sd, x0+.012, x1-.012, v.top, v.lid, v.w*.74, v.w*.60, cover)
        if sd == 1: s.tube([v.p(x0+.065,sd,v.lid-.004,0),v.p(x0+.065,sd,v.lid+.026,0)], .026, 8, cap)
        if leads:                                                                     # from the distributor over the covers to the plugs
            for i, x in enumerate(v.X[sd]):
                q = v.p(x, sd, v.lid+.014, .0); s.tube([V(leads)+V((0,sd*.028,.0)), v.p(lerp(x,leads[0],.55), sd, v.lid+.012, -v.w*.55), v.p(x+.02, sd, v.lid+.012, v.w*.35), v.p(x+.02, sd, v.top+.004, v.w*.86)], .0065, 4, BK)
        if pump:                                                                      # steel lines from the injection pump, all to the inside edge
            for i, x in enumerate(v.X[sd]):
                e = v.p(x, sd, v.top, -v.w*.86); e1 = v.p(x, sd, v.top+.030, -v.w*.86); s.tube([e,e1], .012, 6, CH); o = V(pump)+V((0,sd*(.036+.005*i),.022-.018*i)); y = .108+.016*(v.n-1-i)
                s.tube([o,o+V((.022,0,0)),(pump[0]+.045,sd*y,.905),(x-.03,sd*y,.928),e1+V((0,0,.008)),e1-V((0,0,.004))], .0065, 4, CH)
    s.to(p, smooth=True)
def vee_logs(s, v, r, up):
    """exhaust ports down the outside of each bank, gathered in a cast log"""
    for sd in (-1, 1):
        for x in v.X[sd]: s.tube([v.p(x,sd,up,v.w-.004),v.p(x+.006,sd,up-.004,v.w+.050)], r*.86, 6, ST)
        s.beam(v.p(v.x0+.035,sd,up-.004,v.w+.048), v.p(v.x1-.012,sd,up-.004,v.w+.048), .056, .056, up=(0,sd*.707,.707), m=ST)
def vee_pipes(s, v, r, up):
    """both logs down to one pipe; the left one crosses under the gearbox"""
    for sd in (-1, 1):
        e = v.p(v.x1-.030, sd, up-.006, v.w+.050); s.tube([e,e+V((.045,sd*.002,-.012)),(.43,sd*.305,.545),(.56,sd*(.246 if sd > 0 else .215),.405 if sd > 0 else .365)]+([(.64,.24,.36)] if sd > 0 else [(.600,-.04,.335),(.625,.13,.337),(.64,.225,.352)]), r, 8, ST)

def small_v6():
    """the 2.8: the block of the 3.6 with smaller bores and a rib down each side"""
    v = Vee(-.14, .33, 3, .235, .095, .055, .080); s = Soup(); v.k *= .86; vee_block('v6s', s, v, ST, False, None, v.x0-.16, .385)
    for sd in (-1, 1):
        a, b = V((0,sd*.146,.592)), V((0,*v.at(sd,v.deck,v.w-.005))); c = a+(b-a)*.93; s.beam(V((v.x0+.012,*c[1:])), V((v.x1-.012,*c[1:])), .016, .016, up=(b-a), m=ST)
    s.tube([(v.x1-.055,0,.73),(v.x1-.055,0,.895)], .028, 8, FR); s.tube([(v.x1-.055,0,.895),(v.x1-.055,0,.935)], [.050,.042], 10, RD); canister('v6s', (v.x0+.09,.12,.545), (v.x0+.09,.215,.525), .045, RD)
    vee_stamp(s, v, CODE['v6s'], (v.x0+v.x1)/2, .046); s.to('engine_v6s', smooth=True)
def gas_v(f, v, cover, air):
    p = 'engine_'+f; s = Soup(); vee_block(f, s, v, AL, False, None, v.x0-.13 if f == 'v8' else v.x0-.16, .375)
    s.tube([(v.x1-.055,0,.73),(v.x1-.055,0,.895)], .028, 8, FR); cap = (v.x1-.055,0,.935); s.tube([(v.x1-.055,0,.895),cap], [.050,.042], 10, RD)                   # distributor at the back of the valley
    canister(f, (v.x0+.09,.12,.545), (v.x0+.09,.215,.525), .045, RD); vee_stamp(s, v, CODE[f], (v.x0+v.x1)/2, .048); s.to(p, smooth=True)
    vee_heads('head_'+f, v, AL if f == 'v8' else ST, cover, BK, leads=cap)
    s = Soup(); x0, x1 = v.x0+.02, v.x1-.115; xprism(s, [(-.078,.775),(.078,.775),(.112,.815),(.085,.872),(-.085,.872),(-.112,.815)], x0, x1, AL)                    # intake in the valley, carburettor, air cleaner
    for sd in (-1, 1):
        for x in v.X[sd]: xx = min(x, x1-.026); s.beam((xx,sd*.060,.848), v.p(x,sd,lerp(v.deck,v.top,.55),-v.w+.006), .046, .040, m=AL)
    c = (x0+x1)/2+.01; s.box((c-.060,-.062,.872), (c+.060,.062,.935), ST); s.tube([(c,0,.935),(c,0,.955)], .070, 10, BK); s.tube([(c,0,.955),(c,0,1.018)], air, 16, BK); s.tube([(c,0,1.018),(c,0,1.030)], air-.018, 16, CH if f == 'v8' else ER); s.tube([(c,0,1.030),(c,0,1.042)], .014, 6, CH)
    s.to('intake_'+f, smooth=True)
    s = Soup(); up = lerp(v.deck,v.top,.48); vee_logs(s, v, .028, up); vee_pipes(s, v, .028, up); s.to('manifold_'+f, smooth=True)

def diesel_v():
    v = Vee(-.17, .33, 3, .250, .105, .062, .088); pump = (v.x0+.095,0,.850)
    for p in ('engine_d6',):
        t = True; s = Soup(); vee_block('d6', s, v, ST, True, None, v.x0-.14, .365)
        q = Soup(); q.tube([(v.x0,0,.850),(v.x0+.085,0,.850)], .058, 12, AL); q.tube([(v.x0+.085,0,.850),pump], [.050,.044], 10, FR); q.box((v.x0+.02,-.045,.74), (v.x0+.08,.045,.82), AL); q.to('inj_d6', smooth=True); s.box((v.x0-.035,-.062,.79), (v.x0,.062,.900), AL)     # injection pump in the front of the valley
        canister('d6', (v.x0+.09,.12,.545), (v.x0+.09,.225,.520), .048, WH); s.tube([(v.x0+.09,-.175,.500),(v.x0+.09,-.175,.590)], .036, 8, WH); s.box((v.x0+.05,-.215,.590), (v.x0+.13,-.130,.608), ST)                          # oil filter, fuel filter
        vee_stamp(s, v, CODE[p[7:]], (v.x0+v.x1)/2, .034)
        if t: s.tube([(.325,.03,.73),(.345,.035,.80),(.335,.02,.86)], .012, 6, ST); [s.box((v.x0+.03,sd*.135,.530), (.140,sd*.158,.560), ST) for sd in (-1, 1)]
        s.to(p, smooth=True)
    vee_heads('head_d6', v, AL, YE, BK, pump=pump)
    s = Soup(); x0, x1 = .030, .250; xprism(s, [(-.070,.830),(.070,.830),(.086,.850),(.086,.898),(.064,.922),(-.064,.922),(-.086,.898),(-.086,.850)], x0, x1, AL)
    for sd in (-1, 1):
        for x in v.X[sd]: xx = min(max(x, x0+.027), x1-.027); s.beam((xx,sd*.070,.866), v.p(x,sd,v.deck+.046,-v.w+.006), .050, .042, m=AL)
    s.box((x0+.03,-.045,.790), (x1-.03,.045,.832), AL); s.tube([(x0,0,.882),(x0-.022,0,.882)], .031, 8, AL); s.tube([(x0-.022,0,.882),(x0-.029,0,.882)], .038, 8, ST); s.to('intake_d6', smooth=True)
    s = Soup(); z = .992; s.tube([(.055,0,z),(.290,0,z)], .066, 12, BK)                                                                       # air filter without a turbo
    for x in (.085, .250): s.tube([(x-.008,0,z),(x+.008,0,z)], .069, 12, CH)
    s.box((.15,-.02,.922), (.19,.02,.940), ST); s.tube([(.055,0,z),(.008,0,z),(-.033,0,z-.020),(-.044,0,z-.062),(-.030,0,.890),(x0-.029,0,.882)], .029, 8, RB); s.to('airfilter_d6', smooth=True)
    up = v.deck+.048; s = Soup(); vee_logs(s, v, .029, up); vee_pipes(s, v, .030, up); s.to('manifold_d6', smooth=True)
    s = Soup(); vee_logs(s, v, .029, up); c = V((.335,.010,.965))                                                                              # turbo behind the intake, fed from both sides round the back of the heads
    turbo(s, c, (0,-1,0), (-.6,0,.8), .078)
    for sd in (-1, 1):
        e = v.p(v.x1-.030, sd, up-.006, v.w+.050); s.tube([e,e+V((.050,-sd*.010,.004)),(.395,sd*.235,.785),(.400,sd*.120 if sd > 0 else -.075,.850),(.372,.060,.900)], .029, 8, ST)
    s.tube([c+V((0,.080,0)),c+V((.002,.110,0)),(.395,.190,.955),(.470,.262,.880),(.505,.290,.720),(.520,.272,.530),(.575,.246,.410),(.64,.24,.36)], .033, 8, ST)
    q = c+V((0,-.046,0))+V((-.6,0,.8))*.082; s.tube([q,q+V((-.040,.004,.018)),(.180,-.020,1.040),(.070,-.004,1.034),(-.005,0,1.008),(-.044,0,.955),(-.036,0,.900),(x0-.029,0,.882)], .027, 8, AL); s.to('manifold_d6t', smooth=True)

def twin(v, air, r):
    """twin turbo: small ones spin up sooner than a big one"""
    up = lerp(v.deck, v.top, .48); s = Soup(); vee_logs(s, v, .028, up); m = (v.x0+.02+v.x1-.115)/2+.01+air-.006; hub = V((.300, 0, 1.000))
    for sd in (-1, 1):
        c = V((.412, sd*.215, .845)); e = v.p(v.x1-.030, sd, up-.006, v.w+.050); s.tube([e, e+V((.040,sd*.004,.006)), (.400,sd*.305,.775), c+V((-.004,sd*.056,-.030))], .026, 8, ST); turbo(s, c, (0,-sd,0), (-.45,0,.9), r)
        s.tube([c+V((0,sd*.080,0)), c+V((.006,sd*.108,-.004)), (.470,sd*.318,.720), (.530,sd*.285,.520)]+([(.580,.248,.405), (.64,.24,.36)] if sd > 0 else [(.565,-.215,.370), (.600,-.04,.335), (.625,.13,.337), (.64,.225,.352)]), .026, 8, ST)
        o = V((-.45,0,.9)).normalized(); q = c+V((0,-sd*.046,0))+o*(r*.55+.04); s.tube([q, q+o*.035, (.345,sd*.105,.985), hub], .021, 8, AL)
    s.tube([hub+V((.02,0,0)), hub, (m+.055,-.006,1.006), (m,0,.992)], .029, 10, AL); s.tube([hub+V((.022,0,0)), hub+V((.030,0,0))], .031, 10, RD); s.to('manifold_v6t', smooth=True)
def gas_turbos():
    # the four: out of the manifold straight up into the turbo, over the cover and into the side of the air cleaner
    a, b = -.20, .32; X = [a+.075+i*.125 for i in range(4)]; s = Soup()
    for x in X: s.tube([(x,.115,.79),(x+.01,.175,.785),(x+.03,.20,.73)], .024, 6, ST)
    s.beam((a+.07,.205,.72), (b+.0,.205,.70), .06, .07, m=ST); c = V((.105,.255,.885)); s.box((.135,.212,.745), (.195,.280,.830), ST); turbo(s, c, (-1,0,0), (0,.0,1), .068)
    s.tube([c+V((.080,0,0)),c+V((.110,0,0)),(.265,.268,.840),(.325,.274,.715),(.43,.266,.54),(.55,.245,.42),(.64,.24,.36)], .030, 8, ST)
    s.tube([c+V((-.046,0,.066)),c+V((-.046,-.012,.096)),(.052,.185,1.010),(.045,.090,1.012),(.050,-.020,.992)], .026, 8, AL); s.to('manifold_i4t', smooth=True)
    # the V6: one on each side behind the heads, both blow into one pipe to the air cleaner
    twin(Vee(-.14, .33, 3, .235, .095, .055, .080), .140, .056)
    # the V8: the turbo sits behind the engine, like on the big diesel; one pipe forward into the air cleaner
    for f, v, air, r in (('v8', Vee(-.26, .33, 4, .235, .095, .055, .080), .172, .084),):
        up = lerp(v.deck, v.top, .48); s = Soup(); vee_logs(s, v, .028, up); c = V((.385,.010,.965)); turbo(s, c, (0,-1,0), (-.6,0,.8), r); m = (v.x0+.02+v.x1-.115)/2+.01+air-.006
        for sd in (-1, 1):
            e = v.p(v.x1-.030, sd, up-.006, v.w+.050); s.tube([e,e+V((.050,-sd*.010,.004)),(.425,sd*.235,.785),(.440,sd*.120 if sd > 0 else -.075,.850),(.420,.060,.900)], .028, 8, ST)
        s.tube([c+V((0,.080,0)),c+V((.002,.110,0)),(.435,.190,.950),(.490,.255,.870),(.515,.285,.720),(.530,.270,.530),(.580,.246,.410),(.64,.24,.36)], .032, 8, ST)
        q = c+V((0,-.046,0))+V((-.6,0,.8))*(r+.004); s.tube([q,q+V((-.030,.006,.012)),(m+.050,-.010,1.006),(m,0,.992)], .027, 8, AL); s.to(f'manifold_{f}t', smooth=True)

def starter():
    """one motor for all of them: the bellhousing is the same"""
    s = Soup(); y, z = -.186, .507; s.tube([(.155,y,z),(.160,y,z),(.292,y,z)], [.034,.042,.042], 12, FR); s.tube([(.292,y,z),(.325,y,z),(.356,y,z)], [.042,.036,.026], 12, AL); s.tube([(.185,y,z),(.200,y,z)], .0435, 12, ST)
    s.tube([(.205,y-.040,z+.040),(.300,y-.040,z+.040)], .023, 10, ST); s.tube([(.195,y-.040,z+.040),(.205,y-.040,z+.040)], .015, 8, BK); s.tube([(.188,y-.040,z+.046),(.196,y-.040,z+.046)], .006, 6, CH)
    s.box((.342,y-.062,z-.030), (.357,y+.010,z+.062), AL); s.to('starter', smooth=True)

# ---------------------------------------------------------------- fuel injection, blowers, camshafts, and the small things
def shaft(name, n, k, cyl, r=.016):
    """a camshaft with n lobes; it lies about in the shop, on the engine you don't see it"""
    s = Soup(); L = n*k; s.tube([(0,0,0),(L+.06,0,0)], r, 10, ST); s.tube([(L+.055,0,0),(L+.075,0,0)], .052, 16, FR); s.tube([(L+.075,0,0),(L+.082,0,0)], .014, 6, CH)
    for i in range(n): t = 2*math.pi*(i*5 % n)/n; o = V((0, math.cos(t), math.sin(t)))*.010; x = .02+i*k; s.tube([V((x,0,0))+o, V((x+.020,0,0))+o], .026, 12, AL); s.tube([(x+.026,0,0),(x+.034,0,0)], .021, 10, CH) if i % 2 else None
    s.to(name, smooth=True)
def ribs(s, x0, x1, y0, y1, z0, z1, n, m=AL):
    for i in range(n): x = lerp(x0, x1, i/(n-1)); s.box((x-.004, y0, z0), (x+.004, y1, z1), m)
def injection():
    a, b = -.20, .32; X = [a+.075+i*.125 for i in range(4)]; s = Soup()                                      # the four: long runners, a rail over them, one big throttle
    for x in X: s.tube([(x,-.115,.79),(x,-.175,.800),(x,-.215,.850),(x,-.225,.905)], .021, 8, AL); s.tube([(x,-.140,.825),(x,-.165,.880)], .009, 6, RD)
    s.tube([(a+.02,-.225,.915),(b-.02,-.225,.915)], .040, 12, AL); s.tube([(a+.04,-.168,.888),(b-.04,-.168,.888)], .010, 8, CH); s.tube([(a+.02,-.225,.915),(a-.020,-.225,.915)], .034, 12, ST); s.tube([(a-.020,-.225,.915),(a-.110,-.225,.915)], [.034,.058], 12, BK); s.to('intake_i4f', smooth=True)
    for f, v in (('v6', Vee(-.14, .33, 3, .235, .095, .055, .080)), ('v8', Vee(-.26, .33, 4, .235, .095, .055, .080))):
        s = Soup(); x0, x1 = v.x0+.02, v.x1-.115; s.box((x0,-.070,.790), (x1,.070,.840), AL); xprism(s, [(-.100,.905),(.100,.905),(.105,.945),(.080,.985),(-.080,.985),(-.105,.945)], x0-.01, x1+.02, AL); ribs(s, x0+.02, x1, -.075, .075, .985, .992, 5)
        for sd in (-1, 1):
            for x in v.X[sd]: xx = min(x, x1); s.tube([v.p(x,sd,lerp(v.deck,v.top,.55),-v.w+.006), (xx,sd*.050,.860), (xx,-sd*.020,.905), (xx,-sd*.040,.915)], .021, 8, AL); s.tube([(xx,sd*.085,.868),(xx,sd*.110,.905)], .009, 6, RD)
            s.tube([(x0,sd*.115,.910),(x1,sd*.115,.910)], .010, 8, CH)
        s.tube([(x0-.01,0,.945),(x0-.050,0,.945)], .036, 12, ST); s.tube([(x0-.050,0,.945),(x0-.150,0,.950)], [.036,.056], 12, BK); s.to(f'intake_{f}f', smooth=True)
def blowers():
    a, b = -.20, .32; X = [a+.075+i*.125 for i in range(4)]; s = Soup()                                      # superchargers: two rotors in a case, driven off the crank
    for x in X: s.tube([(x,-.115,.79),(x,-.200,.800)], .023, 6, AL)
    s.box((a+.05,-.262,.770), (b-.04,-.185,.835), AL); s.box((a+.09,-.290,.835), (b-.06,-.165,.945), AL); ribs(s, a+.11, b-.08, -.298, -.157, .840, .940, 9); s.box((a+.17,-.262,.945), (a+.31,-.190,.972), ST); s.tube([(a+.24,-.226,.972),(a+.24,-.226,1.022)], .085, 14, BK); s.tube([(a+.24,-.226,1.022),(a+.24,-.226,1.032)], .070, 14, CH)
    s.tube([(a-.118,-.228,.890),(a+.09,-.228,.890)], .016, 8, ST); s.tube([(a-.118,-.228,.890),(a-.055,-.228,.890)], .046, 14, FR); serp('intake_i4c', a-.101, (0,.56,.072), (-.228,.890,.046)); s.tube([(a-.118,0,.56),(a-.085,0,.56)], .072, 14, FR); s.to('intake_i4c', smooth=True)
    for f, v in (('v6', Vee(-.14, .33, 3, .235, .095, .055, .080)), ('v8', Vee(-.26, .33, 4, .235, .095, .055, .080))):
        s = Soup(); x0, x1 = v.x0+.02, v.x1-.115; xprism(s, [(-.078,.775),(.078,.775),(.112,.815),(.085,.850),(-.085,.850),(-.112,.815)], x0, x1, AL)
        for sd in (-1, 1):
            for x in v.X[sd]: xx = min(x, x1-.026); s.beam((xx,sd*.060,.838), v.p(x,sd,lerp(v.deck,v.top,.55),-v.w+.006), .046, .040, m=AL)
        xprism(s, [(-.095,.850),(.095,.850),(.118,.900),(.100,.955),(.040,.975),(-.040,.975),(-.100,.955),(-.118,.900)], x0+.01, x1+.01, AL)
        for i in range(8): x = lerp(x0+.03, x1-.01, i/7); xprism(s, [(-.102,.856),(.102,.856),(.126,.900),(.106,.961),(.042,.982),(-.042,.982),(-.106,.961),(-.126,.900)], x-.004, x+.004, AL)
        c = (x0+x1)/2; s.box((c-.080,-.050,.982), (c+.080,.050,.998), ST); s.box((c-.095,-.075,.998), (c+.085,.075,1.040), CH if f == 'v8' else BK); s.box((c-.099,-.068,1.004), (c-.094,.068,1.034), RD)
        s.tube([(v.x0-.125,0,.905),(x0+.01,0,.905)], .018, 8, ST); s.tube([(v.x0-.125,0,.905),(v.x0-.095,0,.905)], .050, 14, FR); serp(f'intake_{f}c', v.x0-.108, (0,.575,.082), (0,.905,.050)); s.tube([(v.x0-.125,0,.575),(v.x0-.090,0,.575)], .082, 14, FR); s.to(f'intake_{f}c', smooth=True)
def small_things():
    for f, n, k in (('i4', 8, .060), ('d4', 8, .060), ('v6', 12, .038), ('d6', 12, .038), ('v8', 16, .032)): shaft('cams_'+f, n, k, 4)
    s = Soup(); s.box((.496,.300,.800), (.530,.470,.930), FR); s.box((.488,.312,.812), (.496,.458,.918), AL); s.box((.470,.335,.830), (.488,.375,.900), BK); s.box((.470,.395,.830), (.488,.435,.900), BK); s.tube([(.478,.355,.830),(.474,.352,.760),(.430,.300,.720)], .012, 6, BK); s.to('ecu')
    s = Soup(); s.tube([(1.93,-.350,.400),(2.13,-.350,.400)], .030, 12, ST); s.tube([(1.90,-.350,.400),(1.93,-.350,.400)], .010, 8, CH); s.tube([(2.13,-.350,.400),(2.17,-.350,.400)], .010, 8, CH); [s.tube([(x,-.350,.400),(x+.018,-.350,.400)], .033, 12, RB) for x in (1.965,2.075)]; s.box((1.99,-.395,.385), (2.06,-.375,.440), FR); s.to('fuel_pump', smooth=True)
    s = Soup(); R_ = .150; n = 40; rows = [[(math.cos(2*math.pi*i/n)*(R_ if i % 2 else R_-.012), math.sin(2*math.pi*i/n)*(R_ if i % 2 else R_-.012), z) for i in range(n)] for z in (.008, .052)]
    s.add(rows[0]+rows[1], [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], WH); s.tube([(0,0,0),(0,0,.010)], R_+.004, 28, RD); s.tube([(0,0,.050),(0,0,.060)], R_+.004, 28, RD); s.tube([(0,0,.0595),(0,0,.0605)], .105, 24, BK); s.to('air_filter')

def cross(s, c, r=.030, m=ST):
    """a universal joint"""
    c = V(c); s.tube([c-V((.030,0,0)), c+V((.030,0,0))], r, 10, m); s.tube([c-V((0,r*1.15,0)), c+V((0,r*1.15,0))], r*.36, 8, BK); s.tube([c-V((0,0,r*1.15)), c+V((0,0,r*1.15))], r*.36, 8, BK)
def four_wheel_drive():
    """transfer case on the tail of the gearbox, a shaft forward on the left, a differential beside the oil pan, two shafts out"""
    s = Soup(); s.box((1.110,-.095,.385), (1.300,.095,.585), AL); s.box((1.130,-.280,.340), (1.250,-.060,.480), AL); ribs(s, 1.14, 1.28, -.100, .100, .400, .570, 5); s.tube([(1.300,0,.480),(1.335,0,.480)], .055, 14, AL); s.tube([(1.130,-.215,.405),(1.095,-.215,.405)], .046, 14, ST); s.box((1.155,-.175,.480), (1.225,-.095,.505), ST); s.tube([(1.19,-.135,.505),(1.19,-.135,.545)], .010, 8, CH); s.to('transfer', smooth=True)
    s = Soup(); s.tube([(.150,-.215,.392),(1.060,-.215,.404)], .024, 14, ST); cross(s, (.125,-.215,.392)); cross(s, (1.075,-.215,.405)); s.to('shaft_front', smooth=True)
    s = Soup(); s.tube([(.085,-.215,.392),(.030,-.215,.392),(-.060,-.215,.392),(-.095,-.215,.392)], [.050,.092,.092,.060], 16, FR); s.tube([(0,-.215,.392),(0,-.300,.392)], [.070,.045], 14, FR); s.tube([(0,-.215,.375),(0,.120,.352),(0,.300,.372)], [.060,.030,.040], 12, FR); s.tube([(-.095,-.215,.392),(-.102,-.215,.392)], .064, 14, ST); s.to('diff_front', smooth=True)
    for sd, n in ((-1, 'L'), (1, 'R')):
        y0 = -.300 if sd < 0 else .300; z0 = .392 if sd < 0 else .372; s = Soup(); s.tube([(0,y0,z0),(0,sd*.690,.390)], .015, 12, ST); s.tube([(0,y0+sd*.005,z0),(0,y0+sd*.075,z0)], [.048,.026], 14, RB); s.tube([(0,sd*.600,.389),(0,sd*.690,.390)], [.026,.050], 14, RB); s.to('cv_'+n, smooth=True)

# ---------------------------------------------------------------- upgrades: the same places, more of it. Called <part>_s
def fins(s, x0, x1, y0, y1, z, n, m, h=.010):
    """cooling fins along the top of a valve cover"""
    for i in range(n): y = lerp(y0, y1, i/(n-1)); s.box((x0,y-.0035,z), (x1,y+.0035,z+h), m)
def oval_filter(s, a, b, y, z, r, top=CH, body=RD):
    """one low air cleaner over two carburettors: pleated red element between two plates"""
    def oval(q, n=8): return [(b+q*math.cos(-math.pi/2+math.pi*i/n), y+q*math.sin(-math.pi/2+math.pi*i/n)) for i in range(n+1)]+[(a+q*math.cos(math.pi/2+math.pi*i/n), y+q*math.sin(math.pi/2+math.pi*i/n)) for i in range(n+1)]
    s.plate(oval(r), z, z+.012, BK); s.plate(oval(r-.012), z+.012, z+.056, body); s.plate(oval(r), z+.056, z+.066, top)
    for x in (a, b): s.tube([(x,y,z+.066),(x,y,z+.076)], .012, 6, top)
def sport_inline(f, a, b, X, port, gas):
    """i4 and d4: x of the ends, of the cylinders, height of the ports"""
    s = Soup(); w, z0, z1, z2 = (.115,.735,.84,.905) if gas else (.128,.755,.862,.930); lid = .085 if gas else .080
    s.box((a+.005,-w,z0), (b-.005,w,z1), AL); s.box((a+.02,-lid,z1), (b-.02,lid,z2), RD if gas else BK); s.box((a+.012,-lid-.008,z1), (b-.012,lid+.008,z1+.010), CH); fins(s, a+.045, b-.045, -lid+.018, lid-.018, z2, 6, AL)
    s.tube([(a+.10,0,z2),(a+.10,0,z2+.032)], .026, 8, CH)
    if gas:
        for x in X: s.tube([(b-.06,-.19,.735),(lerp(x,b-.06,.4),-.155,.90),(x,-.095,.935),(x,-.088,.850)], .008, 5, RD)
    else:
        for i, x in enumerate(X):
            s.tube([(x,-.104,z1),(x,-.104,z1+.036)], .015, 6, RD); q = x+.062 if i < 3 else x-.050; u = a+.145+i*.040
            s.tube([(u,-.188,.700),(u,-.182,.735),(q,-.160,.775),(q,-.160,.872),(x,-.120,.910),(x,-.104,.896)], .0085, 5, CH)
    s.to(f'head_{f}_s', smooth=True)
    s = Soup()
    if gas:                                                                                                                                    # one straight runner per cylinder from a fat log, a carburettor at each end
        for x in X: s.tube([(x,-w,port),(x,-.170,port+.004),(x,-.200,port+.008)], [.026,.026,.030], 8, AL)
        s.tube([(a+.02,-.222,port+.008),(b-.02,-.222,port+.008)], .044, 10, AL); xx = (a+.125, b-.135)
        for x in xx: s.box((x-.050,-.270,port+.044), (x+.050,-.176,port+.128), ST); s.tube([(x,-.222,port+.128),(x,-.222,port+.140)], .044, 10, CH); s.tube([(x-.05,-.277,port+.075),(x+.05,-.277,port+.075)], .010, 6, CH)
        oval_filter(s, *xx, -.212, port+.140, .098)
    else:                                                                                                                                      # big plenum, short runners
        for x in X: s.beam((x,-.124,port), (x,-.200,port+.008), .060, .050, m=CH)
        s.tube([(a+.045,-.238,port+.010),(b-.025,-.238,port+.010)], .056, 12, CH); s.tube([(a+.045,-.231,port+.009),(a+.025,-.231,port+.009)], .034, 8, AL); s.tube([(a+.025,-.231,port+.009),(a+.018,-.231,port+.009)], .040, 8, RD)
    s.to(f'intake_{f}_s', smooth=True)
    s = Soup(); s.box((a+.03,w,port-.030), (b-.03,w+.010,port+.030), ST); j = V((b+.020,.238,.600))                                                # headers: a pipe of its own for each cylinder, all to one collector
    for i, x in enumerate(X):
        k = i-1.5; o = V((0,(.016 if i%2 else -.016),(.016 if i > 1 else -.016))); s.tube([(x,w+.004,port),(x+.006,w+.058,port-.004),(x+.030,.212+.010*(i%2),port-.052),(lerp(x,b,.55),.226+.014*(i%2),lerp(port-.10,.66,.5)-.014*k),j+o], .0205, 8, CH)
    s.tube([j-V((.010,0,0)),j+V((.030,.001,-.028)),j+V((.075,.002,-.075))], [.044,.042,.032], 10, CH); s.tube([j+V((.075,.002,-.075)),(.52,.243,.42),(.64,.24,.36)], .031, 8, ST)
    s.to(f'manifold_{f}_s', smooth=True)

def sport_vee(f, v, gas):
    s = Soup()
    for sd in (-1, 1):
        x0, x1 = v.x0+.006, v.x1-.006; v.bank(s, sd, x0, x1, v.deck, v.top, v.w, v.w, AL); v.bank(s, sd, x0+.006, x1-.006, v.top, v.top+.009, v.w*.80, v.w*.80, CH); v.bank(s, sd, x0+.012, x1-.012, v.top+.009, v.lid, v.w*.74, v.w*.62, RD if gas else BK)
        for i in range(5): o = lerp(-v.w*.46, v.w*.46, i/4); v_ = [v.at(sd,v.lid,o-.0035),v.at(sd,v.lid+.010,o-.0035),v.at(sd,v.lid+.010,o+.0035),v.at(sd,v.lid,o+.0035)]; xprism(s, v_ if sd > 0 else v_[::-1], x0+.035, x1-.035, AL)
        if sd == 1: s.tube([v.p(x0+.060,sd,v.lid-.004,0),v.p(x0+.060,sd,v.lid+.034,0)], .026, 8, CH)
        cap = (v.x1-.055,0,.935); pump = (v.x0+.095,0,.850)
        for i, x in enumerate(v.X[sd]):
            if gas: s.tube([V(cap)+V((0,sd*.028,.0)), v.p(lerp(x,cap[0],.55), sd, v.lid+.018, -v.w*.55), v.p(x+.02, sd, v.lid+.018, v.w*.40), v.p(x+.02, sd, v.top+.004, v.w*.88)], .008, 5, RD); continue
            e = v.p(x, sd, v.top, -v.w*.86); e1 = v.p(x, sd, v.top+.032, -v.w*.86); s.tube([e,e1], .015, 6, RD); o = V(pump)+V((0,sd*(.036+.005*i),.022-.018*i)); y = .108+.016*(v.n-1-i)
            s.tube([o,o+V((.022,0,0)),(pump[0]+.045,sd*y,.905),(x-.03,sd*y,.928),e1+V((0,0,.008)),e1-V((0,0,.004))], .0085, 5, CH)
    s.to(f'head_{f}_s', smooth=True)
    s = Soup()
    if gas:                                                                                                                                    # two four-barrels in a row on an open runner intake
        x0, x1 = v.x0+.02, v.x1-.115; s.box((x0+.01,-.062,.842), (x1-.01,.062,.880), AL)
        for sd in (-1, 1):
            for x in v.X[sd]: xx = min(max(x,x0+.03), x1-.030); s.tube([(xx,sd*.040,.868),(xx,sd*.095,.862),v.p(x,sd,lerp(v.deck,v.top,.55),-v.w+.006)], .023, 8, AL)
        m = (x0+x1)/2+.005; d = min(.090, (x1-x0)/2-.055); xx = (m-d, m+d)
        for x in xx: s.box((x-.052,-.060,.880), (x+.052,.060,.938), CH); s.box((x-.040,-.068,.892), (x+.040,.068,.920), ST)
        oval_filter(s, *xx, 0, .938, .112)
    else:
        x0, x1 = .020, .258; s.tube([(x0,0,.878),(x1,0,.878)], .066, 14, CH)
        for sd in (-1, 1):
            for x in v.X[sd]: xx = min(max(x, x0+.032), x1-.032); s.beam((xx,sd*.040,.872), v.p(x,sd,v.deck+.046,-v.w+.006), .058, .050, m=CH)
        s.tube([(x0,0,.882),(x0-.012,0,.882)], .034, 8, AL); s.tube([(x0-.012,0,.882),(x0-.019,0,.882)], .040, 8, RD)
    s.to(f'intake_{f}_s', smooth=True)
    s = Soup(); up = lerp(v.deck,v.top,.48)
    for sd in (-1, 1):
        j = v.p(v.x1+.018, sd, up-.112, v.w+.042); xprism(s, [v.at(sd,up-.026,v.w-.002),v.at(sd,up+.026,v.w-.002),v.at(sd,up+.026,v.w+.008),v.at(sd,up-.026,v.w+.008)], v.x0+.02, v.x1-.02, ST)
        for i, x in enumerate(v.X[sd]):
            o = V((0,sd*(.012 if i%2 else -.012),(.012 if i > (v.n-1)/2 else -.012))); s.tube([v.p(x,sd,up,v.w),v.p(x+.004,sd,up-.002,v.w+.044),v.p(x+.028,sd,up-.036,v.w+.066+.006*(i%2)),v.p(lerp(x,v.x1,.6),sd,up-.088-.006*(i%2),v.w+.056),j+o], .0190, 8, CH)
        e = j+V((.050,-sd*.004,-.020)); s.tube([j-V((.008,0,0)),j+V((.026,-sd*.001,-.008)),e], [.040,.038,.031], 10, CH)
        s.tube([e,(.45,sd*.300,.520),(.56,sd*(.246 if sd > 0 else .215),.405 if sd > 0 else .365)]+([(.64,.24,.36)] if sd > 0 else [(.600,-.04,.335),(.625,.13,.337),(.64,.225,.352)]), .031, 8, ST)
    s.to(f'manifold_{f}_s', smooth=True)

def big_turbos():
    a, b = -.22, .32; X = [a+.085+i*.127 for i in range(4)]; s = Soup()
    for x in X: s.tube([(x,.124,.815),(x+.01,.185,.808),(x+.02,.212,.758)], .029, 8, CH)
    s.tube([(a+.070,.218,.745),(b-.015,.218,.735)], .040, 10, CH); c = V((.098,.268,.925)); s.box((.128,.228,.765), (.196,.300,.852), ST); turbo(s, c, (-1,0,0), (0,.0,1), .092)
    s.tube([c+V((.080,0,0)),c+V((.115,0,0)),(.275,.282,.865),(.330,.285,.735),(.43,.274,.55),(.55,.246,.42),(.64,.24,.36)], .038, 8, CH)
    s.tube([c+V((-.046,0,.086)),c+V((-.046,-.012,.112)),(.040,.200,1.034),(-.02,.110,1.034),(-.12,.0,1.030),(-.20,-.110,1.016),(-.245,-.205,.960),(-.250,-.231,.880),(-.230,-.231,.832),(a+.018,-.231,.824)], .032, 10, CH)
    for q in ((.040,.200,1.034),(-.12,.0,1.030)): s.tube([V(q)+V((.012,.014,0)),V(q)-V((.012,.014,0))], .037, 8, BK)
    s.to('manifold_d4t_s', smooth=True)
    v = Vee(-.17, .33, 3, .250, .105, .062, .088); up = v.deck+.048; s = Soup(); vee_logs(s, v, .031, up); c = V((.335,.012,.962)); turbo(s, c, (0,-1,0), (-.6,0,.8), .088)
    for sd in (-1, 1):
        e = v.p(v.x1-.030, sd, up-.006, v.w+.050); s.tube([e,e+V((.050,-sd*.010,.004)),(.400,sd*.235,.785),(.408,sd*.120 if sd > 0 else -.075,.846),(.376,.060,.892)], .033, 8, CH)
    s.tube([c+V((0,.080,0)),c+V((.002,.114,0)),(.400,.194,.955),(.474,.264,.880),(.508,.292,.720),(.522,.274,.530),(.577,.246,.410),(.64,.24,.36)], .038, 8, CH)
    q = c+V((0,-.046,0))+V((-.6,0,.8))*.090; s.tube([q,q+V((-.040,.004,.010)),(.180,-.020,1.036),(.070,-.004,1.032),(-.005,0,1.008),(-.044,0,.955),(-.036,0,.900),(.030-.029,0,.882)], .031, 10, CH); s.to('manifold_d6t_s', smooth=True)

def upgrades():
    sport_inline('i4', -.20, .32, [-.20+.075+i*.125 for i in range(4)], .79, True); sport_inline('d4', -.22, .32, [-.22+.085+i*.127 for i in range(4)], .815, False)
    sport_vee('v6', Vee(-.14, .33, 3, .235, .095, .055, .080), True); sport_vee('v8', Vee(-.26, .33, 4, .235, .095, .055, .080), True); sport_vee('d6', Vee(-.17, .33, 3, .250, .105, .062, .088), False); big_turbos()

def build():
    SPIN.clear(); upgrades(); injection(); blowers(); small_things(); four_wheel_drive()
    inline4(); diesel4(); gas_turbos(); starter(); small_v6()
    gas_v('v6', Vee(-.14, .33, 3, .235, .095, .055, .080), ER, .140); gas_v('v8', Vee(-.26, .33, 4, .235, .095, .055, .080), CH, .172); diesel_v()
    import json, os; [spin_marks(q[4]).to('spin_'+q[0]) for q in {q[0]: q for l in SPIN.values() for q in l if q[0][0] == 'p'}.values()]; json.dump(SPIN, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spin.json'), 'w'), indent=0)
