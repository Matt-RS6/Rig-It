#!/bin/bash
# rebuild.sh [from]: "from" = net | heights | city | late | street | ground (net: the road network, city: towns, late: the roads that came after them (late5.py), street: road and street furniture, ground: woods, map, packing)
set -e; cd ${RIGIT_WORLD:=/home/claude/world6}; S=${RIGIT_SRC:-/home/claude/rig-it}; F=${1:-city}; T=0; at(){ echo "== $1 $((SECONDS)) s"; }
case $F in net) T=6;; heights) T=5;; city) T=4;; late) T=3;; street) T=2;; ground) T=1;; esac
if [ $T -ge 6 ]; then at net; python3 net5.py; cp stage3.pkl stage3_base.pkl; fi
if [ $T -ge 5 ]; then at heights; cp stage3_base.pkl stage3.pkl; python3 finish5.py; python3 tunnels.py; cp height_roads.npy height_net_base.npy; python3 sites.py; python3 stations.py; python3 venues.py find; cp height_roads.npy height_before_city.npy; fi
if [ $T -ge 4 ]; then at city; cp height_before_city.npy height_roads.npy; python3 city5.py; cp height_roads.npy height_town.npy; cp keepmask.npy keep_town.npy; cp gardens.pkl gardens_town.pkl; cp paved_city.bin paved_town.bin; fi
if [ $T -ge 3 ]; then at late; python3 finish5.py late; python3 tunnels.py; python3 late5.py; fi
if [ $T -ge 2 ]; then at street; rm -f out/rigit_bld_* out/rigit_det_* out/rigit_glow_* out/rigit_gas_lot_*; python3 names.py; python3 street5.py; fi; python3 venues.py build; python3 traffic.py; python3 paint.py
at ground; mkdir -p /tmp/ui5; python3 forests.py; python3 textures.py; python3 places.py; python3 preview.py; python3 mapdata.py /tmp/ui5; python3 map_names.py /tmp/ui5; python3 pack.py
python3 halos.py                      # the shine around the street lamps, and where they hang
cp rigit_street_names.as rigit_sites.as rigit_places.as rigit_lots.as rigit_venues.as $S/rigit/scripts/; cp /tmp/ui5/* $S/rigit/ui/; python3 $S/rigit/tools/world/livery_site.py; python3 $S/rigit/tools/build_livery.py $S/rigit/content/world; at done
