#!/bin/bash
# pak.sh [bot.as]: build the test pack; LIGHT=1 leaves out the row of ready-made trucks on the test level
S=${RI:-/home/claude/rig-it}/rigit/scripts
[ -f "$1" ] && cp "$1" $S/roadview.as
if [ -n "$LIGHT" ]; then cp $S/rigit_game.as /tmp/pak_game.keep; sed -i 's/for (uint p = 0; p < PRESET_NAME.length(); p++) { Rig x;/for (uint p = 0; p < '${LN:-0}'; p++) { Rig x;/; s/for (uint i = 0; i < ITEM_KINDS.length(); i++) spawnItem/for (uint i = 0; i < 0; i++) spawnItem/' $S/rigit_game.as; fi
if [ -n "$START" ]; then cp $S/rigit_start.as /tmp/pak_start.keep; sed -i "s/START_TOWN.find(c.getStr())/START_TOWN.find(\"$START\")/" $S/rigit_start.as; fi
if [ -n "$HOOK" ]; then cp $S/rigit_game.as /tmp/pak_hook.keep; HOOK="$HOOK" HOOK2="$HOOK2" python3 -c '
import os
p="'$S'/rigit_game.as"; s=open(p).read(); s=s.replace("    now += dt; frameTime","    bool hk = inputs.isKeyDown(KC_F10), hk2 = inputs.isKeyDown(KC_F11); if (hk && !hkWas) { "+os.environ["HOOK"]+" } if (hk2 && !hkWas2) { "+os.environ["HOOK2"]+" } hkWas = hk; hkWas2 = hk2; "+os.environ.get("EACH","")+"\n    now += dt; frameTime",1).replace("void main() {}","void main() {}\nbool hkWas = false, hkWas2 = false; int hookN = 0, testTruck = -1; bool autoOn = false; float autoV = 11.f; int rammed = 0; vector3 camV(1,0,0); "+os.environ.get("DEFS",""),1); open(p,"w").write(s)'; fi
python3 ${RI:-/home/claude/rig-it}/rigit/tools/make_pak.py /home/claude/ror/b-ror/bin/resources /home/claude/rigit-test/rigit.pak | tail -1
[ -n "$LIGHT" ] && cp /tmp/pak_game.keep $S/rigit_game.as
[ -n "$START" ] && cp /tmp/pak_start.keep $S/rigit_start.as
[ -n "$HOOK" ] && cp /tmp/pak_hook.keep $S/rigit_game.as
rm -f $S/roadview.as
