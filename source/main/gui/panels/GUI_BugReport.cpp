/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#ifdef _WIN32
#   ifndef NOMINMAX
#       define NOMINMAX
#   endif
#   include <windows.h>
#endif

#include "GUI_BugReport.h"

#include <array>
#include <atomic>
#include <chrono>
#include <functional>
#include <set>

#include "Actor.h"
#include "AppContext.h"
#include "Character.h"
#include "Engine.h"
#include "GameBrand.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "GUIManager.h"
#include "GUIUtils.h"
#include "PlatformUtils.h"

#include <cstdlib>
#include <deque>
#include <map>
#include <OgreRenderWindow.h>
#include <OgreRoot.h>
#include <OgreTextureManager.h>
#include <cstring>
#include <ctime>
#include <fstream>
#include <iomanip>
#include <sstream>

using namespace RoR;
using namespace GUI;

static const char* const WHERE = "https://github.com/Matt-RS6/Rig-It/issues/new";

static std::string Escape(std::string const& s)
{
    static const char* H = "0123456789ABCDEF"; std::string o;
    for (unsigned char c : s) if (std::isalnum(c) || c == '-' || c == '_' || c == '.') o += (char)c; else { o += '%'; o += H[c >> 4]; o += H[c & 15]; }
    return o;
}

static bool ToClipboard(std::vector<unsigned char> const& rgb, int w, int h)
{
#ifdef _WIN32
    const size_t row = (size_t(w) * 3 + 3) & ~size_t(3); HGLOBAL mem = GlobalAlloc(GMEM_MOVEABLE, sizeof(BITMAPINFOHEADER) + row * h); if (!mem) return false;
    unsigned char* p = static_cast<unsigned char*>(GlobalLock(mem)); if (!p) { GlobalFree(mem); return false; }
    BITMAPINFOHEADER head; std::memset(&head, 0, sizeof(head)); head.biSize = sizeof(head); head.biWidth = w; head.biHeight = h; head.biPlanes = 1; head.biBitCount = 24; head.biCompression = BI_RGB; head.biSizeImage = (DWORD)(row * h);
    std::memcpy(p, &head, sizeof(head)); p += sizeof(head);
    for (int y = 0; y < h; y++)
    {
        const unsigned char* a = &rgb[size_t(h - 1 - y) * w * 3]; unsigned char* b = p + row * y;
        for (int x = 0; x < w; x++, a += 3, b += 3) { b[0] = a[2]; b[1] = a[1]; b[2] = a[0]; }
    }
    GlobalUnlock(mem); if (!OpenClipboard(nullptr)) { GlobalFree(mem); return false; }
    EmptyClipboard(); const bool ok = SetClipboardData(CF_DIB, mem) != nullptr; CloseClipboard(); if (!ok) GlobalFree(mem); return ok;
#else
    return false;
#endif
}

void BugReport::Open()
{
    if (m_is_visible) return;
    m_is_visible = true; m_done = false; m_focus = true; m_text[0] = 0; m_folder.clear();
    m_paused = App::app_state->getEnum<AppState>() == AppState::SIMULATION && App::sim_state->getEnum<SimState>() == SimState::RUNNING && App::mp_state->getEnum<MpState>() != MpState::CONNECTED;
    try
    {
        Ogre::RenderWindow* win = App::GetAppContext()->GetRenderWindow(); m_width = win->getWidth(); m_height = win->getHeight(); m_pixels.assign(size_t(m_width) * m_height * 3, 0);
        win->copyContentsToMemory(Ogre::PixelBox(m_width, m_height, 1, Ogre::PF_B8G8R8, m_pixels.data()));
        if (m_texture) { Ogre::TextureManager::getSingleton().remove(m_texture); m_texture.reset(); }
        const int w = 480, h = std::max(1, 480 * m_height / std::max(1, m_width)); std::vector<unsigned char> little((size_t)w * h * 3); // Ogre refuses to resize pictures it does not own
        Ogre::Image::scale(Ogre::PixelBox(m_width, m_height, 1, Ogre::PF_B8G8R8, m_pixels.data()), Ogre::PixelBox(w, h, 1, Ogre::PF_B8G8R8, little.data())); Ogre::Image copy; copy.loadDynamicImage(little.data(), w, h, 1, Ogre::PF_B8G8R8);
        m_texture = Ogre::TextureManager::getSingleton().loadImage("rigit_bug_picture", Ogre::ResourceGroupManager::DEFAULT_RESOURCE_GROUP_NAME, copy, Ogre::TEX_TYPE_2D, 0);
    }
    catch (std::exception& e) { LOG(std::string("[RigIt|BugReport] no picture: ") + e.what()); m_pixels.clear(); m_texture.reset(); }
    m_where = this->Details(false); // as things are now, not as they are when the text is done
    if (m_paused) App::GetGameContext()->PushMessage(Message(MSG_SIM_PAUSE_REQUESTED));
}

