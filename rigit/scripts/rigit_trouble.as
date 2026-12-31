// Rig It: people who want what you have. A car that comes after your cargo, somebody waving by the road at night who may or may not need help, a light in
// your garage while you are away. Drive off, pay, call 911 or stand your ground. Included by rigit_list_play.as.

Trouble@ theTrouble = null;
/// A bat or a bullet met somebody of ours: was it one of them?
bool troubleHit(int id, bool shot) { return @theTrouble != null && theTrouble.gotHit(id, shot); }
class Crook { int id = -1, nerve = 2; bool gone = false; float next = 0.f; }

class Trouble : Feature
{
    int kind = 0, step = 0, car = -1, rolled = -1, thiefDay = -9, ambDay = -1; bool alarm_ = false, honest = false, asked = false; float t = 0.f, still = 0.f, far_ = 0.f, nextRoad = 160.f, stick = 0.f; vector3 at, dir; array<Crook@> men;      // kind: 1 after the cargo, 2 by the road, 3 in the garage
    Trouble() { id = "trouble"; @theTrouble = this; }
    void leave() override { men.resize(0); kind = step = 0; car = -1; rolled = -1; thiefDay = -9; alarm_ = false; nextRoad = 160.f; }
    void end() { for (uint i = 0; i < men.length(); i++) if (men[i].id >= 0) { if (!men[i].gone) game.directPerson(men[i].id, 3, vector3(0, 0, 0), 3.4f); letGo(men[i].id); } men.resize(0); if (car >= 0) unitLeaves(car); car = -1; kind = step = 0; t = still = far_ = 0.f; if (menuId == "trouble") closeMenu(); }
    void man(vector3 p, vector3 face) { p.y = game.getSurfaceHeight(p + vector3(0, 1.6f, 0)) + 0.04f; Crook c; c.id = game.addPerson(tough(int(p.x * 7.f + p.z * 3.f + men.length() * 13) & 1023), p, yawOf(face)); if (c.id >= 0) men.insertLast(@c); }
    string tough(int s) { array<int> k(LK_N); for (int i = 0; i < LK_N; i++) k[i] = 0; k[LK_SKIN] = s % 6; k[LK_HAIR] = 1 + s % 4; k[LK_HAIRC] = s % 5; k[LK_BEARD] = 1 + s / 3 % 4; k[LK_TOP] = s % 2 == 0 ? 5 : 6; k[LK_TOPC] = 15 + s / 5 % 3; k[LK_LEGSC] = 16; k[LK_SHOESC] = 17; return lookText(k); }
    int standing() { int n = 0; for (uint i = 0; i < men.length(); i++) if (!men[i].gone) n++; return n; }
    void runs(Crook@ c, float mps = 4.6f) { if (c.gone) return; c.gone = true; game.posePerson(c.id, -1); game.directPerson(c.id, 3, vector3(0, 0, 0), mps); }
    bool gotHit(int id, bool shot) { for (uint i = 0; i < men.length(); i++) if (men[i].id == id) { Crook@ c = men[i]; if (c.gone) return true; c.nerve -= shot ? 3 : 1; step = 3; asked = true; if (menuId == "trouble") closeMenu(); if (c.nerve <= 0) { runs(c); if (standing() == 0) won(); else say("\"Forget this!\"", 2.f); } return true; } return false; }
    void won() { int r = kind == 3 ? 150 : 80 + 40 * int(men.length()); money += r; good("They've had enough. The sheriff's office sends " + cash(r) + " for the description"); play("cash", pos, 0.5f); saveSoon(); end(); }
    bool quiet() { return story && tutStep < 0 && kind == 0 && !wantedNow() && napAt == 0 && (!coopOn || game.coopLeads()); }
    bool night() { float h = game.getHour(); return h > 20.f || h < 5.f; }

