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
/// @author Thomas Fischer
/// @date   24th of February 2009

#pragma once

#include "LooseItem.h"

#include "Application.h"

#include <angelscript.h>
#include <scriptdictionary/scriptdictionary.h>

namespace RoR {

/// @addtogroup Scripting
/// @{

/**
 *  @brief Proxy class that can be called by script functions
 */
class GameScript
{
public:
    // PLEASE maintain the same order as in GameScriptAngelscript.cpp!

    /// @name General
    /// @{

    /**
     * writes a message to the games log (RoR.log)
     * @param msg string to log
     */
    void log(const Ogre::String& msg);

    /**
     * returns the time in seconds since the game was started
     * @return time in seconds
     */
    float getTime();

    void backToMenu();
    void quitGame();
    float getFPS();
    float getAvgFPS();
    float rangeRandom(float from, float to);

    int useOnlineAPI(const Ogre::String& apiquery, const AngelScript::CScriptDictionary& dict, Ogre::String& result);

    /**
    * Opens URL (must start with 'http://' or 'https://') in system's default web browser.
    */
    void openUrlInDefaultBrowser(const std::string& url);

    /**
    * Invokes a background thread to fetch data using CURL; when finished, sends MSG_APP_SCRIPT_THREAD_STATUS + Payload = RoR::ScriptEventArgs* (owner) - see `SE_ANGELSCRIPT_THREAD_STATUS` for arguments.
    */
    void fetchUrlAsStringAsync(const std::string& url, const std::string& display_filename);

    /**
    * Pushes a message to internal message queue. Parameters are listed in `Script2Game::MsgType` comments.
    * @return True if the message was pushed, false if it was rejected.
    */
    bool pushMessage(MsgType type, AngelScript::CScriptDictionary* dict);

    /**
    * Checks if the resource file exists in the given group.
    * KNOWN LIMITATION: If existing file is deleted externally, this function will still report it exists until the resource group is reloaded.
    * @see https://ogrecave.github.io/ogre/api/latest/_resource-_management.html
    */
    bool checkResourceExists(const std::string& filename, const std::string& resource_group);

    /**
    * Deletes a resource from the given group.
    * @see https://ogrecave.github.io/ogre/api/latest/_resource-_management.html
    */
    bool deleteResource(const std::string& filename, const std::string& resource_group);

    /**
    * Loads a text file resource as string.
    * @see https://ogrecave.github.io/ogre/api/latest/_resource-_management.html
    * @param filename Resource name within the resource group, equivalent to filename without path.
    * @param resource_group Name of resource group to load from
    */
    std::string loadTextResourceAsString(const std::string& filename, const std::string& resource_group);

    /**
    * Saves a string as a text file resource.
    * @see https://ogrecave.github.io/ogre/api/latest/_resource-_management.html
    * @param data The file data.
    * @param filename Resource name within the resource group, equivalent to filename without path.
    * @param resource_group Name of resource group to save to. If the group has multiple locations, first writable location is used.
    * @param overwrite By default existing resources are not overwriten.
    * @return True on successful write. False if file not writable or exists and overwrite is disabled.
    */
    bool createTextResourceFromString(const std::string& data, const std::string& filename, const std::string& resource_group, bool overwrite=false);

    Ogre::SceneManager* getSceneManager();

    /**
    * Proxy to `Ogre::ResourceGroupManager::findResourceFileInfo()`, see https://ogrecave.github.io/ogre/api/1.11/class_ogre_1_1_resource_group_manager.html#a662f68163310401718d3c3981a7baec4
    */
    AngelScript::CScriptArray* findResourceFileInfo(const std::string& resource_group, const std::string& pattern, bool dirs = false);

    /**
    * Loads an image in any format recognized by OGRE.
    */
    Ogre::Image loadImageResource(const std::string& filename, const std::string& resource_group);

    /**
    * Uses `Ogre::MeshSerializer` to save binary .mesh file (latest format, native endianness).
    */
    bool serializeMeshResource(const std::string& filename, const std::string& resource_group, const Ogre::MeshPtr& mesh);

    /// @}

    /// @name GUI
    /// @{

    /**
     * DEPRECATED: use message()
     * shows a message to the user
     */
    void flashMessage(Ogre::String& txt, float time, float charHeight);

    /**
     * shows a message to the user over the console system
     */
    void message(Ogre::String& txt, Ogre::String& icon);

    /**
     * OBSOLETE, returns 0;
     */
    int getChatFontSize();

    /**
     * OBSOLETE, does nothing.
     */
    void setChatFontSize(int size);

