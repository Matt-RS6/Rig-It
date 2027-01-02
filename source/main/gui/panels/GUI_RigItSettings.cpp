/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "GUI_RigItSettings.h"

#include "AppContext.h"
#include "CameraManager.h"
#include "GameContext.h"
#include "GfxScene.h"
#include "GUIManager.h"
#include "InputEngine.h"
#include "GUIUtils.h"
#include "Radio.h"
#include "Terrain.h"

#include <OgreRoot.h>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>

using namespace RoR;
using namespace GUI;

static const ImVec4 GOLD(0.94f, 0.73f, 0.24f, 1.f), DIM(0.62f, 0.66f, 0.65f, 1.f);

void RigItSettings::Close()
{
    m_is_visible = false;
    App::GetGuiManager()->GameMainMenu.SetVisible(true);
}

void RigItSettings::Row(const char* name, const char* note)
{
    ImGui::Spacing(); ImGui::AlignTextToFramePadding(); ImGui::TextUnformatted(name);
    if (note && ImGui::IsItemHovered()) ImGui::SetTooltip("%s", note);
    ImGui::SameLine(ImGui::GetTextLineHeight() * 13.f); ImGui::PushItemWidth(ImGui::GetTextLineHeight() * 17.f);
}

void RigItSettings::Choice(const char* id, CVar* var, std::vector<std::pair<int, const char*>> const& options, bool restart, bool new_map)
{
    const char* now = "Custom"; for (auto const& o : options) if (o.first == var->getInt()) now = o.second;
    if (ImGui::BeginCombo(id, now))
    {
        for (auto const& o : options)
            if (ImGui::Selectable(o.second, o.first == var->getInt()) && o.first != var->getInt()) { var->setVal(o.first); m_restart |= restart; m_new_map |= new_map; }
        ImGui::EndCombo();
    }
    ImGui::PopItemWidth();
}

void RigItSettings::Slider(const char* id, CVar* var, float lo, float hi, float unit, const char* format)
{
    float v = (var->hasFlag(CVAR_TYPE_INT) ? (float)var->getInt() : var->getFloat()) * unit;
    if (ImGui::SliderFloat(id, &v, lo * unit, hi * unit, format)) { if (var->hasFlag(CVAR_TYPE_INT)) var->setVal((int)(v / unit + 0.5f)); else var->setVal(v / unit); }
    ImGui::PopItemWidth();
}

void RigItSettings::Toggle(const char* id, CVar* var, bool restart)
{
    bool v = var->getBool(); if (ImGui::Checkbox(id, &v)) { var->setVal(v); m_restart |= restart; }
    ImGui::PopItemWidth();
}

void RigItSettings::ReadScreen()
{
    m_screen.clear(); m_known = true;
    Ogre::RenderSystem* rs = App::GetAppContext()->GetOgreRoot()->getRenderSystem(); if (!rs) return;
    for (auto const& o : rs->getConfigOptions())
    {
        std::vector<std::string> choices(o.second.possibleValues.begin(), o.second.possibleValues.end());
        if (o.first == "Video Mode") // largest first, each size once
        {
            auto size = [](std::string const& s) { int w = 0, h = 0; std::sscanf(s.c_str(), "%d x %d", &w, &h); return std::make_pair(w, h); };
            std::sort(choices.begin(), choices.end(), [&](std::string const& a, std::string const& b) { return size(a) != size(b) ? size(a) > size(b) : a > b; });
            choices.erase(std::unique(choices.begin(), choices.end(), [&](std::string const& a, std::string const& b) { return size(a) == size(b) && size(a).first > 0; }), choices.end());
        }
        m_screen[o.first] = {o.second.currentValue, choices};
    }
}

void RigItSettings::ScreenOption(const char* id, std::string const& option)
{
    auto it = m_screen.find(option); if (it == m_screen.end()) { ImGui::TextDisabled("Not available"); ImGui::PopItemWidth(); return; }
    std::string& now = it->second.first;
    if (ImGui::BeginCombo(id, now.c_str()))
    {
        for (std::string const& v : it->second.second)
            if (ImGui::Selectable(v.c_str(), v == now) && v != now)
            {
                Ogre::RenderSystem* rs = App::GetAppContext()->GetOgreRoot()->getRenderSystem(); const std::string was = now;
                rs->setConfigOption(option, v);
                if (rs->validateConfigOptions().empty()) { now = v; App::GetAppContext()->GetOgreRoot()->saveConfig(); m_restart = true; }
                else rs->setConfigOption(option, was);
            }
        ImGui::EndCombo();
    }
    ImGui::PopItemWidth();
}

