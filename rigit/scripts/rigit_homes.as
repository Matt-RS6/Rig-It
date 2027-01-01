// Rig It: places the player can buy: cottages, houses, garages, warehouses. Included by rigit_game.as.
// The shells stand in the world (rigit_lots.as says where, tools/build_homes.py builds them, rigit_home_kinds.as knows their inside).
// What is inside only exists once it's yours, and is only drawn when you are there or near enough to look in.

#include "rigit_lots_more.as"      // warehouses that came later (generated)
class Place
{
    int room = -1;                  // its rooms: engine, gameplay/Interiors; what stands in them: rigit_furn.as
    int kind = 0; vector3 at; float yaw = 0.f; string town, id; int price = 0; bool mine = false, light = true, open = false, built = false, near_ = false, inOn = false, inPut = false, annex = false, pub = false, guest = false, went = false; string by; vector3 wasAt; float wasYaw = 0.f;
    float swing = 0.f; array<float> up = {0.f, 0.f}, upTo = {0.f, 0.f}; array<Ogre::SceneNode@> pan, leaf; array<string> store;
    vector3 p(float x, float z, float h = 0.f) { float a = yaw * 0.0174533f; return vector3(at.x + x * cos(a) + z * sin(a), at.y + h, at.z - x * sin(a) + z * cos(a)); }
    vector3 p(vector3 q, float h = 0.f) { return p(q.x, q.z, h); }
    vector3 local(vector3 w) { float a = yaw * 0.0174533f, dx = w.x - at.x, dz = w.z - at.z; return vector3(dx * cos(a) - dz * sin(a), w.y - at.y, dx * sin(a) + dz * cos(a)); }
    bool has(vector3 w, float m = 0.f) { if (built == false) return false; vector3 l = local(w); return l.x > HK_X0[kind] - m && l.x < HK_X1[kind] + m && l.z > HK_Z0[kind] - m && l.z < HK_Z1[kind] + m && l.y > -1.f && l.y < HK_ROLLH[kind] + 3.f; }
    /// next to the front door: metres along it from the hinge, metres out of it
    vector3 dp(float along, float o, float h = 0.f) { vector3 d = HK_DOOR[kind]; return HK_TURN[kind] == 90 ? p(d.x + along, d.z - o, h) : p(d.x + o, d.z + along, h); }
    bool open_() { return mine || pub || guest; }
    string name() { return annex ? "warehouse behind the garage" : pub ? HK_NAME[kind] : lower(HK_NAME[kind]) + " in " + town; }
    vector3 roll(int i) { return i == 0 ? HK_ROLL1[kind] : HK_ROLL2[kind]; }
}
array<Place@> homes; Place@ homeIn = null, homeNear = null, clerkAt = null; float homesTick = 0.f, glowK = -1.f, glowAge2 = 0.f;
bool some(vector3 v) { return v.x != 0.f || v.z != 0.f; }

