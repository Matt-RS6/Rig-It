// Rig It: buying and selling bikes, ordering parts for them, their page on the phone. Hangs in rigit_bikes.as. Included by rigit_list_home.as.
// The Kumo showrooms have them: both are Morizaki's. A new one is rolled out front. Parts come to the nearest garage like everything you order by phone.
const string BIKE_LINE = "See the two-wheelers"; const float TWOSTROKE_COST = 9.f;
const array<string> BX_ID = {"twostroke", CHOCK, BRAMP}, BX_NAME = {"Two-stroke oil, one quart", "Wheel chock for a trailer", "Loading ramp, 7 feet"}, BX_ABOUT = {"Good for 16 gallons of gas", "Bolts to the deck of a flatbed or a box trailer and holds the front wheel", "Aluminum. Hooks onto the back of a trailer"}; const array<float> BX_COST = {TWOSTROKE_COST, CHOCK_COST, BRAMP_COST};      // what isn't a part
bool sellsBikes() { return dealer >= 0 && DEAL_KIND[dealer] == DK_KUMO; }
string bikeTitle(Bike@ b) { return BIKE_TITLE[b.kind]; }
float bikeWorth(Bike@ b) { float parts = 0.f, whole = 0.f; for (uint k = 0; k < BK_ID.length(); k++) { int s = BK_SLOT[k]; if (b.mine(s) && b.part[s] == BK_ID[k]) parts += BK_COST[k] * (0.25f + 0.75f * b.cond[s]); } Bike n(b.kind); n.stock(color(1, 1, 1, 1)); for (uint i = 0; i < n.part.length(); i++) if (n.part[i] != "") whole += BK_COST[bikeKind(n.part[i])]; return floor(BIKE_COST[b.kind] * 0.72f * min(1.25f, parts / max(1.f, whole)) * (0.62f + 0.38f * exp2(-b.odo / 9000.0)) / 5.f) * 5.f; }
bool bikeThing(string k) { return bikeKind(k) >= 0 || BX_ID.find(k) >= 0; }
string bikeThingName(string k) { int i = bikeKind(k); return i >= 0 ? BK_TITLE[i] : BX_NAME[max(0, BX_ID.find(k))]; }
/// Fresh from the store: in the color of your bike
void bikeDressNew(ItemClass@ a, string k) { if (@a == null) return; if (bikeKind(k) < 0) { if (k != "twostroke") paintItem(a, rgb(0xd98a1e), rgb(0xd98a1e), 0.f); return; } color c = bikes.length() > 0 ? bikes[0].paint[0] : rgb(TRADE_PAINT[1]); paintItem(a, c, color(0.60f, 0.61f, 0.60f, 1), 0.f); }

class BikeShop
{
    int page = 0, kind = -1, slot_ = -1; array<int> what; array<Bike@> mine_;
    void leave() { page = 0; mine_.resize(0); slot_ = -1; }
    bool offers() { return false; }
    void page_(int p, string title) { page = p; what.resize(0); openMenu("bikes", title); }
    void line(int w, string a, string b = "") { what.insertLast(w); menuLine(a, b); }
    void open()
    {
        page_(1, "MORIZAKI TWO-WHEELERS"); menuNote = "\"Same people, half the wheels. They stand out front once you've paid. Parts for them? Your phone, under Two wheels.\""; for (uint k = 0; k < BIKE_ID.length(); k++) line(k, BIKE_TITLE[k], cash(BIKE_COST[k])); for (uint i = 0; i < BX_ID.length(); i++) line(50 + i, BX_NAME[i], cash(BX_COST[i])); mine_.resize(0);
        for (uint i = 0; i < bikes.length(); i++) if (bikes[i].friend == mySelf() && flat(bikes[i].at, pos) < 90.f) { line(100 + mine_.length(), "Sell your " + bikeTitle(bikes[i]), cash(bikeWorth(bikes[i]))); mine_.insertLast(bikes[i]); } line(-1, "Never mind");
    }
    void menu(int n)
    {
        int p = page, w = n >= 0 && n < int(what.length()) ? what[n] : -1; page = 0; closeMenu(); if (w < 0) return;
        if (p == 1 && w >= 50 && w < 100) { int i = w - 50; if (!spend(BX_COST[i], lower(BX_NAME[i]))) return; play("cash"); if (!toHands(BX_ID[i])) { money += BX_COST[i]; bad("Your hands are full"); } return; }
        if (p == 1 && w >= 100) { Bike@ b = mine_[w - 100]; if (bikes.findByRef(b) < 0) return; if (b.boxed.length() > 0) { bad("Empty the box on it first"); return; } float v = bikeWorth(b); loseBike(b); earn(v, "for the " + BIKE_TITLE[b.kind]); return; }
        if (p == 1) { kind = w; page_(2, upper(BIKE_TITLE[w])); menuNote = BIKE_ABOUT[w] + "\n\nWhat color?"; for (uint i = 0; i < PAINTS.length(); i++) line(i, PAINTS[i], i == 0 ? cash(BIKE_COST[w]) : ""); line(-1, "Not today"); return; }
        if (p == 2) buy(kind, rgb(TRADE_PAINT[w]));
    }
    bool toHands(string k) { if (carryId >= 0) return false; ItemClass@ a = spawnItem(k, pos + fwd * 0.7f + vector3(0, 1.1f, 0), 0.f); if (@a == null) return false; bikeDressNew(a, k); carryId = a.getId(); return true; }
    Bike@ buy(int k, color c)
    {
        if (dealer < 0) return null; if (money + 0.01f < BIKE_COST[k]) { bad("You need " + cash(BIKE_COST[k]) + ", you have " + cash(money)); return null; } int pad = freePad(); if (pad < 0) { bad("There's no room out front. Move something"); return null; }
        money -= BIKE_COST[k]; play("cash"); vector3 at = dealPoint(dealer, DEAL_PAD[pad]); for (int i = 0; i < 4; i++) { vector3 q = dealPoint(dealer, DEAL_PAD[pad] + vector3(-0.5f, 0, -1.8f + i * 1.2f)); bool free = true; for (uint n = 0; n < bikes.length(); n++) if (flat(bikes[n].at, q) < 1.1f) free = false; if (free) { at = q; break; } }
        Bike@ b = newBike(k, c, at, DEAL_YAW[dealer] + 180.f); b.fuel = BIKE_TANK[k] * 0.6f; b.was = -1.f; if (@b.it() != null) { EngineClass@ e = b.it().getEngine(); if (@e != null) e.setFuel(b.fuel); } way = vector2(at.x, at.z); hasWay = true; saveSoon(); good("It's yours. It stands out front. V is the key, F starts it"); return b;
    }
    bool action(string w) { return false; }

