// Rig It: loose objects - parts, crates, cans - picking up, carrying, loading into the bed.

class Item { string kind; float cond = 1.f; color c1 = color(0.74f, 0.10f, 0.10f, 1); color c2 = color(0.81f, 0.81f, 0.80f, 1); float dirt = 0.f; }
dictionary itemInfo;          // instance id -> Item
int carryId = -1;
const float REACH = 1.7f;

string itemKind(BeamClass@ a)
{
    string f = a.getTruckFileName();
    if (f.findFirst("rigit_item_") >= 0) { int s = f.findFirst("rigit_item_") + 11; return f.substr(s, f.findLast(".") - s); }
    if (f.findFirst("rigit_crate") >= 0 || f.findFirst("rigit_drum") >= 0) { int s = f.findFirst("rigit_") + 6; return f.substr(s, f.findLast(".") - s); }
    if (f.findFirst("rigit_gascan") >= 0) return "gascan";
    return "";
}
Item@ info(BeamClass@ a)
{
    string k = "" + a.getInstanceId(); Item@ it;
    if (itemInfo.exists(k)) { itemInfo.get(k, @it); return it; }
    @it = Item(); it.kind = itemKind(a); itemInfo.set(k, @it); return it;
}
string itemTitle(string kind)
{
    if (kind == "wheel") return "wheel";
    if (kind == "pads") return "brake pads";
    if (kind == "gascan") return "gas can";
    if (kind == "crate") return "supply crate";
    if (kind == "crate_fragile") return "fragile crate";
    if (kind == "crate_heavy") return "machine parts";
    if (kind == "crate_blast") return "blasting supplies";
    if (kind == "drum") return "chemical drum";
    int p = PT_KEY.find(kind);
    return p >= 0 ? lower(PT_TITLE[p]) : kind;
}
string lower(string s)
{
    string o = "";
    for (uint i = 0; i < s.length(); i++) { uint8 c = s[i]; if (c >= 65 && c <= 90) c += 32; string ch = " "; ch[0] = c; o += ch; }
    return o;
}
string itemFile(string kind)
{
    if (kind == "gascan") return "rigit_gascan.load";
    if (kind.findFirst("crate") == 0 || kind == "drum") return "rigit_" + kind + ".load";
    return "rigit_item_" + kind + ".load";
}
BeamClass@ spawnItem(string kind, vector3 at, float yawDeg, float cond = 1.f)
{
    BeamClass@ a = game.spawnTruck(itemFile(kind), at, vector3(0, yawDeg, 0));
    if (@a == null) { game.log("[RigIt] could not spawn " + kind); return null; }
    Item it; it.kind = kind; it.cond = cond; itemInfo.set("" + a.getInstanceId(), @it);
    actors.insertLast(a);
    return a;
}
void paintItem(BeamClass@ a, color c1, color c2, float dirt)
{
    Item@ it = info(a); it.c1 = c1; it.c2 = c2; it.dirt = dirt;
    a.setPaint(c1, c2, dirt);
}
BeamClass@ carried() { return actorById(carryId); }
string carriedKind() { BeamClass@ c = carried(); return @c == null ? "" : info(c).kind; }
bool isCargo(string k) { return k.findFirst("crate") == 0 || k == "drum"; }

void holdItem(BeamClass@ a, float ahead = 0.72f, float up = 1.12f)
{
    float turn = info(a).kind == "wheel" ? -rot : -(rot + 1.5708f);
    a.carryTo(pos + fwd * ahead + vector3(0, up, 0), quaternion(radian(turn), vector3(0, 1, 0)));
}
void pickUp(BeamClass@ a) { carryId = a.getInstanceId(); }
void putDown()
{
    BeamClass@ c = carried(); carryId = -1;
    if (@c == null) return;
    bool tall = info(c).kind == "drum" || info(c).kind == "wheel";
    holdItem(c, 0.95f, tall ? 0.50f : 0.38f);
}
void destroyCarried() { if (carryId >= 0) { itemInfo.delete("" + carryId); removeActor(carryId); } carryId = -1; }

