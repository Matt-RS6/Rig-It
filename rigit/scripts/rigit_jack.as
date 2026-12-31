// Rig It: getting under a truck without a lift (a rolling jack, jack stands, a creeper) and what is tied down on one (cargo under ratchet straps, the
// spare under the bed). The engine holds the weight (Actor::setProp, LooseItem::strap), this decides what goes where. Included by rigit_game.as.

// ---------------------------------------------------------------- things tied to a truck

/// Tied where it is now. how: "bed" under straps, "spare" under the back
void tie(ItemClass@ a, Rig@ r, BeamClass@ t, string how)
{
    Item@ it = info(a); quaternion q = a.getRotation(); vector3 p = a.getPosition(); @it.tied = r; it.how = how;
    it.ta = toTruck(t, p); it.tb = toTruck(t, p + q * vector3(1, 0, 0)); it.tc = toTruck(t, p + q * vector3(0, 1, 0)); a.strap(t, it.ta, it.tb, it.tc); dressTied(a);
}
void untie(ItemClass@ a) { Item@ it = info(a); @it.tied = null; it.how = ""; a.unstrap(); dressItem(a); }
bool isTied(ItemClass@ a) { return @info(a).tied != null; }
/// The strap round it, or the bar that holds the spare
void dressTied(ItemClass@ a)
{
    dressItem(a); Item@ it = info(a); vector3 h = a.getHalfSize(), m = isWheel(it.kind) || isTire(it.kind) || isRim(it.kind) ? vector3(0, 0, 0) : h;      // wheels are drawn from their middle, everything else from a corner
    if (it.how == "spare") { a.attach("rigit_spare_bar.mesh", m - vector3(h.x - 0.01f, 0, 0)); return; }
    int n = h.x > 0.27f ? 2 : 1; float w = 0.045f, e = 0.006f;
    for (int i = 0; i < n; i++)
    {
        float x = m.x + (n == 1 ? 0.f : (i == 0 ? -0.55f : 0.55f) * h.x);
        a.attachScaled("rigit_strap_band.mesh", vector3(x, m.y + h.y + e * 0.5f, m.z), vector3(w, e, h.z * 2.f + e * 2.f));
        a.attachScaled("rigit_strap_band.mesh", vector3(x, m.y, m.z - h.z - e * 0.5f), vector3(w, h.y * 2.f, e)); a.attachScaled("rigit_strap_band.mesh", vector3(x, m.y, m.z + h.z + e * 0.5f), vector3(w, h.y * 2.f, e));
    }
}
float tieLook = 0.f;
/// The truck may be another one than before (rebuilt, towed, loaded from a save): tie everything on again
void tieFrame(float dt)
{
    tieLook -= dt; if (tieLook > 0.f) return; tieLook = 0.25f;
    for (uint i = 0; i < things.length(); i++)
    {
        Item@ it = info(things[i]); if (@it.tied == null) continue; BeamClass@ t = actorById(it.tied.id);
        if (@t == null || !hasFrame(t)) { if (it.tied !is rig && !(coopOn && keyOf(it.tied) != 0)) untie(things[i]); continue; }
        if (things[i].getStrapped() != it.tied.id) things[i].strap(t, it.ta, it.tb, it.tc);
        if (it.how == "bed" && !it.tied.has(S_BED) && !closedBody(it.tied.kind[S_CAB])) untie(things[i]);
    }
}
/// What straps go round: anything but a car, and other straps
bool strapped(ItemClass@ a) { return a.getKind() != "straps" && a.getKind().findFirst("car_") != 0; }
bool dotOnLoad(BeamClass@ t) { for (uint i = 0; i < things.length(); i++) if (things[i].getId() != carryId && strapped(things[i]) && !isTied(things[i]) && inBed(t, things[i].getPosition()) && hitItem(things[i]) >= 0.f) return true; return false; }
/// How many things lie loose on it, and how many are tied down
int countLoad(BeamClass@ t, bool tied_)
{
    int n = 0; for (uint i = 0; i < things.length(); i++) { if (things[i].getId() == carryId || !strapped(things[i])) continue; Item@ it = info(things[i]); if (it.how == "spare" || (@it.tied != null) != tied_ || !inBed(t, things[i].getPosition())) continue; n++; }
    return n;
}
void strapLoad(BeamClass@ t)
{
    Rig@ r = rigOf(t); int n = 0;
    for (uint i = 0; i < things.length(); i++) { if (things[i].getId() == carryId || !strapped(things[i]) || isTied(things[i]) || !inBed(t, things[i].getPosition())) continue; tie(things[i], r, t, "bed"); n++; }
    if (n == 0) return; if (carriedKind() == "straps") destroyCarried(); playFor("ratchet", 1.1f, pos + fwd * 0.6f, 0.8f); good("Strapped down. It isn't going anywhere"); saveSoon();
}
void unstrapLoad(BeamClass@ t)
{
    for (uint i = 0; i < things.length(); i++) if (info(things[i]).how == "bed" && info(things[i]).tied is rigOf(t)) untie(things[i]);
    ItemClass@ s = spawnItem("straps", pos + fwd * 0.5f, 0.f); playFor("ratchet", 0.6f, pos + fwd * 0.6f, 0.6f); if (@s != null && carryId < 0) pickUp(s); say("Straps off"); saveSoon();
}

