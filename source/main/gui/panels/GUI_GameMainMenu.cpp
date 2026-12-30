/*
    This source file is part of Rigs of Rods
    Copyright 2005-2012 Pierre-Michel Ricordel
    Copyright 2007-2012 Thomas Fischer
    Copyright 2013-2020 Petr Ohlidal

    For more information, see http://www.rigsofrods.org/

    Rigs of Rods is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.

    Rigs of Rods is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with Rigs of Rods. If not, see <http://www.gnu.org/licenses/>.
*/

/// @file
/// @author Petr Ohlidal
/// @date   06/2017

#include "GUI_GameMainMenu.h"
#include "GameBrand.h"
#include "GameUpdater.h"
#include <fmt/format.h>

#include "Application.h"
#include "Coop.h"
#include "GameContext.h"
#include "GUIManager.h"
#include "GUIUtils.h"
#include "GUI_MainSelector.h"
#include "Language.h"

#include "PlatformUtils.h"
#include "RoRVersion.h"
#include "RoRnet.h" // for version string

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>

using namespace RoR;
using namespace GUI;

// ---------------------------------------------------------------- Rig It: saved games

static std::string SavePath(std::string const& slot) { FinishWriting(); return PathCombine(App::sys_savegames_dir->getStr(), slot + ".asdata"); }
static const int MAX_SAVES = 24;
// Saves made by hand are copies ("rigit_kept_N", with a line saying which game they belong to). Playing one puts it back in the place of that game
static std::string KeptSlot(int i) { return fmt::format("rigit_kept_{}", i); }
static std::string CopySave(std::string const& from_slot, std::string const& to_slot, std::string const& origin)
{
    std::ifstream from(SavePath(from_slot), std::ios::binary); if (!from) return "";
    std::string line, was; std::vector<std::string> lines; while (std::getline(from, line)) { if (!line.empty() && line.back() == '\r') line.pop_back(); if (line.compare(0, 7, "origin=") == 0) was = line.substr(7); else lines.push_back(line); }
    from.close(); const std::string to_ = to_slot.empty() ? was : to_slot; if (to_.empty()) return "";
    std::ofstream to(SavePath(to_), std::ios::binary); for (std::string const& l : lines) to << l << "\n"; if (!origin.empty()) to << "origin=" << origin << "\n"; return to_;
}

bool GameMainMenu::KeepSave()
{
    int slot = 0; std::time_t oldest = 0; for (int i = 1; i <= MAX_SAVES && !slot; i++) if (!FileExists(SavePath(KeptSlot(i)))) slot = i;
    if (!slot) for (int i = 1; i <= MAX_SAVES; i++) { const std::time_t t = GetFileLastModifiedTime(SavePath(KeptSlot(i))); if (!slot || t < oldest) { slot = i; oldest = t; } } // all taken: the oldest makes room
    const bool ok = !CopySave(App::rigit_slot->getStr(), KeptSlot(slot), App::rigit_slot->getStr()).empty(); m_kept_at = ok ? ImGui::GetTime() : -100.0; m_saves_known = false; return ok;
}

void GameMainMenu::RefreshSaves()
{
    m_saves.clear();
    for (int k = 0; k < 2 * MAX_SAVES; k++)
    {
        const int i = k % MAX_SAVES + 1; SaveInfo info; info.number = i; info.kept = k >= MAX_SAVES; info.slot = info.kept ? KeptSlot(i) : (i == 1) ? "rigit_story" : fmt::format("rigit_story_{}", i);
        std::ifstream f(SavePath(info.slot));
        if (!f) continue;
        info.when = GetFileLastModifiedTime(SavePath(info.slot));
        std::string line, cab, bed; int frame = 1;
        while (std::getline(f, line))
        {
            const size_t e = line.find('='); if (e == std::string::npos) continue;
            const std::string k = line.substr(0, e); std::string v = line.substr(e + 1); while (!v.empty() && (v.back() == '\r' || v.back() == ' ')) v.pop_back();
            if (k == "money") info.money = (float)std::atof(v.c_str());
            else if (k == "odo") info.odo = (float)std::atof(v.c_str());
            else if (k == "hour") info.hour = (float)std::atof(v.c_str());
            else if (k == "step") info.step = std::atoi(v.c_str());
            else if (k == "about") info.about = v;
        }
        if (info.about.empty()) info.about = "Solide U1500";
        m_saves.push_back(info);
    }
    std::sort(m_saves.begin(), m_saves.end(), [](SaveInfo const& a, SaveInfo const& b) { return a.when > b.when; });
    m_saves_known = true;
}

std::string GameMainMenu::FreeSlot() const
{
    for (int i = 1; i <= MAX_SAVES; i++)
    {
        const std::string slot = (i == 1) ? "rigit_story" : fmt::format("rigit_story_{}", i);
        if (!FileExists(SavePath(slot))) return slot;
    }
    return "";
}

