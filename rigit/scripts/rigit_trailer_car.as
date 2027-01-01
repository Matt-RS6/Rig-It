// Rig It: a vehicle on the car hauler: ramps, driving up, tying it down. Hangs in rigit_trailers.as. Included by rigit_list_home.as.
//
// What a trailer keeps with it: h.open = its ramps are down. car = the number of the vehicle that is tied down on it, at = where its front axle stands and how it is turned: "x z degrees", in the trailer's coordinates.
// Tied down it hangs on hooks along the edge of the deck (group CAR_TIES), those within reach of its frame take it and pull it onto its springs. Both come into the world anew and one at a time:
// whoever is second, the vehicle is put back where it stood and tied again. For others: carOnHaul(), haulCarrying().
const float TONGUE = 0.115f;                                   // how much of its weight a vehicle should leave on the hitch
bool hasRamps(Haul@ h) { return TRL_ID[h.kind] == "car"; }
int tiedOn(Haul@ h) { return parseInt(haulGet(h, "car")); }
/// The tow truck takes this vehicle, or it goes elsewhere: it doesn't drag the trailer along
void untieCar(BeamClass@ c)
{
    int k = keyOf(rigOf(c)); if (k == 0) return;
    for (uint i = 0; i < hauls.length(); i++) { Haul@ h = hauls[i]; if (tiedOn(h) != k) continue; if (coopOn) game.coopClaim(h.key); BeamClass@ t = h.it(); if (@t != null) t.setHookGroupLocked(CAR_TIES, false); haulSet(h, "car", ""); haulSet(h, "at", ""); }
}
/// A vehicle with all its wheels on the deck. some: one wheel on it or on the ramps is enough
BeamClass@ standsOn(Haul@ h, BeamClass@ t, bool some = false)
{
    vector3 a = TRL_LO[h.kind], b = TRL_HI[h.kind]; float back = some ? toHaul(t, nodeAt(t, "tl_mR")).x : b.x + 0.35f;
    for (uint i = 0; i < actors.length(); i++)
    {
        BeamClass@ c = actors[i]; if (!hasFrame(c) || flat(c.getVehiclePosition(), t.getVehiclePosition()) > 9.f) continue; int n = c.getWheelCount(), up = 0;
        for (int k = 0; k < n; k++) { vector3 w = toHaul(t, c.getWheelCentre(k)); if (w.x > a.x - 0.2f && w.x < back && abs(w.z) < b.z + 0.25f && w.y > (some ? 0.3f : a.y) && w.y < a.y + 1.f) up++; } if (n > 0 && (some ? up > 0 : up == n)) return c;
    }
    return null;
}
/// The vehicle on this trailer, tied down or not, null if none
BeamClass@ carOnHaul(Haul@ h) { BeamClass@ t = h.it(); if (@t == null || !hasRamps(h)) return null; int k = tiedOn(h); BeamClass@ c = k != 0 ? carOf(k) : null; return @c != null ? c : standsOn(h, t); }
/// The trailer this vehicle is on, null if it stands on its own wheels
Haul@ haulCarrying(BeamClass@ car) { if (@car == null) return null; for (uint i = 0; i < hauls.length(); i++) if (hasRamps(hauls[i])) { BeamClass@ c = carOnHaul(hauls[i]); if (@c != null && c.getInstanceId() == car.getInstanceId()) return hauls[i]; } return null; }

