// Rig It: what opens on a vehicle - hood, tailgate, hatch, doors, the fold-down bed. Included by rigit_game.as.
//
//   panelOpen(t, "hood")    it is there and it stands open
//   panelClear(t, "hood")   nothing in the way: open, or not on the truck at all
//
// Opening is for the eye (the engine draws the part turned about its hinge) and for loose items: while a tailgate or a
// hatch is open its collision is switched off, and an open tailgate becomes a piece of floor (Actor::setWall).
// How far everything is open lives in the Rig, so it survives parts coming off and going on, and goes into the save.

const array<string> PN_ID    = {"hood", "tailgate", "hatch", "door_FL", "door_FR", "door_RL", "door_RR", "sleeper", "door_BL", "door_BR"};
const array<string> PN_NAME  = {"hood", "tailgate", "hatch", "left door", "right door", "rear left door", "rear right door", "bed", "left back door", "right back door"};
const array<float>  PN_TIME  = {0.9f, 0.6f, 1.0f, 0.55f, 0.55f, 0.55f, 0.55f, 0.8f, 0.7f, 0.7f};      // seconds from shut to open
const int PN_N = 10, PN_HOOD = 0, PN_GATE = 1, PN_HATCH = 2, PN_DOOR = 3, PN_SIDE = 6, PN_BED = 7, PN_BL = 8, PN_BR = 9;
array<int> PN_SLOT;
void initPanels() { PN_SLOT.resize(PN_N); for (int i = 0; i < PN_N; i++) PN_SLOT[i] = slotOf(PN_ID[i]); }
int panelNo(string slot) { return PN_ID.find(slot); }
bool isDoor(int p) { return p >= PN_DOOR && p < PN_DOOR + 4; }
bool backDoor(int p) { return p == PN_BL || p == PN_BR; }
/// A van's right side door runs on a rail instead of a hinge
bool slides(Rig@ r, int p) { return p == PN_SIDE && isVan(r.kind[S_CAB]); }
string panelName(Rig@ r, int p) { if (isKumo(r)) return kumoPanelName(r, p); return slides(r, p) ? "side door" : PN_NAME[p]; }
vector3 slideBy(float k) { k = ease(k); return vector3(0.98f * clamp((k - 0.12f) / 0.88f, 0.f, 1.f), 0, -0.085f * clamp(k / 0.12f, 0.f, 1.f)); }

/// It is on the vehicle and it stands open
bool panelOpen(BeamClass@ t, string slot) { int p = panelNo(slot); if (@t == null || p < 0) return false; Rig@ r = rigOf(t); return r.has(pnSlot(r, p)) && r.gap[p] > 0.6f; }
/// Can cargo and seats go through the back?
bool backClear(BeamClass@ t) { string c = rigOf(t).kind[S_CAB]; return isSuv(c) || (kumoBody(c) && !isUte(c)) ? panelClear(t, "hatch") : isVan(c) && (panelClear(t, "door_BL") || panelClear(t, "door_BR")); }
/// Open, or not there
bool panelClear(BeamClass@ t, string slot) { int p = panelNo(slot); if (@t == null || p < 0) return true; return !rigOf(t).has(pnSlot(rigOf(t), p)) || rigOf(t).gap[p] > 0.6f; }

// ---------------------------------------------------------------- moving them