void GameMainMenu::PlaySave(std::string const& slot_, bool fresh)
{
    std::string slot = slot_;
    if (App::app_state->getEnum<AppState>() == AppState::SIMULATION) // close the running game first, then come back here
    {
        m_pending_slot = slot; m_pending_fresh = fresh; m_pending_frames = 0;
        App::GetGameContext()->PushMessage(Message(MSG_SIM_UNLOAD_TERRN_REQUESTED));
        App::GetGameContext()->PushMessage(Message(MSG_GUI_OPEN_MENU_REQUESTED));
        return;
    }
    if (slot.compare(0, 11, "rigit_kept_") == 0) { slot = CopySave(slot, "", ""); if (slot.empty()) { m_saves_known = false; return; } } // the old game is closed by now and won't write over it
    this->SetVisible(false);
    App::rigit_slot->setStr(slot);
    App::rigit_new_game->setVal(fresh);
    App::diag_preset_vehicle->setStr("");
    App::GetGameContext()->PushMessage(Message(MSG_SIM_LOAD_TERRN_REQUESTED, GAME_START_MAP));
}

void GameMainMenu::SwitchTest(float dt)
{
    static std::vector<std::string> todo; static float wait = 0.f, every = 0.f; static size_t at = 0; static bool known = false;
    if (!known) { known = true; const char* e = std::getenv("RIGIT_SWITCHTEST"); if (e) { std::stringstream s(e); s >> every; std::string w; while (s >> w) todo.push_back(w); wait = every; } }
    if (at >= todo.size()) return;
    const bool in_game = App::app_state->getEnum<AppState>() == AppState::SIMULATION, in_menu = App::app_state->getEnum<AppState>() == AppState::MAIN_MENU;
    if ((!in_game && !in_menu) || !m_pending_slot.empty()) return;
    const float before = wait; wait -= std::min(dt, 0.1f);
    if (in_game && before > 1.f && wait <= 1.f) { App::GetGameContext()->PushMessage(Message(MSG_SIM_PAUSE_REQUESTED)); App::GetGameContext()->PushMessage(Message(MSG_GUI_OPEN_MENU_REQUESTED)); }      // Escape
    if (wait > 0.f) return;
    const std::string what = todo[at++]; wait = (what == "menu") ? 2.f : every;
    LogFormat("[RigIt] switch test %d of %d: %s from %s", (int)at, (int)todo.size(), what.c_str(), in_game ? "the game" : "the menu");
    if (what == "end") App::GetGameContext()->PushMessage(Message(MSG_APP_SHUTDOWN_REQUESTED));
    else if (what != "menu") this->PlaySave(what, false);
    else if (in_game) { App::GetGameContext()->PushMessage(Message(MSG_SIM_UNLOAD_TERRN_REQUESTED)); App::GetGameContext()->PushMessage(Message(MSG_GUI_OPEN_MENU_REQUESTED)); }
}

