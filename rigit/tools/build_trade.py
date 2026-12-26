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
build(sys.argv[1]); yard(sys.argv[1]); hoop(sys.argv[1])
