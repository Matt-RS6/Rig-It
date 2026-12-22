/*
    This source file is part of Rig It, a game based on Rigs of Rods.
    License: GPL-3.0-or-later.
*/

/// @file
/// @brief Rig It: decals on painted panels (stripes, lettering, logos).
///
/// How it works, and why this way.
/// The truck's own texture is a palette of 16 plain colours, so nothing can be painted into it. A picture per truck,
/// laid over a second set of texture coordinates, would need a 4096 pixel texture for every painted truck to look
/// sharp from one step away, and shaders for two render systems. So a decal is a piece of film instead, like a real
/// one: it is projected onto the panels in the truck's rest shape (from the left, right, top, front or rear) and cut
/// to the painted triangles it covers. What is left is a thin mesh whose corners are remembered as a share of the
/// panel's own three corners. Every frame it is laid over the panel again, so it bends, swings and dents with it.
///  - Works on any mesh that uses the two paint swatches, no matter who made it or when: no work per part.
///  - A part taken off keeps its share of the film: loose items use the same cut, only without the bending.
///  - Sharp: all pictures come from one shared sheet (rigit_decals.dds) at a millimetre or two per pixel.
///  - Cheap: one extra draw call for a panel that has decals, a few hundred triangles for a fully lettered truck,
///    no texture per truck, plain fixed function drawing that works with OpenGL and Direct3D alike.
///  - Small to save: a decal is a line of text, not a picture.

#pragma once

#include <OgreSimpleRenderable.h>
#include <OgreMesh.h>
#include <memory>
#include <string>
#include <vector>

namespace RoR {

/// Which side of the truck a decal is projected from. On each one, `a` runs to the right and `b` up as you look at it.
enum DecalFace { DECAL_LEFT = 0, DECAL_RIGHT, DECAL_TOP, DECAL_FRONT, DECAL_REAR, DECAL_FACES };

/// One picture from the sheet: a parallelogram on one side of the truck
struct DecalQuad
{
    int               face = 0;
    Ogre::Vector2     at, u, v;                //!< middle, and from there to the right edge and the top edge; metres
    float             uv[4] = { 0, 0, 1, 1 };  //!< left, top, right, bottom on the sheet
    Ogre::ColourValue colour;
    float             near_ = 1e9f, far_ = -1e9f; //!< only what lies between these depths (outwards from the truck's middle) gets it
};

/// The painted triangles of a mesh, and from which sides each can be seen. Made once per mesh.
class PaintPanel
{
public:
    struct Tri { int v[3]; Ogre::Vector3 normal; unsigned char seen; bool lower; };

    static std::shared_ptr<const PaintPanel> Get(std::string const& mesh, std::string const& resource_group);

    std::vector<Ogre::Vector3> pos, normals;   //!< all vertices, shared ones first, then submesh by submesh, as in FlexBody
    std::vector<Tri>           tris;
    std::vector<int>           all;            //!< every triangle, painted or not, three numbers each
    std::vector<int>           painted;        //!< for each of those: which of `tris`, or -1
    float                      radius = 0.f;

private:
    void                       FindVisible();
};

/// The film on one panel
class DecalSkin : public Ogre::SimpleRenderable
{
public:
    DecalSkin(std::shared_ptr<const PaintPanel> panel, std::vector<DecalQuad> const& quads, Ogre::Vector3 const& to_truck, float dirt);
    ~DecalSkin();

    bool               IsEmpty() const { return m_corners.empty(); }
    void               Follow(Ogre::Vector3 const* pos, Ogre::Vector3 const* normals); //!< any thread; null = rest shape
    void               Upload();                                                        //!< main thread
    void               SetDirt(float dirt);

    Ogre::Real         getBoundingRadius() const override { return m_panel->radius; }
    Ogre::Real         getSquaredViewDepth(Ogre::Camera const* cam) const override;

    static Ogre::MaterialPtr GetMaterial();

private:
    struct Corner { int v[3]; float w[3]; Ogre::ColourValue colour; float u, t; bool lower; };

    std::shared_ptr<const PaintPanel> m_panel;
    std::vector<Corner>  m_corners;
    std::vector<float>   m_live;               //!< position and normal, 6 numbers per corner
    float                m_dirt = -1.f;
    Ogre::HardwareVertexBufferSharedPtr m_shape_buf, m_look_buf;
};

/// What the mouse is pointing at
struct DecalHit
{
    int           face = -1;                   //!< -1: nothing painted there
    Ogre::Vector3 at, normal;                  //!< on the truck in its rest shape
    float         distance = 1e9f;
};

/// What a ray meets first, on a panel in its present (bent) shape. Improves on `best`; glass, trim and hidden faces count as
/// nothing painted, so you can't point through a window at the far door.
void PickPanel(PaintPanel const& panel, Ogre::Vector3 const* pos, Ogre::Vector3 const& centre, Ogre::Vector3 const& to_truck,
               Ogre::Vector3 const& from, Ogre::Vector3 const& dir, DecalHit& best);

const int DECAL_QUAD_FLOATS = 16;              //!< face, at 2, u 2, v 2, uv 4, colour 3, far, near
std::vector<DecalQuad> DecalQuadsFromNumbers(std::vector<float> const& n);

} // namespace RoR