void GameMainMenu::DrawSaves()
{
    if (!m_saves_known) this->RefreshSaves();
    const ImVec2 display = ImGui::GetIO().DisplaySize;
    const float line = ImGui::GetTextLineHeight();
    const ImVec2 size(std::min(display.x - 40.f, line * 46.f), std::min(display.y - 60.f, line * 34.f));
    ImGui::SetNextWindowPos(ImVec2((display.x - size.x) * 0.5f, (display.y - size.y) * 0.5f));
    ImGui::SetNextWindowSize(size);
    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(12.f, 7.f));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(18.f, 14.f));
    ImGui::PushStyleColor(ImGuiCol_TitleBg, ImGui::GetStyle().Colors[ImGuiCol_TitleBgActive]);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.07f, 0.08f, 0.09f, 0.94f));
    ImGui::PushStyleColor(ImGuiCol_Button, ImVec4(0.27f, 0.29f, 0.31f, 0.9f));
    const bool in_game = App::app_state->getEnum<AppState>() == AppState::SIMULATION;
    if (ImGui::Begin(_LC("MainMenu", "Saved games"), nullptr, ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove))
    {
        const std::string free_slot = this->FreeSlot();
        ImGui::BeginChild("saves", ImVec2(0.f, -(line + 34.f)), false);
        if (m_saves.empty()) ImGui::TextDisabled("%s", _LC("MainMenu", "Nothing saved yet."));
        int play = -1, copy = -1, erase = -1;
        for (int i = 0; i < (int)m_saves.size(); i++)
        {
            SaveInfo const& s = m_saves[i];
            const bool current = in_game && s.slot == App::rigit_slot->getStr();
            ImGui::PushID(i);
            ImGui::PushStyleColor(ImGuiCol_ChildBg, current ? ImVec4(0.16f, 0.22f, 0.20f, 1.f) : ImVec4(0.14f, 0.15f, 0.17f, 1.f));
            ImGui::BeginChild("card", ImVec2(0.f, line * 3.f + 30.f), true, ImGuiWindowFlags_NoScrollbar);
            char when[80] = ""; if (std::tm* t = std::localtime(&s.when)) std::strftime(when, sizeof(when), "%b %d, %Y  %I:%M %p", t);
            ImGui::TextColored(ImVec4(1.f, 0.82f, 0.32f, 1.f), "%s %d", s.kept ? _LC("MainMenu", "Saved by you") : _LC("MainMenu", "Game"), s.number);
            ImGui::SameLine(); ImGui::TextDisabled("%s%s", when, current ? _LC("MainMenu", "   playing now") : "");
            ImGui::Text("%s", s.about.c_str());
            const bool miles = App::gfx_speedo_imperial->getBool();
            const int h = (int)s.hour, m = (int)((s.hour - h) * 60.f);
            ImGui::TextDisabled("$%.0f    %.0f %s    %s%s", s.money, miles ? s.odo / 1.609344f : s.odo, miles ? "mi" : "km",
                s.step >= 0 ? fmt::format("{} {} / 16", _LC("MainMenu", "getting started"), s.step + 1).c_str() : _LC("MainMenu", "open for business"),
                s.hour > 0.f ? fmt::format("    {}:{:02d} {}", h % 12 == 0 ? 12 : h % 12, m, h < 12 ? "AM" : "PM").c_str() : "");
            const float bw = line * 5.2f, right = ImGui::GetWindowWidth() - 14.f, top = (ImGui::GetWindowHeight() - ImGui::GetFrameHeight()) * 0.5f;
            if (m_confirm_delete == i)
            {
                ImGui::SetCursorPos(ImVec2(right - bw * 3.6f, top + 6.f)); ImGui::TextColored(ImVec4(1.f, 0.5f, 0.4f, 1.f), "%s", _LC("MainMenu", "Delete for good?"));
                ImGui::SetCursorPos(ImVec2(right - bw * 2.f - 8.f, top)); if (ImGui::Button(_LC("MainMenu", "Delete"), ImVec2(bw, 0.f))) erase = i;
                ImGui::SetCursorPos(ImVec2(right - bw, top)); if (ImGui::Button(_LC("MainMenu", "Keep"), ImVec2(bw, 0.f))) m_confirm_delete = -1;
            }
            else
            {
                ImGui::SetCursorPos(ImVec2(right - bw * 3.f - 16.f, top)); if (!current && ImGui::Button(_LC("MainMenu", "Play"), ImVec2(bw, 0.f))) play = i;
                ImGui::SetCursorPos(ImVec2(right - bw * 2.f - 8.f, top)); if (!s.kept && !free_slot.empty() && ImGui::Button(_LC("MainMenu", "Copy"), ImVec2(bw, 0.f))) copy = i;
                ImGui::SetCursorPos(ImVec2(right - bw, top)); if (!current && ImGui::Button(_LC("MainMenu", "Delete"), ImVec2(bw, 0.f))) m_confirm_delete = i;
            }
            ImGui::EndChild();
            ImGui::PopStyleColor();
            ImGui::PopID();
            ImGui::Dummy(ImVec2(0.f, 2.f));
        }
        ImGui::EndChild();
        if (!free_slot.empty() && ImGui::Button(_LC("MainMenu", "New game"), ImVec2(line * 9.f, 0.f))) this->AskStart(free_slot);
        ImGui::SameLine();
        if (ImGui::Button(_LC("MainMenu", "Back"), ImVec2(line * 7.f, 0.f)) || ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_Escape))) { m_show_saves = false; m_confirm_delete = -1; }

        if (play >= 0) this->PlaySave(std::string(m_saves[play].slot), false);
        if (copy >= 0)
        {
            std::ifstream from(SavePath(m_saves[copy].slot), std::ios::binary); std::ofstream to(SavePath(free_slot), std::ios::binary); to << from.rdbuf(); to.close();
            m_saves_known = false;
        }
        if (erase >= 0) { std::remove(SavePath(m_saves[erase].slot).c_str()); m_confirm_delete = -1; m_saves_known = false; }
    }
    App::GetGuiManager()->RequestGuiCaptureKeyboard(true);
    ImGui::End();
    ImGui::PopStyleColor(3);
    ImGui::PopStyleVar(2);
}