class CarMemo { int key = 0, car = -1; bool open = false, through = false, braked = false; float press = 0.f, wait = 0.f; }      // of the moment: which ramps are moving, which actor was put where it belongs
class HaulCar : HaulPart
{
    array<CarMemo@> memos; Haul@ at_ = null; int cgId = -1; vector3 cg;
    CarMemo@ memo(Haul@ h) { for (uint i = 0; i < memos.length(); i++) if (memos[i].key == h.key) return memos[i]; CarMemo m; m.key = h.key; memos.insertLast(m); return m; }
    void leave() override { memos.resize(0); @at_ = null; cgId = -1; }
    void woke(Haul@ h, BeamClass@ t) override { if (!hasRamps(h)) return; CarMemo@ m = memo(h); m.open = false; m.through = false; m.press = 0.f; m.car = -1; hold(h, t, m, 0.f); pass(h, t, m); }
    void each(Haul@ h, BeamClass@ t, float dt) override
    {
        if (!hasRamps(h)) return; CarMemo@ m = memo(h); if (m.open != h.open) { m.open = h.open; m.press = 20.f; t.wakeUp(); }
        if (m.press > 0.f) { m.press -= dt; t.setCommandScriptInput(BACK_UP, !h.open && m.press > 0.f ? 1.f : 0.f); t.setCommandScriptInput(BACK_DOWN, h.open && m.press > 0.f ? 1.f : 0.f); }
        hold(h, t, m, dt); pass(h, t, m);
    }
    /// A long truck reaches past the deck. Ramps that stand up would lift its tail, so they let it through, until they are down again
    void pass(Haul@ h, BeamClass@ t, CarMemo@ m)
    {
        bool on = m.through; if (!h.open && tiedOn(h) != 0) on = true; else if (h.open && nodeAt(t, "tl_mR").y < nodeAt(t, "tl_hR").y) on = false;
        if (on != m.through) { m.through = on; t.muteCabs("tl_hR tl_hL tl_mR tl_mL", on); }
    }
    string nameOf(BeamClass@ c) { string s = carName(rigOf(c)); int i = s.findFirst(", "); return i < 0 ? s : s.substr(0, i) + s.substr(i + 1); }
    /// What is tied down stays tied down: after one of the two was put into the world anew, and if the hooks let go
    void hold(Haul@ h, BeamClass@ t, CarMemo@ m, float dt)
    {
        int key = tiedOn(h); if (key == 0) { m.car = -1; return; } if (!mineToMove(h.key) || !mineToMove(key)) return; if (@rigOfKey(key) == null) { loose(h, t); return; }
        BeamClass@ c = carOf(key); if (@c == null)             // it isn't there yet: it wakes up here, not on the ground under the trailer
        {
            m.car = -1; Ride@ q = rideOf(key); if (@q == null) return; q.at = standsAt(h, t, 0.f); q.yaw = haulYaw(t) + turn(h); if (now < q.again || flat(q.at, pos) > HAUL_FROM || !wake(q)) return; @c = carOf(key); if (@c == null) return;
        }
        if (c.getInstanceId() != m.car) { m.car = c.getInstanceId(); m.wait = 1.2f; if (t.getHookedActor(CAR_TIES) != m.car) put(h, t, c); return; }
        if (!c.getParkingBrake()) c.setParkingBrake(true); if (t.getHookedActor(CAR_TIES) == m.car) return; m.wait -= dt; if (m.wait > 0.f) return; m.wait = 0.8f;
        if (fromTruck(c, vector3(0, 0, 0)).distance(standsAt(h, t, rigOf(c).rideUp())) > 1.2f) { bad("The " + nameOf(c) + " came off the trailer"); loose(h, t); return; } tighten(t, c);
    }
    void tighten(BeamClass@ t, BeamClass@ c) { c.wakeUp(); t.wakeUp(); t.setHookGroupLocked(CAR_TIES, true); }
    void loose(Haul@ h, BeamClass@ t) { t.setHookGroupLocked(CAR_TIES, false); haulSet(h, "car", ""); haulSet(h, "at", ""); saveSoon(); }
    float part(Haul@ h, uint i) { array<string>@ f = haulGet(h, "at").split(" "); return i < f.length() ? float(parseFloat(f[i])) : 0.f; }
    float turn(Haul@ h) { return part(h, 2); }
    vector3 standsAt(Haul@ h, BeamClass@ t, float up) { return fromHaul(t, vector3(part(h, 0), TRL_LO[h.kind].y + up, part(h, 1))); }
    /// Where it stood, with its wheels just over the deck
    void put(Haul@ h, BeamClass@ t, BeamClass@ c)
    {
        quaternion q = haulTurn(t) * quaternion(radian(turn(h) * 0.0174533f), vector3(0, 1, 0)); vector3 w = standsAt(h, t, rigOf(c).rideUp() + 0.03f), mid = w + q * vector3(1.4f, 0.8f, 0); c.carryTo(mid, q); mid += w - fromTruck(c, vector3(0, 0, 0)); c.carryTo(mid, q); c.setParkingBrake(true); t.wakeUp();
    }