    void showMessageBox(Ogre::String& title, Ogre::String& text, bool use_btn1, Ogre::String& btn1_text, bool allow_close, bool use_btn2, Ogre::String& btn2_text);

    void showChooser(const Ogre::String& type, const Ogre::String& instance, const Ogre::String& box);

    /**
     * set direction arrow
     * @param text text to be displayed. "" to hide the text
     */
    void updateDirectionArrow(Ogre::String& text, Ogre::Vector3& vec);

    void hideDirectionArrow();

    /**
    * @param world_pos The world position to be converted, in meters.
    * @param out_screen_pos The resulting screen position, in pixels.
    * @return true if the world position is in front of the camera and the resulting screen position is valid.
    */
    bool getScreenPosFromWorldPos(Ogre::Vector3 const& world_pos, Ogre::Vector2& out_screen_pos);

    /**
    * Rig It: which way a point on the screen (pixels) looks, seen from the camera as it stands now
    */
    Ogre::Vector3 getScreenRay(Ogre::Vector2 const& at);

    /**
    * Gets screen size in pixels.
    */
    Ogre::Vector2 getDisplaySize();

    /**
    * Gets mouse position in pixels.
    */
    Ogre::Vector2 getMouseScreenPosition();

    /// @}

    /// @name Script management
    /// @{

    /**
     * registers for a new event to be received by the scripting system
     * @param eventValue \see enum scriptEvents
     */
    void registerForEvent(int eventValue);

    /**
     * unregisters from receiving event.
     * @param eventValue \see enum scriptEvents
     */
    void unRegisterEvent(int eventValue);

    /**
    * Gets event mask for a specific running script. Intended for diagnostic and monitoring purposes.
    * @param nid ScriptUnitID, obtain one from global var `thisScript` or callback parameters.
    */
    BitMask_t getRegisteredEventsMask(ScriptUnitID_t nid);

    /**
     * Overwrites event mask for a specific running script. Intended for debugging tools - use with caution.
     * @param nid ScriptUnitID, obtain one from global var `thisScript` or callback parameters.
     * @param eventMask \see enum scriptEvents
     */
    void setRegisteredEventsMask(ScriptUnitID_t nid, BitMask_t eventMask);

    /**
     * Adds a global function to the script
     * (Wrapper for ScriptEngine::addFunction)
     * @param arg A declaration for the function.
    */
    ScriptRetCode_t addScriptFunction(const Ogre::String& arg, ScriptUnitID_t nid);

    /**
     * Checks if a global function exists in the script
     * (Wrapper for ScriptEngine::functionExists)
     * @param arg A declaration for the function.
    */
    ScriptRetCode_t scriptFunctionExists(const Ogre::String& arg, ScriptUnitID_t nid);

    /**
     * Deletes a global function from the script
     * (Wrapper for ScriptEngine::deleteFunction)
     * @param arg A declaration for the function.
    */
    ScriptRetCode_t deleteScriptFunction(const Ogre::String& arg, ScriptUnitID_t nid);

    /**
     * Adds a global variable to the script
     * (Wrapper for ScriptEngine::addVariable)
     * @param arg A declaration for the variable.
    */
    ScriptRetCode_t addScriptVariable(const Ogre::String& arg, ScriptUnitID_t nid);

    /**
     * Adds a global variable to the script
     * (Wrapper for ScriptEngine::variableExists)
     * @param arg A declaration for the variable.
    */
    ScriptRetCode_t scriptVariableExists(const Ogre::String& arg, ScriptUnitID_t nid);

    /**
     * Deletes a global variable from the script
     * (Wrapper for ScriptEngine::deleteVariable)
     * @param arg A declaration for the variable.
    */
    ScriptRetCode_t deleteScriptVariable(const Ogre::String& arg, ScriptUnitID_t nid);

    /**
    * Retrieves a memory address of a global variable in any script.
    * @param nid ScriptUnitID, ID of the running script, obtain one from global var `thisScript` or `game.getRunningScripts()`
    * @param varName Name of the variable. Type must match the reference type.
    * @param ref Pointer to the variable's memory address; To be registered as variable-type parameter `?&out`
    * @param refTypeId Type of the reference; To be registered as variable-type parameter `?&out`
    * @return 0 on success, negative number on error.
    */
    ScriptRetCode_t getScriptVariable(const Ogre::String& varName, void *ref, int refTypeId, ScriptUnitID_t nid);

    void clearEventCache();

