#!/bin/bash
# mk2.sh key=val ...: new-style save from base2 (spaces as _ in positions, slot values as plain kind names)
python3 - "$@" <<'P'
import sys
L=open('/home/claude/ror/base2.asdata').read().split('\n'); d=dict(l.split('=',1) for l in L[1:] if '=' in l)
d.update(step='-1',money='2000',fuel='50',items='0',jobFirst='false',keys='true',rep0='3',rep1='2',rep2='2')
for a in sys.argv[1:]:
    k,v=a.split('=',1)
    if k.startswith('slot_'): v=v+'|'+d[k].split('|',1)[1]
    elif 'Pos' in k or k.endswith('pos') or k in ('heat','home') or (k.startswith('home') and k.endswith('at')): v=v.replace('_',' ')
    d[k]=v
for k in list(d):
    if k.startswith('slot_wheel') or k=='slot_hood':
        if d[k].startswith('none') and not any(a.startswith(k) for a in sys.argv[1:]): d[k]=('wheel' if 'wheel' in k else 'hood')+'|'+d[k].split('|',1)[1]
open('/home/claude/rigit-home/.rigit/savegames/rigit_story.asdata','w').write('[game]\n'+'\n'.join(f'{k}={v}' for k,v in sorted(d.items()))+'\n')
P
