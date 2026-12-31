"""Road shields and map badges as one picture, 128 px cells:  python3 icons.py <rigit/ui folder>"""
import sys, math, cairocffi as C
S = 128; COLS, ROWS = 8, 4
srf = C.ImageSurface(C.FORMAT_ARGB32, COLS*S, ROWS*S); c = C.Context(srf)
WHITE, INK, GOLD, BLUE, RED = (1,1,1), (.11,.13,.15), (.96,.74,.22), (.16,.45,.93), (.80,.18,.16)
def cell(i, j=0): c.identity_matrix(); c.reset_clip(); c.translate(i*S, j*S); c.new_path()
def rr(x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2); c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def shield(w):                                   # interstate shape: crown on top, point at the bottom
    m = w/2; c.new_path(); c.move_to(m, 12); c.curve_to(m-w*.14, 24, w*.24, 20, w*.17, 10); c.curve_to(w*.12, 22, 7, 28, 7, 58); c.curve_to(7, 90, m-w*.22, 104, m, 120)
    c.curve_to(m+w*.22, 104, w-7, 90, w-7, 58); c.curve_to(w-7, 28, w*.88, 22, w*.83, 10); c.curve_to(w*.76, 20, m+w*.14, 24, m, 12); c.close_path()
def interstate(w):
    shield(w); c.set_source_rgb(*INK); c.set_line_width(9); c.set_line_join(C.LINE_JOIN_ROUND); c.stroke_preserve(); c.set_source_rgb(.10,.25,.60); c.fill_preserve(); c.save(); c.clip()
    c.rectangle(0, 0, w, 38); c.set_source_rgb(*RED); c.fill(); c.rectangle(0, 38, w, 5); c.set_source_rgb(*WHITE); c.fill(); c.restore(); shield(w); c.set_source_rgb(*WHITE); c.set_line_width(4.5); c.stroke()
cell(0); interstate(128); cell(1); interstate(172)          # cells 0 and 1-2 (172 wide)
cell(3); rr(10, 14, 108, 100, 30); c.set_source_rgb(*INK); c.fill(); rr(16, 20, 96, 88, 25); c.set_source_rgb(*WHITE); c.fill()       # state route, one or two digits
def badge(bg, i, j=0, pin=False):
    cell(i, j)
    if pin: c.move_to(64, 126); c.line_to(44, 100); c.line_to(84, 100); c.close_path(); c.set_source_rgb(*INK); c.fill()
    c.arc(64, 60, 54, 0, 7); c.set_source_rgba(*INK, 1); c.fill(); c.arc(64, 60, 47, 0, 7); c.set_source_rgb(*bg); c.fill(); c.set_source_rgb(*WHITE); c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_join(C.LINE_JOIN_ROUND)
badge((.30,.35,.40), 4)                                     # gas pump
rr(38, 32, 34, 56, 5); c.fill(); c.rectangle(44, 39, 22, 15); c.set_source_rgb(.30,.35,.40); c.fill(); c.set_source_rgb(*WHITE); c.rectangle(33, 86, 44, 6); c.fill()
c.set_line_width(6); c.move_to(72, 60); c.line_to(80, 60); c.line_to(80, 76); c.curve_to(80, 86, 93, 86, 93, 76); c.line_to(93, 50); c.line_to(82, 38); c.stroke()
badge((.55,.38,.18), 5)                                     # depot: a crate
rr(34, 36, 60, 50, 4); c.fill(); c.set_source_rgb(.55,.38,.18); c.set_line_width(5); c.rectangle(41, 43, 46, 36); c.stroke(); c.move_to(41, 43); c.line_to(87, 79); c.stroke()
badge((.75,.22,.16), 6)                                     # garage: a wrench
c.save(); c.translate(64, 60); c.rotate(math.radians(45)); rr(-7, -14, 14, 48, 6); c.fill(); c.arc(0, -22, 18, 0, 7); c.fill(); c.set_source_rgb(.75,.22,.16); c.rectangle(-7, -44, 14, 24); c.fill(); c.restore()
badge((.18,.50,.36), 7)                                     # your truck, from the side
c.new_path()
for k, p in enumerate([(26, 74), (26, 58), (44, 55), (54, 40), (72, 40), (74, 56), (102, 56), (102, 74)]): (c.line_to if k else c.move_to)(*p)
c.close_path(); c.fill(); c.set_source_rgb(*INK)
for x in (43, 85): c.arc(x, 75, 10, 0, 7); c.fill()
c.set_source_rgb(*WHITE)
for x in (43, 85): c.arc(x, 75, 4, 0, 7); c.fill()
badge(GOLD, 0, 1, True); c.set_source_rgb(*INK); rr(57, 30, 14, 38, 6); c.fill(); c.arc(64, 82, 8, 0, 7); c.fill()       # job target
badge(BLUE, 1, 1, True); c.arc(64, 60, 19, 0, 7); c.fill()                                                                 # waypoint
badge((.45,.60,.28), 2, 1)                                  # farm: a barn
c.new_path()
for k, p in enumerate([(36, 86), (36, 56), (46, 40), (64, 32), (82, 40), (92, 56), (92, 86)]): (c.line_to if k else c.move_to)(*p)
c.close_path(); c.fill(); c.set_source_rgb(.45,.60,.28); c.rectangle(54, 64, 20, 22); c.fill()
badge((.12,.50,.51), 3, 1)                                  # livery shop: a star with stripes behind it
c.new_path()
for k in range(10): r = 21 if k % 2 == 0 else 8.6; a = math.radians(-90+36*k); (c.line_to if k else c.move_to)(76+r*math.cos(a), 58+r*math.sin(a))
c.close_path(); c.fill()
for y, x in ((45, 30), (57, 24), (69, 32)): c.new_path(); c.move_to(x, y-3); c.line_to(52, y-4); c.line_to(54, y+4); c.line_to(x, y+3); c.close_path(); c.fill()
def shape(*P):
    c.new_path()
    for k, p in enumerate(P): (c.line_to if k else c.move_to)(*p)
    c.close_path(); c.fill()
