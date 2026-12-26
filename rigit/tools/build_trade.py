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
build(sys.argv[1])
