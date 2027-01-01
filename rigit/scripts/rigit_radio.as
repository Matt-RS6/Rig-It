// Rig It: the little window of the car radio. Dark while the radio is off; says hello, then the station, the song, the time and how loud it is. Drawn onto the dash
// where its window is (tools/kumo/cluster.py, tools/person/build_cockpit.py), while you look out of your own eyes. Included by rigit_list_home.as.

class RadioWindow : Feature
{
    RadioWindow() { id = "radiowindow"; }
    int carId = -1; bool was = false; float since = 99.f, volT = 0.f, vol = -1.f, roll_ = 0.f, clear_ = 0.f; string line = "";
    bool lit(BeamClass@ t) { Rig@ r = rigOf(t); if (!r.has(slotOf("dash")) || !r.has(S_BATTERY)) return false; EngineClass@ e = t.getEngine(); return @e != null && (e.hasContact() || e.isRunning()); }
    /// text that is too long for its place moves on, a letter at a time
    void runText(string s, vector2 a, float w, float size, color c)
    {
        if (wide(F_BOLD, size, s) <= w) { txt(F_BOLD, size, a, c, s); return; } string l = s + "     "; int n = l.length(), from = int(max(0.f, roll_ - 1.5f) * 4.5f) % n; string o = l.substr(from) + l; int k = min(int(o.length()), int(w / size * 3.2f));
        while (k > 1 && wide(F_BOLD, size, o.substr(0, k)) > w) k--; txt(F_BOLD, size, a, c, o.substr(0, k));
    }
    void frame(float dt) override { if (darkT < 0.f && screen == SCR_NONE && menuId == "") show_(dt); }      // not draw(): that one rests while you look out of your own eyes
    void show_(float dt)
    {
        BeamClass@ t = seatedIn(); if (!ownEyes(t)) { carId = -1; return; } Rig@ r = rigOf(t); bool on_ = radioOf(t) && lit(t); if (t.getInstanceId() != carId) { carId = t.getInstanceId(); was = on_; since = 99.f; vol = radioVol; volT = 0.f; }
        if (on_ != was) { was = on_; since = 0.f; roll_ = 0.f; } since += dt;
        // from the driver's seat the right arm is in front of it until you turn your head that way; then the hand comes off the wheel (Person.cpp)
        bool drives = (toTruck(t, game.getCameraPosition()) - eyeOf(r)).length() < 0.35f; vector3 look = toTruck(t, game.getCameraPosition() + game.getCameraDirection()) - toTruck(t, game.getCameraPosition()); clear_ = clamp(clear_ + (!drives || (atan2(-look.z, -look.x) > 0.34f && look.y < -0.06f) ? dt : -dt * 2.f) * 5.f, -0.6f, 1.f); if (vol != radioVol) { vol = radioVol; volT = 2.f; } volT -= dt; if (clear_ <= 0.f || (!on_ && (since > 1.1f || !lit(t)))) return;
        bool ku = isKumo(r); float x = ku ? 0.9522f : 1.0622f, y = ku ? 0.829f : 1.028f, w = ku ? 0.0505f : 0.0530f, h = ku ? 0.0092f : 0.0105f, lean = ku ? -0.0012f : 0.f; array<vector2> q(4);
        for (int i = 0; i < 4; i++) if (!game.getScreenPosFromWorldPos(fromTruck(t, vector3(x + (i < 2 ? -lean : lean), y + (i < 2 ? h : -h), i % 2 == 0 ? w : -w)), q[i])) return;
        // drawn flat and as large as it takes to read, then laid onto the glass
        DS = game.getDisplaySize(); float keep = U; U = 1.f; vector2 a(0, 0), b(520, 100); ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_radio", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false); int v0 = dl.VtxCount();
        color ink = fade(ku ? rgb(0xa9f5c8) : rgb(0xffb648), clear_), low = fade(ink, 0.72f); fillBox(a, b, fade(ku ? rgb(0x0b1f19) : rgb(0x1f1206), clear_)); roll_ += dt;
        if (!on_) { if (since < 0.9f) txtMid(F_BOLD, 52, vector2(260, 50), fade(ink, 1.f - since), "OFF"); }
        else if (since < 1.2f) txtMid(F_BOLD, 52, vector2(260, 50), fade(ink, min(1.f, since * 3.f)), ku ? "MORIZAKI" : "HELLO");
        else if (volT > 0.f) { txt(F_BOLD, 40, vector2(20, 26), ink, "VOL " + int(radioVol * 30.f + 0.5f)); for (int i = 0; i < 20; i++) fillBox(vector2(182 + i * 16, 30), vector2(11, 40), i < int(radioVol * 20.f + 0.5f) ? ink : fade(ink, 0.18f)); }
        else
        {
            string s = radioName == "" ? "No stations" : radioName, song = radioName == "" ? "Add some under Settings, Radio" : game.radioSong(); if (int(roll_) % 15 >= 12) s = phoneTime(game.getHour());      // now and then the time
            runText(s, vector2(14, -6), 492, 58, ink); runText(song == "" ? "FM stereo" : song, vector2(14, 51), 492, 42, low);
        }
        dl.LayOn(v0, a, b, q[0], q[1], q[2], q[3]); dl.PopClipRect(); ImGui::End(); U = keep;
    }
}
