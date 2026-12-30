"""The Kumo's wipers. Its windshield is curved, a stiff wiper on a plain spindle would dig in or stand off. So the spindle leans the way that suits the
glass best and the blade is bent to what is left: less than a quarter of an inch off anywhere. One pair for every body, their pillars differ.

    KUMO_BODY=coupe python3 wipers.py       finds spindle and bend for that body and writes them to wipers.json (needs numpy and scipy)

build() makes the meshes: x is the spindle, out of the glass; the engine turns them round it (Actor::ar_wipers), build_kumo.py puts them in place."""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck')]; FILE = os.path.join(HERE, 'wipers.json')
SIDES = (('L', -.02, .575), ('R', .52, .555)); FIRST, SWEEP, STEPS = 4, 94, 12           # where the spindles are across the car and how long the blades; degrees; points along the blade
def data(): return json.load(open(FILE))
def turn(axis):
    """Degrees for the engine: about the car's left (z there), then about up, so that x points along the spindle"""
    x, y, z = axis[0], axis[2], -axis[1]; return math.degrees(math.asin(-z)), math.degrees(math.atan2(y, x))
def fit():
    import numpy as np, body as B; from scipy.spatial import cKDTree; from scipy.optimize import minimize
    fs, vs = np.linspace(-1, 1, 161), np.linspace(0, 1, 81); S = np.array([[B.screen(f, v) for v in vs] for f in fs]); N = np.cross(np.gradient(S, axis=1), np.gradient(S, axis=0)); N /= np.linalg.norm(N, axis=2)[:,:,None]; N *= np.sign(-N[:,:,:1]); T = cKDTree(S.reshape(-1, 3)); S, N = S.reshape(-1, 3), N.reshape(-1, 3); out = {}
    def off(p): i = T.query(p)[1]; return ((p-S[i])*N[i]).sum(-1)
    for sd, y0, L in SIDES:
        P = np.array(B.screen(y0/B.YB, 0)); A, R = np.radians(np.linspace(FIRST, FIRST+SWEEP, 17)), np.linspace(.14*L, L, STEPS)
        def go(q):
            a = np.array([-.55+q[0], q[1], .8+q[2]]); a /= np.linalg.norm(a); e = np.array([0, -1., 0]); e -= a*(e@a); e /= np.linalg.norm(e); u = np.cross(a, e); D = np.array([off(P+np.outer(R, e*math.cos(t)+u*math.sin(t))) for t in A]); return a, (D.max(0)+D.min(0))/2, (D.max(0)-D.min(0))/2
        q = min((minimize(lambda q: (go(q)[2]**2).sum(), s, method='Nelder-Mead') for s in ([0,0,0], [0,.3,0], [0,-.3,0])), key=lambda o: o.fun).x; a, bend, err = go(q); print(B.BODY, sd, 'off by up to', round(err.max()*1000, 1), 'mm'); out[sd] = dict(at=[round(v, 4) for v in P], axis=[round(v, 5) for v in a], bend=[round(v, 4) for v in bend], err=round(float(err.max()), 4))
    return out
def build(body):
    from model import Soup, BK, ST, RB
    for sd, y0, L in SIDES:
        q = data()[body][sd]; a = q['axis']; w = turn(a); ry, rz = map(math.radians, w); s = Soup()
        # blade along e, which is square to the spindle and points to the left as far as it can; in the spindle's own axes
        e = (-a[0]*-a[1], -1+a[1]*a[1], a[2]*a[1]); n = math.sqrt(sum(v*v for v in e)); e = [v/n for v in e]; f = (e[0], e[2], -e[1]); c, s_ = math.cos(rz), math.sin(rz); g = (c*f[0]+s_*f[1], -s_*f[0]+c*f[1], f[2]); c, s_ = math.cos(ry), math.sin(ry); g = (c*g[0]-s_*g[2], g[1], s_*g[0]+c*g[2]); assert abs(g[0]) < 1e-3, g
        E, U = (0, -g[2], g[1]), None; U = (0, -E[2], E[1])                                 # model axes again: x out of the glass, E along the blade, U the way it wipes
        def p(r, h, d=0.): return (h, E[1]*r+U[1]*d, E[2]*r+U[2]*d)
        R = [.14*L+(L-.14*L)*i/(STEPS-1) for i in range(STEPS)]; H = [-b+q['err']*.75 for b in q['bend']]; mid = 6
        for i in range(STEPS-1):
            A, B, ha, hb = R[i], R[i+1], H[i], H[i+1]; s.beam(p(A, ha+.006), p(B, hb+.006), .005, .012, up=(1, 0, 0), m=RB); s.beam(p(A, ha+.015), p(B, hb+.015), .012, .008, up=(1, 0, 0), m=BK)
        s.tube([(-.030, 0, 0), (.034, 0, 0)], .013, 10, BK); s.beam((.026, 0, 0), p(R[mid]*.55, H[mid]*.55+.036), .018, .010, up=(1, 0, 0), m=BK); s.beam(p(R[mid]*.55, H[mid]*.55+.036), p(R[mid], H[mid]+.023), .012, .008, up=(1, 0, 0), m=BK); s.to('wiper_'+sd)
if __name__ == '__main__':
    d = data() if os.path.exists(FILE) else {}; d[os.environ.get('KUMO_BODY', 'sedan')] = fit(); json.dump(d, open(FILE, 'w'), indent=1)
