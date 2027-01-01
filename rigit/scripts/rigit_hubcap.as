// Rig It: covers on steel rims. They press on by hand and pull off by hand; the lug nuts are behind them, so with a wrench the cover goes first.
// A rim with its cover on is a rim of its own (rim_k = rim_ks + hubcap_15, see tools/wheels.py), so nothing else has to know. Included by rigit_list_home.as.

int capOn(string wheel) { return HC_ON.find(rimOf(wheel)); }
int capOff(string wheel) { return HC_OFF.find(rimOf(wheel)); }
string capped(string wheel, bool on_) { int i = on_ ? capOff(wheel) : capOn(wheel); return i < 0 ? wheel : wheelFrom(on_ ? HC_ON[i] : HC_OFF[i], tireOf(wheel)); }
/// Before the wrench goes on: the cover drops beside the wheel
void popCap(Rig@ r, BeamClass@ t, int s)
{
    int i = capOn(r.kind[s]); if (i < 0) return; r.kind[s] = capped(r.kind[s], false); vector3 at = pos - fwd * 0.25f + vector3(fwd.z, 0, -fwd.x) * 0.7f; at.y = game.getSurfaceHeight(vector3(at.x, pos.y + 0.6f, at.z)) + 0.05f;
    ItemClass@ c = spawnItem(HC_ITEM[i], at, 0.f); if (@c != null) c.carryTo(at, quaternion(radian(1.5708f), vector3(0, 0, 1))); play("part_off", at, 0.5f);
}
class HubCaps : Feature
{
    HubCaps() { id = "hubcap"; }
    void offers(BeamClass@ t) override
    {
        if (tool == T_AIR || tool == T_GAUGE || tool == T_SPRAY || tool == T_BRUSH || tool == T_WRENCH) return; ItemClass@ c = carried(); int want = @c == null ? -1 : HC_ITEM.find(info(c).kind); if (@c != null && want < 0) return;
        if (!findTire(1.0f) || @airRig == null || aimOff(airAt()) > 0.24f) return; string k = airRig.kind[S_WHEEL[airCorner]];
        if (@c == null) { if (capOn(k) >= 0) offer("hubcap:off", "Pull the hub cap off", 0.35f, 0.5f); return; }
        if (capOff(k) == want) offer("hubcap:on", "Press the hub cap on", 0.3f, 0.5f); else sideHint = capOn(k) >= 0 ? "There is one on already" : capOff(k) >= 0 ? "That one is for the other size" : "A hub cap only holds on a steel rim";
    }
    void action(string what, BeamClass@ t) override
    {
        if (!findTire(1.2f) || @airRig == null) return; Rig@ r = airRig; int s = S_WHEEL[airCorner]; ItemClass@ c = carried();
        if (what == "off" && @c == null)
        {
            int i = capOn(r.kind[s]); if (i < 0) return; ItemClass@ a = spawnItem(HC_ITEM[i], pos + fwd * 0.7f + vector3(0, 1.1f, 0), 0.f); if (@a == null) return; paintItem(a, r.c1[s], r.c2[s], r.dirt[s]);
            r.kind[s] = capped(r.kind[s], false); carryId = a.getId(); play("part_off", pickPos, 0.6f); refit(r); saveSoon();
        }
        else if (what == "on" && @c != null && capOff(r.kind[s]) >= 0 && HC_ITEM[capOff(r.kind[s])] == info(c).kind) { r.kind[s] = capped(r.kind[s], true); destroyCarried(); play("part_on", pos, 0.6f); refit(r); saveSoon(); }
    }
}
