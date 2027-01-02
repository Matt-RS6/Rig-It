// Rig It: buying and selling trailers, their tires. Hangs in rigit_trailers.as. Included by rigit_list_home.as.
// They are Solide's: the salesman in every Solide showroom has them, and wheels for them. A new one is put on open ground near by, with room in front of it for a truck.
// A tire is a number of its own in Haul.tire (tread) and Haul.psi (air, plus HOLE if something is stuck in it), as in rigit_tires.as. What a wheel costs to change is the wheel: nobody takes one off without having another.

const string HAUL_WHEEL = "haulwheel", HAUL_LINE = "See the trailers"; const float HAUL_PSI = 50.f, HAUL_WHEEL_COST = 95.f;
void haulItems() { game.defineItem(HAUL_WHEEL, "rigit_item_wheel_k.mesh", vector3(0.205f, 0.634f, 0.634f), 2, 20); }
bool sellsHauls() { return dealer >= 0 && DEAL_KIND[dealer] == DK_SOLIDE; }
string pounds_(float kg) { int v = int(kg * 2.20462f / 10.f + 0.5f) * 10; return cash(v).substr(1) + " lb"; }
string haulName(Haul@ h) { return TRL_TITLE[h.kind]; }
float haulWorth(Haul@ h) { float t = 0.f; for (int i = 0; i < 4; i++) t += h.tire[i] * 0.25f; return floor(TRL_COST[h.kind] * 0.74f * (0.3f + 0.7f * h.cond) * (0.78f + 0.22f * t) * (0.6f + 0.4f * exp2(-h.odo / 80000.0)) / 10.f) * 10.f; }
/// Pounds are for reading, this is in kg: all that lies and stands on it
float haulMass(Haul@ h, BeamClass@ t) { float m = 0.f; for (uint i = 0; i < things.length(); i++) if (flat(things[i].getPosition(), t.getVehiclePosition()) < 9.f && onHaul(h, t, things[i].getPosition())) m += things[i].getMass(); m += bikesOn(h.key) * 88.f; BeamClass@ c = carOnHaul(h); return @c == null ? m : m + c.getTotalMass(false); }
/// Color and dirt
void haulDress(Haul@ h, BeamClass@ t) { if (@t != null) t.setPartPaint("", h.paint, h.paint, h.dirt); }
void haulWheel(Haul@ h, BeamClass@ t, int i) { if (@t == null || i >= t.getWheelCount()) return; float p = psiOf(h.psi[i]) / HAUL_PSI; t.setWheelPressure(i, p); t.setWheelCondition(i, (0.55f + 0.45f * h.tire[i]) * airGrip(p * PSI_GOOD), 1.f); }
string haulCorner(int i) { return W_NAME[i]; }

// ---------------------------------------------------------------- where a new one goes
/// Level, open ground for all of it and for the truck in front of it, off the road. at: under the coupler
bool haulFits(vector3 at, float yaw, int kind)
{
    vector3 x = yawV(yaw, 1.f, 0.f), z = yawV(yaw, 0.f, 1.f), l, d; float y0 = game.getGroundHeight(at), back = TRL_LONG[kind] + 0.8f; if (y0 < 1.f) return false;
    for (float u = -8.f; u <= back; u += 1.5f) for (int v = -1; v <= 1; v++) { vector3 p = at + x * u + z * (1.5f * v); p.y = y0; float g = game.getGroundHeight(p); if (abs(g - y0 - (u > 0.f ? 0.f : (g - y0) * 0.4f)) > 0.30f || game.getSurfaceHeight(p + vector3(0, 6.f, 0)) > g + 0.4f) return false; }
    for (float u = -4.f; u <= back; u += 3.5f) { float o = game.nearestLane(at + x * u, l, d); if (o >= 0.f && o < 6.5f) return false; }
    for (float u = -6.f; u <= back - 2.f; u += 3.6f) if (takenAt(at + x * u, yaw)) return false;
    vector3 mid = at + x * (TRL_LONG[kind] * 0.5f); for (uint i = 0; i < hauls.length(); i++) { vector3 m = hauls[i].at + yawV(hauls[i].yaw, TRL_LONG[hauls[i].kind] * 0.5f, 0.f); if (flat(m, mid) < 0.5f * (TRL_LONG[kind] + TRL_LONG[hauls[i].kind]) + 1.f && abs((m - mid).dotProduct(z)) < 3.4f) return false; } return true;
}
bool haulPlace(vector3 mid, int kind, vector3 &out at, float &out yaw) { for (float r = 8.f; r < 150.f; r += 4.f) for (int k = 0; k < 20; k++) { float w = k * 0.314159f; at = mid + vector3(cos(w) * r, 0, sin(w) * r); for (int a = 0; a < 8; a++) { yaw = a * 45.f; if (haulFits(at, yaw, kind)) { at.y = game.getGroundHeight(at); return true; } } } return false; }