/// Rig It: six towns, each with a small garage that is yours. The names are the ones rigit_start.as knows
void GameMainMenu::DrawStart()
{
    struct Place { const char *town, *kind, *text; };
    static const Place PLACES[] = {
        { "Redfield",  "Small town, open country", "Fields, gentle hills and quiet roads between the city and the coast. The easy one." },
        { "Ashburn",   "The big city",             "Skyscrapers, heavy traffic, most of the stores and most of the police." },
        { "Westfield", "The capital",              "Parks, the capitol and the interstate, with the sea not far away." },
        { "Millbrook", "The far north",            "A small town on the north shore, on the other side of the mountain." },
        { "Elk Ridge", "High in the mountains",    "Steep, narrow, winding roads. Good brakes are worth their money here." },
        { "Seabright", "The south coast",          "Beaches, fishing and one little town after the other along the water." } };
    const int COUNT = (int)(sizeof(PLACES) / sizeof(PLACES[0]));
    const ImVec2 display = ImGui::GetIO().DisplaySize; const float line = ImGui::GetTextLineHeight(), row = line * 2.f + 26.f; const ImVec2 size(std::min(display.x - 40.f, line * 44.f), std::min(display.y - 40.f, (row + 6.f) * COUNT + line * 5.f + 62.f));
    ImGui::SetNextWindowPos(ImVec2((display.x - size.x) * .5f, (display.y - size.y) * .5f)); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(12.f, 7.f)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(18.f, 14.f));
    ImGui::PushStyleColor(ImGuiCol_TitleBg, ImGui::GetStyle().Colors[ImGuiCol_TitleBgActive]); ImGui::PushStyleColor(ImGuiCol_WindowBg, ImVec4(0.07f, 0.08f, 0.09f, 0.94f)); bool go = false, back = false;
    if (ImGui::Begin(_LC("MainMenu", "Where do you want to start?"), nullptr, ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove))
    {
        ImGui::TextDisabled("%s", _LC("MainMenu", "You get a small garage of your own there. The whole island is open to you either way.")); ImGui::Spacing();
        ImGui::BeginChild("places", ImVec2(0.f, -(line + 30.f)), false);
        for (int i = 0; i < COUNT; i++)
        {
            ImGui::PushID(i); const ImVec2 at = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x; const bool on = m_start_at == i;
            if (ImGui::InvisibleButton("place", ImVec2(w, row))) { m_start_at = i; } const bool over = ImGui::IsItemHovered(); if (over && ImGui::IsMouseDoubleClicked(0)) go = true;
            ImDrawList* d = ImGui::GetWindowDrawList(); d->AddRectFilled(at, ImVec2(at.x + w, at.y + row), on ? IM_COL32(48, 66, 60, 255) : over ? IM_COL32(48, 52, 57, 255) : IM_COL32(36, 39, 43, 255), 6.f); if (on) d->AddRect(at, ImVec2(at.x + w, at.y + row), IM_COL32(240, 185, 60, 255), 6.f, ImDrawCornerFlags_All, 2.f);
            d->AddText(ImVec2(at.x + 14.f, at.y + 9.f), IM_COL32(255, 210, 82, 255), PLACES[i].town); d->AddText(ImVec2(at.x + 14.f + line * 8.f, at.y + 9.f), IM_COL32(255, 255, 255, 255), PLACES[i].kind); d->AddText(ImVec2(at.x + 14.f, at.y + 15.f + line), IM_COL32(170, 176, 182, 255), PLACES[i].text);
            ImGui::PopID();
        }
        ImGui::EndChild();
        go |= ImGui::Button(_LC("MainMenu", "Start here"), ImVec2(line * 9.f, 0.f)); ImGui::SameLine(); back = ImGui::Button(_LC("MainMenu", "Back"), ImVec2(line * 7.f, 0.f)) || ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_Escape));
    }
    App::GetGuiManager()->RequestGuiCaptureKeyboard(true); ImGui::End(); ImGui::PopStyleColor(2); ImGui::PopStyleVar(2);
    if (go) { m_show_start = false; App::rigit_start->setStr(PLACES[m_start_at].town); this->PlaySave(m_start_slot, true); } else if (back) m_show_start = false;
}

void GameMainMenu::PlayFriend() { const std::string slot = App::GetCoop()->TakeSave(); if (!slot.empty()) { m_show_friend = false; this->PlaySave(slot, false); } }

