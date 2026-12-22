// Rig It: what opens on a vehicle - hood, tailgate, hatch, doors, the fold-down bed. Included by rigit_game.as.
//
//   panelOpen(t, "hood")    it is there and it stands open
//   panelClear(t, "hood")   nothing in the way: open, or not on the truck at all
//
// Opening is for the eye (the engine draws the part turned about its hinge) and for loose items: while a tailgate or a
// hatch is open its collision is switched off, and an open tailgate becomes a piece of floor (Actor::setWall).
// How far everything is open lives in the Rig, so it survives parts coming off and going on, and goes into the save.

const array<string> PN_ID    = {"hood", "tailgate", "hatch", "door_FL", "door_FR", "door_RL", "door_RR", "sleeper"};
const array<string> PN_NAME  = {"hood", "tailgate", "hatch", "left door", "right door", "rear left door", "rear right door", "bed"};
const array<float>  PN_TIME  = {0.9f, 0.6f, 1.0f, 0.55f, 0.55f, 0.55f, 0.55f, 0.8f};      // seconds from shut to open
const int PN_N = 8, PN_HOOD = 0, PN_GATE = 1, PN_HATCH = 2, PN_DOOR = 3, PN_BED = 7;
array<int> PN_SLOT;
void initPanels() { PN_SLOT.resize(PN_N); for (int i = 0; i < PN_N; i++) PN_SLOT[i] = slotOf(PN_ID[i]); }
int panelNo(string slot) { return PN_ID.find(slot); }
bool isDoor(int p) { return p >= PN_DOOR && p < PN_DOOR + 4; }

/// It is on the vehicle and it stands open
bool panelOpen(BeamClass@ t, string slot) { int p = panelNo(slot); if (@t == null || p < 0) return false; Rig@ r = rigOf(t); return r.has(PN_SLOT[p]) && r.gap[p] > 0.6f; }
/// Open, or not there
bool panelClear(BeamClass@ t, string slot) { int p = panelNo(slot); if (@t == null || p < 0) return true; return !rigOf(t).has(PN_SLOT[p]) || rigOf(t).gap[p] > 0.6f; }

// ---------------------------------------------------------------- moving them

