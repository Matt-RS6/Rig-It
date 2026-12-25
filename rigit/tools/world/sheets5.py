"""Textures for buildings, signs and street furniture. All drawn here. Every sheet with windows or lit signs has a night twin."""
import numpy as np, math, os, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = 'out/'
ANT = '/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf'; DJ = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def F(p, s): return ImageFont.truetype(p, s)
def noise(shape, seed, *oct):
    g = np.random.default_rng(seed); o = np.zeros(shape, np.float32)
    for c, a in oct: z = g.standard_normal((c, c)).astype(np.float32); z = np.tile(z, (3, 3)); z = cv2.resize(z, (shape[1]*3, shape[0]*3), interpolation=cv2.INTER_CUBIC)[shape[0]:2*shape[0], shape[1]:2*shape[1]]; o += a*z
    return o
def save(name, a): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT+'rigit_b_%s.png' % name)
G3 = lambda g: np.repeat(np.asarray(g, np.float32)[..., None], 3, 2)

def tiles():
    y, x = np.mgrid[0:512, 0:512]
    # lap siding, 4 m high, boards 18 cm
    p = (y % 24)/24; a = 236-26*(p > .86)-60*(p > .95)+10*p; save('lap', G3(a+noise((512, 512), 1, (8, 2), (128, 2.5))))
    # ribbed metal / vertical boards
    p = (x % 32)/32; a = 226+24*np.sin(p*2*math.pi)-34*(p < .06); save('rib', G3(a+noise((512, 512), 2, (6, 3), (96, 2))-4*((y % 256) < 3)*6))
    # shingles
    r = y//32; k = (x+(r % 2)*21+(r*7) % 13) % 43; a = 214+noise((512, 512), 3, (64, 9), (200, 7)); g = np.random.default_rng(3).uniform(-22, 18, (16, 14)); a += g[r % 16, ((x+(r % 2)*21+(r*7) % 13)//43) % 14]; a -= 70*((y % 32) > 28)+45*(k < 2); save('shing', G3(a))
    save('flat', G3(238+noise((256, 256), 4, (4, 4), (32, 4), (128, 3))))
    # bricks, 4 m a side: 8 cm courses are too fine to see, 16 look right
    r = y//21; off = (r % 2)*26; k = (x+off) % 52; g = np.random.default_rng(5).uniform(-26, 22, (25, 11)); a = 208+g[r % 25, ((x+off)//52) % 10]+noise((512, 512), 6, (128, 6)); m = ((y % 21) < 3) | (k < 3); save('brick', np.where(m[..., None], (236, 232, 226), G3(a)))
    # asphalt out of the road's own picture, so junctions match
    import road_sheet; a = cv2.resize(road_sheet.asphalt(512, 141, (58, 61, 62), True), (512, 512), interpolation=cv2.INTER_AREA); save('asph', a)

def window(d, n, x, y, w, h, frame, glass, sill=None, bars=(1, 1), lit=None, rng=None, blind=True):
    d.rectangle([x, y, x+w, y+h], fill=frame); x0, y0, x1, y1 = x+3, y+3, x+w-3, y+h-3; d.rectangle([x0, y0, x1, y1], fill=glass)
    d.polygon([(x0, y0), (x1, y0), (x0, y1)], fill=tuple(min(255, int(c*1.22)+6) for c in glass))
    if blind and rng is not None and rng.random() < .45: q = y0+(y1-y0)*rng.uniform(.15, .6); d.rectangle([x0, y0, x1, q], fill=tuple(int(v) for v in np.array((206, 200, 184))*rng.uniform(.8, 1.)))
    for i in range(1, bars[0]+1): q = x0+(x1-x0)*i/(bars[0]+1); d.rectangle([q-1, y0, q+1, y1], fill=frame)
    for i in range(1, bars[1]+1): q = y0+(y1-y0)*i/(bars[1]+1); d.rectangle([x0, q-1, x1, q+1], fill=frame)
    if sill: d.rectangle([x-3, y+h, x+w+3, y+h+5], fill=sill)
    if lit:
        n.rectangle([x0, y0, x1, y1], fill=lit)
        for i in range(1, bars[0]+1): q = x0+(x1-x0)*i/(bars[0]+1); n.rectangle([q-1, y0, q+1, y1], fill=(0, 0, 0))
        for i in range(1, bars[1]+1): q = y0+(y1-y0)*i/(bars[1]+1); n.rectangle([x0, q-1, x1, q+1], fill=(0, 0, 0))
