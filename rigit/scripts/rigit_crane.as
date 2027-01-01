// Rig It: the hoist on wheels that every junk yard has. Push it up to a wreck and the heavy parts come off onto its hook; push it to your truck and let them
// down into the bed, or onto a trailer. It belongs to the yard and stays there. Included by rigit_list_home.as. The model: tools/build_crane.py
//
// Empty it is a thing you push like the engine stand (carryId is the hoist itself). With a load, carryId is the load, and the hoist follows you underneath:
// so everything that asks what you have in your hands works as it does with the hoist in the garage.
const string CRANE = "yard_hoist"; YardHoist@ theCrane = null;
const vector3 CR_SIZE(1.60f, 1.51f, 0.80f), CR_PIN(0.57f, 1.42f, 0.f);      // the pin of the boom, from the middle of the hoist on the floor
const float CR_BOOM = 1.38f, CR_AHEAD = 1.28f, CR_LEAVE = 12.f;
/// Close enough to this truck to take something heavy off it?
bool craneBy(BeamClass@ t) { ItemClass@ c = @theCrane == null ? null : theCrane.it(); return @c != null && @t != null && flat(c.getPosition(), fromTruck(t, vector3(1.8f, 0, 0))) < 5.6f; }

class YardHoist : Feature
{
    int id_ = -1, hung = -1, letting = -1; float yaw_ = 0.f, up = 0.f, took = 9.f, let = 0.f; vector3 from_, to_; quaternion turnFrom, turnTo; string toWhat = ""; bool made = false; Ogre::SceneNode@ boom, ram, chain;
    YardHoist() { id = "crane"; @theCrane = this; }
    void begin() override { if (!made) { made = true; } game.defineItem(CRANE, "rigit_crane.mesh", CR_SIZE, 0, 110); }
    void leave() override { id_ = hung = letting = -1; @boom = null; @ram = null; @chain = null; resting.resize(0); up = 0.f; took = 9.f; }
    /// The one in this yard. In co-op it may be the other player's game that put it there
    ItemClass@ it() { ItemClass@ c = id_ < 0 ? null : itemById(id_); if (@c != null) return c; id_ = -1; return null; }
    bool holds(ItemClass@ a) { return @a != null && hung >= 0 && a.getId() == hung && @it() != null; }
    bool busyWith(ItemClass@ a) { return letting >= 0 && (a.getId() == letting || a.getId() == id_); }
    bool near_(ItemClass@ a) { ItemClass@ c = it(); return @c != null && letting < 0 && hung < 0 && flat(c.getPosition(), a.getPosition()) < 4.6f; }
    vector3 base(ItemClass@ c) { return c.getPosition() - vector3(0, c.getHalfSize().y, 0); }
    vector3 pin(ItemClass@ c) { return base(c) + yawV(yaw_, CR_PIN.x, 0.f) + vector3(0, CR_PIN.y, 0); }
    vector3 hookAt(ItemClass@ c) { return pin(c) + yawV(yaw_, -CR_BOOM * cos(up), 0.f) + vector3(0, CR_BOOM * sin(up), 0); }

