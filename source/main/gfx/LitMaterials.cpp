/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

#include "LitMaterials.h"

#include "Application.h"

#include <OgreGpuProgramManager.h>
#include <OgreHighLevelGpuProgramManager.h>
#include <OgreMaterialManager.h>
#include <OgrePass.h>
#include <OgreTechnique.h>
#include <OgreTextureUnitState.h>
#include <OgreUserObjectBindings.h>

using namespace Ogre;

bool RoR::LightUpMaterial(MaterialPtr const& mat)
{
    if (!mat->isLoaded()) mat->load();                                  // finds out about broken pictures too
    if (mat->getNumTechniques() != 1) return false;                     // done already, or somebody else's idea of light
    Technique* plain = mat->getTechnique(0); if (plain->getNumPasses() == 0) return false;
    Pass* p = plain->getPass(0);
    if (p->hasVertexProgram() && p->getVertexProgramName() == "PSSM/shadow_receiver_vs")      // the old way to receive shadows: back to a plain picture first
    {
        p->setVertexProgram(""); p->setFragmentProgram(""); for (int i = (int)p->getNumTextureUnitStates() - 1; i >= 0; i--) if (p->getTextureUnitState(i)->getContentType() == TextureUnitState::CONTENT_SHADOW) p->removeTextureUnitState(i);
    }
    if (p->isProgrammable() || !p->getLightingEnabled() || p->isTransparent() || p->getNumTextureUnitStates() > 1) return false;
    if (p->getNumTextureUnitStates() == 1)
    {
        TextureUnitState* t = p->getTextureUnitState(0); if (t->getContentType() != TextureUnitState::CONTENT_NAMED || t->getTextureCoordSet() != 0 || t->hasViewRelativeTextureCoordinateGeneration() || !t->getEffects().empty()) return false;
        if (t->getTextureTransform() != Matrix4::IDENTITY) return false;
    }
    for (unsigned short i = 1; i < plain->getNumPasses(); i++) if (plain->getPass(i)->isProgrammable() || plain->getPass(i)->getNumTextureUnitStates() != 1) return false;

    const bool shadow = App::gfx_shadow_type->getEnum<GfxShadowType>() == GfxShadowType::PSSM, tex = p->getNumTextureUnitStates() == 1, vc = (p->getVertexColourTracking() & TVC_DIFFUSE) != 0;
    const std::string kind = mat->getName() == "rigit_leaf" ? "_leaf" : mat->getName() == "rigit_grass" ? "_grass" : StringUtil::startsWith(mat->getName(), "pickup_belt", true) ? "_belt" : "";
    const std::string name = std::string("rigit_lit") + (shadow ? "_shadow" : "") + (tex ? "_tex" : "") + (vc ? "_vc" : "") + kind;
    HighLevelGpuProgramPtr vs = HighLevelGpuProgramManager::getSingleton().getByName(name + "_vs"), ps = HighLevelGpuProgramManager::getSingleton().getByName(name + "_ps"); if (!vs || !ps) return false;

    Technique* second = mat->createTechnique(); *second = *plain; second->setName("plain");
    p->setVertexProgram(name + "_vs"); p->setFragmentProgram(name + "_ps");
    const bool rooms = (StringUtil::startsWith(mat->getName(), "rigit_gi_", true) || StringUtil::startsWith(mat->getName(), "rigit_hi_", true)) && mat->getName().find("_lamp") == std::string::npos;
    if (rooms) // inside: less light from everywhere and nowhere, more from the lamps (see GameScript::addLamp)
    {
        const ColourValue a = p->getAmbient(); p->setDiffuse(std::min(1.f, a.r * 1.5f), std::min(1.f, a.g * 1.5f), std::min(1.f, a.b * 1.5f), 1.f); p->setAmbient(a.r * 0.62f, a.g * 0.62f, a.b * 0.62f);
        if (!shadow) { GpuProgramParametersSharedPtr q = p->getFragmentProgramParameters(); q->clearNamedAutoConstant("sun"); q->setNamedConstant("sun", ColourValue::Black); } // nothing would stop the sun at the roof
    }
    if (shadow) for (int i = 0; i < 3; i++)
    {
        TextureUnitState* t = p->createTextureUnitState(); t->setContentType(TextureUnitState::CONTENT_SHADOW); t->setTextureAddressingMode(TextureUnitState::TAM_BORDER); t->setTextureBorderColour(ColourValue::White); t->setTextureFiltering(TFO_NONE);
    }
    for (unsigned short i = 1; i < plain->getNumPasses(); i++) { plain->getPass(i)->setVertexProgram("rigit_lit_glow_vs"); plain->getPass(i)->setFragmentProgram("rigit_lit_glow_ps"); }
    if (shadow && tex && p->getAlphaRejectFunction() != CMPF_ALWAYS_PASS)                      // holes in the leaves are holes in the shadow
    {
        const std::string cn = mat->getName() + "_caster"; MaterialPtr c = MaterialManager::getSingleton().getByName(cn, mat->getGroup());
        if (!c) { c = MaterialManager::getSingleton().getByName("Ogre/shadow/depth/caster")->clone(cn, true, mat->getGroup()); TextureUnitState* t = c->getTechnique(0)->getPass(0)->createTextureUnitState(p->getTextureUnitState(0)->getTextureName()); t->setTextureAddressingMode(TextureUnitState::TAM_CLAMP); }
        plain->setShadowCasterMaterial(c); second->setShadowCasterMaterial(c);
    }
    mat->compile(); mat->load();
    if (mat->getNumSupportedTechniques() == 0 || mat->getSupportedTechnique(0) != mat->getTechnique(0)) { static bool said = false; if (!said) { LOG("[RigIt|Light] this graphics card draws the plain materials: " + mat->getUnsupportedTechniquesExplanation()); said = true; } }
    return true;
}

void RoR::LightUpMaterials()
{
    if (!App::rigit_light->getBool()) return;
    std::vector<MaterialPtr> all; for (auto& it : MaterialManager::getSingleton().getResourceIterator()) if (StringUtil::startsWith(it.second->getName(), "rigit_", true) || it.second->getName() == "road2") all.push_back(static_pointer_cast<Material>(it.second));
    int n = 0; std::string left; for (MaterialPtr& m : all) try { if (LightUpMaterial(m)) n++; else if (m->getNumTechniques() == 1) left += " " + m->getName(); } catch (Ogre::Exception& e) { LOG("[RigIt|Light] " + m->getName() + ": " + e.getDescription()); }
    if (n > 0) LOG("[RigIt|Light] " + TOSTRING(n) + " materials lit; plain:" + left.substr(0, 900));
}