// ---- the spare: flat under the back, between the rails

ItemClass@ spareOf(Rig@ r) { for (uint i = 0; i < things.length(); i++) if (isWheel(things[i].getKind()) && info(things[i]).how == "spare" && info(things[i]).tied is r) return things[i]; return null; }
vector3 sparePlace(Rig@ r, string k) { return vector3(r.tail() - 0.47f, k == "wheel" || k == "wheel_wide" ? 0.40f : 0.33f, 0.f); }
void hangSpare(ItemClass@ a, Rig@ r, BeamClass@ t)
{
    vector3 o, x, y, z; frameOf(t, o, x, y, z); a.carryTo(fromTruck(t, sparePlace(r, a.getKind())), quaternion(y, z, cross(y, z))); tie(a, r, t, "spare");
}
/// A truck from the dealer has one, and so gets everybody's from before there were any
void giveSpare(Rig@ r, BeamClass@ t)
{
    if (@t == null || !hasFrame(t) || isKumo(r) || @spareOf(r) != null) return; ItemClass@ a = spawnItem("wheel", fromTruck(t, sparePlace(r, "wheel")), 0.f, 0.92f); if (@a != null) { paintItem(a, r.c1[S_CAB], r.c2[S_CAB], 0.2f); hangSpare(a, r, t); }
}
bool atTail(Rig@ r, vector3 l) { return l.x > r.tail() - 0.35f && l.x < r.tail() + 1.5f && abs(l.z) < 1.35f; }

/// Offers around ropes and spares, for whoever stands there
void offerTies(BeamClass@ t)
{
    if (@t == null || !hasFrame(t) || abs(t.getSpeed()) > 0.4f) return; Rig@ r = rigOf(t); vector3 l = toTruck(t, pos); string k = carriedKind();
    bool near = l.x > r.tail() - 3.4f && l.x < r.tail() + 1.5f && abs(l.z) < 2.0f;
    if (near && k == "straps") { int n = countLoad(t, false); if (n > 0) { if (dotOnLoad(t)) offer("strap", "Strap the load down (" + n + ")", 0.3f, 0.7f); else if (l.x > r.tail() - 1.6f) sideHint = "Look at the load to strap it down"; } }
    if (isKumo(r) || !atTail(r, l) || upOnLift(t)) return; vector3 at = fromTruck(t, sparePlace(r, "wheel")); if (aimOff(at) > 0.32f) return; ItemClass@ s = spareOf(r);
    if (@s == null && isWheel(k)) { Item@ it = info(carried()); offer("hang", "Hang it under the back as a spare", 0.5f, 1.2f); return; }
    if (@s == null || @carried() != null) return;
    if (tool == T_WRENCH) offer("spare", "Undo the spare (" + pct(info(s).cond) + " tread)", 0.25f, 1.6f); else sideHint = "The spare. Undo it with the wrench";
}
bool tieAction(string id, BeamClass@ t)
{
    if (id == "strap") { if (@t != null) strapLoad(t); return true; }
    if (id == "unstrap") { if (@t != null) unstrapLoad(t); return true; }
    if (id == "hang") { ItemClass@ c = carried(); if (@c != null && @t != null) { carryId = -1; hangSpare(c, rigOf(t), t); playFor("ratchet", 0.8f, pos + fwd * 0.5f, 0.8f); good("Hung under the back"); saveSoon(); } return true; }
    if (id == "spare")
    {
        if (@t == null) return true; Rig@ r = rigOf(t); ItemClass@ s = spareOf(r); if (@s == null) return true; untie(s); s.carryTo(fromTruck(t, vector3(r.tail() + 0.62f, 0.25f - r.rideUp(), 0.f)), s.getRotation());
        play("drop_tyre", s.getPosition(), 0.8f); tool = T_NONE; pickUp(s); say("There's your spare"); saveSoon(); return true;
    }
    return false;
}

