/// \title TOW ROPE
/// \brief Two-player tow rope, loaded automatically. The window shows up when you park near another truck.
/// Written for Rigs of Rods 2026.01. License: GPL-3.0-or-later.
///
/// How it works: in multiplayer your PC simulates only your own truck. The other one is a delayed
/// replay, so the two PCs never agree on exactly where both trucks are. If each worked out the rope
/// tension alone, they'd get different answers. Instead:
///   1. The TOWED truck's PC works out the tension and pulls its own truck.
///   2. It sends that number to the TOWING truck's PC, which applies it there.
/// No server mod is needed. The number travels in the ten custom light switches, which the game
/// already syncs (trucks that have custom lights will flicker). Hazards mean "I'm hooked".

#include "imgui_utils.as"

// ---- Settings (Max pull must match on both PCs, the rest only matter on the towed truck) ----
float cfgStiffness = 25000.f;  // N per metre of stretch
float cfgDamping   = 6000.f;   // N per m/s of separation speed
float cfgMaxPull   = 60000.f;  // N, hard limit
float cfgLag       = 0.20f;    // s, how far ahead to predict the other truck (measured when hooking up)

const float HOOK_RANGE   = 10.f;  // m, between the two closest points
const float HOOK_SPEED   = 1.f;   // m/s, both trucks must be slower than this
const float MIN_ROPE     = 3.f;   // m
const float SNAP_STRETCH = 6.f;   // m, rope lets go beyond this
const float RAMP_TIME    = 1.f;   // s, eases tension in after hooking
const uint  SPREAD_NODES = 4;     // pull on several nodes so one bumper node isn't ripped off
const int   DATA_BITS    = 9;     // custom lights 0-8 carry the tension
const int   ROLE_BIT     = 9;     // custom light 9 is on for the towing truck
const float DATA_MAX     = 511.f; // biggest number that fits in 9 bits
const int   PINGS        = 8;     // delay measurements per hook-up
const float PING_TIMEOUT = 12.f;  // s, then keep the default lag
const float SEND_WAIT    = 0.06f; // s, average wait for the game's next 0.1 s update, plus a frame
const float BLEND_TIME   = 0.5f;  // s, towing side: trust its own estimate for quick changes only

enum RopeState { ROPE_IDLE, ROPE_WAITING, ROPE_MEASURING, ROPE_HOOKED }

RopeState state = ROPE_IDLE;
int  myId = -1;
int  otherId = -1;
bool solo = false;                // other truck is simulated on this PC too
bool towing = false;              // true = I'm pulling, false = I'm being towed
array<bool> savedLights(10);      // custom lights as they were before hooking
bool pingBit = false;
int   pingCount = 0;
float pingTime = 0.f, pingSum = 0.f, measureTime = 0.f;
float slowLocal = 0.f, smoothSent = 0.f;
int  myNode = -1;
int  otherNode = -1;
array<int> myForces, myNodes;
array<int> otherForces, otherNodes;
float ropeLength = 0.f;
float hookedTime = 0.f;
float tension = 0.f, peakTension = 0.f, stretch = 0.f, peakStretch = 0.f;
string note = "";
bool windowOpen = true;
bool truckNear = false;       // another truck is close enough to bother showing the window
bool hidden = false;          // player closed the window; comes back at the next truck
float scanTimer = 0.f;

// Rig It: parts, crates and lifts are "trucks" to the engine too; only real vehicles can be towed
bool canTow(BeamClass@ t) { return t.getTruckFileName().findFirst(".load") < 0 && t.getTruckFileName().findFirst("rigit_lift") < 0 && t.getTruckFileName().findFirst("rigit_haul_") < 0 && t.getTruckFileName().findFirst("rigit_bike_") < 0; }
bool story = false, gDown = false;

void main()
{
}

