// Rig It: taking a bike apart and putting it together. Hangs in rigit_bikes.as. Included by rigit_list_home.as.
// With the wrench out every place on the bike in reach has a marker; look at one and hold E. A part in your hands shows only the places it goes to.
// What has to come off first (BS_OFF) and what has to be there (BS_NEEDS) comes from the catalogue. Wheels only come off while it stands on its stand.

class BikeSpot { int s = 0; vector3 lo, hi, at; vector2 px; bool seen = false, hit = false; float d = 9.f, off = 9999.f, along = 9.f; }
class BikeWork
{
    array<BikeSpot@> spots; BikeSpot@ aim = null; Bike@ of = null; bool showing = false; string held = "";
    void leave() { spots.resize(0); @aim = null; @of = null; showing = false; }
    /// Does the dot hit this box on it? How far away, -1 = no. In the coordinates of the bike
    float hits(BeamClass@ t, vector3 lo, vector3 hi, float far_ = 4.2f)
    {
        vector3 o, x, y, z; bikeFrame(t, o, x, y, z); vector3 c = game.getCameraPosition() - o, v = game.getCameraDirection(); array<float> C = {c.dotProduct(x), c.dotProduct(y), c.dotProduct(z)}, V = {v.dotProduct(x), v.dotProduct(y), v.dotProduct(z)}, L = {lo.x, lo.y, lo.z}, H = {hi.x, hi.y, hi.z};
        float a = 0.f, b = far_; for (int i = 0; i < 3; i++) { if (abs(V[i]) < 0.0001f) { if (C[i] < L[i] || C[i] > H[i]) return -1.f; continue; } float p = (L[i] - C[i]) / V[i], q = (H[i] - C[i]) / V[i]; a = max(a, min(p, q)); b = min(b, max(p, q)); } return b > a ? a : -1.f;
    }
    string first(Bike@ b, int s)           // what has to come off first, by name
    {
        array<string>@ a = BS_OFF[s].split(" "); string o = ""; for (uint i = 0; i < a.length(); i++) if (a[i] != "" && b.on(a[i]) != "") o += (o == "" ? "" : ", ") + lower(BK_TITLE[bikeKind(b.on(a[i]))]); return o;
    }
    string lacks(Bike@ b, int s)           // what has to be there first
    {
        array<string>@ a = BS_NEEDS[s].split(" "); string o = ""; for (uint i = 0; i < a.length(); i++) if (a[i] != "" && b.on(a[i]) == "") o += (o == "" ? "" : ", ") + lower(BS_TITLE[bikeSlot(b.kind, a[i])]); return o;
    }
    /// Why this part won't go there, "" if it will
    string unfit(Bike@ b, int s, string k)
    {
        string l = lacks(b, s); if (l != "") return "First put on: " + l; l = first(b, s); if (l != "") return "In the way: " + l; string on_ = bikeText_(k, "on"); if (on_ != "" && b.part.find(on_) < 0) return "It goes on the " + lower(BK_TITLE[bikeKind(on_)]);
        float bore = bikeNum(k, "bore", 0.f); if (bore > 0.f) { float other = bikeNum(b.on(BS_ID[s] == "piston" ? "cylinder" : "piston"), "bore", bore); if (other != bore) return BS_ID[s] == "piston" ? "This one is " + int(bore) + " mm, the cylinder is " + int(other) : "It needs a piston of " + int(bore) + " mm, there's one of " + int(other) + " in it"; }
        if (BS_ID[s].findFirst("wheel_") == 0 && !b.stand) return "Put it up on the stand first"; return "";
    }
    string bikeText_(string k, string n) { array<string>@ a = BK_NUM[bikeKind(k)].split(" "); for (uint i = 0; i < a.length(); i++) if (a[i].findFirst(n + "=") == 0) return a[i].substr(n.length() + 1); return ""; }
    void frame(float dt)
    {
        ItemClass@ c = carried(); held = @c == null ? "" : info(c).kind; if (bikeKind(held) < 0) held = ""; showing = @me == null && (tool == T_WRENCH || held != "") && screen == SCR_NONE && menuId == "" && !coopGuest; @of = showing ? theBikes.nearBike() : null; if (@of == null || @of.it() == null || @aim != null && holdTime > 0.f && holdId.findFirst("bikes:") == 0) { if (@of == null) { spots.resize(0); @aim = null; } if (holdId == "bikes:off" || holdId == "bikes:fit") playLoop("ratchet", pos + fwd * 0.7f, 0.7f); return; }
        BeamClass@ t = of.it(); spots.resize(0); @aim = null; if (of.lying) return; int want = held == "" ? -1 : BK_SLOT[bikeKind(held)]; vector3 cam = game.getCameraPosition(), v = game.getCameraDirection(); float side = (cam - fromBike(t, vector3(0.6f, 0.5f, 0))).dotProduct(fromBike(t, vector3(0, 0, 1)) - fromBike(t, vector3(0, 0, 0))); DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 mid = DS * 0.5f;
        for (uint i = 0; i < BS_ID.length(); i++)
        {
            if (!of.mine(i) || (want >= 0 && int(i) != want)) continue; bool on_ = of.part[i] != ""; if (!on_ && want < 0 && (BS_OPT[i] || lacks(of, i) != "" || first(of, i) != "")) continue; if (on_ && want >= 0) continue;      // an empty place only when it can be filled right now
            if (on_ && buried(of, i)) continue; int k = on_ ? bikeKind(of.part[i]) : want >= 0 ? bikeKind(held) : stockKind_(i); BikeSpot p; p.s = i; p.lo = BK_LO[k]; p.hi = BK_LO[k] + BK_SIZE[k]; p.at = fromBike(t, middle(i, p.lo, p.hi)); p.d = flat(p.at, pos); if (p.d > 2.3f) continue; float z_ = (p.lo.z + p.hi.z) * 0.5f; if (want < 0 && abs(z_) > 0.05f && z_ * side < 0.f && abs(side) > 0.25f) continue;      // on the far side
            p.seen = (p.at - cam).dotProduct(v) > 0.1f && game.getScreenPosFromWorldPos(p.at, p.px); if (!p.seen) continue; p.off = (p.px - mid).length() / U; p.along = hits(t, p.lo - vector3(0.01f, 0.01f, 0.01f), p.hi + vector3(0.01f, 0.01f, 0.01f)); p.hit = p.along >= 0.f; spots.insertLast(p);
        }
        // the marker under the dot, or the smallest thing that the dot is on
        float best = 9999.f; for (uint i = 0; i < spots.length(); i++) { BikeSpot@ p = spots[i]; vector3 z = p.hi - p.lo; float sc = p.off < 30.f ? p.off : p.hit ? 34.f + 80.f * pow(z.x * z.y * z.z, 0.3333f) + p.off * 0.12f : 9999.f; if (want >= 0) sc = min(sc, p.hit ? 10.f : p.off < 130.f ? 60.f + p.off : 9999.f); if (sc < best) { best = sc; @aim = p; } }
    }
    /// What is inside something else can't be seen, so it has no marker
    bool buried(Bike@ b, int s) { string n = BS_ID[s]; return (n == "piston" && b.on("cylinder") != "") || (n == "rollers" && b.on("variator") != "") || ((n == "variator" || n == "belt" || n == "clutch" || n == "gears") && b.on("belt_cover") != "") || (n == "gears" && b.on("clutch") != "") || ((n == "battery" || n == "oil_tank") && b.on("seat") != "" && b.on("side_L") != ""); }
    vector3 middle(int s, vector3 lo, vector3 hi)
    {
        vector3 m = (lo + hi) * 0.5f; string n = BS_ID[s]; if (n == "bars") m.y = hi.y - 0.03f; else if (n == "mirrors") { m.y = hi.y - 0.03f; m.z = hi.z - 0.04f; } else if (n == "tail") m.x = hi.x - 0.10f; else if (n == "shield") m.y = lo.y + 0.30f; else if (n == "belt_cover") m.x = lo.x + 0.16f; else if (n == "exhaust") m.x = lo.x + 0.75f * (hi.x - lo.x);
        else if (n == "variator" || n == "rollers") m.z = hi.z; else if (n == "belt") m.y = hi.y - 0.02f; return m;
    }
    int stockKind_(int s) { for (uint k = 0; k < BK_ID.length(); k++) if (BK_SLOT[k] == s) return k; return 0; }

