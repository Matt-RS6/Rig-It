// Rig It: what goes on under the hood. Oil, coolant, heat and wear, topping up and draining, and the gauges on the screen.
// The engine does the physics (source/main/gameplay/Powertrain.cpp); this keeps score between sessions. Included by rigit_game.as.

const float JUG = 4.73f;                                 // liters in a full one: five quarts
const float P_LOW = 30.f;                                // kPa: the oil light

// ---------------------------------------------------------------- the truck's fluids

/// Hand the engine what the truck remembers. Called whenever a vehicle appears or changes.
void pourIn(Rig@ r, BeamClass@ t)
{
    EngineClass@ e = t.getEngine(); if (@e == null || !e.hasPowertrain()) return;
    if (!r.has(S_ENGINE)) { r.cap = 0.f; return; }
    float cap = e.getOilCapacity();
    if (r.oil < 0.f) { r.oil = cap; r.oilLife = 1.f; r.water = e.getCoolantCapacity(); } r.cap = cap; if (r.oil > cap * 1.3f) r.oil = cap;      // engines go in dry, only a truck we never saw before is full
    if (r.has(S_TRANS)) { if (r.fluid < 0.f) r.fluid = e.getTransFluidCapacity(); e.addTransFluid(r.fluid - e.getTransFluid()); }
    if (!r.has(S_RADIATOR) && r.water > e.getCoolantCapacity() * 0.35f) { r.water = e.getCoolantCapacity() * 0.35f; if (r.wet) say("The coolant ran out with the radiator"); }
    r.wet = r.has(S_RADIATOR);
    e.addOil(r.oil - e.getOil()); if (e.getCoolant() < r.water) { float a = e.getCoolantTemp(), b = e.getOilTemp(), c = e.getTransmissionTemp(); e.addCoolant(r.water - e.getCoolant()); e.setTemperatures(a, b, c); } else e.addCoolant(r.water - e.getCoolant());
    if (r.tWater > 0.f) { e.setTemperatures(r.tWater, r.tOil, r.tTrans); r.tWater = -1.f; }
    healthOf(r, e);
}
void healthOf(Rig@ r, EngineClass@ e)
{
    e.setHealth(r.cond[S_ENGINE] * (r.has(S_HEAD) ? 0.75f + 0.25f * r.cond[S_HEAD] : 1.f), r.cond[S_TRANS], r.clutch, r.has(S_RADIATOR) ? (0.60f + 0.40f * r.cond[S_RADIATOR]) * (beltOn(r) ? 1.f : 0.12f) : 0.f);      // no belt, no water pump
}
bool seized(Rig@ r) { return r.has(S_ENGINE) && r.cond[S_ENGINE] < 0.045f; }

