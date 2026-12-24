/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: F8 takes a picture and asks what is wrong. The report opens as a filled-in GitHub issue in the browser, with the
///        picture on the clipboard, and everything is kept in the folder "reports" as well. The game itself sends nothing.

#pragma once

#include "Application.h"
#include <OgreImage.h>
#include <OgreTexture.h>
#include <string>
#include <vector>

namespace RoR {
namespace GUI {

class BugReport
{
public:
    void Open();                                                       //!< Takes the picture, pauses the game
    void Draw();
    void Close();
    bool IsVisible() const { return m_is_visible; }
    static void NotePace(float dt);                                    //!< Every frame: how fast it runs, for the report
    enum Part { WAIT, SCRIPT, GAME, WORLD, SCENE, MIRROR, DRAW, FLIP, PHYSICS, PARTS };
    static void Lap(Part part);                                        //!< The time since the last call went into this part of the frame
    static std::string LiveText();                                     //!< The last second, one line per part (developer menu)
    static void Spent(Part part, float seconds);                       //!< For what runs next to the frame (physics)

private:
    void Save();                                                       //!< Picture, text and the end of the log
    std::string Details(bool all) const;

    bool                       m_is_visible = false, m_paused = false, m_done = false, m_focus = false;
    char                       m_text[701] = "";
    int                        m_width = 0, m_height = 0;
    std::vector<unsigned char> m_pixels;                               //!< RGB, top row first
    Ogre::TexturePtr           m_texture;
    std::string                m_folder, m_where;
};

} // namespace GUI
} // namespace RoR
