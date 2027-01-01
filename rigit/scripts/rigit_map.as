// Rig It: the map (M), the small one in the corner, the waypoint and the way there. Data and picture made by tools/world/mapdata.py.

const float WORLD = 32768.f;
const int C_INTER = 0, C_STATE = 1, C_ART = 2, C_STREET = 3, C_RAMP = 4, C_DIRT = 5;
bool mapReady = false; Ogre::TexturePtr texMap, texIcon;
array<int> mlC, mlN, mlA, mlK; array<float> mlB; array<vector2> mlP;                 // roads: class, number, first point, points, bounds (4 each)
array<vector2> gnP; array<int> geA, geB, geOne, geC, geF, geK; array<float> geL, geT; array<vector2> geP;     // road net: junctions and the pieces between them
array<int> adjAt, adj; array<array<int>@> cells;                                      // pieces at each junction (piece*2, +1 = driven backwards); pieces per 512 m square
array<vector2> shP; array<int> shN, shI; array<bool> shBig, shMid;                    // places for road numbers

const array<string> SIGHT = {"Mount Utica", "Haldane Ridge", "Calder Gorge", "Lake Merrin", "Lake Calumet", "Calder River", "Harbor Bay", "Open Ocean", "Cascades State Forest"};
const array<float> SIGHT_U = {.35f, .665f, .528f, .715f, .808f, .70f, .925f, .93f, .768f}, SIGHT_V = {.31f, .19f, .25f, .470f, .662f, .4555f, .56f, .14f, .338f};
const array<bool> SIGHT_WET = {false, false, false, true, true, true, true, true, false};

vector2 v2(vector3 p) { return vector2(p.x, p.z); }
void initMap()
{
    mapReady = false; hasWay = false; routeP.resize(0); routeFor = vector2(-1, -1); visT = 0.f;
    array<float>@ n = game.loadNumbers("rigit_map.txt", UI_RG); if (@n == null || n.length() < 100) return;
    int o = 6; int nl = int(n[0]) / 8, np = int(n[1]) / 2, nn = int(n[2]) / 2, ne = int(n[3]) / 8, ng = int(n[4]) / 2, ns = int(n[5]) / 6;
    mlC.resize(nl); mlN.resize(nl); mlA.resize(nl); mlK.resize(nl); mlB.resize(nl * 4);
    for (int i = 0; i < nl; i++) { mlC[i] = int(n[o]); mlN[i] = int(n[o+1]); mlA[i] = int(n[o+2]); mlK[i] = int(n[o+3]); for (int k = 0; k < 4; k++) mlB[i*4+k] = n[o+4+k]; o += 8; }
    mlP.resize(np); for (int i = 0; i < np; i++) { mlP[i] = vector2(n[o], n[o+1]); o += 2; }
    gnP.resize(nn); for (int i = 0; i < nn; i++) { gnP[i] = vector2(n[o], n[o+1]); o += 2; }
    geA.resize(ne); geB.resize(ne); geOne.resize(ne); geC.resize(ne); geL.resize(ne); geT.resize(ne); geF.resize(ne); geK.resize(ne);
    for (int i = 0; i < ne; i++) { geA[i] = int(n[o]); geB[i] = int(n[o+1]); geOne[i] = int(n[o+2]); geC[i] = int(n[o+3]); geL[i] = n[o+4]; geT[i] = n[o+5] * 0.1f + 0.05f; geF[i] = int(n[o+6]); geK[i] = int(n[o+7]); o += 8; }
    geP.resize(ng); for (int i = 0; i < ng; i++) { geP[i] = vector2(n[o], n[o+1]); o += 2; }
    shP.resize(ns); shN.resize(ns); shI.resize(ns); shBig.resize(ns); shMid.resize(ns);
    for (int i = 0; i < ns; i++) { shP[i] = vector2(n[o], n[o+1]); shN[i] = int(n[o+2]); shBig[i] = n[o+3] > 0.5f; shI[i] = int(n[o+4]); shMid[i] = n[o+5] > 0.5f; o += 6; }
    loadNames();
    // which pieces meet at a junction, and which run through a square
    adjAt.resize(0); adjAt.resize(nn + 1); for (int i = 0; i < ne; i++) { adjAt[geA[i] + 1]++; if (geOne[i] == 0) adjAt[geB[i] + 1]++; }
    for (int i = 0; i < nn; i++) adjAt[i+1] += adjAt[i];
    array<int> at = adjAt; adj.resize(adjAt[nn]); for (int i = 0; i < ne; i++) { adj[at[geA[i]]++] = i * 2; if (geOne[i] == 0) adj[at[geB[i]]++] = i * 2 + 1; }
    cells.resize(0); cells.resize(4096);
    for (int i = 0; i < ne; i++)
    {
        float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f; for (int k = geF[i]; k < geF[i] + geK[i]; k++) { vector2 p = geP[k]; if (p.x < x0) x0 = p.x; if (p.x > x1) x1 = p.x; if (p.y < z0) z0 = p.y; if (p.y > z1) z1 = p.y; }
        for (int cx = int(x0 / 512.f); cx <= int(x1 / 512.f); cx++) for (int cz = int(z0 / 512.f); cz <= int(z1 / 512.f); cz++)
        { int c = cz * 64 + cx; if (c < 0 || c > 4095) continue; if (@cells[c] == null) { array<int> a; @cells[c] = a; } cells[c].insertLast(i); }
    }
    texMap = loadTex("rigit_ui_map.jpg"); texIcon = loadTex("rigit_ui_icons.png"); mapReady = true;
    game.log("[RigIt] map data: " + nl + " roads, " + nn + " junctions");
}

// ---------------------------------------------------------------- finding the way

class Snap { int e = -1; int seg = 0; float t = 0.f; float along = 0.f; vector2 p; float d = 1e18f; }
Snap@ nearestRoad(vector2 q)
{
    Snap best; int cx = int(q.x / 512.f), cz = int(q.y / 512.f);
    for (int r = 1; r <= 9 && best.e < 0; r += 4)
        for (int z = cz - r; z <= cz + r; z++) for (int x = cx - r; x <= cx + r; x++)
        {
            if (x < 0 || z < 0 || x > 63 || z > 63 || @cells[z*64+x] == null) continue; array<int>@ L = cells[z*64+x];
            for (uint i = 0; i < L.length(); i++)
            {
                int e = L[i], f = geF[e]; float bias = geC[e] == C_INTER || geC[e] == C_RAMP ? 6.f : 0.f;      // beside an interstate you mean the road next to it
                for (int k = 0; k < geK[e] - 1; k++)
                {
                    vector2 a = geP[f+k], b = geP[f+k+1] - a; float l2 = b.squaredLength(), t = l2 < 1e-3f ? 0.f : clamp((q - a).dotProduct(b) / l2, 0.f, 1.f); vector2 p = a + b * t; float d = p.distance(q) + bias;
                    if (d < best.d) { best.d = d; best.e = e; best.seg = k; best.t = t; best.p = p; }
                }
            }
        }
    if (best.e >= 0) { int f = geF[best.e]; float s = 0.f; for (int k = 0; k < best.seg; k++) s += geP[f+k].distance(geP[f+k+1]); s += best.p.distance(geP[f+best.seg]); best.along = geL[best.e] > 0.1f ? clamp(s / geL[best.e], 0.f, 1.f) : 0.f; }
    return best;
}
array<float> hK; array<int> hV;
void heapPush(float k, int v) { int i = int(hK.length()); hK.insertLast(k); hV.insertLast(v); while (i > 0) { int p = (i - 1) >> 1; if (hK[p] <= k) break; hK[i] = hK[p]; hV[i] = hV[p]; i = p; } hK[i] = k; hV[i] = v; }
int heapPop() { int v = hV[0]; int n = int(hK.length()) - 1; float k = hK[n]; int w = hV[n]; hK.resize(n); hV.resize(n); if (n == 0) return v; int i = 0; while (true) { int c = i * 2 + 1; if (c >= n) break; if (c + 1 < n && hK[c+1] < hK[c]) c++; if (hK[c] >= k) break; hK[i] = hK[c]; hV[i] = hV[c]; i = c; } hK[i] = k; hV[i] = w; return v; }

