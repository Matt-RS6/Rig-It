// Rig It: the box on a Kumo's roof holds things, like a cabinet that comes along. What is in it stands in Rig.box and travels with the car's settings
// (adjText in rigit_tune.as): saved, traded and told to the others like the rest. Included by rigit_list_home.as.

const int BOX_N = 16; const float BOX_KG = 23.f;          // things, and how heavy one may be (50 lb): it is over your head
Rig@ roofBox = null;                                      // the one that is open
bool inRoofBox() { return @roofBox != null && stored is roofBox.boxed; }
int storeRoom() { if (bikeRoom > 0) for (uint i = 0; i < bikes.length(); i++) if (stored is bikes[i].boxed) return bikeRoom; return inRoofBox() ? BOX_N : STORE_N; }
bool boxable(Item@ it) { int k = kindOf(it.kind); return storable(it) && !isWheel(it.kind) && !isTire(it.kind) && it.kind != "floor_jack" && it.kind != "compressor" && (k < 0 || (KD_KG[k] <= BOX_KG && KD_ID[k].findFirst("k_door") < 0 && KD_ID[k].findFirst("door_") < 0)); }

// letters, numbers and . _ - stay what they are, the rest is written as %41: so the text fits between any commas, bars and spaces
string boxCode(string s) { string o = ""; const string H = "0123456789ABCDEF"; for (uint i = 0; i < s.length(); i++) { uint c = s[i]; if ((c >= 48 && c <= 57) || (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || c == 46 || c == 95 || c == 45) o += s.substr(i, 1); else o += "%" + H.substr(c / 16, 1) + H.substr(c % 16, 1); } return o; }
string boxPlain(string s) { string o = ""; for (uint i = 0; i < s.length(); i++) { if (s[i] != 37 || i + 2 >= s.length()) { o += s.substr(i, 1); continue; } string t = " "; t[0] = uint8(parseInt(s.substr(i + 1, 2), 16)); o += t; i += 2; } return o; }
string boxText(const Rig@ r) { if (r.boxed.length() == 0) return ""; string o = ","; for (uint i = 0; i < r.boxed.length(); i++) o += (i > 0 ? "/" : "") + boxCode(r.boxed[i]); return o; }
void boxFrom(Rig@ r, string s) { r.boxed.resize(0); if (s == "") return; array<string>@ a = s.split("/"); for (uint i = 0; i < a.length() && int(i) < BOX_N; i++) if (a[i] != "") r.boxed.insertLast(boxPlain(a[i])); }
/// How far back its middle is, and half its length: see on_roof() in tools/kumo/looks.py
float boxAt(const Rig@ r, float &out len) { int b = bodyNo(r); float x0 = b == 1 ? 1.16f : b == 3 ? 1.14f : 1.18f, x1 = b == 0 ? 2.12f : b == 1 ? 1.96f : b == 2 ? 2.55f : 1.82f; len = (x1 - x0) * 0.5f; return (x0 + x1) * 0.5f; }
class RoofBox : Feature
{
    RoofBox() { id = "roofbox"; }
    void leave() override { @roofBox = null; }
    void offers(BeamClass@ t) override
    {
        if (tool == T_WRENCH || tool == T_SPRAY || tool == T_BRUSH || tool == T_AIR) return;
        for (uint n = 0; n < actors.length(); n++)
        {
            BeamClass@ a = actors[n]; if (!isRig(a) || !hasFrame(a) || flat(a.getVehiclePosition(), pos) > 5.f) continue; Rig@ r = rigOf(a); if (!isKumo(r) || r.kind[slotOf("roof")] != "k_roofbox") continue;
            float len, x = boxAt(r, len); vector3 c = fromTruck(a, vector3(x, bodyNo(r) == 1 ? 1.54f : 1.58f, 0)); float d = flat(c, pos); if (d > 2.3f || abs(pos.y - a.getVehiclePosition().y) > 2.5f || !on(c, 0.55f)) continue;
            ItemClass@ h = carried(); if (@h == null) { offer("roofbox:open:" + a.getInstanceId(), r.boxed.length() == 0 ? "Open the roof box" : "Open the roof box, " + r.boxed.length() + " in it", 0.6f); return; }
            if (boxable(info(h))) offer("roofbox:in:" + a.getInstanceId(), "Put it in the roof box", 0.25f); else sideHint = "Too big or too heavy for the roof box"; return;
        }
    }
    void action(string what, BeamClass@ t) override
    {
        array<string>@ f = what.split(":"); BeamClass@ a = f.length() > 1 ? actorById(parseInt(f[1])) : null; if (@a == null) return; Rig@ r = rigOf(a); @roofBox = r; @stored = r.boxed;
        if (f[0] == "in") { if (putAway()) play("door_shut", pos, 0.3f); } else { play("door_open", pos, 0.4f); openScreen(SCR_STORE); }
    }
}
