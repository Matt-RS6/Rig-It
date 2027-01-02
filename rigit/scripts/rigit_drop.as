// Rig It: the Kumo's front subframe comes out of the bottom with everything on it: engine, gearbox, rack, axles, arms, knuckles and hubs. The struts stay in the car.
// In this order, from Matt, who does it for a living: what the parts table asks for (rigit_parts_data.as, place "subframe"), then the things below that are
// neither part nor fluid, then the cradle rolled under and the car let down on it, then one step that unbolts the subframe, and up goes the car.
// What is undone stands in Rig.adj[6], one bit for each: so it is saved, traded and told to the others like the rest. Plugged in by rigit_list_play.as.
int S_SUBF = -1; const int DROP_N = 7;
const array<string> DROP_OFF = {"Unbolt the left strut from the knuckle", "Unbolt the right strut from the knuckle", "Undo the steering shaft at the rack", "Undo the fuel line and the cables", "Unplug the engine harness", "Take off the coolant hoses", "Undo the top engine mount"};
const array<string> DROP_ON = {"Bolt the left strut to the knuckle", "Bolt the right strut to the knuckle", "Bolt the steering shaft to the rack", "Connect the fuel line and the cables", "Plug in the engine harness", "Put on the coolant hoses", "Bolt up the top engine mount"};
const array<string> DROP_NEED = {"Left strut off the knuckle", "Right strut off the knuckle", "Steering shaft undone", "Fuel line and cables undone", "Engine harness unplugged", "Coolant hoses off", "Top engine mount undone"};
const array<vector3> DROP_AT = {vector3(0.01f, 0.48f, 0.60f), vector3(0.01f, 0.48f, -0.60f), vector3(0.235f, 0.42f, 0.26f), vector3(0.29f, 0.765f, -0.205f), vector3(0.33f, 0.74f, -0.405f), vector3(-0.40f, 0.71f, -0.15f), vector3(-0.085f, 0.82f, -0.44f)};
const array<bool> DROP_LOW = {true, true, true, false, false, false, false};                 // from below, with the car up; the others from above, under the hood
const vector3 CRADLE_ZERO(-0.525f, -0.445f, -0.45f); const float SUBF_LOW = 0.175f, CRADLE_TOP = 0.62f;       // turns places on the car into places on the cradle
/// High enough to get at the low ones: on a lift, on two stands, or lying under it on the creeper
bool dropUp(Rig@ r, BeamClass@ t) { float h = above(nodeAt(t, "fr_A4Rd")); return h > 0.85f || (h > 0.38f && (creep || standsUnder(r) >= 2 || @cradleUnder(t) != null)); }
/// The rest of each piece: the dot may be anywhere on it. In fours: which one, x, y, z. Undone, only the end that has to go back on counts
const array<float> DROP_MORE = {0, 0.01f, 0.51f, 0.60f, 1, 0.01f, 0.51f, -0.60f, 2, 0.30f, 0.50f, 0.29f, 2, 0.36f, 0.57f, 0.32f, 3, 0.36f, 0.75f, -0.20f, 3, 0.23f, 0.74f, -0.23f, 3, 0.27f, 0.80f, -0.02f, 3, 0.18f, 0.63f, 0.15f, 3, 0.04f, 0.605f, 0.185f,
    4, 0.24f, 0.79f, -0.425f, 4, 0.15f, 0.81f, -0.42f, 4, 0.085f, 0.815f, -0.35f, 4, 0.05f, 0.815f, -0.21f, 4, 0.03f, 0.81f, -0.07f, 4, -0.02f, 0.71f, 0.06f, 5, -0.53f, 0.645f, -0.285f, 5, -0.33f, 0.715f, -0.06f, 5, -0.22f, 0.70f, 0.02f, 5, -0.10f, 0.67f, 0.03f, 5, 0.14f, 0.70f, 0.09f, 5, 0.28f, 0.70f, 0.12f, 6, -0.085f, 0.81f, -0.37f, 6, -0.085f, 0.82f, -0.51f};
