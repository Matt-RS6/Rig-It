// Rig It: what the gear of the truck does. Included by rigit_list_play.as. The parts themselves are in tools/truck/gear.py and catalogue.py.
//
//   Wipers   B while you sit in it: now and then, slow, fast, off. The motor is in the engine (Actor::ar_wipers), here is the switch, the sound and the wear.
//   Camper   a bunk inside: the same night as on the bed in the back of an SUV.
// Kept in the save: how the wipers are set, "outfit_wipers". What is worn is the condition of the part, like everywhere else.

const array<string> WIPE = {"Wipers off", "Wipers: now and then", "Wipers: slow", "Wipers: fast"}; const int WIPER_LIFE = 5200;      // strokes a new pair is good for
class Outfit : Feature
{
    bool bWas = false; int strokes = -1, of = -1, S_WIPE = -1, S_TOP = -1;
    Outfit() { id = "outfit"; }
    void begin() override { S_WIPE = slotOf("wipers"); S_TOP = slotOf("topper"); strokes = -1; of = -1; BeamClass@ t = actorById(truckId); if (@t != null && db.exists("outfit_wipers")) t.setWipers(clampI(db.getInt("outfit_wipers"), 0, 3)); }
    void leave() override { strokes = -1; of = -1; }
    void save(LocalStorageClass@ d) override { BeamClass@ t = actorById(truckId); d.setInt("outfit_wipers", @t == null ? 0 : t.getWipers()); }
    void frame(float dt) override
    {
        BeamClass@ t = @me != null && hasFrame(me) ? me : null; bool b = inputs.isKeyDown(KC_B), edge = b && !bWas; bWas = b; if (@t == null) { strokes = -1; of = -1; return; }
        Rig@ r = rigOf(t); if (!r.has(S_WIPE) || !r.has(S_CAB)) { if (t.getWipers() != 0) t.setWipers(0); return; }
        bool mine = !coopOn || game.coopIsMine(keyOf(r));                 // in a friend's truck the switch and the wear are his, the sound is for both
        if (edge && mine && screen == SCR_NONE && menuId == "")
        {
            EngineClass@ e = t.getEngine(); if (@e == null || !e.hasContact()) say("Turn the key first", 1.5f);
            else { t.setWipers((t.getWipers() + 1) % 4); say(WIPE[t.getWipers()], 1.5f); play("click", t.getVehiclePosition(), 0.4f); saveSoon(); }
        }
        int n = t.getWiperStrokes(); if (of != t.getInstanceId()) { of = t.getInstanceId(); strokes = n; }
        if (n > strokes) { float c = r.cond[S_WIPE]; if (mine) r.cond[S_WIPE] = clamp(c - float(n - strokes) / WIPER_LIFE, 0.f, 1.f); play(c < 0.25f ? "wiper_worn" : "wiper", fromTruck(t, vector3(0.85f, 1.2f, 0)), ownEyes(t) ? 0.30f : 0.10f); }
        strokes = n;
    }
    /// The door of the camper is over the tailgate
    void offers(BeamClass@ t) override
    {
        if (@t == null || @me != null || carryId >= 0 || tool != T_NONE || !hasFrame(t)) return; Rig@ r = rigOf(t); if (r.kind[S_TOP] != "camper") return;
        vector3 l = toTruck(t, pos); if (l.x < r.tail() - 0.1f || l.x > r.tail() + 1.7f || abs(l.z) > 1.0f || aimOff(fromTruck(t, vector3(r.tail(), 1.62f, 0))) > 0.55f) return;
        offer("outfit:sleep", "Sleep in the camper until morning", 0.10f, 0.8f);
    }
    void action(string what, BeamClass@ t) override { if (what != "sleep" || @t == null) return; string w = napProblem(rigOf(t), t); if (w != "") { bad(w); return; } play("door_open", pos, 0.5f); startNap(2, t); }
}
