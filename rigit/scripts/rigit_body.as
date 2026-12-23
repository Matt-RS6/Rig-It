// Rig It: which cab, bed, doors, fenders, wheels and lift kit go together. Included by rigit_game.as.
// An SUV or van body is one part that takes the whole frame: it sits in the cab slot and leaves no place for a bed.

int S_LIFT = -1; array<int> S_FLARE;                    // by corner, CORNER order
const float TYRE_R = 0.39f;
bool isVan(string k) { return k.findFirst("cab_van") == 0; }
bool closedBody(string k) { return isSuv(k) || isVan(k); }
string bodyWord(string k) { return isVan(k) ? "van body" : "SUV body"; }
bool isWheel(string k) { return k == "wheel" || k.findFirst("wheel_") == 0; }
float wheelR(string k) { return k == "wheel_33" ? 0.419f : k == "wheel_35" ? 0.4445f : TYRE_R; }
bool wideWheel(string k) { return k == "wheel_wide" || k == "wheel_35"; }
bool stepBed(string k) { return k.findFirst("bed_step") == 0; }
/// Metres a lift kit puts between frame and axles
float liftOf(string k) { return isLiftKit(k) ? units(k) * 0.0254f : 0.f; }
bool isLiftKit(string k) { return k.findFirst("lift_") == 0; }

/// Does this part go with the cab and bed that are on? Most parts don't care
bool suits(Rig@ r, string k)
{
    int i = kindOf(k); if (i < 0 || KD_NEEDS[i] == "") return true;
    array<string>@ a = KD_NEEDS[i].split(" "); return a.find(r.kind[S_CAB]) >= 0 || a.find(r.kind[S_BED]) >= 0;
}
string needText(Rig@ r, string k)
{
    string cab = r.kind[S_CAB], bed = r.kind[S_BED];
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
    if (r.has(S_FLARE[c])) return true;
    if (c < 2) return !r.has(slotOf(c == 0 ? "fender_R" : "fender_L"));
    string b = r.kind[S_BED]; return !closedBody(r.kind[S_CAB]) && (b == "" || stepBed(b) || b == "bed_flat" || b == "bed_fifth");
}
string wheelProblem(Rig@ r, int c, string k)
{
    float up = liftOf(r.kind[S_LIFT]);
    if (k == "wheel_33" && up < 0.05f) return "it rubs, fit a 2-inch lift first";
    if (k == "wheel_35" && up < 0.10f) return "it rubs, fit a 4-inch lift first";
    if (wideWheel(k) && !coversWide(r, c)) return "it sticks out, fit a wide flare first";
    return "";
}
/// Same thing for the shop: what this wheel needs that your truck hasn't got
string wheelNeed(Rig@ r, string k)
{
    if (k == "wheel_33" && liftOf(r.kind[S_LIFT]) < 0.05f) return "Needs a 2-inch lift"; bool low = k == "wheel_35" && liftOf(r.kind[S_LIFT]) < 0.10f, bare = false;
    if (wideWheel(k)) for (int c = 0; c < 4; c++) if (!coversWide(r, c)) bare = true;
    return low ? (bare ? "Needs a 4-inch lift and wide flares" : "Needs a 4-inch lift") : bare ? "Needs wide flares" : "";
}
/// More reasons why a part can't come off, "" if none
string bodyOff(Rig@ r, BeamClass@ t, int s)
{
    if (s == S_CAB && closedBody(r.kind[s]))
    {
        if (r.has(S_FLARE[2]) || r.has(S_FLARE[3])) return "take the rear flares off";
        if (loadCount(t) > 0) return "empty it";
    }
    return "";
}
/// And why this one can't go on
string bodyOn(Rig@ r, int s, string k)
{
    if (s == S_BED && closedBody(r.kind[S_CAB])) return "the " + bodyWord(r.kind[S_CAB]) + " takes the whole frame, take it off to fit a bed";
    if (!suits(r, k)) return needText(r, k);
    int c = S_WHEEL.find(s); if (c >= 0) return wheelProblem(r, c, k);
    bool big = false;                                    // sheet metal over a wheel that is too wide for it
    if (s == slotOf("fender_R")) big = wideWheel(r.kind[S_WHEEL[0]]); else if (s == slotOf("fender_L")) big = wideWheel(r.kind[S_WHEEL[1]]);
    else if ((s == S_CAB && closedBody(k)) || (s == S_BED && !stepBed(k) && k != "bed_flat" && k != "bed_fifth")) big = wideWheel(r.kind[S_WHEEL[2]]) || wideWheel(r.kind[S_WHEEL[3]]);
    if (big) return (s == S_CAB || s == S_BED ? "take the wide rear wheels off first" : "take that wide wheel off first");
    if (s == S_CAB || s == S_BED)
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