/// Rig It: co-op for two. The host plays his own game and hands out a code, the friend types it in
void GameMainMenu::DrawFriend()
{
    Coop& c = *App::GetCoop(); const bool in_game = App::app_state->getEnum<AppState>() == AppState::SIMULATION; const int state = c.GetState(); const ImVec2 display = ImGui::GetIO().DisplaySize; const float line = ImGui::GetTextLineHeight(); const ImVec2 size(std::min(display.x - 40.f, line * 36.f), 0.f);
    ImGui::SetNextWindowPos(ImVec2((display.x - size.x) * .5f, display.y * .28f)); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(12.f, 7.f)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(18.f, 14.f));
    ImGui::Begin(_LC("MainMenu", "Play with a friend (beta)"), nullptr, ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove); const ImVec2 wide(line * 14.f, 0.f); bool back = false;
    if (state == Coop::OFF)
    {
        ImGui::TextWrapped("%s", _LC("MainMenu", "Up to four people in one world. Everybody has money and vehicles of his own, homes and shops are for all of you. The game belongs to whoever hosts it, and the save stays with him.")); ImGui::Spacing();
        static char name[17] = {}; static bool got = false; if (!got) { got = true; std::snprintf(name, sizeof name, "%s", c.GetName().c_str()); } ImGui::TextUnformatted(_LC("MainMenu", "Your name")); ImGui::SameLine(); ImGui::PushItemWidth(line * 10.f); if (ImGui::InputText("##name", name, sizeof name)) c.SetName(name); ImGui::PopItemWidth(); ImGui::Spacing();
        if (in_game) { if (ImGui::Button(_LC("MainMenu", "Host this game"), wide)) c.StartHost(); }
        else
        {
            if (!m_saves_known) this->RefreshSaves(); int last = -1; for (int i = 0; i < (int)m_saves.size(); i++) if (!m_saves[i].kept && (last < 0 || m_saves[i].slot == App::rigit_slot->getStr())) last = i;
            if (last >= 0) { if (ImGui::Button(_LC("MainMenu", "Host my last game"), wide) && c.StartHost()) { this->PlaySave(std::string(m_saves[last].slot), false); m_show_friend = false; } ImGui::SameLine(); ImGui::TextDisabled("%s", _LC("MainMenu", "Another one? Load it, press Esc, then host")); } else ImGui::TextDisabled("%s", _LC("MainMenu", "To host, begin a game of your own first"));
            ImGui::Spacing(); ImGui::Separator(); ImGui::Spacing(); ImGui::TextUnformatted(_LC("MainMenu", "Your friend's code")); ImGui::PushItemWidth(line * 14.f); const bool enter = ImGui::InputText("##code", m_friend_code, sizeof m_friend_code, ImGuiInputTextFlags_CharsUppercase | ImGuiInputTextFlags_EnterReturnsTrue); ImGui::PopItemWidth(); ImGui::SameLine();
            if (ImGui::Button(_LC("MainMenu", "Paste"))) { const char* t = ImGui::GetClipboardText(); std::snprintf(m_friend_code, sizeof m_friend_code, "%s", t ? t : ""); } ImGui::SameLine(); if (ImGui::Button(_LC("MainMenu", "Join")) || enter) c.Join(m_friend_code);
        }
    }
    else if ((state == Coop::WAITING || state == Coop::HOST) && !c.IsFull())
    {
        const auto& codes = c.GetCodes(); const ImVec4 gold(1.f, .78f, .25f, 1.f); if (codes.size() < 2) { ImGui::TextUnformatted(_LC("MainMenu", "Your code")); ImGui::SameLine(); ImGui::TextColored(gold, "%s", c.GetCode().c_str()); ImGui::SameLine(); if (ImGui::Button(_LC("MainMenu", "Copy"))) ImGui::SetClipboardText(c.GetCode().c_str()); }
        else for (size_t i = 0; i < codes.size(); i++) { ImGui::PushID((int)i); if (ImGui::Button(_LC("MainMenu", "Copy"))) ImGui::SetClipboardText(codes[i].second.c_str()); ImGui::SameLine(); ImGui::TextColored(gold, "%s", codes[i].second.c_str()); ImGui::SameLine(); ImGui::TextUnformatted(codes[i].first.c_str()); ImGui::PopID(); }
    }
    if (!c.GetNote().empty()) { ImGui::Spacing(); ImGui::TextWrapped("%s", c.GetNote().c_str()); } ImGui::Spacing();
    if (state != Coop::OFF && ImGui::Button(state == Coop::JOINING ? _LC("MainMenu", "Cancel") : _LC("MainMenu", "Stop co-op"), wide)) c.Stop("Co-op ended", false);
    if (state != Coop::OFF && state != Coop::JOINING) ImGui::SameLine();
    if (state != Coop::JOINING && (ImGui::Button(_LC("MainMenu", "Back"), ImVec2(line * 7.f, 0.f)) || ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_Escape)))) back = true; if (back) m_show_friend = false;
    App::GetGuiManager()->RequestGuiCaptureKeyboard(true); ImGui::End(); ImGui::PopStyleVar(2);
}

void GameMainMenu::Draw()
{
    if (!m_pending_slot.empty() && App::app_state->getEnum<AppState>() == AppState::MAIN_MENU)
    {
        if (++m_pending_frames > 3) // the game script has seen the old map go
        {
            const std::string slot = m_pending_slot; m_pending_slot.clear();
            this->PlaySave(slot, m_pending_fresh);
        }
        return;
    }
    if (m_show_start) { this->DrawStart(); return; }
    if (m_show_friend) { this->DrawFriend(); return; }
    if (m_show_saves)
    {
        this->DrawSaves();
        return;
    }
    if (!m_saves_known) this->RefreshSaves();
    this->DrawMenuPanel();
    if (App::app_state->getEnum<AppState>() == AppState::MAIN_MENU)
    {
        this->DrawVersionBox();
        GameUpdater::StartCheck(); // Once; runs in the background
        this->DrawUpdateBox();
        if (cache_updated)
        {
            this->DrawNoticeBox();
        }
    }
}

void GameMainMenu::CacheUpdatedNotice()
{
  cache_updated = true;
}

