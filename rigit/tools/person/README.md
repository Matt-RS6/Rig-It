# People

`python3 build_person.py` makes everything in `rigit/person` (one skeleton, body, clothes, hair, hats, tools) and the dashboard,
steering wheel and driver's place of the U1500 in `rigit/content/pickup`. `preview.py out.png` draws a sheet of people without the game.

There are no recorded animations. `source/main/gfx/Person.cpp` poses the skeleton every frame; scripts tell it what the hands
are at (`game.personReach`, `personTouch`, `setPersonTool`) and what to wear (`setPersonLook`), see `scripts/rigit_person.as`.
