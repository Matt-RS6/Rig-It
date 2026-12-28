// Rig It: a place of your own in town. Every apartment you can walk into is for rent by the week or for sale: a bed, a wardrobe, a cabinet, and a numbered space in the
// lot or the garage next door if the building has one. Included by rigit_game.as. The rooms: gameplay/Interiors, see rigit_rooms.as.

class Flat { vector3 at; string town = "", id = ""; bool owned = false, town2 = false; int until = 0; array<string> store; int space = -1; bool warned = false; string what = ""; bool up = false; int lev = 0, slot = 0; float rent = 0.f; string by = ""; }          // by: who signed, see mySelf(). up: on an upper floor, at = its lobby, see rigit_lease.as
array<Flat@> flats; vector3 flatAsk; float flatTick = 0.f; int flatIn = -1; bool flatSaid = false;
bool flatKind(string k) { return k == "flats" || k == "apartments" || k == "townhome" || UP_KIND.find(k) >= 0; }
bool ownKind(string k) { return flatKind(k) || k == "house" || k == "cabin"; }          // every house you can walk into has a price, too
string flatWhat = "";                                           // "house" or "cabin", otherwise an apartment or a townhome
bool flatTown = false;                                          // a townhome: no bed downstairs, but a sofa, and a garage of its own
Flat@ flatAt(vector3 p) { if (atUpBed(p)) return upFlat(upTower.at, upLev, upSlot); for (uint i = 0; i < flats.length(); i++) if (!flats[i].up && flat(flats[i].at, p) < 2.f && abs(flats[i].at.y - p.y) < 2.5f) return flats[i];
    int r = game.roomAt(p + vector3(0, 0.3f, 0)); if (r >= 0) for (uint i = 0; i < flats.length(); i++) if (!flats[i].up && flat(flats[i].at, p) < 14.f && game.roomAt(flats[i].at + vector3(0, 0.3f, 0)) == r) { flats[i].at = p; return flats[i]; }      // same place, but the bed stands somewhere else than it did in an older version
    return null; }
string whereIs(vector3 p) { string s = placeName(p); return s == "" ? "the country" : s; }
/// Rough streets are cheap, big buildings are not
float flatRent(vector3 p) { float r = roughAt(p); int s = spaceNear(p); return floor((hoodAt(p) >= 0 ? 210.f : 130.f) * (1.15f - 0.72f * r) / 5.f) * 5.f + (s >= 0 ? 25.f : 0.f); }
float rentOf(vector3 p, bool town, string what = "") { if (atUpBed(p)) return upRent(upTower, upLev); if (what != "") return floor(flatRent(p) * (what == "house" ? 2.1f : 1.3f) / 5.f) * 5.f; return town ? floor(flatRent(p) * 1.7f / 5.f) * 5.f : flatRent(p); }
float priceOf(vector3 p, bool town, string what = "") { return floor(rentOf(p, town, what) * 52.f / 100.f + 0.5f) * 100.f; }
int spaceNear(vector3 p) { int b = -1; float bd = 48.f; for (uint i = 0; i < SPACE_AT.length(); i++) { if (abs(SPACE_AT[i].x - p.x) > 60.f) continue; float d = flat(SPACE_AT[i], p); if (d < bd) { bd = d; b = i; } } return b; }
vector3 bedOf(int room) { return game.roomPoint(room, "sleep"); }

