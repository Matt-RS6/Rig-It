// Rig It: full-screen, mouse-driven screens (the map, the shop computer) and the small tools they are drawn with.

const string UI_RG = "RigItItemsRG";
const int F_TEXT = 1, F_BOLD = 2, F_HEAD = 3;
const int SCR_NONE = 0, SCR_MAP = 1, SCR_SHOP = 2;
int screen = SCR_NONE; float screenTime = 0.f;          // which one is open, and for how long
ImDrawList@ dl = null; float U = 1.f; vector2 DS, MP;   // where to draw, size of one unit (1080p pixel), display size, mouse
bool clicked = false, released = false, pressing = false; vector2 pressAt; bool dragging = false; bool overUi = false;
string toast = ""; float toastTime = 0.f; bool toastBad = false;

Ogre::TexturePtr loadTex(string file) { return Ogre::TextureManager::getSingleton().load(file, UI_RG); }
color rgb(int hex, float a = 1.f) { return color(float((hex >> 16) & 255) / 255.f, float((hex >> 8) & 255) / 255.f, float(hex & 255) / 255.f, a); }
color fade(color c, float a) { return color(c.r, c.g, c.b, c.a * a); }
color mix(color a, color b, float t) { return color(lerp(a.r, b.r, t), lerp(a.g, b.g, t), lerp(a.b, b.b, t), lerp(a.a, b.a, t)); }

