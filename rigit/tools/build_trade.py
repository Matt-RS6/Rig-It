#!/usr/bin/env python3
"""The dealer's sign and desk, put up by rigit_trade.as.  build_trade.py <out>"""
import os, sys
from build_places import Mesh, sign
def build(out):
    sign(os.path.join(out, 'rigit_sign_dealer.png'), ['SOLIDE SALES', 'NEW & USED'], (156, 38, 32), (250, 244, 226), (512, 192))
    open(os.path.join(out, 'rigit_trade.material'), 'w').write('material rigit_sign_dealer\n{\n  technique\n  {\n    pass\n    {\n      ambient 1 1 1\n      diffuse 1 1 1\n      emissive .25 .25 .25\n      texture_unit\n      {\n        texture rigit_sign_dealer.png\n      }\n    }\n  }\n}\n')
    m = Mesh(); st, wo, dk, wh = ('rigit_pl_'+n for n in ('steel', 'wood', 'dark', 'white'))
    for z in (-1.25, 1.25): m.box(st, -.07, .07, 0, 4.3, z-.07, z+.07)
    m.box(dk, -.35, .35, 0, .12, -1.5, 1.5); m.box(dk, -.10, .10, 2.75, 4.05, -1.75, 1.75)
    for x0, x1 in ((.10, .115), (-.115, -.10)): m.box('rigit_sign_dealer', x0, x1, 2.82, 3.98, -1.68, 1.68)
    m.box(wo, -1.75, -1.10, .72, .78, -.55, .85); m.box(dk, -1.70, -1.15, 0, .72, -.50, -.44); m.box(dk, -1.70, -1.15, 0, .72, .74, .80); m.box(wh, -1.55, -1.33, .78, .79, .10, .40)
    m.write(os.path.join(out, 'rigit_dealer.mesh'))
def yard(out):
    sign(os.path.join(out, 'rigit_sign_yard.png'), ['SALVAGE YARD', 'PULL IT, PAY IT'], (214, 160, 34), (28, 26, 22), (512, 192))
    f = os.path.join(out, 'rigit_trade.material'); s = open(f).read(); open(f, 'w').write(s+s.replace('rigit_sign_dealer', 'rigit_sign_yard'))
    m = Mesh(); st, wo, dk, wh = ('rigit_pl_'+n for n in ('steel', 'wood', 'dark', 'white'))
    for z in (-1.35, 1.35): m.box(wo, -.09, .09, 0, 3.9, z-.09, z+.09)
    m.box(dk, -.07, .07, 2.70, 4.00, -1.75, 1.75)
    for x0, x1 in ((.07, .085), (-.085, -.07)): m.box('rigit_sign_yard', x0, x1, 2.77, 3.93, -1.68, 1.68)
    for z in (-.62, .42): m.box(dk, -1.75, -1.15, 0, .74, z, z+.24)                       # a door on two drums is a counter
    m.box(wo, -1.85, -1.05, .74, .79, -.85, 1.05); m.box(st, -1.55, -1.25, .79, .97, .35, .70); m.box(wh, -1.6, -1.38, .79, .80, -.35, -.05)
    for x, z, n in ((.9, -1.9, 3), (1.6, -2.2, 2), (.8, 2.0, 2)):                          # old tires
        for k in range(n): m.box(dk, x-.34, x+.34, .20*k, .20*k+.18, z-.34, z+.34)
    m.write(os.path.join(out, 'rigit_yard.mesh'))
def hoop(out):
    """a hoop on a post, the board looks to -x like the row beside it; the ring stands 10 feet up"""
    import math
    m = Mesh(); st, wo, dk, wh, rd = ('rigit_pl_'+n for n in ('steel', 'wood', 'dark', 'white', 'red'))
    m.box(dk, -.35, .35, 0, .10, -.35, .35); m.box(st, -.07, .07, .1, 3.3, -.07, .07); m.box(st, -.70, .0, 3.20, 3.30, -.05, .05)
    m.box(wh, -.76, -.70, 2.90, 4.00, -.90, .90); m.box(rd, -.768, -.76, 3.05, 3.10, -.30, .30); m.box(rd, -.768, -.76, 3.50, 3.55, -.30, .30); [m.box(rd, -.768, -.76, 3.05, 3.55, z-.025, z+.025) for z in (-.30, .30)]
    for k in range(14):
        a, b = 2*math.pi*k/14, 2*math.pi*(k+1)/14; x, z = -1.15+.23*math.cos((a+b)/2), .23*math.sin((a+b)/2); m.box(rd, x-.036, x+.036, 3.035, 3.065, z-.036, z+.036)
        for j in range(3): r = .21-.035*j; x, z = -1.15+r*math.cos(a+j*.22), r*math.sin(a+j*.22); m.box(wh, x-.009, x+.009, 3.03-.13*(j+1), 3.03-.13*j, z-.009, z+.009)
    m.box(rd, -.92, -.70, 3.03, 3.06, -.03, .03); m.write(os.path.join(out, 'rigit_hoop.mesh'))
