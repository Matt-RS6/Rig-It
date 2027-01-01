// Rig It: tires. They hold air, wear, pick up nails and come off their rims. Included by rigit_game.as.
#include "rigit_wheel_data.as"      // written by tools/export_items.py: sizes, prices
// A wheel, a rim and a tire are three things to carry: wheel_kc = rim_kc + tire_k14w, wheel_kc-k14 = rim_kc + tire_k14. A tire goes on rims of its own
// diameter that are neither too narrow nor too wide for it. The air in one is in Item.fuel, on a truck in Rig.psi:
// pounds per square inch, plus 100 if it has a hole in it.

const float PSI_GOOD = 35.f, PSI_POP = 62.f, HOLE = 100.f;
bool isRim(string k) { return k == "rim" || k.findFirst("rim_") == 0; }
bool isTire(string k) { return k == "tire" || k.findFirst("tire_") == 0; }
int rimNo(string k) { return RM_ID.find(k); }
int tireNo(string k) { return TR_ID.find(k); }
string rimOf(string wheel) { int i = WH_ID.find(wheel); return i < 0 ? "" : WH_RIM[i]; }
string tireOf(string wheel) { int i = WH_ID.find(wheel); return i < 0 ? "" : WH_TIRE[i]; }
/// The wheel these two make, "" if they don't go together
string wheelFrom(string rim, string tire) { for (uint i = 0; i < WH_ID.length(); i++) if (WH_RIM[i] == rim && WH_TIRE[i] == tire) return WH_ID[i]; return ""; }
/// Comes from the shop like this: a rim with the tire it is meant for. The rest is made with a wrench
bool mixedWheel(string k) { int i = WH_ID.find(k); return i >= 0 && RM_TIRE[rimNo(WH_RIM[i])] != WH_TIRE[i]; }
/// Whose picture shows it
string pictured(string k) { int i = WH_ID.find(k); return i >= 0 ? "wheel" + WH_RIM[i].substr(3) : isRim(k) ? "wheel" + k.substr(3) : k; }
string newTireName(string k) { int i = TR_OLD.find(k); return i < 0 ? k : TR_NEW[i]; }
string whyNot(string rim, string tire)
{
    int r = rimNo(rim), t = tireNo(tire); if (r < 0 || t < 0) return "Those two don't go together"; if (RM_DIA[r] != TR_DIA[t]) return "A " + TR_SIZE[t] + " needs a " + TR_DIA[t] + "-inch rim. This one is " + RM_SIZE[r];
    return RM_KUMO[r] != TR_KUMO[t] ? "Wrong kind of rim for that tire" : "A " + TR_SIZE[t] + " needs a rim " + f1(TR_MIN[t]) + " to " + f1(TR_MAX[t]) + " inches wide. This one is " + RM_SIZE[r];
}
string sizeName(string k) { int i = tireNo(k); if (i >= 0) return TR_SIZE[i]; i = rimNo(k); if (i >= 0) return RM_SIZE[i]; i = WH_ID.find(k); return i < 0 ? "" : sizeName(WH_RIM[i]) + ", " + sizeName(WH_TIRE[i]); }
float psiOf(float v) { return v >= HOLE ? v - HOLE : v; }
bool holed(float v) { return v >= HOLE; }
float withPsi(float v, float p) { return (holed(v) ? HOLE : 0.f) + clamp(p, 0.f, 99.f); }
string psiText(float v) { return int(psiOf(v) + 0.5f) + " psi"; }
/// How much an eye can tell without a gauge
string airLook(float v) { float p = psiOf(v); return p < 5.f ? "Flat" : p < 20.f ? "Low on air" : p > 48.f ? "Hard as a rock" : ""; }

// ---------------------------------------------------------------- on the road

