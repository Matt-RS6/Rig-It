// Rig It: cargo on a trailer: what lies on the deck or in the box, and the straps. Hangs in rigit_trailers.as. Included by rigit_list_home.as.
//
// Loose things lie on the deck by themselves, the engine sees to that. This knows which ones, so that they are still there when the trailer comes back into
// the world, and holds the strapped ones. It's kept with the trailer: haulGet(h, "load") = kind:x:y:z:w:i:j:k:strapped|...

class OnHaul { int item = -1, key = 0; string kind; vector3 l; quaternion q; bool tied = false; float hold = 0.f; }       // l, q: where and how it lies, in the trailer's coordinates. hold: it is kept there by hand for so long
array<OnHaul@> haulLoad;

OnHaul@ onHaulOf(int item) { for (uint i = 0; i < haulLoad.length(); i++) if (haulLoad[i].item == item) return haulLoad[i]; return null; }
bool haulTied(ItemClass@ a) { OnHaul@ o = onHaulOf(a.getId()); return @o != null && o.tied; }
/// Things on it. tied_: only the strapped ones
int haulCount(Haul@ h, bool tied_ = false) { int n = 0; for (uint i = 0; i < haulLoad.length(); i++) if (haulLoad[i].key == h.key && (!tied_ || haulLoad[i].tied)) n++; return n; }
/// What the load weighs, without a vehicle on it
float haulKg(Haul@ h) { float kg = 0.f; for (uint i = 0; i < haulLoad.length(); i++) if (haulLoad[i].key == h.key) { ItemClass@ a = itemById(haulLoad[i].item); if (@a != null) kg += a.getMass(); } return kg; }
/// On the vehicle, or on the trailer behind it: for the jobs
bool onRig(BeamClass@ t, vector3 p) { if (@t == null) return false; if (inBed(t, p)) return true; BeamClass@ b = haulBehind(t); Haul@ h = haulOf(b); return @h != null && onHaul(h, b, p); }
/// A free place on the trailer behind the vehicle, for the dock crew
bool haulSlot(BeamClass@ t, vector3 s, vector3 &out w)
{
    BeamClass@ b = haulBehind(t); Haul@ h = haulOf(b); if (@h == null || TRL_ID[h.kind] == "car") return false; vector3 a = TRL_LO[h.kind], z = TRL_HI[h.kind]; float r = max(s.x, s.z) + 0.06f;
    for (float x = a.x + r; x <= z.x - r; x += 2.f * r) for (float y = a.z + r; y <= z.z - r + 0.01f; y += 2.f * r)
    {
        w = fromHaul(b, vector3(x, a.y + s.y + 0.03f, y)); bool taken = false; for (uint i = 0; i < things.length() && !taken; i++) { vector3 o = things[i].getHalfSize(); taken = things[i].getId() != carryId && flat(things[i].getPosition(), w) < r + max(o.x, o.z) - 0.05f && abs(things[i].getPosition().y - w.y) < s.y + o.y; } if (!taken) return true;
    }
    return false;
}
string q4(quaternion q) { return num(q.w) + ":" + num(q.x) + ":" + num(q.y) + ":" + num(q.z); }

class HaulLoad : HaulPart
{
    float tLook = 0.f; dictionary told;                        // told: what was last read or written for each trailer
    void leave() override { haulLoad.resize(0); told.deleteAll(); }
    void dozes(Haul@ h, BeamClass@ t) override { look_(h, t); write(h); }
    void woke(Haul@ h, BeamClass@ t) override { read(h); for (uint i = 0; i < haulLoad.length(); i++) if (haulLoad[i].key == h.key) haulLoad[i].hold = 1.2f; }

