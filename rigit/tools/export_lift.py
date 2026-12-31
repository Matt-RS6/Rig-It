"""Rig It 2-post lift: writes rigit/content/lift/rigit_lift.truck (+ material).

A real physics machine:
  - two posts, pinned to the floor ('fixes'), each with two guide rails on its inner face
  - a carriage on each post riding the rails ('slidenodes'), pulled up by hydraulic rams ('commands2')
  - two arms per carriage ending in rubber pads; pads are contact triangles, so the vehicle's frame
    rests on them and is lifted by them
Command 1 raises, command 2 lowers (scripts drive them: rigit_lift.as, hold E / Q at the control box).

Lift frame: x runs along the bay (vehicle length), y up, z across. Posts at z = +-POST_Z.
Pads sit under the Solide U1500's frame rails (z +-0.44) at its lift points (1.20 m apart),
generous enough to forgive a parking error of ~20 cm.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'content', 'lift')
os.makedirs(OUT, exist_ok=True)

POST_Z = 1.75      # post centre, across the bay
POST_HALF = 0.16   # post is 0.32 m square
POST_H = 3.6
RAIL_X = 0.10      # two guide rails per post, on its inner face
RAIL_Z = POST_Z - POST_HALF - 0.02
RAIL_BOT, RAIL_TOP = 0.02, 3.40
CAR_LO, CAR_HI = 0.12, 0.82      # carriage node heights when lowered
LIFT = 1.75                       # travel
PAD_X = (-0.52, 0.68)             # pads along the bay: the frame's lift points A3 and A5, truck origin at -1.42
PAD_Z = 0.44                      # under the frame rails
PAD_HX, PAD_HZ = 0.30, 0.22       # pad half-size
PAD_BACK = 0.10                   # the back ones end sooner behind: a Kumo's rear wheels hang right there, and came to rest on them
PAD_TOP = 0.15
SINK = 0.17                       # the contact plates sit this far under the pads you see: hooked trucks hang on the hooks alone, anything else still rests on the plates

nodes = []          # (id, x, y, z, opts)
def node(x, y, z, opt='n'):
    nodes.append((len(nodes), x, y, z, opt)); return len(nodes)-1
beams, fixes, slides, cmds, cab_tris, texc, hooks = [], [], [], [], [], {}, []
def beam(a, b, opt=''): beams.append((a, b, opt))

anchor = node(0.0, 0.0, 0.0); fixes.append(anchor)   # node 0: the lift's spawn reference (bay centre, floor)
cam_back = node(1.0, 0.0, 0.0, 'c'); cam_left = node(0.0, 0.0, 1.0, 'c'); fixes += [cam_back, cam_left]   # camera axes
posts = []
for side in (-1, 1):
    pz = side*POST_Z
    # post shell (visual + collision for bumping into it), pinned
    box = [node(x, y, pz+dz) for y in (0.0, POST_H) for x in (-POST_HALF, POST_HALF) for dz in (-POST_HALF, POST_HALF)]
    fixes += box
    for i in range(8):
        for j in range(i+1, 8): beam(box[i], box[j], 'i')
    # rails
    rz = side*RAIL_Z
    rails = []
    for rx in (-RAIL_X, RAIL_X):
        b, t = node(rx, RAIL_BOT, rz), node(rx, RAIL_TOP, rz); fixes += [b, t]; beam(b, t, 'i'); rails.append((b, t))
    # carriage: four nodes, two per rail, braced into a rigid block
    car = []
    for (rb, rt), rx in zip(rails, (-RAIL_X, RAIL_X)):
        lo, hi = node(rx, CAR_LO, rz), node(rx, CAR_HI, rz)
        car += [lo, hi]
        for cn in (lo, hi): slides.append((cn, rb, rt))
        cmds.append((rt, hi))                       # ram: rail top pulls the carriage up
    for i in range(4):
        for j in range(i+1, 4): beam(car[i], car[j])
    zref = node(-RAIL_X, CAR_LO, rz+0.15)             # carriage frame for the model
    for c in car: beam(c, zref)
    # two arms, each ending in a pad (4 surface corners + a keel node)
    pads = []
    for ax in PAD_X:
        cx, cz = ax, side*PAD_Z
        corners = [node(cx+(PAD_BACK if sx > 0 and ax > 0 else sx*PAD_HX), PAD_TOP-SINK, cz+sz*PAD_HZ, 'c') for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        keel = node(cx, PAD_TOP-SINK+0.10, cz, 'c')
        hook = node(cx, PAD_TOP, cz, 'h'); hooks.append(hook)   # locks onto the frame lift point above it
        pad = corners + [keel, hook]
        for i in range(6):
            for j in range(i+1, 6): beam(pad[i], pad[j])
        for p in pad:
            for c in car: beam(c, p)                  # the arm: a stiff truss back to the carriage
        pads.append(corners)
    posts.append(dict(box=box, car=car, pads=pads, rail_bottom=rails[0][0], zref=zref))

# triangles: posts are solid to bump into, pads are the contact surface the vehicle rests on
def quad(a, b, c, d, opt):
    cab_tris.append((a, b, c, opt)); cab_tris.append((a, c, d, opt))
for p in posts:
    b = p['box']    # index = yi*4 + xi*2 + zi
    def B(xi, yi, zi): return b[yi*4+xi*2+zi]
    for xi in (0, 1): quad(B(xi,0,0), B(xi,1,0), B(xi,1,1), B(xi,0,1), 'c')
    for zi in (0, 1): quad(B(0,0,zi), B(1,0,zi), B(1,1,zi), B(0,1,zi), 'c')
    quad(B(0,1,0), B(1,1,0), B(1,1,1), B(0,1,1), 'c')
    for c in p['pads']:
        quad(c[0], c[3], c[2], c[1], 'c')             # upward-facing pad top (one face only: a reversed twin
                                                      # in the same plane would cancel the contact push)
    # carriage plate (visual)
    car = p['car']; quad(car[0], car[1], car[3], car[2], 'n')
for a, b_, c, _ in cab_tris:
    for n in (a, b_, c):
        if n not in texc:
            x, y, z = nodes[n][1:4]; texc[n] = ((x+z)*0.5 % 1.0, y*0.5 % 1.0)

L = []
L += ['Rig It 2-Post Lift', '', 'globals', '600, 0, rigit_lift_hidden', '', 'minimass', '20', '',
      'guid 8b2f6a1c-3d4e-4f50-9a61-7b8c9d0e1f23', 'fileinfo RHLIFT1, 147, 1', 'author design -1 Rig_It', '',
      'set_collision_range 0.12',                   # thick contact zone: the frame can't slip through a pad
      'set_node_defaults 40, 1, -1, -1',
      'set_beam_defaults 2500000, 5000, 1000000000, 1000000000, 0.03', 'nodes']   # these defaults are the hooks' own: soft enough not to buzz against the light frame nodes

L += [f'{i}, {x:.3f}, {y:.3f}, {z:.3f}, {o}' for i, x, y, z, o in nodes]
L += ['', 'set_beam_defaults 9000000, 6000, 1000000000, 1000000000, 0.03', 'beams']
L += [f'{a}, {b}, i' for a, b, o in beams]
L += ['', 'fixes'] + [f'{n}' for n in sorted(set(fixes))]
L += ['', 'slidenodes'] + [f'{s}, {rb}, {rt}, s9000000, b1000000000, t0.002' for s, rb, rt in slides]
# commands2: node1,node2, shortRate,longRate, shortbound,longbound, keyShort,keyLong, options, description
#   (no inertia: a 0 start delay would hold the ram still; engineless machines need no engine flag)
L += ['', 'set_beam_defaults 9000000, 8000, 1000000000, 1000000000, 0.06', 'commands2']
for top, hi in cmds:
    full = RAIL_TOP - CAR_HI; short = (full - LIFT)/full
    L.append(f'{top}, {hi}, 0.12, 0.12, {short:.4f}, 1.0, 1, 2, n, Lift')
# hooks: carry the vehicle by its frame. Lock range 45 cm (the arms swing: a truck that was parked crooked is pulled straight on the way up), only onto lockgroup 7 (frame lift points),
# two-way ('norope') so the pad can push; hookgroup -5 is locked/unlocked by rigit_lift.as
L += ['', 'hooks'] + [f'{h}, hookrange 0.45, speedcoef 0.5, maxforce 4000000, hookgroup -5, lockgroup 7, shortlimit 0.001, norope' for h in hooks]
L += ['', 'cameras', f'{anchor}, {cam_back}, {cam_left}', '',
      'submesh', 'texcoords'] + [f'{n}, {u:.3f}, {v:.3f}' for n, (u, v) in sorted(texc.items())]
L += ['cab'] + [f'{a}, {b}, {c}, {o}' for a, b, c, o in cab_tris]
import sys; sys.path.insert(0, HERE); from build_places import Mesh
def hull(m, mat, path, w0, w1, h):          # a tapering arm along a path of (x, y, z), box section
    for (x0, y0, z0), (x1, y1, z1), wa, wb in zip(path, path[1:], (w0, (w0+w1)/2), ((w0+w1)/2, w1)):
        import math; dl = math.hypot(x1-x0, z1-z0); nx, nz = -(z1-z0)/dl, (x1-x0)/dl
        A = [(x0+nx*wa, y0, z0+nz*wa), (x0-nx*wa, y0, z0-nz*wa), (x1-nx*wb, y1, z1-nz*wb), (x1+nx*wb, y1, z1+nz*wb)]
        vs, fs = m.sub.setdefault(mat, ([], []))
        T = [(a, b+h, c) for a, b, c in A]
        for q in ((T[0], T[1], T[2], T[3]), (A[3], A[2], A[1], A[0]), (A[0], A[1], T[1], T[0]), (A[1], A[2], T[2], T[1]), (A[2], A[3], T[3], T[2]), (A[3], A[0], T[0], T[3])):
            u = [q[1][i]-q[0][i] for i in range(3)]; v = [q[3][i]-q[0][i] for i in range(3)]
            n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]; l = math.sqrt(sum(a*a for a in n)) or 1; n = [a/l for a in n]
            for sgn in (1, -1):
                k = len(vs); vs += [(p, [a*sgn for a in n], (0, 0)) for p in q]
                fs += [(k, k+1, k+2), (k, k+2, k+3)] if sgn > 0 else [(k, k+2, k+1), (k, k+3, k+2)]
flex = []
m = Mesh()
for side in (-1, 1):
    z = side*POST_Z; o = lambda a, b: (min(z+side*a, z+side*b), max(z+side*a, z+side*b))
    m.box('rigit_lift_yellow', -.19, .19, 0, POST_H, *o(.08, .16)); m.box('rigit_lift_yellow', -.19, -.13, 0, POST_H, *o(-.16, .10)); m.box('rigit_lift_yellow', .13, .19, 0, POST_H, *o(-.16, .10))   # C-section column
    m.box('rigit_lift_yellow', -.19, .19, POST_H-.10, POST_H, *o(-.16, .16)); m.box('rigit_lift_dark', -.32, .32, 0, .03, *o(-.22, .34))                 # cap, base plate
    m.box('rigit_lift_steel', -.03, .03, .05, POST_H-.15, *o(-.02, .04)); m.box('rigit_lift_dark', -.10, .10, POST_H-.02, POST_H+.12, *o(-.05, .08))       # ram, pulley box
    for x in (-.27, .27):
        for d in (-.15, .27): m.box('rigit_lift_steel', x-.025, x+.025, .03, .055, *o(d-.025, d+.025))
m.write(os.path.join(OUT, 'rigit_lift_posts.mesh')); flex.append((f'{anchor},{cam_back},{cam_left}', 'rigit_lift_posts.mesh', f'{anchor},{cam_back},{cam_left}'))
for side, p in zip((-1, 1), posts):
    m = Mesh(); z = side*RAIL_Z; o = lambda a, b: (min(z+side*a, z+side*b), max(z+side*a, z+side*b))
    m.box('rigit_lift_dark', -.125, .125, CAR_LO, CAR_HI, *o(-.05, .06)); m.box('rigit_lift_dark', -.20, .20, .10, .24, *o(-.17, -.05))     # carriage, arm hinge block
    for sx, px in zip((-1, 1), PAD_X):
        m.box('rigit_lift_steel', sx*.13-.035, sx*.13+.035, .07, .27, *o(-.14, -.07))
        hull(m, 'rigit_lift_yellow', [(sx*.13, .10, z-side*.10), (.65*px, .09, z-side*.52), (px, .07, side*PAD_Z)], .065, .045, .075)
        x = px; m.box('rigit_lift_steel', x-.05, x+.05, .05, PAD_TOP-.03, side*PAD_Z-.05, side*PAD_Z+.05); m.box('rigit_lift_dark', x-.085, x+.085, PAD_TOP-.04, PAD_TOP, side*PAD_Z-.085, side*PAD_Z+.085)
    n = f'rigit_lift_arms_{"L" if side < 0 else "R"}.mesh'; m.write(os.path.join(OUT, n))
    # frame: carriage node 0 (rail -x, low), +x = the other rail, +z from an extra node on the carriage
    ref, nx, nz = p['car'][0], p['car'][2], p['zref']; rx, ry, rz = nodes[ref][1:4]
    for mat, (vs, fs) in m.sub.items(): m.sub[mat] = ([((a-rx, b-ry, c-rz), nn, t) for (a, b, c), nn, t in vs], fs)
    m.write(os.path.join(OUT, n)); flex.append((f'{ref},{nx},{nz}', n, ','.join(str(q) for q in p['car']+[p['zref']])))
L += ['', 'flexbodies']
for r, n, f in flex: L += [f'{r}, 0, 0, 0, 0, 0, 0, {n}', f'forset {f}']
L += ['', 'end', '']
open(os.path.join(OUT, 'rigit_lift.truck'), 'w').write('\n'.join(L))
M = 'material rigit_lift_hidden\n{\n  technique\n  {\n    pass\n    {\n      colour_write off\n      depth_write off\n    }\n  }\n}\n'
for n, (r, g, b_) in dict(yellow=(.95, .74, .08), dark=(.16, .16, .18), steel=(.62, .64, .67)).items():
    M += f'material rigit_lift_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {r} {g} {b_}\n      diffuse {r} {g} {b_}\n      specular 0.25 0.25 0.25 16\n    }}\n  }}\n}}\n'
open(os.path.join(OUT, 'rigit_lift.material'), 'w').write(M)
# node numbers the control script needs (rigit_lift.as includes this)
cp = posts[1]
open(os.path.join(HERE, '..', 'scripts', 'rigit_lift_nodes.as'), 'w').write(f'''// Generated by rigit/tools/export_lift.py - node numbers in rigit_lift.truck
const int CONTROL_POST_FIRST = {cp['box'][0]};  // eight shell nodes of the post with the control box
const int RAIL_BOTTOM        = {cp['rail_bottom']};  // guide rail bottom on that post
const int CARRIAGE_HI        = {cp['car'][1]};  // carriage node on that rail
const float REST_GAP         = {CAR_HI - RAIL_BOT:.2f}f; // carriage-to-rail-bottom distance when fully lowered
const float TRAVEL           = {LIFT:.2f}f;
const int PAD_HOOK_GROUP     = -5;
''')
print(f'lift: {len(nodes)} nodes, {len(beams)} beams, {len(slides)} slide nodes, {len(cmds)} rams, {len(cab_tris)} triangles')