array<vector2> routeP; array<float> routeL, routeS; int routeAt = 0; float routeOff = 0.f, routeWait = 0.f; vector2 routeFor(-1, -1); float routeKm = 0.f, routeMin = 0.f;
array<vector2> tmpP; array<float> tmpS;
void add(vector2 p, float speed) { if (tmpP.length() == 0 || tmpP[tmpP.length()-1].distance(p) > 0.5f) { tmpP.insertLast(p); tmpS.insertLast(speed); } }
/// The points of a piece between two places along it, in driving order
void addPiece(int e, bool back, Snap@ from, Snap@ to)
{
    int f = geF[e], n = geK[e]; float v = geL[e] / geT[e]; int i0 = 0, i1 = n - 1;
    if (!back) { if (@from != null) { add(from.p, v); i0 = from.seg + 1; } if (@to != null) i1 = to.seg; for (int i = i0; i <= i1; i++) add(geP[f+i], v); if (@to != null) add(to.p, v); }
    else { i0 = n - 1; i1 = 0; if (@from != null) { add(from.p, v); i0 = from.seg; } if (@to != null) i1 = to.seg + 1; for (int i = i0; i >= i1; i--) add(geP[f+i], v); if (@to != null) add(to.p, v); }
}
bool findRoute(vector2 a, vector2 b)
{
    routeP.resize(0); routeFor = b; routeAt = 0; if (!mapReady) return false;
    Snap@ S = nearestRoad(a), G = nearestRoad(b); if (S.e < 0 || G.e < 0) return false;
    tmpP.resize(0); tmpS.resize(0); add(a, 6.f);
    if (S.e == G.e && (G.along >= S.along || geOne[S.e] == 0)) addPiece(S.e, G.along < S.along, S, G);
    else
    {
        int n = int(gnP.length()); array<float> cost(n, 1e18f); array<int> came(n, -1); array<bool> done(n, false); hK.resize(0); hV.resize(0);
        float T = geT[S.e]; int s1 = geB[S.e], s0 = geA[S.e]; cost[s1] = (1.f - S.along) * T; came[s1] = -2; heapPush(cost[s1] + gnP[s1].distance(b) / 29.f, s1);
        if (geOne[S.e] == 0 && S.along * T < cost[s0]) { cost[s0] = S.along * T; came[s0] = -3; heapPush(cost[s0] + gnP[s0].distance(b) / 29.f, s0); }
        int g0 = geA[G.e], g1 = geOne[G.e] == 0 ? geB[G.e] : -1, end = -1; float best = 1e18f, GT = geT[G.e];
        while (hV.length() > 0)
        {
            if (hK[0] >= best) break;
            int u = heapPop(); if (done[u]) continue; done[u] = true; float c = cost[u];
            if (u == g0 && c + G.along * GT < best) { best = c + G.along * GT; end = u; }
            if (u == g1 && c + (1.f - G.along) * GT < best) { best = c + (1.f - G.along) * GT; end = u; }
            for (int i = adjAt[u]; i < adjAt[u+1]; i++)
            {
                int e = adj[i] >> 1; int w = (adj[i] & 1) == 0 ? geB[e] : geA[e]; float d = c + geT[e];
                if (!done[w] && d < cost[w]) { cost[w] = d; came[w] = adj[i]; heapPush(d + gnP[w].distance(b) / 29.f, w); }
            }
        }
        if (end < 0) return false;
        array<int> way; int u = end; while (came[u] >= 0) { way.insertLast(came[u]); int e = came[u] >> 1; u = (came[u] & 1) == 0 ? geA[e] : geB[e]; }
        addPiece(S.e, came[u] == -3, S, null);
        for (int i = int(way.length()) - 1; i >= 0; i--) addPiece(way[i] >> 1, (way[i] & 1) == 1, null, null);
        addPiece(G.e, end == g1 && !(end == g0 && best < cost[end] + (1.f - G.along) * GT - 0.001f), null, G);
    }
    add(b, 6.f); int m = int(tmpP.length()); if (m < 2) return false;
    routeP = tmpP; routeS = tmpS; routeL.resize(m); routeL[m-1] = 0.f; for (int i = m - 2; i >= 0; i--) routeL[i] = routeL[i+1] + routeP[i].distance(routeP[i+1]);
    return true;
}

// ---------------------------------------------------------------- waypoint and guidance

bool hasWay = false; vector2 way; Ogre::SceneNode@ wayNode = null;
void setWay(vector2 p) { hasWay = true; way = p; routeFor = vector2(-1, -1); routeWait = 0.f; saveSoon(); }
void clearWay() { hasWay = false; routeP.resize(0); routeFor = vector2(-1, -1); if (@wayNode != null) wayNode.setVisible(false); saveSoon(); }
/// Where the line on the map leads: your waypoint, or the job if you set none
bool gpsTarget(vector2 &out to)
{
    Goal@ his = driversGoal(); if (@his != null) { to = his.at; return his.isWay || to.distance(v2(pos)) > 90.f; }      // you ride along: where the driver is going
    if (hasWay) { to = way; return true; }
    if (markLabel != "" && flat(markAt, pos) > 90.f) { to = v2(markAt); return true; }
    return false;
}
vector3 wayPoint() { vector3 p(way.x, 0, way.y); p.y = game.getGroundHeight(p); if (p.y < 0.f) p.y = 0.f; return p; }
void runGps(float dt)
{
    if (!mapReady) return;
    vector2 to, p = v2(pos); routeWait -= dt;
    BeamClass@ in_ = seatedIn(); if (hasWay && p.distance(way) < (@in_ == null ? 8.f : 22.f)) { good("You're at your waypoint"); clearWay(); }
    Goal@ his = driversGoal(); if (@his != null ? his.isWay : hasWay)
    {
        vector3 wp = @his != null ? his.ground() : wayPoint(); if (@wayNode == null) @wayNode = spawnProp("rigit_marker_way.mesh", wp, 0.f);
        if (@wayNode != null) { wayNode.setPosition(wp); wayNode.setVisible(true); }
    }
    if (!gpsTarget(to)) { if (routeP.length() > 0) routeP.resize(0); routeFor = vector2(-1, -1); return; }
    if (to.distance(routeFor) > 25.f && routeWait <= 0.f) { routeWait = 1.5f; findWay(p, to); }
    int n = int(routeP.length()); if (n < 2) return;
    // slide along the line as you drive; off it for a moment means a new one
    float bd = 1e9f; int bi = routeAt; float run = 0.f; if (routeAt > n - 2) routeAt = n - 2;
    for (int i = routeAt > 3 ? routeAt - 3 : 0; i < n - 1 && run < 700.f; i++)
    {
        vector2 a = routeP[i], b = routeP[i+1] - a; float l2 = b.squaredLength(), t = l2 < 1e-3f ? 0.f : clamp((p - a).dotProduct(b) / l2, 0.f, 1.f); float d = (a + b * t).distance(p);
        if (i >= routeAt) run += sqrt(l2); if (d < bd - 0.01f) { bd = d; bi = i; }
    }
    routeAt = bi; routeKm = (routeL[bi+1] + routeP[bi+1].distance(p)) / 1000.f;
    routeOff = bd > 45.f ? routeOff + dt : 0.f; if (routeOff > 1.2f && routeWait <= 0.f) { routeOff = 0.f; routeWait = 3.f; findWay(p, to); }
    // the right road, the wrong way: turn round where you may, or go another way
    if (@in_ != null && in_.getSpeed() > 5.f) { vector3 v = in_.getNodeVelocity(0); vector2 u = routeP[bi+1] - routeP[bi]; float l = u.length() * sqrt(v.x * v.x + v.z * v.z); routeBack = l > 0.1f && (u.x * v.x + u.y * v.z) / l < -0.6f ? routeBack + dt : 0.f; if (routeBack > 2.5f && routeWait <= 0.f) { routeBack = 0.f; routeWait = 4.f; findWay(p, to); } } else routeBack = 0.f;
}
/// The way a driver may take: on his own side, along one-way streets, over no median, and rather on a fast road than on a short one
float routeBack = 0.f;
void findWay(vector2 a, vector2 b)
{
    BeamClass@ in_ = seatedIn(); vector3 h(0, 0, 0); if (@in_ != null) { h = in_.getNodeVelocity(0); h.y = 0.f; if (h.length() < 2.f) { h = hasFrame(in_) ? fromTruck(in_, vector3(0, 0, 0)) - fromTruck(in_, vector3(1, 0, 0)) : vector3(0, 0, 0); h.y = 0.f; } }
    vector3 to(b.x, 0.f, b.y); to.y = game.getGroundHeight(vector3(b.x, 3000.f, b.y)); array<vector3>@ r = game.roadRoute(pos, h, to); if (r.length() < 2) { findRoute(a, b); return; }
    routeFor = b; routeAt = 0; int m = r.length() + 2; routeP.resize(m); routeS.resize(m); routeP[0] = a; routeS[0] = 6.f; for (int i = 0; i < m - 2; i++) { routeP[i+1] = vector2(r[i].x, r[i].z); routeS[i+1] = i == 0 ? 6.f : r[i].y; } routeP[m-1] = b; routeS[m-1] = 6.f;
    routeL.resize(m); routeL[m-1] = 0.f; for (int i = m - 2; i >= 0; i--) routeL[i] = routeL[i+1] + routeP[i].distance(routeP[i+1]);
}
float routeMinutes() { float s = 0.f; for (int i = routeAt; i < int(routeP.length()) - 1; i++) s += routeP[i].distance(routeP[i+1]) / (routeS[i+1] < 5.f ? 5.f : routeS[i+1]); return s / 60.f; }


