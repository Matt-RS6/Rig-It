// Rig It: who sells vehicles. Showrooms with new ones of one make, built to order if you like, and used car lots where the salesman finds you before you find a car.
// Included by rigit_list_home.as; the buying itself is in rigit_trade.as and, for friends, in rigit_market.as.

#include "rigit_deal_places.as"    // (generated)
const int DK_SOLIDE = 0, DK_KUMO = 1, DK_USED = 2;
const array<string> LOT_NAMES = {"Big Don's Used Cars", "Honest Ed's Auto Barn", "Cash Only Carl's", "Uncle Rick's Wheels"}, LOT_MEN = {"Big Don", "Honest Ed", "Carl", "Uncle Rick"};
int lotNo(int i) { int n = 0; for (int k = 0; k < i; k++) if (DEAL_KIND[k] == DK_USED) n++; return n % int(LOT_NAMES.length()); }
string dealName(int i) { int k = DEAL_KIND[i]; return k == DK_SOLIDE ? "Solide Showroom" : k == DK_KUMO ? "Morizaki Showroom" : LOT_NAMES[lotNo(i)]; }
string dealMeant(int i) { int k = DEAL_KIND[i]; return k == DK_USED ? "Used cars and trucks" : k == DK_KUMO ? "New Kumos, or built to order" : "New U1500s, or built to order"; }
string salesman(int i) { return DEAL_KIND[i] == DK_USED ? LOT_MEN[lotNo(i)] : "The salesman"; }
/// Of this make, or any for a used lot
Rig@ rigFor(int kind) { for (int n = 0; n < 60; n++) { Rig@ r = someRig(kind != DK_USED); if (kind == DK_USED || isKumo(r) == (kind == DK_KUMO)) return r; } return someRig(kind != DK_USED); }
/// What is on the sticker, and what he would take
void stickerFor(Ride@ q, int kind) { float v = worth(q.r); if (kind != DK_USED) { q.ask = floor(v * 1.30f / 50.f + 0.5f) * 50.f; q.least = q.ask; } else { q.ask = floor(v * roll(1.40f, 1.85f) / 100.f + 0.5f) * 100.f - 5.f; q.least = floor(v * roll(0.94f, 1.12f) / 10.f) * 10.f; } }