void BugReport::Close()
{
    m_is_visible = false; m_pixels.clear();
    if (m_paused && App::app_state->getEnum<AppState>() == AppState::SIMULATION && App::sim_state->getEnum<SimState>() == SimState::PAUSED) App::GetGameContext()->PushMessage(Message(MSG_SIM_UNPAUSE_REQUESTED));
    m_paused = false;
}

// ---- How it runs: a line every 20 seconds of play, the last ones and the slowest one go into a report ----
struct Pace { float fps, slowest; size_t batches, triangles; float x, z; std::array<float, BugReport::PARTS> ms; };
static std::deque<Pace> s_pace; static Pace s_pace_low = { 1e9f, 0.f, 0, 0, 0.f, 0.f, {} };
static std::array<std::atomic<float>, BugReport::PARTS> s_spent; static std::chrono::high_resolution_clock::time_point s_lap = std::chrono::high_resolution_clock::now();
static std::array<std::atomic<float>, BugReport::PARTS> s_live; static std::string s_live_text;
void BugReport::Spent(Part part, float seconds) { s_spent[part].store(s_spent[part].load() + seconds); s_live[part].store(s_live[part].load() + seconds); }
std::string BugReport::LiveText() { return s_live_text; }
void BugReport::Lap(Part part) { const auto now = std::chrono::high_resolution_clock::now(); Spent(part, std::chrono::duration<float>(now - s_lap).count()); s_lap = now; }
static const char* PART_NAME[] = { "waiting for physics", "scripts", "game", "world", "scene", "reflections", "drawing", "graphics card", "physics beside it" };
static std::string PartsText(Pace const& p) { std::string o; for (int i = 0; i < BugReport::PARTS; i++) o += fmt::format("{}{} {:.1f}", i ? ", " : "ms: ", PART_NAME[i], p.ms[i]); return o; }
static std::string PaceText(Pace const& p) { return fmt::format("{:.0f} fps, slowest picture {:.0f} ms, {} batches, {:.2f} M triangles at {:.0f}, {:.0f}", p.fps, p.slowest, p.batches, p.triangles / 1e6f, p.x, p.z); }

