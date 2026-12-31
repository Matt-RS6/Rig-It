"""The dealers' buildings: a bright showroom behind glass for new cars, a tired hall with big windows for used ones.   python3 build_dealers.py <content/world>

Same frame as the shops in build_places.py: +x points out of the door to the road, y up, floor at y = 0.02. Cars stand where DEAL_SLOT in
scripts/rigit_dealers.as says, front axle there and nose to the glass. Out front are four places for what you bought or try out (DEAL_PAD)."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build_places import Mesh, odef, FLOOR
I = lambda n: 'rigit_lv_'+n; O = lambda n: 'rigit_lx_'+n; D = lambda n: 'rigit_dl_'+n
GLASS = 'rigit_dl_glass'
MAT = dict(tile=((.80, .81, .82), .30, .12, .56), tile2=((.70, .71, .73), .30, .12, .54), worn=((.52, .50, .46), .30, .12, .50), stain=((.34, .32, .30), .30, .12, .46), panel=((.50, .34, .20), .30, .10, .48), old=((.80, .75, .62), .30, .10, .55), shabby=((.66, .62, .54), .30, .10, .50), carpet=((.22, .30, .42), .3, .1, .6),
           white=((.90, .91, .92), 1, 1, .06), frame=((.20, .21, .23), 1, 1, .04), alu=((.66, .68, .70), 1, 1, .06), brick=((.50, .26, .20), 1, 1, .04), tin=((.62, .60, .54), 1, 1, .05), rust=((.46, .30, .22), 1, 1, .04), line=((.86, .86, .82), 1, 1, .10), redband=((.66, .14, .11), 1, 1, .12), blueband=((.12, .22, .44), 1, 1, .12), yellowband=((.90, .70, .14), 1, 1, .12), greenband=((.14, .42, .24), 1, 1, .12), orangeband=((.90, .44, .12), 1, 1, .12))
def materials(out):
    M = []
    for n, (c, a, d, g) in MAT.items(): f = lambda k: ' '.join('%.3f' % (v*k) for v in c); M.append(f'material rigit_dl_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {f(a)}\n      diffuse {f(d)}\n      emissive {f(g)}\n    }}\n  }}\n}}\n')
    M.append('material rigit_dl_glass\n{\n  technique\n  {\n    pass\n    {\n      ambient .55 .66 .72 .16\n      diffuse .55 .66 .72 .16\n      specular .6 .6 .6 .3 50\n      scene_blend alpha_blend\n      depth_write off\n      cull_hardware none\n    }\n  }\n}\n')
    open(os.path.join(out, 'rigit_dealers.material'), 'w').write('\n'.join(M))
class House:
    def __init__(s): s.m = Mesh(); s.C = []
    def box(s, mat, *b): s.m.box(mat, *b)
    def sol(s, mat, *b): s.m.box(mat, *b); s.C.append(b)
    def pane(s, x, y0, y1, z0, z1): s.m.quad(GLASS, (x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1))
    def side_pane(s, z, y0, y1, x0, x1): s.m.quad(GLASS, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
    def sign(s, tex, x, y, z, w):            # flat on the front, two and two thirds as wide as high
        s.box(D('frame'), x, x+.12, y-w*.1875-.06, y+w*.1875+.06, z-w/2-.06, z+w/2+.06); s.box(tex, x+.12, x+.135, y-w*.1875, y+w*.1875, z-w/2, z+w/2)
    def pole(s, tex, x, z, post):
        for q in (z-1.35, z+1.35): s.sol(post, x-.09, x+.09, 0, 5.2, q-.09, q+.09)
        s.box(D('frame'), x-.12, x+.12, 3.95, 5.65, z-2.15, z+2.15); s.box(tex, x+.12, x+.135, 4.03, 5.57, z-2.06, z+2.06); s.box(tex, x-.135, x-.12, 4.03, 5.57, z-2.06, z+2.06)
    def yard(s, X1, Z, far):
        s.box(O('asphalt'), X1, far, -.4, FLOOR, -Z, Z); s.C.append((X1, far, -.4, FLOOR, -Z, Z))
        for z in (-12.2, -8.6, -5.0, 5.0, 8.6, 12.2): s.box(D('line'), 13.2, 18.8, FLOOR, FLOOR+.008, z-.05, z+.05)
    def desk(s, x, z, turned=1):
        s.sol(I('wood'), x-.45, x+.45, .72, .78, z-.85, z+.85); s.sol(I('dark'), x-.40, x+.40, .02, .72, z-.80, z-.72); s.sol(I('dark'), x-.40, x+.40, .02, .72, z+.72, z+.80); s.box(I('dark'), x-turned*.30-.02, x-turned*.30+.02, .84, 1.20, z-.30, z+.24); s.box(I('screen'), *sorted((x-turned*.32, x-turned*.33)), .88, 1.17, z-.26, z+.20); s.box(I('paper'), x+.05, x+.30, .78, .785, z+.35, z+.60)
        for q in (x-turned*1.0, x+turned*.95): s.sol(I('dark'), q-.24, q+.24, .42, .50, z-.24, z+.24); s.box(I('steel'), q-.03, q+.03, .02, .42, z-.03, z+.03); b = q-turned*.24 if q == x-turned*1.0 else q+turned*.24; s.box(I('dark'), b-.03, b+.03, .50, 1.0, z-.22, z+.22)
    def plant(s, x, z):
        s.sol(I('white'), x-.18, x+.18, .02, .42, z-.18, z+.18)
        for a in range(7): t = a*.9; s.box(I('green'), *sorted((x, x+.32*math.cos(t))), .42+.07*a, .50+.09*a, *sorted((z, z+.32*math.sin(t)))) if abs(math.cos(t)) > .1 and abs(math.sin(t)) > .1 else None
    def write(s, out, n): s.m.write(os.path.join(out, n+'.mesh')); odef(os.path.join(out, n+'.odef'), n+'.mesh', s.C)
def showroom(out, name, tex, band):
    h = House(); X0, X1, Z, H, T = -9., 9., 15., 5.2, .3; e = .012; G = 1.35; gh = 2.75; top = 4.1
    h.sol(D('tile'), X0, X1, -.4, FLOOR, -Z, Z)
    for i in range(6):
        for k in range(10):
            if (i+k) % 2: h.box(D('tile2'), X0+i*3, X0+i*3+3, FLOOR, FLOOR+.003, -Z+k*3, -Z+k*3+3)
    h.yard(X1, Z+T, 24.); h.box(O('concrete'), X1, X1+2.2, FLOOR, FLOOR+.012, -Z-T, Z+T)
    # walls: the back is closed, the front and the first ten feet of both sides are glass
    h.sol(D('white'), X0-T, X0, 0, H, -Z-T, Z+T); S = 3.6
    for sz in (-1, 1):
        z0, z1 = sorted((sz*Z, sz*(Z+T))); h.sol(D('white'), X0, S, 0, H, z0, z1); h.sol(D('white'), S, X1+T, top, H, z0, z1); h.sol(O('concrete'), S, X1+T, 0, .28, z0, z1); h.C.append((S, X1+T, 0, top, z0, z1)); h.side_pane(sz*(Z+T/2), .28, top, S, X1+T/2)
        for x in (S+.05, 6.4): h.box(D('frame'), x-.05, x+.05, .28, top, *sorted((sz*(Z+.08), sz*(Z+T-.08))))
        zz = [G+(Z-G)*k/5 for k in range(6)]; a, b = sorted((sz*G, sz*(Z+T))); h.sol(O('concrete'), X1, X1+T, 0, .28, a, b); h.C.append((X1, X1+T, 0, top, a, b)); h.pane(X1+T/2, .28, top, sz*G, sz*(Z+T/2))
        for z in zz[1:-1]: h.box(D('frame'), X1+.06, X1+T-.06, .28, top, sz*z-.05, sz*z+.05)
        h.box(D('frame'), X1+.04, X1+T-.04, 0, top, *sorted((sz*G, sz*(G+.12)))); h.box(D('frame'), X1-.02, X1+T+.02, 0, H, *sorted((sz*(Z-.02), sz*(Z+T+.03))))
        h.box(GLASS, *sorted((X1+.10, X1+.12)), .10, gh, *sorted((sz*(G+.10), sz*(G+1.25)))); h.box(D('frame'), X1+.08, X1+.14, .9, 1.0, *sorted((sz*(G+.10), sz*(G+1.25))))            # the doors slid open
    h.box(D('frame'), X1+.04, X1+T-.04, gh, gh+.12, -G, G); h.pane(X1+T/2, gh+.12, top, -G, G); h.C.append((X1, X1+T, gh, top, -G, G)); h.box(D('frame'), X1+.05, X1+T-.05, 2.70, 2.76, -Z, -G); h.box(D('frame'), X1+.05, X1+T-.05, 2.70, 2.76, G, Z)
    h.sol(D('white'), X1, X1+T, top, H, -Z-T, Z+T); h.box(D(band), X1+T, X1+T+.05, top+.05, top+.30, -Z-T, Z+T); h.sol(O('roof'), X0-.6, X1+2.4, H, H+.35, -Z-.8, Z+.8); h.box(D(band), X1+2.4, X1+2.46, H-.02, H+.37, -Z-.8, Z+.8)
    for z in (-Z+.4, -5.2, 5.2, Z-.4): h.sol(D('alu'), X1+2.0, X1+2.2, 0, H, z-.10, z+.10)
    h.sign(tex, X1+2.46, H+.95, 0, 6.4); [h.box(D('frame'), X1+1.9, X1+2.4, H+.3, H+1.6, z-.05, z+.05) for z in (-2.4, 2.4)]; h.pole(tex, 22.6, 12.6, D('alu'))
    # inside
    h.box(I('wall'), X0, X0+e, .02, H, -Z, Z); [h.box(I('wall'), X0, S, .02, H, *sorted((sz*Z, sz*(Z-e)))) for sz in (-1, 1)]; [h.box(I('wall'), S, X1, top, H, *sorted((sz*Z, sz*(Z-e)))) for sz in (-1, 1)]; h.box(I('wall'), X1-e, X1, top, H, -Z, Z); h.box(I('ceiling'), X0, X1, H-e, H, -Z, Z); c = dict(redband='red', blueband='blue')[band]; h.box(I(c), X0+e, X0+e+.01, 3.3, 3.75, -Z, Z)
    for z in range(-12, 13, 4):
        for x in (-6., 0., 6.): h.box(I('steel'), x-1.3, x+1.3, H-.10, H-.03, z-.32, z+.32); h.box('rigit_lv_lamp', x-1.2, x+1.2, H-.13, H-.09, z-.25, z+.25)
    h.box(I('dark'), X0+e, X0+.06, 1.45, 3.05, -3.1, 3.1); h.box(tex, X0+.06, X0+.075, 1.55, 2.95, -1.87, 1.87)
    # reception, three desks, a corner to wait in, tires and wheels on the wall
    h.sol(I('white'), -5.6, -4.9, .02, 1.05, -1.6, 1.6); h.box(I(c), -4.9, -4.885, .55, .75, -1.6, 1.6); h.sol(I('wood'), -5.7, -4.8, 1.05, 1.10, -1.7, 1.7); h.box(I('dark'), -5.45, -5.40, 1.14, 1.50, -.9, -.3); h.box(I('screen'), -5.46, -5.45, 1.17, 1.47, -.86, -.34)
    for z in (4.6, 8.2, 11.8): h.desk(-5.6, z)
    h.box(D('carpet'), -7.6, -3.6, FLOOR+.003, FLOOR+.012, 2.9, 13.6)
    for z in (3.3, 6.4, 10.0, 13.5): h.sol(I('steel'), -7.8, -3.6, .02, .06, z-.02, z+.02) if False else None
    for x in (-8.6, ): h.sol(I(c), x, x+.75, .02, .46, 13.0, 14.7); h.box(I(c), x, x+.2, .46, .92, 13.0, 14.7)
    h.plant(-8.4, 2.3); h.plant(-8.4, -2.4); h.plant(8.2, 14.3); h.plant(8.2, -14.3)
    for k in range(4): z = -13.9+k*1.05; h.m.drum(I('dark'), X0+.05, X0+.30, 1.9, z, .36, 18); h.m.drum(I('steel'), X0+.28, X0+.32, 1.9, z, .23, 14)
    # the one in the middle of the left half stands on a low round stage
    n = 28; cx, cz, r = -3.6, -9.2, 3.1
    for i in range(n): a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; p = lambda t, q, y: (cx+q*math.cos(t), y, cz+q*math.sin(t)); h.m.quad(I('dark'), p(a, r, FLOOR), p(a, r, .10), p(b, r, .10), p(b, r, FLOOR)); h.m.quad(I('steel'), p(b, r, .10), p(a, r, .10), p(a, .01, .10), p(b, .01, .10))
    h.C.append((cx-2.6, cx+2.6, .02, .10, cz-1.6, cz+1.6)); h.write(out, name)
def hall(out, name, tex, band):
    h = House(); X0, X1, Z, H, T = -9., 9., 13., 4.6, .3; e = .012; G = 1.5; gh = 2.6; top = 3.5
    h.sol(D('worn'), X0, X1, -.4, FLOOR, -Z, Z); [h.box(D('stain'), x, x+a, FLOOR, FLOOR+.003, z, z+b) for x, z, a, b in ((3.1, -9.6, 1.1, .8), (5.9, -4.9, .7, .9), (4.4, 4.0, 1.4, .6), (-4.8, -8.4, .9, 1.2), (6.4, 9.1, .6, .6), (-1.2, .6, .8, .5))]
    h.yard(X1, Z+T, 24.)
    h.sol(D('tin'), X0-T, X0, 0, H, -Z-T, Z+T)
    for sz in (-1, 1):
        z0, z1 = sorted((sz*Z, sz*(Z+T))); h.sol(D('tin'), X0, X1+T, 1.0, H, z0, z1); h.sol(D('brick'), X0-T, X1+T, 0, 1.0, *sorted((sz*Z, sz*(Z+T+.04)))); [h.box(D('rust'), x, x+w, 1.0, y, *sorted((sz*(Z+T), sz*(Z+T+.01)))) for x, w, y in ((-6.2, .5, 2.1), (1.0, .4, 1.7), (5.5, .7, 2.4))]
        W = [(G+.55, 4.9), (5.35, 8.6), (9.05, 12.45)]; h.sol(D('brick'), X1, X1+T+.04, 0, .85, *sorted((sz*G, sz*(Z+T)))); h.C.append((X1, X1+T, 0, top, *sorted((sz*G, sz*(Z+T)))))
        for a, b in ((G, W[0][0]), (W[0][1], W[1][0]), (W[1][1], W[2][0]), (W[2][1], Z+T)): h.box(D('tin'), X1, X1+T, .85, top, *sorted((sz*a, sz*b)))
        for a, b in W:
            h.pane(X1+T/2, .85, top, sz*a, sz*b); h.box(D(band), X1-.01, X1+T+.06, .80, .90, *sorted((sz*a, sz*b)))
            for k in (1, 2): z = sz*(a+(b-a)*k/3); h.box(D('frame'), X1+.10, X1+T-.10, .85, top, z-.025, z+.025)
            h.box(D('frame'), X1+.10, X1+T-.10, 2.45, 2.50, *sorted((sz*a, sz*b)))
        h.box(D(band), X1, X1+T+.05, 0, gh, *sorted((sz*G, sz*(G+.14)))); h.box(D(band), X1-.95, X1-.02, .02, gh-.05, *sorted((sz*(G+.02), sz*(G+.07))))            # the doors, propped open
    h.box(D('tin'), X1, X1+T, gh, top, -G, G); h.C.append((X1, X1+T, gh, top, -G, G)); h.sol(D('tin'), X1, X1+T, top, H, -Z-T, Z+T); h.box(D(band), X1+T, X1+T+.04, top+.10, top+.35, -Z-T, Z+T)
    h.sol(O('roof'), X0-.5, X1+.9, H, H+.25, -Z-.7, Z+.7); h.sign(tex, X1+.92, H+1.35, 0, 6.6); [h.box(D('frame'), X1+.4, X1+.92, H+.2, H+2.4, z-.06, z+.06) for z in (-2.6, 2.6)]; h.pole(tex, 22.6, 10.6, D('rust'))
    # inside: painted long ago, wood paneling as high as you reach
    h.box(D('old'), X0, X0+e, 1.2, H, -Z, Z); h.box(D('panel'), X0, X0+e+.01, .02, 1.2, -Z, Z); h.box(I('dark'), X0, X0+e+.02, 1.18, 1.24, -Z, Z)
    for sz in (-1, 1): h.box(D('old'), X0, X1, 1.2, H, *sorted((sz*Z, sz*(Z-e)))); h.box(D('panel'), X0, X1, .02, 1.2, *sorted((sz*Z, sz*(Z-e-.01)))); h.box(D('old'), X1-e, X1, top, H, *sorted((0, sz*Z)))
    h.box(D('shabby'), X0, X1, H-e, H, -Z, Z); [h.box(I('dark'), X0, X1, H-.28, H-.03, z-.09, z+.09) for z in (-8.6, -3.0, 3.0, 8.6)]
    for z in (-10.4, -5.6, 0, 5.6, 10.4): h.box(I('steel'), -6.5, 6.5, H-.42, H-.36, z-.09, z+.09); [h.box('rigit_lv_lamp', x, x+2.6, H-.45, H-.42, z-.05, z+.05) for x in ((-6., -2., 2.) if z != 5.6 else (-6., 2.))]       # one tube is out, it always is
    # his office: two half walls and a window in the corner
    h.sol(D('panel'), -4.3, -4.2, .02, 1.1, 5.2, 13.); h.sol(D('panel'), -9., -6.4, .02, 1.1, 5.1, 5.2); h.box(GLASS, -4.26, -4.24, 1.1, 2.3, 5.2, 13.); h.box(D('panel'), -4.3, -4.2, 2.3, 2.42, 5.1, 13.); h.box(D('panel'), -9., -4.2, 2.3, 2.42, 5.1, 5.2); [h.box(D('panel'), x, x+.1, 1.1, 2.3, z, z+.1) for x, z in ((-4.3, 5.1), (-4.3, 9.), (-6.5, 5.1))]; h.C.append((-4.3, -4.2, 0, 2.4, 5.2, 13.))
    h.desk(-6.7, 9.4); h.sol(I('steel'), -8.9, -8.3, .02, 1.35, 11.6, 12.8); [h.box(I('dark'), -8.30, -8.29, .1+k*.33, .12+k*.33, 11.7, 12.7) for k in range(4)]; h.sol(I('wood'), -8.95, -8.45, .02, .9, 6.0, 7.2); h.box(I('dark'), -8.85, -8.6, .9, 1.28, 6.3, 6.6); h.box(I('red'), -8.8, -8.65, .9, 1.0, 6.75, 6.87); [h.box(I(q), -8.98, -8.975, 1.5+.42*(k//3), 1.8+.42*(k//3), 8.0+(k % 3)*.5, 8.36+(k % 3)*.5) for k, q in enumerate(('paper', 'yellow', 'paper', 'white', 'paper', 'orange'))]
    # tires, a drum, hubcaps on the wall, strings of flags
    for x, z, n in ((-8.3, -11.9, 4), (-7.5, -12.2, 3), (-8.4, -11.0, 2)):
        for k in range(n):
            for i in range(12): a, b = 2*math.pi*i/12, 2*math.pi*(i+1)/12; y = .02+.21*k; p = lambda t, r, y_: (x+r*math.cos(t), y_, z+r*math.sin(t)); h.m.quad(I('dark'), p(a, .34, y), p(a, .34, y+.19), p(b, .34, y+.19), p(b, .34, y)); h.m.quad(I('black'), p(b, .34, y+.19), p(a, .34, y+.19), p(a, .17, y+.17), p(b, .17, y+.17))
    h.C.append((-8.8, -7.1, 0, .9, -12.6, -10.6)); [h.m.drum(I('steel'), X0+.02, X0+.06, 2.0+.5*(k % 2), -8.6+k*.62, .20, 14) for k in range(9)]
    C = ('red', 'yellow', 'blue', 'white', 'green', 'orange')
    for z in (-9.6, -4.2, 4.2, 9.6):
        for k in range(24): t = k/24; x = lerp_(-8.6, 8.8, t); y = 3.95-.55*math.sin(math.pi*((t*3) % 1)); h.box(I(C[k % 6]), x, x+.34, y-.34, y, z-.006, z+.006); h.box(I('dark'), x, x+.72, y, y+.015, z-.006, z+.006)
    h.write(out, name)
lerp_ = lambda a, b, t: a+(b-a)*t
def build(out):
    materials(out); showroom(out, 'rigit_deal_s', 'rigit_sign_dealer', 'redband'); showroom(out, 'rigit_deal_m', 'rigit_sign_dealer_m', 'blueband')
    for i, b in enumerate(('redband', 'yellowband', 'greenband', 'orangeband')): hall(out, f'rigit_deal_u{i}', f'rigit_sign_dealer_u{i}', b)
if __name__ == '__main__': build(sys.argv[1])