void openScreen(int s) { screen = s; screenTime = 0.f; pressing = dragging = false; toast = ""; closeMenu(); keyFresh(); ImGui::SetNextWindowFocus(); }
void closeScreen() { screen = SCR_NONE; eSpent = true; }
// ---- the arrow keys instead of the mouse, on screens that ask for it with keysHere(): they hop from one thing you can press to the next, ENTER presses it.
// What can be pressed is whatever went through hit() in the picture before. The pointer is where the keys put it until the mouse moves again
bool keyOn = false, keyGo = false, keyWant = false; vector2 keyAt, keyMouse; array<vector2> hotA, hotS, hotA0, hotS0; float keyScrollWas = 0.f, keyPan = 0.f;      // keyPan: nothing more to hop to that way, so the page moves (in pixels)
bool keyNew = false, keyFree = false; vector2 keyA, keyB;      // keyA, keyB: a page in the middle of the screen. Up and down stay in it, or stay out of it
bool inPage(vector2 p) { return p.x >= keyA.x && p.y >= keyA.y && p.x <= keyB.x && p.y <= keyB.y; }
void keysHere() { keyWant = true; }
void keyFresh() { keyNew = true; keyFree = false; keyA = keyB = vector2(0, 0); keyAt = vector2(-1e6f, -1e6f); keyScrollWas = 0.f; }
/// The page moved under the pointer (`now` in pixels). Returns how far it should go on so that you see where you are
float keyScroll(float now, float top, float bottom) { if (keyOn) keyAt.y -= now - keyScrollWas; keyScrollWas = now; if (!keyOn || keyFree || keyAt.y < -1e5f) return 0.f; return keyAt.y > bottom ? keyAt.y - bottom : keyAt.y < top ? keyAt.y - top : 0.f; }
array<float> keyHeld(4);
/// 1 when the key goes down, and again and again while it stays down, but not before half a second and not faster than you can follow
int keyTap(int i, int k) { if (!ImGui::IsKeyDown(k)) { keyHeld[i] = 0.f; return 0; } float was = keyHeld[i]; keyHeld[i] += max(0.001f, frameTime); return was == 0.f || (was > 0.45f && floor((was - 0.45f) / 0.13f) != floor((keyHeld[i] - 0.45f) / 0.13f)) ? 1 : 0; }
void keyFrame()
{
    hotA0 = hotA; hotS0 = hotS; hotA.resize(0); hotS.resize(0); keyGo = false; keyPan = 0.f; if (keyNew) { keyNew = false; hotA0.resize(0); hotS0.resize(0); } if (!keyWant) { keyOn = false; return; } keyWant = false; vector2 m = ImGui::GetMousePos();
    if (keyOn && (m.distance(keyMouse) > 5.f || ImGui::IsMouseClicked(0))) keyOn = false; int x = keyTap(0, KC_RIGHT) - keyTap(1, KC_LEFT), y = keyTap(2, KC_DOWN) - keyTap(3, KC_UP);
    if (!keyOn && (x != 0 || y != 0)) { keyOn = true; keyMouse = m; keyAt = vector2(-1e6f, -1e6f); x = y = 0; }
    if (!keyOn) return; int at = -1, best = -1; float b = 1e12f;
    for (uint i = 0; i < hotA0.length(); i++) if (keyAt.x >= hotA0[i].x && keyAt.y >= hotA0[i].y && keyAt.x <= hotA0[i].x + hotS0[i].x && keyAt.y <= hotA0[i].y + hotS0[i].y) at = i;
    for (uint i = 0; i < hotA0.length(); i++)
    {
        if (int(i) == at) continue; vector2 c = hotA0[i] + hotS0[i] * 0.5f; float d;
        if (at < 0) d = keyAt.x < -1e5f ? c.y * 3.f + c.x + (keyB.x > 0.f && !inPage(c) ? 1e5f : 0.f) : c.distance(keyAt);                     // the first one, or the nearest if the one you were on is gone
        else { if (x == 0 && y == 0) break; vector2 from = hotA0[at] + hotS0[at] * 0.5f, g = c - from; if (y != 0 && keyB.x > 0.f && inPage(from) != inPage(c) && ((y > 0 && inPage(from)) || c.x < keyA.x || from.x < keyA.x)) continue; float ahead = x != 0 ? g.x * x : g.y * y, side = x != 0 ? max(0.f, abs(g.y) - (hotS0[at].y + hotS0[i].y) * 0.35f) : max(0.f, abs(g.x) - (hotS0[at].x + hotS0[i].x) * 0.35f); if (ahead < 4.f * U) continue; d = ahead + side * 3.f; }
        if (d < b) { b = d; best = i; }
    }
    if (best >= 0) { keyAt = hotA0[best] + hotS0[best] * 0.5f; if (at >= 0) { play("click", pos, 0.25f); keyFree = false; } } else if (y != 0) { keyPan = y * 170.f * U; keyFree = true; } keyGo = at >= 0 && screenTime > 0.25f && (ImGui::IsKeyPressed(KC_RETURN, false));
}
/// Starts the full-screen window. The mouse stops turning the view and the keys stop driving while it is up.
bool beginScreen(float dt, bool escCloses = true)
{
    DS = game.getDisplaySize(); U = DS.y / 1080.f; if (DS.x / DS.y < 1.55f) U = DS.x / 1674.f;
    screenTime += min(dt, 0.08f); if (toastTime > 0.f) toastTime -= dt;
    if (screenTime < 0.1f) ImGui::SetNextWindowFocus();
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true;
    ImGui::Begin("rigit_screen", open, 1|2|4|8|16|32|128|256); ImGui::CaptureKeyboardFromApp(true); ImGui::CaptureMouseFromApp(true);
    @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    MP = ImGui::GetMousePos(); clicked = ImGui::IsMouseClicked(0); released = ImGui::IsMouseReleased(0); overUi = false; keyFrame();
    if (keyOn) { MP = keyAt; clicked = pressing = dragging = false; released = keyGo; pressAt = keyAt; }
    if (clicked) { pressing = true; dragging = false; pressAt = MP; }
    if (pressing && MP.distance(pressAt) > 6.f * U) dragging = true;
    if (escCloses && screenTime > 0.25f && ImGui::IsKeyPressed(KC_ESCAPE, false)) { closeScreen(); return false; }
    return true;
}
void endScreen()
{
    if (toastTime > 0.f)
    {
        float a = clamp(toastTime * 3.f, 0.f, 1.f); vector2 s = ImGui::TextSize(F_BOLD, 23 * U, toast), c(DS.x * 0.5f, DS.y - 118.f * U);
        dl.AddRectFilled(c - vector2(s.x * 0.5f + 26 * U, 27 * U), c + vector2(s.x * 0.5f + 26 * U, 27 * U), fade(toastBad ? rgb(0x8d2b20) : rgb(0x1f5a3c), a), 8 * U);
        dl.AddTextSized(F_BOLD, 23 * U, c - vector2(s.x * 0.5f, s.y * 0.5f), color(1, 1, 1, a), toast);
    }
    dl.PopClipRect(); ImGui::End(); if (released) pressing = false;
}
void tell(string s, bool wrong = false) { toast = s; toastBad = wrong; toastTime = 3.2f; game.log("[RigIt] " + s); }

