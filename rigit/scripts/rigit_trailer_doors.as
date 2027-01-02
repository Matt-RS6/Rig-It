// Rig It: the two doors at the back of a closed trailer, and the paint on all of them. Hangs in rigit_trailers.as. Included by rigit_list_home.as.
//
// h.open says what they should be, every player's game swings them by itself. Shut, the back is solid (two triangles between tl_e5 and bx_t5, see tools/trailer/box.py);
// open, they are muted: people and loose things go through. Where the doors hang comes from the sizes in rigit_trailer_data.as

const float DOOR_TURN = 4.30f, DOOR_SECS = 1.5f;                // round to the side of the body, short of the fenders
class DoorState { Haul@ h; float k = -1.f; color c; float dirt = -1.f; bool said = false; }

bool haulDoors(Haul@ h) { return TRL_SHUT[h.kind]; }
/// Can things and people go through the back?
bool haulClear(Haul@ h) { return !haulDoors(h) || h.open; }
/// The color of its stripe goes with the body
color haulStripe(color c) { return c.r + c.g + c.b > 1.2f ? color(c.r * 0.32f, c.g * 0.32f, c.b * 0.32f, 1.f) : color(c.r * 0.4f + 0.45f, c.g * 0.4f + 0.45f, c.b * 0.4f + 0.45f, 1.f); }
void dressHaul(Haul@ h, BeamClass@ t) { t.setPartPaint("", h.paint, haulStripe(h.paint), h.dirt); }

class HaulDoors : HaulPart
{
    array<DoorState@> all; int at = -1;                         // at: the key of the one under the dot
    DoorState@ of_(Haul@ h) { for (uint i = 0; i < all.length(); i++) if (all[i].h is h) return all[i]; DoorState s; @s.h = h; all.insertLast(s); return s; }
    vector3 hinge(Haul@ h, float s) { return vector3(TRL_LONG[h.kind] + 0.02f, TRL_LO[h.kind].y, (TRL_HALF[h.kind] + 0.01f) * s); }
    /// Draw them where they are. s = 1 the left one
    void place(Haul@ h, BeamClass@ t, float k)
    {
        for (int i = 0; i < 2; i++) { float s = i == 0 ? 1.f : -1.f; vector3 a = hinge(h, s); t.setPanel("trailer_" + h.id_() + "_door_" + (i == 0 ? "L" : "R") + ".mesh", a, a + vector3(0, 1.f, 0), -DOOR_TURN * ease(k) * s); }
        t.muteCabs("tl_e5R tl_e5L bx_t5R bx_t5L", k > 0.02f);
    }
    void woke(Haul@ h, BeamClass@ t) override { DoorState@ s = of_(h); s.dirt = -1.f; s.k = h.open ? 1.f : 0.f; s.said = false; if (haulDoors(h) && h.open) place(h, t, 1.f); }
    void each(Haul@ h, BeamClass@ t, float dt) override
    {
        DoorState@ s = of_(h); if (abs(s.dirt - h.dirt) > 0.02f || s.c.r != h.paint.r || s.c.g != h.paint.g || s.c.b != h.paint.b) { s.dirt = h.dirt; s.c = h.paint; dressHaul(h, t); }
        if (!haulDoors(h)) return; float to = h.open ? 1.f : 0.f; if (s.k < 0.f) s.k = to;
        if (s.k != to)
        {
            vector3 w = fromHaul(t, hinge(h, 1.f) - vector3(0, -1.f, TRL_HALF[h.kind])); if (s.k == 0.f) play("door_open", w, 0.9f); float go = dt / DOOR_SECS; s.k = to > s.k ? (s.k + go > to ? to : s.k + go) : (s.k - go < to ? to : s.k - go); place(h, t, s.k); if (s.k == 0.f) play("gate_shut", w, 0.9f);
        }
        if (!h.open) s.said = false; else if (!s.said && abs(t.getSpeed()) > 4.f && @me != null && @haulPuller(t) != null && haulPuller(t) is me) { s.said = true; say("The trailer doors are open"); }
    }
    /// How far along the look the dot meets one of the doors, wherever it stands. -1: it doesn't
    float eyed(Haul@ h, BeamClass@ t, float k)
    {
        vector3 e = toHaul(t, game.getCameraPosition()), d = toHaul(t, game.getCameraPosition() + game.getCameraDirection()) - e; float best = -1.f, up = TRL_HI[h.kind].y - TRL_LO[h.kind].y;
        for (int i = 0; i < 2; i++)
        {
            float s = i == 0 ? 1.f : -1.f, w = -DOOR_TURN * ease(k) * s, c = cos(w), n = sin(w); vector3 a = hinge(h, s), q = e - a, lo(-0.03f, 0, s > 0 ? -a.z : 0.f), hi(0.08f, up, s > 0 ? 0.f : -a.z);
            float l = slab(vector3(q.x * c - q.z * n, q.y, q.x * n + q.z * c), vector3(d.x * c - d.z * n, d.y, d.x * n + d.z * c), lo, hi); if (l >= 0.f && (best < 0.f || l < best)) best = l;
        }
        return best;
    }
    void offers(BeamClass@ t) override
    {
        at = -1; float best = 2.6f; BeamClass@ b = null; for (uint i = 0; i < hauls.length(); i++)
        {
            Haul@ h = hauls[i]; if (!haulDoors(h)) continue; BeamClass@ a = h.it(); if (@a == null || abs(a.getSpeed()) > 1.f || flat(a.getVehiclePosition(), pos) > 9.f) continue; float l = eyed(h, a, h.open ? 1.f : 0.f); if (l >= 0.f && l < best) { best = l; at = h.key; }
        }
        if (at >= 0) offer("trailers:doors", haulOfKey(at).open ? "Shut the doors" : "Open the doors", ord(best));
    }
    bool action(string what, BeamClass@ t) override
    {
        if (what != "doors") return false; Haul@ h = haulOfKey(at); if (@h == null) return true;
        if (h.open) { string no = inTheWay(h); if (no != "") { say(no); return true; } }
        if (coopOn) game.coopClaim(h.key); h.open = !h.open; BeamClass@ a = h.it(); if (@a != null) a.wakeUp(); saveSoon(); return true;
    }
    /// Something sticks out of the back
    string inTheWay(Haul@ h)
    {
        BeamClass@ t = h.it(); if (@t == null) return ""; float x = TRL_LONG[h.kind]; for (uint i = 0; i < things.length(); i++) { if (things[i].getId() == carryId) continue; vector3 l = toHaul(t, things[i].getPosition()); if (abs(l.z) < TRL_HALF[h.kind] && l.y > TRL_LO[h.kind].y - 0.1f && l.y < TRL_HI[h.kind].y && l.x < x + 0.7f && l.x + things[i].getHalfSize().x * 0.8f > x) return "Clear the back first"; }
        return "";
    }
    void leave() override { all.resize(0); at = -1; }
}
