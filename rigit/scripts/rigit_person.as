// Rig It: the player's body: what it wears, what its hands are doing. Included by rigit_game.as.
// The engine poses the body (source/main/gfx/Person.cpp); here we only say what the hands should be at.

// ---------------------------------------------------------------- the wardrobe

const array<string> LK_KEY = {"type", "skin", "hair", "hairc", "beard", "top", "topc", "legs", "legsc", "shoes", "shoesc", "hat", "hatc", "eyes", "eyesc", "gloves", "glovesc", "carry"};
enum Look { LK_TYPE, LK_SKIN, LK_HAIR, LK_HAIRC, LK_BEARD, LK_TOP, LK_TOPC, LK_LEGS, LK_LEGSC, LK_SHOES, LK_SHOESC, LK_HAT, LK_HATC, LK_EYES, LK_EYESC, LK_GLOVES, LK_GLOVESC, LK_CARRY, LK_N }
const array<string> TYPE_ID = {"m", "f"}, TYPE_NAME = {"Broad", "Slim"};
const array<uint> SKIN = {0xf0c8aa, 0xe2b08a, 0xd6a080, 0xbf8a62, 0xa06c48, 0x7c5238, 0x5c3c28, 0x44291c};
const array<uint> HAIRC = {0x1a1412, 0x2c1e16, 0x4a3020, 0x6e4a2c, 0x96643a, 0xb88a4e, 0xd8b878, 0x8c3a1c, 0x707070, 0xb8b8b8, 0x2c5a8c, 0x7a2c6a, 0x2f7a48};
const array<string> HAIR_ID = {"", "buzz", "short", "parted", "slick", "mullet", "long", "bob", "ponytail", "bun", "curly", "afro", "mohawk"}, HAIR_NAME = {"Bald", "Buzz cut", "Short", "Side part", "Slicked back", "Mullet", "Long", "Bob", "Ponytail", "Bun", "Curly", "Afro", "Mohawk"};
const array<string> BEARD_ID = {"", "stubble", "full", "long", "goatee", "tash", "handlebar"}, BEARD_NAME = {"Clean shaven", "Stubble", "Full beard", "Long beard", "Goatee", "Moustache", "Handlebar"};
const array<string> TOP_ID = {"tee", "tank", "long", "flannel", "work", "hoodie", "jacket", "denim", "hivis", "coverall"}, TOP_NAME = {"T-shirt", "Tank top", "Long sleeve", "Flannel shirt", "Work shirt", "Hoodie", "Leather jacket", "Denim jacket", "Hi-vis vest", "Coveralls"};
const array<string> LEGS_ID = {"jeans", "rolled", "work", "shorts", "sweats"}, LEGS_NAME = {"Jeans", "Rolled jeans", "Work pants", "Shorts", "Sweatpants"};
const array<string> SHOES_ID = {"boots", "sneakers", "western", "loafers"}, SHOES_NAME = {"Work boots", "Sneakers", "Western boots", "Loafers"};
const array<string> HAT_ID = {"", "cap", "trucker", "capback", "beanie", "hardhat", "western", "bandana"}, HAT_NAME = {"No hat", "Cap", "Trucker cap", "Cap, backwards", "Beanie", "Hard hat", "Western hat", "Bandana"};
const array<string> EYES_ID = {"", "shades", "aviator", "reading", "safety"}, EYES_NAME = {"No glasses", "Shades", "Aviators", "Glasses", "Safety glasses"};
const array<string> GLOVES_NAME = {"Bare hands", "Work gloves", "Watch", "Gloves and watch"}, CARRY_NAME = {"Nothing", "Tool belt", "Backpack", "Belt and backpack"};
const array<uint> CLOTH = {0x96281f, 0xc8501e, 0xd89a24, 0x5e6e34, 0x2c5a3c, 0x2e6e74, 0x344a70, 0x4a6ea0, 0x503c70, 0x8c4860, 0x5c3a26, 0x9a7a52, 0xc8b894, 0xe6e4dc, 0x9a9c9e, 0x5a5c60, 0x34363a, 0x1c1c1e};
array<int> lk = {0, 2, 2, 2, 0, 3, 0, 0, 6, 0, 10, 0, 6, 0, 17, 0, 11, 0}; bool lookSent = false;

