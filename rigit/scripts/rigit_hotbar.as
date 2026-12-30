// Rig It: the crosshair and the row of pockets along the bottom. 1 to 8 take something in hand and put it away again. Included by rigit_game.as.

const int BAR_N = 8; const float POCKET_KG = 4.f;
array<string> bar_(BAR_N);                 // "" or wrench, light, brush, spray|colour|used, <part>|condition
array<bool> barWas(BAR_N); int sprayAt = -1, sprayNo = 0;
void resetBar() { bar_.resize(0); bar_.resize(BAR_N); bar_[0] = "wrench"; bar_[1] = "light"; sprayAt = -1; }
string barHead(string s) { int i = s.findFirst("|"); return i < 0 ? s : s.substr(0, i); }
string barPart(string s, int n) { array<string>@ f = s.split("|"); return n < int(f.length()) ? f[n] : ""; }
int barFind(string head) { for (int i = 0; i < BAR_N; i++) if (barHead(bar_[i]) == head) return i; return -1; }
int barFree() { for (int i = 2; i < BAR_N; i++) if (bar_[i] == "") return i; return -1; }
bool pocketable(string k) { int i = kindOf(k); return i >= 0 && KD_KG[i] <= POCKET_KG; }

bool bagWas = false;
void updateBar()
{
    bool bag = inputs.isKeyDown(KC_I); if (bag && !bagWas && menuId == "" && screen == SCR_NONE && @me == null && darkT < 0.f && napAt == 0) openPack(); bagWas = bag;
    for (int i = 0; i < BAR_N; i++) { bool d = inputs.isKeyDown(keyCodes(KC_1 + i)); bool edge = d && !barWas[i]; barWas[i] = d; if (edge && menuId == "" && screen == SCR_NONE) useBar(i); }
    if (sprayAt >= 0 && tool != T_SPRAY) { if (barHead(bar_[sprayAt]) == "spray") bar_[sprayAt] = sprayed >= 1.f ? "" : "spray|" + sprayNo + "|" + num(sprayed); sprayAt = -1; }
}
void useBar(int i)
{
    string h = barHead(bar_[i]);
    if (carryId >= 0)
    {
        string k = carriedKind(); ItemClass@ c = carried();
        if (h != "") { say(k == "" ? "Your hands are full" : "Put the " + itemTitle(k) + " down first"); return; }
        if (!pocketable(k)) { say("The " + itemTitle(k) + " doesn't fit in a pocket" + (packable(k) && packFree() > 0 ? ". Press I to put it in your backpack" : "")); return; }
        Item@ it = info(c); bar_[i] = k + "|" + num(it.cond); destroyCarried(); play("pick", pos); say(upper1(itemTitle(k)) + " in pocket " + (i + 1), 1.5f); saveSoon(); return;
    }
    if (h == "") return; if (h == "food") { eatFood(bar_[i]); bar_[i] = oneLess(bar_[i]); saveSoon(); return; }
    if (h == "wrench") { if (tool == T_WRENCH) tool = T_NONE; else { tool = T_WRENCH; play("step_metal_2", pos, 0.25f); } }
    else if (h == "light") toggleTorch();
    else if (gearKind(h)) useGear(i, h);
    else if (h == "gauge") { tool = tool == T_GAUGE ? T_NONE : T_GAUGE; play("pick", pos, 0.4f); }
    else if (h == "patch") say("For a tire with a hole: take it off its rim, then hold E at it", 4.f);
    else if (h == "brush") { tool = tool == T_BRUSH ? T_NONE : T_BRUSH; if (tool == T_BRUSH) say("Hold E beside the truck to scrub it"); }
    else if (h == "spray")
    {
        if (tool == T_SPRAY && sprayAt == i) { tool = T_NONE; return; }
        tool = T_NONE; updateBar(); int n = parseInt(barPart(bar_[i], 1)); if (n < 0) n = 0;
        sprayNo = n; sprayDye = n >= DYE; sprayColor = canColor(n); sprayName = canName(n); sprayFrom.resize(0); sprayed = parseFloat(barPart(bar_[i], 2)); tool = T_SPRAY; sprayAt = i; play("can_shake", pos, 0.8f);
    }
    else
    {
        tool = T_NONE; ItemClass@ a = spawnItem(h, pos + fwd * 0.72f + vector3(0, 1.12f, 0), 0, parseFloat(barPart(bar_[i], 1))); if (@a == null) return;
        carryId = a.getId(); bar_[i] = ""; play("pick", pos); saveSoon();
    }
}
/// A new spray can goes in the first free pocket and into your hand
void pocketSpray(int n) { int i = barFree(); if (i < 0) i = BAR_N - 1; bar_[i] = "spray|" + n + "|0"; useBar(i); say(n >= DYE ? "Open a door and hold E beside it" : "Hold E beside the truck and walk round it"); saveSoon(); }

