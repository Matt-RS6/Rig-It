// Rig It: the navigation unit. It knows every street, number, town and place (type one in: rigit_nav_ui.as), breaks the way there (routeP, rigit_map.as) into
// turns, shows the next one and says it. This file: streets and house numbers, turns, guidance, the voice, and what the unit on the dash shows. Included by rigit_list_home.as.
#include "rigit_nav_voice.as"      // written by tools/nav_voice.py

// ---------------------------------------------------------------- streets, and the numbers of the houses on them
const float NUM_M = 1.25f;                                   // a number every four feet, even ones on the right as the numbers go up
array<array<int>@> nlCell; bool nlReady = false; array<float> nlLen;      // the map's lines (mlP) per 256 m square
class Street { string name, where_; array<int> line; float len = 0.f; vector2 mid; int top() { return 100 + int(len / NUM_M); } }
array<Street@> streets; array<int> stOf; array<float> stAt; array<bool> stBack;                                 // for each line: its street, how far along that it begins, and whether it runs the other way
string roadName(int l) { return l < 0 ? "" : mlC[l] == C_INTER ? "I-" + mlN[l] : mlC[l] == C_RAMP || nmLine.length() == 0 || nmLine[l] < 0 ? "" : ST_NAME[nmLine[l]]; }
void navLines()
{
    if (nlReady || !mapReady) return; nlReady = true; int n = mlC.length(); nlCell.resize(0); nlCell.resize(16384); nlLen.resize(n);
    for (int l = 0; l < n; l++)
    {
        float len = 0.f; for (int k = mlA[l]; k < mlA[l] + mlK[l] - 1; k++)
        {
            vector2 a = mlP[k], b = mlP[k+1]; len += a.distance(b); int x0 = int((min(a.x, b.x) - 24.f) / 256.f), x1 = int((max(a.x, b.x) + 24.f) / 256.f), z0 = int((min(a.y, b.y) - 24.f) / 256.f), z1 = int((max(a.y, b.y) + 24.f) / 256.f);
            for (int z = max(0, z0); z <= z1 && z < 128; z++) for (int x = max(0, x0); x <= x1 && x < 128; x++) { int c = z * 128 + x; if (@nlCell[c] == null) { array<int> e; @nlCell[c] = e; } array<int>@ L = nlCell[c]; if (L.length() == 0 || L[L.length()-1] != l) L.insertLast(l); }
        }
        nlLen[l] = len;
    }
    // lines of one name that touch are one street: from one end to the other, always on with the nearest that's left
    streets.resize(0); stOf.resize(0); stOf.resize(n); stAt.resize(n); stBack.resize(n); array<array<int>@> by(ST_NAME.length()); for (int l = 0; l < n; l++) { stOf[l] = -1; int m = nmLine.length() == 0 ? -1 : nmLine[l]; if (m < 0) continue; if (@by[m] == null) { array<int> e; @by[m] = e; } by[m].insertLast(l); }
    for (uint m = 0; m < by.length(); m++)
    {
        array<int>@ L = by[m]; while (@L != null && L.length() > 0)
        {
            // an end: a line with an end nobody else touches
            int first = 0; bool turn = false; for (uint i = 0; i < L.length(); i++) { bool free0 = true, free1 = true; vector2 a = lineEnd(L[i], false), b = lineEnd(L[i], true); for (uint j = 0; j < L.length() && (free0 || free1); j++) if (j != i) { vector2 c = lineEnd(L[j], false), d = lineEnd(L[j], true); if (a.distance(c) < 45.f || a.distance(d) < 45.f) free0 = false; if (b.distance(c) < 45.f || b.distance(d) < 45.f) free1 = false; } if (free0 || free1) { first = i; turn = !free0; break; } }
            Street s; s.name = ST_NAME[m]; int at = first; bool back = turn; vector2 tip; 
            while (at >= 0)
            {
                int l = L[at]; L.removeAt(at); stOf[l] = streets.length(); stAt[l] = s.len; stBack[l] = back; s.line.insertLast(l); s.len += nlLen[l]; tip = lineEnd(l, !back);
                at = -1; float best = 45.f; for (uint j = 0; j < L.length(); j++) { float d0 = tip.distance(lineEnd(L[j], false)), d1 = tip.distance(lineEnd(L[j], true)); if (d0 < best) { best = d0; at = j; back = false; } if (d1 < best) { best = d1; at = j; back = true; } }
            }
            s.mid = streetPoint(s, s.len * 0.5f, 0.f); vector3 p(s.mid.x, 0, s.mid.y); s.where_ = placeName(p); if (s.where_ == "") s.where_ = "near " + townNear(s.mid); streets.insertLast(@s);
        }
    }
    game.log("[RigIt] navigation: " + streets.length() + " streets");
}
vector2 lineEnd(int l, bool last) { return mlP[last ? mlA[l] + mlK[l] - 1 : mlA[l]]; }
string townNear(vector2 p) { int b = 0; float bd = 1e18f; for (uint i = 0; i < TOWN.length(); i++) { float d = p.distance(vector2(TOWN_U[i], TOWN_V[i]) * WORLD); if (d < bd) { bd = d; b = i; } } return TOWN[b]; }
/// The point so many metres along a street, and so far to its right
vector2 streetPoint(Street@ s, float d, float right)
{
    d = clamp(d, 0.f, s.len); int l = s.line[s.line.length()-1]; for (uint i = 0; i < s.line.length(); i++) if (d <= stAt[s.line[i]] + nlLen[s.line[i]]) { l = s.line[i]; break; }
    float r = clamp(d - stAt[l], 0.f, nlLen[l]); if (stBack[l]) r = nlLen[l] - r; int k = mlA[l]; for (; k < mlA[l] + mlK[l] - 2; k++) { float q = mlP[k].distance(mlP[k+1]); if (r <= q) break; r -= q; }
    vector2 u = mlP[k+1] - mlP[k]; float n = u.length(); if (n < 0.01f) return mlP[k]; u = u / n; vector2 p = mlP[k] + u * min(r, n); if (stBack[l]) u = u * -1.f; return p + vector2(-u.y, u.x) * right;
}
vector2 numberPoint(Street@ s, int num) { return streetPoint(s, float(num - 100) * NUM_M, num % 2 == 0 ? 9.f : -9.f); }
/// The line of the map under p. u: the way you drive (none: 0, 0), cur: the one before, which it would rather keep
float nlD = 0.f, nlT = 0.f, nlSide = 0.f;                    // how far off it is, how far along its line, which side of it
int lineAt(vector2 p, vector2 u, float reach, int cur = -1, bool streetsOnly = false)
{
    int best = -1; float bd = 1e9f; int cx = int(p.x / 256.f), cz = int(p.y / 256.f), r = reach > 24.f ? 1 : 0; bool way_ = u.squaredLength() > 0.01f; string was = roadName(cur);
    for (int z = cz - r; z <= cz + r; z++) for (int x = cx - r; x <= cx + r; x++)
    {
        if (x < 0 || z < 0 || x > 127 || z > 127 || @nlCell[z*128+x] == null) continue; array<int>@ L = nlCell[z*128+x];
        for (uint i = 0; i < L.length(); i++)
        {
            int l = L[i]; if (p.x < mlB[l*4] - reach || p.y < mlB[l*4+1] - reach || p.x > mlB[l*4+2] + reach || p.y > mlB[l*4+3] + reach || (streetsOnly && stOf[l] < 0)) continue; float run = 0.f, fit = l == cur ? -7.f : cur >= 0 && was != "" && roadName(l) == was ? -6.f : 0.f;
            for (int k = mlA[l]; k < mlA[l] + mlK[l] - 1; k++)
            {
                vector2 v = mlP[k+1] - mlP[k], w = p - mlP[k]; float n = v.length(), q = n < 0.01f ? 0.f : clamp(v.dotProduct(w) / (n * n), 0.f, 1.f), d = (w - v * q).length();
                if (d < reach) { float score = d + fit; if (way_ && n > 0.01f) score += 26.f * abs(v.x * u.y - v.y * u.x) / n; if (score < bd) { bd = score; best = l; nlD = d; nlT = run + q * n; nlSide = v.x * w.y - v.y * w.x; } }
                run += n;
            }
        }
    }
    return best;
}
/// "1240 Main St, Westfield", or "" where there is no street
string addressOf(vector2 p)
{
    navLines(); int l = lineAt(p, vector2(0, 0), 140.f, -1, true); if (l < 0) return ""; Street@ s = streets[stOf[l]]; float d = stAt[l] + (stBack[l] ? nlLen[l] - nlT : nlT); bool right = (nlSide > 0.f) != stBack[l];
    int num = 100 + int(d / NUM_M); if ((num % 2 == 0) != right) num++; string w = placeName(vector3(p.x, 0, p.y)); return num + " " + s.name + (w == "" ? "" : ", " + w);
}