// ---------------------------------------------------------------- jack and stands

const float J_PIVOT = 0.115f, J_ARM = 0.62f, J_CUP = 0.036f, J_LOW = 0.150f, J_HIGH = 0.745f;              // see export_items.py
const float S_LOWEST = 0.385f, S_HIGHEST = 0.685f, S_NOTCH = 0.025f;
// where the jack goes: one or two nodes, how far the metal is under them, which way the handle points
const array<string> JP_NAME = {"front crossmember", "differential", "left side of the frame", "right side of the frame"}, JP_A = {"fr_A1Rd", "ax_DB", "fr_A4Ld", "fr_A4Rd"}, JP_B = {"fr_A2Ld", "", "", ""};
const array<float> JP_BELOW = {0.21f, 0.15f, 0.f, 0.f}; const array<vector3> JP_DIR = {vector3(-1, 0, 0), vector3(1, 0, 0), vector3(0, 0, 1), vector3(0, 0, -1)};
const array<string> SP_NAME = {"left rail, front", "right rail, front", "left rail, back", "right rail, back"}, SP_A = {"fr_A3Ld", "fr_A3Rd", "fr_B0Ld", "fr_B0Rd"};

class Prop
{
    bool jack = true; Rig@ r; int slot = 0, pt = 0; float top = 0.f, floor_ = 0.f, stroke = 0.f, lean = 0.f, load = 0.f; bool down = false; vector3 dir; Ogre::SceneNode@ base, arm, cup, pole;
    string a() const { return jack ? JP_A[pt] : SP_A[pt]; }
    string b() const { return jack ? JP_B[pt] : ""; }
    float below() const { return jack ? JP_BELOW[pt] : 0.f; }
}
array<Prop@> props_;
float floorUnder(vector3 p) { return game.getSurfaceHeight(vector3(p.x, p.y + 0.15f, p.z)); }
/// The metal the pad would touch
vector3 padAt(BeamClass@ t, bool jack, int pt)
{
    string a = jack ? JP_A[pt] : SP_A[pt], b = jack ? JP_B[pt] : ""; vector3 p = nodeAt(t, a); if (b != "") p = (p + nodeAt(t, b)) * 0.5f; p.y -= jack ? JP_BELOW[pt] : 0.f; return p;
}
bool padThere(BeamClass@ t, bool jack, int pt) { return t.getNodeByName(jack ? JP_A[pt] : SP_A[pt]) >= 0; }
Prop@ propAt(Rig@ r, bool jack, int pt) { for (uint i = 0; i < props_.length(); i++) if (props_[i].r is r && props_[i].jack == jack && props_[i].pt == pt) return props_[i]; return null; }
int freeProp(Rig@ r) { for (int s = 0; s < 8; s++) { bool used = false; for (uint i = 0; i < props_.length(); i++) if (props_[i].r is r && props_[i].slot == s) used = true; if (!used) return s; } return -1; }
void hideNode(Ogre::SceneNode@ n) { if (@n != null) n.setVisible(false); }
void dropProp(uint i, bool asItem)
{
    Prop@ p = props_[i]; BeamClass@ t = actorById(p.r.id); vector3 at = @p.base != null ? p.base.getPosition() : pos; if (@t != null) t.clearProp(p.slot);
    hideNode(p.base); hideNode(p.arm); hideNode(p.cup); hideNode(p.pole); props_.removeAt(i);
    if (asItem) { at.y = floorUnder(at + vector3(0, 0.2f, 0)) + 0.01f; spawnItem(p.jack ? "floor_jack" : "jack_stand", at + p.dir * (p.jack ? 0.25f : 0.f), atan2(-p.dir.z, p.dir.x) * 57.29578f); }
}
void forgetProps() { while (props_.length() > 0) dropProp(0, false); creep = false; @creepNode = null; }
/// A jack or a stand under this point, its pad `top` above the floor
Prop@ setPropUnder(Rig@ r, BeamClass@ t, bool jack, int pt, float top)
{
    int s = freeProp(r); if (s < 0) return null; vector3 at = padAt(t, jack, pt), o, x, y, z; frameOf(t, o, x, y, z);
    Prop p; p.jack = jack; @p.r = r; p.slot = s; p.pt = pt; p.floor_ = floorUnder(at); p.top = top; p.dir = jack ? x * JP_DIR[pt].x + z * JP_DIR[pt].z : x; p.dir.y = 0.f; p.dir = p.dir.normalisedCopy();
    @p.base = spawnProp(jack ? "rigit_jack_base.mesh" : "rigit_stand_base.mesh", at, 0.f); @p.cup = spawnProp(jack ? "rigit_jack_saddle.mesh" : "rigit_stand_post.mesh", at, 0.f);
    if (jack) { @p.arm = spawnProp("rigit_jack_arm.mesh", at, 0.f); @p.pole = spawnProp("rigit_jack_pole.mesh", at, 0.f); }
    t.setProp(s, p.a(), p.b(), p.floor_ + top, p.below(), jack ? 0.06f : 0.65f); props_.insertLast(p); showProp(p, t); return p;
}
vector3 pivotOf(Prop@ p, BeamClass@ t)
{
    vector3 at = t.getPropAt(p.slot); at.y = p.floor_; float rise = clamp((p.top - J_CUP - J_PIVOT) / J_ARM, -0.2f, 0.995f); return at + p.dir * (J_ARM * sqrt(1.f - rise * rise));
}
vector3 poleEnd(Prop@ p, BeamClass@ t) { float a = 0.80f + p.lean; return pivotOf(p, t) + vector3(0, 0.14f + 0.98f * sin(a), 0) + p.dir * (0.14f + 0.98f * cos(a)); }
void showProp(Prop@ p, BeamClass@ t)
{
    vector3 at = t.getPropAt(p.slot); at.y = p.floor_; quaternion q = yawQ(atan2(-p.dir.z, p.dir.x) * 57.29578f);
    if (!p.jack) { p.base.setPosition(at); p.base.setOrientation(q); p.cup.setPosition(at + vector3(0, p.top, 0)); p.cup.setOrientation(q); return; }
    float rise = clamp((p.top - J_CUP - J_PIVOT) / J_ARM, -0.2f, 0.995f); vector3 v = pivotOf(p, t);
    p.base.setPosition(v); p.base.setOrientation(q); p.arm.setPosition(v + vector3(0, J_PIVOT, 0)); p.arm.setOrientation(q * quaternion(radian(-atan2(rise, sqrt(1.f - rise * rise))), vector3(0, 0, 1)));
    p.cup.setPosition(at + vector3(0, p.top - J_CUP, 0)); p.cup.setOrientation(q); p.pole.setPosition(v + p.dir * 0.14f + vector3(0, 0.14f, 0)); p.pole.setOrientation(q * quaternion(radian(0.80f + p.lean), vector3(0, 0, 1)));
}
/// Newtons on it
float loadOn(Prop@ p) { if (coopOn && !game.coopIsMine(keyOf(p.r))) return p.load; BeamClass@ t = actorById(p.r.id); return @t == null ? 0.f : t.getPropLoad(p.slot); }
int standsUnder(Rig@ r) { int n = 0; for (uint i = 0; i < props_.length(); i++) if (props_[i].r is r && !props_[i].jack && loadOn(props_[i]) > 400.f) n++; return n; }
bool jackUnder(Rig@ r) { for (uint i = 0; i < props_.length(); i++) if (props_[i].r is r && props_[i].jack && loadOn(props_[i]) > 400.f) return true; return false; }
bool proppedUp(Rig@ r) { for (uint i = 0; i < props_.length(); i++) if (props_[i].r is r) return true; return false; }

