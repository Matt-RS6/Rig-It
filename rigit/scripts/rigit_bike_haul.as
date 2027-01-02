// Rig It: bikes on a trailer. Hangs in rigit_trailers.as, next to cargo and cars. Included by rigit_list_home.as.
//
// A wheel chock is a thing like any other until it is bolted to the deck: then it lies there strapped (rigit_trailer_load.as), at one of four places. The ramp hooks onto the back edge
// and is only there as long as the trailer is. With both in place a bike is pushed up and stands in the chock. Then the straps: without them it goes over in the first hard corner.
// What the bike knows of it: Bike.on (number of the trailer), sx, sz (where its front axle is), tied. How it rides along: Actor::rideAlong() in RigItBike.cpp.
const string CHOCK = "bike_chock", BRAMP = "bike_ramp"; const float CHOCK_COST = 64.f, BRAMP_COST = 89.f; BikeHaul@ theBikeHaul = null;
bool takesBikes(Haul@ h) { return TRL_ID[h.kind] != "car"; }
int bikesOn(int key) { int n = 0; for (uint i = 0; i < bikes.length(); i++) if (bikes[i].onTrailer == key) n++; return n; }

class BikeHaul : HaulPart
{
    int rampId = -1, rampOn = 0; float rampZ = 0.f; Haul@ at_ = null; float cx = 0.f, cz = 0.f;             // the ramp: which item, on which trailer, how far to the left
    Bike@ moving = null; float go = 0.f, yaw0 = 0.f; bool down = false; vector3 from_; dictionary was; BikeHaul() { @theBikeHaul = this; }
    void leave() override { rampId = -1; rampOn = 0; @moving = null; @at_ = null; was.deleteAll(); }

    // ---- places
    float back(Haul@ h) { return TRL_HI[h.kind].x + 0.05f; }
    float deck(Haul@ h) { return TRL_LO[h.kind].y; }
    array<vector2> places(Haul@ h) { float a = TRL_LO[h.kind].x + 0.42f, z = TRL_HI[h.kind].z * 0.49f, step = (TRL_HI[h.kind].x - TRL_LO[h.kind].x) * 0.5f - 0.10f; array<vector2> p = {vector2(a, -z), vector2(a, z), vector2(a + step, -z), vector2(a + step, z)}; return p; }
    OnHaul@ chockAt(Haul@ h, vector2 p) { for (uint i = 0; i < haulLoad.length(); i++) { OnHaul@ o = haulLoad[i]; if (o.key == h.key && o.kind == CHOCK && o.tied && abs(o.l.x - mid(p).x) < 0.3f && abs(o.l.z - p.y) < 0.3f) return o; } return null; }
    vector3 mid(vector2 p) { return vector3(p.x + CHOCK_LO.x + CHOCK_SIZE.x * 0.5f, 0, p.y); }
    Bike@ bikeIn(Haul@ h, vector2 p) { for (uint i = 0; i < bikes.length(); i++) if (bikes[i].onTrailer == h.key && abs(bikes[i].sx - p.x) < 0.3f && abs(bikes[i].sz - p.y) < 0.3f) return bikes[i]; return null; }
    /// A chock with nothing in it and a free way to it, the ones in front first
    bool freeChock(Haul@ h, vector2 &out p) { array<vector2>@ a = places(h); for (uint i = 0; i < a.length(); i++) if (@chockAt(h, a[i]) != null && @bikeIn(h, a[i]) == null && (i > 1 || @bikeIn(h, a[i + 2]) == null)) { p = a[i]; return true; } return false; }
    Haul@ near_(float r = 9.f) { Haul@ b = null; for (uint i = 0; i < hauls.length(); i++) { BeamClass@ t = hauls[i].it(); if (@t == null || !takesBikes(hauls[i])) continue; float d = flat(t.getVehiclePosition(), pos); if (d < r) { r = d; @b = hauls[i]; } } return b; }
    /// Somebody else hooked a ramp on: here it is only a thing that lies in the right place
    void findRamp(Haul@ h, BeamClass@ t)
    {
        if (rampOn != 0 || !coopOn) return; for (uint i = 0; i < things.length(); i++) { ItemClass@ a = things[i]; if (a.getId() == carryId || a.getKind() != BRAMP) continue; vector3 l = toHaul(t, a.getPosition()); float z = places(h)[1].y; if (l.x < back(h) + 0.3f || l.x > back(h) + 1.9f || abs(abs(l.z) - z) > 0.2f || l.y < deck(h) * 0.3f || l.y > deck(h) * 0.8f) continue; rampId = a.getId(); rampOn = h.key; rampZ = l.z > 0.f ? z : -z; holdRamp(h, t, a); return; }
    }
    bool dotOn(ItemClass@ a) { return @a != null && flat(a.getPosition(), pos) < 2.9f && hitItem(a) >= 0.f; }