/// 0 low, 1 medium, 2 high
void RigItSettings::Preset(int level)
{
    const int sight[] = {1200, 2500, 5000}, shadow[] = {0, 1, 2}, aniso[] = {1, 4, 8};
    App::gfx_sight_range->setVal(sight[level]);
    App::gfx_vegetation_mode->setVal((int)(level == 0 ? GfxVegetation::x20PERC : level == 1 ? GfxVegetation::x50PERC : GfxVegetation::FULL));
    App::gfx_shadow_type->setVal((int)(level == 0 ? GfxShadowType::NONE : GfxShadowType::PSSM)); App::gfx_shadow_quality->setVal(shadow[level]);
    App::gfx_texture_filter->setVal((int)(level == 0 ? GfxTexFilter::TRILINEAR : GfxTexFilter::ANISOTROPIC)); App::gfx_anisotropy->setVal(aniso[level]);
    App::gfx_envmap_enabled->setVal(level > 0); App::gfx_envmap_rate->setVal(level);
    App::gfx_water_mode->setVal((int)GfxWaterMode::BASIC);
    m_restart = true; m_new_map = true;
}

void RigItSettings::DrawDisplay()
{
    if (!m_known) this->ReadScreen();
    this->Row("Quality"); ImGui::PopItemWidth();
    const char* names[] = {"Low", "Medium", "High"}; for (int i = 0; i < 3; i++) { if (i) ImGui::SameLine(); if (ImGui::Button(names[i], ImVec2(ImGui::GetTextLineHeight() * 5.5f, 0.f))) this->Preset(i); }
    ImGui::Separator();
    this->Row("Resolution");                                                 this->ScreenOption("##mode", "Video Mode");
    this->Row("Full screen");                                                this->ScreenOption("##full", "Full Screen");
    this->Row("Vertical sync", "Stops tearing. The picture waits for the screen"); this->ScreenOption("##vsync", "VSync");
    this->Row("Edge smoothing");                                             this->ScreenOption("##fsaa", "FSAA");
    this->Row("Frame rate limit");                                           this->Choice("##fps", App::gfx_fps_limit, {{0, "None"}, {30, "30"}, {60, "60"}, {75, "75"}, {120, "120"}, {144, "144"}, {240, "240"}});
    ImGui::Separator();
    this->Row("Field of view, outside");                                     { const int was = App::gfx_fov_external_default->getInt(); this->Slider("##fovo", App::gfx_fov_external_default, 45, 100, 1.f, "%.0f"); if (was != App::gfx_fov_external_default->getInt()) App::gfx_fov_external->setVal(App::gfx_fov_external_default->getInt()); }
    this->Row("Field of view, in the seat");                                 { const int was = App::gfx_fov_internal_default->getInt(); this->Slider("##fovi", App::gfx_fov_internal_default, 45, 110, 1.f, "%.0f"); if (was != App::gfx_fov_internal_default->getInt()) App::gfx_fov_internal->setVal(App::gfx_fov_internal_default->getInt()); }
    this->Row("View distance");                                              { const int was = App::gfx_sight_range->getInt(); this->Slider("##sight", App::gfx_sight_range, 800, 5000, 0.000621371f, "%.1f miles"); m_new_map |= was != App::gfx_sight_range->getInt(); }
    this->Row("Shadows");                                                    this->Choice("##shadow", App::gfx_shadow_type, {{(int)GfxShadowType::NONE, "Off"}, {(int)GfxShadowType::PSSM, "On"}}, true);
    this->Row("Shadow quality");                                             this->Choice("##shq", App::gfx_shadow_quality, {{0, "Low"}, {1, "Medium"}, {2, "High"}, {3, "Very high"}}, true);
    this->Row("Trees and bushes");                                           this->Choice("##veg", App::gfx_vegetation_mode, {{(int)GfxVegetation::NONE, "None"}, {(int)GfxVegetation::x20PERC, "Few"}, {(int)GfxVegetation::x50PERC, "Half"}, {(int)GfxVegetation::FULL, "All"}}, false, true);
    this->Row("Water");                                                      this->Choice("##water", App::gfx_water_mode, {{(int)GfxWaterMode::BASIC, "Simple"}, {(int)GfxWaterMode::REFLECT, "Mirrors the shore"}}, false, true);
    this->Row("Traffic");                                                    this->Slider("##traffic", App::rigit_traffic, 0, 1.5f, 100.f, "%.0f %%");
    this->Row("People");                                                     this->Slider("##people", App::rigit_people, 0, 1.5f, 100.f, "%.0f %%");
    this->Row("Texture sharpness");                                          this->Choice("##aniso", App::gfx_anisotropy, {{1, "Low"}, {4, "Medium"}, {8, "High"}, {16, "Best"}}, true);
    this->Row("Reflections on paint");                                       this->Toggle("##env", App::gfx_envmap_enabled, true);
    this->Row("Smoke, dust and steam");                                      { bool on = App::gfx_particles_mode->getInt() != 0; if (ImGui::Checkbox("##part", &on)) App::gfx_particles_mode->setVal(on ? 1 : 0); ImGui::PopItemWidth(); }
    this->Row("Tire marks");                                                 { bool on = App::gfx_skidmarks_mode->getInt() != 0; if (ImGui::Checkbox("##skid", &on)) App::gfx_skidmarks_mode->setVal(on ? 1 : 0); ImGui::PopItemWidth(); }
}

