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

#pragma once

#include <imgui.h>
#include <ctime>
#include <string>
#include <vector>

namespace RoR {
namespace GUI {

class GameMainMenu
{
public:
    void PlayFriend();                              //!< Rig It: his save has arrived
    void             SwitchTest(float dt);         //!< Release check: RIGIT_SWITCHTEST="seconds save save menu ..." goes through saves and the menu by itself, the way the buttons do
    // This class implements hand-made keyboard focus - button count must be known for wrapping
    const float   WINDOW_WIDTH          = 200.f;
    const ImVec4  WINDOW_BG_COLOR       = ImVec4(0.1f, 0.1f, 0.1f, 0.8f);
    const ImVec4  BUTTON_BG_COLOR       = ImVec4(0.25f, 0.25f, 0.24f, 0.6f); // Drawn on top of a transparent panel; make it just a shade
    const ImVec2  BUTTON_PADDING        = ImVec2(4.f, 6.f);

    inline bool   IsVisible() const                { return m_is_visible; }
    inline void   SetVisible(bool v)               { m_is_visible = v; m_kb_focus_index = -1; m_show_saves = m_show_friend = m_show_start = false; m_saves_known = false; m_confirm_delete = -1; }
    void          Draw();
    void          CacheUpdatedNotice();

private:

    void             DrawMenuPanel();
    void             DrawVersionBox();
    void             DrawUpdateBox();
    void             DrawNoticeBox();
    bool             HighlightButton(const std::string &text, ImVec2 btn_size, int index) const;
    void             HandleInputEvents();
    bool             m_is_visible = false;
    // Rig It: the saves page
    struct SaveInfo { std::string slot, about; int number = 0; bool kept = false; float money = 0.f, odo = 0.f, hour = 0.f; int step = -1; std::time_t when = 0; };
    void             DrawSaves();
    bool             KeepSave();                   //!< Rig It: a copy of the game as it is now, that no autosave touches
    void             RefreshSaves();
    void             PlaySave(std::string const& slot, bool fresh);
    std::string      FreeSlot() const;
    std::vector<SaveInfo> m_saves;                 //!< newest first
    bool             m_show_saves = false;
    bool             m_show_friend = false;        //!< Rig It: co-op for two
    char             m_friend_code[24] = {};
    bool             m_show_start = false;         //!< Rig It: where a new game begins
    std::string      m_start_slot;
    int              m_start_at = 0;
    void             AskStart(std::string const& slot) { m_start_slot = slot; m_show_start = true; m_show_saves = false; }
    void             DrawStart();
    void             DrawFriend();
    double           m_kept_at = -100.0;           //!< when "Save game" was pressed last
    bool             m_saves_known = false;
    int              m_confirm_delete = -1;
    std::string      m_pending_slot;               //!< waiting for the running game to close
    bool             m_pending_fresh = false;
    int              m_pending_frames = 0;
    int m_num_buttons;
    int              m_kb_focus_index = -1; // -1 = no focus; 0+ = button index
    int              m_kb_enter_index = -1; // Focus positon when enter key was pressed.
    const char*      title;
    bool             cache_updated = false;
    bool             m_update_launched = false;
};

} // namespace GUI
} // namespace RoR
