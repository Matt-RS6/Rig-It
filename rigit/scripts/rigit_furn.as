// Rig It: furniture. What you buy goes into the storage closet, which every home of yours has and which is the same closet everywhere. From there it goes wherever you put it.
// The furniture tool bolts a piece down, and undoes it. It lives in the closet, too, and never leaves the house. What stands in a room, light and all: engine, gameplay/Interiors.
// Names, prices, pictures: rigit_furn_data.as (tools/interiors/shop.py). Plugged in by rigit_list_home.as.
#include "rigit_furn_data.as"

class Stick { string k; vector3 at; float yaw = 0.f; bool tight = false; }           // one piece, in the frame of its rooms
class Cover { int part = 0; string wall = "-", under = "-"; }                              // what one of its rooms has on the walls and on the floor, - = as it was built
class Nest { string id; array<Cover> c; array<Stick> s; int room = -1; bool set = false; }           // the furniture of one home
array<Nest@> nests; array<string> closet; Nest@ nest = null; int nestRoom = -1; Place@ nestPlace = null; Flat@ nestFlat = null;
Nest@ nestOf(string id) { for (uint i = 0; i < nests.length(); i++) if (nests[i].id == id) return nests[i]; return null; }
string flatNest(Flat@ f) { return "flat " + int(floor(f.at.x)) + " " + int(floor(f.at.z)) + (f.up ? " " + f.lev + " " + f.slot : ""); }
string furnName(string k) { int i = FU.find(k); return i < 0 ? k : FU_NAME[i]; }
string furnSmall(string k) { string s = lower(furnName(k)); return s == "guitars on the wall" ? "guitars" : s == "dining table, four chairs" ? "dining table" : s == "small table, two chairs" ? "small table" : s; }
bool isA(string k, string w) { return k.findFirst(w) == 0; }

// ---- lists: "sofa1 1.20 0.00 3.40 90;" and so on, the way the engine wants them
string stickText(Stick@ s) { return s.k + " " + formatFloat(s.at.x, "", 0, 2) + " " + formatFloat(s.at.y, "", 0, 2) + " " + formatFloat(s.at.z, "", 0, 2) + " " + formatFloat(s.yaw, "", 0, 1); }
string nestText(Nest@ n) { string o = ""; for (uint i = 0; i < n.s.length(); i++) o += stickText(n.s[i]) + ";"; return o; }
string coverText(Nest@ n) { string o = ""; for (uint i = 0; i < n.c.length(); i++) o += n.c[i].part + " " + n.c[i].wall + " " + n.c[i].under + ";"; return o; }
void readCovers(Nest@ n, string list) { array<string>@ a = list.split(";"); for (uint i = 0; i < a.length(); i++) { array<string>@ f = a[i].split(" "); if (f.length() < 3) continue; Cover c; c.part = int(parseInt(f[0])); c.wall = f[1]; c.under = f[2]; n.c.insertLast(c); } }
void readSticks(Nest@ n, string list, bool tight)
{
    array<string>@ a = list.split(";"); for (uint i = 0; i < a.length(); i++) { array<string>@ f = a[i].split(" "); if (f.length() < 5) continue; Stick s; s.k = f[0]; s.at = vector3(parseFloat(f[1]), parseFloat(f[2]), parseFloat(f[3])); s.yaw = parseFloat(f[4]); s.tight = f.length() > 5 ? f[5] == "1" : tight; if (FU.find(s.k) >= 0) n.s.insertLast(s); }
}
/// The same pieces, in whatever colors the movers had on the truck
string shuffled(string list)
{
    array<string>@ a = list.split(";"); string o = ""; for (uint i = 0; i < a.length(); i++)
    {
        int c = a[i].findFirst(" "); if (c < 1) continue; string k = a[i].substr(0, c); int me_ = FU.find(k); if (me_ < 0) { o += a[i] + ";"; continue; } array<string> like; for (uint j = 0; j < FU.length(); j++) if (FU_NAME[j] == FU_NAME[me_]) like.insertLast(FU[j]); o += like[dice(like.length())] + a[i].substr(c) + ";";
    }
    return o;
}
/// Somebody bought a home: what will stand in it
void newNest(string id, string list, bool furnished) { Nest@ n = nestOf(id); if (@n == null) { @n = Nest(); n.id = id; nests.insertLast(n); } n.s.resize(0); n.c.resize(0); if (furnished) readSticks(n, shuffled(list), false); n.set = false; }
void lotNest(Place@ a, bool furnished) { newNest("lot " + a.id, game.furnitureLike(HK_ROOMS[a.kind], dice(4)), furnished); setLot(a); }
void setLot(Place@ a)
{
    if (a.room < 0 || !a.mine) return; Nest@ n = nestOf("lot " + a.id); if (@n == null) { newNest("lot " + a.id, game.furnitureLike(HK_ROOMS[a.kind], 0), true); @n = nestOf("lot " + a.id); }        // bought before there was furniture: it came with some
    n.room = a.room; n.set = true; game.setRoomFurniture(a.room, nestText(n)); game.setRoomCovers(a.room, coverText(n)); game.setRoomLight(a.room, a.light);
}
void setFlat(Flat@ f, int room)
{
    Nest@ n = nestOf(flatNest(f)); if (@n == null) { newNest(flatNest(f), game.roomFurniture(room), true); @n = nestOf(flatNest(f)); } n.room = room; n.set = true; game.setRoomFurniture(room, nestText(n)); game.setRoomCovers(room, coverText(n));
}
void nestChanged() { if (@nest != null) game.setRoomFurniture(nestRoom, nestText(nest)); saveSoon(); }
/// A home is sold: everything goes back into the closet
void packUp(string id, int room) { Nest@ n = nestOf(id); if (@n == null) return; for (uint i = 0; i < n.s.length(); i++) closet.insertLast(n.s[i].k); if (room >= 0) { game.freeRoomFurniture(room); game.setRoomCovers(room, ""); } nests.removeAt(nests.findByRef(n)); if (@nest == @n) { @nest = null; nestRoom = -1; } }