// ---------------------------------------------------------------- drawing

vector2 vC; float vS = 0.04f; vector2 vA, vB, vM;       // the view being drawn: centre (m), pixels per metre, corners, middle on screen
float vTurn = 0.f;            // the small map turns with you; the big one never does
vector2 turned(vector2 d) { float c = cos(vTurn), n = sin(vTurn); return vector2(d.x * c - d.y * n, d.x * n + d.y * c); }
vector2 toMap(vector2 w) { return vTurn == 0.f ? (w - vC) * vS + vM : turned((w - vC) * vS) + vM; }
vector2 fromMap(vector2 s) { return (s - vM) / vS + vC; }
array<int> visBig, visMini; float visT = 0.f; vector2 visC; float visS = 0.f;
void pickVisible(array<int>@ outp, float margin)
{
    vector2 a = fromMap(vA) - vector2(margin, margin), b = fromMap(vB) + vector2(margin, margin); outp.resize(0);
    for (uint i = 0; i < mlC.length(); i++)
    {
        int c = mlC[i]; if ((c == C_STREET && vS < 0.075f) || (c == C_RAMP && vS < 0.036f * U) || (c == C_ART && vS < 0.022f * U)) continue;
        if (mlB[i*4] > b.x || mlB[i*4+1] > b.y || mlB[i*4+2] < a.x || mlB[i*4+3] < a.y) continue;
        outp.insertLast(i);
    }
}
array<color> CASE = {rgb(0x8c3420), rgb(0x9c7a2c), rgb(0xb3a68f), rgb(0xc9bda9), rgb(0x8c3420), rgb(0x8a7350)}, FILL = {rgb(0xe8694a), rgb(0xf4c95c), rgb(0xfffaf0), rgb(0xffffff), rgb(0xf0a088), rgb(0xd9c49a)};
array<float> ROADM = {11.f, 9.f, 11.f, 8.f, 6.f, 6.f}, ROADPX = {4.2f, 2.8f, 1.8f, 1.2f, 1.4f, 1.6f};
// ---- names: every street has one (tools/world/names.py). On the map along the street, the closer you look the more of them; neighborhoods in between
array<int> nmLine, nmName, nmClass; array<vector2> nmP; array<float> nmTurn, nmRoom; string streetNow = ""; float streetT = 0.f;
void loadNames()
{
    nmLine.resize(0); nmP.resize(0); array<float>@ n = game.loadNumbers("rigit_names.txt", UI_RG); if (@n == null || n.length() < 3) return; int a = int(n[0]), b = int(n[1]), o = 2; if (int(n.length()) < 2 + a + b * 6 || a != int(mlC.length())) { game.log("[RigIt] the street names don't belong to this map"); return; }
    nmLine.resize(a); for (int i = 0; i < a; i++) nmLine[i] = int(n[o + i]); o += a; nmP.resize(b); nmTurn.resize(b); nmName.resize(b); nmClass.resize(b); nmRoom.resize(b);
    for (int i = 0; i < b; i++) { nmP[i] = vector2(n[o], n[o+1]); nmTurn[i] = n[o+2] * 0.001f; nmName[i] = int(n[o+3]); nmClass[i] = int(n[o+4]); nmRoom[i] = n[o+5]; o += 6; }
}
array<uint> nmNear;           // the names that can be on the big map now
void drawNames(float z)
{
    color ink = rgb(0x2b3036), pale = rgb(0xfdfbf4, 0.95f); const array<float> FROM = {0.075f, 0.20f, 0.34f, 0.12f}, SIZE = {25.f, 21.f, 18.f, 18.f};
    if (z > 0.055f && z < 0.30f) for (uint i = 0; i < HOOD.length(); i++)                              // the neighborhoods of Ashburn: too small from far out, in the way of the street names up close
    {
        vector2 c = toMap(vector2(HOOD_U[i], HOOD_V[i]) * WORLD); if (!inView(c, 60)) continue; string t = upper(HOOD[i]); float s = z < 0.1f ? 19.f : 24.f, a = clamp((z - 0.055f) * 60.f, 0.f, 1.f) * clamp((0.30f - z) * 20.f, 0.f, 1.f); vector2 h = ImGui::TextSize(F_HEAD, s * U, t) * 0.5f; if (!freeSpot(c, h)) continue; take(c, h); halo(F_HEAD, s, c, fade(rgb(0x5d5147), a), fade(pale, 0.8f * a), t, 1.8f);
    }
    if (z > 0.07f) for (uint j = 0; j < nmNear.length(); j++) { uint i = nmNear[j]; if (nmClass[i] != 4) continue; vector2 c = toMap(nmP[i]) + vector2(0, -26 * U); string t = ST_NAME[nmName[i]]; vector2 h = ImGui::TextSize(F_BOLD, 16 * U, t) * 0.5f + vector2(6, 3) * U; if (!inView(c, 0) || !freeSpot(c, h)) continue; take(c, h); dl.AddRectFilled(c - h, c + h, rgb(0x10683e), 4 * U); dl.AddRect(c - h, c + h, rgb(0xf4f6f0), 4 * U, 15, 1.2f * U); txtMid(F_BOLD, 16, c, rgb(0xffffff), t); }
    for (int pass = 0; pass < 4; pass++) { int k = pass == 3 ? 2 : pass == 2 ? 3 : pass; if (z < FROM[k]) continue; for (uint j = 0; j < nmNear.length(); j++)
    {
        uint i = nmNear[j]; if (nmClass[i] != k) continue; vector2 c = toMap(nmP[i]); if (!inView(c, 0)) continue; string t = ST_NAME[nmName[i]]; float s = SIZE[k] * (z > 0.8f ? 1.15f : 1.f); vector2 b = ImGui::TextSize(k < 2 ? F_BOLD : F_TEXT, s * U, t);
        if (k > 0 && b.x > nmRoom[i] * vS * 1.15f) continue; float cs = abs(cos(nmTurn[i])), sn = abs(sin(nmTurn[i])); vector2 h = vector2(b.x * cs + b.y * sn, b.x * sn + b.y * cs) * 0.5f; if (!freeSpot(c, h * 0.92f)) continue; take(c, h);
        int v0 = dl.VtxCount(); halo(k < 2 ? F_BOLD : F_TEXT, s, c, k == 0 ? rgb(0xa3261c) : ink, pale, t, 1.5f); dl.Turn(v0, c, nmTurn[i]);
    } }
}
/// The street you are on, from the lines round you
void streetFrame2(array<int>@ vis)
{
    if (nmLine.length() == 0) { streetNow = ""; return; } vector2 p = v2(pos); float best = 14.f; int b = -1;
    for (uint i = 0; i < vis.length(); i++)
    {
        int l = vis[i]; if (nmLine[l] < 0 || p.x < mlB[l*4] - 14.f || p.y < mlB[l*4+1] - 14.f || p.x > mlB[l*4+2] + 14.f || p.y > mlB[l*4+3] + 14.f) continue;
        for (int k = mlA[l]; k < mlA[l] + mlK[l] - 1; k++) { vector2 u = mlP[k+1] - mlP[k], w = p - mlP[k]; float q = clamp(u.dotProduct(w) / max(u.squaredLength(), 0.01f), 0.f, 1.f), d = (w - u * q).length(); if (nmLine[l] >= 0 && ST_NAME[nmLine[l]] == streetNow) d -= 3.f; if (d < best) { best = d; b = nmLine[l]; } }
    }
    streetNow = b < 0 ? "" : ST_NAME[b];
}
array<int> ORDER = {C_STREET, C_DIRT, C_ART, C_RAMP, C_STATE, C_INTER};
void drawView(array<int>@ vis, bool mini)
{
    fillBox(vA, vB - vA, rgb(0x6896b4)); dl.AddImage(texMap, toMap(vector2(0, 0)), toMap(vector2(WORLD, WORLD)), vector2(0, 0), vector2(1, 1), color(1, 1, 1, 1));
    float k = mini ? 1.15f : 1.f;
    for (uint o = 0; o < 6; o++)
    {
        int c = ORDER[o]; float w = ROADM[c] * vS; if (w < ROADPX[c] * U * k) w = ROADPX[c] * U * k; float rim = 1.4f * U; if (c == C_STREET && w < 2.2f * U) rim = 0.f;
        if (rim > 0.f) for (uint i = 0; i < vis.length(); i++) if (mlC[vis[i]] == c) dl.AddPath(mlP, mlA[vis[i]], mlK[vis[i]], vC, vS, vM, CASE[c], w + rim * 2.f);
        for (uint i = 0; i < vis.length(); i++) if (mlC[vis[i]] == c) dl.AddPath(mlP, mlA[vis[i]], mlK[vis[i]], vC, vS, vM, FILL[c], w);
    }
    int n = int(routeP.length());
    if (n > 1 && routeAt < n)
    {
        float w = 7.f * U; if (12.f * vS > w) w = 12.f * vS; vector2 p = v2(pos), q = routeP[routeAt+1 < n ? routeAt+1 : n-1];
        dl.AddLine(toMap(p), toMap(q), rgb(0x123a86), w + 3.f * U); dl.AddPath(routeP, routeAt + 1, n - routeAt - 1, vC, vS, vM, rgb(0x123a86), w + 3.f * U);
        dl.AddLine(toMap(p), toMap(q), rgb(0x3f8cff), w); dl.AddPath(routeP, routeAt + 1, n - routeAt - 1, vC, vS, vM, rgb(0x3f8cff), w);
    }
}
// what is taken on the map, in 24 columns of the screen, so that a name only looks at its neighbors
array<vector2> takenA, takenB; array<array<uint>> takenIn(24);
void clearTaken() { takenA.resize(0); takenB.resize(0); for (uint i = 0; i < 24; i++) takenIn[i].resize(0); }
int mapColumn(float x) { int c = int((x - vA.x) / (vB.x - vA.x) * 24.f); return c < 0 ? 0 : c > 23 ? 23 : c; }
bool freeSpot(vector2 c, vector2 half)
{
    vector2 a = c - half, b = c + half; int last = mapColumn(b.x);
    for (int k = mapColumn(a.x); k <= last; k++) { array<uint>@ in_ = takenIn[k]; for (uint j = 0; j < in_.length(); j++) { uint i = in_[j]; if (a.x < takenB[i].x && b.x > takenA[i].x && a.y < takenB[i].y && b.y > takenA[i].y) return false; } }
    return true;
}
void take(vector2 c, vector2 half) { uint n = takenA.length(); takenA.insertLast(c - half); takenB.insertLast(c + half); int last = mapColumn(c.x + half.x); for (int k = mapColumn(c.x - half.x); k <= last; k++) takenIn[k].insertLast(n); }
bool inView(vector2 s, float m = 0.f) { return s.x > vA.x - m && s.y > vA.y - m && s.x < vB.x + m && s.y < vB.y + m; }
void icon(int cx, int cy, vector2 c, float size) { vector2 h(size * U * 0.5f, size * U * 0.5f); dl.AddImage(texIcon, c - h, c + h, vector2(cx / 8.f, cy / 4.f), vector2((cx + 1) / 8.f, (cy + 1) / 4.f), color(1, 1, 1, 1)); }
void pin(int cx, vector2 c, float size) { icon(cx, 1, c - vector2(0, size * U * 0.48f), size); }        // its tip is on the spot
void numberSign(vector2 c, int num, bool big, float s)
{
    string t = "" + num; vector2 h(s * U * 0.5f, s * U * 0.5f);
    if (big)
    {
        float u0 = 0.f, u1 = 0.125f; if (num > 99) { h.x *= 172.f / 128.f; u0 = 0.125f; u1 = 0.125f + 172.f / 1024.f; }
        dl.AddImage(texIcon, c - h, c + h, vector2(u0, 0), vector2(u1, 0.25f), color(1, 1, 1, 1)); txtMid(F_HEAD, s * 0.56f, c + vector2(0, s * U * 0.07f), color(1, 1, 1, 1), t);
    }
    else { dl.AddImage(texIcon, c - h, c + h, vector2(0.375f, 0), vector2(0.5f, 0.25f), color(1, 1, 1, 1)); txtMid(F_HEAD, s * 0.66f, c + vector2(0, -s * U * 0.005f), rgb(0x1c2126), t); }
}
array<uint> snNear; uint snAll = 0; float snGap = 0.f, snS = 1.f; vector2 snC;
void numberSigns(float gap, float size)
{
    // the few that can be on screen, looked up when the view has moved on. There are thousands on the island
    if (gap != snGap || shP.length() != snAll || abs(vS / snS - 1.f) > 0.01f || vC.distance(snC) * vS > 60.f * U)
    {
        snGap = gap; snAll = shP.length(); snS = vS; snC = vC; snNear.resize(0); float r = ((vB - vA).length() * 0.5f + 70.f * U) / vS; int step = 1; while (step * 400.f * vS < gap * U) step *= 2;
        for (int pass = 0; pass < 2; pass++) for (uint i = 0; i < snAll; i++)
            if (shBig[i] == (pass == 0) && (shMid[i] || shI[i] % step == step / 2) && (pass == 0 || vS >= 0.028f) && abs(shP[i].x - vC.x) < r && abs(shP[i].y - vC.y) < r) snNear.insertLast(i);
    }
    for (uint j = 0; j < snNear.length(); j++)
    {
        uint i = snNear[j]; vector2 c = toMap(shP[i]); if (!inView(c)) continue; float s = shBig[i] ? size : size * 0.8f; vector2 h(s * U * 0.62f, s * U * 0.55f);
        if (!freeSpot(c, h)) continue; take(c, h); numberSign(c, shN[i], shBig[i], s);
    }
}
void arrow(vector2 c, float heading, float size, color col)
{
    vector2 f(cos(heading), sin(heading)), r(-f.y, f.x); float s = size * U;
    dl.AddTriangleFilled(c + f * s * 1.35f, c - f * s * 1.0f + r * s * 1.02f, c - f * s * 1.0f - r * s * 1.02f, rgb(0x14202c));
    dl.AddTriangleFilled(c + f * s, c - f * s * 0.72f + r * s * 0.72f, c - f * s * 0.38f, col); dl.AddTriangleFilled(c + f * s, c - f * s * 0.38f, c - f * s * 0.72f - r * s * 0.72f, mix(col, color(0, 0, 0, 1), 0.2f));
}
float heading() { BeamClass@ t = seatedIn(); return @t == null ? rot : t.getRotation() - 1.5707963f; }

