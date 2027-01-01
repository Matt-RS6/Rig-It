// Rig It: which cab, bed, doors, fenders, wheels and lift kit go together. Included by rigit_game.as.
// An SUV or van body is one part that takes the whole frame: it sits in the cab slot and leaves no place for a bed.

int S_LIFT = -1; array<int> S_FLARE;                    // by corner, CORNER order
const float TYRE_R = 0.39f;
bool isVan(string k) { return k.findFirst("cab_van") == 0; }
bool closedBody(string k) { return isSuv(k) || isVan(k) || (kumoBody(k) && !isUte(k)); }
const float KUMO_R = 0.317f; bool kumoWheel(string k) { int i = rimNo(rimOf(k)); return i >= 0 && RM_KUMO[i]; }
string bodyWord(string k) { return kumoBody(k) ? "car" : isVan(k) ? "van body" : "SUV body"; }
bool isWheel(string k) { return k == "wheel" || k.findFirst("wheel_") == 0; }
float wheelR(string k) { int i = tireNo(tireOf(k)); return i < 0 ? TYRE_R : TR_R[i]; }
bool wideWheel(string k) { int i = tireNo(tireOf(k)); return i >= 0 && TR_W[i] > 0.30f; }
bool stepBed(string k) { return k.findFirst("bed_step") == 0; }
/// Metres a lift kit puts between frame and axles
float liftOf(string k) { return isLiftKit(k) ? units(k) * 0.0254f : 0.f; }
bool isLiftKit(string k) { return k.findFirst("lift_") == 0; }

