/*
    Rig It, based on Rigs of Rods
    Copyright 2026 Matt-RS6 and contributors. GNU General Public License version 3 or later.
*/

#include "TrafficCar.h"

#include "Application.h"

using namespace Ogre;
using namespace RoR;

static const char* const CAR_GROUP = "RigItItemsRG";
static const float CLOSE = 62.f, NOT_CLOSE = 72.f, LAMPS = 160.f, BAR = 700.f;

CarLooks::CarLooks(SceneNode* node, Entity* whole, Vector3 mid, Shape const& shape):
    m_shape(shape), m_mid(mid), m_node(node), m_body(static_cast<SceneNode*>(whole->getParentSceneNode())), m_whole(whole)
{
}

CarLooks::~CarLooks()
{
    for (Entity* e : { m_near, m_rim[0], m_rim[1], m_rim[2], m_stop, m_left, m_right, m_red, m_blue }) if (e) { SceneManager* sm = e->_getManager(); e->detachFromParent(); sm->destroyEntity(e); }
}

Entity* CarLooks::Add(std::string const& mesh, SceneNode* on, float distance)
{
    static int serial = 0; Entity* e = m_whole->_getManager()->createEntity("rigit_car_" + TOSTRING(serial++), "rigit_car_" + std::string(m_shape.name) + mesh + ".mesh", CAR_GROUP);
    e->setRenderingDistance(distance); e->setVisibilityFlags(NO_SHADOW); on->attachObject(e); return e;
}

/// Not every car has every lamp, and asking for one that isn't there must not bring the game down
bool CarLooks::Has(const char* mesh) const { return ResourceGroupManager::getSingleton().resourceExists(CAR_GROUP, "rigit_car_" + std::string(m_shape.name) + mesh + ".mesh"); }

void CarLooks::Paint(std::string const& material, std::string const& group) { m_paint = material; m_paint_group = group; if (m_near) m_near->getSubEntity(0)->setMaterialName(material, group); }

void CarLooks::Lamp(Entity*& e, const char* which, bool on)
{
    if (!on && !e) return; if (!e && !this->Has(which)) return; if (!e) e = this->Add(which, m_body, which[1] == 'r' && which[2] == 'e' ? BAR : which[1] == 'b' ? BAR : LAMPS); if (e->isVisible() != on) e->setVisible(on);
}

void CarLooks::Show(Pose const& p, float distance)
{
    const bool close = distance < (m_close ? NOT_CLOSE : CLOSE);
    if (close && !m_near)
    {
        try
        {
            m_near = this->Add("_b", m_body, 200.f); m_near->setVisibilityFlags(NEAR_SHADOW); if (!m_paint.empty()) m_near->getSubEntity(0)->setMaterialName(m_paint, m_paint_group);
            for (int k = 0; k < 3; k++) { m_wheel[k] = m_node->createChildSceneNode(); m_rim[k] = this->Add(k < 2 ? "_f" : "_r", m_wheel[k], 200.f); }
        }
        catch (Exception& e) { LOG("[RigIt|Traffic] " + e.getDescription()); }
    }
    if (close != m_close && m_near && m_rim[2]) { m_close = close; m_whole->setVisible(!close); m_near->setVisible(close); for (Entity* e : m_rim) e->setVisible(close); }

    const Quaternion lean = Quaternion(Radian(p.roll), Vector3::UNIT_X) * Quaternion(Radian(p.pitch), Vector3::UNIT_Z);
    m_body->setOrientation(lean); m_body->setPosition(lean * -m_mid + Vector3(0.f, p.heave, 0.f));
    if (m_close)
    {
        const Quaternion roll(Radian(-p.spin), Vector3::UNIT_Z);
        for (int k = 0; k < 2; k++)
        {
            const float side = k == 0 ? -1.f : 1.f; m_wheel[k]->setPosition(Vector3(m_shape.front, m_shape.r_front + p.hop[k], side * m_shape.track) - m_mid);
            m_wheel[k]->setOrientation(Quaternion(Radian(p.steer), Vector3::UNIT_Y) * roll * (k == 0 ? Quaternion(Radian(Math::PI), Vector3::UNIT_Y) : Quaternion::IDENTITY)); // the mesh is a wheel of the right side
        }
        const float tilt = (p.hop[2] - p.hop[3]) / (2.f * m_shape.track);
        m_wheel[2]->setPosition(Vector3(m_shape.rear, m_shape.r_rear + 0.5f * (p.hop[2] + p.hop[3]), 0.f) - m_mid); m_wheel[2]->setOrientation(Quaternion(Radian(tilt), Vector3::UNIT_X) * roll);
    }
    if (p.bar && m_bar < 0) m_bar = this->Has("_red") ? 1 : 0; const bool lamps = distance < LAMPS, hazard = p.bar > 0 && p.bar < 3 && m_bar == 0;       // no bar on the roof: it flashes all four
    this->Lamp(m_stop, "_stop", lamps && p.stop); this->Lamp(m_left, "_left", lamps && (p.signal < 0 || hazard)); this->Lamp(m_right, "_right", lamps && (p.signal > 0 || hazard)); if (m_bar == 1 && (p.bar || m_red)) { this->Lamp(m_red, "_red", p.bar == 1 || p.bar == 2); this->Lamp(m_blue, "_blue", p.bar == 3 || p.bar == 4); }
}

void CarLooks::Rest() { for (Entity* e : { m_stop, m_left, m_right, m_red, m_blue }) if (e && e->isVisible()) e->setVisible(false); }