array<vector2> plP; array<int> plI; array<string> plT;  // places with a badge
array<uint> plNear;                                    // the ones the small map can show from here, looked up a few times a second
void place(vector3 p, int ic, string t) { plP.insertLast(v2(p)); plI.insertLast(ic); plT.insertLast(t); }
// ---- what you want to see: whole kinds of places, or this one and that one
const array<string> LG_NAME = {"Yours", "Jobs", "Gas stations", "Stores", "Motels", "Apartments for rent", "Homes for sale", "Decals and paint", "Camps and events", "Furniture stores", "Junk yards", "Shops for sale", "Car dealers"}; const array<int> LG_ICON = {6, 5, 4, 14, 19, 20, 13, 11, 18, 21, 22, 23, 24}; const int LG_N = 13;
int kindOnMap(int ic) { return ic == 6 || ic == 12 ? 0 : ic == 5 || ic == 10 ? 1 : ic == 4 ? 2 : ic == 14 || ic == 15 ? 3 : ic == 19 ? 4 : ic == 20 ? 5 : ic == 13 ? 6 : ic == 11 ? 7 : ic == 21 ? 9 : ic == 22 ? 10 : ic == 23 ? 11 : 8; }
array<bool> lgOff(LG_N, false); array<string> lgHid; int lgOpen = -1; float lgRoll = 0.f; bool lgShown = true; vector2 lgA, lgS;
string placeKey(uint i) { return int(plP[i].x) + "_" + int(plP[i].y); }
bool placeShown(uint i) { return !lgOff[kindOnMap(plI[i])] && (lgHid.length() == 0 || lgHid.find(placeKey(i)) < 0); }
int kindsShown() { int n = 0; for (uint i = 0; i < LG_N; i++) if (!lgOff[i]) n++; return n; }
string lgPack() { string s = "v"; for (uint i = 0; i < LG_N; i++) if (lgOff[i]) s += " " + i; for (uint i = 0; i < lgHid.length(); i++) s += " " + lgHid[i]; return s; }
void lgUnpack(string s) { lgHid.resize(0); for (uint i = 0; i < LG_N; i++) lgOff[i] = false; array<string>@ f = s.split(" "); for (uint i = 1; i < f.length(); i++) if (f[i].findFirst("_") > 0) lgHid.insertLast(f[i]); else { int k = int(parseInt(f[i])); if (k >= 0 && k < LG_N) lgOff[k] = true; } }
bool lgBox(vector2 a, bool on, bool half) { vector2 z = vector2(24, 24) * U; fillBox(a, z, on ? rgb(0xf5bd3a) : rgb(0x47525c), 5); color ink = rgb(0x1b2025); if (on && half) dl.AddLine(a + vector2(6, 12) * U, a + vector2(18, 12) * U, ink, 3.5f * U); else if (on) { dl.AddLine(a + vector2(5, 12) * U, a + vector2(10, 18) * U, ink, 3.5f * U); dl.AddLine(a + vector2(10, 18) * U, a + vector2(19, 6) * U, ink, 3.5f * U); } return hit(a - vector2(4, 4) * U, z + vector2(8, 8) * U); }
void legend()
{
    float w = 340.f * U, row = 36.f * U; color white(1, 1, 1, 1), dim = rgb(0xa9b2ba); array<int> n(LG_N, 0), hid(LG_N, 0), L; array<float> D;
    for (uint i = 0; i < plP.length(); i++) { int k = kindOnMap(plI[i]); n[k]++; if (lgHid.length() > 0 && lgHid.find(placeKey(i)) >= 0) hid[k]++; if (k == lgOpen) { float d = plP[i].distance(v2(pos)); uint at = 0; while (at < D.length() && D[at] < d) at++; D.insertAt(at, d); L.insertAt(at, int(i)); } }
    int most = 9, rows = lgOpen < 0 ? 0 : min(most, int(L.length())); if (lgOpen >= 0 && over(lgA, lgS)) { float wh = ImGui::GetMouseWheel(); if (wh != 0.f) lgRoll -= wh * 3.f; } lgRoll = clamp(lgRoll, 0.f, float(max(0, int(L.length()) - most)));
    lgS = vector2(w, lgShown ? 112 * U + LG_N * row + rows * 30.f * U + (rows > 0 ? 8 * U : 0.f) : 52 * U); lgA = vector2(DS.x - w - 28 * U, 28 * U); fillBox(lgA, lgS, rgb(0x1b2025, 0.94f), 10); if (over(lgA, lgS)) overUi = true;
    vector2 p = lgA + vector2(20, 12) * U; txt(F_BOLD, 24, p, white, "Show on the map"); txtRight(F_BOLD, 20, p + vector2(w - 40 * U, 3 * U), rgb(0xf5bd3a), lgShown ? "Hide" : "Open"); if (hit(lgA, vector2(w, 50 * U))) { lgShown = !lgShown; return; } if (!lgShown) return; p.y += 44 * U;
    for (int k = 0; k < LG_N; k++)
    {
        bool on = !lgOff[k]; if (lgBox(p + vector2(0, 5 * U), on, hid[k] > 0)) { if (on && hid[k] == 0) lgOff[k] = true; else { lgOff[k] = false; for (uint i = 0; i < plP.length(); i++) if (kindOnMap(plI[i]) == k) { int h = lgHid.find(placeKey(i)); if (h >= 0) lgHid.removeAt(h); } } saveSoon(); }
        int ic = LG_ICON[k]; vector2 c = p + vector2(48, 17) * U; if (ic >= 24) icon(ic - 24, 3, c, 28.f); else if (ic >= 16) icon(ic - 16, 2, c, 28.f); else if (ic >= 10) icon(ic - 8, 1, c, 28.f); else icon(ic, 0, c, 28.f);
        txt(F_TEXT, 21, p + vector2(72, 5) * U, on ? white : dim, LG_NAME[k]); txtRight(F_TEXT, 19, p + vector2(w - 62 * U, 6 * U), dim, "" + n[k]); bool op = lgOpen == k; vector2 m = p + vector2(w - 48 * U, 17 * U); float z = 6 * U;
        if (n[k] > 0) { if (op) dl.AddTriangleFilled(m + vector2(-z, -z * 0.6f), m + vector2(z, -z * 0.6f), m + vector2(0, z * 0.8f), white); else dl.AddTriangleFilled(m + vector2(-z * 0.6f, -z), m + vector2(z * 0.8f, 0), m + vector2(-z * 0.6f, z), dim); }
        if (n[k] > 0 && hit(p + vector2(34 * U, 0), vector2(w - 74 * U, row))) { lgOpen = op ? -1 : k; lgRoll = 0.f; } p.y += row;
        if (op)
        {
            for (int j = 0; j < rows; j++) { int i = L[int(lgRoll) + j]; bool vis = lgHid.find(placeKey(i)) < 0; vector2 q = p + vector2(34 * U, 0); if (lgBox(q + vector2(0, 2 * U), vis && on, false)) { if (vis) lgHid.insertLast(placeKey(i)); else lgHid.removeAt(lgHid.find(placeKey(i))); lgOff[k] = false; saveSoon(); }
                string s = plT[i]; int cut = s.findFirst(","); if (k != 0 && cut > 0) s = s.substr(0, cut); if (s.findFirst("For sale: ") == 0) s = s.substr(10); float room = w - 170 * U; while (s.length() > 4 && wide(F_TEXT, 18, s) > room) s = s.substr(0, s.length() - 4) + ".."; txt(F_TEXT, 18, q + vector2(34, 4) * U, vis && on ? white : dim, s); txtRight(F_TEXT, 17, p + vector2(w - 40 * U, 5 * U), dim, kmText(D[int(lgRoll) + j]));
                if (hit(q + vector2(32 * U, 0), vector2(w - 110 * U, 29 * U))) { mC = plP[i]; if (zoomTo < 0.22f * U) zoomTo = 0.22f * U; zoomAt = DS * 0.5f; } p.y += 30.f * U; }
            p.y += 8 * U;
        }
    }
    vector2 b(144 * U, 38 * U); p.y += 6 * U; if (button(p, b, "All", rgb(0x39424b), white, true, 6, 20)) { lgHid.resize(0); for (uint i = 0; i < LG_N; i++) lgOff[i] = false; saveSoon(); } if (button(p + vector2(b.x + 12 * U, 0), b, "None", rgb(0x39424b), white, true, 6, 20)) { for (uint i = 0; i < LG_N; i++) lgOff[i] = true; saveSoon(); }
}
void listPlaces()
{
    plP.resize(0); plI.resize(0); plT.resize(0); plNear.resize(0); visT = 0.f;
    for (uint i = 0; i < GAS_STATIONS.length(); i++) place(GAS_STATIONS[i], 4, "Gas station");
    for (uint i = 0; i < DEPOT_BOARD.length(); i++) place(DEPOT_BOARD[i], 5, DEPOT_TOWN[i] + " depot, job board");
    for (uint i = 0; i < VENUE.length(); i++) place(VENUE_AT[i], i == 0 ? 16 : i == 1 ? 17 : 18, VENUE[i]);
    place(FARM_ZONE, 10, "Halvorsen Farm"); for (uint i = 0; i < LV_SHOP.length(); i++) place(LV_SHOP[i], 11, "Calder Graphics, decals, paint and body work"); for (uint i = 0; i < DEAL_POS.length(); i++) place(DEAL_POS[i], 24, dealName(i) + ". " + dealMeant(i)); for (uint i = 0; i < shops.length(); i++) place(shops[i].at, shops[i].mine ? 6 : 23, shops[i].mine ? whoseIs(shops[i].by) + shopName(i) : "Shop in " + shops[i].town + ", " + cash(shops[i].price)); if (!story) place(gLift, 6, "Your garage");
    for (uint i = 0; i < flats.length(); i++) place(flats[i].at, 12, (flats[i].what != "" ? "Your " + flats[i].what + " in " : flats[i].town2 ? "Your townhome in " : flats[i].up ? "Your apartment " + flats[i].id + " in " : "Your apartment in ") + flats[i].town);
    // a bed for tonight: only what is near your truck
    BeamClass@ t = actorById(truckId); vector3 near_ = @t != null ? t.getVehiclePosition() : pos; for (uint i = 0; i < MOTEL_AT.length(); i++) if (flat(MOTEL_AT[i], near_) < 3300.f || flat(MOTEL_AT[i], pos) < 3300.f) place(MOTEL_AT[i], 19, "Motel in " + whereIs(MOTEL_AT[i]) + ", $35 a night");
    for (uint i = 0; i < LEASE_AT.length(); i++) if (flat(LEASE_AT[i], pos) < 6000.f) place(LEASE_AT[i], 20, upper1(lower(LEASE_NAME[i])) + ", apartments for rent");
    for (uint i = 0; i < FURN_AT.length(); i++) { string w = whereIs(FURN_AT[i]); place(FURN_AT[i], 21, w != "" ? w + " furniture" : "Furniture store"); }
    for (uint i = 0; i < YARD_POS.length(); i++) place(YARD_POS[i], 22, YARD_NAME[i] + ", used parts");
    for (uint i = 0; i < homes.length(); i++) { Place@ h = homes[i]; if (h.annex) continue; if (h.pub) place(h.at, h.kind == HK_OUTFIT ? 15 : 14, h.name() + (h.town != "" ? " in " + h.town : "")); else place(h.at, h.mine ? 12 : 13, h.mine ? whoseIs(h.by) + h.name() : "For sale: " + h.name() + ", " + cash(h.price)); }
}

