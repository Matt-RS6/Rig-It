// Rig It: the workbench. Worn and dirty parts go on it and come off better: cleaning costs only time, restoring costs material. The more you do, the
// better they get. Included by rigit_list_play.as.

class Workbench : Feature
{
    int done = 0, item = -1, job_ = 0; float left = 0.f, whole = 1.f, to = 0.f; bool eWas = false, own_ = false; vector3 spot;      // own_: the bench you bought, not the one in the first garage. job_: 0 nothing, 1 cleaning, 2 restoring
    Workbench() { id = "bench"; }
    void leave() override { item = -1; job_ = 0; done = 0; }
    bool busy() override { return job_ != 0; }
    vector3 top() { if (own_) return spot; Place@ h = shed(); return @h != null ? h.p(-8.72f, 0.55f, 0.95f) : garagePoint(-8.55f, -1.5f, 0.97f); }
    Place@ shed() { Place@ h = garageOver(pos); return @h != null && h.kind == HK_GARAGE ? h : null; }      // the small garage has a bench too
    float turn() { Place@ h = shed(); return @h != null ? h.yaw : gYaw; }
    /// The one you stand at: the old one in the first garage, or one from the furniture store
    bool atBench() { own_ = false; if ((shopMine() || @shed() != null) && flat(pos, top()) < 2.0f && on(top(), 0.75f)) return true; if (@nest == null || nestRoom < 0) return false; int i = game.seenFurniture(nestRoom, pos, game.getCameraPosition(), game.getCameraDirection(), 2.3f); if (i < 0 || i >= int(nest.s.length()) || !isA(nest.s[i].k, "homebench")) return false; for (float r = 0.5f; r < 1.5f; r += 0.1f) { vector3 c = pos + fwd * r; float y = game.surfaceBelow(vector3(c.x, pos.y + 1.05f, c.z)); if (abs(y - pos.y - 0.92f) < 0.06f) { spot = vector3(c.x, y + 0.01f, c.z) + fwd * 0.12f; own_ = true; return true; } } return false; }
    float best() { return min(0.97f, 0.80f + 0.01f * done); }
    bool takes(string k) { return kindOf(k) >= 0 && !heavyKind(k) && !isTire(k) && !isWheel(k) && k != "pads" && k.findFirst("battery") != 0 && k.findFirst("glass") < 0; }
    int cost(Item@ it, float goal) { return max(3, int(kindCost(it.kind) * max(0.f, goal - it.cond) * 0.34f + 0.5f)); }
    void offers(BeamClass@ t) override { if (@me != null || job_ != 0) return; ItemClass@ c = carried(); if (@c == null || !takes(info(c).kind) || !atBench()) return; Item@ it = info(c); offer("bench:put", it.cond < best() - 0.02f || it.dirt > 0.04f ? "Work on the " + itemTitle(it.kind) + " (" + pct(it.cond) + ")" : "Look at the " + itemTitle(it.kind), 0.1f); }
    void action(string what, BeamClass@ t) override
    {
        ItemClass@ c = carried(); if (@c == null) return; Item@ it = info(c); item = c.getId(); openMenu("bench", "WORKBENCH"); float g = best(), half = min(g, it.cond + (g - it.cond) * 0.5f); menuNote = upper1(itemTitle(it.kind)) + ", " + pct(it.cond) + (it.dirt > 0.04f ? ", dirty" : "") + ".\nYour hands get a part back to " + pct(g) + (g < 0.97f ? ". They get better with every one" : "") + "."; if (it.dirt > 0.04f) menuLine("Clean it", "free"); if (it.cond < g - 0.02f) { if (it.cond < g - 0.16f) menuLine("Patch it up to " + pct(half), cash(cost(it, half))); menuLine("Restore it to " + pct(g), cash(cost(it, g))); } if (menuItems.length() == 0) menuNote += "\nNothing left to do on this one."; menuLine("Leave it");
    }
    void menu(int n) override
    {
        string l = n < 0 ? "" : menuItems[n]; closeMenu(); ItemClass@ c = itemById(item); if (@c == null || (l.findFirst("Clean") != 0 && l.findFirst("Patch") != 0 && l.findFirst("Restore") != 0)) return; Item@ it = info(c);
        if (l == "Clean it") { job_ = 1; whole = 3.f + 4.f * it.dirt; } else { to = l.findFirst("Patch") == 0 ? min(best(), it.cond + (best() - it.cond) * 0.5f) : best(); if (!spend(cost(it, to), "material")) return; job_ = 2; whole = 4.f + 12.f * (to - it.cond); }
        left = whole; carryId = -1; vector3 h = c.getHalfSize(); vector3 p = top(); p.y += h.y + 0.01f; c.carryTo(p, yawQ(turn())); play("drop_metal", p, 0.5f); eWas = true;
    }
    void frame(float dt) override
    {
        if (job_ == 0) return; ItemClass@ c = itemById(item); if (@c == null || @me != null || flat(pos, top()) > 4.5f) { job_ = 0; return; } Item@ it = info(c); vector3 h = c.getHalfSize(), p = top(); p.y += h.y + 0.01f; c.carryTo(p, yawQ(turn())); bool e = inputs.isKeyDown(KC_E); if (!e) eWas = false; bool work = e && !eWas && flat(pos, p) < 2.2f; objTitle = job_ == 1 ? "CLEANING" : "RESTORING"; objText = flat(pos, p) < 2.2f ? "Hold E to work on it. Q stops." : "Go back to the workbench."; if (inputs.isKeyDown(KC_Q)) { job_ = 0; pickUp(c); return; }
        if (!work) return; left -= dt; game.personReach(job_ == 1 ? 4 : 2, p - yawV(turn(), 0.f, 1.f) * 0.15f, p + vector3(0, h.y, 0), job_ == 1 ? 2 : 3); playLoop(job_ == 1 ? "scrub" : "ratchet", p, 0.6f);
        if (job_ == 1) { float was = it.dirt; it.dirt = max(0.f, it.dirt * (left / max(0.01f, left + dt))); if (abs(was - it.dirt) > 0.f) c.setPaint(it.c1, it.c2, it.dirt); } else if (left <= 0.f) it.cond = to; else it.cond += (to - it.cond) * dt / max(dt, left + dt);
        if (left > 0.f) return; if (job_ == 2) { done++; it.cond = to; it.dirt = 0.f; c.setPaint(it.c1, it.c2, 0.f); good(upper1(itemTitle(it.kind)) + " at " + pct(it.cond) + ". Your next one can get to " + pct(best())); } else { it.dirt = 0.f; c.setPaint(it.c1, it.c2, 0.f); good("Clean"); } play("part_on", p); job_ = 0; pickUp(c); saveSoon();
    }
    void pickUp(ItemClass@ c) { carryId = c.getId(); }
    void draw(float dt) override { if (job_ == 0) return; thePhone.layer("rigit_bench"); vector2 z(420 * U, 24 * U), a(DS.x * 0.5f - z.x * 0.5f, DS.y * 0.72f); fillBox(a - vector2(4, 4) * U, z + vector2(8, 8) * U, color(0, 0, 0, 0.6f), 8); fillBox(a, vector2(z.x * clamp(1.f - left / whole, 0.f, 1.f), z.y), rgb(0x5fc27e), 5); thePhone.endLayer(); }
    void save(LocalStorageClass@ d) override { d.setInt("bench_done", done); }
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("bench_done")) done = d.getInt("bench_done"); }
}
