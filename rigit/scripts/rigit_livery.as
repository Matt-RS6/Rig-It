// Rig It: the livery shop. Drive in, put decals on the truck, pay, drive out. Included by rigit_game.as.
//
// A livery is a list of decals in the truck's own coordinates, saved as one line of text. Every part carries the text of
// the livery it was given (Rig.deco by slot, Item.deco for loose ones), so a door keeps its half of a logo wherever it
// goes. The engine cuts the pictures to the panels, see source/main/gfx/DecalSkin.h. The decals themselves come from
// tools/decals.py (DK_, DL_ and GL_ lists), the building from tools/build_livery.py, its places from tools/world/livery_site.py.

#include "rigit_decal_defs.as"       // (generated)
#include "rigit_part_corner.as"      // (generated)
#include "rigit_livery_places.as"    // (generated)

const int SCR_LIVERY = 20, LV_MAX = 40, LV_TEXT = -1;
const int LF_LEFT = 0, LF_RIGHT = 1, LF_TOP = 2, LF_FRONT = 3, LF_REAR = 4;
const array<vector3> LF_A = {vector3(1,0,0), vector3(-1,0,0), vector3(0,0,1), vector3(0,0,1), vector3(0,0,-1)}, LF_B = {vector3(0,1,0), vector3(0,1,0), vector3(1,0,0), vector3(0,1,0), vector3(0,1,0)}, LF_N = {vector3(0,0,1), vector3(0,0,-1), vector3(0,1,0), vector3(-1,0,0), vector3(1,0,0)};   // as in DecalSkin.cpp: right, up, towards you
const array<string> LF_NAME = {"Left side", "Right side", "Top", "Front", "Rear"};

class Decal
{
    int kind = 0, face = 0, font = 0, edge = 0;                              // kind: a line of DK_ID, or lettering; edge: 0 none, 1 outline, 2 shadow
    float a = 0.f, b = 0.f, d = 0.9f, turn = 0.f, h = 0.4f, wide = 1.f;      // middle (to the right, up, outwards), degrees, height, stretch
    bool mirror = true, flip = false, slant = false; string text = ""; array<color> col = {color(1,1,1,1), color(1,1,1,1), color(1,1,1,1)};
    bool reads() const { return kind == LV_TEXT || DK_READS[kind]; }         // looks the same way round on both sides
    int colors() const { return kind == LV_TEXT ? (edge == 0 ? 1 : 2) : DK_COLORS[kind]; }
    float ratio() const { return kind == LV_TEXT ? lvTextWidth(text, font) : DK_ASPECT[kind]; }
    float width() const { return h * ratio() * wide; }
    string title() const { return kind == LV_TEXT ? "\"" + text + "\"" : DK_TITLE[kind]; }
}

// ---------------------------------------------------------------- as text

string lvHex(color c) { return formatInt(int(clamp(c.r,0,1)*255.f+0.5f)*65536 + int(clamp(c.g,0,1)*255.f+0.5f)*256 + int(clamp(c.b,0,1)*255.f+0.5f), "0h", 6); }
color lvUnhex(string s) { return rgb(int(parseInt(s, 16))); }
string lvMm(float v) { return formatInt(int(floor(v * 1000.f + 0.5f))); }
string lvPack(array<Decal@>@ L, int frame)
{
    if (L.length() == 0) return ""; string s = "1," + frame;
    for (uint i = 0; i < L.length(); i++)
    {
        Decal@ d = L[i]; int flags = (d.mirror ? 1 : 0) + (d.flip ? 2 : 0) + (d.slant ? 4 : 0) + d.edge * 8;
        s += ";" + (d.kind == LV_TEXT ? "text" : DK_ID[d.kind]) + "," + d.face + "," + lvMm(d.a) + "," + lvMm(d.b) + "," + lvMm(d.d) + "," + int(floor(d.turn * 10.f + 0.5f)) + "," + lvMm(d.h) + "," + int(d.wide * 100.f + 0.5f) + "," + flags;
        for (int k = 0; k < d.colors(); k++) s += "," + lvHex(d.col[k]);
        if (d.kind == LV_TEXT) s += "," + d.font + "," + d.text;
    }
    return s;
}
int lvFrame(string s) { array<string>@ f = s.substr(0, 8).split(";")[0].split(","); return f.length() > 1 ? int(parseInt(f[1])) : 1; }
array<Decal@> lvUnpack(string s)
{
    array<Decal@> L; if (s == "") return L; array<string>@ p = s.split(";"); if (p[0].findFirst("1,") != 0) return L;
    for (uint i = 1; i < p.length() && L.length() < uint(LV_MAX); i++)
    {
        array<string>@ f = p[i].split(","); if (f.length() < 10) continue; Decal d; d.kind = f[0] == "text" ? LV_TEXT : DK_ID.find(f[0]); if (d.kind < 0 && f[0] != "text") continue;
        d.face = int(clamp(float(parseInt(f[1])), 0, 4)); d.a = parseInt(f[2]) * 0.001f; d.b = parseInt(f[3]) * 0.001f; d.d = parseInt(f[4]) * 0.001f; d.turn = parseInt(f[5]) * 0.1f; d.h = clamp(parseInt(f[6]) * 0.001f, 0.005f, 4.f); d.wide = clamp(parseInt(f[7]) * 0.01f, 0.05f, 40.f);
        int g = int(parseInt(f[8])); d.mirror = (g & 1) != 0; d.flip = (g & 2) != 0; d.slant = (g & 4) != 0; d.edge = (g >> 3) & 3; int n = d.colors(); if (int(f.length()) < 9 + n) continue;
        for (int k = 0; k < n; k++) d.col[k] = lvUnhex(f[9 + k]);
        if (d.kind == LV_TEXT) { if (int(f.length()) < 11 + n) continue; d.font = int(clamp(float(parseInt(f[9 + n])), 0, 2)); d.text = f[10 + n]; if (d.text == "") continue; }
        L.insertLast(@d);
    }
    return L;
}

// ---------------------------------------------------------------- as pictures on the sheet, for the engine

const float LV_SPACE = 0.34f, LV_LEAN = 0.2f;
float lvTextWidth(string s, int font)
{
    float w = 0.f; int n = GL_CHARS.length();
    for (uint i = 0; i < s.length(); i++) { int g = GL_CHARS.findFirst(s.substr(i, 1)); w += g < 0 ? LV_SPACE : GL_W[font * n + g] + GL_GAP[font]; }
    return w - GL_GAP[font] < 0.1f ? 0.1f : w - GL_GAP[font];
}
/// One picture: corner box in the decal (0..1 of its size), measured from its middle
void lvQuad(array<float>@ o, int face, float ca, float cb, float ux, float uy, float vx, float vy, float x0, float y0, float x1, float y1, float lean, array<float>@ uv, uint at, color c, float lo, float hi)
{
    float mx = (x0 + x1) * 0.5f - 0.5f, my = (y0 + y1) * 0.5f - 0.5f, hx = (x1 - x0) * 0.5f, hy = (y1 - y0) * 0.5f; mx += my * lean;
    o.insertLast(float(face)); o.insertLast(ca + ux * mx + vx * my); o.insertLast(cb + uy * mx + vy * my); o.insertLast(ux * hx); o.insertLast(uy * hx); o.insertLast(vx * hy + ux * lean * hy); o.insertLast(vy * hy + uy * lean * hy);
    for (uint k = 0; k < 4; k++) o.insertLast(uv[at + k]);
    o.insertLast(c.r); o.insertLast(c.g); o.insertLast(c.b); o.insertLast(lo); o.insertLast(hi);
}
void lvLetters(array<float>@ o, Decal@ d, int face, float ca, float cb, float ux, float uy, float vx, float vy, float dx, float dy, color c, float lo, float hi)
{
    float x = 0.f, w = d.ratio(), lean = d.slant ? LV_LEAN / w : 0.f; int n = GL_CHARS.length();
    for (uint i = 0; i < d.text.length(); i++)
    {
        int g = GL_CHARS.findFirst(d.text.substr(i, 1)); if (g < 0) { x += LV_SPACE; continue; } g += d.font * n;
        lvQuad(o, face, ca, cb, ux, uy, vx, vy, (x - GL_EDGE + dx) / w, GL_Y[g*2] + dy, (x + GL_W[g] + GL_EDGE + dx) / w, GL_Y[g*2+1] + dy, lean, GL_UV, g * 4, c, lo, hi); x += GL_W[g] + GL_GAP[d.font];
    }
}
void lvStick(array<float>@ o, Decal@ d, int face, float a, float b, float turn, bool flip)
{
    float t = turn * 0.0174533f, W = d.width(), ux = cos(t) * W, uy = sin(t) * W, vx = -sin(t) * d.h, vy = cos(t) * d.h, lo, hi; if (flip) { ux = -ux; uy = -uy; }
    // how deep it goes: a side picture stops short of the other wall of the bed, one from above covers hood and roof but not the bed floor
    if (face == LF_TOP) { lo = (d.d < 1.f ? d.d : 1.f) - 0.22f; hi = 99.f; } else { float k = face < 2 ? 0.36f : 0.5f; lo = d.d - k; hi = d.d + k; }
    if (d.kind == LV_TEXT)
    {
        float e = 0.055f; if (d.edge == 1) for (int i = 0; i < 8; i++) lvLetters(o, d, face, a, b, ux, uy, vx, vy, cos(i * 0.785398f) * e / d.wide, sin(i * 0.785398f) * e, d.col[1], lo, hi);
        if (d.edge == 2) lvLetters(o, d, face, a, b, ux, uy, vx, vy, 0.07f / d.wide, -0.07f, d.col[1], lo, hi);
        lvLetters(o, d, face, a, b, ux, uy, vx, vy, 0, 0, d.col[0], lo, hi); return;
    }
    for (int i = DL_FIRST[d.kind]; i < DL_FIRST[d.kind] + DL_COUNT[d.kind]; i++) lvQuad(o, face, a, b, ux, uy, vx, vy, DL_BOX[i*4], DL_BOX[i*4+1], DL_BOX[i*4+2], DL_BOX[i*4+3], 0.f, DL_UV, i * 4, d.col[DL_ROLE[i]], lo, hi);
}
bool lvHasTwin(Decal@ d) { return d.mirror && (d.face < 2 || abs(d.a) > 0.02f); }
array<float>@ lvNumbers(array<Decal@>@ L)
{
    array<float> o; o.reserve(L.length() * 64);
    for (uint i = 0; i < L.length(); i++) { Decal@ d = L[i]; lvStick(o, d, d.face, d.a, d.b, d.turn, d.flip); if (lvHasTwin(d)) lvStick(o, d, d.face < 2 ? 1 - d.face : d.face, -d.a, d.b, -d.turn, d.reads() ? d.flip : !d.flip); }
    return o;
}
array<string> lvSeen; array<array<float>@> lvSeenN;                          // the last few liveries, worked out
array<float>@ lvNumbersOf(string s)
{
    int i = lvSeen.find(s); if (i >= 0) return lvSeenN[i]; if (lvSeen.length() > 15) { lvSeen.removeAt(0); lvSeenN.removeAt(0); }
    array<float>@ n = lvNumbers(lvUnpack(s)); lvSeen.insertLast(s); lvSeenN.insertLast(n); return n;
}

// ---------------------------------------------------------------- on the truck and on loose parts

