// Rig It: what else Calder Graphics puts on a truck: tinted glass, rims, light under the frame, lamps on the roof, horns. Included by rigit_list_play.as.
//
// It is chosen in the decal shop (the Extras page of rigit_livery.as) and travels with the parts, behind the livery in the same text (Rig.deco, Item.deco):
//   1,1^flames,0,...$t2,g5,b1,h3        the cab keeps glass, light under the frame, roof lights, horn and what is switched off (o)
//   $r4                                 a wheel keeps the finish of its rim
// So a save, a friend, a buyer and a part on the floor all get it along with the rest, and nothing else has to know about it.
// Never in there: ; ! | ~ # and tabs, other texts are cut at those. Letters nobody knows are kept and do nothing.
// The meshes, pictures and materials come from tools/build_custom.py, the horns from tools/sounds.py.

const string CS_SEP = "$"; const int CS_ROOF = 1, CS_GLOW = 2;                                      // bits of what is switched off
const array<string> CS_TINT = {"None", "Light", "Medium", "Dark", "Limo"}, CS_BAR = {"None", "LED bar", "Round lamps", "Cab lights"}, CS_HORN = {"Stock", "Air horns", "Big rig", "Ahooga", "La Cucaracha"};
const array<string> CS_RIM = {"As they came", "Gloss black", "Gunmetal", "White", "Bronze", "Gold", "Red", "Blue", "Polished"}, CS_GLOWN = {"None", "White", "Red", "Orange", "Green", "Teal", "Blue", "Purple", "Pink"};
const array<int> CS_RIMC = {0x6b7378, 0x1a1b1d, 0x52575e, 0xeaeae6, 0x8e6238, 0xcea442, 0xa81e1a, 0x2250a4, 0xdee2e8}, CS_GLOWC = {0x2c343b, 0xebf0ff, 0xff1812, 0xff700a, 0x1eff3c, 0x00ebd7, 0x1446ff, 0x961eff, 0xff28aa};
const array<float> CS_TINTP = {0, 60, 80, 110, 140}, CS_BARP = {0, 260, 190, 70}, CS_HORNP = {0, 90, 120, 60, 80}; const float CS_RIMP = 40.f, CS_GLOWP = 220.f;
const array<string> CS_BARM = {"", "rigit_custom_bar", "rigit_custom_lamps", "rigit_custom_cabs"}, CS_HORNS = {"", "_air", "_rig", "_ahooga", "_cucaracha"};

// ---------------------------------------------------------------- in the text of a part
string lvOnly(string deco) { int i = deco.findFirst(CS_SEP); return i < 0 ? deco : deco.substr(0, i); }
string csOnly(string deco) { int i = deco.findFirst(CS_SEP); return i < 0 ? "" : deco.substr(i + 1); }
string csJoin(string livery, string extras) { return extras == "" ? livery : livery + CS_SEP + extras; }
int csGet(string deco, string key, int most)
{
    string s = csOnly(deco); if (s == "") return 0; array<string>@ f = s.split(",");
    for (uint i = 0; i < f.length(); i++) if (f[i].length() > 1 && f[i].substr(0, 1) == key) { int v = int(parseInt(f[i].substr(1))); return v < 0 || v > most ? 0 : v; } return 0;
}
string csPut(string extras, string key, int v)
{
    string o = ""; if (extras != "") { array<string>@ f = extras.split(","); for (uint i = 0; i < f.length(); i++) if (f[i] != "" && f[i].substr(0, 1) != key) o += (o == "" ? "" : ",") + f[i]; } return v == 0 ? o : o + (o == "" ? "" : ",") + key + v;
}

