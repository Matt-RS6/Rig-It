// Rig It: the navigation unit opened up: where to? Type a street, a number on it, a town or a place, or pick from a list. The rest of it: rigit_nav.as. Included by rigit_list_home.as.
class NavPlace { string name, more, key; vector2 at; int ic = -1; int street = -1; bool town = false; int kind = -1; }      // key: every word it is found by, in small letters with a blank before each
array<NavPlace@> navAll, navGot; array<NavPlace@> navRecent; int navNum = -1; Street@ navStreet = null; NavPlace@ navTo = null; float navRoll = 0.f, navRollTo = 0.f; bool navLift = false; string navTitle = ""; bool navFull = false; vector2 navWas(-1, -1);
const array<string> NK_NAME = {"Your places", "Gas", "Food and stores", "Motels", "Body and graphics", "Furniture", "Car dealers", "Junk yards", "Jobs", "Events and camps", "Apartments", "Towns"}; const array<int> NK_KIND = {0, 2, 3, 4, 7, 9, 12, 10, 1, 8, 5, -2}, NK_ICON = {6, 4, 14, 19, 11, 21, 24, 22, 5, 18, 20, -1};
const array<string> NK_WORDS = {" home yours garage", " job work depot", " gas fuel station", " store shop food clothes groceries", " motel hotel bed sleep", " apartments rent home", " home house garage sale buy", " graphics decals paint body shop vinyl", " event camp fun", " furniture store", " junk yard salvage parts used", " shop garage sale buy", " car dealer dealership vehicles cars"};

/// Small letters, no signs, a blank before every word, and long words the way the map writes them
string navKey(string s)
{
    string o = " "; for (uint i = 0; i < s.length(); i++) { uint8 c = s[i]; if (c >= 65 && c <= 90) c += 32; bool ok = (c >= 97 && c <= 122) || (c >= 48 && c <= 57); if (c == 39) continue; if (!ok) { if (o[o.length()-1] != 32) o += " "; } else { string ch = " "; ch[0] = c; o += ch; } } return o;
}
string navWay(string s) { string o = " "; array<string>@ w = navWords(s); for (uint i = 0; i < w.length(); i++) o += w[i] + " "; return o; }
array<string>@ navWords(string s)
{
    const array<string> LONG = {"street", "avenue", "road", "lane", "drive", "boulevard", "parkway", "circle", "court", "interstate", "route", "hwy", "rte", "sr", "cr", "mount"}, SHORT = {"st", "ave", "rd", "ln", "dr", "blvd", "pkwy", "cir", "ct", "i", "route", "highway", "route", "state", "county", "mount"};
    array<string>@ w = navKey(s).split(" "); array<string> o; for (uint i = 0; i < w.length(); i++) { if (w[i] == "") continue; int k = LONG.find(w[i]); o.insertLast(k >= 0 ? SHORT[k] : w[i]); } return o;
}
string navTitleCase(string s) { string o = s; bool start = true; for (uint i = 0; i < o.length(); i++) { uint8 c = o[i]; if (!start && c >= 65 && c <= 90) o[i] = c + 32; start = c == 32; } return o; }
string placeBadge(string t, string &out more) { int c = t.findFirst(", "); more = c > 0 ? t.substr(c + 2) : ""; return c > 0 ? t.substr(0, c) : t; }
void navIndex()
{
    navLines(); listPlaces(); navAll.resize(0);
    for (uint i = 0; i < plP.length(); i++) if (plI[i] != 19 && plI[i] != 20 && plT[i].findFirst("Gas station shop") != 0) navAdd(plP[i], plI[i], plT[i]); for (uint i = 0; i < MOTEL_AT.length(); i++) navAdd(v2(MOTEL_AT[i]), 19, "Motel in " + whereIs(MOTEL_AT[i]) + ", $35 a night"); for (uint i = 0; i < LEASE_AT.length(); i++) navAdd(v2(LEASE_AT[i]), 20, navTitleCase(LEASE_NAME[i]) + ", apartments for rent");
    for (uint i = 0; i < TOWN.length(); i++) { NavPlace p; p.name = TOWN[i]; p.more = i == 0 ? "City" : "Town"; p.at = onRoad(vector2(TOWN_U[i], TOWN_V[i]) * WORLD); p.key = navWay(TOWN[i]) + " town city"; p.town = true; p.kind = -2; navAll.insertLast(@p); }
    for (uint i = 0; i < HOOD.length(); i++) { NavPlace p; p.name = HOOD[i]; p.more = "Part of Ashburn"; p.at = onRoad(vector2(HOOD_U[i], HOOD_V[i]) * WORLD); p.key = navWay(HOOD[i]) + " ashburn"; p.town = true; p.kind = -2; navAll.insertLast(@p); }
    for (uint i = 0; i < streets.length(); i++) { Street@ s = streets[i]; NavPlace p; p.name = s.name; p.more = s.where_; p.at = s.mid; p.street = i; p.key = navWay(s.name + " " + s.where_) + (hoodAt(vector3(s.mid.x, 0, s.mid.y)) >= 0 ? " ashburn" : ""); navAll.insertLast(@p); }
}
vector2 onRoad(vector2 p) { int l = lineAt(p, vector2(0, 0), 250.f, -1, true); if (l < 0) { Snap@ s = nearestRoad(p); return s.e < 0 ? p : s.p; } Street@ s = streets[stOf[l]]; return streetPoint(s, stAt[l] + (stBack[l] ? nlLen[l] - nlT : nlT), 0.f); }
void navAdd(vector2 at, int ic, string t) { NavPlace p; p.at = at; p.ic = ic; p.kind = kindOnMap(ic); string more; p.name = placeBadge(t, more); if (ic == 4) p.name = "Gas station"; if (p.name.findFirst("the country") == 0) p.name = upper1(p.name.substr(12)) + " store"; string w = addressOf(at); p.more = w != "" ? w : more; p.key = navWay(t + " " + w) + NK_WORDS[p.kind] + (hoodAt(vector3(at.x, 0, at.y)) >= 0 ? " ashburn" : ""); navAll.insertLast(@p); }