bool lvPanel(int s) { return SL_GROUP[s] <= 2 && SL_MESH[s] != ""; }          // cab, beds, body
float lvTail(int frame) { return 3.94f + 0.48f * frame; }
void lvStickTo(Rig@ r, BeamClass@ t, int s, array<float>@ n, int frame)
{
    vector3 off(SL_TAIL[s] ? lvTail(frame) : 0.f, 0, 0); array<string>@ m = SL_MESH[s].split(" ");
    for (uint i = 0; i < m.length(); i++) t.setPartDecals(swap(swap(m[i], "@", r.kind[s]), "#", "" + r.frame) + ".mesh", n, off, r.dirt[s]);
}
/// Decals from the list of parts onto the vehicle (after building it)
void lvDress(Rig@ r, BeamClass@ t) { for (uint s = 0; s < NS; s++) if (r.has(s) && lvPanel(s) && r.deco[s] != "") lvStickTo(r, t, s, lvNumbersOf(r.deco[s]), lvFrame(r.deco[s])); }
void lvDressItem(ItemClass@ a, string deco)
{
    Item@ it = info(a); it.deco = deco; int k = kindOf(it.kind), c = KC_ID.find(it.kind); if (deco == "" || k < 0 || c < 0) return;
    a.setDecals(lvNumbersOf(deco), KC_LO[c] + vector3(SL_TAIL[KD_FIT[k][0]] ? lvTail(lvFrame(deco)) : 0.f, 0, 0), it.dirt);
}

// ---- saving: every different text once, parts and items refer to it by number ----
array<string> lvPool;
int lvPoolAt(string s) { if (s == "") return -1; int i = lvPool.find(s); if (i < 0) { i = lvPool.length(); lvPool.insertLast(s); } return i; }
void lvSave(LocalStorageClass@ o)                                            // the items in between: lvPoolAt()
{
    string on = ""; for (uint s = 0; s < NS; s++) if (rig.has(s) && rig.deco[s] != "") on += (on == "" ? "" : " ") + SL_ID[s] + ":" + lvPoolAt(rig.deco[s]);
    o.setString("decoOn", on == "" ? "none" : on); o.setInt("decoN", lvPool.length()); for (uint i = 0; i < lvPool.length(); i++) o.setString("deco" + i, lvPool[i]);
}
void lvLoad(LocalStorageClass@ o)
{
    lvPool.resize(0); if (!o.exists("decoN")) return; int n = o.getInt("decoN"); for (int i = 0; i < n; i++) lvPool.insertLast(o.getString("deco" + i));
    array<string>@ on = o.getString("decoOn").split(" ");
    for (uint i = 0; i < on.length(); i++) { array<string>@ f = on[i].split(":"); if (f.length() < 2) continue; int s = slotOf(f[0]), k = int(parseInt(f[1])); if (s >= 0 && k >= 0 && k < n) rig.deco[s] = lvPool[k]; }
}
string lvPooled(int i) { return i >= 0 && i < int(lvPool.length()) ? lvPool[i] : ""; }

// ---------------------------------------------------------------- the shop

array<vector3> lvShop; array<float> lvYaw; array<int> lvLamp;
const vector3 LV_ROOM(7.3f, 5.2f, 6.4f), LV_STAND(-5.4f, 0, 2.6f);           // how far the camera may go, where you wait
void lvReset(string map)
{
    lvLamp.resize(0); lvSeen.resize(0); lvSeenN.resize(0); lvShop.resize(0); lvYaw.resize(0); @lvRig = null; lvTruck = -1;
    if (map == "Calder County") { lvShop = LV_SHOP; lvYaw = LV_YAW; }
    if (map == "Rig It Test Level") { lvShop.insertLast(vector3(517, 0.02f, 500)); lvYaw.insertLast(0.f); }
}
int lvNear(vector3 p, float range) { int b = -1; for (uint i = 0; i < lvShop.length(); i++) { float d = flat(p, lvShop[i]); if (d < range) { range = d; b = i; } } return b; }
vector3 lvLocal(int i, vector3 p) { float a = lvYaw[i] * 0.0174533f; vector3 d = p - lvShop[i]; return vector3(d.x*cos(a) - d.z*sin(a), d.y, d.x*sin(a) + d.z*cos(a)); }
vector3 lvPoint(int i, vector3 l) { float a = lvYaw[i] * 0.0174533f; return lvShop[i] + vector3(l.x*cos(a) + l.z*sin(a), l.y, -l.x*sin(a) + l.z*cos(a)); }
/// The lamps over the bay, for the truck under them; one set, hung in whichever shop you are near
void lvLights()
{
    int i = lvNear(pos, 160.f); if (i < 0) return;
    if (lvLamp.length() == 0) for (int k = 0; k < 4; k++) lvLamp.insertLast(game.addLamp(lvShop[i], color(0.5f, 0.49f, 0.47f, 1), 13.f));
    float w = 0.30f + 0.32f * darkness();
    for (int k = 0; k < 4; k++) { game.aimLamp(lvLamp[k], lvPoint(i, vector3(k < 2 ? -3.4f : 3.4f, 4.9f, k % 2 == 0 ? -3.6f : 3.6f)), vector3(0, 0, 0)); game.tintLamp(lvLamp[k], color(w, w * 0.98f, w * 0.93f, 1)); }
}
/// The truck standing in the bay, if one is
BeamClass@ lvInBay(int i)
{
    for (uint k = 0; k < actors.length(); k++)
    {
        BeamClass@ t = actors[k]; if (flat(t.getVehiclePosition(), lvShop[i]) > 9.f || !isKind(t, "rigit_pickup") || !hasFrame(t) || (story && t.getInstanceId() != truckId)) continue;
        vector3 l = lvLocal(i, fromTruck(t, vector3(rigOf(t).tail() * 0.5f - 0.2f, 0, 0))); if (abs(l.x) < 3.6f && abs(l.z) < 2.4f) return t;
    }
    return null;
}
void lvOffer()
{
    int i = lvNear(pos, 45.f); if (i < 0 || screen != SCR_NONE) return; BeamClass@ t = lvInBay(i);
    if (@me != null)
    {
        if (@coupled(me) != null) { if (flat(pos, lvShop[i]) < 26.f && offId == "") sideHint = "Drop the trailer first, the bay is for the truck alone"; return; }
        if (@t == null || t.getInstanceId() != me.getInstanceId()) { if (isKind(me, "rigit_pickup") && flat(pos, lvShop[i]) < 32.f && me.getSpeed() < 9.f && offId == "") sideHint = "Calder Graphics: drive into the bay for decals and paint"; return; }
        if (me.getSpeed() > 0.6f) sideHint = "Stop here"; else offer("livery", "Decals and paint", 0.1f); return;
    }
    vector3 l = lvLocal(i, pos); if (abs(l.x) > 8.f || abs(l.z) > 7.f || carryId >= 0 || tool != T_NONE) return;
    if (@t != null) offer("livery", "Decals and paint for the truck", 0.6f); else if (offId == "") sideHint = "Bring your truck in for decals and paint";
}
bool lvAction(string id) { if (id != "livery") return false; int i = lvNear(pos, 45.f); if (i >= 0) { BeamClass@ t = lvInBay(i); if (@t != null) lvOpen(i, t); } return true; }

// ---------------------------------------------------------------- the editor

int lvAt = -1, lvTruck = -1, lvSel = -1; Rig@ lvRig = null; array<Decal@> lv; bool lvDirty = false; string lvLast = "", lvFirst = ""; array<string> lvUndo;
array<string> lvWasDeco; array<color> lvWas1, lvWas2; bool lvPaint = false; color lvC1, lvC2;       // to put back if you change your mind
float lvTurn = 0.f, lvTilt = 0.2f, lvDist = 6.f, lvTurnTo = 0.f, lvTiltTo = 0.2f, lvDistTo = 6.f; vector3 lvFocus; float lvAim = 0.f; vector3 lvEye, lvMid;
int lvGroup = 0, lvAsk = 0, lvGrip = 0, lvSlot = 0, lvTyping = 0; bool lvHeld = false, lvFine = false; float lvScroll = 0.f, lvScrollTo = 0.f, lvRows = 0.f; string lvText = "YOUR NAME", lvName = "", lvBar = ""; int lvFont = 0;
vector2 lvGrabAt; float lvGrabH = 0.f, lvGrabW = 0.f, lvGrabT = 0.f; Ogre::TexturePtr lvTex; array<array<float>@> lvHit;
const int LA_NONE = 0, LA_KEEP = 1, LA_LEAVE = 2, LA_DESIGNS = 3, LA_CLEAR = 4;
const int LG_NONE = 0, LG_MOVE = 1, LG_LOOK = 2, LG_SIZE = 3, LG_TURN = 4, LG_WIDE = 5, LG_PAN = 6;
const array<color> LV_SWATCH = {rgb(0xf2efe6), rgb(0xc9ccce), rgb(0x8b9094), rgb(0x4a4e52), rgb(0x16181b), rgb(0x3d2a1c), rgb(0x8a6a42), rgb(0xd8c39a), rgb(0x7d1a1c), rgb(0xc22a22), rgb(0xe8641c), rgb(0xf4a01f), rgb(0xf4c81f), rgb(0xf3e58a), rgb(0xb7c93a), rgb(0x5f9a3a),
    rgb(0x1f5a36), rgb(0x173a2a), rgb(0x1f8f8a), rgb(0x7fc9bf), rgb(0x62b0c8), rgb(0x2458a6), rgb(0x14284e), rgb(0x3b3f8f), rgb(0x7a3f98), rgb(0x4a1f4f), rgb(0xc2407c), rgb(0xf0a3b4)};
const float LV_FEE = 30.f, LV_EACH = 10.f, LV_RESPRAY = 80.f, LV_PATCH = 12.f;