float holeTime = 0.f, tireSlow = 0.f; bool hissed = false;
/// The tires of the truck you use: leaks go on while it stands. Called every frame with that truck
void tiresFrame(BeamClass@ t, float dt)
{
    if (@t == null || !hasFrame(t)) return; Rig@ r = rigOf(t); tireSlow += dt; if (tireSlow < 0.5f) return; float d = tireSlow; tireSlow = 0.f; bool change = false;
    for (int i = 0; i < 4; i++) { if (!r.has(S_WHEEL[i])) continue; float v = r.psi[i], p = psiOf(v); if (p <= 0.f) continue; r.psi[i] = withPsi(v, p - d * (holed(v) ? 0.075f * (0.4f + p / PSI_GOOD) : 0.00012f)); if (holed(v)) change = true; }
    if (change) for (int i = 0; i < 4; i++) applyWheel(r, t, i);
}
/// Wear from driving: m metres at so many metres per second. Little air, spinning and hard braking cost the most
float holeKm = 0.f, holeOdo = -1000.f;                         // since the last time the road was asked for a nail; where the last one was
void wearTires(Rig@ r, BeamClass@ t, float km, float speed, bool braking)
{
    holeKm += km; bool asks = holeKm > 0.8f; if (holeOdo > r.odo) holeOdo = -1000.f;
    for (int i = 0; i < 4; i++)
    {
        int s = S_WHEEL[i]; if (!r.has(s)) continue; float p = psiOf(r.psi[i]), k = p < 28.f ? 1.f + (28.f - p) * 0.10f : p > 42.f ? 1.4f : 1.f; int w = wheelNo(t, i);
        float slip = w >= 0 && t.isWheelOnGround(w) ? clamp(abs(abs(t.getWheelSpin(w)) - speed), 0.f, 30.f) : 0.f; if (slip < 1.2f + 0.07f * speed) slip = 0.f;
        r.cond[s] = clamp(r.cond[s] - km * 0.0007f * k - (braking && speed > 5.f ? km * 0.003f : 0.f) - slip * frameTime * 0.00003f - (p < 6.f && speed > 4.f ? km * 0.06f : 0.f), 0.f, 1.f);
        // a nail, a shard, a pothole: once in five thousand miles or so on good tires. Below a fifth of the tread they find you sooner. Asked once every half mile, not every frame
        if (!asks || tutStep >= 0 || holed(r.psi[i]) || p <= 8.f || r.odo - holeOdo < 160.f) {}
        else { float bald = clamp((0.2f - r.cond[s]) * 5.f, 0.f, 1.f); if (game.rangeRandom(0.f, 1.f) < holeKm * (0.00003f + 0.004f * bald * bald)) { holeOdo = r.odo; r.psi[i] += HOLE; play("hiss", pos, 0.7f); say("Something sharp on the road. The " + W_NAME[i] + " tire is losing air", 5.f); saveSoon(); } }
        if (r.cond[s] <= 0.f && p > 10.f && speed > 8.f && !holed(r.psi[i])) { r.psi[i] = HOLE; play("tire_pop", pos, 1.f); bad("The " + W_NAME[i] + " tire blew out"); saveSoon(); }
    }
    if (asks) holeKm = 0.f; hissed = false;
}
/// For applyWheel(): how it holds the road, and how stiff it is
float airGrip(float v) { float p = psiOf(v); return p < 25.f ? 0.74f + 0.26f * p / 25.f : p > 42.f ? 1.f - 0.012f * (p - 42.f) : 1.f; }

// ---------------------------------------------------------------- which tire is meant