    /// What lies on it now
    void look_(Haul@ h, BeamClass@ t)
    {
        quaternion back = haulTurn(t).UnitInverse();
        for (int i = int(haulLoad.length()) - 1; i >= 0; i--)
        {
            OnHaul@ o = haulLoad[i]; if (o.key != h.key || o.hold > 0.f) continue; ItemClass@ a = itemById(o.item); if (@a == null || o.item == carryId || !onHaul(h, t, a.getPosition(), 0.15f)) { if (@a != null && o.tied) loose(a); haulLoad.removeAt(i); continue; }
            if (o.tied) continue; vector3 l = toHaul(t, a.getPosition()); if (l.distance(o.l) > 0.03f) { o.l = l; o.q = back * a.getRotation(); }
        }
        for (uint i = 0; i < things.length(); i++)
        {
            ItemClass@ a = things[i]; if (a.getId() == carryId || !strapped(a) || isTied(a) || flat(a.getPosition(), t.getVehiclePosition()) > 9.f || !onHaul(h, t, a.getPosition())) continue; OnHaul@ o = onHaulOf(a.getId()); if (@o != null && o.key == h.key) continue;
            if (@o == null) { @o = OnHaul(); o.item = a.getId(); o.kind = a.getKind(); haulLoad.insertLast(o); } o.key = h.key; o.l = toHaul(t, a.getPosition()); o.q = back * a.getRotation();
        }
    }
    void write(Haul@ h)
    {
        string s = ""; for (uint i = 0; i < haulLoad.length(); i++) { OnHaul@ o = haulLoad[i]; if (o.key == h.key) s += (s == "" ? "" : "|") + o.kind + ":" + num(o.l.x) + ":" + num(o.l.y) + ":" + num(o.l.z) + ":" + q4(o.q) + ":" + (o.tied ? 1 : 0); } told.set("" + h.key, s); if (haulGet(h, "load") != s) haulSet(h, "load", s);
    }
    /// The list that came with it, from the save or from whoever moves it: which of the things around is meant
    void read(Haul@ h)
    {
        string s = haulGet(h, "load"), was = ""; if (told.get("" + h.key, was) && was == s) return; told.set("" + h.key, s); BeamClass@ t = h.it(); array<OnHaul@> now_; array<string>@ a = s.split("|");
        for (uint i = 0; i < a.length(); i++)
        {
            array<string>@ f = a[i].split(":"); if (f.length() < 9) continue; OnHaul o; o.key = h.key; o.kind = f[0]; o.l = vector3(float(parseFloat(f[1])), float(parseFloat(f[2])), float(parseFloat(f[3]))); o.q = quaternion(float(parseFloat(f[4])), float(parseFloat(f[5])), float(parseFloat(f[6])), float(parseFloat(f[7]))); o.tied = f[8] == "1";
            vector3 p = place(h, t, o.l); float bd = 0.9f; for (uint k = 0; k < things.length(); k++) { if (things[k].getKind() != o.kind || things[k].getId() == carryId) continue; float d = things[k].getPosition().distance(p); bool used = false; for (uint u = 0; u < now_.length() && !used; u++) used = now_[u].item == things[k].getId(); if (!used && d < bd) { bd = d; o.item = things[k].getId(); } }
            if (o.item >= 0) now_.insertLast(o);
        }
        for (int i = int(haulLoad.length()) - 1; i >= 0; i--) if (haulLoad[i].key == h.key) { ItemClass@ b = itemById(haulLoad[i].item); bool still = false; for (uint u = 0; u < now_.length(); u++) still = still || (now_[u].item == haulLoad[i].item && now_[u].tied); if (haulLoad[i].tied && !still && @b != null) loose(b); haulLoad.removeAt(i); }
        for (uint u = 0; u < now_.length(); u++) { haulLoad.insertLast(now_[u]); if (now_[u].tied) dress(itemById(now_[u].item)); }
    }
    /// A place on it, also while it isn't in the world
    vector3 place(Haul@ h, BeamClass@ t, vector3 l) { return @t != null ? fromHaul(t, l) : h.at + yawV(h.yaw, l.x, l.z) + vector3(0, l.y, 0); }
    quaternion turn(Haul@ h, BeamClass@ t, quaternion q) { return (@t != null ? haulTurn(t) : yawQ(h.yaw)) * q; }