// For us: what a picture is made of. Start the game with RIGIT_COUNT=1 in the environment
struct DrawCount : public Ogre::RenderObjectListener
{
    std::map<std::string, std::pair<int, size_t>> seen; std::map<Ogre::Renderable*, int> one; std::map<std::string, int> family; bool on = false;
    void notifyRenderSingleObject(Ogre::Renderable* r, const Ogre::Pass* pass, const Ogre::AutoParamDataSource*, const Ogre::LightList*, bool) override
    {
        if (!on) return;
        Ogre::RenderOperation op; r->getRenderOperation(op); const size_t n = op.useIndexes && op.indexData ? op.indexData->indexCount : op.vertexData ? op.vertexData->vertexCount : 0;
        auto& e = seen[(r->getMaterial() ? r->getMaterial()->getName() : std::string("?")) + " / " + (pass->getParent()->getParent()->getName() == (r->getMaterial() ? r->getMaterial()->getName() : std::string()) ? "" : "shadow") + fmt::format(" pass {}", pass->getIndex())]; e.first++; e.second += n / 3; one[r]++;
        // the same by family and distance, to see what a town costs
        Ogre::SubEntity* part = dynamic_cast<Ogre::SubEntity*>(r); const std::string m = r->getMaterial() ? r->getMaterial()->getName() : "?"; const bool shadow = pass->getParent()->getParent()->getName() != m;
        std::string f = m.compare(0, 8, "rigit_b_") == 0 ? "town" : m.find("rigit_paint_v") == 0 || m.find("[Instance") != std::string::npos || m.find("rigit_ck") == 0 ? "truck" : m.find("OgreTerrain") == 0 ? "land" : m.find("rigit_leaf") == 0 ? "trees" : m.find("rigit_grass") == 0 ? "grass" : m.find("road") == 0 ? "roads" : m.find("rigit_car") == 0 || m.find("rigit_paint_i") == 0 ? "cars and items" : m.find("rigit_ps") == 0 || m.find("Passer") == 0 ? "people" : "other " + m.substr(0, 9);
        if (part && !shadow) { const float d = part->getParent()->getWorldBoundingBox(false).distance(App::GetCameraManager()->GetCamera()->getDerivedPosition()); if (d > 2300.f && f.find("pl_") != std::string::npos) { static std::set<std::string> said; const std::string who = part->getParent()->getMesh()->getName() + fmt::format(" rd {:.0f}", part->getParent()->getRenderingDistance()); if (said.insert(who).second) LOG("[RigIt] drawn from afar: " + who); } f += d < 500.f ? " <500" : d < 1200.f ? " <1200" : d < 2300.f ? " <2300" : " far"; }
        family[(shadow ? "shadow " : "") + f]++;
    }
};