    bool offers()
    {
        if (@theBikeHaul != null && @theBikeHaul.moving != null) return true;
        ItemClass@ c = carried(); string k = @c == null ? "" : info(c).kind; Bike@ b = theBikes.nearBike(2.6f); if (@b == null || b.lying) return false; BeamClass@ t = b.it();
        if (@aim != null && @of is b)
        {
            int s = aim.s; if (held != "") { string no = unfit(b, s, held); if (b.part[s] != "") no = "There's one on it"; if (no == "") offer("bikes:fit", "Fit the " + lower(BK_TITLE[bikeKind(held)]), 0.1f, quick(s) ? 0.6f : 1.1f); else sideHint = no; return true; }
            if (b.part[s] == "") { sideHint = "Empty. It needs: " + lower(BS_TITLE[s]); return true; } string no = first(b, s); if (no != "") no = "First take off: " + no; else if (BS_ID[s].findFirst("wheel_") == 0 && !b.stand) no = b.onTrailer != 0 ? "Not up here. Take it off the trailer first" : "Put it up on the stand first"; else if (carryId >= 0) no = "Put that down first"; else if (BK_ID[bikeKind(b.part[s])] == "sk_topbox" && b.boxed.length() > 0 || BK_ID[bikeKind(b.part[s])] == "sk_crate" && b.boxed.length() > 0) no = "Empty it first";
            if (no == "") offer("bikes:off", "Take the " + lower(BK_TITLE[bikeKind(b.part[s])]) + " off", 0.1f, quick(s) ? 0.5f : 1.0f); else sideHint = no; return true;
        }
        if (k == "twostroke" && b.on("oil_tank") != "") { int o = bikeKind(b.on("oil_tank")); if (hits(t, BK_LO[o] - vector3(0.12f, 0.06f, 0.12f), BK_LO[o] + BK_SIZE[o] + vector3(0.12f, 0.14f, 0.12f)) >= 0.f) { if (b.oil > 0.97f) sideHint = "The oil tank is full"; else offer("bikes:oil", "Pour two-stroke oil into the tank", 0.1f, 1.2f); return true; } }
        if (k == "gascan" && hits(t, vector3(0.62f, 0.52f, -0.16f), vector3(1.3f, 0.86f, 0.16f)) >= 0.f) { EngineClass@ e = t.getEngine(); if (@e != null) { float in_ = info(c).cond * 20.f; if (in_ < 0.05f) sideHint = "The can is empty"; else if (e.getFuel() > e.getFuelCapacity() - 0.05f) sideHint = "The tank is full"; else offer("bikes:can", "Pour gas into it, " + gal(e.getFuel()) + " in there", 0.1f, 1.0f); return true; } }
        int x = b.on("box") == "" ? -1 : bikeKind(b.on("box")), y = b.on("basket") == "" ? -1 : bikeKind(b.on("basket")); for (int i = 0; i < 2; i++) { int q = i == 0 ? x : y; if (q < 0 || tool != T_NONE || hits(t, BK_LO[q], BK_LO[q] + BK_SIZE[q]) < 0.f) continue; if (@c == null) { offer("bikes:open", "Look into the " + lower(BK_TITLE[q]) + (b.boxed.length() == 0 ? "" : ", " + b.boxed.length() + " in it"), 0.1f); return true; } if (boxable(info(c))) { offer("bikes:in", "Put it in the " + lower(BK_TITLE[q]), 0.1f); return true; } }
        if (carryId < 0 && b.onTrailer == 0 && abs(t.getSpeed()) < 0.4f && hits(t, vector3(0.52f, 0.02f, -0.20f), vector3(0.98f, 0.27f, 0.20f)) >= 0.f) { if (!b.stand) { offer("bikes:stand", "Put it up on the stand", 0.25f, 0.5f); return true; } if (b.on("wheel_F") == "" || b.on("wheel_R") == "") sideHint = "It can't come down without its wheels"; else offer("bikes:down", "Take it off the stand", 0.25f, 0.5f); return true; }
        return false;
    }
    bool quick(int s) { string n = BS_ID[s]; return n == "mirrors" || n == "seat" || n == "box" || n == "basket" || n == "battery" || n == "rollers" || n == "belt"; }
    void action(string what)
    {
        Bike@ b = @of != null ? of : theBikes.nearBike(2.6f); if (@b == null) return; BeamClass@ t = b.it(); if (@t == null) return; ItemClass@ c = carried(); EngineClass@ e = t.getEngine();
        if (what == "off" && @aim != null)
        {
            int s = aim.s; string k = b.part[s]; if (k == "" || first(b, s) != "" || carryId >= 0) return; if (@e != null && e.isRunning()) e.switchOff(); ItemClass@ a = spawnItem(k, pos + fwd * 0.7f + vector3(0, 1.1f, 0), 0.f, b.cond[s]); if (@a == null) return; paintItem(a, b.paint[s], color(0.60f, 0.61f, 0.60f, 1), b.dirt);
            b.part[s] = ""; b.cond[s] = 1.f; carryId = a.getId(); play("part_off", pos + fwd * 0.6f, 0.7f); bikeRefit(b); @aim = null; saveSoon(); string note = BS_ID[s] == "belt_cover" ? "" : ""; if (note != "") say(note);
        }
        else if (what == "fit" && @c != null && held != "")
        {
            int s = BK_SLOT[bikeKind(held)]; if (b.part[s] != "" || unfit(b, s, held) != "") return; Item@ it = info(c); b.part[s] = held; b.cond[s] = it.cond; b.paint[s] = it.c1; destroyCarried(); play("part_on", pos + fwd * 0.6f, 0.7f); bikeRefit(b, BS_ID[s] == "wheel_F" ? "fw_" : BS_ID[s] == "wheel_R" ? "rw_" : ""); @aim = null; saveSoon();
        }
        else if (what == "stand") { if (@e != null && e.isRunning()) e.switchOff(); t.setBikeHeld(true); b.stand = t.isBikeHeld(); t.setDoorsLocked(true); play("part_on", pos, 0.5f); saveSoon(); }
        else if (what == "down") { t.setBikeHeld(false); b.stand = false; t.setDoorsLocked(bikeStays(b) != ""); play("part_off", pos, 0.5f); saveSoon(); }
        else if (what == "oil" && @c != null) { Item@ it = info(c); float put = min(it.cond, 1.f - b.oil); it.cond -= put; b.oil += put; play("glug", pos, 0.6f); if (it.cond < 0.03f) { destroyCarried(); say("That was the last of the bottle", 2.f); } bikeApply(b, t); saveSoon(); }
        else if (what == "can" && @c != null && @e != null) { Item@ it = info(c); float put = min(it.cond * 20.f, e.getFuelCapacity() - e.getFuel()); it.cond = max(0.f, it.cond - put / 20.f); e.addFuel(put); b.was = b.fuel = e.getFuel(); play("glug", pos, 0.6f); saveSoon(); }
        else if (what == "open" || what == "in") { @stored = b.boxed; bikeRoom = int(b.on("box") != "" ? bikeNum(b.on("box"), "room", 0.f) : 0.f) + int(b.on("basket") != "" ? bikeNum(b.on("basket"), "room", 0.f) : 0.f); if (what == "in") { if (putAway()) play("door_shut", pos, 0.3f); } else openScreen(SCR_STORE); }
    }

