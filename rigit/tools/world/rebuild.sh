#!/bin/bash
# rebuild.sh [from]: towns, streets, ground, woods, map; "from" = city | street | ground
set -e; cd /home/claude/world5; F=${1:-city}
if [ $F = city ]; then cp height_before_city.npy height_roads.npy; python3 city5.py; fi
if [ $F != ground ]; then rm -f out/rigit_bld_* out/rigit_det_* out/rigit_glow_*; python3 street5.py; fi
python3 forests.py; python3 textures.py; python3 places.py; python3 preview.py; python3 mapdata.py /tmp/ui5; python3 pack.py
cp rigit_sites.as rigit_places.as /home/claude/rig-it/rigit/scripts/; cp /tmp/ui5/* /home/claude/rig-it/rigit/ui/