void GameMainMenu::DrawMenuPanel()
{
    if (App::app_state->getEnum<AppState>() == AppState::MAIN_MENU)
    {
        title = GAME_NAME;
        m_num_buttons = 8; // incl. Rig It "Test level"
        if (!m_saves.empty()) m_num_buttons += 2; // continue, load
    }
    else
    {
        m_num_buttons = App::rigit_story->getBool() ? 7 : 5;
        if (App::mp_state->getEnum<MpState>() == MpState::CONNECTED)
        {
            title = "Menu";
        }
        else
        {
            title = "Pause";
        }
    }

    ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, BUTTON_PADDING);
    ImGui::PushStyleColor(ImGuiCol_TitleBg, ImGui::GetStyle().Colors[ImGuiCol_TitleBgActive]);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, WINDOW_BG_COLOR);
    ImGui::PushStyleColor(ImGuiCol_Button, BUTTON_BG_COLOR);

    // Display in bottom left corner for single-screen setups and centered for multi-screen (typically 3-screen) setups.
    ImVec2 display_size = ImGui::GetIO().DisplaySize;
    if ((display_size.x > 2200.f) && (display_size.y < 1100.f)) // Silly approximate values
    {
        ImGui::SetNextWindowPosCenter();
    }
    else
    {
        const float btn_height = ImGui::GetTextLineHeight() + (BUTTON_PADDING.y * 2);
        const float window_height = (m_num_buttons*btn_height) + (m_num_buttons*ImGui::GetStyle().ItemSpacing.y) + (2*ImGui::GetStyle().WindowPadding.y); // buttons + titlebar; 2x spacing around separator
        const float margin = display_size.y / 15.f;
        const float top = display_size.y - window_height - margin;
        ImGui::SetNextWindowPos(ImVec2(margin, top));
    }
    ImGui::SetNextWindowContentWidth(WINDOW_WIDTH);
    int flags = ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_AlwaysAutoResize;
    if (ImGui::Begin(_LC("MainMenu", title), nullptr, static_cast<ImGuiWindowFlags_>(flags)))
    {
        this->HandleInputEvents();

        int button_index = 0;
        ImVec2 btn_size(WINDOW_WIDTH, 0.f);

        if (App::app_state->getEnum<AppState>() == AppState::MAIN_MENU)
        {
            // Rig It: the single-player story. The game script restores or creates everything.
            if (!m_saves.empty() && HighlightButton(_LC("MainMenu", "Continue"), btn_size, button_index++))
            {
                std::string slot = m_saves[0].slot; for (SaveInfo const& q : m_saves) if (!q.kept) { slot = q.slot; break; } // the one played last, or the newest if that's gone
                for (SaveInfo const& q : m_saves) if (q.slot == App::rigit_slot->getStr()) slot = q.slot;
                this->PlaySave(slot, false);
            }
            if (HighlightButton(_LC("MainMenu", "New game"), btn_size, button_index++))
            {
                const std::string slot = this->FreeSlot();
                if (slot.empty()) m_show_saves = true; // full: something has to go first
                else this->AskStart(slot);
            }
            if (!m_saves.empty() && HighlightButton(_LC("MainMenu", "Load game"), btn_size, button_index++))
            {
                m_show_saves = true;
            }

            if (HighlightButton(_LC("MainMenu", "Play with a friend (beta)"), btn_size, button_index++)) m_show_friend = true;
            if (HighlightButton(_LC("MainMenu", "Test level"), btn_size, button_index++))
            {
                this->SetVisible(false);
                App::diag_preset_vehicle->setStr(""); // the level's script brings its own trucks
                App::diag_preset_veh_enter->setVal(false);
                App::GetGameContext()->PushMessage(Message(MSG_SIM_LOAD_TERRN_REQUESTED, GAME_TEST_MAP));
            }

            if (HighlightButton(_LC("MainMenu", "Choose map"), btn_size, button_index++))
            {
                this->SetVisible(false);
                App::diag_preset_vehicle->setStr("");
                RoR::Message m(MSG_GUI_OPEN_SELECTOR_REQUESTED);
                m.payload = reinterpret_cast<void*>(new LoaderType(LT_Terrain));
                App::GetGameContext()->PushMessage(m);
            }
        }
        else if (App::app_state->getEnum<AppState>() == AppState::SIMULATION)
        {
            if (HighlightButton(_LC("MainMenu", "Resume game"), btn_size, button_index++))
            {
                App::GetGameContext()->PushMessage(Message(MSG_SIM_UNPAUSE_REQUESTED));
                this->SetVisible(false);
            }
            if (App::rigit_story->getBool() && HighlightButton(ImGui::GetTime() - m_kept_at < 2.5 ? _LC("MainMenu", "Saved") : _LC("MainMenu", "Save game"), btn_size, button_index++)) this->KeepSave(); // the game wrote its file when it was paused
            if (App::rigit_story->getBool() && HighlightButton(_LC("MainMenu", "Play with a friend (beta)"), btn_size, button_index++)) m_show_friend = true;
            if (App::rigit_story->getBool() && HighlightButton(_LC("MainMenu", "Load game"), btn_size, button_index++))
            {
                m_saves_known = false; // the game saved itself when it was paused
                m_show_saves = true;
            }
        }

        if (App::app_state->getEnum<AppState>() == AppState::MAIN_MENU)
        {
            if (HighlightButton(_LC("MainMenu", "Multiplayer"), btn_size, button_index++))
            {
                App::GetGuiManager()->MultiplayerSelector.SetVisible(true);
                this->SetVisible(false);
            }

            if (HighlightButton(_LC("MainMenu", "Settings"), btn_size, button_index++))
            {
                App::GetGuiManager()->RigItSettings.SetVisible(true);
                this->SetVisible(false);
            }

            if (HighlightButton(_LC("MainMenu", "Controls"), btn_size, button_index++))
            {
                App::GetGuiManager()->GameControls.SetVisible(true);
                this->SetVisible(false);
            }

            if (HighlightButton(_LC("MainMenu", "Credits"), btn_size, button_index++))
            {
                App::GetGuiManager()->GameAbout.SetVisible(true);
                this->SetVisible(false);
            }
        }
        else if (App::app_state->getEnum<AppState>() == AppState::SIMULATION)
        {
            if (HighlightButton(_LC("MainMenu", "Settings"), btn_size, button_index++))
            {
                App::GetGuiManager()->RigItSettings.SetVisible(true);
                this->SetVisible(false);
            }

            if (HighlightButton(_LC("MainMenu", "Controls"), btn_size, button_index++))
            {
                App::GetGuiManager()->GameControls.SetVisible(true);
                this->SetVisible(false);
            }

            if (HighlightButton(_L("Return to menu"), btn_size, button_index++))
            {
                App::GetGameContext()->PushMessage(Message(MSG_SIM_UNLOAD_TERRN_REQUESTED));
                if (App::mp_state->getEnum<MpState>() == MpState::CONNECTED)
                {
                    App::GetGameContext()->PushMessage(Message(MSG_NET_DISCONNECT_REQUESTED));
                }
                App::GetGameContext()->PushMessage(Message(MSG_GUI_OPEN_MENU_REQUESTED));
            }
        }

        if (HighlightButton(_LC("MainMenu", "Exit game"), btn_size, button_index))
        {
            App::GetGameContext()->PushMessage(Message(MSG_APP_SHUTDOWN_REQUESTED));
            this->SetVisible(false);
        }
    }

    if (App::app_state->getEnum<AppState>() == AppState::SIMULATION && App::mp_state->getEnum<MpState>() == MpState::CONNECTED)
    {
        // Prevent key presses from propagating to simulation.
        // Otherwise navigating menu with keys also moves/steers in game.
        // CAUTION: This queues the request! It becomes effective next frame.
        App::GetGuiManager()->RequestGuiCaptureKeyboard(true);

        // Before reading keys via IMGUI, make sure keyboard capturing is requested (not just queued).
        // Otherwise game event might already have been invoked and duplicate actions may happen.
        if (App::GetGuiManager()->IsGuiCaptureKeyboardRequested() &&
            ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_Escape)))
        {
            this->SetVisible(false);
        }
    }

    if (!this->IsVisible())
    {
        cache_updated = false;
    }

    App::GetGuiManager()->RequestGuiCaptureKeyboard(ImGui::IsWindowHovered(ImGuiHoveredFlags_RootAndChildWindows));
    ImGui::End();
    ImGui::PopStyleVar();
    ImGui::PopStyleColor(3);
    m_kb_enter_index = -1;
}

