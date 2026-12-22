# World generator

Makes the island map in `rigit/content/world`. All of it is original, made by these scripts. They run from a work folder that
holds them and their in-between files (the paths inside point at `/home/claude/world5` and `/home/claude/rig-it`).

From nothing:

1. `gen_height.py`, `gen_relief.py`: island, mountains, rivers (towns and interstates are in `layout.py`)
2. `terrace.py`: flattens the ground under every town
3. `net5.py`: the road network: town streets, state routes between all towns, exits (`route.py`, `pathfind.c` find the way through hills)
4. `finish5.py`: one smooth height profile over the whole network, ramps, and the land carved to fit it (`gcc -O3 -o carve carve.c`)
5. `tunnels.py`, `stations.py`, `sites.py`: tunnel mouths, gas stations, the garage and the job sites; then keep a copy of `height_roads.npy` as `height_before_city.npy`

After that `rebuild.sh` does the rest, `rebuild.sh street` or `rebuild.sh ground` only the last part of it:

6. `city5.py`: a building on every lot (`arch.py` is the kit of buildings, `sheets5.py` the walls, windows and signs by day and night)
7. `street5.py`: lamps, sidewalks, crossings, signals, signs, and the meshes (`ogremesh.py` writes them)
8. `forests.py`: trees, bushes and hedgerows; `textures.py`: what covers the ground
9. `places.py`, `preview.py`, `mapdata.py`, `pack.py`: positions for the scripts, the in-game map, and the finished files

10. `livery_site.py`: the livery shops. It changes the finished files, so run it after every `pack.py`; `../build_livery.py content/world` makes the building

`tour.py` and `tour.as` drive a real truck along any road in the game and measure bumps. `diag5.py` and `draw5.py` check and draw the network.
A save remembers where the garage stood, so moving it is fine: everything in it moves along.
