// Rig It: shared state, saving, on-screen prompts and menus. Included by rigit_game.as.

bool  story = false;          // the single-player story (world map, not multiplayer)
bool  sandbox = false;        // the test level: everything works, nothing is saved, money is plentiful
float money = 0.f;
bool  hasKeys = false;
int   truckId = -1;           // the player's own pickup
LocalStorageClass@ db = null;
float saveTimer = 20.f;

array<BeamClass@>@ actors;    // everything in the world, refreshed once per frame
BeamClass@ me = null;         // vehicle we sit in, or null on foot
vector3 pos;                  // player on foot, or the vehicle
float rot = 0.f;              // facing on foot, radians
vector3 fwd;                  // facing on foot
float now = 0.f;

// ---------------------------------------------------------------- math

vector3 cross(vector3 a, vector3 b) { return vector3(a.y*b.z - a.z*b.y, a.z*b.x - a.x*b.z, a.x*b.y - a.y*b.x); }
float flat(vector3 a, vector3 b) { return vector3(a.x - b.x, 0, a.z - b.z).length(); }
float clamp(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
float lerp(float a, float b, float t) { return a + (b - a) * t; }
quaternion yawQ(float degrees_) { return quaternion(radian(degrees_ * 0.0174533f), vector3(0, 1, 0)); }
/// A point given in the garage's own frame (x out of the door, z to the side)
vector3 garagePoint(float x, float z, float h = 0.f)
{
    float a = gYaw * 0.0174533f;
    return vector3(gLift.x + x*cos(a) + z*sin(a), gLift.y + h, gLift.z - x*sin(a) + z*cos(a));
}
string f0(float v) { return formatFloat(v, "", 0, 0); }
string f1(float v) { return formatFloat(v, "", 0, 1); }
string cash(float v) { string s = formatFloat(abs(v), "", 0, 0); for (int i = int(s.length()) - 3; i > 0; i -= 3) s = s.substr(0, i) + "," + s.substr(i); return (v < -0.5f ? "-$" : "$") + s; }
string pct(float v) { return f0(clamp(v, 0, 1) * 100.f) + "%"; }

BeamClass@ actorById(int id)
{
    if (id < 0) return null;
    for (uint i = 0; i < actors.length(); i++) if (actors[i].getInstanceId() == id) return actors[i];
    return null;
}
void removeActor(int id)
{
    game.pushMessage(MSG_SIM_DELETE_ACTOR_REQUESTED, {{"instance_id", id}});
}
bool isKind(BeamClass@ a, string what) { return a.getTruckFileName().findFirst(what) >= 0; }

// ---------------------------------------------------------------- money and messages

string flashText = ""; float flashTime = 0.f; color flashColor = color(1, 1, 1, 1);
void say(string s, float secs = 3.5f) { flashText = s; flashTime = secs; flashColor = color(1, 1, 1, 1); game.log("[RigIt] " + s); }
void good(string s) { say(s, 4.5f); flashColor = color(0.55f, 1, 0.55f, 1); }
void bad(string s)  { say(s, 4.5f); flashColor = color(1, 0.55f, 0.45f, 1); }

void earn(float v, string why) { money += v; good("+" + cash(v) + "  " + why); play("cash"); saveSoon(); }
bool spend(float v, string what)
{
    if (money + 0.01f < v) { bad("You need " + cash(v) + " for " + what + ", you have " + cash(money)); return false; }
    money -= v; saveSoon(); return true;
}
void saveSoon() { if (saveTimer > 1.5f) saveTimer = 1.5f; }

// ---------------------------------------------------------------- interaction: one prompt at a time, E does it

string offId = ""; string offText = ""; float offHold = 0.f; float offDist = 1e9f;
string holdId = ""; float holdTime = 0.f; bool eDown = false; bool eEdge = false; bool eSpent = false;
string sideHint = "";        // extra line under the prompt

/// Offer an action for this frame; the closest one wins. hold = seconds E must be held (0 = tap).
void offer(string id, string text, float dist, float hold = 0.f)
{
    if (dist < offDist) { offId = id; offText = text; offHold = hold; offDist = dist; }
}
/// What a quick tap of E does while holding it would do something else
string tapId = "", tapText = "";
void offerTap(string id, string text) { tapId = id; tapText = text; }
void beginOffers()
{
    tapId = ""; offId = ""; offText = ""; offDist = 1e9f; sideHint = "";
    bool e = inputs.isKeyDown(KC_E);
    eEdge = e && !eDown; eDown = e;
    if (!e) eSpent = false;
}
/// Returns the id of an action that was just completed, or ""
string takeAction(float dt)
{
    if (!eDown && tapId != "" && holdId == offId && offId != "" && holdTime > 0.f && holdTime < 0.3f) { holdTime = 0.f; holdId = ""; return tapId; }
    if (offId == "" || !eDown || eSpent) { holdTime = 0.f; holdId = ""; return ""; }
    if (offHold <= 0.f)
    {
        if (!eEdge) return "";
        eSpent = true; return offId;
    }
    if (holdId != offId) { if (!eEdge && holdId == "") return ""; holdId = offId; holdTime = 0.f; }
    holdTime += dt; if (holdId.findFirst("off:") == 0 || holdId.findFirst("fit:") == 0) playLoop("ratchet", pos + fwd * 0.8f, 0.8f);
    if (holdTime < offHold) return "";
    eSpent = true; holdTime = 0.f; holdId = "";
    return offId;
}

// ---------------------------------------------------------------- keyboard menus

string menuId = ""; string menuTitle = ""; string menuNote = "";
array<string> menuItems, menuRight;
int menuSel = 0;
vector3 menuPin; bool menuPinned = false; int pinFrame = -9;
/// Stand still while a menu is open. The spot is taken once both feet are on the ground: while you sit in the truck the game still knows the place
/// where you got in, and a menu that stayed open while getting out put you back there, miles away
void standStill()
{
    if (@me != null || game.getPersonBoarding() != 0) { menuPinned = false; return; }
    if (!menuPinned || sndFrame > pinFrame + 2 || sndFrame < pinFrame) { menuPin = game.getPersonPosition(); menuPinned = true; } pinFrame = sndFrame;      // it only holds you for as long as it is asked to: the next menu may be miles from the last one
    game.setPersonPosition(menuPin);
}
bool menuPressed = false;    // E was pressed on a line this frame

void openMenu(string id, string title)
{
    if (menuId != id) menuSel = 0;
    menuId = id; menuTitle = title; menuNote = ""; menuItems.resize(0); menuRight.resize(0); menuPinned = false;
}
void menuLine(string s, string right = "") { menuItems.insertLast(s); menuRight.insertLast(right); }
void closeMenu() { if (menuId != "") eSpent = true; menuId = ""; }
int menuWay = 0; float menuNext = 0.f;
/// Returns the chosen line, or -1
int runMenu()
{
    if (menuId == "") return -1;
    standStill();
    int n = int(menuItems.length());
    int way_ = (inputs.isKeyDown(KC_DOWN) ? 1 : 0) - (inputs.isKeyDown(KC_UP) ? 1 : 0); // one line per press; it runs on when the key stays down
    if (way_ != menuWay) { menuWay = way_; menuNext = now + 0.42f; if (n > 0 && way_ != 0) menuSel = (menuSel + n + way_) % n; } else if (n > 0 && way_ != 0 && now > menuNext) { menuNext = now + 0.09f; menuSel = (menuSel + n + way_) % n; }
    if (menuSel >= n) menuSel = 0;
    if (inputs.isKeyDownValueBounce(KC_Q, 0.3f)) { closeMenu(); return -1; }
    drawMenu();
    if (eEdge && !eSpent) { eSpent = true; return n > 0 ? menuSel : -2; }
    return -1;
}

// ---------------------------------------------------------------- drawing

const int WF = 1|2|4|8|32|64|256;   // no title, resize, move, scrollbar, collapse; auto resize; no saved settings
const color C_GOLD = color(1, 0.82f, 0.32f, 1), C_DIM = color(0.72f, 0.74f, 0.78f, 1), C_GREEN = color(0.55f, 1, 0.55f, 1), C_RED = color(1, 0.45f, 0.35f, 1), C_WHITE = color(1, 1, 1, 1);
string objTitle = "", objText = "";      // objective panel, set every frame by the tutorial or the job

bool panel(string id, float px, float py, float ax, float ay, float scale = 1.25f)
{
    vector2 ds = game.getDisplaySize();
    ImGui::SetNextWindowPos(vector2(ds.x * px, ds.y * py), 0, vector2(ax, ay));
    bool open = true; ImGui::PushFont(1, panelPx(scale));
    bool ok = ImGui::Begin(id, open, WF);
    return ok;
}
void endPanel() { ImGui::End(); ImGui::PopFont(); }
float panelPx(float scale) { return 18.5f * scale * clamp(game.getDisplaySize().y / 900.f, 0.8f, 2.6f); }
string barText(float t, int n = 20)
{
    string s = "";
    for (int i = 0; i < n; i++) s += (i < int(t * n + 0.5f)) ? "|" : ".";
    return "[" + s + "]";
}
void drawPrompt()
{
    bool act = offId != "" && !cardOwns(); if (!act && flashTime <= 0.f && sideHint == "") return;        // a card says it itself
    if (panel("rigit_prompt", 0.5f, 0.86f, 0.5f, 1.f))
    {
        if (flashTime > 0.f) ImGui::TextColored(flashColor, flashText);
        if (act)
        {
            ImGui::TextColored(C_GOLD, offHold > 0.f ? "Hold E" : "E"); ImGui::SameLine(); ImGui::Text(offText);
            if (offHold > 0.f && holdTime > 0.f) ImGui::Text(barText(holdTime / offHold, 30));
            else if (tapId != "") { ImGui::TextColored(C_GOLD, "Tap E"); ImGui::SameLine(); ImGui::Text(tapText); }
        }
        if (sideHint != "") ImGui::TextColored(C_DIM, sideHint);
    }
    endPanel();
}
void drawTop()
{
    if (panel("rigit_money", 0.985f, 0.02f, 1.f, 0.f, 1.5f)) ImGui::TextColored(C_GREEN, cash(money));
    endPanel();
    if (objText == "") return;
    if (panel("rigit_objective", 0.015f, 0.02f, 0.f, 0.f))
    {
        ImGui::TextColored(C_GOLD, objTitle);
        ImGui::Text(wrap(objText, 52));
    }
    endPanel();
}
string wrap(string s, uint width)
{
    array<string>@ w = s.split(" "); string outp = ""; uint n = 0;
    for (uint i = 0; i < w.length(); i++)
    {
        if (n + w[i].length() > width) { outp += "\n"; n = 0; }
        else if (n > 0) { outp += " "; n++; }
        outp += w[i]; n += w[i].length();
        int nl = w[i].findLast("\n"); if (nl >= 0) n = w[i].length() - uint(nl);
    }
    return outp;
}
void drawMenu()
{
    if (panel("rigit_menu", 0.5f, 0.45f, 0.5f, 0.5f, 1.35f))
    {
        ImGui::TextColored(C_GOLD, menuTitle); ImGui::SameLine(0, 40); ImGui::TextColored(C_GREEN, cash(money));
        ImGui::Separator();
        if (menuNote != "") { ImGui::Text(wrap(menuNote, 60)); if (menuItems.length() > 0) ImGui::Separator(); }
        float wideAt = 0.f;
        for (uint i = 0; i < menuItems.length(); i++) { float w = ImGui::TextSize(1, panelPx(1.35f), "> " + menuItems[i]).x; if (w > wideAt) wideAt = w; }
        int first = menuSel > 9 ? menuSel - 9 : 0;
        for (int i = first; i < int(menuItems.length()) && i < first + 14; i++)
        {
            bool s = i == menuSel;
            ImGui::TextColored(s ? C_GOLD : C_WHITE, (s ? "> " : "  ") + menuItems[i]);
            if (menuRight[i] != "") { ImGui::SameLine(wideAt + panelPx(2.4f)); ImGui::TextColored(s ? C_GOLD : C_DIM, menuRight[i]); }
        }
        ImGui::Separator();
        ImGui::TextColored(C_DIM, menuItems.length() > 0 ? "Up/Down: choose    E: select    Q: close" : "E: continue");
    }
    endPanel();
}

// ---------------------------------------------------------------- the light column over the current target

Ogre::SceneNode@ markNode = null;
bool markBroken = false;
int markSerial = 0;
vector3 markAt; string markLabel = "";
/// Name and distance floating over a place; pinned to the screen edge when it's behind you
void drawTag(string id, vector3 at3, string label, color c)
{
    vector2 ds = game.getDisplaySize(); vector2 at; vector3 cam = game.getCameraPosition(), dir = game.getCameraDirection();
    vector3 to = at3 + vector3(0, 1.6f, 0) - cam; float d = flat(pos, at3); string text = label + "  " + kmText(d);
    bool seen = to.dotProduct(dir) > 0.f && game.getScreenPosFromWorldPos(at3 + vector3(0, 1.6f, 0), at);
    if (!seen || at.x < ds.x * 0.06f || at.x > ds.x * 0.94f)
    {
        bool right = dir.x * to.z - dir.z * to.x > 0.f;
        at = vector2(right ? ds.x * 0.93f : ds.x * 0.07f, ds.y * 0.5f); text = right ? text + " >" : "< " + text;
    }
    at.y = clamp(at.y, ds.y * 0.14f, ds.y * 0.62f);
    ImGui::SetNextWindowPos(at, 0, vector2(0.5f, 1.f)); bool open = true; ImGui::PushFont(1, panelPx(1.15f));
    if (ImGui::Begin(id, open, WF | 512)) ImGui::TextColored(c, text);
    endPanel();
}
const float TAG_REACH = 609.6f;      // 2,000 feet; from further away the compass shows the way
void drawMark() { if (menuId != "") return; if (markLabel != "" && flat(pos, markAt) < TAG_REACH) drawTag("rigit_mark", markAt, markLabel, C_GOLD); if (hasWay && flat(pos, wayPoint()) < TAG_REACH) drawTag("rigit_way", wayPoint(), "Waypoint", color(0.55f, 0.75f, 1, 1)); }
void mark(vector3 at, string label)
{
    markAt = at; markLabel = label;
    placeMarker(at, true);
}
/// Name and distance only, for what moves or stands right there
void tag(vector3 at, string label) { markAt = at; markLabel = label; placeMarker(at, false); }
void unmark() { markLabel = ""; placeMarker(vector3(0, -500, 0), false); }
void placeMarker(vector3 at, bool on)
{
    if (markBroken) return;
    if (@markNode == null)
    {
        if (!on) return;
        @markNode = spawnProp("rigit_marker.mesh", at, 0.f);
        if (@markNode == null) { markBroken = true; return; }
    }
    if (on && flat(at, pos) < (@me == null ? 1.2f : 14.f)) on = false;   // no column in your face
    markNode.setPosition(at); markNode.setVisible(on);
}
/// A plain mesh in the scene (no physics)
int propSerial = 0;
Ogre::SceneNode@ spawnProp(string mesh, vector3 at, float yawDeg)
{
    string n = "rigit_prop_" + formatInt(int(game.getTime() * 1000.f) % 100000000) + "_" + (propSerial++);
    Ogre::Entity@ e = game.getSceneManager().createEntity(n, mesh);
    if (@e == null) { game.log("[RigIt] no mesh " + mesh); return null; }
    Ogre::SceneNode@ node = game.getSceneManager().getRootSceneNode().createChildSceneNode(n, at, yawQ(yawDeg));
    e.setRenderingDistance(mesh.findFirst("rigit_marker") == 0 ? 6000.f : 900.f); node.attachObject(e);
    return node;
}

// ---------------------------------------------------------------- miles or kilometres, as set in the game's options
bool imperial() { return true; }                                                    // Matt: imperial everywhere
/// The game reckons in liters and meters; this is what people read
string qtNum(float l) { return f1(l * 1.05669f); }
string qt(float l) { return qtNum(l) + " qt"; }
string gal(float l) { return f1(l * 0.264172f) + " gal"; }
string feet1(float m) { return f1(m * 3.28084f) + " ft"; }
string feetIn(float m) { int i = int(m * 39.3701f + 0.5f); return "" + (i / 12) + "' " + (i % 12) + "\""; }
string kmText(float m) { if (!imperial()) return m >= 1000.f ? f1(m / 1000.f) + " km" : f0(m) + " m"; return m >= 160.f ? f1(m / 1609.344f) + " mi" : f0(int(m * 0.32808f) * 10) + " ft"; }
string speedText(float ms) { return imperial() ? f0(ms * 2.23694f) + " mph" : f0(ms * 3.6f) + " km/h"; }
string odoText(double km) { return imperial() ? f0(float(km / 1.609344)) + " mi" : f0(float(km)) + " km"; }
string clockText() { float h = game.getHour(); int hh = int(h) % 24, mm = int((h - int(h)) * 60.f); return (hh % 12 == 0 ? 12 : hh % 12) + ":" + (mm < 10 ? "0" : "") + mm + (hh < 12 ? " AM" : " PM"); }
bool isDark() { float h = game.getHour(); return h < 5.2f || h > 19.2f; }
/// How far a point is from the line through the crosshair
// ---- the rule for everything you can use: the dot has to be on it ----
/// How far along the look a box is, -1 = not on it
float slab(vector3 e, vector3 d, vector3 lo, vector3 hi)
{
    float t0 = 0.f, t1 = 7.f; for (int i = 0; i < 3; i++) { if (abs(d[i]) < 1e-6f) { if (e[i] < lo[i] || e[i] > hi[i]) return -1.f; continue; } float a = (lo[i] - e[i]) / d[i], b = (hi[i] - e[i]) / d[i]; if (a > b) { float c = a; a = b; b = c; } if (a > t0) t0 = a; if (b < t1) t1 = b; if (t0 > t1) return -1.f; }
    return t0;
}
float hitBox(vector3 c, vector3 h, quaternion q) { quaternion i = q.UnitInverse(); return slab(i * (game.getCameraPosition() - c), i * game.getCameraDirection(), h * -1.f, h); }
/// The dot on something lying about; small things are a little easier to hit than they are big
float hitItem(ItemClass@ a) { vector3 h = a.getHalfSize(); return hitBox(a.getPosition(), vector3(max(h.x + 0.03f, 0.09f), max(h.y + 0.03f, 0.09f), max(h.z + 0.03f, 0.09f)), a.getRotation()); }
/// The dot on a box of a truck, in truck coordinates
float hitTruck(BeamClass@ t, vector3 lo, vector3 hi) { vector3 e = game.getCameraPosition(), a = toTruck(t, e); return slab(a, toTruck(t, e + game.getCameraDirection()) - a, lo, hi); }
/// The dot on a ball
bool on(vector3 p, float r) { return aimOff(p) < r; }
/// For offers: the nearer of two things under the dot wins
float ord(float t) { return 0.15f + max(t, 0.f) * 0.05f; }
float aimOff(vector3 p) { vector3 v = p - game.getCameraPosition(), d = game.getCameraDirection(); return v.dotProduct(d) <= 0.f ? 9.f : cross(v, d).length(); }
