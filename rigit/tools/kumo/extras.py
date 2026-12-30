"""The things of ../truck/cabin_mods.py in a Kumo: gauges, navigation, CB, antenna, loudspeaker, trim, headliners, stickers. build() adds them to body.parts; what depends on the body ends in its name."""
import math
import body as B, cabin as C, model as T, cabin_mods as M
from body import Soup, V, grid, frange, lerp, PA, BODY
from shape import *
DX = -.105                                    # the dash was moved this far forward after it was modelled (cabin.build)
from extras_at import POD, NAV
T.MATS.update(satin=(.50, .51, .53), piano=(.012, .012, .013))
TRIMS = {'trim_wood': C.WD, 'trim_silver': 'satin', 'trim_black': 'piano'}
def trim(part, m):
    s = Soup(); X = lambda z: C.STACK(z)+.0050+DX
    for y0, y1, z0, z1 in ((-.129, -.113, .580, .925), (.113, .129, .580, .925), (-.129, .129, .763, .774), (-.129, .129, .851, .861), (-.129, .129, .656, .671)): grid(s, [[(X(z), y, z) for z in frange(z0, z1, 4)] for y in (y0, y1)], m)
    grid(s, [[(V(C.dash_p(y, 7)).x+DX+.0055+(.0045 if 0 < k < 3 else 0), y, lerp(.795, .833, k/3)) for k in range(4)] for y in frange(.165, .690, 8)], m); s.to(part, solid=.004, face_dir=(1,0,0), smooth=True)
def build():
    S = M.shapes(T)
    if BODY == 'sedan':
        S.nav('nav', NAV); S.cb('cb', (.868, .285, .520)); S.pod('gauges', POD); [trim(p, m) for p, m in TRIMS.items()]
        xg = lambda z: lerp(.975, 1.000, (z-.66)/.14)+.0055+DX; S.stickers('stickers', lambda y, z: (xg(.712+z), .295+y*.92, .712+z), (1, 0, -.18)); S.horn('pa_horn', (-.36, .500, .700))
        a = B.skin(.42, .80, 1); q = B.belt(.45); S.antenna('antenna', (.44, a[1]-.085, q-.012), .24, 1.05)
    def P(u, v): k = lerp(-1, 1, v)*.985; return tuple(V(B.roof_p(lerp(B.head_x(k)+.03, B.tail_x(k)-.03, u), k))-V((0, 0, .036)))
    s = Soup(); S.smooth(s, P, PA, 6, 8); s.to('headliner_soft_'+BODY, smooth=True); n = max(3, round((B.tail_x(0)-B.head_x(0))/.15)); s = Soup(); S.quilt(s, P, PA, n, 8, .010); s.to('headliner_quilt_'+BODY)