void BugReport::NotePace(float dt)
{
    static const bool counting = std::getenv("RIGIT_COUNT") != nullptr;
    if (counting)
    {
        static DrawCount* count = nullptr; static int wait = 0;
        if (!count) { count = new DrawCount; App::GetGfxScene()->GetSceneManager()->addRenderObjectListener(count); }
        if (count->on)
        {
            count->on = false; std::vector<std::pair<int, std::string>> top; for (auto& e : count->seen) top.push_back({ e.second.first, fmt::format("{} {:.0f}k {}", e.second.first, e.second.second / 1e3f, e.first) });
            std::sort(top.rbegin(), top.rend()); std::string o; for (size_t i = 0; i < top.size() && i < 22; i++) o += "\n      " + top[i].second; int most = 0; for (auto& e : count->one) most = std::max(most, e.second); LOG(fmt::format("[RigIt] drawn: {} things, one up to {} times", count->one.size(), most) + o); { std::vector<std::pair<int, std::string>> fam; for (auto& e : count->family) fam.push_back({ e.second, e.first }); std::sort(fam.rbegin(), fam.rend()); std::string l; for (auto& e : fam) l += fmt::format("{} {}, ", e.first, e.second); LOG("[RigIt] families: " + l); count->family.clear(); } count->seen.clear(); count->one.clear(); wait = 0;
        }
        else if (++wait > 100)
        {
            count->on = true; std::map<std::string, int> kinds; int all = 0;
            std::function<void(Ogre::SceneNode*)> walk = [&](Ogre::SceneNode* n) { all++; for (Ogre::MovableObject* m : n->getAttachedObjects()) { std::string k = m->getName(); k = k.substr(0, std::min(k.find_first_of("0123456789#@"), (size_t)26)); kinds[m->getMovableType() + " " + k + (m->isVisible() ? "" : " (hidden)")]++; } for (Ogre::Node* c : n->getChildren()) walk(static_cast<Ogre::SceneNode*>(c)); };
            walk(App::GetGfxScene()->GetSceneManager()->getRootSceneNode());
            // which nodes are placed anew every frame, and under what
            struct Moves : public Ogre::Node::Listener { std::map<std::string, int> n; void nodeUpdated(const Ogre::Node* q) override { std::string k; for (const Ogre::Node* x = q; x; x = x->getParent()) { std::string m = x->getName(); k = m.substr(0, std::min(m.find_first_of("0123456789#@"), (size_t)22)) + "/" + k; } if (auto* sn = static_cast<const Ogre::SceneNode*>(q)) if (sn->numAttachedObjects() > 0) k += sn->getAttachedObjects()[0]->getMovableType() + " " + sn->getAttachedObjects()[0]->getName().substr(0, 14); n[k]++; } };
            static Moves* moves = nullptr; if (moves) { std::vector<std::pair<int, std::string>> m; for (auto& e : moves->n) m.push_back({ e.second, e.first }); std::sort(m.rbegin(), m.rend()); std::string o; for (size_t i = 0; i < m.size() && i < 30; i++) o += fmt::format("\n      {:.1f} {}", m[i].first / 100.f, m[i].second); LOG("[RigIt] placed anew, each frame:" + o); moves->n.clear(); }
            else { moves = new Moves; std::function<void(Ogre::Node*)> all_ = [&](Ogre::Node* n) { n->setListener(moves); for (Ogre::Node* c : n->getChildren()) all_(c); }; all_(App::GetGfxScene()->GetSceneManager()->getRootSceneNode()); }
            std::vector<std::pair<int, std::string>> top; for (auto& k : kinds) top.push_back({ k.second, k.first }); std::sort(top.rbegin(), top.rend()); std::string o; for (size_t i = 0; i < top.size() && i < 25; i++) o += fmt::format("\n      {} {}", top[i].first, top[i].second); LOG(fmt::format("[RigIt] scene: {} nodes", all) + o);
        }
    }
    {
        static float t = 0.f, worst = 0.f; static int n = 0; t += dt; n++; worst = std::max(worst, dt);
        if (t >= 1.f)
        {
            const Ogre::RenderTarget::FrameStats& now = App::GetAppContext()->GetRenderWindow()->getStatistics();
            s_live_text = fmt::format("{:.0f} fps|slowest picture {:.0f} ms|{} batches|{:.2f} M triangles", n / t, worst * 1000.f, now.batchCount, now.triangleCount / 1e6f);
            for (int i = 0; i < PARTS; i++) { s_live_text += fmt::format("|{:.1f} ms  {}", s_live[i].load() * 1000.f / n, PART_NAME[i]); s_live[i] = 0.f; }
            t = worst = 0.f; n = 0;
        }
    }
    static float time = 0.f, slowest = 0.f; static int frames = 0, skip = 0;
    if (App::app_state->getEnum<AppState>() != AppState::SIMULATION || App::sim_state->getEnum<SimState>() != SimState::RUNNING) { time = slowest = 0.f; frames = 0; skip = 60; for (auto& s : s_spent) s = 0.f; return; }
    if (skip > 0) { skip--; for (auto& s : s_spent) s = 0.f; return; } // the first pictures after loading say nothing
    time += dt; frames++; slowest = std::max(slowest, dt);
    if (time < 20.f) return;
    ActorPtr t = App::GetGameContext()->GetPlayerActor(); Character* c = App::GetGameContext()->GetPlayerCharacter(); const Ogre::Vector3 at = t ? t->getPosition() : c ? c->getPosition() : Ogre::Vector3::ZERO;
    const Ogre::RenderTarget::FrameStats& now = App::GetAppContext()->GetRenderWindow()->getStatistics();
    Pace p = { frames / time, slowest * 1000.f, (size_t)now.batchCount, (size_t)now.triangleCount, at.x, at.z, {} };
    for (int i = 0; i < PARTS; i++) { p.ms[i] = s_spent[i].load() * 1000.f / frames; s_spent[i] = 0.f; }
    s_pace.push_back(p); if (s_pace.size() > 15) s_pace.pop_front(); if (p.fps < s_pace_low.fps) s_pace_low = p;
    LOG("[RigIt] pace: " + PaceText(p) + "; " + PartsText(p)); time = slowest = 0.f; frames = 0;
}