/// What a truck has, read out of its parts
class Extras
{
    int tint = 0, glow = 0, bar = 0, horn = 0, off = 0; array<int> rim(4);
    void read(Rig@ r)
    {
        string c = r.has(S_CAB) ? r.deco[S_CAB] : ""; tint = csGet(c, "t", 4); glow = csGet(c, "g", 8); bar = csGet(c, "b", 3); horn = csGet(c, "h", 4); off = csGet(c, "o", 3);
        for (int i = 0; i < 4; i++) rim[i] = r.has(S_WHEEL[i]) ? csGet(r.deco[S_WHEEL[i]], "r", 8) : 0;
    }
    string text() const { return tint + "," + glow + "," + bar + "," + horn + "," + rim[0] + "," + rim[1] + "," + rim[2] + "," + rim[3]; }
    void take(string s) { array<string>@ f = s.split(","); if (f.length() < 8) return; tint = parseInt(f[0]); glow = parseInt(f[1]); bar = parseInt(f[2]); horn = parseInt(f[3]); for (int i = 0; i < 4; i++) rim[i] = parseInt(f[4 + i]); }
    bool lit(int what) const { return (off & what) == 0; }
}
/// Glass, rims and horn: once, whenever a truck is dressed
void csFit(Extras@ x, BeamClass@ t)
{
    t.setGlass(x.tint == 0 ? "pickup_glass.png" : "rigit_custom_tint_" + x.tint + ".png"); t.setHorn("rigit/horn" + CS_HORNS[x.horn]);
    for (int i = 0; i < 4; i++) { int w = wheelNo(t, i); if (w >= 0) t.setRim(w, x.rim[i] == 0 ? "" : "rigit_custom_rim_" + x.rim[i]); }
}
void csDress(Rig@ r, BeamClass@ t) { Extras x; x.read(r); csFit(x, t); }
/// The same on a cab or a wheel that lies about
void csDressItem(ItemClass@ a, string kind, string deco)
{
    if (csOnly(deco) == "") return; const string rg = "RigItItemsRG"; int rim = csGet(deco, "r", 8), tint = csGet(deco, "t", 4), bar = csGet(deco, "b", 3);
    if ((isWheel(kind) || isRim(kind)) && rim > 0) a.setMaterial(0, "rigit_custom_rim_" + rim, rg); if (kind.findFirst("cab_") != 0) return;
    if (tint > 0) a.setMaterial(1, "rigit_custom_glass_" + tint, rg); int c = KC_ID.find(kind); if (bar > 0 && c >= 0) { a.detachAll(); a.attach(CS_BARM[bar] + ".mesh", csRoof(kind) - KC_LO[c]); }
}
/// Middle of the roof's front edge, where the lights stand, and the switches under it
vector3 csRoof(string cab) { return kumoBody(cab) ? vector3(cab == "cab_kumo_coupe" ? 1.16f : 1.18f, cab == "cab_kumo_coupe" ? 1.355f : 1.388f, 0.f) : isVan(cab) ? vector3(1.40f, 2.03f, 0.f) : vector3(1.32f, 1.785f, 0.f); }
vector3 csPanel(Rig@ r) { return domePlace(r) + vector3(-0.15f, 0.f, 0.f); }

// ---------------------------------------------------------------- the switches, by hand and by key
int csOver = 0;
int csFitted(Rig@ r) { if (!r.has(S_CAB)) return 0; string c = r.deco[S_CAB]; int b = csGet(c, "b", 3); return (b == 1 || b == 2 ? CS_ROOF : 0) + (csGet(c, "g", 8) > 0 ? CS_GLOW : 0); }       // cab lights come on with the headlights
/// How far the dot is from the nearer one of the two rockers, see rigit_cab.as
float csEyed(Rig@ r, BeamClass@ t)
{
    int have = csFitted(r); csOver = 0; if (have == 0) return 9.f; vector3 p = csPanel(r) - vector3(0, 0.012f, 0); float a = (have & CS_ROOF) != 0 ? aimOff(fromTruck(t, p + vector3(0, 0, 0.03f))) : 9.f, b = (have & CS_GLOW) != 0 ? aimOff(fromTruck(t, p - vector3(0, 0, 0.03f))) : 9.f;
    csOver = a <= b ? CS_ROOF : CS_GLOW; return a < b ? a : b;
}
string csWord(Rig@ r) { bool on = (csGet(r.deco[S_CAB], "o", 3) & csOver) == 0; return (csOver == CS_ROOF ? "Roof lights " : "Underglow ") + (on ? "off" : "on") + (csOver == CS_ROOF ? "  (L)" : csFitted(r) == CS_GLOW ? "  (L)" : "  (Shift + L)"); }
void csFlip(Rig@ r, BeamClass@ t, int what)
{
    string d = r.deco[S_CAB]; r.deco[S_CAB] = csJoin(lvOnly(d), csPut(csOnly(d), "o", csGet(d, "o", 3) ^ what)); play("click", fromTruck(t, csPanel(r)), 0.6f); saveSoon();
}

