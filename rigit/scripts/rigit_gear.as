// Rig It: things to use: a ball bat, a revolver, a shotgun, handcuffs, keys. Included by rigit_game.as.
// In a pocket (rigit_hotbar.as): "bat", "cuffs", "revolver|loaded|spare", "shotgun|loaded|spare", "key|what it opens"
// Left mouse: shoot or swing. Right mouse: aim. R: reload.

const array<string> GEAR = {"cuffs", "bat", "revolver", "ammo_38", "shotgun", "ammo_12", "wire", "laptop"}, GEAR_NAME = {"Handcuffs", "Ball bat", "Revolver, .38", "Box of .38 rounds, 24", "Pump shotgun", "Box of shells, 12", "Wire tool, 100 feet of wire", "Laptop"}; const array<int> GEAR_COST = {35, 25, 240, 18, 330, 22, 40, 650};
bool gearKind(string h) { return h == "cuffs" || h == "bat" || h == "revolver" || h == "shotgun" || h == "key" || h == "wire" || h == "laptop"; }
int gunHolds(string h) { return h == "shotgun" ? 4 : 6; }
bool isGun(string h) { return h == "revolver" || h == "shotgun"; }

int gunAt = -1; float gunWait = 0.f, gunLoad = 0.f, raisedFor = 0.f, swing = -1.f, flashFor = 0.f, puffFor = 0.f, fineWait = 0.f; bool swung = false, lmbWas = false, rmbHeld = false, aiming = false; vector3 aimAtP;
Ogre::SceneNode@ flashNode = null; Ogre::SceneNode@ puffNode = null;
string gunHeld() { return gunAt >= 0 && tool == T_GUN ? barHead(bar_[gunAt]) : ""; }
void forgetGear() { @flashNode = null; @puffNode = null; gunAt = -1; swing = -1.f; gunLoad = 0.f; aiming = false; }

/// Bought over the counter
bool gearToPocket(string k)
{
    if (k.findFirst("ammo_") == 0) { string g = k == "ammo_38" ? "revolver" : "shotgun"; int b = barFind(g); if (b < 0) { bad("You have nothing that shoots those"); return false; } bar_[b] = g + "|" + barPart(bar_[b], 1) + "|" + (parseInt(barPart(bar_[b], 2)) + (g == "revolver" ? 24 : 12)); return true; }
    if (barFind(k) >= 0) { bad("You have one already"); return false; } int b = barFree(); if (b < 0) { bad("Your pockets are full"); return false; }
    bar_[b] = isGun(k) ? k + "|" + gunHolds(k) + "|" + gunHolds(k) : k; return true;
}
void useGear(int i, string h)
{
    if (h == "laptop") { tool = T_NONE; theWork.laptop(); return; }
    int want = h == "bat" ? T_BAT : h == "wire" ? T_WIRE : h == "cuffs" ? T_CUFFS : h == "key" ? T_KEY : T_GUN;
    if (tool == want && (want != T_GUN || gunAt == i)) { tool = T_NONE; return; }
    tool = want; gunAt = isGun(h) ? i : -1; gunLoad = 0.f; play("pick", pos, 0.5f); if (h == "key") say(barPart(bar_[i], 1)); else if (h == "bat") say("Left mouse: swing", 2.f); else if (h == "wire") say("Look at a generator, then at a work light", 3.f); else if (isGun(h)) say("Right mouse: aim    Left mouse: shoot    R: reload", 2.5f);
}
string gearMesh() { return tool == T_BAT ? "rigit_tool_bat.mesh" : tool == T_CUFFS ? "rigit_tool_cuffs.mesh" : tool == T_WIRE ? "rigit_tool_wire.mesh" : tool == T_KEY ? "rigit_tool_keys.mesh" : tool == T_GUN && gunHeld() != "" ? "rigit_tool_" + gunHeld() + ".mesh" : ""; }

/// Along the line of sight, but starting at the player: what stands between the camera and them doesn't count
void sight(vector3 &out from, vector3 &out dir) { vector3 cam = game.getCameraPosition(); dir = game.getCameraDirection(); vector3 to = pos + vector3(0, 1.3f, 0) - cam; float d = to.dotProduct(dir); from = cam + dir * (d > 0.f ? d + 0.25f : 0.25f); }
vector3 strayed(vector3 dir, float deg) { float a = game.rangeRandom(-deg, deg) * 0.0174533f, b = game.rangeRandom(-deg, deg) * 0.0174533f; vector3 r(-dir.z, 0, dir.x); return (dir + r * a + vector3(0, b, 0)).normalisedCopy(); }