float warnAt = -99.f, stallAt = -99.f; int grinds = 0;
/// Once a frame for every truck with its engine warm or running
void engineFrame(Rig@ r, BeamClass@ t, float dt)
{
    EngineClass@ e = t.getEngine(); if (@e == null || !e.hasPowertrain() || !r.has(S_ENGINE)) return;
    r.oil = e.getOil(); r.water = e.getCoolant(); if (r.has(S_TRANS)) r.fluid = e.getTransFluid();
    float w = e.takeWearEngine(), g = e.takeWearTransmission(), c = e.takeWearClutch();
    if (w > 0.f) { r.cond[S_ENGINE] = clamp(r.cond[S_ENGINE] - w, 0.03f, 1.f); if (r.has(S_HEAD)) r.cond[S_HEAD] = clamp(r.cond[S_HEAD] - w * 0.7f, 0.05f, 1.f); }
    if (g > 0.f && r.has(S_TRANS)) r.cond[S_TRANS] = clamp(r.cond[S_TRANS] - g, 0.05f, 1.f);
    if (c > 0.f) r.clutch = clamp(r.clutch - c, 0.02f, 1.f);
    if (e.isRunning() && r.has(S_RADIATOR) && r.cond[S_RADIATOR] < 0.20f && e.getCoolantTemp() > 85.f) e.addCoolant(-dt * 0.004f * (0.20f - r.cond[S_RADIATOR]) / 0.20f);      // an old radiator weeps
    healthOf(r, e); beltFrame(r, t, e, dt);
    int ev = e.takeDriveEvents(); if ((ev & 1) != 0 && r.has(S_STARTER)) r.cond[S_STARTER] = clamp(r.cond[S_STARTER] - 0.0005f, 0.05f, 1.f);
    if (@me == null || me.getInstanceId() != t.getInstanceId()) return;
    if ((ev & 32) != 0) { bad("The engine has seized. It needs replacing"); t.setStartBlocked(true); }
    if ((ev & 16) != 0 && now - warnAt > 14.f) { warnAt = now; bad("Boiling over! Pull over and let it cool"); }
    if ((ev & 2) != 0 && now - stallAt > 4.f) { stallAt = now; say(e.isManual() ? "Stalled. Clutch in with Shift, then hold F" : "Stalled. Hold F to start"); }
    if ((ev & 8) != 0 && grinds < 6) { grinds++; say("Hold Shift for the clutch while you change gear"); }
}
/// Miles age the oil, old oil ages the engine
void agedBy(Rig@ r, EngineClass@ e, float km)
{
    if (!e.isRunning()) return;
    float hot = clamp((e.getOilTemp() - 115.f) / 40.f, 0.f, 2.f); r.oilLife = clamp(r.oilLife - km * 0.0035f * (1.f + hot), 0.f, 1.f);
    float bad_ = 1.f - r.oilLife; r.cond[S_ENGINE] = clamp(r.cond[S_ENGINE] - km * (0.00015f + 0.0022f * bad_ * bad_ * bad_), 0.03f, 1.f);
    smallAge(r, km); if (r.has(S_HEAD)) r.cond[S_HEAD] = clamp(r.cond[S_HEAD] - km * (0.0002f + 0.0016f * bad_ * bad_ * bad_), 0.05f, 1.f);
    if (r.has(S_MANIFOLD)) r.cond[S_MANIFOLD] = clamp(r.cond[S_MANIFOLD] - km * (isTurbo(r.kind[S_MANIFOLD]) ? 0.0004f + 0.003f * bad_ * bad_ : 0.0002f), 0.05f, 1.f);      // a turbo lives on clean oil
    if (r.has(S_RADIATOR)) r.cond[S_RADIATOR] = clamp(r.cond[S_RADIATOR] - km * 0.0002f, 0.05f, 1.f);
    if (r.has(S_TRANS)) r.cond[S_TRANS] = clamp(r.cond[S_TRANS] - km * 0.0003f, 0.05f, 1.f);
}
string oilLook(float life) { return life > 0.75f ? "clean" : life > 0.45f ? "getting dark" : life > 0.2f ? "dark" : "black, change it"; }

// ---------------------------------------------------------------- on foot, at the truck

