// Rig It: ordinary buildings with a door you can open. The rooms: engine, gameplay/Interiors; what is in them: tools/interiors.
// Here: working the doors, who stands behind the counter, who is at home, and what you can do there. Included by rigit_game.as.

int roomNow = -1, roomWas = -1, hostId = -1, hostRoom = -1, clerkRoom = -1; float hostTalk = 0.f, roomTick = 0.f, greetWait = 0.f; array<int> greeted;
bool indoors() { return roomNow >= 0; }
uint mixed(uint a, uint b) { uint h = a * 374761393 + b * 668265263; h = (h ^ (h >> 13)) * 1274126177; return h ^ (h >> 16); }
int dayNo() { return int(now / 1440.f); }

// ---- people at home ----
const array<string> AT_HOME = {"Can I help you?", "Shoes off, please.", "You're not the pizza guy.", "If it's about the truck, I sold it already.", "Wrong house, pal. Nice wallpaper though, right?", "Oh good, the plumber. You're three weeks late.", "I have a dog. He's just very quiet.", "Whatever you're selling, I already have two.", "Close the door, you're letting the heat out.", "My brother-in-law has a U1500. It's in pieces.", "You break it, you bought it. That goes for the couch too.", "Is that oil on your boots?"};
const array<string> AT_CHURCH = {"All are welcome. Even truckers.", "Mind the third pew, it's seen things.", "Come to pray for your transmission?"}, AT_SCHOOL = {"Hall pass?", "The kids are gone. So is the chalk.", "You look a little old for third grade."};
void leaveHost() { if (hostId >= 0) game.removePerson(hostId); hostId = -1; hostRoom = -1; }
void meetHost(int r)
{
    string k = game.roomKind(r); vector3 p = game.roomPoint(r, "host"); if (hostRoom == r || p.length() < 1.f || flatKind(k)) return; leaveHost(); hostRoom = r; if (mixed(r, dayNo()) % 100 >= (k == "church" || k == "school" ? 80 : 42)) return;
    vector3 d = pos - p; hostId = game.addPerson("", p + vector3(0, 0.02f, 0), atan2(d.z, d.x)); hostTalk = 1.4f;
}
void hostFrame(float dt)
{
    if (hostId < 0) return; vector3 p = game.personAt(hostId); if (flat(p, pos) > 26.f) { leaveHost(); return; } if (hostTalk <= 0.f || roomNow != hostRoom) return; hostTalk -= dt; if (hostTalk > 0.f) return;
    string k = game.roomKind(hostRoom); array<string> L = k == "church" ? AT_CHURCH : k == "school" ? AT_SCHOOL : AT_HOME; say("\"" + L[mixed(hostRoom, 7) % L.length()] + "\"", 5.f);
}