// ---- furnished or not: asked when you buy
Place@ buyPlace = null; int furnWant = -1; const float FURNISHED = 0.15f;
void askFurnished(string what, float price)
{
    openMenu("furn", upper(what)); menuNote = "Furnished: beds, a sofa, tables, the lot. Whatever colors the movers have on the truck. You can move all of it."; menuLine("Empty", cash(price)); menuLine("Furnished", cash(floor(price * (1.f + FURNISHED) + 0.5f)));
}

// ---- the piece in your hands
string held = ""; float heldYaw = 0.f, heldOut = 1.6f, heldTap = 0.f; vector3 heldAt; bool heldOk = false, heldFrom = false, handsSaid = false; int heldKey = 0; vector3 heldRim;
bool hangs(string k) { return game.furnitureLow(k).y > 1.f; }
/// The parts computer at home. With a garage at the house it puts things right into it, from an apartment they come the way they do from the phone
void homeComputer() { play("click"); openComputer(); vector3 at; float yaw; string w; phoneShop = !nearestFloor(pos, vector3(0.2f, 0.2f, 0.2f), at, yaw, w) || flat(at, pos) > 45.f; }
bool onCeiling(string k) { return isA(k, "ceil_"); }
void holdPiece(string k, float yaw)
{
    held = k; vector3 a = game.furnitureLow(k), b = game.furnitureHigh(k); heldYaw = yaw; heldOut = clamp(1.0f + (b.z - a.z) * 0.5f, 1.2f, 2.4f); heldTap = 0.f; heldKey = 0; tool = T_NONE; console.cVarSet("rigit_hands", "true"); play("pick", pos); handsSaid = false;
}
void dropHeld(bool back) { if (held != "" && back) closet.insertLast(held); held = ""; game.showFurniture("", vector3(0, 0, 0), 0.f, 0); console.cVarSet("rigit_hands", "false"); }
/// The turn that has its back to where you look, straight with the walls
float squareYaw() { float want = atan2(-fwd.x, -fwd.z) * 57.29578f, base = game.roomYaw(nestRoom), d = want - base; while (d > 180.f) d -= 360.f; while (d < -180.f) d += 360.f; return base + floor(d / 90.f + 0.5f) * 90.f; }
vector3 spunBy(float yaw, vector3 p) { float a = yaw * 0.0174533f; return vector3(p.x * cos(a) + p.z * sin(a), p.y, -p.x * sin(a) + p.z * cos(a)); }
void heldFrame(float dt)
{
    vector3 eye = game.getCameraPosition(), look = game.getCameraDirection(), lo = game.furnitureLow(held), hi = game.furnitureHigh(held);
    int d = (inputs.isKeyDown(KC_Z) ? 1 : 0) - (inputs.isKeyDown(KC_X) ? 1 : 0); if (d != 0) { if (heldKey != d) { heldYaw += d * 15.f; heldTap = 0.35f; } else { heldTap -= dt; if (heldTap <= 0.f) { heldTap = 0.06f; heldYaw += d * 15.f; } } } heldKey = d;
    float wh = ImGui::GetMouseWheel(); if (wh != 0.f) heldOut = clamp(heldOut + (wh > 0.f ? 0.15f : -0.15f), 0.7f, 3.6f);
    if (onCeiling(held))
    {
heldOk = false; heldAt = pos + fwd * heldOut + vector3(0, 0.1f, 0); for (float r = heldOut; r > -0.3f && !heldOk; r -= 0.06f) { vector3 c = pos + fwd * r; float top = game.roomCeiling(nestRoom, vector3(c.x, pos.y + 0.2f, c.z)); if (top < 1.f) continue; heldAt = vector3(c.x, top - hi.y - 0.004f, c.z); heldOk = game.furnitureFits(held, heldAt, heldYaw); }
    }
    else if (hangs(held))
    {
        vector3 w = game.wallAhead(nestRoom, eye, look, 4.f); heldOk = w.length() > 0.5f; if (heldOk) { vector3 o = game.wallAheadOut(); heldYaw = atan2(o.x, o.z) * 57.29578f; heldAt = w + o * 0.004f - vector3(0, (lo.y + hi.y) * 0.5f, 0); float fl = pos.y; if (heldAt.y + lo.y < fl + 0.1f) heldAt.y = fl + 0.1f - lo.y; heldOk = game.furnitureFits(held, heldAt + o * 0.03f, heldYaw); } else heldAt = pos + fwd * 1.2f;
    }
    else
    {
        // where you look on the floor, but not further than the arm says; what is small may stand on something
        vector3 mid = spunBy(heldYaw, vector3((lo.x + hi.x) * 0.5f, 0, (lo.z + hi.z) * 0.5f)); vector3 c = pos + fwd * heldOut; bool small = (hi.x - lo.x) * (hi.z - lo.z) < 0.55f; float y = game.surfaceBelow(vector3(c.x, pos.y + (small ? 1.25f : 0.30f), c.z)); if (abs(y - pos.y) > (small ? 1.3f : 0.32f)) y = pos.y;
        heldAt = vector3(c.x, y, c.z) - mid; heldOk = false;
        for (float back = 0.f; back < 0.9f && !heldOk; back += 0.03f) { vector3 q = heldAt - fwd * back; if (game.furnitureFits(held, q, heldYaw)) { heldOk = true; heldAt = q; } }               // up against the wall, and no further
        // and never on your own feet
        vector3 l = spunBy(-heldYaw, pos - heldAt); if (l.x > lo.x - 0.24f && l.x < hi.x + 0.24f && l.z > lo.z - 0.24f && l.z < hi.z + 0.24f && hi.y > 0.1f) heldOk = false;
    }
    if (heldOk && @nestPlace != null && !nestPlace.has(heldAt)) heldOk = false; if (heldOk && @nestPlace == null && game.roomAt(heldAt + vector3(0, lo.y + 0.3f, 0)) != nestRoom) heldOk = false;
    game.showFurniture(held, heldAt, heldYaw, heldOk ? 1 : 2);
}

