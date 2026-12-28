/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: the rooms behind ordinary doors. Nearly every building on the island has them; the file rigit_rooms.bin (tools/interiors) says what is where.
///
/// Nothing of it exists until you come near. Then a building becomes "live": its solid block is swapped for walls with holes in them, and its rooms
/// are modelled the first time somebody can see them. A facade stays the flat picture it is: what is inside is drawn before everything else, and an
/// invisible sheet in front of each opening keeps the facade from covering it. So a room costs nothing unless an open door or a shop window shows it.

#pragma once

#include "Application.h"
#include "ForwardDeclarations.h"

#include <OgreRay.h>
#include <OgreVector2.h>
#include <OgreVector3.h>
#include <array>
#include <map>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

namespace RoR {

class Interiors
{
public:
    enum DoorKind { HOUSE = 1, SHOPFRONT = 2, SLIDE = 3, SWING = 4, ROLL = 5, BARN = 6, WINDOW = 7, STAINED = 8, PORCH = 9 };

    ~Interiors();
    void Load(std::string const& resource_group);
    void Clear();
    void Update(float dt);                                              //!< main thread, vehicles halted
    bool IsLoaded() const { return !m_buildings.empty(); }

    // For the scripts. A door is known by its building * 64 + its number there, a room (one shop, one flat) by its number in the file; -1 = none
    int           NearDoor(Ogre::Vector3 const& at, Ogre::Vector3 const& look) const;       //!< One that is worked by hand, in reach
    bool          IsDoorOpen(int door) const;
    void          SetDoor(int door, bool open);
    Ogre::Vector3 DoorAt(int door) const;
    int           DoorKindOf(int door) const;
    int           RoomAt(Ogre::Vector3 const& at) const;
    int           SeenDoor(Ogre::Vector3 const& person, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir) const; //!< One that is worked by hand, in reach, and the crosshair is on it
    std::string   SeenThing(int room, Ogre::Vector3 const& person, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir, float reach) const; //!< the piece of furniture under the crosshair, "" = none
    int           RoomOf(int door) const;                               //!< the room behind it
    std::string   KindOf(int room) const;
    std::string   NameOf(int room) const;                               //!< What the sign says
    Ogre::Vector3 PointOf(int room, std::string const& what) const;     //!< "clerk", "till", "sleep", "host", "lift", "lease"; zero if there is none
    Ogre::Vector3 PointLook(int room, std::string const& what) const;   //!< Which way somebody there faces
    int           NearRoom(Ogre::Vector3 const& at, float within, std::string const& what) const;   //!< The nearest room that has such a place
    float         BlockSize(int room, int what) const;                  //!< The house above a lobby, see the .cpp
    /// An upper floor: its hallway with every door, and one apartment behind one of them. slot: which one; lie: how many there are along the front, the right, the back and the left; number: of the first door on this floor less one, 0 = penthouses. The apartment's room number, -1 = no; the hallway is the next one
    int           OpenUpstairs(int lobby, std::string const& kind, int variant, int slot, std::array<int, 4> const& lie, float y, int number, bool walk);
    void          LeaveUpstairs();
    // The doors up there: 0.. are apartments, 1000.. elevators
    int           SeenHallDoor(Ogre::Vector3 const& person, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir) const;
    bool          IsHallDoorOpen(int door) const;
    void          SetHallDoor(int door, bool open);
    Ogre::Vector3 HallDoorAt(int door, float in) const;                 //!< `in` metres behind it, less than 0: in front of it; zero if there is no such door
    Ogre::Vector3 HallWay(Ogre::Vector3 const& from, Ogre::Vector3 const& to) const;    //!< Where to walk next on the way there
    int           CountLive() const { return (int)m_live.size(); }

    // For the people of the town: where the doors are, from the file, so also of buildings that sleep; and where guests may sit
    struct Entrance { Ogre::Vector3 at, mid, out; float half; int kind, unit; bool tavern; };       //!< at: the door itself, mid: the middle of the opening, shop window and all
    struct GuestSeat { Ogre::Vector3 at; float yaw; int unit; bool high, tavern; };
    void          Entrances(Ogre::Vector3 const& at, float within, std::vector<Entrance>& out) const;
    void          GuestSeats(std::vector<GuestSeat>& out) const;        //!< taverns, diners and the like that are awake
    bool          IsAwake(int room) const { return room >= 0 && room < (int)m_units.size() && this->Find((int)m_unit_building[room]) != nullptr; }
    bool          IsShown(int room) const;                              //!< somebody can see into it right now