void RigItSettings::DrawSound()
{
    this->Row("Everything");              this->Slider("##vm", App::audio_master_volume, 0.f, 1.f, 100.f, "%.0f %%");
    ImGui::Separator();
    this->Row("Engine and starter");      this->Slider("##ve", App::audio_volume_engine, 0.f, 1.5f, 100.f, "%.0f %%");
    this->Row("Wind");                    this->Slider("##vw", App::audio_volume_wind, 0.f, 1.5f, 100.f, "%.0f %%");
    this->Row("Tires");                   this->Slider("##vt", App::audio_volume_tires, 0.f, 1.5f, 100.f, "%.0f %%");
    this->Row("Birds and nature");        this->Slider("##vn", App::audio_volume_nature, 0.f, 1.5f, 100.f, "%.0f %%");
    this->Row("Steps, tools, doors");     this->Slider("##vo", App::audio_volume_other, 0.f, 1.5f, 100.f, "%.0f %%");
    this->Row("Radio");                   this->Slider("##vr", App::audio_volume_radio, 0.f, 1.f, 100.f, "%.0f %%");
    ImGui::Separator();
    this->Row("Voice chat", "In co-op. Uses the default microphone of your PC"); this->Choice("##vc", App::rigit_voice, {{0, "Off"}, {1, "Hold Caps Lock to talk"}, {2, "Open microphone"}});
    this->Row("Your friends' voices");    this->Slider("##vv", App::rigit_voice_volume, 0.f, 2.f, 100.f, "%.0f %%");
}

void RigItSettings::DrawControls()
{
    this->Row("Mouse speed");                                                this->Slider("##ms", App::io_look_speed, 0.2f, 3.f, 100.f, "%.0f %%");
    this->Row("Camera smoothing", "100 % is a hair of it. 0 is raw");        this->Slider("##sm", App::io_look_smooth, 0.f, 4.f, 100.f, "%.0f %%");
    this->Row("Head movement", "In the driver's seat. 0 is none");           this->Slider("##hs", App::io_head_sway, 0.f, 2.f, 100.f, "%.0f %%");
    this->Row("Calmer steering at speed", "With the keyboard, from 25 mph on. 0: the wheel goes over at once and as far as the tires hold. 100: it goes over slowly and turns less"); this->Slider("##se", App::rigit_steer_ease, 0.f, 1.f, 100.f, "%.0f %%");
    this->Row("Up is down");                                                 this->Toggle("##inv", App::io_look_invert);
    ImGui::Spacing(); ImGui::Spacing();
    this->Row("Keys"); ImGui::PopItemWidth();
    if (ImGui::Button("Change keys...", ImVec2(ImGui::GetTextLineHeight() * 9.f, 0.f))) { m_is_visible = false; App::GetGuiManager()->GameControls.SetVisible(true); }
}