// ---------------------------------------------------------------- the building: glass in front, the cars behind it
/// Where the cars stand, front axle there; how far each is turned toward the door; and the places out front. +x is out of the door
const array<vector3> DEAL_SLOT = {vector3(6.3f, 0.02f, -9.6f), vector3(6.3f, 0.02f, -4.7f), vector3(6.3f, 0.02f, 4.7f), vector3(6.3f, 0.02f, 9.6f), vector3(-2.0f, 0.02f, -9.2f)}, DEAL_PAD = {vector3(17.7f, 0.02f, 6.8f), vector3(17.7f, 0.02f, -6.8f), vector3(17.7f, 0.02f, 10.4f), vector3(17.7f, 0.02f, -10.4f)};
const array<float> DEAL_TURN = {18.f, 18.f, -18.f, -18.f, 0.f};
vector3 dealPoint(int i, vector3 l) { vector3 o = DEAL_POS[i] + yawV(DEAL_YAW[i], l.x, l.z); o.y += l.y - 0.02f; return o; }
vector3 dealLocal(int i, vector3 p) { vector3 d = p - DEAL_POS[i]; float a = DEAL_YAW[i] * 0.0174533f; return vector3(d.x * cos(a) - d.z * sin(a), d.y + 0.02f, d.x * sin(a) + d.z * cos(a)); }
float dealCarYaw(int i, int slot) { return DEAL_YAW[i] + 180.f + DEAL_TURN[slot]; }
/// The salesman's spot, then one for every car. The one on the stage of a showroom stands a bit higher
array<vector3> dealSpots(int i) { array<vector3> a; a.insertLast(dealPoint(i, vector3(1.6f, 0.02f, 0.6f))); for (uint k = 0; k < DEAL_SLOT.length(); k++) { vector3 l = DEAL_SLOT[k]; if (k == 4 && DEAL_KIND[i] != DK_USED) l.y = 0.10f; a.insertLast(dealPoint(i, l)); } return a; }
float dealHalf(int i) { return DEAL_KIND[i] == DK_USED ? 13.f : 15.f; }
bool inDealer(int i, float more = 0.f) { if (i < 0) return false; vector3 l = dealLocal(i, pos); return l.y > -1.f && l.y < 4.f && l.x > -9.3f && ((l.x < 9.2f + more && abs(l.z) < dealHalf(i) + 0.3f + more * 0.5f) || (l.x < 11.6f && abs(l.z) < 1.8f)); }
/// A place out front with nothing on it, -1 if there is none
int freePad()
{
    if (dealer < 0) return -1; for (uint k = 0; k < DEAL_PAD.length(); k++) { vector3 p = dealPoint(dealer, DEAL_PAD[k] - vector3(1.5f, 0, 0)); bool ok = true; for (uint i = 0; i < actors.length() && ok; i++) if (@actors[i] != null && flat(actors[i].getVehiclePosition(), p) < 3.0f) ok = false; for (uint i = 0; i < fleet.length() && ok; i++) if (fleet[i].id < 0 && flat(fleet[i].at, p) < 3.0f) ok = false; if (ok) return k; } return -1;
}
/// Sold: somebody drives it out of the building for you
void pullOut(Ride@ q)
{
    if (dealer < 0) return; int k = freePad(); if (k < 0) k = 0; q.at = dealPoint(dealer, DEAL_PAD[k]); q.yaw = DEAL_YAW[dealer] + 180.f; BeamClass@ t = actorById(q.id); if (@t != null) moveTruck(t, q.at, q.yaw);
}
// From outside you see simple shapes of them. The real ones, with everything you can open and look at, are there while you are inside
class LowCar { int no; Ogre::SceneNode@ a, b; bool on = true; }
array<LowCar@> lows; float lowT = 0.f; bool dealIn = false;
const array<string> LOW_HAVE = {"single_long_1", "single_short_0", "ext_long_2", "crew_short_2", "crew_long_3", "suv2_0", "suv4_2", "suvx_3", "single_step_short_0", "single_step_long_1", "van_panel_2", "van_passx_3", "single_flat_1", "kumo_sedan", "kumo_coupe", "kumo_wagon", "kumo_ute"};
string lowName(const Rig@ r) { string c = r.kind[S_CAB]; if (c.length() < 5) return ""; c = c.substr(4); if (!isKumo(r)) { if (r.kind[S_BED] != "") c += "_" + r.kind[S_BED].substr(4); c += "_" + r.frame; } return LOW_HAVE.find(c) >= 0 ? c : ""; }
int lowPaint(color c) { int best = 0; float b = 9.f; for (uint i = 0; i < TRADE_PAINT.length(); i++) { color p = rgb(TRADE_PAINT[i]); float d = abs(p.r - c.r) + abs(p.g - c.g) + abs(p.b - c.b); if (d < b) { b = d; best = i; } } return best; }
void lowClear() { for (uint i = 0; i < lows.length(); i++) { if (@lows[i].a != null) hideNode(lows[i].a); if (@lows[i].b != null) hideNode(lows[i].b); } lows.resize(0); dealIn = false; }
void lowPut(Ride@ q)
{
    LowCar c; c.no = q.no; string n = lowName(q.r); if (n != "") { @c.a = spawnProp("rigit_low_" + n + ".mesh", q.at, q.yaw); @c.b = spawnProp("rigit_low_" + n + "_p.mesh", q.at, q.yaw); if (@c.b != null) { Ogre::MovableObjectArray@ o = c.b.getAttachedObjects(); if (o.length() > 0) { Ogre::Entity@ e = cast<Ogre::Entity>(o[0]); if (@e != null) e.setMaterialName("rigit_low_p" + lowPaint(q.r.c1[S_HOOD])); } } } lows.insertLast(@c);
}
/// Every frame while you are near a dealer
void stockFrame(float dt)
{
    dealIn = inDealer(dealer, dealIn ? 3.f : 0.f); lowT -= dt;
    for (int i = int(lows.length()) - 1; i >= 0; i--) { Ride@ q = inList(stock, lows[i].no); if (@q == null) { if (@lows[i].a != null) hideNode(lows[i].a); if (@lows[i].b != null) hideNode(lows[i].b); lows.removeAt(i); continue; } bool on_ = q.id < 0 && !tried(q.no); if (on_ != lows[i].on) { lows[i].on = on_; if (@lows[i].a != null) lows[i].a.setVisible(on_); if (@lows[i].b != null) lows[i].b.setVisible(on_); } }
    Ride@ next = null; float b = 1e9f;
    for (uint i = 0; i < stock.length(); i++)
    {
        Ride@ q = stock[i]; bool there = false; for (uint k = 0; k < lows.length(); k++) if (lows[k].no == q.no) there = true; if (!there) lowPut(q); if (q.id >= 0 && @actorById(q.id) == null) { drop(q.r); q.id = -1; } if (@trial is q || tried(q.no)) continue;
        if (dealIn && q.id < 0) { float d = flat(q.at, pos); if (d < b) { b = d; @next = q; } } else if (!dealIn && q.id >= 0 && lowT <= 0.f) { lowT = 0.10f; doze(q); }
    }
    if (@next != null && lowT <= 0.f) { lowT = 0.12f; wake(next); }          // one after the other, the nearest first
}