vector3 turnZ(vector3 p, vector3 h, float a) { float c = cos(a), s = sin(a), x = p.x - h.x, y = p.y - h.y; return vector3(h.x + x * c - y * s, h.y + x * s + y * c, p.z); }
vector3 turnX(vector3 p, vector3 h, float a) { float c = cos(a), s = sin(a), y = p.y - h.y, z = p.z - h.z; return vector3(p.x, h.y + y * c - z * s, h.z + y * s + z * c); }
float ease(float t) { t = clamp(t, 0.f, 1.f); return t * t * (3.f - 2.f * t); }
/// Two points on the hinge and the angle, for this vehicle; k = 0 shut .. 1 open
void hingeOf(Rig@ r, int p, float k, vector3 &out a, vector3 &out b, float &out turn)
{
    float e = r.tail(); k = ease(k); if (isKumo(r)) { kumoHinge(r, p, k, a, turn); b = a + vector3(0, 0, 1.f); return; }
    if (p == PN_HOOD)       { a = vector3(0.55f, 1.150f, -0.5f); turn = -0.93f * k; }
    else if (p == PN_GATE)  { a = vector3(e - 0.030f, 0.695f, -0.5f); turn = -1.5708f * k; }
    else if (p == PN_HATCH) { a = vector3(e - 0.156f, 1.690f, -0.5f); turn = 1.72f * k; }
    else if (p == PN_BED)   { a = vector3(e - 1.93f, 0.957f, 0.72f); b = a + vector3(1.86f, 0, 0); turn = 1.31f * (1.f - k); return; }
    else if (backDoor(p))   { float s = p == PN_BL ? 1.f : -1.f; a = vector3(e, 0.7f, 0.80f * s); b = a + vector3(0, 1.f, 0); turn = -1.78f * k * s; return; }
    b = a + vector3(0, 0, 1.f);
}
/// Where to take hold of it, truck coordinates
vector3 handleOf(Rig@ r, int p)
{
    if (isKumo(r)) return kumoHandle(r, p); float e = r.tail(); vector3 a, b; float turn;
    if (slides(r, p)) return vector3(2.06f, 1.04f, -0.98f) + slideBy(r.gap[p]);
    if (isDoor(p)) { float s = PN_ID[p].substr(6) == "L" ? 1.f : -1.f, x = p < PN_DOOR + 2 ? 1.70f : 2.55f; float w = 1.12f * ease(r.gap[p]), l = p < PN_DOOR + 2 ? 0.90f : 0.70f; return vector3(x - l + l * cos(w), 1.04f, s * (0.95f + l * sin(w))); }
    hingeOf(r, p, r.gap[p], a, b, turn);
    if (p == PN_BED) return turnX(vector3(e - 0.9f, 1.0f, 0.04f), a, turn);
    if (backDoor(p)) { float s = p == PN_BL ? 1.f : -1.f; return vector3(e - 0.72f * sin(turn) * s, 1.1f, s * (0.80f - 0.72f * cos(turn))); }
    vector3 h = p == PN_HOOD ? vector3(-0.74f, 1.08f, 0) : p == PN_GATE ? vector3(e, 1.10f, 0) : vector3(e, 0.80f, 0); h = turnZ(h, a, turn); return vector3(h.x, h.y, 0);
}
/// The lever on the inside of a door, truck coordinates
vector3 leverOf(Rig@ r, int p)
{
    if (isKumo(r)) return kumoLever(r, p); if (slides(r, p)) return vector3(2.00f, 1.14f, -0.83f) + slideBy(r.gap[p]); float s = PN_ID[p].substr(6) == "L" ? 1.f : -1.f, x = p < PN_DOOR + 2 ? DOOR_X : DOOR_X + 1.155f, w = 1.12f * ease(r.gap[p]), l = 0.48f, n = -0.085f;      // l along the door from its hinge, n into the cab
    return vector3(x + l * cos(w) - n * sin(w), 0.947f, s * (0.95f + l * sin(w) + n * cos(w)));
}
const float DOOR_X = 0.71f;
/// The dot on what you take hold of to open or shut it: -1 = no, or how near it is
float panelEyed(BeamClass@ t, Rig@ r, int p)
{
    float e = r.tail(); bool up = r.gapTo[p] > 0.5f; vector3 h = fromTruck(t, handleOf(r, p)); float d = h.distance(game.getCameraPosition());
    if (isDoor(p)) return on(h, 0.11f) ? d : up && on(fromTruck(t, leverOf(r, p)), 0.11f) ? d : -1.f;
    if (backDoor(p)) return on(h, 0.13f) ? d : -1.f;
    if (p == PN_BED) return on(h, 0.40f) ? d : -1.f;
    if (up) return p == PN_GATE ? hitTruck(t, vector3(e - 0.05f, 0.60f, -0.82f), vector3(e + 0.50f, 0.76f, 0.82f)) : on(h, 0.40f) ? d : -1.f;
    if (isKumo(r)) { vector3 lo, hi; kumoShut(r, p, lo, hi); return hitTruck(t, lo, hi); }
    if (p == PN_HOOD) return hitTruck(t, vector3(-0.84f, 0.94f, -0.85f), vector3(0.60f, 1.20f, 0.85f));
    return hitTruck(t, vector3(e - (p == PN_HATCH ? 0.22f : 0.07f), 0.66f, -0.82f), vector3(e + 0.05f, p == PN_HATCH ? 1.72f : 1.17f, 0.82f));
}
/// Draw it where it is and tell loose items about it
void placePanel(Rig@ r, BeamClass@ t, int p)
{
    int s_ = pnSlot(r, p); if (!r.has(s_)) return; float k = r.gap[p]; string mesh = (isKumo(r) ? slMesh(r, s_) : "pickup_" + r.kind[s_]) + ".mesh";
    if (slides(r, p)) { t.slidePanel(mesh, vector3(2.4f, 1.f, -0.95f), slideBy(k)); return; }
    if (isDoor(p)) { t.swingDoor(PN_ID[p], 1.12f * ease(k)); return; }
    vector3 a, b; float turn; hingeOf(r, p, k, a, b, turn); t.setPanel(mesh, a, b, turn);
    if (p == PN_GATE && isKumo(r)) { t.muteCabs("cb_E0R cb_E0L cb_E1L cb_E1R", k > 0.02f); if (k <= 0.02f) t.removeWall("gate"); else t.setWall("gate", turnZ(vector3(3.74f, 0.58f, -0.62f), a, turn), turnZ(vector3(3.74f, 0.58f, 0.62f), a, turn), turnZ(vector3(3.74f, 0.98f, 0.62f), a, turn), turnZ(vector3(3.74f, 0.98f, -0.62f), a, turn), k > 0.9f); }
    else if (p == PN_GATE)
    {
        string n = "bd_" + (r.kind[S_BED].findFirst("xlong") >= 0 ? 3 : 2); t.muteCabs(n + "0R " + n + "0L " + n + "1L " + n + "1R", k > 0.02f);
        if (k <= 0.02f) { t.removeWall("gate"); return; }
        float x = r.tail() - 0.05f, w = r.kind[S_TAILGATE] == "tailgate" ? 0.79f : 0.60f; t.setWall("gate", turnZ(vector3(x, 0.69f, -w), a, turn), turnZ(vector3(x, 0.69f, w), a, turn), turnZ(vector3(x, 1.15f, w), a, turn), turnZ(vector3(x, 1.15f, -w), a, turn), k > 0.9f);
    }
    else if (p == PN_HATCH || backDoor(p)) openBack(r, t);
    else if (p == PN_BED)
    {
        t.setPartHidden("pickup_sleeper_legs.mesh", k < 0.98f); float x0 = a.x, x1 = b.x, n = 0.02f, o = 0.71f, top = 1.09f, low = 0.94f;
        for (int i = 0; i < 3; i++)                                                          // top, underside, inner edge
        {
            float y0 = i == 0 ? top : low, y1 = i == 1 ? low : top, z0 = i == 2 ? n : o;
            t.setWall("bed" + i, turnX(vector3(x0, y0, z0), a, turn), turnX(vector3(x1, y0, z0), a, turn), turnX(vector3(x1, y1, n), a, turn), turnX(vector3(x0, y1, n), a, turn), false);
        }
    }
}
/// The back of a closed body: solid while everything is shut; else each half that is still shut holds on its own
void openBack(Rig@ r, BeamClass@ t)
{
    if (isKumo(r)) { if (!isUte(r.kind[S_CAB])) t.muteCabs("cb_E0R cb_E0L cb_E1L cb_E1R cb_R1R cb_R1L cb_TRR cb_TRL", !r.has(S_TRUNK) || r.gap[PN_HATCH] > 0.02f); return; }
    bool van = isVan(r.kind[S_CAB]); if (!van && !isSuv(r.kind[S_CAB])) return; bool any_ = !van && (!r.has(S_HATCH) || r.gap[PN_HATCH] > 0.02f);
    for (int p = PN_BL; van && p <= PN_BR; p++) if (!r.has(PN_SLOT[p]) || r.gap[p] > 0.02f) any_ = true;
    t.muteCabs("cb_R0R cb_R0L cb_R1L cb_R1R cb_TRL cb_TRR", any_); float x = r.tail() - 0.04f;
    for (int p = PN_BL; van && p <= PN_BR; p++)
    {
        float s = p == PN_BL ? 0.88f : -0.88f; if (any_ && r.has(PN_SLOT[p]) && r.gap[p] <= 0.02f) t.setWall(PN_ID[p], vector3(x, 0.68f, 0), vector3(x, 0.68f, s), vector3(x, 1.92f, s), vector3(x, 1.92f, 0), false); else t.removeWall(PN_ID[p]);
    }
}
/// After a vehicle has been built or built again
void applyPanels(Rig@ r, BeamClass@ t)
{
    if (!hasFrame(t)) return; t.removeWall("");
    for (int p = 0; p < PN_N; p++) { if (!r.has(pnSlot(r, p))) r.gap[p] = r.gapTo[p] = 0.f; else if (r.gap[p] > 0.f || p == PN_BED) placePanel(r, t, p); }
    openBack(r, t); holdWalls(r, t);
}
string panelSound(Rig@ r, int p, bool shut) { return slides(r, p) ? (shut ? "slide_shut" : "slide_open") : p == PN_HOOD ? (shut ? "hood_shut" : "hood_open") : p == PN_GATE ? (shut ? "gate_shut" : "gate_open") : p == PN_HATCH ? (shut ? "hatch_shut" : "hatch_open") : p == PN_BED ? (shut ? "bed_up" : "bed_down") : shut ? "door_shut" : "door_open"; }
void movePanel(Rig@ r, BeamClass@ t, int p, bool open)
{
    if ((r.gapTo[p] > 0.5f) == open) return; r.gapTo[p] = open ? 1.f : 0.f;
    if (open || p == PN_BED) play(panelSound(r, p, !open), fromTruck(t, handleOf(r, p)), 0.8f); saveSoon();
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
            if (r.gapTo[p] > 0.5f && p != PN_GATE && p != PN_BED && v > (p == PN_HOOD ? 3.f : 5.f)) { r.gapTo[p] = 0.f; if (@me != null && me.getInstanceId() == t.getInstanceId()) say("The " + panelName(r, p) + " fell shut"); }
            if (r.gap[p] == r.gapTo[p]) continue;
            float go = dt / PN_TIME[p] * (r.gapTo[p] < r.gap[p] ? 1.25f : 1.f); bool shut = r.gapTo[p] < r.gap[p];
            r.gap[p] = shut ? (r.gap[p] - go < r.gapTo[p] ? r.gapTo[p] : r.gap[p] - go) : (r.gap[p] + go > r.gapTo[p] ? r.gapTo[p] : r.gap[p] + go);
            placePanel(r, t, p); if (shut && r.gap[p] == 0.f && p != PN_BED) play(panelSound(r, p, true), fromTruck(t, handleOf(r, p)), 0.9f);
        }
    }
}
/// Getting in and out works the driver's door by itself (Character.cpp); what was open is shut again afterwards
void boardingDoor(BeamClass@ t, int stage) { if (@t == null || !hasFrame(t) || (stage != 4 && stage != 7)) return; Rig@ r = rigOf(t); r.gap[PN_DOOR] = r.gapTo[PN_DOOR] = 0.f; }