    // ---- what you see of it
    void draw()
    {
        if (!showing || @of == null || spots.length() == 0 || @of.it() == null) return; DS = game.getDisplaySize(); U = DS.y / 1080.f; float k = DS.y < 900.f ? 1.2f : 1.f; int named = 0; bool open = true; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); ImGui::Begin("rigit_bikespots", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
        for (uint i = 0; i < spots.length(); i++) if (spots[i] !is aim) { float a = clamp(1.3f - spots[i].off / 600.f, 0.3f, 0.95f); ring(spots[i], 8.f * k * U, a); bool room = spots[i].off < 110.f && named < 4; for (uint n = 0; n < i && room; n++) if (abs(spots[n].px.y - spots[i].px.y) < 17.f * k * U && abs(spots[n].px.x - spots[i].px.x) < 130.f * k * U) room = false; if (room) named++; if (room) halo(F_BOLD, 15.f * k, spots[i].px + vector2(0, 21.f * k * U), rgb(0xffffff, clamp(1.3f - spots[i].off / 110.f, 0.f, 0.8f)), rgb(0x0d1114, 0.7f), BS_TITLE[spots[i].s]); }
        if (@aim != null)
        {
            box(aim); ring(aim, 12.f * k * U, 1.f); dl.AddCircle(aim.px, 17.f * k * U, rgb(0xffd152, 0.95f), 32, 2.4f * U); int s = aim.s; bool on_ = of.part[s] != ""; int q = on_ ? bikeKind(of.part[s]) : held != "" ? bikeKind(held) : -1; float keep = U; U *= k; float w = 380.f * U, pad = 17.f * U; string title = q >= 0 ? BK_TITLE[q] : BS_TITLE[s], about = q >= 0 ? BK_ABOUT[q] : BS_USE[s];
            float h1 = ImGui::TextSize(F_TEXT, 19.f * U, about, w - 2 * pad).y, h = 62.f * U + h1 + (on_ ? 30.f * U : 0.f) + 30.f * U; bool act = offId.findFirst("bikes:") == 0; string say_ = act ? offText : sideHint; vector2 a(min(aim.px.x + 46.f * U, DS.x - w - 20.f * U), clamp(aim.px.y - h * 0.5f, 90.f * U, DS.y - h - 150.f * U)); dl.AddRectFilled(a, a + vector2(w, h), rgb(0x171b20, 0.93f), 12.f * U); txt(F_BOLD, 24, a + vector2(pad, 13.f * U), C_WHITE, title); txt(F_TEXT, 19, a + vector2(pad, 46.f * U), rgb(0xc3cad0), about, w - 2 * pad);
            if (on_) { float cd = of.cond[s]; vector2 m = a + vector2(pad, h - 54.f * U); dl.AddRectFilled(m, m + vector2(w - 2 * pad - 70.f * U, 7.f * U), rgb(0xffffff, 0.14f), 3.f * U); dl.AddRectFilled(m, m + vector2((w - 2 * pad - 70.f * U) * clamp(cd, 0.02f, 1.f), 7.f * U), condColor(cd), 3.f * U); txt(F_BOLD, 18, m + vector2(w - 2 * pad - 54.f * U, -9.f * U), condColor(cd), int(cd * 100.f + 0.5f) + "%"); } vector2 w0 = a + vector2(pad, h - 33.f * U); if (act) { if (offHold > 0.f && holdTime > 0.f && holdId == offId) dl.AddRectFilled(w0 - vector2(6, 2) * U, w0 + vector2((w - 2 * pad + 12.f * U) * clamp(holdTime / offHold, 0.f, 1.f) - 6.f * U, 26.f * U), rgb(0xffb03a, 0.40f), 5.f * U); txt(F_BOLD, 19, w0, rgb(0xffd152), "Hold E: " + lower(say_.substr(0, 1)) + say_.substr(1)); } else if (say_ != "") txt(F_BOLD, 18, w0, rgb(0xe0a04a), say_, w - 2 * pad); U = keep;
        }
        dl.PopClipRect(); ImGui::End();
    }
    void ring(BikeSpot@ p, float r, float a)
    {
        if (of.part[p.s] == "") { dl.AddCircleFilled(p.px, r, rgb(0x0d1114, 0.35f * a), 20); color g = held != "" ? rgb(0xffd152, a) : rgb(0xffffff, 0.8f * a); dl.AddCircle(p.px, r, g, 20, 2.2f * U); dl.AddLine(p.px - vector2(r * 0.45f, 0), p.px + vector2(r * 0.45f, 0), g, 2.2f * U); dl.AddLine(p.px - vector2(0, r * 0.45f), p.px + vector2(0, r * 0.45f), g, 2.2f * U); return; }
        dl.AddCircleFilled(p.px, r + 1.5f * U, rgb(0x0d1114, 0.78f * a), 24); dl.AddCircle(p.px, r - 0.5f * U, condColor(of.cond[p.s], a), 24, 2.8f * U);
    }
    void box(BikeSpot@ p)
    {
        BeamClass@ t = of.it(); array<vector2> v(8); array<bool> ok(8); color c = rgb(0xffd152, 0.55f); for (int i = 0; i < 8; i++) { vector2 q; ok[i] = game.getScreenPosFromWorldPos(fromBike(t, vector3((i & 1) == 0 ? p.lo.x : p.hi.x, (i & 2) == 0 ? p.lo.y : p.hi.y, (i & 4) == 0 ? p.lo.z : p.hi.z)), q); v[i] = q; }
        for (int i = 0; i < 8; i++) for (int b = 1; b < 8; b *= 2) { int j = i ^ b; if (!ok[i] || !ok[j]) continue; vector2 e = v[j] - v[i]; float l = e.length(); if (l < 8.f * U || l > 4000.f) continue; float n = min(0.22f, 34.f * U / l); dl.AddLine(v[i], v[i] + e * n, c, 2.f * U); }
    }
}
int bikeRoom = 0;      // how much goes into what is open
void bikeItems() { game.defineItem("twostroke", "rigit_bike_twostroke.mesh", vector3(0.091f, 0.226f, 0.062f), 0, 1); for (uint i = 0; i < BK_ID.length(); i++) game.defineItem(BK_ID[i], "rigit_bike_" + BK_ID[i] + ".mesh", BK_SIZE[i], BK_ID[i].findFirst("_wheel") >= 0 ? 2 : 0, max(0.5f, BK_KG[i])); game.defineItem(CHOCK, "rigit_bike_chock.mesh", CHOCK_SIZE, 0, 9); game.defineItem(BRAMP, "rigit_bike_ramp.mesh", BRAMP_SIZE, 0, 11); }