    /**
    * Multiplayer only: sends AngelScript snippet to all players.
    */
    int sendGameCmd(const Ogre::String& message);

    /**
    * Returns `array<int>` with active ScriptUnitIDs; check agains global var `thisScript` or use `getScriptDetails()` to get name etc...
    */
    AngelScript::CScriptArray* getRunningScripts();

    /**
    * Returns all info about running script; obtain the NID from `getRunningScripts()`, global var `thisScript` or event callbacks:
    *   * "uniqueId" (int64)
    *   * "scriptName" (string)
    *   * "scriptCategory" (enum ScriptCategory)
    *   * "eventMask" (int64)
    *   * "scriptBuffer" (string)
    */
    AngelScript::CScriptDictionary* getScriptDetails(ScriptUnitID_t nid);

    /// @}

    /// @name Terrain
    /// @{
    
    void loadTerrain(const Ogre::String& terrain);

    /**
     * gets the name of current terrain.
     * @return 1 on success, 0 if terrain not loaded
     */
    int getLoadedTerrain(Ogre::String& result);

    bool getCaelumAvailable();

    /**
     * gets the time of the day in seconds
     * @return string with HH::MM::SS format
     */
    Ogre::String getCaelumTime();

    /**
     * sets the time of the day in seconds
     * @param value day time in seconds
     */
    void setCaelumTime(float value);

    /// Rig It: lamps light people, vehicles and loose items, not the big flat buildings; those glow by themselves
    static const uint32_t LAMP_LIGHT_MASK = 2;
    static const uint32_t ROAD_LIGHT_MASK = 4;   //!< what lights a road: sun and moon. A road is lit at its corners only, yards apart; a beam's edge would switch whole stretches on and off. Lamps paint a pool on it instead, see lightPool()
    /// Rig It: how brightly a material shines by itself, 0 = not at all, 1 = its full colour
    void glowMaterial(const std::string& name, float strength);
    void tintLamp(int id, const Ogre::ColourValue& col);
    void lightPool(const std::string& name, const std::string& material, const Ogre::Vector3& from, const Ogre::Vector3& dir, float near_dist, float far_dist, float near_width, float far_width, float strength); //!< Light laid over the ground, call every frame; strength 0 hides it
    /// Rig It: cone 0 = shines all round. Returns a number for setLamp and aimLamp.
    bool isClear(const Ogre::Vector3& from, const Ogre::Vector3& to);   //!< Rig It: no wall in between
    void stirUp(const std::string& kind, const Ogre::Vector3& at, const Ogre::Vector3& speed, float strength); //!< Rig It: smoke, dust, sparks: see GroundFx::Stir
    int addLamp(const Ogre::Vector3& pos, const Ogre::ColourValue& col, float range, float cone_degrees);
    void setLamp(int id, bool on);
    void aimLamp(int id, const Ogre::Vector3& pos, const Ogre::Vector3& dir);

    /// Rig It: time of day, 0 to 24 (noon if the sky has no clock)
    float getHour();
    void setHour(float hour);

    /**
     * returns the currently set upo gravity
     * @return float number describing gravity terrain wide.
     */
    float getGravity();

    /**
     * sets the gravity terrain wide. This is an expensive call, since the masses of all trucks are recalculated.
     * @param value new gravity terrain wide (default is -9.81)
     */
    void setGravity(float value);

    /**
    * Gets terrain height at given coordinates.
    */
    float getGroundHeight(Ogre::Vector3& v);

    /// Rig It: what you would stand on there, not higher than v.y: roads, lots, bridges, roofs or the land
    float getSurfaceHeight(Ogre::Vector3& v);
    bool isPaved(Ogre::Vector3& v); //!< Rig It: on a sidewalk or a lot?
    bool isParkedAt(Ogre::Vector3& v, float r); //!< Rig It: does a parked car stand within r of here?

    /**
     * returns the current base water level (without waves)
     * @return water height in meters
     */
    float getWaterHeight();

    /**
     * sets the base water height
     * @param value base height in meters
     */
    void setWaterHeight(float value);

    /**
    * This spawns a static terrain object (.ODEF file)
    * @param objectName The name of the object (~the name of the odef file, but without the .odef extension)
    * @param instanceName A unique name for this object (you can choose one, but make sure that you don't use the same name twice)
    * @param pos The position where the object should be spawned
    * @param rot The rotation in which the object should be spawned
    * @param eventhandler A name of a function that should be called when an event happens (events, as defined in the object definition file)
    * @param uniquifyMaterials Set this to true if you need to uniquify the materials
    */
    void spawnObject(const Ogre::String& objectName, const Ogre::String& instanceName, const Ogre::Vector3& pos, const Ogre::Vector3& rot, const Ogre::String& eventhandler, bool uniquifyMaterials);