float dipTime = 0.f; Rig@ dipRig = null; float dipOil = 0.f, dipWater = 0.f, dipTrans = 0.f, dipHeat = 0.f; bool dipAuto = false; // dipAuto: the transmission's own stick, read with the engine running
/// Jugs, dipstick, clutch kit (the drain plugs are markers, see rigit_wrench.as)
void serviceEngine(BeamClass@ t, float dt)
{
    if (dipTime > 0.f) dipTime -= dt;
    if (@t == null || !hasFrame(t)) return; Rig@ r = rigOf(t); EngineClass@ e = t.getEngine(); string k = carriedKind(); int f = F_ITEM.find(k); if (@e == null || (!r.has(S_ENGINE) && f < 0)) return;
    vector3 l = toTruck(t, pos); ItemClass@ c = carried(); bool runs = r.has(S_ENGINE) && e.isRunning();
    bool bay = l.x > -1.75f && l.x < 0.75f && abs(l.z) < 1.75f;
    if (f >= 0)
    {
        if (!bay) return; Item@ it = info(c); f += 1000; bool oil = f == F_OIL; string what = lower(F_TITLE[f - 1000]); float left = it.cond * JUG, have = fluidIn(r, f), cap = fluidCap(r, f);
        if (!r.has(f == F_TRANS ? S_TRANS : S_ENGINE)) { sideHint = f == F_TRANS ? "There's no transmission to put it in" : "There's no engine to put it in"; return; }
        if (runs && (f != F_TRANS || e.isManual())) { sideHint = "Turn the engine off first"; return; } // an automatic is topped up with the engine running, down the tube of its dipstick
        if (!raised(t) && askPanel(t, "hood")) { sideHint = "The " + (oil ? "oil" : what) + " goes in under the hood"; return; }
        if (f == F_WATER && !r.has(S_RADIATOR)) { sideHint = "It would run straight out: there's no radiator"; return; }
        if (f == F_WATER && e.getCoolantTemp() > 101.f) { sideHint = "Too hot to open, " + temp(e.getCoolantTemp()) + ". Let it cool"; return; }
        if (have >= cap - 0.04f) { sideHint = "The " + what + " is full"; return; }
        offId = "pour"; offHold = 0; offText = "Hold to pour in the " + (oil ? "oil" : what) + "   jug " + qt(left) + ", " + (f == F_TRANS ? "transmission " : "engine ") + qtNum(have) + " of " + qt(cap); sideHint = "Step away to put the jug down";
        if (!eDown) return;
        float put = left < 0.9f * dt ? left : 0.9f * dt; if (put > cap - have) put = cap - have;
        if (oil) r.oilLife = (r.oilLife * have + put) / (have + put); setFluid(r, f, have + put); if (oil) blockStart(r, t);
        playLoop("glug", pos + fwd * 0.6f, 0.7f); it.cond = clamp((left - put) / JUG, 0, 1);
        if (it.cond <= 0.004f) { int id = c.getId(); carryId = -1; dropItem(id); say("Jug empty"); eSpent = true; }
        return;
    }
    if (!e.hasPowertrain()) return;
    if (k == "clutch_kit")
    {
        if (l.x < -0.6f || l.x > 2.2f || abs(l.z) > 1.7f) return;
        if (!e.isManual()) { sideHint = "Clutch kits are for the manual transmission"; return; }
        if (e.isRunning()) { sideHint = "Turn the engine off first"; return; }
        if (!raised(t)) { sideHint = "Clutch kit: raise the truck first"; return; }
        if (hitTruck(t, isKumo(r) ? vector3(-0.22f, 0.18f, -0.10f) : vector3(0.35f, 0.30f, -0.32f), isKumo(r) ? vector3(0.27f, 0.64f, 0.42f) : vector3(1.45f, 0.85f, 0.32f)) < 0.f) { sideHint = "Clutch kit: look at the transmission"; return; }
        offer("clutchkit", "Fit the clutch kit (clutch at " + pct(r.clutch) + ")", 0.05f, 4.f); return;
    }
    if (k != "") return;
    if (tool == T_NONE && !raised(t) && panelClear(t, "hood") && l.x > -1.75f && l.x < 0.45f && abs(l.z) < 1.55f && hitTruck(t, vector3(-0.72f, 0.55f, -0.60f), vector3(0.50f, 1.10f, 0.60f)) >= 0.f)
    {
        bool own = r.has(S_TRANS) && !e.isManual();
        if (!e.isRunning()) { offer("dip", e.isManual() ? "Check the oil and fluids" : "Check the oil and coolant", 0.75f); if (own) sideHint = "Transmission fluid: check it with the engine running"; }
        else if (!own) sideHint = "Turn the engine off to check the oil";
        else if (int(e.getAutoShift()) != -1) sideHint = "Transmission fluid: put it in park first";
        else { offer("dip_trans", "Check the transmission fluid", 0.75f); sideHint = "Turn the engine off to check the oil"; }
    }
}
bool engineAction(string id, BeamClass@ t)
{
    if (@t == null) return false; Rig@ r = rigOf(t); EngineClass@ e = t.getEngine(); if (@e == null) return false;
    if (id == "dip_trans") { dipTime = 9.f; @dipRig = r; dipAuto = true; dipTrans = fluidIn(r, F_TRANS) / fluidCap(r, F_TRANS); dipHeat = e.getTransmissionTemp(); play("click", pos, 0.5f); return true; }
    if (id == "dip") { dipTime = 8.f; dipAuto = false; @dipRig = r; dipOil = e.getOil() / e.getOilCapacity(); dipWater = e.getCoolant() / e.getCoolantCapacity(); dipTrans = r.has(S_TRANS) && e.isManual() ? fluidIn(r, F_TRANS) / fluidCap(r, F_TRANS) : -1.f; play("click", pos, 0.5f); return true; }
    if (id == "clutchkit") { ItemClass@ c = carried(); if (@c != null) { int k = c.getId(); carryId = -1; dropItem(k); } r.clutch = 1.f; healthOf(r, e); play("part_on", pos, 0.9f); good("New clutch fitted"); saveSoon(); return true; }
    return false;
}
/// The dipstick and the expansion tank, next to the prompt
void drawDip()
{
    if (dipTime <= 0.f || @me != null || screen != SCR_NONE || menuId != "" || @dipRig == null) return;
    DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 a(DS.x * 0.5f + 210.f * U, DS.y * 0.5f - 150.f * U), z = vector2(400, dipAuto ? 372 : dipTrans < 0.f ? 330 : 446) * U; float in_ = clamp((8.f - dipTime) * 5.f, 0.f, 1.f) * clamp(dipTime * 3.f, 0.f, 1.f);
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_dip", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    dl.AddRectFilled(a, a + z, rgb(0x11161a, 0.86f * in_), 10 * U);
    if (dipAuto) { drawTransStick(a, in_); dl.PopClipRect(); ImGui::End(); return; }
    // dipstick: a strip of steel with a hatched band between MIN and MAX, wet up to the level
    vector2 s = a + vector2(60, 24) * U; float h = 280.f * U; dl.AddRectFilled(s, s + vector2(16 * U, h), rgb(0xb9bec4, in_), 3 * U);
    float y1 = s.y + h * 0.45f, y0 = s.y + h * 0.88f, lv = s.y + h * (0.97f - 0.52f * clamp(dipOil, 0, 1.15f)); color oil = mix(rgb(0x1c1510, in_), rgb(0xd9a02c, in_), clamp(dipRig.oilLife * 1.1f, 0, 1));
    if (dipOil > 0.03f) dl.AddRectFilled(vector2(s.x, lv), vector2(s.x + 16 * U, s.y + h), oil, 2 * U);
    for (float y = y1; y <= y0 + 1; y += (y0 - y1) / 6.f) dl.AddLine(vector2(s.x, y), vector2(s.x + 16 * U, y), rgb(0x30363c, in_), 1.5f * U);
    txt(F_BOLD, 17, vector2(s.x - 44 * U, y1 - 9 * U), rgb(0xffffff, 0.7f * in_), "MAX"); txt(F_BOLD, 17, vector2(s.x - 44 * U, y0 - 9 * U), rgb(0xffffff, 0.7f * in_), "MIN");
    vector2 p = a + vector2(112, 26) * U; color wh = rgb(0xffffff, in_), dim = rgb(0xb8bdc7, in_), rd = rgb(0xff735a, in_), gn = rgb(0x8cf08c, in_); float cap = dipRig.cap;
    txt(F_HEAD, 30, p, wh, "Oil"); txt(F_BOLD, 25, p + vector2(0, 38) * U, dipOil < 0.45f ? rd : dipOil < 0.75f ? rgb(0xffd152, in_) : gn, qtNum(dipOil * cap) + " of " + qt(cap)); txt(F_TEXT, 22, p + vector2(0, 69) * U, dipRig.oilLife < 0.2f ? rd : dim, oilLook(dipRig.oilLife), 260.f * U);
    p.y += 128 * U; txt(F_HEAD, 30, p, wh, "Coolant"); txt(F_BOLD, 25, p + vector2(0, 38) * U, dipWater < 0.5f ? rd : dipWater < 0.8f ? rgb(0xffd152, in_) : gn, pct(dipWater)); dl.AddRectFilled(p + vector2(0, 72) * U, p + vector2(250, 88) * U, rgb(0xffffff, 0.15f * in_), 4 * U); dl.AddRectFilled(p + vector2(0, 72) * U, p + vector2(250.f * clamp(dipWater, 0.02f, 1), 88) * U, rgb(0x49c26b, in_), 4 * U);
    if (dipTrans >= 0.f) { p.y += 116 * U; txt(F_HEAD, 30, p, wh, "Transmission"); txt(F_BOLD, 25, p + vector2(0, 38) * U, dipTrans < 0.5f ? rd : dipTrans < 0.8f ? rgb(0xffd152, in_) : gn, pct(dipTrans)); dl.AddRectFilled(p + vector2(0, 72) * U, p + vector2(250, 88) * U, rgb(0xffffff, 0.15f * in_), 4 * U); dl.AddRectFilled(p + vector2(0, 72) * U, p + vector2(250.f * clamp(dipTrans, 0.02f, 1), 88) * U, rgb(0xe0625a, in_), 4 * U); }
    txt(F_TEXT, 20, p + vector2(0, 104) * U, dim, dipOil < 0.75f || dipWater < 0.8f || (dipTrans >= 0.f && dipTrans < 0.8f) ? "Corner Supply sells jugs" : "All good", 260.f * U);
    dl.PopClipRect(); ImGui::End();
}
/// The stick of an automatic: fluid swells as it warms, so it has a range for cold and one for hot
void drawTransStick(vector2 a, float in_)
{
    color wh = rgb(0xffffff, in_), dim = rgb(0xb8bdc7, in_), rd = rgb(0xff735a, in_), gn = rgb(0x8cf08c, in_), yl = rgb(0xffd152, in_); float hot = clamp((dipHeat - 30.f) / 45.f, 0.f, 1.f), fill = dipTrans;
    vector2 s = a + vector2(74, 24) * U; float h = 322.f * U, at_ = clamp(0.60f - 0.26f * hot - (fill - 1.f) * 1.5f, 0.06f, 1.f), lv = s.y + h * at_;
    dl.AddRectFilled(s, s + vector2(18 * U, h), rgb(0xb9bec4, in_), 3 * U); if (at_ < 0.97f) dl.AddRectFilled(vector2(s.x, lv), vector2(s.x + 18 * U, s.y + h), rgb(0xb3262b, 0.88f * in_), 2 * U);
    array<float> lo = {0.28f, 0.54f}, hi = {0.40f, 0.66f}; array<string> name = {"HOT", "COLD"};
    for (uint i = 0; i < 2; i++)
    {
        bool now_ = (i == 0) == (hot > 0.5f); float y0 = s.y + h * lo[i], y1 = s.y + h * hi[i]; for (int k = 0; k <= 5; k++) { float y = y0 + (y1 - y0) * k / 5.f; dl.AddLine(vector2(s.x, y), vector2(s.x + 18 * U, y), rgb(0x23292e, in_), 1.6f * U); }
        dl.AddRect(vector2(s.x - 2 * U, y0), vector2(s.x + 20 * U, y1), now_ ? yl : rgb(0x23292e, in_), 2 * U, 0, (now_ ? 2.5f : 1.5f) * U); txt(F_BOLD, 17, vector2(s.x - 54 * U, (y0 + y1) * 0.5f - 9 * U), now_ ? yl : rgb(0xffffff, 0.6f * in_), name[i]);
    }
    float ya = s.y + h * 0.82f; dl.AddLine(vector2(s.x - 4 * U, ya), vector2(s.x + 22 * U, ya), rd, 2.5f * U); txt(F_BOLD, 17, vector2(s.x - 54 * U, ya - 9 * U), rd, "ADD");
    float cap = fluidCap(dipRig, F_TRANS), miss = (1.f - fill) * cap; vector2 p = a + vector2(128, 26) * U; txt(F_HEAD, 30, p, wh, "Transmission fluid");
    string v = fill < 0.03f ? "The stick is dry" : fill > 1.06f ? "Too full" : fill > 0.96f ? "Full" : fill > 0.86f ? "A bit low" : "Low"; txt(F_BOLD, 27, p + vector2(0, 44) * U, fill > 1.06f || fill < 0.86f ? rd : fill > 0.96f ? gn : yl, v);
    if (miss > 0.12f) txt(F_TEXT, 22, p + vector2(0, 82) * U, wh, "It takes " + qt(miss) + " more");
    txt(F_TEXT, 21, p + vector2(0, 122) * U, dim, "The fluid is at " + temp(dipHeat) + ", so read the " + (hot > 0.5f ? "HOT" : "COLD") + " range.", 250.f * U);
    txt(F_TEXT, 20, p + vector2(0, 200) * U, dim, miss > 0.12f ? "Corner Supply sells it. Pour it in under the hood, engine running." : "Nothing to do here", 250.f * U);
}
string temp(float c) { return imperial() ? f0(c * 1.8f + 32.f) + " F" : f0(c) + " C"; }

