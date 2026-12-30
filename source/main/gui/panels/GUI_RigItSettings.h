/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: the settings a player needs, in plain words. The engine's own long list is still there, behind "All settings".

#pragma once

#include "Application.h"
#include <map>
#include <string>
#include <vector>

namespace RoR {
namespace GUI {

class RigItSettings
{
public:
    void Draw();
    bool IsVisible() const { return m_is_visible; }
    void SetVisible(bool v) { m_is_visible = v; if (v) { m_known = false; } }
    void Close();                                 //!< Back to the menu it was opened from

private:
    void DrawDisplay();
    void DrawSound();
    void DrawControls();
    void DrawController();
    void DrawRadio();
    void Row(const char* name, const char* note = nullptr);
    void Choice(const char* id, CVar* var, std::vector<std::pair<int, const char*>> const& options, bool restart = false, bool new_map = false);
    void Slider(const char* id, CVar* var, float lo, float hi, float unit, const char* format);
    void Toggle(const char* id, CVar* var, bool restart = false);
    void Preset(int level);
    void ReadScreen();
    void ScreenOption(const char* id, std::string const& option);

    bool m_is_visible = false, m_known = false, m_restart = false, m_new_map = false;
    int  m_tab = 0;
    char m_new_name[64] = {}, m_new_link[400] = {};
    std::map<std::string, std::pair<std::string, std::vector<std::string>>> m_screen; //!< Options of the render system: value, choices
};

} // namespace GUI
} // namespace RoR