void gearFrame(float dt)
{
    if (flashFor > 0.f) { flashFor -= dt; if (flashFor <= 0.f && @flashNode != null) flashNode.setVisible(false); }
    if (puffFor > 0.f) { puffFor -= dt; if (@puffNode != null) { if (puffFor <= 0.f) puffNode.setVisible(false); else puffNode.setPosition(puffNode.getPosition() + vector3(0, dt * 0.5f, 0)); } }
    if (gunWait > 0.f) gunWait -= dt; if (raisedFor > 0.f) raisedFor -= dt; if (fineWait > 0.f) fineWait -= dt;
    aiming = false; bool busy = @me != null || carryId >= 0 || screen != SCR_NONE || menuId != "" || game.getPersonBoarding() != 0;
    if (busy) { if (tool == T_BAT || tool == T_GUN || tool == T_CUFFS || tool == T_WIRE || tool == T_KEY) { if (@me != null || carryId >= 0) tool = T_NONE; } swing = -1.f; lmbWas = true; return; }
    bool l = ImGui::IsMouseDown(0), edge = l && !lmbWas; lmbWas = l; rmbHeld = ImGui::IsMouseDown(1);
    if (tool == T_BAT) batFrame(dt, edge); else swing = -1.f;
    if (tool == T_GUN) gunFrame(dt, edge);
}
void gunFrame(float dt, bool edge)
{
    string h = gunHeld(); if (!isGun(h)) { tool = T_NONE; return; }
    int in_ = parseInt(barPart(bar_[gunAt], 1)), spare = parseInt(barPart(bar_[gunAt], 2)); vector3 from, dir; sight(from, dir); aimAtP = from + dir * 30.f; bool r = inputs.isKeyDown(KC_R);
    if (gunLoad > 0.f)
    {
        gunLoad -= dt; game.personTouch(pos + fwd * 0.30f + vector3(0, 1.05f, 0), 0.25f);
        if (gunLoad <= 0.f) { int n = gunHolds(h) - in_; if (n > spare) n = spare; bar_[gunAt] = h + "|" + (in_ + n) + "|" + (spare - n); if (h == "shotgun") play("gun_pump", pos + vector3(0, 1.2f, 0), 0.6f); saveSoon(); }
        return;
    }
    if (r && in_ < gunHolds(h) && spare > 0) { gunLoad = h == "revolver" ? 1.3f : 1.8f; play("gun_load", pos + vector3(0, 1.2f, 0), 0.7f); return; }
    aiming = rmbHeld || raisedFor > 0.f; if (aiming) { game.setPersonRotation(radian(atan2(dir.z, dir.x))); game.personReach(h == "revolver" ? 7 : 8, aimAtP, aimAtP, 3); }
    if (!edge || gunWait > 0.f) return;
    raisedFor = 1.6f; if (in_ <= 0) { play("gun_click", pos + vector3(0, 1.3f, 0), 0.7f); gunWait = 0.3f; say(spare > 0 ? "Empty. R to reload" : "Out of ammunition. The supply store has more", 2.f); return; }
    bar_[gunAt] = h + "|" + (in_ - 1) + "|" + spare; gunWait = h == "revolver" ? 0.34f : 0.85f; aiming = true; game.personKick(1.f); vector3 chest = pos + vector3(0, 1.42f, 0);
    play(h == "revolver" ? "gun" : "shotgun", chest, 1.f); vector3 at = chest + (aimAtP - chest).normalisedCopy() * (h == "revolver" ? 0.78f : 0.86f) + vector3(-dir.z, 0, dir.x) * (h == "revolver" ? 0.05f : 0.16f); showFlash(at, dir);
    game.scarePeople(pos, 48.f); int n = h == "revolver" ? 1 : 6; float far_ = h == "revolver" ? 70.f : 32.f; bool fined = false; dictionary told;
    for (int i = 0; i < n; i++)
    {
        vector3 hit; int id, part; int what = game.shoot(from, strayed(dir, h == "revolver" ? 0.35f : 1.9f), far_, true, hit, id, part); if (what == 0) continue; if (i == 0 || what != 1) showPuff(hit);
        if (what == 6) fined = true; else if (what == 5) lawHit(id, true); else if (what == 4) knock(id, dir, h == "revolver" ? 1.6f : 1.1f); else if (what == 3) shotWheel(id, part, hit); else if (what == 2 && !told.exists("" + id)) { told.set("" + id, 1); play("clang", hit, 0.8f); }
    }
    wildNoise(pos, 220.f); if (fined) fine("shooting at people"); lawBang(); if (h == "shotgun") play("gun_pump", chest, 0.5f); saveSoon();
}
/// Right through the tread
void shotWheel(int id, int wheel, vector3 at)
{
    BeamClass@ t = actorById(id); if (@t == null || !hasFrame(t)) { play("clang", at, 0.6f); return; } Rig@ r = rigOf(t);
    for (int i = 0; i < 4; i++) if (r.has(S_WHEEL[i]) && wheelNo(t, i) == wheel) { if (!holed(r.psi[i]) && psiOf(r.psi[i]) > 1.f) { r.psi[i] = HOLE + psiOf(r.psi[i]) * 0.3f; play("tire_pop", at, 0.9f); play("hiss", at, 0.8f); applyWheel(r, t, i); } else play("thump", at, 0.4f); return; }
}
void knock(int id, vector3 dir, float k)
{
    ItemClass@ a = itemById(id); if (@a == null) return; int q = kindOf(a.getKind()); float kg = 20.f; if (q >= 0) kg = KD_KG[q]; if (heavyKind(a.getKind()) || a.getKind() == "engine_stand") { play("clang", a.getPosition(), 0.7f); return; }
    a.setVelocity((dir + vector3(0, 0.35f, 0)) * (k * clamp(14.f / (kg + 4.f), 0.25f, 2.6f))); play(dropSound(info(a).kind), a.getPosition(), 0.8f);
}
void showFlash(vector3 at, vector3 dir)
{
    if (@flashNode == null) @flashNode = spawnProp("rigit_fx_flash.mesh", at, 0); if (@flashNode == null) return; vector3 z = cross(vector3(0, 1, 0), dir); if (z.length() < 0.01f) z = vector3(0, 0, 1); z = z.normalisedCopy(); vector3 x = cross(dir, z);
    flashNode.setPosition(at); flashNode.setOrientation(quaternion(x, dir, z)); flashNode.setVisible(true); flashFor = 0.05f;
}
void showPuff(vector3 at) { if (@puffNode == null) @puffNode = spawnProp("rigit_fx_puff.mesh", at, 0); if (@puffNode == null) return; puffNode.setPosition(at); puffNode.setVisible(true); puffFor = 0.18f; }
/// The law does see you
void fine(string why) { if (fineWait > 0.f) return; wanted(why); fineWait = 6.f; float f = money < 250.f ? money : 250.f; money -= f > 0.f ? f : 0.f; bad("A " + cash(f > 0.f ? f : 0.f) + " fine for " + why); saveSoon(); }