/// How far the dot is off this piece, and which spot on it is nearest
float dropOff(const Rig@ r, BeamClass@ t, int i, vector3 &out at)
{
    at = fromTruck(t, DROP_AT[i]); float b = aimOff(at); for (uint k = 0; k + 3 < DROP_MORE.length(); k += 4) { if (int(DROP_MORE[k]) != i) continue; vector3 p = fromTruck(t, vector3(DROP_MORE[k + 1], DROP_MORE[k + 2], DROP_MORE[k + 3])); float o = aimOff(p); if (o < b) { b = o; at = p; } } return b;
}
/// There is something to undo at all: no strut, no bolts. Same for the rack, the engine and the radiator (Matt, 0.7)
bool joined(const Rig@ r, int i) { return i < 2 ? r.has(slotOf(i == 0 ? "coil_L" : "coil_R")) : i == 2 ? r.has(S_RACK) : r.has(S_ENGINE) && (i != 5 || r.has(S_RADIATOR)); }
bool freed(const Rig@ r, int i) { return undone(r, i) || !joined(r, i); }
bool undone(const Rig@ r, int i) { return (int(r.adj[6]) & (1 << i)) != 0; }
void setUndone(Rig@ r, int i, bool on_) { int b = int(r.adj[6]); r.adj[6] = float(on_ ? b | (1 << i) : b & ~(1 << i)); }
/// What you see of it: a piece is on the car as long as it isn't undone. Undone, its other end lies aside
const array<string> DROP_MESH = {"strut_bolts_L", "strut_bolts_R", "steer_shaft", "fuel_line", "harness", "hoses", "top_mount"};
void dressDrop(Rig@ r, BeamClass@ t)
{
    if (!isKumo(r)) return; for (int i = 0; i < 2; i++) if (undone(r, i) && !joined(r, i)) setUndone(r, i, false);      // a strut that goes back in is bolted to its knuckle with that
    bool e = r.has(S_ENGINE); for (int i = 0; i < DROP_N; i++) { bool off = undone(r, i); t.setPartHidden("pickup_k_" + DROP_MESH[i] + ".mesh", off); if (i >= 2 && i <= 4) t.setPartHidden("pickup_k_" + DROP_MESH[i] + "_off.mesh", !(off || (i == 2 ? !r.has(S_RACK) : !e))); }
}
bool isCradle(ItemClass@ a) { return a.getKind() == CRADLE; }
void initDrop() { S_SUBF = slotOf("subframe"); }
/// Between the wheels and the steering wheel, between the key and the engine: what is still apart. "" = nothing
string apartStart(const Rig@ r) { if (!isKumo(r)) return ""; return undone(r, 4) ? "The engine harness isn't plugged in" : undone(r, 3) ? "The fuel line isn't connected" : ""; }
string apartSteer(const Rig@ r) { if (!isKumo(r)) return ""; return undone(r, 2) ? "The steering shaft isn't bolted to the rack" : ""; }
string apartDrive(const Rig@ r) { if (!isKumo(r)) return ""; return !r.has(S_SUBF) ? "The subframe is out" : undone(r, 0) || undone(r, 1) ? "A strut isn't bolted to its knuckle" : undone(r, 6) ? "The top engine mount is undone" : ""; }
/// The cradle under the front end of this car, standing the right way
ItemClass@ cradleUnder(BeamClass@ t) { ItemClass@ best = null; float d = 0.55f; vector3 m = fromTruck(t, vector3(-0.01f, SUBF_LOW, 0)); for (uint i = 0; i < things.length(); i++) if (isCradle(things[i]) && things[i].getId() != carryId) { float e = flat(things[i].getPosition(), m); if (e < d) { d = e; @best = things[i]; } } return best; }
/// How far the subframe is above the cradle
float cradleGap(BeamClass@ t, ItemClass@ c) { return fromTruck(t, vector3(-0.01f, SUBF_LOW, 0)).y - (c.getPosition().y - c.getHalfSize().y + CRADLE_TOP); }
/// A lift on its way down stops when the car sits on the cradle
bool cradleStops(vector3 at) { for (uint i = 0; i < actors.length(); i++) { BeamClass@ t = actors[i]; if (!hasFrame(t) || flat(t.getVehiclePosition(), at) > 3.5f || !isKumo(rigOf(t))) continue; ItemClass@ c = cradleUnder(t); if (@c != null && cradleGap(t, c) < 0.012f && cradleGap(t, c) > -0.25f) return true; } return false; }