/// Where the places are: from the generated list, or a row of them on the test level
void listHomes()
{
    homes.resize(0); @homeIn = null; @homeNear = null; @clerkAt = null; lampN.resize(0); @lampAt2 = null; glowK = -1.f;
    if (story) for (uint i = 0; i < LOT_KIND.length(); i++) addHome(LOT_KIND[i], LOT_AT[i], LOT_YAW[i], LOT_TOWN[i], int(HK_PRICE[LOT_KIND[i]] * LOT_COST[i] / 50.f + 0.5f) * 50, "rigit_lot_" + i);
    if (story) for (uint i = 0; i < STORE_AT.length(); i++) addHome(HK_WAREHOUSE, STORE_AT[i], STORE_YAW[i], STORE_TOWN[i], int(HK_PRICE[HK_WAREHOUSE] * STORE_COST[i] / 50.f + 0.5f) * 50, "");      // rigit_lots_more.as
    if (story) listMarts();
    else if (gLift.x != 0.f) { addHome(HK_COTTAGE, vector3(430, 0.05f, 462), 0, "the test yard", 850, ""); addHome(HK_GARAGE, vector3(430, 0.05f, 485), 0, "the test yard", 280, ""); addHome(HK_HOUSE, vector3(430, 0.05f, 430), 0, "the test yard", 1950, ""); addHome(HK_WAREHOUSE, vector3(430, 0.05f, 395), 0, "the test yard", 4800, ""); addHome(HK_SUPPLY, vector3(430, 0.05f, 360), 0, "the test yard", 0, ""); addHome(HK_OUTFIT, vector3(430, 0.05f, 340), 0, "the test yard", 0, ""); addHome(HK_FLATS, vector3(430, 0.05f, 315), 0, "the test yard", 460, ""); addHome(HK_BARN, vector3(430, 0.05f, 290), 0, "the test yard", 0, ""); addHome(HK_DINER, vector3(430, 0.05f, 265), 0, "the test yard", 0, ""); addHome(HK_SHERIFF, vector3(430, 0.05f, 243), 0, "the test yard", 0, ""); addHome(HK_MART, vector3(560, 0.14f, 506), 90, "the test yard", 0, ""); }
    if (gLift.x != 0.f) { Place a; a.kind = HK_ANNEX; a.at = gLift - vector3(0, 0.02f, 0); a.yaw = gYaw; a.town = "Redfield"; a.price = HK_PRICE[HK_ANNEX]; a.annex = true; a.id = "annex"; homes.insertLast(a); }
}
void addHome(int kind, vector3 at, float yaw, string town, int price, string shell)
{
    Place a; a.kind = kind; a.at = at; a.yaw = yaw; a.town = town; a.price = price; a.pub = HK_PUBLIC[kind] == 1; string k = town + "/" + HK_ID[kind]; int n = 0; for (uint i = 0; i < homes.length(); i++) if (homes[i].id.findFirst(k + "/") == 0) n++; a.id = k + "/" + n;
    if (shell == "") game.placeObject("rigit_home_" + HK_ID[kind], a.id, at, yaw);
    if (HK_ROOMS[kind] != "") a.room = game.addHomeRoom(HK_ROOMS[kind], at + vector3(0, 0.02f, 0), yaw - 90.f);
    homes.insertLast(a);
}
/// The first time you come near: doors, blinds and, if it's yours, everything inside
void buildHome(Place@ a)
{
    if (a.built) return; a.built = true; string k = HK_ID[a.kind];
    if (a.annex) game.placeObject("rigit_home_annex", a.id, a.at, a.yaw);
    if (!a.pub) game.placeObject("rigit_home_" + k + "_shut", a.id + "_shut", a.at, a.yaw);
    int n = HK_PANELS[a.kind]; float turn = HK_SIDE[a.kind] == 1 ? -90.f : 0.f;
    for (int d = 0; d < HK_ROLLS[a.kind]; d++)
    {
        game.placeObject("rigit_roll_" + k, a.id + "_roll" + d, a.p(a.roll(d)), a.yaw + turn);
        for (int i = 0; i < n; i++) a.pan.insertLast(spawnProp("rigit_panel_" + k + (i == n - 2 ? "_w" : "") + ".mesh", a.p(a.roll(d), float(i) * HK_ROLLH[a.kind] / n), a.yaw + turn));
    }
    if (some(HK_DOOR[a.kind]))
    {
        vector3 h = a.p(HK_DOOR[a.kind]); array<string> c = {"blue", "green", "red"}; a.leaf.insertLast(spawnProp("rigit_door_" + c[(a.id.length() + a.price / 50) % 3] + ".mesh", h, a.yaw + HK_TURN[a.kind]));
        game.placeObject("rigit_door_shut", a.id + "_door", h, a.yaw + HK_TURN[a.kind]); game.placeObject("rigit_door_open", a.id + "_doorO", h, a.yaw + HK_TURN[a.kind]); game.setObjectState(a.id + "_doorO", false, false);
    }
    showHome(a);
}
void furnish(Place@ a) { if (a.inPut) return; a.inPut = true; game.placeObject("rigit_home_" + HK_ID[a.kind] + "_in", a.id + "_in", a.at, a.yaw); a.inOn = true; }
/// Brings what you see in line with what is so
void showHome(Place@ a)
{
    if (!a.built) return; bool shut = !a.mine && !a.guest && (!a.annex || a.near_);
    if (a.annex) { game.setObjectState(a.id, a.mine, a.mine); shut = !a.mine; }
    if (!a.pub) game.setObjectState(a.id + "_shut", shut && a.near_, shut);
    for (int d = 0; d < HK_ROLLS[a.kind]; d++) { bool there = !a.annex || a.mine; game.setObjectState(a.id + "_roll" + d, false, there && a.up[d] < 0.85f); rollPanels(a, d, there && a.near_); }
    if (a.leaf.length() > 0) { game.setObjectState(a.id + "_door", false, a.swing < 0.5f); game.setObjectState(a.id + "_doorO", false, a.swing >= 0.5f); Ogre::SceneNode@ l = a.leaf[0]; l.setVisible(a.near_); l.setOrientation(yawQ(a.yaw + HK_TURN[a.kind] - 92.f * smooth(a.swing))); }
}
float smooth(float t) { return t * t * (3.f - 2.f * t); }
/// Where a point of the door is after s metres of rail: up the opening, then back under the ceiling
void rail(float s, float h, float &out back, float &out y) { float r = 0.22f; if (s < h) { back = 0; y = s; } else if (s < h + r * 1.57f) { float a = (s - h) / r; back = r * (1.f - cos(a)); y = h + r * sin(a) * 0.4f; } else { back = r + s - h - r * 1.57f; y = h + r * 0.4f; } }
void rollPanels(Place@ a, int d, bool seen)
{
    int n = HK_PANELS[a.kind]; float h = HK_ROLLH[a.kind], ph = h / n, k = smooth(a.up[d]) * (h - 0.12f); bool side = HK_SIDE[a.kind] == 1; float turn = side ? -90.f : 0.f; vector3 r = a.roll(d);
    for (int i = 0; i < n; i++)
    {
        Ogre::SceneNode@ e = a.pan[d * n + i]; if (@e == null) continue; e.setVisible(seen); if (!seen) continue; float b0, y0, b1, y1; rail(i * ph + k, h, b0, y0); rail((i + 1) * ph + k, h, b1, y1);
        e.setPosition(side ? a.p(r.x, r.z - b0, y0) : a.p(r.x - b0, r.z, y0)); e.setOrientation(yawQ(a.yaw + turn) * quaternion(radian(atan2(b1 - b0, max(y1 - y0, 0.f))), vector3(0, 0, 1)));
    }
}

