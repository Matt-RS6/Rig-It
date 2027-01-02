// Rig It: what you put up yourself. A two-post lift that comes on a dolly and gets bolted down wherever there is room, a generator, work lights and the wire that joins
// them, a laptop, an engine hoist of your own (rigit_crane.as). Plugged in by rigit_list_play.as. The models: tools/build_tools.py
//
// Whether a generator runs or a light is wired up stands in the item's condition (1 = no, 0.9 = yes): so it is saved with it, and co-op tells the others without any more words.
// A wired light belongs to the nearest generator in reach. Gas in a generator: Item.fuel, 0 to 1.
const string GENNY = "generator", SPOTLIGHT = "spotlight", POSTLIFT = "postlift", MYHOIST = "shop_hoist", PULLER = "body_puller", CRADLE = "cradle";
const array<string> WORK_ID = {MYHOIST, POSTLIFT, GENNY, SPOTLIGHT, PULLER, CRADLE}, WORK_NAME = {"Engine hoist on wheels", "Two-post lift, 9,000 lb", "Generator, 2,500 watts", "Work light on a stand", "Body puller, hammers and dollies", "Subframe cradle on wheels"}, WORK_SHORT = {"engine hoist", "two-post lift", "generator", "work light", "body puller", "cradle"}, WORK_MESH = {"rigit_hoist.mesh", "rigit_postlift.mesh", "rigit_generator.mesh", "rigit_spotlight.mesh", "rigit_puller.mesh", "rigit_cradle.mesh"};
const array<int> WORK_COST = {320, 2400, 480, 65, 390, 290}; const array<float> WORK_KG = {110, 260, 44, 8, 95, 48}; const array<vector3> WORK_SIZE = {vector3(1.60f, 1.51f, 0.80f), vector3(2.62f, 0.66f, 0.80f), vector3(0.902f, 0.575f, 0.62f), vector3(0.549f, 1.521f, 0.585f), vector3(1.175f, 1.32f, 0.76f), vector3(1.03f, 0.62f, 0.90f)};
int workKind(string k) { return WORK_ID.find(k); }
const float WIRE_MAX = 30.5f, GENNY_HOURS = 40.f * 60.f, GENNY_GAL = 3.f;      // 100 ft; seconds on a full tank; what goes in
bool isOn(ItemClass@ a) { float c = info(a).cond; return c > 0.85f && c < 0.95f; }
Workshop@ theWork = null;