string lvState() { return lvPack(lv, lvRig.frame) + "|" + (lvPaint ? lvHex(lvC1) + "," + lvHex(lvC2) : "-"); }
void lvSetState(string s)
{
    int e = s.findLast("|"); lv = lvUnpack(s.substr(0, e)); string p = s.substr(e + 1); lvPaint = p != "-";
    if (lvPaint) { array<string>@ f = p.split(","); lvC1 = lvUnhex(f[0]); lvC2 = lvUnhex(f[1]); } else { lvC1 = lvWas1[S_CAB]; lvC2 = lvWas2[S_CAB]; } if (lvSel >= int(lv.length())) lvSel = -1; lvHeld = false; lvDirty = true;
}
/// Fit an old livery to another length of frame: what sat on the bed goes with the bed
array<Decal@> lvRefit(string s, int frame)
{
    array<Decal@> L = lvUnpack(s); float by = lvTail(frame) - lvTail(lvFrame(s)); if (s == "" || by == 0.f) return L; float from = lvTail(lvFrame(s)) - 1.75f;
    for (uint i = 0; i < L.length(); i++) { Decal@ d = L[i]; if (d.face == LF_LEFT && d.a > from) d.a += by; if (d.face == LF_RIGHT && d.a < -from) d.a -= by; if (d.face == LF_TOP && d.b > from) d.b += by; if (d.face == LF_REAR && d.d > from) d.d += by; }
    return L;
}
/// What most of the truck wears
string lvMain(Rig@ r)
{
    string best = ""; int most = 0; for (uint i = 0; i < NS; i++) { if (!r.has(i) || !lvPanel(i) || r.deco[i] == "") continue; int n = 0; for (uint k = 0; k < NS; k++) if (r.has(k) && r.deco[k] == r.deco[i]) n++; if (n > most) { most = n; best = r.deco[i]; } } return best;
}
int lvMissing = 0;                                                            // painted panels that don't wear it: bought or swapped since
int lvBare() { return lvMissing; }
void lvCountBare() { lvMissing = 0; string m = lvMain(lvRig); if (m != "") for (uint s = 0; s < NS; s++) if (lvRig.has(s) && lvPanel(s) && s != uint(S_SEAT) && lvRig.deco[s] != m && SL_ID[s].findFirst("bumper") != 0) lvMissing++; }
void lvOpen(int i, BeamClass@ t)
{
    lvAt = i; lvTruck = t.getInstanceId(); @lvRig = rigOf(t); lvTex = loadTex("rigit_decals.dds"); lvWasDeco = lvRig.deco; lvWas1 = lvRig.c1; lvWas2 = lvRig.c2; lvC1 = lvRig.c1[S_CAB]; lvC2 = lvRig.c2[S_CAB]; lvPaint = false;
    lv = lvRefit(lvMain(lvRig), lvRig.frame); lvUndo.resize(0); lvSel = -1; lvHeld = false; lvGrip = lvAsk = lvTyping = 0; lvScroll = lvScrollTo = 0.f; lvLast = lvFirst = lvState(); lvLoadDesigns(); lvCountBare();
    lvTurnTo = 0.55f; lvTurn = 1.0f; lvTilt = lvTiltTo = 0.20f; lvDist = 7.f; lvDistTo = 5.7f; lvAim = 0.f; lvFocus = lvMiddle();
    t.setParkingBrake(true); if (@me != null) game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}});
    openScreen(SCR_LIVERY); lvDirty = true; play("click"); game.log("[RigIt] livery shop " + i + ", " + lv.length() + " decals on");
}
void lvClose(bool keep)
{
    BeamClass@ t = actorById(lvTruck); if (lvHeld) { lvHeld = false; if (lvSel >= 0) lv.removeAt(lvSel); }
    if (keep) { string s = lvPack(lv, lvRig.frame); for (uint i = 0; i < NS; i++) lvRig.deco[i] = lvRig.has(i) && lvPanel(i) ? s : ""; if (lvPaint) lvRig.paintAll(lvC1, lvC2); }
    else { lvRig.deco = lvWasDeco; lvRig.c1 = lvWas1; lvRig.c2 = lvWas2; }
    if (@t != null) { array<float> none; for (uint s = 0; s < NS; s++) if (lvRig.has(s) && lvPanel(s)) lvStickTo(lvRig, t, s, none, lvRig.frame); paintRig(lvRig, t); lvDress(lvRig, t); }
    closeScreen(); lvGrip = lvAsk = lvTyping = 0; saveSoon();
}
float lvPrice()
{
    if (lvState() == lvFirst) return 0.f; array<string>@ a = lvFirst.substr(0, lvFirst.findLast("|")).split(";"), b = lvPack(lv, lvRig.frame).split(";"); int fresh = 0;
    for (uint i = 1; i < b.length(); i++) { int k = a.find(b[i]); if (k > 0) a.removeAt(k); else fresh++; }
    return (b.length() != a.length() || fresh > 0 || a.length() > 1 ? LV_FEE : 0.f) + fresh * LV_EACH + (lvPaint ? LV_RESPRAY : 0.f);
}

// ---- where things are ----
vector3 lvMiddle() { return vector3(lvRig.tail() * 0.5f - 0.35f, 0.92f, 0); }
vector3 lvOn(int f, float a, float b, float d) { return LF_A[f] * a + LF_B[f] * b + LF_N[f] * d; }
vector3 lvCentre(Decal@ d) { return lvOn(d.face, d.a, d.b, d.d); }
float lvUsual(Decal@ d, int f) { return f == LF_TOP && !d.reads() ? 90.f : 0.f; }            // stripes run front to back on the hood and the roof
void lvToFace(Decal@ d, int f)
{
    if (f == d.face) return; float off = d.turn - lvUsual(d, d.face); if ((f == LF_RIGHT) != (d.face == LF_RIGHT)) { off = -off; if (!d.reads()) d.flip = !d.flip; }
    d.turn = lvUsual(d, f) + off; d.face = f;
}
/// The same picture, taken hold of by its twin on the other side
void lvSwapTwin(Decal@ d) { if (d.face < 2) d.face = 1 - d.face; d.a = -d.a; d.turn = -d.turn; if (!d.reads()) d.flip = !d.flip; }
vector2 lvInside(Decal@ d, float a, float b, bool twin)                                          // where a point is in the picture, -0.5..0.5
{
    float ca = twin ? -d.a : d.a, t = (twin ? -d.turn : d.turn) * 0.0174533f, x = a - ca, y = b - d.b; return vector2((x * cos(t) + y * sin(t)) / d.width(), (-x * sin(t) + y * cos(t)) / d.h);
}
bool lvCovers(Decal@ d, int f, float a, float b, bool twin) { if ((twin && d.face < 2 ? 1 - d.face : d.face) != f) return false; vector2 p = lvInside(d, a, b, twin); float mx = 0.5f + 0.02f / d.width(), my = 0.5f + 0.02f / d.h; return abs(p.x) < mx && abs(p.y) < my; }
bool lvMouse(BeamClass@ t, int f, float d, float &out a, float &out b)                           // the mouse on the plane of a face
{
    vector3 o = toTruck(t, lvEye), e = toTruck(t, lvEye + game.getScreenRay(MP)) - o; float k = e.dotProduct(LF_N[f]); if (k > -0.03f) return false;
    vector3 p = o + e * ((d - o.dotProduct(LF_N[f])) / k); a = p.dotProduct(LF_A[f]); b = p.dotProduct(LF_B[f]); return true;
}
bool lvScreen(BeamClass@ t, vector3 l, vector2 &out s) { return game.getScreenPosFromWorldPos(fromTruck(t, l), s); }

// ---- the camera ----
void lvCamera(BeamClass@ t)
{
    float k = clamp(frameTime * 9.f, 0.f, 1.f); lvTurn += (lvTurnTo - lvTurn) * k; lvTilt += (lvTiltTo - lvTilt) * k; lvDist += (lvDistTo - lvDist) * k;
    float want = clamp((5.2f - lvDist) / 2.4f, 0.f, 1.f); lvAim += (want - lvAim) * k; vector3 aim = lvMiddle() * (1.f - lvAim) + lvFocus * lvAim; lvMid = lvMid.length() < 0.01f ? aim : lvMid + (aim - lvMid) * k;
    vector3 off(-sin(lvTurn) * cos(lvTilt), sin(lvTilt), cos(lvTurn) * cos(lvTilt)), w = fromTruck(t, lvMid), dir = (fromTruck(t, lvMid + off) - w).normalisedCopy(); float d = lvDist;
    vector3 a = lvLocal(lvAt, w), b = lvLocal(lvAt, w + dir) - a;                                // stay inside the bay
    if (b.x > 0.01f) d = lvLess(d, (LV_ROOM.x - a.x) / b.x); if (b.x < -0.01f) d = lvLess(d, (-LV_ROOM.x - a.x) / b.x); if (b.z > 0.01f) d = lvLess(d, (LV_ROOM.z - a.z) / b.z); if (b.z < -0.01f) d = lvLess(d, (-LV_ROOM.z - a.z) / b.z);
    if (b.y > 0.01f) d = lvLess(d, (LV_ROOM.y - a.y) / b.y); if (b.y < -0.01f) d = lvLess(d, (0.25f - a.y) / b.y); if (d < 0.6f) d = 0.6f;
    lvEye = w + dir * d; vector3 x = cross(vector3(0, 1, 0), dir).normalisedCopy(); game.setCameraPosition(lvEye); game.setCameraOrientation(quaternion(x, cross(dir, x), dir));
}
float lvLess(float a, float b) { return a < b ? a : b; }
void lvLook(int f)                                                                               // 0 left, 1 right, 2 top, 3 front, 4 rear
{
    array<float> T = {0.f, 3.14159f, 0.f, 1.5708f, -1.5708f}, H = {0.10f, 0.10f, 1.18f, 0.16f, 0.16f}, D = {5.9f, 5.9f, 5.2f, 5.6f, 5.6f}; float w = T[f]; while (w - lvTurnTo > 3.1416f) w -= 6.28318f; while (w - lvTurnTo < -3.1416f) w += 6.28318f; lvTurnTo = w; lvTiltTo = H[f]; lvDistTo = D[f];
}

// ---- typing ----
const array<int> LV_KEY = {KC_A, KC_B, KC_C, KC_D, KC_E, KC_F, KC_G, KC_H, KC_I, KC_J, KC_K, KC_L, KC_M, KC_N, KC_O, KC_P, KC_Q, KC_R, KC_S, KC_T, KC_U, KC_V, KC_W, KC_X, KC_Y, KC_Z, KC_0, KC_1, KC_2, KC_3, KC_4, KC_5, KC_6, KC_7, KC_8, KC_9, KC_MINUS, KC_PERIOD, KC_APOSTROPHE, KC_SLASH, KC_SPACE};
const string LV_CHAR = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-.'/ ";
bool lvShift() { return ImGui::IsKeyDown(KC_LSHIFT) || ImGui::IsKeyDown(KC_RSHIFT); }
bool lvCtrl() { return ImGui::IsKeyDown(KC_LCTRL) || ImGui::IsKeyDown(KC_RCTRL); }
string lvType(string s, uint most)
{
    if (ImGui::IsKeyPressed(KC_BACKSPACE, true) && s.length() > 0) return s.substr(0, s.length() - 1);
    for (uint i = 0; i < LV_KEY.length() && s.length() < most; i++) if (ImGui::IsKeyPressed(LV_KEY[i], true)) { string c = LV_CHAR.substr(i, 1); if (lvShift()) c = c == "7" ? "&" : c == "1" ? "!" : c == "3" ? "#" : c; if (c != " " || s != "") s += c; }
    return s;
}
bool lvField(int id, vector2 a, vector2 s, string v, string empty)                                 // click to type; the text itself is kept by the caller
{
    bool on = lvTyping == id; fillBox(a, s, rgb(0xf4f2ec), 6); edgeBox(a, s, on ? rgb(0xf5bd3a) : rgb(0x59636b), 6, on ? 3.f : 1.5f); if (over(a, s)) ImGui::SetMouseCursor(1);
    txt(F_BOLD, 24, a + vector2(14 * U, s.y * 0.5f - 14 * U), v == "" ? rgb(0x9aa2a8) : rgb(0x1f272c), v == "" && !on ? empty : v); if (on && int(now * 2.f) % 2 == 0) { float x = a.x + 15 * U + (v == "" ? 0.f : wide(F_BOLD, 24, v)); dl.AddLine(vector2(x, a.y + 9 * U), vector2(x, a.y + s.y - 9 * U), rgb(0x1f272c), 2 * U); }
    if (hit(a, s)) { lvTyping = id; return true; } return false;
}