// ---- behind the counter ----
class Goods { array<string> kind, name; array<int> cost; string note; void food(string n, int c, float quick_, float fast) { kind.insertLast("eat " + num(quick_) + " " + num(fast)); name.insertLast(n); cost.insertLast(c); } void thing(string k) { kind.insertLast(k); name.insertLast(kindName(k)); cost.insertLast(int(kindCost(k))); } void deed(string k, string n, int c) { kind.insertLast(k); name.insertLast(n); cost.insertLast(c); } }
Goods@ goodsOf(int r)
{
    Goods g; string k = game.roomKind(r), b = game.roomName(r);
    if (b == "DINER" || k == "diner") { g.note = "\"Coffee's hot, the pie is from today.\""; g.food("Coffee", 2, 600, 0); g.food("Cheeseburger and fries", 8, 0, 900); g.food("Apple pie", 4, 0, 420); }
    else if (b == "CAFE") { g.note = "\"Name for the cup?\""; g.food("Espresso", 3, 720, 0); g.food("Coffee", 2, 600, 0); g.food("Bagel", 3, 0, 360); }
    else if (b == "BAKERY") { g.note = "\"Careful, those are still warm.\""; g.food("Cinnamon roll", 3, 0, 420); g.food("Loaf of bread", 4, 0, 600); g.food("Coffee", 2, 600, 0); }
    else if (b == "DONUTS") { g.note = "\"Half dozen is cheaper than therapy.\""; g.food("Glazed donut", 1, 0, 180); g.food("Box of six", 5, 0, 900); g.food("Coffee", 2, 600, 0); }
    else if (b == "PIZZA") { g.note = "\"No pineapple. Don't ask.\""; g.food("Slice of pepperoni", 3, 0, 420); g.food("Whole pizza", 14, 0, 1200); g.food("Soda", 2, 180, 0); }
    else if (b == "TAVERN") { g.note = "\"Keys on the bar if you're having more than a root beer.\""; g.food("Root beer", 2, 180, 0); g.food("Peanuts", 1, 0, 180); g.food("Steak sandwich", 9, 0, 960); }
    else if (b == "GROCERY" || k == "market") { g.note = "\"Bags are free, advice is extra.\""; g.food("Sandwich", 4, 0, 600); g.food("Beef jerky", 3, 0, 240); g.food("Energy drink", 3, 480, 0); g.thing("coolant"); }
    else if (b == "LIQUOR") { g.note = "\"I need to see some ID. Just kidding, I can see you.\""; g.food("Soda", 2, 180, 0); g.food("Beef jerky", 3, 0, 240); }
    else if (b == "PHARMACY") { g.note = "\"The doctor is out. The vitamins are in.\""; g.food("Vitamins", 6, 300, 300); g.food("Cough drops", 2, 60, 0); }
    else if (b == "BUTCHER") { g.note = "\"Fresh today. Mostly.\""; g.food("Smoked sausage", 4, 0, 540); g.food("Beef jerky", 3, 0, 240); }
    else if (b == "HARDWARE") { g.note = "\"If we don't have it, you don't need it.\""; array<string> t = {"gascan", "oil", "coolant", "atf", "drain_pan", "patch", "air_gauge", "pads", "compressor"}; for (uint i = 0; i < t.length(); i++) g.thing(t[i]); }
    else if (b == "PAWN") { g.note = "\"I buy, I sell, I don't ask.\" Bring a part to the counter to sell it."; array<string> t = {"bat", "revolver", "ammo_38", "air_gauge", "gascan"}; for (uint i = 0; i < t.length(); i++) g.thing(t[i]); }
    else if (b == "SPORTS") { g.note = "\"Batting practice is outside, please.\""; g.thing("bat"); g.deed("look", "Try on shoes and caps", 0); }
    else if (b == "BARBER") { g.note = "\"The usual?\""; g.deed("look", "Haircut and beard", 12); }
    else if (b == "SHOES" || b == "TAILOR" || b == "OPTICIAN") { g.note = b == "OPTICIAN" ? "\"Better like this, or like this?\"" : "\"That's your size, trust me.\""; g.deed("look", "Try something on", 0); }
    else if (k == "motel") { g.note = "Room " + b; g.deed("bed", "Sleep until morning", 35); }
    else return null; return g;
}
const array<string> CLERK_SAY = {"Just looking? Everybody's just looking.", "Slow day. You're the highlight so far.", "That one's not for sale. Neither is that one.", "If you need me I'll be right here. It's where they keep me.", "We close when I say we close.", "My cousin drives a truck like yours. Drove."};
Goods@ shopOf = null; int shopRoom = -1;
void openGoods(int r)
{
    @shopOf = goodsOf(r); shopRoom = r; string k = game.roomKind(r);
    if (k == "police") { openSheriff(null); return; }
    if (@shopOf == null) { say("\"" + (k == "bank" ? "Your account? It's in your pocket, sir." : k == "post office" ? "Nothing for you today. Plenty for your neighbor." : k == "library" ? "Shhh." : k == "town hall" ? "Take a number. It's one. You're the only one here." : k == "clinic" || k == "hospital" ? "You look fine. Next!" : k == "lobby" || k == "apartments" ? "Visitors sign in. Not that anyone does." : CLERK_SAY[mixed(r, 3) % CLERK_SAY.length()]) + "\"", 5.f); return; }
    openMenu("goods", game.roomName(r) == "" || k == "motel" ? upper(k) : game.roomName(r)); menuNote = shopOf.note; for (uint i = 0; i < shopOf.name.length(); i++) menuLine(shopOf.name[i], shopOf.cost[i] == 0 ? "free" : cash(shopOf.cost[i]));
}
void goodsChoice(int n)
{
    if (@shopOf == null || n < 0 || n >= int(shopOf.kind.length())) { closeMenu(); return; } string k = shopOf.kind[n]; if (k == "bed" && wantedNow()) { closeMenu(); bad("Not with the police looking for you"); return; } if (shopOf.cost[n] > 0 && !spend(shopOf.cost[n], lower(shopOf.name[n]))) return; closeMenu();
    if (k.findFirst("eat ") == 0) { array<string>@ f = k.split(" "); float q = parseFloat(f[1]), s = parseFloat(f[2]); if (q > wired) wired = q; if (s > fed) fed = s; play("pick", pos); good(shopOf.name[n] + (q > 0.f ? ". Quick hands for " + int(q / 60.f) + " minutes" : "") + (s > 0.f ? ". You run faster for " + int(s / 60.f) + " minutes" : "")); }
    else if (k == "look") { wardSpot = pos; vector3 l = game.roomPointLook(shopRoom, "clerk"); wardFront = l; @wardHome = null; openWardrobe(); }
    else if (k == "bed") { vector3 l = game.roomPointLook(shopRoom, "sleep"); bedFoot = game.roomPoint(shopRoom, "sleep") - l * 0.2f + vector3(0, 0.62f, 0); bedDir = l * -1.f; bedSide = vector3(-l.z, 0, l.x); startNap(1, null); }
    else if (pocketThing(k)) { if (!toPocket(k)) money += shopOf.cost[n]; else good(kindName(k) + " in your pocket"); }
    else { vector3 side = vector3(-fwd.z, 0, fwd.x) * 0.9f; ItemClass@ a = spawnItem(k, vector3(pos.x, pos.y + 0.05f, pos.z) + side, 0.f); if (@a == null) { money += shopOf.cost[n]; bad("Out of stock"); } else good(kindName(k) + " is right beside you"); }
    saveSoon();
}

