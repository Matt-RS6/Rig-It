"""The Morizaki Kumo's lines. One surface for the whole body, and every panel is a piece cut out of it: two panels that meet share the
same edge, so there is nothing to gap. Our own design: a late 90s Japanese family car. Metres.

Coordinates as for the truck: x to the back with the front axle at 0, y to the right, z up (Blender). In the game: x, z, -y.
"""
import math
from bisect import bisect_left

WB, R, AR = 2.70, .322, .362                 # wheelbase, tyre radius (205/65 R15), wheel arch
NOSE, TAIL_, W = -.925, 3.88, .872           # ends of the body, half its width
SILL, DOOR_LO, BUMP_F, BUMP_R = .205, .300, .602, .640
COWL, DECK0 = .58, 3.10                      # where the hood ends and the trunk begins, at the sides
D0, D1, D2 = .455, 1.560, 2.50                # the lines between fender, front door, rear door and quarter
def lerp(a, b, t): return a+(b-a)*t
def frange(a, b, n): return [lerp(a, b, i/n) for i in range(n+1)]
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
hood = curve([(-.92,.700),(-.80,.757),(-.55,.815),(-.20,.878),(.15,.930),(.42,.964),(.66,.986)])        # its middle, seen from the side
deck = curve([(2.90,1.062),(3.12,1.062),(3.45,1.057),(3.72,1.048),(3.88,1.036)])
belt = curve([(.40,.905),(.80,.925),(1.60,.950),(2.40,.975),(3.0,1.000),(3.4,1.010)])
rail = curve([(1.22,1.262),(1.38,1.312),(1.66,1.346),(2.00,1.352),(2.33,1.332),(2.62,1.285)])          # the edge of the roof
roof = curve([(1.22,1.325),(1.38,1.368),(1.66,1.412),(2.00,1.425),(2.33,1.405),(2.62,1.345)])          # and its middle
EF, ER, PF, PR = .52, .30, 3.1, 3.3          # how far back the corners reach, and how square they are
def plan(x):
    """Half the width at x, where it is widest"""
    w = W-.018*max(0, (.9-x)/1.8)**2-.022*max(0, (x-1.9)/1.9)**2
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
LOW = curve([(.18,.085),(.205,.070),(.27,.034),(.36,.012),(.50,.0),(.62,.0),(.72,.006)])                     # how far the skin lies in at each height, below the shoulder
def smooth(a, b, x): t = max(0, min(1, (x-a)/(b-a))); return t*t*(3-2*t)
def hood_z(x, y): return hood(x)-.042*(abs(y)/.70)**2.2
def deck_z(x, y): return deck(x)-.036*(abs(y)/.66)**2.2
IN = .078                                    # the shoulder of hood and trunk lies this far in from the side
def lies(x, nx): return .078-(.040*max(0, -nx) if x > 3 else 0)
def shoulder(x, Y=None, nx=0., ny=-1.):
    """The height where the side becomes the top"""
    Y = plan(x) if Y is None else Y; IN = lies(x, nx); a, b = smooth(.22, .58, x), smooth(2.72, 3.06, x)
    f = hood_z(x+nx*IN, Y+ny*IN) if a < 1 else 0; r = deck_z(x+nx*IN, Y+ny*IN) if b > 0 else 0
    return lerp(lerp(f, belt(x), a), r, b) if a < 1 else lerp(belt(x), r, b)
class Col:
    """One upright line on the skin: at x on the side, or at y on the nose or the tail"""
    def __init__(s, x=None, y=None, front=True):
        s.X, s.Y, s.nx, s.ny = spot(x, None if y is None else abs(y), front); s.sd = -1 if y is not None and y < 0 else 1; s.h = shoulder(s.X, s.Y, s.nx, s.ny)
        s.inn = IN = lies(s.X, s.nx); s.k = lerp(IN, lerp(.052, IN, smooth(2.72, 3.06, s.X)), smooth(.22, .58, s.X)); s.end = y is not None
    def at(s, z, more=0.):
        lo = LOW(min(z, .72)); lo = lo if z < .60 else 0.; t = max(0, min(1, (z-(s.h-.17))/.17)); i = lo+s.k*t**2.4+more; return (s.X+s.nx*i, s.sd*(s.Y+s.ny*i), z)
def skin(x, z, sd=1): c = Col(x=x); c.sd = sd; return c.at(z)
def arch(cx, r=AR):
    def f(x): d = abs(x-cx); return SILL if d >= r else max(SILL, R+math.sqrt(r*r-d*d))
    return f
# ---- hood and trunk lid: where they meet the fenders
hood_y = curve([(-.80,.500),(-.5,.560),(0,.630),(.35,.668),(.66,.690)]); deck_y = curve([(2.86,.600),(3.12,.645),(3.55,.665),(3.84,.660)])
def cowl_x(y): return .505+.120*(abs(y)/.72)**2                          # the glass begins here
def back_x(y): return 3.135-.130*(abs(y)/.66)**2                          # and here the rear one ends
# ---- the greenhouse
def side_y(x, z):
    a, b = plan(x)-.052-.012, .588-.03*max(0, (x-2.18)/.5)**2-.02*max(0, (1.62-x)/.5)**2; t = (z-belt(x))/(rail(x)-belt(x)); return a+(b-a)*t+.018*math.sin(math.pi*max(0, min(1, t)))
C_LO, C_HI = 2.945, 2.585                      # the C pillar behind the little window

def bump_r(x): return lerp(.655, .630, max(0, min(1, (x-2.86)/.96)))      # the top of the rear bumper falls an inch from the wheel to the tail, and the strip on it follows
