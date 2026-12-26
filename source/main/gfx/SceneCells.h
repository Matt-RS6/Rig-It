/*
    This source file is part of Rig It, built on Rigs of Rods

    Rig It is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License version 3, as
    published by the Free Software Foundation.
*/

/// @file
/// Things that stand still, hung up by where they stand.
///
/// For every picture (the main one, each shadow map, each side of the reflections) the scene asks every node whether it is in view.
/// Thousands of buildings, road tiles and pieces of land side by side under one node are thousands of questions. Under a node for each square of the island
/// one "no" answers for everything in that square.

#pragma once

#include <OgreSceneManager.h>
#include <OgreSceneNode.h>
#include <cmath>
#include <map>
#include <vector>

namespace RoR {

class SceneCells
{
public:
    /// Hangs the children of `parent` into squares of `cell` metres. Whatever is bigger than `biggest` across stays where it is.
    void Group(Ogre::SceneNode* parent, float cell, float biggest)
    {
        parent->_update(true, false); const std::vector<Ogre::Node*> kids(parent->getChildren().begin(), parent->getChildren().end()); std::map<std::pair<int, int>, Ogre::SceneNode*> cells;
        for (Ogre::Node* k : kids)
        {
            const Ogre::AxisAlignedBox& box = static_cast<Ogre::SceneNode*>(k)->_getWorldAABB(); if (!box.isFinite()) continue;
            const Ogre::Vector3 size = box.getSize(), mid = box.getCenter(); if (std::max(size.x, size.z) > biggest) continue;
            Ogre::SceneNode*& c = cells[{ (int)std::floor(mid.x / cell), (int)std::floor(mid.z / cell) }]; if (!c) { c = parent->createChildSceneNode(); m_cells.push_back({ parent, c }); }
            parent->removeChild(k); c->addChild(k);
        }
    }
    /// Everything back under the node it came from. Before the owner of the nodes takes them down, if he expects them there.
    void Undo()
    {
        for (auto it = m_cells.rbegin(); it != m_cells.rend(); ++it)
        {
            const std::vector<Ogre::Node*> kids(it->second->getChildren().begin(), it->second->getChildren().end());
            for (Ogre::Node* k : kids) { it->second->removeChild(k); it->first->addChild(k); }
            it->second->getCreator()->destroySceneNode(it->second);
        }
        m_cells.clear();
    }
    size_t Count() const { return m_cells.size(); }
private:
    std::vector<std::pair<Ogre::SceneNode*, Ogre::SceneNode*>> m_cells; //!< under which node, the square
};

} // namespace RoR