    void frame(float dt) override
    {
        for (int i = int(haulLoad.length()) - 1; i >= 0; i--)
        {
            OnHaul@ o = haulLoad[i]; Haul@ h = haulOfKey(o.key); ItemClass@ a = itemById(o.item); if (@h == null || @a == null || o.item == carryId) { if (@a != null && o.tied) loose(a); haulLoad.removeAt(i); continue; } BeamClass@ t = h.it(); if (!mineToMove(h.key) && @t != null) { o.hold = 0.f; continue; }
            if (@t == null || o.hold > 0.f) { a.carryTo(place(h, t, o.l) + vector3(0, @t == null ? 0.f : 0.01f, 0), turn(h, t, o.q)); if (@t != null) { o.hold -= dt; if (o.hold <= 0.f && !o.tied) a.setVelocity(vector3(0, 0, 0)); } continue; }
            if (o.tied && a.getStrapped() != h.id) hold(a, t, o);
        }
        tLook -= dt; if (tLook > 0.f) return; tLook = 0.5f;
        for (uint i = 0; i < hauls.length(); i++) { Haul@ h = hauls[i]; BeamClass@ t = h.it(); if (@t != null && mineToMove(h.key)) { read(h); look_(h, t); write(h); } else read(h); }
    }
    void hold(ItemClass@ a, BeamClass@ t, OnHaul@ o) { a.strap(t, o.l, o.l + o.q * vector3(1, 0, 0), o.l + o.q * vector3(0, 1, 0)); dress(a); }
    void dress(ItemClass@ a) { if (@a == null) return; info(a).how = "haul"; dressTied(a); }
    void loose(ItemClass@ a) { a.unstrap(); info(a).how = ""; dressItem(a); }

