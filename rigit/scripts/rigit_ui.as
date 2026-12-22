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

void openScreen(int s) { screen = s; screenTime = 0.f; pressing = dragging = false; toast = ""; closeMenu(); ImGui::SetNextWindowFocus(); }
void closeScreen() { screen = SCR_NONE; eSpent = true; }
/// Starts the full-screen window. The mouse stops turning the view and the keys stop driving while it is up.
bool beginScreen(float dt, bool escCloses = true)
{
    DS = game.getDisplaySize(); U = DS.y / 1080.f; if (DS.x / DS.y < 1.55f) U = DS.x / 1674.f;
    screenTime += dt; if (toastTime > 0.f) toastTime -= dt;
    if (screenTime < 0.1f) ImGui::SetNextWindowFocus();
    ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true;
    ImGui::Begin("rigit_screen", open, 1|2|4|8|16|32|128|256); ImGui::CaptureKeyboardFromApp(true); ImGui::CaptureMouseFromApp(true);
    @dl = ImGui::GetWindowDrawList(); dl.PushClipRect(vector2(0, 0), DS, false);
    MP = ImGui::GetMousePos(); clicked = ImGui::IsMouseClicked(0); released = ImGui::IsMouseReleased(0); overUi = false;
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
bool hit(vector2 a, vector2 size) { bool h = over(a, size); if (h) overUi = true; bool z = h && released && !dragging && pressAt.x >= a.x && pressAt.y >= a.y && pressAt.x < a.x + size.x && pressAt.y < a.y + size.y; if (z) play("click"); return z; }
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
