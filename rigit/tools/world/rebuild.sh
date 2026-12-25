#!/bin/bash
# rebuild.sh [from]: "from" = net | heights | city | street | ground (net: the road network, city: towns, street: road and street furniture, ground: woods, map, packing)
set -e; cd ${RIGIT_WORLD:=/home/claude/world6}; S=${RIGIT_SRC:-/home/claude/rig-it}; F=${1:-city}; T=0; at(){ echo "== $1 $((SECONDS)) s"; }
case $F in net) T=5;; heights) T=4;; city) T=3;; street) T=2;; ground) T=1;; esac
if [ $T -ge 5 ]; then at net; python3 net5.py; fi
if [ $T -ge 4 ]; then at heights; python3 finish5.py; python3 tunnels.py; python3 sites.py; python3 stations.py; python3 venues.py find; cp height_roads.npy height_before_city.npy; fi
if [ $T -ge 3 ]; then at city; cp height_before_city.npy height_roads.npy; python3 city5.py; fi
if [ $T -ge 2 ]; then at street; rm -f out/rigit_bld_* out/rigit_det_* out/rigit_glow_* out/rigit_gas_lot_*; python3 names.py; python3 street5.py; fi; python3 venues.py build; python3 traffic.py; python3 paint.py
at ground; mkdir -p /tmp/ui5; python3 forests.py; python3 textures.py; python3 places.py; python3 preview.py; python3 mapdata.py /tmp/ui5; python3 map_names.py /tmp/ui5; python3 pack.py
cp rigit_street_names.as rigit_sites.as rigit_places.as rigit_lots.as rigit_venues.as $S/rigit/scripts/; cp /tmp/ui5/* $S/rigit/ui/; python3 $S/rigit/tools/world/livery_site.py; python3 $S/rigit/tools/build_livery.py $S/rigit/content/world; at done
