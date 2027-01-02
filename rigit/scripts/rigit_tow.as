// Rig It: the tow bed's lifting bar and the fifth wheel. Both work from the driver's seat with E.
//   Tow bed      back the bar up to a vehicle's front or rear, E: it hooks the tow eye and the winch lifts that end off the road.
//   Fifth wheel  back the plate under a trailer's kingpin, E: it locks and the trailer's legs swing up.
const int BAR = -6, PLATE = -7;             // hook groups in the truck files
const int BAR_UP = 3, BAR_DOWN = 4, LEGS_UP = 1, LEGS_DOWN = 2;
const float BAR_REACH = 1.05f, PLATE_REACH = 0.65f;

int hitchWant = 0;                          // 1 lifting, -1 letting go
float hitchTime = 0.f, hitchHeld = 0.f;

bool isTrailer(BeamClass@ t) { return isKind(t, "rigit_trailer"); }
string hitchNode(Rig@ r) { return r.kind[S_BED] == "bed_tow" ? "tb_T" : r.kind[S_BED] == "bed_fifth" ? "fw_P" : ""; }
int hitchGroup(Rig@ r) { return r.kind[S_BED] == "bed_tow" ? BAR : PLATE; }
/// What this truck has on its bar or plate, null if nothing
BeamClass@ coupledBed(BeamClass@ t) { if (@t == null || !hasFrame(t)) return null; int id = t.getHookedActor(BAR); if (id < 0) id = t.getHookedActor(PLATE); return actorById(id); }
/// The same, or a trailer on its ball (rigit_trailers.as)
BeamClass@ coupled(BeamClass@ t) { BeamClass@ c = coupledBed(t); return @c != null ? c : haulBehind(t); }
/// The other way round: who is pulling this one
BeamClass@ pulledBy(BeamClass@ t) { for (uint i = 0; i < actors.length(); i++) { BeamClass@ c = coupled(actors[i]); if (@c != null && c.getInstanceId() == t.getInstanceId()) return actors[i]; } return null; }

/// Nearest thing the hitch could take, and where to grab it
BeamClass@ hitchTarget(BeamClass@ t, Rig@ r, vector3 tip, vector3 &out eye)
{
    BeamClass@ best = null; float bd = 14.f; bool bar = r.kind[S_BED] == "bed_tow"; array<string> eyes = {"fr_HF", "fr_HT"}; if (!bar) { eyes.resize(1); eyes[0] = "tl_K"; }
    for (uint i = 0; i < actors.length(); i++)
    {
        BeamClass@ a = actors[i]; if (a.getInstanceId() == t.getInstanceId() || (bar ? !hasFrame(a) : !isTrailer(a)) || @pulledBy(a) != null) continue;
        for (uint k = 0; k < eyes.length(); k++) { vector3 e = nodeAt(a, eyes[k]); float d = flat(e, tip); if (d < bd) { bd = d; eye = e; @best = a; } }
    }
    return best;
}
/// Everything about towing while you sit in the truck. Returns true while E belongs to the hitch.
bool runHitch(BeamClass@ t, float dt)
{
    if (!hasFrame(t)) return false;
    Rig@ r = rigOf(t); string tipName = hitchNode(r); if (tipName == "") return false;
    bool bar = tipName == "tb_T"; BeamClass@ on = coupledBed(t); int g = hitchGroup(r); vector3 tip = nodeAt(t, tipName);
    if (@on != null) { if (isTrailer(on)) on.followPedals(t); else { on.setParkingBrake(false); on.wakeUp(); } }
    if (bar) { t.setCommandScriptInput(BAR_UP, @on != null && hitchWant >= 0 && t.isHookTight(g) ? 1.f : 0.f); t.setCommandScriptInput(BAR_DOWN, hitchWant < 0 || @on == null ? 1.f : 0.f); }
    else if (@on != null) { on.setCommandScriptInput(LEGS_UP, hitchWant >= 0 && t.isHookTight(g) ? 1.f : 0.f); on.setCommandScriptInput(LEGS_DOWN, hitchWant < 0 ? 1.f : 0.f); }
    bool stopped = abs(t.getSpeed()) < 0.5f;
    if (hitchWant < 0)                                       // setting it down, then letting go
    {
        hitchTime += dt; sideHint = bar ? "Setting it down..." : "Legs going down...";
        if (@on == null) { hitchWant = 0; return true; }
        bool down = bar ? toTruck(t, tip).y < 0.40f - r.rideUp() : on.getNodePosition(on.getNodeByName("tl_fR")).y - game.getGroundHeight(nodeAt(on, "tl_fR")) < 0.05f;
        if (!down && hitchTime < 12.f) hitchHeld = hitchTime;
        if (hitchTime > hitchHeld + (bar ? 0.6f : 1.6f)) { if (isTrailer(on)) { on.setParkingBrake(true); on.setCommandScriptInput(LEGS_DOWN, 0.f); } t.setHookGroupLocked(g, false); hitchWant = 0; say(bar ? "Unhooked" : "Trailer standing on its legs. Pull forward"); }
        return true;
    }
    if (@on != null)
    {
        if (!stopped) return false;
        offId = "hitch_off"; offHold = 0.8f; offText = bar ? "Set it down and unhook" : "Lower the legs and drop the trailer"; return true;
    }
    vector3 eye; BeamClass@ w = hitchTarget(t, r, tip, eye); if (@w == null) return false;
    float d = flat(eye, tip); if (d < (bar ? BAR_REACH : PLATE_REACH) + 0.8f) w.wakeUp();
    if (d < (bar ? BAR_REACH : PLATE_REACH) && stopped) { offId = "hitch_on"; offHold = 0; offText = bar ? "Hook it up and lift" : "Lock the kingpin"; return true; }
    if (d < 14.f)
    {
        vector3 o, x, y, z; frameOf(t, o, x, y, z); vector3 to = eye - tip; float side = to.dotProduct(z), back = to.dotProduct(x);
        if (back > -1.5f && abs(side) < 5.f) sideHint = (bar ? "Tow bar to the hook: " : "Fifth wheel to the kingpin: ") + feet1(back > 0 ? back : 0) + " back, " + (abs(side) < 0.15f ? "lined up" : feet1(abs(side)) + " to the " + (side > 0 ? "left" : "right")) + (d < (bar ? BAR_REACH : PLATE_REACH) ? ". Stop" : "");
    }
    return false;
}
bool hitchAction(string id, BeamClass@ t)
{
    if (id.findFirst("trailers:") == 0) return featuresAction(id, t);
    if (@t == null || (id != "hitch_on" && id != "hitch_off")) return false;
    if (id == "hitch_off") { hitchWant = -1; hitchTime = hitchHeld = 0; return true; }
    hitchWant = 1; t.setHookGroupLocked(hitchGroup(rigOf(t)), true); good(hitchNode(rigOf(t)) == "tb_T" ? "Hooked. The winch is lifting it" : "Click. Legs coming up"); return true;
}
