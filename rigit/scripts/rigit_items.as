// Rig It: loose objects - parts, crates, cans - picking up, carrying, loading into the bed.

class Item { string kind; float cond = 1.f; color c1 = color(0.74f, 0.10f, 0.10f, 1); color c2 = color(0.81f, 0.81f, 0.80f, 1); float dirt = 0.f; float fuel = 0.f; string deco = ""; Rig@ eng; Rig@ tied; string how = ""; vector3 ta, tb, tc; }      // eng: an engine and what is bolted to it, or the engine on a stand; tied: on this truck, see rigit_jack.as
dictionary itemInfo;          // instance id -> Item
int carryId = -1;
const float REACH = 1.35f;

array<ItemClass@>@ things;    // every loose item in the world, refreshed once per frame

ItemClass@ itemById(int id)
{
    if (id < 0) return null;
    for (uint i = 0; i < things.length(); i++) if (things[i].getId() == id) return things[i];
    return null;
}
void dropItem(int id) { itemInfo.delete("" + id); game.removeItem(id); @things = game.getAllItems(); }
Item@ info(ItemClass@ a)
{
    string k = "" + a.getId(); Item@ it;
    if (itemInfo.exists(k)) { itemInfo.get(k, @it); return it; }
    @it = Item(); it.kind = a.getKind(); itemInfo.set(k, @it); return it;
}
string itemTitle(string kind)
{
    if (kind == "wheel") return "wheel";
    if (isWheel(kind)) { string t = kindTitle(kind); return kumoWheel(kind) ? t : lower(t.substr(0, 1)) + t.substr(1); } if (HC_ITEM.find(kind) >= 0) return "hub cap, " + HC_NAME[HC_ITEM.find(kind)].substr(9);
    if (kind == "pads") return "brake pads"; if (isTire(kind)) return sizeName(kind) + " tire"; if (isRim(kind)) { int i = rimNo(kind); return i < 0 ? "rim" : lower(RM_NAME[i]) + ", " + RM_SIZE[i]; } if (kind == "compressor") return "air compressor"; if (kind == "drain_pan") return "drain pan";
    if (bikeThing(kind)) { string t = bikeThingName(kind); return lower(t.substr(0, 1)) + t.substr(1); } if (kind == "gascan") return "gas can";
    if (kind == HAUL_WHEEL) return "trailer wheel";
    if (kind == "oil") return "jug of oil";
    if (kind == "coolant") return "jug of coolant";
    if (kind == "clutch_kit") return "clutch kit";
    if (kind == "atf") return "jug of transmission fluid";
    if (kind == "engine_stand") return "engine stand"; if (kind == CRANE) return "yard hoist"; if (workKind(kind) >= 0) return WORK_SHORT[workKind(kind)]; if (kind == "floor_jack") return "rolling jack"; if (kind == "jack_stand") return "jack stand"; if (kind == "straps") return "ratchet straps"; if (kind == "radio") return "portable radio";
    if (kind == "crate") return "supply crate";
    if (kind == "crate_fragile") return "fragile crate";
    if (kind == "crate_heavy") return "machine parts";
    if (kind == "crate_blast") return "blasting supplies";
    if (kind == "drum") return "chemical drum";
    return kindOf(kind) >= 0 ? lower(kindTitle(kind)) : kind;
}
/// Small letters, except in words that are written big: SUV, V8, 82PS
string lower(string s)
{
    string o = ""; array<string>@ w = s.split(" ");
    for (uint k = 0; k < w.length(); k++)
    {
        int big = 0, digits = 0; for (uint i = 0; i < w[k].length(); i++) { uint8 c = w[k][i]; if (c >= 65 && c <= 90) big++; else if (c >= 48 && c <= 57) digits++; }
        if (k > 0) o += " "; if (big > 1 || (big > 0 && digits > 0)) { o += w[k]; continue; }
        for (uint i = 0; i < w[k].length(); i++) { uint8 c = w[k][i]; if (c >= 65 && c <= 90) c += 32; string ch = " "; ch[0] = c; o += ch; }
    }
    return o;
}
/// at = the spot on the floor under its middle
ItemClass@ spawnItem(string kind, vector3 at, float yawDeg, float cond = 1.f)
{
    kind = newTireName(kind); ItemClass@ a = game.spawnItem(kind, at, yawDeg);
    if (@a == null) { game.log("[RigIt] could not spawn " + kind); return null; }
    Item it; it.kind = kind; it.cond = cond; itemInfo.set("" + a.getId(), @it); if (isWheel(kind)) it.fuel = PSI_GOOD; if (isEngine(kind)) { @it.eng = bareEngine(kind, cond); }
    @things = game.getAllItems();
    return a;
}
void paintItem(ItemClass@ a, color c1, color c2, float dirt)
{
    Item@ it = info(a); it.c1 = c1; it.c2 = c2; it.dirt = dirt;
    a.setPaint(c1, c2, dirt);
}
ItemClass@ carried() { return itemById(carryId); }
string carriedKind() { ItemClass@ c = carried(); return @c == null ? "" : info(c).kind; }
bool isCargo(string k) { return k.findFirst("crate") == 0 || k == "drum"; }

