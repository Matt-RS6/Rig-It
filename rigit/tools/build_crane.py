"""The rolling hoist of the junk yards (rigit_crane.as): a shop crane on casters. build_crane.py OUTDIR
rigit_crane.mesh: legs, mast and handle, seen from its lower corner like every item; its middle on the floor is at MID. rigit_crane_boom.mesh: from its pin along -x. rigit_crane_ram.mesh: one meter along +x, stretched between mast and boom."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_places import Mesh
P = lambda n: 'rigit_pl_'+n
def beam(m, mat, a, b, w, h, up=(0, 1, 0)):
    """a bar from a to b, w wide and h high"""
    cr = lambda u, v: (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); nm = lambda u: tuple(c/math.sqrt(sum(k*k for k in u)) for c in u); d = nm([q-p for p, q in zip(a, b)]); s = nm(cr(d, up)); t = cr(s, d)
    c = lambda p, i, j: tuple(p[k]+s[k]*i*w/2+t[k]*j*h/2 for k in range(3)); o = ((-1, -1), (1, -1), (1, 1), (-1, 1)); A, B = [c(a, *q) for q in o], [c(b, *q) for q in o]
    m.quad(mat, *A); m.quad(mat, *B[::-1])
    for k in range(4): l = (k+1) % 4; m.quad(mat, A[l], A[k], B[k], B[l])
def build(out):
    X0, X1, H, Z = -.90, .70, 1.42, .40; m = Mesh()
    for s in (-1, 1):
        beam(m, P('red'), (.58, .13, s*.26), (-.84, .11, s*.33), .07, .07); beam(m, P('red'), (.55, .17, s*.25), (.47, .95, s*.03), .045, .045)
        for x, z in ((-.80, .33), (.60, .35)): m.drum(P('dark'), s*z-.02, s*z+.02, 0, 0, 0) if False else None; m.box(P('dark'), x-.055, x+.055, 0, .10, s*z-.022, s*z+.022); m.box(P('steel'), x-.03, x+.03, .06, .10, s*z-.034, s*z+.034)
    m.box(P('red'), .52, .62, .10, .18, -.36, .36); m.box(P('red'), .42, .52, .12, H+.05, -.05, .05); m.box(P('dark'), .40, .54, H-.04, H+.09, -.075, .075)
    m.box(P('steel'), .52, .66, 1.00, 1.03, -.015, .015); m.box(P('steel'), .64, .68, .99, 1.03, -.24, .24); [m.box(P('dark'), .635, .685, .985, 1.035, *sorted((s*.15, s*.24))) for s in (-1, 1)]; m.box(P('yellow'), .415, .425, .70, .92, -.052, .052)
    m.sub = {k: ([((p[0]-X0, p[1], p[2]+Z), n, t) for p, n, t in v], f) for k, (v, f) in m.sub.items()}; m.write(os.path.join(out, 'rigit_crane.mesh'))
    b = Mesh(); b.box(P('red'), -1.02, .06, -.045, .045, -.045, .045); b.box(P('steel'), -1.40, -.90, -.032, .032, -.032, .032); b.box(P('yellow'), -1.06, -1.00, -.05, .05, -.05, .05); b.box(P('dark'), -1.42, -1.34, -.045, .045, -.045, .045); b.box(P('steel'), -1.395, -1.365, -.14, -.04, -.012, .012); b.write(os.path.join(out, 'rigit_crane_boom.mesh'))
    r = Mesh(); r.box(P('dark'), 0, .62, -.035, .035, -.035, .035); r.box(P('steel'), .60, 1., -.018, .018, -.018, .018); r.write(os.path.join(out, 'rigit_crane_ram.mesh'))
if __name__ == '__main__': build(sys.argv[1])