    void frame(float dt) override
    {
        if (dt <= 0.f || dt > 0.4f) return; if (kind != 0) { run_(dt); return; } if (!quiet()) return; float v = @me != null ? me.getNodeVelocity(0).length() : 0.f;
        // the cargo: decided once for each load, a while after it left
        int p = job.type == J_NONE ? -1 : pathOf(job.type); if (job.type != J_NONE && stage == 2 && !job.first && (p == 0 || p == 3) && cargoIds.length() > 0 && job.pay > 220.f && v > 12.f && jobsDone() >= 6) { int mark_ = int(job.pay) * 31 + jobsDone(); if (rolled != mark_) { t += dt; if (t > 50.f) { t = 0.f; rolled = mark_; float c = (night() ? 0.26f : 0.10f) + (job.type == J_BLAST || job.type == J_HEAVY || job.type == J_TRAILER ? 0.10f : 0.f); if (roll(0.f, 1.f) < c) hijack(); return; } } }
        if (v > 11.f && hoodAt(pos) < 0) { nextRoad -= dt * (night() ? 1.f : 0.25f); if (nextRoad <= 0.f) nextRoad = byTheRoad(roll(0.f, 1.f) < 0.55f) ? roll(420.f, 900.f) : 15.f; }
        if (!alarm_ && !coopGuest && night() && dayCount - thiefDay > 4 && jobsDone() >= 8 && shopMine() && flat(pos, gLift) > 900.f && flat(pos, gLift) < 9000.f) { tick -= dt; if (tick <= 0.f) { tick = 60.f; if (roll(0.f, 1.f) < 0.05f) thief(); } }
    }
    float tick = 60.f;
    bool hijack() { vector3 a, u; if (!roadside(150.f, 0.f, a, u, 180.f)) return false; vector3 to = pos - a; to.y = 0; if (u.dotProduct(to) < 0.f) u = u * -1.f; car = game.addUnit(night() ? "van" : "suv", a, yawOf(u)); if (car < 0) return false; game.orderUnit(car, 2, pos, 74.f); game.pressUnit(car, 1); kind = 1; step = 1; t = still = far_ = 0.f; asked = false; game.log("[RigIt] trouble: after the cargo"); return true; }
    bool byTheRoad(bool good_)
    {
        vector3 a, u; if (!roadside(roll(150.f, 230.f), 4.4f, a, u)) return false; if (game.speedLimit(a) < 28.f || game.speedLimit(a) > 60.f || hoodAt(a) >= 0) return false; car = game.addUnit(good_ ? "wagon" : "van", a, yawOf(u)); if (car < 0) return false; game.lightUnit(car, 1); vector3 r(-u.z, 0, u.x); at = a; dir = u; men.resize(0); man(a - u * 4.2f + r * 0.2f, u * -1.f); if (men.length() == 0) { end(); return false; } game.posePerson(men[0].id, 13); kind = 2; step = 1; honest = good_; asked = false; t = still = 0.f; game.log("[RigIt] trouble: by the road, " + (good_ ? "honest" : "not")); return true;
    }
    void thief() { thiefDay = dayCount; kind = 3; step = 1; t = 260.f; asked = false; phoneText("Neighbor", "Somebody's at your garage with a flashlight, and it isn't you. Better hurry. I'm not going out there.", "way " + int(gLift.x) + " " + int(gLift.z)); }
    ItemClass@ loot() { ItemClass@ best = null; float bv = 0.f; for (uint i = 0; i < things.length(); i++) { ItemClass@ a = things[i]; if (flat(a.getPosition(), gLift) > 9.f || a.getId() == carryId || heavyKind(a.getKind()) || isStand(a) || isTied(a)) continue; float v = kindCost(a.getKind()) * info(a).cond; if (v > bv && v < 420.f) { bv = v; @best = a; } } return best; }