// ---- paint, wallpaper, floors: enough for one room, and what was there before is gone
string cover = "";
void dropCover(bool back) { if (cover != "" && back) closet.insertLast("cv " + cover); cover = ""; }
void putCover()
{
    int k = CV.find(cover), part = game.roomPartAt(nestRoom, pos); if (k < 0 || part < 0 || @nest == null) return; int at = -1; for (uint i = 0; i < nest.c.length(); i++) if (nest.c[i].part == part) at = i; if (at < 0) { Cover c; c.part = part; nest.c.insertLast(c); at = int(nest.c.length()) - 1; }
    if (CV_FLOOR[k] == 1) nest.c[at].under = cover; else nest.c[at].wall = cover; string n = lower(CV_NAME[k]); cover = ""; game.setRoomCovers(nestRoom, coverText(nest)); playFor("spray", 1.8f, pos, 0.4f); good(upper1(n) + ". Looks like a different room"); saveSoon();
}
string coverDeed(int k) { string n = CV_NAME[k]; return CV_FLOOR[k] == 1 ? "Lay the " + lower(n) + " in this room" : n.findFirst("paint") >= 0 ? "Paint this room: " + lower(n.substr(0, n.length() - 6)) : n.findFirst("paper") >= 0 ? "Put up the " + lower(n) : "Cover the walls: " + lower(n); }

// ---- sitting down
bool sat = false; vector3 satFrom; float satFor = 0.f;
void sitDown(vector3 seat, vector3 look) { sat = true; satFor = 0.f; satFrom = pos; float f = atan2(look.z, look.x); game.setPersonSitting(true, seat, f); game.coopSit(true, seat, f); game.setPersonRotation(radian(f)); tool = T_NONE; play("bed_down", pos, 0.2f); }
void standUp(bool move = true) { if (!sat) return; sat = false; game.setPersonSitting(false, satFrom, 0.f); game.coopSit(false, satFrom, 0.f); if (move) game.setPersonPosition(satFrom + vector3(0, 0.03f, 0)); }