/// What the list on the card says beyond parts and fluids. True if all of it is done
bool dropNeeds(Rig@ r, BeamClass@ t, array<Need@>@ list)
{
    bool ok = true; for (int i = 0; i < DROP_N; i++) { bool d = freed(r, i); if (!d) ok = false; if (@list != null) list.insertLast(Need(DROP_NEED[i], d)); else if (!ok) return false; }
    ItemClass@ c = cradleUnder(t); bool under = @c != null && @info(c).eng == null, down = under && cradleGap(t, c) < 0.05f; if (!down) ok = false; if (@list != null) { list.insertLast(Need("An empty cradle under it", under)); list.insertLast(Need("Car let down onto the cradle", down)); } return ok;
}
/// All of it unbolted in one go: it stays on the cradle, the car goes up without it
void dropIt(Rig@ r, BeamClass@ t)
{
    ItemClass@ c = cradleUnder(t); if (@c == null) return; Rig e; e.loose = true; e.frame = KUMO; array<string> P = {"subframe", "engine", "trans", "starter", "rack", "cv_L", "cv_R", "hub_L", "hub_R", "coupler"};
    if (r.has(slotOf("trans"))) info(c).fuel = r.clutch; for (uint i = 0; i < P.length(); i++) { int s = slotOf(P[i]); if (r.has(s)) moveOver(r, e, s); } @info(c).eng = e; settle(c, t); dressItem(c); refit(r);
    play("part_off", c.getPosition()); play("clang", c.getPosition(), 0.7f); good("That's the whole front end. Now raise the car, and roll it out"); saveSoon();
}
/// Square under the car
void settle(ItemClass@ c, BeamClass@ t) { vector3 m = fromTruck(t, vector3(-0.01f, 0, 0)); c.carryTo(vector3(m.x, c.getPosition().y, m.z), yawQ(truckYaw(t))); c.wakeUp(); }
void bolted(Rig@ r, BeamClass@ t, ItemClass@ c)
{
    Rig@ e = info(c).eng; if (@e == null) return; for (uint s = 0; s < NS; s++) if (e.has(s) && !r.has(s)) { r.set(s, e.kind[s], e.cond[s]); r.c1[s] = e.c1[s]; r.c2[s] = e.c2[s]; r.dirt[s] = e.dirt[s]; } if (e.has(S_ENGINE)) r.eKm = e.eKm; if (info(c).fuel > 0.f) r.clutch = info(c).fuel; r.water = 0.f; r.fluid = 0.f;
    @info(c).eng = null; dressItem(c); for (int i = 0; i < DROP_N; i++) setUndone(r, i, true); refit(r); play("part_on", c.getPosition()); play("drop_heavy", c.getPosition(), 0.6f); good("The subframe is up. Now everything that hangs on it: struts, steering shaft, hoses, harness"); saveSoon();
}
/// Hang what is on the subframe where it is on the car. A loose Kumo engine is modelled lengthwise, in the car it lies across
void dressCradle(ItemClass@ a, Rig@ e)
{
    for (uint s = 0; s < NS; s++)
    {
        if (!e.has(s) || int(s) == S_CAMS || int(s) == S_AIRF || int(s) == S_OILF) continue; vector3 l = KE_LO[kindOf(e.kind[s])]; string m = "rigit_item_" + e.kind[s] + ".mesh";
        if (int(s) == S_ENGINE || rides(s)) a.attachTurned(m, vector3(-l.z, l.y - 0.24f, l.x - 0.38f) - CRADLE_ZERO, -90.f, vector3(1, 1, 1));
        else if (SL_ID[s].substr(SL_ID[s].length() - 2) == "_R") a.attachScaled(m, vector3(l.x, l.y, -l.z) - CRADLE_ZERO, vector3(1, 1, -1)); else a.attach(m, l - CRADLE_ZERO);
    }
}

