#!/usr/bin/env python3
"""The animals: a body, a head that moves and legs that swing. All low poly, facing +x.  -> rigit/person/rigit_an_*.mesh, rigit_animals.material
and the places where head and legs hang on -> rigit/scripts/rigit_animals_at.as"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'person'))
import numpy as np
from build_person import V, oval, OUT, Piece
import build_cockpit
from build_cockpit import static, N
build_cockpit.OUT = OUT
Yx, Zx, Xx = V(0, 1, 0), V(0, 0, 1), V(1, 0, 0)
FUR = dict(tan=(150, 108, 66), brown=(92, 64, 40), white=(232, 226, 212), black=(30, 27, 25), red=(176, 84, 34), grey=(128, 122, 112), dgrey=(74, 70, 66), horn=(196, 178, 142), nose=(22, 19, 18), bronze=(84, 58, 38), wattle=(178, 40, 36), bear=(44, 34, 28), cream=(206, 182, 142))
def M(n): return 'rigit_an_'+n
def tube(p, mat, S, n=9, pw=2.):                          # S: x, y, z, up radius, side radius; across the way it goes
    C = [V(*s[:3]) for s in S]; R = []
    for i, s in enumerate(S):
        d = C[min(i+1, len(C)-1)]-C[max(i-1, 0)]; d = d/np.linalg.norm(d); side = Zx if abs(d[2]) < .9 else Yx; up = np.cross(side, d); up = up/np.linalg.norm(up); R.append(oval(C[i], up, side, s[3], s[4], n, pw))
    p.loft(M(mat), R, N, True, True, auto=True)
AT = []
def quad(name, fur, belly, L, S, h, leg, thick, neck, head, ears, tail, extra=None, sock=None, muzzle=None):
    """L body length, S its half height and half width, h height of the back, leg: length; neck: (dx, dy, r), head: (len, r)"""
    ry, rz = S; y = h-ry; b = Piece(); tube(b, fur, [(-L*.52, y+.10*ry, 0, ry*.45, rz*.45), (-L*.46, y+.04*ry, 0, ry*.82, rz*.86), (-L*.28, y, 0, ry*1.0, rz), (0, y-.03*ry, 0, ry*.94, rz*.98), (L*.28, y+.02*ry, 0, ry*1.04, rz*.95), (L*.46, y+.12*ry, 0, ry*.80, rz*.70), (L*.54, y+.22*ry, 0, ry*.45, rz*.40)])
    tube(b, belly, [(-L*.34, y-.42*ry, 0, ry*.62, rz*.62), (0, y-.42*ry, 0, ry*.60, rz*.66), (L*.32, y-.36*ry, 0, ry*.62, rz*.60)]); tx, ty, tr, tm = tail; tube(b, fur, [(-L*.50, y+.45*ry, 0, tr*.7, tr*.7), (-L*.52-tx*.5, y+.45*ry+ty*.5, 0, tr*1.1, tr*1.1), (-L*.52-tx, y+.45*ry+ty, 0, tr*.35, tr*.35)]); tube(b, tm, [(-L*.52-tx*.55, y+.36*ry+ty*.55, 0, tr*.9, tr*.95), (-L*.53-tx*1.02, y+.42*ry+ty*1.02, 0, tr*.3, tr*.3)]); static(b, f'rigit_an_{name}.mesh')
    nx, ny, nr = neck; hl, hr = head; p = Piece(); tube(p, fur, [(-.05*L, -.12*ry, 0, nr*1.35, nr*1.05), (nx*.5, ny*.5, 0, nr, nr*.80), (nx, ny, 0, nr*.86, nr*.72)]); tube(p, fur, [(nx-hr*.7, ny+hr*.25, 0, hr*.7, hr*.65), (nx+hr*.2, ny+hr*.35, 0, hr, hr*.92), (nx+hl*.45, ny+hr*.10, 0, hr*.70, hr*.62)]); mz = muzzle or fur; tube(p, mz, [(nx+hl*.40, ny+hr*.08, 0, hr*.68, hr*.60), (nx+hl*.92, ny-hr*.16, 0, hr*.42, hr*.40), (nx+hl, ny-hr*.18, 0, hr*.30, hr*.30)]); tube(p, 'nose', [(nx+hl*.97, ny-hr*.02, 0, hr*.18, hr*.22), (nx+hl*1.03, ny-hr*.04, 0, hr*.10, hr*.14)], 6)
    el, ew = ears
    for s in (-1, 1): tube(p, fur, [(nx+hr*.0, ny+hr*1.0, s*hr*.55, ew*.5, ew*.7), (nx-hr*.12, ny+hr*1.0+el*.55, s*(hr*.62+el*.25), ew*.35, ew), (nx-hr*.25, ny+hr*1.0+el, s*(hr*.70+el*.42), ew*.12, ew*.15)], 6); tube(p, 'nose', [(nx+hr*.42, ny+hr*.52, s*hr*.70, hr*.13, hr*.05), (nx+hr*.56, ny+hr*.50, s*hr*.68, hr*.11, hr*.05)], 6)
    if extra: extra(p, nx, ny, hr)
    static(p, f'rigit_an_{name}_h.mesh')
    for q, fr in (('f', 1), ('b', 0)):
        g = Piece(); t = thick; k = -.02 if fr else .05*leg; tube(g, fur, [(0, .22*leg, 0, t*1.9, t*1.25), (0, 0, 0, t*1.55, t*1.15), (-k, -.42*leg, 0, t*.95, t*.80)]); tube(g, sock or fur, [(-k, -.40*leg, 0, t*.95, t*.80), (-k*1.3 if fr else -k*1.1, -.90*leg, 0, t*.62, t*.60), (.005, -.97*leg, 0, t*.75, t*.70)]); tube(g, 'nose', [(.012, -.95*leg, 0, t*.85, t*.72), (.030, -1.0*leg, 0, t*.95, t*.78)], 7); static(g, f'rigit_an_{name}_{q}.mesh')
    AT.append((name, (L*.45, h-ry*.55, 0), (L*.34, leg, rz*.62), (-L*.38, leg, rz*.64), h, L))
def antlers(big):
    def f(p, nx, ny, hr):
        for s in (-1, 1):
            B = V(nx-.01, ny+hr*1.1, s*hr*.35); k = big
            if k < 1.3:
                P = [B, B+V(-.06, .12, s*.08)*k, B+V(-.03, .27, s*.17)*k, B+V(.08, .40, s*.19)*k, B+V(.20, .46, s*.14)*k]; tube(p, 'horn', [(*q, r*k, r*k) for q, r in zip(P, (.016, .014, .012, .010, .004))], 6)
                for i, d in ((1, V(.10, .10, 0)), (2, V(.02, .16, s*.02)), (3, V(.02, .15, s*.0))): a = P[i]; tube(p, 'horn', [(*a, .010*k, .010*k), (*(a+d*k), .003, .003)], 5)
            else:
                P = [B, B+V(-.02, .06, s*.16), B+V(-.02, .14, s*.34)]; tube(p, 'horn', [(*q, .024, .024) for q in P], 6); tube(p, 'horn', [(*(P[2]+V(-.16, .02, 0)), .03, .015), (*(P[2]+V(.0, .10, s*.10)), .16, .020), (*(P[2]+V(.05, .26, s*.20)), .13, .015)], 8)
                for d in (V(.20, .10, s*.02), V(.14, .30, s*.16), V(-.04, .38, s*.26)): tube(p, 'horn', [(*(P[2]+V(0, .08, s*.08)), .02, .02), (*(P[2]+d+V(0, .04, s*.06)), .005, .005)], 5)
    return f
def mask(p, nx, ny, hr): tube(p, 'black', [(nx+hr*.35, ny+hr*.46, -hr*.80, hr*.26, hr*.30), (nx+hr*.52, ny+hr*.46, 0, hr*.30, hr*.30), (nx+hr*.35, ny+hr*.46, hr*.80, hr*.26, hr*.30)], 7)
def turkey():
    b = Piece(); tube(b, 'bronze', [(-.26, .50, 0, .05, .06), (-.16, .47, 0, .13, .12), (.02, .44, 0, .17, .15), (.17, .47, 0, .11, .10), (.23, .52, 0, .05, .05)])
    for i in range(-4, 5): a = i*.24; tube(b, 'bronze' if i % 2 else 'brown', [(-.20, .52, 0, .02, .03), (-.30, .52+.30*np.cos(a), .32*np.sin(a), .012, .055), (-.32, .52+.36*np.cos(a), .38*np.sin(a), .008, .03)], 6); tube(b, 'cream', [(-.319, .52+.345*np.cos(a), .365*np.sin(a), .010, .034), (-.325, .52+.375*np.cos(a), .395*np.sin(a), .006, .02)], 6)
    static(b, 'rigit_an_turkey.mesh'); p = Piece(); tube(p, 'dgrey', [(-.03, -.04, 0, .05, .045), (.05, .12, 0, .026, .026), (.07, .24, 0, .024, .022)], 7); tube(p, 'wattle', [(.05, .25, 0, .030, .026), (.09, .27, 0, .030, .026), (.115, .265, 0, .016, .014)], 7); tube(p, 'cream', [(.11, .265, 0, .013, .012), (.155, .25, 0, .003, .003)], 5); tube(p, 'wattle', [(.105, .25, 0, .016, .012), (.112, .19, 0, .012, .009)], 5); static(p, 'rigit_an_turkey_h.mesh')
    g = Piece(); tube(g, 'bronze', [(0, .06, 0, .055, .045), (0, -.10, 0, .024, .022)], 7); tube(g, 'horn', [(0, -.09, 0, .011, .011), (-.01, -.30, 0, .010, .010)], 5); [tube(g, 'horn', [(-.01, -.305, 0, .010, .010), (.07, -.312, z, .006, .006)], 5) for z in (-.04, 0, .04)]; static(g, 'rigit_an_turkey_f.mesh'); AT.append(('turkey', (.17, .50, 0), (0., .32, .07), (0, 0, 0), .5, .5))
def main():
    quad('doe', 'tan', 'white', 1.05, (.21, .165), .98, .62, .042, (.26, .36, .085), (.25, .078), (.15, .045), (.12, -.10, .045, 'white'), muzzle='brown')
    quad('buck', 'brown', 'white', 1.20, (.24, .185), 1.08, .68, .047, (.28, .38, .11), (.28, .086), (.15, .045), (.13, -.10, .05, 'white'), antlers(1.), muzzle='dgrey')
    quad('moose', 'bear', 'brown', 2.05, (.42, .30), 1.95, 1.18, .075, (.42, .22, .20), (.62, .16), (.20, .06), (.08, -.10, .05, 'bear'), antlers(1.8), sock='grey', muzzle='brown')
    quad('fox', 'red', 'white', .58, (.095, .08), .40, .25, .021, (.10, .10, .055), (.17, .058), (.085, .034), (.40, -.10, .060, 'white'), sock='black', muzzle='white')
    quad('coyote', 'grey', 'cream', .78, (.13, .105), .60, .39, .028, (.15, .15, .070), (.22, .068), (.10, .038), (.34, -.20, .055, 'black'), muzzle='tan')
    quad('raccoon', 'grey', 'dgrey', .44, (.115, .105), .33, .17, .024, (.06, .05, .065), (.13, .062), (.045, .030), (.26, .00, .050, 'black'), mask, sock='black', muzzle='white')
    quad('bear', 'bear', 'bear', 1.35, (.33, .29), 1.02, .52, .092, (.22, .08, .19), (.36, .155), (.09, .06), (.04, -.05, .05, 'bear'), muzzle='tan')
    quad('rabbit', 'cream', 'white', .28, (.075, .065), .21, .09, .016, (.05, .05, .042), (.085, .040), (.115, .018), (.03, .01, .032, 'white'))
    turkey()
    open(os.path.join(OUT, 'rigit_animals.material'), 'w').write('// tools/animals/build_animals.py\n'+''.join('material %s\n{\n  technique\n  {\n    pass\n    {\n      ambient %.3f %.3f %.3f\n      diffuse %.3f %.3f %.3f\n    }\n  }\n}\n' % ((M(n),)+tuple(c/255 for c in v)*2) for n, v in FUR.items()))
    v = lambda q: 'vector3(%.3f, %.3f, %.3f)' % tuple(q)
    open(os.path.join(H, '..', '..', 'scripts', 'rigit_animals_at.as'), 'w').write('// Written by rigit/tools/animals/build_animals.py: where head, front and hind legs hang on\nconst array<string> AN_MESH = {%s};\nconst array<vector3> AN_HEAD = {%s}, AN_FORE = {%s}, AN_HIND = {%s};\nconst array<float> AN_TALL = {%s}, AN_LONG = {%s};\n' % (', '.join('"%s"' % a[0] for a in AT), *(', '.join(v(a[k]) for a in AT) for k in (1, 2, 3)), *(', '.join('%.2ff' % a[k] for a in AT) for k in (4, 5))))
main()