// ---------------------------------------------------------------- on foot, at the truck

bool qPanel = false; int panelOn = -1;                                             // the truck whose doors are on offer
bool panelReach(Rig@ r, int p, vector3 l)                                          // l = where you stand, truck coordinates
{
    float e = r.tail(); if (l.y < -0.6f || l.y > 1.2f) return false;
    if (p == PN_HOOD) return l.x > -2.0f && l.x < 0.75f && abs(l.z) < 1.8f && (l.x < -0.75f || abs(l.z) > 0.7f);
    if (p == PN_GATE || p == PN_HATCH || backDoor(p)) return l.x > e - 0.3f && l.x < e + 1.7f && abs(l.z) < (backDoor(p) ? 1.7f : 1.25f);
    if (p == PN_BED) return l.x > e - 0.2f && l.x < e + 1.4f && abs(l.z) < 1.1f;
    bool left = PN_ID[p].substr(6) == "L"; if ((l.z > 0.f) != left || abs(l.z) > 2.3f || abs(l.z) < 0.7f) return false;
    if (slides(r, p)) return l.x > 1.4f && l.x < 3.9f;
    return p < PN_DOOR + 2 ? l.x > 0.7f && l.x < 2.5f : l.x > 1.8f && l.x < 3.2f;
}
/// Why it can't be moved now, "" if it can
string panelProblem(Rig@ r, BeamClass@ t, int p, bool open)
{
    if (p == PN_GATE && !open) for (uint i = 0; i < things.length(); i++) { vector3 l = toTruck(t, things[i].getPosition()); if (things[i].getId() != carryId && abs(l.z) < 0.95f && l.y > 0.6f && l.y < 1.6f && l.x + things[i].getHalfSize().x > r.tail() + 0.06f && l.x < r.tail() + 0.7f) return "Clear the tailgate first"; }
    if (p == PN_BED) { if (!backClear(t)) return isVan(r.kind[S_CAB]) ? "Open a back door first" : "Open the hatch first"; for (uint i = 0; open && i < things.length(); i++) { vector3 l = toTruck(t, things[i].getPosition()); if (things[i].getId() != carryId && inHold(r, l) && l.z + things[i].getHalfSize().z > 0.02f && l.x + things[i].getHalfSize().x > r.tail() - 1.95f) return "Clear the left side first"; } }
    return "";
}
string panelText(Rig@ r, int p) { bool open = r.gapTo[p] < 0.5f; return (open ? (p == PN_BED ? "Fold down the " : p == PN_GATE ? "Lower the " : "Open the ") : (p == PN_BED ? "Fold up the " : p == PN_GATE ? "Raise the " : "Close the ")) + panelName(r, p); }
void offerPanels(BeamClass@ t)
{
    if (!hasFrame(t) || abs(t.getSpeed()) > 1.f || tool == T_SPRAY || tool == T_BRUSH) return;
    ItemClass@ c = carried(); if (@c != null && heavyKind(info(c).kind)) return;
    Rig@ r = rigOf(t); vector3 l = toTruck(t, pos); int best = -1, near = -1; float bd = 9.f; bool q = inputs.isKeyDown(KC_Q), edge = q && !qPanel; qPanel = q;
    for (int p = 0; p < PN_N; p++)
    {
        if (!r.has(pnSlot(r, p)) || !panelReach(r, p, l) || (p == PN_BED && !backClear(t))) continue;
        bool door = isDoor(p) || backDoor(p); if (!door && p != PN_BED && r.gapTo[p] > 0.5f) near = p;
        if (@c != null && !door && r.gapTo[p] > 0.5f) continue;                       // something in your hands: a tailgate that is down is a place to put it
        float d = panelEyed(t, r, p); if (d < 0.f) continue; d = ord(d); if (d < bd) { bd = d; best = p; }
    }
    if (tool == T_WRENCH)                                                              // the wrench takes parts off when you hold E; a tap works the hinge
    {
        int p = @aim != null && aim.h.t is t && aim.s < 1000 && offId != "" && offId == askId ? panelAt(r, aim.s) : -1; if (p >= 0 && p != PN_BED && panelReach(r, p, l)) offerTap("panel:" + p, panelText(r, p));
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
void panelsFrom(Rig@ r, string s) { array<string>@ a = s.split(" "); for (int p = 0; p < PN_N; p++) if (!isDoor(p)) r.gap[p] = r.gapTo[p] = a.find(PN_ID[p]) >= 0 ? 1.f : 0.f; }
/// Everything that stands open, the doors too: for co-op
string openText(Rig@ r) { string s = "-"; for (int p = 0; p < PN_N; p++) if (r.gapTo[p] > 0.5f) s += " " + PN_ID[p]; return s; }
