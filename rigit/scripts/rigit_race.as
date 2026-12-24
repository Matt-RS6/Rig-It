// Rig It: racing. The drag strip with its tree, time trials from town to town, and people who want to know what you've got, at night, for money.
// Included by rigit_game.as. The other cars: game.addUnit(), pathUnit() along a line, orderUnit(.., 6, ..) by road.

vector3 levelled(vector3 v) { v.y = 0.f; return v.normalisedCopy(); }
vector3 noseOf(BeamClass@ t) { return fromTruck(t, vector3(-0.86f, 0, 0)); }
string secs(float s) { return formatFloat(s, "", 0, 2) + " s"; }
string runTime(float s) { int m = int(s) / 60; float r = s - m * 60.f; return m == 0 ? formatFloat(r, "", 0, 1) + " s" : m + ":" + (r < 10.f ? "0" : "") + formatFloat(r, "", 0, 1); }
bool raceOn() { return dgState != 0 || trState != 0 || srState >= 2 || dbState != 0; }
string raceProblem() { if (job.type != J_NONE) return "Finish your job first"; if (fareStage == 2) return "You have a passenger"; if (raceOn()) return "One thing at a time"; if (poState >= PO_CHASE) return "Not with the police behind you"; return ""; }
void bigText(string s, color c, float k = 1.f)
{
    DS = game.getDisplaySize(); U = DS.y / 1080.f; ImGui::SetNextWindowPos(vector2(0, DS.y * 0.16f)); ImGui::SetNextWindowSize(vector2(DS.x, DS.y * 0.32f)); bool open = true; ImGui::Begin("rigit_big", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    halo(F_HEAD, 150.f * k, vector2(DS.x * 0.5f, DS.y * 0.30f), c, color(0.05f, 0.06f, 0.07f, 0.9f * c.a), s, 4.f); ImGui::End();
}

// ---------------------------------------------------------------- the drag strip

const array<string> DG_WHO = {"Nervous kid, four cylinders", "Mom's V6 sedan", "Warmed-over coupe", "Something with a big turbo"}, DG_CAR = {"hatch", "sedan", "coupe", "coupe"};
const array<float> DG_BUY = {20, 60, 150, 400}, DG_WIN = {45, 140, 360, 1000}, DG_PULL = {2.7f, 3.4f, 4.3f, 5.6f}, DG_TOP = {82, 92, 104, 118}, DG_ET = {19.9f, 17.7f, 15.7f, 13.8f};
int dgState = 0, dgWho = -1, dgCar = -1, dgLit = -1; float dgT = 0.f, dgMine = -1.f, dgHis = -1.f, dgTrap = 0.f, dgReact = 0.2f, dgLeft = -1.f, dgStill = 0.f, dgBest = 0.f, dgHalf = 2.4f, dgClear = 0.f; bool dgFoul = false, dgGone = false; array<Ogre::SceneNode@> dgLamp;
vector3 dgAlong() { return levelled(DRAG_END - DRAG_START); }
void openDrag()
{
    openMenu("drag", "CALDER COUNTY DRAGWAY"); menuNote = "A quarter mile, a tree with three ambers, and whoever leaves before the green pays." + (dgBest > 0.f ? " Your best: " + secs(dgBest) + "." : "");
    for (uint i = 0; i < DG_WHO.length(); i++) menuLine(DG_WHO[i] + ", runs about " + formatFloat(DG_ET[i], "", 0, 1) + " s", cash(DG_BUY[i]) + ", wins " + cash(DG_WIN[i])); menuLine("Just me and the clock", cash(5));
}
void dragChoice(int n)
{
    if (n < 0) return; closeMenu(); string w = raceProblem(); if (w != "") { bad(w); return; } bool alone = n >= int(DG_WHO.length()); if (!spend(alone ? 5.f : DG_BUY[n], "the run")) return;
    dgWho = alone ? -1 : n; dgState = 1; dgStill = 0.f; dgMine = dgHis = -1.f; dgFoul = dgGone = false; dgT = 0.f; dgLeft = -1.f; vector3 d = dgAlong(), at = DRAG_START - d * 15.f + DRAG_ACROSS * 3.5f; at.y = DRAG_START.y + 0.1f;
    if (!alone) { dgCar = game.addUnit(DG_CAR[n], at, yawOf(d)); } good("You're up. Left lane, nose to the line");
}
void lampTree(int upTo)          // -1 dark, 0..2 ambers, 3 green, 4 red
{
    vector3 d = dgAlong(); const array<float> H = {2.95f, 2.50f, 2.05f, 1.60f, 1.18f};
    if (dgLamp.length() == 0) for (int i = 0; i < 10; i++) { int k = i / 2; Ogre::SceneNode@ n = spawnProp(k < 3 ? "rigit_lamp_amber.mesh" : k == 3 ? "rigit_lamp_green.mesh" : "rigit_lamp_red.mesh", DRAG_TREE - d * 0.17f + DRAG_ACROSS * (i % 2 == 0 ? -0.19f : 0.19f) + vector3(0, H[k], 0), yawOf(d)); dgLamp.insertLast(n); }
    for (uint i = 0; i < dgLamp.length(); i++) if (@dgLamp[i] != null) dgLamp[i].setVisible(int(i / 2) == upTo); dgLit = upTo;
}
void endDrag() { if (dgCar >= 0) game.removeUnit(dgCar); dgCar = -1; dgState = 0; lampTree(-1); unmark(); }
void dragFrame(BeamClass@ t, float dt)
{
    if (dgState == 0) return; if (@t == null || (@me == null && dgState < 4) || flat(pos, DRAG_START) > 900.f) { bad("You left. So did the other one, with the money"); endDrag(); return; }
    vector3 d = dgAlong(), n = noseOf(t) - DRAG_START; float a = n.dotProduct(d), s = n.dotProduct(DRAG_ACROSS), v = t.getNodeVelocity(0).length(), len = flat(DRAG_START, DRAG_END); objTitle = "DRAG RACE" + (dgWho >= 0 ? "   " + cash(DG_WIN[dgWho]) : "");
    if (dgState == 1)
    {
        vector3 line = DRAG_START - DRAG_ACROSS * 3.5f; bool straight = levelled(fromTruck(t, vector3(0, 0, 0)) - fromTruck(t, vector3(3, 0, 0))).dotProduct(d) > 0.985f, staged = abs(s + 3.5f) < 1.6f && a > -1.6f && a < 0.15f && straight; mark(line, "Start line");
        objText = staged ? "Staged. Hold it there." : flat(pos, line) > 60.f ? "Drive onto the strip and up to the start line, in the left lane." : a > 0.15f ? "Too far. Back up behind the line." : "Roll up until your bumper is at the line. " + f0(max(0.f, -a) * 3.28f) + " ft to go.";
        if (staged && v < 0.3f) { if (dgCar >= 0 && dgStill == 0.f) game.pathUnit(dgCar, array<vector3> = {DRAG_START + DRAG_ACROSS * 3.5f - d * (dgHalf + 0.35f)}, 11.f, 2.2f); dgStill += dt; } else if (dgStill < 0.5f) dgStill = 0.f;
        if (dgStill > 1.2f && staged && (dgCar < 0 || game.unitState(dgCar) == 2 || dgStill > 9.f)) { dgState = 2; dgT = -game.rangeRandom(0.6f, 1.5f); dgReact = game.rangeRandom(0.10f, 0.42f); }
        return;
    }
    if (dgState == 2 || dgState == 3)
    {
        dgT += dt; int lit = dgT < 0.f ? -1 : dgT < 0.5f ? 0 : dgT < 1.f ? 1 : dgT < 1.5f ? 2 : dgT < 4.f ? 3 : -1; if (dgFoul) lit = dgT < 6.f ? 4 : -1; if (lit != dgLit) { lampTree(lit); if (lit >= 0 && lit < 3) play("beep_low", ear(), 0.5f); else if (lit == 3) play("beep_high", ear(), 0.6f); } float green = 1.5f, clock_ = dgT - green;
        objText = dgState == 2 && dgT < green ? "Watch the tree. Go on green." : secs(max(0.f, clock_)) + "    " + f0(v * 2.23694f) + " mph    " + f0(max(0.f, len - a) * 3.28f) + " ft"; unmark();
        if (a > 0.4f && dgLeft < 0.f) { dgLeft = clock_; if (clock_ < 0.f) { dgFoul = true; bad("Red light! You left " + secs(-clock_) + " early"); } dgState = 3; }
        if (dgCar >= 0 && !dgGone && clock_ > dgReact) { dgGone = true; dgState = 3; game.pathUnit(dgCar, array<vector3> = {DRAG_END + DRAG_ACROSS * 3.5f, DRAG_STOP + DRAG_ACROSS * 3.5f}, DG_TOP[dgWho], DG_PULL[dgWho]); }
        if (dgCar >= 0 && dgHis < 0.f && (game.unitAt(dgCar) - DRAG_START).dotProduct(d) + dgHalf > len) dgHis = clock_; if (dgMine < 0.f && a > len) { dgMine = clock_; dgTrap = v * 2.23694f; }
        if (dgMine < 0.f && (abs(s) > 9.f || clock_ > 45.f)) { bad("Did not finish"); dgMine = 99.f; } bool hisDone = dgCar < 0 || dgHis > 0.f || game.unitState(dgCar) == 3 || dgMine > 0.f && clock_ > dgMine + 6.f;
        if (dgMine > 0.f && hisDone) { dragSlip(); dgState = 4; dgClear = 0.f; }
        return;
    }
    dgClear += dt; objText = "Slow down. The way back is the lane on the left, behind the wall."; if (dgClear > 14.f && v < 12.f || dgClear > 40.f) endDrag();
}
void dragSlip()
{
    float et = dgMine - max(0.f, dgLeft); bool won = dgWho >= 0 && !dgFoul && (dgHis < 0.f || dgMine < dgHis) && dgMine < 90.f; if (dgMine < 90.f && !dgFoul && (dgBest <= 0.f || et < dgBest)) dgBest = et; string slip = dgMine > 90.f ? "" : secs(et) + " at " + f0(dgTrap) + " mph, reaction " + secs(max(0.f, dgLeft));
    if (dgWho < 0) { good(slip); saveSoon(); return; }
    if (won) { money += DG_WIN[dgWho]; play("cash"); good("You win! " + slip + (dgHis > 0.f ? ", he ran " + secs(dgHis - dgReact) : "") + ". +" + cash(DG_WIN[dgWho])); }
    else bad((dgFoul ? "Lost on a red light. " : "Lost" + (dgHis > 0.f && dgMine < 90.f ? " by " + secs(dgMine - dgHis) : "") + ". ") + slip); saveSoon();
}

// ---------------------------------------------------------------- against the clock, from town to town

const array<string> TR_FROM = {"Redfield", "Elk Ridge", "Southport", "Westfield", "Pinecrest"}, TR_TO = {"Millbrook", "Pinecrest", "Seabright", "Dunmore", "Northshore"}, MEDAL = {"Gold", "Silver", "Bronze"};
const array<float> TR_K = {0.66f, 0.78f, 0.95f}, TR_PAY = {45, 24, 12}; array<float> trBest = {0, 0, 0, 0, 0}; int trState = 0, trAt = -1; float trT = 0.f, trPar = 0.f, trLong = 0.f; vector3 trA, trB;
vector3 townRoad(string n) { int i = TOWN.find(n); if (i < 0) i = 1; vector3 p(TOWN_U[i] * WORLD, 0, TOWN_V[i] * WORLD), w, u; p.y = game.getGroundHeight(p); game.nearestLane(p, w, u); return w; }
bool trialLine(int i, vector3 &out a, vector3 &out b, float &out par, float &out far_) { a = townRoad(TR_FROM[i]); b = townRoad(TR_TO[i]); par = game.roadTrip(a, b, far_); return par > 0.f; }
int medalFor(float time, float par) { for (int m = 0; m < 3; m++) if (time <= par * TR_K[m]) return m; return -1; }
void openTrials()
{
    openMenu("trials", "TIME TRIALS"); menuNote = "One truck, one clock, public roads. The county would like it known that it has nothing to do with this.";
    for (uint i = 0; i < TR_FROM.length(); i++) { vector3 a, b; float par, far_; if (!trialLine(i, a, b, par, far_)) { menuLine(TR_FROM[i] + " to " + TR_TO[i], "road closed"); continue; } int m = trBest[i] > 0.f ? medalFor(trBest[i], par) : -1; menuLine(TR_FROM[i] + " to " + TR_TO[i] + ", " + formatFloat(far_ / MILE, "", 0, 1) + " miles. Gold " + runTime(par * TR_K[0]) + ", bronze " + runTime(par * TR_K[2]), trBest[i] > 0.f ? runTime(trBest[i]) + (m >= 0 ? ", " + lower(MEDAL[m]) : "") : "not yet"); }
}
void trialsChoice(int n)
{
    if (n < 0) return; closeMenu(); string w = raceProblem(); if (w != "") { bad(w); return; } if (n >= int(TR_FROM.length()) || !trialLine(n, trA, trB, trPar, trLong)) return; trAt = n; trState = 1; trT = 0.f; good("The start is in " + TR_FROM[n] + ". Stop there and the clock counts you down");
}
void trialFrame(BeamClass@ t, float dt)
{
    if (trState == 0) return; if (@t == null) { trState = 0; unmark(); return; } float v = t.getNodeVelocity(0).length(); objTitle = "TIME TRIAL   " + TR_FROM[trAt] + " to " + TR_TO[trAt];
    if (trState == 1) { mark(trA, "Start"); float d = flat(pos, trA); objText = "Drive to the start in " + TR_FROM[trAt] + " and stop on it."; if (d < 13.f && v < 0.4f && @me != null) { trState = 2; trT = -3.6f; } return; }
    if (trState == 2)
    {
        int was = int(ceil(-trT)); trT += dt; int is_ = int(ceil(-trT)); if (trT < 0.f && trT > -3.f) { bigText("" + is_, color(1, 0.85f, 0.35f, 1)); if (is_ != was) play("beep_low", ear(), 0.6f); } objText = "Wait for it."; if (v > 2.f && trT < -0.05f) { bad("Too early. Stop and try that again"); trState = 1; return; }
        if (trT >= 0.f) { trState = 3; play("beep_high", ear(), 0.7f); trT = 0.f; } return;
    }
    if (trT < 1.1f && trState == 3) bigText("GO", color(0.5f, 1, 0.5f, clamp(1.6f - trT, 0.f, 1.f))); trT += dt; mark(trB, "Finish"); float left = flat(pos, trB); int m = medalFor(trT, trPar); objText = runTime(trT) + (m >= 0 ? "    " + MEDAL[m] + " until " + runTime(trPar * TR_K[m]) : "    no medal left") + "\n" + formatFloat(left / MILE, "", 0, 1) + " miles as the crow flies"; if (@me == null) { objText += "\nThe clock is still running. Get back in"; }
    if (left < 22.f) { finishTrial(); return; } if (trT > trPar * 2.6f) { bad("They turned the clock off and went home"); trState = 0; unmark(); }
}
void finishTrial()
{
    int m = medalFor(trT, trPar), was = trBest[trAt] > 0.f ? medalFor(trBest[trAt], trPar) : 3; if (was < 0) was = 3; bool best = trBest[trAt] <= 0.f || trT < trBest[trAt]; if (best) trBest[trAt] = trT; trState = 0; unmark(); play("beep_high", ear(), 0.6f);
    if (m >= 0 && m < was) { float p = floor(TR_PAY[m] * trLong / MILE + 0.5f); money += p; play("cash"); good(MEDAL[m] + "! " + runTime(trT) + ". +" + cash(p)); } else good(runTime(trT) + (best ? ", your best" : "") + (m >= 0 ? ". " + MEDAL[m] + " again" : ". No medal")); saveSoon();
}

// ---------------------------------------------------------------- at night, for money

int srState = 0, srCar = -1, srBet = 0, srSkill = 0; float srWait = 90.f, srT = 0.f, srHis = -1.f, srFar = 0.f; vector3 srAt, srTo; string srName = "", srWho = ""; const array<float> SR_BET = {50, 150, 400}; const array<float> SR_PACE = {132, 152, 172};
void openStreet() { openMenu("street", "\"" + srWho + "\""); menuNote = "To " + srName + ", " + formatFloat(srFar / MILE, "", 0, 1) + " miles. First one there. No rules, no lawyers."; for (uint i = 0; i < SR_BET.length(); i++) menuLine((i == 0 ? "For lunch money" : i == 1 ? "For real" : "For everything I've got on me"), cash(SR_BET[i])); menuLine("Not tonight", ""); }
void streetChoice(int n)
{
    if (n < 0) return; closeMenu(); if (n >= int(SR_BET.length())) { dropStreet(); srWait = 200.f; return; } string w = raceProblem(); if (w != "") { bad(w); return; } if (!spend(SR_BET[n], "the bet")) return; srBet = n; srState = 2; srT = -3.6f; srHis = -1.f; good("He nods. Eyes on the road");
}
void dropStreet() { if (srCar >= 0) unitLeaves(srCar); srCar = -1; srState = 0; unmark(); }
void streetFrame(BeamClass@ t, float dt)
{
    if (srState == 0)
    {
        if (!isLate() || @me == null || job.type != J_NONE || raceOn() || fareStage == 2 || poState >= PO_CHASE || tutStep >= 0) return; int h = hoodAt(pos); if (h < 0) return; srWait -= dt * (0.5f + HOOD_ROUGH[h]); if (srWait > 0.f || t.getNodeVelocity(0).length() < 5.f) return; srWait = 6.f;
        vector3 at, along; if (!roadside(190.f, 2.6f, at, along) || game.speedLimit(at - vector3(-along.z, 0, along.x) * 2.6f) < 24.f) return;
        for (int k = 0; k < 14; k++) { int g = int(game.rangeRandom(0.f, HOOD.length() - 0.01f)); vector3 p(HOOD_U[g] * WORLD, 0, HOOD_V[g] * WORLD), w, u; p.y = game.getGroundHeight(p); if (game.nearestLane(p, w, u) < 0.f) continue; float far_, par = game.roadTrip(at + along * 20.f, w, far_); if (par < 0.f || far_ < 1900.f || far_ > 6500.f) continue; srTo = w; srFar = far_; srName = HOOD[g]; srState = 1; break; }
        if (srState != 1) return; srCar = game.addUnit("coupe", at, yawOf(along)); if (srCar < 0) { srState = 0; return; } srAt = at; srT = 0.f; srWho = pickLine(array<string> = {"Nice truck. Does it move?", "My cousin says trucks are slow. Prove him right.", "You look like somebody with money to lose.", "Bored?"}); return;
    }
    if (srState == 1)
    {
        srT += dt; float d = flat(pos, srAt); if (game.unitState(srCar) < 0 || game.unitState(srCar) == 3 || d > 330.f || srT > 150.f || poState >= PO_CHASE) { dropStreet(); srWait = 160.f; return; }
        if (d < 200.f && job.type == J_NONE && fareStage == 0) { mark(srAt, "Street racer"); if (d < 14.f && @me != null && t.getNodeVelocity(0).length() < 0.8f && menuId == "") offer("street", "Race him", 0.5f); } return;
    }
    float v = t.getNodeVelocity(0).length(); objTitle = "STREET RACE   " + cash(SR_BET[srBet] * 2.f); mark(srTo, srName);
    if (srState == 2)
    {
        int was = int(ceil(-srT)); srT += dt; int is_ = int(ceil(-srT)); objText = "First to " + srName + "."; if (srT < 0.f && srT > -3.f) { bigText("" + is_, color(1, 0.85f, 0.35f, 1)); if (is_ != was) play("beep_low", ear(), 0.6f); }
        if (srT >= 0.f) { srState = 3; srT = 0.f; play("beep_high", ear(), 0.7f); game.orderUnit(srCar, 6, srTo, SR_PACE[srBet]); } return;
    }
    srT += dt; if (srT < 1.2f) bigText("GO", color(0.5f, 1, 0.5f, clamp(1.6f - srT, 0.f, 1.f))); int s = game.unitState(srCar); float mine = flat(pos, srTo), his = s < 0 ? 9e9f : flat(game.unitAt(srCar), srTo);
    objText = "First to " + srName + ".\nYou " + formatFloat(mine / MILE, "", 0, 2) + " mi    him " + (s == 3 ? "in the scenery" : formatFloat(his / MILE, "", 0, 2) + " mi");
    if (srHis < 0.f && (s == 2 || his < 16.f)) { srHis = srT; if (mine > 22.f) { bad("He got to " + srName + " first"); dropStreet(); srWait = 220.f; saveSoon(); return; } }
    if (mine < 22.f) { float w = SR_BET[srBet] * 2.f; money += w; play("cash"); good("First to " + srName + "! +" + cash(w)); dropStreet(); srWait = 180.f; saveSoon(); return; }
    if (srT > 420.f || (@me == null && srT > 6.f)) { bad("You gave up. He didn't"); dropStreet(); srWait = 220.f; }
}
void resetRaces() { dgState = trState = srState = dbState = 0; dgCar = srCar = -1; dgBest = 0.f; dgLamp.resize(0); srWait = 90.f; for (uint i = 0; i < trBest.length(); i++) trBest[i] = 0.f; }