    // ---- balance
    float axles(BeamClass@ t) { return toHaul(t, (nodeAt(t, "tx_0RI") + nodeAt(t, "tx_1LI")) * 0.5f).x; }
    /// Where its weight is, from the coupler back
    float weightAt(BeamClass@ t, BeamClass@ c)
    {
        if (cgId != c.getInstanceId()) { cgId = c.getInstanceId(); vector3 s(0, 0, 0); float m = 0.f; for (int i = 0; i < c.getNodeCount(); i++) { float k = c.getNodeMass(i); s += c.getNodePosition(i) * k; m += k; } cg = toTruck(c, s * (1.f / max(1.f, m))); }
        return toHaul(t, fromTruck(c, cg)).x;
    }
    /// How far it is from where it should stand, more than 0: further up. Its last wheels on the boards, its first ones clear of the wedge, and between that so that the hitch gets its share
    float toGo(Haul@ h, BeamClass@ t, BeamClass@ c)
    {
        float g = weightAt(t, c), a = 1e9f, b = 0.f; for (int i = 0; i < c.getWheelCount(); i++) { float x = toHaul(t, c.getWheelCentre(i)).x; a = min(a, x); b = max(b, x); }
        return min(max(g - axles(t) * (1.f - TONGUE), b - TRL_HI[h.kind].x + 0.05f), a - TRL_LO[h.kind].x - 0.5f);
    }

    // ---- on foot
    float rampAt(BeamClass@ t)                                 // the dot on the ramps, how far away, -1: not on them
    {
        vector3 h = nodeAt(t, "tl_hR"), x = nodeAt(t, "tl_mR") - h, z = nodeAt(t, "tl_hL") - h, n = cross(x, z), e = game.getCameraPosition(), d = game.getCameraDirection(); float s = d.dotProduct(n); if (abs(s) < 1e-4f) return -1.f; float k = (h - e).dotProduct(n) / s; if (k < 0.f) return -1.f;
        vector3 p = e + d * k - h; float u = p.dotProduct(x) / x.squaredLength(), v = p.dotProduct(z) / z.squaredLength(); return u > -0.02f && u < 1.03f && v > 0.02f && v < 0.98f ? k : -1.f;
    }
    void offers(BeamClass@ own_) override
    {
        for (uint i = 0; i < hauls.length(); i++)
        {
            Haul@ h = hauls[i]; BeamClass@ t = h.it(); if (@t == null || !hasRamps(h) || flat(t.getVehiclePosition(), pos) > 9.f) continue;
            float s = rampAt(t); if (s >= 0.f && s < 2.9f && abs(t.getSpeed()) < 0.5f) { @at_ = h; if (h.open && @standsOn(h, t, true) != null && @standsOn(h, t) == null) sideHint = "Something stands on the ramps"; else offer("trailers:ramps", h.open ? "Put the ramps up" : "Let the ramps down", 0.05f, 0.5f); return; }
            BeamClass@ c = carOnHaul(h); if (@c == null) { @c = standsOn(h, t, true); if (@c != null && side_(h, t)) sideHint = "All four wheels have to be on the deck before you can tie it down"; continue; } if (!side_(h, t)) continue;
            @at_ = h; if (tiedOn(h) != 0) { offer("trailers:untie", "Untie the " + nameOf(c), 0.3f, 1.f); return; } if (abs(c.getSpeed()) > 0.4f) return; offer("trailers:tie", "Tie the " + nameOf(c) + " down", 0.3f, 1.5f);
            float g = toGo(h, t, c); sideHint = g > 0.5f ? "It stands too far back: the trailer will sway. " + feet1(g) + " further up" : g < -0.6f ? "It stands too far forward, a lot of weight on the hitch" : "Well balanced"; return;
        }
    }
    /// The dot on the side of the deck or on the lower part of what stands on it
    bool side_(Haul@ h, BeamClass@ t) { vector3 a = TRL_LO[h.kind], b = TRL_HI[h.kind], e = toHaul(t, game.getCameraPosition()), d = toHaul(t, game.getCameraPosition() + game.getCameraDirection()) - e; float s = slab(e, d, vector3(a.x, a.y - 0.25f, -b.z - 0.32f), vector3(b.x + 0.35f, a.y + 0.55f, b.z + 0.32f)); return s >= 0.f && s < 2.4f; }
    bool action(string what, BeamClass@ own_) override
    {
        if (what != "ramps" && what != "tie" && what != "untie") return false; Haul@ h = at_; if (@h == null) return true; BeamClass@ t = h.it(); if (@t == null) return true; if (coopOn) game.coopClaim(h.key);
        if (what == "ramps") { h.open = !h.open; play(h.open ? "bed_down" : "clang", nodeAt(t, "tl_hR"), 0.8f); saveSoon(); return true; }
        BeamClass@ c = carOnHaul(h); if (@c == null) return true; string n = nameOf(c); if (what == "untie") { loose(h, t); c.wakeUp(); play("clang", pos, 0.6f); say("The " + n + " is loose. Mind the ramps"); return true; }
        Rig@ r = rigOf(c); int key = keyOf(r); if (key == 0) { bad("That one isn't yours to haul"); return true; } if (coopOn) game.coopClaim(key);
        EngineClass@ e = c.getEngine(); if (@e != null) { if (e.isRunning() || e.hasContact()) e.toggleContact(); if (!e.isManual()) e.autoShiftSet(AUTOSWITCH_PARK); } c.setParkingBrake(true);
        vector3 p = toHaul(t, fromTruck(c, vector3(0, 0, 0))); haulSet(h, "car", "" + key); haulSet(h, "at", num(p.x) + " " + num(p.z) + " " + num(truckYaw(c) - haulYaw(t))); CarMemo@ m = memo(h); m.car = c.getInstanceId(); m.wait = 0.8f; tighten(t, c); play("jack", pos, 0.9f); good("The " + n + " is tied down"); saveSoon(); return true;
    }

