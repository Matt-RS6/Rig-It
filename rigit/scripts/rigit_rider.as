// Rig It: co-op, riding along in a friend's vehicle. Included by rigit_list_home.as.
//
// Whoever rides sees the small map the way the driver does: it turns with the vehicle and shows where the driver is going. Of the gauges he gets the speed, nothing else.
// Where somebody is going (his waypoint, else the mark of his job) goes to the others as a line of its own:   G  at name     or   G  -

// What you sit in, at the wheel or beside a friend, is seatedIn() in rigit_cabin.as.

dictionary goalOf;                                       // a player's number in this session -> "x z name" of where he is going
/// You ride along and the driver is going somewhere
bool driversGoal(vector2 &out to, string &out name)
{
    if (!coopOn || !game.coopRiding()) return false; string s; int who = game.coopDriver(game.coopRidesIn()); if (who < 0 || !goalOf.get("" + who, s)) return false;
    array<string>@ a = s.split("|"); if (a.length() < 2) return false; array<string>@ p = a[0].split(" "); if (p.length() < 2) return false; to = vector2(float(parseFloat(p[0])), float(parseFloat(p[1]))); name = a[1]; return true;
}
int carId(int key) { BeamClass@ t = key < 1 ? null : carOf(key); return @t == null ? -1 : t.getInstanceId(); }
void goalHear(array<string>@ f, int from) { if (f.length() < 2 || f[1] == "-") goalOf.delete("" + from); else goalOf.set("" + from, f[1]); }

class Rider : Feature
{
    string told = "-"; float tTell = 0.f; int friends = 0;
    Rider() { id = "rider"; }
    void begin() override { told = "-"; goalOf.deleteAll(); friends = 0; }
    void leave() override { goalOf.deleteAll(); }
    void frame(float dt) override
    {
        if (!coopOn) { told = "-"; return; } tTell -= dt; if (tTell > 0.f) return; tTell = 0.5f; int n = game.coopFriends(); if (n != friends) { if (n > friends) told = ""; friends = n; }       // whoever has just come in hasn't heard it
        vector2 to; string s = "-"; if (!game.coopRiding() && gpsTarget(to)) s = f0(to.x) + " " + f0(to.y) + "|" + (hasWay ? "Waypoint" : join(join(markLabel.split("|"), " ").split(TB), " ")); if (s != told) { told = s; game.coopSend("G" + TB + s); }
    }
    /// The driver's destination in the world, like your own, and the speed
    void draw(float dt) override
    {
        if (!game.coopRiding() || @me != null) return; BeamClass@ t = carOf(game.coopRidesIn()); if (@t == null) return; vector2 to; string name; if (driversGoal(to, name)) { vector3 p(to.x, 0, to.y); p.y = max(0.f, game.getGroundHeight(p)); if (flat(pos, p) < TAG_REACH) drawTag("rigit_goal", p, name, color(0.55f, 0.75f, 1, 1)); }
        drawSpeed(t);
    }
}
/// A dial for the speed alone, where the driver has his gauges
void drawSpeed(BeamClass@ t)
{
    DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 c(DS.x - 150.f * U, DS.y - 150.f * U); float R = 122.f * U; bool mph = imperial(); int top = mph ? 120 : 200, big = 20, step = 10; float v = abs(t.getSpeed()) * (mph ? 2.23694f : 3.6f);
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_speed", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    dl.AddCircleFilled(c, R + 8.f * U, rgb(0x0d1114, 0.82f), 64); dl.AddCircle(c, R + 8.f * U, rgb(0xffffff, 0.16f), 64, 2.f * U);
    for (int i = 0; i <= top; i += step) { bool b = i % big == 0; vector2 d = dir(-120.f + 240.f * i / top); dl.AddLine(c + d * (R - (b ? 17.f : 11.f) * U), c + d * (R - 2.f * U), rgb(0xffffff, b ? 0.9f : 0.45f), (b ? 2.6f : 1.6f) * U); if (b) txtMid(F_BOLD, 16, c + d * (R - 32.f * U), rgb(0xffffff, 0.85f), "" + i); }
    vector2 nd = dir(-120.f + 240.f * clamp(v / top, 0.f, 1.02f)); dl.AddLine(c + nd * 46.f * U, c + nd * (R - 9.f * U), rgb(0xffb03a), 4.f * U);
    txtMid(F_HEAD, 50, c + vector2(0, -8) * U, C_WHITE, f0(v)); txtMid(F_BOLD, 14, c + vector2(0, 22) * U, rgb(0xffffff, 0.55f), mph ? "mph" : "km/h"); dl.PopClipRect(); ImGui::End();
}