const array<string> PAINTS = {"Red", "Blue", "Green", "Cream", "Black", "Silver", "Gold", "Brown", "Teal", "Sand"};

class Dealers : Feature
{
    float say_ = 0.f, step = 0.f; int calls = 0, rounds = 0, lastNo = 0, state_ = 0; bool greeted = false; float sum = 0.f, extra = 0.f; string how = ""; Ride@ about = null; array<int> lamp; bool lit = false; int litAt = -1; array<int> orderP; int order = -1; int last = -1;
    Dealers() { id = "dealers"; }
    void leave() override { lamp.resize(0); lit = false; litAt = -1; @about = null; greeted = false; last = -1; }
    bool used() { return dealer >= 0 && DEAL_KIND[dealer] == DK_USED; }
    /// The light in there
    void lights()
    {
        if (dealer < 0) { if (lit) { lit = false; for (uint k = 0; k < lamp.length(); k++) game.tintLamp(lamp[k], color(0, 0, 0, 1)); } return; } if (lit && litAt == dealer) return; lit = true; litAt = dealer; bool u = used();
        for (int k = 0; k < 4; k++) { vector3 p = dealPoint(dealer, vector3(k < 2 ? 4.2f : -3.4f, u ? 4.0f : 4.6f, k % 2 == 0 ? -7.2f : 7.2f)); if (int(lamp.length()) <= k) lamp.insertLast(game.addLamp(p, color(0.5f, 0.5f, 0.5f, 1), 14.f)); game.aimLamp(lamp[k], p, vector3(0, 0, 0)); float w = u ? 0.36f : 0.52f; game.tintLamp(lamp[k], color(w, w * 0.98f, w * (u ? 0.84f : 0.97f), 1)); }
    }
    void talk(string s, float secs = 5.f) { say(salesman(dealer) + ": \"" + s + "\"", secs); say_ = roll(7.f, 12.f); }
    void frame(float dt) override
    {
        lights(); if (dealer != last) { last = dealer; greeted = false; calls = 0; step = 0.f; say_ = 0.f; } if (!used() || dealMan < 0 || @me != null || @trial != null || menuId != "" || screen != SCR_NONE) return;
        vector3 m = game.personAt(dealMan), home = dealPoint(dealer, vector3(1.6f, 0.02f, 0.6f)); float d = flat(m, pos); say_ -= dt; step -= dt;
        if (!dealIn) { if (greeted && step <= 0.f && flat(m, home) > 1.f) { step = 2.f; game.directPerson(dealMan, 1, home, 1.5f); } if (greeted) { greeted = false; if (calls < 1) { calls++; talk("Hey! HEY! Come back, I'll throw in the floor mats!"); } } return; }
        // he comes over, and he stays with you
        if (step <= 0.f) { step = 0.6f; if (d > 2.6f) { vector3 v = m - pos; v.y = 0.f; v.normalise(); vector3 to = pos + v * 1.7f; to.y = game.getSurfaceHeight(to + vector3(0, 1.f, 0)); game.directPerson(dealMan, 1, to, d > 7.f ? 3.2f : 1.9f); } else { vector3 v = pos - m; game.directPerson(dealMan, 0, m, atan2(v.z, v.x)); } }
        if (d > 6.f) return; if (!greeted) { greeted = true; array<string> G = {"Friend! You look like somebody who drives home in a new car today.", "There he is! I said to my wife this morning, today somebody smart comes in.", "Don't move. Don't even look around. I know exactly what you need."}; talk(G[int(roll(0.f, 2.99f))], 6.f); return; }
        if (say_ > 0.f || flashTime > 0.f) return; Ride@ q = null; float b = 5.f; for (uint i = 0; i < stock.length(); i++) if (flat(stock[i].at, pos) < b) { b = flat(stock[i].at, pos); @q = stock[i]; }
        if (@q == null) { array<string> L = {"What do I have to do to put you in one of these today?", "Take your time. I close in ten minutes.", "Between us: the boss would kill me for these prices.", "My lunch is getting cold, that's how much I like you."}; talk(L[int(roll(0.f, 3.99f))]); return; }
        float s = state(q.r); bool rough = s < 0.62f; array<string> A = {"That one? One owner. A nun.", "Guy came by this morning, he's coming back with cash.", "You have an eye. That's the best one on the lot."}, B = {"The rust? That's patina. People pay extra.", "That noise is normal. They all do that.", "Runs great when it's warm. Or cold. One of the two."}; talk(rough ? B[int(roll(0.f, 2.99f))] : A[int(roll(0.f, 2.99f))]);
    }

