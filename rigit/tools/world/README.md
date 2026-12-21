# World generator

Makes the island map in `rigit/content/world`. Run in this order from a work folder holding these files:

1. `gen_height.py`: island, mountains, rivers, lakes, cities (edit `layout.py` first)
2. `roads.py`: interstates, state routes and city streets, carved into the ground (needs `gcc -O3 -o carve carve.c`)
3. `textures.py`: ground textures and blend maps
4. `buildings.py`: buildings, the capitol, collision boxes
5. `pack.py`: writes the map files (`DST` inside points at this repo)
6. `preview.py`: overview map image