    // ---- where it may go
    bool own() { ItemClass@ c = id_ < 0 ? null : itemById(id_); return @c != null && c.getKind() == MYHOIST; }      // yours goes wherever you push it
    bool allowed(vector3 p)
    {
        if (own()) return true;
        if (@theYard == null || theYard.at < 0) return false; vector3 l = theYard.inLot(p); if (l.x > YARD_DEEP - 1.1f || l.x < -CR_LEAVE || abs(l.z) > YARD_HALF + (l.x < 0.f ? 0.f : -1.1f)) return false;
        if (abs(l.x - 17.9f) < 2.6f && l.z > -7.0f) return false;      // the shells between the gate and the wrecks
        return l.x > 1.0f || l.x < -1.0f || abs(l.z) < 2.6f;      // the gate
    }
    /// Its legs go under a truck, its mast doesn't
    bool blocked(vector3 mast) { for (uint i = 0; i < actors.length(); i++) { BeamClass@ t = actors[i]; if (!hasFrame(t) || flat(t.getVehiclePosition(), mast) > 9.f) continue; if (offBody(rigOf(t), t, mast) < 0.14f) return true; } return false; }
    void move(ItemClass@ c)
    {
        float yawWant = -rot * 57.29578f + 180.f, dy = yawWant - yaw_; while (dy > 180.f) dy -= 360.f; while (dy < -180.f) dy += 360.f; yaw_ += clamp(dy, -frameTime * 110.f, frameTime * 110.f);
        vector3 h = c.getHalfSize(), p = c.getPosition(), want = pos - yawV(yaw_, CR_AHEAD, 0.f), d(want.x - p.x, 0, want.z - p.z); float len = d.length(), go = frameTime * (hung >= 0 ? 4.2f : 6.f); vector3 to = p + (len > go ? d * (go / len) : d);
        to.y = game.getSurfaceHeight(vector3(to.x, pos.y + 0.35f, to.z)) + h.y + 0.004f; if (abs(to.y - h.y - pos.y) > 0.6f) to.y = p.y; vector3 mast = yawV(yaw_, CR_PIN.x, 0.f);
        if ((!allowed(to) && allowed(p)) || (blocked(to + mast) && !blocked(p + mast))) to = vector3(p.x, p.y, p.z);
        if (len > 0.03f) playLoop("ratchet", to, 0.10f); c.carryTo(to, yawQ(yaw_)); if (flat(to, pos) > 3.4f) { say(allowed(want) ? "The hoist is stuck there" : "The hoist stays at the yard"); putDown(); }
    }
    void push(ItemClass@ c) { if (id_ != c.getId()) id_ = c.getId(); if (carryId == id_ && !pushing) { pushing = true; yaw_ = standYaw; } hung = -1; move(c); lift(0.f); show(c, 0.f); }
    bool pushing = false;
    void lift(float want) { up += clamp(want - up, -frameTime * 0.55f, frameTime * 0.55f); }

