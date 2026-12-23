"""Release notes come from CHANGELOG.md.  changelog.py <version> notes|title
A hotfix whose number isn't known yet goes under "## Next"."""
import re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(HERE, '..', '..', 'CHANGELOG.md'), encoding='utf-8').read()
v, what = sys.argv[1], sys.argv[2]; S = re.split(r'(?m)^## (?=[0-9N])', T)[1:]
pick = next((s for s in S if re.match(re.escape(v)+r'(?![0-9.])', s)), None) or next((s for s in S if s.startswith('Next')), None)
if not pick: sys.exit(f'CHANGELOG.md says nothing about {v}')
head, body = pick.split('\n', 1); slogan = head.split(' - ', 1)[1].strip() if ' - ' in head else ''
if what == 'title': print(f'Rig It {v}'+(f': {slogan}' if slogan else ' (hotfix)' if v.count('.') > 1 else ''))
else:
    body = re.sub(r'(?m)^\*Not released yet\.\*\n*', '', body).strip()
    out = (f'> **{slogan}**\n\n' if slogan else '')+re.sub(r'(?m)^### ', '## ', body)+'\n\n---\nThe whole history is in [CHANGELOG.md](https://github.com/Matt-RS6/Rig-It/blob/main/CHANGELOG.md). Found a bug? Press F8 in the game, or open an [issue](https://github.com/Matt-RS6/Rig-It/issues).\n'
    sys.stdout.buffer.write(out.encode('utf-8'))
