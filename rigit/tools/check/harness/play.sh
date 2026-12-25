#!/bin/bash
# play.sh <map> <keyscript> [game args...] : run the game, focus its window, then source <keyscript>
# keyscript helpers: k <key> [n]=tap, hold <key> <sec>, mouse <dx> <dy>, shot <name>, w <sec>, waitlog <pattern> <timeout>
export HOME=/home/claude/rigit-home LD_LIBRARY_PATH=/home/claude/ror/prefix/lib:/home/claude/ror/prefix/lib/OGRE LIBGL_ALWAYS_SOFTWARE=1 ALSOFT_DRIVERS=${SND:-null} ALSOFT_CONF=/home/claude/ror/alsoft.conf
MAP=$1; KS=$2; shift 2
[[ "$SKY" == Cael* || -n "$GROUND" ]] || export RIGIT_PLAIN_GROUND=1
CFG=/home/claude/rigit-home/.rigit/config/RoR.cfg
if [ -n "$PRETTY" ]; then rm -f $CFG; else cat > $CFG <<C
Vegetation=${VEG:-0}
SightRange=${SIGHT:-350}
Water effects=1
Envmap=No
Sky effects=${SKY:-Sandstorm (fastest)}
C
[ -n "$CFGX" ] && echo "$CFGX" >> $CFG
[ -n "$SMALL" ] && [ -z "$SHAD" ] && echo 'Shadow technique=No shadows (fastest)' >> $CFG
fi
LOG=/home/claude/rigit-home/.rigit/logs/RoR.log
RX=1280; RY=720; [ "$SMALL" = 2 ] && { RX=640; RY=360; }; [ "$SMALL" = 3 ] && { RX=480; RY=300; }; sed -i "s/^Video Mode=.*/Video Mode=$RX x  $RY/" /home/claude/rigit-home/.rigit/config/ogre.cfg
cd /home/claude/rigit-test; rm -f /tmp/s_*.png $LOG
Xvfb :${WSN:-9} -screen 0 ${RX}x${RY}x24 +extension GLX >/dev/null 2>&1 & X=$!; sleep 2; export DISPLAY=:${WSN:-9}
ulimit -c unlimited
if [ "$MAP" = menu ]; then env LD_PRELOAD=$PRE ./RigIt "$@" > /tmp/rig.out 2>&1 & else env LD_PRELOAD=$PRE ./RigIt -map $MAP "$@" > /tmp/rig.out 2>&1 & fi
R=$!
foc(){ W=$(xdotool search --name "Rig It" | tail -1); [ -n "$W" ] && xdotool windowfocus $W; }
k(){ for i in $(seq 1 ${2:-1}); do xdotool keydown $1; sleep 0.25; xdotool keyup $1; sleep 0.25; done; }
hold(){ xdotool keydown $1; sleep $2; xdotool keyup $1; }
P2D(){ for i in 1 2 3; do k Shift_L; sleep 0.2; done; }; P2R(){ k Shift_L; sleep 0.3; }; R2D(){ k Shift_L; k Shift_L; }; D2P(){ for i in 1 2 3; do k Control_L; sleep 0.2; done; }
mouse(){ xdotool mousemove_relative -- $1 $2; }
shot(){ import -window root /tmp/s_$1.png; }
w(){ sleep $1; }
waitlog(){ for i in $(seq 1 $2); do grep -qs "$1" $LOG && return 0; kill -0 $R 2>/dev/null || { echo "game exited"; return 1; }; sleep 1; done; echo "TIMEOUT waiting for: $1"; return 1; }
. $KS
kill $R 2>/dev/null; sleep 2; kill -9 $R 2>/dev/null; kill $X
grep -h "RigItTest" $LOG | sed 's/^.*RigItTest\] /T: /'