/// With a jack or a stand in your hands, next to a truck
void offerProp(BeamClass@ t)
{
    string k = carriedKind(); bool jack = k == "floor_jack"; if ((!jack && k != "jack_stand") || @t == null || !hasFrame(t) || abs(t.getSpeed()) > 0.2f || upOnLift(t) || raised(t)) return;
    Rig@ r = rigOf(t); int best = -1; float bs = 0.42f; int n = jack ? int(JP_A.length()) : int(SP_A.length());
    for (int i = 0; i < n; i++)
    {
        if (!padThere(t, jack, i) || @propAt(r, jack, i) != null) continue; vector3 p = padAt(t, jack, i), from = pos - p; from.y = 0; if (from.length() > 2.7f) continue;
        if (jack) { vector3 o, x, y, z; frameOf(t, o, x, y, z); vector3 d = x * JP_DIR[i].x + z * JP_DIR[i].z; if (from.normalisedCopy().dotProduct(d) < 0.45f) continue; }
        float off = aimOff(p); if (off < bs) { bs = off; best = i; }
    }
    if (best < 0) { if (flat(pos, t.getVehiclePosition()) < 3.6f && sideHint == "") sideHint = jack ? "Goes under the front crossmember, the differential or the side of the frame" : "Goes under the frame rail, behind a front wheel or ahead of a rear one"; return; }
    vector3 p = padAt(t, jack, best); float room = p.y - floorUnder(p);
    if (jack) { if (room < J_LOW) sideHint = "Too low for the jack"; else offer("jack:" + best, "Set the jack under the " + JP_NAME[best], 0.4f); return; }
    if (room < S_LOWEST + 0.006f) sideHint = "Jack it up " + inches(S_LOWEST + 0.02f - room) + " more, then a stand fits under the rail"; else offer("stand:" + best, "Set the stand under the " + SP_NAME[best], 0.4f);
}
string inches(float m) { int n = int(m * 39.37f + 0.99f); return n <= 1 ? "an inch" : n + " inches"; }
bool jackAction(string id, BeamClass@ t)
{
    if (id == "creep") { lieDown(t); return true; }
    bool jack = id.findFirst("jack:") == 0; if (jack || id.findFirst("stand:") == 0)
    {
        ItemClass@ c = carried(); if (@c == null || @t == null) return true; int pt = parseInt(id.substr(jack ? 5 : 6)); vector3 p = padAt(t, jack, pt); float room = p.y - floorUnder(p);
        float top = jack ? J_LOW : S_LOWEST + S_NOTCH * floor((min(room - 0.004f, S_HIGHEST) - S_LOWEST) / S_NOTCH); if (@setPropUnder(rigOf(t), t, jack, pt, top) == null) return true;
        destroyCarried(); t.setParkingBrake(true); play("drop_metal", p, 0.7f); say(jack ? "Hold E at the handle to pump, G to let it down" : "Now let the jack down until the truck sits on it"); saveSoon(); return true;
    }
    if (id.findFirst("prop:") == 0) { uint i = parseInt(id.substr(5)); if (i < props_.length()) { bool j = props_[i].jack; dropProp(i, true); play("pick", pos); if (carryId < 0) for (int n = int(things.length()) - 1; n >= 0; n--) if (things[n].getKind() == (j ? "floor_jack" : "jack_stand") && flat(things[n].getPosition(), pos) < 3.f) { pickUp(things[n]); break; } saveSoon(); } return true; }
    return false;
}
/// Every frame. On foot, at the handle of a jack: E pumps, G lets it down
bool pumping = false;
void jackFrame(float dt)
{
    tieFrame(dt); pumping = false; Prop@ mine = null; int mineAt = -1; float bd = 1.6f;
    for (uint i = 0; i < props_.length(); i++)
    {
        Prop@ p = props_[i]; BeamClass@ t = actorById(p.r.id);
        if (@t == null || !hasFrame(t))
        {
            Ride@ q = null; for (uint k = 0; k < fleet.length(); k++) if (fleet[k].r is p.r) @q = fleet[k]; if (@q == null || q.id >= 0) { dropProp(i, true); i--; continue; }
            q.props = propsText(q.r); for (int k = int(props_.length()) - 1; k >= 0; k--) if (props_[k].r is q.r) dropProp(k, false); break;       // it isn't in the world here now, and stands on them again when it is
        }
        if (coopOn && !game.coopIsMine(keyOf(p.r))) { if (t.getNodeByName(p.a()) < 0) continue; }
        else if (t.isPropGone(p.slot) || t.getNodeByName(p.a()) < 0) { bool stood = !p.jack; dropProp(i, true); i--; play("drop_metal", pos, 0.9f); bad(stood ? "The truck slid off the jack stand" : "The truck slid off the jack"); saveSoon(); continue; }
        t.setProp(p.slot, p.a(), p.b(), p.floor_ + p.top, p.below(), p.jack ? 0.06f : 0.65f); showProp(p, t);
        if (@me != null || creep || carryId >= 0 || (tool != T_NONE && tool != T_WRENCH)) continue;
        if (p.jack) { float d = flat(pos, poleEnd(p, t)); if (d < bd && (on(poleEnd(p, t), 0.30f) || on(pivotOf(p, t), 0.35f))) { bd = d; @mine = p; mineAt = i; } }
        else if (offHold <= 0.f || offDist > 0.5f) { vector3 at = t.getPropAt(p.slot); at.y = p.floor_ + p.top * 0.6f; if (flat(pos, at) < 1.9f && aimOff(at) < 0.22f) { if (loadOn(p) > 150.f) { if (sideHint == "") sideHint = "It carries the truck. Take the weight off with the jack first"; } else offer("prop:" + i, "Take the jack stand", 0.2f); } }
    }
    if (@mine == null) return; BeamClass@ t = actorById(mine.r.id); float load = loadOn(mine); bool up = inputs.isKeyDown(KC_E) && offId.findFirst("off:") != 0 && offId.findFirst("fit:") != 0, down = inputs.isKeyDown(KC_G) && !up; bool low = mine.top <= J_LOW + 0.002f;
    offId = ""; offText = "";
    if (up)
    {
        eSpent = true; float was = mine.stroke; mine.stroke += dt / 0.62f; float s = mine.stroke - floor(mine.stroke), swing = s < 0.5f ? 1.f - 2.f * s : 2.f * s - 1.f; mine.lean = 0.52f * (swing - 0.5f); pumping = true;
        if (floor(was) != floor(mine.stroke)) play("jack", pivotOf(mine, t), load > 400.f ? 0.8f : 0.45f);
        if (s < 0.5f) { mine.top += (load > 250.f ? 0.058f : 0.24f) * dt; if (mine.top > J_HIGH) mine.top = J_HIGH; }
    }
    else if (down && !low) { mine.top = max(J_LOW, mine.top - (load > 250.f ? 0.10f : 0.32f) * dt); mine.lean += (0.30f - mine.lean) * clamp(dt * 8.f, 0.f, 1.f); playLoop("air", pivotOf(mine, t), 0.16f); pumping = true; }
    else mine.lean += (0.f - mine.lean) * clamp(dt * 6.f, 0.f, 1.f);
    if (pumping && bd > 0.95f) { vector3 go = poleEnd(mine, t) - pos; go.y = 0.f; game.setPersonPosition(pos + go * (min(bd - 0.95f, dt * 0.9f) / max(0.01f, go.length()))); }      // it rolls away under the truck as the arm goes up: walk after it
    if (pumping) { vector3 e = poleEnd(mine, t), s = cross(vector3(0, 1, 0), mine.dir); game.personReach(0, e - s * 0.03f - mine.dir * 0.06f, e + s * 0.03f - mine.dir * 0.16f, 3); }
    if (low && load < 100.f) { offId = ""; offText = ""; sideHint = "Hold E: pump up    G: take the jack"; if (inputs.isKeyDown(KC_G) && !gWas) { jackAction("prop:" + mineAt, t); gWas = true; return; } }
    else sideHint = "E: pump    G: let it down    " + formatFloat((mine.top) * 39.37f, "", 0, 1) + " in" + (load > 400.f ? "    " + thousand(int(load * 0.2248f)) + " lb" : "");
    gWas = inputs.isKeyDown(KC_G);
}
bool gWas = false;

