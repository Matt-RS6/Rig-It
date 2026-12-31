// Rig It: 2-post lift. At the control box tap E to raise, Q to lower; tap again to stop. Included by rigit_game.as.
#include "rigit_lift_nodes.as"   // generated node numbers (rigit/tools/export_lift.py)

const int CMD_UP = 1, CMD_DOWN = 2;
int liftId = -1; int liftGoing = 0; float hookTimer = 0.f; bool qDown = false;
vector3 gLift = G_LIFT;          // where the lift stands on this map
float gYaw = GARAGE_YAW;

bool isLift(BeamClass@ t) { return isKind(t, "rigit_lift"); }
BeamClass@ theLift()
{
    BeamClass@ l = actorById(liftId); if (@l != null) return l;
    for (uint i = 0; i < actors.length(); i++) if (isLift(actors[i]) && !isPostLift(actors[i].getInstanceId()) && flat(actors[i].getPosition(), gLift) < 8.f) { liftId = actors[i].getInstanceId(); return actors[i]; }
    return null;
}
float liftHeight(BeamClass@ l) { float h = l.getNodePosition(CARRIAGE_HI).y - l.getNodePosition(RAIL_BOTTOM).y - REST_GAP; return h < 0.f ? 0.f : h; }
/// Wheels off the ground on the pads: nobody climbs in, and nobody drives off two metres of nothing
bool upOnLift(BeamClass@ t) { if (upOnPostLift(t)) return true; if (!shopMine()) return false; BeamClass@ l = theLift(); return @l != null && @t != null && flat(t.getVehiclePosition(), gLift) < 3.5f && liftHeight(l) > 0.15f; }
float liftSince = 0; // when it was switched
/// What stands on the raised lift hangs on all four pads, whatever happened to it: a part changed, a friend took over, the game was loaded.
/// Without them it only lies on the plates, and every nudge turns it a little further until it slides off.
float holdTick = 0.f;
void calmOn(vector3 at) { for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i]) && flat(actors[i].getVehiclePosition(), at) < 3.5f && above(actors[i].getVehiclePosition()) > 0.4f) actors[i].setCalm(14.f, 0.5f); }
void holdOnPads(BeamClass@ l, float h, float dt)
{
    holdTick -= dt; if (holdTick > 0.f || h < 0.24f + rideOnLift() + 0.05f) return; holdTick = 0.1f; calmOn(gLift); if (coopOn && !game.coopIsMine(2)) return;
    for (uint i = 0; i < actors.length(); i++) if (hasFrame(actors[i]) && flat(actors[i].getVehiclePosition(), gLift) < 3.5f && above(actors[i].getVehiclePosition()) > 0.4f) { l.setHookGroupLocked(PAD_HOOK_GROUP, true); return; }
}
void runLift(BeamClass@ l, int dir)
{
    if (dir != liftGoing) { liftSince = now; if (dir > 0) play("lift_on", liftBox()); else if (liftGoing > 0) play("lift_off", liftBox()); }
    liftGoing = dir;
    l.setCommandScriptInput(CMD_UP, dir > 0 ? 1.f : 0.f); l.setCommandScriptInput(CMD_DOWN, dir < 0 ? 1.f : 0.f);
}
vector3 liftBox() { return garagePoint(0.65f, 2.05f, 1.2f); }
bool atControls = false;
bool facing(vector3 p, float least) { vector3 d(p.x - pos.x, 0, p.z - pos.z); return d.length() < 0.5f || d.normalisedCopy().dotProduct(fwd) > least; }
/// Returns true while the player is at the control box (nothing else is offered there)
bool updateLift(float dt)
{
    atControls = false;
    BeamClass@ l = theLift(); if (@l == null || !shopMine()) return false;
    float h = liftHeight(l); if (liftGoing >= 0) holdOnPads(l, h, dt);
    if (liftGoing != 0)
    {
        runLift(l, liftGoing); playLoop(liftGoing > 0 ? "lift_up" : "lift_down", liftBox(), 0.65f * clamp((now - liftSince - 0.25f) / 0.45f, 0.f, 1.f)); // the motor runs up first
        hookTimer -= dt;
        if (hookTimer <= 0.f)       // pads grab the frame on the way up, let go when the wheels are back down
        {
            hookTimer = 0.25f;
            for (uint i = 0; i < actors.length(); i++)   // hooks can't see a parked vehicle that has gone to sleep
                if (!isLift(actors[i]) && flat(actors[i].getVehiclePosition(), gLift) < 5.f) actors[i].wakeUp();
            if (liftGoing > 0 && h < TRAVEL * 0.6f) l.setHookGroupLocked(PAD_HOOK_GROUP, true);
            if (liftGoing < 0 && h < 0.24f + rideOnLift()) l.setHookGroupLocked(PAD_HOOK_GROUP, false);
        }
        if (liftGoing < 0 && cradleStops(gLift)) { runLift(l, 0); say("It sits on the cradle"); }
        if ((liftGoing > 0 && h > TRAVEL - 0.015f) || (liftGoing < 0 && h < 0.012f)) runLift(l, 0);
    }
    bool q = inputs.isKeyDown(KC_Q); bool qEdge = q && !qDown; qDown = q;
    vector3 ctl = garagePoint(0.65f, 2.05f);
    if (@me != null || menuId != "" || flat(ctl, pos) > 1.25f || carryId >= 0 || tool == T_SPRAY || tool == T_BRUSH || !facing(ctl, 0.2f)) { if (liftGoing != 0 && flat(ctl, pos) > 25.f) runLift(l, 0); return false; }
    atControls = true;
    if (eEdge && !eSpent) { eSpent = true; runLift(l, liftGoing > 0 ? 0 : 1); }
    if (qEdge) runLift(l, liftGoing < 0 ? 0 : -1);
    offId = "lift"; offHold = 0; offText = liftGoing > 0 ? "Stop" : "Raise"; 
    sideHint = "Q: " + (liftGoing < 0 ? "stop" : "lower") + "      Lift " + feetIn(h) + (liftGoing > 0 ? "  RAISING" : liftGoing < 0 ? "  LOWERING" : "");
    return true;
}