    // ---------------------------------------------------------------- by hand
    /// Where the dot meets the deck, or the top of what lies there. False: it doesn't, or that is out of reach
    bool dotOnDeck(Haul@ h, BeamClass@ t, ItemClass@ c, vector3 &out l)
    {
        vector3 e = toHaul(t, game.getCameraPosition()), d = toHaul(t, game.getCameraPosition() + game.getCameraDirection()) - e, a = TRL_LO[h.kind], b = TRL_HI[h.kind], s = c.getHalfSize(); if (d.y > -0.02f) return false;
        float f = (a.y - e.y) / d.y; if (f < 0.f) return false; l = e + d * f; if (l.x < a.x - 0.25f || l.x > b.x + 0.25f || abs(l.z) > b.z + 0.25f) return false; vector3 foot = toHaul(t, pos); if (sqrt((foot.x - l.x) * (foot.x - l.x) + (foot.z - l.z) * (foot.z - l.z)) > 2.9f) return false;
        l.x = clamp(l.x, a.x + s.x, b.x - s.x); l.z = clamp(l.z, a.z + s.z, b.z - s.z); l.y = a.y + s.y + 0.02f;
        for (int n = 0; n < 4; n++) { bool up = false; for (uint i = 0; i < things.length(); i++) { if (things[i].getId() == c.getId()) continue; vector3 p = toHaul(t, things[i].getPosition()), o = things[i].getHalfSize(); float r = max(o.x, o.z); if (abs(p.x - l.x) < s.x + r - 0.03f && abs(p.z - l.z) < s.z + r - 0.03f && abs(p.y - l.y) < s.y + o.y - 0.01f) { l.y = p.y + o.y + s.y + 0.02f; up = true; } } if (!up) break; }
        return l.y + s.y < b.y;
    }
    Haul@ deckHere() { Haul@ best = null; float bd = 9.f; for (uint i = 0; i < hauls.length(); i++) { BeamClass@ t = hauls[i].it(); if (@t == null || abs(t.getSpeed()) > 0.4f) continue; float d = flat(t.getVehiclePosition(), pos); if (d < bd) { bd = d; @best = hauls[i]; } } return best; }
    /// The dot on something that lies on a trailer
    OnHaul@ dotOnCargo(bool tied_) { OnHaul@ best = null; float bd = 1e9f; for (uint i = 0; i < haulLoad.length(); i++) { OnHaul@ o = haulLoad[i]; ItemClass@ a = itemById(o.item); if (@a == null || o.tied != tied_ || (tied_ && o.kind == CHOCK) || flat(a.getPosition(), pos) > 3.2f) continue; float d = hitItem(a); if (d >= 0.f && d < bd) { bd = d; @best = o; } } return best; }
    vector3 deckAt;
    void offers(BeamClass@ mine) override
    {
        Haul@ h = deckHere(); if (@h == null) return; BeamClass@ t = h.it(); ItemClass@ c = carried(); string k = @c == null ? "" : info(c).kind;
        if (k == "straps") { OnHaul@ o = dotOnCargo(false); if (@o != null) { offer("trailers:strap", "Strap the load down (" + (haulCount(haulOfKey(o.key)) - haulCount(haulOfKey(o.key), true)) + ")", -1.f, 0.7f); return; } if (haulCount(h) > haulCount(h, true) && sideHint == "") sideHint = "Look at the load to strap it down"; }
        if (@c == null) { OnHaul@ o = dotOnCargo(true); if (@o != null) { offer("trailers:unstrap", "Take the straps off the load", -1.f, 0.7f); return; } if (haulCount(h) > 0) { float kg = haulKg(h); if (kg > TRL_MOST[h.kind] && sideHint == "") sideHint = "Too much on it: " + pounds(kg) + " of " + pounds(TRL_MOST[h.kind]); } return; }
        if (isRolled(k) || heavyKind(k) || theCrane.holds(c)) return; if (dotOnDeck(h, t, c, deckAt)) offer("trailers:put", "Put the " + itemTitle(k) + (TRL_SHUT[h.kind] ? " in the trailer" : " on the trailer"), 0.4f);
    }
    string pounds(float kg) { int n = int(kg * 2.20462f / 10.f + 0.5f) * 10; return (n >= 1000 ? (n / 1000) + "," + ("" + (1000 + n % 1000)).substr(1) : "" + n) + " lb"; }
    bool action(string what, BeamClass@ mine) override
    {
        if (what == "put") { Haul@ h = deckHere(); ItemClass@ c = carried(); if (@h == null || @c == null) return true; BeamClass@ t = h.it(); if (c.getKind() == "floor_jack") c.detachAll(); c.carryTo(fromHaul(t, deckAt), haulTurn(t)); c.setVelocity(vector3(0, 0, 0)); carryId = -1; hideChain(); play(dropSound(info(c).kind), c.getPosition(), 0.8f); play(woodDeck(h) ? "step_wood_1" : "step_metal_1", c.getPosition(), 0.6f); saveSoon(); return true; }
        if (what == "strap")
        {
            OnHaul@ o = dotOnCargo(false); Haul@ h = @o == null ? null : haulOfKey(o.key); BeamClass@ t = @h == null ? null : h.it(); if (@t == null) return true; if (coopOn) game.coopClaim(h.key); look_(h, t); int n = 0;
            for (uint i = 0; i < haulLoad.length(); i++) if (haulLoad[i].key == h.key && !haulLoad[i].tied) { ItemClass@ a = itemById(haulLoad[i].item); if (@a == null) continue; haulLoad[i].l = toHaul(t, a.getPosition()); haulLoad[i].q = haulTurn(t).UnitInverse() * a.getRotation(); haulLoad[i].tied = true; haulLoad[i].hold = 0.f; hold(a, t, haulLoad[i]); n++; }
            if (n == 0) return true; if (carriedKind() == "straps") destroyCarried(); playFor("ratchet", 1.1f, pos + fwd * 0.6f, 0.8f); good("Strapped down. It isn't going anywhere"); write(h); saveSoon(); return true;
        }
        if (what == "unstrap")
        {
            OnHaul@ o = dotOnCargo(true); Haul@ h = @o == null ? null : haulOfKey(o.key); if (@h == null) return true; if (coopOn) game.coopClaim(h.key); for (uint i = 0; i < haulLoad.length(); i++) if (haulLoad[i].key == h.key && haulLoad[i].tied && haulLoad[i].kind != CHOCK) { haulLoad[i].tied = false; ItemClass@ a = itemById(haulLoad[i].item); if (@a != null) loose(a); }
            ItemClass@ s = spawnItem("straps", pos + fwd * 0.5f, 0.f); playFor("ratchet", 0.6f, pos + fwd * 0.6f, 0.6f); if (@s != null && carryId < 0) pickUp(s); say("Straps off"); write(h); saveSoon(); return true;
        }
        return false;
    }
}
bool woodDeck(Haul@ h) { return TRL_ID[h.kind] != "car"; }