// ---- every frame ----
void offerRooms()
{
    if (@me != null) return; int d = game.nearRoomDoor(pos, fwd);
    if (d >= 0) { int k = game.roomDoorKind(d); bool o = game.isRoomDoorOpen(d); offer("room:door:" + d, (o ? "Close the " : "Open the ") + (k == 5 ? "roll-up door" : k == 6 ? "barn" : "door"), 0.35f); }
    if (roomNow < 0) return; string kind = game.roomKind(roomNow); vector3 t = game.roomPoint(roomNow, "till");
    if (kind != "leasing" && t.length() > 1.f && clerkRoom == roomNow && flat(pos, t) < 1.7f && facing(game.roomPoint(roomNow, "clerk"), 0.4f))
    {
        ItemClass@ c = carried(); if (@c != null && game.roomName(roomNow) == "PAWN" && sellValue(info(c)) >= 0.5f) offer("room:sell", "Sell the " + itemTitle(info(c).kind) + " for " + cash(sellValue(info(c)) * 0.8f), 0.05f, 1.0f); else offer("room:talk", @goodsOf(roomNow) != null || kind == "police" ? "See what they have" : "Talk", 0.2f);
    }
    if (kind == "motel") { vector3 b = game.roomPoint(roomNow, "sleep"); if (b.length() > 1.f && flat(pos, b) < 1.6f) offer("room:talk", "Rent this room", 0.3f); }
}
bool roomAction(string id)
{
    if (id.findFirst("room:") != 0) return false; array<string>@ f = id.split(":");
    if (f[1] == "door") { int d = parseInt(f[2]); bool o = !game.isRoomDoorOpen(d); game.setRoomDoor(d, o); vector3 h = game.roomDoorAt(d) + vector3(0, 1.f, 0); game.personTouch(h, 0.6f); play(game.roomDoorKind(d) == 1 ? "door_open" : "switch", h, 0.6f); }
    else if (f[1] == "talk") openGoods(roomNow);
    else if (f[1] == "sell") { ItemClass@ c = carried(); if (@c == null) return true; float v = sellValue(info(c)) * 0.8f; string n = itemTitle(info(c).kind); destroyCarried(); money += v; play("cash"); good("+" + cash(v) + "  sold the " + n); saveSoon(); }
    return true;
}
/// The one who works in the nearest store, unless one of the places of rigit_homes.as is nearer
void roomClerk(bool taken)
{
    if (taken) { clerkRoom = -1; return; } int r = game.nearRoom(ear(), 24.f, "clerk"); if (r == clerkRoom) return; clerkRoom = r; if (r < 0) { game.setClerk(false, vector3(0, 0, 0), 0.f); return; }
    vector3 p = game.roomPoint(r, "clerk"), l = game.roomPointLook(r, "clerk"); game.setClerk(true, p + vector3(0, 0.02f, 0), atan2(l.z, l.x), game.roomKind(r) == "police" ? clerkLook(HK_SHERIFF) : "");
}
void roomsFrame(float dt)
{
    roomTick -= dt; hostFrame(dt); if (roomTick > 0.f) return; roomTick = 0.25f; roomNow = @me != null ? -1 : game.roomAt(pos + vector3(0, 0.3f, 0)); if (roomNow == roomWas) return; roomWas = roomNow; if (roomNow >= 0) meetHost(roomNow);
}