SubframeDrop@ theDrop = null;
class SubframeDrop : Feature
{
    SubframeDrop() { id = "drop"; @theDrop = this; }
    void offers(BeamClass@ t0) override
    {
        if (@me != null || carryId >= 0 || tool != T_WRENCH && tool != T_NONE) return; BeamClass@ t = t0; if (@t == null || !hasFrame(t) || !isKumo(rigOf(t)) || abs(t.getSpeed()) > 0.3f) return; Rig@ r = rigOf(t); if (tradeLocks(r) || !stGarage && stLow < 0.f) return;
        vector3 l = toTruck(t, pos); if (l.x > 2.6f || l.x < -2.4f || abs(l.z) > 2.2f) return; bool up = dropUp(r, t), hood = bayOpen(r, t);
        // the subframe goes back up
        if (!r.has(S_SUBF)) { ItemClass@ c = cradleUnder(t); if (@c == null || @info(c).eng == null || !info(c).eng.has(S_SUBF)) return; vector3 m = fromTruck(t, vector3(-0.01f, 0.24f, 0)); if (aimOff(m) > 0.75f) return; if (cradleGap(t, c) > 0.05f) { sideHint = "Let the car down onto the cradle, then the subframe can be bolted up"; return; } offer("drop:bolt", "Bolt up the subframe", 0.05f, 3.f); return; }
        // the last step: it sits on the cradle. Works with the wrench and without
        ItemClass@ on_ = cradleUnder(t); if (@on_ != null && @info(on_).eng == null && cradleGap(t, on_) < 0.05f && aimOff(fromTruck(t, vector3(-0.01f, 0.24f, 0))) < 0.75f)
        {
            lookAtTruck(r, t); array<Need@> n; if (allClear(r, t, S_SUBF, "", n)) { offer("drop:out", "Unbolt the subframe", 0.05f, 3.f); return; }
            string left = ""; int m_ = 0; for (uint i = 0; i < n.length(); i++) if (!n[i].done) { m_++; if (m_ < 4) left += (left == "" ? "" : ", ") + lower(n[i].what); } if (sideHint == "") sideHint = "Before the subframe comes out: " + left + (m_ > 3 ? " and " + (m_ - 3) + " more" : "");
        }
        // everything else that has to come apart, or go together again. Nobody undoes these for fun: only once the battery is out
        bool work = !r.has(S_BATTERY) || r.adj[6] != 0.f; if (!work) return; int best = -1; float b = 0.13f; for (int i = 0; i < DROP_N; i++) { if (DROP_LOW[i] ? !up : !hood) continue; if (!joined(r, i)) continue; if (i < 2 && r.has(S_BRAKE[1 - i])) continue; vector3 p; float o = dropOff(r, t, i, p); if (flat(p, pos) < 1.9f && o < b) { b = o; best = i; } }
        if (best < 0) return; bool u = undone(r, best); if (!u && best == 5 && !drained(r, F_WATER)) { sideHint = "Drain the coolant before you take off the hoses"; return; } if (!u && r.has(S_BATTERY) && best == 4) { sideHint = "Battery off first"; return; }
        offer("drop:" + (u ? "on:" : "off:") + best, u ? DROP_ON[best] : DROP_OFF[best], 0.02f, 1.1f);
    }
    void action(string what, BeamClass@ t) override
    {
        if (@t == null) return; Rig@ r = rigOf(t); array<string>@ f = what.split(":"); if (f[0] == "bolt") { ItemClass@ c = cradleUnder(t); if (@c != null) bolted(r, t, c); return; } if (f[0] == "out") { takeOff(r, t, null, S_SUBF); return; } if (f.length() < 2) return; int i = parseInt(f[1]); setUndone(r, i, f[0] == "off"); dressDrop(r, t); play(f[0] == "off" ? "part_off" : "part_on", pos + fwd * 0.7f); scanAt = -9.f; saveSoon();
        if (f[0] == "on" && r.adj[6] == 0.f) good("That was the last one. Coolant and transmission fluid, battery, and it's a car again");
    }
    /// Small dots where there is something to do, with the wrench out
    void draw(float dt) override
    {
        if (tool != T_WRENCH || @me != null || carryId >= 0 || menuId != "") return; BeamClass@ t = workTruck(); if (@t == null || !hasFrame(t) || !isKumo(rigOf(t))) return; Rig@ r = rigOf(t); if ((r.has(S_BATTERY) && r.adj[6] == 0.f) || !r.has(S_SUBF) || flat(t.getVehiclePosition(), pos) > 5.f) return; bool up = dropUp(r, t), hood = bayOpen(r, t); thePhone.layer("rigit_drop");
        for (int i = 0; i < DROP_N; i++) { if ((DROP_LOW[i] ? !up : !hood) || !joined(r, i)) continue; if (i < 2 && r.has(S_BRAKE[1 - i])) continue; vector3 w = fromTruck(t, DROP_AT[i]); vector2 p; if (flat(w, pos) > 2.4f || !game.getScreenPosFromWorldPos(w, p)) continue; bool u = undone(r, i); dl.AddCircleFilled(p, 6 * U, color(0, 0, 0, 0.5f), 14); dl.AddCircleFilled(p, 4 * U, u ? rgb(0x5fc27e) : rgb(0xf0b93c), 12); }
        thePhone.endLayer();
    }
}
/// What sits on the subframe
bool dropSlot(int s) { string i = SL_ID[s]; return s == S_ENGINE || rides(s) || i == "trans" || i == "starter" || i == "rack" || i == "coupler" || i.findFirst("cv_") == 0 || i.findFirst("hub_") == 0; }
