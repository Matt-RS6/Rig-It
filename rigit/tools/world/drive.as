#include "rigit_parts_data.as"
// Drives a real truck over a list of routes, one after another, and measures what it feels. Filled in by drive.py.
string cfg(int p){ array<string>@ a=PRESET_PARTS[p].split(" "); string s="f"+PRESET_FRAME[p]+"+"; for(uint i=0;i<a.length();i++){ int e=a[i].findFirst("="); if(e<0) continue; string k=a[i].substr(0,e), v=a[i].substr(e+1); if(k.findFirst("pads")==0) continue; s+=k+"+"; if(v!=k) s+=v+"+"; } return s; }
array<string> NAME = {NAMES}; array<float> KMH = {KMHS}; array<string> PTS = {PTSS};
int run = -1; float t = 0, t0 = 0; BeamClass@ b = null; array<vector3> W; float g0 = 0, still = 0, step = 0, off = 0, amax = 0, roll = 0, vy = 0, py = 0, vmax = 0; vector3 stepAt, lastR, lastL; bool seated = false, moving = false; int nw = 0; float dist = 0;
void main() {}
string f(float v, int d = 2) { return formatFloat(v, "", 0, d); }
float ground(vector3 p, float y) { return game.getSurfaceHeight(vector3(p.x, y, p.z)); }
void begin()
{
    run++; if (run >= int(NAME.length())) { game.log("[RigItTest] ALL DONE"); return; }
    W.resize(0); array<string>@ q = PTS[run].split(";"); for (uint i = 0; i < q.length(); i++) { array<string>@ c = q[i].split(","); W.insertLast(vector3(parseFloat(c[0]), parseFloat(c[1]), parseFloat(c[2]))); }
    vector3 d = W[1] - W[0]; float yaw = atan2(d.z, -d.x) * 57.29578f; vector3 p = W[0]; p.y = ground(p, p.y + 1.5f) + 0.08f;
    @b = game.spawnRig("rigit_pickup.truck", p, yaw, cfg(1)); if (@b == null) { game.log("[RigItTest] no truck"); run = 9999; return; }
    EngineClass@ e = b.getEngine(); e.setFuel(60); e.startEngine(); b.setParkingBrake(false); game.setPersonPosition(p + vector3(0, 8, 0));
    VehicleAIClass@ ai = b.getVehicleAI(); for (uint i = 1; i < W.length(); i++) { ai.addWaypoint("w" + i, W[i]); ai.setValueAtWaypoint("w" + i, AI_SPEED, int(KMH[run])); } ai.setValueAtWaypoint("w1", AI_POWER, 0.8f);
    game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", b.getInstanceId()}}); t0 = t; g0 = game.getTime(); still = step = off = amax = roll = vmax = dist = 0; seated = moving = false; nw = 0;
}
void finish(string why)
{
    vector3 p = b.getNodePosition(b.getNodeByName("fr_A3Rd")); vector3 e = W[W.length() - 1] - p; e.y = 0;
    game.log("[RigItTest] " + NAME[run] + ": " + why + ", " + f(e.length(), 1) + " m from the end, drove " + f(dist, 0) + " m, top " + f(vmax, 0) + " kmh, step " + f(step * 100, 1) + " cm at " + f(stepAt.x, 1) + " " + f(stepAt.z, 1) + ", jolt " + f(amax / 9.81f) + " g, roll " + f(roll, 1) + ", off line " + f(off));
    game.pushMessage(MSG_SIM_DELETE_ACTOR_REQUESTED, {{"instance_id", b.getInstanceId()}}); @b = null; t0 = t; run = run;
}
void frameStep(float dt)
{
    t += dt; if (t < 3) return; if (@b == null) { if (run < int(NAME.length()) && t - t0 > 0.6f) begin(); return; }
    float g = game.getTime(), d = g - g0; if (d <= 0.f) return; g0 = g;
    VehicleAIClass@ ai = b.getVehicleAI(); EngineClass@ en = b.getEngine(); float age = t - t0;
    if (!seated && age > 1.6f) { en.autoShiftSet(AUTOSWITCH_DRIVE); ai.setActive(true); seated = true; lastR = b.getNodePosition(b.getNodeByName("fr_A3Rd")); lastL = b.getNodePosition(b.getNodeByName("fr_A3Ld")); py = lastR.y; vy = 0; return; }
    if (!seated) return;
    vector3 R = b.getNodePosition(b.getNodeByName("fr_A3Rd")), L = b.getNodePosition(b.getNodeByName("fr_A3Ld")), u = R - L; u.y = 0; u.normalise(); vector3 wr = R + u * 0.4f, wl = L - u * 0.4f, pr = lastR + u * 0.4f, pl = lastL - u * 0.4f;
    for (int s = 0; s < 2; s++)       // the ground both front wheels rolled over, every 4 cm
    {
        vector3 a = s == 0 ? pr : pl, c = s == 0 ? wr : wl; vector3 v = c - a; v.y = 0; float l = v.length(); if (l < 0.02f || l > 3.f) continue; int n = int(l / 0.04f) + 1; float h0 = ground(a, a.y + 0.3f);
        for (int i = 1; i <= n; i++) { vector3 q = a + v * (float(i) / n); float h = ground(q, c.y + 0.3f), dh = abs(h - h0) - 0.13f * l / n; if (dh > step) { step = dh; stepAt = q; } h0 = h; }
        if (s == 0) dist += l;
    }
    lastR = R; lastL = L; float y = (R.y + L.y) * 0.5f, nv = (y - py) / d; if (d > 0.004f && age > 3.f) { float ac = abs(nv - vy) / d; if (ac > amax) amax = ac; } vy = nv; py = y;
    float kmh = b.getSpeed() * 3.6f; if (kmh > vmax) vmax = kmh; if (kmh > 6) { moving = true; still = 0; } else still += d;
    float r = abs(atan2(R.y - L.y, 0.88f) * 57.3f); if (r > roll && age > 3.f) roll = r;
    vector3 m = (R + L) * 0.5f; float o = 1e9; for (uint i = 0; i + 1 < W.length(); i++) { vector3 w = W[i + 1] - W[i], q = m - W[i]; w.y = 0; q.y = 0; float l = w.length(); if (l < 0.01f) continue; float s = w.dotProduct(q) / (l * l); if (s < 0) s = 0; if (s > 1) s = 1; float dd = (q - w * s).length(); if (dd < o) o = dd; } if (o > off) off = o;
    vector3 e = W[W.length() - 1] - m; e.y = 0; if (e.length() < 4.f) { finish("arrived"); return; }
    if (moving && still > 3.f) { finish("stopped"); return; } if (age > 25 + {LIMIT}) finish(moving ? "too slow" : "never moved");
}