// ---------------------------------------------------------------- drawing

void toolPic(string h, vector2 c, float s)
{
    if (gearPic(h, c, s)) return;
    color m = rgb(0xc9d1d6), d = rgb(0x59636a), w = rgb(0xf4f1e8);
    if (h == "wrench")
    {
        vector2 a = c + vector2(-0.30f, 0.30f) * s, b = c + vector2(0.20f, -0.20f) * s; dl.AddLine(a, b, m, s * 0.15f);
        dl.AddCircle(a, s * 0.10f, m, 14, s * 0.075f); dl.AddCircle(c + vector2(0.25f, -0.25f) * s, s * 0.15f, m, 16, s * 0.10f); dl.AddLine(c + vector2(0.25f, -0.25f) * s, c + vector2(0.44f, -0.44f) * s, rgb(0x14181b), s * 0.13f);
    }
    else if (h == "light")
    {
        dl.AddLine(c + vector2(-0.34f, 0.20f) * s, c + vector2(0.08f, -0.05f) * s, d, s * 0.17f); dl.AddLine(c + vector2(0.06f, -0.04f) * s, c + vector2(0.20f, -0.12f) * s, m, s * 0.28f);
        if (torchOn) for (int k = -1; k <= 1; k++) dl.AddLine(c + vector2(0.29f, -0.17f + 0.13f * k) * s, c + vector2(0.44f, -0.26f + 0.20f * k) * s, rgb(0xffe08a), 2.2f * U);
    }
    else if (h == "gauge")
    {
        dl.AddLine(c + vector2(-0.38f, 0.38f) * s, c + vector2(-0.06f, 0.06f) * s, m, s * 0.10f); dl.AddCircleFilled(c + vector2(0.12f, -0.12f) * s, s * 0.27f, rgb(0xb03428), 20); dl.AddCircleFilled(c + vector2(0.12f, -0.12f) * s, s * 0.20f, w, 20); dl.AddLine(c + vector2(0.12f, -0.12f) * s, c + vector2(0.20f, -0.26f) * s, rgb(0x14181b), s * 0.045f);
    }
    else if (h == "patch")
    {
        dl.AddCircleFilled(c, s * 0.34f, rgb(0xc8502a), 22); dl.AddCircleFilled(c, s * 0.25f, rgb(0x22262a), 22); dl.AddCircle(c, s * 0.13f, d, 16, s * 0.03f);
    }
    else if (h == "brush")
    {
        dl.AddLine(c + vector2(-0.34f, -0.10f) * s, c + vector2(0.34f, -0.10f) * s, rgb(0xb98548), s * 0.17f); for (int k = -4; k <= 4; k++) dl.AddLine(c + vector2(0.072f * k, 0.0f) * s, c + vector2(0.078f * k, 0.25f) * s, w, s * 0.045f);
    }
}
void drawBar()
{
    if (@me != null || screen != SCR_NONE || menuId != "") return; initComputer();
    DS = game.getDisplaySize(); U = DS.y / 1080.f; float s = 62.f * U, gap = 7.f * U, all = BAR_N * s + (BAR_N - 1) * gap; vector2 a((DS.x - all) * 0.5f, DS.y - s - 20.f * U), mid = DS * 0.5f;
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_hud", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    // crosshair: a dot, brackets when there is something to do, a ring that fills while E is held
    bool can = offId != ""; color c = can ? color(1, 0.82f, 0.32f, 0.95f) : color(1, 1, 1, 0.75f), k(0, 0, 0, 0.45f);
    dl.AddCircleFilled(mid, 3.6f * U, k, 12); dl.AddCircleFilled(mid, 2.4f * U, c, 12);
    float r = can ? 11.f * U : 8.f * U, l = 6.f * U; array<vector2> D = {vector2(1, 0), vector2(-1, 0), vector2(0, 1), vector2(0, -1)};
    for (uint i = 0; i < 4; i++) { dl.AddLine(mid + D[i] * r, mid + D[i] * (r + l), k, 4.f * U); dl.AddLine(mid + D[i] * r, mid + D[i] * (r + l), c, 2.f * U); }
    if (offHold > 0.f && holdTime > 0.f)
    {
        array<vector2> P; int n = 2 + int(30.f * clamp(holdTime / offHold, 0, 1)); for (int i = 0; i <= n; i++) { float g = -1.5708f + 6.2832f * i / 32.f; P.insertLast(mid + vector2(cos(g), sin(g)) * 26.f * U); }
        dl.AddCircle(mid, 26.f * U, k, 32, 5.f * U); dl.AddPolyline(P, c, false, 4.f * U);
    }
    // pockets
    for (int i = 0; i < BAR_N; i++)
    {
        vector2 p = a + vector2(i * (s + gap), 0); string h = barHead(bar_[i]); bool on = (h == "wrench" && tool == T_WRENCH) || (h == "light" && torchOn) || (h == "brush" && tool == T_BRUSH) || (h == "gauge" && tool == T_GAUGE) || (tool == T_SPRAY && sprayAt == i) || (h == "bat" && tool == T_BAT) || (h == "wire" && tool == T_WIRE) || (h == "cuffs" && tool == T_CUFFS) || (h == "key" && tool == T_KEY) || (tool == T_GUN && gunAt == i);
        dl.AddRectFilled(p, p + vector2(s, s), rgb(0x11161a, h == "" ? 0.45f : 0.72f), 7 * U); dl.AddRect(p, p + vector2(s, s), on ? color(1, 0.82f, 0.32f, 1) : color(1, 1, 1, h == "" ? 0.12f : 0.25f), 7 * U, 15, on ? 3 * U : 1.5f * U);
        if (i == game.padPocket()) { dl.AddRect(p - vector2(5, 5) * U, p + vector2(s + 5 * U, s + 5 * U), color(1, 1, 1, 0.9f), 9 * U, 15, 2.5f * U); txtMid(F_BOLD, 17.f, p + vector2(s * 0.5f, -26 * U), color(1, 1, 1, 0.9f), "RB"); }      // the one the controller points at
        vector2 m = p + vector2(s, s) * 0.5f;
        if (h == "food") thingPic(bar_[i], p, s);
        else if (h == "spray") sprayCan(m, 44.f, canColor(parseInt(barPart(bar_[i], 1))));
        else if (kindOf(h) >= 0) artPic(h, p - vector2(s, s) * 0.08f, vector2(s, s) * 1.16f);
        else if (h != "") toolPic(h, m, s * 0.86f);
        dl.AddTextSized(F_BOLD, 17 * U, p + vector2(6, 3) * U, color(1, 1, 1, h == "" ? 0.35f : 0.8f), "" + (i + 1));
        if (kindOf(h) >= 0) { float q = clamp(parseFloat(barPart(bar_[i], 1)), 0, 1); dl.AddRectFilled(p + vector2(6 * U, s - 8 * U), p + vector2(6 * U + (s - 12 * U) * q, s - 5 * U), q < 0.25f ? C_RED : q < 0.5f ? C_GOLD : C_GREEN); }
        string rounds = gearCount(bar_[i]); if (rounds != "") { float w = ImGui::TextSize(F_BOLD, 15 * U, rounds).x; dl.AddTextSized(F_BOLD, 15 * U, p + vector2(s - w - 5 * U, s - 19 * U), C_WHITE, rounds); }
        if (h == "patch") dl.AddTextSized(F_BOLD, 17 * U, p + vector2(s - 16 * U, s - 21 * U), C_WHITE, barPart(bar_[i], 1));
        if (h == "spray") { float q = 1.f - parseFloat(barPart(bar_[i], 2)); if (sprayAt == i) q = 1.f - sprayed; dl.AddRectFilled(p + vector2(6 * U, s - 8 * U), p + vector2(6 * U + (s - 12 * U) * clamp(q, 0, 1), s - 5 * U), C_WHITE); }
    }
    dl.PopClipRect(); ImGui::End();
}