// ---- in your hands, or on the garage's chain hoist when it is too heavy for that ----
vector3 hoistAt, hoistWas; float hoistYaw = 0.f; Ogre::SceneNode@ chainTop = null; Ogre::SceneNode@ chainLow = null;
const float ROOF = 4.45f; float hoistFloor = 0.f, hoistRoof = 4.45f;
/// The garage part of a home
bool garagePart(Place@ a, vector3 w)
{
    if (HK_ROLLS[a.kind] == 0 || !a.has(w)) return false; vector3 l = a.local(w), r = a.roll(0); if (a.kind == HK_COTTAGE || a.kind == HK_HOUSE) return abs(l.z - r.z) < HK_ROLLW[a.kind] * 0.5f + 1.2f; return true;
}
/// A chain hoist hangs in every garage you own. Where is the floor under it, how high is the roof
bool hoistAbove(vector3 w, bool take = false)
{
    if (inGarage(w)) { if (take) { hoistFloor = gLift.y; hoistRoof = ROOF; } return true; }
    for (uint i = 0; i < homes.length(); i++) { Place@ a = homes[i]; if (!a.mine || !garagePart(a, w)) continue; if (take) { hoistFloor = a.at.y + 0.02f; hoistRoof = min(ROOF, HK_ROLLH[a.kind] + 0.25f); } return true; } return false;
}
void holdItem(ItemClass@ a, float ahead = -1.f, float up = 1.12f)
{
    string k = info(a).kind;
    if (heavyKind(k)) { hoistItem(a); return; }
    if (isRolled(k)) { rollStand(a); return; }
    float side, deep; vector3 at = holdSpot(a, side, deep); if (ahead >= 0.f) at = pos + fwd * ahead + vector3(0, up, 0);
    float t = clamp((now - pickAt) / 0.32f, 0.f, 1.f); if (ahead < 0.f && t < 1.f) at = pickFrom + (at - pickFrom) * (t * t * (3.f - 2.f * t));       // up from where it lay
    a.carryTo(at, heldTurn(a));
}
// ---- turning it, tipping it over, holding it further away
float hTurn = 0.f, hOut = 0.f, hOutTo = 0.f; int hTip = 0, hId = -1; bool tipWas = false, handsWas = false; const float HOLD_FAR = 0.95f;
bool canTurn(ItemClass@ a) { return !isRolled(a.getKind()) && !heavyKind(info(a).kind); }
quaternion heldTurn(ItemClass@ a, float base = -999.f)
{
    if (base < -998.f) base = isWheel(info(a).kind) ? -rot : -(rot + 1.5708f); quaternion q(radian(base + hTurn * 0.0174533f), vector3(0, 1, 0)); return hTip == 0 ? q : q * quaternion(radian(1.5708f * hTip), vector3(1, 0, 0));
}
/// Its half size as it is held: x across in front of you, z away from you
vector3 heldHalf(ItemClass@ a)
{
    vector3 h = a.getHalfSize(); if (hTip % 2 == 1) { float y = h.y; h.y = h.z; h.z = y; } float c = abs(cos(hTurn * 0.0174533f)), s = abs(sin(hTurn * 0.0174533f)); return vector3(h.x * c + h.z * s, h.y, h.x * s + h.z * c);
}
void turnHeld(ItemClass@ c)
{
    bool can = @c != null && @me == null && screen == SCR_NONE && canTurn(c); if (can != handsWas) { handsWas = can; console.cVarSet("rigit_hands", can ? "true" : "false"); }
    if (@c == null || c.getId() != hId) { hId = @c == null ? -1 : c.getId(); hTurn = hOut = hOutTo = 0.f; hTip = 0; } if (!can) return;
    float d = (inputs.isKeyDown(KC_Z) ? 1.f : 0.f) - (inputs.isKeyDown(KC_X) ? 1.f : 0.f); if (d != 0.f) hTurn += d * frameTime * (inputs.isKeyDown(KC_LSHIFT) ? 30.f : 110.f); if (hTurn > 180.f) hTurn -= 360.f; if (hTurn < -180.f) hTurn += 360.f;
    bool t = inputs.isKeyDown(KC_T); if (t && !tipWas) { hTip = (hTip + 1) % 4; play("pick", pos, 0.4f); } tipWas = t;
    float wh = ImGui::GetMouseWheel(); if (wh != 0.f) hOutTo = clamp(hOutTo + (wh > 0.f ? 0.12f : -0.12f), 0.f, HOLD_FAR); hOut += (hOutTo - hOut) * clamp(frameTime * 14.f, 0.f, 1.f);
}
float reachAhead(ItemClass@ a) { vector3 h = a.getHalfSize(); return 0.7f + (h.x < h.z ? h.x : h.z) + 0.35f * abs(h.x - h.z); }
/// The hoist follows you: up first, then across
void hoistItem(ItemClass@ a)
{
    if (theCrane.holds(a)) { theCrane.carry(a); return; }
    if (!hoistAbove(pos, true)) { say("The hoist stays in the garage"); putDown(); return; }
    if (flat(hoistWas, hoistAt) + abs(hoistWas.y - hoistAt.y) > 0.25f * frameTime) playLoop("ratchet", vector3(hoistAt.x, hoistFloor + hoistRoof, hoistAt.z), 0.25f); hoistWas = hoistAt;
    BeamClass@ t = workTruck(); vector3 h = a.getHalfSize(), want = pos + fwd * reachAhead(a); float floor_ = hoistFloor;
    bool over = @t != null && flat(t.getVehiclePosition(), want) < 3.6f; float clear = 0.35f;
    if (over) clear = nodeAt(t, "fr_A4Rd").y - floor_ + (info(a).kind.findFirst("cab") == 0 || info(a).kind.findFirst("bed") == 0 ? 0.35f : 0.75f);
    float onto = overStand(a); if (onto > 0.f) clear = onto - h.y;                          // up to where the stand holds it
    want.y = floor_ + clear + h.y; if (want.y + h.y > floor_ + hoistRoof - 0.3f) want.y = floor_ + hoistRoof - 0.3f - h.y;
    float up = clamp(want.y - hoistAt.y, -frameTime * 1.1f, frameTime * 1.1f); hoistAt.y += up;
    vector3 d(want.x - hoistAt.x, 0, want.z - hoistAt.z); float go = frameTime * (abs(want.y - hoistAt.y) > 0.25f ? 0.25f : 2.6f), len = d.length();
    hoistAt = hoistAt + (len > go ? d * (go / len) : d);
    float yawWant = @t != null && over ? truckYaw(t) : hoistYaw, dy = yawWant - hoistYaw; while (dy > 180.f) dy -= 360.f; while (dy < -180.f) dy += 360.f; hoistYaw += clamp(dy, -frameTime * 40.f, frameTime * 40.f);
    a.carryTo(hoistAt, yawQ(hoistYaw));
    if (@chainTop == null) { @chainTop = spawnProp("rigit_chain.mesh", hoistAt, 0); @chainLow = spawnProp("rigit_chain.mesh", hoistAt, 0); }
    if (@chainTop == null || @chainLow == null) return;
    // two lengths of chain, one hung from the roof, one standing on the load, overlapping in between
    float top = floor_ + hoistRoof, load = hoistAt.y + h.y + topOver(info(a).eng);
    chainTop.setPosition(vector3(hoistAt.x, top - 2.4f, hoistAt.z)); chainLow.setPosition(vector3(hoistAt.x, load, hoistAt.z));
    bool low = top - load < 2.4f; chainLow.setScale(vector3(1, low ? max(0.05f, (top - load) / 2.4f) : 1.f, 1)); chainTop.setVisible(!low); chainLow.setVisible(true);
}
void hideChain() { if (@chainTop != null) { chainTop.setVisible(false); chainLow.setVisible(false); } }
/// Away from the garage nothing heavy can be carried. It goes straight onto the truck, or somebody brings it to the garage
bool heavySpot(BeamClass@ t, ItemClass@ a, vector3 &out where, quaternion &out turn)
{
    if (@t == null || !hasFrame(t) || abs(t.getSpeed()) > 0.5f || flat(t.getVehiclePosition(), a.getPosition()) > 9.f) return false; Rig@ r = rigOf(t); vector3 h = a.getHalfSize(), b = r.bedSize(); string k = r.kind[S_BED]; if (closedBody(r.kind[S_CAB]) || b.x <= 0.f || k == "bed_tow" || k == "bed_fifth") return false;
    turn = truckTurn(t); float hx = h.x, hz = h.z; if (hz > b.z + 0.02f && h.x <= b.z) { hx = h.z; hz = h.x; turn = turn * quaternion(radian(1.5708f), vector3(0, 1, 0)); } if (hz > b.z + 0.02f || hx * 2.f > b.x) return false;
    for (float x = r.tail() - b.x + hx + 0.05f; x <= r.tail() - hx; x += 0.15f)
    {
        bool free = true; for (uint i = 0; i < things.length() && free; i++) { if (things[i].getId() == a.getId() || !onBed(t, things[i].getPosition())) continue; vector3 l = toTruck(t, things[i].getPosition()), o = things[i].getHalfSize(); float w = o.x > o.z ? o.x : o.z; if (abs(l.x - x) < hx + w && abs(l.z) < hz + w) free = false; }
        if (free) { where = fromTruck(t, vector3(x, b.y + h.y + 0.03f, 0)); return true; }
    }
    return false;
}
/// Free floor in the garage you own that is nearest to here, the next one when that is full
bool nearestFloor(vector3 from, vector3 half, vector3 &out at, float &out yaw, string &out where_)
{
    float best = 1e9f; bool found = false; int f = freeSpot(); if (f >= 0) { best = flat(from, gLift); at = garagePoint(FLOOR_SPOT[f].x, FLOOR_SPOT[f].z, 0.03f); yaw = gYaw; where_ = story ? shopName(shopAt) : "garage in the test yard"; found = true; }
    float need = (half.x > half.z ? half.x : half.z) + 0.1f; array<BeamClass@>@ v = game.getAllTrucks();
    for (uint i = 0; i < homes.length(); i++)
    {
        Place@ a = homes[i]; if (!a.mine || a.annex || HK_ROLLS[a.kind] == 0 || flat(from, a.at) >= best) continue; vector3 r = a.roll(0); bool spot_ = false; float wide = HK_ROLLW[a.kind] * 0.5f + 0.3f;
        for (float x = r.x - 1.2f - need; x > HK_X0[a.kind] + 0.9f + need && !spot_; x -= 0.6f) for (int k = 0; k < 7 && !spot_; k++)
        {
            float z = r.z + (k == 0 ? 0.f : (k % 2 == 1 ? 1.f : -1.f) * (k > 4 ? 1.8f : k > 2 ? 1.2f : 0.6f)); if (abs(z - r.z) + need > wide + 0.6f) continue; vector3 w = a.p(x, z, 0.03f); bool free = true;
            for (uint j = 0; j < things.length() && free; j++) { vector3 h = things[j].getHalfSize(); if (flat(things[j].getPosition(), w) < need + (h.x > h.z ? h.x : h.z)) free = false; }
            for (uint j = 0; j < v.length() && free; j++) if (hasFrame(v[j]) && flat(v[j].getVehiclePosition(), w) < 9.f) { vector3 l = toTruck(v[j], w); if (l.x > -1.2f - need && l.x < 5.2f + need && abs(l.z) < 1.1f + need) free = false; }
            if (free) { at = w; spot_ = true; }
        }
        if (spot_) { best = flat(from, a.at); yaw = a.yaw; where_ = a.name(); found = true; }
    }
    return found;
}
string heavyOffer(ItemClass@ a)
{
    if (theCrane.near_(a)) return "Hook up the "; BeamClass@ t = workTruck(); vector3 w; quaternion q; if (@t != null && inBed(t, a.getPosition())) return "Hoist up the "; return heavySpot(t, a, w, q) ? "Lift into the bed: " : "Have it brought to your nearest garage: ";
}
void moveHeavy(ItemClass@ a)
{
    BeamClass@ t = workTruck(); vector3 w; quaternion q; string n = itemTitle(info(a).kind); if (@t != null && inBed(t, a.getPosition())) { bad("Too heavy to carry. The hoist in your garage gets it out of the bed"); return; }
    if (heavySpot(t, a, w, q)) { a.carryTo(w, q); play(dropSound(info(a).kind), w, 0.8f); play("step_metal_1", w, 0.6f); good("The " + n + " is on the truck. Drive it to the garage, the hoist takes it from there"); saveSoon(); return; }
    vector3 at; float yaw; string where_; if (!nearestFloor(a.getPosition(), a.getHalfSize(), at, yaw, where_)) { bad("No room in any of your garages. Sell or move something first"); return; } a.carryTo(at + vector3(0, a.getHalfSize().y, 0), yawQ(yaw)); good("The " + n + " is on its way to your " + where_); saveSoon();
}
void pickUp(ItemClass@ a)
{
    if (heavyKind(info(a).kind))
    {
        if (!hoistAbove(a.getPosition(), true) && theCrane.near_(a)) { carryId = a.getId(); hoistAt = a.getPosition(); theCrane.hook(a); play("pick", pos); playFor("ratchet", 1.2f, hoistAt, 0.5f); return; }
        if (!hoistAbove(a.getPosition(), true)) { if (story) moveHeavy(a); else bad("Too heavy to carry. It takes the garage hoist"); return; }
        hoistAt = a.getPosition(); vector3 x = a.getRotation() * vector3(1, 0, 0); hoistYaw = atan2(-x.z, x.x) * 57.29578f; say("On the hoist");
    }
    if (isRolled(a.getKind())) { vector3 x = a.getRotation() * vector3(1, 0, 0); standYaw = atan2(-x.z, x.x) * 57.29578f; if (a.getKind() == "floor_jack") a.attach("rigit_jack_tow.mesh", vector3(0, 0, 0)); }
    carryId = a.getId(); play("pick", pos); play(dropSound(info(a).kind), a.getPosition(), 0.22f);
}
void putDown()
{
    ItemClass@ c = carried(); if (@c == null) { carryId = -1; return; }
    vector3 h = c.getHalfSize(); if (isRolled(c.getKind())) { carryId = -1; if (!isStand(c)) c.detachAll(); play("drop_metal", c.getPosition(), 0.3f); return; }
    if (theCrane.holds(c)) { theCrane.lower(c); return; }
    if (heavyKind(info(c).kind))
    {
        BeamClass@ t = workTruck();
        if (@t != null) { vector3 l = toTruck(t, c.getPosition()); float w = h.x < h.z ? h.z : h.x; if (abs(l.z) < 1.05f + h.z && l.x > -1.1f - h.x && l.x < rigOf(t).tail() + 0.3f + h.x) { bad("Swing it clear of the truck first"); return; } }
        carryId = -1; c.carryTo(vector3(hoistAt.x, hoistFloor + h.y + 0.02f, hoistAt.z), yawQ(hoistYaw)); hideChain(); play(dropSound(info(c).kind), c.getPosition()); return;
    }
    if (shelfAimed(c)) { putOnShelf(c); return; }
    play(dropSound(info(c).kind), pos, 0.6f);
    carryId = -1; float ahead; if (hTurn == 0.f && hTip == 0 && hOutTo == 0.f) ahead = 0.42f + (h.x > h.z ? h.x : h.z); else { h = heldHalf(c); ahead = 0.35f + (isWheel(info(c).kind) ? h.x : h.z) + hOutTo; vector3 q = pos + fwd * ahead; float s = game.getSurfaceHeight(vector3(q.x, pos.y + 1.1f, q.z)) - pos.y; if (s > 0.05f && s < 1.1f) h.y += s; } holdItem(c, ahead, h.y + 0.12f); game.personTouch(pos + fwd * (ahead < 0.7f ? ahead : 0.7f) + vector3(0, h.y + 0.12f, 0), 0.45f);
}
void destroyCarried() { if (carryId >= 0) dropItem(carryId); carryId = -1; hideChain(); }

