"""Rig It 2-post lift: writes rigit/content/lift/rigit_lift.truck (+ material).

A real physics machine:
  - two posts, pinned to the floor ('fixes'), each with two guide rails on its inner face
  - a carriage on each post riding the rails ('slidenodes'), pulled up by hydraulic rams ('commands2')
  - two arms per carriage ending in rubber pads; pads are contact triangles, so the vehicle's frame
    rests on them and is lifted by them
Command 1 raises, command 2 lowers (scripts drive them: rigit_lift.as, hold E / Q at the control box).

Lift frame: x runs along the bay (vehicle length), y up, z across. Posts at z = +-POST_Z.
Pads sit under the Redhorn pickup's frame rails (z +-0.45) at its lift points (1.42 m apart),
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
PAD_X = 0.71                      # pads at +-0.71 along the bay
PAD_Z = 0.45                      # under the frame rails
PAD_HX, PAD_HZ = 0.30, 0.22       # pad half-size
PAD_TOP = 0.15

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
    # two arms, each ending in a pad (4 surface corners + a keel node)
    pads = []
    for ax in (-PAD_X, PAD_X):
        cx, cz = ax, side*PAD_Z
        corners = [node(cx+sx*PAD_HX, PAD_TOP, cz+sz*PAD_HZ) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        keel = node(cx, PAD_TOP-0.10, cz)
        hook = node(cx, PAD_TOP, cz, 'h'); hooks.append(hook)   # locks onto the frame lift point above it
        pad = corners + [keel, hook]
        for i in range(6):
            for j in range(i+1, 6): beam(pad[i], pad[j])
        for p in pad:
            for c in car: beam(c, p)                  # the arm: a stiff truss back to the carriage
        pads.append(corners)
    posts.append(dict(box=box, car=car, pads=pads, rail_bottom=rails[0][0]))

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
L += ['Rig It 2-Post Lift', '', 'globals', '600, 0, rigit_lift', '', 'minimass', '20', '',
      'guid 8b2f6a1c-3d4e-4f50-9a61-7b8c9d0e1f23', 'fileinfo RHLIFT1, 147, 1', 'author design -1 Rig_It', '',
      'set_collision_range 0.12',                   # thick contact zone: the frame can't slip through a pad
      'set_node_defaults 40, 1, -1, -1', 'nodes']   # heavy steel parts: stable with stiff beams at the 0.5 ms physics step
L += [f'{i}, {x:.3f}, {y:.3f}, {z:.3f}, {o}' for i, x, y, z, o in nodes]
L += ['', 'set_beam_defaults 9000000, 6000, 1000000000, 1000000000, 0.03', 'beams']
L += [f'{a}, {b}' + (f', {o}' if o else '') for a, b, o in beams]
L += ['', 'fixes'] + [f'{n}' for n in sorted(set(fixes))]
L += ['', 'slidenodes'] + [f'{s}, {rb}, {rt}, s9000000, b1000000000, t0.002' for s, rb, rt in slides]
# commands2: node1,node2, shortRate,longRate, shortbound,longbound, keyShort,keyLong, options, description
#   (no inertia: a 0 start delay would hold the ram still; engineless machines need no engine flag)
L += ['', 'set_beam_defaults 9000000, 8000, 1000000000, 1000000000, 0.06', 'commands2']
for top, hi in cmds:
    full = RAIL_TOP - CAR_HI; short = (full - LIFT)/full
    L.append(f'{top}, {hi}, 0.07, 0.07, {short:.4f}, 1.0, 1, 2, n, Lift')
# hooks: carry the vehicle by its frame. Lock range 15 cm, only onto lockgroup 7 (frame lift points),
# two-way ('norope') so the pad can push; hookgroup -5 is locked/unlocked by rigit_lift.as
L += ['', 'hooks'] + [f'{h}, hookrange 0.15, speedcoef 0.5, maxforce 4000000, hookgroup -5, lockgroup 7, shortlimit 0.02, norope' for h in hooks]
L += ['', 'cameras', f'{anchor}, {cam_back}, {cam_left}', '',
      'submesh', 'texcoords'] + [f'{n}, {u:.3f}, {v:.3f}' for n, (u, v) in sorted(texc.items())]
L += ['cab'] + [f'{a}, {b}, {c}, {o}' for a, b, c, o in cab_tris]
L += ['', 'end', '']
open(os.path.join(OUT, 'rigit_lift.truck'), 'w').write('\n'.join(L))
open(os.path.join(OUT, 'rigit_lift.material'), 'w').write('''material rigit_lift
{
  technique
  {
    pass
    {
      ambient 0.45 0.36 0.05
      diffuse 0.95 0.72 0.08
      specular 0.3 0.3 0.3 12
      cull_hardware none
    }
  }
}
''')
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