    /**
    * This moves an object to a new position
    * @note This doesn't update the collision box!
    * @param instanceName The unique name that you chose when spawning this object
    * @param pos The position where the object should be moved to
    */
    void moveObjectVisuals(const Ogre::String& instanceName, const Ogre::Vector3& pos);

    /** Rig It: puts down an object from an .odef, 'yaw' in degrees. False if that name is taken already or there is no such object */
    bool placeObject(const Ogre::String& objectName, const Ogre::String& instanceName, const Ogre::Vector3& pos, float yaw);
    /** Rig It: someone behind the counter of the store nearby; yaw in radians, like a person's rotation */
    void setClerk(bool on, const Ogre::Vector3& pos, float yaw, const std::string& look);
    void setPersonPace(float pace);
    void pathUnit(int id, AngelScript::CScriptArray* path, float mph, float pull);
    void arenaUnit(int id, Ogre::Vector3 const& middle, float radius, float hp);
    float unitHp(int id);
    float roadTrip(Ogre::Vector3 const& from, Ogre::Vector3 const& to, float& metres);
    void radioTune(const std::string& url);                 //!< Rig It: "" = off
    void radioSound(float gain, float muffled);
    std::string radioSong();
    AngelScript::CScriptArray* radioStations();             //!< "name|link" of every station that works
    void setPersonProne(bool on);   //!< Rig It: lying on a creeper
    // Rig It: rooms behind ordinary doors, see gameplay/Interiors.h
    int  nearRoomDoor(const Ogre::Vector3& pos, const Ogre::Vector3& look);
    int  seenRoomDoor(const Ogre::Vector3& person, const Ogre::Vector3& eye, const Ogre::Vector3& dir);
    // Rig It: furniture, see Interiors.h
    std::string   roomFurniture(int room);
    void          setRoomFurniture(int room, std::string const& list);
    void          freeRoomFurniture(int room);
    int           seenFurniture(int room, const Ogre::Vector3& person, const Ogre::Vector3& eye, const Ogre::Vector3& dir, float reach);
    Ogre::Vector3 furnitureLow(std::string const& piece);
    Ogre::Vector3 furnitureHigh(std::string const& piece);
    bool          furnitureFits(std::string const& piece, const Ogre::Vector3& at, float yaw);
    void          showFurniture(std::string const& piece, const Ogre::Vector3& at, float yaw, int state);
    // Rig It: co-op for two, see network/Coop.h
    void takePhoto();                           //!< Rig It: a screenshot without the interface
    int coopState();
    bool coopHost();
    void coopStop(std::string const& w);
    void coopSend(std::string const& t);
    std::string coopNext();
    std::string coopWantsSave();
    void coopSendSave(std::string const& s);
    void coopShare(int k, int a);
    void coopTow(int k, int truck, int ball, int nose, int load);
    bool coopIsMine(int k);
    void coopClaim(int k);
    bool coopRiding();
    int coopFriends();
    void         voiceTalk(bool held);          //!< Rig It: the key to talk with is down
    void         voiceGear(int gear);           //!< 1 = a CB within reach that works, 2 = a loudspeaker too, 3 = both
    bool         voiceSends();                  //!< the others hear you right now
    int          voiceHeard(int friend_id);     //!< 0 = quiet, 1 = through the air, 2 = over the CB, 3 = over a loudspeaker
    bool         voiceNoMic();
    int coopFriendId(int i);
    int coopFriendMode(int i);
    int coopDriver(int k);
    int coopRidesIn();
    int coopFriendCar(int i);
    bool coopLeads();
    int coopMe();
    std::string coopSelf();
    std::string coopName(int id);
    void coopSendTo(int id, std::string const& t);
    void coopPassOn(int from, std::string const& t);
    Ogre::Vector3 coopFriendAt(int i);
    void coopFriendLook(int id, std::string const& l);
    void coopFriendTool(int id, std::string const& mesh);
    void coopSit(bool on, const Ogre::Vector3& h, float f);
    std::string coopCode();
    std::string coopNote();
    Ogre::Vector3 toRoom(int room, const Ogre::Vector3& world);
    Ogre::Vector3 fromRoom(int room, const Ogre::Vector3& local);
    float         roomYaw(int room);
    int           addHomeRoom(std::string const& kind, const Ogre::Vector3& at, float yaw);
    std::string   furnitureLike(std::string const& kind, int nth);
    void          setRoomLight(int room, bool on);
    void          setRoomCovers(int room, std::string const& list);
    int           roomPartAt(int room, const Ogre::Vector3& world);
    float         roomCeiling(int room, const Ogre::Vector3& world);
    std::string   seenRoomPiece(int room, const Ogre::Vector3& person, const Ogre::Vector3& eye, const Ogre::Vector3& dir, float reach);
    Ogre::Vector3 wallAhead(int room, const Ogre::Vector3& eye, const Ogre::Vector3& dir, float reach);
    Ogre::Vector3 wallAheadOut();
    Ogre::Vector3 seenSeat(const Ogre::Vector3& person, const Ogre::Vector3& eye, const Ogre::Vector3& dir, float reach);
    Ogre::Vector3 seenSeatLook(); //!< which way one looks from the seat that seenSeat() found last
    void          setPersonSitting(bool on, const Ogre::Vector3& hips, float facing);
    float         surfaceBelow(const Ogre::Vector3& at); //!< the highest thing under this point that is not above it
    std::string seenRoomThing(int room, const Ogre::Vector3& person, const Ogre::Vector3& eye, const Ogre::Vector3& dir, float reach);
    bool isRoomDoorOpen(int door);
    void setRoomDoor(int door, bool open);
    int  roomDoorKind(int door);
    Ogre::Vector3 roomDoorAt(int door);
    int  roomAt(const Ogre::Vector3& pos);
    int  nearRoom(const Ogre::Vector3& pos, float within, const std::string& what);
    std::string roomKind(int room);
    std::string roomName(int room);
    Ogre::Vector3 roomPoint(int room, const std::string& what);
    Ogre::Vector3 roomPointLook(int room, const std::string& what);
    float roomBlock(int room, int what);
    int  roomOfDoor(int door);
    int  openUpstairs(int lobby, const std::string& kind, int variant, int slot, int front, int right, int back, int left, float y, int number, bool walk);
    int  seenHallDoor(const Ogre::Vector3& person, const Ogre::Vector3& eye, const Ogre::Vector3& dir);
    bool isHallDoorOpen(int door);
    void setHallDoor(int door, bool open);
    Ogre::Vector3 hallDoorAt(int door, float in);
    Ogre::Vector3 hallWay(const Ogre::Vector3& from, const Ogre::Vector3& to);
    void leaveUpstairs();