std::string BugReport::Details(bool all) const
{
    std::stringstream o; o << std::fixed << std::setprecision(1);
    o << "- Version " << GAME_VERSION;
    if (App::app_state->getEnum<AppState>() == AppState::SIMULATION)
    {
        ActorPtr t = App::GetGameContext()->GetPlayerActor(); Character* c = App::GetGameContext()->GetPlayerCharacter(); const Ogre::Vector3 p = t ? t->getPosition() : c ? c->getPosition() : Ogre::Vector3::ZERO;
        o << "\n- " << App::sim_terrain_name->getStr() << " at " << p.x << ", " << p.y << ", " << p.z << (App::rigit_story->getBool() ? "" : ", no story");
        if (!t) o << ", on foot";
        else { o << "\n- In " << t->getTruckName() << ", " << t->getSpeed() * 2.23694f << " mph"; if (t->ar_engine) o << ", gear " << t->ar_engine->getGear() << ", " << t->ar_engine->getRPM() << " rpm" << (t->ar_engine->isRunning() ? "" : ", engine off"); }
        if (!t && c) { float best = 15.f; for (ActorPtr& a : App::GetGameContext()->GetActorManager()->GetActors()) if (a->getPosition().distance(p) < best && a->ar_filename.find("pickup") != std::string::npos) { best = a->getPosition().distance(p); t = a; } }
        if (t) { std::string parts = t->getSectionConfig(); if (!all && parts.size() > 260) parts = parts.substr(0, 260) + "..."; o << "\n- Parts: " << parts; }
    }
    else o << "\n- In the menu";
    Ogre::RenderSystem* rs = App::GetAppContext()->GetOgreRoot()->getRenderSystem(); Ogre::RenderWindow* win = App::GetAppContext()->GetRenderWindow();
    if (rs && rs->getCapabilities()) o << "\n- " << rs->getCapabilities()->getDeviceName() << ", " << rs->getName();
    o << "\n- " << win->getWidth() << " x " << win->getHeight() << ", " << win->getStatistics().avgFPS << " fps";
    if (!s_pace.empty()) o << "\n- Slowest stretch: " << PaceText(s_pace_low) << "\n- There, " << PartsText(s_pace_low);
    if (all) for (Pace const& p : s_pace) o << "\n    " << PaceText(p) << "; " << PartsText(p);
    return o.str();
}

void BugReport::Save()
{
    if (!m_folder.empty()) return;
    const std::time_t time = std::time(nullptr); std::stringstream stamp; stamp << std::put_time(std::localtime(&time), "%Y-%m-%d_%H-%M-%S");
    const std::string all = PathCombine(App::sys_user_dir->getStr(), "reports"); CreateFolder(all); m_folder = PathCombine(all, stamp.str()); CreateFolder(m_folder);
    try { if (!m_pixels.empty()) { Ogre::Image im; im.loadDynamicImage(m_pixels.data(), m_width, m_height, 1, Ogre::PF_B8G8R8); im.save(PathCombine(m_folder, "picture.png")); } }
    catch (std::exception& e) { LOG(std::string("[RigIt|BugReport] picture not saved: ") + e.what()); }
    std::ofstream f(PathCombine(m_folder, "report.txt")); f << m_text << "\n\n" << this->Details(true) << "\n\nEnd of the log:\n";
    std::ifstream log(PathCombine(App::sys_logs_dir->getStr(), "RoR.log")); std::vector<std::string> lines; std::string l; while (std::getline(log, l)) if (l.find("Freetype") == std::string::npos && l.find("ScriptCompiler") == std::string::npos && l.find("Parsing script") == std::string::npos && l.find("Texture '") == std::string::npos && l.find("resource location") == std::string::npos) lines.push_back(l);
    for (size_t i = lines.size() > 150 ? lines.size() - 150 : 0; i < lines.size(); i++) f << lines[i] << "\n";
}

