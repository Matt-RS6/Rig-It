"""Metal detecting and horseshoes: what is held and what stands about. -> rigit/person/rigit_tool_{detector,spade,shoe1}.mesh, rigit_{shoe1,shoe2,pit,dughole}.mesh, rigit_pastimes.material

    python3 build_pastimes.py            OgreXMLConverter on the path. What is held is modelled as in build_tools.py: x along the thumb, y the way the fingers point
"""
import math, os
import numpy as np
from build_person import V, oval, OUT, Piece
import build_cockpit
from build_cockpit import static, N
from build_tools import rod
build_cockpit.OUT = OUT
P_ = 'rigit_ps_'; ME, DK, RD, YE, WD, WH = (P_+n for n in ('metal', 'dark', 'red', 'yellow', 'wood', 'white')); SAND, SOIL, PLANK, S1, S2 = ('rigit_pt_'+n for n in ('sand', 'soil', 'plank', 'shoe1', 'shoe2'))
COL = {SAND: (.74, .65, .47), SOIL: (.27, .19, .12), PLANK: (.45, .35, .24), S1: (.30, .37, .46), S2: (.66, .33, .15)}
def materials():
    o = ['// tools/person/build_pastimes.py']
    for n, c in COL.items(): c = '%.3f %.3f %.3f' % c; o += [f'material {n}', '{', '  technique', '  {', '    pass', '    {', f'      ambient {c}', f'      diffuse {c}', '    }', '  }', '}']
    open(os.path.join(OUT, 'rigit_pastimes.material'), 'w').write('\n'.join(o)+'\n')