// ---- small drawing tools ----
const color LV_INK = rgb(0x1b2025, 0.95f), LV_GOLD = rgb(0xf5bd3a), LV_DIM = rgb(0xa9b2ba), LV_BTN = rgb(0x39424b), LV_TEAL = rgb(0x1e8082);
/// A decal in a box on the screen, as big as fits
void lvThumb(Decal@ d, vector2 a, vector2 s)
{
    float r = d.ratio(); if (r > 6.f && d.kind != LV_TEXT) r = 6.f; vector2 z(s.x, s.x / r); if (z.y > s.y) z = vector2(s.y * r, s.y); vector2 o = a + (s - z) * 0.5f;
    if (d.kind == LV_TEXT)
    {
        int n = GL_CHARS.length(); float k = z.y;
        for (int pass = d.edge == 0 ? 1 : 0; pass < 2; pass++) for (int e = 0; e < (pass == 0 && d.edge == 1 ? 8 : 1); e++)
        {
            float x = 0.f; vector2 by = pass == 1 ? vector2(0, 0) : d.edge == 2 ? vector2(0.07f, 0.07f) * k : vector2(cos(e * 0.785398f), sin(e * 0.785398f)) * 0.055f * k;
            for (uint i = 0; i < d.text.length(); i++)
            {
                int g = GL_CHARS.findFirst(d.text.substr(i, 1)); if (g < 0) { x += LV_SPACE; continue; } g += d.font * n; vector2 p = o + vector2(x - GL_EDGE, 1.f - GL_Y[g*2+1]) * k + by; dl.AddImage(lvTex, p, p + vector2(GL_W[g] + 2.f * GL_EDGE, GL_Y[g*2+1] - GL_Y[g*2]) * k, vector2(GL_UV[g*4], GL_UV[g*4+1]), vector2(GL_UV[g*4+2], GL_UV[g*4+3]), d.col[1 - pass]); x += GL_W[g] + GL_GAP[d.font];
            }
        }
        return;
    }
    for (int i = DL_FIRST[d.kind]; i < DL_FIRST[d.kind] + DL_COUNT[d.kind]; i++)
        dl.AddImage(lvTex, o + vector2(DL_BOX[i*4] * z.x, (1.f - DL_BOX[i*4+3]) * z.y), o + vector2(DL_BOX[i*4+2] * z.x, (1.f - DL_BOX[i*4+1]) * z.y), vector2(DL_UV[i*4], DL_UV[i*4+1]), vector2(DL_UV[i*4+2], DL_UV[i*4+3]), d.col[DL_ROLE[i]]);
}
/// -1, or where along the slider (0..1) the mouse holds it
float lvSlider(vector2 a, float w, string name, string value, float v)
{
    txt(F_TEXT, 19, a, LV_DIM, name); txtRight(F_BOLD, 19, a + vector2(w, 0), color(1,1,1,1), value); vector2 p = a + vector2(0, 33 * U); v = clamp(v, 0.f, 1.f);
    fillBox(p, vector2(w, 6 * U), rgb(0x47525c), 3); fillBox(p, vector2(w * v, 6 * U), LV_GOLD, 3); dl.AddCircleFilled(p + vector2(w * v, 3 * U), 10 * U, color(1,1,1,1), 20); vector2 z = p - vector2(8, 14) * U, s(w + 16 * U, 34 * U); if (over(z, s)) overUi = true;
    return pressing && lvGrip == LG_NONE && lvOver(pressAt, z, s) ? clamp((MP.x - p.x) / w, 0.f, 1.f) : -1.f;
}
bool lvOver(vector2 p, vector2 a, vector2 s) { return p.x >= a.x && p.y >= a.y && p.x < a.x + s.x && p.y < a.y + s.y; }
bool lvTick(vector2 a, float w, string s, bool on)
{
    fillBox(a, vector2(26, 26) * U, on ? LV_GOLD : rgb(0x47525c), 5); if (on) { dl.AddLine(a + vector2(6, 13) * U, a + vector2(11, 19) * U, LV_INK, 3.5f * U); dl.AddLine(a + vector2(11, 19) * U, a + vector2(20, 7) * U, LV_INK, 3.5f * U); }
    txt(F_TEXT, 20, a + vector2(36, 2) * U, color(1,1,1,1), s); return hit(a, vector2(w, 28 * U));
}
bool lvSwatches(vector2 a, float w, color now_, color &out picked)                                 // 14 to a row
{
    float g = 5 * U, z = (w - 13 * g) / 14.f; bool got = false;
    for (uint i = 0; i < LV_SWATCH.length(); i++) { vector2 p = a + vector2((i % 14) * (z + g), (i / 14) * (z + g)); bool same = lvHex(now_) == lvHex(LV_SWATCH[i]); if (same) fillBox(p - vector2(3, 3) * U, vector2(z + 6 * U, z + 6 * U), color(1,1,1,1), 5); fillBox(p, vector2(z, z), LV_SWATCH[i], 4); if (hit(p, vector2(z, z))) { picked = LV_SWATCH[i]; got = true; } }
    return got;
}

// ---- the screen ----
const float LVL = 384.f, LVR = 372.f, LVB = 74.f;                                                  // widths of the two panels, height of the bar
Decal@ lvNew(int kind)
{
    Decal d; d.kind = kind; d.d = 0.95f; bool pale = @lvRig != null && lvC1.r * 0.3f + lvC1.g * 0.59f + lvC1.b * 0.11f > 0.55f; color dark = rgb(0x16181b), light = rgb(0xf2efe6);      // something you can see on this paint
    if (kind == LV_TEXT) { d.text = lvText; d.font = lvFont; d.h = 0.22f; d.col[0] = pale ? dark : light; d.col[1] = pale ? light : dark; return d; }
    d.h = DK_H[kind]; for (int k = 0; k < 3; k++) d.col[k] = rgb(DK_COL[kind * 3 + k]); if (DK_COLORS[kind] == 1 && (DK_COL[kind*3] == 0xf2efe6 || DK_COL[kind*3] == 0x16181b)) d.col[0] = pale ? dark : light; if (DK_GROUP[kind] == 1 || DK_ID[kind].findFirst("rac") == 0) d.wide = 6.2f / (d.h * d.ratio()); if (DK_ID[kind].findFirst("pin") == 0 && kind != DK_ID.find("pin_scroll")) d.wide = 3.f / (d.h * d.ratio()); return d;
}
void lvTake(Decal@ d) { if (int(lv.length()) >= LV_MAX) { tell("That's " + LV_MAX + " decals, the most a truck can wear", true); return; } if (lvHeld && lvSel >= 0) lv.removeAt(lvSel); lv.insertLast(d); lvSel = lv.length() - 1; lvHeld = true; lvGrabAt = vector2(0, 0); }
void lvDrop() { if (!lvHeld) return; lvHeld = false; lv.removeAt(lvSel); lvSel = -1; lvDirty = true; }
void lvRemove() { if (lvSel < 0) return; if (lvHeld) { lvDrop(); return; } lv.removeAt(lvSel); lvSel = -1; lvDirty = true; play("click"); }
void lvLayer(int by) { int j = lvSel + by; if (lvSel < 0 || lvHeld || j < 0 || j >= int(lv.length())) return; Decal@ a = lv[lvSel]; @lv[lvSel] = lv[j]; @lv[j] = a; lvSel = j; lvDirty = true; }
void lvCopy() { if (lvSel < 0 || lvHeld) return; Decal@ d = lvUnpack(lvPack(array<Decal@> = {lv[lvSel]}, 1))[0]; lvTake(d); }
void lvBack() { if (lvUndo.length() == 0) { tell("Nothing to undo"); return; } string s = lvUndo[lvUndo.length()-1]; lvUndo.removeLast(); lvSetState(s); lvLast = s; play("click"); }

void runLivery(float dt)
{
    if (!beginScreen(dt, false)) { endScreen(); return; } BeamClass@ t = actorById(lvTruck); if (@t == null || lvAt < 0 || @lvRig == null) { closeScreen(); endScreen(); return; }
    vector3 stand = lvPoint(lvAt, LV_STAND), look = lvShop[lvAt] - stand; game.setPersonPosition(stand); game.setPersonRotation(radian(atan2(look.z, look.x))); if (t.getSpeed() > 0.3f) t.setParkingBrake(true);
    lvCamera(t); color w(1,1,1,1); bool ask = lvAsk != LA_NONE; vector2 mouse = MP; bool wasClicked = clicked, wasReleased = released; if (ask) { MP = vector2(-1e4f, -1e4f); clicked = released = false; }        // a question on top takes the mouse

    vector2 rA(DS.x - LVR * U, 0); bool onPanel = MP.x < LVL * U || MP.x > rA.x || MP.y > DS.y - LVB * U; if (!ask) lvHands(t, onPanel); if (!ask && lvTyping == 0) lvKeys();
    if (lvTyping == 1) { string s = lvType(lvText, 24); if (s != lvText) { lvText = s; if (lvSel >= 0 && lv[lvSel].kind == LV_TEXT && s != "") { lv[lvSel].text = s; lvDirty = true; } } if (ImGui::IsKeyPressed(KC_RETURN, false) || ImGui::IsKeyPressed(KC_ESCAPE, false)) lvTyping = 0; }
    if (lvTyping == 1 && clicked && !lvOver(MP, vector2(0, 0), vector2(LVL * U, DS.y))) lvTyping = 0;
    if (lvSel >= 0 && !lvHeld) lvFrameOf(t, lv[lvSel]);
    if (!onPanel && !ask) lvTips();

    lvGallery(vector2(0, 0), vector2(LVL * U, DS.y)); lvLayers(rA, vector2(LVR * U, DS.y)); lvBottom(vector2(LVL * U, DS.y - LVB * U), vector2(rA.x - LVL * U, LVB * U));
    if (ask) { MP = mouse; clicked = wasClicked; released = wasReleased; dl.AddRectFilled(vector2(0, 0), DS, color(0, 0, 0, 0.55f)); lvQuestion(); }
    if (screen != SCR_LIVERY) { endScreen(); return; }

    if (lvDirty) { lvDirty = false; array<float>@ n = lvNumbers(lv); for (uint s = 0; s < NS; s++) if (lvRig.has(s) && lvPanel(s)) lvStickTo(lvRig, t, s, n, lvRig.frame); lvRecolor(t); }
    if (!pressing && lvGrip == LG_NONE && !lvHeld && !lvFine) { string s = lvState(); if (s != lvLast) { lvUndo.insertLast(lvLast); if (lvUndo.length() > 60) lvUndo.removeAt(0); lvLast = s; } }
    endScreen();
}
string lvShown = "";
void lvRecolor(BeamClass@ t)
{
    string p = lvPaint ? lvHex(lvC1) + lvHex(lvC2) : "own"; if (p == lvShown && screenTime > 0.5f) return; lvShown = p;
    if (lvPaint) lvRig.paintAll(lvC1, lvC2); else { lvRig.c1 = lvWas1; lvRig.c2 = lvWas2; } paintRig(lvRig, t);
}