void homesFrame(float dt)
{
    if (homes.length() == 0) return; homesTick -= dt; vector3 eye = game.getCameraPosition();
    if (homesTick <= 0.f)
    {
        homesTick = 0.35f; @homeIn = null; @homeNear = null; float best = 60.f;
        for (uint i = 0; i < homes.length(); i++)
        {
            Place@ a = homes[i]; float d = flat(a.at, eye); bool n = d < (a.near_ ? 330.f : 300.f);
            if (n && !a.built) { a.near_ = true; buildHome(a); } else if (n != a.near_) { a.near_ = n; showHome(a); }
            if (!a.built) continue; if (a.open_() && !a.inPut) furnish(a);
            bool in_ = a.has(pos) || a.has(eye); if (in_) @homeIn = a; float e = in_ ? 0.f : d; if (e < best && a.open_()) { best = e; @homeNear = a; }
            // the rooms: when you are in them, or close enough for a look through a window or an open door
            if (a.inPut) { bool see = in_ || (d < 75.f && looksAt(a, eye)); if (see != a.inOn) { a.inOn = see; game.setObjectState(a.id + "_in", see, true); } }
        }
    }
    if (homesTick == 0.35f)          // someone behind the counter
    {
        Place@ c = @homeNear != null && homeNear.pub && flat(homeNear.at, eye) < 45.f ? homeNear : null;
        roomClerk(@c != null); if (@c != @clerkAt) { @clerkAt = c; if (@c != null) { vector3 t = HK_TILL[c.kind], f = c.p(1, 0) - c.p(0, 0); clerkPos = c.p(t.x - 0.78f, t.z, 0.02f); game.setClerk(true, clerkPos, atan2(f.z, f.x), clerkLook(c.kind)); } else if (clerkRoom < 0) game.setClerk(false, vector3(0, 0, 0), 0.f); }
    }
    for (uint i = 0; i < homes.length(); i++)
    {
        Place@ a = homes[i]; if (!a.near_ || !a.built) continue; bool moved_ = false;
        for (int d = 0; d < HK_ROLLS[a.kind]; d++) if (a.up[d] != a.upTo[d])
        {
            if (a.upTo[d] < a.up[d] && rollBlocked(a, d)) { a.upTo[d] = 1.f; play("drop_metal", a.p(a.roll(d), 1.f), 0.3f); say("Something is in the way of the door", 2.5f); }
            float s = dt / (1.6f + HK_ROLLH[a.kind] * 0.35f); a.up[d] = a.up[d] < a.upTo[d] ? min(a.up[d] + s, 1.f) : max(a.up[d] - s, 0.f); playLoop("garage_door", a.p(a.roll(d), HK_ROLLH[a.kind])); moved_ = true;
        }
        float w = a.open ? 1.f : 0.f; if (a.swing != w) { a.swing = a.swing < w ? min(a.swing + dt * 2.6f, 1.f) : max(a.swing - dt * 2.6f, 0.f); moved_ = true; if (a.swing == 0.f) play("door_shut", a.dp(0.5f, 0, 1.f), 0.5f); }
        if (moved_) showHome(a);
        if (a.mine) opener(a);
    }
    roomLamps(); glowAge2 += dt; if (glowAge2 > 2.5f) { glowAge2 = 0.f; glowK = -1.f; }
    float k = @homeNear == null || homeNear.light ? 1.f : 0.f; if (k != glowK) { glowK = k; for (uint i = 0; i < HOME_MAT.length(); i++) game.glowMaterial("rigit_hi_" + HOME_MAT[i], 0.10f + 0.74f * k); game.glowMaterial("rigit_hi_lamp", 0.10f + 0.90f * k); }
}
/// Three lamps go along to whichever of your places, or store, you are near
array<int> lampN; Place@ lampAt2 = null; float lampW = -1.f;
void roomLamps()
{
    if (lampN.length() == 0) { for (int i = 0; i < 3; i++) lampN.insertLast(game.addLamp(vector3(0, -900, 0), color(0.5f, 0.48f, 0.43f, 1), 11.f)); @lampAt2 = null; lampW = -1.f; for (int i = 0; i < 3; i++) game.setLamp(lampN[i], false); }
    bool on = @homeNear != null && homeNear.light; Place@ a = on ? homeNear : null;
    if (@a != @lampAt2)
    {
        @lampAt2 = a; for (int i = 0; i < 3; i++) { bool l = false; if (on) { vector3 q = HK_LAMP[a.kind * 3 + i]; l = q.y > 0.f; if (l) game.aimLamp(lampN[i], a.p(q.x, q.z, q.y), vector3(0, 0, 0)); } game.setLamp(lampN[i], l); }
    }
    float w = 0.40f + 0.26f * darkness(); if (abs(w - lampW) > 0.03f) { lampW = w; for (int i = 0; i < 3; i++) game.tintLamp(lampN[i], color(w, w * 0.94f, w * 0.82f, 1)); }
}
float min(float a, float b) { return a < b ? a : b; }
float max(float a, float b) { return a > b ? a : b; }
/// A wall with doors or windows you can see through (0 front, 1 back, 2 and 3 the sides): are you on its outer side, and is it in the picture?
bool wallSeen(Place@ a, vector3 eye, int w)
{
    float x0 = HK_X0[a.kind], x1 = HK_X1[a.kind], z0 = HK_Z0[a.kind], z1 = HK_Z1[a.kind]; vector3 l = a.local(eye); if (w == 0 ? l.x < x1 : w == 1 ? l.x > x0 : w == 2 ? l.z > z0 : l.z < z1) return false; vector3 look = game.getCameraDirection();
    for (int i = 0; i < 5; i++) { float t = i * 0.25f; vector3 d = (w < 2 ? a.p(w == 0 ? x1 : x0, z0 + (z1 - z0) * t, 1.4f) : a.p(x0 + (x1 - x0) * t, w == 2 ? z0 : z1, 1.4f)) - eye; float n = d.length(); if (n < 4.f || d.dotProduct(look) > n * 0.3f) return true; } return false;
}
/// The rooms are drawn only when a door or window that you can see through is in the picture
bool looksAt(Place@ a, vector3 eye)
{
    if (a.kind == HK_GARAGE || a.kind == HK_WAREHOUSE || a.kind == HK_ANNEX) return (a.up[0] > 0.01f || a.up[1] > 0.01f) && wallSeen(a, eye, a.kind == HK_ANNEX ? 3 : 0);
    if (a.kind == HK_SUPPLY || a.kind == HK_OUTFIT) return wallSeen(a, eye, 0); for (int w = 0; w < 4; w++) if (wallSeen(a, eye, w)) return true; return false;
}
/// Is there a person, a truck or a part in the line of the door?
bool rollBlocked(Place@ a, int d)
{
    vector3 r = a.roll(d); float w = HK_ROLLW[a.kind] * 0.5f; bool side = HK_SIDE[a.kind] == 1;
    if (@me == null && inLine(a, r, w, 0.45f, side, pos)) return true;
    for (uint i = 0; i < things.length(); i++) if (flat(things[i].getPosition(), a.at) < 40.f && inLine(a, r, w, 0.25f + things[i].getHalfSize().x * 0.5f, side, things[i].getPosition())) return true;
    for (uint i = 0; i < actors.length(); i++) if (flat(actors[i].getPosition(), a.at) < 40.f) { int n = actors[i].getNodeCount(); for (int j = 0; j < n; j += 3) if (inLine(a, r, w, 0.35f, side, actors[i].getNodePosition(j))) return true; }
    return false;
}
bool inLine(Place@ a, vector3 r, float w, float m, bool side, vector3 q) { vector3 l = a.local(q); return side ? abs(l.z - r.z) < m && abs(l.x - r.x) < w + 0.1f : abs(l.x - r.x) < m && abs(l.z - r.z) < w + 0.1f; }
/// The opener clipped to the sun visor: drive up to your own door and it opens
void opener(Place@ a)
{
    if (@me == null || abs(me.getSpeed()) > 9.f) return; vector3 l = a.local(me.getVehiclePosition());
    for (int d = 0; d < HK_ROLLS[a.kind]; d++)
    {
        vector3 r = a.roll(d); bool side = HK_SIDE[a.kind] == 1; float ahead = side ? l.z - r.z : l.x - r.x, off = side ? l.x - r.x : l.z - r.z;
        if (a.upTo[d] == 0.f && abs(off) < 2.6f && ahead > -9.f && ahead < 16.f) { vector3 v = me.getOrientation() * vector3(0, 0, -1), o = side ? a.p(r.x, r.z + 1.f) - a.p(r) : a.p(r.x + 1.f, r.z) - a.p(r); if (abs(v.dotProduct(o)) > 0.75f) { a.upTo[d] = 1.f; play("switch", pos, 0.4f); coopDoor("g", a.id + ":" + d, true); } }
    }
}