/// One that you bolted down yourself. Works like the one in the garage (rigit_lift.as), and there may be many
class PostLift
{
    vector3 at; float yaw = 0.f; int key = 0, id = -1, going = 0; float since = 0.f, hook = 0.f, hold = 0.f;
    vector3 p(float x, float z, float h = 0.f) { float a = yaw * 0.0174533f; return vector3(at.x + x * cos(a) + z * sin(a), at.y + h, at.z - x * sin(a) + z * cos(a)); }
    BeamClass@ it() { return id < 0 ? null : actorById(id); }
    void show()
    {
        if (@it() != null) return; BeamClass@ t = game.spawnTruck("rigit_lift.truck", at, vector3(0, yaw, 0)); if (@t == null) return; id = t.getInstanceId(); @actors = game.getAllTrucks(); going = 0;
    }
    void hide() { if (@it() != null) { if (coopOn) game.coopShare(key, -1); removeActor(id); } id = -1; going = 0; }
    void run(BeamClass@ l, int dir)
    {
        if (dir != going) { since = now; if (dir > 0) play("lift_on", p(0.65f, 2.05f, 1.2f)); else if (going > 0) play("lift_off", p(0.65f, 2.05f, 1.2f)); } going = dir;
        l.setCommandScriptInput(CMD_UP, dir > 0 ? 1.f : 0.f); l.setCommandScriptInput(CMD_DOWN, dir < 0 ? 1.f : 0.f);
    }
    /// What stands on it, or null
    BeamClass@ guest() { for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i]) && flat(actors[i].getVehiclePosition(), at) < 3.5f && abs(actors[i].getVehiclePosition().y - at.y) < 3.5f) return actors[i]; return null; }
    float ride() { BeamClass@ g = guest(); return @g == null ? 0.f : rigOf(g).rideUp(); }
    void frame(float dt)
    {
        BeamClass@ l = it(); if (@l == null) return; float h = liftHeight(l); hold -= dt; bool mine = !coopOn || game.coopIsMine(key);
        if (going >= 0 && hold <= 0.f) { hold = 0.1f; if (h > 0.29f + ride()) calmOn(at); if (mine && h > 0.29f + ride() && @guest() != null) l.setHookGroupLocked(PAD_HOOK_GROUP, true); }
        if (going == 0) return;
        run(l, going); playLoop(going > 0 ? "lift_up" : "lift_down", p(0.65f, 2.05f, 1.2f), 0.65f * clamp((now - since - 0.25f) / 0.45f, 0.f, 1.f)); hook -= dt;
        if (hook <= 0.f) { hook = 0.25f; for (uint i = 0; i < actors.length(); i++) if (!isLift(actors[i]) && flat(actors[i].getVehiclePosition(), at) < 5.f) actors[i].wakeUp(); if (going > 0 && h < TRAVEL * 0.6f) l.setHookGroupLocked(PAD_HOOK_GROUP, true); if (going < 0 && h < 0.24f + ride()) l.setHookGroupLocked(PAD_HOOK_GROUP, false); }
        if (going < 0 && cradleStops(at)) { run(l, 0); say("It sits on the cradle"); }
        if ((going > 0 && h > TRAVEL - 0.015f) || (going < 0 && h < 0.012f)) run(l, 0);
    }
}
array<PostLift@> postLifts;
/// The one you put up that is nearest to this place, or null
PostLift@ postLiftAt(vector3 p, float r) { PostLift@ best = null; float d = r; for (uint i = 0; i < postLifts.length(); i++) { float e = flat(postLifts[i].at, p); if (e < d && abs(postLifts[i].at.y - p.y) < 4.f) { d = e; @best = postLifts[i]; } } return best; }
bool isPostLift(int id) { for (uint i = 0; i < postLifts.length(); i++) if (postLifts[i].id == id) return true; return false; }
bool upOnPostLift(BeamClass@ t) { if (@t == null) return false; PostLift@ l = postLiftAt(t.getVehiclePosition(), 3.5f); BeamClass@ a = @l == null ? null : l.it(); return @a != null && liftHeight(a) > 0.15f; }
/// Where it stands when the game is saved: a raised one goes back to the floor
vector3 onTheFloor(BeamClass@ t, vector3 axle) { PostLift@ l = postLiftAt(t.getVehiclePosition(), 3.5f); if (@l != null && axle.y > l.at.y + 0.1f) axle.y = l.at.y + 0.02f; return axle; }

const array<string> THIRDS = {"front", "middle", "back"};
class Lead { array<Ogre::SceneNode@> n; vector3 a, b; int lamp = -1, item = -1, from = -1; }
/// Called at the end of defineItems(): they have to be known before the save is read
void workItems() { bikeItems(); haulItems(); for (uint i = 0; i < WORK_ID.length(); i++) game.defineItem(WORK_ID[i], WORK_MESH[i], WORK_SIZE[i], 0, WORK_KG[i]); }
class Workshop : Feature
{
    array<Lead@> leads; Lead@ mine = null; array<int> lamps; int endOf = -1; float tick = 0.f, tShare = 0.f; string told = "", given = ";"; dictionary glow; bool wasE = false;
    Workshop() { id = "work"; @theWork = this; }
    void begin() override
    {
        told = ""; int no = -1;                           // gas in the generator, wear of the clutch on the cradle: the save has it, but reads it back for parts only
        for (uint i = 0; i < things.length(); i++) if (WORK_ID.find(things[i].getKind()) >= 0 && saveNo.get("" + things[i].getId(), no) && db.exists("item" + no + "look")) { array<string>@ f = db.getString("item" + no + "look").split("|"); if (f.length() > 3) info(things[i]).fuel = clamp(float(parseFloat(f[3])), 0.f, 1.f); }
    }
    void leave() override { postLifts.resize(0); for (uint i = 0; i < leads.length(); i++) clear(leads[i]); leads.resize(0); if (@mine != null) clear(mine); @mine = null; lamps.resize(0); endOf = -1; glow.deleteAll(); told = ""; }