    // ---- by hand
    void offers(BeamClass@ own) override
    {
        if (@moving != null) return; Haul@ h = near_(); if (@h == null) return; BeamClass@ t = h.it(); if (abs(t.getSpeed()) > 0.4f) return; ItemClass@ c = carried(); string k = @c == null ? "" : info(c).kind; vector3 foot = toHaul(t, pos); @at_ = h; findRamp(h, t);
        if (k == CHOCK)
        {
            vector3 e = toHaul(t, game.getCameraPosition()), d = toHaul(t, game.getCameraPosition() + game.getCameraDirection()) - e; if (d.y > -0.03f) return; vector3 l = e + d * ((deck(h) - e.y) / d.y); if (l.x < TRL_LO[h.kind].x - 0.3f || l.x > TRL_HI[h.kind].x + 0.3f || abs(l.z) > TRL_HI[h.kind].z + 0.3f || flat(fromHaul(t, l), pos) > 3.4f) return;
            array<vector2>@ a = places(h); int b = -1; float bd = 9.f; for (uint i = 0; i < a.length(); i++) { if (@chockAt(h, a[i]) != null) continue; float q = (vector2(l.x, l.z) - a[i]).length(); if (q < bd) { bd = q; b = i; } } if (b < 0) { sideHint = "All four places have a chock"; return; } cx = a[b].x; cz = a[b].y;
            offer("trailers:chock", "Bolt the chock down, " + (b < 2 ? "front" : "back") + (cz > 0.f ? " left" : " right"), -0.5f, 1.2f); return;
        }
        if (k == BRAMP) { if (foot.x > back(h) - 1.2f && foot.x < back(h) + 3.2f && abs(foot.z) < 2.2f && (fwd.dotProduct(haulTurn(t) * vector3(-1, 0, 0)) > 0.1f || foot.x < back(h))) { if (rampOn != 0) { sideHint = "There's a ramp on already"; return; } if (!haulClear(h)) { sideHint = "Open the doors first"; return; } cz = foot.z < 0.f ? -places(h)[1].y : places(h)[1].y; offer("trailers:bramp", "Hook the ramp onto the trailer", -0.5f, 0.4f); } return; }
        if (k == "straps") { Bike@ b = dotBike(h); if (@b != null && !b.tied) { offer("trailers:biketie", "Strap the " + bikeTitle(b) + " down", -2.f, 1.2f); return; } return; }
        if (@c != null) return; if (rampOn == h.key && dotOn(itemById(rampId)) && @dotBike(h) == null) { offer("trailers:brampoff", "Take the ramp off", -0.5f, 0.4f); return; }
        Bike@ b = dotBike(h); if (@b != null && tool == T_NONE) { if (b.tied) offer("trailers:bikeloose", "Take the straps off the " + bikeTitle(b), -2.f, 0.8f); else if (rampOn != h.key) sideHint = "It isn't strapped down. To get it off, hook a ramp on"; else if (@inWay(h, b) != null) sideHint = "The one behind it has to go first"; else offer("trailers:bikeoff", "Roll it down the ramp", -2.f, 0.6f); return; }
        array<vector2>@ a = places(h); for (uint i = 0; i < a.length(); i++) { OnHaul@ o = chockAt(h, a[i]); if (@o != null && @bikeIn(h, a[i]) == null && dotOn(itemById(o.item))) { cx = a[i].x; cz = a[i].y; offer("trailers:chockoff", "Unbolt the wheel chock", -2.f, 0.9f); return; } }
        // a bike that stands close behind the trailer
        @b = theBikes.nearBike(2.4f); if (@b == null || b.onTrailer != 0 || b.lying || tool != T_NONE || b.stand) return; BeamClass@ m = b.it(); if (theBikes.work.hits(m, vector3(-0.25f, 0.28f, -0.34f), vector3(1.6f, 1.1f, 0.34f)) < 0.f) return; vector3 p = toHaul(t, m.getVehiclePosition()); if (p.x < back(h) || p.x > back(h) + 6.5f || abs(p.z) > 3.f) return;
        vector2 w; if (!haulClear(h)) sideHint = "Open the trailer's doors first"; else if (rampOn != h.key) sideHint = "To load it: a ramp on the trailer, a chock on the deck"; else if (!freeChock(h, w)) sideHint = "No free wheel chock on the trailer"; else if (b.on("wheel_F") == "" || b.on("wheel_R") == "") sideHint = "It needs its wheels for that"; else offer("trailers:bikeup", "Push it up into the chock", -1.f, 0.5f);
    }
    Bike@ inWay(Haul@ h, Bike@ b) { for (uint i = 0; i < bikes.length(); i++) if (bikes[i] !is b && bikes[i].onTrailer == h.key && bikes[i].sx > b.sx + 0.5f && abs(bikes[i].sz - b.sz) < 0.3f) return bikes[i]; return null; }
    Bike@ dotBike(Haul@ h) { Bike@ b = null; float bd = 3.6f; for (uint i = 0; i < bikes.length(); i++) { BeamClass@ m = bikes[i].it(); if (bikes[i].onTrailer != h.key || @m == null || flat(m.getVehiclePosition(), pos) > 3.2f) continue; float d = theBikes.work.hits(m, vector3(-0.25f, 0.05f, -0.40f), vector3(1.55f, 1.1f, 0.40f)); if (d >= 0.f && d < bd) { bd = d; @b = bikes[i]; } } return b; }
    bool action(string what, BeamClass@ own) override
    {
        Haul@ h = at_; if (@h == null) return false; BeamClass@ t = h.it(); if (@t == null) return false; ItemClass@ c = carried(); if (what == "bikeup") bikeTake(theBikes.nearBike(2.4f)); else if (what.findFirst("bike") == 0) bikeTake(dotBike(h));
        if (what == "chock" && @c != null) { carryId = -1; hideChain(); OnHaul o; o.item = c.getId(); o.key = h.key; o.kind = CHOCK; o.l = mid(vector2(cx, cz)) + vector3(0, deck(h) + CHOCK_SIZE.y * 0.5f, 0); o.q = quaternion(1, 0, 0, 0); o.tied = true; for (int i = int(haulLoad.length()) - 1; i >= 0; i--) if (haulLoad[i].item == o.item) haulLoad.removeAt(i); haulLoad.insertLast(o); playFor("ratchet", 0.9f, pos + fwd * 0.6f, 0.7f); saveSoon(); return true; }
        if (what == "chockoff") { OnHaul@ o = chockAt(h, vector2(cx, cz)); if (@o == null) return true; ItemClass@ a = itemById(o.item); int i = haulLoad.findByRef(o); if (i >= 0) haulLoad.removeAt(i); if (@a != null) { a.unstrap(); info(a).how = ""; dressItem(a); pickUp(a); } playFor("ratchet", 0.7f, pos + fwd * 0.6f, 0.6f); saveSoon(); return true; }
        if (what == "bramp" && @c != null) { carryId = -1; hideChain(); rampId = c.getId(); rampOn = h.key; rampZ = cz; holdRamp(h, t, c); play("bed_down", c.getPosition(), 0.6f); return true; }
        if (what == "brampoff") { ItemClass@ a = itemById(rampId); dropRamp(); if (@a != null) pickUp(a); return true; }
        if (what == "bikeup") { Bike@ b = theBikes.nearBike(2.4f); vector2 w; if (@b == null || !freeChock(h, w)) return true; BeamClass@ m = b.it(); EngineClass@ e = m.getEngine(); if (@e != null && (e.isRunning() || e.hasContact())) e.toggleContact(); from_ = toHaul(t, fromBike(m, vector3(0, 0, 0))); yaw0 = turned(bikeYaw(m) - haulYaw(t)); b.sx = w.x; b.sz = w.y; rampTo(h, t, w.y); start(b, h, false); return true; }
        if (what == "bikeoff") { Bike@ b = dotBike(h); if (@b == null) return true; rampTo(h, t, b.sz); yaw0 = 0.f; from_ = vector3(back(h) + BRAMP_LONG + 0.5f, 0, b.sz); start(b, h, true); return true; }
        if (what == "biketie" || what == "bikeloose") { Bike@ b = dotBike(h); if (@b == null) return true; b.tied = what == "biketie"; if (b.tied) { if (carriedKind() == "straps") destroyCarried(); good("Strapped down. It isn't going anywhere"); } else { ItemClass@ s = spawnItem("straps", pos + fwd * 0.5f, 0.f); if (@s != null && carryId < 0) pickUp(s); say("Straps off"); } playFor("ratchet", 1.0f, pos + fwd * 0.6f, 0.8f); bikeRefit(b); saveSoon(); return true; }
        return false;
    }
    float turned(float a) { while (a > 180.f) a -= 360.f; while (a < -180.f) a += 360.f; return a; }
    void start(Bike@ b, Haul@ h, bool down_) { if (@moving != null && @at_ != null && @at_.it() != null && !down) stand(moving, at_, at_.it(), moving.sx, moving.sz, 0.f); @moving = b; @at_ = h; go = 0.f; down = down_; b.onTrailer = h.key; b.tied = false; BeamClass@ m = b.it(); m.setDoorsLocked(true); }