// ---------------------------------------------------------------- the cluster, bottom right while driving

vector2 dir(float deg) { float a = (deg - 90.f) * 0.0174533f; return vector2(cos(a), sin(a)); }
void arc(vector2 c, float r, float a0, float a1, color col, float w) { array<vector2> P; int n = 2 + int(abs(a1 - a0) / 6.f); for (int i = 0; i <= n; i++) P.insertLast(c + dir(a0 + (a1 - a0) * i / n) * r); dl.AddPolyline(P, col, false, w); }
void smallDial(vector2 c, float v, float lo, float hi, string name, string value, array<string> marks, bool alarm)
{
    float r = 41.f * U; dl.AddCircleFilled(c, r + 5.f * U, rgb(0x0d1114, 0.82f), 32); dl.AddCircle(c, r + 5.f * U, rgb(0xffffff, 0.14f), 32, 1.5f * U); arc(c, r - 1.f * U, -120, 120, rgb(0xffffff, 0.22f), 3.f * U); arc(c, r - 1.f * U, -120 + 240 * lo, -120 + 240 * hi, rgb(0x63c77a, 0.8f), 3.f * U);
    int n_ = marks.length() - 1; for (int i = 0; i <= n_; i++) { vector2 k = dir(-120 + 240.f * i / n_); dl.AddLine(c + k * (r - 7.f * U), c + k * (r - 1.f * U), rgb(0xffffff, 0.85f), 1.6f * U); if (marks[i] != "") txtMid(F_BOLD, 11, c + k * (r - 15.f * U), rgb(0xffffff, 0.80f), marks[i]); }
    bool lit = alarm && int(now * 3.f) % 2 == 0; color n = alarm ? rgb(0xff5a45) : rgb(0xffb03a); vector2 d = dir(-120 + 240 * clamp(v, 0, 1)); dl.AddLine(c - d * 5.f * U, c + d * (r - 8.f * U), n, 2.6f * U); dl.AddCircleFilled(c, 4.f * U, rgb(0xd8dce0), 12);
    txtMid(F_BOLD, 14, c + vector2(0, 20) * U, lit ? rgb(0xff5a45) : C_WHITE, value); txtMid(F_BOLD, 10, c + vector2(0, 33) * U, rgb(0xffffff, alarm ? 0.9f : 0.6f), name);
}
void drawCluster(BeamClass@ t)
{
    EngineClass@ e = t.getEngine(); if (@e == null || !e.hasPowertrain()) return;
    DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 c(DS.x - 150.f * U, DS.y - 150.f * U); float R = 122.f * U;
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_cluster", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    float red = e.getShiftUpRPM(), top = red < 4300.f ? 5000.f : 6000.f; int marks = int(top / 500.f), rpm = e.getRPM(), v = abs(t.getSpeed()); bool on = e.hasContact() || e.isRunning();
    dl.AddCircleFilled(c, R + 8.f * U, rgb(0x0d1114, 0.82f), 64); dl.AddCircle(c, R + 8.f * U, rgb(0xffffff, 0.16f), 64, 2.f * U);
    arc(c, R - 5.f * U, -120 + 240 * red / top, 120, rgb(0xe2412e, 0.95f), 7.f * U);
    for (int i = 0; i <= marks; i++) { vector2 d = dir(-120 + 240.f * i / marks); bool big = i % 2 == 0; dl.AddLine(c + d * (R - (big ? 17.f : 11.f) * U), c + d * (R - 2.f * U), rgb(0xffffff, big ? 0.9f : 0.45f), (big ? 2.6f : 1.6f) * U); if (big) txtMid(F_BOLD, 18, c + d * (R - 31.f * U), i * 500 >= red ? rgb(0xff7a66) : rgb(0xffffff, 0.85f), "" + i / 2); }
    vector2 nd = dir(-120 + 240 * clamp(rpm / top, 0, 1.02f)); dl.AddLine(c + nd * 46.f * U, c + nd * (R - 9.f * U), rgb(0xffb03a), 4.f * U);
    txtMid(F_HEAD, 50, c + vector2(0, -8) * U, C_WHITE, f0(imperial() ? v * 2.23694f : v * 3.6f)); txtMid(F_BOLD, 14, c + vector2(0, 22) * U, rgb(0xffffff, 0.55f), imperial() ? "mph" : "km/h");
    if (on && t.getParkingBrake()) txtMid(F_BOLD, 15, c + vector2(0, -44) * U, C_RED, "BRAKE");
    // the lever
    float gy = c.y + 60.f * U;
    if (e.isManual())
    {
        int g = e.getGear(); txtMid(F_HEAD, 34, vector2(c.x, gy), g == 0 ? C_DIM : C_GOLD, g < 0 ? "R" : g == 0 ? "N" : "" + g);
        float q = 1.f - e.getClutch(); dl.AddRectFilled(vector2(c.x - 38 * U, gy + 24 * U), vector2(c.x + 38 * U, gy + 29 * U), rgb(0xffffff, 0.15f), 2 * U); dl.AddRectFilled(vector2(c.x - 38 * U, gy + 24 * U), vector2(c.x - 38 * U + 76 * U * clamp(q, 0, 1), gy + 29 * U), e.getClutchTemp() > 230.f ? C_RED : C_GOLD, 2 * U);
        if (e.getClutchTemp() > 230.f) txtMid(F_BOLD, 13, vector2(c.x, gy + 41 * U), C_RED, "CLUTCH HOT");
    }
    else
    {
        array<string> L = {"P", "R", "N", "D", "2", "1"}; int s = int(e.getAutoShift()) + 1;
        for (int i = 0; i < 6; i++) { vector2 p(c.x + (i - 2.5f) * 21.f * U, gy); if (i == s) dl.AddRectFilled(p - vector2(10, 13) * U, p + vector2(10, 13) * U, rgb(0xffb03a, 0.95f), 4 * U); txtMid(F_BOLD, i == s ? 21 : 18, p, i == s ? rgb(0x14181b) : rgb(0xffffff, 0.45f), L[i]); }
        if (s == 3 && e.getGear() > 0) txtMid(F_BOLD, 15, vector2(c.x, gy + 24 * U), rgb(0xffffff, 0.55f), "gear " + e.getGear() + (e.getLockup() > 0.9f ? ", locked" : ""));
    }
    drawOdometer(c + vector2(0, 103) * U, rigOf(t).odo / 1.609344);
    // water, oil, fuel
    float w = e.getCoolantTemp() * 1.8f + 32.f, p = e.getOilPressure() * 0.145038f, f = e.getFuel() / e.getFuelCapacity(); float x = c.x - R - 64.f * U;
    smallDial(vector2(x, c.y - 96.f * U), on ? (w - 100.f) / 160.f : 0.f, 0.44f, 0.78f, "WATER F", on ? f0(w) : "-", {"100", "140", "180", "220", "260"}, on && w > 233.f);
    smallDial(vector2(x - 8.f * U, c.y), on ? p / 80.f : 0.f, 0.11f, 0.85f, "OIL PSI", on ? f0(p) : "-", {"0", "20", "40", "60", "80"}, e.isRunning() && e.getOilPressure() < P_LOW && rpm > 500.f);
    smallDial(vector2(x, c.y + 96.f * U), on ? f : 0.f, 0.15f, 1.f, "FUEL", on ? gal(e.getFuel()) : "-", {"E", "", "1/2", "", "F"}, on && f < 0.08f);
    dl.PopClipRect(); ImGui::End();
}
/// Six drums for the miles and a light one for the tenths, rolling over like the ones in the dash. m = middle
void drawOdometer(vector2 m, double v)
{
    float z = 15.f * U, h = 19.f * U, x = m.x - 3.5f * z, below = 0.f; array<float> d(7);
    double t10 = v * 10.0; below = float(t10 - floor(t10 / 10.0) * 10.0); d[6] = below; double unit = 1.0;
    for (int i = 5; i >= 0; i--) { double q = floor(v / unit); float own = float(q - floor(q / 10.0) * 10.0) + (below > 9.f ? below - 9.f : 0.f); d[i] = own; below = own; unit *= 10.0; }
    dl.AddRectFilled(vector2(x - 2 * U, m.y - h * 0.5f - 2 * U), vector2(x + 7 * z + 2 * U, m.y + h * 0.5f + 2 * U), rgb(0x05080a), 3 * U);
    dl.AddRectFilled(vector2(x + 6 * z, m.y - h * 0.5f), vector2(x + 7 * z, m.y + h * 0.5f), rgb(0xd9d5c6), 2 * U);
    dl.PushClipRect(vector2(x, m.y - h * 0.5f), vector2(x + 7 * z, m.y + h * 0.5f), true);
    for (int i = 0; i < 7; i++) { int n = int(d[i]); float f = d[i] - n; color c = i == 6 ? rgb(0x14181b) : rgb(0xf2efe4); for (int k = 0; k < 2; k++) txtMid(F_BOLD, 17, vector2(x + (i + 0.5f) * z, m.y + (k - f) * h), c, "" + (n + k) % 10); if (i > 0) dl.AddLine(vector2(x + i * z, m.y - h * 0.5f), vector2(x + i * z, m.y + h * 0.5f), rgb(0x000000, 0.7f), U); }
    dl.PopClipRect();
}
/// Something was never filled up again
string dryWarning(Rig@ r)
{
    if (r.has(S_TRANS) && fluidIn(r, F_TRANS) < fluidCap(r, F_TRANS) * 0.5f) return drained(r, F_TRANS) ? "There's no fluid in the transmission" : "Transmission fluid is low";
    if (r.has(S_ENGINE) && drained(r, F_WATER)) return "There's no coolant in the engine"; return "";
}
/// The one thing worth telling the driver about the engine, "" if all is well
string engineWarning(Rig@ r, EngineClass@ e)
{
    if (!e.hasPowertrain() || !e.isRunning()) return "";
    if (e.getCoolantTemp() > 118.f) return "Engine overheating, " + temp(e.getCoolantTemp()) + ". Stop and let it cool";
    if (e.getOilPressure() < P_LOW && e.getRPM() > 550.f && e.getOil() < e.getOilCapacity() * 0.5f) return "Oil pressure! Stop the engine and check the oil";
    if (e.getCoolantTemp() > 111.f) return "Engine running hot, " + temp(e.getCoolantTemp());
    if (e.getTransmissionTemp() > 132.f && !e.isManual()) return "Transmission hot, " + temp(e.getTransmissionTemp()) + ". Ease off or use a lower gear";
    if (e.isManual() && e.getClutchTemp() > 260.f) return "The clutch is burning. Let it out or press it in";
    if (!beltOn(r)) return r.has(S_BELT) ? "The serpentine belt has snapped. Put a new one on" : "There's no serpentine belt on the engine";
    string dry = dryWarning(r); if (dry != "") return dry;
    if (e.isManual() && r.clutch < 0.15f) return "The clutch is worn out";
    if (e.getCoolant() < e.getCoolantCapacity() * 0.55f) return "Coolant is low";
    if (r.oilLife < 0.06f) return "The oil is long overdue for a change";
    if (!r.has(S_MANIFOLD)) return "The exhaust manifold is off. No wonder it's loud";
    return "";
}