bool over(vector2 a, vector2 size) { return MP.x >= a.x && MP.y >= a.y && MP.x < a.x + size.x && MP.y < a.y + size.y; }
/// A click that started and ended on this rectangle
bool hit(vector2 a, vector2 size) { hotA.insertLast(a); hotS.insertLast(size); bool h = over(a, size); if (h) overUi = true; if (h && keyOn) edgeBox(a - vector2(2, 2) * U, size + vector2(4, 4) * U, C_GOLD, 8, 3.f); bool z = h && released && !dragging && pressAt.x >= a.x && pressAt.y >= a.y && pressAt.x < a.x + size.x && pressAt.y < a.y + size.y; if (z) play("click"); return z; }
void fillBox(vector2 a, vector2 size, color c, float r = 0.f, int corners = 15) { dl.AddRectFilled(a, a + size, c, r * U, corners); }
void edgeBox(vector2 a, vector2 size, color c, float r = 0.f, float w = 1.f) { dl.AddRect(a, a + size, c, r * U, 15, w * U); }
float txt(int font, float size, vector2 p, color c, string s, float wrapAt = 0.f) { dl.AddTextSized(font, size * U, p, c, s, wrapAt); return ImGui::TextSize(font, size * U, s, wrapAt).y; }
float wide(int font, float size, string s) { return ImGui::TextSize(font, size * U, s).x; }
void txtMid(int font, float size, vector2 c, color col, string s) { vector2 t = ImGui::TextSize(font, size * U, s); dl.AddTextSized(font, size * U, c - t * 0.5f, col, s); }
void txtRight(int font, float size, vector2 p, color c, string s) { dl.AddTextSized(font, size * U, vector2(p.x - wide(font, size, s), p.y), c, s); }
/// Text with an outline, readable on any background
void halo(int font, float size, vector2 c, color col, color line, string s, float w = 1.6f)
{
    vector2 p = c - ImGui::TextSize(font, size * U, s) * 0.5f; w *= U;
    for (int i = 0; i < 8; i++) dl.AddTextSized(font, size * U, p + vector2(cos(i * 0.785398f), sin(i * 0.785398f)) * w, line, s);
    dl.AddTextSized(font, size * U, p, col, s);
}
bool button(vector2 a, vector2 size, string s, color bg, color fg, bool on = true, float r = 6.f, float ts = 21.f)
{
    bool h = on && over(a, size); if (over(a, size)) overUi = true;
    fillBox(a, size, on ? (h ? (pressing ? mix(bg, color(0, 0, 0, bg.a), 0.15f) : mix(bg, color(1, 1, 1, bg.a), 0.16f)) : bg) : fade(bg, 0.45f), r);
    txtMid(F_BOLD, ts, a + size * 0.5f, on ? fg : fade(fg, 0.55f), s); return on && hit(a, size);
}
void pic(const Ogre::TexturePtr &in t, vector2 a, vector2 size, vector2 uv0, vector2 uv1, color c) { dl.AddImage(t, a, a + size, uv0, uv1, c); }