    /// Rig It: people a script directs (gameplay/People). Yaw in radians like a person's rotation. way: 0 stand (speed = yaw), 1 go to a place,
    /// 2 follow the player, 3 run from the player along the sidewalks, 4 ride beside the driver of actor `to.x`
    int  addPerson(const std::string& look, const Ogre::Vector3& pos, float yaw);
    void removePerson(int id);
    void directPerson(int id, int way, const Ogre::Vector3& to, float speed);
    void posePerson(int id, int grip);             //!< 9 hands up, 10 cuffed, 12 cowering, -1 as usual
    Ogre::Vector3 personAt(int id);
    int  personState(int id);                      //!< 0 standing, 1 on the way, 2 there, 3 nowhere left to run
    Ogre::Vector3 findSidewalk(const Ogre::Vector3& near_, float least, float most); //!< y < -900: none
    void scarePeople(const Ogre::Vector3& at, float radius);
    int  personAhead(const Ogre::Vector3& eye, const Ogre::Vector3& dir, float reach, Ogre::Vector3& head);   //!< Rig It: the passer-by you look at
    int  personAnswer(int who, float seconds);
    int  peopleTalk(int n, Ogre::Vector3& head, int& kind, float& left);
    /// Where a shot goes: 0 nothing, 1 ground or wall, 2 truck (id), 3 its wheel (id, part), 4 loose item (id), 5 a person of ours (id), 6 a passer-by
    int  shoot(const Ogre::Vector3& from, const Ogre::Vector3& dir, float range, bool strike, Ogre::Vector3& at, int& id, int& part);
    void personKick(float k);
    /** Rig It: shows or hides an object, and lets you walk through it or not */
    void setObjectState(const Ogre::String& instanceName, bool visible, bool solid);

    /**
    * This destroys an object
    * @param instanceName The unique name that you chose when spawning this object
    * @see spawnObject
    */
    void destroyObject(const Ogre::String& instanceName);

    /**
    * Returns `array<TerrainEditorObjectClassPtr@>` with all static objects on map (from any source).
    */
    AngelScript::CScriptArray* getEditorObjects();

