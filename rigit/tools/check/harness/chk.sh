#!/bin/bash
# chk.sh: does every script compile? (starts to the menu and lists script errors)
cd /home/claude/ror; ./pak.sh bots/none.as >/dev/null; echo 'waitlog "Type registrations done" 60; w 9' > /tmp/chk.ks; lk 120 ./play.sh menu /tmp/chk.ks </dev/null >/dev/null 2>&1; ./slog.sh | grep -A3 "Error\|error =" | sort -u | head -${1:-30}