// ---------------------------------------------------------------- the way, taken apart into turns
const int TN_GO = 0, TN_LEFT = 1, TN_RIGHT = 2, TN_BLEFT = 3, TN_BRIGHT = 4, TN_XLEFT = 5, TN_XRIGHT = 6, TN_RLEFT = 7, TN_RRIGHT = 8, TN_MERGE = 9, TN_BACK = 10, TN_ON = 11, TN_END = 12;
const array<string> TN_SAY = {"", "left", "right", "bear_left", "bear_right", "exit_left", "exit_right", "ramp_left", "ramp_right", "merge", "uturn", "", "arrive"};
class Turn { int what = 0; float s = 0.f; string road, sign; vector2 at; int said = 0; bool now_ = false; float last = 1e9f; }      // s: metres from where the way began; said: how many of the calls ahead of it are done
array<Turn@> turns; array<string> tsName; array<int> tsClass; int tsLine = -1, tsAt = 0; bool tsDone = true; float tsLong = 0.f; vector2 tsFor(-1, -1), tsFrom(-1, -1); const float TS_STEP = 16.f;
/// The point s metres into the way
vector2 wayAt(float s) { int n = routeP.length() < 2 ? 0 : min(int(routeL.length()), int(routeP.length())); if (n < 2) return v2(pos); float left = clamp(routeL[0] - s, 0.f, routeL[0]); int a = 0, b = n - 1; while (b - a > 1) { int m = (a + b) >> 1; if (routeL[m] >= left) a = m; else b = m; } float d = routeL[a] - routeL[b]; return d < 0.01f ? routeP[a] : routeP[a] + (routeP[b] - routeP[a]) * ((routeL[a] - left) / d); }
/// How much the way turns at s, to the right is positive: from the stretch before to the stretch after, leaving out the corner itself
float bendAt(float s, float gap, float arm) { vector2 a = wayAt(s - gap) - wayAt(s - gap - arm), b = wayAt(s + gap + arm) - wayAt(s + gap); return a.squaredLength() < 0.01f || b.squaredLength() < 0.01f ? 0.f : atan2(a.x * b.y - a.y * b.x, a.dotProduct(b)); }
string exitNear(vector2 p) { string s = ""; float best = 650.f; for (uint i = 0; i < nmP.length(); i++) if (nmClass[i] == 4) { float d = nmP[i].distance(p); if (d < best) { best = d; s = ST_NAME[nmName[i]]; } } return s; }
void turnsFrame()
{
    int n = routeP.length(); if (n < 2) { if (turns.length() > 0) turns.resize(0); tsDone = true; tsFor = vector2(-1, -1); return; }
    if (tsFor.distance(routeFor) > 0.1f || tsFrom.distance(routeP[0]) > 0.1f || abs(tsLong - routeL[0]) > 0.1f) { navLines(); tsFor = routeFor; tsFrom = routeP[0]; tsLong = routeL[0]; tsName.resize(0); tsClass.resize(0); tsLine = -1; tsAt = 0; tsDone = false; }
    if (tsDone) return;
    for (int i = 0; i < 45; i++)                              // a bit every frame: which road is under each piece of the way
    {
        float s = tsAt * TS_STEP; if (s > tsLong) { makeTurns(); tsDone = true; return; } vector2 u = wayAt(s + 6.f) - wayAt(s - 6.f); float l = u.length(); if (l > 0.01f) u = u / l; int k = lineAt(wayAt(s), u, 24.f, tsLine); if (k >= 0) tsLine = k;
        tsName.insertLast(k < 0 ? "" : mlC[k] == C_RAMP ? "~" : roadName(k)); tsClass.insertLast(k < 0 ? -1 : mlC[k]); tsAt++;
    }
}
void makeTurns()
{
    turns.resize(0); array<string> N; array<int> C; array<float> A;
    for (uint i = 0; i < tsName.length(); i++) if (tsClass[i] >= 0 && tsName[i] != "" && (N.length() == 0 || N[N.length()-1] != tsName[i])) { N.insertLast(tsName[i]); C.insertLast(tsClass[i]); A.insertLast(i * TS_STEP); }
    for (int i = int(N.length()) - 2; i > 0; i--) if (i + 1 < int(N.length()) && A[i+1] - A[i] < (C[i] == C_RAMP ? 40.f : 52.f)) { N.removeAt(i); C.removeAt(i); A.removeAt(i); if (N[i-1] == N[i]) { N.removeAt(i); C.removeAt(i); A.removeAt(i); } }      // only driven across
    if (N.length() > 1 && A[1] < 24.f) { N.removeAt(0); C.removeAt(0); A.removeAt(0); }
    Turn go; vector2 h = wayAt(95.f) - wayAt(45.f); if (h.squaredLength() < 1.f) h = wayAt(40.f) - wayAt(0.f); go.road = N.length() > 0 && N[0] != "~" ? N[0] : "the road"; const array<string> WIND = {"east", "southeast", "south", "southwest", "west", "northwest", "north", "northeast"}; go.sign = WIND[int(floor(atan2(h.y, h.x) / 0.7853982f + 8.5f)) % 8]; go.at = wayAt(0.f); turns.insertLast(@go);
    for (uint i = 1; i < N.length(); i++)
    {
        float s0 = A[i], s = s0, top = 0.f; for (float q = max(8.f, s0 - 46.f); q < s0 + 34.f; q += 4.f) { float b = abs(bendAt(q, 0.f, 12.f)); if (b > top + 0.02f) { top = b; s = q; } } if (top < 0.18f) s = s0;
        Turn t; t.s = s; t.at = wayAt(s); t.road = N[i]; float b = bendAt(s, 9.f, 26.f); int a = C[i-1];
        if (C[i] == C_RAMP)
        {
            uint k = i + 1; int then = k < N.length() ? C[k] : -1; t.road = k < N.length() ? N[k] : "the ramp"; vector2 u = wayAt(s) - wayAt(s - 30.f), v = wayAt(s + 95.f) - wayAt(s); bool right = u.x * v.y - u.y * v.x > 0.f;
            if (a == C_INTER) { t.what = right ? TN_XRIGHT : TN_XLEFT; t.sign = exitNear(t.at); } else if (abs(b) > 0.95f) t.what = b > 0.f ? TN_RIGHT : TN_LEFT; else t.what = right ? TN_RRIGHT : TN_RLEFT; if (then == C_INTER && a != C_INTER) t.sign = "Ramp";
        }
        else if (a == C_RAMP && C[i] == C_INTER) t.what = TN_MERGE; else t.what = abs(b) < 0.42f ? TN_ON : abs(b) > 2.6f ? TN_BACK : abs(b) < 0.80f ? (b > 0.f ? TN_BRIGHT : TN_BLEFT) : b > 0.f ? TN_RIGHT : TN_LEFT;
        if (t.what == TN_ON && (a == C_RAMP || t.road == turns[turns.length()-1].road)) continue; turns.insertLast(@t);
    }
    // where the road you are on turns off itself, at a crossing
    for (float s = 40.f; s < tsLong - 40.f; s += 14.f)
    {
        float b = bendAt(s, 0.f, 15.f); if (abs(b) < 1.0f) continue; bool near_ = false; for (uint i = 0; i < turns.length(); i++) if (abs(turns[i].s - s) < 75.f && turns[i].what != TN_GO) near_ = true; if (near_ || roadsAt(wayAt(s)) < 3) continue;
        uint i = 0; while (i < turns.length() && turns[i].s < s) i++; Turn t; t.s = s; t.at = wayAt(s); t.what = b > 0.f ? TN_RIGHT : TN_LEFT; t.road = turns[i-1].road; turns.insertAt(i, @t); s += 60.f;
    }
    Turn e; e.what = TN_END; e.s = tsLong; e.at = routeP[routeP.length()-1]; int m = routeP.length(); float last = routeL[m-2]; vector2 u = wayAt(tsLong - last - 1.f) - wayAt(tsLong - last - 12.f), w = e.at - routeP[m-2]; if (last < 4.f) w = vector2(0, 0);       // the last piece leaves the road float side = u.length() < 0.1f || w.length() < 0.1f ? 0.f : (u.x * w.y - u.y * w.x) / (u.length() * w.length()); e.sign = side > 0.25f ? "right" : side < -0.25f ? "left" : ""; turns.insertLast(@e);
    float done = tsLong - routeKm * 1000.f; for (uint i = 0; i < turns.length(); i++) if (turns[i].s < done - 5.f) turns[i].now_ = true;
}
int roadsAt(vector2 p) { int n = 0; array<int>@ L = nlCell[clampI(int(p.y / 256.f), 0, 127) * 128 + clampI(int(p.x / 256.f), 0, 127)]; if (@L == null) return 0; for (uint i = 0; i < L.length(); i++) { int l = L[i]; if (mlC[l] == C_RAMP || mlC[l] == C_INTER || p.x < mlB[l*4] - 11.f || p.y < mlB[l*4+1] - 11.f || p.x > mlB[l*4+2] + 11.f || p.y > mlB[l*4+3] + 11.f) continue; for (int k = mlA[l]; k < mlA[l] + mlK[l]; k++) if (mlP[k].distance(p) < 11.f) { n++; if (k != mlA[l] && k != mlA[l] + mlK[l] - 1) n++; break; } } return n; }
/// The next thing to do, -1 = nothing. plain: also where you only go straight on
int nextTurn(float done, bool plain = false) { for (uint i = 1; i < turns.length(); i++) if (turns[i].s > done - 9.f && (plain || turns[i].what != TN_ON)) return i; return -1; }
string turnText(Turn@ t)
{
    string to = t.road == "" || t.road == "the ramp" ? "" : t.road;
    if (t.what == TN_GO) return "Head " + t.sign + " on " + t.road; if (t.what == TN_END) return t.sign == "" ? "You arrive" : "You arrive, on the " + t.sign; if (t.what == TN_ON) return "Continue on " + to;
    if (t.what == TN_XLEFT || t.what == TN_XRIGHT) return "Take " + (t.sign == "" ? "the exit" : lower(t.sign.substr(0, 1)) + t.sign.substr(1)) + (to == "" ? "" : " to " + to); if (t.what == TN_RLEFT || t.what == TN_RRIGHT) return "Take the ramp on the " + (t.what == TN_RLEFT ? "left" : "right") + (to == "" ? "" : " to " + to);
    if (t.what == TN_MERGE) return "Merge onto " + to; if (t.what == TN_BACK) return "Make a U-turn"; bool l = t.what == TN_LEFT || t.what == TN_BLEFT; return (t.what < TN_BLEFT ? "Turn " : "Bear ") + (l ? "left" : "right") + (to == "" ? "" : " onto " + to);
}

