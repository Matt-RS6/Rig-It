// Rig It: what the extras in the cab do. The navigation unit shows the small map on the dash, the CB tells where a patrol car is.
// And talking to each other in co-op: hold Caps Lock. The engine does the sound (source/main/network/Voice.cpp), here is who has what to be heard with.
// Included by rigit_list_home.as.

/// Corners of the navigation unit's screen in the picture, while you look out of your own eyes and can see it
bool navScreen(vector2 &out a, vector2 &out b)
{
    if (@me == null || !ownEyes(me)) return false; Rig@ r = rigOf(me); int s = slotOf("nav"); if (!r.has(s) || !r.has(S_BATTERY)) return false; EngineClass@ e = me.getEngine(); if (@e == null || !e.hasContact()) return false;
    vector3 c = isKumo(r) ? vector3(0.8705f, 1.022f, 0.f) : vector3(1.0375f, 1.222f, -0.020f); float x0, y0, x1, y1; array<vector2> p; vector2 D = game.getDisplaySize();
    for (int i = 0; i < 4; i++) { vector2 q; if (!game.getScreenPosFromWorldPos(fromTruck(me, c + vector3(0, i < 2 ? 0.050f : -0.050f, i % 2 == 0 ? 0.078f : -0.078f)), q)) return false; p.insertLast(q); }
    // the biggest upright rectangle inside the four corners
    x0 = max(min(p[0].x, p[1].x), min(p[2].x, p[3].x)); x1 = min(max(p[0].x, p[1].x), max(p[2].x, p[3].x)); y0 = max(p[0].y, p[1].y); y1 = min(p[2].y, p[3].y); if (x1 - x0 < 30.f || y1 - y0 < 20.f || x1 < 0.f || y1 < 0.f || x0 > D.x || y0 > D.y) return false;
    a = vector2(x0, y0); b = vector2(x1, y1); return true;
}
/// What you sit in, at the wheel or beside a friend
BeamClass@ seatedIn() { return @me != null ? me : game.coopRiding() ? carOf(game.coopRidesIn()) : null; }
/// You sit in a truck whose CB is on: radio, antenna, battery, key turned
bool cbHears()
{
    BeamClass@ t = seatedIn(); if (@t == null || !hasFrame(t)) return false; Rig@ r = rigOf(t); if (!r.has(slotOf("cb")) || !r.has(slotOf("antenna")) || !r.has(S_BATTERY)) return false; EngineClass@ e = t.getEngine(); return @e != null && (e.hasContact() || e.isRunning());
}
/// And there is a loudspeaker under the hood
bool paReady() { if (!cbHears()) return false; Rig@ r = rigOf(seatedIn()); return r.has(slotOf("pa")); }

class Cabin : Feature
{
    int told = -1; float wait = 0.f;
    bool taught = false; float noMic = 0.f;
    Cabin() { id = "cabin"; }
    void leave() override { told = -1; game.voiceTalk(false); game.voiceGear(0); }
    void save(LocalStorageClass@ d) override { d.setBool("cabin_voice", taught); }
    void load(LocalStorageClass@ d) override { taught = d.exists("cabin_voice") && d.getBool("cabin_voice"); }
    /// Who is talking, and whether you are
    void draw(float dt) override
    {
        vector2 na, nb; if (mapReady && navScreen(na, nb)) { DS = game.getDisplaySize(); U = DS.y / 1080.f; miniAt(na, nb, true); }
        if (!coopOn) return; vector2 D = game.getDisplaySize(); float u = D.y / 1080.f; bool mine = game.voiceSends(); array<string> L; array<color> C; if (mine) { L.insertLast(cbHears() ? "You, on the CB" : "You"); C.insertLast(rgb(0xe8543a)); }
        for (int i = 0; i < game.coopFriends(); i++) { int f = game.coopFriendId(i), h = game.voiceHeard(f); if (h == 0) continue; L.insertLast(game.coopName(f) + (h == 2 ? ", CB" : h == 3 ? ", loudspeaker" : "")); C.insertLast(C_FRIEND); } if (L.length() == 0) return;
        U = u; DS = D; ImGui::SetNextWindowPos(vector2(D.x - 420.f * u, D.y * 0.36f)); ImGui::SetNextWindowSize(vector2(420.f * u, 46.f * u * L.length() + 10.f * u)); bool open = true; ImGui::Begin("rigit_voice", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
        for (uint i = 0; i < L.length(); i++) { vector2 z = ImGui::TextSize(F_BOLD, 22 * u, L[i]), a(D.x - 26.f * u - z.x - 46.f * u, D.y * 0.36f + 46.f * u * i); dl.AddRectFilled(a, a + vector2(z.x + 46.f * u, 36.f * u), rgb(0x14191d, 0.82f), 6 * u); dl.AddCircleFilled(a + vector2(19, 18) * u, (6.f + 2.f * sin(now * 9.f)) * u, C[i], 16); dl.AddTextSized(F_BOLD, 22 * u, a + vector2(34, 6) * u, rgb(0xffffff), L[i]); }
        ImGui::End();
    }
    void frame(float dt) override
    {
        if (coopOn)
        {
            bool held = inputs.isKeyDown(KC_CAPSLOCK) && screen == SCR_NONE && menuId == "" && !ImGui::IsAnyItemActive(); game.voiceTalk(held); game.voiceGear((cbHears() ? 1 : 0) + (paReady() ? 2 : 0));
            if (!taught && game.coopFriends() > 0) { taught = true; say("Hold Caps Lock to talk to your friends. They hear you from where you stand", 7.f); } noMic -= dt; if (held && noMic <= 0.f && game.voiceNoMic()) { noMic = 20.f; bad("No microphone. Plug one in, or pick it as the default in Windows"); }
        }
        wait -= dt; if (wait > 0.f) return; wait = 0.7f; if (poState != PO_WATCH || copId < 0 || copId == told || @me == null || !cbHears()) return; vector3 a = game.unitAt(copId); float d = flat(a, pos); if (d > 900.f) return; told = copId;
        vector3 f = fromTruck(me, vector3(-10.f, 0, 0)) - fromTruck(me, vector3(0, 0, 0)), w = a - pos; bool ahead = f.x * w.x + f.z * w.z > 0.f; int ft = int(d * 3.28084f / 100.f + 0.5f) * 100; array<string> say_ = {"Breaker one-nine, patrol car", "Heads up, there's a bear", "Anybody out there? Trooper"};
        play("click", pos, 0.5f); say("CB: \"" + say_[int(now) % 3] + " by the road, " + ft + " feet " + (ahead ? "ahead of you" : "behind you") + "\"", 6.f);
    }
}
