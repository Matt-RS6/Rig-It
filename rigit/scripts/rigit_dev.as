// Rig It: the developer menu (F9). Everything a tester wants without earning it first. Included by rigit_game.as.

const int SCR_DEV = 30; const array<string> DEV_TAB = {"World", "Go to", "Truck", "Items", "You", "Show"}; int devTab = 0, devPage = 0; bool devWas = false, devPace = false, devLanes = false, devPlace = false, devClock = true, devUsed = false;
array<vector3>@ devLane = null; vector3 devLaneAt; float devLaneT = -9.f; float devX, devY, devW;
void openDev() { devUsed = true; openScreen(SCR_DEV); }
/// F9 opens and shuts it. What it shows on the screen stays on while you play
void devFrame()
{
    bool k = inputs.isKeyDown(KC_F9); if (k && !devWas && menuId == "" && napAt == 0) { if (screen == SCR_NONE) openDev(); else if (screen == SCR_DEV) closeScreen(); } devWas = k;
    if (!devPace && !devLanes && !devPlace) return; DS = game.getDisplaySize(); U = DS.y / 1080.f; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_dev_show", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    vector3 at = @me != null ? me.getVehiclePosition() : pos;
    if (devLanes && screen != SCR_DEV)
    {
        if (@devLane == null || flat(at, devLaneAt) > 60.f || now - devLaneT > 20.f) { @devLane = game.lanesNear(at, 200.f); devLaneAt = at; devLaneT = now; } vector2 a, b;
        for (uint i = 0; i + 1 < devLane.length(); i += 2)
        {
            vector3 p = devLane[i] + vector3(0, 0.15f, 0), q = devLane[i + 1] + vector3(0, 0.15f, 0); if (!game.getScreenPosFromWorldPos(p, a) || !game.getScreenPosFromWorldPos(q, b)) continue; dl.AddLine(a, b, rgb(0x5fd0ff, 0.85f), 2.f * U);
            vector2 d = a - b; float l = d.length(); if (l < 26.f * U) continue; d = d * (9.f * U / l); dl.AddLine(b, b + d + vector2(-d.y, d.x) * 0.6f, rgb(0xffd152, 0.9f), 2.f * U); dl.AddLine(b, b + d - vector2(-d.y, d.x) * 0.6f, rgb(0xffd152, 0.9f), 2.f * U);
        }
    }
    float y = 110.f * U; if (devPlace) { fillBox(vector2(18 * U, y), vector2(330, 36) * U, rgb(0x11161a, 0.8f), 6); txt(F_BOLD, 20, vector2(30 * U, y + 8 * U), rgb(0xffffff), "x " + formatFloat(at.x, "", 0, 1) + "   y " + formatFloat(at.y, "", 0, 1) + "   z " + formatFloat(at.z, "", 0, 1)); y += 44.f * U; }
    if (devPace) { array<string>@ f = game.getPace().split("|"); fillBox(vector2(18 * U, y), vector2(330, 16 + 23 * f.length()) * U, rgb(0x11161a, 0.8f), 6); for (uint i = 0; i < f.length(); i++) txt(i == 0 ? F_BOLD : F_TEXT, i == 0 ? 21 : 18, vector2(30 * U, y + (8 + 23 * i) * U), i == 0 ? rgb(0xffd152) : rgb(0xdfe4ea), f[i]); }
    dl.PopClipRect(); ImGui::End();
}

// ---------------------------------------------------------------- the panel