// ---------------------------------------------------------------- the voice
array<string> nvLine; float nvFree = 0.f; string nvNow = ""; bool nvOn = true;
void navSay(string a, string b = "", string c = "", string d = "") { if (!nvOn) return; nvLine.resize(0); nvLine.insertLast(a); if (b != "") nvLine.insertLast(b); if (c != "") nvLine.insertLast(c); if (d != "") nvLine.insertLast(d); }
bool navTalks() { return nvLine.length() > 0 || now < nvFree; }
void voiceFrame()
{
    if (nvFree > now + 5.f) nvFree = 0.f;
    if (nvNow != "") { SoundScriptInstanceClass@ i = snd("nav_" + nvNow).s.getHandle(); if (@i != null) i.setPosition(ear()); if (now > nvFree + 0.3f) nvNow = ""; }      // it rides along with you
    if (nvLine.length() == 0 || now < nvFree) return; string s = nvLine[0]; nvLine.removeAt(0); int k = NV_ID.find(s); if (k < 0) return; play("nav_" + s, ear(), 0.85f); nvNow = s; nvFree = now + NV_LEN[k] - 0.05f;
}

// ---------------------------------------------------------------- the unit
/// There is one in this vehicle, and it has power
bool navIn(BeamClass@ t) { if (@t == null || !hasFrame(t)) return false; Rig@ r = rigOf(t); if (!r.has(slotOf("nav")) || !r.has(S_BATTERY)) return false; EngineClass@ e = t.getEngine(); return @e != null && (e.hasContact() || e.isRunning()); }
vector3 navPlace(const Rig@ r) { return isKumo(r) ? vector3(0.8705f, 1.032f, 0.f) : vector3(1.0375f, 1.232f, -0.020f); }
/// Corners of its screen in the picture, while you look out of your own eyes and can see it
bool navScreen(vector2 &out a, vector2 &out b)
{
    BeamClass@ t = seatedIn(); if (!navIn(t) || !ownEyes(t)) return false; vector3 c = navPlace(rigOf(t)); float x0, y0, x1, y1; array<vector2> p; vector2 D = game.getDisplaySize();
    for (int i = 0; i < 4; i++) { vector2 q; if (!game.getScreenPosFromWorldPos(fromTruck(t, c + vector3(0, i < 2 ? 0.060f : -0.060f, i % 2 == 0 ? 0.0936f : -0.0936f)), q)) return false; p.insertLast(q); }
    // the biggest upright rectangle inside the four corners
    x0 = max(min(p[0].x, p[1].x), min(p[2].x, p[3].x)); x1 = min(max(p[0].x, p[1].x), max(p[2].x, p[3].x)); y0 = max(p[0].y, p[1].y); y1 = min(p[2].y, p[3].y); if (x1 - x0 < 30.f || y1 - y0 < 20.f || x1 < 0.f || y1 < 0.f || x0 > D.x || y0 > D.y) return false;
    a = vector2(x0, y0); b = vector2(x1, y1); return true;
}
/// An arrow for a turn, white on whatever is behind it. c: its middle, z: half its size in pixels
void stroke(vector2 a, vector2 b, color k, float w) { dl.AddLine(a, b, k, w); dl.AddCircleFilled(b, w * 0.5f, k, 12); }
void tipOf(vector2 at, vector2 d, float z, color k) { float l = max(0.01f, d.length()); d = d / l; vector2 r(-d.y, d.x); dl.AddTriangleFilled(at + d * z, at - d * z * 0.35f + r * z * 0.85f, at - d * z * 0.35f - r * z * 0.85f, k); }
void turnArrow(int what, vector2 c, float z, color k)
{
    float w = z * 0.30f; color pale = fade(k, 0.40f); float m = what == TN_LEFT || what == TN_BLEFT || what == TN_XLEFT || what == TN_RLEFT ? -1.f : 1.f;
    if (what == TN_END) { dl.AddCircleFilled(c + vector2(0, -0.25f) * z, z * 0.58f, k, 28); dl.AddTriangleFilled(c + vector2(-0.46f, 0.05f) * z, c + vector2(0.46f, 0.05f) * z, c + vector2(0, 0.95f) * z, k); dl.AddCircleFilled(c + vector2(0, -0.25f) * z, z * 0.24f, rgb(0x14191d), 20); return; }
    if (what == TN_LEFT || what == TN_RIGHT) { stroke(c + vector2(-0.45f * m, 0.9f) * z, c + vector2(-0.45f * m, -0.25f) * z, k, w); stroke(c + vector2(-0.45f * m, -0.25f) * z, c + vector2(0.35f * m, -0.25f) * z, k, w); tipOf(c + vector2(0.45f * m, -0.25f) * z, vector2(m, 0), z * 0.52f, k); return; }
    if (what == TN_BACK) { stroke(c + vector2(0.42f, 0.9f) * z, c + vector2(0.42f, -0.3f) * z, k, w); stroke(c + vector2(0.42f, -0.3f) * z, c + vector2(0.0f, -0.7f) * z, k, w); stroke(c + vector2(0.0f, -0.7f) * z, c + vector2(-0.42f, -0.3f) * z, k, w); stroke(c + vector2(-0.42f, -0.3f) * z, c + vector2(-0.42f, 0.25f) * z, k, w); tipOf(c + vector2(-0.42f, 0.35f) * z, vector2(0, 1), z * 0.5f, k); return; }
    if (what == TN_BLEFT || what == TN_BRIGHT || what >= TN_XLEFT && what <= TN_RRIGHT)
    {
        if (what >= TN_XLEFT) { stroke(c + vector2(-0.35f * m, 0.9f) * z, c + vector2(-0.35f * m, -0.85f) * z, pale, w * 0.8f); } stroke(c + vector2(-0.35f * m, 0.9f) * z, c + vector2(-0.35f * m, 0.25f) * z, k, w); stroke(c + vector2(-0.35f * m, 0.25f) * z, c + vector2(0.30f * m, -0.45f) * z, k, w); tipOf(c + vector2(0.36f * m, -0.52f) * z, vector2(0.68f * m, -0.73f), z * 0.5f, k); return;
    }
    if (what == TN_MERGE) { stroke(c + vector2(0.45f, 0.9f) * z, c + vector2(0.05f, 0.2f) * z, k, w); stroke(c + vector2(-0.35f, 0.9f) * z, c + vector2(0.0f, 0.2f) * z, pale, w * 0.8f); }
    else stroke(c + vector2(0, 0.9f) * z, c + vector2(0, 0.2f) * z, k, w); stroke(c + vector2(0, 0.2f) * z, c + vector2(0, -0.4f) * z, k, w); tipOf(c + vector2(0, -0.45f) * z, vector2(0, -1), z * 0.52f, k);
}
/// A piece of the map into a rectangle. ahead: what lies in front of you is up, and you are low in the picture
array<int> nmVis; float nmWait = 0.f, nmScale = 0.f; vector2 nmAt;
void navMap(vector2 a, vector2 b, vector2 centre, float scale, bool ahead)
{
    vA = a; vB = b; vC = centre; vS = scale; vTurn = 0.f; vM = ahead ? vector2((a.x + b.x) * 0.5f, a.y + (b.y - a.y) * 0.74f) : (a + b) * 0.5f; dl.PushClipRect(a, b, true); dl.AddRectFilled(a, b, rgb(0xd9dcc8));
    nmWait -= frameTime; if (nmWait <= 0.f || abs(nmScale / vS - 1.f) > 0.03f || nmAt.distance(vC) * vS > 40.f * U) { nmWait = 0.5f; nmScale = vS; nmAt = vC; pickVisible(nmVis, (ahead ? (b - a).length() * 0.8f : 60.f) / vS); }
    int v0 = dl.VtxCount(); drawView(nmVis, true); if (ahead) { float t = -heading() - 1.5707963f; dl.Turn(v0, vM, t); vTurn = t; }
    vector2 to; if (gpsTarget(to)) { vector2 c = toMap(to); if (inView(c, 0)) pin(1, c, 34); } arrow(toMap(v2(pos)), ahead ? -1.5707963f : heading(), 13.f, color(1, 1, 1, 1)); dl.PopClipRect(); vTurn = 0.f;
}
string clockAt(float minutes) { float h = game.getHour() + minutes * 24.f / 60.f; while (h >= 24.f) h -= 24.f; return phoneTime(h); }       // the clock here runs 24 times as fast
string farText(float m) { if (m < 0.f) m = 0.f; if (m >= 16000.f) return f0(m / 1609.344f) + " mi"; if (m >= 305.f) return f1(m / 1609.344f) + " mi"; float ft = m * 3.28084f; return f0(ft < 100.f ? floor(ft / 10.f) * 10.f : floor(ft / 50.f) * 50.f) + " ft"; }
/// The green board with the next turn on it. Returns how high it is
float navBoard(vector2 a, float w, bool withThen)
{
    float h = 74 * U; vector2 to; float done = routeL.length() > 0 ? tsLong - routeKm * 1000.f : 0.f; int i = tsDone ? nextTurn(done) : -1; color white(1, 1, 1, 1); fillBox(a, vector2(w, h), rgb(0x12613a)); 
    if (i < 0) { txt(F_BOLD, 25, a + vector2(16, 22) * U, white, routeP.length() > 1 ? "Working out the way" : "No road to there"); return h; }
    Turn@ t = turns[i]; float d = t.s - done; turnArrow(t.what, a + vector2(38, 37) * U, 27 * U, white); txt(F_HEAD, 34, a + vector2(76, 2) * U, white, farText(d)); string s = t.what == TN_END ? "Destination" : (t.sign != "" && (t.what == TN_XLEFT || t.what == TN_XRIGHT) ? t.sign + "  " : "") + t.road;
    int k = -1; if (withThen && t.what != TN_END) { for (uint j = i + 1; j < turns.length(); j++) if (turns[j].what != TN_ON) { k = j; break; } if (k >= 0 && turns[k].s - t.s > 260.f) k = -1; }
    float room = w - 90 * U - (k >= 0 ? 66 * U : 0.f), z = 25.f; while (z > 15.f && wide(F_BOLD, z, s) > room) z -= 1.f; txt(F_BOLD, z, a + vector2(77, 42 + (25.f - z) * 0.6f) * U, white, s);
    if (k >= 0) { vector2 c = a + vector2(w - 66 * U, 0); fillBox(c, vector2(66 * U, h), rgb(0x0d4a2c)); txtMid(F_BOLD, 15, c + vector2(33, 13) * U, fade(white, 0.8f), "then"); turnArrow(turns[k].what, c + vector2(33, 44) * U, 18 * U, white); } return h;
}
/// What the unit on the dash shows, in the rectangle a to b
void navUnit(vector2 a, vector2 b)
{
    DS = game.getDisplaySize(); float keep = U; U = (b.y - a.y) / 188.f; ImGui::SetNextWindowPos(a - vector2(6, 6)); ImGui::SetNextWindowSize(b - a + vector2(12, 12)); bool open = true; ImGui::Begin("rigit_nav", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(a, b, false);
    vector2 to; bool on = gpsTarget(to); BeamClass@ in_ = seatedIn(); float v = @in_ == null ? 0.f : abs(in_.getSpeed()), w = b.x - a.x, done = routeL.length() > 0 ? tsLong - routeKm * 1000.f : 0.f; int i = on && tsDone ? nextTurn(done) : -1; float near_ = i >= 0 ? clamp(1.f - (turns[i].s - done) / 260.f, 0.f, 1.f) : 0.f;
    nuScale += ((lerp(clamp(0.62f - (v - 12.f) * 0.014f, 0.24f, 0.62f), 0.80f, near_)) - nuScale) * clamp(frameTime * 1.6f, 0.f, 1.f); float foot = 38 * U; navMap(a, b - vector2(0, foot), v2(pos), nuScale * U, true); color white(1, 1, 1, 1);
    if (on) navBoard(a, w, true); else { fillBox(a, vector2(w, 46 * U), rgb(0x1b2830)); txtMid(F_BOLD, 26, a + vector2(w * 0.5f, 23 * U), rgb(0x7db4ff), "Where to?"); }
    fillBox(vector2(a.x, b.y - foot), vector2(w, foot), rgb(0x14191d)); vector2 f(a.x + 10 * U, b.y - foot + 4 * U);
    if (on && routeP.length() > 1) { float m = max(1.f, routeMinutes()); txt(F_BOLD, 26, f, rgb(0x8fe0a8), f0(m) + " min"); txtMid(F_BOLD, 24, vector2(a.x + w * 0.52f, b.y - foot * 0.5f), white, f1(routeKm / 1.609344f) + " mi"); txtRight(F_BOLD, 24, vector2(b.x - 12 * U, f.y + U), rgb(0xf4c95c), clockAt(m)); }
    else { string s = streetNow; float z = 25.f; while (z > 15.f && wide(F_BOLD, z, s) > w - 24 * U) z -= 1.f; txtMid(F_BOLD, z, vector2(a.x + w * 0.5f, b.y - foot * 0.5f), white, s); }
    if (on && streetNow != "") { vector2 z = ImGui::TextSize(F_BOLD, 19 * U, streetNow) + vector2(18, 6) * U, c(a.x + (w - z.x) * 0.5f, b.y - foot - z.y - 5 * U); fillBox(c, z, rgb(0x14191d, 0.86f), 4); txt(F_BOLD, 19, c + vector2(9, 3) * U, white, streetNow); }
    dl.PopClipRect(); ImGui::End(); U = keep;
}
float nuScale = 0.5f;

class Navigation : Feature
{
    string page = "", query = "", heard = ""; vector2 toldFor(-1, -1), lastTo(-1, -1); float quiet = 0.f, lastRecalc = -99.f, streetWait = 0.f, wrongT = 0.f; bool had = false, ended = false, taught = false, eWas = false; int reroutes = 0; vector2 lastFrom(-1, -1);
    Navigation() { id = "nav"; @theNav = this; }
    void begin() override { nlReady = false; streets.resize(0); turns.resize(0); tsFor = vector2(-1, -1); tsDone = true; nvLine.resize(0); nvNow = ""; had = false; toldFor = vector2(-1, -1); }
    void leave() override { nvLine.resize(0); nvNow = ""; turns.resize(0); }
    void save(LocalStorageClass@ d) override { d.setBool("nav_voice", nvOn); d.setBool("nav_taught", taught); d.set("nav_recent", navPack()); }
    void load(LocalStorageClass@ d) override { nvOn = !d.exists("nav_voice") || d.getBool("nav_voice"); taught = d.exists("nav_taught") && d.getBool("nav_taught"); navUnpack(d.exists("nav_recent") ? d.get("nav_recent") : ""); }
    int keptFor() override { return 1; }
    void frame(float dt) override
    {
        voiceFrame(); if (!mapReady) return; BeamClass@ t = seatedIn(); bool here = navIn(t); if (!here && screen != number) { if (turns.length() > 0 && @t == null) { turns.resize(0); tsFor = vector2(-1, -1); } had = false; return; }
        turnsFrame(); vector2 a, b; if (screen == SCR_NONE && menuId == "" && navScreen(a, b)) { if (streetWait <= 0.f) { streetWait = 0.5f; pickVisible(visMini, 260.f); streetFrame2(visMini); } navUnit(a, b); } streetWait -= dt; if (here) guide(t, dt);
        if (here && !taught && @me != null && screen == SCR_NONE && abs(t.getSpeed()) < 1.f) { taught = true; say("Your navigation unit is on. Look at it, or just press E while you're stopped, and type in where you want to go", 9.f); saveSoon(); }
        bool e = inputs.isKeyDown(KC_E); if (here && e && !eWas && (ownEyes(t) ? cabAim == "" : offId == "" && !eSpent)) navOpen(); eWas = e;
    }
    /// The board with the next turn over the small map, when you look at the truck from outside
    void draw(float dt) override
    {
        vector2 to; if (!navIn(seatedIn()) || !gpsTarget(to) || routeP.length() < 2) return; DS = game.getDisplaySize(); U = DS.y / 1080.f; float w = 250.f * 1.18f * U; vector2 a(26 * U, DS.y - 26 * U - 250.f * U - 46 * U - 84 * U); ImGui::SetNextWindowPos(a - vector2(4, 4)); ImGui::SetNextWindowSize(vector2(w + 8, 90 * U)); bool open = true;
        ImGui::Begin("rigit_nav_hud", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(a, a + vector2(w, 80 * U), false); float h = navBoard(a, w, true); dl.PopClipRect(); dl.AddRect(a, a + vector2(w, h), rgb(0x14191d, 0.95f), 3 * U, 15, 3 * U); ImGui::End();
    }
    /// Says what comes next, at the right distance for how fast you are
    void guide(BeamClass@ t, float dt)
    {
        vector2 to; quiet -= dt; bool on = gpsTarget(to); if (!on) { if (had && lastTo.distance(v2(pos)) < 60.f) { if (!ended) navSay("here"); } had = ended = false; toldFor = vector2(-1, -1); return; }
        if (lastTo.distance(to) > 25.f) lastFrom = vector2(-1, -1);
        if (had && lastFrom.x >= 0.f && routeP.length() > 1 && lastFrom.distance(routeP[0]) > 1.f && now - lastRecalc > 8.f) { lastRecalc = now; navSay("recalc"); quiet = 1.5f; } if (routeP.length() > 1) lastFrom = routeP[0]; lastTo = to; had = true;
        if (routeP.length() < 2 || !tsDone || turns.length() < 2) return; if (toldFor.distance(to) > 25.f) { toldFor = to; ended = false; if (turns[turns.length()-1].s > 120.f) { navSay("go"); quiet = 3.f; } }
        float done = tsLong - routeKm * 1000.f, v = abs(t.getSpeed()); int i = nextTurn(done); if (i < 0) return; Turn@ n = turns[i]; float d = n.s - done; string what = TN_SAY[n.what]; if (what == "") return;
        float at = max(n.what == TN_END ? 55.f : 30.f, v * (v > 22.f ? 4.4f : 3.4f));
        if (d < at) { if (!n.now_) { n.now_ = true; n.said = 6; n.last = d; quiet = 2.f; if (n.what == TN_END) { ended = true; navSay(n.sign == "left" ? "here_left" : n.sign == "right" ? "here_right" : "here"); } else { int k = -1; for (uint j = i + 1; j < turns.length(); j++) if (turns[j].what != TN_ON && turns[j].what != TN_END) { k = j; break; } if (k >= 0 && turns[k].s - n.s < max(95.f, v * 6.f) && TN_SAY[turns[k].what] != "") navSay(what, "then", TN_SAY[turns[k].what]); else navSay(what); } } return; }
        if (quiet > 0.f || navTalks()) return; const array<float> FAR = {3218.f, 1609.f, 805.f, 402.f, 244.f, 122.f}; const array<string> SAY = {"in_2mi", "in_1mi", "in_half", "in_quarter", "in_800", "in_400"};
        int from = v > 22.f ? 0 : v > 12.f ? 2 : 3, last = v > 22.f ? 3 : v > 12.f ? 4 : 5; for (int k = last; k >= from; k--) { if (d > FAR[k] || d < FAR[k] * 0.80f || n.said > k || d > n.last * 0.42f) continue; if (v > 22.f && k == 2) continue; n.said = k + 1; n.last = d; navSay(SAY[k], what); quiet = 5.f; break; }
    }
    void screen_(float dt) override { navScreen_(dt); }
}
Navigation@ theNav = null;
/// Opens it as big as if you leaned over. Typing is for when you stand still
void navOpen() { if (@me == null || !navIn(me) || screen != SCR_NONE || menuId != "" || darkT >= 0.f || tutStep >= 0) return; if (abs(me.getSpeed()) > 1.5f) { bad("Eyes on the road. Stop first"); return; } theNav.taught = true; navBegin(); openScreen(theNav.number); play("click"); }
