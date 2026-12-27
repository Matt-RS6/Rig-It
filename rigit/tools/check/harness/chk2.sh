#!/bin/bash
# chk2.sh: chk.sh, but say what the compiler said
./chk.sh; grep -a -i "ERR" /home/claude/rigit-home/.rigit/logs/Angelscript.log | head -12