void RigItSettings::DrawController()
{
    Gamepad& pad = App::GetInputEngine()->GetGamepad(); const float line = ImGui::GetTextLineHeight(), all = ImGui::GetContentRegionAvail().x;
    this->Row("Use a controller");                                           this->Toggle("##pad", App::io_gamepad);
    ImGui::Spacing(); ImGui::PushTextWrapPos(all);
    if (pad.IsConnected()) ImGui::TextColored(ImVec4(0.45f, 0.85f, 0.45f, 1.f), "Connected. Take it in hand and the hints name its buttons.");
    else ImGui::TextColored(DIM, "None found. Xbox controllers work right away. For a Steam or PlayStation controller, add the game to Steam and start it from there.");
    ImGui::TextColored(DIM, "How fast the right stick looks around, and which way is up: under Mouse and keys."); ImGui::PopTextWrapPos(); ImGui::Spacing();
    static const char* const L[][3] = { {"Left stick", "Walk, click to run", "Steer, hold for the clutch"}, {"Right stick", "Look, click to jump", "Look, click for the next view, hold for the phone"}, {"RT / LT", "Use / aim", "Gas / brake"}, {"A", "Do what the hint says", "Do what the hint says"}, {"B", "Put down, lower, go back", "Parking brake, hold to keep the speed"},
        {"X", "Wrench, reload, put away", "Horn"}, {"Y", "Get in", "Get out"}, {"RB", "Use the pocket, hold for the phone", "Next gear"}, {"LB", "Push, hook up", "Gear before"}, {"D-pad left, right", "Choose a pocket, turn what you hold", "Turn signals, hold left for the wipers"}, {"D-pad up", "Flashlight, farther away", "Headlights, hold for roof lights"}, {"D-pad down", "Backpack, closer", "Key, then hold to start"}, {"View", "Map, hold to talk", "Map, hold to talk"}, {"Menu", "Pause", "Pause"} };
    ImGui::Columns(3, "##padkeys", false); ImGui::SetColumnWidth(0, line * 8.f); ImGui::SetColumnWidth(1, line * 15.f); ImGui::TextColored(GOLD, "Button"); ImGui::NextColumn(); ImGui::TextColored(GOLD, "On foot"); ImGui::NextColumn(); ImGui::TextColored(GOLD, "Driving"); ImGui::NextColumn();
    for (auto const& r : L) for (int i = 0; i < 3; i++) { ImGui::TextWrapped("%s", r[i]); ImGui::NextColumn(); }
    ImGui::Columns(1); ImGui::Spacing(); ImGui::PushTextWrapPos(all); ImGui::TextColored(DIM, "On screens with a pointer the left stick moves it, A clicks, B goes back and the right stick scrolls."); ImGui::PopTextWrapPos();
}

/// The stations of the radio in the truck. A link stays only if music comes out of it
void RigItSettings::DrawRadio()
{
    const float line = ImGui::GetTextLineHeight(), all = ImGui::GetContentRegionAvail().x, wn = line * 9.f, wb = line * 2.2f, wt = line * 11.f, wl = std::max(line * 8.f, all - wn - wt - 2.f * wb - line * 2.6f);
    ImGui::PushTextWrapPos(all); ImGui::TextColored(DIM, "Internet stations for the radio in the truck. Paste the link of a station's MP3 stream, or of its .m3u or .pls file. Every link is tried when you add it."); ImGui::PopTextWrapPos(); ImGui::Spacing();
    std::vector<Radio::Station>& list = Radio::Get().GetStations(); int gone = -1;
    for (int i = 0; i < (int)list.size(); i++)
    {
        Radio::Station& s = list[i]; ImGui::PushID(i); char name[64], link[400]; std::snprintf(name, sizeof(name), "%s", s.name.c_str()); std::snprintf(link, sizeof(link), "%s", s.url.c_str());
        ImGui::PushItemWidth(wn); if (ImGui::InputText("##name", name, sizeof(name))) s.name = name; if (ImGui::IsItemDeactivatedAfterEdit()) Radio::Get().Save(); ImGui::PopItemWidth(); ImGui::SameLine();
        ImGui::PushItemWidth(wl); if (ImGui::InputText("##link", link, sizeof(link))) { s.url = link; s.state = Radio::UNKNOWN; s.note = "Changed"; } if (ImGui::IsItemDeactivatedAfterEdit()) Radio::Get().Check(i); ImGui::PopItemWidth(); ImGui::SameLine();
        if (ImGui::Button("Try", ImVec2(wb, 0.f))) Radio::Get().Check(i); ImGui::SameLine(); if (ImGui::Button("X", ImVec2(wb, 0.f))) gone = i; if (ImGui::IsItemHovered()) ImGui::SetTooltip("Take it off the list"); ImGui::SameLine();
        ImGui::TextColored(s.state == Radio::WORKS ? ImVec4(0.45f, 0.85f, 0.45f, 1.f) : s.state == Radio::BROKEN ? ImVec4(0.95f, 0.45f, 0.35f, 1.f) : DIM, "%s", s.note.empty() ? (s.state == Radio::WORKS ? "Works" : "") : s.note.c_str()); if (ImGui::IsItemHovered() && !s.note.empty()) ImGui::SetTooltip("%s", s.note.c_str());
        ImGui::PopID();
    }
    if (gone >= 0) { list.erase(list.begin() + gone); Radio::Get().Save(); }
    if (list.empty()) ImGui::TextColored(DIM, "No stations yet.");
    ImGui::Spacing(); ImGui::Separator(); ImGui::Spacing(); if (list.size() >= 40) { ImGui::TextColored(DIM, "The dial is full."); return; }
    ImGui::TextUnformatted("Add a station"); ImGui::PushItemWidth(wn); ImGui::InputTextWithHint("##nn", "Name (or leave empty)", m_new_name, sizeof(m_new_name)); ImGui::PopItemWidth(); ImGui::SameLine();
    ImGui::PushItemWidth(wl); const bool enter = ImGui::InputTextWithHint("##nl", "http://...", m_new_link, sizeof(m_new_link), ImGuiInputTextFlags_EnterReturnsTrue); ImGui::PopItemWidth(); ImGui::SameLine();
    if (ImGui::Button("Paste")) { const char* c = ImGui::GetClipboardText(); if (c) { std::snprintf(m_new_link, sizeof(m_new_link), "%s", c); for (char* p = m_new_link; *p; p++) if ((unsigned char)*p < ' ') { *p = 0; break; } } } ImGui::SameLine();
    if ((ImGui::Button("Add") || enter) && std::strstr(m_new_link, "://")) { Radio::Station s; s.name = m_new_name; s.url = m_new_link; list.push_back(s); Radio::Get().Check(list.size() - 1); m_new_name[0] = m_new_link[0] = 0; }
}