void GameMainMenu::DrawVersionBox()
{
    const float margin = ImGui::GetIO().DisplaySize.y / 30.f;
    std::string game_ver   = fmt::format("{}: {}", _LC("MainMenu", "Game version"), GAME_VERSION);
    std::string rornet_ver = GAME_SLOGAN; // Rig It: instead of the network protocol
    float text_w = std::max(
        ImGui::CalcTextSize(game_ver.c_str()).x, ImGui::CalcTextSize(rornet_ver.c_str()).x);
    ImVec2 box_size(
        (2 * ImGui::GetStyle().WindowPadding.y) + text_w,
        (2 * ImGui::GetStyle().WindowPadding.y) + (2 * ImGui::GetTextLineHeight()));
    ImGui::SetNextWindowPos(ImGui::GetIO().DisplaySize - (box_size + ImVec2(margin, margin)));

    ImGui::PushStyleColor(ImGuiCol_WindowBg, WINDOW_BG_COLOR);
    ImGuiWindowFlags flags =
        ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize |
        ImGuiWindowFlags_NoResize   | ImGuiWindowFlags_NoTitleBar |
        ImGuiWindowFlags_NoInputs;
    if (ImGui::Begin(_LC("MainMenu", "Version box"), nullptr, flags))
    {
        ImGui::Text("%s", game_ver.c_str());
        ImGui::Text("%s", rornet_ver.c_str());
        ImGui::End();
    }
    ImGui::PopStyleColor(1);
}