LIT = [(255, 214, 140), (255, 196, 112), (250, 226, 176), (214, 226, 255), (255, 206, 126), (176, 196, 240)]
def facades():
    """12.8 m square: four floors of 3.2 m."""
    S = 1024; fl = S//4
    def sheet(name, wall, draw, share):
        rng = np.random.default_rng(sum(map(ord, name))); im = Image.fromarray(np.clip(wall, 0, 255).astype(np.uint8)); ni = Image.new('RGB', (S, S)); d, n = ImageDraw.Draw(im), ImageDraw.Draw(ni); draw(d, n, rng, share)
        im.save(OUT+f'rigit_b_{name}.png'); ni.save(OUT+f'rigit_b_{name}_n.png')
    y, x = np.mgrid[0:S, 0:S]; r = y//16; off = (r % 2)*20; g = np.random.default_rng(9).uniform(-24, 20, (64, 27)); br = 206+g[r % 64, ((x+off)//40) % 26]+noise((S, S), 10, (128, 5)); m = ((y % 16) < 2) | (((x+off) % 40) < 2); brick = np.where(m[..., None], (232, 228, 220), G3(br))
    def w_brick(d, n, rng, share):
        for f in range(4):
            d.rectangle([0, f*fl+fl-12, S, f*fl+fl-4], fill=(214, 206, 192))
            for i in range(5): X = 34+i*205; lit = LIT[rng.integers(6)] if rng.random() < share else None; d.rectangle([X-6, f*fl+48, X+112+6, f*fl+62], fill=(222, 214, 200)); window(d, n, X, f*fl+62, 112, 138, (236, 234, 228), (58, 74, 88), (222, 214, 200), (0, 1), lit, rng)
    sheet('wbrick', brick*np.array((.745, .45, .365)), w_brick, .42); sheet('wtan', brick*np.array((.83, .71, .555)), w_brick, .40)
    st = 226+noise((S, S), 11, (5, 6), (64, 5), (256, 4)); st = st-34*(((y % 64) < 3) | (((x+(y//64 % 2)*64) % 128) < 3))
    def w_stone(d, n, rng, share):
        for f in range(4):
            d.rectangle([0, f*fl+2, S, f*fl+20], fill=(206, 200, 190))
            for i in range(6): X = 28+i*171; lit = LIT[rng.integers(6)] if rng.random() < share else None; window(d, n, X, f*fl+46, 114, 170, (176, 168, 154), (46, 60, 74), (196, 190, 178), (1, 1), lit, rng)
        for i in range(7): d.rectangle([i*171-14, 0, i*171+14, S], fill=(214, 209, 199))
    sheet('wstone', G3(st)*np.array((1., .97, .92)), w_stone, .38)
    cc = 214+noise((S, S), 12, (4, 7), (48, 5), (200, 4)); cc = cc-26*((y % fl) < 4)
    def w_conc(d, n, rng, share):
        for f in range(4):
            for i in range(4):
                X = 10+i*256; k = rng.random(); 
                d.rectangle([X, f*fl+60, X+236, f*fl+196], fill=(70, 74, 80))
                for q in range(3): lit = LIT[rng.integers(6)] if rng.random() < share else None; window(d, n, X+4+q*77, f*fl+64, 74, 128, (92, 96, 102), (60, 78, 94), None, (0, 0), lit, rng)
            d.rectangle([0, f*fl+200, S, f*fl+210], fill=(188, 186, 182))
    sheet('wconc', G3(cc)*np.array((1., .985, .955)), w_conc, .4)
    gl = np.zeros((S, S, 3), np.float32); v = noise((S, S), 13, (5, .5), (12, .35)); gl[:] = np.array((92, 128, 150))*(1+.16*v[..., None])
    def w_glass(d, n, rng, share):
        for f in range(4):
            for i in range(8):
                X = i*128; t = rng.uniform(.84, 1.12); c = tuple(int(q*t) for q in (92, 130, 152)); lit = LIT[rng.integers(6)] if rng.random() < share else None; window(d, n, X, f*fl+46, 128, 210, (206, 212, 216), c, None, (0, 0), lit, None, False)
            d.rectangle([0, f*fl, S, f*fl+46], fill=(66, 86, 100)); d.rectangle([0, f*fl+42, S, f*fl+48], fill=(206, 212, 216))
    sheet('wglass', gl, w_glass, .45)

def parts():
    S = 2048; c = S//8; im = Image.new('RGB', (S, S), (128, 128, 128)); ni = Image.new('RGB', (S, S)); d, n = ImageDraw.Draw(im), ImageDraw.Draw(ni); rng = np.random.default_rng(4)
    def cell(k, r): return k*c, r*c
    W = (242, 240, 232); GL = (62, 78, 92)
    x, y = cell(0, 0); window(d, n, x+2, y+2, 251, 251, W, GL, None, (1, 1), LIT[0], None); d.rectangle([x+2, y+2, x+253, y+16], fill=W); d.rectangle([x+2, y+240, x+253, y+253], fill=(226, 222, 212))
    x, y = cell(1, 0); window(d, n, x+2, y+2, 251, 251, W, GL, None, (2, 0), LIT[2], None)
    x, y = cell(2, 0); d.rectangle([x, y, x+c, y+c], fill=(196, 190, 178)); d.pieslice([x+28, y+6, x+228, y+206], 180, 360, fill=(70, 90, 140)); d.rectangle([x+28, y+106, x+228, y+250], fill=(70, 90, 140)); [d.line([(x+28+i*40, y+20), (x+28+i*40, y+250)], fill=(40, 40, 50), width=4) for i in range(1, 5)]; [d.rectangle([x+32+i*40, y+120+j*42, x+64+i*40, y+156+j*42], fill=[(190, 60, 50), (220, 170, 60), (60, 130, 90), (70, 100, 190)][(i+j) % 4]) for i in range(5) for j in range(3)]; n.paste(im.crop((x+28, y+20, x+228, y+250)).point(lambda v: int(v*.8)), (x+28, y+20)) if False else ni.paste(im.crop((x+30, y+40, x+226, y+250)), (x+30, y+40))
    x, y = cell(3, 0); window(d, n, x+50, y+2, 156, 251, W, GL, None, (0, 1), LIT[1], None); [d.rectangle([x+q, y+2, x+q+44, y+253], fill=(52, 74, 62)) or [d.line([(x+q+4, y+8+i*12), (x+q+40, y+8+i*12)], fill=(38, 56, 46), width=3) for i in range(20)] for q in (2, 209)]
    x, y = cell(4, 0); d.rectangle([x, y, x+c, y+c], fill=W); d.rectangle([x+22, y+18, x+234, y+c], fill=(112, 58, 40)); [d.rectangle([x+q, y+z, x+q+76, y+z+h], outline=(74, 36, 24), width=5) for q in (40, 140) for z, h in ((90, 60), (164, 74))]; d.rectangle([x+44, y+32, x+212, y+78], fill=GL); n.rectangle([x+44, y+32, x+212, y+78], fill=LIT[0]); d.ellipse([x+206, y+146, x+222, y+162], fill=(220, 190, 90))
    x, y = cell(5, 0); d.rectangle([x, y, x+c, y+c], fill=(190, 194, 198)); [window(d, n, x+8+i*122, y+10, 116, 242, (190, 194, 198), (76, 100, 116), None, (0, 0), (255, 226, 170), None) for i in (0, 1)]; [d.rectangle([x+q, y+120, x+q+8, y+170], fill=(230, 232, 234)) for q in (112, 136)]
    x, y = cell(6, 0); d.rectangle([x, y, x+c, y+c], fill=W); [d.rectangle([x+12+i*60, y+14+j*60, x+62+i*60, y+62+j*60], fill=(226, 223, 214), outline=(188, 184, 174), width=4) for i in range(4) for j in range(4)]
    x, y = cell(7, 0); d.rectangle([x, y, x+c, y+c], fill=(60, 60, 64)); [d.rectangle([x+16, y+12+i*20, x+240, y+28+i*20], fill=(170-(i % 2)*10, 174-(i % 2)*10, 178-(i % 2)*10)) for i in range(12)]; [d.rectangle([x+q, y+120, x+q+14, y+c], fill=(236, 196, 40)) for q in (1, 241)]
    cols = [(150, 40, 34), (38, 70, 58), (40, 58, 96), (92, 66, 42)]
    for k in range(4):                                 # shop fronts with something in the window
        x, y = cell(k*2, 1); w = 2*c; d.rectangle([x, y, x+w, y+c], fill=cols[k]); d.rectangle([x+10, y+212, x+w-10, y+246], fill=tuple(int(v*.72) for v in cols[k])); door = x+w//2-46 if k % 2 == 0 else x+w-128
        for a, b in (((x+16, door-10), (door+102, x+w-16)) if k % 2 == 0 else ((x+16, door-10),)):
            if b-a < 30: continue
            window(d, n, a, y+18, b-a, 188, (228, 224, 214), (84, 98, 104), None, (0, 0), (255, 222, 160), None); d.rectangle([a+6, y+150, b-6, y+202], fill=(110, 92, 76)); n.rectangle([a+6, y+150, b-6, y+202], fill=(170, 130, 86))
            for i in range(int((b-a)/26)): q = a+10+i*26; h = int(rng.integers(20, 74)); q2 = [(196, 70, 52), (222, 178, 70), (84, 130, 170), (222, 220, 210), (90, 140, 88), (150, 110, 170)][rng.integers(6)]; d.rectangle([q, y+150-h, q+18, y+150], fill=q2); n.rectangle([q, y+150-h, q+18, y+150], fill=tuple(int(v*.9) for v in q2))
        window(d, n, door, y+14, 92, 236, (228, 224, 214), (84, 98, 104), None, (0, 0), (255, 222, 160), None); d.rectangle([door+70, y+120, door+76, y+160], fill=(230, 220, 160))
    for k, (a, b) in enumerate((((178, 44, 38), W), ((40, 92, 66), W), ((44, 74, 138), W), ((216, 150, 48), W))):
        x, y = cell(k*2, 2); [d.rectangle([x+i*32, y, x+i*32+31, y+c], fill=a if i % 2 else b) for i in range(16)]; [d.ellipse([x+i*32, y+c-34, x+i*32+31, y+c-2], fill=a if i % 2 else b) for i in range(16)]
    x, y = cell(0, 3); d.rectangle([x, y, x+c, y+c], fill=(150, 156, 160)); [window(d, n, x+4+i*62, y+4, 60, 248, (206, 210, 214), (70, 96, 112), None, (0, 0), (255, 230, 184), None) for i in range(4)]; d.rectangle([x+4, y+4, x+252, y+60], fill=(80, 106, 122)); n.rectangle([x+8, y+8, x+248, y+56], fill=(255, 230, 184))
    x, y = cell(1, 3); d.rectangle([x, y, x+c, y+c], fill=(120, 124, 128)); [d.rectangle([x+14, y+14+i*24, x+242, y+28+i*24], fill=(74, 78, 82)) for i in range(10)]
    x, y = cell(2, 3); d.rectangle([x, y, x+c, y+c], fill=(186, 188, 188)); d.ellipse([x+30, y+30, x+226, y+226], fill=(80, 84, 88)); [d.line([(x+128, y+128), (x+128+94*math.cos(a), y+128+94*math.sin(a))], fill=(150, 154, 158), width=16) for a in np.arange(5)*1.257]
    x, y = cell(3, 3); d.rectangle([x, y, x+c, y+c], fill=(206, 200, 188)); d.ellipse([x+8, y+8, x+248, y+248], fill=(244, 240, 226), outline=(50, 46, 42), width=10); n.ellipse([x+18, y+18, x+238, y+238], fill=(255, 236, 190)); [d.line([(x+128+88*math.cos(a), y+128+88*math.sin(a)), (x+128+104*math.cos(a), y+128+104*math.sin(a))], fill=(40, 36, 34), width=9) for a in np.arange(12)*math.pi/6]; d.line([(x+128, y+128), (x+82, y+82)], fill=(30, 28, 28), width=13); d.line([(x+128, y+128), (x+196, y+88)], fill=(30, 28, 28), width=9)
    x, y = cell(4, 3); d.rectangle([x, y, x+c, y+c], fill=(246, 246, 244)); [q.rectangle(r, fill=(214, 34, 34)) for q in (d, n) for r in ([x+94, y+22, x+162, y+234], [x+22, y+94, x+234, y+162])]
    x, y = cell(5, 3); d.rectangle([x, y, x+c, y+c], fill=(40, 42, 44)); [[q.ellipse([x+68, y+10+i*82, x+68+72+48, y+10+i*82+72], fill=t) for q in ((d, n) if i == 0 else (d,))] for i, t in enumerate(((226, 40, 30), (120, 92, 20), (24, 96, 50)))]
    x, y = cell(6, 3); d.rectangle([x, y, x+c, y+c], fill=(230, 228, 220)); d.rectangle([x+30, y+24, x+226, y+96], fill=(28, 30, 34)); n.rectangle([x+30, y+24, x+226, y+96], fill=(150, 190, 150)); d.text((x+128, y+60), '1.35', font=F(DJ, 50), fill=(150, 236, 150), anchor='mm'); d.rectangle([x+44, y+116, x+212, y+150], fill=(190, 40, 34)); d.rectangle([x+70, y+170, x+186, y+230], fill=(70, 72, 76))
    x, y = cell(7, 3); d.rectangle([x, y, x+c, y+c], fill=W); d.rectangle([x+14, y+14, x+242, y+c], fill=(146, 44, 34)); [d.line(p, fill=W, width=14) for p in ([(x+14, y+20), (x+128, y+c-4)], [(x+128, y+20), (x+14, y+c-4)], [(x+128, y+20), (x+242, y+c-4)], [(x+242, y+20), (x+128, y+c-4)], [(x+128, y+14), (x+128, y+c)])]
    # row 4: stop sign, crossing with its stop line, plain junction, lamp head, arrows
    x, y = cell(0, 4); oct_ = [(x+128+122*math.cos(a), y+128+122*math.sin(a)) for a in np.arange(8)*math.pi/4+math.pi/8]; d.rectangle([x, y, x+c, y+c], fill=(186, 28, 26)); d.polygon(oct_, fill=(200, 28, 26), outline=(244, 244, 244)); d.text((x+128, y+130), 'STOP', font=F(ANT, 92), fill=(248, 248, 248), anchor='mm')
    asp = Image.open(OUT+'rigit_b_asph.png'); x, y = cell(1, 4)
    im.paste(asp.crop((0, 0, 512, 256)).resize((2*c, c)), (x, y)); [d.rectangle([x+14+i*41, y+8, x+14+i*41+21, y+176], fill=(216, 214, 206)) for i in range(12)]; d.rectangle([x+262, y+212, x+2*c-10, y+240], fill=(216, 214, 206))
    x, y = cell(3, 4); im.paste(asp.crop((0, 0, 256, 256)), (x, y))
    x, y = cell(4, 4); d.rectangle([x, y, x+c, y+c], fill=(250, 244, 226)); n.rectangle([x, y, x+c, y+c], fill=(255, 238, 200))
    x, y = cell(5, 4); d.rectangle([x, y, x+c, y+c], fill=(214, 40, 30)); n.rectangle([x, y, x+c, y+c], fill=(255, 60, 40))
    im.save(OUT+'rigit_b_parts.png'); ni.save(OUT+'rigit_b_parts_n.png')

NUMS = list(range(1, 13))+[k*100+i for k in (1, 2, 3, 4) for i in range(1, 17)]
def numbers():
    """Stencilled numbers for parking spaces, in the free lower part of the parts sheet (cells of 128 x 96): 1 to 12 and the ground floor on asphalt, the rest on concrete."""
    im = Image.open(OUT+'rigit_b_parts.png').convert('RGB'); ni = Image.open(OUT+'rigit_b_parts_n.png').convert('RGB'); r = np.random.default_rng(3)
    for k, n in enumerate(NUMS):
        bg = (50, 53, 54) if n < 200 else (143, 141, 135); t = Image.new('RGB', (128, 96), bg); d = ImageDraw.Draw(t); sz = 92
        while d.textlength(str(n), font=F(ANT, sz)) > 108: sz -= 2
        d.text((64, 48), str(n), font=F(ANT, sz), fill=(232, 228, 214), anchor='mm'); a = np.asarray(t).astype(float); w = r.random((24, 32)) < .06; w = np.kron(w, np.ones((4, 4)))[..., None]; t = Image.fromarray((a*(1-w*.45)+np.array(bg)*w*.45).astype('uint8')); x, y = k % 16*128, 1280+k//16*96; im.paste(t, (x, y)); ni.paste((0, 0, 0), (x, y, x+128, y+96))
    im.save(OUT+'rigit_b_parts.png'); ni.save(OUT+'rigit_b_parts_n.png')
class Cell(tuple):
    """Where a sign lies on its sheet, and on which"""
    sheet = 'signs'
class RoadCell(Cell): sheet = 'roads'
class Signs:
    """A sheet of 4 x 32 signs, 512 x 128 each; small ones share a place, four to each. One for shops and houses, one for the roads."""
    def __init__(s, kind=Cell): s.kind = kind; s.im = Image.new('RGB', (2048, 4096), (60, 60, 60)); s.ni = Image.new('RGB', (2048, 4096)); s.n = 0; s.cells = {}; s.sub = []
    def add(s, key, text, bg, fg, font=ANT, lit=.9, sub=None, border=None, arrow=None, small=False):
        if key in s.cells: return s.cells[key]
        if small and s.sub: x, y = s.sub.pop()
        else:
            k, r = s.n % 4, s.n//4; s.n += 1; assert r < 32, 'sign sheet full'; x, y = k*512, r*128
            if small: s.sub = [(x+256, y+64), (x, y+64), (x+256, y)]
        t = Image.new('RGB', (512, 128), bg); d = ImageDraw.Draw(t)
        if border: d.rectangle([5, 5, 506, 122], outline=border, width=5)
        sz = 104 if not sub else 66; W = 512-44-(70 if arrow else 0); cx = 256-(30 if arrow else 0)
        while d.textlength(text, font=F(font, sz)) > W: sz -= 2
        d.text((cx, 64 if not sub else 46), text, font=F(font, sz), fill=fg, anchor='mm')
        if sub:
            z = 40
            while d.textlength(sub, font=F(DJ, z)) > W: z -= 2
            d.text((cx, 99), sub, font=F(DJ, z), fill=fg, anchor='mm')
        if arrow: d.line([(440, 100), (484, 32)], fill=fg, width=13); d.polygon([(494, 14), (456, 34), (488, 56)], fill=fg)
        w, h = (256, 64) if small else (512, 128); t = t.resize((w, h), Image.LANCZOS) if small else t; s.im.paste(t, (x, y))
        if lit: s.ni.paste(t.point(lambda v: int(v*lit)), (x, y))
        s.cells[key] = s.kind(((x+3)/2048, (y+3)/4096, (x+w-3)/2048, (y+h-3)/4096)); return s.cells[key]
    def save(s): s.im.save(OUT+f'rigit_b_{s.kind.sheet}.png'); s.ni.save(OUT+f'rigit_b_{s.kind.sheet}_n.png')

# what a building part is made of: sheet and colour
def rgb(h): return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))
MAT = {**{'side'+k: ('lap', rgb(v)) for k, v in dict(A='f2efe4', B='d8cfae', C='a9b9c0', D='9fae94', E='c9a588', F='b9b3a8').items()}, **{'shing'+k: ('shing', rgb(v)) for k, v in dict(A='5b564f', B='4a3f3a', C='6d4438').items()}, **{'corr'+k: ('rib', rgb(v)) for k, v in dict(A='b4bcc0', B='8fa3ac', C='c6bfa8', D='9a5b4a').items()},
       'found': ('flat', rgb('7f7d79')), 'deck': ('flat', rgb('8a6f52')), 'trimw': ('flat', rgb('f0eee6')), 'trims': ('flat', rgb('cfc8b8')), 'trimr': ('flat', rgb('b02c26')), 'trimg': ('flat', rgb('2f6a4c')), 'walk': ('flat', rgb('8f8d87')), 'asphalt': ('asph', (1., 1., 1.)), 'paint': ('flat', rgb('dedcd4')), 'metal': ('flat', rgb('8b9094')), 'metalr': ('rib', rgb('7f868a')), 'roof': ('flat', rgb('5e5d5b')), 'roofd': ('flat', rgb('46504e')), 'brick': ('brick', rgb('b0664e')), 'stoneb': ('flat', rgb('d8d1c0')), 'stucco': ('flat', rgb('dccfb2')), 'chrome': ('rib', rgb('d8dee2')), 'logs': ('lap', rgb('8a6242')), 'tankw': ('flat', rgb('dfe2e0')), 'rail': ('rib', rgb('54606a')),
       'wbrick': ('wbrick', (1., 1., 1.)), 'wbrick2': ('wtan', (1., 1., 1.)), 'wbrick3': ('wbrick', (.80, .80, .82)), 'wstone': ('wstone', (1., 1., 1.)), 'wconc': ('wconc', (1., 1., 1.)), 'wglass': ('wglass', (1., 1., 1.)), 'wglass2': ('wglass', rgb('c8b49a')), 'barnr': ('rib', rgb('8f3428')), 'barnw': ('rib', rgb('e4e0d2')), 'hay': ('flat', rgb('c8a84e')), 'bark': ('flat', rgb('5c4432')), 'leafA': ('flat', rgb('4e6c2e')), 'leafB': ('flat', rgb('6a8038')), 'leafC': ('flat', rgb('45602f')), 'leafP': ('flat', rgb('2c4a34')), 'flag': ('flat', rgb('b8322c')), 'dirt': ('flat', rgb('8c7552')), 'lampw': ('parts', (1., 1., 1.)), 'parts': ('parts', (1., 1., 1.)), 'signs': ('signs', (1., 1., 1.)), 'roads': ('roads', (1., 1., 1.)), 'siga': ('siga', (1., 1., 1.)), 'sigb': ('sigb', (1., 1., 1.)),
       # the old quarter of Westfield (arch_old.py)
       'brickd': ('brick', rgb('84493c')), 'copper': ('flat', rgb('6f9c88')), 'slate': ('shing', rgb('525c66')), 'gold': ('flat', rgb('d2a63c')), 'pool': ('flat', rgb('4a8496')), 'water': ('flat', rgb('cfe4ea')), 'flowR': ('flat', rgb('b8404a')), 'flowY': ('flat', rgb('dcb040')), 'flowW': ('flat', rgb('e6dcea'))}
MAT['guide'] = ('guide', (1., 1., 1.)); MAT['names'] = ('names', (1., 1., 1.))      # last: what is baked already counts by place
NIGHT = ('wbrick', 'wtan', 'wstone', 'wconc', 'wglass', 'parts', 'signs', 'roads', 'guide', 'names')
def materials():
    M = []
    for n in ('lap', 'rib', 'shing', 'flat', 'brick', 'asph', 'wbrick', 'wtan', 'wstone', 'wconc', 'wglass', 'parts', 'signs', 'roads', 'guide', 'names'):
        glow = f"    pass glow\n    {{\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive 0 0 0\n      scene_blend add\n      depth_write off\n      depth_func equal\n      fog_override true none\n      texture_unit\n      {{\n        texture rigit_b_{n}_n.png\n        tex_address_mode wrap\n        filtering trilinear\n      }}\n    }}\n" if n in NIGHT else ''
        M.append(f"material rigit_b_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient vertexcolour\n      diffuse vertexcolour\n      texture_unit\n      {{\n        texture rigit_b_{n}.png\n        tex_address_mode wrap\n        filtering trilinear\n      }}\n    }}\n{glow}  }}\n}}\n")
    # traffic lights: three lamps that change by themselves. a: along the bigger road, b: across it. 15 s green, 5 s yellow, 20 s red
    for k, on in enumerate(((255, 52, 40), (255, 196, 40), (60, 240, 120))):
        im = Image.new('RGB', (64, 160), (26, 27, 28)); d = ImageDraw.Draw(im)
        for i, dim in enumerate(((70, 16, 14), (72, 54, 14), (14, 58, 32))): d.ellipse([11, 9+i*50, 53, 51+i*50], fill=on if i == k else dim)
        im.save(OUT+'rigit_sig_%s.png' % 'ryg'[k])
    for n, seq in (('siga', 'gggyrrrr'), ('sigb', 'rrrrgggy')):
        M.append(f"material rigit_b_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      lighting off\n      texture_unit\n      {{\n        anim_texture {' '.join('rigit_sig_%s.png' % q for q in seq)} 40\n        filtering trilinear\n      }}\n    }}\n  }}\n}}\n")
    open(OUT+'rigit_buildings.material', 'w').write('\n'.join(M))
if __name__ == '__main__': tiles(); facades(); parts(); numbers(); materials()