/// Exhaust stacks come up where a shell or a camper would stand
bool inTheStacks(Rig@ r, string k) { return !isKumo(r) && ((k == "exhaust_k" && (r.kind[slotOf("topper")] == "shell" || r.kind[slotOf("topper")] == "camper")) || ((k == "shell" || k == "camper") && r.kind[slotOf("exhaust")] == "exhaust_k")); }
/// Does this part go with the cab and bed that are on? Most parts don't care
bool suits(Rig@ r, string k)
{
    int i = kindOf(k); if (!ofMake(r, i) || inTheStacks(r, k)) return false; if (i < 0 || KD_NEEDS[i] == "") return true;
    array<string>@ a = KD_NEEDS[i].split(" "); return a.find(r.kind[S_CAB]) >= 0 || a.find(r.kind[S_BED]) >= 0;
}
string needText(Rig@ r, string k)
{
    string cab = r.kind[S_CAB], bed = r.kind[S_BED]; if (!ofMake(r, kindOf(k))) return kumoPart(k) ? "it is made for a Kumo" : "it is made for a U1500"; if (isKumo(r)) return "it goes on another Kumo body";
    if (inTheStacks(r, k)) return k == "exhaust_k" ? "the stacks would come up inside the " + (r.kind[slotOf("topper")] == "shell" ? "shell" : "camper") : "the exhaust stacks are in the way";
    if (k == "camper") return bed == "" ? "needs the bed first" : "it takes a long or extra long bed"; if (kindOf(k) >= 0 && KD_FIT[kindOf(k)].find(slotOf("topper")) >= 0 || k == "exhaust_k") return bed == "" && !closedBody(cab) ? "needs the bed first" : "it takes a regular bed, not a step side or a flatbed";
    if (k.findFirst("door_") == 0 && k.findFirst("_van") >= 0) return "it only fits a van body";
    if (k.findFirst("door_R") == 0) return "only crew cabs and four-door SUVs have rear doors";
    if (k.findFirst("door_") == 0) return "a van body takes taller doors";
    if (k.findFirst("tailgate") == 0) return closedBody(cab) ? "the " + bodyWord(cab) + " has no tailgate" : k == "tailgate_step" ? "it only fits a step side bed" : stepBed(bed) ? "a step side bed takes a narrower tailgate" : "this bed has no tailgate";
    if (k == "flare_rear") return stepBed(bed) ? "step side fenders are wide enough" : bed == "" ? "needs the bed first" : "this bed has no fenders";
    return "it doesn't fit this truck";
}
/// Is there anything over this wheel that a wide one would stick out from?
bool coversWide(Rig@ r, int c)
{
    if (isKumo(r) || r.has(S_FLARE[c])) return true;
    if (c < 2) return !r.has(slotOf(c == 0 ? "fender_R" : "fender_L"));
    string b = r.kind[S_BED]; return !closedBody(r.kind[S_CAB]) && (b == "" || stepBed(b) || b == "bed_flat" || b == "bed_fifth");
}
/// Any wheel goes on any truck. This is what comes with it: "" if nothing
float liftFor(string k) { float r = wheelR(k); return r > 0.43f ? 0.10f : r > 0.41f ? 0.05f : 0.f; }
string liftWord(string k) { return liftFor(k) < 0.08f ? "2" : "4"; }
bool rubs(Rig@ r, string k) { return !isKumo(r) && liftOf(r.kind[S_LIFT]) < liftFor(k); }
string wheelCatch(Rig@ r, int c, string k)
{
    bool bare = wideWheel(k) && !coversWide(r, c); if (rubs(r, k)) return "It rubs on hard bumps without a " + liftWord(k) + "-inch lift" + (bare ? ", and it sticks out" : "");
    return bare ? "It sticks out of the fender and throws dirt. A wide flare would cover it" : "";
}
/// Same thing for the shop: it fits, but
string wheelNote(Rig@ r, string k)
{
    bool bare = false; if (wideWheel(k)) for (int c = 0; c < 4; c++) if (!coversWide(r, c)) bare = true;
    string s = rubs(r, k) ? "rubs without a " + liftWord(k) + "-inch lift" : ""; return s != "" ? "Fits, " + s + (bare ? ", sticks out" : "") : bare ? "Fits, sticks out without wide flares" : "";
}
float rubTime = 0.f, rubSaid = -1000.f;
/// Driving on tires that are too big for the space: over a hard bump they hit the fender and lose rubber. Bare wide ones throw dirt at the truck
void rubTires(Rig@ r, BeamClass@ t, float km, float speed)
{
    bool now_ = false; for (int c = 0; c < 4; c++)
    {
        int s = S_WHEEL[c], w = wheelNo(t, c); if (w < 0 || !r.has(s)) continue; string k = r.kind[s];
        if (wideWheel(k) && !coversWide(r, c)) r.dirtMore(km * 0.012f);
        if (speed < 2.f || !rubs(r, k)) continue; float room = 0.095f + liftOf(r.kind[S_LIFT]) + TYRE_R - wheelR(k) + (wideWheel(k) ? 0.f : 0.03f), up = toTruck(t, t.getWheelCentre(w)).y - r.slotPos(s).y;
        if (up > room) { r.cond[s] = clamp(r.cond[s] - frameTime * 0.0012f * clamp((up - room) * 25.f, 0.2f, 1.f), 0.f, 1.f); now_ = true; }
    }
    rubTime = now_ ? rubTime + frameTime : 0.f; if (rubTime > 0.12f && now - rubSaid > 600.f && tutStep < 0) { rubSaid = now; say("The tires rub on the fenders. A lift kit gives them room", 5.f); }
}
/// More reasons why a part can't come off, "" if none
string bodyOff(Rig@ r, BeamClass@ t, int s)
{
    if (s == S_CAB && !isKumo(r) && closedBody(r.kind[s]))
    {
        if (r.has(S_FLARE[2]) || r.has(S_FLARE[3])) return "take the rear flares off";
        if (loadCount(t) > 0) return "empty it";
    }
    return "";
}
/// And why this one can't go on
string bodyOn(Rig@ r, int s, string k)
{
    if (!ofMake(r, kindOf(k))) return needText(r, k); if (s == S_BED && closedBody(r.kind[S_CAB])) return "the " + bodyWord(r.kind[S_CAB]) + " takes the whole frame, take it off to fit a bed";
    if (!suits(r, k)) return needText(r, k);
    if (!isKumo(r) && (s == S_CAB || s == S_BED))
    {
        string cab = s == S_CAB ? k : r.kind[S_CAB], b = s == S_BED ? k : r.kind[S_BED]; int u = units(cab) + units(b);
        if (closedBody(cab)) { if (b != "") return "it takes the whole frame, take the bed off first"; if (u != r.frame) return "this body only fits the " + lower(FRAME_TITLE[u]) + " frame"; }
        if (u > r.frame) return "the " + lower(FRAME_TITLE[r.frame]) + " frame is too short for " + (cab != "" && b != "" ? "a " + lower(kindTitle(cab)) + " and a " + lower(kindTitle(b)) : "it") + (u < 4 ? ", it takes the " + lower(FRAME_TITLE[u]) + " frame" : ", no frame is that long");
    }
    return "";
}
/// Does this truck have the place at all? An SUV or van body is one part: no bed, no tailgate
bool hasPlace(Rig@ r, int s)
{
    if (!motorHas(r, s)) return r.has(s); if (isKumo(r)) { if (!KU_HAS[s]) return false; if (behindSeat(s)) return roomFor(r.kind[S_CAB], s).length() > 0; string id = SL_ID[s], b = r.kind[S_CAB]; return !((id.findFirst("door_R") == 0 && !fourDoors(b)) || (id.findFirst("panel_R") == 0 && isUte(b))); }
    if (s == S_BED) return !closedBody(r.kind[S_CAB]);
    if (s == S_TAILGATE && !r.has(S_BED)) return !closedBody(r.kind[S_CAB]);
    if (behindSeat(s)) return roomFor(r.kind[S_CAB], s).length() > 0;
    if (SL_ID[s].findFirst("door_F") == 0) return true;
    for (uint k = 0; k < KD_ID.length(); k++) if (KD_FIT[k].find(s) >= 0 && suits(r, KD_ID[k])) return true;
    return false;
}
/// How far off the ground a wheel's middle is when the tire just touches
float cornerClear(Rig@ r, int c) { return wheelR(r.has(S_WHEEL[c]) ? r.kind[S_WHEEL[c]] : isWheel(carriedKind()) ? carriedKind() : "wheel") + 0.07f; }
/// The truck standing at the lift sits this much higher than a stock one
float rideOnLift() { for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i]) && flat(actors[i].getVehiclePosition(), gLift) < 3.5f) return rigOf(actors[i]).rideUp(); return 0.f; }
