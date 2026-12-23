"""drive.py <routes.json> [names...]: writes the bot that drives a real truck over routes and measures steps in the ground, jolts and whether it
arrives (drive.as). routes: [{"name", "kmh", "pts": [[x, y, z], ...]}], y over sea level"""
import json, sys, os
from layout import *
R = json.load(open(sys.argv[1])); R = [r for r in R if len(sys.argv) < 3 or r['name'] in sys.argv[2:]]; q = lambda L: '{'+', '.join(L)+'}'; HERE = os.path.dirname(os.path.realpath(__file__))
s = open(HERE+'/drive.as').read().replace('{NAMES}', q('"%s"' % r['name'] for r in R)).replace('{KMHS}', q('%.0f' % r['kmh'] for r in R)).replace('{PTSS}', q('"%s"' % ';'.join('%.2f,%.2f,%.2f' % (a, b+50, c) for a, b, c in r['pts']) for r in R)).replace('{LIMIT}', os.environ.get('LIMIT', '40'))
open('/home/claude/ror/bots/_drive.as', 'w').write(s); print(len(R), 'routes')