/// Everything that has all the words in it, the nearest first, what begins with the first word before the rest
void navFind(string q)
{
    navGot.resize(0); array<string>@ w = navWords(q); navNum = -1; if (w.length() == 0) return; vector2 me_ = v2(pos);
    if (w.length() > 1 && w[0].length() > 0 && w[0][0] >= 48 && w[0][0] <= 57 && isNumber(w[0])) navNum = int(parseInt(w[0]));
    array<float> R; for (uint i = 0; i < navAll.length(); i++)
    {
        NavPlace@ p = navAll[i]; bool plain = true, house = navNum >= 0 && p.street >= 0; for (uint k = 0; k < w.length() && plain; k++) if (p.key.findFirst(" " + w[k]) < 0) plain = false; if (house && !plain) for (uint k = 1; k < w.length() && house; k++) if (p.key.findFirst(" " + w[k]) < 0) house = false; if (!plain && !house) continue;
        string first = " " + w[house && !plain ? 1 : 0]; int at = p.key.findFirst(first); float r = p.at.distance(me_) + (at <= 1 ? 0.f : 9000.f) + (p.street >= 0 ? (house && !plain ? -30000.f : 2500.f) : p.town ? -20000.f : 0.f); if (house && !plain && navNum > streets[p.street].top() + 1) r += 60000.f;
        for (uint k = house && !plain ? 1 : 0; k < w.length(); k++) if (p.key.findFirst(" " + w[k] + " ") >= 0) r -= 6000.f;         // the whole word, not only how it begins
        uint j = R.length(); while (j > 0 && R[j-1] > r) j--; if (j >= 40) continue; R.insertAt(j, r); navGot.insertAt(j, @p); if (R.length() > 40) { R.removeLast(); navGot.removeLast(); }
    }
}
bool isNumber(string s) { for (uint i = 0; i < s.length(); i++) if (s[i] < 48 || s[i] > 57) return false; return s.length() > 0 && s.length() < 7; }
void navKind(int k) { navGot.resize(0); navNum = -1; array<float> R; vector2 me_ = v2(pos); for (uint i = 0; i < navAll.length(); i++) if (navAll[i].kind == NK_KIND[k]) { float d = navAll[i].at.distance(me_); uint j = R.length(); while (j > 0 && R[j-1] > d) j--; R.insertAt(j, d); navGot.insertAt(j, @navAll[i]); } }
string navPack() { string s = ""; for (uint i = 0; i < navRecent.length(); i++) s += (i > 0 ? ";" : "") + int(navRecent[i].at.x) + "|" + int(navRecent[i].at.y) + "|" + navRecent[i].name + "|" + navRecent[i].more; return s; }
void navUnpack(string s) { navRecent.resize(0); array<string>@ a = s.split(";"); for (uint i = 0; i < a.length() && i < 8; i++) { array<string>@ f = a[i].split("|"); if (f.length() < 4) continue; NavPlace p; p.at = vector2(parseInt(f[0]), parseInt(f[1])); p.name = f[2]; p.more = f[3]; navRecent.insertLast(@p); } }
void navKeep(NavPlace@ p) { for (int i = int(navRecent.length()) - 1; i >= 0; i--) if (navRecent[i].at.distance(p.at) < 12.f) navRecent.removeAt(i); NavPlace q; q.at = p.at; q.name = p.name; q.more = p.more; navRecent.insertAt(0, @q); while (navRecent.length() > 8) navRecent.removeLast(); saveSoon(); }
/// What to call the place the way leads to
void navCall(string &out name, string &out more)
{
    vector2 to; name = ""; more = ""; if (!gpsTarget(to)) return; if (@navTo != null && navTo.at.distance(to) < 12.f) { name = navTo.name; more = navTo.more; return; } for (uint i = 0; i < navRecent.length(); i++) if (navRecent[i].at.distance(to) < 12.f) { name = navRecent[i].name; more = navRecent[i].more; return; }
    Goal@ his = driversGoal(); more = addressOf(to); if (@his == null && !hasWay) { name = markLabel; return; } for (uint i = 0; i < plP.length(); i++) if (plP[i].distance(to) < 18.f) { string rest; name = placeBadge(plT[i], rest); return; } name = more == "" ? "Point on the map" : more; more = "";
}
void navBegin() { navIndex(); theNav.page = ""; theNav.query = ""; navRoll = navRollTo = 0.f; navLift = false; @navStreet = null; navWas = hasWay ? way : vector2(-1, -1); }
void navPick(NavPlace@ p)
{
    play("click"); NavPlace q; q = p; if (p.street >= 0)
    {
        Street@ s = streets[p.street]; if (navNum < 0) { @navStreet = s; @navTo = p; theNav.page = "number"; theNav.query = ""; keyFresh(); return; }
        int n = clampI(navNum, 100, s.top()); q.at = numberPoint(s, n); q.name = n + " " + s.name; string w = placeName(vector3(q.at.x, 0, q.at.y)); q.more = w == "" ? "near " + townNear(q.at) : w; q.street = -1;
    }
    @navTo = q; setWay(q.at); theNav.page = "way"; keyFresh();
}
bool navCard(vector2 a, vector2 z, color bg) { bool o = over(a, z); fillBox(a, z, o ? mix(bg, color(1, 1, 1, 1), 0.10f) : bg, 9); return hit(a, z); }
void badge(int ic, vector2 c, float s) { if (ic < 0) { dl.AddCircleFilled(c, s * 0.40f * U, rgb(0xf5bd3a), 24); dl.AddCircleFilled(c, s * 0.18f * U, rgb(0x1b2025), 18); } else if (ic >= 24) icon(ic - 24, 3, c, s); else if (ic >= 16) icon(ic - 16, 2, c, s); else if (ic >= 10) icon(ic - 8, 1, c, s); else icon(ic, 0, c, s); }
string fit(int font, float z, string s, float room) { if (wide(font, z, s) <= room) return s; while (s.length() > 4 && wide(font, z, s + "..") > room) s = s.substr(0, s.length() - 1); return s + ".."; }
/// One line of a list: badge, name, where, how far
bool navRow(vector2 a, float w, float h, NavPlace@ p, string name)
{
    bool z = navCard(a, vector2(w, h - 8 * U), rgb(0x26323b)); vector2 m = a + vector2(38 * U, (h - 8 * U) * 0.5f); if (p.street >= 0) { fillBox(m - vector2(19, 12) * U, vector2(38, 24) * U, rgb(0x10683e), 4); edgeBox(m - vector2(19, 12) * U, vector2(38, 24) * U, color(1, 1, 1, 0.9f), 4, 1.5f); txtMid(F_BOLD, 15, m, color(1, 1, 1, 1), "St"); } else badge(p.ic, m, 42.f);
    float room = w - 210 * U; txt(F_BOLD, 25, a + vector2(76, 7) * U, color(1, 1, 1, 1), fit(F_BOLD, 25, name, room)); txt(F_TEXT, 20, a + vector2(76, 37) * U, rgb(0xa9b8c2), fit(F_TEXT, 20, p.more, room)); txtRight(F_BOLD, 23, a + vector2(w - 18 * U, 19 * U), rgb(0x8fe0a8), farText(p.at.distance(v2(pos)))); return z;
}
bool navButton(vector2 a, vector2 z, string s, int col = 0x2f3f4a, float ts = 25.f, bool on = true) { return button(a, z, s, rgb(col), color(1, 1, 1, 1), on, 9, ts); }

