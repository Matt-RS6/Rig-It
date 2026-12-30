// Rig It: who sells vehicles. Showrooms with new ones of one make, built to order if you like, and used car lots where the salesman finds you before you find a car.
// Included by rigit_list_home.as; the buying itself is in rigit_trade.as and, for friends, in rigit_market.as.

const int DK_SOLIDE = 0, DK_KUMO = 1, DK_USED = 2;
/// Which kind each dealer in DEAL_AT is
const array<int> DEAL_KIND = {0, 1, 2, 0, 2, 1, 2, 2, 0, 1, 2}; const array<string> LOT_NAMES = {"Big Don's Used Cars", "Honest Ed's Auto Barn", "Cash Only Carl's", "Uncle Rick's Wheels"}, LOT_MEN = {"Big Don", "Honest Ed", "Carl", "Uncle Rick"};
int lotNo(int i) { int n = 0; for (int k = 0; k < i; k++) if (DEAL_KIND[k] == DK_USED) n++; return n % int(LOT_NAMES.length()); }
string dealName(int i) { int k = DEAL_KIND[i]; return k == DK_SOLIDE ? "Solide Showroom" : k == DK_KUMO ? "Morizaki Showroom" : LOT_NAMES[lotNo(i)]; }
string dealMeant(int i) { int k = DEAL_KIND[i]; return k == DK_USED ? "Used cars and trucks" : k == DK_KUMO ? "New Kumos, or built to order" : "New U1500s, or built to order"; }
string salesman(int i) { return DEAL_KIND[i] == DK_USED ? LOT_MEN[lotNo(i)] : "The salesman"; }
/// Of this make, or any for a used lot
Rig@ rigFor(int kind) { for (int n = 0; n < 60; n++) { Rig@ r = someRig(kind != DK_USED); if (kind == DK_USED || isKumo(r) == (kind == DK_KUMO)) return r; } return someRig(kind != DK_USED); }
/// What is on the sticker, and what he would take
void stickerFor(Ride@ q, int kind) { float v = worth(q.r); if (kind != DK_USED) { q.ask = floor(v * 1.30f / 50.f + 0.5f) * 50.f; q.least = q.ask; } else { q.ask = floor(v * roll(1.40f, 1.85f) / 100.f + 0.5f) * 100.f - 5.f; q.least = floor(v * roll(0.94f, 1.12f) / 10.f) * 10.f; } }

const array<string> PAINTS = {"Red", "Blue", "Green", "Cream", "Black", "Silver", "Gold", "Brown", "Teal", "Sand"};

class Dealers : Feature
{
    float say_ = 0.f, step = 0.f; int calls = 0, rounds = 0, lastNo = 0, state_ = 0; bool greeted = false; float sum = 0.f, extra = 0.f; string how = ""; Ride@ about = null; array<Ogre::SceneNode@> show; int shown = -1; array<int> orderP; int order = -1; int last = -1;
    Dealers() { id = "dealers"; }
    void leave() override { undress(); @about = null; greeted = false; last = -1; }
    void undress() { for (uint i = 0; i < show.length(); i++) if (@show[i] != null) hideNode(show[i]); show.resize(0); shown = -1; }
    bool used() { return dealer >= 0 && DEAL_KIND[dealer] == DK_USED; }
    /// Canopies over the new ones, pennants over the used ones
    void dress()
    {
        if (dealer < 0 || dealRow.length() < 3) { if (shown >= 0) undress(); return; } if (shown == dealer) return; undress(); shown = dealer;
        for (uint i = 1; i < dealRow.length(); i++) show.insertLast(spawnProp(used() ? "rigit_pennants.mesh" : DEAL_KIND[dealer] == DK_KUMO ? "rigit_canopy_m.mesh" : "rigit_canopy_s.mesh", dealRow[i], dealYaw));
    }
    void talk(string s, float secs = 5.f) { say(salesman(dealer) + ": \"" + s + "\"", secs); say_ = roll(7.f, 12.f); }
    void frame(float dt) override
    {
        dress(); if (dealer != last) { last = dealer; greeted = false; calls = 0; step = 0.f; say_ = 0.f; } if (!used() || dealMan < 0 || @me != null || @trial != null || menuId != "" || screen != SCR_NONE) return;
        vector3 m = game.personAt(dealMan); float d = flat(m, pos), lot = 1e9f; for (uint i = 0; i < dealRow.length(); i++) lot = min(lot, flat(dealRow[i], pos)); say_ -= dt; step -= dt;
        if (lot > 17.f) { if (greeted && step <= 0.f && flat(m, dealSpot) > 5.f) { step = 2.f; vector3 h = dealSpot + yawV(dealYaw, -2.2f, 1.1f); h.y = dealSpot.y; game.directPerson(dealMan, 1, h, 1.5f); } if (greeted && lot > 26.f) { greeted = false; if (lot < 34.f && calls < 1) { calls++; talk("Hey! HEY! Come back, I'll throw in the floor mats!"); } } return; }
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
        vector3 at = dealRow[dealRow.length() - 1] + yawV(dealYaw, 0.f, 0.f) + (dealRow[dealRow.length() - 1] - dealRow[dealRow.length() - 2]) * (1.25f + 0.0f); at.y = game.getSurfaceHeight(at + vector3(0, 2.f, 0)); for (uint i = 0; i < actors.length(); i++) if (@actors[i] != null && flat(actors[i].getVehiclePosition(), at) < 3.2f) { bad("Move the one that stands at the end of the row first"); return; }
        q.at = at; q.yaw = dealYaw; q.fuel = 40.f; q.town = DEPOT_TOWN[DEAL_AT[dealer]]; money -= price; play("cash"); wake(q); own(q); good("It's yours. The keys are in it, at the end of the row"); 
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
