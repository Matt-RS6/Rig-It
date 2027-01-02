// Rig It: what plugs into the game, first list: homes, furniture, stores, phone, trade. See rigit_feature.as. Included by rigit_game.as.
#include "rigit_town.as"
#include "rigit_furn.as"
#include "rigit_cars.as"      // co-op: whose vehicle is which
#include "rigit_wallet.as"    // co-op: everybody his own
#include "rigit_players.as"   // co-op: what a save knows about everybody
#include "rigit_night.as"     // co-op: one night for everybody
#include "rigit_coop.as"
#include "rigit_phone.as"
#include "rigit_trade.as"
#include "rigit_dealers.as"   // showrooms, used car lots
#include "rigit_market.as"    // co-op: the same for sale for everybody
#include "rigit_crane.as"
#include "rigit_bare.as"
#include "rigit_cabin.as"     // CB radio, talking in co-op
#include "rigit_nav.as"       // navigation unit: finds the way and shows it
#include "rigit_nav_ui.as"    // and where you type it in
#include "rigit_rider.as"     // co-op: what you see when you ride along
#include "rigit_tune.as"      // settings: engine computer, coilovers, camber
#include "rigit_runover.as"   // vehicles run into people on foot
#include "rigit_radio.as"     // the window of the car radio
#include "rigit_hubcap.as"    // covers on steel rims
#include "rigit_roofbox.as"   // things in the box on the roof
#include "rigit_trailer_data.as"
#include "rigit_trailers.as"  // trailers behind the hitch ball
#include "rigit_trailer_load.as"
#include "rigit_trailer_car.as"
#include "rigit_trailer_shop.as"
#include "rigit_trailer_coop.as"
#include "rigit_trailer_doors.as"

#include "rigit_bike_data.as"
#include "rigit_bikes.as"     // two wheels
#include "rigit_bike_work.as"
#include "rigit_bike_shop.as"
#include "rigit_bike_haul.as"   // on a trailer: wheel chocks, ramp, straps
#include "rigit_bike_coop.as"

void listHome()
{
    plug(Night()); plug(TownName());
    plug(Furniture());
    plug(CoOp());
    plug(Wallet());
    plug(Players());
    plug(Rider());
    plug(Phone());
    plug(Trade()); plug(Dealers());
    plug(Shops());
    plug(YardHoist());
    plug(BareView()); plug(Tuning()); plug(Cabin()); plug(Navigation()); plug(RunOver()); plug(RadioWindow()); plug(HubCaps()); plug(RoofBox()); plug(Bikes());
    plug(Trailers());
}