class Custom : Feature
{
    array<string> name; array<Ogre::SceneNode@> node; array<bool> used; array<string> pools, poolWas; int lampRoof = -1, lampGlow = -1; bool lWas = false;
    Custom() { id = "custom"; }
    void leave() override { name.resize(0); node.resize(0); used.resize(0); poolWas.resize(0); pools.resize(0); lampRoof = lampGlow = -1; lWas = false; }          // the map took them along
    /// One of these meshes, for this frame only. Whoever came last frame hands it on
    void show(string mesh, string skin, vector3 at, quaternion turn, vector3 size)
    {
        string k = mesh + skin; int i = -1; for (uint n = 0; n < name.length() && i < 0; n++) if (!used[n] && name[n] == k) i = n;
        if (i < 0)
        {
            Ogre::SceneNode@ s = spawnProp(mesh + ".mesh", at, 0.f); if (@s == null) return; if (skin != "") { Ogre::Entity@ e = cast<Ogre::Entity>(s.getAttachedObjects()[0]); if (@e != null) e.setMaterialName(skin, "RigItItemsRG"); }
            i = name.length(); name.insertLast(k); node.insertLast(s); used.insertLast(true);
        }
        used[i] = true; node[i].setPosition(at); node[i].setOrientation(turn); node[i].setScale(size); node[i].setVisible(true);
    }
    void pool(string n, string skin, vector3 from, vector3 dir, float len, float w0, float w1, float k) { if (k <= 0.01f) return; pools.insertLast(n); game.lightPool(n, skin, from, dir, 0.f, len, w0, w1, k); }
    void frame(float dt) override
    {
        for (uint i = 0; i < used.length(); i++) used[i] = false; poolWas = pools; pools.resize(0); keys(); float dark = darkness(); vector3 eye = game.getCameraPosition(); bool roofLamp = false, glowLamp = false; float nearRoof = 60.f, nearGlow = 25.f; int nR = 0, nG = 0;
        for (uint i = 0; i < actors.length(); i++)
        {
            BeamClass@ t = actors[i]; if (@t == null || t.getNodeCount() < 40 || !isRig(t)) continue; float far_ = flat(t.getPosition(), eye); if (far_ > 260.f || !hasFrame(t)) continue; Rig@ r = rigOf(t); if (@r == null || r.id != t.getInstanceId() || !r.has(S_CAB)) continue;
            bool shop = screen == SCR_LIVERY && r is lvRig; if (!shop && csOnly(r.deco[S_CAB]) == "") continue; Extras x; if (shop) { x = csNow; x.off = 0; } else x.read(r); if (x.bar == 0 && x.glow == 0) continue;
            vector3 o, ax, ay, az; frameOf(t, o, ax, ay, az); quaternion q(ax, ay, az); vector3 one(1, 1, 1); bool power = r.has(S_BATTERY); string cab = r.kind[S_CAB];
            if (x.bar > 0)
            {
                bool on = power && (x.bar == 3 ? t.getHeadlightsVisible() || shop : x.lit(CS_ROOF)); vector3 l = csRoof(cab), p = o + ax * l.x + ay * l.y; show(CS_BARM[x.bar], "", p, q, one); if (on) show(CS_BARM[x.bar] + "_on", "", p, q, one);
                if (on && x.bar < 3 && dark > 0.02f && !shop)
                {
                    float reach = x.bar == 1 ? 95.f : 75.f; if (nR < 3 && far_ < 160.f) { vector3 from = o - ax * 1.3f + vector3(0, 0.3f - r.rideUp(), 0); game.lightPool("cs_roof" + nR, "rigit_beam", from, ax * -1.f, 0.6f, reach, 4.5f, x.bar == 1 ? 46.f : 34.f, dark * (x.bar == 1 ? 1.f : 0.8f)); pools.insertLast("cs_roof" + nR); nR++; }
                    if (far_ < nearRoof) { nearRoof = far_; roofLamp = true; if (lampRoof < 0) lampRoof = game.addLamp(p, color(1, 1, 1, 1), 55.f, 52.f); float k = 0.75f * dark; game.aimLamp(lampRoof, p + ay * 0.1f - ax * 0.25f, ax * -1.f - ay * 0.04f); game.tintLamp(lampRoof, x.bar == 1 ? color(k * 0.95f, k * 0.98f, k, 1) : color(k, k * 0.93f, k * 0.76f, 1)); }
                }
            }
            if (x.glow > 0)
            {
                bool on = power && x.lit(CS_GLOW); string skin = on ? "rigit_custom_tube_" + x.glow : "rigit_custom_lens"; float back = r.slotPos(S_WHEEL[2]).x - 0.55f, y = 0.30f, a = 0.55f; vector3 in_ = o + ay * y;
                if (far_ < 90.f) for (int k = -1; k < 2; k += 2) show("rigit_custom_tube", skin, in_ + ax * a + az * (0.66f * k), q, vector3(back - a, 1, 1));
                if (on && (dark > 0.02f || shop) && nG < 4 && far_ < 130.f)
                {
                    float lit = shop ? max(dark, 0.6f) : dark;                                      // in the shop you see what you get, by day as well
                    float len = r.tail() + 3.4f, mid = (r.tail() - 0.95f) * 0.5f; vector3 from = o + ax * (mid + len * 0.5f) + vector3(0, 0.35f - r.rideUp(), 0); pool("cs_glow" + x.glow + "_" + nG, "rigit_custom_pool_" + x.glow, from, ax * -1.f, len, 4.2f, 4.2f, lit * 0.9f); nG++;
                    if (far_ < nearGlow) { nearGlow = far_; glowLamp = true; if (lampGlow < 0) lampGlow = game.addLamp(from, color(1, 1, 1, 1), 2.6f); color c = rgb(CS_GLOWC[x.glow]); float k = 0.8f * lit; game.aimLamp(lampGlow, o + ax * mid + ay * 0.16f, vector3(0, 0, 0)); game.tintLamp(lampGlow, color(c.r * k, c.g * k, c.b * k, 1)); }
                }
            }
            if (csFitted(r) != 0 && t is me && ownEyes(t)) show("rigit_custom_switches", "", o + ax * csPanel(r).x + ay * csPanel(r).y, q, one);
        }
        for (uint i = 0; i < used.length(); i++) if (!used[i]) node[i].setVisible(false);
        for (uint i = 0; i < poolWas.length(); i++) if (pools.find(poolWas[i]) < 0) game.lightPool(poolWas[i], "rigit_beam", pos, fwd, 0, 1, 1, 1, 0.f);
        if (lampRoof >= 0) game.setLamp(lampRoof, roofLamp); if (lampGlow >= 0) game.setLamp(lampGlow, glowLamp);
    }
    /// L: roof lights, or what there is; with Shift the light underneath
    void keys()
    {
        bool l = inputs.isKeyDown(KC_L), edge = l && !lWas; lWas = l; if (!edge || @me == null || screen != SCR_NONE || menuId != "" || !hasFrame(me)) return; Rig@ r = rigOf(me); if (@r == null || r.id != me.getInstanceId()) return;
        int have = csFitted(r), what = have == (CS_ROOF | CS_GLOW) ? (inputs.isKeyDown(KC_LSHIFT) || inputs.isKeyDown(KC_RSHIFT) ? CS_GLOW : CS_ROOF) : have; if (what != 0) csFlip(r, me, what);
    }
}

