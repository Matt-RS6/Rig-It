// Rig It: what plugs into the game, second list: games, fishing, wildlife, junk yard, more work. See rigit_feature.as. Included by rigit_game.as.
#include "rigit_fish.as"
#include "rigit_junk.as"
#include "rigit_bench.as"
#include "rigit_tavern.as"
#include "rigit_wild.as"
#include "rigit_trouble.as"
#include "rigit_hoops.as"
#include "rigit_paths.as"
#include "rigit_metal.as"
#include "rigit_horseshoe.as"
#include "rigit_custom.as"
#include "rigit_workshop.as"  // lifts, a generator, lights, a laptop
#include "rigit_drop.as"      // the subframe out of the bottom
#include "rigit_manual.as"    // repair manuals on the phone
#include "rigit_outfit.as"    // wipers, and sleeping in a camper
#include "rigit_folks.as"     // what people in the street say

void listPlay()
{
    plug(Fishing());
    plug(JunkYard());
    plug(Workbench());
    plug(Tavern());
    plug(Wild());
    plug(Trouble());
    plug(Hoops());
    plug(Paths());
    plug(Detecting());
    plug(Horseshoes());
    plug(Custom());
    plug(Workshop());
    plug(SubframeDrop());
    plug(Manual());
    plug(Folks());
    plug(Outfit());
}