Rig@ airRig = null; BeamClass@ airTruck = null; int airCorner = -1; ItemClass@ airItem = null;
/// The wheel in front of you: on a truck, or lying somewhere
bool findTire(float reach)
{
    @airHaul = null; airGood = PSI_GOOD;
    @airRig = null; @airTruck = null; @airItem = null; airCorner = -1; vector3 hand = pos + fwd * 0.65f + vector3(0, 0.45f, 0); float best = 99.f;
    for (uint n = 0; n < actors.length(); n++)
    {
        BeamClass@ t = actors[n]; if (!isRig(t) || !hasFrame(t) || flat(t.getVehiclePosition(), pos) > 9.f) continue; Rig@ r = rigOf(t);
        for (int i = 0; i < 4; i++) { if (!r.has(S_WHEEL[i])) continue; vector3 c = cornerPos(r, t, i); if (flat(c, hand) > reach || abs(c.y - hand.y) > 1.5f) continue; float s = aimOff(c) + 0.3f * flat(c, hand); if (s < best && aimOff(c) < 1.4f) { best = s; @airRig = r; @airTruck = t; airCorner = i; @airItem = null; } }
    }
    for (uint i = 0; i < things.length(); i++) { if (things[i].getId() == carryId || !isWheel(info(things[i]).kind)) continue; vector3 c = things[i].getPosition(); if (flat(c, hand) > reach || abs(c.y - hand.y) > 1.5f) continue; float s = aimOff(c) + 0.3f * flat(c, hand); if (s < best && aimOff(c) < 1.4f) { best = s; @airItem = things[i]; @airRig = null; @airTruck = null; } }
    return haulTire(reach, hand, best) < 90.f;
}
float airNow() { if (@airHaul != null) return airHaul.psi[airCorner]; return @airItem != null ? info(airItem).fuel : airRig.psi[airCorner]; }
void setAir(float v) { if (@airHaul != null) { airHaul.psi[airCorner] = v; haulWheel(airHaul, airTruck, airCorner); return; } if (@airItem != null) info(airItem).fuel = v; else { airRig.psi[airCorner] = v; applyWheel(airRig, airTruck, airCorner); } }
vector3 airAt() { if (@airHaul != null) return airTruck.getWheelCentre(airCorner); return @airItem != null ? airItem.getPosition() : cornerPos(airRig, airTruck, airCorner); }
string airName() { if (@airHaul != null) return upper1(haulCorner(airCorner)) + " tire, trailer"; return @airItem != null ? upper1(itemTitle(info(airItem).kind)) : upper1(W_NAME[airCorner]) + " tire"; }

// ---------------------------------------------------------------- the air hose