    // ---- haggling on a used lot
    void openHaggle(Ride@ q)
    {
        @about = q; if (q.no != lastNo) { lastNo = q.no; rounds = 0; } state_ = 1; openMenu("dealers", upper(rigName(q.r))); menuNote = milesText(q.r) + ". " + upper1(stateWord(state(q.r))) + " overall.\nWhat you see: " + faults(q.r) + ".\n\n" + salesman(dealer) + ": \"" + (rounds == 0 ? "The sticker says " + cash(q.ask) + ", but for you... " + cash(q.ask) + "." : "I'm down to " + cash(q.ask) + ". You're killing me.") + "\"";
        menuLine("Buy it", cash(q.ask)); if (rounds < 4) { menuLine("Offer him " + cash(bid(q, 0.85f))); menuLine("Offer him " + cash(bid(q, 0.65f))); } menuLine("Walk away"); menuLine("Take it for a test drive", "5 minutes"); Ride@ m = spareHere(); if (@m != null) menuLine("Trade in your " + lower(rigName(m.r)), tradeDiff(q, m.r)); BeamClass@ t = actorById(truckId); if (@t != null && canSellRig() && flat(t.getVehiclePosition(), pos) < 60.f) menuLine("Trade in the one you came in, the " + lower(rigName(rig)), tradeDiff(q, rig));
    }
    float bid(Ride@ q, float k) { return floor(q.ask * k / 50.f) * 50.f; }
    /// He gives less for yours than a showroom does
    float takes(Rig@ r) { return dealerPays(r, 0.66f); }
    string tradeDiff(Ride@ q, Rig@ r) { float d = q.ask - takes(r); return d >= 0.f ? cash(d) : "you get " + cash(-d); }
    void answer(Ride@ q, float o)
    {
        rounds++; if (o >= q.least) { q.ask = o; talk(rounds == 1 ? "Done! ...I mean, ouch. Deal." : "My kids will eat soup this week. Deal.", 5.f); sign(q, "", o); return; }
        if (rounds >= 4) { q.ask = max(q.least, floor(q.ask * 0.97f)); talk("That's it. Last price. " + cash(q.ask) + ", or I sell it to my cousin."); return; }
        float mid = max(q.least, floor((q.ask * 2.f + o) / 3.f / 10.f) * 10.f); bool low = o < q.least * 0.75f; q.ask = min(q.ask, mid); talk(low ? "Ha! Good one. " + cash(q.ask) + "." : "I'd lose money. But I like your face: " + cash(q.ask) + "."); openHaggle(q);
    }
    /// The small print
    void sign(Ride@ q, string how_, float pay) { @about = q; how = how_; sum = pay; extra = 149.f + 99.f + 45.f; state_ = 2; openMenu("dealers", "SIGN HERE, HERE AND HERE"); menuNote = "The contract says:\n\nPaperwork, $149\nUndercoating, $99\nFloor mats, $45\n\n\"All standard. Everybody pays that. Just sign.\""; menuLine("Sign it", pay + extra >= 0.f ? cash(pay + extra) : "you get " + cash(-pay - extra)); menuLine("Cross all of that out", pay >= 0.f ? cash(pay) : "you get " + cash(-pay)); menuLine("Give him his pen back"); }