string hex6(uint c) { string d = "0123456789abcdef", o = ""; for (int i = 20; i >= 0; i -= 4) o += d.substr((c >> i) & 15, 1); return o; }
uint shade(uint c, float k) { uint o = 0; for (int i = 16; i >= 0; i -= 8) { int v = int(((c >> i) & 255) * k); o |= uint(v > 255 ? 255 : v) << i; } return o; }
uint pickC(const array<uint> &in a, int i) { return a[clampI(i, 0, int(a.length()) - 1)]; }
int clampI(int v, int a, int b) { return v < a ? a : v > b ? b : v; }
string piece(string n, uint a, uint b) { return ";" + n + "," + hex6(a) + "," + hex6(b); }
string lookText(array<int>@ k)
{
    string T = "_" + TYPE_ID[clampI(k[LK_TYPE], 0, 1)]; uint skin = pickC(SKIN, k[LK_SKIN]), hc = pickC(HAIRC, k[LK_HAIRC]);
    string s = "body" + T + "," + hex6(skin) + piece("brows", hc, hc);
    string hair = HAIR_ID[clampI(k[LK_HAIR], 0, HAIR_ID.length() - 1)], hat = HAT_ID[clampI(k[LK_HAT], 0, HAT_ID.length() - 1)], beard = BEARD_ID[clampI(k[LK_BEARD], 0, BEARD_ID.length() - 1)], eyes = EYES_ID[clampI(k[LK_EYES], 0, EYES_ID.length() - 1)];
    if (hair != "") s += piece("hair_" + hair + (hat != "" ? "_h" : ""), hc, 0x202020);
    if (beard != "") s += piece("beard_" + beard, beard == "stubble" ? mixC(skin, hc, 0.45f) : hc, hc);
    string top = TOP_ID[clampI(k[LK_TOP], 0, TOP_ID.length() - 1)]; uint tc = pickC(CLOTH, k[LK_TOPC]), lc = pickC(CLOTH, k[LK_LEGSC]);
    s += piece("top_" + top + T, tc, top == "flannel" ? 0x221e22 : top == "work" || top == "coverall" ? 0xdcdad2 : shade(tc, 0.62f));
    if (top != "coverall") s += piece("leg_" + LEGS_ID[clampI(k[LK_LEGS], 0, LEGS_ID.length() - 1)] + T, lc, k[LK_LEGS] == 1 ? shade(lc, 1.45f) : shade(lc, 0.72f));
    uint sc = pickC(CLOTH, k[LK_SHOESC]); s += piece("shoe_" + SHOES_ID[clampI(k[LK_SHOES], 0, SHOES_ID.length() - 1)], sc, k[LK_SHOES] == 1 ? 0xe4e4e0 : shade(sc, 0.55f));
    uint cc = pickC(CLOTH, k[LK_HATC]); if (hat != "") s += piece("hat_" + hat, cc, hat == "trucker" ? 0xe6e4dc : shade(cc, 0.55f));
    uint ec = pickC(CLOTH, k[LK_EYESC]); if (eyes != "") s += piece("eyes_" + eyes, ec, ec);
    uint gc = pickC(CLOTH, k[LK_GLOVESC]); if ((k[LK_GLOVES] & 1) != 0) s += piece("gloves", gc, shade(gc, 0.6f)); if ((k[LK_GLOVES] & 2) != 0) s += piece("watch", 0x2a2a2c, 0xc8cacc);
    if ((k[LK_CARRY] & 1) != 0) s += piece("belt" + T, 0x6e4826, 0x96683a); if ((k[LK_CARRY] & 2) != 0) s += piece("pack" + T, 0x3c5a46, 0x283c30);
    return s;
}
uint mixC(uint a, uint b, float k) { uint o = 0; for (int i = 16; i >= 0; i -= 8) o |= uint(lerp(float((a >> i) & 255), float((b >> i) & 255), k)) << i; return o; }
void sendLook() { if (packKind < 0 && (lk[LK_CARRY] & 2) != 0) { lk[LK_CARRY] &= 1; if (screen == SCR_WARD) tell("Backpacks are sold at sports and hardware stores", true); } game.setPersonLook(lookText(lk)); lookSent = true; }
void saveLook(LocalStorageClass@ d) { for (int i = 0; i < LK_N; i++) d.setInt("look_" + LK_KEY[i], lk[i]); }
void loadLook(LocalStorageClass@ d) { if (d.exists("look_skin")) for (int i = 0; i < LK_N; i++) if (d.exists("look_" + LK_KEY[i])) lk[i] = d.getInt("look_" + LK_KEY[i]); lookSent = false; }

// ---------------------------------------------------------------- hands