bool devKey(string s, int cols, bool on = true, bool lit = false)
{
    float g = 8.f * U, w = (devW - (cols - 1) * g) / cols; if (devX + w > DS.x - 22.f * U) { devX = DS.x - devW - 24.f * U; devY += 48.f * U; }
    bool h = button(vector2(devX, devY), vector2(w, 40.f * U), s, lit ? rgb(0xb98a1e) : rgb(0x2c343c), rgb(0xffffff), on, 6.f, cols > 2 ? 17.f : 19.f); devX += w + g; return h;
}
void devLine() { devX = DS.x - devW - 24.f * U; devY += 48.f * U; }
void devHead(string s) { if (devX > DS.x - devW - 23.f * U) devLine(); txt(F_HEAD, 24, vector2(devX, devY + 6 * U), rgb(0xffd152), s); devY += 38.f * U; }
void runDev(float dt)
{
    if (!beginScreen(dt)) { endScreen(); return; } devW = 540.f * U; vector2 a(DS.x - devW - 48.f * U, 0); fillBox(a, vector2(DS.x - a.x, DS.y), rgb(0x14191e, 0.94f)); dl.AddLine(a, vector2(a.x, DS.y), rgb(0xffd152), 3.f * U);
    devX = a.x + 24.f * U; devY = 24.f * U; txt(F_HEAD, 34, vector2(devX, devY), rgb(0xffffff), "DEVELOPER"); txtRight(F_TEXT, 18, vector2(DS.x - 26.f * U, devY + 12 * U), rgb(0xb8bdc7), "F9 shuts it"); devY += 58.f * U;
    for (uint i = 0; i < DEV_TAB.length(); i++) if (devKey(DEV_TAB[i], 6, true, devTab == int(i))) { devTab = i; devPage = 0; } devLine(); devY += 10.f * U;
    if (devTab == 0) devWorld(); else if (devTab == 1) devGo(); else if (devTab == 2) devTruck(); else if (devTab == 3) devItems(); else if (devTab == 4) devYou(); else devShow();
    endScreen();
}
void devWorld()
{
    float h = game.getHour(); devHead("Time   " + clockText()); const array<string> N = {"Sunrise", "Morning", "Noon", "Evening", "Sunset", "Night"}; const array<float> H = {6.2f, 9.f, 12.5f, 17.f, 20.2f, 0.f};
    for (uint i = 0; i < N.length(); i++) if (devKey(N[i], 3)) game.setHour(H[i]); if (devKey("- 1 hour", 3)) game.setHour(h < 1.f ? h + 23.f : h - 1.f); if (devKey("+ 1 hour", 3)) game.setHour(h >= 23.f ? h - 23.f : h + 1.f);
    if (devKey(devClock ? "Clock runs" : "Clock stopped", 3, true, !devClock)) { devClock = !devClock; console.cVarSet("gfx_sky_time_cycle", devClock ? "true" : "false"); }
    devHead("Traffic"); devShare("rigit_traffic"); devHead("People"); devShare("rigit_people");
    if (story) { devHead("Something happens"); const array<string> E = {"Siren goes by", "Two cars met", "Somebody gets a ticket", "A chase"}; for (uint i = 0; i < 4; i++) if (devKey(E[i], 2)) tell(startEvent(i + 1) ? E[i] : "No room for that here", false); if (devKey("Patrol car ahead", 2)) { poState = PO_NONE; poNext = 0.f; closeScreen(); } if (devKey("Lose the police", 2, wantedNow())) { copLeaves(); squareWithThem(); closeScreen(); } if (devKey("It has seen you", 2, copId >= 0)) { poOver = 20.f; poLimit = 45.f; startChase(); closeScreen(); } }
    devHead("Send a car past"); const array<string> C = {"sedan", "wagon", "hatch", "suv", "pickup", "van", "boxtruck", "bus", "tow", "police", "ambulance", "firetruck"}; for (uint i = 0; i < C.length(); i++) if (devKey(C[i], 3)) { vector3 at = @me != null ? me.getVehiclePosition() + fwd * 12.f : pos + fwd * 8.f; if (game.sendCar(C[i], at)) tell("One " + C[i] + " on its way"); else tell("No room on the nearest lane", true); }
}
void devShare(string v) { CVarClass@ c = console.cVarFind(v); float n = @c == null ? 1.f : c.getFloat(); const array<float> S = {0.f, 0.5f, 1.f, 1.5f}; for (uint i = 0; i < 4; i++) if (devKey(int(S[i] * 100.f) + " %", 4, true, abs(n - S[i]) < 0.05f)) console.cVarSet(v, formatFloat(S[i], "", 0, 2)); }
/// You, and what you sit in, to the nearest road there
void devJump(vector3 to, bool onRoad = true)
{
    vector3 at = to, along(1, 0, 0); if (@me != null || onRoad) { vector3 r, d; float off = game.nearestLane(to, r, d); if (off >= 0.f && off < 260.f && @me != null) { at = r; along = d; } }
    if (@me != null) { unhitch(me); moveTruck(me, at, atan2(along.z, -along.x) * 57.29578f); } else { at.y = max(0.f, game.getGroundHeight(at)) + 0.15f; standThere(at); } lastPosOk = false; closeScreen();
}
void devGo()
{
    if (!hasWay) txt(F_TEXT, 18, vector2(devX, devY), rgb(0xb8bdc7), "Set a waypoint on the map (M) to go there"); if (!hasWay) devY += 30.f * U;
    if (devKey("Waypoint", 3, hasWay)) { devJump(wayPoint()); return; } if (devKey("Garage", 3, story)) { devJump(@me != null ? basePark(pos) : baseStand(pos), false); return; }
    BeamClass@ t = actorById(truckId); if (devKey("My truck", 3, @t != null && @me == null)) { devJump(fromTruck(t, vector3(1.2f, 0, 2.4f)), false); return; }
    if (devKey("Bring my truck here", 2, @t != null && @me == null)) { unhitch(t); moveTruck(t, pos + fwd * 4.5f, -rot * 57.29578f); closeScreen(); return; } if (devKey("Nearest road", 2)) { devJump(@me != null ? me.getVehiclePosition() : pos); return; }
    devHead("Towns"); for (uint i = 0; i < DEPOT_TOWN.length(); i++) if (devKey(DEPOT_TOWN[i], 3)) { devJump(DEPOT_PARK[i]); return; }
    devHead("Gas stations"); string last = ""; int n = 0; for (uint i = 0; i < GAS_STATIONS.length(); i++) { string g = stationName(i); n = g == last ? n + 1 : 1; last = g; if (!devKey(g + " " + n, 4)) continue; devJump(GAS_STATIONS[i]); return; }
}
Rig@ devRig(BeamClass@ &out t) { @t = @me != null && hasFrame(me) ? me : workTruck(); if (@t == null) @t = actorById(truckId); if (@t == null) return null; return rigOf(t); }
void devAll(float cond_, bool fluids)
{
    BeamClass@ t; Rig@ r = devRig(t); if (@r == null) { tell("No truck", true); return; } for (uint s = 0; s < NS; s++) if (r.has(s)) { r.cond[s] = cond_; if (cond_ > 0.9f) r.dirt[s] = 0.f; } for (int i = 0; i < 4; i++) if (cond_ > 0.9f || holed(r.psi[i])) r.psi[i] = PSI_GOOD;
    if (fluids) { setFluid(r, F_OIL, fluidCap(r, F_OIL)); setFluid(r, F_WATER, fluidCap(r, F_WATER)); setFluid(r, F_TRANS, fluidCap(r, F_TRANS)); r.oilLife = 1.f; r.clutch = 1.f; EngineClass@ e = t.getEngine(); if (@e != null) setFuel(t, e.getFuelCapacity()); } refit(r); blockStart(r, t); saveSoon();
}
void devTruck()
{
    BeamClass@ t; Rig@ r = devRig(t); if (@r == null) { txt(F_TEXT, 20, vector2(devX, devY), rgb(0xb8bdc7), "There's no truck of yours around"); return; }
    devHead(r.has(S_ENGINE) ? partName(r, S_ENGINE) + ", " + gal(fuelIn(t)) + " of gas" : "No engine in it"); if (devKey("Like new", 3)) { devAll(1.f, true); tell("Like new"); } if (devKey("Fill it up", 3)) { EngineClass@ e = t.getEngine(); if (@e != null) setFuel(t, e.getFuelCapacity()); }
    if (devKey("Worn out", 3)) { devAll(0.3f, false); tell("Everything at 30 %"); } if (devKey("Back on its wheels", 3)) { moveTruck(t, t.getVehiclePosition(), truckYaw(t)); } if (devKey("Nail in a tire", 3)) { for (int i = 0; i < 4; i++) if (r.has(S_WHEEL[i]) && !holed(r.psi[i])) { r.psi[i] += 100.f; tell("Listen for the hiss"); break; } } if (devKey("Drop it 6 ft", 3)) moveTruck(t, t.getVehiclePosition(), truckYaw(t), 1.83f);
    devHead("Engine"); for (uint i = 0; i < KD_ID.length(); i++) if (isEngine(KD_ID[i]) && devKey(kindTitle(KD_ID[i]), 2, true, r.has(S_ENGINE) && r.kind[S_ENGINE] == KD_ID[i])) { Rig@ e = wholeEngine(KD_ID[i], 1.f); moveOver(e, r, S_ENGINE); r.oil = r.water = -1.f; r.oilLife = 1.f; refit(r); devAll(1.f, true); tell(kindTitle(KD_ID[i]) + " fitted"); return; }
    devHead("Turn it into"); for (uint i = 0; i < PRESET_NAME.length(); i++) if (devKey(PRESET_NAME[i], 3)) { int f = int(i); float fuel = fuelIn(t); r.preset(f); r.oil = r.water = r.fluid = -1.f; BeamClass@ n = refit(r); if (@n != null) setFuel(n, max(fuel, 30.f)); saveSoon(); return; }
}
void devItems()
{
    const int PER = 36; int pages = (int(ITEM_KINDS.length()) + PER - 1) / PER; devHead("Set down in front of you"); for (int i = 0; i < pages; i++) if (devKey("" + (i + 1), 6, true, devPage == i)) devPage = i; devLine();
    for (int i = devPage * PER; i < (devPage + 1) * PER && i < int(ITEM_KINDS.length()); i++) { string k = ITEM_KINDS[i]; if (!devKey(upper1(itemTitle(k)), 2)) continue; vector3 at = pos + fwd * 1.8f; at.y = pos.y + 0.6f; if (@me != null) at = fromTruck(me, vector3(1.5f, 0.6f, 2.6f)); ItemClass@ a = spawnItem(k, at, -rot * 57.29578f); tell(@a == null ? "That didn't work" : upper1(itemTitle(k)), @a == null); }
}
void devYou()
{
    devHead("Money   " + cash(money)); const array<int> M = {100, 1000, 10000, 100000}; for (uint i = 0; i < M.length(); i++) if (devKey("+ $" + M[i], 4)) { money += M[i]; saveSoon(); } if (devKey("Broke", 4)) { money = 0; saveSoon(); }
    devHead("Name in the trade"); for (uint i = 0; i < PATH_NAME.length(); i++) if (devKey(PATH_NAME[i] + ": level " + (level(i) + 1), 2)) { int l = level(i); rep[i] = l + 1 < int(REP_STEPS.length()) ? REP_STEPS[l + 1] : 0; saveSoon(); }
    devHead("Job"); if (devKey("Pay me for it", 2, stage > 0)) { finishJob(job.pay, "Somebody upstairs likes you"); closeScreen(); return; } if (devKey("Drop it", 2, stage > 0)) { clearJob(); closeScreen(); return; }
    devHead("Start over"); if (devKey("Skip the tour", 2, tutStep >= 0)) { skipTour(); closeScreen(); return; } if (devKey("Save now", 2, story)) { save(); tell("Saved"); }
}
void devShow()
{
    devHead("On the screen while you play"); if (devKey("Frame rate, where the time goes", 1, true, devPace)) devPace = !devPace; if (devKey("Lanes of the traffic", 1, true, devLanes)) { devLanes = !devLanes; @devLane = null; } if (devKey("Where I am", 1, true, devPlace)) devPlace = !devPlace; devLine();
    txt(F_TEXT, 18, vector2(devX, devY), rgb(0xb8bdc7), "Vehicles " + game.getAllTrucks().length() + ", loose items " + things.length() + ", cars on the road " + game.getTrafficCars().length(), devW);
}
