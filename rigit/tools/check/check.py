#!/usr/bin/env python3
"""The release check. Before every release: does the game start, load the island, load each of the old saves in saves/, save again, load that again, and is everything still there?
And how fast is it downtown? Runs on the Linux test build (harness/ holds the scripts that build, pack and start it; they expect it in ROR, see README.md).

    check.py                every save, then the frame rate
    check.py 0.3 0.4.1      only the saves whose names begin like that
    check.py --fps          only the frame rate
    check.py --switch       only going from save to save and to the menu in one running game
Ends with OK, or with a list of what went wrong and exit code 1. Results: last.txt, one line for each release in history.csv (--log)."""
import os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROR = os.environ.get('ROR', '/home/claude/ror'); HOME = os.environ.get('RIGIT_HOME', '/home/claude/rigit-home')+'/.rigit'
STORY = HOME+'/savegames/rigit_story.asdata'; LOG = HOME+'/logs/RoR.log'; ALOG = HOME+'/logs/Angelscript.log'; bad = []; out = []
def say(*a): t = ' '.join(map(str, a)); out.append(t); print(t, flush=True)
def fail(who, what): bad.append(f'{who}: {what}'); say('  FAIL', what)
def read(p):
    try: return open(p, errors='replace').read()
    except OSError: return ''
def save_of(p): return dict(l.split('=', 1) for l in read(p).split('\n') if '=' in l)
vec = lambda s: [float(v) for v in s.replace('_', ' ').split()[:3]]
def dist(a, b): return ((a[0]-b[0])**2+(a[2]-b[2])**2)**.5
# what the game does while it is watched: says how things are after 7 and 15 seconds, saves, and is done
FACTS = '''BeamClass@ t = actorById(truckId); vector3 p = t.getVehiclePosition(); game.log("CK " + int(camV.y) + "|" + spot(p) + "|" + f1(game.getSurfaceHeight(p + vector3(0, 1.5f, 0))) + "|" + f1(t.getSpeed()) + "|" + f1(health * 100.f) + "|" + spot(game.getPersonPosition()) + "|" + f0(money) + "|" + spot(gLift) + "|" + (moved ? 1 : 0) + "|" + (otherWorld ? 1 : 0) + "|" + spot(t.getNodePosition(0)));'''
EACH = 'if (gLift.x != 0.f && @actorById(truckId) != null) camV.x += dt; if ((camV.y == 0.f && camV.x > 7.f) || (camV.y == 1.f && camV.x > 15.f)) { '+FACTS+' camV.y += 1.f; if (camV.y == 2.f) { save(); game.log("CK saved"); } }'
def quick():
    """nogl.so swallows the drawing calls: there is no graphics card here, and the game should run at its own pace"""
    so = '/tmp/nogl.so'
    if not os.path.exists(so): subprocess.run(['gcc', '-O2', '-shared', '-fPIC', '-o', so, HERE+'/harness/nogl.c', '-ldl'], check=True)
    open('/tmp/nogl.on', 'w').close(); os.environ['PRE'] = so
def run(each, hook2='', extra={}, done='CK saved', wait=240):
    env = dict(os.environ, HOOK=' ', HOOK2=hook2 or ' ', EACH=each, **{**dict(SIGHT='1500', SND='null', SMALL='1'), **extra}); sh = lambda c, **k: subprocess.run(c, shell=True, cwd=ROR, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **k)
    sh('timeout 20 ./live.sh stop'); time.sleep(3)
    for p in (LOG, ALOG):
        if os.path.exists(p): os.remove(p)
    sh('./pak.sh bots/eval.as'); sh('./live.sh start rigit_world.terrn2 -runscript roadview.as'); t0 = time.time()
    while time.time()-t0 < wait and done not in read(LOG): time.sleep(2)
    return done in read(LOG)