    // ---- a new one, the way you want it
    void openOrder()
    {
        state_ = 3; orderP.resize(0); bool kumo = DEAL_KIND[dealer] == DK_KUMO; openMenu("dealers", kumo ? "ORDER A KUMO" : "ORDER A U1500"); menuNote = "\"Straight from the factory, no miles on it. It stands here before you've signed.\""; for (uint p = 0; p < PRESET_NAME.length(); p++) if ((PRESET_FRAME[p] == KUMO) == kumo && PRESET_NAME[p] != "Tow truck") { orderP.insertLast(p); menuLine(PRESET_NAME[p], cash(orderPrice(p))); }
        menuLine("Not today");
    }
    float orderPrice(int p) { Rig r; r.preset(p); r.odo = 5.0; return floor(worth(r) * 1.34f / 50.f + 0.5f) * 50.f; }
    void openPaint(int p) { order = p; state_ = 4; openMenu("dealers", "WHAT COLOR?"); menuNote = PRESET_NAME[p] + ", " + cash(orderPrice(p)) + "."; for (uint i = 0; i < PAINTS.length(); i++) menuLine(PAINTS[i]); }
    void build(int c)
    {
        float price = orderPrice(order); if (price > money) { bad("You don't have " + cash(price)); return; } Ride q; @q.r = Rig(); q.r.preset(order); color a = rgb(TRADE_PAINT[c]); for (uint i = 0; i < NS; i++) { q.r.c1[i] = q.r.c2[i] = a; q.r.cond[i] = 1.f; q.r.dirt[i] = 0.f; } dyeRig(q.r, TRIM_STOCK); q.r.odo = q.r.eKm = double(roll(4.f, 12.f)); q.r.oilLife = q.r.clutch = 1.f;
        int pad = freePad(); if (pad < 0) { bad("No room out front. Move one of those cars first"); return; } vector3 at = dealPoint(dealer, DEAL_PAD[pad]);
        q.at = at; q.yaw = DEAL_YAW[dealer] + 180.f; q.fuel = 40.f; q.town = DEAL_TOWN[dealer]; money -= price; play("cash"); wake(q); own(q); good("It's yours. It's out front, the keys are in it"); 
    }
    void menu(int n) override
    {
        string l = n < 0 ? "" : menuItems[n]; closeMenu(); if (dealer < 0) return;
        if (state_ == 3) { if (n >= 0 && n < int(orderP.length())) openPaint(orderP[n]); return; } if (state_ == 4) { if (n >= 0 && n < int(PAINTS.length())) build(n); return; }
        Ride@ q = about; if (@q == null) return;
        if (state_ == 2) { if (n == 0) deal(q, how, sum + extra); else if (n == 1) { talk("Fine. FINE. You didn't get that from me."); deal(q, how, sum); } else talk("The pen is $4."); return; }
        if (n < 0) return; if (l == "Buy it") sign(q, "", q.ask); else if (l.findFirst("Offer him") == 0) answer(q, bid(q, n == 1 ? 0.85f : 0.65f));
        else if (l == "Walk away") { if (q.haggled) { talk("Go on then! See if I care!"); return; } q.haggled = true; float was = q.ask; q.ask = max(q.least, floor(q.ask * 0.86f / 10.f) * 10.f); talk(q.ask < was ? "Wait, wait, wait. " + cash(q.ask) + ". Today only." : "That's as low as it goes, friend.", 6.f); }
        else if (l.findFirst("Take it for") == 0) tryOut(q);
        else if (l.findFirst("Trade in the one") == 0) { string w = keepsTruck(); if (w != "") { bad(w); return; } sign(q, "came", q.ask - takes(rig)); } else if (l.findFirst("Trade in") == 0) { Ride@ m = spareHere(); if (@m != null) sign(q, "spare", q.ask - takes(m.r)); }
    }
}
Dealers@ dealersOf() { return cast<Dealers>(featureOf("dealers")); }