    // ---- up and down the ramp
    /// How high the floor is there: deck, ramp, ground
    float floorAt(Haul@ h, float x) { float b = back(h); return x < b ? deck(h) : x > b + run(h) ? 0.f : deck(h) * (1.f - (x - b) / run(h)); }
    float run(Haul@ h) { return sqrt(BRAMP_LONG * BRAMP_LONG - deck(h) * deck(h)); }
    void stand(Bike@ b, Haul@ h, BeamClass@ t, float x, float z, float yaw) { BeamClass@ m = b.it(); if (@m == null) return; float L = BIKE_BASE[b.kind], f = floorAt(h, x), r = floorAt(h, x + L); m.setRide(h.id, vector3(x, f, z), yaw, atan2(f - r, L) * 57.29578f); }
    void step(float dt)
    {
        Bike@ b = moving; Haul@ h = at_; BeamClass@ t = @h == null ? null : h.it(); if (@t == null || @b.it() == null) { @moving = null; return; } float foot = back(h) + run(h) + 0.15f; go += dt * (down ? 1.1f : 0.85f);
        // 0..1: to the foot of the ramp, turned the right way. Then up
        float len = foot - b.sx, all = 1.f + len / 1.1f, g = down ? all - go : go; if (go >= all) { @moving = null; if (down) { b.onTrailer = 0; BeamClass@ m = b.it(); m.endRide(false); m.setDoorsLocked(bikeStays(b) != ""); b.was = -1.f; } else { stand(b, h, t, b.sx, b.sz, 0.f); play("clang", pos, 0.5f); say("It stands in the chock. Now the straps", 3.f); } saveSoon(); return; }
        if (g < 1.f) { float k = g * g * (3.f - 2.f * g); stand(b, h, t, from_.x + (foot - from_.x) * k, from_.z + (b.sz - from_.z) * k, yaw0 * (1.f - k)); } else stand(b, h, t, foot - (g - 1.f) * 1.1f, b.sz, 0.f);
    }