vector3 turnZ(vector3 p, vector3 h, float a) { float c = cos(a), s = sin(a), x = p.x - h.x, y = p.y - h.y; return vector3(h.x + x * c - y * s, h.y + x * s + y * c, p.z); }
vector3 turnX(vector3 p, vector3 h, float a) { float c = cos(a), s = sin(a), y = p.y - h.y, z = p.z - h.z; return vector3(p.x, h.y + y * c - z * s, h.z + y * s + z * c); }
float ease(float t) { t = clamp(t, 0.f, 1.f); return t * t * (3.f - 2.f * t); }
/// Two points on the hinge and the angle, for this vehicle; k = 0 shut .. 1 open
void hingeOf(Rig@ r, int p, float k, vector3 &out a, vector3 &out b, float &out turn)
{
    float e = r.tail(); k = ease(k);
    if (p == PN_HOOD)       { a = vector3(0.55f, 1.150f, -0.5f); turn = -0.93f * k; }
    else if (p == PN_GATE)  { a = vector3(e - 0.030f, 0.695f, -0.5f); turn = -1.5708f * k; }
    else if (p == PN_HATCH) { a = vector3(e - 0.156f, 1.690f, -0.5f); turn = 1.72f * k; }
    else if (p == PN_BED)   { a = vector3(e - 1.93f, 0.905f, 0.80f); b = a + vector3(1.86f, 0, 0); turn = 1.43f * (1.f - k); return; }
    b = a + vector3(0, 0, 1.f);
}
/// Where to take hold of it, truck coordinates
vector3 handleOf(Rig@ r, int p)
{
    float e = r.tail(); vector3 a, b; float turn;
    if (isDoor(p)) { float s = PN_ID[p].substr(6) == "L" ? 1.f : -1.f, x = p < PN_DOOR + 2 ? 1.70f : 2.55f; float w = 1.12f * ease(r.gap[p]), l = p < PN_DOOR + 2 ? 0.90f : 0.70f; return vector3(x - l + l * cos(w), 1.04f, s * (0.95f + l * sin(w))); }
    hingeOf(r, p, r.gap[p], a, b, turn);
    if (p == PN_BED) return turnX(vector3(e - 0.9f, 0.95f, 0.12f), a, turn);
    vector3 h = p == PN_HOOD ? vector3(-0.74f, 1.08f, 0) : p == PN_GATE ? vector3(e, 1.10f, 0) : vector3(e, 0.80f, 0); h = turnZ(h, a, turn); return vector3(h.x, h.y, 0);
}
/// Draw it where it is and tell loose items about it
void placePanel(Rig@ r, BeamClass@ t, int p)
{
    if (!r.has(PN_SLOT[p])) return; float k = r.gap[p]; string mesh = "pickup_" + PN_ID[p] + ".mesh";
    if (isDoor(p)) { t.swingDoor(PN_ID[p], 1.12f * ease(k)); return; }
    vector3 a, b; float turn; hingeOf(r, p, k, a, b, turn); t.setPanel(mesh, a, b, turn);
    if (p == PN_GATE)
    {
        string n = "bd_" + (r.kind[S_BED] == "bed_xlong" ? 3 : 2); t.muteCabs(n + "0R " + n + "0L " + n + "1L " + n + "1R", k > 0.02f);
        if (k <= 0.02f) { t.removeWall("gate"); return; }
        float x = r.tail() - 0.05f; t.setWall("gate", turnZ(vector3(x, 0.69f, -0.79f), a, turn), turnZ(vector3(x, 0.69f, 0.79f), a, turn), turnZ(vector3(x, 1.15f, 0.79f), a, turn), turnZ(vector3(x, 1.15f, -0.79f), a, turn), k > 0.9f);
    }
    else if (p == PN_HATCH) t.muteCabs("cb_R0R cb_R0L cb_R1L cb_R1R cb_TRL cb_TRR", k > 0.02f);
    else if (p == PN_BED)
    {
        t.setPartHidden("pickup_sleeper_legs.mesh", k < 0.98f); float x0 = a.x, x1 = b.x, n = 0.10f, o = 0.79f;
        for (int i = 0; i < 3; i++)                                                          // top, underside, inner edge
        {
            float y0 = i == 0 ? 1.04f : 0.89f, y1 = i == 1 ? 0.89f : 1.04f, z0 = i == 2 ? n : o; if (i == 2) { y0 = 0.89f; y1 = 1.04f; }
            t.setWall("bed" + i, turnX(vector3(x0, y0, z0), a, turn), turnX(vector3(x1, y0, z0), a, turn), turnX(vector3(x1, y1, n), a, turn), turnX(vector3(x0, y1, n), a, turn), false);
        }
    }
}
/// After a vehicle has been built or built again
void applyPanels(Rig@ r, BeamClass@ t)
{
    if (!hasFrame(t)) return; t.removeWall("");
    for (int p = 0; p < PN_N; p++) { if (!r.has(PN_SLOT[p])) r.gap[p] = r.gapTo[p] = 0.f; else if (r.gap[p] > 0.f || p == PN_BED) placePanel(r, t, p); }
    if (!r.has(PN_SLOT[PN_HATCH]) && isSuv(r.kind[S_CAB])) t.muteCabs("cb_R0R cb_R0L cb_R1L cb_R1R cb_TRL cb_TRR", true);
    holdWalls(r, t);
}
string panelSound(int p, bool shut) { return p == PN_HOOD ? (shut ? "hood_shut" : "hood_open") : p == PN_GATE ? (shut ? "gate_shut" : "gate_open") : p == PN_HATCH ? (shut ? "hatch_shut" : "hatch_open") : p == PN_BED ? (shut ? "bed_up" : "bed_down") : shut ? "door_shut" : "door_open"; }
void movePanel(Rig@ r, BeamClass@ t, int p, bool open)
{
    if ((r.gapTo[p] > 0.5f) == open) return; r.gapTo[p] = open ? 1.f : 0.f;
    if (open || p == PN_BED) play(panelSound(p, !open), fromTruck(t, handleOf(r, p)), 0.8f); saveSoon();
}
/// Once per frame: swing what is on its way, and shut what the wind gets hold of
void panelsFrame(float dt)
{
    for (uint i = 0; i < actors.length(); i++)
    {
        BeamClass@ t = actors[i]; if (!hasFrame(t)) continue; Rig@ r = rigOf(t); bool some = false;
        for (int p = 0; p < PN_N; p++) if (r.gap[p] > 0.f || r.gapTo[p] > 0.f) some = true;
        if (!some) continue;
        float v = t.getSpeed();
        for (int p = 0; p < PN_N; p++)
        {
            if (r.gapTo[p] > 0.5f && p != PN_GATE && p != PN_BED && v > (p == PN_HOOD ? 3.f : 5.f)) { r.gapTo[p] = 0.f; if (@me != null && me.getInstanceId() == t.getInstanceId()) say("The " + PN_NAME[p] + " fell shut"); }
            if (r.gap[p] == r.gapTo[p]) continue;
            float go = dt / PN_TIME[p] * (r.gapTo[p] < r.gap[p] ? 1.25f : 1.f); bool shut = r.gapTo[p] < r.gap[p];
            r.gap[p] = shut ? (r.gap[p] - go < r.gapTo[p] ? r.gapTo[p] : r.gap[p] - go) : (r.gap[p] + go > r.gapTo[p] ? r.gapTo[p] : r.gap[p] + go);
            placePanel(r, t, p); if (shut && r.gap[p] == 0.f && p != PN_BED) play(panelSound(p, true), fromTruck(t, handleOf(r, p)), 0.9f);
        }
    }
}
/// Getting in and out works the driver's door by itself (Character.cpp); what was open is shut again afterwards
void boardingDoor(BeamClass@ t, int stage) { if (@t == null || !hasFrame(t) || (stage != 4 && stage != 7)) return; Rig@ r = rigOf(t); r.gap[PN_DOOR] = r.gapTo[PN_DOOR] = 0.f; }

