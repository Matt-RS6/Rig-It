"""The livery shop: a sign shop with one big bright bay you drive into.   python3 build_livery.py <outdir> [...]

Writes rigit_livery_shop.mesh/.odef, rigit_livery.material and its pictures. Same frame as the garage and the depots in
build_places.py: +x points out of the door, y up, floor at y = 0.02, the truck stands around the origin.
The bay is wider than it has to be, so the camera of the livery editor can walk round a truck without leaving it
(LV_ROOM in scripts/rigit_livery.as). Its lamps are always on: the inside is mostly self-lit, scripts add the light on the truck."""
import os, sys, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build_places import Mesh, odef, FLOOR
import decals as D

X0, X1, Z, H, T, DZ, DH = -8.0, 8.0, 7.0, 5.6, .3, 2.7, 4.3
OUTSIDE = dict(siding=(.80, .80, .76), base=(.17, .22, .27), roof=(.36, .38, .40), concrete=(.50, .50, .49), asphalt=(.27, .27, .28), steel=(.55, .57, .60), teal=(.10, .46, .47), orange=(.90, .42, .12), gold=(.94, .72, .16))
INSIDE = dict(wall=(.93, .93, .90), dado=(.24, .33, .40), ceiling=(.80, .81, .81), floor=(.62, .63, .64), pad=(.47, .49, .51), line=(.95, .76, .12), wood=(.62, .45, .28), dark=(.15, .16, .18), steel=(.62, .64, .67), screen=(.20, .58, .70),
              red=(.77, .16, .13), blue=(.15, .33, .63), green=(.14, .43, .24), yellow=(.95, .75, .12), orange=(.91, .42, .11), white=(.94, .94, .92), purple=(.44, .24, .56), teal=(.12, .52, .53), black=(.10, .10, .11), paper=(.90, .89, .84))

def art(path, w, h, bg, parts):
    """parts: (geometry, color) in a frame of w/100 by h/100 units, y up"""
    im = np.zeros((h, w, 3), np.float32); im[:] = [255*v for v in bg[::-1]]
    for g, col in parts: m = D.raster(g, 0, 0, w/100, h/100, w, h).astype(np.float32)[..., None]/255; im = im*(1-m)+np.array([255*v for v in col[::-1]], np.float32)*m
    cv2.imwrite(path, im.astype(np.uint8))
def put(fn, x, y, w, cols):
    """A decal from the catalogue, w wide with its corner at x, y"""
    gw, gh, L = fn(); k = w/gw; return [(D.A.translate(D.A.scale(g, k, k, origin=(0, 0)), x, y), cols[r]) for r, g in L]
rgb = lambda v: ((v >> 16 & 255)/255, (v >> 8 & 255)/255, (v & 255)/255)

def pictures(out):
    cream, navy, teal, orange, gold = (.96, .94, .87), (.09, .15, .22), (.12, .50, .51), (.92, .44, .13), (.95, .73, .17)
    art(os.path.join(out, 'rigit_livery_sign.png'), 1024, 160, navy, [(D.text('CALDER GRAPHICS', 4.75, .42, .78, 0, slant=.18, wide=8.0), cream), (D.poly([(.0, .16), (8.9, .16), (8.97, .27), (.0, .27)]), orange), (D.poly([(.0, 0), (9.3, 0), (9.37, .10), (.0, .10)]), gold), (D.star(9.55, .80, .46, .18), gold)])
    art(os.path.join(out, 'rigit_livery_small.png'), 512, 96, teal, [(D.text('DECALS - LETTERING - PAINT', 2.56, .30, .36, 0, wide=4.7), cream)])
    art(os.path.join(out, 'rigit_livery_pole.png'), 512, 256, navy, [(D.text('CALDER', 2.56, 1.62, .62, 0, slant=.18, wide=3.9), cream), (D.text('GRAPHICS', 2.56, .98, .46, 0, slant=.18, wide=3.9), gold), (D.box(.3, .74, 4.82, .82), orange), (D.text('DECALS & LETTERING', 2.56, .26, .30, 1, wide=4.3), cream)])
    P = lambda n, bg, parts: art(os.path.join(out, f'rigit_livery_poster{n}.png'), 384, 256, bg, parts)
    P(1, (.13, .14, .16), put(D.flames, 0, .62, 3.6, [rgb(D.O), rgb(D.R_), rgb(D.Y)])+[(D.text('HOT ROD', 1.92, .16, .30, 0, slant=.18), cream)])
    P(2, (.86, .80, .66), put(D.mountain, .22, .58, 3.4, [rgb(0x274a5e), rgb(0xe8893a), rgb(0xf4f6f4)])+[(D.text('LAKE MERRIN', 1.92, .17, .26, 1), rgb(0x274a5e))])
    P(3, (.75, .20, .15), put(D.star_trail, .28, 1.15, 3.2, [cream, gold])+[(D.text('YOUR NAME HERE', 1.92, .42, .30, 0, slant=.18, wide=3.4), cream)])

