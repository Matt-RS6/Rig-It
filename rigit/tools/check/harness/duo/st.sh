G=/home/claude/rigit-home2/.rigit/logs/RoR.log; H=/home/claude/rigit-home/.rigit/logs/RoR.log
for l in $H $G; do grep -a "T9 [HG] key" $l | tail -${1:-1} | sed 's/.*T9 //' | cut -c1-620; done; echo