void BugReport::Draw()
{
    const ImVec2 screen = ImGui::GetIO().DisplaySize; const float line = ImGui::GetTextLineHeight(), wide = std::min(screen.x * 0.94f, line * 44.f);
    ImGui::SetNextWindowPos(screen * 0.5f, ImGuiCond_Always, ImVec2(0.5f, 0.5f)); ImGui::SetNextWindowSize(ImVec2(wide, 0.f));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.082f, 0.098f, 0.106f, 0.98f)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(line, line)); ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding, 8.f);
    ImGui::Begin("Bug report##rigit", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize);
    App::GetGuiManager()->RequestGuiCaptureKeyboard(true);
    ImGui::TextColored(ImVec4(0.94f, 0.73f, 0.24f, 1.f), "REPORT A PROBLEM"); ImGui::Spacing();
    const float pic = line * 17.f;
    if (m_texture) { ImGui::Image(reinterpret_cast<ImTextureID>(m_texture->getHandle()), ImVec2(pic, pic * m_height / std::max(1, m_width))); ImGui::SameLine(); }
    ImGui::BeginGroup();
    if (!m_done)
    {
        ImGui::TextUnformatted("What is wrong? A sentence or two is plenty.");
        if (m_focus) { ImGui::SetKeyboardFocusHere(); m_focus = false; }
        ImGui::InputTextMultiline("##what", m_text, sizeof(m_text), ImVec2(-1.f, line * 7.5f));
    }
    else
    {
        ImGui::PushTextWrapPos(0.f);
        ImGui::TextUnformatted("Your browser now shows the report, filled in. Click in its text box and press Ctrl+V: the picture is on your clipboard. Then press the green button.");
        ImGui::Spacing(); ImGui::TextDisabled("Kept here too: %s", m_folder.c_str());
        ImGui::PopTextWrapPos();
    }
    ImGui::EndGroup(); ImGui::Spacing(); ImGui::Separator(); ImGui::Spacing();
    if (!m_done)
    {
        const bool ready = std::strlen(m_text) > 3; if (!ready) ImGui::PushStyleVar(ImGuiStyleVar_Alpha, 0.4f);
        if (ImGui::Button("Open on GitHub", ImVec2(line * 11.f, 0.f)) && ready)
        {
            this->Save(); if (!m_pixels.empty()) ToClipboard(m_pixels, m_width, m_height);
            std::string title(m_text); title = title.substr(0, title.find('\n')); if (title.size() > 70) title = title.substr(0, 67) + "...";
            std::string url = std::string(WHERE) + "?title=" + Escape(title) + "&body=" + Escape(std::string(m_text) + "\n\n(paste the picture here: Ctrl+V)\n\n" + m_where); if (url.size() > 2000) { url = url.substr(0, 2000); const size_t cut = url.rfind('%'); if (cut > url.size() - 3) url = url.substr(0, cut); } // Windows cuts long ones off
            OpenUrlInDefaultBrowser(url); m_done = true;
        }
        ImGui::SameLine(); if (ImGui::Button("Only save it", ImVec2(line * 9.f, 0.f)) && ready) { this->Save(); App::GetConsole()->putMessage(Console::CONSOLE_MSGTYPE_INFO, Console::CONSOLE_SYSTEM_NOTICE, "Report saved in " + m_folder); this->Close(); }
        if (!ready) ImGui::PopStyleVar();
        ImGui::SameLine(); if (ImGui::Button("Cancel", ImVec2(line * 7.f, 0.f))) this->Close();
        ImGui::SameLine(); ImGui::TextDisabled("GitHub needs an account");
    }
    else if (ImGui::Button("Back to the game", ImVec2(line * 11.f, 0.f))) this->Close();
    ImGui::End(); ImGui::PopStyleVar(2); ImGui::PopStyleColor();
}