    /**
    * Calculates mouse cursor position on terrain.
    * @param out_pos Calculated position, in meters.
    * @return true if mouse points to the terrain and output coordinates are valid.
    */
    bool getMousePositionOnTerrain(Ogre::Vector3& out_pos);

    /**
    * Returns `array<Ogre::MovableObjects@>` in no particular order.
    */
    AngelScript::CScriptArray* getMousePointedMovableObjects();

    TerrainPtr getTerrain();

    /// @}

    /// @name Character
    /// @{

    Ogre::Vector3 getPersonPosition();

    /// Rig It: seconds since the feet last touched something, 0 = standing
    float getPersonAirTime();
    /// Rig It: how many times the player has jumped so far
    int getPersonJumps();
    /// Rig It: metres per second of the vehicle that struck him since this was asked last, 0 = none did. And whether it threw him off his feet
    float getPersonHit();
    bool isPersonDown();
    /// Rig It: clothes and colours, "piece,rrggbb,rrggbb;..." (see gfx/Person.h)
    void setPersonLook(const std::string& look);
    void setPersonGlow(float glow);
    void setPersonCloseUp(float k);
    void setPersonTool(const std::string& mesh);
    /// Rig It: grip 0 reach, 1 carry, 2 wrench, 3 spray, 4 scrub, 5 torch, 6 pour; hands: 1 left, 2 right, 3 both. Ask again every frame.
    void personHide(bool hidden);
    void personReach(int grip, const Ogre::Vector3& left, const Ogre::Vector3& right, int hands);
    void personTouch(const Ogre::Vector3& target, float seconds);
    int getPersonBoarding();
    /// Rig It: asleep on its back; `feet` and `turn` place the standing figure
    void setPersonLying(bool on, const Ogre::Vector3& feet, const Ogre::Quaternion& turn);
    
    /**
     * sets the character position
     * @param vec position vector on the terrain
     */
    void setPersonPosition(const Ogre::Vector3& vec);

    /**
     * moves the person relative
     * @param vec translation vector
     */
    void movePerson(const Ogre::Vector3& vec);
    void leadPerson(float speed); //!< Rig It: the script moves the person (setPersonPosition), the keys do not, and the feet walk at this speed. Every frame

    /**
     * sets the character rotation
     * @param rot the character rotation
     */
    void setPersonRotation(const Ogre::Radian& rot);

    /**
     * gets the character rotation
     * @return character rotation
     */
    Ogre::Radian getPersonRotation();

    /// @}

    /// @name Actors
    /// @{

    void activateAllVehicles();

    void setTrucksForcedAwake(bool forceActive);

    //anglescript test
    void boostCurrentTruck(float factor);

    /**
     * returns the current selected truck, 0 if in person mode
     * @return reference to Beam object that is currently in use
     */
    ActorPtr getCurrentTruck();

    /**
     * returns a truck by index, get max index by calling getNumTrucks
     * @return reference to Beam object that the selected slot
     */
    ActorPtr getTruckByNum(int num);

    /**
     * returns an array of all currently existing actors.
     * @return `array<BeamClass@>`
     */
    AngelScript::CScriptArray* getAllTrucks();

    /// @name Rig It: vehicles made of parts (see RigItRebuild.cpp)
    /// @{
    ActorPtr                   spawnRig(const std::string& file, const Ogre::Vector3& pos, float yaw_degrees, const std::string& parts);
    ActorPtr                   rebuildRig(int instance_id, const std::string& parts, const std::string& fresh); //!< fresh: node name prefix of the part just fitted, which must not inherit old dents
    /// @}

