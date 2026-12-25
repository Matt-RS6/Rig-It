"""How fast is it in downtown Ashburn? Six street corners, ten seconds each, with the truck, traffic and people. No picture is drawn here (there is no graphics card), so what counts is
what the processor needs for a frame, and how much the graphics card is asked to draw. The target: 60 frames a second downtown on Matt's PC (RTX 2070), which has so far meant at most LIMITS here."""
import csv, os, re, shutil, time
SPOTS = [(27300, 16430), (27700, 16900), (26900, 15900), (28160, 16100), (27450, 17300), (28300, 17000)]
LIMITS = dict(ms=24., batches=900, triangles=2.2)        # the average over all corners may not be above that
def measure(run, stop, read, LOG, STORY, say, fail, HERE, log):
    base = os.path.join(HERE, 'saves', '0.2_garage.asdata'); shutil.copy(base, STORY)
    P = ', '.join('vector3(%.1ff, 0, %.1ff)' % p for p in SPOTS)
    each = ('if (gLift.x != 0.f && @actorById(truckId) != null) { camV.x += dt; array<vector3> S = {'+P+'}; int n = int((camV.x - 6.f) / 14.f); if (camV.y == 0.f && camV.x > 3.f) { camV.y = 1.f; camV.z = -1.f; game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", truckId}}); evNext = 9999.f; } '
            'if (camV.x > 6.f && n < int(S.length()) && n != int(camV.z)) { camV.z = n; vector3 p = S[n], r, d; p.y = game.getGroundHeight(p); game.nearestLane(p, r, d); moveTruck(actorById(truckId), r, yawOf(d) + 180.f); } '
            'float u = camV.x - 6.f - n * 14.f; if (camV.x > 6.f && n < int(S.length()) && u > 13.5f && int(autoV) != 100 + n) { autoV = 100 + n; game.log("CK fps " + n + "|" + LIVE); } if (n >= int(S.length()) && autoV > 0.f) { autoV = -1.f; game.log("CK saved"); } }')
    say('downtown'); ok = run(each.replace('LIVE', 'game.getPace()'), extra=dict(SIGHT='4000', VEG='0', SMALL='2')); rows = [l.split('CK fps ', 1)[1] for l in read(LOG).split('\n') if 'CK fps' in l]; stop()
    if not ok or len(rows) < len(SPOTS): fail('downtown', 'no numbers'); return
    v = []
    for r in rows:
        m = re.search(r'([\d.]+) fps\D+([\d.]+) ms\D+(\d+) batches\D+([\d.]+) M', r); say('  corner', r.strip()[:90]); v.append([float(q) for q in m.groups()])
    n = len(v); fps = n/sum(1/q[0] for q in v); a = dict(ms=1000/fps, batches=sum(q[2] for q in v)/n, triangles=sum(q[3] for q in v)/n); worst = max(q[1] for q in v)
    say('  average %.0f fps (%.1f ms), slowest frame %.0f ms, %.0f batches, %.2f M triangles' % (fps, a['ms'], worst, a['batches'], a['triangles']))
    for k, lim in LIMITS.items():
        if a[k] > lim: fail('downtown', f'{k} {a[k]:.1f}, the limit is {lim}')
    f = os.path.join(HERE, 'history.csv'); H = list(csv.reader(open(f))) if os.path.exists(f) else []
    if H and a['ms'] > 1.25*float(H[-1][1]): fail('downtown', f"{a['ms']:.1f} ms a frame, {H[-1][0]} needed {H[-1][1]}")
    if log: open(f, 'a').write('%s,%.1f,%.0f,%.0f,%.2f\n' % (time.strftime('%Y-%m-%d')+' '+os.popen(f'git -C {HERE} log -1 --format=%h').read().strip(), a['ms'], worst, a['batches'], a['triangles']))