    // Furniture that belongs to the player. In a room that is his, everything that can be carried is what he put there: a list, one piece after another, "sofa x y z yaw;"
    // in the frame of the room (metres, degrees). The rest (stairs, kitchen, bath) stays
    std::string   FurnitureOf(int room) const;                          //!< what stands there while it is nobody's, as such a list
    void          SetFurniture(int room, std::string const& list);
    void          FreeFurniture(int room);                              //!< not his any more
    int           SeenFurniture(int room, Ogre::Vector3 const& person, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir, float reach) const;    //!< which one of his is under the crosshair, -1 = none
    Ogre::Vector3 FurnitureSize(std::string const& piece, bool low) const;      //!< lowest or highest corner; the back of a piece is at z = 0
    bool          FurnitureFits(std::string const& piece, Ogre::Vector3 const& at, float yaw) const;                //!< world
    void          ShowFurniture(std::string const& piece, Ogre::Vector3 const& at, float yaw, int state);           //!< the piece in your hands: 0 none, 1 fits, 2 does not
    std::string   SeenPiece(int room, Ogre::Vector3 const& person, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir, float reach) const;   //!< like SeenThing(), but his own things too, and where it stands: "bed2 x y z yaw" in the frame of the room
    Ogre::Vector3 WallAhead(int room, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir, float reach, Ogre::Vector3& out) const;             //!< where on a wall one looks, and which way that wall faces; zero = none
    Ogre::Vector3 ToRoom(int room, Ogre::Vector3 const& world) const;
    Ogre::Vector3 FromRoom(int room, Ogre::Vector3 const& local) const;
    float         RoomYaw(int room) const;
    int           AddHome(std::string const& kind, Ogre::Vector3 const& at, float yaw);      //!< rooms behind walls that build_homes.py made: the first plan of this kind
    std::string   FurnitureLike(std::string const& kind, int nth) const;        //!< what stands in the nth plan of this kind
    void          SetRoomLight(int room, bool on);
    void          SetCovers(int room, std::string const& list);         //!< new walls and floors, "which wall floor;" for each of its rooms that has some, - = as it was
    float         CeilingAt(int room, Ogre::Vector3 const& world) const;   //!< how high the ceiling over this place is, in the world; 0 = none
    int           PartAt(int room, Ogre::Vector3 const& world) const;   //!< which of its rooms that is, -1 = none
    Ogre::Vector3 SeatAt(Ogre::Vector3 const& person, Ogre::Vector3 const& eye, Ogre::Vector3 const& dir, float reach, Ogre::Vector3& look) const;       //!< a place to sit under the crosshair and which way one looks from there; zero = none

private:
    typedef std::array<Ogre::int16, 6> Box16;
    struct Colour   { float r, g, b; bool glow; int tex; };
    struct Surface  { Ogre::Vector3 a, b; int pattern, tex; };
    struct Seat     { Ogre::Vector3 at; int turn; };
    struct PieceQuad{ Ogre::uint8 colour; std::array<Ogre::int16, 12> p; };
    struct Piece    { std::vector<PieceQuad> q; std::vector<Box16> hit; std::string name; Ogre::AxisAlignedBox size; bool moves; std::vector<Seat> seats; };
    struct Rect     { Ogre::uint8 way, surface; std::array<Ogre::int16, 5> v; };
    struct Prop     { Ogre::uint8 piece, turn; Ogre::int16 x, z, y; };
    struct Opening  { Ogre::uint8 kind, side, var; Ogre::int16 c, w, y0, y1, plane, inner; };
    struct Point    { Ogre::uint8 what, turn; Ogre::int16 x, z, y; };
    struct Plan     { Ogre::uint8 kind; std::vector<Rect> q; std::vector<Box16> box; std::vector<Prop> props; std::vector<std::array<Ogre::int16, 3>> lamps; std::vector<Opening> open; std::vector<Point> pts; std::vector<std::array<Ogre::int16, 6>> rooms; /* x0 x1 z0 z1, how high, its floor */ };
    struct Unit     { Ogre::uint16 plan, name; float x, y, z; };
    struct Building { Ogre::Vector3 at; Ogre::Vector2 ex; Ogre::uint32 first; Ogre::uint8 count; std::vector<Ogre::Vector2> solids; std::vector<Box16> rest; };
    struct Door
    {
        int unit = 0; Opening o; float pos = 0.f; bool open = false, by_hand = false; int box = -1;
        Ogre::Vector3 at, out;                                          //!< middle of the sill, on the outside of the wall; pointing out (world)
        Ogre::ManualObject* hole = nullptr; Ogre::SceneNode* leaf[2] = { nullptr, nullptr }; Ogre::ManualObject* mesh[2] = { nullptr, nullptr };
        bool sees = false;                                              //!< somebody could look in through it right now
    };
    struct Placed   { int piece; Ogre::Vector3 at; float yaw; };
    struct LiveUnit { Ogre::ManualObject* own = nullptr; int unit = 0; Ogre::SceneNode* node = nullptr; Ogre::ManualObject* room = nullptr; Ogre::ManualObject* glass = nullptr; bool built = false, shown = false, has_porch = false; Opening porch; Ogre::ManualObject* hole = nullptr; };
    struct Live     { int building = -1; Ogre::SceneNode* root = nullptr; std::vector<LiveUnit> units; std::vector<Door> doors; std::vector<int> solids, walls; bool open = false; Ogre::ManualObject* steps = nullptr; std::vector<Box16> step_boxes; float d = 0.f; };