def house(bg): shape((30, 62), (64, 32), (98, 62), (88, 62), (88, 88), (40, 88), (40, 62)); c.set_source_rgb(*bg); c.rectangle(57, 66, 14, 22); c.fill()
badge((.42,.28,.55), 4, 1); house((.42,.28,.55))              # a place of yours
badge((.62,.66,.68), 5, 1); house((.62,.66,.68))              # a place for sale
badge((.86,.44,.14), 6, 1); shape((36, 50), (92, 50), (86, 88), (42, 88)); c.set_line_width(6); c.arc(64, 50, 14, math.pi, 0); c.stroke()      # a store: a shopping bag
badge((.16,.24,.42), 7, 1); shape((52, 36), (76, 36), (98, 48), (90, 64), (82, 60), (82, 88), (46, 88), (46, 60), (38, 64), (30, 48)); c.set_source_rgb(.16,.24,.42); c.arc(64, 36, 9, 0, math.pi); c.fill()   # clothes
badge((.13,.14,.16), 0, 2)                                  # drag strip: a checkered flag
c.save(); c.rectangle(44, 34, 48, 36); c.clip(); [(c.rectangle(44+12*i, 34+12*j, 12, 12), c.fill()) for i in range(4) for j in range(3) if (i+j) % 2 == 0]; c.restore(); c.set_line_width(3); c.rectangle(44, 34, 48, 36); c.stroke(); c.set_line_width(6); c.move_to(42, 32); c.line_to(42, 92); c.stroke()
badge((.72,.20,.42), 1, 2)                                  # fairground: a big wheel
c.set_line_width(5); c.arc(64, 54, 25, 0, 7); c.stroke(); c.set_line_width(3)
for k in range(8): a = k*math.pi/4; c.move_to(64, 54); c.line_to(64+25*math.cos(a), 54+25*math.sin(a)); c.stroke(); c.arc(64+25*math.cos(a), 54+25*math.sin(a), 6, 0, 7); c.fill()
c.set_line_width(5); c.move_to(64, 54); c.line_to(46, 94); c.move_to(64, 54); c.line_to(82, 94); c.stroke()
badge((.20,.42,.24), 2, 2); shape((64, 34), (98, 84), (30, 84)); c.set_source_rgb(.20,.42,.24); shape((64, 54), (78, 84), (50, 84))       # camp: a tent
badge((.10,.42,.60), 3, 2); rr(28, 40, 7, 46, 3); c.fill(); rr(28, 66, 72, 12, 3); c.fill(); rr(93, 60, 7, 26, 3); c.fill(); rr(56, 54, 38, 14, 5); c.fill(); c.arc(45, 58, 7.5, 0, 7); c.fill()       # motel: a bed
badge((.52,.34,.20), 4, 2); rr(46, 28, 36, 62, 3); c.fill(); c.set_source_rgb(.52,.34,.20); [(c.rectangle(52+j*10, 35+i*10, 5, 6), c.fill()) for i in range(4) for j in range(3)]; c.rectangle(59, 78, 10, 12); c.fill()      # apartments
badge((.24,.46,.52), 5, 2); rr(36, 40, 56, 30, 8); c.fill(); c.set_source_rgb(.24,.46,.52); c.rectangle(62.5, 42, 3, 20); c.fill(); rr(42, 60, 44, 4, 1); c.fill(); c.set_source_rgb(*WHITE); rr(28, 54, 14, 28, 6); c.fill(); rr(86, 54, 14, 28, 6); c.fill(); rr(36, 65, 56, 17, 3); c.fill(); c.rectangle(34, 82, 6, 7); c.fill(); c.rectangle(88, 82, 6, 7); c.fill()       # furniture: a sofa
badge((.58,.36,.16), 6, 2)                                  # junk yard: cars on top of each other
for k, (x, y) in enumerate(((30, 72), (35, 52), (31, 32))): shape((x, y+14), (x, y+7), (x+13, y+5), (x+20, y-1), (x+42, y-1), (x+49, y+5), (x+62, y+7), (x+62, y+14))
badge((.16,.38,.66), 7, 2)                                  # shop: a car on a two-post lift
c.rectangle(30, 32, 6, 56); c.fill(); c.rectangle(92, 32, 6, 56); c.fill(); c.rectangle(24, 85, 80, 5); c.fill(); c.rectangle(36, 60, 56, 4); c.fill(); shape((40, 57), (40, 49), (50, 47), (56, 38), (74, 38), (80, 47), (88, 49), (88, 57))
badge((.70,.16,.20), 0, 3)                                  # car dealer: a car behind glass
c.set_line_width(5); rr(30, 30, 68, 44, 3); c.stroke(); shape((38, 66), (38, 57), (49, 54), (56, 44), (74, 44), (81, 54), (91, 57), (91, 66)); c.set_source_rgb(.70,.16,.20); [(c.arc(x, 66, 5, 0, 7), c.fill()) for x in (51, 78)]; c.set_source_rgb(*WHITE); c.rectangle(28, 80, 72, 6); c.fill()
srf.write_to_png(sys.argv[1]+'/rigit_ui_icons.png')
