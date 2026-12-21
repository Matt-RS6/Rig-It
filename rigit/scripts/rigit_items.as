// Rig It: loose objects - parts, crates, cans - picking up, carrying, loading into the bed.

class Item { string kind; float cond = 1.f; color c1 = color(0.74f, 0.10f, 0.10f, 1); color c2 = color(0.81f, 0.81f, 0.80f, 1); float dirt = 0.f; }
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
/// at = the spot on the floor under its middle
ItemClass@ spawnItem(string kind, vector3 at, float yawDeg, float cond = 1.f)
{
    ItemClass@ a = game.spawnItem(kind, at, yawDeg);
    if (@a == null) { game.log("[RigIt] could not spawn " + kind); return null; }
    Item it; it.kind = kind; it.cond = cond; itemInfo.set("" + a.getId(), @it);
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

void holdItem(ItemClass@ a, float ahead = 0.72f, float up = 1.12f)
{
    float turn = info(a).kind == "wheel" ? -rot : -(rot + 1.5708f);
    a.carryTo(pos + fwd * ahead + vector3(0, up, 0), quaternion(radian(turn), vector3(0, 1, 0)));
}
void pickUp(ItemClass@ a) { carryId = a.getId(); }
void putDown()
{
    ItemClass@ c = carried(); carryId = -1;
    if (@c == null) return;
    vector3 h = c.getHalfSize(); holdItem(c, 0.62f + (h.x > h.z ? h.x : h.z), h.y + 0.12f);
}
void destroyCarried() { if (carryId >= 0) dropItem(carryId); carryId = -1; }

// ---- the bed: three rows of two, two layers ----
array<vector3> BED_SLOTS = { vector3(3.26f, 0, 0.14f), vector3(3.26f, 0, 0.76f), vector3(2.55f, 0, 0.14f), vector3(2.55f, 0, 0.76f), vector3(1.84f, 0, 0.14f), vector3(1.84f, 0, 0.76f) };
const float BED_FLOOR = 0.20f;    // above node 9
bool inBed(BeamClass@ truck, vector3 p)
{
    vector3 l = toTruck(truck, p);
    return l.x > 1.35f && l.x < 3.75f && l.z > -0.45f && l.z < 1.35f && l.y > 0.05f && l.y < 1.6f;
}
bool freeSlot(BeamClass@ truck, float halfHeight, vector3 &out where)
{
    for (int layer = 0; layer < 2; layer++) for (uint s = 0; s < BED_SLOTS.length(); s++)
    {
        vector3 w = fromTruck(truck, BED_SLOTS[s] + vector3(0, BED_FLOOR + halfHeight + 0.02f + layer * 0.52f, 0)); bool taken = false;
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
void loadIntoBed(BeamClass@ truck)
{
    ItemClass@ c = carried(); vector3 w;
    if (@c == null) return;
    if (!freeSlot(truck, c.getHalfSize().y, w)) { bad("The bed is full"); return; }
    c.carryTo(w, truckTurn(truck)); carryId = -1; say("Loaded the " + itemTitle(info(c).kind));
}

void offerItems()
{
    ItemClass@ c = carried(); BeamClass@ t = actorById(truckId);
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
    ItemClass@ best = null; float bd = REACH;
    for (uint i = 0; i < things.length(); i++)
    {
        vector3 p = things[i].getPosition(); vector3 d = p - hand; d.y *= 0.5f;
        float dist = d.length();
        if (@t != null && inBed(t, p)) dist -= 0.3f;     // reach over the side
        if (dist < bd) { bd = dist; @best = things[i]; }
    }
    if (@best != null)
    {
        Item@ it = info(best); string extra = "";
        if (it.kind == "wheel" || it.kind == "pads" || PT_KEY.find(it.kind) >= 0) extra = " (" + pct(it.cond) + ")";
        if (it.kind == "gascan") extra = " (" + f0(it.cond * 20.f) + " L)";
        offer("pick:" + best.getId(), "Pick up the " + itemTitle(it.kind) + extra, bd + 0.3f);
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
            if (d < 200.f && id == -1) { spot.y = game.getGroundHeight(vector3(spot.x, spot.y + 1.f, spot.z)); ItemClass@ c = spawnItem("gascan", spot, GAS_YAW[i]); if (@c != null) canId[i * 2 + k] = c.getId(); }
            else if (d > 320.f && id >= 0) { ItemClass@ c = itemById(id); if (@c != null && flat(c.getPosition(), spot) < 4.f) dropItem(id); canId[i * 2 + k] = -1; }
        }
    }
}
bool isStationCan(ItemClass@ a) { int k = canId.find(a.getId()); return k >= 0 && flat(a.getPosition(), GAS_STATIONS[k / 2]) < 14.f; }
