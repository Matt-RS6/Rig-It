// Rig It: junk yards. A row of wrecks behind six of the towns. Pull what you need with the wrench, pay at the gate. Whoever leaves without paying
// finds the bill on the phone, and pays double before the gate opens again. Included by rigit_list_play.as.

const array<int> YARD_AT = {17, 14, 23, 6, 2, 3}; const array<string> YARD_NAME = {"Bend Auto Salvage", "Copper Fork Wrecking", "Sunfield U-Pull", "Dunmore Scrap & Iron", "Pine Hollow Parts", "Millbrook Salvage"};
class Owed { string kind; int cost = 0, item = -1; }

JunkYard@ theYard = null;
/// Which wreck does he stand at with the wrench? The one he owns otherwise, see workTruck()
BeamClass@ yardTruck() { if (@theYard == null || theYard.at < 0 || theYard.row_.length() == 0 || flat(theYard.spot, pos) > 60.f) return null; BeamClass@ t = truckHere(); if (@t == null || flat(t.getVehiclePosition(), pos) > 6.f) return null; for (uint i = 0; i < theYard.row_.length(); i++) if (theYard.row_[i].r.id == t.getInstanceId()) return t; return null; }
bool yardRig(Rig@ r) { if (@theYard == null) return false; for (uint i = 0; i < theYard.row_.length(); i++) if (theYard.row_[i].r is r) return true; return false; }
void yardOff(Rig@ r, ItemClass@ a) { if (yardRig(r)) theYard.took(a); }
void yardBack(Rig@ r, ItemClass@ a) { if (yardRig(r)) theYard.gave(a.getId()); }
/// For the phone: every yard with the way there
bool yardRows(Phone@ p) { p.head("Junk yards"); for (uint i = 0; i < YARD_AT.length(); i++) { vector3 q = DEPOT_PARK[YARD_AT[i]]; if (p.row(YARD_NAME[i], DEPOT_TOWN[YARD_AT[i]] + ", " + formatFloat(flat(q, pos) / 1609.f, "", 0, 1) + " miles")) { way = vector2(q.x, q.z); hasWay = true; closeScreen(); good("Waypoint set to " + YARD_NAME[i]); return true; } } return false; }

class JunkYard : Feature
{
    int at = -1, day = -1, man = -1, debt = 0, debtAt = -1; array<Ride@> row_; array<vector3> places; float yaw = 0.f; vector3 spot, manAt; array<Ogre::SceneNode@> props; array<Owed@> owed; bool told = false;
    JunkYard() { id = "junk"; @theYard = this; }
    void leave() override { row_.resize(0); props.resize(0); owed.resize(0); at = day = man = debtAt = -1; debt = 0; told = false; }
    int bill() { int s = 0; for (uint i = 0; i < owed.length(); i++) s += owed[i].cost; return s; }
    int priceOf(Item@ it) { float v = kindCost(it.kind); if (@it.eng != null) v = engineCost(it.eng); return max(2, int(v * (0.07f + 0.24f * it.cond) + 0.5f)); }
    void took(ItemClass@ a) { Owed o; o.kind = a.getKind(); o.item = a.getId(); o.cost = priceOf(info(a)); owed.insertLast(@o); say(upper1(itemTitle(o.kind)) + ", " + pct(info(a).cond) + ". That's " + cash(o.cost) + ", " + cash(bill()) + " in all at the gate", 4.f); }
    void gave(int item) { for (int i = int(owed.length()) - 1; i >= 0; i--) if (owed[i].item == item) owed.removeAt(i); }