    Ogre::Vector3 World(Building const& b, float x, float y, float z) const { return Ogre::Vector3(b.at.x + x * b.ex.x - z * b.ex.y, b.at.y + y, b.at.z + x * b.ex.y + z * b.ex.x); }
    Ogre::Vector3 Local(Building const& b, Ogre::Vector3 const& w) const { const float dx = w.x - b.at.x, dz = w.z - b.at.z; return Ogre::Vector3(dx * b.ex.x + dz * b.ex.y, w.y - b.at.y, -dx * b.ex.y + dz * b.ex.x); }
    float         YawOf(Building const& b) const { return std::atan2(-b.ex.y, b.ex.x); }
    bool          Inside(Building const& b, Unit const& u, Ogre::Vector3 const& local, float margin) const;
    void          Wake(int building);
    void          Sleep(Live& l);
    void          Open(Live& l, bool on);                               //!< The solid block, or walls with doors in them
    void          Model(Live& l, LiveUnit& u);
    void          ModelRoom(Live& l, LiveUnit& u);
    void          ModelOwn(LiveUnit& u);
    void          OwnBoxes(int unit);
    std::vector<std::vector<Ogre::Vector3>> LampsOf(int unit) const;
    static int    RoomIn(Plan const& p, float x, float y, float z);
    int           PieceOf(std::string const& name) const;
    float         HitPiece(Piece const& p, Ogre::Ray const& ray) const;
    std::string   ListOf(Plan const& p) const;
    void          ModelDoors(Live& l, LiveUnit& u);
    void          Steps(Live& l, Door const& d);
    float         Ground(Ogre::Vector3 const& at, float below) const;
    void          MoveDoor(Live& l, Door& d);
    int           AddBox(Building const& b, float x0, float x1, float y0, float y1, float z0, float z1);
    int           SolidAt(Ogre::Vector2 const& at);
    Live*         Find(int building);
    Live const*   Find(int building) const { return const_cast<Interiors*>(this)->Find(building); }
    Door const*   FindDoor(int door) const;

    std::vector<Colour>      m_colours;
    std::vector<Surface>     m_surfaces;
    std::vector<Piece>       m_pieces;
    std::vector<std::string> m_kinds, m_names;
    std::vector<Plan>        m_plans;
    std::vector<Building>    m_buildings;
    std::vector<Unit>        m_units;
    std::vector<Ogre::uint32> m_unit_building;
    std::unordered_map<int, std::vector<Ogre::uint32>> m_grid;
    std::unordered_map<Ogre::int64, int> m_solids;                      //!< where a collision box has its middle -> its number
    std::vector<std::unique_ptr<Live>> m_live;
    std::unordered_map<int, std::vector<int>> m_walls;                  //!< building -> collision boxes it already has, switched off while it sleeps
    std::unordered_map<int, std::vector<Placed>> m_own;                 //!< room -> what the player has put there
    std::unordered_map<int, std::vector<int>> m_own_boxes;              //!< its collision boxes
    std::map<std::string, std::vector<int>> m_prop_boxes, m_box_pool;   //!< boxes of the things a room came with that can be carried; every box that was ever made for a piece at some place
    std::string              PropKey(int unit) const;
    std::unordered_map<int, std::map<int, std::array<int, 2>>> m_covers; //!< room -> which of its rooms -> wall and floor, -1 = as it was
    std::vector<std::string> m_surface_names;
    std::unordered_map<int, bool> m_homes, m_dark;                      //!< buildings made by AddHome(); rooms with the lights off
    std::string              m_show; int m_show_state = 0; Ogre::SceneNode* m_show_node = nullptr; Ogre::ManualObject* m_show_mesh = nullptr;
    int                      m_up = -1, m_hollow = -1;                  //!< the building that holds the apartment upstairs, and the house it is in
    struct HallDoor { int id = 0; float x = 0.f, z = 0.f, dx = 0.f, dz = 1.f, pos = 0.f; bool open = false, slides = false; int box = -1; Ogre::SceneNode* leaf[2] = { nullptr, nullptr }; Ogre::ManualObject* mesh[2] = { nullptr, nullptr }; };       // x, z: middle of the sill, dx, dz: the way in (frame of the building m_up)
    struct HallRoom { float x0, x1, z0, z1; };
    std::vector<HallDoor>    m_hall;
    std::vector<HallRoom>    m_hall_rooms;
    std::map<std::string, std::vector<int>> m_up_walls;                 //!< boxes of the floors somebody has been to
    std::string              m_up_key;
    void                     Hallway(Plan& p, std::vector<Box16>& rest, float x0, float x1, float z0, float z1, float px, float pz, float ix, float iz, int side, int slot, std::array<int, 4> const& lie, Plan const& flat_, uint32_t seed, bool walk);
    void                     ModelHall(Live& l, LiveUnit& u, int slot, int number, Ogre::uint32 seed);
    bool                     Block(int room, float& x0, float& x1, float& z0, float& z1, float& top) const;
    float                    m_look_t = 0.f, m_near_t = 0.f, m_took = 0.f, m_model_ms = 0.f; int m_named = 0, m_modelled = 0;
};

} // namespace RoR