void batFrame(float dt, bool edge)
{
    if (edge && swing < 0.f) { swing = 0.f; swung = false; play("swing", pos + vector3(0, 1.2f, 0), 0.8f); }
    if (swing < 0.f) return; swing += dt / 0.46f; vector3 right(-fwd.z, 0, fwd.x);
    float k = clamp((swing - 0.18f) / 0.42f, 0.f, 1.f); k = k * k * (3.f - 2.f * k); float a = 1.95f - 3.3f * k; vector3 p = pos + (fwd * cos(a) + right * sin(a)) * 0.46f + vector3(0, 1.38f - 0.28f * k, 0); game.personReach(11, p, p, 2);
    if (!swung && k > 0.45f)
    {
        swung = true; vector3 from = pos + vector3(0, 1.05f, 0), hit; int id, part; vector3 d = fwd + vector3(0, clamp(game.getCameraDirection().y, -0.7f, 0.4f), 0); int what = 0;
        for (int i = -1; i < 2 && what < 2; i++) what = game.shoot(from, d + right * (0.45f * i), 1.45f, true, hit, id, part);
        if (what == 1) play("thump", hit, 0.6f); else if (what == 2) play("clang", hit, 1.f); else if (what == 3) play("thump", hit, 0.7f); else if (what == 4) knock(id, d, 4.2f); else if (what == 5) { play("thump", hit, 0.8f); lawHit(id, false); } else if (what == 6) { play("thump", hit, 0.8f); game.scarePeople(pos, 20.f); fine("hitting people"); }
    }
    if (swing >= 1.f) swing = -1.f;
}