// ---------------------------------------------------------------- the big map

vector2 mC(16384, 16384); float mS = 0.f; vector2 grabC; float zoomTo = 0.f; vector2 zoomAt;
void openMap()
{
    if (!mapReady) { bad("No map of this place"); return; }
    listPlaces(); openScreen(SCR_MAP); mC = v2(pos); if (mS <= 0.f) mS = 0.06f * game.getDisplaySize().y / 1080.f; zoomTo = mS; visS = 0.f;
}
void runMap(float dt)
{
    if (!beginScreen(dt)) { endScreen(); return; }
    float full = DS.y / 30500.f;
    // move and zoom first, then draw
    vector2 panelA(28 * U, 28 * U), panelS(400 * U, 292 * U); bool onPanel = over(panelA, panelS) || over(lgA, lgS) || MP.y > DS.y - 54 * U;
    float wh = ImGui::GetMouseWheel(); if (wh != 0.f && !onPanel) { zoomTo = clamp(zoomTo * pow(2.f, wh * 1.35f), full, 1.6f * U); zoomAt = MP; }
    vM = DS * 0.5f; vA = vector2(0, 0); vB = DS;
    if (abs(zoomTo / mS - 1.f) > 0.002f) { vC = mC; vS = mS; vector2 w = fromMap(zoomAt); mS *= pow(zoomTo / mS, clamp(dt * 14.f, 0.f, 1.f)); vS = mS; mC = w - (zoomAt - vM) / vS; }
    if (clicked) grabC = mC;
    if (pressing && dragging && !(pressAt.x < panelA.x + panelS.x && pressAt.y < panelA.y + panelS.y) && !(pressAt.x > lgA.x && pressAt.y > lgA.y && pressAt.y < lgA.y + lgS.y)) mC = grabC - (MP - pressAt) / mS;
    float kx = (ImGui::IsKeyDown(KC_D) || ImGui::IsKeyDown(KC_RIGHT) ? 1.f : 0.f) - (ImGui::IsKeyDown(KC_A) || ImGui::IsKeyDown(KC_LEFT) ? 1.f : 0.f), kz = (ImGui::IsKeyDown(KC_S) || ImGui::IsKeyDown(KC_DOWN) ? 1.f : 0.f) - (ImGui::IsKeyDown(KC_W) || ImGui::IsKeyDown(KC_UP) ? 1.f : 0.f);
    mC += vector2(kx, kz) * (900.f * U * frameTime / mS); mC = vector2(clamp(mC.x, 1500, WORLD - 1500), clamp(mC.y, 1500, WORLD - 1500));
    vC = mC; vS = mS;
    if (visS == 0.f || abs(vS / visS - 1.f) > 0.02f || vC.distance(visC) * vS > 60.f) { pickVisible(visBig, 160.f / vS); visC = vC; visS = vS; vector2 a = fromMap(vA) - vector2(100, 100) / vS, b = fromMap(vB) + vector2(100, 100) / vS; nmNear.resize(0); for (uint i = 0; i < nmP.length(); i++) if (nmP[i].x > a.x && nmP[i].y > a.y && nmP[i].x < b.x && nmP[i].y < b.y) nmNear.insertLast(i); }
    game.coverWorld(); drawView(visBig, false);

    clearTaken(); float z = vS / U; color ink = rgb(0x23282d), pale = rgb(0xfbf8ee, 0.92f); vector2 meAt = toMap(v2(pos)); take(meAt, vector2(20, 20) * U);
    // badges claim their room first, names go where it is free
    string tip = ""; vector2 tipAt; int snap = -1; array<vector2> bP; array<int> bI; array<float> bS; bool few = kindsShown() <= 3;     // just these: then from far away, too
    for (uint i = 0; i < plP.length(); i++)
    {
        if (!placeShown(i)) continue;
        if (!few && ((plI[i] == 4 && z < 0.085f) || (plI[i] == 5 && z < 0.05f) || (plI[i] >= 10 && plI[i] != 12 && plI[i] < 16 && z < 0.05f) || (plI[i] == 13 && z < 0.085f) || (plI[i] == 20 && z < 0.42f) || (plI[i] == 21 && z < 0.12f) || ((plI[i] == 19 || plI[i] == 24) && z < 0.04f))) continue;
        vector2 c = toMap(plP[i]); if (!inView(c, 20)) continue; float s = plI[i] == 6 ? 40.f : z < 0.085f ? 26.f : 34.f; bP.insertLast(c); bI.insertLast(plI[i]); bS.insertLast(s); take(c, vector2(s, s) * U * 0.5f);
        if (!onPanel && MP.distance(c) < s * U * 0.55f) { tip = plT[i]; tipAt = c; snap = i; }
    }
    for (uint i = 0; i < TOWN.length(); i++)
    {
        vector2 c = toMap(vector2(TOWN_U[i], TOWN_V[i]) * WORLD); if (!inView(c, 200)) continue; float s = i == 0 ? 44.f : i == 1 ? 38.f : 29.f; if (z > 0.12f) s *= 1.25f;
        float a = z > 0.6f ? 0.55f : 1.f; vector2 t = ImGui::TextSize(F_HEAD, s * U, TOWN[i]), at = c;
        bool dot = z < 0.12f; int k = 0;                  // the name stands where nothing covers it: close by if it can, further out if the shops of the town are in the way
        for (; k < 40; k++) { if (k == 0 && dot) continue; float g = 0.6f + 0.55f * ((k - 1) / 4); int d = (k - 1) % 4; vector2 o = k == 0 ? vector2(0, 0) : d < 2 ? vector2(0, (d == 0 ? -1.f : 1.f) * t.y * g) : vector2((d == 2 ? 1.f : -1.f) * (t.x * 0.5f + 12 * U + t.y * (g - 0.6f)), 0); at = c + o; if (freeSpot(at, t * 0.46f)) break; }
        if (k == 40) at = c - vector2(0, dot ? t.y * 0.62f : 0.f);
        if (dot) { dl.AddCircleFilled(c, 6.5f * U, ink, 20); dl.AddCircleFilled(c, 4.f * U, i == 1 ? rgb(0xf5bd3a) : pale, 20); }
        halo(F_HEAD, s, at, fade(ink, a), fade(pale, a * 0.8f), TOWN[i], 2.2f); take(at, t * 0.5f);
    }
    if (z < 0.34f) for (uint i = 0; i < 4; i++)             // Highway 1 has a name: out on the water beside it, along the way it runs
    {
        const array<vector2> P = {vector2(20900, 3950), vector2(31100, 17200), vector2(22700, 28500), vector2(15300, 30700)}; const array<float> A = {0.21f, -1.35f, -0.90f, 0.13f};
        vector2 c = toMap(P[i]); if (!inView(c, 200) || (z < 0.05f && i == 2)) continue; float s = z < 0.05f ? 21.f : z < 0.12f ? 27.f : 34.f; int v0 = dl.VtxCount(); halo(F_HEAD, s, c, rgb(0x6b3f1d), fade(rgb(0xbcd8e6), 0.75f), "The Calder Coastal", 1.8f); dl.Turn(v0, c, A[i] + vTurn);
    }
    for (uint i = 0; i < SIGHT.length(); i++)
    {
        vector2 c = toMap(vector2(SIGHT_U[i], SIGHT_V[i]) * WORLD); if (!inView(c, 100) || (z < 0.05f && i >= 3 && i <= 6)) continue; float s = i == 0 || i == 7 ? 25.f : 20.f; vector2 t = ImGui::TextSize(F_TEXT, s * U, SIGHT[i]);
        if (!freeSpot(c, t * 0.5f)) continue; take(c, t * 0.5f); halo(F_TEXT, s, c, SIGHT_WET[i] ? rgb(0x1f4a66) : rgb(0x5a4a3a), fade(SIGHT_WET[i] ? rgb(0xbcd8e6) : pale, 0.7f), SIGHT[i], 1.4f);
    }
    for (uint i = 0; i < bP.length(); i++) { if (bI[i] >= 24) icon(bI[i] - 24, 3, bP[i], bS[i]); else if (bI[i] >= 16) icon(bI[i] - 16, 2, bP[i], bS[i]); else if (bI[i] >= 10) icon(bI[i] - 8, 1, bP[i], bS[i]); else icon(bI[i], 0, bP[i], bS[i]); }
    numberSigns(230.f, 40.f); drawNames(z);
    BeamClass@ t = actorById(truckId); if (@t != null && @me == null && flat(t.getVehiclePosition(), pos) > 12.f) { vector2 c = toMap(v2(t.getVehiclePosition())); icon(7, 0, c, 38); if (MP.distance(c) < 20 * U) { tip = "Your truck"; tipAt = c; } }
    if (markLabel != "") { vector2 c = toMap(v2(markAt)); pin(0, c, 50); if (MP.distance(c - vector2(0, 24 * U)) < 26 * U) { tip = markLabel; tipAt = c - vector2(0, 30 * U); } }
    if (hasWay) pin(1, toMap(way), 50);
    Goal@ his = driversGoal(); if (@his != null) { vector2 c = toMap(his.at); pin(his.isWay ? 1 : 0, c, 50); halo(F_BOLD, 22, c - vector2(0, 62 * U), rgb(0x14507f), rgb(0xffffff, 0.95f), his.name, 2.4f); }
    if (coopOn) for (int i = 0; i < game.coopFriends(); i++) if (!besideMe(i)) { vector2 c = toMap(v2(game.coopFriendAt(i))); c.x = clamp(c.x, 14 * U, DS.x - 14 * U); c.y = clamp(c.y, 14 * U, DS.y - 70 * U); dl.AddCircleFilled(c, 12.f * U, color(1, 1, 1, 1), 24); dl.AddCircleFilled(c, 9.f * U, C_FRIEND, 24); halo(F_BOLD, 22, c - vector2(0, 25 * U), rgb(0x14507f), rgb(0xffffff, 0.95f), game.coopName(game.coopFriendId(i)), 2.4f); }
    arrow(meAt, heading(), 17.f, color(1, 1, 1, 1));
    if (tip != "")
    {
        vector2 s = ImGui::TextSize(F_BOLD, 21 * U, tip) + vector2(24, 14) * U, a = tipAt + vector2(24 * U, -s.y * 0.5f); if (a.x + s.x > DS.x) a.x = tipAt.x - s.x - 24 * U;
        fillBox(a, s, rgb(0x1b2025, 0.95f), 6); txt(F_BOLD, 21, a + vector2(12, 6) * U, color(1, 1, 1, 1), tip);
    }
    mapPanel(panelA, panelS); legend();
    // scale bar and keys along the bottom
    fillBox(vector2(0, DS.y - 50 * U), vector2(DS.x, 50 * U), rgb(0x1b2025, 0.94f)); float x = 28 * U, y = DS.y - 38 * U; color dim = rgb(0xa9b2ba);
    array<string> K = {"Click", "Right click", "Wheel", "Drag", "M or Esc"}, D = {"set a waypoint", "clear it", "zoom", "move", "close"};
    for (uint i = 0; i < K.length(); i++) { txt(F_BOLD, 21, vector2(x, y), rgb(0xf5bd3a), K[i]); x += wide(F_BOLD, 21, K[i]) + 9 * U; txt(F_TEXT, 21, vector2(x, y), dim, D[i]); x += wide(F_TEXT, 21, D[i]) + 34 * U; }
    float m = 100.f; while (m * vS < 90.f * U) m *= m == 200.f || m == 2000.f ? 2.5f : 2.f; float w = m * vS; vector2 e(DS.x - 28 * U, DS.y - 18 * U);
    dl.AddLine(e, e - vector2(w, 0), color(1, 1, 1, 1), 3 * U); dl.AddLine(e, e - vector2(0, 9 * U), color(1, 1, 1, 1), 3 * U); dl.AddLine(e - vector2(w, 0), e - vector2(w, 9 * U), color(1, 1, 1, 1), 3 * U);
    txtRight(F_BOLD, 19, vector2(DS.x - 40 * U - w, DS.y - 36 * U), color(1, 1, 1, 1), kmText(m));

    if (released && !dragging && !overUi && !onPanel && screenTime > 0.2f) { if (snap >= 0) setWay(plP[snap]); else setWay(fromMap(MP)); }
    if (ImGui::IsMouseClicked(1) && !onPanel) clearWay();
    if (screenTime > 0.25f && ImGui::IsKeyPressed(KC_M, false)) closeScreen();
    endScreen();
}
void mapPanel(vector2 a, vector2 s)
{
    fillBox(a, s, rgb(0x1b2025, 0.94f), 10); vector2 p = a + vector2(24, 18) * U; color dim = rgb(0xa9b2ba), gold = rgb(0xf5bd3a);
    txt(F_HEAD, 40, p, color(1, 1, 1, 1), "Calder County"); p.y += 54 * U;
    vector2 to; bool on = gpsTarget(to); Goal@ his = driversGoal(); string name = !on ? "No destination" : @his != null ? his.name : hasWay ? "Your waypoint" : markLabel;
    txt(F_BOLD, 24, p, on ? ((@his != null ? his.isWay : hasWay) ? rgb(0x6aa8ff) : gold) : dim, name); p.y += 33 * U;
    if (on && routeP.length() > 1) txt(F_TEXT, 21, p, dim, kmText(routeKm * 1000.f) + " by road, about " + f0(routeMinutes() < 1.f ? 1.f : routeMinutes()) + " min");
    else txt(F_TEXT, 21, p, dim, on ? kmText(v2(pos).distance(to)) + " away" : "Click anywhere to set one");
    p.y += 44 * U; vector2 b(170 * U, 44 * U); color grey = rgb(0x39424b), w(1, 1, 1, 1);
    if (button(p, b, "Where am I", grey, w)) { mC = v2(pos); zoomTo = 0.22f * U; zoomAt = DS * 0.5f; }
    if (button(p + vector2(b.x + 12 * U, 0), b, "Whole map", grey, w)) { mC = vector2(WORLD, WORLD) * 0.5f; zoomTo = DS.y / 30500.f; zoomAt = DS * 0.5f; }
    p.y += b.y + 12 * U;
    if (button(p, b, "Garage", grey, w)) { vector3 g = baseStand(pos); mC = v2(g); setWay(v2(g)); }
    if (button(p + vector2(b.x + 12 * U, 0), b, "Clear waypoint", rgb(0x2a5fc0), w, hasWay)) clearWay();
}

