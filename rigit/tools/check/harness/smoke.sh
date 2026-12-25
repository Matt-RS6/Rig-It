#!/bin/bash
# smoke.sh: a new player's folder, the packed game, does the story come up? Prints OK or what went wrong
cd /home/claude/ror; S=${RI:-/home/claude/rig-it}/rigit/scripts; rm -f $S/roadview.as; ./pak.sh | tail -1; rm -f /home/claude/rigit-test/hotfix.pak
mv /home/claude/rigit-home/.rigit /tmp/rigit_keep.$$; echo 'waitlog "RigIt. map" 200; w 12; shot smoke; hold w 3; w 2' > /tmp/smoke.ks
mkdir -p /home/claude/rigit-home/.rigit/config; cp /tmp/rigit_keep.$$/config/ogre.cfg /home/claude/rigit-home/.rigit/config/
SMALL=2 SIGHT=300 lk 400 ./play.sh rigit_world.terrn2 /tmp/smoke.ks </dev/null > /tmp/smoke.txt 2>&1
L=/home/claude/rigit-home/.rigit/logs; R=OK; grep -qh "RigIt\] map Calder County, story" $L/RoR.log || R="FAIL: the story did not load"; E=$(grep -h 'xception\|FATAL' $L/RoR.log $L/Angelscript.log | grep -v 'mods.cache\|asdata' | head -2 | cut -c1-200); [ -n "$E" ] && R="FAIL: $E"; grep -q "ErrorPopup" $L/RoR.log && R="FAIL: $(grep -h ErrorPopup $L/RoR.log | head -1)"
cp $L/RoR.log /tmp/smoke.log; rm -rf /home/claude/rigit-home/.rigit; mv /tmp/rigit_keep.$$ /home/claude/rigit-home/.rigit; echo "$R"