// ---- the bed: two abreast (three on a flatbed), as many rows as it is long, two layers ----
array<vector3> bedSlots(BeamClass@ truck)
{
    array<vector3> o; Rig@ r = rigOf(truck); vector3 b = r.bedSize(); string k = r.kind[S_BED];
    if (b.x <= 0.f || k == "bed_tow" || k == "bed_fifth") return o;
    bool gate = panelOpen(truck, "tailgate");
    int rows = int((b.x - 0.1f) / 0.71f);
    for (int i = 0; i < rows; i++) for (int j = 0; j < (k == "bed_flat" ? 3 : 2); j++) o.insertLast(vector3(r.tail() - 0.45f - 0.71f * i, 0, k == "bed_flat" ? 0.62f * (j - 1) : 0.62f * j - 0.31f));
    if (gate) for (int j = 0; j < 2; j++) o.insertLast(vector3(r.tail() + 0.24f, 0, 0.62f * j - 0.31f));                        // an open tailgate is that much more floor
    return o;
}
/// On the truck: in the bed, or inside behind the seats
bool inBed(BeamClass@ truck, vector3 p) { return hasFrame(truck) && (onBed(truck, p) || inHold(rigOf(truck), toTruck(truck, p))); }
bool onBed(BeamClass@ truck, vector3 p)
{
    if (!hasFrame(truck)) return false;
    Rig@ r = rigOf(truck); vector3 b = r.bedSize(), l = toTruck(truck, p); if (b.x <= 0.f) return false;
    if (panelOpen(truck, "tailgate") && l.x > r.tail() && l.x < r.tail() + 0.5f && abs(l.z) < 0.85f && l.y > b.y - 0.1f && l.y < b.y + 1.5f) return true;
    return l.x > r.tail() - b.x - 0.05f && l.x < r.tail() + 0.08f && abs(l.z) < b.z + 0.05f && l.y > b.y - 0.1f && l.y < b.y + 1.5f;
}
bool freeSlot(BeamClass@ truck, float halfHeight, vector3 &out where)
{
    Rig@ r = rigOf(truck); if (closedBody(r.kind[S_CAB])) { ItemClass@ c = carried(); return holdPlace(truck, @c == null ? vector3(0.28f, halfHeight, 0.28f) : c.getHalfSize(), carryId, where); }
    array<vector3> S = bedSlots(truck); float floor_ = r.bedSize().y;
    for (int layer = 0; layer < 2; layer++) for (uint s = 0; s < S.length(); s++)
    {
        if (layer > 0 && S[s].x > r.tail()) continue;                                                                         // one layer on the tailgate
        vector3 w = fromTruck(truck, S[s] + vector3(0, floor_ + halfHeight + 0.02f + layer * 0.52f, 0)); bool taken = false;
        for (uint i = 0; i < things.length(); i++)
            if (things[i].getId() != carryId && things[i].getPosition().distance(w) < 0.42f) taken = true;
        if (!taken) { where = w; return true; }
    }
    return false;
}
int bedCount(BeamClass@ truck, string kind)
{
    int n = 0;
    for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == kind && inBed(truck, things[i].getPosition())) n++;
    return n;
}
int loadCount(BeamClass@ truck) { int n = 0; for (uint i = 0; i < things.length(); i++) if (things[i].getId() != carryId && onBed(truck, things[i].getPosition())) n++; return n; }
void loadIntoBed(BeamClass@ truck)
{
    ItemClass@ c = carried(); vector3 w;
    if (@c == null) return;
    if (!freeSlot(truck, c.getHalfSize().y, w)) { bad("The bed is full"); return; }
    if (c.getKind() == "floor_jack") c.detachAll(); c.carryTo(w, truckTurn(truck)); carryId = -1; play(dropSound(info(c).kind), w, 0.8f); play("step_metal_1", w, 0.6f); say("Loaded the " + itemTitle(info(c).kind));
}