class HaulShop : HaulPart
{
    int page = 0, kind = -1, aimed = -1; string title_ = ""; array<Haul@> mine; array<int> what; Haul@ near_ = null; float slow = 0.f, sayT = 0.f, asks = 0.f; dictionary weight;
    void leave() override { @near_ = null; mine.resize(0); page = 0; weight.deleteAll(); }
    void woke(Haul@ h, BeamClass@ t) override { haulDress(h, t); for (int i = 0; i < 4; i++) haulWheel(h, t, i); }

    // ---- at the salesman's
    void page_(int p, string title) { page = p; title_ = title; what.resize(0); openMenu("trailers", title); }
    void line(int w, string a, string b = "") { what.insertLast(w); menuLine(a, b); }
    string about(int k) { vector3 s = TRL_HI[k] - TRL_LO[k]; return upper1(TRL_TITLE[k]) + ". Weighs " + pounds_(TRL_KG[k]) + " empty and carries " + pounds_(TRL_MOST[k]) + ". Room for " + feet1(s.x) + " by " + feet1(s.z) + ". It goes on any hitch ball."; }
    void open()
    {
        page_(1, "TRAILERS"); mine.resize(0); menuNote = "\"Hook one on and go. They stand outside, I'll show you where. Wheels for them I have, too.\""; for (uint k = 0; k < TRL_ID.length(); k++) line(k, upper1(TRL_TITLE[k]), cash(TRL_COST[k]));
        line(100, "A wheel for a trailer, ST205/75R15", cash(HAUL_WHEEL_COST)); for (uint i = 0; i < hauls.length(); i++) { Haul@ h = hauls[i]; if (!owned(h) || flat(h.at, pos) > 160.f) continue; line(200 + mine.length(), "Sell your " + haulName(h), cash(haulWorth(h))); mine.insertLast(h); } line(-1, "Just looking");
    }
    bool owned(Haul@ h) { return h.friend == mySelf() && (!coopGuest || h.paid); }
    /// Why it can't be sold right now, or ""
    string keeps(Haul@ h) { BeamClass@ t = h.it(); if (@t == null) return "It isn't here"; if (h.behind != 0 || t.getHookedActor(BALL) >= 0) return "Unhook it first"; if (@carOnHaul(h) != null) return "There's a vehicle on it"; if (bikesOn(h.key) > 0) return "There's a bike on it"; if (haulMass(h, t) > 1.f) return "Unload it first"; return ""; }
    bool menu(int n) override
    {
        if (page == 0 || menuTitle != title_) return false; int p = page; page = 0; int w = n >= 0 && n < int(what.length()) ? what[n] : -1; closeMenu(); if (w < 0) return true;
        if (p == 1 && w == 100) { if (!spend(HAUL_WHEEL_COST, "a trailer wheel")) return true; if (!wheelOut()) { money += HAUL_WHEEL_COST; bad("There's no room out front"); } else { play("cash"); good("It's out front"); } return true; }
        if (p == 1 && w >= 200) { Haul@ h = mine[w - 200]; if (hauls.findByRef(h) < 0) return true; string no = keeps(h); if (no != "") { bad(no); return true; } float v = haulWorth(h); loseHaul(h); earn(v, "for the " + haulName(h)); return true; }
        if (p == 1) { kind = w; page_(2, upper(TRL_TITLE[w])); menuNote = about(w) + "\n\nWhat color?"; for (uint i = 0; i < PAINTS.length(); i++) line(i, PAINTS[i], i == 0 ? cash(TRL_COST[w]) : ""); line(-1, "Not today"); return true; }
        if (p == 2) buy(kind, rgb(TRADE_PAINT[w])); return true;
    }
    Haul@ buy(int k, color c)
    {
        vector3 at; float yaw; if (dealer < 0) return null; if (money + 0.01f < TRL_COST[k]) { bad("You need " + cash(TRL_COST[k]) + ", you have " + cash(money)); return null; } if (!haulPlace(dealPoint(dealer, vector3(24.f, 0, 0)), k, at, yaw)) { bad("There's no room for one outside right now"); return null; }
        money -= TRL_COST[k]; play("cash"); Haul@ h = newHaul(k, at, yaw); h.paint = c; h.paid = coopGuest; haulDress(h, h.it()); way = vector2(at.x, at.z); hasWay = true; saveSoon(); good("It's yours. It stands " + int(flat(at, pos) * 1.0936f / 10.f + 0.5f) * 10 + " yards from here, marked on your map"); return h;
    }
    bool wheelOut()
    {
        for (int n = 0; n < 8; n++) { vector3 p = dealPoint(dealer, vector3(12.6f + (n / 4) * 1.1f, 0.35f, (n % 4) * 1.0f - 4.4f)); bool free = true; for (uint i = 0; i < things.length() && free; i++) if (things[i].getPosition().distance(p) < 0.8f) free = false; if (!free) continue; ItemClass@ a = spawnItem(HAUL_WHEEL, p, DEAL_YAW[dealer]); if (@a == null) return false; info(a).fuel = HAUL_PSI; return true; } return false;
    }