    // ---------------------------------------------------------------- the save, and the others
    string text() { string s = ""; for (uint i = 0; i < postLifts.length(); i++) s += postLifts[i].key + " " + spot(postLifts[i].at) + " " + num(postLifts[i].yaw) + ";"; return s; }
    void read(string s)
    {
        array<string>@ a = s.split(";"); array<PostLift@> now_; for (uint i = 0; i < a.length(); i++)
        {
            array<string>@ f = a[i].split(" "); if (f.length() < 5) continue; int k = parseInt(f[0]); if (k > 65000) k = 60000 + k % 1000; PostLift@ l = null; for (uint j = 0; j < postLifts.length(); j++) if (postLifts[j].key == k) @l = postLifts[j];
            if (@l == null) { @l = PostLift(); l.key = k; l.at = vector3(parseFloat(f[1]), parseFloat(f[2]), parseFloat(f[3])); l.yaw = parseFloat(f[4]); } now_.insertLast(l);
        }
        for (uint i = 0; i < postLifts.length(); i++) { bool stay = false; for (uint j = 0; j < now_.length(); j++) stay = stay || now_[j] is postLifts[i]; if (!stay) postLifts[i].hide(); } postLifts = now_; told = text();
    }
    void save(LocalStorageClass@ d) override { d.setString("work_lifts", postLifts.length() == 0 ? "-" : text()); d.setString("work_given", given); }
    void load(LocalStorageClass@ d) override { postLifts.resize(0); if (d.exists("work_lifts")) read(d.getString("work_lifts")); given = d.exists("work_given") ? d.getString("work_given") : ";"; }
    /// A warehouse comes with lifts: two behind its two doors, one in the warehouse behind the garage, which has a lift next door. Sold, they stay there
    void outfit()
    {
        for (uint i = 0; i < homes.length(); i++)
        {
            Place@ h = homes[i]; if (h.kind != HK_WAREHOUSE && h.kind != HK_ANNEX) continue; bool has = given.findFirst(";" + h.id + ";") >= 0;
            if (has && !h.mine) { for (int j = int(postLifts.length()) - 1; j >= 0; j--) if (h.has(postLifts[j].at, -0.5f)) { postLifts[j].hide(); postLifts.removeAt(j); } given = join(given.split(";" + h.id + ";"), ";"); saveSoon(); }
            if (has || !h.mine) continue; bool annex = h.kind == HK_ANNEX, free_ = true; array<vector3> at; if (annex) at.insertLast(h.p(-19.f, -1.5f, 0.02f)); else { at.insertLast(h.p(-9.f, -4.6f, 0.02f)); at.insertLast(h.p(-9.f, 4.6f, 0.02f)); }
            for (uint n = 0; n < at.length(); n++) for (uint j = 0; j < actors.length(); j++) if (hasFrame(actors[j]) && flat(actors[j].getVehiclePosition(), at[n]) < 5.f) free_ = false; if (!free_) continue;          // later, when nothing stands there
            for (uint n = 0; n < at.length(); n++) { if (@postLiftAt(at[n], 5.f) != null) continue; PostLift l; l.at = at[n]; l.yaw = annex ? h.yaw - 90.f : h.yaw; l.key = freeKey(); postLifts.insertLast(l); }
            given += h.id + ";"; saveSoon();
        }
    }
    int freeKey() { int k = 60000 + game.coopMe() % 5 * 1000; while (true) { bool used = false; for (uint i = 0; i < postLifts.length(); i++) if (postLifts[i].key == k) used = true; if (!used) return k; k++; } return k; }
    void hear(array<string>@ f) { if (f.length() > 1) read(f[1]); }