void offerItems()
{
    ItemClass@ c = carried(); BeamClass@ t = workTruck();
    if (@c != null)
    {
        string k = info(c).kind;
        if (@t != null && hasFrame(t) && !onFloor(k) && abs(t.getSpeed()) < 0.5f)
        {
            Rig@ r = rigOf(t); int in_ = holdDoor(r, t); vector3 l = toTruck(t, pos), b = r.bedSize();
            if (in_ == 3) { if (!askPanel(t, isVan(r.kind[S_CAB]) ? "door_BR" : "hatch")) in_ = 1; else sideHint = "Then the " + itemTitle(k) + " can go in"; }
            bool load = k == "straps" && dotOnLoad(t);                                               // the dot on the load: strap it down. On the bare floor: put the straps there
            if ((in_ == 1 || in_ == 2) && !load && hitTruck(t, vector3(min(l.x - 0.6f, r.tail() - 1.0f), 0.35f, -0.95f), vector3(r.tail() + 0.1f, 1.95f, 0.95f)) >= 0.f) offer("inside", "Put the " + itemTitle(k) + (closedBody(r.kind[S_CAB]) ? " in the back" : " behind the seat"), in_ == 1 ? 0.8f : 1.1f);
            else if (in_ == 0 && b.x > 0.f && bedSlots(t).length() > 0)
            {
                float tail = r.tail() + (panelOpen(t, "tailgate") ? 0.42f : 0.f), front = r.tail() - b.x, dx = l.x < front ? front - l.x : (l.x > tail ? l.x - tail : 0.f), dz = abs(l.z) > 0.95f ? abs(l.z) - 0.95f : 0.f;
                if (sqrt(dx*dx + dz*dz) < 1.0f && !load && hitTruck(t, vector3(front, b.y - 0.1f, -1.0f), vector3(tail + 0.05f, b.y + 0.95f, 1.0f)) >= 0.f) offer("bed", "Put the " + itemTitle(k) + " in the bed", 1.2f);
            }
        }
        offerTies(t); offerProp(t); offerCreep(t);
        bool on = !isRolled(k) && !heavyKind(k) && shelfAimed(c); offer("drop", theCrane.holds(c) ? theCrane.word(c) : isRolled(k) ? "Leave the " + itemTitle(k) + " here" : on ? "Put the " + itemTitle(k) + " on there" : "Put down the " + itemTitle(k), on ? 0.9f : 5.f);
        if (sideHint == "" && canTurn(c) && now - pickAt < 7.f) sideHint = "Wheel: closer or farther    Z X: turn    T: tip over";
        return;
    }
    vector3 hand = pos + fwd * 0.7f + vector3(0, 0.5f, 0);
    ItemClass@ best = null; float bd = REACH;
    for (uint i = 0; i < things.length(); i++)
    {
        if (info(things[i]).how == "spare" || theCrane.busyWith(things[i])) continue; vector3 p = things[i].getPosition(); vector3 d = p - hand; d.y *= 0.5f; vector3 hs = things[i].getHalfSize(); float big = (hs.x < hs.z ? hs.x : hs.z) - 0.35f;
        float dist = d.length() - (big > 0.f ? big : 0.f);
        if (@t != null && inBed(t, p))
        {
            dist -= 0.3f;     // reach over the side
            Rig@ r = rigOf(t); vector3 l = toTruck(t, p); if (inHold(r, l)) { int at = holdDoor(r, t); if (!canReach(r, t, l)) continue; if (at == 1) dist = 0.3f + 0.25f * (r.tail() - l.x); }      // inside: lean in and pull it out
        }
        if (dist > REACH) continue; float hit = hitItem(things[i]); if (hit < 0.f) continue; dist = ord(hit);                 // only what the dot is on, and of those the nearest
        if (dist < bd) { bd = dist; @best = things[i]; }
    }
    if (@best != null && haulTied(best)) @best = null;                                                                       // strapped on a trailer: rigit_trailer_load.as
    if (@best != null && isTied(best)) { offer("unstrap", "Take the straps off the load", bd, 0.7f); @best = null; }
    offerTies(t);
    if (@best != null)
    {
        Item@ it = info(best); string extra = "";
        if (isWheel(it.kind) || it.kind == "pads" || kindOf(it.kind) >= 0) extra = " (" + pct(it.cond) + ")";
        if (isWheel(it.kind) || isTire(it.kind)) { string l = isWheel(it.kind) ? lower(airLook(it.fuel)) : ""; extra = " (" + pct(it.cond) + " tread" + (l == "" ? "" : ", " + l) + (holed(it.fuel) ? ", has a hole" : "") + ")"; }
        if (it.kind == "oil" || it.kind == "coolant" || it.kind == "atf") extra = " (" + qt(it.cond * JUG) + ")";
        if (it.kind == HAUL_WHEEL) extra = " (" + pct(it.cond) + " tread)";
        if (it.kind == "gascan") extra = " (" + gal(it.cond * 20.f) + ")";
        if (tool == T_WRENCH && isEngine(it.kind)) sideHint = "Put it on an engine stand to work on it";
        offer("pick:" + best.getId(), (isRolled(it.kind) ? "Take the " : heavyKind(it.kind) ? (story && !hoistAbove(best.getPosition()) ? heavyOffer(best) : "Hoist up the ") : "Pick up the ") + itemTitle(it.kind) + extra, bd);
    }
}

