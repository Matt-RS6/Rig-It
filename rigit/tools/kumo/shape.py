"""The Morizaki Kumo's lines. One surface for the whole body, and every panel is a piece cut out of it: two panels that meet share the
same edge, so there is nothing to gap. Our own design: a late 90s Japanese family car, its proportions checked against a real one of the time. Metres.

Coordinates as for the truck: x to the back with the front axle at 0, y to the right, z up (Blender). In the game: x, z, -y.
"""
import math, os
from bisect import bisect_left

BODY = os.environ.get('KUMO_BODY', 'sedan')     # sedan, coupe, wagon, ute: the same car up to the front door
FOUR = BODY in ('sedan', 'wagon')             # doors
WB, R, AR = 2.67, .317, .378                 # wheelbase, tyre radius (205/65 R15), wheel arch
NOSE, TAIL_, W = -.885, dict(coupe=3.590).get(BODY, 3.775), .872          # ends of the body, half its width. The bumpers stand out in front of that
SILL, DOOR_LO, BUMP_F, BUMP_R = .225, .315, .575, .565
D0, D1, D2 = .535, dict(coupe=1.860, ute=1.655).get(BODY, 1.600), 2.575              # the lines between fender, front door, rear door and quarter
COWL, DECK0 = .55, 3.02
FOOT0, FOOT1 = dict(sedan=(2.500, 3.02), coupe=(2.460, 3.04), wagon=(3.475, 3.60), ute=(1.655, 2.08))[BODY]        # where the last pillar stands on the body
def lerp(a, b, t): return a+(b-a)*t
def frange(a, b, n): return [lerp(a, b, i/n) for i in range(n+1)]
def smooth(a, b, x): t = max(0, min(1, (x-a)/(b-a))); return t*t*(3-2*t)
def curve(pts):
    """A smooth line through points (monotone cubic: it never overshoots)"""
    X = [p[0] for p in pts]; Y = [p[1] for p in pts]; n = len(X); d = [(Y[i+1]-Y[i])/(X[i+1]-X[i]) for i in range(n-1)]
    m = [d[0]]+[0 if d[i-1]*d[i] <= 0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1, n-1)]+[d[-1]]
    def f(x):
        if x <= X[0]: return Y[0]
        if x >= X[-1]: return Y[-1]
        i = max(0, bisect_left(X, x)-1); h = X[i+1]-X[i]; t = (x-X[i])/h
        return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*h*m[i]+(-2*t**3+3*t*t)*Y[i+1]+(t**3-t*t)*h*m[i+1]
    return f
# ---- the middle of the car, seen from the side
hood = curve([(-.885,.726),(-.82,.768),(-.68,.822),(-.48,.873),(-.22,.917),(.05,.948),(.30,.972),(.60,.990)])
DT = TAIL_-3.775                             # the coupe is shorter at the back
deck = curve([(2.85,1.016),(3.02,1.003),(3.18,.988),(3.34,.972),(3.48,.958),(3.62,.946)] if BODY == 'coupe' else [(2.85,1.020),(3.05,1.008),(3.25,.998),(3.50,.992),(3.68,.993),(3.80,.993)])
belt = curve([(.40,.888),(.60,.895),(1.10,.909),(1.60,.923),(2.10,.938),(2.55,.955),(2.90,.970),(3.30,.975)])
if BODY == 'ute': deck = lambda x: belt(x)+.014       # the rail of the bed
roof = curve(dict(sedan=[(.94,1.342),(1.08,1.374),(1.30,1.393),(1.62,1.403),(1.95,1.396),(2.22,1.372),(2.44,1.334)],
    coupe=[(.94,1.318),(1.08,1.346),(1.30,1.362),(1.50,1.364),(1.75,1.352),(1.98,1.324),(2.20,1.280)], wagon=[(.94,1.342),(1.08,1.374),(1.30,1.393),(1.62,1.405),(2.10,1.410),(2.70,1.405),(3.15,1.390),(3.45,1.368)],
    ute=[(.94,1.342),(1.08,1.374),(1.30,1.393),(1.55,1.398),(1.75,1.392),(1.90,1.378)])[BODY])
