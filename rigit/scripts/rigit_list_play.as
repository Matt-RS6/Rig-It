// Rig It: what plugs into the game, second list: games, fishing, wildlife, junk yard, more work. See rigit_feature.as. Included by rigit_game.as.
#include "rigit_fish.as"
#include "rigit_junk.as"
#include "rigit_bench.as"
#include "rigit_tavern.as"
#include "rigit_wild.as"

void listPlay()
{
    plug(Fishing());
    plug(JunkYard());
    plug(Workbench());
    plug(Tavern());
    plug(Wild());
}