    // ---- on the phone
    void phone(Phone@ p)
    {
        if (slot_ < 0)
        {
            p.title("Two wheels"); if (bikes.length() == 0) p.words("You have none yet. The Kumo showrooms sell them, ask the salesman."); else p.head(coopOn ? "Here" : "Yours");
            for (uint i = 0; i < bikes.length(); i++) { Bike@ b = bikes[i]; string s = formatFloat(b.odo / 1.609344, "", 0, 0) + " miles, oil " + int(b.oil * 100.f + 0.5f) + "%, belt " + int(b.condOf("belt") * 100.f + 0.5f) + "%, rings " + int(b.condOf("piston") * 100.f + 0.5f) + "%. " + formatFloat(flat(b.at, pos) / 1609.f, "", 0, 1) + " miles away"; if (p.row((b.friend == mySelf() ? "" : ownerOf(b.friend) + ": ") + bikeTitle(b), s, "find")) { way = vector2(b.at.x, b.at.z); hasWay = true; closeScreen(); good("Waypoint set to it"); return; } }
            p.head("Order parts"); for (uint i = 0; i < BX_ID.length(); i++) if (p.row(BX_NAME[i], BX_ABOUT[i], cash(BX_COST[i]), money >= BX_COST[i] + phoneFee(""))) { order(BX_ID[i], BX_COST[i]); return; }
            for (uint s = 0; s < BS_ID.length(); s++) { int n = 0; for (uint k = 0; k < BK_ID.length(); k++) if (BK_SLOT[k] == int(s)) n++; if (p.row(BS_TITLE[s], BS_USE[s], n == 1 ? "" : n + " kinds")) { slot_ = s; p.scrollTo_ = p.scroll = 0.f; return; } } return;
        }
        p.title(BS_TITLE[slot_]); p.words("Brought to your nearest garage, " + cash(phoneFee("")) + " for the van."); for (uint k = 0; k < BK_ID.length(); k++) if (BK_SLOT[k] == slot_) { string on_ = ""; for (uint i = 0; i < bikes.length(); i++) if (bikes[i].part[slot_] == BK_ID[k]) on_ = " It's on your " + bikeTitle(bikes[i]) + "."; if (p.row(BK_TITLE[k], BK_ABOUT[k] + on_, cash(BK_COST[k]), money >= BK_COST[k] + phoneFee(""))) { order(BK_ID[k], BK_COST[k]); return; } }
        if (p.row("Back to all parts")) { slot_ = -1; p.scrollTo_ = p.scroll = 0.f; }
    }
    void order(string k, float price) { if (!spend(price, lower(bikeThingName(k)))) return; play("cash"); phoneOrder(k); good(bikeThingName(k) + " is on its way"); }
}