    /// @name Rig It: loose items (see LooseItem.h)
    /// @{
    void                       defineItem(const std::string& kind, const std::string& mesh, const Ogre::Vector3& size, int shape, float mass); //!< shape: 0 box, 1 upright cylinder, 2 wheel
    LooseItem*                 spawnItem(const std::string& kind, const Ogre::Vector3& on_floor, float yaw_degrees);
    void                       removeItem(int id);
    AngelScript::CScriptArray* getAllItems();
    float nearestLane(Ogre::Vector3 const& at, Ogre::Vector3& where, Ogre::Vector3& dir); //!< Rig It: the closest lane somebody drives on; metres to it, -1 = no roads
    AngelScript::CScriptArray* lanesNear(Ogre::Vector3 const& at, float r); //!< Rig It: pairs of points
    void coverWorld();                                              //!< Rig It: for one picture, a full screen drawing hides the world, so it needn't be drawn
    void setCloseView(bool on);                                     //!< Rig It: in the city the land far out isn't drawn
    bool padOn(); int padPocket(); void padRumble(float strength, float seconds);   //!< Rig It: the controller is in use; the pocket its D-pad points at, -1 = no controller; shake it
    std::string getPace();                                          //!< Rig It: frames per second and where the time goes, parts with | between
    int addUnit(const std::string& model, Ogre::Vector3 const& at, float yaw); //!< Rig It: police, ambulance, firetruck or any car of the traffic, standing there; see gameplay/Traffic.h
    void removeUnit(int id);
    void orderUnit(int id, int what, Ogre::Vector3 const& goal, float mph);
    void pressUnit(int id, int how);
    AngelScript::CScriptArray* roadRoute(Ogre::Vector3 const& from, Ogre::Vector3 const& heading, Ogre::Vector3 const& to); //!< Rig It: see Traffic::Route()
    void muffle(int how, float much);                        //!< Rig It: see SoundManager::SetMuffle()
    void lightUnit(int id, int mode);
    int unitState(int id);
    Ogre::Vector3 unitAt(int id);
    Ogre::Vector3 unitVel(int id);
    bool unitSees(int id, Ogre::Vector3 const& at);
    float speedLimit(Ogre::Vector3 const& at);
    bool sendCar(const std::string& model, Ogre::Vector3 const& at); //!< Rig It: a car of the traffic starts out here
    AngelScript::CScriptArray* getTrafficCars(); //!< Rig It: the other cars on the road
    AngelScript::CScriptArray* ItemsWhere(bool traffic);
    /// @}

    /**
     * returns the current truck number. >=0 when using a truck, -1 when in person mode
     * @return integer truck number
     */
    int getCurrentTruckNumber();

    ActorPtr spawnTruck(Ogre::String& truckName, Ogre::Vector3& pos, Ogre::Vector3& rot);

    void repairVehicle(const Ogre::String& instance, const Ogre::String& box, bool keepPosition);

    void removeVehicle(const Ogre::String& instance, const Ogre::String& box);

    int getNumTrucksByFlag(int flag);

    /**
    * Actors with 'importcommands' flag will remotely respond to command keys
    * when the player is close enough (works both on foot and in vehicles).
    */
    ActorPtr getTruckRemotelyReceivingCommands();

    /**
    * Returns an unused (not reused) ID to use with `MSG_SIM_SPAWN_ACTOR_REQUESTED`; see `game.pushMessage()`.
    */
    ActorInstanceID_t getActorNextInstanceId();

    ///@}

    /// @name FreeForces - see `game.pushMessage()`
    /// @{

    /**
    * Returns an unused (not reused) ID to use with `MSG_SIM_ADD_FREEFORCE_REQUESTED`; see `game.pushMessage()`.
    */
    FreeForceID_t getFreeForceNextId();

    /**
    * Returns an unused (not reused) ID to use with `MSG_SIM_ADD_FREEBEAMGFX_REQUESTED`; see `game.pushMessage()`.
    */
    FreeBeamGfxID_t getFreeBeamGfxNextId();

    ///@}

    /// @name Waypoint AI for Actors; to understand these values, look in TopMenubar UI->VehicleAI tab.
    /// @{

    ActorPtr spawnTruckAI(Ogre::String& truckName, Ogre::Vector3& pos, Ogre::String& truckSectionConfig, std::string& truckSkin, int x);
    AngelScript::CScriptArray* getWaypoints(int x);
    AngelScript::CScriptArray* getWaypointsSpeed();
    void addWaypoint(const Ogre::Vector3& pos);
    int getAIVehicleCount();
    int getAIVehicleDistance();
    int getAIVehiclePositionScheme();
    int getAIVehicleSpeed();
    Ogre::String getAIVehicleName(int x);
    Ogre::String getAIVehicleSectionConfig(int x);
    std::string getAIVehicleSkin(int x);
    int getAIRepeatTimes();
    int getAIMode();
    VehicleAIPtr getCurrentTruckAI();
    VehicleAIPtr getTruckAIByNum(int num);
    // AI: set
    void setAIVehicleCount(int count);
    void setAIVehicleDistance(int dist);
    void setAIVehiclePositionScheme(int scheme);
    void setAIVehicleSpeed(int speed);
    void setAIVehicleName(int x, std::string name);
    void setAIVehicleSectionConfig(int x, std::string config);
    void setAIVehicleSkin(int x, std::string skin);
    void setAIRepeatTimes(int times);
    void setAIMode(int mode);