// ---------------------------------------------------------------- the small map in the corner

float miniS = 0.f;
/// About two blocks each way, a little more at highway speed
void drawMini()
{
    if (!mapReady || (@seatedIn() == null && ((shopMine() && flat(pos, gLift) < 7.f) || @homeIn != null))) return;
    DS = game.getDisplaySize(); U = DS.y / 1080.f; float side = 250.f * U; vector2 a(26 * U, DS.y - 26 * U - side); miniAt(a, a + vector2(side * 1.18f, side), false);
}
/// dash: on the navigation unit in the cab, without the frame and the words
void miniAt(vector2 a_, vector2 b_, bool dash)
{
    vA = a_; vB = b_; vM = (vA + vB) * 0.5f; vC = v2(pos);
    BeamClass@ in_ = seatedIn(); float v = @in_ == null ? 0.f : abs(in_.getSpeed()); float want = (@in_ == null ? 0.72f : clamp(0.62f - (v - 15.f) * 0.016f, 0.36f, 0.62f)) * U; if (miniS <= 0.f) miniS = want; if (!dash) miniS += (want - miniS) * clamp(frameTime * 1.2f, 0.f, 1.f); vS = miniS * (dash ? 0.62f : 1.f);
    ImGui::SetNextWindowPos(vA - vector2(6, 6)); ImGui::SetNextWindowSize(vB - vA + vector2(12, 12)); bool open = true;
    ImGui::Begin(dash ? "rigit_nav" : "rigit_mini", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vA, vB, false);
    if (dash) dl.AddRectFilled(vA, vB, rgb(0x14191d));
    if (plP.length() == 0) listPlaces();
    visT -= frameTime; if (visT <= 0.f) { visT = 0.4f; plNear.resize(0); for (uint i = 0; i < plP.length(); i++) if (abs(plP[i].x - vC.x) < 900.f && abs(plP[i].y - vC.y) < 900.f) plNear.insertLast(i); pickVisible(visMini, 260.f); streetFrame2(visMini); }
    float h = heading(), a = -h - 1.5707963f; int v0 = dl.VtxCount(); vTurn = 0.f; drawView(visMini, true); dl.Turn(v0, vM, a); vTurn = a;      // what lies ahead of you is up; badges and numbers stay upright
    if (!dash) for (uint j = 0; j < plNear.length(); j++) { uint i = plNear[j]; vector2 c = toMap(plP[i]); if (inView(c, 14) && placeShown(i)) { if (plI[i] >= 24) icon(plI[i] - 24, 3, c, 26); else if (plI[i] >= 16) icon(plI[i] - 16, 2, c, 26); else if (plI[i] >= 10) icon(plI[i] - 8, 1, c, 26); else icon(plI[i], 0, c, 26); } }
    clearTaken(); if (!dash) numberSigns(150.f, 30.f);
    BeamClass@ t = actorById(truckId); if (@t != null && @in_ == null) edgePin(v2(t.getVehiclePosition()), 7, 0, 28);
    Goal@ his = driversGoal(); if (@his != null) edgePin(his.at, his.isWay ? 1 : 0, 1, 34); else { if (markLabel != "") edgePin(v2(markAt), 0, 1, 34); if (hasWay) edgePin(way, 1, 1, 34); }
    if (coopOn) for (int i = 0; i < game.coopFriends(); i++) if (!besideMe(i)) friendDot(game.coopFriendAt(i));
    mapCops(); arrow(vM, -1.5707963f, dash ? 9.f : 13.f, color(1, 1, 1, 1)); if (dash) { vector2 g; if (gpsTarget(g) && routeP.length() > 1) { string d = kmText(routeKm * 1000.f); vector2 z = ImGui::TextSize(F_BOLD, 17 * U, d) + vector2(10, 4) * U; dl.AddRectFilled(vector2(vA.x, vB.y - z.y), vector2(vA.x + z.x, vB.y), rgb(0x14191d, 0.9f)); dl.AddTextSized(F_BOLD, 17 * U, vector2(vA.x + 5 * U, vB.y - z.y + 2 * U), rgb(0x7db4ff), d); } dl.PopClipRect(); ImGui::End(); vTurn = 0.f; return; }
    vector2 nd = turned(vector2(0, -1)), hb = (vB - vA) * 0.5f - vector2(15, 15) * U; float out_ = min(abs(nd.x) < 0.001f ? 1e6f : hb.x / abs(nd.x), abs(nd.y) < 0.001f ? 1e6f : hb.y / abs(nd.y)); vector2 np = vM + nd * out_; dl.AddCircleFilled(np, 11.f * U, rgb(0x14191d, 0.85f)); txtMid(F_HEAD, 16, np, rgb(0xf4c95c), "N");
    dl.PopClipRect(); dl.PushClipRect(vector2(0, 0), DS, false); dl.AddRect(vA, vB, rgb(0x14191d, 0.95f), 5 * U, 15, 5 * U);
    vector2 to; if (gpsTarget(to) && routeP.length() > 1) { string s = kmText(routeKm * 1000.f); vector2 b = ImGui::TextSize(F_BOLD, 20 * U, s) + vector2(18, 8) * U; vector2 a(vA.x + 3 * U, vB.y - b.y - 2 * U); dl.AddRectFilled(a, a + b, rgb(0x14191d, 0.92f), 4 * U); dl.AddTextSized(F_BOLD, 20 * U, a + vector2(9, 4) * U, rgb(0x7db4ff), s); }
    if (streetNow != "") { string s = streetNow; vector2 b = ImGui::TextSize(F_BOLD, 19 * U, s) + vector2(16, 7) * U; vector2 a(vB.x - b.x - 3 * U, vB.y - b.y - 3 * U); dl.AddRectFilled(a, a + b, rgb(0x14191d, 0.88f), 4 * U); dl.AddTextSized(F_BOLD, 19 * U, a + vector2(8, 3) * U, rgb(0xf4f2ea), s); }
    if (placeNow != "") { string s = placeNow; vector2 b = ImGui::TextSize(F_BOLD, 19 * U, s) + vector2(16, 7) * U; vector2 a = vA + vector2(3, 3) * U; dl.AddRectFilled(a, a + b, rgb(0x14191d, 0.88f), 4 * U); dl.AddTextSized(F_BOLD, 19 * U, a + vector2(8, 3) * U, rgb(0xf4c95c), s); }
    dl.PopClipRect(); ImGui::End();
    vTurn = 0.f;
}
/// The time, on the corner of the small map, or alone where there is none
void drawClock()
{
    DS = game.getDisplaySize(); U = DS.y / 1080.f; BeamClass@ in_ = seatedIn(); bool map = mapReady && !(@in_ == null && ((shopMine() && flat(pos, gLift) < 7.f) || @homeIn != null)); string s = weekday() + " " + clockText(); float limit = @in_ != null ? game.speedLimit(pos) : 0.f; bool fast = limit > 0.f && abs(in_.getSpeed()) * 2.23694f > limit + 8.f; string l = limit > 0.f ? f0(limit) : "", p = placeT > 0.f ? lastPlace : "";
    vector2 b = ImGui::TextSize(F_BOLD, 24 * U, s) + vector2(20, 10) * U, a(26.f * U, map ? DS.y - 276.f * U - b.y - 6.f * U : DS.y - 26.f * U - b.y), q = ImGui::TextSize(F_HEAD, 26 * U, p); float w = b.x + 60.f * U;
    ImGui::SetNextWindowPos(a - vector2(4, 44 * U)); ImGui::SetNextWindowSize(vector2(max(w, q.x) + 30 * U, b.y + 52 * U)); bool open = true; ImGui::Begin("rigit_clock", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    dl.AddRectFilled(a, a + b, rgb(0x14191d, 0.92f), 4 * U); dl.AddTextSized(F_BOLD, 24 * U, a + vector2(10, 5) * U, rgb(0xffffff), s);
    if (l != "") { vector2 c = a + vector2(b.x + 6 * U, 0), z(46 * U, b.y); dl.AddRectFilled(c, c + z, fast ? rgb(0xd8402c) : rgb(0xf4f2ea), 4 * U); dl.AddRect(c + vector2(2, 2) * U, c + z - vector2(2, 2) * U, fast ? rgb(0xffffff) : rgb(0x14191d), 3 * U, 15, 1.5f * U); txtMid(F_HEAD, 24, c + z * 0.5f, fast ? rgb(0xffffff) : rgb(0x14191d), l); }      // the speed limit here
    if (p != "") halo(F_HEAD, 26, a + vector2(q.x * 0.5f + 2 * U, -20 * U), fade(rgb(0xffd152), clamp(placeT, 0.f, 1.f)), fade(rgb(0x14191d), 0.9f * clamp(placeT, 0.f, 1.f)), p, 2.f); ImGui::End();
}
/// The strip at the top: which way you look, and where the job, the waypoint and your truck are
const array<string> WIND = {"N", "NE", "E", "SE", "S", "SW", "W", "NW"};
float bearingTo(vector2 d) { float b = atan2(d.x, -d.y) * 57.29578f; return b < 0.f ? b + 360.f : b; }
float turnTo(float b, float from) { float d = b - from; while (d > 180.f) d -= 360.f; while (d < -180.f) d += 360.f; return d; }
void compassPin(vector2 at, float look, float w, vector2 c, color col)
{
    vector2 d = at - v2(pos); if (d.length() < 12.f) return; float x = clamp(turnTo(bearingTo(d), look) / 62.f, -1.f, 1.f) * w; vector2 p = c + vector2(x, 23.f * U);
    dl.AddTriangleFilled(p + vector2(0, -9) * U, p + vector2(8, 5) * U, p + vector2(-8, 5) * U, col);
}
void drawCompass()
{
    if (napAt != 0) return; DS = game.getDisplaySize(); U = DS.y / 1080.f; vector3 f = game.getCameraDirection(); float look = bearingTo(vector2(f.x, f.z)), w = 290.f * U; vector2 c(DS.x * 0.5f, 34.f * U);
    ImGui::SetNextWindowPos(c - vector2(w + 20.f * U, 30.f * U)); ImGui::SetNextWindowSize(vector2(w * 2.f + 40.f * U, 78.f * U)); bool open = true; ImGui::Begin("rigit_compass", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    dl.AddRectFilled(c - vector2(w + 10.f * U, 18.f * U), c + vector2(w + 10.f * U, 16.f * U), rgb(0x14191d, 0.55f), 5 * U);
    for (int i = 0; i < 24; i++)
    {
        float d = turnTo(i * 15.f, look); if (abs(d) > 62.f) continue; float x = d / 62.f * w, fade = clamp((62.f - abs(d)) / 14.f, 0.f, 1.f); vector2 p = c + vector2(x, 0);
        if (i % 3 == 0) txtMid(F_HEAD, i % 6 == 0 ? 25 : 18, p, i == 0 ? rgb(0xf4c95c, fade) : rgb(0xffffff, fade), WIND[i / 3]); else dl.AddLine(p + vector2(0, -5) * U, p + vector2(0, 5) * U, rgb(0xffffff, 0.45f * fade), 2.f * U);
    }
    BeamClass@ t = actorById(truckId); if (@t != null && @seatedIn() == null) compassPin(v2(t.getVehiclePosition()), look, w, c, color(1, 1, 1, 0.9f));
    Goal@ his = driversGoal(); if (@his != null) compassPin(his.at, look, w, c, his.isWay ? rgb(0x5aa0ff) : C_GOLD); else { if (markLabel != "") compassPin(v2(markAt), look, w, c, C_GOLD); if (hasWay) compassPin(way, look, w, c, rgb(0x5aa0ff)); }
    if (coopOn) for (int i = 0; i < game.coopFriends(); i++) compassPin(v2(game.coopFriendAt(i)), look, w, c, C_FRIEND);
    dl.AddTriangleFilled(c + vector2(0, -14) * U, c + vector2(-6, -23) * U, c + vector2(6, -23) * U, color(1, 1, 1, 0.95f));
    ImGui::End();
}
/// Your friend in a co-op game: a blue dot
void friendDot(vector3 at) { vector2 c = toMap(v2(at)); float m = 9.f * U; c.x = clamp(c.x, vA.x + m, vB.x - m); c.y = clamp(c.y, vA.y + m, vB.y - m); dl.AddCircleFilled(c, 8.f * U, color(1, 1, 1, 1), 20); dl.AddCircleFilled(c, 6.f * U, C_FRIEND, 20); }
const color C_FRIEND(0.20f, 0.62f, 1.f, 1);
void edgePin(vector2 w, int cx, int cy, float s) { vector2 c = toMap(w); float m = s * 0.5f * U; c.x = clamp(c.x, vA.x + m, vB.x - m); c.y = clamp(c.y, vA.y + (cy == 1 ? s * U * 0.9f : m), vB.y - m); if (cy == 1) pin(cx, c, s); else icon(cx, cy, c, s); }
