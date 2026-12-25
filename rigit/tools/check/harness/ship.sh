#!/bin/bash
# ship.sh: work -> main, only if the packed game runs
R=$(/home/claude/ror/smoke.sh | tail -1); echo "smoke: $R"; [ "$R" = OK ] || exit 1
cd /home/claude/rig-it && [ -z "$(git status --short | grep -v '^??')" ] || { echo "uncommitted changes"; exit 1; }
cd /home/claude/rig-hot && git merge -q --ff-only work && git push origin main 2>&1 | tail -1