void GameMainMenu::DrawUpdateBox()
{
    const GameUpdater::State state = GameUpdater::GetState();
    if (state == GameUpdater::State::IDLE || state == GameUpdater::State::CHECKING || state == GameUpdater::State::UP_TO_DATE)
        return;

    const float margin = ImGui::GetIO().DisplaySize.y / 30.f;
    ImGui::SetNextWindowPos(ImVec2(ImGui::GetIO().DisplaySize.x - margin, margin), ImGuiCond_Always, ImVec2(1.f, 0.f));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, WINDOW_BG_COLOR);
    ImGuiWindowFlags flags = ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize |
        ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoMove;
    if (ImGui::Begin("Update box", nullptr, flags))
    {
        switch (state)
        {
        case GameUpdater::State::AVAILABLE:
            ImGui::Text("%s: %s (%.0f MB)", GameUpdater::IsHotfix() ? "Hotfix" : "New version", GameUpdater::GetTitle().c_str(), std::max(1.f, GameUpdater::GetMegabytes()));
            if (ImGui::Button("Update now"))
                GameUpdater::StartDownload();
            break;
        case GameUpdater::State::DOWNLOADING:
            ImGui::Text("Downloading %s...", GameUpdater::GetTitle().c_str());
            ImGui::ProgressBar(GameUpdater::GetProgress(), ImVec2(260.f, 0.f));
            break;
        case GameUpdater::State::READY:
            ImGui::Text("Installing, the game will restart...");
            if (!m_update_launched)
            {
                m_update_launched = true;
                if (GameUpdater::LaunchInstaller())
                    App::GetGameContext()->PushMessage(Message(MSG_APP_SHUTDOWN_REQUESTED));
            }
            break;
        case GameUpdater::State::FAILED:
            ImGui::Text("%s", GameUpdater::GetError().c_str());
            break;
        default:
            break;
        }
    }
    ImGui::End();
    ImGui::PopStyleColor(1);
}

void GameMainMenu::DrawNoticeBox()
{
    Ogre::TexturePtr tex = FetchIcon("accept.png");

    const float margin = ImGui::GetIO().DisplaySize.y / 30.f;
    std::string game_ver   = fmt::format("{}: {}", _LC("MainMenu", "Game version"), ROR_VERSION_STRING); // needed to align with VersionBox
    std::string rornet_ver = fmt::format("{}: {}", _LC("MainMenu", "Net. protocol"), RORNET_VERSION); // needed to align with VersionBox
    std::string cache_ntc = fmt::format("{}", _LC("MainMenu", "Cache updated"));
    float text_w = std::max(
        ImGui::CalcTextSize(game_ver.c_str()).x, ImGui::CalcTextSize(rornet_ver.c_str()).x);
    ImVec2 box_size(
        (2 * ImGui::GetStyle().WindowPadding.y) + text_w,
        (2 * ImGui::GetStyle().WindowPadding.y) + (4.5 * ImGui::GetTextLineHeight()));
    ImGui::SetNextWindowPos(ImGui::GetIO().DisplaySize - (box_size + ImVec2(margin, margin)));

    ImGui::PushStyleColor(ImGuiCol_WindowBg, WINDOW_BG_COLOR);
    ImGuiWindowFlags flags =
        ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize |
        ImGuiWindowFlags_NoResize   | ImGuiWindowFlags_NoTitleBar |
        ImGuiWindowFlags_NoInputs;
    if (ImGui::Begin(_LC("MainMenu", "Notice box"), nullptr, flags))
    {
        if (tex) { ImGui::Image(reinterpret_cast<ImTextureID>(tex->getHandle()), ImVec2(16, 16)); ImGui::SameLine(); }
        ImGui::Text("%s", cache_ntc.c_str());
        ImGui::End();
    }
    ImGui::PopStyleColor(1);
}

bool GameMainMenu::HighlightButton(const std::string& txt,ImVec2 btn_size, int index) const{
    std::string button_txt = (m_kb_focus_index == index) ? fmt::format("--> {} <--", txt) : txt;
    return ImGui::Button(button_txt.c_str(), btn_size) || (m_kb_enter_index == index);
}

void GameMainMenu::HandleInputEvents()
{
    // Only handle keystrokes if keyboard capture is not requested or requested by us.
    bool kb_capture_req = App::GetGuiManager()->IsGuiCaptureKeyboardRequested();
    bool window_hovered = ImGui::IsWindowHovered(ImGuiHoveredFlags_RootAndChildWindows);
    if (!kb_capture_req || window_hovered)
    {
        // Keyboard updates - move up/down and wrap on top/bottom. Initial index is '-1' which means "no focus"
        if (ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_UpArrow)))
        {
            m_kb_focus_index = (m_kb_focus_index <= 0) ? (m_num_buttons - 1) : (m_kb_focus_index - 1);
        }
        if (ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_DownArrow)))
        {
            m_kb_focus_index = (m_kb_focus_index < (m_num_buttons - 1)) ? (m_kb_focus_index + 1) : 0;
        }
        if (ImGui::IsKeyPressed(ImGui::GetKeyIndex(ImGuiKey_Enter)))
        {
            m_kb_enter_index = m_kb_focus_index;
        }
    }
}
