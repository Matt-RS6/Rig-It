/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    License: GPL-3.0-or-later.
*/

#include "AngelScriptBindings.h"
#include "DecalSkin.h"
#include "LooseItem.h"
#include "ScriptUtils.h"

#include <angelscript.h>

using namespace AngelScript;
using namespace RoR;

static void RigItSetItemDecals(LooseItem* i, CScriptArray const& n, Ogre::Vector3 to_truck, float dirt)
{
    i->setDecals(DecalQuadsFromNumbers(ScriptArrayToFloats(n)), to_truck, dirt);
}

void RoR::RegisterLooseItem(asIScriptEngine* engine)
{
    LooseItem::RegisterRefCountingObject(engine, "ItemClass");
    LooseItemPtr::RegisterRefCountingObjectPtr(engine, "ItemClassPtr", "ItemClass");

    int r;
    r = engine->RegisterObjectMethod("ItemClass", "int getId()", asMETHOD(LooseItem, getId), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "string getKind()", asMETHOD(LooseItem, getKind), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "vector3 getPosition()", asMETHOD(LooseItem, getPosition), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "quaternion getRotation()", asMETHOD(LooseItem, getRotation), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "vector3 getVelocity()", asMETHOD(LooseItem, getVelocity), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "vector3 getHalfSize()", asMETHOD(LooseItem, getHalfSize), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "float getMass()", asMETHOD(LooseItem, getMass), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "bool isRemoved()", asMETHOD(LooseItem, isRemoved), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "bool isAsleep()", asMETHOD(LooseItem, isAsleep), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "float takeHardestHit()", asMETHOD(LooseItem, takeHardestHit), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void carryTo(vector3, quaternion)", asMETHOD(LooseItem, carryTo), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void unstrap()", asMETHOD(LooseItem, unstrap), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "int getStrapped()", asMETHOD(LooseItem, getStrapped), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void setVelocity(vector3)", asMETHOD(LooseItem, setVelocity), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void wakeUp()", asMETHOD(LooseItem, wakeUp), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void rest()", asMETHOD(LooseItem, rest), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void setPaint(color, color, float)", asMETHOD(LooseItem, setPaint), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void setDecals(const array<float> &in, vector3, float)", asFUNCTION(RigItSetItemDecals), asCALL_CDECL_OBJFIRST); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void setMaterial(int part, const string &in name, const string &in group)", asMETHOD(LooseItem, setMaterial), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void setVisible(bool)", asMETHOD(LooseItem, setVisible), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void attach(const string &in mesh, vector3 at)", asMETHOD(LooseItem, attach), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void attachTurned(const string &in mesh, vector3 at, float yaw, vector3 scale)", asMETHOD(LooseItem, attachTurned), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void attachScaled(const string &in mesh, vector3 at, vector3 scale)", asMETHOD(LooseItem, attachScaled), asCALL_THISCALL); ROR_ASSERT(r >= 0);
    r = engine->RegisterObjectMethod("ItemClass", "void detachAll()", asMETHOD(LooseItem, detachAll), asCALL_THISCALL); ROR_ASSERT(r >= 0);
}