    // ---- on the road: whoever moves it wears them
    void each(Haul@ h, BeamClass@ t, float dt) override
    {
        if (!mineToMove(h.key)) return; float v = abs(t.getSpeed()); string id = "" + h.key; array<float>@ w; if (!weight.get(id, @w)) { array<float> o(4); @w = o; weight.set(id, @w); }      // what is on it, how long ago that was worked out, yards since the last look, time since the last look
        w[1] -= dt; if (v > 0.5f && w[1] <= 0.f) { w[1] = 4.f; w[0] = haulMass(h, t); } if (v > 0.5f) w[2] += v * dt; w[3] += dt; if (w[3] < 0.5f) return; float gone = w[3], km = w[2] * 0.001f; w[2] = w[3] = 0.f; bool change = false; if (km > 0.5f) km = 0.f; h.odo += km; asks += km; bool ask = asks > 0.8f; if (ask) asks = 0.f;
        float over = max(0.f, w[0] / TRL_MOST[h.kind] - 1.f); h.cond = max(0.05f, h.cond - km * 0.000008f * (1.f + over * 12.f));
        for (int i = 0; i < 4; i++)
        {
            float p = psiOf(h.psi[i]), was = h.psi[i]; if (p > 0.f) h.psi[i] = withPsi(h.psi[i], p - gone * (holed(h.psi[i]) ? 0.075f * (0.4f + p / HAUL_PSI) : 0.00012f)); if (holed(h.psi[i])) change = change || p > 0.f; if (km <= 0.f) continue;
            h.tire[i] = clamp(h.tire[i] - km * 0.0005f * (1.f + over * 4.f) * (p < 40.f ? 1.f + (40.f - p) * 0.09f : 1.f) - (p < 8.f && v > 4.f ? km * 0.06f : 0.f), 0.f, 1.f); change = change || p < 8.f; if (holed(h.psi[i]) || p <= 10.f) continue; float bald = clamp((0.2f - h.tire[i]) * 5.f, 0.f, 1.f);
            if (h.tire[i] <= 0.f && v > 8.f) { h.psi[i] = HOLE; change = true; play("tire_pop", t.getWheelCentre(i), 1.f); bad("The trailer's " + haulCorner(i) + " tire blew out"); saveSoon(); }
            else if (ask && game.rangeRandom(0.f, 1.f) < 0.8f * (0.00003f + 0.004f * bald * bald + 0.002f * over)) { h.psi[i] += HOLE; change = true; play("hiss", t.getWheelCentre(i), 0.7f); say("Something sharp on the road. The trailer's " + haulCorner(i) + " tire is losing air", 5.f); saveSoon(); }
        }
        if (change || ask) for (int i = 0; i < 4; i++) haulWheel(h, t, i);
    }
    void seated(BeamClass@ t, float dt) override
    {
        sayT -= dt; if (sayT > 0.f) return; sayT = 2.f; BeamClass@ b = haulBehind(t); Haul@ h = haulOf(b); if (@h == null) return; for (int i = 0; i < 4; i++) if (psiOf(h.psi[i]) < 8.f && t.getSpeed() > 3.f) { say("The trailer's " + haulCorner(i) + " tire is flat", 2.f); return; }
        float m = haulMass(h, b); if (m > TRL_MOST[h.kind] * 1.03f && t.getSpeed() < 3.f && t.getSpeed() > 0.6f) say("The trailer carries " + pounds_(m) + ", it's made for " + pounds_(TRL_MOST[h.kind]), 2.5f);
    }