void frameStep(float dt)
{
    scanTimer -= dt;
    if (scanTimer <= 0.f)
    {
        scanTimer = 0.5f;
        truckNear = isTruckNear();
        CVarClass@ sv = console.cVarFind("rigit_story"); story = @sv != null && sv.getBool();
        if (!truckNear) hidden = false;
    }
    updateRope(dt);
    bool g = inputs.isKeyDown(KC_G) && @game.getCurrentTruck() != null;      // G: hook up as the towing truck, or unhook
    if (g && !gDown && (truckNear || state != ROPE_IDLE)) { if (state == ROPE_IDLE) tryHook(true); else unhook("Unhooked."); }
    gDown = g;
    CVarClass@ sc = console.cVarFind("rigit_screen"); if (@sc != null && sc.getBool()) return;      // the map or the computer is open
    if (story) { if (state != ROPE_IDLE || truckNear) drawStoryPanel(); return; }
    if (state == ROPE_IDLE && (!truckNear || hidden)) return;
    drawWindow();
    if (!windowOpen)
    {
        unhook("");
        windowOpen = true;
        hidden = true;
    }
}

bool isTruckNear()
{
    BeamClass@ me = game.getCurrentTruck();
    if (@me == null || me.isBike() || me.getHookedActor(-6) >= 0 || me.getHookedActor(-7) >= 0) return false;      // tow bar or fifth wheel already has something
    array<BeamClass@>@ all = game.getAllTrucks();
    for (uint i = 0; i < all.length(); i++)
    {
        if (all[i].getInstanceId() != me.getInstanceId() && canTow(all[i])
            && all[i].getVehiclePosition().distance(me.getVehiclePosition()) < 20.f) return true;
    }
    return false;
}

// ---------------------------------------------------------------- finding things

BeamClass@ findTruck(int id)
{
    array<BeamClass@>@ all = game.getAllTrucks();
    for (uint i = 0; i < all.length(); i++)
    {
        if (all[i].getInstanceId() == id) return all[i];
    }
    return null;
}

bool isWheelNode(BeamClass@ t, int n)
{
    return t.isNodeWheelRim(n) || t.isNodeWheelTire(n);
}

// Closest pair of body nodes. Wheel nodes are skipped: the network doesn't send their speed.
float closestNodes(BeamClass@ a, BeamClass@ b, int &out na, int &out nb)
{
    na = -1; nb = -1;
    float best = 1e9f;
    array<vector3> bp;
    array<int> bi;
    for (int j = 0; j < b.getNodeCount(); j++)
    {
        if (isWheelNode(b, j)) continue;
        bp.insertLast(b.getNodePosition(j));
        bi.insertLast(j);
    }
    for (int i = 0; i < a.getNodeCount(); i++)
    {
        if (isWheelNode(a, i)) continue;
        vector3 p = a.getNodePosition(i);
        for (uint j = 0; j < bp.length(); j++)
        {
            float d = p.squaredDistance(bp[j]);
            if (d < best) { best = d; na = i; nb = bi[j]; }
        }
    }
    return sqrt(best);
}

array<int>@ nodesAround(BeamClass@ t, int center)
{
    array<int> found = { center };
    vector3 c = t.getNodePosition(center);
    while (found.length() < SPREAD_NODES)
    {
        int bestN = -1;
        float best = 1e9f;
        for (int i = 0; i < t.getNodeCount(); i++)
        {
            if (isWheelNode(t, i) || found.find(i) >= 0) continue;
            float d = c.squaredDistance(t.getNodePosition(i));
            if (d < best) { best = d; bestN = i; }
        }
        if (bestN < 0) break;
        found.insertLast(bestN);
    }
    return found;
}

// ---------------------------------------------------------------- hooking

void tryHook(bool iAmTowing)
{
    towing = iAmTowing;
    BeamClass@ me = game.getCurrentTruck();
    if (@me == null) { note = "Get in a truck first."; return; }

    array<BeamClass@>@ all = game.getAllTrucks();
    float best = 1e9f;
    BeamClass@ other = null;
    for (uint i = 0; i < all.length(); i++)
    {
        if (all[i].getInstanceId() == me.getInstanceId() || !canTow(all[i])) continue;
        float centers = all[i].getVehiclePosition().distance(me.getVehiclePosition());
        if (centers > 40.f) continue; // skip the slow node search for far trucks
        int na, nb;
        float d = closestNodes(me, all[i], na, nb);
        if (d < best && na >= 0 && nb >= 0)
        {
            best = d; @other = all[i]; myNode = na; otherNode = nb;
        }
    }
    if (@other == null || best > HOOK_RANGE) { note = "No truck within 10 m."; return; }

    myId = me.getInstanceId();
    otherId = other.getInstanceId();
    solo = (other.getTruckState() != TS_NETWORKED);
    if (!solo)
    {
        for (int i = 0; i < 10; i++) savedLights[i] = me.getCustomLightVisible(i);
        sendNumber(me, 0);
        me.setCustomLightVisible(ROLE_BIT, towing);
        me.setBlinkType(BLINK_WARN);
        state = ROPE_WAITING;
        note = "Waiting for the other player to hook up.";
        return;
    }
    startPulling(me, other);
}