// ---------------------------------------------------------------- the creeper: on your back, under the truck

bool creep = false; vector3 creepDir, creepOk; Ogre::SceneNode@ creepNode = null;
const float CREEP_ROOM = 0.40f;
/// The lowest part of a truck over this spot, above the floor. 9 = nothing there
float roomOver(BeamClass@ t, vector3 p)
{
    if (@t == null || !hasFrame(t)) return 9.f; Rig@ r = rigOf(t); vector3 l = toTruck(t, p); if (l.x < -0.95f || l.x > r.tail() + 0.1f || abs(l.z) > 0.95f) return 9.f;
    vector3 q = fromTruck(t, vector3(l.x, l.x < 0.45f || l.x > r.tail() - 1.6f ? 0.43f : 0.305f, l.z)); return q.y - floorUnder(vector3(p.x, pos.y, p.z));
}
void offerCreep(BeamClass@ t)
{
    if (carriedKind() != "creeper" || @t == null || !hasFrame(t) || upOnLift(t) || abs(t.getSpeed()) > 0.2f) return; vector3 l = toTruck(t, pos); if (l.x < -2.8f || l.x > rigOf(t).tail() + 2.f || abs(l.z) > 2.8f || underTruck(rigOf(t), l, 0.f)) return;
    if (hitTruck(t, vector3(-0.9f, 0.f, -1.0f), vector3(rigOf(t).tail(), 1.2f, 1.0f)) < 0.f) return; offer("creep", "Lie down on the creeper", 0.6f);
}
void lieDown(BeamClass@ t)
{
    ItemClass@ c = carried(); if (@c == null || c.getKind() != "creeper") return; destroyCarried(); creep = true; creepDir = fwd; creepOk = pos; tool = T_WRENCH; game.setPersonProne(true);
    @creepNode = spawnProp("rigit_creeper.mesh", pos, 0.f); play("bed_down", pos, 0.35f); say("W A S D: roll    Space: get up");
}
void getUp()
{
    BeamClass@ t = workTruck(); for (uint i = 0; i < actors.length(); i++) if (roomOver(actors[i], pos) < 2.f) { bad("Roll out from under it first"); return; }
    creep = false; game.setPersonProne(false); game.setPersonLying(false, pos, quaternion(1, 0, 0, 0)); hideNode(creepNode); @creepNode = null; spawnItem("creeper", pos + creepDir * 0.1f + vector3(0, 0.02f, 0), atan2(-creepDir.z, creepDir.x) * 57.29578f + 180.f); game.setPersonPosition(pos - creepDir * 0.35f); play("step_metal_1", pos, 0.4f);
}
bool spaceWas = false;
void creepFrame(float dt)
{
    if (!creep) return; if (@me != null) { creep = false; game.setPersonProne(false); hideNode(creepNode); @creepNode = null; return; }
    // metal overhead and wheels are in the way
    bool stuck = false; for (uint i = 0; i < actors.length(); i++) { BeamClass@ t = actors[i]; if (!hasFrame(t) || flat(t.getVehiclePosition(), pos) > 6.f) continue; if (roomOver(t, pos) < CREEP_ROOM) stuck = true; for (int w = 0; w < t.getWheelCount(); w++) { vector3 c = t.getWheelCentre(w); if (!t.isWheelRemoved(w) && flat(c, pos) < 0.42f && c.y - pos.y < 0.75f) stuck = true; } }
    if (stuck && flat(pos, creepOk) < 1.5f) { game.setPersonPosition(creepOk); pos = creepOk; if (sideHint == "") sideHint = "No room to roll in there. Raise it with the jack and set it on stands"; } else creepOk = pos;
    game.setPersonPace(0.30f); vector3 up(0, 1, 0), feet = pos - creepDir * 1.62f + vector3(0, 0.20f, 0); game.setPersonLying(true, feet, quaternion(up, creepDir, cross(up, creepDir)));
    float yaw = atan2(creepDir.z, -creepDir.x) * 57.29578f; if (@creepNode != null) { creepNode.setPosition(pos + creepDir * 0.16f + cross(up, creepDir) * -0.185f); creepNode.setOrientation(yawQ(yaw)); creepNode.setVisible(true); }
    if (inputs.isKeyDown(KC_W) || inputs.isKeyDown(KC_A) || inputs.isKeyDown(KC_S) || inputs.isKeyDown(KC_D)) playLoop("ratchet", pos, 0.05f);
    bool space = inputs.isKeyDown(KC_SPACE); if (space && !spaceWas) getUp(); spaceWas = space;
}
/// Lying down you reach what lies on the floor next to you, and what comes off goes there, out from under the truck
void offerItemsLying() { if (@theDrop != null) theDrop.offers(workTruck()); }
void dropAside(BeamClass@ t)
{
    ItemClass@ c = carried(); if (@c == null) return; vector3 h = c.getHalfSize(), p = pos - creepDir * 0.6f; if (@t != null && hasFrame(t)) { vector3 l = toTruck(t, pos); p = fromTruck(t, vector3(clamp(l.x, -0.6f, rigOf(t).tail()), 0.f, (l.z >= 0.f ? 1.f : -1.f) * (1.35f + h.z))); }
    p.y = floorUnder(vector3(p.x, pos.y + 0.3f, p.z)) + h.y + 0.02f; carryId = -1; c.carryTo(p, yawQ(-rot * 57.29578f)); play(dropSound(c.getKind()), p, 0.6f);
}
/// Can you get at the underside of it now? "" or what is missing
string underProblem(Rig@ r, BeamClass@ t)
{
    int n = standsUnder(r); if (n >= 2) return ""; return n > 0 || jackUnder(r) ? "Two jack stands under it" : "Truck raised";      // on stands you get at it from the side too, a creeper only makes it easier to reach the middle
}

