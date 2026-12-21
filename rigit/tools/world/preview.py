import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from common import *
h = np.load('height_roads.npy'); M = np.load('masks.npy'); R = 1600
hs = cv2.resize(h, (R, R), interpolation=cv2.INTER_AREA); px = W/R
gy, gx = np.gradient(hs, px); shade = np.clip(0.75 + (-gx*0.7 - gy*0.7)/np.sqrt(1+gx**2+gy**2)*1.4, 0.3, 1.25)
col = np.zeros((R,R,3), np.float32)
stops = [(-1,(70,120,170)),(0.5,(214,200,150)),(4,(150,170,100)),(60,(120,150,85)),(200,(110,130,80)),(500,(120,110,95)),(1000,(140,135,130)),(1500,(235,235,240))]
for (a,ca),(b,cb) in zip(stops, stops[1:]):
    t = np.clip((hs-a)/(b-a), 0, 1)[...,None]; m = ((hs>=a)&(hs<b))[...,None]
    col = np.where(m, np.array(ca)*(1-t)+np.array(cb)*t, col)
col = np.where((hs>=1500)[...,None], np.array((235,235,240),float), col)
col *= shade[...,None]
water = cv2.resize((h < 0).astype(np.uint8), (R,R), interpolation=cv2.INTER_NEAREST).astype(bool)
d = np.clip(-hs/40, 0, 1)[...,None]
col = np.where(water[...,None], np.array((90,150,200))*(1-d)+np.array((30,70,130))*d, col)
im = Image.fromarray(np.clip(col,0,255).astype(np.uint8)); dr = ImageDraw.Draw(im)
f = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
P = lambda xz: [tuple(p) for p in (xz/W*R)]
roads = dict(INTERSTATES)
import json
for r in json.load(open('roads.json')):
    if r['cls']=='state': dr.line([tuple(p) for p in (np.array(r['xz'])/W*R)], fill=(245,220,120), width=3)
    elif r['cls'] in ('arterial','street'): dr.line([tuple(p) for p in (np.array(r['xz'])/W*R)], fill=(235,235,235), width=1)
for name, pts in roads.items(): dr.line(P(spline(pts, 60)), fill=(200,40,40), width=5)
dr.line(P(circle(BELTWAY[1], BELTWAY[2], 60)), fill=(200,40,40), width=5)
def shield(x, y, t):
    w = 15 + 9*len(t); dr.rounded_rectangle((x-w/2, y-13, x+w/2, y+13), 6, fill=(30,60,150), outline=(255,255,255), width=2); dr.text((x, y), t, fill='white', font=f(15), anchor='mm')
for name, pts in roads.items():
    s = spline(pts, 60); for_idx = [len(s)//3, 2*len(s)//3] if len(s) > 200 else [len(s)//2]
    for i in for_idx: x, y = s[i]/W*R; shield(x, y, name[2:])
c = circle(BELTWAY[1], BELTWAY[2], 60); x, y = c[len(c)//8]/W*R; shield(x, y, BELTWAY[0][2:])
for name,(cu,cv,kind,r) in CITIES.items():
    x, y = cu*R, cv*R; s = {'metro':30,'capital':26,'town':17}[kind]
    if kind == 'capital': dr.regular_polygon((x, y, 11), 5, fill=(250,210,40), outline='black')
    else: dr.ellipse((x-7,y-7,x+7,y+7), fill='white', outline='black', width=2)
    dr.text((x, y-14), name, fill='white', font=f(s), anchor='md', stroke_width=3, stroke_fill='black')
for name,(lu,lv,ru,rv) in LAKES.items(): dr.text((lu*R, lv*R+rv*R+14), name, fill=(220,240,255), font=f(14), anchor='mm', stroke_width=2, stroke_fill=(20,50,90))
dr.text((PEAK[0]*R, PEAK[1]*R), '▲ Mount Rigby', fill='white', font=f(18), anchor='mm', stroke_width=3, stroke_fill='black')
x, y = 0.74*R, 0.47*R; dr.text((x, y-6), 'Calder River', fill=(220,240,255), font=f(14), anchor='md', stroke_width=2, stroke_fill=(20,50,90))
dr.text((0.95*R, 0.30*R), 'Open\nOcean', fill=(220,240,255), font=f(26), anchor='mm', stroke_width=2, stroke_fill=(20,50,90))
km = R/W*1000*5; dr.line((40, R-40, 40+km, R-40), fill='white', width=5); dr.text((40+km/2, R-50), '5 km', fill='white', font=f(16), anchor='md', stroke_width=2, stroke_fill='black')
dr.text((R-40, 40), 'N ↑', fill='white', font=f(26), anchor='rt', stroke_width=3, stroke_fill='black')
im.save('preview.png')
