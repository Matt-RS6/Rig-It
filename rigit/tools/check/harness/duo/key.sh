#!/bin/bash
# key.sh h|g key [seconds]
D=8; [ $1 = g ] && D=9; export DISPLAY=:$D; W=$(xdotool search --name "Rig It" | tail -1); xdotool windowfocus $W; xdotool keydown $2; sleep ${3:-0.3}; xdotool keyup $2; sleep 0.4