    // ---- while the trailer is there
    void holdRamp(Haul@ h, BeamClass@ t, ItemClass@ a) { float q = asin(deck(h) / BRAMP_LONG); vector3 m = vector3(BRAMP_LO.x + BRAMP_SIZE.x * 0.5f, BRAMP_LO.y + BRAMP_SIZE.y * 0.5f - 0.02f, 0), x(cos(q), -sin(q), 0), y(sin(q), cos(q), 0), l = vector3(back(h), deck(h), rampZ) + x * m.x + y * m.y; a.strap(t, l, l + x, l + y); }
    void rampTo(Haul@ h, BeamClass@ t, float z) { if (abs(z - rampZ) < 0.1f) return; rampZ = z; ItemClass@ a = itemById(rampId); if (@a != null) { a.unstrap(); holdRamp(h, t, a); play("clang", pos, 0.4f); } }
    void dropRamp() { ItemClass@ a = itemById(rampId); if (@a != null) a.unstrap(); rampId = -1; rampOn = 0; }
    void dozes(Haul@ h, BeamClass@ t) override { if (rampOn == h.key) dropRamp(); for (uint i = 0; i < bikes.length(); i++) if (bikes[i].onTrailer == h.key && bikes[i].id >= 0) bikeDoze(bikes[i]); }
    void frame(float dt) override
    {
        if (@moving != null) step(dt); if (rampOn == 0) return; Haul@ h = haulOfKey(rampOn); BeamClass@ t = @h == null ? null : h.it(); ItemClass@ a = itemById(rampId); if (@t == null || @a == null || carryId == rampId) { dropRamp(); return; }
        if (abs(t.getSpeed()) > 1.6f) { dropRamp(); play("drop_heavy", a.getPosition(), 0.8f); if (@me != null) bad("The ramp was still on. It lies behind you now"); } else if (!haulClear(h)) dropRamp();
    }
    void each(Haul@ h, BeamClass@ t, float dt) override
    {
        if (!takesBikes(h) || bikesOn(h.key) == 0 || dt <= 0.f) return; string id = "" + h.key; array<float>@ m; vector3 v = t.getNodeVelocity(t.getNodeByName("tl_r3R")); if (!was.get(id, @m)) { array<float> n = {v.x, v.y, v.z, 0.f, 0.f}; @m = n; was.set(id, @m); }
        // how hard it is pulled about: smoothed over a fifth of a second, so a pothole doesn't count
        vector3 a = (v - vector3(m[0], m[1], m[2])) * (1.f / dt); a.y = 0.f; m[0] = v.x; m[1] = v.y; m[2] = v.z; m[3] += (min(a.length(), 30.f) - m[3]) * min(1.f, dt * 5.f); m[4] = m[3] > 3.6f && v.length() > 3.f ? m[4] + dt : 0.f;
        for (uint i = 0; i < bikes.length(); i++)
        {
            Bike@ b = bikes[i]; BeamClass@ k = b.it(); if (b.onTrailer != h.key || @k == null || b is moving) continue; if (k.getRide() != h.id) { stand(b, h, t, b.sx, b.sz, 0.f); continue; } if (b.tied || !bikeOurs(b)) continue;
            if (m[4] > 0.25f) { b.onTrailer = 0; k.endRide(true); b.lying = true; k.setDoorsLocked(true); b.wear("side_L", 0.25f); b.wear("side_R", 0.25f); b.wear("mirrors", 0.5f); b.wear("shield", 0.2f); play("drop_heavy", k.getVehiclePosition(), 1.f); bad("The " + bikeTitle(b) + " went over. It wasn't strapped down"); m[4] = 0.f; }
        }
    }
    void seated(BeamClass@ t, float dt) override { Haul@ h = haulOf(haulBehind(t)); if (@h == null) return; if (rampOn == h.key) { sideHint = "The ramp is still on the trailer"; return; } for (uint i = 0; i < bikes.length(); i++) if (bikes[i].onTrailer == h.key && !bikes[i].tied && abs(t.getSpeed()) > 0.6f) sideHint = "The " + bikeTitle(bikes[i]) + " isn't strapped down"; }
}