    /// Nobody brings these back for being good
    Rig@ wreck()
    {
        Rig@ r = someRig(false); for (uint i = 0; i < NS; i++) { if (r.kind[i] == "") continue; r.cond[i] = clamp(roll(-0.05f, 0.95f), 0.06f, 0.92f); r.dirt[i] = roll(0.45f, 1.f); r.deco[i] = ""; if (i != uint(S_CAB) && i != uint(S_ENGINE) && roll(0.f, 1.f) < 0.24f) r.kind[i] = ""; } if (r.has(S_ENGINE) && roll(0.f, 1.f) < 0.45f) { Rig e; moveOver(r, e, S_ENGINE); }
        r.oil = r.water = r.fluid = 0.f; for (int c = 0; c < 4; c++) r.psi[c] = roll(0.f, 9.f); return r;
    }
    void shut() { for (uint i = 0; i < row_.length(); i++) { row_[i].id = row_[i].r.id; if (row_[i].id >= 0) doze(row_[i]); } row_.resize(0); if (man >= 0) { game.removePerson(man); man = -1; } for (uint i = 0; i < props.length(); i++) hideNode(props[i]); props.resize(0); at = -1; }
    void prop(string mesh, vector3 p, float y, vector3 s = vector3(1, 1, 1)) { Ogre::SceneNode@ n = spawnProp(mesh, p, y); if (@n == null) return; n.setScale(s); props.insertLast(n); }
    void hulk(string mesh, vector3 p, float y, vector3 s)
    {
        string n = "rigit_hulk_" + (propSerial++) + "_" + formatInt(int(game.getTime() * 1000.f) % 100000000); Ogre::Entity@ e = game.getSceneManager().createEntity(n, mesh); if (@e == null) return; Ogre::SceneNode@ o = game.getSceneManager().getRootSceneNode().createChildSceneNode(n, p, yawQ(y)); e.setRenderingDistance(420.f); o.attachObject(e); o.setScale(s); props.insertLast(o);
        Ogre::SubEntityArray@ b = e.getSubEntities(); if (@b != null && b.length() > 0) b[0].setMaterial(Ogre::MaterialManager::getSingleton().getByName("rigit_car_paint_" + int(roll(0.f, 9.99f)), "RigItItemsRG"));
    }
    void open(int n)
    {
        at = n; day = dayCount; told = false; places = rowNear(DEPOT_PARK[YARD_AT[n]], 6, yaw); game.log("[RigIt] yard in " + DEPOT_TOWN[YARD_AT[n]] + ", room for " + places.length()); if (places.length() < 3) { places.resize(0); return; }
        spot = places[0]; prop("rigit_yard.mesh", spot, yaw); manAt = spot + yawV(yaw, -2.2f, 1.1f); manAt.y = spot.y; array<int> k(LK_N); for (int i = 0; i < LK_N; i++) k[i] = 0; k[LK_SKIN] = 2; k[LK_HAIR] = 1; k[LK_HAIRC] = 4; k[LK_TOP] = 9; k[LK_TOPC] = 16; k[LK_BEARD] = 2; k[LK_LEGSC] = 5; man = game.addPerson(lookText(k), manAt, yaw + 180.f);
        for (uint i = 1; i < places.length(); i++) { Ride q; @q.r = wreck(); q.whose = 4; q.at = places[i]; q.yaw = yaw + roll(-7.f, 7.f); q.fuel = 0.f; row_.insertLast(@q); }
        // piles of what is past pulling
        const array<string> hull = {"sedan", "hatch", "wagon", "coupe", "van", "suv", "pickup"}; for (uint i = 0; i < places.length(); i++) { vector3 p = places[i] + yawV(yaw, 8.5f + roll(-0.4f, 0.4f), 0.f); float y0 = game.getGroundHeight(p); if (abs(y0 - places[i].y) > 1.6f || game.getSurfaceHeight(p + vector3(0, 6, 0)) > y0 + 0.5f) continue; vector3 w, u; float o = game.nearestLane(p, w, u); if (o >= 0.f && o < 6.f) continue; int high = 1 + int(roll(0.f, 2.99f)); for (int h = 0; h < high; h++) hulk("rigit_car_" + hull[int(roll(0.f, 6.99f))] + ".mesh", vector3(p.x, y0 + 0.02f + 0.62f * h, p.z), yaw + (roll(0.f, 1.f) < 0.5f ? 0.f : 180.f) + roll(-6.f, 6.f), vector3(1.f, 0.42f, 1.f)); }
    }
    void frame(float dt) override
    {
        int n = -1; for (uint i = 0; i < YARD_AT.length(); i++) if (flat(DEPOT_PARK[YARD_AT[i]], pos) < 190.f) n = i; if (n >= 0 && at < 0 && tutStep < 0) open(n);
        for (int i = int(owed.length()) - 1; i >= 0; i--) if (@itemById(owed[i].item) == null) owed[i].item = -1;      // fitted, sold or in a pack: still not paid
        if (at < 0) return; float d = flat(spot, pos); for (uint i = 0; i < row_.length(); i++) if (row_[i].r.id >= 0) row_[i].id = row_[i].r.id; if (row_.length() > 0) around(row_, 95.f, 170.f);
        if (owed.length() > 0 && d > 75.f && !told) { told = true; bad("You haven't paid for " + (owed.length() == 1 ? "that part" : "those " + owed.length() + " parts")); }
        if (owed.length() > 0 && d > 150.f) { debt += bill() * 2; debtAt = at; owed.resize(0); phoneText(YARD_NAME[at], "I got your plate on camera. That's " + cash(debt) + " now, twice the price. Until then my gate is closed to you.", "way " + int(spot.x) + " " + int(spot.z)); wanted("Stealing parts from a junk yard"); saveSoon(); } if (d < 60.f) told = false;
        if (n < 0 && flat(DEPOT_PARK[YARD_AT[at]], pos) > 240.f) shut(); else if (n >= 0 && n != at) shut(); else if (day != dayCount && d > 120.f && owed.length() == 0) shut();
    }
    void offers(BeamClass@ t) override { if (@me != null || man < 0) return; if (flat(manAt, pos) < 2.8f && on(manAt + vector3(0, 1.2f, 0), 0.6f)) offer("junk:talk", owed.length() > 0 ? "Pay " + cash(bill()) + " for " + (owed.length() == 1 ? "the part" : owed.length() + " parts") : "Talk to the yard man", 0.4f); }
    void action(string what, BeamClass@ t) override
    {
        if (debt > 0) { openMenu("junk", upper(YARD_NAME[at])); menuNote = "\"You again. You owe me " + cash(debt) + ".\""; menuLine("Pay it", cash(debt)); menuLine("Not today"); return; }
        if (owed.length() > 0) { int b = bill(); if (!spend(b, "the parts")) return; int n = owed.length(); owed.resize(0); play("cash"); good(n == 1 ? "Paid. It's yours" : "Paid. All " + n + " are yours"); saveSoon(); return; }
        openMenu("junk", upper(YARD_NAME[at])); ItemClass@ c = carried(); menuNote = "\"Bring your own wrench. Walk the row, take off what you like, pay me on the way out. Whatever you break is yours too.\"\n\nNew wrecks come in every day."; menuLine("Got it");
    }
    void menu(int n) override { string l = n < 0 ? "" : menuItems[n]; closeMenu(); if (l == "Pay it" && spend(debt, "the old bill")) { debt = 0; debtAt = -1; play("cash"); good("\"Alright. Clean slate.\""); saveSoon(); } }
    void draw(float dt) override
    {
        if (at < 0 || @me != null || owed.length() == 0 || screen != SCR_NONE) return; thePhone.layer("rigit_yard"); vector2 s(330 * U, 34 * U * (min(owed.length(), 6) + 1) + 20 * U), a(DS.x - s.x - 28 * U, DS.y * 0.30f); fillBox(a, s, rgb(0x15191b, 0.88f), 10); float y = a.y + 10 * U; for (uint i = 0; i < owed.length() && i < 6; i++) { txt(F_TEXT, 20, vector2(a.x + 16 * U, y), color(0.9f, 0.9f, 0.88f, 1), i == 5 && owed.length() > 6 ? "and " + (owed.length() - 5) + " more" : upper1(itemTitle(owed[i].kind))); if (i < 5 || owed.length() <= 6) txtRight(F_BOLD, 20, vector2(a.x + s.x - 16 * U, y), color(1, 1, 1, 1), cash(owed[i].cost)); y += 34 * U; }
        txt(F_BOLD, 21, vector2(a.x + 16 * U, y), rgb(0xf0b93c), "To pay at the gate"); txtRight(F_BOLD, 21, vector2(a.x + s.x - 16 * U, y), rgb(0xf0b93c), cash(bill())); thePhone.endLayer();
    }
    void save(LocalStorageClass@ d) override { d.setInt("junk_debt", debt + bill()); }      // leaving the game is no way out either
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("junk_debt")) debt = d.getInt("junk_debt"); }
}
