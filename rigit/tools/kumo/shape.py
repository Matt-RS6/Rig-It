"""The Morizaki Kumo's lines. One surface for the whole body, and every panel is a piece cut out of it: two panels that meet share the
same edge, so there is nothing to gap. Our own design: a late 90s Japanese family car, its proportions checked against a real one of the time. Metres.

Coordinates as for the truck: x to the back with the front axle at 0, y to the right, z up (Blender). In the game: x, z, -y.
"""
import math
from bisect import bisect_left

WB, R, AR = 2.67, .317, .378                 # wheelbase, tyre radius (205/65 R15), wheel arch
NOSE, TAIL_, W = -.885, 3.775, .872          # ends of the body, half its width. The bumpers stand out in front of that
SILL, DOOR_LO, BUMP_F, BUMP_R = .225, .315, .575, .565
D0, D1, D2 = .535, 1.600, 2.575              # the lines between fender, front door, rear door and quarter
COWL, DECK0 = .55, 3.02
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
deck = curve([(2.85,1.020),(3.05,1.008),(3.25,.998),(3.50,.992),(3.68,.993),(3.80,.993)])
belt = curve([(.40,.888),(.60,.895),(1.10,.909),(1.60,.923),(2.10,.938),(2.55,.955),(2.90,.970),(3.30,.975)])
roof = curve([(.94,1.342),(1.08,1.374),(1.30,1.393),(1.62,1.403),(1.95,1.396),(2.22,1.372),(2.44,1.334)])
EF, ER, PF, PR = .54, .30, 2.9, 3.2          # how far back the corners reach, and how square they are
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
        s.inn = IN = lies(s.X, s.nx); s.k = lerp(IN, lerp(.056, IN, smooth(2.55, 3.05, s.X)), smooth(.10, .56, s.X)); s.end = y is not None
    def at(s, z, more=0.):
        lo = LOW(min(z, .72)); lo = lo if z < .60 else 0.; t = max(0, min(1, (z-(s.h-.20))/.20)); i = lo+s.k*t**2.3+more; return (s.X+s.nx*i, s.sd*(s.Y+s.ny*i), z)
def skin(x, z, sd=1): c = Col(x=x); c.sd = sd; return c.at(z)
def arch(cx, r=AR):
    def f(x): d = abs(x-cx); return SILL if d >= r else max(SILL, R+math.sqrt(r*r-d*d))
    return f
# ---- hood and trunk lid: where they meet the fenders
hood_y = curve([(-.80,.520),(-.5,.580),(-.1,.630),(.25,.662),(.60,.680)]); deck_y = curve([(2.86,.590),(3.05,.630),(3.40,.655),(3.72,.655)])
# ---- glass and roof
def cowl_x(y): return .335+.262*(abs(y)/.755)**2.2                          # the windshield begins here: it comes far out over the hood in the middle
def back_x(y): return 3.085-.125*(abs(y)/.62)**2.2
YB, YT, YR, YD_ = .757, .592, .548, .640      # half its width at the bottom and the top; the rear glass, top and bottom
def bump_r(x): return BUMP_R                 # the top of the rear bumper: level
def foot_r(x): return lerp(.262, .332, max(0, min(1, (x-3.02)/.80)))        # its bottom climbs towards the back
def foot_f(x): return .232
# the window line: one arch from the mirror to the rear pillar. Heights by x
TOP = curve([(.560,.899),(.700,1.031),(.850,1.155),(1.000,1.225),(1.150,1.262),(1.300,1.284),(1.460,1.296),(1.665,1.298),(1.880,1.288),(2.060,1.266),(2.200,1.226),(2.330,1.158),(2.430,1.078),(2.520,.962)])
def side_y(x, z):
    """The side of the cabin above the belt line, leaning in"""
    t = (z-belt(x))/(1.30-belt(x)); return lerp(plan(x)-.058, .628, t)+.022*math.sin(math.pi*max(0, min(1, t)))
LAMP0 = BUMP_F+.008                          # lamps and grille: one band, the same line along the bottom and along the top
def lamp_top(x): return BUMP_F+.114-.012*smooth(-.75, -.50, x)