// ---------------------------------------------------------------- in the shop: the Extras page
Extras csNow, csWas;
void csOpen(Rig@ r) { csNow.read(r); csWas.read(r); }
/// What the paid work leaves in the text of a part. livery: its decals
string csKeep(Rig@ r, int s, string livery)
{
    string e = csOnly(r.deco[s]);
    if (s == S_CAB) { e = csPut(csPut(csPut(csPut(e, "t", csNow.tint), "g", csNow.glow), "b", csNow.bar), "h", csNow.horn); int off = csNow.off; if (csNow.bar != csWas.bar || csNow.bar == 0) off = off & ~CS_ROOF; if (csNow.glow != csWas.glow || csNow.glow == 0) off = off & ~CS_GLOW; e = csPut(e, "o", off); }
    int w = S_WHEEL.find(s); if (w >= 0) e = csPut(e, "r", csNow.rim[w]); return r.has(s) ? csJoin(livery, e) : "";
}
/// Only what is new on the truck costs money, taking something off is free
float csBill(array<string>@ L, array<float>@ C)
{
    float c = 0.f; int n = 0; for (int i = 0; i < 4; i++) if (csNow.rim[i] != csWas.rim[i] && csNow.rim[i] > 0) n++;
    if (csNow.tint != csWas.tint && csNow.tint > 0) { L.insertLast("Tinted glass, " + lower(CS_TINT[csNow.tint])); C.insertLast(CS_TINTP[csNow.tint]); }
    if (n > 0) { L.insertLast("Rims, " + lower(CS_RIM[csRim()]) + (n < 4 ? ", " + n : "")); C.insertLast(CS_RIMP * n); }
    if (csNow.glow != csWas.glow && csNow.glow > 0) { L.insertLast("Underglow, " + lower(CS_GLOWN[csNow.glow])); C.insertLast(CS_GLOWP); }
    if (csNow.bar != csWas.bar && csNow.bar > 0) { L.insertLast(csNow.bar == 1 ? "LED bar on the roof" : csNow.bar == 2 ? "Round lamps on the roof" : "Cab lights"); C.insertLast(CS_BARP[csNow.bar]); }
    if (csNow.horn != csWas.horn && csNow.horn > 0) { L.insertLast("Horn: " + CS_HORN[csNow.horn]); C.insertLast(CS_HORNP[csNow.horn]); }
    for (uint i = 0; i < C.length(); i++) c += C[i]; return c;
}
float csPrice() { array<string> L; array<float> C; return csBill(L, C); }
int csLines() { array<string> L; array<float> C; csBill(L, C); return L.length(); }
int csRim() { for (int i = 0; i < 4; i++) if (csNow.rim[i] != csWas.rim[i] && csNow.rim[i] > 0) return csNow.rim[i]; return csNow.rim[0]; }
/// What it adds to the worth of a vehicle that is sold
float csWorth(Rig@ r) { Extras x; x.read(r); float c = CS_TINTP[x.tint] + CS_BARP[x.bar] + CS_HORNP[x.horn] + (x.glow > 0 ? CS_GLOWP : 0.f); for (int i = 0; i < 4; i++) if (x.rim[i] > 0) c += CS_RIMP; return c * 0.5f; }
string csTold() { int have = csFitted(lvRig); return have == 0 ? "" : have == CS_ROOF ? "L switches the roof lights" : have == CS_GLOW ? "L switches the underglow" : "L switches the roof lights, Shift + L the underglow"; }