/// Townhomes, houses and cabins: at the front door
void offerTownhome()
{
    if (roomNow >= 0 || carryId >= 0 || tutStep >= 0) return; int d = game.seenRoomDoor(pos, game.getCameraPosition(), game.getCameraDirection()); if (d < 0 || game.roomDoorKind(d) != 1) return; int r = game.roomOfDoor(d); if (r < 0) return; string rk = game.roomKind(r), hw = rk == "townhome" ? "" : rk; if (rk != "townhome" && rk != "house" && rk != "cabin") return; vector3 b = bedOf(r); if (b.length() < 1.f || @flatAt(b) != null) return;
    float rent = rentOf(b, hw == "", hw); offer("flat:front", "Rent or buy this " + rk, 0.3f, 0.5f); offerTap("room:door:" + d, game.isRoomDoorOpen(d) ? "Close the door" : "Open the door"); sideHint = cash(rent) + " a week, or yours for " + cash(priceOf(b, hw == "", hw)); townDoor = b; townWhat = hw;
}
vector3 townDoor; string townWhat = "";
void offerFlats()
{
    offerTownhome();
    if (roomNow < 0 || !ownKind(game.roomKind(roomNow)) || tutStep >= 0) { flatIn = -1; return; } vector3 b = bedOf(roomNow); if (b.length() < 1.f) return; Flat@ f = flatAt(b); vector3 l = game.roomPointLook(roomNow, "sleep"), side(l.z, 0, -l.x);
    if (flatIn != roomNow) { flatIn = roomNow; string rk = game.roomKind(roomNow); flatTown = rk == "townhome"; flatWhat = rk == "house" || rk == "cabin" ? rk : ""; }
    // what the dot is on: the bed or the sofa, the kitchen cupboards or the bookshelf, the dresser or the coat rack, and the papers on the nightstand
    string w = game.seenRoomThing(roomNow, pos, game.getCameraPosition(), game.getCameraDirection(), 2.1f); bool bed = w.findFirst("bed") == 0, shelf = w.findFirst("closet") == 0 || w == "flight" || w.findFirst("kitchen") == 0 || w.findFirst("bookshelf") == 0, robe = w.findFirst("dresser") == 0 || w.findFirst("coats") == 0 || w.findFirst("wardrobe") == 0, papers = w == "nightstand" || w.findFirst("picture") == 0 || w.findFirst("tv") == 0 || w == "fireplace";
    if (@f != null && f.owned && !shelf) return;                     // your own furniture: rigit_furn.as
    if (!bed && !shelf && !robe && !papers) return;
    if (carryId >= 0) { if (@f != null && shelf && storable(info(carried()))) offer("flat:in", "Put the " + itemTitle(carriedKind()) + " in your cabinet", 0.1f); return; }
    if (@f == null) { if (bed || papers) offer("flat:deal", "Rent or buy this " + placeWord() + ", from " + cash(rentOf(b, flatTown, flatWhat)) + " a week", 0.3f); return; }
    if (bed) offer("flat:sleep", "Sleep until morning", 0.2f); else if (shelf) offer("flat:store", "Open your cabinet", 0.2f); else if (robe) offer("flat:ward", "Open your wardrobe", 0.2f); else offer("flat:deal", f.owned ? "The deed" : "The lease: paid until " + WEEK[f.until % 7], 0.2f);
}
string placeWord() { return flatWhat != "" ? flatWhat : flatTown ? "townhome" : "apartment"; }
void openFlat(Flat@ f)
{
    float rent = rentOf(flatAsk, flatTown, flatWhat), price = priceOf(flatAsk, flatTown, flatWhat); int s = flatTown || flatWhat != "" ? -1 : spaceNear(flatAsk); bool up_ = atUpBed(flatAsk); if (up_) s = spaceNear(upTower.at); openMenu("flat", up_ ? "APARTMENT " + doorNo(upTower, upLev, upSlot) : upper(placeWord()) + " IN " + upper(whereIs(flatAsk))); bool his = @f != null && f.by != mySelf(); menuNote = flatWhat == "house" ? "A living room, a kitchen, bedrooms, and a yard to park in." : flatWhat == "cabin" ? "One room, a stove, and trees." : flatTown ? "Three floors, four bedrooms, and a garage right under it." : (up_ ? UP_NOTE[kindOn(upTower, upLev)] + "." : "One bedroom, a kitchen, neighbors.") + (s >= 0 ? " Comes with parking space number " + SPACE_NO[s] + "." : flatWhat != "" ? "" : " Street parking.") + (@f != null ? his ? " There's a friend's name on the papers." + (f.owned ? "" : " Paid until " + WEEK[f.until % 7] + ".") : f.owned ? " It's yours." : " Paid until " + WEEK[f.until % 7] + "." : "");
    if (his) { if (!f.owned) menuLine("Pay another week for your friend", cash(rent)); menuLine("Leave it"); return; }
    if (@f == null || !f.owned) { menuLine(@f == null ? "Rent it for a week" : "Another week", cash(rent)); menuLine("Buy it", cash(price)); } if (@f != null) menuLine(f.owned ? "Sell it" : "Move out", f.owned ? cash(price * 0.7f) : "");
}
void flatChoice(int n)
{
    if (n < 0) return; Flat@ f = flatAt(flatAsk); float rent = rentOf(flatAsk, flatTown, flatWhat), price = priceOf(flatAsk, flatTown, flatWhat); closeMenu(); bool buys = (@f == null || !f.owned); if (@f != null && f.by != mySelf() && (f.owned || n > 0)) return; if (buys && n == 1 && furnWant < 0) { askFurnished(placeWord(), price); return; } if (furnWant == 1) price = floor(price * (1.f + FURNISHED) + 0.5f);
    if (buys && n < 2)
    {
        if (!spend(n == 0 ? rent : price, n == 0 ? "a week's rent" : "the " + placeWord())) return; bool fresh = @f == null; if (fresh) { @f = Flat(); f.by = mySelf(); f.at = flatAsk; if (atUpBed(flatAsk)) { f.up = true; f.at = upTower.at; f.lev = upLev; f.slot = upSlot; f.rent = rent; f.id = doorNo(upTower, upLev, upSlot); } f.town = whereIs(flatAsk); f.town2 = flatTown; f.what = flatWhat; f.space = flatTown || flatWhat != "" ? -1 : spaceNear(f.at); f.until = dayCount; flats.insertLast(f); }
        if (n == 0) { f.until += 7; good("Paid until " + WEEK[f.until % 7] + " next week" + (fresh ? flatTown ? ". The beds are made" : ". The bed is made" : "")); } else { f.owned = true; newNest(flatNest(f), roomNow >= 0 && ownKind(game.roomKind(roomNow)) ? game.roomFurniture(roomNow) : game.roomFurniture(game.nearRoom(f.at, 1.5f, "sleep")), furnWant == 1); good("It's yours. The leak in the kitchen, too"); } play("cash"); saveSoon(); return;
    }
    if (@f == null) return; if (f.store.length() > 0) { bad("Take your things out of the cabinet first"); return; } if (f.owned) { float p = floor(price * 0.7f); money += p; bool had = @nestOf(flatNest(f)) != null; packUp(flatNest(f), roomNow); good("Sold, +" + cash(p) + (had ? ". The furniture is in your closet" : "")); } else say("Keys on the bed. Bye"); flats.removeAt(flats.findByRef(f)); saveSoon();
}
bool flatAction(string id)
{
    if (id.findFirst("flat:") != 0) return false; if (id == "flat:front") { flatAsk = townDoor; flatTown = townWhat == ""; flatWhat = townWhat; openFlat(null); return true; } vector3 b = roomNow < 0 ? vector3(0, 0, 0) : bedOf(roomNow); if (b.length() < 1.f) return true; Flat@ f = flatAt(b); vector3 l = game.roomPointLook(roomNow, "sleep"); string w = id.substr(5); if (w == "deal") { flatAsk = b; openFlat(f); return true; } if (@f == null) return true;
    if (w == "sleep") { array<string>@ q = game.seenRoomPiece(roomNow, pos, game.getCameraPosition(), game.getCameraDirection(), 2.4f).split(" "); if (q.length() == 5) sleepOn(roomNow, q[0], vector3(parseFloat(q[1]), parseFloat(q[2]), parseFloat(q[3])), parseFloat(q[4])); }
    else if (w == "ward") { wardSpot = pos; wardFront = l; @wardHome = null; openWardrobe(); }
    else if (w == "store") { @stored = f.store; play("door_open", pos, 0.35f); openScreen(SCR_STORE); }
    else if (w == "in") { @stored = f.store; if (putAway()) play("pick", pos); } return true;
}
/// Rent runs out; the landlord is patient for a day
void flatsFrame(float dt)
{
    flatTick -= dt; if (flatTick > 0.f) return; flatTick = 1.f;
    for (int i = int(flats.length()) - 1; i >= 0; i--)
    {
        Flat@ f = flats[i]; if (f.owned) continue; if (f.by != mySelf()) { if (!coopGuest && f.until <= dayCount && !isHere(f.by)) f.until = dayCount + 1; continue; }      // a friend pays his own, and while he is away the landlord waits
        int left = f.until - dayCount; if (left > 0) { f.warned = false; continue; }
        if (left == 0 || f.warned == false) { if (!f.warned && flashTime <= 0.f) { f.warned = true; bad("The rent for your place in " + f.town + " is due"); } continue; }
        float r = f.up ? f.rent : rentOf(f.at, f.town2, f.what); if (money >= r) { money -= r; f.until += 7; f.warned = false; say("-" + cash(r) + "  rent for your place in " + f.town, 4.f); } else if (left < -2 && !(flatIn >= 0 && flat(f.at, pos) < 20.f)) { for (uint k = 0; k < f.store.length(); k++) homeStore.insertLast(f.store[k]); bad("You lost your place in " + f.town + ". Your things are in the cabinet at the garage"); flats.removeAt(i); } saveSoon();
    }
    // your parking space
    if (moveNews != "" && now > 5.f && flashTime <= 0.f) { say(moveNews, 9.f); moveNews = ""; }
    for (uint i = 0; i < flats.length() && @me != null; i++) { int s = flats[i].space; if (s < 0 || s >= int(SPACE_AT.length())) continue; float d = flat(SPACE_AT[s], pos); if (d < 60.f && d > 3.f && me.getSpeed() < 14.f && flashTime <= 0.f && flatNear != s) { flatNear = s; say("Your parking space is number " + SPACE_NO[s], 4.f); } else if (d > 160.f && flatNear == s) flatNear = -1; }
}
int flatNear = -1; string moveNews = "";
void resetFlats() { resetLease(); flats.resize(0); flatIn = -1; flatSaid = false; flatNear = -1; }
void saveFlats(LocalStorageClass@ d)
{
    d.setInt("flats", flats.length()); for (uint i = 0; i < flats.length(); i++) { string k = "flat" + i; Flat@ f = flats[i]; d.setVector3(k + "at", f.at); d.setString(k + "town", f.town); d.setBool(k + "own", f.owned); d.setBool(k + "th", f.town2); d.setString(k + "what", f.what == "" ? "-" : f.what); d.setBool(k + "up", f.up); if (f.up) { d.setInt(k + "lev", f.lev); d.setInt(k + "slot", f.slot); d.setFloat(k + "rent", f.rent); d.setString(k + "no", f.id); } d.setInt(k + "till", f.until); d.setString(k + "by", f.by == "" ? "-" : f.by); string s = ""; for (uint n = 0; n < f.store.length(); n++) s += (n > 0 ? "&" : "") + f.store[n]; d.setString(k + "store", s == "" ? "-" : s); }
}
void loadFlats(LocalStorageClass@ d)
{
    flats.resize(0); if (!d.exists("flats")) return; int n = d.getInt("flats"); for (int i = 0; i < n && i < 40; i++) { string k = "flat" + i; Flat f; f.at = d.getVector3(k + "at"); f.town = d.getString(k + "town"); f.owned = d.getBool(k + "own"); f.until = d.getInt(k + "till"); if (d.exists(k + "by")) f.by = d.getString(k + "by"); if (f.by == "-") f.by = ""; f.town2 = d.exists(k + "th") && d.getBool(k + "th"); f.what = d.exists(k + "what") ? d.getString(k + "what") : ""; if (f.what == "-") f.what = ""; f.up = d.exists(k + "up") && d.getBool(k + "up"); if (f.up) { f.lev = d.getInt(k + "lev"); f.slot = d.getInt(k + "slot"); f.rent = d.getFloat(k + "rent"); f.id = d.getString(k + "no"); } f.space = f.town2 ? -1 : spaceNear(f.at); string s = d.getString(k + "store"); if (s != "-" && s != "") f.store = s.split("&"); flats.insertLast(f); }
    if (!otherWorld || flats.length() == 0) return;                  // another map: that house stands somewhere else now, or not at all. The money comes back, the things wait in the cabinet at the garage
    float back = 0.f; int left = 0; for (uint i = 0; i < flats.length(); i++) { Flat@ f = flats[i]; if (f.owned) back += f.up ? floor(f.rent * 52.f / 100.f + 0.5f) * 100.f : priceOf(f.at, f.town2, f.what); else back += f.up ? f.rent : flatRent(f.at); for (uint k = 0; k < f.store.length(); k++) { homeStore.insertLast(f.store[k]); left++; } }
    money += back; game.log("[RigIt] " + flats.length() + " apartments were on another map, " + cash(back) + " back"); flats.resize(0); moveNews = "The city was rebuilt, and the place you had is gone. " + cash(back) + " back" + (left > 0 ? ", your things are in the cabinet at the garage" : "");
}