    ///@}

    /// @name Camera
    /// @{

    /**
     * Sets the camera's position.
     * @param pos The new position of the camera.
     */
    void setCameraPosition(const Ogre::Vector3& pos);

    /**
     * Sets the camera's direction vector.
     * @param vec A vector representing the direction of the vector.
     */
    void setCameraDirection(const Ogre::Vector3& vec);

    /**
     * Sets the camera's orientation.
     * @param vec A vector representing the direction of the vector.
     */
    void setCameraOrientation(const Ogre::Quaternion& q);

    /**
     * Rolls the camera anticlockwise, around its local z axis.
     * @param angle The roll-angle
     */
    void setCameraRoll(float angle);

    /**
     * Rotates the camera anticlockwise around it's local y axis.
     * @param angle The yaw-angle
     */
    void setCameraYaw(float angle);

    /**
     * Pitches the camera up/down anticlockwise around it's local z axis.
     * @param angle The pitch-angle
     */
    void setCameraPitch(float angle);

    /**
      * Retrieves the camera's position.
      * @return The current position of the camera
     */
    Ogre::Vector3 getCameraPosition();

    /**
     * Gets the camera's direction.
     * @return A vector representing the direction of the camera
     */
    Ogre::Vector3 getCameraDirection();

    /**
     * Gets the camera's orientation.
     * @return A quaternion representing the orientation of the camera
     */
    Ogre::Quaternion getCameraOrientation();

    /**
     * Points the camera at a location in worldspace.
     * @remarks
     *      This is a helper method to automatically generate the
     *      direction vector for the camera, based on it's current position
     *      and the supplied look-at point.
     * @param targetPoint A vector specifying the look at point.
    */
    void cameraLookAt(const Ogre::Vector3& targetPoint);

    ///@}

    /// @name Race system
    /// @{

    void stopTimer();
    void startTimer(int id);
    void setTimeDiff(float diff);
    void setBestLapTime(float time);

    ///@}

    /// @name Material helpers
    /// @{

    int setMaterialAmbient(const Ogre::String& materialName, float red, float green, float blue);
    int setMaterialDiffuse(const Ogre::String& materialName, float red, float green, float blue, float alpha);
    int setMaterialSpecular(const Ogre::String& materialName, float red, float green, float blue, float alpha);
    int setMaterialEmissive(const Ogre::String& materialName, float red, float green, float blue);
    int setMaterialTextureName(const Ogre::String& materialName, int techniqueNum, int passNum, int textureUnitNum, const Ogre::String& textureName);
    int setMaterialTextureRotate(const Ogre::String& materialName, int techniqueNum, int passNum, int textureUnitNum, float rotation);
    int setMaterialTextureScroll(const Ogre::String& materialName, int techniqueNum, int passNum, int textureUnitNum, float sx, float sy);
    int setMaterialTextureScale(const Ogre::String& materialName, int techniqueNum, int passNum, int textureUnitNum, float u, float v);

    ///@}

    /// @name Audio
    /// @{

    AngelScript::CScriptArray* getAllSoundScriptTemplates();
    SoundScriptTemplatePtr     getSoundScriptTemplate(const std::string& name);
    AngelScript::CScriptArray* getAllSoundScriptInstances();

    /**
    * @param filename WAV file.
    * @param resource_group_name Leave empty to auto-search all groups (classic behavior).
    */
    SoundPtr                   createSoundFromResource(const std::string& filename, const std::string& resource_group_name);

    SoundScriptInstancePtr     createSoundScriptInstance(const std::string& template_name, int actor_instance_id /*= SoundScriptInstance::ACTOR_ID_UNKNOWN*/);

    /// @}

private:

    bool HaveSimTerrain(const char* func_name); //!< Helper; Check if SimController instance exists, log warning if not.
    bool HavePlayerAvatar(const char* func_name); //!< Helper; Check if local Character instance exists, log warning if not.
    bool HaveMainCamera(const char* func_name); //!< Helper; Check if main camera exists, log warning if not.
    std::string CheckFileAccess(const char* func_name, const std::string& filename, const std::string& resource_group); //!< Extract filename and extension from the input, because OGRE allows absolute paths in resource system.
    int getTextureUnitState(Ogre::TextureUnitState** tu, const Ogre::String materialName, int techniqueNum, int passNum, int textureUnitNum);

    /**
     * writes a message to the games log (RoR.log)
     * @param msg string to log
     */
    void logFormat(const char* fmt, ...);
};

/// @}   //addtogroup Scripting

} // namespace RoR