    // ---- on foot: the dot on a wheel
    void offers(BeamClass@ t_) override
    {
        aimed = -1; @near_ = null; float best = 9.f; for (uint n = 0; n < hauls.length(); n++) { BeamClass@ t = hauls[n].it(); if (@t == null || flat(t.getVehiclePosition(), pos) > 9.f) continue; for (int i = 0; i < 4 && i < t.getWheelCount(); i++) { vector3 c = t.getWheelCentre(i); float d = aimOff(c); if (flat(c, pos) < 1.9f && d < 0.36f && d < best) { best = d; aimed = i; @near_ = hauls[n]; } } }
        if (aimed < 0) return; BeamClass@ t = near_.it(); float v = near_.psi[aimed]; string l = airLook(psiOf(v) * PSI_GOOD / HAUL_PSI), name = haulCorner(aimed) + " tire"; ItemClass@ c = carried(); if (abs(t.getSpeed()) > 0.3f) return;
        sideHint = upper1(name) + ": " + pct(near_.tire[aimed]) + " tread" + (l == "" ? "" : ", " + lower(l)) + (holed(v) ? ", something is stuck in it" : ""); if (@c != null && info(c).kind == HAUL_WHEEL) { offer("trailers:wheel", "Put this wheel on", 0.1f, 4.f); return; }
        if (@c == null && holed(v) && barFind("patch") >= 0) offer("trailers:patch", "Patch the tire", 0.1f, 2.5f);
    }
    bool action(string w, BeamClass@ t_) override
    {
        if (w != "wheel" && w != "patch") return false; if (@near_ == null || aimed < 0) return true; Haul@ h = near_; BeamClass@ t = h.it(); if (@t == null) return true; vector3 at = t.getWheelCentre(aimed);
        if (w == "patch") { int b = barFind("patch"); if (b < 0) return true; int left = parseInt(barPart(bar_[b], 1)) - 1; bar_[b] = left > 0 ? "patch|" + left : ""; h.psi[aimed] = psiOf(h.psi[aimed]); haulWheel(h, t, aimed); play("part_on", at, 0.5f); good("Patched. Now it needs " + int(HAUL_PSI) + " psi"); saveSoon(); return true; }
        ItemClass@ c = carried(); if (@c == null || info(c).kind != HAUL_WHEEL) return true; float tread = info(c).cond, air = info(c).fuel, oldT = h.tire[aimed], oldA = h.psi[aimed]; destroyCarried(); h.tire[aimed] = tread; h.psi[aimed] = air; haulWheel(h, t, aimed);
        vector3 side = (pos - at); side.y = 0.f; vector3 p = at + side.normalisedCopy() * 0.75f + cross(side.normalisedCopy(), vector3(0, 1, 0)) * 0.7f; ItemClass@ o = spawnItem(HAUL_WHEEL, p, 0.f, oldT); if (@o != null) { info(o).fuel = oldA; o.carryTo(vector3(p.x, game.getSurfaceHeight(p + vector3(0, 0.5f, 0)) + 0.15f, p.z), quaternion(radian(1.5708f), vector3(0, 0, 1))); }
        play("part_on", at, 0.9f); good("On it goes. The old one is beside you, " + pct(oldT) + " tread"); saveSoon(); return true;
    }
}
HaulShop@ haulShop() { for (uint i = 0; i < haulParts.length(); i++) { HaulShop@ s = cast<HaulShop>(haulParts[i]); if (@s != null) return s; } return null; }

// ---------------------------------------------------------------- air, for rigit_tires.as: the hose and the gauge know a trailer's wheels too
Haul@ airHaul = null; float airGood = PSI_GOOD;
float haulTire(float reach, vector3 hand, float best)
{
    for (uint n = 0; n < hauls.length(); n++) { BeamClass@ t = hauls[n].it(); if (@t == null || flat(t.getVehiclePosition(), pos) > 9.f) continue; for (int i = 0; i < 4 && i < t.getWheelCount(); i++) { vector3 c = t.getWheelCentre(i); if (flat(c, hand) > reach || abs(c.y - hand.y) > 1.5f || aimOff(c) > 1.4f) continue; float s = aimOff(c) + 0.3f * flat(c, hand); if (s < best) { best = s; @airHaul = hauls[n]; airCorner = i; @airItem = null; @airRig = null; @airTruck = t; airGood = HAUL_PSI; } } }
    return best;
}

// ---------------------------------------------------------------- on the phone, with your vehicles
bool haulRows(Phone@ p)
{
    if (hauls.length() == 0) return false; p.head("Trailers"); for (uint i = 0; i < hauls.length(); i++)
    {
        Haul@ h = hauls[i]; Rig@ r = h.behind == 0 ? null : rigOfKey(h.behind); string where = @r != null ? "Behind the " + lower(rigName(r)) : "Near " + DEPOT_TOWN[p.depotNear(h.at)] + ", " + formatFloat(flat(h.at, pos) / 1609.f, "", 0, 1) + " miles away";
        if (p.row((h.friend == "" && !coopGuest ? "" : ownerOf(h.friend) + ": ") + upper1(haulName(h)), where)) { way = vector2(h.at.x, h.at.z); hasWay = true; closeScreen(); good("Waypoint set to it"); return true; }
    } return false;
}
