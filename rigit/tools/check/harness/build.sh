#!/bin/bash
cd /home/claude/ror && rm -rf engine-2026.01/rigit && cp -r ${RI:-/home/claude/rig-it}/rigit engine-2026.01/rigit
cp -ru ${RI:-/home/claude/rig-it}/source/main/. engine-2026.01/source/main/
cp -r ${RI:-/home/claude/rig-it}/resources/managed_materials/. b-ror/bin/resources/managed_materials/
for r in skeleton fonts materials textures; do [ $r = textures -a /tmp/tex.stamp -nt ${RI:-/home/claude/rig-it}/resources/textures/rigit_road.dds ] && continue; [ $r = textures ] && touch /tmp/tex.stamp; (cd ${RI:-/home/claude/rig-it}/resources/$r && rm -f /tmp/sk.zip && cmake -E tar c /tmp/sk.zip --format=zip * && cp /tmp/sk.zip /home/claude/ror/b-ror/bin/resources/$r.zip); done
lk 1800 ninja -C b-ror > /tmp/ninja.log 2>&1; R=$?; grep -E "error:|FAILED|undefined" /tmp/ninja.log | cut -c1-260 | head -20
[ $R = 0 ] && cp b-ror/bin/RigIt /home/claude/rigit-test/RigIt && echo "BUILD OK" || echo "BUILD FAILED ($R)"