/// Mouse on the truck
void lvHands(BeamClass@ t, bool onPanel)
{
    Decal@ d = lvSel >= 0 ? lv[lvSel] : null; float a, b; float wh = ImGui::GetMouseWheel(); bool free = !onPanel && !overUi;
    // look around: right button, or left where there is nothing to take hold of
    if (free && ImGui::IsMouseClicked(1)) { lvGrip = LG_LOOK; lvGrabAt = MP; } if (free && ImGui::IsMouseClicked(2)) { lvGrip = LG_PAN; lvGrabAt = MP; }
    if ((lvGrip == LG_LOOK && !ImGui::IsMouseDown(1) && !ImGui::IsMouseDown(0)) || (lvGrip == LG_PAN && !ImGui::IsMouseDown(2)) || (lvGrip != LG_NONE && lvGrip != LG_LOOK && lvGrip != LG_PAN && !ImGui::IsMouseDown(0))) lvGrip = LG_NONE;
    if (lvGrip == LG_LOOK) { lvTurnTo += (MP.x - lvGrabAt.x) / U * 0.0052f; lvTiltTo = clamp(lvTiltTo + (MP.y - lvGrabAt.y) / U * 0.0045f, -0.12f, 1.42f); lvGrabAt = MP; }
    if (lvGrip == LG_PAN) { vector3 side = LF_A[0] * cos(lvTurn) + vector3(0, 0, 1) * sin(lvTurn); lvFocus = lvFocus - side * ((MP.x - lvGrabAt.x) / U * 0.0011f * lvDist) + vector3(0, 1, 0) * ((MP.y - lvGrabAt.y) / U * 0.0011f * lvDist); lvAim = 1.f; if (lvDistTo > 2.8f) lvDistTo = 2.8f; lvGrabAt = MP; }
    vector3 ray = game.getScreenRay(MP); array<float>@ at = null; if (!onPanel && lvGrip != LG_LOOK) { @at = t.pickPaint(lvEye, ray); if (at.length() == 0) @at = null; } int f = @at != null ? int(at[0]) : -1; vector3 p = @at != null ? vector3(at[1], at[2], at[3]) : vector3();
    if (wh != 0.f && free)
    {
        if (@d != null && !lvCtrl()) { d.h = clamp(d.h * pow(1.07f, wh), 0.008f, 3.f); lvDirty = true; }
        else { if (wh > 0.f) lvFocus = @at != null ? p : @d != null ? lvCentre(d) : lvFocus; lvDistTo = clamp(lvDistTo * pow(0.86f, wh), 1.5f, 7.2f); }
    }
    if (lvHeld)                                                                                   // a new one hangs on the mouse until you click
    {
        if (f >= 0) lvMoveTo(d, f, p); else if (!onPanel && lvMouse(t, d.face, d.d, a, b)) { d.a = a; d.b = b; lvDirty = true; }
        if (!onPanel && ((clicked && free) || (released && dragging && pressAt.x < LVL * U))) { if (f >= 0) { lvHeld = false; play("pick", vector3(), 0.5f); if (lv.length() == 1) tell("Stuck on. Drag it, wheel for size, Q and E turn it"); } else tell("Point at the bodywork"); lvGrip = LG_NONE; } return;
    }
    if (!free) return;
    if (clicked)
    {
        if (@d != null) { int g = lvHandle(t, d); if (g != LG_NONE) { lvGrip = g; lvMouse(t, d.face, d.d, a, b); vector2 q(a - d.a, b - d.b); lvGrabAt = q; lvGrabH = d.h; lvGrabW = d.wide; lvGrabT = d.turn; return; } }
        int hitAt = -1; bool twin = false;
        if (f >= 0) { a = p.dotProduct(LF_A[f]); b = p.dotProduct(LF_B[f]); for (int i = int(lv.length()) - 1; i >= 0 && hitAt < 0; i--) { if (lvCovers(lv[i], f, a, b, false)) hitAt = i; else if (lvHasTwin(lv[i]) && lvCovers(lv[i], f, a, b, true)) { hitAt = i; twin = true; } } }
        if (hitAt >= 0) { lvSel = hitAt; @d = lv[hitAt]; if (twin) lvSwapTwin(d); lvGrip = LG_MOVE; lvGrabAt = vector2(a - d.a, b - d.b); if (d.kind == LV_TEXT) { lvText = d.text; lvFont = d.font; } }
        else { lvSel = -1; lvGrip = LG_LOOK; lvGrabAt = MP; } return;
    }
    if (@d == null || !dragging) return;
    if (lvGrip == LG_MOVE)
    {
        if (f >= 0 && f != d.face && vector3(at[4], at[5], at[6]).dotProduct(LF_N[f]) > 0.72f) { lvGrabAt = vector2(0, 0); lvMoveTo(d, f, p); return; }
        if (lvMouse(t, d.face, d.d, a, b)) { d.a = a - lvGrabAt.x; d.b = b - lvGrabAt.y; if (f == d.face) d.d = p.dotProduct(LF_N[f]); lvSnap(d); lvDirty = true; }
        return;
    }
    if (lvGrip == LG_LOOK || lvGrip == LG_NONE || lvGrip == LG_PAN || !lvMouse(t, d.face, d.d, a, b)) return; vector2 q(a - d.a, b - d.b); float was = lvGrabAt.length(), grown = q.length(); if (was < 0.004f || grown < 0.004f) return; lvDirty = true;
    if (lvGrip == LG_SIZE) d.h = clamp(lvGrabH * grown / was, 0.008f, 3.f);
    if (lvGrip == LG_WIDE) { float c = cos(d.turn * 0.0174533f), s = sin(d.turn * 0.0174533f); d.wide = clamp(abs(q.x * c + q.y * s) * 2.f / (d.h * d.ratio()), 0.08f, 40.f); }
    if (lvGrip == LG_TURN) { float g = lvGrabT + (atan2(q.y, q.x) - atan2(lvGrabAt.y, lvGrabAt.x)) * 57.29578f; if (!lvShift()) { float n = floor(g / 45.f + 0.5f) * 45.f; if (abs(g - n) < 3.f) g = n; } lvSetTurn(d, g); }
}
void lvSetTurn(Decal@ d, float g) { while (g > 180.f) g -= 360.f; while (g < -180.f) g += 360.f; d.turn = g; }
void lvMoveTo(Decal@ d, int f, vector3 p) { lvToFace(d, f); d.a = p.dotProduct(LF_A[f]) - lvGrabAt.x; d.b = p.dotProduct(LF_B[f]) - lvGrabAt.y; d.d = p.dotProduct(LF_N[f]); lvSnap(d); lvDirty = true; }
void lvSnap(Decal@ d) { if (d.face >= 2 && abs(d.a) < 0.035f && !lvShift()) d.a = 0.f; }                  // the middle of the truck pulls a little
void lvKeys()
{
    lvFine = false; if (ImGui::IsKeyPressed(KC_ESCAPE, false) && screenTime > 0.3f) { if (lvHeld) lvDrop(); else if (lvSel >= 0) lvSel = -1; else lvLeave(); return; }
    if (lvCtrl() && ImGui::IsKeyPressed(KC_Z, false)) { lvBack(); return; }
    for (int i = 0; i < 5; i++) if (ImGui::IsKeyPressed(KC_1 + i, false)) lvLook(i);
    if (lvSel < 0) return; Decal@ d = lv[lvSel]; float turn = (ImGui::IsKeyDown(KC_Q) ? 1.f : 0.f) - (ImGui::IsKeyDown(KC_E) ? 1.f : 0.f), step = lvShift() ? 0.02f : 0.12f;
    if (turn != 0.f) { lvSetTurn(d, d.turn + turn * frameTime * (lvShift() ? 12.f : 60.f)); lvDirty = lvFine = true; }
    float x = (ImGui::IsKeyDown(KC_RIGHT) ? 1.f : 0.f) - (ImGui::IsKeyDown(KC_LEFT) ? 1.f : 0.f), y = (ImGui::IsKeyDown(KC_UP) ? 1.f : 0.f) - (ImGui::IsKeyDown(KC_DOWN) ? 1.f : 0.f);
    if ((x != 0.f || y != 0.f) && !lvHeld) { d.a += x * step * frameTime; d.b += y * step * frameTime; lvDirty = lvFine = true; }
    if (ImGui::IsKeyPressed(KC_DELETE, false) || ImGui::IsKeyPressed(KC_BACKSPACE, false)) { lvRemove(); return; }
    if (ImGui::IsKeyPressed(KC_M, false)) { d.mirror = !d.mirror; lvDirty = true; } if (ImGui::IsKeyPressed(KC_F, false) && !d.reads()) { d.flip = !d.flip; lvDirty = true; }
    if (ImGui::IsKeyPressed(KC_C, false)) lvCopy(); if (ImGui::IsKeyPressed(KC_PGUP, false)) lvLayer(1); if (ImGui::IsKeyPressed(KC_PGDOWN, false)) lvLayer(-1);
}
/// Corners of the chosen one on the truck, and which handle the mouse is on
vector3 lvCorner(Decal@ d, float x, float y) { float t = d.turn * 0.0174533f, X = x * d.width(), Y = y * d.h; return lvOn(d.face, d.a + X * cos(t) - Y * sin(t), d.b + X * sin(t) + Y * cos(t), d.d + 0.01f); }
vector3 lvKnob(Decal@ d) { return lvCorner(d, 0.f, 0.5f + 0.045f * lvDist / d.h); }
int lvHandle(BeamClass@ t, Decal@ d)
{
    vector2 s; float r = 15.f * U; if (lvScreen(t, lvKnob(d), s) && s.distance(MP) < r) return LG_TURN;
    for (int i = 0; i < 4; i++) if (lvScreen(t, lvCorner(d, i % 2 == 0 ? -0.5f : 0.5f, i < 2 ? -0.5f : 0.5f), s) && s.distance(MP) < r) return LG_SIZE;
    for (int i = 0; i < 2; i++) if (lvScreen(t, lvCorner(d, i == 0 ? -0.5f : 0.5f, 0.f), s) && s.distance(MP) < r) return LG_WIDE; return LG_NONE;
}
void lvFrameOf(BeamClass@ t, Decal@ d)
{
    if ((lvEye - fromTruck(t, lvCentre(d))).dotProduct(fromTruck(t, LF_N[d.face]) - fromTruck(t, vector3(0, 0, 0))) < 0.f) return;       // it's on the side you can't see
    array<vector2> c(4); bool all = true; const array<float> X = {-0.5f, 0.5f, 0.5f, -0.5f}, Y = {-0.5f, -0.5f, 0.5f, 0.5f}; vector2 s, k; for (int i = 0; i < 4; i++) { if (lvScreen(t, lvCorner(d, X[i], Y[i]), s)) c[i] = s; else all = false; } if (!all) return;
    color dark(0, 0, 0, 0.55f), w(1,1,1,1); dl.AddPolyline(c, dark, true, 4.f * U); dl.AddPolyline(c, LV_GOLD, true, 2.f * U); int on = lvGrip != LG_NONE ? lvGrip : lvHandle(t, d);
    if (lvScreen(t, lvCorner(d, 0.f, 0.5f), s) && lvScreen(t, lvKnob(d), k)) { dl.AddLine(s, k, LV_GOLD, 2 * U); dl.AddCircleFilled(k, 11 * U, dark, 20); dl.AddCircleFilled(k, 9 * U, on == LG_TURN ? w : LV_GOLD, 20); }
    for (int i = 0; i < 4; i++) { vector2 z(8 * U, 8 * U); dl.AddRectFilled(c[i] - z * 1.2f, c[i] + z * 1.2f, dark); dl.AddRectFilled(c[i] - z, c[i] + z, on == LG_SIZE ? w : LV_GOLD); }
    for (int i = 0; i < 2; i++) if (lvScreen(t, lvCorner(d, i == 0 ? -0.5f : 0.5f, 0.f), s)) { dl.AddCircleFilled(s, 9.5f * U, dark, 16); dl.AddCircleFilled(s, 7.5f * U, on == LG_WIDE ? w : LV_GOLD, 16); }
}
void lvTips()
{
    string s = lvHeld ? "Click on the truck to stick it on    Wheel: size    Q E: turn    Esc: put it back" : lvSel >= 0 ? "Drag: move    Wheel: size    Q E: turn    Arrows: nudge    Del: take it off    Right drag: look around    Ctrl+wheel: zoom" : "Pick a decal on the left, or click one on the truck    Drag: look around    Wheel: zoom    1-5: views";
    vector2 z(wide(F_TEXT, 19, s) + 36 * U, 38 * U), a(DS.x * 0.5f - z.x * 0.5f + (LVL - LVR) * 0.5f * U, 16 * U); fillBox(a, z, rgb(0x1b2025, 0.80f), 19); txt(F_TEXT, 19, a + vector2(18, 7) * U, rgb(0xe6e9ea), s);
}