def stop(): subprocess.run('timeout 20 ./live.sh stop', shell=True, cwd=ROR, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(3)
def errors(who):
    e = [l for l in (read(LOG)+read(ALOG)).split('\n') if re.search(r'xceptionString|xceptionFunction|Error = |FATAL|ErrorPopup', l) and 'asdata' not in l and 'mods.cache' not in l]
    if e: fail(who, 'errors in the log: '+' / '.join(sorted({re.sub(r'^[\d:]+ ', '', l)[:160] for l in e})[:3]))
def items(d): return sorted(d.get(f'item{i}', '?') for i in range(int(d.get('items', 0))))
def stores(d): return sorted(sum([v.split('&') if k.endswith('store') else [v] for k, v in d.items() if re.match(r'(home\d+store\d+|flat\d+store|store\d+)$', k) and v], []))
def parts(d): return {k: v.split('|')[0] for k, v in d.items() if k.startswith('slot_')}
def homes(d): return sorted(v.replace('Harbor City/', 'Ashburn/') for k, v in d.items() if re.match(r'home\d+id$', k))
def check(name, path):
    say(name); src = save_of(path); shutil.copy(path, STORY); two = []
    for turn in (1, 2):
        if not run(EACH): fail(name, f'load {turn}: '+('the story did not come up' if 'RigIt] map' not in read(LOG) else 'no answer from the game')); errors(name); stop(); return
        errors(f'{name}, load {turn}'); F = [l.split('CK ', 1)[1].split('|') for l in read(LOG).split('\n') if 'CK 0|' in l or 'CK 1|' in l]; a, b = F[0], F[1]; stop(); now = save_of(STORY); two.append(now); who = f'{name}, load {turn}'
        p, q = vec(a[1]), vec(b[1]); drop = max(abs(p[1]-q[1]), 0)
        if q[1] < float(b[2])-1.5: fail(who, f'the truck is under the ground: {q} ground {b[2]}')
        if dist(p, q) > .6 or drop > .5: fail(who, f'the truck does not stand still: {dist(p, q):.1f} m, {drop:.1f} m down in 8 s')
        if float(b[4]) < float(a[4])-1: fail(who, f'you get hurt just standing there: {a[4]} to {b[4]}')
        old = src if turn == 1 else two[0]; other = b[9] == '1' or b[8] == '1'
        if not other and dist(vec(old['truckPos']), q) > 4: fail(who, f"the truck was at {old['truckPos']}, now {b[1]}")
        if not other and dist(vec(old['playerPos']), vec(b[5])) > 4: fail(who, f"you were at {old['playerPos']}, now {b[5]}")
        if turn == 2 and other: fail(who, 'still thinks the save is from another map')
        m0, m1 = float(old.get('money', 0)), float(now.get('money', 0))
        if m1 < m0-.5 or (m1 > m0+.5 and not (other and int(old.get('flats', 0)))): fail(who, f'money {m0:.0f} is {m1:.0f}')
        A, B = parts(old), parts(now); gone = {k: (v, B.get(k)) for k, v in A.items() if v != 'none' and B.get(k, 'none') == 'none'}
        if gone: fail(who, f'parts missing on the truck: {gone}')
        I, J = items(old)+stores(old), items(now)+stores(now); lost = [k for k in I if I.count(k) > J.count(k)]
        if lost and turn == 2 or [k for k in lost if 'door' not in k and 'engine' not in k and 'spring' not in k and 'shock' not in k]: fail(who, f'things missing: {sorted(set(lost))}')
        if set(homes(old))-set(homes(now)): fail(who, f'homes missing: {sorted(set(homes(old))-set(homes(now)))}')
        if turn == 2 and int(old.get('flats', 0)) != int(now.get('flats', 0)): fail(who, f"apartments: {old.get('flats')} are {now.get('flats')}")
    say('  truck', b[1], ' you', b[5], ' $'+b[6], ' things', len(items(now))+len(stores(now)), ' homes', len(homes(now)), ' apartments', now.get('flats', 0))
def switch():
    """One running game: from save to save, back to the menu and in again, with Escape first, the way a player does it. Everything the island puts into the scene has to come down in the right order"""
    say('switching saves in a running game'); D = os.path.dirname(STORY)+'/'; F = ['0.4.1_harbor_city', '0.3_westfield_garage', '0.4.4_apartment_upstairs']; slots = ['rigit_story', 'rigit_story_2', 'rigit_story_3']; old = {q: (open(D+q+'.asdata', 'rb').read() if os.path.exists(D+q+'.asdata') else None) for q in slots}
    for q, f in zip(slots, F): shutil.copy(f'{HERE}/saves/{f}.asdata', D+q+'.asdata')
    subprocess.run('./pak.sh', shell=True, cwd=ROR, stdout=subprocess.DEVNULL); a, b, c = slots; way = [a, 'menu', b, c, a, 'menu', c, b, 'menu', 'end']
    for p in (LOG, ALOG, HOME+'/config/RoR.cfg'):                # no settings: full vegetation, water, sky and shadows, like a new player has
        if os.path.exists(p): os.remove(p)
    env = dict(os.environ, HOME=os.path.dirname(HOME), LD_LIBRARY_PATH=f'{ROR}/prefix/lib:{ROR}/prefix/lib/OGRE', LIBGL_ALWAYS_SOFTWARE='1', ALSOFT_DRIVERS='null', DISPLAY=':7', LD_PRELOAD='/tmp/nogl.so', RIGIT_SWITCHTEST='12 '+' '.join(way)); x = subprocess.Popen(['Xvfb', ':7', '-screen', '0', '640x360x24', '+extension', 'GLX'], env={k: v for k, v in env.items() if k != 'LD_PRELOAD'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(2)
    try: code = subprocess.run(['./RigIt'], cwd=os.path.join(os.path.dirname(ROR), 'rigit-test'), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900).returncode
    except subprocess.TimeoutExpired: code = 'it hangs'
    x.terminate(); x.wait(); n = read(LOG).count('switch test '); up = read(LOG).count('TERRAIN LOADING DONE'); want = sum(q in slots for q in way)
    if code != 0 or n != len(way) or up != want: fail('switching saves', f'exit {code} after step {n} of {len(way)} ({(way+["?"])[max(n-1, 0)]}), the island came up {up} times of {want}')
    errors('switching saves'); say(f'  {n} steps, the island {up} times, exit {code}')
    for q, v in old.items():
        if v is None: os.path.exists(D+q+'.asdata') and os.remove(D+q+'.asdata')
        else: open(D+q+'.asdata', 'wb').write(v)
if __name__ == '__main__':
    quick(); a = sys.argv[1:]; only = [q for q in a if not q.startswith('--')]; keep = STORY+'.keep'; os.path.exists(STORY) and shutil.copy(STORY, keep)
    try:
        if '--switch' in a or not a or a == ['--log']: switch()
        if '--fps' not in a and '--switch' not in a:
            for f in sorted(os.listdir(HERE+'/saves')):
                if f.endswith('.asdata') and (not only or any(f.startswith(q) for q in only)): check(f[:-7], f'{HERE}/saves/{f}')
        if not only and '--switch' not in a:
            import fps; fps.measure(run, stop, read, LOG, STORY, say, fail, HERE, '--log' in a)
    finally:
        stop(); os.path.exists(keep) and shutil.move(keep, STORY); subprocess.run('./pak.sh', shell=True, cwd=ROR, stdout=subprocess.DEVNULL)
    say('OK' if not bad else f'{len(bad)} things went wrong:\n'+'\n'.join('  '+q for q in bad)); open(HERE+'/last.txt', 'w').write('\n'.join(out)+'\n'); sys.exit(bool(bad))
