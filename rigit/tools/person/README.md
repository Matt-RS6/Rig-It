# People

`python3 build_person.py` makes everything in `rigit/person` (one skeleton, body, clothes, hair, hats, tools) and the dashboard,
steering wheel and driver's place of the U1500 in `rigit/content/pickup`. `preview.py out.png` draws a sheet of people without the game.

There are no recorded animations. `source/main/gfx/Person.cpp` poses the skeleton every frame; scripts tell it what the hands
are at (`game.personReach`, `personTouch`, `setPersonTool`) and what to wear (`setPersonLook`), see `scripts/rigit_person.as`.

A new piece of clothing: a function here, its name in `TOPS`, `LEGS`, `SHOES`, `HATS`, `GLASS` or `PACKS`, and the same name at the **end** of its list in
`scripts/rigit_person.as` (backpacks: `scripts/rigit_cart.as`). Saves and friends know clothes by their number, so nothing in those lists ever moves.
What hangs lower than the hips takes its weights from `skirt()`, or the legs come through it when he sits down. Commit only the meshes that are new.
Passers-by wear what `People::Look()` lists, not what is in the wardrobe. A mesh is loaded when the first one puts it on.