// ---- left: what there is ----
void lvGallery(vector2 a, vector2 s)
{
    color w(1,1,1,1); fillBox(a, s, LV_INK); fillBox(a, vector2(s.x, 72 * U), LV_TEAL); txt(F_HEAD, 42, a + vector2(20, 5) * U, w, "Calder Graphics"); txt(F_TEXT, 18, a + vector2(22, 47) * U, rgb(0xcfeae8), "Decals, lettering and paint"); int n = DK_GROUPS.length() + 2; vector2 p = a + vector2(14, 84) * U;
    float cw = (s.x - 28 * U - 2 * 6 * U) / 3.f, ch = 38 * U;
    for (int i = 0; i < n; i++) { string g = i < n - 2 ? DK_GROUPS[i] : i == n - 2 ? "Lettering" : "Body paint"; if (button(p + vector2((i % 3) * (cw + 6 * U), (i / 3) * (ch + 6 * U)), vector2(cw, ch), g, lvGroup == i ? LV_GOLD : LV_BTN, lvGroup == i ? LV_INK : w, true, 5, 19)) { lvGroup = i; lvScroll = lvScrollTo = 0.f; lvTyping = 0; } }
    p.y += ((n + 2) / 3) * (ch + 6 * U) + 8 * U; vector2 z(s.x, s.y - p.y);
    if (lvGroup == n - 2) { lvLettering(p, s.x - 28 * U); return; } if (lvGroup == n - 1) { lvBody(p, s.x - 28 * U); return; }
    dl.PushClipRect(vector2(0, p.y), vector2(s.x, s.y), true); float wh = ImGui::GetMouseWheel(); if (wh != 0.f && over(vector2(0, p.y), z)) lvScrollTo -= wh * 130.f * U; float most = lvRows - z.y + 14 * U; lvScrollTo = clamp(lvScrollTo, 0.f, most > 0.f ? most : 0.f); lvScroll += (lvScrollTo - lvScroll) * clamp(frameTime * 16.f, 0.f, 1.f);
    float tw = (s.x - 28 * U - 8 * U) / 2.f, th = 118 * U; int at = 0;
    for (uint i = 0; i < DK_ID.length(); i++)
    {
        if (DK_GROUP[i] != lvGroup) continue; vector2 q = p + vector2((at % 2) * (tw + 8 * U), (at / 2) * (th + 8 * U) - lvScroll); at++; if (q.y > s.y || q.y + th < p.y) continue; vector2 b(tw, th); bool h = over(q, b) && MP.y > p.y, on = lvHeld && lvSel >= 0 && lv[lvSel].kind == int(i);
        fillBox(q, b, h || on ? rgb(0x8f979c) : rgb(0x767e84), 6); if (on) edgeBox(q, b, LV_GOLD, 6, 3); lvThumb(lvNew(i), q + vector2(9, 8) * U, b - vector2(18, 42) * U); txtMid(F_TEXT, 18, q + vector2(tw * 0.5f, th - 16 * U), w, DK_TITLE[i]);
        if (h) { overUi = true; if (clicked) { lvTake(lvNew(i)); play("click"); } }
    }
    lvRows = ((at + 1) / 2) * (th + 8 * U); dl.PopClipRect();
}
void lvLettering(vector2 p, float wd)
{
    color w(1,1,1,1); Decal@ d = lvSel >= 0 && lv[lvSel].kind == LV_TEXT ? lv[lvSel] : null; txt(F_BOLD, 21, p, w, @d != null && !lvHeld ? "Change the lettering" : "What should it say?"); p.y += 32 * U; lvField(1, p, vector2(wd, 50 * U), lvText, "Click and type"); p.y += 62 * U; txt(F_TEXT, 18, p, LV_DIM, "Letters, numbers and & - . ' ! / #"); p.y += 34 * U;
    for (int i = 0; i < 3; i++) { vector2 z(wd, 62 * U); bool on = (@d != null ? d.font : lvFont) == i; fillBox(p, z, on ? rgb(0x8f979c) : rgb(0x5b646b), 6); if (on) edgeBox(p, z, LV_GOLD, 6, 3); Decal s; s.kind = LV_TEXT; s.font = i; s.text = lvText == "" ? GL_FONT[i] : lvText; lvThumb(s, p + vector2(14, 13) * U, z - vector2(28, 26) * U); if (hit(p, z)) { lvFont = i; if (@d != null) { d.font = i; lvDirty = true; } } p.y += 70 * U; }
    p.y += 6 * U; if (button(p, vector2(wd, 50 * U), "Put it on the truck", LV_GOLD, LV_INK, lvText != "")) { lvTyping = 0; lvTake(lvNew(LV_TEXT)); } p.y += 66 * U;
    txt(F_TEXT, 18, p, LV_DIM, "Slant, outline and shadow are on the right, once it is on. For a door number type it here, or pick a number disc under Shapes to go behind it.", wd);
}
void lvBody(vector2 p, float wd)
{
    color w(1,1,1,1), c; float h = 0.f; array<string> N = {"Body color", "Lower body color"};
    for (int i = 0; i < 2; i++)
    {
        txt(F_BOLD, 21, p, w, N[i]); fillBox(p + vector2(wd - 64 * U, 0), vector2(64, 26) * U, i == 0 ? lvC1 : lvC2, 5); p.y += 38 * U;
        float g = 8 * U, z = (wd - 6 * g) / 7.f; for (uint k = 0; k < LV_SWATCH.length(); k++) { vector2 q = p + vector2((k % 7) * (z + g), (k / 7) * (z * 0.72f + g)), s(z, z * 0.72f); if (lvHex(i == 0 ? lvC1 : lvC2) == lvHex(LV_SWATCH[k])) fillBox(q - vector2(3, 3) * U, s + vector2(6, 6) * U, w, 6); fillBox(q, s, LV_SWATCH[k], 5); if (hit(q, s)) { if (i == 0) lvC1 = LV_SWATCH[k]; else lvC2 = LV_SWATCH[k]; lvPaint = true; lvDirty = true; } }
        p.y += 4 * (z * 0.72f + g) + 16 * U;
    }
    if (button(p, vector2(wd, 44 * U), "Same color all over", LV_BTN, w)) { lvC2 = lvC1; lvPaint = true; lvDirty = true; } p.y += 52 * U;
    if (button(p, vector2(wd, 44 * U), "Back to the old paint", LV_BTN, w, lvPaint)) { lvPaint = false; lvC1 = lvWas1[S_CAB]; lvC2 = lvWas2[S_CAB]; lvDirty = true; } p.y += 60 * U; txt(F_TEXT, 18, p, LV_DIM, "New paint for every panel at once, " + cash(LV_RESPRAY) + ". The decals go on top.", wd);
}

// ---- right: what is on it ----
float lvListY = 0.f;
void lvLayers(vector2 a, vector2 s)
{
    color w(1,1,1,1); fillBox(a, s, LV_INK); float m = 16 * U, wd = s.x - 2 * m; txt(F_HEAD, 34, a + vector2(16, 10) * U, w, "On the truck"); txtRight(F_TEXT, 19, a + vector2(s.x - m, 24 * U), LV_DIM, lv.length() + " of " + LV_MAX); vector2 p = a + vector2(m, 56 * U); int n = lv.length(); bool some = lvSel >= 0; float rowH = 46 * U, room = some ? (n < 1 ? 1 : n > 8 ? 8 : n) * rowH : s.y - 56 * U - LVB * U - 60 * U;
    float wh = ImGui::GetMouseWheel(); if (wh != 0.f && over(p, vector2(wd, room))) lvListY -= wh * rowH; float most = n * rowH - room; lvListY = clamp(lvListY, 0.f, most > 0.f ? most : 0.f);
    if (n == 0) txt(F_TEXT, 20, p + vector2(0, 8 * U), LV_DIM, "Nothing yet. What is higher in this list lies on top.", wd);
    dl.PushClipRect(p, p + vector2(wd, room), true);
    for (int k = 0; k < n; k++)
    {
        int i = n - 1 - k; vector2 q = p + vector2(0, k * rowH - lvListY), z(wd, rowH - 5 * U); if (q.y + rowH < p.y || q.y > p.y + room) continue; Decal@ d = lv[i]; bool on = i == lvSel, h = over(q, z) && over(p, vector2(wd, room)); fillBox(q, z, on ? rgb(0x5a6670) : h ? rgb(0x3d4750) : rgb(0x2c343b), 5); if (on) fillBox(q, vector2(5 * U, z.y), LV_GOLD, 5, 5);
        fillBox(q + vector2(12, 4) * U, vector2(64 * U, z.y - 8 * U), rgb(0x767e84), 4); lvThumb(d, q + vector2(15, 6) * U, vector2(58 * U, z.y - 12 * U)); string name = d.title(); while (wide(F_TEXT, 18, name) > wd - 178 * U && name.length() > 3) name = name.substr(0, name.length() - 1); txt(F_TEXT, 18, q + vector2(86, 10) * U, w, name); txtRight(F_TEXT, 16, q + vector2(wd - 10 * U, 12 * U), LV_DIM, d.face < 2 && d.mirror ? "Both sides" : d.face == LF_LEFT ? "Left" : d.face == LF_RIGHT ? "Right" : LF_NAME[d.face]);
        if (h && hit(q, z) && !lvHeld) { lvSel = i; if (d.kind == LV_TEXT) { lvText = d.text; lvFont = d.font; } lvLook(lvFacing(d)); }
    }
    dl.PopClipRect(); if (!some) return; p.y += room + 10 * U; Decal@ d = lv[lvSel]; bool can = !lvHeld;
    // order and copies
    float bw = (wd - 3 * 6 * U) / 4.f; array<string> B = {"Up", "Down", "Copy", "Remove"}; for (int i = 0; i < 4; i++) if (button(p + vector2(i * (bw + 6 * U), 0), vector2(bw, 36 * U), B[i], i == 3 ? rgb(0x8d2b20) : LV_BTN, w, i == 3 || (can && (i != 0 || lvSel < n - 1) && (i != 1 || lvSel > 0)), 5, 18)) { if (i == 0) lvLayer(1); else if (i == 1) lvLayer(-1); else if (i == 2) lvCopy(); else lvRemove(); return; }
    p.y += 50 * U; txt(F_BOLD, 20, p, LV_GOLD, d.title().length() > 26 ? d.title().substr(0, 26) : d.title()); p.y += 32 * U;
    // colors: pick a box, then a swatch
    int cn = d.colors(); if (lvSlot >= cn) lvSlot = 0; if (cn > 1) { for (int i = 0; i < cn; i++) { vector2 q = p + vector2(i * 78 * U, 0), z(70 * U, 30 * U); if (i == lvSlot) fillBox(q - vector2(3, 3) * U, z + vector2(6, 6) * U, LV_GOLD, 7); fillBox(q, z, d.col[i], 5); if (hit(q, z)) lvSlot = i; } p.y += 42 * U; }
    color c; if (lvSwatches(p, wd, d.col[lvSlot], c)) { d.col[lvSlot] = c; lvDirty = true; } p.y += 2 * ((wd - 65 * U) / 14.f + 5 * U) + 10 * U;
    // sizes: the sliders run by doubling, so small things can be set as finely as big ones
    float v = lvSlider(p, wd, "Size", lvLong(d.h) + " high", log(d.h / 0.01f) / log(200.f)); if (v >= 0.f) { d.h = 0.01f * pow(200.f, v); lvDirty = true; } p.y += 52 * U;
    v = lvSlider(p, wd, "Width", lvLong(d.width()) + " wide", log(d.wide / 0.1f) / log(200.f)); if (v >= 0.f) { d.wide = 0.1f * pow(200.f, v); if (abs(d.wide - 1.f) < 0.05f) d.wide = 1.f; lvDirty = true; } p.y += 52 * U;
    v = lvSlider(p, wd, "Turn", f0(d.turn) + " deg", (d.turn + 180.f) / 360.f); if (v >= 0.f) { float g = v * 360.f - 180.f, q = floor(g / 45.f + 0.5f) * 45.f; d.turn = abs(g - q) < 4.f ? q : g; lvDirty = true; } p.y += 58 * U;
    if (lvTick(p, wd, d.face < 2 ? "On the other side too" : "Twin on the other half", d.mirror)) { d.mirror = !d.mirror; lvDirty = true; } p.y += 35 * U;
    if (!d.reads()) { if (lvTick(p, wd, "Turned around", d.flip != (d.face == LF_RIGHT))) { d.flip = !d.flip; lvDirty = true; } p.y += 35 * U; }
    if (d.kind == LV_TEXT)
    {
        if (lvTick(p, wd * 0.5f, "Slanted", d.slant)) { d.slant = !d.slant; lvDirty = true; } p.y += 36 * U; array<string> E = {"Plain", "Outline", "Shadow"}; float ew = (wd - 12 * U) / 3.f; for (int i = 0; i < 3; i++) if (button(p + vector2(i * (ew + 6 * U), 0), vector2(ew, 34 * U), E[i], d.edge == i ? LV_GOLD : LV_BTN, d.edge == i ? LV_INK : w, true, 5, 18)) { d.edge = i; lvDirty = true; }
    }
}
string lvLong(float m) { return imperial() ? f1(m * 39.37f) + " in" : f1(m * 100.f) + " cm"; }
int lvFacing(Decal@ d) { return d.face; }