    void run_(float dt)
    {
        t += kind == 3 ? -dt : dt; float v = @me != null ? me.getNodeVelocity(0).length() : 0.f; vector3 c = car >= 0 && game.unitState(car) >= 0 ? game.unitAt(car) : at; if (step >= 2) helpNeeded = 3.f;
        if (kind == 1 && step == 1)
        {
            float d = flat(c, pos); if (game.unitState(car) < 0 || game.unitState(car) == 3) { good("They're out of the race"); car = -1; end(); return; } if (d < 60.f && !asked) { asked = true; bad("That " + (night() ? "van" : "SUV") + " has been behind you for a while. Don't stop"); } if (asked) helpNeeded = 3.f; far_ = d > 260.f ? far_ + dt : 0.f; if (far_ > 5.f || t > 170.f) { if (asked) good(far_ > 5.f ? "You lost them" : "They gave up"); end(); return; } if (flat(pos, dstPoint()) < 130.f || hoodAt(pos) >= 0 && t > 40.f) { if (asked) good("Too many people here for them. They turn around"); end(); return; }
            still = d < 34.f && v < 1.6f ? still + dt : 0.f; if (still > 2.6f) { vector3 to = pos - c; to.y = 0; to.normalise(); vector3 r(-to.z, 0, to.x); game.orderUnit(car, 0, c, 0.f); at = c; man(c + to * 3.2f + r * 1.5f, to); man(c + to * 3.2f - r * 1.5f, to); step = 2; stick = 0.f; asked = false; bad("Two of them get out"); play("door_shut", c, 0.8f); } return;
        }
        if (kind == 2 && step == 1)
        {
            float d = flat(at, pos); if (d > 420.f || t > 400.f) { end(); return; } if (@me != null || d > 14.f || men.length() == 0) return; vector3 m = game.personAt(men[0].id); if (flat(m, pos) < 7.f && !asked) { asked = true; game.posePerson(men[0].id, -1); game.directPerson(men[0].id, 0, m, atan2(pos.z - m.z, pos.x - m.x)); if (honest) say("\"Thank you for stopping! Nobody ever does.\"", 4.f); else { say("\"Appreciate it, friend. Now, about that wallet.\"", 4.f); vector3 r(-dir.z, 0, dir.x); man(at + r * 2.2f + dir * 1.f, r); step = 2; stick = 0.f; asked = false; } } return;
        }
        if (kind == 3 && step == 1)
        {
            if (flat(pos, gLift) < 55.f) { step = 2; vector3 p = garagePoint(1.8f, 2.4f, 0.1f); man(p, garagePoint(1.8f, 6.f) - p); if (men.length() == 0) { end(); return; } men[0].nerve = 1; t = 90.f; say("There's a light moving in your garage", 4.f); } else if (t <= 0.f) { ItemClass@ a = loot(); if (@a == null) phoneText("Neighbor", "They're gone. Looks like they didn't find anything worth carrying."); else { string n = itemTitle(info(a).kind); float back = floor(kindCost(info(a).kind) * 0.6f); dropItem(a.getId()); money += back; phoneText("Calder Mutual Insurance", "Sorry to hear about your " + n + ". We've paid out " + cash(back) + ". Hardware stores sell alarms, by the way."); } end(); saveSoon(); } return;
        }
        if (kind == 3) { if (men.length() == 0) { end(); return; } Crook@ q = men[0]; vector3 m = game.personAt(q.id); float d = flat(m, pos); if (!q.gone && d < 8.f) { runs(q, 4.4f); bad("He's seen you. Get him!"); } if (d > 70.f || t <= 0.f) { bad("He got away, but he left everything"); end(); } return; }

        // face to face
        if (@me != null && v > 6.f && flat(at, pos) > 45.f) { good("You leave them standing there"); end(); return; } if (flat(at, pos) > 110.f) { end(); return; } if (emUnit >= 0 && game.unitState(emUnit) >= 0 && flat(game.unitAt(emUnit), pos) < 90.f) { good("Sirens. They know what that means"); for (uint i = 0; i < men.length(); i++) runs(men[i]); end(); return; }
        if (tool == T_GUN && aiming) for (uint i = 0; i < men.length(); i++) if (!men[i].gone && flat(game.personAt(men[i].id), pos) < 14.f && aimOff(game.personAt(men[i].id) + vector3(0, 1.2f, 0)) < 0.7f) { say("\"Whoa! Easy! We're going!\"", 3.f); for (uint k = 0; k < men.length(); k++) runs(men[k]); won(); return; }
        float near_ = 99.f; for (uint i = 0; i < men.length(); i++) { Crook@ q = men[i]; if (q.gone) continue; vector3 m = game.personAt(q.id); float d = flat(m, pos); near_ = min(near_, d); q.next -= dt; if (q.next > 0.f) continue; q.next = 0.45f; vector3 away = m - pos; away.y = 0; away.normalise(); if (d > (step == 3 ? 1.35f : 2.3f)) game.directPerson(q.id, 1, pos + away * (step == 3 ? 0.9f : 1.9f), step == 3 ? 3.3f : 2.0f); else { game.directPerson(q.id, 0, m, atan2(pos.z - m.z, pos.x - m.x)); if (step == 3 && @me == null) { q.next = roll(0.9f, 1.6f); play("thump", pos + vector3(0, 1.2f, 0), 0.8f); hurt(0.08f, "You lost that fight"); } } }
        if (step == 3) { stick += dt; if (stick > 45.f || (@me != null && near_ > 5.f && stick > 20.f)) end(); return; } if (asked || near_ > 3.4f || screen != SCR_NONE || menuId != "") return; asked = true; ask();
    }
    int toll() { return int(clamp(floor(money * 0.25f / 10.f) * 10.f, 20.f, 400.f)); }
    void ask() { openMenu("trouble", "\"NOBODY HAS TO GET HURT\""); menuNote = kind == 1 ? "They want what's in the back." : "One in front of you, one behind."; if (kind == 1) menuLine("Let them have the cargo", "the job is lost"); if (money >= 20.f) menuLine("Pay them", cash(toll())); menuLine("\"Not today.\""); }
    void menu(int n) override
    {
        string l = n < 0 ? "\"Not today.\"" : menuItems[n]; closeMenu(); if (kind == 0) return; if (l.findFirst("Let") == 0) { failJob("They took the load"); for (uint i = 0; i < men.length(); i++) runs(men[i], 2.2f); end(); return; }
        if (l == "Pay them") { int c = toll(); money = max(0.f, money - c); play("cash"); bad("-" + cash(c) + ". \"Pleasure.\""); for (uint i = 0; i < men.length(); i++) runs(men[i], 2.2f); end(); saveSoon(); return; } step = 3; stick = 0.f; bad("They come at you. A bat helps, so does your truck, so does 911");
    }
    void offers(BeamClass@ t_) override
    {
        if (@me != null || men.length() == 0) return; Crook@ q = men[0]; vector3 m = game.personAt(q.id); float d = flat(m, pos); if (kind == 3 && step == 2 && d < 1.9f && on(m + vector3(0, 1.1f, 0), 0.8f)) { offer("trouble:grab", "Grab him", 0.05f); return; }
        if (kind == 2 && honest && asked && step == 1 && d < 2.8f && on(m + vector3(0, 1.2f, 0), 0.6f)) offer("trouble:help", carriedKind() == "gascan" ? "Give him some gas" : "Ask what's wrong", 0.3f);
    }
    void action(string what, BeamClass@ t_) override
    {
        if (what == "grab") { runs(men[0], 2.f); game.posePerson(men[0].id, 9); good("Got him. He drops everything and swears he was only looking"); money += 150; phoneText("Sheriff's office", "Good catch. There's " + cash(150) + " on that fellow, it's yours. Get an alarm, hardware stores have them."); saveSoon(); end(); }
        else if (what == "help") { if (carriedKind() == "gascan") { int r = 60 + int(roll(0.f, 5.f)) * 10; money += r; playFor("glug", 1.6f, at, 0.8f); good("\"You saved my night.\" +" + cash(r)); } else { int r = 10 + int(roll(0.f, 4.f)) * 5; money += r; good("\"Just the engine, a friend is coming. Here, for stopping.\" +" + cash(r)); } saveSoon(); game.directPerson(men[0].id, 1, at, 1.4f); letGo(men[0].id); men.resize(0); end(); }
    }
    void buyAlarm() { alarm_ = true; good("The alarm goes up today. Nobody will touch your garages now"); saveSoon(); }
    void save(LocalStorageClass@ d) override { d.setBool("trouble_alarm", alarm_); d.setInt("trouble_day", thiefDay); }
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("trouble_alarm")) { alarm_ = d.getBool("trouble_alarm"); thiefDay = d.getInt("trouble_day"); } }
}
