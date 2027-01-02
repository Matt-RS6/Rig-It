"""The serpentine belt: a flat ribbed loop around the pulleys, with lettering on its back so you can see it run. A mesh of its own with a material of its own,
pickup_belt: GfxActor::RigItBelt() moves that picture along with the crank. Used by truck/engines.py and kumo/power.py."""
import math
WIDE, THICK, PITCH = .030, .0095, .24                                   # Matt: thicker than the real thing, so it can be seen moving in there. PITCH: once the picture, in metres
def hull(C):
    """[(a, b, r)] -> the circles the belt touches, in order, each with the angles where it comes on and goes off"""
    n = 720; out = []
    for k in range(n):
        t = 2*math.pi*k/n; i = max(range(len(C)), key=lambda q: C[q][0]*math.cos(t)+C[q][1]*math.sin(t)+C[q][2])
        if out and out[-1][0] == i: out[-1][2] = t
        else: out.append([i, t, t])
    if len(out) > 1 and out[0][0] == out[-1][0]: l = out.pop(); out[0][1] = l[1]-2*math.pi
    return out
def path(C, step=.014):
    """points around all of it, anticlockwise, with the way out at each"""
    P = []
    for i, t0, t1 in hull(C):
        a, b, r = C[i]; m = max(2, math.ceil((t1-t0)*(r+THICK)/step)+1)
        for j in range(m): t = t0+(t1-t0)*j/(m-1); P.append((a+r*math.cos(t), b+r*math.sin(t), math.cos(t), math.sin(t)))
    Q = []                                                              # the straight runs in short pieces, too: light and lettering look better on them
    for p, q in zip(P, P[1:]+P[:1]):
        Q.append(p); m = int(math.hypot(q[0]-p[0], q[1]-p[1])/.06)
        for j in range(1, m+1): f = j/(m+1); Q.append(tuple(x+(y-x)*f for x, y in zip(p, q)))
    return Q
def loop(bpy, T, part, C, at, place, wide=WIDE):
    """C: pulleys (a, b, radius) in the plane, at: middle of the belt along the axle, place(a, b, c) -> a point of the model. It becomes an object of `part`"""
    P = path([(a, b, r+.0005) for a, b, r in C]); n = len(P); L = [0.]
    for p, q in zip(P, P[1:]+P[:1]): L.append(L[-1]+math.hypot(q[0]-p[0]+(q[2]-p[2])*THICK, q[1]-p[1]+(q[3]-p[3])*THICK))
    f = max(1, round(L[-1]/PITCH))/L[-1]; e = .0018; w = wide/2
    prof = [(-w, 0, .52), (w, 0, .98), (w, THICK-e, .47), (w-e, THICK, .45), (e-w, THICK, .05), (-w, THICK-e, .03)]      # along the axle, off the pulleys, u: the back is on the left half of the picture, the ribs on the right
    v = []; F = []; U = []; k = len(prof)
    for a, b, x, y in P: v += [place(a+x*h, b+y*h, at+c) for c, h, _ in prof]
    for i in range(n):
        j = (i+1) % n
        for q in range(k): r = (q+1) % k; F.append((i*k+q, j*k+q, j*k+r, i*k+r)); ua, ub = prof[q][2], prof[r][2]; ub = .52 if q == k-1 else ub; ua, ub = (.03, .01) if q == k-1 else (.49, .47) if q == 1 else (ua, ub); U += [(ua, L[i]*f), (ua, L[i+1]*f), (ub, L[i+1]*f), (ub, L[i]*f)]
    me = bpy.data.meshes.new(part); me.from_pydata([tuple(p) for p in v], [], F); me.materials.append(T.material('belt')); uv = me.uv_layers.new(name='belt')
    for i, q in enumerate(U): uv.data[i].uv = q
    c = sum((me.polygons[q].normal.dot(me.polygons[q].center-type(me.polygons[q].center)(place(C[0][0], C[0][1], at))) for q in range(3, len(F), k)))
    if c < 0: me.flip_normals()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40)); o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o); T.parts.setdefault(part, []).append(o); return o
def picture(path_):
    """64 x 256: left the back with its print, right the ribs"""
    from PIL import Image, ImageDraw, ImageFont
    import glob, random; random.seed(5); W, H = 256, 1024; im = Image.new('RGB', (W, H), (30, 31, 33)); d = ImageDraw.Draw(im)
    for y in range(0, H, 8): d.line((0, y, 127, y), fill=(37, 38, 40), width=2)                                           # the weave
    for i in range(6): x = 134+i*20; d.rectangle((x, 0, x+12, H), fill=(46, 47, 50)); d.rectangle((x+13, 0, x+19, H), fill=(14, 14, 15))
    for y in range(0, H, 128): d.line((128, y, 255, y), fill=(72, 72, 70), width=5)
    f = ImageFont.truetype(sorted(glob.glob('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))[0], 62); t = Image.new('L', (H, 128), 0); q = ImageDraw.Draw(t); q.text((40, 26), 'RIG IT  6 RIB', font=f, fill=255); q.rectangle((560, 20, 590, 108), fill=255); q.rectangle((610, 20, 622, 108), fill=255); q.text((690, 26), 'THIS WAY', font=f, fill=255) if 0 else q.rectangle((800, 50, 980, 78), fill=255)
    m = t.rotate(90, expand=True); im.paste((196, 190, 160), (0, 0), m.crop((0, 0, 128, H))); im.resize((64, 256), Image.LANCZOS).save(path_)