// ---- the bed: three rows of two, two layers ----
array<vector3> BED_SLOTS = { vector3(3.18f, 0, 0.16f), vector3(3.18f, 0, 0.76f), vector3(2.52f, 0, 0.16f), vector3(2.52f, 0, 0.76f), vector3(1.86f, 0, 0.16f), vector3(1.86f, 0, 0.76f) };
const float BED_FLOOR = 0.20f;    // above node 9
bool inBed(BeamClass@ truck, vector3 p)
{
    vector3 l = toTruck(truck, p);
    return l.x > 1.35f && l.x < 3.75f && l.z > -0.45f && l.z < 1.35f && l.y > 0.05f && l.y < 1.6f;
}
bool freeSlot(BeamClass@ truck, vector3 &out where)
{
    for (int layer = 0; layer < 2; layer++) for (uint s = 0; s < BED_SLOTS.length(); s++)
    {
        vector3 w = fromTruck(truck, BED_SLOTS[s] + vector3(0, BED_FLOOR + 0.30f + layer * 0.55f, 0)); bool taken = false;
        for (uint i = 0; i < actors.length(); i++)
            if (actors[i].getInstanceId() != carryId && itemKind(actors[i]) != "" && actors[i].getVehiclePosition().distance(w) < 0.42f) taken = true;
        if (!taken) { where = w; return true; }
    }
    return false;
}
int bedCount(BeamClass@ truck, string kind)
{
    int n = 0;
    for (uint i = 0; i < actors.length(); i++) if (itemKind(actors[i]) == kind && inBed(truck, actors[i].getVehiclePosition())) n++;
    return n;
}
void loadIntoBed(BeamClass@ truck)
{
    BeamClass@ c = carried(); vector3 w;
    if (@c == null) return;
    if (!freeSlot(truck, w)) { bad("The bed is full"); return; }
    c.carryTo(w, truckTurn(truck)); carryId = -1; say("Loaded the " + itemTitle(info(c).kind));
}

void offerItems()
{
    BeamClass@ c = carried(); BeamClass@ t = actorById(truckId);
    if (@c != null)
    {
        string k = info(c).kind;
        if (@t != null)
        {
            vector3 l = toTruck(t, pos);
            float dx = l.x < 1.4f ? 1.4f - l.x : (l.x > 3.7f ? l.x - 3.7f : 0.f), dz = l.z < -0.5f ? -0.5f - l.z : (l.z > 1.4f ? l.z - 1.4f : 0.f);
            if (sqrt(dx*dx + dz*dz) < 1.0f && l.x > 1.2f) offer("bed", "Put the " + itemTitle(k) + " in the bed", 1.2f);
        }
        offer("drop", "Put down the " + itemTitle(k), 5.f);
        return;
    }
    vector3 hand = pos + fwd * 0.7f + vector3(0, 0.5f, 0);
    BeamClass@ best = null; float bd = REACH;
    for (uint i = 0; i < actors.length(); i++)
    {
        if (itemKind(actors[i]) == "") continue;
        vector3 p = actors[i].getVehiclePosition(); vector3 d = p - hand; d.y *= 0.5f;
        float dist = d.length();
        if (@t != null && inBed(t, p)) dist -= 0.5f;     // reach over the side
        if (dist < bd) { bd = dist; @best = actors[i]; }
    }
    if (@best != null)
    {
        Item@ it = info(best); string extra = "";
        if (it.kind == "wheel" || it.kind == "pads" || PT_KEY.find(it.kind) >= 0) extra = " (" + pct(it.cond) + ")";
        if (it.kind == "gascan") extra = " (" + f0(it.cond * 20.f) + " L)";
        offer("pick:" + best.getInstanceId(), "Pick up the " + itemTitle(it.kind) + extra, bd + 0.3f);
    }
}