// ---- buying
void furnBought(int i) { money -= thingCost(i); closet.insertLast(thingId(i)); play("cash"); saveSoon(); }
bool anyHome() { for (uint i = 0; i < homes.length(); i++) if (homes[i].mine && homes[i].room >= 0) return true; for (uint i = 0; i < flats.length(); i++) if (flats[i].owned) return true; return false; }
void furnPic(int i, vector2 a, vector2 size)
{
    float s = min(size.x / FU_W, size.y / FU_H); vector2 d(FU_W * s, FU_H * s), p = a + (size - d) * 0.5f, u(float(i % FU_COLS) * FU_W / FU_SHEETW, float(i / FU_COLS) * FU_H / FU_SHEETH); if (!furnTex) { furnTex = true; texFurn = loadTex("rigit_furn_art.png"); }
    dl.AddImage(texFurn, p, p + d, u, u + vector2(float(FU_W) / FU_SHEETW, float(FU_H) / FU_SHEETH), color(1, 1, 1, 1));
}
void coverPic(int i, vector2 a, vector2 size) { if (!coverTex) { coverTex = true; texCover = loadTex("rigit_cover_art.png"); } vector2 d(1.f / CV_COLS, 1.f / CV_ROWS), u(float(i % CV_COLS) * d.x, float(i / CV_COLS) * d.y), e(d.x * 0.02f, d.y * 0.02f); dl.AddImage(texCover, a, a + size, u + e, u + d - e, color(1, 1, 1, 1)); }
Ogre::TexturePtr texCover; bool coverTex = false;
Ogre::TexturePtr texFurn; bool furnTex = false;

// on the shelves of a store and in the closet: a number for each thing, covers from 1000
int thingNo(string k) { if (isA(k, "cv ")) { int i = CV.find(k.substr(3)); return i < 0 ? -1 : 1000 + i; } return FU.find(k); }
string thingId(int i) { return i >= 1000 ? "cv " + CV[i - 1000] : FU[i]; }
string thingName(int i) { return i >= 1000 ? CV_NAME[i - 1000] : FU_NAME[i]; }
int thingCost(int i) { return i >= 1000 ? CV_COST[i - 1000] : FU_COST[i]; }