int boardWas = 0; string toolMesh = "", handMesh = ""; float bodyGlow = 0.f; vector3 pickFrom; float pickAt = -9.f;
/// Where the thing you hold is: close to the chest, however big it is
vector3 holdSpot(ItemClass@ a, float &out side, float &out deep)
{
    vector3 h = heldHalf(a); bool w = isWheel(info(a).kind); side = w ? h.z : h.x; deep = w ? h.x : h.z;
    return pos + fwd * (0.31f + deep + hOut) + vector3(0, 1.06f, 0);
}
/// Not further than an arm can go, and not into the floor
vector3 inReach(vector3 p, float most = 0.78f)
{
    vector3 d = p - pos; float y = clamp(d.y, 0.16f, 2.05f); d.y = 0; float l = d.length(); if (l > most) d = d * (most / l); if (l < 0.30f) d = fwd * 0.45f; return pos + d + vector3(0, y, 0);
}
void personFrame(float dt)
{
    if (!lookSent) sendLook();
    int b = game.getPersonBoarding();
    if (b != boardWas)
    {
        BeamClass@ t = workTruck(); bool door = @t == null || !hasFrame(t) || rigOf(t).has(S_DOOR_L);
        if (door && (b == 2 || b == 5)) play("door_open", pos + vector3(0, 1, 0), 0.8f);
        if (door && (boardWas == 4 || boardWas == 7)) play("door_shut", pos + vector3(0, 1, 0), 0.8f);
        boardingDoor(t, b); boardWas = b;
    }
    // lamps nearby
    float dark = darkness(), want = 0.03f * dark; if (@homeIn != null && homeIn.has(pos)) want = homeIn.light ? 0.06f + 0.42f * dark : 0.f; else if (inGarage(pos)) want = shopLight ? 0.05f + 0.40f * dark : 0.f; else if (yardLight && flat(pos, garagePoint(18.f, 0)) < 13.f) want = 0.22f * dark; if (torchOn) want += 0.05f * dark;
    bodyGlow += (want - bodyGlow) * clamp(dt * 6.f, 0.f, 1.f); game.setPersonGlow(bodyGlow);
    // what is in the right hand
    bool busy = @me != null || b != 0; string m = busy || carryId >= 0 ? "" : @thePhone != null && thePhone.isOut() ? "rigit_tool_phone.mesh" : handMesh != "" ? handMesh : tool == T_WRENCH ? "rigit_tool_wrench.mesh" : tool == T_HEX ? "rigit_tool_hex.mesh" : tool == T_SPRAY ? "rigit_tool_spray.mesh" : tool == T_BRUSH ? "rigit_tool_brush.mesh" : gearMesh() != "" ? gearMesh() : torchOn ? "rigit_tool_light.mesh" : "";
    if (m != toolMesh) { toolMesh = m; game.setPersonTool(m); }
    if (busy) return;
    vector3 right(-fwd.z, 0, fwd.x);
    ItemClass@ c = carried();
    if (@c != null)
    {
        if (heavyKind(info(c).kind)) return;
        if (isStand(c)) { vector3 m = c.getPosition() + c.getRotation() * vector3(0.42f, 0.36f, 0); m = inReach(m); game.personReach(1, m - right * 0.13f, m + right * 0.13f, 3); return; }
        float side, deep; vector3 at = holdSpot(c, side, deep), h = heldHalf(c); float s = side < 0.32f ? side : 0.27f; vector3 low = side < 0.32f ? vector3(0, -0.02f, 0) : vector3(0, -h.y + 0.02f, 0), near = fwd * (side < 0.32f ? -deep * 0.25f : -deep + 0.06f);
        vector3 g = at + near + low; if (hOut > 0.02f) g = inReach(g, 0.62f); game.personReach(offId == "pour" && eDown ? 6 : 1, g - right * s, g + right * s, 3); return;
    }
    vector3 look_ = game.getCameraDirection(); vector3 ahead = pos + fwd * 0.62f + vector3(0, clamp(1.28f + look_.y * 1.1f, 0.35f, 1.95f), 0);
    if (tool == T_WRENCH && holdId != "" && holdTime > 0.f && @aim != null) { vector3 p = inReach(pickPos); game.personReach(2, p - right * 0.20f + vector3(0, 0.06f, 0), p, 3); }
    else if (tool == T_SPRAY && offId == "spray" && eDown) game.personReach(3, ahead, ahead, 2);
    else if (tool == T_BRUSH && offId == "scrub" && eDown) game.personReach(4, ahead, ahead, 2);
    else if (torchOn && tool == T_NONE) { vector3 p = pos + fwd * 0.34f + right * 0.22f + vector3(0, 1.20f + look_.y * 0.25f, 0); game.personReach(5, p, p, 2); }
}
