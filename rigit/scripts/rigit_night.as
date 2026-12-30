// Rig It: the night in co-op. Everybody sleeps through it at the same time. Whoever lies down waits in bed until the others lie in one too, or say with Y
// that it can be morning. Then it gets dark for all of you, and it is seven o'clock for all of you. Included by rigit_list_home.as.
//   Z  bed 0/1   he lies in bed, or got up again       Z  yes   the others may sleep, he doesn't mind      Z  go   the host: everybody agreed, here comes the night

class Night : Feature
{
    array<int> inBed, fine_; bool lying = false, said = false, go_ = false, yWas = false; float dark = -1.f, told = 0.f;
    Night() { id = "night"; }
    void begin() override { forget(); }
    void leave() override { forget(); }
    void forget() { inBed.resize(0); fine_.resize(0); lying = said = go_ = false; dark = -1.f; }
    void mark_(array<int>@ a, int who, bool on) { int i = a.find(who); if (on && i < 0) a.insertLast(who); if (!on && i >= 0) a.removeAt(i); }
    /// Do we have to wait in bed?
    bool waits() { return coopOn && game.coopFriends() > 0 && !go_; }
    string whoSleeps() { string s = ""; for (uint i = 0; i < inBed.length(); i++) s += (i == 0 ? "" : " and ") + game.coopName(inBed[i]); return s; }
    string whoNot() { string s = ""; for (int i = 0; i < game.coopFriends(); i++) { int f = game.coopFriendId(i); if (inBed.find(f) < 0 && fine_.find(f) < 0) s += (s == "" ? "" : " and ") + game.coopName(f); } return s; }
    void frame(float dt) override
    {
        if (!coopOn) { if (go_ || inBed.length() > 0) forget(); return; }
        bool now_ = napAt != 0 && napT > 1.f; if (now_ != lying) { lying = now_; if (!lying || !go_) game.coopSend("Z" + TB + "bed" + TB + (lying ? "1" : "0")); }
        for (int i = int(inBed.length()) - 1; i >= 0; i--) { bool here = false; for (int k = 0; k < game.coopFriends(); k++) if (game.coopFriendId(k) == inBed[i]) here = true; if (!here) inBed.removeAt(i); }      // he is gone
        if (inBed.length() == 0 && !lying) { said = false; fine_.resize(0); }
        bool y = inputs.isKeyDown(KC_Y);
        if (!go_ && inBed.length() > 0 && !lying && !said)
        {
            if (y && !yWas && menuId == "" && screen == SCR_NONE) { said = true; game.coopSend("Z" + TB + "yes"); say("It will be morning as soon as everybody agrees", 4.f); }
        }
        yWas = y;
        if (!coopGuest && !go_ && (lying || inBed.length() > 0) && (lying || said) && whoNot() == "") { game.coopSend("Z" + TB + "go"); start(); }
        if (dark >= 0.f) { dark += dt; if (dark > 6.f) { dark = -1.f; go_ = said = false; inBed.resize(0); fine_.resize(0); } }
    }
    void start() { go_ = true; dark = 0.f; if (napAt == 0 && @me != null) me.setParkingBrake(true); }
    /// It gets dark for whoever is up, too: his eyes close when theirs do
    void draw(float dt) override
    {
        if (!go_ && napAt == 0 && coopOn && inBed.length() > 0) { thePhone.layer("rigit_night_ask"); halo(F_BOLD, 25, vector2(DS.x * 0.5f, 118.f * U), rgb(0xffffff), rgb(0x14191d, 0.92f), said ? "Waiting for " + whoNot() : whoSleeps() + (inBed.length() == 1 ? " wants" : " want") + " to sleep until morning.  Y: fine with me", 2.f); thePhone.endLayer(); }
        if (dark < 0.f || napAt != 0) return; float d = clamp(dark / 0.7f, 0.f, 1.f) * clamp((3.2f - dark) / 0.8f, 0.f, 1.f); if (d <= 0.f) return;
        DS = game.getDisplaySize(); ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_night", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.AddRectFilled(vector2(0, 0), DS, color(0, 0, 0, d)); ImGui::End();
    }
    void hear(array<string>@ f, int from)
    {
        if (f[1] == "bed" && f.length() > 2) { mark_(inBed, from, f[2] == "1"); if (f[2] == "1" && !lying && napAt == 0) play("click"); }
        else if (f[1] == "yes") mark_(fine_, from, true);
        else if (f[1] == "go" && !go_) start();
    }
}
Night@ theNight() { return cast<Night>(featureOf("night")); }
/// In bed, before the lights go out: do the others still have to say something? Its text, "" to sleep on
string nightWaits() { Night@ n = theNight(); return @n == null || !n.waits() ? "" : "Waiting for " + n.whoNot() + ". E: get up"; }