def materials(out):
    M = []
    def mat(n, c, amb, dif, glow, tex=''):
        f = lambda k: ' '.join('%.3f' % (v*k) for v in c)
        M.append(f'material rigit_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {f(amb)}\n      diffuse {f(dif)}\n      emissive {f(glow)}{tex}\n    }}\n  }}\n}}\n')
    pic = lambda f: f'\n      texture_unit\n      {{\n        texture {f}.png\n      }}'
    for n, c in OUTSIDE.items(): mat('lx_'+n, c, 1, 1, .06)
    for n, c in INSIDE.items(): mat('lv_'+n, c, .30, .10, .66)
    mat('lv_lamp', (1, 1, .97), .3, .3, 1)
    for n in ('sign', 'small', 'pole'): mat('livery_'+n, (1, 1, 1), .8, .8, .42, pic('rigit_livery_'+n))
    for n in (1, 2, 3): mat('livery_poster%d' % n, (1, 1, 1), .30, .10, .72, pic('rigit_livery_poster%d' % n))
    open(os.path.join(out, 'rigit_livery.material'), 'w').write('\n'.join(M))

def build(out):
    pictures(out); materials(out)
    m = Mesh(); C = []; O = lambda n: 'rigit_lx_'+n; I = lambda n: 'rigit_lv_'+n; e = .012
    def out_(mat, *b): m.box(O(mat), *b); C.append(b)
    def in_(mat, *b): m.box(I(mat), *b); C.append(b)
    # ground: the floor runs out of the door as an apron
    in_('floor', X0, X1, -.4, FLOOR, -Z, Z); out_('concrete', X1, X1+T, -.4, FLOOR, -Z-T, Z+T); out_('asphalt', X1+T, 19.0, -.4, FLOOR, -Z-T, Z+T)
    m.box(I('pad'), -3.6, 3.6, FLOOR, FLOOR+.006, -1.55, 1.55)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box(I('line'), sx*3.6-.06, sx*3.6+.06, FLOOR, FLOOR+.010, sz*1.55-(.7 if sz > 0 else 0), sz*1.55+(.7 if sz < 0 else 0)); m.box(I('line'), sx*3.6-(.9 if sx > 0 else 0), sx*3.6+(.9 if sx < 0 else 0), FLOOR, FLOOR+.010, sz*1.55-.06, sz*1.55+.06)
    for sz in (-1, 1): m.box(I('line'), 4.6, X1, FLOOR, FLOOR+.010, sz*1.30-.05, sz*1.30+.05)
    # shell
    for b in ((X0-T, X0, 0, H, -Z-T, Z+T), (X0, X1, 0, H, -Z-T, -Z), (X0, X1, 0, H, Z, Z+T), (X1, X1+T, 0, H, -Z-T, -DZ), (X1, X1+T, 0, H, DZ, Z+T)): out_('siding', *b)
    m.box(O('siding'), X1, X1+T, DH, H, -DZ, DZ); C.append((X1, X1+T, DH, H, -DZ, DZ)); m.box(O('roof'), X0-.5, X1+.8, H, H+.34, -Z-.6, Z+.6); C.append((X0-.5, X1+.8, H, H+.34, -Z-.6, Z+.6))
    for b in ((X1+T, X1+T+.04, 0, .7, -Z-T, -DZ-.14), (X1+T, X1+T+.04, 0, .7, DZ+.14, Z+T), (X0-T, X1+T, 0, .7, Z+T, Z+T+.04), (X0-T, X1+T, 0, .7, -Z-T-.04, -Z-T), (X0-T-.04, X0-T, 0, .7, -Z-T, Z+T)): m.box(O('base'), *b)
    for z0, z1 in ((-DZ-.14, -DZ), (DZ, DZ+.14)): m.box(O('steel'), X1-.02, X1+T+.05, 0, DH+.14, z0, z1)
    m.box(O('steel'), X1-.02, X1+T+.05, DH, DH+.14, -DZ, DZ); m.box(O('steel'), X1-.02, X1+T-.04, DH-.34, DH, -DZ, DZ)        # frame and the rolled-up door
    # the stripes they painted on their own walls: down the sides, up over the front
    for sz in (-1, 1):
        zz = (lambda a, b: (a, b)) if sz > 0 else (lambda a, b: (-b, -a))
        for c, y, w in (('teal', 1.05, .52), ('orange', 1.67, .26), ('gold', 2.03, .13)):
            m.box(O(c), X0-T, X1+T, y, y+w, *zz(Z+T, Z+T+.02)); m.box(O(c), X1+T, X1+T+.02, y, y+w, *zz(DZ+.14+(2.03-y)*.9+.25, Z+T+.02))
    # signs: over the door, and on a pole by the road
    m.box('rigit_livery_sign', X1+T, X1+T+.10, DH+.28, DH+1.18, -2.88, 2.88); m.box('rigit_livery_small', X1+T, X1+T+.06, 2.55, 2.95, -6.3, -4.0)
    out_('steel', 17.9, 18.1, 0, 4.6, 6.4, 6.6); m.box('rigit_livery_pole', 17.88, 18.12, 4.0, 5.7, 4.8, 8.2); m.box('rigit_livery_pole', 17.9, 18.1, 4.01, 5.69, 4.79, 8.21)
    # inside skins
    for b in ((X0, X0+e, 1.1, H, -Z, Z), (X0, X1, 1.1, H, -Z, -Z+e), (X0, X1, 1.1, H, Z-e, Z), (X1-e, X1, 1.1, H, -Z, -DZ), (X1-e, X1, 1.1, H, DZ, Z), (X1-e, X1, DH, H, -DZ, DZ)): m.box(I('wall'), *b)
    for b in ((X0, X0+e, 0, 1.0, -Z, Z), (X0, X1, 0, 1.0, -Z, -Z+e), (X0, X1, 0, 1.0, Z-e, Z), (X1-e, X1, 0, 1.0, -Z, -DZ), (X1-e, X1, 0, 1.0, DZ, Z)): m.box(I('dado'), *b)
    for b in ((X0, X0+e+.004, 1.0, 1.1, -Z, Z), (X0, X1, 1.0, 1.1, -Z, -Z+e+.004), (X0, X1, 1.0, 1.1, Z-e-.004, Z), (X1-e-.004, X1, 1.0, 1.1, -Z, -DZ), (X1-e-.004, X1, 1.0, 1.1, DZ, Z)): m.box(I('orange'), *b)
    m.box(I('ceiling'), X0, X1, H-e, H, -Z, Z)
    for z in (-4.4, -1.5, 1.5, 4.4): m.box(I('steel'), -6.4, 6.4, H-.10, H-.03, z-.20, z+.20); m.box('rigit_lv_lamp', -6.3, 6.3, H-.14, H-.09, z-.15, z+.15)
    for x in (-5.4, 5.4):
        for z0, z1 in ((-Z+e, -Z+.07), (Z-.07, Z-e)): m.box('rigit_lv_lamp', x-.10, x+.10, 1.7, 4.7, z0, z1)
    # along the back wall: cutting table, plotter, desk with a computer
    in_('wood', X0, X0+.95, .86, .94, -6.2, -2.6); in_('dark', X0+.05, X0+.85, .08, .86, -6.1, -2.7); m.box(I('green'), X0+.10, X0+.80, .94, .95, -6.0, -3.6); m.box(I('steel'), X0+.40, X0+.46, .95, .96, -5.9, -3.7); m.box(I('paper'), X0+.18, X0+.66, .95, .956, -5.3, -4.3); m.box(I('red'), X0+.24, X0+.40, .956, .96, -5.0, -4.6)
    in_('dark', X0+.15, X0+.75, .55, 1.10, -1.7, .7); m.box(I('steel'), X0+.10, X0+.80, 1.10, 1.16, -1.75, .75); [m.box(I('steel'), X0+.38, X0+.50, .02, .55, z, z+.10) for z in (-1.5, .4)]; m.box(I('paper'), X0+.76, X0+.775, .30, 1.0, -1.4, .3); m.box(I('teal'), X0+.775, X0+.78, .45, .85, -1.2, -.2); m.box(I('screen'), X0+.66, X0+.74, 1.16, 1.22, .45, .65)
    in_('wood', X0, X0+.80, .72, .78, 1.6, 3.4); in_('dark', X0+.05, X0+.70, .02, .72, 1.65, 1.80); in_('dark', X0+.05, X0+.70, .02, .72, 3.2, 3.35); m.box(I('dark'), X0+.20, X0+.27, .92, 1.42, 2.1, 2.9); m.box(I('screen'), X0+.27, X0+.28, .96, 1.38, 2.14, 2.86); m.box(I('dark'), X0+.20, X0+.24, .78, .92, 2.45, 2.55); m.box(I('dark'), X0+.42, X0+.62, .78, .80, 2.25, 2.75)
    # vinyl on rolls, by color
    cols = ['red', 'orange', 'yellow', 'green', 'teal', 'blue', 'purple', 'white', 'black']
    for r in range(3):
        y = 1.45+r*.62; m.box(I('steel'), X0+e, X0+.42, y-.05, y-.02, 3.9, 6.7)
        for i in range(8): z = 4.05+i*.34; m.box(I(cols[(i+r*3) % 9]), X0+.06, X0+.40, y-.02, y+.22, z, z+.24); m.box(I('dark'), X0+.40, X0+.405, y+.05, y+.15, z+.07, z+.17)
    C.append((X0, X0+.42, 0, 3.0, 3.9, 6.7)); in_('steel', X0, X0+.45, .02, .95, 3.9, 6.7); [m.box(I(cols[i]), X0+.45, X0+.46, .12+(i % 2)*.42, .46+(i % 2)*.42, 4.0+(i//2)*.66, 4.55+(i//2)*.66) for i in range(8)]
    # posters down the sides, a step ladder, tins of paint
    for n, x in ((1, -2.2), (2, 2.2)): m.box(I('dark'), x-1.28, x+1.28, 1.92, 3.68, -Z+e, -Z+.03); m.box('rigit_livery_poster%d' % n, x-1.2, x+1.2, 2.0, 3.6, -Z+.03, -Z+.045)
    m.box(I('dark'), -1.28, 1.28, 1.92, 3.68, Z-.03, Z-e); m.box('rigit_livery_poster3', -1.2, 1.2, 2.0, 3.6, Z-.045, Z-.03)
    for i in range(4): in_('steel', 5.0, 5.0+.62-i*.12, .02+i*.30, .30+i*.30, 5.75+.02*i, 6.55-.02*i)
    for i in range(6): m.box(I(cols[i]), 6.3+(i % 3)*.34, 6.56+(i % 3)*.34, .02+(i//3)*.30, .30+(i//3)*.30, -6.7, -6.44); m.box(I('steel'), 6.29+(i % 3)*.34, 6.57+(i % 3)*.34, .28+(i//3)*.30, .31+(i//3)*.30, -6.71, -6.43)
    C.append((6.25, 7.3, 0, .62, -6.75, -6.4))
    m.write(os.path.join(out, 'rigit_livery_shop.mesh')); odef(os.path.join(out, 'rigit_livery_shop.odef'), 'rigit_livery_shop.mesh', C)

if __name__ == '__main__':
    for o in sys.argv[1:]: build(o)