void startPulling(BeamClass@ me, BeamClass@ other)
{
    // Measured again here, while both trucks are parked, so both players get the same answer.
    float d = closestNodes(me, other, myNode, otherNode);
    if (myNode < 0 || otherNode < 0 || d > HOOK_RANGE) { unhook("Too far apart."); return; }
    if (me.getNodeVelocity(myNode).length() > HOOK_SPEED || other.getNodeVelocity(otherNode).length() > HOOK_SPEED)
    {
        note = "Both trucks must be stopped.";
        if (solo) state = ROPE_IDLE;
        return; // in multiplayer: keep waiting
    }
    ropeLength = ceil(d * 2.f) / 2.f; // round up to 0.5 m
    if (ropeLength < MIN_ROPE) ropeLength = MIN_ROPE;

    // In gear, the game holds a stopped truck with its brakes. Neutral lets it roll.
    if (solo) shiftToNeutral(other);
    else if (!towing) shiftToNeutral(me);

    myNodes = nodesAround(me, myNode);
    addForces(myId, myNodes, myForces);
    if (solo)
    {
        otherNodes = nodesAround(other, otherNode);
        addForces(otherId, otherNodes, otherForces);
    }
    hookedTime = 0.f; tension = 0.f; peakTension = 0.f; stretch = 0.f; peakStretch = 0.f;
    slowLocal = 0.f; smoothSent = 0.f;
    pingBit = false; pingCount = 0; pingTime = 0.f; pingSum = 0.f; measureTime = 0.f;
    state = (solo || towing) ? ROPE_HOOKED : ROPE_MEASURING;
    note = "";
}

void shiftToNeutral(BeamClass@ t)
{
    EngineClass@ engine = t.getEngine();
    if (@engine != null) engine.autoShiftSet(AUTOSWITCH_NEUTRAL);
}

void unhook(string why)
{
    removeForces(myForces);
    removeForces(otherForces);
    if (state != ROPE_IDLE && !solo)
    {
        BeamClass@ me = findTruck(myId);
        if (@me != null)
        {
            me.setBlinkType(BLINK_NONE);
            for (int i = 0; i < 10; i++) me.setCustomLightVisible(i, savedLights[i]);
        }
    }
    state = ROPE_IDLE;
    tension = 0.f;
    note = why;
}

// ---------------------------------------------------------------- talking through light switches

void sendNumber(BeamClass@ me, int value)
{
    for (int i = 0; i < DATA_BITS; i++) me.setCustomLightVisible(i, (value & (1 << i)) != 0);
}

int readNumber(BeamClass@ other)
{
    int value = 0;
    for (int i = 0; i < DATA_BITS; i++)
    {
        if (other.getCustomLightVisible(i)) value |= (1 << i);
    }
    return value;
}

// Towed side: flip a switch, time how long the towing side takes to copy it, repeat.
void measureDelay(BeamClass@ me, BeamClass@ other, float dt)
{
    measureTime += dt;
    pingTime += dt;
    if (other.getCustomLightVisible(0) == pingBit)
    {
        if (pingCount > 0) pingSum += pingTime; // the first one only syncs both sides
        pingCount++;
        pingTime = 0.f;
        pingBit = !pingBit;
    }
    if (pingCount > PINGS)
    {
        cfgLag = pingSum / PINGS * 0.5f - SEND_WAIT;
        if (cfgLag < 0.05f) cfgLag = 0.05f;
        if (cfgLag > 0.5f) cfgLag = 0.5f;
    }
    if (pingCount > PINGS || measureTime > PING_TIMEOUT)
    {
        pingBit = false;
        state = ROPE_HOOKED;
        hookedTime = 0.f;
    }
    sendNumber(me, pingBit ? 1 : 0);
}