vector2 csPen;                                                                                      // where the page goes on
int csRow(float wd, string title, float price, const array<string> &in N, int now_, int cols)
{
    color w(1,1,1,1); int got = -1; vector2 p = csPen; txt(F_BOLD, 20, p, w, title); txtRight(F_TEXT, 18, p + vector2(wd, 2 * U), LV_DIM, price > 0.f ? cash(price) : ""); p.y += 30 * U; float g = 6 * U, z = (wd - (cols - 1) * g) / cols, h = 34 * U;
    for (uint i = 0; i < N.length(); i++) if (button(p + vector2((i % cols) * (z + g), (i / cols) * (h + g)), vector2(z, h), N[i], int(i) == now_ ? LV_GOLD : LV_BTN, int(i) == now_ ? LV_INK : w, true, 5, 17)) got = i;
    p.y += ((N.length() + cols - 1) / cols) * (h + g) + 12 * U; csPen = p; return got;
}
int csDots(float wd, string title, float price, const array<string> &in N, const array<int> &in C, int now_)
{
    color w(1,1,1,1); int got = -1; vector2 p = csPen; string n = now_ >= 0 ? N[now_] : "Mixed"; txt(F_BOLD, 20, p, w, title); txt(F_TEXT, 18, p + vector2(wide(F_BOLD, 20, title) + 12 * U, 2 * U), LV_GOLD, n); txtRight(F_TEXT, 18, p + vector2(wd, 2 * U), LV_DIM, price > 0.f ? cash(price) : ""); p.y += 32 * U; float g = 7 * U, z = (wd - (N.length() - 1) * g) / N.length();
    for (uint i = 0; i < N.length(); i++)
    {
        vector2 q = p + vector2(i * (z + g), 0), s(z, z); if (int(i) == now_) fillBox(q - vector2(3, 3) * U, s + vector2(6, 6) * U, w, 7); fillBox(q, s, rgb(C[i]), 5); if (i == 0) dl.AddLine(q + vector2(z * 0.24f, z * 0.76f), q + vector2(z * 0.76f, z * 0.24f), w, 2.5f * U); if (hit(q, s)) got = i;
    }
    p.y += z + 16 * U; csPen = p; return got;
}
void csPage(vector2 p, float wd)
{
    csPen = p; int got = csRow(wd, "Window tint", CS_TINTP[csNow.tint], CS_TINT, csNow.tint, 5); if (got >= 0) { csNow.tint = got; lvDirty = true; }
    int same = -2, on = 0; for (int i = 0; i < 4; i++) if (lvRig.has(S_WHEEL[i])) { on++; same = same == -2 || same == csNow.rim[i] ? csNow.rim[i] : -1; }                  // a wheel that is off gets nothing and costs nothing
    if (on > 0) got = csDots(wd, "Rims", on * CS_RIMP, CS_RIM, CS_RIMC, same); else got = -1; if (got >= 0) { for (int i = 0; i < 4; i++) if (lvRig.has(S_WHEEL[i])) csNow.rim[i] = got; lvDirty = true; }
    got = csDots(wd, "Underglow", CS_GLOWP, CS_GLOWN, CS_GLOWC, csNow.glow); if (got >= 0) { csNow.glow = got; lvDirty = true; }
    got = csRow(wd, "Roof lights", CS_BARP[csNow.bar], CS_BAR, csNow.bar, 2); if (got >= 0) { csNow.bar = got; lvDirty = true; }
    got = csRow(wd, "Horn", CS_HORNP[csNow.horn], CS_HORN, csNow.horn, 2); if (got >= 0) { csNow.horn = got; lvDirty = true; play("tryhorn" + (got == 0 ? "_stock" : CS_HORNS[got]), lvFrom(vector3(-0.4f, 0.8f, 0)), 0.8f); }
    txt(F_TEXT, 18, csPen, LV_DIM, "On the road, L switches the roof lights and Shift + L the underglow. Cab lights come on with the headlights. Taking something off is free.", wd);
}
