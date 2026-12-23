"""plans from above: python3 plot.py OUT.png  (what a layout looks like without starting the game)"""
import sys, layouts as L
from plan import *
from PIL import Image, ImageDraw
def draw(p, S=34):
    b = [r['b'] for r in p.rooms]; x0, x1, z0, z1 = min(q[0] for q in b)-.6, max(q[1] for q in b)+.6, min(q[2] for q in b)-.8, max(q[3] for q in b)+.6; im = Image.new('RGB', (int((x1-x0)*S), int((z1-z0)*S)), (60, 60, 64)); d = ImageDraw.Draw(im); X = lambda x: (x1-x)*S; Z = lambda z: (z1-z)*S
    R = lambda x0_, x1_, z0_, z1_, **k: d.rectangle((X(x1_), Z(z1_), X(x0_), Z(z0_)), **k)
    for r in p.rooms: R(*r['b'], fill=tuple(int(c*255) for c in SURF[r['floor']][0]))
    for i, si, j, sj, (u, v, _, _) in p.links: a, c = p.rooms[i]['b'], p.rooms[j]['b']; e = sorted((dict(f=a[2], b=a[3], l=a[0], r=a[1])[si], dict(f=c[2], b=c[3], l=c[0], r=c[1])[sj])); R(*((u, v, *e) if si in 'fb' else (*e, u, v)), fill=(230, 230, 230))
    for kind, sd, c, w, y0, y1, var, pl, k in p.opens: a = p.rooms[k]['b']; e = dict(f=(a[2]-.2, a[2]), b=(a[3], a[3]+.2), l=(a[0]-.2, a[0]), r=(a[1], a[1]+.2))[sd]; R(*((c-w/2, c+w/2, *e) if sd in 'fb' else (*e, c-w/2, c+w/2)), fill=(90, 170, 230) if kind == WINDOW else (120, 230, 120))
    for n, x, z, k in p.props: q = p._rect(n, x, z, k); flat = n[:3] == 'rug'; R(*q, fill=None if flat else (120, 96, 70), outline=(20, 20, 20)); d.text((X((q[0]+q[1])/2)-14, Z((q[2]+q[3])/2)-5), n[:9], fill=(255, 255, 255))
    for kind, x, z, yaw in p.pts: d.ellipse((X(x)-5, Z(z)-5, X(x)+5, Z(z)+5), fill=(230, 40, 40)); d.text((X(x)+6, Z(z)-5), kind, fill=(255, 220, 60))
    return im
def go(p):
    o = [q for q in p.opens if q[4] < .1 and q[0] != WINDOW][0]; x = o[2] if o[0] != SHOPF else sum(shop_door(o[2], o[3], o[6]))/2; p.reach((x, (o[7] or 0)+.75)); return p
if __name__ == '__main__':
    P = [L.house(3, 3.5, 6., 8.5, True), L.house(8, 7., 3., 8.), L.flats(2, 1, 10., 15.), L.aparts(1, 12., 14.), L.motel(1), L.cabin(2), L.store(1, 'DINER', 6.2, 11, 1), L.store(2, 'HARDWARE', 6.2, 11, 0), L.store(5, 'BUTCHER', 6.2, 11, 2), L.store(5, 'TAVERN', 8, 11, 3), L.store(4, 'CAFE', 6.2, 11, 1), L.lobby(1, 9., 10., 3, 3.2, 2.9), L.civic(1, 'police', 20.), L.civic(1, 'clinic', 20.), L.civic(1, 'library', 20.), L.civic(1, 'bank', 20.)]
    I = [draw(go(p)) for p in P]; W = 5; rows = [I[i:i+W] for i in range(0, len(I), W)]; H = [max(i.height for i in r) for r in rows]; o = Image.new('RGB', (max(sum(i.width+8 for i in r) for r in rows), sum(H)+8*len(H)), (0, 0, 0)); y = 0
    for r, h in zip(rows, H):
        x = 0
        for i in r: o.paste(i, (x, y)); x += i.width+8
        y += h+8
    o.save(sys.argv[1]); print(o.size)
