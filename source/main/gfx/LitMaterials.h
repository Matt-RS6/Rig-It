/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// @brief Rig It: gives our own plain materials the light model of resources/managed_materials/rigit_lit.cg (sun with shadows, sky light, lamps).
///        The plain version stays behind as a second technique, for graphics cards that refuse the first.

#pragma once

#include <OgreMaterial.h>

namespace RoR {

void LightUpMaterials();                                                //!< Every material loaded so far; those done before are left alone
bool LightUpMaterial(Ogre::MaterialPtr const& mat);

} // namespace RoR