// ---------------------------------------------------------------- pictures for the pockets and the shop
bool gearPic(string h, vector2 c, float s)
{
    color m = rgb(0xc9d1d6), d = rgb(0x59636a), w = rgb(0xb98548), g = rgb(0xd8a63a);
    if (h == "bat") { dl.AddLine(c + vector2(-0.38f, 0.38f) * s, c + vector2(-0.10f, 0.10f) * s, w, s * 0.075f); dl.AddLine(c + vector2(-0.10f, 0.10f) * s, c + vector2(0.34f, -0.34f) * s, w, s * 0.17f); dl.AddCircleFilled(c + vector2(0.34f, -0.34f) * s, s * 0.085f, w, 14); }
    else if (h == "wire") { for (int i = 0; i < 3; i++) dl.AddCircle(c + vector2(-0.05f, 0.f) * s, s * (0.14f + 0.07f * i), i == 1 ? d : m, 22, s * 0.045f); dl.AddLine(c + vector2(0.14f, 0.2f) * s, c + vector2(0.34f, 0.32f) * s, m, s * 0.05f); }
    else if (h == "laptop") { dl.AddRectFilled(c + vector2(-0.26f, -0.26f) * s, c + vector2(0.26f, 0.10f) * s, d, s * 0.04f); dl.AddRectFilled(c + vector2(-0.21f, -0.21f) * s, c + vector2(0.21f, 0.06f) * s, rgb(0x5f8fb8)); dl.AddRectFilled(c + vector2(-0.34f, 0.12f) * s, c + vector2(0.34f, 0.20f) * s, m, s * 0.03f); }
    else if (h == "cuffs") { dl.AddCircle(c + vector2(-0.20f, 0.10f) * s, s * 0.17f, m, 22, s * 0.055f); dl.AddCircle(c + vector2(0.20f, -0.06f) * s, s * 0.17f, m, 22, s * 0.055f); dl.AddLine(c + vector2(-0.05f, 0.03f) * s, c + vector2(0.05f, 0.0f) * s, d, s * 0.06f); }
    else if (h == "revolver") { dl.AddLine(c + vector2(-0.10f, -0.14f) * s, c + vector2(0.40f, -0.14f) * s, m, s * 0.10f); dl.AddRectFilled(c + vector2(-0.16f, -0.22f) * s, c + vector2(0.08f, 0.0f) * s, d, s * 0.03f); dl.AddLine(c + vector2(-0.14f, -0.06f) * s, c + vector2(-0.26f, 0.28f) * s, w, s * 0.15f); dl.AddCircle(c + vector2(0.02f, 0.06f) * s, s * 0.07f, d, 14, s * 0.03f); }
    else if (h == "shotgun") { dl.AddLine(c + vector2(-0.12f, 0.02f) * s, c + vector2(0.44f, -0.26f) * s, m, s * 0.07f); dl.AddLine(c + vector2(0.02f, 0.02f) * s, c + vector2(0.24f, -0.09f) * s, w, s * 0.10f); dl.AddLine(c + vector2(-0.42f, 0.26f) * s, c + vector2(-0.14f, 0.06f) * s, w, s * 0.15f); }
    else if (h == "key") { dl.AddCircle(c + vector2(-0.18f, -0.18f) * s, s * 0.13f, g, 18, s * 0.06f); dl.AddLine(c + vector2(-0.08f, -0.08f) * s, c + vector2(0.30f, 0.30f) * s, g, s * 0.07f); dl.AddLine(c + vector2(0.18f, 0.18f) * s, c + vector2(0.28f, 0.08f) * s, g, s * 0.06f); dl.AddLine(c + vector2(0.28f, 0.28f) * s, c + vector2(0.36f, 0.20f) * s, g, s * 0.06f); }
    else if (h == "ammo_38" || h == "ammo_12") { bool big = h == "ammo_12"; for (int i = -1; i < 2; i++) { vector2 p = c + vector2(0.22f * i, 0.0f) * s; dl.AddRectFilled(p + vector2(-0.07f, -0.05f) * s, p + vector2(0.07f, 0.24f) * s, big ? rgb(0xb03428) : g, s * 0.02f); if (big) dl.AddRectFilled(p + vector2(-0.075f, 0.16f) * s, p + vector2(0.075f, 0.25f) * s, g, s * 0.02f); else dl.AddCircleFilled(p + vector2(0, -0.05f) * s, s * 0.07f, w, 12); } }
    else return false; return true;
}
/// Rounds left, beside the pocket's number
string gearCount(string bar) { string h = barHead(bar); return isGun(h) ? barPart(bar, 1) + "/" + barPart(bar, 2) : ""; }
