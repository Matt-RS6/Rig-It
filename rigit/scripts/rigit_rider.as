// Rig It: co-op, riding along in a friend's vehicle. Included by rigit_list_home.as.
//
// Whoever rides sees the small map the way the driver does: it turns with the vehicle and shows where the driver is going. Of the gauges he gets the speed, nothing else.
// The driver tells where he is going, his waypoint or else the mark of his job, while somebody sits beside him:   G  x z  w (a waypoint) or m (a mark)  its name     or   G  -   for nowhere
// What you sit in, at the wheel or beside a friend, is seatedIn() in rigit_cabin.as.

class Goal
{
    vector2 at; bool isWay = false; string name = "";
    vector3 ground() { vector3 p(at.x, 0, at.y); p.y = max(0.f, game.getGroundHeight(p)); return p; }
}
dictionary goalOf;                                       // a player's number in this session -> his Goal@
/// Where the driver is going, while you ride along. null: you don't, or he is going nowhere
Goal@ driversGoal() { Goal@ g = null; if (coopOn && @me == null && game.coopRiding()) goalOf.get("" + game.coopDriver(game.coopRidesIn()), @g); return g; }
void goalHear(array<string>@ f, int from)
{
    string who = "" + from; array<string>@ p = f[1].split(" "); if (f.length() < 3 || p.length() < 2) { goalOf.delete(who); return; }
    Goal g; g.at = vector2(float(parseFloat(p[0])), float(parseFloat(p[1]))); g.isWay = f[2] == "w"; g.name = g.isWay || f.length() < 4 ? game.coopName(from) + "'s waypoint" : f[3];
    Goal@ was = null; if (goalOf.get(who, @was) && was.at == g.at && was.name == g.name) return; goalOf.set(who, @g);      // heard already: the way there stays as it is
}
/// Friend i sits in the vehicle you ride along in: he is where you are, and one marker does for all of you
bool besideMe(int i) { return @me == null && game.coopRiding() && game.coopFriendCar(i) == game.coopRidesIn(); }

class Rider : Feature
{
    string told = "-"; float tTell = 0.f, speed = -1.f; int riders = 0; Goal@ last = null;
    Rider() { id = "rider"; }
    void begin() override { leave(); }
    void leave() override { told = "-"; riders = 0; speed = -1.f; @last = null; goalOf.deleteAll(); }
    void frame(float dt) override
    {
        Goal@ his = driversGoal(); if (his !is last) { if (@his == null || his.isWay || @last == null || last.isWay) { routeWait = 0.f; routeFor = vector2(-1, -1); } if (@wayNode != null) wayNode.setVisible(false); @last = his; }      // got in, got out, or he is going somewhere else: the line on the map at once
        if (!coopOn) { if (told != "-" || !goalOf.isEmpty()) leave(); return; }
        tTell -= dt; if (tTell > 0.f) return; tTell = 0.25f; int n = 0; if (@me != null) for (int i = 0; i < game.coopFriends(); i++) { BeamClass@ t = carOf(game.coopFriendCar(i)); if (@t != null && t.getInstanceId() == me.getInstanceId()) n++; }
        string s = n == 0 ? "-" : hasWay ? f0(way.x) + " " + f0(way.y) + TB + "w" : markLabel != "" ? f0(markAt.x) + " " + f0(markAt.z) + TB + "m" + TB + join(markLabel.split(TB), " ") : "-";
        if (n > riders) told = ""; riders = n; if (s != told) { told = s; game.coopSend("G" + TB + s); }       // whoever has just sat down hasn't heard it
    }
    /// The driver's destination in the world, like your own, and the speed
    void offers(BeamClass@ t) override { if (@me == null && game.coopRiding() && offId == "" && sideHint == "") sideHint = "ENTER: get out    M: map"; }      // not "get in"
    void draw(float dt) override
    {
        BeamClass@ t = @me == null && game.coopRiding() ? carOf(game.coopRidesIn()) : null; if (@t == null) { speed = -1.f; return; }
        float v = t.getSpeed(); speed = speed < 0.f ? v : speed + (v - speed) * clamp(dt * 5.f, 0.f, 1.f); drawSpeed(speed);        // his truck comes in pictures, a few feet apart: the needle mustn't show them
        Goal@ his = driversGoal(); if (@his == null) return; vector3 p = his.ground(); if (flat(pos, p) > TAG_REACH || (hasWay && way.distance(his.at) < 5.f) || (markLabel != "" && flat(markAt, p) < 5.f)) return;
        drawTag("rigit_goal", p, his.name, his.isWay ? color(0.55f, 0.75f, 1, 1) : C_GOLD);
    }
}
/// A dial for the speed alone, where the driver has his gauges. v: m/s
void drawSpeed(float v)
{
    DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 c(DS.x - 150.f * U, DS.y - 150.f * U); float R = 122.f * U; bool mph = imperial(); int top = mph ? 120 : 200; v *= mph ? 2.23694f : 3.6f;
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_speed", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    dl.AddCircleFilled(c, R + 8.f * U, rgb(0x0d1114, 0.82f), 64); dl.AddCircle(c, R + 8.f * U, rgb(0xffffff, 0.16f), 64, 2.f * U);
    for (int i = 0; i <= top; i += 10) { bool b = i % 20 == 0; vector2 d = dir(-120.f + 240.f * i / top); dl.AddLine(c + d * (R - (b ? 17.f : 11.f) * U), c + d * (R - 2.f * U), rgb(0xffffff, b ? 0.9f : 0.45f), (b ? 2.6f : 1.6f) * U); if (b) txtMid(F_BOLD, 18, c + d * (R - 33.f * U), rgb(0xffffff, 0.85f), "" + i); }
    vector2 nd = dir(-120.f + 240.f * clamp(v / top, 0.f, 1.02f)); dl.AddLine(c + nd * 46.f * U, c + nd * (R - 9.f * U), rgb(0xffb03a), 4.f * U);
    txtMid(F_HEAD, 50, c + vector2(0, -8) * U, C_WHITE, f0(v)); txtMid(F_BOLD, 14, c + vector2(0, 22) * U, rgb(0xffffff, 0.55f), mph ? "mph" : "km/h"); dl.PopClipRect(); ImGui::End();
}
