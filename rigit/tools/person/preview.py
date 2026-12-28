"""Sheet of people, without the game: python3 preview.py out.png"""
import sys, numpy as np, cv2
from build_person import *
COL = dict(white=(230,230,224), eye=(26,20,18), lash=(31,23,20), dark=(23,20,20), sole=(31,28,26), metal=(158,161,166), reflect=(209,214,204), glass=(8,9,11), clear=(190,205,215))
def draw(img, x0, y0, pieces, yaw, scale, ymid):
    c, s = np.cos(yaw), np.sin(yaw); F = []
    for p, col in pieces:
        for m, P, _ in p.q:
            Q = np.array([[q[0]*c+q[2]*s, q[1], -q[0]*s+q[2]*c] for q in P]); n = -np.cross(Q[1]-Q[0], Q[2]-Q[0]); l = np.linalg.norm(n)
            if l < 1e-10 and len(P) > 3: n = -np.cross(Q[2]-Q[0], Q[3]-Q[0]); l = np.linalg.norm(n)
            if l < 1e-10 or n[0]/l <= .0: continue                       # seen from +x
            n = n/l; k = .50+.55*max(0, n @ (np.array([.6, .75, .35])/1.03)); F.append((Q[:, 0].mean()+(.002 if m in ('eye', 'lash') else 0), Q, np.clip(np.array(col.get(m, COL.get(m, (255, 0, 255))))*k, 0, 255)))
    F.sort(key=lambda f: f[0])
    for _, Q, c_ in F: cv2.fillConvexPoly(img, np.round(np.stack([x0-Q[:, 2]*scale*-1, y0-(Q[:, 1]-ymid)*scale], 1)*16).astype(np.int32), [float(v) for v in c_[::-1]], cv2.LINE_AA, 4)
def look(t, skin, hr, hc, tp, tc, lg, lc, sh, sc, *more):
    s = dict(skin=skin, lip=tuple(int(v*.78) for v in skin)); L = [(body(t), s), (brows(), dict(c1=hc))]
    hat_ = [m for m in more if m[0] == 'hat']
    if hr: L.append((hair(hr, bool(hat_)), dict(c1=hc, c2=(40, 40, 40))))
    L += [(TOPS[tp](t), dict(c1=tc[0], c2=tc[1])), (LEGS[lg](t), dict(c1=lc[0], c2=lc[1])), (shoe(sh), dict(c1=sc[0], c2=sc[1]))]
    for m in more: f = dict(hat=hat, beard=beard, eyes=glasses, gloves=lambda k: {'': gloves, 'weld': gloves_weld, 'thin': gloves_thin}[k](), watch=lambda _: watch(), belt=lambda _: toolbelt(t), pack=lambda k: PACKS[k](t) if k else backpack(t))[m[0]](m[1]); L.append((f, dict(c1=m[2], c2=m[3] if len(m) > 3 else m[2])))
    return L
if __name__ == '__main__':
    A, Bk, C, D = (214, 160, 128), (120, 78, 54), (236, 188, 158), (172, 118, 82)
    P = [look('m', A, 'short', (62, 42, 30), 'flannel', ((150, 40, 36), (34, 30, 34)), 'jeans', ((52, 74, 112), (40, 56, 88)), 'boots', ((122, 82, 48), (60, 44, 34)), ('beard', 'stubble', (72, 52, 40))),
         look('m', Bk, 'buzz', (24, 18, 16), 'hivis', ((255, 120, 20), (40, 40, 44)), 'work', ((116, 98, 70), (92, 78, 56)), 'boots', ((60, 52, 48), (30, 28, 28)), ('hat', 'hardhat', (245, 200, 30), (30, 30, 30)), ('gloves', '', (200, 170, 110), (90, 70, 50))),
         look('f', C, 'ponytail', (150, 84, 40), 'denim', ((70, 100, 146), (52, 74, 112)), 'jeans', ((40, 44, 52), (30, 32, 40)), 'sneakers', ((200, 60, 70), (240, 240, 240)), ('eyes', 'shades', (20, 20, 20))),
         look('m', D, 'mullet', (90, 62, 40), 'tee', ((60, 62, 66), (0, 0, 0)), 'shorts', ((140, 128, 100), (110, 100, 80)), 'sneakers', ((240, 240, 240), (60, 90, 180)), ('hat', 'trucker', (30, 60, 120), (235, 235, 230)), ('beard', 'handlebar', (90, 62, 40))),
         look('f', Bk, 'curly', (30, 20, 18), 'hoodie', ((90, 60, 130), (70, 46, 104)), 'sweats', ((120, 122, 126), (100, 102, 106)), 'sneakers', ((30, 30, 34), (220, 220, 220))),
         look('m', C, 'slick', (190, 160, 110), 'jacket', ((60, 42, 32), (44, 30, 24)), 'jeans', ((60, 66, 84), (44, 50, 66)), 'western', ((96, 60, 36), (60, 36, 22)), ('hat', 'western', (110, 80, 52), (40, 28, 20)), ('beard', 'full', (170, 130, 80)), ('eyes', 'aviator', (190, 170, 110))),
         look('m', A, None, (120, 120, 124), 'coverall', ((44, 66, 104), (200, 200, 200)), 'work', ((44, 66, 104), (34, 52, 84)), 'boots', ((40, 36, 34), (24, 22, 22)), ('beard', 'long', (150, 150, 152)), ('belt', '', (120, 80, 46), (150, 104, 62))),
         look('f', D, 'bob', (28, 22, 22), 'work', ((150, 176, 196), (240, 240, 240)), 'rolled', ((84, 110, 150), (130, 156, 190)), 'boots', ((150, 104, 60), (90, 60, 36)), ('eyes', 'reading', (150, 40, 40)), ('watch', '', (40, 40, 40), (200, 200, 205)), ('pack', '', (60, 90, 70), (40, 60, 48)))]
    img = np.full((1500, 2000, 3), (206, 196, 186), np.uint8)
    for i, q in enumerate(P): draw(img, 130+i*248, 380, q, -.5, 400, .9); draw(img, 130+i*248, 1130, q, 2.5+.35, 400, .9)
    im2 = np.full((560, 2000, 3), (206, 196, 186), np.uint8)
    for i, q in enumerate(P): draw(im2, 130+i*248, 300, q, -.45, 760, 1.66)
    cv2.imwrite(sys.argv[1], np.vstack([img, im2]))