/// The dot on the garage door: on its panels while it's down, on its frame or the edge that hangs from the opening while it's up
bool rollEyed(Place@ a, int d)
{
    vector3 r = a.roll(d); bool side = HK_SIDE[a.kind] == 1; float w = HK_ROLLW[a.kind] * 0.5f, h = HK_ROLLH[a.kind]; vector3 e = game.getCameraPosition(), l = a.local(e), dir = a.local(e + game.getCameraDirection()) - l; vector3 x = side ? vector3(w, 0, 0.12f) : vector3(0.12f, 0, w), c(r.x, 0, r.z); l.y = e.y - a.at.y; dir.y = game.getCameraDirection().y;
    if (a.upTo[d] < 0.5f) return slab(l, dir, c - x, c + x + vector3(0, h, 0)) >= 0.f; vector3 k = side ? vector3(w, 0, 0) : vector3(0, 0, w), j(0.22f, 0, 0.22f);
    return slab(l, dir, c - k - j, c - k + j + vector3(0, h, 0)) >= 0.f || slab(l, dir, c + k - j, c + k + j + vector3(0, h, 0)) >= 0.f || slab(l, dir, c - x + vector3(0, h - 0.45f, 0), c + x + vector3(0, h + 0.3f, 0)) >= 0.f;
}
void offerHomes()
{
    for (uint i = 0; i < homes.length(); i++)
    {
        Place@ a = homes[i]; if (!a.built || !a.near_ || flat(a.at, pos) > 45.f) continue; bool empty = carryId < 0;
        if (!a.open_())
        {
            vector3 s = a.p(HK_SIGN[a.kind]); if (empty && flat(pos, s) < (HK_TURN[a.kind] == 90 ? 1.4f : 2.2f) && (HK_TURN[a.kind] == 90 ? on(a.p(HK_SIGN[a.kind].x, HK_SIGN[a.kind].z + 0.48f, 1.6f), 0.45f) : on(s + vector3(0, 1.1f, 0), 0.75f))) { offer("home:" + i + ":buy", "Buy the " + a.name() + ", " + cash(a.price), 0.4f, 1.2f); sideHint = money < a.price ? "You have " + cash(money) : aboutHome(a.kind); }
            else if (some(HK_DOOR[a.kind]) && flat(pos, a.dp(0.5f, 0.f)) < 1.5f) sideHint = HK_TURN[a.kind] == 90 ? "Locked. For sale, says the note beside the door" : "Locked. The sign at the driveway knows the price";
            continue;
        }
        vector3 l = a.local(pos);
        if (some(HK_DOOR[a.kind])) { vector3 m = a.open ? a.dp(0.1f, -0.45f) : a.dp(0.5f, 0.f); if (flat(pos, m) < 1.7f && (on(m + vector3(0, 0.6f, 0), 0.48f) || on(m + vector3(0, 1.25f, 0), 0.48f) || on(m + vector3(0, 1.75f, 0), 0.40f))) offer("home:" + i + ":door", a.open ? "Close the door" : "Open the door", 0.35f); }
        for (int d = 0; d < HK_ROLLS[a.kind]; d++)
        {
            vector3 r = a.roll(d); bool side = HK_SIDE[a.kind] == 1; float off = side ? l.x - r.x : l.z - r.z, w = HK_ROLLW[a.kind] * 0.5f; vector3 c = side ? a.p(r.x + clamp(off, -w, w), r.z) : a.p(r.x, r.z + clamp(off, -w, w)); float t = flat(pos, c);
            if (t < 1.9f && t > 0.05f && rollEyed(a, d)) offer("home:" + i + ":roll" + d, a.upTo[d] > 0.5f ? "Close the garage door" : "Open the garage door", 0.55f);
        }
        if (!a.has(pos) || (a.guest && !a.mine)) continue;
        vector3 q = a.p(HK_LIGHT[a.kind]); if (some(HK_LIGHT[a.kind]) && empty && flat(pos, q) < 1.4f && on(HK_TURN[a.kind] == 90 ? a.p(HK_LIGHT[a.kind].x, HK_LIGHT[a.kind].z - 0.47f, 1.235f) : a.p(HK_LIGHT[a.kind].x + 0.32f, HK_LIGHT[a.kind].z, 1.235f), 0.22f)) offer("home:" + i + ":light", a.light ? "Lights off" : "Lights on", 0.30f);
        if (some(HK_WARD[a.kind]) && empty && flat(pos, a.p(HK_WARD[a.kind])) < 1.5f && (on(a.p(HK_WARDLOOK[a.kind], 0.7f), 0.65f) || on(a.p(HK_WARDLOOK[a.kind], 1.4f), 0.65f))) offer("home:" + i + ":ward", a.pub ? "Try something on" : "Open the wardrobe", 0.2f);
        if (some(HK_BED[a.kind]) && empty && flat(pos, a.p(HK_BED[a.kind])) < 1.7f && on(a.p(HK_BEDHEAD[a.kind].x + 0.8f, HK_BEDHEAD[a.kind].z, 0.45f), 0.85f)) offer("home:" + i + ":sleep", "Sleep until morning", 0.3f);
        q = a.p(HK_STORE[a.kind]); if (some(HK_STORE[a.kind]) && flat(pos, q) < 1.5f && (on(a.p(HK_STORELOOK[a.kind], 0.6f), 0.60f) || on(a.p(HK_STORELOOK[a.kind], 1.4f), 0.60f))) { if (empty) offer("home:" + i + ":store", "Open the storage cabinet", 0.2f); else if (storable(info(carried()))) offer("home:" + i + ":storein", "Put the " + itemTitle(carriedKind()) + " in the cabinet", 0.02f); }
        if (some(HK_PC[a.kind]) && flat(pos, a.p(HK_PC[a.kind].x, HK_PC[a.kind].z + 1.1f)) < 1.3f && on(a.p(HK_PC[a.kind], 1.05f), 0.62f)) { ItemClass@ c = carried(); if (@c == null) offer("shop", "Use the parts computer", 0.1f); else { float v = sellValue(info(c)); if (v >= 0.5f) offer("sell", "Sell the " + itemTitle(info(c).kind) + " for " + cash(v), 0.05f, 1.2f); } }
        if (some(HK_BRUSH[a.kind]) && empty && flat(pos, a.p(HK_BRUSH[a.kind])) < 1.5f && barFind("brush") < 0 && barFree() >= 0 && on(a.p(HK_BRUSH[a.kind], 0.2f), 0.40f)) offer("brush", "Take the scrub brush", 0.2f);
        // stores
        if (a.pub) offerShops(a, i);
        if (a.kind == HK_SUPPLY)
        {
            if (flat(pos, a.p(HK_COUNTER[a.kind])) < 1.9f && clerkEyed()) { ItemClass@ c = carried(); if (@c == null) offer("home:" + i + ":buyat", "See what they have", 0.2f); else { float v = sellValue(info(c)); if (v >= 0.5f) offer("home:" + i + ":sellat", "Sell the " + itemTitle(info(c).kind) + " for " + cash(v), 0.05f, 1.0f); } }
            if (empty && flat(pos, a.p(HK_PAINT[a.kind])) < 1.7f && on(a.p(HK_PAINT[a.kind].x, HK_PAINT[a.kind].z + 1.f, 1.1f), 0.95f)) offer("home:" + i + ":paint", "Pick a spray paint", 0.25f);
        }
    }
}
string aboutHome(int kind) { return kind == HK_COTTAGE ? "Living room, bedroom, kitchen, bath, one-car garage" : kind == HK_HOUSE ? "Two floors, four bedrooms, two baths, two-car garage" : kind == HK_GARAGE ? "Room for one truck, a cot, bench, shelf, cabinet, parts computer" : kind == HK_FLATS ? "Living room, bedroom, kitchen, bath. No garage" : kind == HK_WAREHOUSE ? "Two big doors with a lift behind each, racks for a hundred parts, parts computer" : "A hall right behind the garage, with its own driveway and a lift"; }
bool homeAction(string id)
{
    if (id.findFirst("home:") != 0) return false; array<string>@ f = id.split(":"); Place@ a = homes[parseInt(f[1])]; string w = f[2];
    if (w == "buy") buyHome(a);
    else if (w == "door") { a.open = !a.open; coopDoor("f", a.id, a.open); vector3 h = a.dp(0.9f, 0.f, 1.03f); game.personTouch(h, 0.6f); if (a.open) play("door_open", h, 0.6f); }
    else if (w.findFirst("roll") == 0) { int d = parseInt(w.substr(4)); a.upTo[d] = a.upTo[d] > 0.5f ? 0.f : 1.f; play("switch", pos, 0.5f); coopDoor("g", a.id + ":" + d, a.upTo[d] > 0.5f); }
    else if (w == "light") { a.light = !a.light; if (a.room >= 0) game.setRoomLight(a.room, a.light); play("switch", a.p(HK_LIGHT[a.kind], 1.24f), 0.9f); game.personTouch(a.p(HK_LIGHT[a.kind].x + 0.3f, HK_LIGHT[a.kind].z, 1.24f), 0.6f); saveSoon(); }
    else if (w == "ward") { wardSpot = a.p(HK_WARD[a.kind], 0.03f); wardFront = a.p(HK_WARD[a.kind]) - a.p(HK_WARDLOOK[a.kind]); @wardHome = a; openWardrobe(); }
    else if (w == "sleep") { vector3 b = HK_BEDHEAD[a.kind]; float sd = HK_BED[a.kind].z > b.z ? 1.f : -1.f; bedFoot = a.p(b.x + 1.62f, b.z + 0.38f * sd, 0.67f); bedDir = a.p(-1, 0) - a.p(0, 0); bedSide = a.p(0, sd) - a.p(0, 0); startNap(1, null); }
    else if (w == "store") { @stored = a.store; play("door_open", pos, 0.35f); openScreen(SCR_STORE); }
    else if (shopsAction(a, w)) return true;
    else if (w == "buyat") openCounter(a);
    else if (w == "sellat") shopAction("sell");
    else if (w == "paint") openPaint();
    else if (w == "storein") { @stored = a.store; if (putAway()) play("pick", pos); }
    return true;
}
// ---------------------------------------------------------------- the counter of a store: what you buy is put on it
Place@ counterOf = null;
void openCounter(Place@ a)
{
    @counterOf = a; newTill(upper(HK_NAME[a.kind]), "Cash only. They buy used parts too: carry them to the counter.");
    for (uint i = 0; i < SUPPLY.length(); i++) if (SUPPLY[i] != "engine_stand" && SUPPLY[i] != MYHOIST && SUPPLY[i] != PULLER && SUPPLY[i] != CRADLE && SUPPLY[i] != POSTLIFT) tillAdd(SUPPLY[i], kindOf(SUPPLY[i]) >= 0 ? kindTitle(SUPPLY[i]) : kindName(SUPPLY[i]), kindCost(SUPPLY[i]));
    tillAdd("oil_filter", kindTitle("oil_filter"), kindCost("oil_filter")); tillAdd("air_filter", kindTitle("air_filter"), kindCost("air_filter"));
    for (uint i = 0; i < GEAR.length(); i++) tillAdd(GEAR[i], GEAR_NAME[i], GEAR_COST[i]); tillAdd("pack_trail", PACK_NAME[1], PACK_COST[1]); openScreen(SCR_TILL);
}
void buyHome(Place@ a)
{
    if (a.room >= 0 && furnWant < 0) { @buyPlace = a; askFurnished(a.name(), a.price); return; } float cost = floor(a.price * (furnWant == 1 ? 1.f + FURNISHED : 1.f) + 0.5f);
    if (money < cost) { bad("That's " + cash(cost) + ". You have " + cash(money)); return; }
    if (coopGuest) { askToBuy("home", a.id, furnWant == 1, cost); return; }
    money -= cost; play("cash"); homeSold(a, furnWant == 1, mySelf()); saveSoon(); good(boughtHome(a));
}
string boughtHome(Place@ a) { return a.annex ? "Those boards come right off. The hall behind them is yours" : "It's yours. The " + a.name() + ", keys and all"; }
/// It has an owner now. by: whose it is in co-op, "" for the host
void homeSold(Place@ a, bool furnished, string by) { a.mine = true; a.by = by; if (a.room >= 0) lotNest(a, furnished); buildHome(a); furnish(a); showHome(a); plP.resize(0); }