vector3 hoseFrom; float hoseReach = 0.f; int hoseItem = -1; array<Ogre::SceneNode@> hose; bool hoseShown = false; float pumpRun = 0.f;
/// The shop compressor nearest to you: in the first garage, in garages and warehouses you own
bool compressorAt(vector3 &out at)
{
    if (gLift.x != 0.f) { at = garagePoint(-1.0f, -5.6f, 0.95f); if (flat(at, pos) < 1.6f && facing(garagePoint(-1.0f, -6.6f), 0.35f)) return true; }
    for (uint i = 0; i < homes.length(); i++) { Place@ a = homes[i]; if (!a.mine || !a.built || !some(HK_AIR[a.kind]) || !a.has(pos)) continue; vector3 q = HK_AIR[a.kind]; at = a.p(q.x, q.z, 0.95f); if (flat(at, pos) < 1.6f && facing(a.p(q.x, q.z - 1.f), 0.35f)) return true; }
    return false;
}
void takeHose(vector3 from, float reach, int item) { hoseFrom = from; hoseReach = reach; hoseItem = item; tool = T_AIR; pumpRun = 1.5f; play("pick", pos); say("Point the hose at a tire. E adds air, Q lets it out, R puts it back", 4.5f); }
void offerTires()
{
    if (tool == T_AIR || tool == T_SPRAY || tool == T_BRUSH) return; ItemClass@ c = carried(); vector3 at;
    if (@c == null)
    {
        if (compressorAt(at) && on(at + vector3(0, -0.25f, 0), 0.95f)) offer("air:shop", "Take the air hose", 0.15f);
        ItemClass@ b = null; float bd = 1.25f; vector3 hand = pos + fwd * 0.65f + vector3(0, 0.35f, 0);
        for (uint i = 0; i < things.length(); i++) { string k = info(things[i]).kind; if (k != "compressor" && !isTire(k) && !isWheel(k)) continue; vector3 p = things[i].getPosition(); float d = hitItem(things[i]); if (d < 0.f) continue; d = ord(d); if ((p - hand).length() < 1.35f && d < bd && !(@workTruck() != null && inBed(workTruck(), p))) { bd = d; @b = things[i]; } }
        if (@b == null) return; Item@ it = info(b); string id = "" + b.getId();
        if (it.kind == "compressor") { offer("air:" + id, "Take its air hose", bd * 0.9f, 0.45f); offerTap("pick:" + id, "Pick it up"); }
        else if (isTire(it.kind) && holed(it.fuel) && barFind("patch") >= 0) { offer("tirefix:" + id, "Patch the hole", bd * 0.9f, 2.5f); offerTap("pick:" + id, "Pick it up"); }
        else if (isWheel(it.kind) && tool == T_WRENCH)
        {
            bool air = psiOf(it.fuel) > 1.f; offer((air ? "tireair:" : "tireoff:") + id, air ? "Let the air out" : "Take the tire off the rim", bd * 0.9f, air ? 1.2f : 2.8f); offerTap("pick:" + id, "Pick it up");
        }
        return;
    }
    // a tire in your hands and its rim on the floor, or the other way round
    string k = info(c).kind; if (!isRim(k) && !isTire(k)) return; vector3 hand = pos + fwd * 0.7f; ItemClass@ mate = null; float bd = 1.5f; string why = "";
    for (uint i = 0; i < things.length(); i++) { string m = info(things[i]).kind; if (things[i].getId() == carryId || !(isRim(k) ? isTire(m) : isRim(m))) continue; if (hitItem(things[i]) < 0.f) continue; float d = flat(things[i].getPosition(), hand); if (d > bd || abs(things[i].getPosition().y - pos.y) > 1.3f) continue; if (wheelFrom(isRim(k) ? k : m, isRim(k) ? m : k) == "") { why = whyNot(isRim(k) ? k : m, isRim(k) ? m : k); continue; } bd = d; @mate = things[i]; }
    if (@mate != null) offer("tireon:" + mate.getId(), isRim(k) ? "Put the rim in the tire" : "Put the tire on the rim", 0.3f, 2.8f); else if (why != "") sideHint = why;
}
bool tireAction(string id)
{
    array<string>@ f = id.split(":"); if (f.length() < 2) return false;
    if (f[0] == "air") { vector3 at; if (f[1] == "shop") { if (compressorAt(at)) takeHose(at, 10.f, -1); } else { ItemClass@ a = itemById(parseInt(f[1])); if (@a != null) takeHose(a.getPosition() + vector3(0, 0.2f, 0), 3.6f, a.getId()); } return true; }
    if (f[0].findFirst("tire") != 0) return false; ItemClass@ a = itemById(parseInt(f[1])); if (@a == null) return true; Item@ it = info(a); vector3 p = a.getPosition();
    if (f[0] == "tireair") { it.fuel = withPsi(it.fuel, 0.f); play("hiss", p, 0.8f); say("Flat. Now the tire will come off"); }
    else if (f[0] == "tirefix") { int b = barFind("patch"); if (b < 0) return true; int left = parseInt(barPart(bar_[b], 1)) - 1; bar_[b] = left > 0 ? "patch|" + left : ""; it.fuel = psiOf(it.fuel); play("part_on", p, 0.5f); good("Patched. " + (left > 0 ? left + " patches left" : "That was the last patch")); }
    else if (f[0] == "tireoff")
    {
        string rk = rimOf(it.kind), tk = tireOf(it.kind); if (rk == "" || tk == "") return true; float cond = it.cond, v = it.fuel, dirt = it.dirt; color c1 = it.c1, c2 = it.c2; string deco = it.deco; dropItem(a.getId()); vector3 side(-fwd.z, 0, fwd.x); p.y = game.getSurfaceHeight(vector3(p.x, p.y + 0.4f, p.z)) + 0.05f;
        ItemClass@ r = spawnItem(rk, p - side * 0.42f, 0.f), t = spawnItem(tk, p + side * 0.42f, 0.f, cond); quaternion lie = quaternion(radian(1.5708f), vector3(0, 0, 1));
        if (@r != null) { paintItem(r, c1, c2, dirt); lvDressItem(r, deco); r.carryTo(p - side * 0.42f + vector3(0, 0.14f, 0), lie); } if (@t != null) { info(t).fuel = holed(v) ? HOLE : 0.f; t.carryTo(p + side * 0.42f + vector3(0, 0.14f, 0), lie); }
        play("part_off", p, 0.8f); say(holed(v) ? "The tire is off. There is a hole in it: patch it, or put on another" : "The tire is off the rim");
    }
    else if (f[0] == "tireon")
    {
        ItemClass@ c = carried(); if (@c == null) return true; Item@ o = info(c), rim = isRim(o.kind) ? o : it, tire = isRim(o.kind) ? it : o; string wk = wheelFrom(rim.kind, tire.kind); if (wk == "") { bad(whyNot(rim.kind, tire.kind)); return true; } float cond = tire.cond, v = tire.fuel; color c1 = rim.c1, c2 = rim.c2; float dirt = rim.dirt; string deco = rim.deco;
        destroyCarried(); dropItem(a.getId()); p.y = game.getSurfaceHeight(vector3(p.x, p.y + 0.4f, p.z)) + 0.05f; ItemClass@ w = spawnItem(wk, p, 0.f, cond); if (@w == null) return true;
        paintItem(w, c1, c2, dirt); lvDressItem(w, deco); info(w).fuel = holed(v) ? HOLE : 0.f; w.carryTo(p + vector3(0, 0.14f, 0), quaternion(radian(1.5708f), vector3(0, 0, 1))); play("part_on", p); good("On the rim. Now it needs " + int(PSI_GOOD) + " psi");
    }
    saveSoon(); return true;
}
/// With the hose or the gauge in hand. True while it wants E and Q for itself
bool runAir(float dt)
{
    if (pumpRun > 0.f) { pumpRun -= dt; playLoop("compressor", hoseFrom, hoseItem < 0 ? 0.55f : 0.45f); }
    if (tool != T_AIR && tool != T_GAUGE) { showHose(false, pos); return false; }
    if (@me != null || carryId >= 0) { tool = T_NONE; showHose(false, pos); return false; }
    if (tool == T_AIR)
    {
        if (hoseItem >= 0) { ItemClass@ a = itemById(hoseItem); if (@a == null) { tool = T_NONE; return false; } hoseFrom = a.getPosition() + vector3(0, 0.2f, 0); }
        float far_ = flat(hoseFrom, pos); if (far_ > hoseReach + 0.5f) { tool = T_NONE; play("pick", pos); say("That's as far as the hose goes"); showHose(false, pos); return false; } if (far_ > hoseReach - 1.f) sideHint = "The hose is about to end here";
    }
    bool on = findTire(1.15f); float v = on ? airNow() : 0.f, p = psiOf(v); bool add = on && tool == T_AIR && eDown, let = on && inputs.isKeyDown(KC_Q);
    if (add)
    {
        float rate = hoseItem < 0 ? 3.2f : 1.1f; p += dt * rate; pumpRun = 2.2f; playLoop("air", airAt(), 0.6f);
        if (p > PSI_POP + (airGood - PSI_GOOD)) { play("tire_pop", airAt(), 1.f); if (@airHaul != null) airHaul.tire[airCorner] = 0.f; else if (@airItem != null) info(airItem).cond = 0.f; else airRig.cond[S_WHEEL[airCorner]] = 0.f; setAir(HOLE); bad("Bang. That was more than it could take"); eSpent = true; saveSoon(); return true; }
        setAir(withPsi(v, p)); saveSoon();
    }
    else if (let && p > 0.f) { setAir(withPsi(v, p - dt * 5.f)); playLoop("air", airAt(), 0.35f); saveSoon(); }
    if (tool == T_AIR) { vector3 h = pos + fwd * 0.42f + vector3(-fwd.z, 0, fwd.x) * 0.22f + vector3(0, 0.95f, 0); if (add) { vector3 q = airAt(); h = q + (pos - q).normalisedCopy() * 0.22f + vector3(0, 0.1f, 0); } showHose(true, h); if (add || let) game.personReach(3, airAt(), airAt(), 2); }
    drawGauge(on, on ? psiOf(airNow()) : 0.f, on && holed(v)); return true;
}
void showHose(bool on, vector3 to)
{
    if (!on) { if (hoseShown) { hoseShown = false; for (uint i = 0; i < hose.length(); i++) if (@hose[i] != null) hose[i].setVisible(false); } return; }
    const int N = 16; if (hose.length() == 0) for (int i = 0; i < N; i++) hose.insertLast(spawnProp("rigit_hose.mesh", to, 0)); hoseShown = true; float d = flat(hoseFrom, to), sag = clamp((hoseReach - d) * 0.35f, 0.15f, 1.2f), floor_ = pos.y + 0.03f; vector3 a = hoseFrom, side(-(to.z - hoseFrom.z), 0, to.x - hoseFrom.x); if (d > 0.1f) side = side * (1.f / d);
    for (int i = 0; i < N; i++)
    {
        float t = float(i + 1) / N; vector3 b = hoseFrom + (to - hoseFrom) * t; b.y -= sag * 4.f * t * (1.f - t); if (b.y < floor_) b.y = floor_; b = b + side * (sin(t * 6.2832f) * 0.25f * clamp(sag, 0.f, 1.f)); vector3 e = b - a; float l = e.length(); Ogre::SceneNode@ n = hose[i]; if (@n == null) { a = b; continue; }
        n.setVisible(true); n.setPosition(a); n.setScale(vector3(l + 0.01f, 1, 1)); vector3 x = e * (1.f / (l > 0.001f ? l : 1.f)), y(0, 1, 0), z = cross(x, y); if (z.length() < 0.01f) z = vector3(0, 0, 1); z = z.normalisedCopy(); y = cross(z, x); n.setOrientation(quaternion(x, y, z)); a = b;
    }
}
/// A round gauge beside the crosshair
void drawGauge(bool on, float p, bool hole)
{
    if (screen != SCR_NONE || menuId != "") return; DS = game.getDisplaySize(); U = DS.y / 1080.f; float k = DS.y < 900.f ? 1.2f : 1.f, R = 92.f * U * k; vector2 c(DS.x * 0.5f + 270.f * U * k, DS.y * 0.5f + 10.f * U); bool open = true;
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); ImGui::Begin("rigit_gauge", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    dl.AddCircleFilled(c, R, rgb(0x11161a, 0.92f), 48); dl.AddCircle(c, R, rgb(0xc9d1d6, 0.9f), 48, 5.f * U); arc(c, R * 0.80f, -135.f + 270.f * (airGood - 3.f) / 60.f, -135.f + 270.f * (airGood + 3.f) / 60.f, rgb(0x7fdc86), 7.f * U);
    for (int i = 0; i <= 12; i++) { float a = -135.f + 270.f * i / 12.f; vector2 d = dir(a); bool big = i % 2 == 0; dl.AddLine(c + d * R * (big ? 0.66f : 0.72f), c + d * R * 0.80f, rgb(0xffffff, 0.85f), (big ? 2.6f : 1.6f) * U); if (big) txtMid(F_BOLD, 15.f * k, c + d * R * 0.52f, rgb(0xffffff, 0.85f), "" + i * 5); }
    float a = -135.f + 270.f * clamp(on ? p : 0.f, 0.f, 62.f) / 60.f; dl.AddLine(c - dir(a) * R * 0.16f, c + dir(a) * R * 0.74f, rgb(0xff5a45), 4.f * U); dl.AddCircleFilled(c, 7.f * U, rgb(0xc9d1d6), 16);
    txtMid(F_HEAD, 26.f * k, c + vector2(0, R * 0.52f), rgb(0xffffff), on ? "" + int(p + 0.5f) : "--"); txtMid(F_TEXT, 14.f * k, c + vector2(0, R * 0.76f), rgb(0xb8bdc7), "psi");
    string t = on ? airName() : tool == T_AIR ? "Go up to a tire" : "Hold it to a tire", n = !on ? "" : hole ? "It has a hole in it" : p < airGood - 3.f ? "Should be " + int(airGood) : p > airGood + 5.f ? "Too much, let some out" : "Just right", h = !on ? "" : tool == T_AIR ? "E add air    Q let out" : "Q let some out";
    float w = 236.f * U * k, h_ = (n == "" ? 34.f : 86.f) * U * k; vector2 b(c.x - w * 0.5f, c.y + R + 10.f * U); dl.AddRectFilled(b, b + vector2(w, h_), rgb(0x11161a, 0.90f), 9.f * U);
    txtMid(F_BOLD, 20.f * k, vector2(c.x, b.y + 17.f * U * k), rgb(0xffffff), t); if (n != "") { txtMid(F_TEXT, 18.f * k, vector2(c.x, b.y + 42.f * U * k), hole || p < 25.f ? rgb(0xffc043) : rgb(0xc9d1d6), n); txtMid(F_TEXT, 17.f * k, vector2(c.x, b.y + 66.f * U * k), rgb(0xffd152), h); }
    ImGui::End();
}