class Furniture : Feature
{
    float tick = 0.f; int upLev_ = -99, upSlot_ = -1; float roll = 0.f, rollTo = 0.f; int cat = 0; bool store = false, paints = false; int told = 0;
    Furniture() { id = "furn"; }
    void begin() override { for (uint i = 0; i < homes.length(); i++) if (homes[i].mine && homes[i].room >= 0) setLot(homes[i]); }
    void leave() override { sat = false; game.setPersonSitting(false, vector3(0, 0, 0), 0.f); dropHeld(false); cover = ""; nests.resize(0); closet.resize(0); @nest = null; nestRoom = -1; @nestPlace = null; @nestFlat = null; @buyPlace = null; furnWant = -1; upLev_ = -99; }
    void frame(float dt) override
    {
        tick -= dt;
        if (upRoom < 0) upLev_ = -99; else if (upLev != upLev_ || upSlot != upSlot_) { upLev_ = upLev; upSlot_ = upSlot; Flat@ f = upFlat(upTower.at, upLev, upSlot); if (@f != null && f.owned) setFlat(f, upRoom); }
        if (tick <= 0.f)
        {
            tick = 0.4f; for (uint i = 0; i < flats.length(); i++) { Flat@ f = flats[i]; if (!f.owned || f.up || flat(f.at, pos) > 60.f) continue; int r = game.nearRoom(f.at, 1.5f, "sleep"); if (r < 0) continue; Nest@ n = nestOf(flatNest(f)); if (@n == null || !n.set || n.room != r) setFlat(f, r); }
        }
        // whose place is this
        @nest = null; nestRoom = -1; @nestPlace = null; @nestFlat = null;
        if (@me == null)
        {
            if (@homeIn != null && homeIn.mine && homeIn.room >= 0 && homeIn.has(pos)) { @nestPlace = homeIn; nestRoom = homeIn.room; @nest = nestOf("lot " + homeIn.id); }
            else if (roomNow >= 0 && ownKind(game.roomKind(roomNow))) { vector3 b = bedOf(roomNow); Flat@ f = b.length() > 1.f ? flatAt(b) : null; if (@f != null && f.owned) { @nestFlat = f; nestRoom = roomNow; @nest = nestOf(flatNest(f)); } }
        }
        if (@nest == null)
        {
            if (tool == T_HEX) { tool = T_NONE; say("The furniture tool stays in the house. It's back in the closet", 4.f); }
            if (held != "") { say("The " + furnSmall(held) + " stays in the house. It's in the closet", 4.f); dropHeld(true); saveSoon(); }
            if (cover != "") { say("Back in the closet with it", 3.f); dropCover(true); saveSoon(); }
        }
        if (cover != "" && (screen != SCR_NONE || menuId != "" || carryId >= 0)) dropCover(true);
        if (held != "") { if (screen != SCR_NONE || menuId != "" || carryId >= 0) dropHeld(true); else { heldFrame(dt); game.personReach(1, pos + fwd * 0.45f + vector3(-fwd.z, 0, fwd.x) * -0.25f + vector3(0, 1.0f, 0), pos + fwd * 0.45f + vector3(-fwd.z, 0, fwd.x) * 0.25f + vector3(0, 1.0f, 0), 3); } }
        if (tool == T_HEX && isA(holdId, "furn:bolt") && holdTime > 0.f) { playLoop("ratchet", pos + fwd * 0.8f, 0.7f); vector3 p = inReach(heldRim); game.personReach(2, p - vector3(-fwd.z, 0, fwd.x) * 0.2f, p, 3); }
        if (sat) { satFor += dt; if (@me != null || flat(pos, satFrom) > 4.f) standUp(false); else if (satFor > 0.4f && screen == SCR_NONE && (inputs.isKeyDown(KC_W) || inputs.isKeyDown(KC_S) || inputs.isKeyDown(KC_A) || inputs.isKeyDown(KC_D) || inputs.isKeyDown(KC_SPACE))) standUp(); }
    }
    bool busy() override { return held != "" || cover != "" || sat; }
    void offers(BeamClass@ t) override
    {
        vector3 eye = game.getCameraPosition(), look = game.getCameraDirection();
        if (sat) { offer("furn:stand", "Stand up", 0.f); return; }
        if (held != "")
        {
            string c = game.seenRoomPiece(nestRoom, pos, eye, look, 2.2f); if (isA(c, "closet") || isA(c, "flight ")) { offer("furn:stow", "Put the " + furnSmall(held) + " in the closet", 0.f); return; }
            if (heldOk) offer("furn:put", hangs(held) ? "Hang it here" : "Put the " + furnSmall(held) + " here", 0.f); sideHint = (heldOk ? "" : onCeiling(held) ? "No room up there    " : hangs(held) ? "Look at a wall    " : "Not enough room here    ") + (hangs(held) && !onCeiling(held) ? "Q: into the closet" : "Wheel: closer or farther    Z X: turn    Q: into the closet"); if (inputs.isKeyDownValueBounce(KC_Q, 0.4f)) { say("Back in the closet"); dropHeld(true); saveSoon(); } return;
        }
        if (cover != "")
        {
            string c = game.seenRoomPiece(nestRoom, pos, eye, look, 2.2f); if (isA(c, "closet") || isA(c, "flight ")) { offer("furn:stow", "Put it back in the closet", 0.f); return; } int k = CV.find(cover); if (game.roomPartAt(nestRoom, pos) >= 0) offer("furn:cover", coverDeed(k), 0.f, 1.6f);
            sideHint = "Q: back into the closet"; if (inputs.isKeyDownValueBounce(KC_Q, 0.4f)) { say("Back in the closet"); dropCover(true); saveSoon(); } return;
        }
        if (carryId >= 0) return; if (tool != T_NONE && tool != T_HEX) return;
        if (@nest != null)
        {
            string p = game.seenRoomPiece(nestRoom, pos, eye, look, 2.3f); if (isA(p, "closet") || isA(p, "flight ")) { offer("furn:closet", "Open the storage closet", 0.05f); return; }
            int i = game.seenFurniture(nestRoom, pos, eye, look, 2.3f);
            if (i >= 0 && i < int(nest.s.length()))
            {
                Stick@ s = nest.s[i]; string n = furnSmall(s.k); heldRim = pos + fwd * 0.6f + vector3(0, 0.45f, 0);
                if (tool == T_HEX) { offer("furn:bolt:" + i, s.tight ? "Unlock the " + n : "Lock the " + n + " in place", 0.05f, 1.3f); sideHint = "R: put the furniture tool away"; return; }
                string use = isA(s.k, "bed") ? "Sleep until morning" : isA(s.k, "wardrobe") || isA(s.k, "dresser") || isA(s.k, "coats") ? "Change clothes" : isA(s.k, "computer") ? "Use the computer" : ""; if (use == "" && !isA(s.k, "tv")) { vector3 q = game.seenSeat(pos, eye, look, 2.3f); if (q.length() > 1.f) use = "Sit down"; }
                if (s.tight) { if (use != "") offer("furn:use:" + i, use, 0.06f); else if (offId == "") sideHint = "Locked in place. The furniture tool in the closet undoes it"; return; }
                offer("furn:take:" + i, "Move the " + n, 0.06f, 0.6f); if (use != "" && offId == "furn:take:" + i) offerTap("furn:use:" + i, use); return;
            }
            if (tool == T_HEX) { sideHint = "Look at a piece of furniture    R: put the furniture tool away"; return; }
        }
        vector3 q = game.seenSeat(pos, eye, look, 2.0f); if (q.length() > 1.f) { string k = roomNow >= 0 ? game.seenRoomPiece(roomNow, pos, eye, look, 2.2f) : ""; if (!isA(k, "bed")) offer("furn:sit", "Sit down", 0.5f); }
    }
    void useAt(int i)
    {
        Stick@ s = nest.s[i];
        if (isA(s.k, "bed")) sleepOn(nestRoom, s.k, s.at, s.yaw); else if (isA(s.k, "wardrobe") || isA(s.k, "dresser") || isA(s.k, "coats")) { wardSpot = pos; wardFront = vector3(0, 0, 0) - fwd; @wardHome = nestPlace; openWardrobe(); } else if (isA(s.k, "computer")) homeComputer(); else sitThere();
    }
    void sitThere() { vector3 q = game.seenSeat(pos, game.getCameraPosition(), game.getCameraDirection(), 2.4f); if (q.length() > 1.f) sitDown(q, game.seenSeatLook()); }
    void action(string what, BeamClass@ t) override
    {
        array<string>@ f = what.split(":"); int i = -1; if (f.length() > 1) i = int(parseInt(f[1])); if (i >= 0 && (@nest == null || i >= int(nest.s.length()))) return;
        if (f[0] == "sit") sitThere(); else if (f[0] == "stand") standUp(); else if (f[0] == "use") useAt(i); else if (f[0] == "closet") { store = false; rollTo = roll = 0.f; play("door_open", pos, 0.35f); openScreen(number); }
        else if (f[0] == "take") { Stick s = nest.s[i]; nest.s.removeAt(i); nestChanged(); holdPiece(s.k, game.roomYaw(nestRoom) + s.yaw); }
        else if (f[0] == "bolt") { Stick@ s = nest.s[i]; s.tight = !s.tight; play("drop_metal", pos + fwd * 0.7f, 0.3f); good("The " + furnSmall(s.k) + (s.tight ? " is locked in place" : " is loose")); saveSoon(); }
        else if (f[0] == "put" && heldOk && @nest != null) { Stick s; s.k = held; s.at = game.toRoom(nestRoom, heldAt); s.yaw = heldYaw - game.roomYaw(nestRoom); while (s.yaw < 0.f) s.yaw += 360.f; while (s.yaw >= 360.f) s.yaw -= 360.f; nest.s.insertLast(s); string k = held; dropHeld(false); nestChanged(); play(hangs(k) ? "click" : dropSound("crate"), pos, 0.5f); play("pick", pos, 0.6f); if (told < 2) { told++; say("The furniture tool in the closet locks it in place", 4.f); } }
        else if (f[0] == "cover") putCover();
        else if (f[0] == "stow" && cover != "") { dropCover(true); play("door_shut", pos, 0.4f); saveSoon(); }
        else if (f[0] == "stow") { string k = held; dropHeld(true); play("door_shut", pos, 0.4f); say("The " + furnSmall(k) + " is in the closet"); saveSoon(); }
    }
    void menu(int line) override
    {
        Place@ a = buyPlace; closeMenu(); @buyPlace = null; if (line < 0) { furnWant = -1; return; } furnWant = line; if (@a != null) buyHome(a); else flatChoice(1); furnWant = -1;
    }
    // ---------------------------------------------------------------- the closet, and the furniture store
    void openStore(bool covers = false) { store = true; paints = covers; cat = 0; rollTo = roll = 0.f; openScreen(number); }
    void screen_(float dt) override
    {
        if (!beginScreen(dt)) { endScreen(); return; } if (!store && @nest == null) { closeScreen(); endScreen(); return; }
        color ink = rgb(0x1f272c), dim = rgb(0x5c666e), gold = rgb(0xf0b93c), paper = rgb(0xf4f2ec), key = rgb(0xe0ddd3), wood = store ? rgb(0x7a4a2b) : rgb(0x3f5a56); vector2 sz(1360 * U, 900 * U), a = (DS - sz) * 0.5f; fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.5f)); fillBox(a, sz, paper, 12); fillBox(a, vector2(sz.x, 104 * U), wood, 12, 3);
        txt(F_HEAD, 48, a + vector2(34, 14) * U, paper, !store ? "Storage closet" : paints ? "Paint, paper and floors" : "Furniture"); txt(F_TEXT, 21, a + vector2(36, 68) * U, rgb(0xe8dcc8), store && paints ? "Each one is enough for one room. It waits in your storage closet" : store ? (anyHome() ? "Delivered straight into your storage closet" : "Delivered into the storage closet of your first own home") : closet.length() == 0 ? "Empty. Furniture stores deliver right in here" : closet.length() + (closet.length() == 1 ? " piece" : " pieces") + ". Pick one to carry it to its place"); txtRight(F_HEAD, 34, a + vector2(sz.x - 90 * U, 32 * U), paper, cash(money));
        if (button(a + vector2(sz.x - 66 * U, 30 * U), vector2(46, 44) * U, "X", rgb(0xe8dcc8), ink)) { closeScreen(); endScreen(); return; }
        vector2 pa = a + vector2(0, 104 * U), ps(sz.x, sz.y - 104 * U); array<int> what, many;
        if (store)
        {
            array<string> cats = FU_CATS; if (paints) cats = {"Walls", "Floors"}; vector2 c = pa + vector2(34, 16) * U; for (uint i = 0; i < cats.length(); i++) { vector2 z(wide(F_BOLD, 20, cats[i]) + 32 * U, 38 * U); bool on = cat == int(i); if (button(c, z, cats[i], on ? wood : key, on ? paper : rgb(0x3a444b), true, 19, 20)) { cat = i; rollTo = 0.f; } c.x += z.x + 10 * U; }
            for (uint i = 0; i < CV.length() && paints; i++) if (CV_FLOOR[i] == cat) { what.insertLast(1000 + i); int n = 0; for (uint j = 0; j < closet.length(); j++) if (closet[j] == "cv " + CV[i]) n++; many.insertLast(n); }
            for (uint i = 0; i < FU.length() && !paints; i++) if (FU_CAT[i] == cat) { what.insertLast(i); int n = 0; for (uint j = 0; j < closet.length(); j++) if (closet[j] == FU[i]) n++; many.insertLast(n); }
        }
        else
        {
            vector2 c = pa + vector2(34, 14) * U; fillBox(c, vector2(sz.x - 68 * U, 46 * U), key, 8); txt(F_BOLD, 21, c + vector2(16, 11) * U, ink, "Furniture tool"); txt(F_TEXT, 20, c + vector2(170, 12) * U, dim, "Locks a piece in place, and unlocks it. It never leaves the house"); vector2 b(150 * U, 36 * U);
            if (button(vector2(c.x + sz.x - 68 * U - 156 * U, c.y + 5 * U), b, tool == T_HEX ? "Put it back" : "Take it", gold, rgb(0x1b1608), true, 7, 20)) { tool = tool == T_HEX ? T_NONE : T_HEX; play("step_metal_2", pos, 0.25f); closeScreen(); if (tool == T_HEX) say("Hold E at a piece to lock it or unlock it. R puts the tool away", 4.f); endScreen(); return; }
            if (@nestFlat != null && button(vector2(c.x + sz.x - 68 * U - 320 * U, c.y + 5 * U), b, "The deed", rgb(0xcfcabd), ink, true, 7, 20)) { Flat@ fl = nestFlat; closeScreen(); flatAsk = bedOf(nestRoom); openFlat(fl); endScreen(); return; }
            for (uint i = 0; i < closet.length(); i++) { int k = thingNo(closet[i]), at = what.find(k); if (k < 0) continue; if (at < 0) { what.insertLast(k); many.insertLast(1); } else many[at] = many[at] + 1; }
        }
        pa.y += 72 * U; ps.y -= 72 * U; int cols = 5; float gap = 14 * U, w = (ps.x - 68 * U - gap * (cols - 1)) / cols, h = 246 * U, all = (int(what.length() + cols - 1) / cols) * (h + gap) + 20 * U, most = max(0.f, all - ps.y); float wh = ImGui::GetMouseWheel(); if (wh != 0.f && over(pa, ps)) rollTo -= wh * 300.f * U; rollTo = clamp(rollTo, 0.f, most); roll += (rollTo - roll) * clamp(dt * 16.f, 0.f, 1.f); int go = -1;
        dl.PushClipRect(pa, pa + ps, true);
        for (uint i = 0; i < what.length(); i++)
        {
            int k = what[i]; vector2 p(pa.x + 34 * U + (i % cols) * (w + gap), pa.y + 6 * U - roll + (i / cols) * (h + gap)), z(w, h); if (p.y > pa.y + ps.y || p.y + h < pa.y) continue; bool on = over(p, z) && over(pa, ps), can = !store || money + 0.01f >= thingCost(k); fillBox(p + vector2(0, 2) * U, z, color(0, 0, 0, 0.10f), 9); fillBox(p, z, on ? rgb(0xfffdf6) : color(1, 1, 1, 1), 9); if (on) edgeBox(p, z, wood, 9.f, 2.f);
            if (k >= 1000) coverPic(k - 1000, p + vector2(10, 10) * U, vector2(w - 20 * U, 150 * U)); else furnPic(k, p + vector2(8, 6) * U, vector2(w - 16 * U, 158 * U)); txt(F_BOLD, 19, p + vector2(14, 170) * U, ink, thingName(k));
            if (store) { txt(F_HEAD, 28, p + vector2(14, 200) * U, can ? ink : S_BAD, cash(thingCost(k))); if (many[i] > 0) txtRight(F_TEXT, 17, p + vector2(w - 12 * U, 12 * U), dim, many[i] + " in the closet"); if (button(p + vector2(w - 92 * U, 198 * U), vector2(80 * U, 38 * U), "Buy", can ? gold : key, rgb(0x1b1608), can, 7, 20) && over(pa, ps)) go = k; }
            else { txt(F_TEXT, 18, p + vector2(14, 200) * U, dim, many[i] > 1 ? many[i] + " of them" : ""); if ((button(p + vector2(w - 112 * U, 198 * U), vector2(100 * U, 38 * U), "Carry", gold, rgb(0x1b1608), true, 7, 20) || hit(p, vector2(w, 190 * U))) && over(pa, ps)) go = k; }
        }
        dl.PopClipRect();
        if (go >= 0 && store) { furnBought(go); tell(thingName(go) + (anyHome() ? " delivered to your closet" : " will wait in the closet of your first home")); } else if (go >= 0) { closet.removeAt(closet.find(thingId(go))); closeScreen(); if (go >= 1000) { cover = CV[go - 1000]; tool = T_NONE; play("pick", pos); } else holdPiece(FU[go], squareYaw()); saveSoon(); }
        endScreen();
    }
    // ---------------------------------------------------------------- saved: every home with its pieces, ten to a line
    void save(LocalStorageClass@ d) override
    {
        d.setInt("furn_n", nests.length()); for (uint i = 0; i < nests.length(); i++) { Nest@ n = nests[i]; string k = "furn_" + i + "_"; d.setString(k + "id", n.id); d.setString(k + "c", n.c.length() == 0 ? "-" : coverText(n)); int m = (int(n.s.length()) + 9) / 10; d.setInt(k + "m", m); for (int j = 0; j < m; j++) { string s = ""; for (uint q = j * 10; q < uint(j * 10 + 10) && q < n.s.length(); q++) s += stickText(n.s[q]) + (n.s[q].tight ? " 1;" : " 0;"); d.setString(k + j, s); } }
        array<string> c = closet; if (held != "") c.insertLast(held); if (cover != "") c.insertLast("cv " + cover); int m = (int(c.length()) + 19) / 20; d.setInt("furn_c", m); for (int j = 0; j < m; j++) { string s = ""; for (uint q = j * 20; q < uint(j * 20 + 20) && q < c.length(); q++) s += c[q] + ";"; d.setString("furn_c" + j, s); } d.setInt("furn_told", told);
    }
    void load(LocalStorageClass@ d) override
    {
        nests.resize(0); closet.resize(0); told = d.exists("furn_told") ? d.getInt("furn_told") : 0; if (!d.exists("furn_n")) return; int n = d.getInt("furn_n");
        for (int i = 0; i < n; i++) { string k = "furn_" + i + "_"; Nest a; a.id = d.getString(k + "id"); readCovers(a, d.getString(k + "c")); int m = d.getInt(k + "m"); for (int j = 0; j < m; j++) readSticks(a, d.getString(k + j), false); nests.insertLast(a); }
        int m = d.getInt("furn_c"); for (int j = 0; j < m; j++) { array<string>@ f = d.getString("furn_c" + j).split(";"); for (uint q = 0; q < f.length(); q++) if (thingNo(f[q]) >= 0) closet.insertLast(f[q]); }
    }
}
/// Into bed: the head at its back, a bit to the side
void sleepOn(int room, string k, vector3 at, float yaw)
{
    float a = game.roomYaw(room) + yaw, side = isA(k, "bed2") ? 0.38f : 0.f; vector3 w = game.fromRoom(room, at); if (spunBy(-a, pos - w).x < 0.f) side = -side; vector3 l = spunBy(a, vector3(0, 0, 1)); bedFoot = w + spunBy(a, vector3(side, 0.62f, 1.62f)); bedDir = l * -1.f; bedSide = spunBy(a, vector3(side < 0.f ? -1.f : 1.f, 0, 0)); startNap(1, null);
}