// ---- the bar ----
void lvBottom(vector2 a, vector2 s)
{
    color w(1,1,1,1); fillBox(a, s, rgb(0x12171b, 0.92f)); vector2 p = a + vector2(14, 14) * U; float h = 46 * U; array<string> V = {"Left", "Right", "Top", "Front", "Rear"}; for (int i = 0; i < 5; i++) { if (button(p, vector2(70 * U, h), V[i], LV_BTN, w, true, 5, 19)) lvLook(i); p.x += 75 * U; }
    p.x += 14 * U; if (button(p, vector2(78 * U, h), "Undo", LV_BTN, w, lvUndo.length() > 0, 5, 19)) lvBack(); p.x += 84 * U; if (button(p, vector2(98 * U, h), "Clear all", LV_BTN, w, lv.length() > 0 && !lvHeld, 5, 19)) lvAsk = LA_CLEAR; p.x += 104 * U; if (button(p, vector2(98 * U, h), "Designs", LV_TEAL, w, !lvHeld, 5, 19)) lvAsk = LA_DESIGNS;
    vector2 e = a + vector2(s.x - 14 * U, 14 * U); float c = lvPrice() + lvPatch(); string t = lvChanged() ? "Keep it, " + cash(c) : "Done"; float k = wide(F_BOLD, 21, t) + 44 * U; if (button(e - vector2(k, 0), vector2(k, h), t, LV_GOLD, LV_INK, !lvHeld)) { if (lvChanged()) lvAsk = LA_KEEP; else lvClose(false); }
    if (lvChanged() && button(e - vector2(k + 100 * U, 0), vector2(92 * U, h), "Leave", LV_BTN, w)) lvLeave();
}
bool lvChanged() { return lvState() != lvFirst || lvBare() > 0; }
float lvPatch() { return lv.length() > 0 ? lvBare() * LV_PATCH + (lvState() == lvFirst && lvBare() > 0 ? LV_FEE : 0.f) : 0.f; }
void lvLeave() { if (lvState() != lvFirst) lvAsk = LA_LEAVE; else lvClose(false); }

// ---- questions on top of it all ----
array<string> lvDesignName(8), lvDesign(8); LocalStorageClass@ lvDb = null;                          // designs are kept apart from the saved games, every game can use them
void lvLoadDesigns() { @lvDb = LocalStorageClass("rigit_designs", "designs", "Savegames"); for (uint i = 0; i < 8; i++) { lvDesignName[i] = lvDb.exists("name" + i) ? lvDb.getString("name" + i) : ""; lvDesign[i] = lvDb.exists("look" + i) ? lvDb.getString("look" + i) : ""; if (lvDesign[i] == "-") lvDesignName[i] = lvDesign[i] = ""; } }
void lvStoreDesign(int i, string name, string look) { lvDesignName[i] = name; lvDesign[i] = look; lvDb.setString("name" + i, name == "" ? "-" : name); lvDb.setString("look" + i, look == "" ? "-" : look); lvDb.save(); }
void lvQuestion()
{
    color w(1,1,1,1), ink = rgb(0x1f272c); bool esc = ImGui::IsKeyPressed(KC_ESCAPE, false) && lvTyping == 0; vector2 s(lvAsk == LA_DESIGNS ? 820 * U : 560 * U, lvAsk == LA_DESIGNS ? 640 * U : lvAsk == LA_KEEP ? 380 * U : 216 * U), a = (DS - s) * 0.5f; fillBox(a, s, rgb(0xf4f2ec), 10); vector2 p = a + vector2(28, 20) * U, b = a + s - vector2(28, 68) * U; vector2 z(170 * U, 48 * U);
    if (lvAsk == LA_DESIGNS) { lvDesigns(a, s, esc); return; }
    if (lvAsk == LA_KEEP)
    {
        txt(F_HEAD, 38, p, ink, "Print it and stick it on?"); p.y += 62 * U; float c = lvPrice(), pc = lvPatch(); string st = lvState(); array<string>@ o = lvFirst.substr(0, lvFirst.findLast("|")).split(";"), q = lvPack(lv, lvRig.frame).split(";"); int fresh = 0; for (uint i = 1; i < q.length(); i++) { int k = o.find(q[i]); if (k > 0) o.removeAt(k); else fresh++; }
        array<string> L; array<float> C; float rest = c - (lvPaint ? LV_RESPRAY : 0.f) - fresh * LV_EACH; if (rest > 0.f || pc > 0.f) { L.insertLast("Setting up"); C.insertLast(LV_FEE); } if (fresh > 0) { L.insertLast(fresh + " new or changed decal" + (fresh > 1 ? "s" : "")); C.insertLast(fresh * LV_EACH); } if (lvPaint) { L.insertLast("New paint"); C.insertLast(LV_RESPRAY); } if (pc > 0.f) { L.insertLast(lvBare() + " panel" + (lvBare() > 1 ? "s" : "") + " without the decals"); C.insertLast(lvBare() * LV_PATCH); }
        for (uint i = 0; i < L.length(); i++) { txt(F_TEXT, 22, p, ink, L[i]); txtRight(F_TEXT, 22, vector2(a.x + s.x - 28 * U, p.y), ink, cash(C[i])); p.y += 34 * U; } dl.AddLine(p, vector2(a.x + s.x - 28 * U, p.y), rgb(0xb9b5a8), 1.5f * U); p.y += 8 * U; txt(F_BOLD, 24, p, ink, "Total"); txtRight(F_BOLD, 24, vector2(a.x + s.x - 28 * U, p.y), ink, cash(c + pc)); txt(F_TEXT, 19, vector2(p.x, b.y + 13 * U), rgb(0x5c666e), "You have " + cash(money));
        if (button(b - vector2(z.x, 0), z, "Pay " + cash(c + pc), LV_GOLD, ink)) { if (money + 0.01f < c + pc) { tell("You need " + cash(c + pc) + ", you have " + cash(money), true); lvAsk = LA_NONE; return; } money -= c + pc; play("cash"); lvClose(true); good("Fresh from the plotter. Looking sharp"); return; }
        if (button(b - vector2(z.x * 2 - 40 * U, 0), vector2(120 * U, z.y), "Back", rgb(0xd5d1c5), ink) || esc) lvAsk = LA_NONE; return;
    }
    bool clear = lvAsk == LA_CLEAR; txt(F_HEAD, 38, p, ink, clear ? "Take every decal off?" : "Leave without the changes?"); txt(F_TEXT, 21, p + vector2(0, 52 * U), rgb(0x5c666e), clear ? "Undo brings them back." : "The truck goes back to how it came in.");
    if (button(b - vector2(z.x, 0), z, clear ? "Clear all" : "Leave", rgb(0x9c3426), w)) { lvAsk = LA_NONE; if (clear) { lv.resize(0); lvSel = -1; lvDirty = true; } else lvClose(false); return; } if (button(b - vector2(z.x + 132 * U, 0), vector2(120 * U, z.y), "Stay", rgb(0xd5d1c5), ink) || esc) lvAsk = LA_NONE;
}
void lvDesigns(vector2 a, vector2 s, bool esc)
{
    color w(1,1,1,1), ink = rgb(0x1f272c), grey = rgb(0xd5d1c5); vector2 p = a + vector2(28, 18) * U; txt(F_HEAD, 38, p, ink, "Designs"); if (button(vector2(a.x + s.x - 118 * U, a.y + 20 * U), vector2(90, 40) * U, "Close", grey, ink) || esc) { lvAsk = LA_NONE; lvTyping = 0; return; }
    p.y += 58 * U; txt(F_BOLD, 21, p, ink, "Your own"); txt(F_TEXT, 18, p + vector2(0, 28 * U), rgb(0x5c666e), "Name what is on the truck now and save it:"); p.y += 56 * U; lvField(2, p, vector2(392, 44) * U, lvName, "Click and type a name"); if (lvTyping == 2) { lvName = lvType(lvName, 18); if (ImGui::IsKeyPressed(KC_RETURN, false) || ImGui::IsKeyPressed(KC_ESCAPE, false)) lvTyping = 0; } p.y += 58 * U;
    for (int i = 0; i < 8; i++)
    {
        bool full = lvDesign[i] != ""; fillBox(p, vector2(392, 42) * U, rgb(0xe6e2d6), 5); txt(full ? F_BOLD : F_TEXT, 20, p + vector2(12, 9) * U, full ? ink : rgb(0x8c8f8d), full ? lvDesignName[i] : "Empty");
        if (full) { if (button(p + vector2(212, 4) * U, vector2(88, 34) * U, "Put on", LV_TEAL, w, true, 5, 18)) { lvPutOn(lvDesign[i], lvDesignName[i]); return; } if (button(p + vector2(306, 4) * U, vector2(80, 34) * U, "Delete", grey, ink, true, 5, 18)) lvStoreDesign(i, "", ""); }
        else if (button(p + vector2(286, 4) * U, vector2(100, 34) * U, "Save here", LV_GOLD, ink, lv.length() > 0 || lvPaint, 5, 18)) { lvStoreDesign(i, lvName == "" ? "Design " + (i + 1) : lvName, lvPack(lv, lvRig.frame) + "|" + lvHex(lvC1) + "," + lvHex(lvC2)); lvName = ""; lvTyping = 0; tell("Saved as " + lvDesignName[i]); }
        p.y += 48 * U;
    }
    vector2 q = a + vector2(452, 76) * U; txt(F_BOLD, 21, q, ink, "From the shop's book"); q.y += 34 * U;
    for (uint i = 0; i < LV_BOOK.length(); i += 2) { fillBox(q, vector2(340, 42) * U, rgb(0xe6e2d6), 5); txt(F_BOLD, 20, q + vector2(12, 9) * U, ink, LV_BOOK[i]); if (button(q + vector2(246, 4) * U, vector2(88, 34) * U, "Put on", LV_TEAL, w, true, 5, 18)) { lvPutOn(LV_BOOK[i+1], LV_BOOK[i]); return; } q.y += 48 * U; }
}
void lvPutOn(string look, string name)
{
    int e = look.findLast("|"); lv = lvRefit(look.substr(0, e), lvRig.frame); string p = look.substr(e + 1); if (p.length() > 6) { array<string>@ f = p.split(","); lvC1 = lvUnhex(f[0]); lvC2 = lvUnhex(f[1]); lvPaint = lvHex(lvC1) != lvHex(lvWas1[S_CAB]) || lvHex(lvC2) != lvHex(lvWas2[S_CAB]); }
    lvSel = -1; lvHeld = false; lvAsk = LA_NONE; lvTyping = 0; lvDirty = true; tell(name + " is on");
}
// ready-made: name, livery|paint
array<string> LV_BOOK = {
    "Rigby Freight", "1,1;band,0,1830,560,980,0,190,2100,1,16181b;slabs,0,-420,850,960,1800,90,100,3,c22a22,16181b;lg_freight,0,3260,930,960,0,290,100,1,c22a22,16181b;text,0,1290,900,970,0,110,100,13,16181b,f2efe6,0,NO. 12|f2efe6,c22a22",
    "Hot rod", "1,1;flames,0,10,900,960,0,460,125,1,e8641c,c22a22,f4b81f;flames,2,-420,-40,1100,900,840,62,1,e8641c,c22a22,f4b81f;pin_scroll,0,3080,1010,960,0,200,140,1,e8641c,f4b81f|16181b,16181b",
    "Number seven", "1,1;racing,2,0,1830,1110,900,620,260,0,f2efe6;race_disc,0,1290,920,970,0,440,100,1,f2efe6,16181b;text,0,1290,920,970,0,230,100,5,16181b,0,7;rally,0,1830,540,980,0,150,1050,1,f2efe6,f2efe6|2458a6,2458a6",
    "Lake cruiser", "1,1;fadebars,0,960,850,960,0,170,560,1,e8893a,c22a22;mountain,0,3300,905,960,0,460,108,1,274a5e,e8893a,f2efe6|d8c39a,3d2a1c",
    "Nineties", "1,1;sweep,0,1500,850,960,0,440,175,1,7a3f98,1f8f8a,62b0c8;pin1,0,1830,520,980,0,14,4800,1,1f8f8a;star_trail,0,3700,620,960,1800,130,100,3,7a3f98,62b0c8|f2efe6,f2efe6",
    "Halvorsen Farm", "1,1;lg_farm,0,3260,930,960,0,370,100,1,f2efe6,f4c81f;pin2,0,1830,755,970,0,26,2000,1,f2efe6,f4c81f|1f5a36,f2efe6",
    "Calder Towing", "1,1;lg_tow,0,3300,935,960,0,370,100,1,16181b,f4c81f;hazard,0,1830,770,970,0,80,500,1,16181b,f4c81f;chevrons,2,0,-100,1110,-900,300,100,0,16181b,16181b|f4c81f,16181b",
    "Merrin Cab", "1,1;check_band,0,1830,1080,960,0,110,205,1,16181b,f2efe6;lg_cab,0,3260,860,960,0,320,100,1,16181b,16181b;text,0,1290,870,970,0,190,100,5,16181b,1,CAB;text,2,0,1500,1790,0,260,100,0,16181b,1,CAB|f4a01f,f4a01f"};