void RigItSettings::Draw()
{
    const ImVec2 screen = ImGui::GetIO().DisplaySize; const float line = ImGui::GetTextLineHeight();
    ImGui::SetNextWindowPos(screen * 0.5f, ImGuiCond_Always, ImVec2(0.5f, 0.5f)); ImGui::SetNextWindowSize(ImVec2(std::min(screen.x * 0.94f, line * 43.f), std::min(screen.y * 0.92f, line * 42.f)));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.082f, 0.098f, 0.106f, 0.97f)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(line, line)); ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding, 8.f);
    ImGui::Begin("Settings##rigit", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse);
    ImGui::TextColored(GOLD, "SETTINGS"); ImGui::SameLine(line * 6.f);
    const char* tabs[] = {"Display", "Sound", "Mouse and keys", "Controller", "Radio"};
    for (int i = 0; i < 5; i++)
    {
        ImGui::SameLine(); ImGui::PushStyleColor(ImGuiCol_Button, i == m_tab ? ImVec4(0.94f, 0.73f, 0.24f, 0.9f) : ImVec4(0.17f, 0.20f, 0.22f, 1.f)); ImGui::PushStyleColor(ImGuiCol_Text, i == m_tab ? ImVec4(0.1f, 0.08f, 0.02f, 1.f) : ImVec4(0.9f, 0.9f, 0.88f, 1.f));
        if (ImGui::Button(tabs[i], ImVec2(line * 6.6f, 0.f))) m_tab = i;
        ImGui::PopStyleColor(2);
    }
    ImGui::Separator();
    ImGui::BeginChild("rows", ImVec2(0.f, -line * 4.6f)); if (m_tab == 0) this->DrawDisplay(); else if (m_tab == 1) this->DrawSound(); else if (m_tab == 2) this->DrawControls(); else if (m_tab == 3) this->DrawController(); else this->DrawRadio(); ImGui::EndChild();
    ImGui::Separator();
    if (m_restart) ImGui::TextColored(GOLD, "Some of this takes effect after you restart the game."); else if (m_new_map) ImGui::TextColored(GOLD, "Some of this takes effect the next time a game is loaded."); else ImGui::TextColored(DIM, "Changes are saved by themselves.");
    if (ImGui::Button("Back", ImVec2(line * 8.f, 0.f))) this->Close();
    ImGui::SameLine(ImGui::GetWindowWidth() - line * 12.f); if (App::app_state->getEnum<AppState>() == AppState::MAIN_MENU && ImGui::Button("All settings...", ImVec2(line * 11.f, 0.f))) { m_is_visible = false; App::GetGuiManager()->GameSettings.SetVisible(true); }
    ImGui::End(); ImGui::PopStyleVar(2); ImGui::PopStyleColor();
}