    // ---- behind the wheel
    /// The axle that goes up first: how far back from the coupler
    float lead_(BeamClass@ t, BeamClass@ c) { float a = 1e9f; for (int i = 0; i < c.getWheelCount(); i++) a = min(a, toHaul(t, c.getWheelCentre(i)).x); return a; }
    void seated(BeamClass@ t, float dt) override
    {
        Haul@ mine = haulOf(haulBehind(t)); if (@mine != null && hasRamps(mine)) { if (mine.open) sideHint = "The ramps of the trailer are down"; else if (t.getSpeed() > 1.5f && tiedOn(mine) == 0) { BeamClass@ c = standsOn(mine, mine.it()); if (@c != null) sideHint = "The " + nameOf(c) + " isn't tied down"; } return; }
        int key = keyOf(rigOf(t)); for (uint i = 0; i < hauls.length(); i++)
        {
            Haul@ h = hauls[i]; BeamClass@ a = h.it(); if (@a == null || !hasRamps(h) || flat(a.getVehiclePosition(), t.getVehiclePosition()) > 22.f) continue; if (key != 0 && tiedOn(h) == key) { sideHint = "It is tied down on the trailer"; return; } if (tiedOn(h) != 0) continue;
            vector3 f = toHaul(a, fromTruck(t, vector3(0, 0, 0))), r = toHaul(a, fromTruck(t, vector3(2.5f, 0, 0))); bool nose = f.x < r.x; float wry = abs(f.z - r.z), hinge = toHaul(a, nodeAt(a, "tl_hR")).x, toe = toHaul(a, nodeAt(a, "tl_mR")).x, lead = lead_(a, t); if (wry > 1.3f || lead > max(toe, hinge + 2.f) + 8.f || lead < TRL_LO[h.kind].x - 1.f) continue;
            float z = nose ? f.z : r.z + (r.z - f.z) * 0.3f; if (abs(z) > 2.6f) continue; if (!h.open) { if (lead > hinge && lead < hinge + 7.f) sideHint = "Let the ramps down first"; return; }
            bool left = nose == (z > 0.f); string side = abs(z) < 0.11f ? "" : feet1(abs(z)) + " too far " + (left ? "left" : "right"), on_ = nose ? "forward" : "back", off_ = nose ? "back" : "forward";
            EngineClass@ e = t.getEngine(); if (@e != null && (nose ? e.getGear() < 0 : e.getGear() > 0)) { if (lead < toe) sideHint = side == "" ? "Straight down the ramps" : side; return; }      // on its way down
            if (lead > hinge) { sideHint = (lead > toe ? "Ramps: " + feet1(lead - toe - 0.3f > 0.f ? lead - toe - 0.3f : 0.f) + " " + on_ : "Up the ramps") + ", " + (side == "" ? "lined up" : side); return; }
            float g = toGo(h, a, t); CarMemo@ m = memo(h); if (g > 0.5f) m.braked = false;
            else if (g < 0.05f && !m.braked && abs(t.getSpeed()) < 4.5f) { m.braked = true; t.setParkingBrake(true); say("In place. Parking brake on, P lets it go"); }      // the wedge in front alone doesn't hold every truck
            sideHint = (g > 0.12f ? feet1(g) + " " + on_ : g > -0.30f ? "Stop. Balanced over the axles" : "Too far: " + feet1(-g) + " " + off_) + (side == "" ? "" : ", " + side); return;
        }
    }
}
