// Rig It: old fluids. They run out of the plug in a stream you can see, into the pan if there is one, all over the floor if not. Included by rigit_game.as.

const array<string> WET = {"oil", "coolant", "atf"}; const float PAN_FULL = 14.f, PAN_R = 0.25f;                 // liters: just under 15 quarts
class Pool { vector3 at; int wet; float l = 0.f; Ogre::SceneNode@ node; }
class Flow { int truck, f; float was, gone = 0.f, pan = 0.f, stop = -1.f; Ogre::SceneNode@ jet; }
array<Pool@> pools; array<Flow@> flows; Ogre::SceneNode@ wasteDrum = null; dictionary panStep; float panLook = -9.f;

int wetIn(Item@ it) { int k = int(it.c2.r * 10.f + 0.5f); return k > 2 ? 0 : k; }
float baseOf(ItemClass@ a) { return a.getPosition().y - a.getHalfSize().y; }
/// The drum for old oil: in the shop, or in a small garage of yours when you are nearer to that
vector3 wastePlace() { if (@homeNear != null && homeNear.mine && some(HK_DRUM[homeNear.kind]) && !inGarage(pos)) return homeNear.p(HK_DRUM[homeNear.kind]); return garagePoint(8.42f, -6.15f); }
vector3 PAN_HOME() { return garagePoint(-6.1f, -4.9f, 0.04f); }
/// Where a plug sits, in the truck's own measures
vector3 plugOf(Rig@ r, int f)
{
    vector3 lo, hi; int s = f == F_TRANS ? S_TRANS : f == F_OIL || !r.has(S_RADIATOR) ? S_ENGINE : S_RADIATOR; boxOf(r, s, r.kind[s], lo, hi); if (isKumo(r)) return f == F_OIL ? vector3(0.09f, lo.y + 0.02f, -0.26f) : f == F_TRANS ? vector3(0.05f, lo.y + 0.01f, 0.16f) : s == S_RADIATOR ? vector3((lo.x + hi.x) * 0.5f, lo.y + 0.04f, -0.30f) : vector3(0.10f, lo.y + 0.12f, -0.26f);
    return f == F_OIL ? vector3(0.12f, lo.y + 0.02f, 0) : f == F_TRANS ? vector3(0.76f, lo.y + 0.01f, 0.08f) : s == S_RADIATOR ? vector3((lo.x + hi.x) * 0.5f, lo.y + 0.04f, 0.26f) : vector3(-0.05f, lo.y + 0.12f, 0.16f);
}
vector3 plugAt(BeamClass@ t, int f) { Host h; @h.r = rigOf(t); @h.t = t; h.place(); return h.world(plugOf(h.r, f)); }
ItemClass@ panUnder(vector3 p)
{
    for (uint i = 0; i < things.length(); i++) if (things[i].getId() != carryId && things[i].getKind() == "drain_pan" && flat(things[i].getPosition(), p) < PAN_R && things[i].getPosition().y < p.y + 0.05f) return things[i]; return null;
}
/// Show how full a pan is: only when it looks different from before
void dressPan(ItemClass@ a)
{
    Item@ it = info(a); string k = "" + a.getId(); int want = it.fuel < 0.08f ? 0 : 1 + wetIn(it) * 40 + int(clamp(it.fuel / PAN_FULL, 0.f, 1.f) * 30.f), have = 0; if (panStep.exists(k)) panStep.get(k, have); if (have == want) return;
    panStep.set(k, want); a.detachAll(); if (want > 0) a.attach("rigit_panful_" + WET[wetIn(it)] + ".mesh", vector3(0, 0.033f + 0.092f * clamp(it.fuel / PAN_FULL, 0.f, 1.f), 0));
}
/// Some more on the floor
void spill(vector3 p, int wet, float liters)
{
    p.y = game.getSurfaceHeight(vector3(p.x, p.y + 0.1f, p.z)) + 0.004f; Pool@ q = null; for (uint i = 0; i < pools.length(); i++) if (pools[i].wet == wet && (pools[i].at - p).length() < 0.6f) @q = pools[i];
    if (@q == null) { Pool n; n.at = p; n.wet = wet; @n.node = spawnProp("rigit_puddle_" + WET[wet] + ".mesh", p, game.rangeRandom(0, 360)); pools.insertLast(n); @q = n; if (pools.length() > 10) mopUp(0); }
    q.l += liters; float r = 0.10f + 0.27f * sqrt(q.l); if (@q.node != null) q.node.setScale(vector3(r, 1, r));
}
void mopUp(int i) { if (@pools[i].node != null) pools[i].node.setVisible(false); pools.removeAt(i); }
void startDrain(BeamClass@ t, int f)
{
    Rig@ r = rigOf(t); for (uint i = 0; i < flows.length(); i++) if (flows[i].truck == t.getInstanceId() && flows[i].f == f) return;
    Flow w; w.truck = t.getInstanceId(); w.f = f; w.was = fluidIn(r, f); vector3 p = plugAt(t, f); @w.jet = spawnProp("rigit_stream_" + WET[f - 1000] + ".mesh", p, 0); flows.insertLast(w); play("part_off", pos, 0.8f);
    if (@panUnder(p) == null) say("That's going all over the floor", 2.5f);
}
/// Every frame: what is running, and how full the pans look
void drainFrame(float dt)
{
    for (int i = int(flows.length()) - 1; i >= 0; i--)
    {
        Flow@ w = flows[i]; BeamClass@ t = actorById(w.truck); if (@t == null) { if (@w.jet != null) w.jet.setVisible(false); flows.removeAt(i); continue; }
        Rig@ r = rigOf(t); float have = fluidIn(r, w.f), cap = max(1.f, fluidCap(r, w.f)), q = min(have, cap * (0.05f + 0.22f * have / cap) * dt); int wet = w.f - 1000; vector3 p = plugAt(t, w.f); ItemClass@ pan = panUnder(p); float low;
        if (@pan != null) { Item@ it = info(pan); if (it.fuel < 0.05f) it.c2 = color(wet * 0.1f, 0, 0, 1); it.fuel += q; w.pan += q; low = baseOf(pan) + 0.035f + 0.09f * clamp(it.fuel / PAN_FULL, 0.f, 1.f); if (it.fuel > PAN_FULL) { it.fuel = PAN_FULL; w.pan -= q; vector3 e = pan.getPosition(); spill(vector3(e.x + 0.2f, baseOf(pan) + 0.1f, e.z + 0.2f), wet, q); } dressPan(pan); }
        else { low = game.getSurfaceHeight(vector3(p.x, p.y - 0.02f, p.z)); spill(vector3(p.x, low + 0.1f, p.z), wet, q); }
        have -= q; w.gone += q; setFluid(r, w.f, have); float fat = have > 0.03f ? 0.8f + 2.1f * have / cap + 0.12f * sin(now * 31.f) : 0.f;
        if (@w.jet != null) { w.jet.setVisible(fat > 0.f); w.jet.setPosition(p); w.jet.setScale(vector3(fat, max(0.02f, p.y - low), fat)); }
        if (fat > 0.f) playLoop("stream", vector3(p.x, low, p.z), 0.35f + 0.35f * have / cap);
        if (have <= 0.03f)
        {
            setFluid(r, w.f, 0.f); if (w.f == F_OIL) r.oilLife = 1.f; blockStart(r, t); if (@w.jet != null) w.jet.setVisible(false); flows.removeAt(i); scanAt = -9.f; saveSoon(); play("part_on", p, 0.6f);
            string what = qt(w.was) + " of " + lower(F_TITLE[wet]); if (w.pan > w.was * 0.5f) good(what + " in the pan. The plug is back in"); else say(what + " on the floor. Corner Supply sells drain pans", 4.f);
        }
    }
    if (now - panLook > 0.4f) { panLook = now; for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == "drain_pan") dressPan(things[i]); if (story) { vector3 w = wastePlace() + vector3(0, 0.02f, 0); if (@wasteDrum == null) @wasteDrum = spawnProp("rigit_waste_drum.mesh", w, gYaw); else if (flat(wasteDrum.getPosition(), w) > 0.1f) wasteDrum.setPosition(w); } }
}
/// On foot: get rid of what's in the pan, or of what's on the floor
void drainOffers()
{
    ItemClass@ c = carried();
    if (@c != null)
    {
        if (c.getKind() != "drain_pan") return; Item@ it = info(c); if (it.fuel < 0.08f) { if (sideHint == "") sideHint = "Set it under the drain plug"; return; }
        sideHint = qt(it.fuel) + " of old " + lower(F_TITLE[wetIn(it)]) + " in it"; if (story && flat(pos, wastePlace()) < 1.5f && on(wastePlace() + vector3(0, 0.45f, 0), 0.5f)) offer("pan:drum", "Empty it into the drum", 0.05f, 1.f);
        else if (!inGarage(pos) && @garageOver(pos) == null) { if (game.getCameraDirection().y < -0.45f) offer("pan:dump", "Pour it out right here", 0.95f, 1.4f); } else if (inGarage(pos) || some(HK_DRUM[garageOver(pos).kind])) sideHint += ". The drum for it is " + (inGarage(pos) ? "in the corner by the door" : "next to the compressor");
        return;
    }
    if (tool != T_NONE) return; for (uint i = 0; i < pools.length(); i++) { float d = (pools[i].at - pos).length() - 0.3f * sqrt(pools[i].l); if (d < 0.9f && flows.length() == 0 && on(pools[i].at, 0.18f + 0.3f * sqrt(pools[i].l))) offer("pool:" + i, "Kitty litter and a broom", 0.6f + d * 0.3f, 2.2f); }
}
const array<string> DUMPED = {"The grass here won't need mowing for a while", "Nobody saw that. Probably", "Somewhere, a frog just moved out"};
bool drainAction(string id)
{
    if (id.findFirst("pool:") == 0) { int i = parseInt(id.substr(5)); if (i >= 0 && i < int(pools.length())) { mopUp(i); playFor("scrub", 1.6f, pos, 0.5f); good("Like it never happened"); } return true; }
    if (id.findFirst("pan:") != 0) return false; ItemClass@ c = carried(); if (@c == null) return true; string w = id.substr(4); Item@ it = info(c);
    if (w == "drum" || w == "dump") { playFor("glug", 1.4f, pos + fwd * 0.6f, 0.6f); if (w == "dump") { spill(pos + fwd * 0.75f + vector3(0, 0.4f, 0), wetIn(it), it.fuel); say(DUMPED[int(game.rangeRandom(0, 2.99f))], 3.f); } else good("Into the drum it goes"); it.fuel = 0.f; dressPan(c); saveSoon(); return true; }
    BeamClass@ t = workTruck(); if (@t == null) return true; vector3 p = plugAt(t, parseInt(w)); float h = c.getHalfSize().y; p.y = game.getSurfaceHeight(vector3(p.x, p.y - 0.02f, p.z)) + h + 0.005f; carryId = -1; c.carryTo(p, yawQ(truckYaw(t))); play("drop_can", p, 0.6f); scanAt = -9.f; saveSoon(); return true;
}