// ---- two gas cans at every station, put out when you come near and tidied away when you leave ----
array<int> canId;
void stationCans()
{
    uint n = GAS_STATIONS.length(); if (canId.length() != n * 2) { canId.resize(n * 2); for (uint i = 0; i < n * 2; i++) canId[i] = -1; }
    for (uint i = 0; i < n; i++)
    {
        float d = flat(GAS_STATIONS[i], pos); if (d > 200.f && d < 320.f) continue;
        for (int k = 0; k < 2; k++)
        {
            int id = canId[i * 2 + k]; vector3 spot = GAS_STATIONS[i] + yawV(GAS_YAW[i], k == 0 ? -6.f : 6.f, 2.f);
            if (d < 200.f && id == -1) { spot.y = game.getSurfaceHeight(vector3(spot.x, spot.y + 1.f, spot.z)); ItemClass@ c = spawnItem("gascan", spot, GAS_YAW[i]); if (@c != null) canId[i * 2 + k] = c.getId(); }
            else if (d > 320.f && id >= 0) { ItemClass@ c = itemById(id); if (@c != null && flat(c.getPosition(), spot) < 4.f) dropItem(id); canId[i * 2 + k] = -1; }
        }
    }
}
bool isStationCan(ItemClass@ a) { int k = canId.find(a.getId()); return k >= 0 && flat(a.getPosition(), GAS_STATIONS[k / 2]) < 14.f; }