// ---- test steps (only in test builds, see livt.sh) ----
array<string> LT = {"bay:0&wear:Number seven&cam:1.2,1.1,2.0,1.29,0.95,0.97","cam:-2.6,2.2,0.9,0.4,1.1,0","fall:13,0,60","cam:-1.2,1.9,4.6,1.4,0.8,0","cam:0.2,2.2,-4.6,1.4,0.8,0","cam:-3.4,2.8,1.6,0.6,0.8,0","cam:-0.9,1.7,1.6,0.3,1,0.4"}; int ltN = -1; int ltShop = 0; bool ltF9 = false, ltCam = false, ltWorld = false; vector3 ltEye, ltAt; dictionary ltKeep;
array<float> ltNums(string s) { array<string>@ f = s.split(","); array<float> o; for (uint i = 0; i < f.length(); i++) o.insertLast(parseFloat(f[i])); return o; }
void ltStep(float dt)
{
    BeamClass@ t = actorById(truckId);
    if (ltCam && (@t != null || ltWorld) && screen == SCR_NONE) { vector3 e = ltWorld ? ltEye : fromTruck(t, ltEye), z = (e - (ltWorld ? ltAt : fromTruck(t, ltAt))).normalisedCopy(), x = cross(vector3(0,1,0), z).normalisedCopy(); game.setCameraPosition(e); game.setCameraOrientation(quaternion(x, cross(z, x), z)); }
    bool k = inputs.isKeyDown(KC_F9), go = k && !ltF9; ltF9 = k; if (!go) return; ltN++; if (ltN >= int(LT.length())) { game.log("[RigItTest] END"); return; }
    array<string>@ all = LT[ltN].split("&");
    for (uint i = 0; i < all.length(); i++)
    {
        string s = all[i]; int c = s.findFirst(":"); string w = c < 0 ? s : s.substr(0, c), v = c < 0 ? "" : s.substr(c + 1); @t = actorById(truckId);
        if (w == "bay") { if (@t != null) removeActor(truckId); Rig r; r.preset(int(parseInt(v))); @rig = r; BeamClass@ b = spawnRigAt(rig, lvPoint(0, vector3(-rig.tail() * 0.5f + 0.2f, 0, 0)), lvYaw[0]); truckId = rig.id; setFuel(b, 40); b.setParkingBrake(true); game.setPersonPosition(lvPoint(0, vector3(3, 0, 5))); }
        else if (w == "fall") { array<string> keep = rig.deco; removeActor(truckId); array<float> f = ltNums(v); BeamClass@ b = spawnRigAt(rig, lvPoint(0, vector3(30, f[0], 0)), f[1]); truckId = rig.id; b.setParkingBrake(true); if (f.length() > 2) b.carryTo(lvPoint(0, vector3(30, f[0], 0)), quaternion(radian(f[2] * 0.0174533f), vector3(0.25f, 0.1f, 1).normalisedCopy())); }
        else if (w == "wear") { int q = LV_BOOK.find(v); if (q >= 0) v = LV_BOOK[q + 1]; int e = v.findLast("|"); if (e >= 0) { array<string>@ f = v.substr(e + 1).split(","); if (f.length() > 1) rig.paintAll(lvUnhex(f[0]), lvUnhex(f[1])); v = v.substr(0, e); } v = lvPack(lvRefit(v, rig.frame), rig.frame); for (uint q2 = 0; q2 < NS; q2++) if (rig.has(q2) && lvPanel(q2)) rig.deco[q2] = v; applyRig(rig, t); }
        else if (w == "paint") { array<float> f = ltNums(v); rig.paintAll(PAINT_COL[int(f[0])], PAINT_COL[int(f[1])]); paintRig(rig, t); }
        else if (w == "dirt") { rig.dirtAll(parseFloat(v)); paintRig(rig, t); }
        else if (w == "cam") { array<float> f = ltNums(v); ltEye = vector3(f[0], f[1], f[2]); ltAt = vector3(f[3], f[4], f[5]); ltCam = true; ltWorld = false; }
        else if (w == "free") ltCam = false;
        else if (w == "off") { truckAction(t, "off:" + slotOf(v)); ItemClass@ a = carried(); game.log("[RigItTest] off " + v + ", wears " + (@a == null ? -1 : int(info(a).deco.length()))); }
        else if (w == "put") { ItemClass@ a = carried(); carryId = -1; array<float> f = ltNums(v); if (@a != null) a.carryTo(fromTruck(t, vector3(f[0], f[1], f[2])), truckTurn(t)); }
        else if (w == "fit") { for (uint q = 0; q < things.length(); q++) if (fitsSlot(info(things[q]).kind, slotOf(v))) { carryId = things[q].getId(); truckAction(t, "fit:" + slotOf(v)); break; } }
        else if (w == "refit") refit(rig, "zz");
        else if (w == "open") { BeamClass@ b = lvInBay(0); if (@b == null) game.log("[RigItTest] nothing in the bay"); else lvOpen(0, b); ltCam = false; }
        else if (w == "say") { game.log("[RigItTest] " + (screen == SCR_LIVERY ? lvState() : rig.deco[S_CAB])); }
        else if (w == "me") { array<float> f = ltNums(v); vector3 p = lvPoint(0, vector3(f[0], 0, f[1])), l = lvPoint(0, vector3(f[2], 0, f[3])) - p; game.setPersonPosition(p); game.setPersonRotation(radian(atan2(l.z, l.x))); }
        else if (w == "hit") { array<float> f = ltNums(v); int m = 0; for (int q = 0; q < t.getNodeCount(); q++) { vector3 l = toTruck(t, t.getNodePosition(q)); if (l.distance(vector3(f[0], f[1], f[2])) < f[3]) m++; } game.log("[RigItTest] nodes near: " + m); }
        else if (w == "save") { LocalStorageClass o("rigit_lt", "game", "Savegames"); lvPool.resize(0); int n = 0; for (uint q = 0; q < things.length(); q++) { o.setString("it" + n, things[q].getKind()); o.setInt("it" + n + "d", lvPoolAt(info(things[q]).deco)); n++; } lvSave(o); o.save(); game.log("[RigItTest] saved, " + lvPool.length() + " liveries, " + n + " items"); }
        else if (w == "load") { LocalStorageClass o("rigit_lt", "game", "Savegames"); for (uint q = 0; q < NS; q++) rig.deco[q] = ""; lvLoad(o); applyRig(rig, t); game.log("[RigItTest] loaded, door " + rig.deco[S_DOOR_L].length() + ", cab " + rig.deco[S_CAB].length()); }
        else if (w == "game") { tutStep = -1; money = 500; hasKeys = true; save(); game.log("[RigItTest] game saved, liveries " + lvPool.length()); }
        else if (w == "go") { array<float> f = ltNums(v); game.setPersonPosition(vector3(f[0], game.getGroundHeight(vector3(f[0], 3000, f[1])), f[1])); }
        else if (w == "shop") ltShop = int(parseInt(v));
        else if (w == "map") { openMap(); mC = v2(lvShop[0]); mS = zoomTo = 0.25f; }
        else if (w == "hour") game.setHour(parseFloat(v));
        else if (w == "wcam") { array<float> f = ltNums(v); ltEye = lvPoint(ltShop, vector3(f[0], f[1], f[2])); ltAt = lvPoint(ltShop, vector3(f[3], f[4], f[5])); ltWorld = true; ltCam = true; }
        else if (w == "drive") { game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", truckId}}); ltCam = false; }
        else if (w == "swing") { array<string>@ f = v.split(","); t.setPartHidden(f[0], false); }
        game.log("[RigItTest] step " + ltN + " " + s.substr(0, 60));
    }
}