// ---- in the save

void saveProps(LocalStorageClass@ d)
{
    int n = 0; for (uint i = 0; i < props_.length(); i++) { Prop@ p = props_[i]; if (!(p.r is rig)) continue; d.setInt("prop" + n, (p.jack ? 100 : 0) + p.pt); d.setFloat("prop" + n + "h", p.top); n++; }
    d.setInt("props", n);
}
/// What is under one of them, as text; "-" if nothing
string propsText(Rig@ r)
{
    string s = ""; for (uint i = 0; i < props_.length(); i++) { Prop@ p = props_[i]; if (p.r is r) s += (s == "" ? "" : ";") + (p.jack ? 100 + p.pt : p.pt) + " " + num(p.top) + " " + num(p.floor_) + " " + num(p.dir.x) + " " + num(p.dir.z); } return s == "" ? "-" : s;
}
/// Under it goes what the text says, and nothing else. up: it was put down on its wheels a moment ago
void applyProps(Rig@ r, BeamClass@ t, string s, bool up)
{
    array<string>@ l = s == "" || s == "-" ? array<string>() : s.split(";"); array<int> have; float more = 0.f;
    for (uint i = 0; i < l.length(); i++) { array<string>@ f = l[i].split(" "); int v = parseInt(f[0]); have.insertLast(v); if (up && f.length() > 2 && padThere(t, v >= 100, v % 100)) more = max(more, float(parseFloat(f[1]) + parseFloat(f[2])) - padAt(t, v >= 100, v % 100).y); }
    for (int i = int(props_.length()) - 1; i >= 0; i--) if (props_[i].r is r && have.find(props_[i].jack ? 100 + props_[i].pt : props_[i].pt) < 0) dropProp(i, false);
    if (more > 0.f && more < 0.9f) t.carryTo(t.getVehiclePosition() + vector3(0, more + 0.01f, 0), quaternion(1, 0, 0, 0));
    for (uint i = 0; i < l.length(); i++)
    {
        array<string>@ f = l[i].split(" "); if (f.length() < 5) continue; int v = have[i]; bool jack = v >= 100; int pt = v % 100; if (!padThere(t, jack, pt)) continue; Prop@ p = propAt(r, jack, pt); float top = parseFloat(f[1]); if (@p == null) @p = setPropUnder(r, t, jack, pt, top); if (@p == null) continue;
        if (jack && abs(p.top - top) > 0.002f) { p.stroke += abs(p.top - top) * 9.f; float k = p.stroke - floor(p.stroke); p.lean = 0.52f * ((k < 0.5f ? 1.f - 2.f * k : 2.f * k - 1.f) - 0.5f); } p.top = top; p.floor_ = parseFloat(f[2]); p.dir = vector3(parseFloat(f[3]), 0, parseFloat(f[4]));
    }
}
string loadsText(Rig@ r) { string s = "-"; for (uint i = 0; i < props_.length(); i++) if (props_[i].r is r) s += " " + (props_[i].jack ? 100 + props_[i].pt : props_[i].pt) + ":" + int(loadOn(props_[i]) / 200.f) * 200; return s; }
void readLoads(Rig@ r, string s) { array<string>@ a = s.split(" "); for (uint i = 1; i < a.length(); i++) { array<string>@ f = a[i].split(":"); if (f.length() < 2) continue; int v = parseInt(f[0]); Prop@ p = propAt(r, v >= 100, v % 100); if (@p != null) p.load = parseFloat(f[1]); } }
/// The truck stands where it stood: under it goes what was under it
void loadProps(LocalStorageClass@ d, BeamClass@ t)
{
    forgetProps(); if (@t == null || !d.exists("props")) return; int n = d.getInt("props"); if (n <= 0 || n > 8) return; float up = 0.f;
    for (int i = 0; i < n; i++) { int v = d.getInt("prop" + i); bool jack = v >= 100; int pt = v % 100; if (!padThere(t, jack, pt)) continue; vector3 at = padAt(t, jack, pt); float more = floorUnder(at + vector3(0, 0.3f, 0)) + d.getFloat("prop" + i + "h") - at.y; if (more > up) up = more; }
    if (up > 0.f && up < 0.9f) t.carryTo(t.getVehiclePosition() + vector3(0, up + 0.01f, 0), quaternion(1, 0, 0, 0));
    for (int i = 0; i < n; i++) { int v = d.getInt("prop" + i); setPropUnder(rig, t, v >= 100, v % 100, d.getFloat("prop" + i + "h")); }
}