    // ---- the load
    void hook(ItemClass@ a) { hung = a.getId(); took = 0.f; from_ = a.getPosition(); turnFrom = a.getRotation(); letting = -1; say("On the hook. Push it to your truck and let it down into the bed", 4.f); }
    /// Long side across, so that it hangs clear of the mast
    quaternion hang(ItemClass@ a) { vector3 h = a.getHalfSize(); return yawQ(yaw_ + (h.x > h.z ? 90.f : 0.f)); }
    float deep(ItemClass@ a) { vector3 h = a.getHalfSize(); return min(h.x, h.z); }
    vector3 hangAt(ItemClass@ c, ItemClass@ a) { vector3 h = hookAt(c), m = pin(c); float r = flat(h, m), need = deep(a) + 0.16f; if (r < need) h = vector3(m.x, h.y, m.z) + yawV(yaw_, -need, 0.f); return h; }
    void carry(ItemClass@ a)
    {
        ItemClass@ c = it(); if (@c == null) { hung = -1; return; } move(c); if (hung < 0) return; took += frameTime; vector3 h = a.getHalfSize(), k = hangAt(c, a); float floor_ = base(c).y, clear = 0.30f;
        for (uint i = 0; i < actors.length(); i++) { BeamClass@ t = actors[i]; if (hasFrame(t) && flat(t.getVehiclePosition(), k) < 9.f && offBody(rigOf(t), t, k) < deep(a) + 0.35f) clear = max(clear, railTop(t) - floor_ + 0.10f); else if ((isTrailer(t) || isHaul(t)) && onTrailer(t, k)) clear = max(clear, nodeAt(t, "tl_e2R").y - floor_ + 0.22f); }
        float s = clamp((clear + 2.f * h.y + topOver(info(a).eng) + 0.24f - CR_PIN.y) / CR_BOOM, -0.55f, 0.90f); lift(asin(s)); k = hangAt(c, a); vector3 at(k.x, hookAt(c).y - 0.24f - topOver(info(a).eng) - h.y, k.z); if (at.y - h.y < floor_ + 0.04f) at.y = floor_ + 0.04f + h.y;
        float f = clamp(took / 1.6f, 0.f, 1.f); f = f * f * (3.f - 2.f * f); if (f < 1.f) at = vector3(from_.x + (at.x - from_.x) * f * f, from_.y + (at.y - from_.y) * min(1.f, f * 1.8f), from_.z + (at.z - from_.z) * f * f); a.carryTo(at, turnBetween(turnFrom, hang(a), f)); hoistAt = at; hoistYaw = yaw_; show(c, max(0.05f, hookAt(c).y - 0.12f - (at.y + h.y + topOver(info(a).eng))));
    }
    quaternion turnBetween(quaternion a, quaternion b, float f) { float d = a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z, s = d < 0.f ? -1.f : 1.f; quaternion q(a.w + (b.w * s - a.w) * f, a.x + (b.x * s - a.x) * f, a.y + (b.y * s - a.y) * f, a.z + (b.z * s - a.z) * f); q.normalise(); return q; }
    /// The top of the bed's sides, or of the fenders
    float railTop(BeamClass@ t) { vector3 b = rigOf(t).bedSize(); return b.x > 0.f && !closedBody(rigOf(t).kind[S_CAB]) ? fromTruck(t, vector3(rigOf(t).tail() - b.x * 0.5f, b.y + 0.52f, 0)).y : nodeAt(t, "fr_A4Rd").y + 0.75f; }
    bool onTrailer(BeamClass@ t, vector3 w) { return flat(w, nodeAt(t, "tl_e2R")) < 4.4f && flat(w, nodeAt(t, "tl_e2L")) < 4.4f; }
    /// A truck of yours with its bed under the hook
    BeamClass@ bedUnder(vector3 k) { for (uint i = 0; i < actors.length(); i++) { BeamClass@ t = actors[i]; if (!hasFrame(t) || yardRig(rigOf(t)) || tradeLocks(rigOf(t))) continue; vector3 l = toTruck(t, k), b = rigOf(t).bedSize(); if (b.x > 0.f && !closedBody(rigOf(t).kind[S_CAB]) && l.x > rigOf(t).tail() - b.x - 0.1f && l.x < rigOf(t).tail() + 0.35f && abs(l.z) < b.z + 0.15f) return t; } return null; }
    BeamClass@ trailerUnder(vector3 k) { for (uint i = 0; i < actors.length(); i++) if ((isTrailer(actors[i]) || isHaul(actors[i])) && onTrailer(actors[i], k)) return actors[i]; return null; }
    string word(ItemClass@ a)
    {
        ItemClass@ c = it(); string n = itemTitle(info(a).kind); if (@c == null) return "Put down the " + n; vector3 k = hangAt(c, a), w; quaternion q; BeamClass@ t = bedUnder(k);
        if (@t != null) { if (heavySpot(t, a, w, q)) return "Let the " + n + " down into the bed"; if (sideHint == "") sideHint = "It doesn't fit in this bed"; return "Let the " + n + " down"; } if (@trailerUnder(k) != null) return "Let the " + n + " down onto the trailer"; if (sideHint == "") sideHint = "Push the hook over the bed of your truck"; return "Let the " + n + " down here";
    }
    void lower(ItemClass@ a)
    {
        ItemClass@ c = it(); vector3 k = hangAt(c, a), h = a.getHalfSize(), w; quaternion q; BeamClass@ t = bedUnder(k); if (took < 1.5f) return; turnTo = a.getRotation();
        if (@t != null) { if (!heavySpot(t, a, w, q)) { bad("The " + itemTitle(info(a).kind) + " doesn't fit in there"); return; } to_ = w; turnTo = q; t.setParkingBrake(true); toWhat = "The " + itemTitle(info(a).kind) + " is on the truck. The hoist in your garage gets it out again"; }
        else
        {
            BeamClass@ r = trailerUnder(k); if (@r != null) { to_ = vector3(k.x, nodeAt(r, "tl_e2R").y + h.y + 0.05f, k.z); toWhat = "The " + itemTitle(info(a).kind) + " is on the trailer"; }
            else { for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i]) && flat(actors[i].getVehiclePosition(), k) < 9.f && offBody(rigOf(actors[i]), actors[i], k) < deep(a) + 0.05f) { bad("Swing it clear of the truck first"); return; } to_ = vector3(k.x, game.getSurfaceHeight(vector3(k.x, base(c).y + 0.3f, k.z)) + h.y + 0.02f, k.z); toWhat = ""; }
        }
        from_ = a.getPosition(); turnFrom = a.getRotation(); letting = a.getId(); let = 0.f; hung = -1; carryId = -1; pushing = false; playFor("ratchet", 1.3f, from_, 0.5f);
    }
    /// The one that is meant: yours if you have one here, else the yard's
    ItemClass@ nearest(bool yard) { ItemClass@ best = null; float d = 26.f; for (uint i = 0; i < things.length(); i++) { string k = things[i].getKind(); if (k != MYHOIST && !(yard && k == CRANE)) continue; float e = flat(things[i].getPosition(), pos) + (things[i].getId() == id_ ? -1.5f : 0.f); if (e < d) { d = e; @best = things[i]; } } return best; }
    /// The other hoists around: their boom lies down
    array<Ogre::SceneNode@> resting; float tRest = 0.f;
    void restingFrame()
    {
        tRest -= frameTime; if (tRest > 0.f) return; tRest = 0.2f; uint n = 0; for (uint i = 0; i < things.length() && n < 6; i++)
        {
            ItemClass@ a = things[i]; string k = a.getKind(); if ((k != MYHOIST && k != CRANE) || a.getId() == id_ || flat(a.getPosition(), pos) > 90.f) continue; if (resting.length() <= n) { Ogre::SceneNode@ q = spawnProp("rigit_hoist_boom.mesh", pos, 0); if (@q == null) return; resting.insertLast(q); }
            resting[n].setPosition(a.getPosition() + a.getRotation() * vector3(CR_PIN.x, CR_PIN.y - a.getHalfSize().y, 0)); resting[n].setOrientation(a.getRotation()); resting[n].setVisible(true); n++;
        }
        for (uint i = n; i < resting.length(); i++) resting[i].setVisible(false);
    }
    float here_ = 0.f, tTidy = 3.f;
    /// The host's: a hoist that nobody is with any more goes, whoever has put it there. A second one in the same yard too
    void tidy(float dt)
    {
        if (coopGuest) return; tTidy -= dt; if (tTidy > 0.f) return; tTidy = 2.f; array<vector3> has; for (int i = int(things.length()) - 1; i >= 0; i--) { ItemClass@ a = things[i]; if (a.getKind() != CRANE) continue; vector3 p = a.getPosition(); bool twice = false; for (uint k = 0; k < has.length(); k++) if (flat(has[k], p) < 60.f && a.getId() != id_ && a.getId() != carryId) twice = true; if (twice || (flat(p, pos) > 250.f && (!coopOn || coopFlat(p) > 250.f))) { if (id_ == a.getId()) { id_ = -1; hide(); } dropItem(a.getId()); } else has.insertLast(p); }
    }
    // ---- every frame
    void frame(float dt) override
    {
        ItemClass@ c = it(); bool yard = @theYard != null && theYard.at >= 0;
        tidy(dt); here_ = yard ? here_ + dt : 0.f; restingFrame(); if (hung < 0 && letting < 0 && (id_ < 0 || carryId != id_)) { ItemClass@ n = nearest(yard); if (@n == null) { if (own()) { id_ = -1; hide(); } } else if (n.getId() != id_) { id_ = n.getId(); up = 0.f; vector3 x = n.getRotation() * vector3(1, 0, 0); yaw_ = atan2(-x.z, x.x) * 57.29578f; } @c = it(); }
        if (!yard && !own()) { if (id_ >= 0) { if (carryId == id_ || holds(carried())) carryId = -1; id_ = hung = letting = -1; hide(); } return; }
        if (@c == null)
        {
            hung = -1; vector3 p = theYard.lot(23.0f, -0.6f); for (uint i = 0; i < things.length() && id_ < 0; i++) if (things[i].getKind() == CRANE && flat(things[i].getPosition(), p) < 60.f) id_ = things[i].getId(); @c = it();
            if (@c == null) { hide(); if (coopGuest && here_ < 4.f) return; yaw_ = theYard.yaw + 180.f; @c = spawnItem(CRANE, p + vector3(0, 0.02f, 0), yaw_); if (@c == null) return; id_ = c.getId(); up = 0.f; }
        }
        if (letting >= 0)
        {
            ItemClass@ a = itemById(letting); let += dt / 1.5f; if (@a == null || let >= 1.f) { if (@a != null) { a.carryTo(to_, turnTo); play(dropSound(info(a).kind), to_, 0.8f); if (toWhat != "") { play("step_metal_1", to_, 0.6f); good(toWhat); } } letting = -1; saveSoon(); }
            else { float f = let * let * (3.f - 2.f * let), g = clamp(let * 1.6f, 0.f, 1.f), v = clamp((let - 0.30f) / 0.70f, 0.f, 1.f); a.carryTo(vector3(from_.x + (to_.x - from_.x) * g, from_.y + (to_.y - from_.y) * v * v * (3.f - 2.f * v), from_.z + (to_.z - from_.z) * g), turnBetween(turnFrom, turnTo, g)); vector3 h = a.getHalfSize(), k = hookAt(c); show(c, max(0.05f, k.y - 0.12f - (a.getPosition().y + h.y))); c.carryTo(c.getPosition(), yawQ(yaw_)); return; }
        }
        if (hung >= 0 && carryId != hung) hung = -1; if (hung >= 0) return; if (carryId == id_) return; pushing = false; if (!pushing && @c != null) { vector3 x = c.getRotation() * vector3(1, 0, 0); yaw_ = atan2(-x.z, x.x) * 57.29578f; lift(0.f); show(c, 0.f); }
    }
    void hide() { hideNode(boom); hideNode(ram); hideNode(chain); }
    void show(ItemClass@ c, float slack)
    {
        if (@boom == null) { @boom = spawnProp(own() ? "rigit_hoist_boom.mesh" : "rigit_crane_boom.mesh", pos, 0); @ram = spawnProp("rigit_crane_ram.mesh", pos, 0); @chain = spawnProp("rigit_chain.mesh", pos, 0); if (@boom == null || @ram == null || @chain == null) return; }
        vector3 m = pin(c); quaternion y = yawQ(yaw_); boom.setVisible(true); boom.setPosition(m); boom.setOrientation(y * quaternion(radian(-up), vector3(0, 0, 1)));
        float ax = CR_PIN.x - 0.07f, ay = 0.52f, bx = CR_PIN.x - 0.62f * cos(up), by = CR_PIN.y + 0.62f * sin(up) - 0.05f, l = sqrt((bx - ax) * (bx - ax) + (by - ay) * (by - ay)); ram.setVisible(true); ram.setPosition(base(c) + yawV(yaw_, ax, 0.f) + vector3(0, ay, 0)); ram.setOrientation(y * quaternion(radian(atan2(by - ay, bx - ax)), vector3(0, 0, 1))); ram.setScale(vector3(l, 1, 1));
        chain.setVisible(slack > 0.f); if (slack > 0.f) { vector3 k = hookAt(c); chain.setPosition(vector3(k.x, k.y - 0.12f - slack, k.z)); chain.setScale(vector3(1, slack / 2.4f, 1)); }
    }
}