// ---------------------------------------------------------------- saved by town and kind: the lots may move when the map changes
void saveHomes(LocalStorageClass@ d)
{
    int n = 0; for (uint i = 0; i < homes.length(); i++) if (homes[i].mine)
    {
        Place@ a = homes[i]; string k = "home" + n; n++; d.setString(k + "id", a.id); d.setVector3(k + "at", a.at); d.setFloat(k + "yaw", a.yaw); d.setInt(k + "price", a.price); d.setString(k + "by", a.by == "" ? "-" : a.by); d.setBool(k + "light", a.light); d.setBool(k + "up0", a.upTo[0] > 0.5f); d.setBool(k + "up1", a.upTo[1] > 0.5f); d.setInt(k + "stored", a.store.length());
        for (uint j = 0; j < a.store.length(); j++) d.setString(k + "store" + j, a.store[j]);
    }
    d.setInt("homes", n);
}
/// Something left in or at a place of yours that stands somewhere else on a newer map: where it is now. Otherwise null
Place@ wentFrom(vector3 w)
{
    for (uint i = 0; i < homes.length(); i++) { Place@ a = homes[i]; if (!a.mine || !a.went || a.annex) continue; vector3 l = wasLocal(a, w); if (l.x > HK_X0[a.kind] - 9.f && l.x < HK_X1[a.kind] + 20.f && l.z > HK_Z0[a.kind] - 8.f && l.z < HK_Z1[a.kind] + 8.f && abs(l.y) < 9.f) return a; } return null;
}
vector3 wasLocal(Place@ a, vector3 w) { float r = a.wasYaw * 0.0174533f, dx = w.x - a.wasAt.x, dz = w.z - a.wasAt.z; return vector3(dx * cos(r) - dz * sin(r), w.y - a.wasAt.y, dx * sin(r) + dz * cos(r)); }
void loadHomes(LocalStorageClass@ d)
{
    int n = d.exists("homes") ? d.getInt("homes") : 0;
    for (int i = 0; i < n; i++)
    {
        string k = "home" + i, id = d.getString(k + "id"), was = id; if (id.findFirst("Harbor City/") == 0) id = "Ashburn/" + id.substr(12); Place@ a = null;      // the city's name until 0.4.1
        for (uint j = 0; j < homes.length(); j++) if (homes[j].id == id) @a = homes[j];
        if (@a == null) { money += d.getInt(k + "price"); game.log("[RigIt] " + id + " is no longer there, its price is paid back"); continue; }
        int o = OLD_LOT.find(was); if (o < 0 && id.findFirst("Ashburn/") == 0) o = OLD_LOT.find("Harbor City/" + id.substr(8)); bool said = d.exists(k + "at") && !playedOld; a.went = said || o >= 0; if (said) { a.wasAt = d.getVector3(k + "at"); a.wasYaw = d.getFloat(k + "yaw"); } else if (o >= 0) { a.wasAt = OLD_LOT_AT[o]; a.wasYaw = OLD_LOT_YAW[o]; } if (a.went && !otherWorld && flat(a.wasAt, a.at) < 0.5f && abs(a.wasYaw - a.yaw) < 0.5f && abs(a.wasAt.y - a.at.y) < 0.2f) a.went = false;
        a.mine = true; a.by = d.exists(k + "by") && d.getString(k + "by") != "-" ? d.getString(k + "by") : ""; a.light = d.getBool(k + "light"); a.up[0] = a.upTo[0] = d.getBool(k + "up0") ? 1.f : 0.f; a.up[1] = a.upTo[1] = d.getBool(k + "up1") ? 1.f : 0.f; int m = d.getInt(k + "stored"); for (int j = 0; j < m && j < STORE_N; j++) a.store.insertLast(d.getString(k + "store" + j));
        buildHome(a); furnish(a);                                                    // at once: things may be lying on its shelves
    }
}