EF, ER, PF, PR = .54, *((.46, 2.9, 2.65) if BODY == 'coupe' else (.30, 2.9, 3.2))          # how far back the corners reach, and how square they are
def plan(x):
    """Half the width at x, where it is widest"""
    w = W-.020*max(0, (.9-x)/1.8)**2-.026*max(0, (x-1.9)/1.9)**2
    if x < NOSE+EF: w *= max(0, 1-(1-(x-NOSE)/EF)**PF)**(1/PF)
    if x > TAIL_-ER: w *= max(0, 1-(1-(TAIL_-x)/ER)**PR)**(1/PR)
    return w
def ends(y, front=True):
    """and back: x of the nose or the tail at y"""
    a, b = (NOSE, NOSE+EF) if front else (TAIL_, TAIL_-ER)
    for _ in range(40):
        m = (a+b)/2
        if plan(m) < abs(y): a = m
        else: b = m
    return (a+b)/2
def spot(x=None, y=None, front=True):
    """A place on the outline: the point and the way in"""
    if x is None: x = ends(y, front)
    else: y = plan(x)
    e = .004; a, b = max(NOSE+1e-5, x-e), min(TAIL_-1e-5, x+e); dx, dy = b-a, plan(b)-plan(a); n = math.hypot(dx, dy); nx, ny = dy/n, -dx/n       # inwards
    if y < .30: k = y/.30; nx, ny = lerp(1 if front else -1, nx, k), lerp(0, ny, k); n = math.hypot(nx, ny); nx, ny = nx/n, ny/n
    return x, y, nx, ny
LOW = curve([(.18,.072),(.225,.056),(.29,.028),(.38,.010),(.50,.0),(.62,.0),(.72,.004)])                     # how far the skin lies in at each height, below the shoulder
def hood_z(x, y): return hood(x)-.052*(abs(y)/.70)**2.3
def deck_z(x, y): return deck(x)-.030*(abs(y)/.66)**2.3
def lies(x, nx): return .086-(.046*max(0, -nx) if x > 3 else 0)
def shoulder(x, Y=None, nx=0., ny=-1.):
    """The height where the side becomes the top"""
    Y = plan(x) if Y is None else Y; IN = lies(x, nx); a, b = smooth(.10, .56, x), smooth(2.55, 3.05, x)
    f = hood_z(x+nx*IN, Y+ny*IN) if a < 1 else 0; r = deck_z(x+nx*IN, Y+ny*IN) if b > 0 else 0
    return lerp(lerp(f, belt(x), a), r, b) if a < 1 else lerp(belt(x), r, b)
class Col:
    """One upright line on the skin: at x on the side, or at y on the nose or the tail"""
    def __init__(s, x=None, y=None, front=True):
        s.X, s.Y, s.nx, s.ny = spot(x, None if y is None else abs(y), front); s.sd = -1 if y is not None and y < 0 else 1; s.h = shoulder(s.X, s.Y, s.nx, s.ny)
        s.inn = IN = lies(s.X, s.nx); s.k = lerp(IN, lerp(.056, IN, smooth(2.55, 3.05, s.X)), smooth(.10, .56, s.X)); s.end = y is not None; s.lean = max(0, -s.nx) if BODY == 'wagon' and s.X > 3 else 0.          # the wagon's back leans into its glass
    def at(s, z, more=0.):
        H, e = (lerp(.20, .16, s.lean), lerp(2.3, 2., s.lean)); lo = LOW(min(z, .72)); lo = lo if z < .60 else 0.; t = max(0, min(1, (z-(s.h-H))/H)); i = lo+s.k*t**e+more; return (s.X+s.nx*i, s.sd*(s.Y+s.ny*i), z)