def hoop(p, mat, c, n, r, w, t, k=18):
    """a flat ring: w half its width, t half its thickness, n which way it faces"""
    n = n/np.linalg.norm(n); a = np.cross(n, V(0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(n, a); f = lambda g, q, h: c+(a*math.cos(g)+b*math.sin(g))*q+n*h
    for i in range(k):
        g = [2*math.pi*i/k, 2*math.pi*(i+1)/k]; p.loft(mat, [[f(x, r-w, -t), f(x, r+w, -t), f(x, r+w, t), f(x, r-w, t)] for x in g], N, True, True, auto=True)
def beam(p, mat, a, b, w):
    """a square bar from a to b"""
    d = (b-a)/np.linalg.norm(b-a); s = np.cross(d, V(0, 1, .3)); s /= np.linalg.norm(s); u = np.cross(d, s); p.loft(mat, [[q-s*w-u*w, q+s*w-u*w, q+s*w+u*w, q-s*w+u*w] for q in (a, b)], N, True, True, auto=True)
def detector():
    """held like a fishing rod that points at the ground 4 ft ahead; the coil lies flat down there: UP is which way is up for the hand then"""
    UP = V(-.732, .505, .456); p = Piece(); L = 1.40; rod(p, DK, [(-.30, .010), (.16, .011)], 8); rod(p, ME, [(.16, .0095), (.80, .0095)], 8); rod(p, DK, [(.80, .0085), (L, .0085)], 8); rod(p, YE, [(.155, .013), (.175, .013)], 8)
    hoop(p, DK, V(L, 0, 0)+UP*.004, UP, .105, .022, .011); d = np.cross(UP, V(0, 0, 1)); d /= np.linalg.norm(d); [beam(p, DK, V(L, 0, 0)+UP*.006-q*.10, V(L, 0, 0)+UP*.006+q*.10, .008) for q in (d, np.cross(UP, d))]
    c = V(.10, 0, 0)+UP*.055; e = V(1, 0, 0); s = np.cross(e, UP); s /= np.linalg.norm(s); u = np.cross(s, e); f = lambda x, y, z: c+e*x+s*y+u*z          # the box with the needle, on top of the pole
    p.loft(YE, [[f(x, -.038, -.022), f(x, .038, -.022), f(x, .038, .022), f(x, -.038, .022)] for x in (-.055, .055)], N, True, True, auto=True); p.loft(WH, [[f(x, -.030, .0225), f(x, .030, .0225), f(x, .030, .0245), f(x, -.030, .0245)] for x in (-.036, .040)], N, True, True, auto=True); beam(p, RD, f(-.030, 0, .026), f(.028, .012, .026), .0018)
    p.loft(DK, [[f(x, -.040, -.075), f(x, .040, -.075), f(x, .040, -.055), f(x, -.040, -.055)] for x in (-.44, -.34)], N, True, True, auto=True); static(p, 'rigit_tool_detector.mesh')          # where the arm lies
def spade():
    """a small one, the blade comes out below the little finger"""
    p = Piece(); rod(p, WD, [(-.055, .015), (.060, .014), (.072, .010)], 10); rod(p, ME, [(-.130, .008), (-.050, .010)], 8); Q = [(-.115, .020), (-.150, .040), (-.250, .036), (-.300, .006)]
    p.loft(ME, [[V(x, -w, -.004), V(x, w, -.004), V(x, w, .002), V(x, -w, .002)] for x, w in Q], N, True, True, auto=True); static(p, 'rigit_tool_spade.mesh')
U = [(.095, .052), (.030, .078), (-.035, .068), (-.080, .036), (-.094, .0)]; U += [(x, -z) for x, z in U[-2::-1]]          # the middle of the iron, seen from above, the opening towards +x. The same numbers as SHOE_X, SHOE_Z in rigit_horseshoe.as
def shoe(name, mat, put, held=False):
    p = Piece(); W = .0115; h = .009
    n = []
    for i, (x, z) in enumerate(U): a = V(*U[max(0, i-1)], 0); b = V(*U[min(len(U)-1, i+1)], 0); d = (b-a)/np.linalg.norm(b-a); n.append((-d[1], d[0]))
    for i in range(len(U)-1):
        p.loft(mat, [[put(U[k][0]+n[k][0]*s*W, y, U[k][1]+n[k][1]*s*W) for s, y in ((-1, -h), (1, -h), (1, h), (-1, h))] for k in (i, i+1)], N, i == 0, i == len(U)-2, auto=True)
    for i in (0, len(U)-1): x, z = U[i]; p.loft(mat, [[put(x+a, y, z+b) for a, b in ((-.012, -.010), (.004, -.010), (.004, .010), (-.012, .010))] for y in (h, h+.008)], N, True, True, auto=True)          # the calks
    p.loft(mat, [[put(-.094+a, y, b) for a, b in ((-.010, -.022), (.004, -.022), (.004, .022), (-.010, .022))] for y in (h, h+.008)], N, True, True, auto=True); static(p, name)
def pit():
    """x along the court, towards the other one. 3 by 6 ft of sand in a frame, the stake in the middle, boards to stand on at both sides, and the plank that stops what flies too far"""
    p = Piece(); B = lambda m, a, b: p.box(m, V(*a), V(*b), N); B(SAND, (-.90, -.40, -.46), (.90, .030, .46)); [B(PLANK, (-.95, -.40, g*.51-.05), (.95, .075, g*.51+.05)) for g in (-1, 1)]; [B(PLANK, (g*.92-.05, -.40, -.56), (g*.92+.05, .080, .56)) for g in (-1, 1)]
    for g in (-1, 1): [B(PLANK, (-.92, -.40, g*(.62+.135*k)-.062), (.92, .035-.003*(k % 2), g*(.62+.135*k)+.062)) for k in range(4)]
    B(PLANK, (-1.24, -.40, -.60), (-1.19, .30, .60)); [B(PLANK, (-1.29, -.40, g*.50-.04), (-1.24, .34, g*.50+.04)) for g in (-1, 1)]
    p.loft(ME, [oval(V(0, y, 0), V(0, 0, 1), V(1, 0, 0), .0135, .0135, 10, 2.) for y in (0., .30)], N, True, True, auto=True); p.loft(RD, [oval(V(0, y, 0), V(0, 0, 1), V(1, 0, 0), .0140, .0140, 10, 2.) for y in (.30, .381)], N, True, True, auto=True); static(p, 'rigit_pit.mesh')
def dughole():
    p = Piece(); r = np.random.default_rng(4); K = 11; k1 = r.uniform(.85, 1.2, K); k2 = r.uniform(.7, 1.3, K); ring = lambda R, y, k, h=None: [V(R*k[i]*math.sin(2*math.pi*i/K), y*(h[i] if h is not None else 1.), R*k[i]*math.cos(2*math.pi*i/K)) for i in range(K)]
    p.loft(SOIL, [ring(.235, -.05, k1), ring(.175, .040, k1, k2), ring(.115, .050, k1, k2)], N, True, False, auto=True); p.loft(DK, [ring(.02, .008, k1), ring(.080, .012, k1), ring(.118, .046, k1, k2)][::-1], N, False, True); p.q = [(m, P[::-1], w[::-1]) if m == DK else (m, P, w) for m, P, w in p.q]; static(p, 'rigit_dughole.mesh')
if __name__ == '__main__':
    materials(); detector(); spade(); pit(); dughole(); shoe('rigit_shoe1.mesh', S1, lambda x, y, z: V(x, y, z)); shoe('rigit_shoe2.mesh', S2, lambda x, y, z: V(x, y, z)); shoe('rigit_tool_shoe1.mesh', S1, lambda x, y, z: V(x+.02, .070+z*1., y))
