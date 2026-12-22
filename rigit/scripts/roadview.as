#include "rigit_parts_data.as"
// trucks in a row, pictures from places given in each truck's own frame. T: "preset:slot=kind:..", V: "truck,x,y,z,lookx,looky,lookz"
array<string> T = {"Standard", "Short bed:lift=lift_2:wheels=wheel_33", "Lifted", "Wide and tall", "Step side:wheels=wheel_wide", "Panel van", "Passenger van", "SUV long:lift=lift_6:wheels=wheel_35:flares=1", "Fifth wheel:lift=lift_6", "Tow truck:lift=lift_4"}; array<string> V = {"3,-4.2,1.6,3.6,1.4,0.7,0", "3,7.5,1.8,3.6,3,0.7,0", "4,6.6,2.0,3.4,2.6,0.7,0", "4,-3.5,1.4,3.6,1.4,0.7,0", "5,-4.2,1.6,3.8,1.8,0.9,0", "5,8.5,1.8,3.2,3,0.9,0", "6,6.5,2.2,-4.2,2.8,0.9,0", "6,2.5,1.4,7.5,2.4,0.9,0", "7,8,1.9,4.2,2.6,0.8,0", "1,-3.8,1.2,3.4,1.4,0.6,0", "8,8.4,2.6,3.4,3.2,0.8,0", "9,8.4,2.2,3.4,3.2,0.8,0", "3,1.2,0.1,2.6,0.0,0.3,0", "3,4.5,0.1,2.4,3.6,0.35,0", "2,2.0,1.0,8.0,2.0,0.7,0", "0,2.0,1.0,8.0,2.0,0.7,0"}; array<BeamClass@> B; float t = 0; int at_ = -1; bool was = false, told = false; vector3 P, L; void main() {}
string f(float v) { return formatFloat(v, "", 0, 3); }
string cfg(string spec, int &out fr)
{
    array<string>@ q = spec.split(":"); int p = PRESET_NAME.find(q[0]); fr = PRESET_FRAME[p]; array<string>@ a = PRESET_PARTS[p].split(" "); dictionary d; for (uint i = 0; i < a.length(); i++) { array<string>@ e = a[i].split("="); d.set(e[0], e[1]); }
    for (uint i = 1; i < q.length(); i++) { array<string>@ e = q[i].split("="); if (e[0] == "f") { fr = parseInt(e[1]); continue; } if (e[0] == "wheels") { for (uint k = 0; k < 4; k++) d.set("wheel_" + (k == 0 ? "FR" : k == 1 ? "FL" : k == 2 ? "RR" : "RL"), e[1]); continue; } if (e[0] == "flares") { d.set("flare_FL", "flare_front"); d.set("flare_FR", "flare_front"); d.set("flare_RL", "flare_rear"); d.set("flare_RR", "flare_rear"); continue; } if (e[1] == "none") d.delete(e[0]); else d.set(e[0], e[1]); }
    string s = "f" + fr + "+"; array<string>@ K = d.getKeys(); for (uint i = 0; i < K.length(); i++) { string v; d.get(K[i], v); if (K[i].findFirst("pads") == 0) continue; s += K[i] + "+"; if (v != K[i]) s += v + "+"; if (K[i].findFirst("wheel_") == 0 && v != "wheel") s += K[i] + "." + v + "+"; } return s;
}
vector3 nd(BeamClass@ b, string s) { return b.getNodePosition(b.getNodeByName(s)); }
void axes(BeamClass@ b, vector3 &out o, vector3 &out x, vector3 &out y, vector3 &out z) { o = nd(b, "fr_A3Rd"); x = (nd(b, "fr_A5Rd") - o).normalisedCopy(); z = (nd(b, "fr_A3Ld") - o).normalisedCopy(); y = vector3(z.y*x.z - z.z*x.y, z.z*x.x - z.x*x.z, z.x*x.y - z.y*x.x); o = o - x * 0.90f - y * 0.305f + z * 0.44f; }
void frameStep(float dt)
{
    t += dt; if (t < 2.f) return;
    if (B.length() < T.length()) { int fr = 1; string c = cfg(T[B.length()], fr); BeamClass@ b = game.spawnRig("rigit_pickup.truck", vector3(760 + 9.f * B.length(), 0, 900), 90, c); B.insertLast(b); if (@b == null) game.log("[RigItTest] no truck " + c); else { b.setParkingBrake(true); EngineClass@ e = b.getEngine(); if (@e != null && e.isRunning()) e.switchOff(); } return; }
    if (t > 14.f && !told) { told = true; for (uint i = 0; i < B.length(); i++) { vector3 o, x, y, z; axes(B[i], o, x, y, z); float g = game.getGroundHeight(o + vector3(0,1,0)); string s = "[RigItTest] " + T[i] + " kg " + f(B[i].getTotalMass(true)) + " origin " + f(o.y - g) + " pitch " + f(x.y * 57.3f) + " roll " + f(z.y * 57.3f); if (B[i].getNodeByName("hL_AI") >= 0) s += " hub " + f(nd(B[i], "hL_AI").y - g) + " axle " + f(nd(B[i], "ax_LI").y - g) + " nodes " + B[i].getNodeCount(); game.log(s); } }
    bool d = inputs.isKeyDown(KC_F9); if (d && !was)
    {
        at_++; if (at_ < int(V.length())) { array<string>@ q = V[at_].split(","); BeamClass@ b = B[parseInt(q[0])]; vector3 o, x, y, z; axes(b, o, x, y, z); array<float> f6; for (uint i = 1; i < 7; i++) f6.insertLast(parseFloat(q[i])); P = o + x * f6[0] + y * f6[1] + z * f6[2]; L = o + x * f6[3] + y * f6[4] + z * f6[5]; vector3 s = o + vector3(0, 0, 6.5f); s.y = game.getGroundHeight(s); game.setPersonPosition(s); }
    }
    was = d; if (at_ >= 0) { game.setCameraPosition(P); game.cameraLookAt(L); }
}
