#!/bin/bash
# live.sh start <map> [args]: a game that keeps running and takes commands;  live.sh "commands of play.sh" ;  live.sh stop
cd /home/claude/ror
[ "$*" = stop ] && { [ -p /tmp/live.fifo ] && pgrep -f /tmp/live.ks >/dev/null && timeout 5 bash -c "echo stop > /tmp/live.fifo"; exit 0; }
if [ "$1" = start ]; then shift; M=$1; shift; rm -f /tmp/live.fifo; mkfifo /tmp/live.fifo; cat > /tmp/live.ks <<'K'
while true; do if read -r L < /tmp/live.fifo; then [ "$L" = stop ] && break; eval "$L" > /tmp/live.out 2>&1; touch /tmp/live.done; fi; done
K
  WSN=8 setsid nohup ./play.sh $M /tmp/live.ks "$@" </dev/null > /tmp/live.log 2>&1 & sleep 1; exit; fi
rm -f /tmp/live.done; echo "$*" > /tmp/live.fifo; [ "$*" = stop ] && exit; for i in $(seq 1 ${T:-400}); do [ -f /tmp/live.done ] && break; sleep 0.25; done; cat /tmp/live.out