// ---------------------------------------------------------------- on foot, at the truck

bool qPanel = false;
bool panelReach(Rig@ r, int p, vector3 l)                                          // l = where you stand, truck coordinates
{
    float e = r.tail(); if (l.y < -0.6f || l.y > 1.2f) return false;
    if (p == PN_HOOD) return l.x > -2.0f && l.x < 0.75f && abs(l.z) < 1.8f && (l.x < -0.75f || abs(l.z) > 0.7f);
    if (p == PN_GATE || p == PN_HATCH) return l.x > e - 0.3f && l.x < e + 1.7f && abs(l.z) < 1.25f;
    if (p == PN_BED) return l.x > e - 0.2f && l.x < e + 1.4f && abs(l.z) < 1.1f;
    bool left = PN_ID[p].substr(6) == "L"; if ((l.z > 0.f) != left || abs(l.z) > 2.3f || abs(l.z) < 0.7f) return false;
    return p < PN_DOOR + 2 ? l.x > 0.7f && l.x < 2.5f : l.x > 1.8f && l.x < 3.2f;
}
/// Why it can't be moved now, "" if it can
string panelProblem(Rig@ r, BeamClass@ t, int p, bool open)
{
    if (p == PN_GATE && !open) for (uint i = 0; i < things.length(); i++) { vector3 l = toTruck(t, things[i].getPosition()); if (things[i].getId() != carryId && abs(l.z) < 0.95f && l.y > 0.6f && l.y < 1.6f && l.x + things[i].getHalfSize().x > r.tail() + 0.06f && l.x < r.tail() + 0.7f) return "Clear the tailgate first"; }
    if (p == PN_BED) { if (!panelClear(t, "hatch")) return "Open the hatch first"; for (uint i = 0; open && i < things.length(); i++) { vector3 l = toTruck(t, things[i].getPosition()); if (things[i].getId() != carryId && inHold(r, l) && l.z + things[i].getHalfSize().z > 0.08f && l.x + things[i].getHalfSize().x > r.tail() - 1.95f) return "Clear the left side first"; } }
    return "";
}
string panelText(Rig@ r, int p) { bool open = r.gapTo[p] < 0.5f; return (open ? (p == PN_BED ? "Fold down the " : p == PN_GATE ? "Lower the " : "Open the ") : (p == PN_BED ? "Fold up the " : p == PN_GATE ? "Raise the " : "Close the ")) + PN_NAME[p]; }
void offerPanels(BeamClass@ t)
{
    if (!hasFrame(t) || abs(t.getSpeed()) > 1.f || tool == T_SPRAY || tool == T_BRUSH) return;
    ItemClass@ c = carried(); if (@c != null && heavyKind(info(c).kind)) return;
    Rig@ r = rigOf(t); vector3 l = toTruck(t, pos); int best = -1, near = -1; float bd = 9.f; bool q = inputs.isKeyDown(KC_Q), edge = q && !qPanel; qPanel = q;
    for (int p = 0; p < PN_N; p++)
    {
        if (!r.has(PN_SLOT[p]) || !panelReach(r, p, l) || (p == PN_BED && !panelClear(t, "hatch"))) continue;
        float o = aimOff(fromTruck(t, handleOf(r, p))); bool door = isDoor(p);
        if (o > (door ? 0.42f : r.gapTo[p] > 0.5f && p != PN_BED ? 0.6f : 1.6f)) { if (!door && r.gapTo[p] > 0.5f && near < 0) near = p; continue; }
        if (!door && p != PN_BED && r.gapTo[p] > 0.5f) near = p;
        float d = (door ? 0.30f : p == PN_BED ? 0.34f : 0.30f) + o * 0.55f; if (d < bd) { bd = d; best = p; }
    }
    if (tool == T_WRENCH)                                                              // the wrench takes parts off when you hold E; a tap works the hinge
    {
        int p = pick >= 0 && offId == "off:" + pick ? panelNo(SL_ID[pick]) : -1; if (p >= 0 && p != PN_BED && panelReach(r, p, l)) offerTap("panel:" + p, panelText(r, p));
        else if (best >= 0 && offId == "") offer("panel:" + best, panelText(r, best), bd);
        return;
    }
    if (best >= 0) offer("panel:" + best, panelText(r, best), bd);
    if (near >= 0 && offId != "panel:" + near && offId.findFirst("panel:") != 0) { if (sideHint == "") sideHint = "Q: " + lower(panelText(r, near)); if (edge) panelAction("panel:" + near, t); }
}
bool panelAction(string id, BeamClass@ t)
{
    if (id.findFirst("panel:") != 0 || @t == null) return false;
    int p = parseInt(id.substr(6)); Rig@ r = rigOf(t); bool open = r.gapTo[p] < 0.5f; string w = panelProblem(r, t, p, open); if (w != "") { bad(w); return true; }
    game.personTouch(inReach(fromTruck(t, handleOf(r, p)) + vector3(0, open ? 0.f : -0.1f, 0)), 0.55f); movePanel(r, t, p, open); return true;
}
/// For a job that needs it open: offers to open it, and says so. False = it is clear already
bool askPanel(BeamClass@ t, string slot)
{
    if (panelClear(t, slot)) return false; int p = panelNo(slot); Rig@ r = rigOf(t);
    offId = "panel:" + p; offText = panelText(r, p); offHold = 0.f; offDist = 0.f; return true;
}

// ---------------------------------------------------------------- saving

string panelsText(Rig@ r) { string s = ""; for (int p = 0; p < PN_N; p++) if (r.gapTo[p] > 0.5f && !isDoor(p)) s += (s == "" ? "" : " ") + PN_ID[p]; return s == "" ? "-" : s; }
void panelsFrom(Rig@ r, string s) { array<string>@ a = s.split(" "); for (int p = 0; p < PN_N; p++) r.gap[p] = r.gapTo[p] = a.find(PN_ID[p]) >= 0 ? 1.f : 0.f; }