def skin(x, z, sd=1): c = Col(x=x); c.sd = sd; return c.at(z)
def arch(cx, r=AR):
    def f(x): d = abs(x-cx); return SILL if d >= r else max(SILL, R+math.sqrt(r*r-d*d))
    return f
# ---- hood and trunk lid: where they meet the fenders
hood_y = curve([(-.80,.520),(-.5,.580),(-.1,.630),(.25,.662),(.60,.680)]); deck_y = curve([(2.86,.590),(3.05,.630),(3.40,.655),(3.72,.655)] if BODY != 'ute' else [(2.00,.655),(3.72,.655)])
# ---- glass and roof
def cowl_x(y): return .335+.262*(abs(y)/.755)**2.2                          # the windshield begins here: it comes far out over the hood in the middle
BX, BK_ = dict(sedan=(3.085,.125), coupe=(3.130,.150), wagon=(3.700,.085), ute=(2.075,.030))[BODY]
def back_x(y): return BX-BK_*(abs(y)/.62)**2.2
YB, YT, YR, YD_ = .757, .592, dict(sedan=.548, coupe=.520, wagon=.560, ute=.585)[BODY], dict(wagon=.672, ute=.690).get(BODY, .640)      # half its width at the bottom and the top; the rear glass, top and bottom
def bump_r(x): return BUMP_R                 # the top of the rear bumper: level
def foot_r(x): return lerp(.262, .332, max(0, min(1, (x-3.02)/(TAIL_-2.975))))        # its bottom climbs towards the back
def foot_f(x): return .232
# the window line: one arch from the mirror to the rear pillar. Heights by x
_A = [(.560,.899),(.700,1.031),(.850,1.155),(1.000,1.225),(1.150,1.262),(1.300,1.284),(1.460,1.296)]
TOP = curve(dict(sedan=_A+[(1.665,1.298),(1.880,1.288),(2.060,1.266),(2.200,1.226),(2.330,1.158),(2.430,1.078),(2.520,.962)],
    coupe=[(.560,.899),(.700,1.027),(.850,1.143),(1.000,1.206),(1.150,1.236),(1.300,1.251),(1.460,1.256),(1.640,1.249),(1.800,1.230),(1.960,1.195),(2.100,1.146),(2.240,1.080),(2.370,1.010),(2.475,.953)],
    wagon=_A+[(1.700,1.304),(2.200,1.305),(2.700,1.298),(3.000,1.286),(3.180,1.262),(3.300,1.210),(3.390,1.120),(3.490,.978)],
    ute=_A[:-1]+[(1.420,1.291),(1.510,1.283),(1.565,1.255),(1.600,1.190),(1.625,1.080),(1.645,.925)])[BODY]); W0, W1 = .560, dict(sedan=2.520, coupe=2.475, wagon=3.490, ute=1.645)[BODY]
HX, TX, TK = 2.115, 2.430, .080               # where the roof ends above the windows, and in the middle
HX, TX, TK = dict(sedan=(2.115,2.430,.080), coupe=(1.900,2.190,.110), wagon=(3.205,3.440,.050), ute=(1.500,1.900,.025))[BODY]
def side_y(x, z):
    """The side of the cabin above the belt line, leaning in"""
    t = (z-belt(x))/(1.30-belt(x)); return lerp(plan(x)-.058, .628, t)+.022*math.sin(math.pi*max(0, min(1, t)))
LAMP0 = BUMP_F+.008                          # lamps and grille: one band, the same line along the bottom and along the top
def lamp_top(x): return BUMP_F+.114-.012*smooth(-.75, -.50, x)
YD = .690 if BODY == 'wagon' else .645       # half the trunk lid
if BODY == 'wagon':                          # its glass stands right on the upper edge of the panel below: one line from the bumper to the roof
    _P = sorted((c.Y+c.ny*c.inn, c.X+c.nx*c.inn) for c in (Col(y=YD*i/24, front=False) for i in range(25))); YD_ = _P[-1][0]; back_x = curve(_P)
    _b = back_x; back_x = lambda y: _b(abs(y))