// ---------------------------------------------------------------- rope physics

void updateRope(float dt)
{
    if (state == ROPE_IDLE) return;

    BeamClass@ me = findTruck(myId);
    BeamClass@ other = findTruck(otherId);
    if (@me == null || @other == null)
    {
        // The game drops forces by itself when a truck is removed, so only forget the dead ones.
        if (@me == null) myForces.resize(0);
        if (@me == null || @other == null) otherForces.resize(0);
        unhook("A truck was removed.");
        return;
    }

    if (!solo)
    {
        if (me.getBlinkType() != BLINK_WARN) { unhook("You switched off your hazards."); return; }
        bool partnerReady = (other.getBlinkType() == BLINK_WARN);
        if (state == ROPE_WAITING)
        {
            if (!partnerReady) return;
            if (other.getCustomLightVisible(ROLE_BIT) == towing)
            {
                note = towing ? "You both picked 'I'm towing'." : "You both picked 'Tow me'.";
                return;
            }
            startPulling(me, other);
            return;
        }
        if (!partnerReady) { unhook("The other player unhooked."); return; }
        if (state == ROPE_MEASURING) { measureDelay(me, other, dt); return; }
    }

    hookedTime += dt;
    float lag = solo ? 0.f : cfgLag;
    vector3 otherVel = other.getNodeVelocity(otherNode);
    vector3 toOther = (other.getNodePosition(otherNode) + otherVel * lag) - me.getNodePosition(myNode);
    float d = toOther.normalise(); // returns the old length
    stretch = d - ropeLength;
    if (stretch > SNAP_STRETCH && (solo || !towing)) { unhook("The rope snapped."); return; }

    float t = 0.f;
    if (stretch > 0.f)
    {
        float separating = (otherVel - me.getNodeVelocity(myNode)).dotProduct(toOther);
        t = cfgStiffness * stretch + cfgDamping * separating;
        if (t < 0.f) t = 0.f;           // ropes don't push
        if (t > cfgMaxPull) t = cfgMaxPull;
        if (hookedTime < RAMP_TIME) t *= hookedTime / RAMP_TIME;
    }
    if (!solo && towing)
    {
        // The towed side's number is right but late. My own is instant but drifts. Blend them:
        // its value for the steady pull, mine for sudden changes.
        float sent = float(readNumber(other)) / DATA_MAX * cfgMaxPull;
        smoothSent += (sent - smoothSent) * smoothing(dt, 0.05f);
        slowLocal  += (t - slowLocal) * smoothing(dt, BLEND_TIME);
        t = smoothSent + (t - slowLocal);
        if (t < 0.f) t = 0.f;
        if (t > cfgMaxPull) t = cfgMaxPull;
        me.setCustomLightVisible(0, other.getCustomLightVisible(0)); // echo for measureDelay()
    }
    else if (!solo)
    {
        sendNumber(me, int(t / cfgMaxPull * DATA_MAX + 0.5f));
    }
    tension = t;
    if (tension > peakTension) peakTension = tension;
    if (stretch > peakStretch) peakStretch = stretch;

    setForces(myId, myNodes, myForces, t, toOther);
    if (solo)
    {
        if (t > 0.f && other.getTruckState() == TS_SLEEPING) game.activateAllVehicles();
        setForces(otherId, otherNodes, otherForces, t, toOther * -1.f);
    }
}

float smoothing(float dt, float time)
{
    float k = dt / time;
    return k > 1.f ? 1.f : k;
}

void pushForce(MsgType what, int id, int truckId, int node, float newtons, vector3 dir)
{
    game.pushMessage(what, {
        {'id', id},
        {'type', FREEFORCETYPE_CONSTANT},
        {'force_magnitude', newtons},
        {'base_actor', truckId},
        {'base_node', node},
        {'force_const_direction', dir}
    });
}

void addForces(int truckId, array<int>@ nodes, array<int>@ ids)
{
    ids.resize(0);
    for (uint i = 0; i < nodes.length(); i++)
    {
        int id = game.getFreeForceNextId();
        ids.insertLast(id);
        pushForce(MSG_SIM_ADD_FREEFORCE_REQUESTED, id, truckId, nodes[i], 0.f, vector3(0, 0, 0));
    }
}