    // ---------------------------------------------------------------- wires
    void clear(Lead@ l) { for (uint i = 0; i < l.n.length(); i++) hideNode(l.n[i]); l.n.resize(0); if (l.lamp >= 0) { game.setLamp(l.lamp, false); lamps.insertLast(l.lamp); l.lamp = -1; } }
    /// From a to b along the ground, both ends hanging down from where they are plugged in
    void lay(Lead@ l, vector3 a, vector3 b)
    {
        if (l.n.length() > 0 && flat(l.a, a) < 0.04f && flat(l.b, b) < 0.04f && abs(l.a.y - a.y) < 0.04f && abs(l.b.y - b.y) < 0.04f) return; l.a = a; l.b = b; const int N = 8; if (l.n.length() == 0) for (int i = 0; i < N; i++) { Ogre::SceneNode@ q = spawnProp("rigit_wire.mesh", a, 0.f); if (@q == null) return; l.n.insertLast(q); }
        vector3 d(b.x - a.x, 0, b.z - a.z), s(-d.z, 0, d.x); float len = d.length(); if (len > 0.01f) s = s * (1.f / len); array<vector3> q; q.insertLast(a);
        for (int i = 1; i < N; i++) { float f = (i - 0.5f) / (N - 1.f); vector3 m = a + (b - a) * f + s * (sin(f * 6.2832f) * min(0.45f, len * 0.06f)); m.y = game.getSurfaceHeight(vector3(m.x, max(a.y, b.y) + 0.6f, m.z)) + 0.012f; if (m.y > max(a.y, b.y) + 0.5f) m.y = a.y + (b.y - a.y) * f; q.insertLast(m); } q.insertLast(b);
        for (int i = 0; i < N; i++) { vector3 e = q[i + 1] - q[i]; float w = max(0.01f, e.length()); l.n[i].setPosition(q[i]); l.n[i].setOrientation(quaternion(radian(atan2(-e.z, e.x)), vector3(0, 1, 0)) * quaternion(radian(asin(clamp(e.y / w, -1.f, 1.f))), vector3(0, 0, 1))); l.n[i].setScale(vector3(w, 1, 1)); l.n[i].setVisible(true); }
    }
    vector3 outlet(ItemClass@ g) { return g.getPosition() + g.getRotation() * vector3(-0.20f, -0.05f, -0.25f); }
    vector3 plug(ItemClass@ s) { return s.getPosition() + s.getRotation() * vector3(0.f, -0.45f, 0.f); }
    ItemClass@ gennyFor(ItemClass@ s) { ItemClass@ best = null; float d = WIRE_MAX; for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == GENNY) { float e = flat(things[i].getPosition(), s.getPosition()); if (e < d) { d = e; @best = things[i]; } } return best; }
    void setOn(ItemClass@ a, bool on) { info(a).cond = on ? 0.9f : 1.f; saveSoon(); }

    // ---------------------------------------------------------------- every frame
    void frame(float dt) override
    {
        tick -= dt; bool slow = tick <= 0.f; if (slow) tick = 0.3f; if (slow && !coopGuest && homes.length() > 0) outfit();
        for (uint i = 0; i < postLifts.length(); i++) { PostLift@ l = postLifts[i]; if (slow) { float d = flat(l.at, pos); if (d < 420.f) l.show(); else if (d > 520.f) l.hide(); } l.frame(dt); }
        if (coopOn)
        {
            for (uint i = 0; i < postLifts.length(); i++) { PostLift@ l = postLifts[i]; if (l.id < 0) continue; game.coopShare(l.key, l.id); if (!slow) continue; bool mine = game.coopIsMine(l.key); if (!mine && l.going != 0) { game.coopClaim(l.key); mine = true; }
                BeamClass@ g = l.guest(); int k = @g == null ? 0 : keyOf(rigOf(g)); if (k == 0 || game.coopDriver(k) >= 0 || game.coopIsMine(k) == mine) continue; if (mine && l.going != 0) game.coopClaim(k); else if (!mine) game.coopClaim(l.key); }      // the lift and what stands on it go together
            if (slow && text() != told) { told = text(); game.coopSend("W" + TB + told); }
        }
        // generators
        for (uint i = 0; i < things.length(); i++)
        {
            ItemClass@ a = things[i]; string k = a.getKind(); if (k != GENNY || !isOn(a)) continue; Item@ it = info(a); if (!coopGuest) it.fuel -= dt / GENNY_HOURS; float d = flat(a.getPosition(), pos);
            if (it.fuel <= 0.f) { it.fuel = 0.f; setOn(a, false); play("part_off", a.getPosition(), 0.6f); if (d < 60.f) say("The generator has run dry"); continue; }
            if (d < 70.f) { playLoop("generator", a.getPosition(), 0.8f); }
        }
        // lights and their wires
        if (slow)
        {
            array<Lead@> keep; for (uint i = 0; i < things.length(); i++)
            {
                ItemClass@ s = things[i]; if (s.getKind() != SPOTLIGHT) continue; bool wired = isOn(s); ItemClass@ g = wired ? gennyFor(s) : null; float d = flat(s.getPosition(), pos); if (wired && @g == null && d < 60.f && carryId != s.getId()) { setOn(s, false); wired = false; }
                bool lit = wired && @g != null && isOn(g); string gk = "" + s.getId(); if (lit != glow.exists(gk)) { if (lit) { glow.set(gk, 1); s.attach("rigit_spotlight_on.mesh", vector3(0, 0, 0)); if (d < 40.f) play("click", s.getPosition(), 0.4f); } else { glow.delete(gk); s.detachAll(); } }
                if (!wired || @g == null || d > 160.f) continue; Lead@ l = null; for (uint j = 0; j < leads.length(); j++) if (leads[j].item == s.getId()) @l = leads[j]; if (@l == null) { @l = Lead(); l.item = s.getId(); } l.from = g.getId(); lay(l, outlet(g), plug(s)); keep.insertLast(l);
                if (lit) { if (l.lamp < 0) { if (lamps.length() > 0) { l.lamp = lamps[lamps.length() - 1]; lamps.removeLast(); } else if (keep.length() <= 6) l.lamp = game.addLamp(s.getPosition(), color(1.f, 0.95f, 0.84f, 1), 26.f, 62.f); } if (l.lamp >= 0) { vector3 x = s.getRotation() * vector3(1, -0.16f, 0); game.aimLamp(l.lamp, s.getPosition() + s.getRotation() * vector3(0.1f, 0.67f, 0), x); game.setLamp(l.lamp, true); } }
                else if (l.lamp >= 0) game.setLamp(l.lamp, false);
            }
            for (uint j = 0; j < leads.length(); j++) { bool stay = false; for (uint i = 0; i < keep.length(); i++) stay = stay || keep[i] is leads[j]; if (!stay) clear(leads[j]); } leads = keep;
        }
        // the end in your hand
        if (endOf >= 0) { ItemClass@ g = itemById(endOf); if (tool != T_WIRE || @g == null) letGo(); else { if (@mine == null) @mine = Lead(); float d = flat(g.getPosition(), pos); if (d > WIRE_MAX) { say("The wire is 100 feet long, no more"); letGo(); } else lay(mine, outlet(g), pos + fwd * 0.35f + vector3(0, 0.95f, 0)); } }
    }
    void letGo() { endOf = -1; if (@mine != null) { clear(mine); @mine = null; } }

    // ---------------------------------------------------------------- what you can do
    void offers(BeamClass@ t) override
    {
        if (@me != null || menuId != "") return; ItemClass@ c = carried();
        if (@c != null)
        {
            string k = c.getKind(); if (k == POSTLIFT) { string why = roomFor(c); if (why == "") offer("work:put", "Bolt the lift down here", 0.1f, 1.8f); else if (sideHint == "") sideHint = why; }
            if (k == "gascan" && info(c).cond > 0.01f) for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == GENNY && flat(things[i].getPosition(), pos) < 1.7f && hitItem(things[i]) >= 0.f && info(things[i]).fuel < 0.97f) offer("work:fill:" + things[i].getId(), "Fill up the generator, " + gal(info(things[i]).fuel * GENNY_GAL * 3.785f) + " in it", 0.1f);
            return;
        }
        for (uint i = 0; i < things.length(); i++)
        {
            ItemClass@ a = things[i]; string k = a.getKind(); if ((k != GENNY && k != SPOTLIGHT) || flat(a.getPosition(), pos) > 1.8f || hitItem(a) < 0.f) continue; int n = a.getId();
            if (tool == T_WIRE)
            {
                if (k == GENNY) offer(endOf == n ? "work:let" : "work:end:" + n, endOf == n ? "Put the wire back" : "Plug the wire in", 0.05f);
                else if (isOn(a)) offer("work:cut:" + n, "Unplug the work light", 0.05f); else if (endOf >= 0) offer("work:join:" + n, "Plug in the work light", 0.05f); else sideHint = "Start at a generator"; return;
            }
            if (k == GENNY) { offer("work:run:" + n, isOn(a) ? "Switch it off" : "Pull the cord", 0.05f, isOn(a) ? 0.f : 0.7f); offerTap("pick:" + n, "Take the generator"); sideHint = gal(info(a).fuel * GENNY_GAL * 3.785f) + " of gas" + (isOn(a) ? "" : ". Hold to start it, tap to take it along"); return; }
            if (sideHint == "" && !isOn(a)) sideHint = "The wire tool runs a wire from a generator to it";
        }
        offerPull(t); PostLift@ l = postLiftAt(pos, 5.f); BeamClass@ b = @l == null ? null : l.it(); if (@b == null) return; vector3 ctl = l.p(0.65f, 2.05f), other = l.p(0.65f, -2.05f);
        if (flat(ctl, pos) < 1.25f && on(l.p(0.65f, 2.05f, 1.2f), 0.6f)) { offer("work:up", l.going > 0 ? "Stop" : "Raise", 0.05f); sideHint = "Q: " + (l.going < 0 ? "stop" : "lower") + "      Lift " + feetIn(liftHeight(b)) + (l.going > 0 ? "  RAISING" : l.going < 0 ? "  LOWERING" : ""); bool q = inputs.isKeyDown(KC_Q); if (q && !wasE) l.run(b, l.going < 0 ? 0 : -1); wasE = q; }
        else if (flat(other, pos) < 1.4f && on(l.p(0.65f, -2.05f, 1.2f), 0.6f) && tool == T_WRENCH && l.going == 0 && liftHeight(b) < 0.05f && @l.guest() == null) offer("work:down", "Unbolt the lift", 0.05f, 2.5f);
    }
    /// The lift goes where its dolly is, across the way you look. Why it can't, or ""
    string roomFor(ItemClass@ c)
    {
        vector3 m = c.getPosition(); m.y -= c.getHalfSize().y; if (@postLiftAt(m, 5.0f) != null || (shopMine() && flat(m, gLift) < 5.f)) return "Too close to the other lift"; vector3 x(fwd.x, 0, fwd.z); x = x.normalisedCopy(); vector3 z(-x.z, 0, x.x); vector3 mid = placeFor(c); float lo = 99.f, hi = -99.f;
        for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) { float h = game.getSurfaceHeight(mid + x * (i * 0.8f) + z * (j * 0.85f) + vector3(0, 0.5f, 0)) - m.y; if (flat(mid + x * (i * 0.8f) + z * (j * 0.85f), c.getPosition()) < 1.5f) continue; lo = min(lo, h); hi = max(hi, h); }
        if (hi - lo > 0.14f) return "The lift needs a level floor, 14 by 12 feet"; for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i]) && flat(actors[i].getVehiclePosition(), mid) < 4.2f) return "There is something in the way";
        array<vector3> to = {mid + x * 0.65f + z * 2.3f, mid + x * 0.65f - z * 2.3f, mid + x * 2.2f, mid - x * 2.2f}; for (uint i = 0; i < to.length(); i++) if (!game.isClear(mid + vector3(0, 1.1f, 0), to[i] + vector3(0, 1.1f, 0))) return "A wall is in the way"; return "";
    }
    vector3 placeFor(ItemClass@ c) { vector3 m = c.getPosition(); m.y = game.getSurfaceHeight(vector3(pos.x, pos.y + 0.3f, pos.z)); return m; }
    void action(string what, BeamClass@ t) override
    {
        array<string>@ f = what.split(":"); ItemClass@ a = f.length() > 1 ? itemById(parseInt(f[1])) : null;
        if (f[0] == "put")
        {
            ItemClass@ c = carried(); if (@c == null || c.getKind() != POSTLIFT || roomFor(c) != "") return; PostLift l; l.at = placeFor(c) + vector3(0, 0.02f, 0); float y = -atan2(fwd.z, fwd.x) * 57.29578f; if (@homeIn != null) y = homeIn.yaw + floor((y - homeIn.yaw) / 90.f + 0.5f) * 90.f; else if (inGarage(pos)) y = gYaw + floor((y - gYaw) / 90.f + 0.5f) * 90.f; l.yaw = y; int k = 60000 + game.coopMe() % 5 * 1000; bool free_ = false; while (!free_) { k++; free_ = true; for (uint i = 0; i < postLifts.length(); i++) if (postLifts[i].key == k) free_ = false; } l.key = k;
            dropItem(carryId); carryId = -1; postLifts.insertLast(l); l.show(); playFor("ratchet", 1.2f, l.at, 0.8f); play("clang", l.at, 0.7f); good("The lift is bolted down. Drive in between the posts, the controls are on the one with the box"); saveSoon();
        }
        else if (f[0] == "down") { PostLift@ l = postLiftAt(pos, 5.f); if (@l == null) return; vector3 at = l.at; float y = l.yaw; l.hide(); postLifts.removeAt(postLifts.findByRef(l)); spawnItem(POSTLIFT, at + vector3(0, 0.03f, 0), y + 90.f); play("clang", at, 0.7f); good("The lift is back on its dolly"); saveSoon(); }
        else if (f[0] == "up") { PostLift@ l = postLiftAt(pos, 5.f); BeamClass@ b = @l == null ? null : l.it(); if (@b != null) { if (coopOn) game.coopClaim(l.key); l.run(b, l.going > 0 ? 0 : 1); } }
        else if (f[0] == "fill" && @a != null) { ItemClass@ c = carried(); if (@c == null) return; Item@ g = info(a), i = info(c); float want = (1.f - g.fuel) * GENNY_GAL * 3.785f, have = i.cond * 20.f, put = min(want, have); g.fuel += put / (GENNY_GAL * 3.785f); i.cond = clamp((have - put) / 20.f, 0.f, 1.f); playFor("glug", 1.4f, a.getPosition(), 0.7f); good("The generator has " + gal(g.fuel * GENNY_GAL * 3.785f) + " in it"); saveSoon(); }
        else if (f[0] == "run" && @a != null) { if (isOn(a)) { setOn(a, false); play("part_off", a.getPosition(), 0.6f); } else { play("pull_cord", a.getPosition(), 0.9f); if (info(a).fuel <= 0.005f) { bad("No gas in it. A gas can fills it up"); return; } setOn(a, true); } }
        else if (f[0] == "end" && @a != null) { endOf = a.getId(); play("click", pos); say("Now take the wire to a work light", 3.f); }
        else if (f[0] == "pull" && f.length() > 2) { BeamClass@ b = actorById(parseInt(f[1])); if (@b == null) return; b.pullStraight(parseInt(f[2]), 0.45f); play("clang", pos + fwd, 0.8f); playFor("ratchet", 0.5f, pos + fwd, 0.6f); bentTick = 0.f; b.getEngine(); saveSoon(); if (b.getBent(parseInt(f[2])) < 0.012f) good("That's straight again"); }
        else if (f[0] == "let") { letGo(); play("click", pos); }
        else if (f[0] == "join" && @a != null) { ItemClass@ g = itemById(endOf); letGo(); if (@g == null) return; if (gennyFor(a) !is g && @gennyFor(a) != null && flat(gennyFor(a).getPosition(), a.getPosition()) < flat(g.getPosition(), a.getPosition())) say("It takes its power from the nearer generator", 3.f); setOn(a, true); play("click", a.getPosition()); if (!isOn(gennyFor(a))) say("Plugged in. The generator isn't running", 3.f); tick = 0.f; }
        else if (f[0] == "cut" && @a != null) { setOn(a, false); play("click", a.getPosition()); tick = 0.f; }
    }
    // ---------------------------------------------------------------- body work
    float bentTick = 0.f; array<float> bent = {0.f, 0.f, 0.f}; int bentId = -1;
    void offerPull(BeamClass@ t)
    {
        if (@t == null || !hasFrame(t) || abs(t.getSpeed()) > 0.3f || tradeLocks(rigOf(t)) || (tool != T_NONE && tool != T_WRENCH)) return; Rig@ r = rigOf(t); vector3 l = toTruck(t, pos); if (offBody(r, t, pos) > 1.3f) return; ItemClass@ q = null; for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == PULLER && offBody(r, t, things[i].getPosition()) < 2.6f) @q = things[i]; if (@q == null) return;
        bentTick -= frameTime; if (bentTick <= 0.f || bentId != r.id) { bentTick = 0.6f; bentId = r.id; for (int i = 0; i < 3; i++) bent[i] = t.getBent(i); }
        float at = clamp((l.x + 0.9f) / (r.tail() + 0.9f), 0.f, 0.999f); int n = int(at * 3.f); vector3 p = fromTruck(t, vector3(l.x, 0.75f, l.z > 0.f ? 0.8f : -0.8f)); if (aimOff(p) > 0.75f) return;
        if (bent[n] < 0.012f) { if (sideHint == "") sideHint = bent[0] + bent[1] + bent[2] < 0.03f ? "Straight as the day it was built" : "The " + THIRDS[n] + " is straight. The " + THIRDS[bent[0] > bent[2] ? (bent[0] > bent[1] ? 0 : 1) : bent[2] > bent[1] ? 2 : 1] + " isn't"; return; }
        offer("work:pull:" + r.id + ":" + n, "Pull the " + THIRDS[n] + " straight", 0.55f, 2.2f); if (sideHint == "") sideHint = pct(min(1.f, bent[n])) + " of the metal here is bent";
    }
    // ---------------------------------------------------------------- the laptop
    void laptop()
    {
        BeamClass@ t = nearestRig(3.2f); Rig@ r = @t == null ? null : rigOf(t); bool ecu = @r != null && !tradeLocks(r) && programmable(r); play("click"); if (!ecu) { homeComputer(); return; }
        openMenu("work", "LAPTOP"); menuNote = "Its cable fits the engine computer of the " + (isKumo(r) ? "Kumo" : "truck") + " beside you."; menuLine("Tune the engine computer", ""); menuLine("Parts, online", "");
    }
    void menu(int n) override { closeMenu(); if (n == 0) { BeamClass@ t = nearestRig(3.2f); if (@t != null) tuneFrom(rigOf(t)); } else if (n == 1) homeComputer(); }
}
BeamClass@ nearestRig(float r) { BeamClass@ best = null; float d = r; for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i])) { vector3 l = toTruck(actors[i], pos); float e = max(max(-1.f - l.x, l.x - rigOf(actors[i]).tail()), abs(l.z) - 0.95f); if (e < d) { d = e; @best = actors[i]; } } return best; }