void navScreen_(float dt)
{
    keysHere(); if (!beginScreen(dt, false)) { endScreen(); return; } standStill(); fillBox(vector2(0, 0), DS, color(0, 0, 0, 0.45f)); Navigation@ N = theNav; color white(1, 1, 1, 1), dim = rgb(0xa9b8c2);
    // the thing itself, close up
    vector2 Z = vector2(1180, 760) * U, A = (DS - Z) * 0.5f, B = A + Z; fillBox(A - vector2(34, 34) * U, Z + vector2(68, 92) * U, rgb(0x0b0c0e), 34); edgeBox(A - vector2(34, 34) * U, Z + vector2(68, 92) * U, rgb(0x34383d), 34, 2.5f); txtMid(F_BOLD, 19, vector2(DS.x * 0.5f, B.y + 30 * U), rgb(0x8d959c), "C A L D E R   N A V"); dl.AddCircleFilled(vector2(B.x + 4 * U, B.y + 30 * U), 5 * U, rgb(0x46d36a), 14);
    dl.PushClipRect(A, B, true); fillBox(A, Z, rgb(0x172027));
    bool back = false; string typed = navTyped(back); bool esc = screenTime > 0.25f && ImGui::IsKeyPressed(KC_ESCAPE, false), enter = !keyOn && screenTime > 0.25f && ImGui::IsKeyPressed(KC_RETURN, false), shut = false, was = false;
    if (N.page == "" || N.page == "find" || N.page == "list" || N.page == "turns") { if (typed != "") { if (N.page != "find") { N.query = ""; N.page = "find"; } N.query += typed; if (N.query.length() > 34) N.query = N.query.substr(0, 34); navFind(N.query); navRollTo = navRoll = 0.f; } else if (back && N.page == "find" && N.query != "") { N.query = N.query.substr(0, N.query.length() - 1); navFind(N.query); navRollTo = navRoll = 0.f; if (N.query == "") N.page = ""; } else if (back) was = true; }
    float wh = ImGui::GetMouseWheel(); if (wh != 0.f) navRollTo -= wh * 150.f; navRollTo += keyPan / U; navRoll += (navRollTo - navRoll) * clamp(dt * 14.f, 0.f, 1.f);

    if (N.page == "" || N.page == "find")
    {
        vector2 f = A + vector2(24, 22) * U, fz(Z.x - 122 * U, 66 * U); fillBox(f, fz, rgb(0xf2f4f0), 10); dl.AddCircle(f + vector2(34, 30) * U, 12 * U, rgb(0x5a6670), 20, 4 * U); dl.AddLine(f + vector2(43, 39) * U, f + vector2(52, 48) * U, rgb(0x5a6670), 5 * U);
        if (N.query == "") txt(F_TEXT, 28, f + vector2(68, 16) * U, rgb(0x6d7880), "Where to? Type an address, a town or a place"); else { txt(F_BOLD, 31, f + vector2(68, 14) * U, rgb(0x14191d), N.query); if (int(now * 2.f) % 2 == 0) fillBox(f + vector2(72 * U + wide(F_BOLD, 31, N.query), 15 * U), vector2(3, 36) * U, rgb(0x2a5fc0)); }
        if (navButton(vector2(B.x - 82 * U, f.y), vector2(58, 66) * U, "X", 0x7d2c22, 28)) shut = true;
    }
    if (N.page == "")
    {
        vector2 p = A + vector2(24, 106) * U; string nm, more; navCall(nm, more); vector2 to; bool on = gpsTarget(to);
        if (on)
        {
            vector2 z(Z.x - 48 * U, 104 * U); fillBox(p, z, rgb(0x12613a), 10); int i = tsDone ? nextTurn(tsLong - routeKm * 1000.f) : -1; turnArrow(i < 0 ? TN_ON : turns[i].what, p + vector2(56, 52) * U, 34 * U, white); txt(F_BOLD, 28, p + vector2(108, 14) * U, white, fit(F_BOLD, 28, nm, z.x - 640 * U));
            txt(F_TEXT, 23, p + vector2(108, 56) * U, rgb(0xc8f0d8), routeP.length() > 1 ? f1(routeKm / 1.609344f) + " mi,  " + f0(max(1.f, routeMinutes())) + " min,  there at " + clockAt(max(1.f, routeMinutes())) : "No road to there");
            float x = p.x + z.x - 16 * U; x -= 130 * U; if (hasWay && navButton(vector2(x, p.y + 22 * U), vector2(130, 60) * U, "Stop", 0x7d2c22)) { clearWay(); N.had = false; @navTo = null; keyFresh(); } if (hasWay) x -= 142 * U; if (navButton(vector2(x, p.y + 22 * U), vector2(130, 60) * U, "Turns", 0x0d4a2c)) { N.page = "turns"; navRoll = navRollTo = 0.f; keyFresh(); } x -= 142 * U; if (navButton(vector2(x, p.y + 22 * U), vector2(130, 60) * U, "Map", 0x0d4a2c)) { N.page = "way"; keyFresh(); }
            p.y += 122 * U;
        }
        float left = 560 * U, tw = (left - 12 * U) * 0.5f, th = on ? 76 * U : 92 * U; txt(F_BOLD, 22, p, dim, "Look for"); txt(F_BOLD, 22, p + vector2(left + 28 * U, 0), dim, "Lately"); p.y += 32 * U;
        for (uint k = 0; k < NK_NAME.length(); k++) { vector2 c = p + vector2((k % 2) * (tw + 12 * U), (k / 2) * th); if (navCard(c, vector2(tw, th - 10 * U), rgb(0x26323b))) { navKind(k); navTitle = NK_NAME[k]; N.page = "list"; navRoll = navRollTo = 0.f; keyFresh(); } badge(NK_ICON[k], c + vector2(38 * U, (th - 10 * U) * 0.5f), 40.f); txt(F_BOLD, 23, c + vector2(70 * U, (th - 10 * U) * 0.5f - 14 * U), white, NK_NAME[k]); }
        float rw = Z.x - 48 * U - left - 28 * U; vector2 r = p + vector2(left + 28 * U, 0); if (navRecent.length() == 0) txt(F_TEXT, 22, r + vector2(0, 8 * U), dim, "The last places you picked show up here", rw); uint most = on ? 5 : 6; for (uint i = 0; i < navRecent.length() && i < most; i++) if (navRow(r + vector2(0, i * 78 * U), rw, 78 * U, navRecent[i], navRecent[i].name)) { navNum = -1; navPick(navRecent[i]); break; }
        if (navButton(vector2(B.x - 224 * U, B.y - 62 * U), vector2(200, 46) * U, nvOn ? "Voice: on" : "Voice: off", nvOn ? 0x1f5a3c : 0x3a3f45, 21)) { nvOn = !nvOn; if (nvOn) navSay("go"); else nvLine.resize(0); saveSoon(); }
        if (esc || was) shut = true;
    }
    else if (N.page == "find" || N.page == "list")
    {
        bool find = N.page == "find"; float top = A.y + 106 * U, bottom = find ? B.y - 262 * U : B.y - 20 * U, row = 80 * U; if (!find) { if (navButton(A + vector2(24, 22) * U, vector2(130, 60) * U, "Back")) was = true; txt(F_HEAD, 38, A + vector2(180, 24) * U, white, navTitle); if (navButton(vector2(B.x - 82 * U, A.y + 22 * U), vector2(58, 60) * U, "X", 0x7d2c22, 28)) shut = true; }
        float full = navGot.length() * 80.f, room = (bottom - top) / U; navRollTo = clamp(navRollTo + keyScroll(navRoll * U, top, bottom) / U, 0.f, max(0.f, full - room)); dl.PushClipRect(vector2(A.x, top), vector2(B.x, bottom), true);
        for (uint i = 0; i < navGot.length(); i++) { vector2 p(A.x + 24 * U, top + (i * 80.f - navRoll) * U); if (p.y < top - row * 0.6f || p.y > bottom - row * 0.4f) continue; NavPlace@ g = navGot[i]; if (navRow(p, Z.x - 48 * U, row, g, g.street >= 0 && navNum >= 0 ? clampI(navNum, 100, streets[g.street].top()) + " " + g.name : g.name)) { navPick(g); break; } }
        dl.PopClipRect(); if (navGot.length() == 0) txtMid(F_BOLD, 28, vector2(DS.x * 0.5f, (top + bottom) * 0.5f), dim, find ? "Nothing by that name in Calder County" : "None of these around"); if (enter && find && navGot.length() > 0) navPick(navGot[0]);
        if (find && N.page == "find") navBoardKeys(vector2(A.x, B.y - 252 * U), Z.x, true); if (esc || was) { play("click"); N.page = ""; N.query = ""; navRoll = navRollTo = 0.f; keyFresh(); }
    }
    else if (N.page == "number" && @navStreet != null)
    {
        for (uint i = 0; i < typed.length(); i++) if (typed[i] >= 48 && typed[i] <= 57 && N.query.length() < 6) N.query += typed.substr(i, 1); if (back) { if (N.query == "") esc = true; else N.query = N.query.substr(0, N.query.length() - 1); }
        if (navButton(A + vector2(24, 22) * U, vector2(130, 60) * U, "Back")) esc = true; if (navButton(vector2(B.x - 82 * U, A.y + 22 * U), vector2(58, 60) * U, "X", 0x7d2c22, 28)) shut = true; txt(F_HEAD, 38, A + vector2(180, 24) * U, white, fit(F_HEAD, 38, navStreet.name + ", " + navStreet.where_, Z.x - 300 * U)); txt(F_TEXT, 26, A + vector2(180, 100) * U, dim, "What number? They run from 100 to " + navStreet.top());
        vector2 f = A + vector2(180, 146) * U; fillBox(f, vector2(300, 76) * U, rgb(0xf2f4f0), 10); if (N.query == "") txt(F_TEXT, 30, f + vector2(22, 19) * U, rgb(0x8b959c), "Number"); else txt(F_HEAD, 44, f + vector2(22, 12) * U, rgb(0x14191d), N.query);
        bool go = navButton(f + vector2(320, 0) * U, vector2(190, 76) * U, "Go there", 0x1f7a48, 27, N.query != "") || (enter && N.query != ""), mid = navButton(f + vector2(526, 0) * U, vector2(330, 76) * U, "Middle of the street", 0x2f3f4a, 25) || (enter && N.query == "");
        if (go || mid) { navNum = mid ? 100 + int(navStreet.len * 0.5f / NUM_M) : int(parseInt(N.query)); NavPlace@ p = navTo; int num = navNum; if (go && (num < 100 || num > navStreet.top())) { bad("There's no " + num + " on " + navStreet.name); tell("There's no " + num + " on " + navStreet.name, true); N.query = ""; } else { navPick(p); if (mid) { navTo.name = navStreet.name; } } }
        if (N.page == "number") navBoardKeys(vector2(A.x, B.y - 252 * U), Z.x, false); if (esc) { play("click"); N.page = navGot.length() > 0 ? "find" : ""; N.query = ""; navGot.resize(0); N.page = ""; keyFresh(); }
    }
    else if (N.page == "way")
    {
        // the whole way on the map, and what it takes
        float side = 400 * U; vector2 ma = A, mb = B - vector2(side, 0); vector2 to, lo = v2(pos), hi = lo; bool on = gpsTarget(to); if (on) { lo = vector2(min(lo.x, to.x), min(lo.y, to.y)); hi = vector2(max(hi.x, to.x), max(hi.y, to.y)); } for (uint i = max(0, routeAt); i < routeP.length(); i++) { vector2 p = routeP[i]; if (p.x < lo.x) lo.x = p.x; if (p.y < lo.y) lo.y = p.y; if (p.x > hi.x) hi.x = p.x; if (p.y > hi.y) hi.y = p.y; }
        vector2 z = hi - lo; float sc = min((mb.x - ma.x - 130 * U) / max(z.x, 180.f), (mb.y - ma.y - 150 * U) / max(z.y, 180.f)); navMap(ma, mb, (lo + hi) * 0.5f, sc, false);
        vector2 p(mb.x + 26 * U, A.y + 26 * U); float w = side - 52 * U; string nm, more; navCall(nm, more); p.y += txt(F_HEAD, 36, p, white, nm, w) + 6 * U; p.y += txt(F_TEXT, 23, p, dim, more, w) + 24 * U; bool ready = routeP.length() > 1;
        if (ready) { float m = max(1.f, routeMinutes()); txt(F_HEAD, 50, p, rgb(0x8fe0a8), f0(m) + " min"); p.y += 62 * U; txt(F_BOLD, 28, p, white, f1(routeKm / 1.609344f) + " miles"); p.y += 40 * U; txt(F_TEXT, 24, p, dim, "You get there at " + clockAt(m)); p.y += 40 * U; if (tsDone && turns.length() > 2) { txt(F_TEXT, 24, p, dim, turns.length() - 2 + (turns.length() == 3 ? " turn" : " turns")); if (turns.length() > 1) p.y += 34 * U; } } else txt(F_TEXT, 24, p, dim, routeWait > 0.f || screenTime < 1.f ? "Looking for the way.." : "There's no road to there", w);
        float y = B.y - 26 * U - 78 * U; bool news = @navTo != null && hasWay && navTo.at.distance(way) < 12.f; if (navButton(vector2(p.x, y), vector2(w, 78 * U), news ? "Go" : "Drive on", 0x1f7a48, 32) || enter) { if (news) navKeep(navTo); shut = true; } y -= 70 * U; if (navButton(vector2(p.x, y), vector2((w - 12 * U) * 0.5f, 58 * U), "Turns", 0x2f3f4a, 24, tsDone && ready)) { N.page = "turns"; navRoll = navRollTo = 0.f; keyFresh(); } if (navButton(vector2(p.x + (w + 12 * U) * 0.5f, y), vector2((w - 12 * U) * 0.5f, 58 * U), "Back")) esc = true;
        if (esc || back) { play("click"); if (news && navRecentHas(navTo) == false) { if (navWas.x > 0.f) setWay(navWas); else clearWay(); @navTo = null; } N.page = N.query != "" ? "find" : ""; if (N.page == "find") navFind(N.query); navRoll = navRollTo = 0.f; keyFresh(); }
    }
    else if (N.page == "turns")
    {
        if (navButton(A + vector2(24, 22) * U, vector2(130, 60) * U, "Back")) was = true; string nm, more; navCall(nm, more); txt(F_HEAD, 38, A + vector2(180, 24) * U, white, fit(F_HEAD, 38, "To " + nm, Z.x - 320 * U)); if (navButton(vector2(B.x - 82 * U, A.y + 22 * U), vector2(58, 60) * U, "X", 0x7d2c22, 28)) shut = true;
        float top = A.y + 104 * U, bottom = B.y - 16 * U, done = tsLong - routeKm * 1000.f; int first = nextTurn(done, true); if (first < 0) first = 0; if (done < 40.f) first = 0; navRollTo = clamp(navRollTo + (keyOn ? keyPan / U : 0.f), 0.f, max(0.f, (int(turns.length()) - first) * 72.f - (bottom - top) / U)); dl.PushClipRect(vector2(A.x, top), vector2(B.x, bottom), true);
        for (int i = first; i < int(turns.length()); i++) { vector2 p(A.x + 24 * U, top + ((i - first) * 72.f - navRoll) * U); if (p.y < top - 72 * U || p.y > bottom) continue; Turn@ t = turns[i]; fillBox(p, vector2(Z.x - 48 * U, 64 * U), rgb(i == first ? 0x12613a : 0x26323b), 8); turnArrow(t.what == TN_GO ? TN_ON : t.what, p + vector2(38, 32) * U, 21 * U, white); txt(F_BOLD, 25, p + vector2(80, 17) * U, white, fit(F_BOLD, 25, turnText(t), Z.x - 320 * U)); txtRight(F_BOLD, 23, p + vector2(Z.x - 66 * U, 19 * U), rgb(0x8fe0a8), t.what == TN_GO ? "" : farText(t.s - max(done, i > first ? turns[i-1].s : done))); }
        dl.PopClipRect(); if (esc || was) { play("click"); N.page = ""; navRoll = navRollTo = 0.f; keyFresh(); }
    }
    dl.PopClipRect(); if (shut || @me == null || !navIn(me)) { play("click"); closeScreen(); } else if (abs(me.getSpeed()) > 2.5f) { closeScreen(); bad("Eyes on the road"); } endScreen();
}
bool navRecentHas(NavPlace@ p) { for (uint i = 0; i < navRecent.length(); i++) if (navRecent[i].at.distance(p.at) < 12.f) return true; return false; }
/// Letters and digits that went down since the last picture. The E that opened the unit has to come up first
const array<int> NT_KEY = {KC_A, KC_B, KC_C, KC_D, KC_E, KC_F, KC_G, KC_H, KC_I, KC_J, KC_K, KC_L, KC_M, KC_N, KC_O, KC_P, KC_Q, KC_R, KC_S, KC_T, KC_U, KC_V, KC_W, KC_X, KC_Y, KC_Z, KC_0, KC_1, KC_2, KC_3, KC_4, KC_5, KC_6, KC_7, KC_8, KC_9, KC_SPACE, KC_MINUS}; const string NT_CHAR = "abcdefghijklmnopqrstuvwxyz0123456789 -"; string navPressed = ""; bool navRub = false;
string navTyped(bool &out back)
{
    string s = navPressed; navPressed = ""; back = navRub; navRub = false; if (!navLift) { if (!ImGui::IsKeyDown(KC_E) && screenTime > 0.12f) navLift = true; return s; }
    for (uint i = 0; i < NT_KEY.length(); i++) if (ImGui::IsKeyPressed(NT_KEY[i], true)) s += NT_CHAR.substr(i, 1); if (ImGui::IsKeyPressed(KC_BACKSPACE, true)) back = true; return s;
}
/// The keys on the glass, for whoever has no keyboard at hand
void navBoardKeys(vector2 a, float w, bool letters)
{
    fillBox(a, vector2(w, 252 * U), rgb(0x0f161b)); const array<string> ROW = {"1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"}; float k = 92 * U, h = 56 * U;
    for (uint r = 0; r < (letters ? 4 : 1); r++) { float x = a.x + (w - ROW[r].length() * k) * 0.5f - (r == 3 ? 90 * U : 0.f), y = a.y + 12 * U + r * (h + 4 * U); for (uint i = 0; i < ROW[r].length(); i++) { string c = ROW[r].substr(i, 1); if (button(vector2(x + i * k + 3 * U, y), vector2(k - 6 * U, h), upper(c), rgb(0x2b3841), color(1, 1, 1, 1), true, 7, 25)) navPressed += c; }
        if (r == 3) { if (button(vector2(x + 7 * k + 3 * U, y), vector2(k * 2 - 6 * U, h), "Space", rgb(0x2b3841), color(1, 1, 1, 1), true, 7, 22)) navPressed += " "; } if (r == (letters ? 3 : 0)) { vector2 q = letters ? vector2(x + 9 * k + 3 * U, y) : vector2(a.x + (w - 200 * U) * 0.5f, y + h + 14 * U); if (button(q, vector2(letters ? k - 6 * U : 200 * U, h), letters ? "Del" : "Delete", rgb(0x54301f), color(1, 1, 1, 1), true, 7, 22)) navRub = true; } }
}