void setForces(int truckId, array<int>@ nodes, array<int>@ ids, float newtons, vector3 dir)
{
    for (uint i = 0; i < ids.length(); i++)
    {
        pushForce(MSG_SIM_MODIFY_FREEFORCE_REQUESTED, ids[i], truckId, nodes[i], newtons / ids.length(), dir);
    }
}

void removeForces(array<int>@ ids)
{
    for (uint i = 0; i < ids.length(); i++)
    {
        game.pushMessage(MSG_SIM_REMOVE_FREEFORCE_REQUESTED, { {'id', ids[i]} });
    }
    ids.resize(0);
}

// ---------------------------------------------------------------- window and rope drawing

void drawWindow()
{
    if (ImGui::Begin("Tow rope", windowOpen, 0))
    {
        if (state == ROPE_IDLE)
        {
            ImGui::Text("Park within 30 feet of another truck.");
            if (ImGui::Button("I'm towing")) tryHook(true);
            ImGui::SameLine();
            if (ImGui::Button("Tow me")) tryHook(false);
        }
        else
        {
            string label = "Hooked: you're being towed. Parking brake off!";
            if (state == ROPE_WAITING) label = "Waiting for partner...";
            else if (state == ROPE_MEASURING) label = "Measuring delay, stay parked (" + pingCount + "/" + PINGS + ")";
            else if (solo) label = "Hooked (solo test). Release the other truck's parking brake first!";
            else if (towing) label = "Hooked: you're towing";
            ImGui::Text(label);
            if (ImGui::Button("Unhook")) unhook("Unhooked.");
        }
        if (note != "") ImGui::Text(note);

        ImGui::Separator();
        ImGui::Text("Rope: " + formatFloat(ropeLength * 3.281f, "", 0, 0) + " ft, stretch " + formatFloat(stretch * 39.37f, "", 0, 0) + " in, lag " + formatFloat(cfgLag, "", 0, 2) + " s");
        ImGui::Text("Pull: " + formatFloat(tension * 0.2248f, "", 0, 0) + " lb");
        ImGui::Text("Peak: " + formatFloat(peakTension * 0.2248f, "", 0, 0) + " lb, " + formatFloat(peakStretch * 39.37f, "", 0, 0) + " in");

        if (ImGui::CollapsingHeader("Settings"))
        {
            ImGui::SliderFloat("Stiffness", cfgStiffness, 5000.f, 60000.f);
            ImGui::SliderFloat("Damping", cfgDamping, 0.f, 15000.f);
            ImGui::SliderFloat("Max pull", cfgMaxPull, 10000.f, 150000.f);
            ImGui::SliderFloat("Lag guess (s)", cfgLag, 0.f, 0.5f);
        }
    }
    ImGui::End();

    if (state == ROPE_HOOKED) drawRope();
}

void drawStoryPanel()
{
    vector2 ds = game.getDisplaySize();
    ImGui::SetNextWindowPos(vector2(ds.x * 0.5f, ds.y * 0.72f), 0, vector2(0.5f, 1.f));
    bool open = true;
    if (ImGui::Begin("rigit_tow", open, 1|2|4|8|32|64|256))
    {
        ImGui::SetWindowFontScale(1.2f);
        if (state == ROPE_IDLE) ImGui::Text("G: hook up the tow rope");
        else ImGui::Text("Tow rope " + formatFloat(tension * 0.2248f, "", 0, 0) + " lb    G: unhook");
        if (note != "") ImGui::Text(note);
    }
    ImGui::End();
    if (state == ROPE_HOOKED) drawRope();
}

void drawRope()
{
    BeamClass@ me = findTruck(myId);
    BeamClass@ other = findTruck(otherId);
    if (@me == null || @other == null) return;
    vector2 a, b;
    if (!game.getScreenPosFromWorldPos(me.getNodePosition(myNode), a)) return;
    if (!game.getScreenPosFromWorldPos(other.getNodePosition(otherNode), b)) return;
    float load = tension / cfgMaxPull;
    ImDrawList@ dl = imgui_utils::ImGetDummyFullscreenWindow("towRope");
    dl.AddLine(a, b, color(1.f, 1.f - load, 0.2f, 1.f), 4.f);
}