def lots(out):
    """what stands on the other dealers' lots (rigit_dealers.as): signs, a canopy over every new one, pennants over every used one"""
    import math
    f = os.path.join(out, 'rigit_trade.material'); base = open(f).read(); one = base[:base.index('material rigit_sign_yard')] if 'rigit_sign_yard' in base else base; more = ''
    st, wo, dk, wh, rd, bl, ye, gl = ('rigit_pl_'+n for n in ('steel', 'wood', 'dark', 'white', 'red', 'blue', 'yellow', 'floor')); gl = 'rigit_it_glow'
    def board(name, lines, bg, fg, frame, lamps=False):
        nonlocal more
        sign(os.path.join(out, f'rigit_sign_{name}.png'), lines, bg, fg, (512, 192)); more += one.replace('rigit_sign_dealer', 'rigit_sign_'+name); m = Mesh(); X = f'rigit_sign_{name}'
        for z in (-1.35, 1.35): m.box(frame, -.08, .08, 0, 4.6, z-.08, z+.08)
        m.box(dk, -.40, .40, 0, .12, -1.7, 1.7); m.box(dk, -.10, .10, 2.90, 4.30, -1.95, 1.95)
        for x0, x1 in ((.10, .115), (-.115, -.10)): m.box(X, x0, x1, 2.97, 4.23, -1.88, 1.88)
        if lamps:
            for k in range(14): z = -1.95+k*.3; [m.box(gl, -.13, .13, y, y+.07, z-.035, z+.035) for y in (4.32, 2.81)]
        m.box(wo, -1.75, -1.10, .72, .78, -.55, .85); m.box(dk, -1.70, -1.15, 0, .72, -.50, -.44); m.box(dk, -1.70, -1.15, 0, .72, .74, .80); m.box(wh, -1.55, -1.33, .78, .79, .10, .40); return m
    m = board('dealer_m', ['MORIZAKI', 'NEW KUMO IN STOCK'], (24, 44, 84), (240, 242, 246), st)
    # three clouds over a line, like on the car
    for y, z, r in ((4.62, 0, .20), (4.55, -.26, .14), (4.55, .26, .14)): m.drum(wh, -.05, .05, y, z, r, 14)
    m.box(wh, -.05, .05, 4.36, 4.44, -.42, .42); m.write(os.path.join(out, 'rigit_dealer_m.mesh'))
    for i, (L, bg, fg) in enumerate(((["BIG DON'S", 'USED CARS'], (206, 44, 30), (255, 226, 60)), (['HONEST ED', 'AUTO BARN'], (250, 206, 40), (150, 24, 20)), (['CASH ONLY', "CARL'S"], (30, 96, 52), (255, 240, 170)), (["UNCLE RICK'S", 'WHEELS'], (232, 110, 24), (255, 255, 255)))): board('dealer_u%d' % i, L, bg, fg, wo, True).write(os.path.join(out, f'rigit_dealer_u{i}.mesh'))
    for k, c in (('s', rd), ('m', bl)):                      # the canopies stand side by side, 3.6 m apart
        m = Mesh(); m.box('rigit_pl_floor', -1.7, 5.1, -.35, .012, -1.8, 1.8); m.box(wh, -1.7, 5.1, 3.45, 3.60, -1.8, 1.8); m.box(c, -1.78, -1.70, 3.38, 3.74, -1.8, 1.8); m.box(c, 5.10, 5.18, 3.38, 3.74, -1.8, 1.8)
        for x in (-1.45, 4.85): m.box(st, x-.05, x+.05, 0, 3.45, -1.80, -1.70); m.box(st, x-.05, x+.05, 0, 3.45, 1.70, 1.80)
        for z in (-.8, .8): m.box(gl, -1.0, 4.4, 3.425, 3.45, z-.06, z+.06)
        m.write(os.path.join(out, f'rigit_canopy_{k}.mesh'))
    m = Mesh(); C = (rd, ye, bl, wh)
    for x in (-1.5, 4.9):
        for z in (-1.8, 1.8): m.box(st, x-.03, x+.03, 0, 3.35, z-.03, z+.03)
        P = [(z, 3.30-.38*(1-(z/1.8)**2)) for z in (-1.8+i*.3 for i in range(13))]
        for i, ((z0, y0), (z1, y1)) in enumerate(zip(P, P[1:])):
            m.quad(dk, (x-.006, y0-.012, z0), (x-.006, y1-.012, z1), (x-.006, y1+.012, z1), (x-.006, y0+.012, z0)); m.quad(dk, (x-.006, y0+.012, z0), (x-.006, y1+.012, z1), (x-.006, y1-.012, z1), (x-.006, y0-.012, z0)); a, b, c_ = (x, y0, z0+.03), (x, y1, z1-.03), (x+.03, (y0+y1)/2-.30, (z0+z1)/2); m.quad(C[i % 4], a, b, c_); m.quad(C[i % 4], a, c_, b)
    m.write(os.path.join(out, 'rigit_pennants.mesh')); open(f, 'w').write(base+more)
build(sys.argv[1]); yard(sys.argv[1]); hoop(sys.argv[1]); lots(sys.argv[1])
