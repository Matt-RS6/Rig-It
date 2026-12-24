// Pushing a truck by hand: stand at the front or the back, hold G. A strong person gets about 200 pounds of push out of good shoes, and walks along at 5 mph at most

const float PUSH_FORCE = 900.f, PUSH_PACE = 2.4f;      // newtons, metres per second
int pushSide = 0, pushOf = -1; float pushMin = 0.f, pushMax = 0.f, pushMid = 0.f, pushAt = 0.f, pushLook = 0.f, pushRest = 0.f; bool pushPark = false; vector3 pushWas;

/// How far the truck reaches to the front and to the back, in its own frame
void measurePush(BeamClass@ t, float dt)
{
    pushLook -= dt; if (pushOf == t.getInstanceId() && pushLook > 0.f) return;
    pushOf = t.getInstanceId(); pushLook = 3.f; pushMin = 0.f; pushMax = 0.f; float left = 0.f, right = 0.f;
    for (int i = 0; i < t.getNodeCount(); i++) { vector3 l = toTruck(t, t.getNodePosition(i)); if (l.y < 1.15f && abs(l.z) < 1.6f) { pushMin = min(pushMin, l.x); pushMax = max(pushMax, l.x); left = max(left, l.z); right = min(right, l.z); } }
    pushMid = (left + right) * 0.5f;
}
void endPush(BeamClass@ t)
{
    if (@t != null) { t.setParkingBrake(true); EngineClass@ e = t.getEngine(); if (pushPark && @e != null) e.autoShiftSet(AUTOSWITCH_PARK); }
    pushSide = 0; pushRest = 0.f; pushPark = false;
}
/// On foot, every frame. True while pushing
bool pushFrame(BeamClass@ t, float dt)
{
    if (pushSide != 0 && (@t == null || t.getInstanceId() != pushOf)) { pushSide = 0; pushRest = 0.f; pushPark = false; }
    if (@t == null || !hasFrame(t) || flat(pos, t.getVehiclePosition()) > 6.f) { if (pushRest > 0.f) endPush(t); return false; }
    if (pushRest > 0.f && pushSide == 0) { pushRest -= dt; if (pushRest <= 0.f) endPush(t); }      // let go: it rolls on for a moment, then somebody remembers the brake
    if (tool != T_NONE || @carried() != null || upOnLift(t) || raised(t)) { if (pushSide != 0) { pushSide = 0; pushRest = 0.8f; } return false; }
    if (pushSide == 0) measurePush(t, dt);
    vector3 o, x, y, z, l = toTruck(t, pos); frameOf(t, o, x, y, z); bool key = inputs.isKeyDown(KC_G);
    if (pushSide == 0)
    {
        int side = abs(l.z - pushMid) > 0.9f || abs(l.y) > 1.f ? 0 : l.x < pushMin && l.x > pushMin - 0.85f ? 1 : l.x > pushMax && l.x < pushMax + 0.85f ? -1 : 0;
        if (side == 0 || fwd.dotProduct(x) * side < 0.45f) return false;
        if (sideHint == "") sideHint = "Hold G: push";
        if (!key) return false;
        pushSide = side; pushAt = l.z; pushRest = 0.f; pushWas = pos; EngineClass@ e = t.getEngine();
        if (@e != null) { if (e.getAutoShift() == AUTOSWITCH_PARK) pushPark = true; if (e.getAutoShift() != AUTOSWITCH_MANUALMODE) e.autoShiftSet(AUTOSWITCH_NEUTRAL); else e.shiftTo(0); }
        t.setParkingBrake(false);
    }
    vector3 dir = x * float(pushSide); float v = frameVel(t).dotProduct(dir), steer = (inputs.isKeyDown(KC_D) ? 1.f : 0.f) - (inputs.isKeyDown(KC_A) ? 1.f : 0.f);
    vector3 want = fromTruck(t, vector3(pushSide > 0 ? pushMin - 0.40f : pushMax + 0.40f, 0, pushAt)); want.y = pos.y;
    if (!key || flat(pos, want) > 1.3f) { pushSide = 0; pushRest = 0.8f; return false; }
    float f = PUSH_FORCE * max(0.f, min(1.f, 1.f - v / PUSH_PACE)); if (v < 0.f) f = PUSH_FORCE;
    t.pushBy(dir * f, steer);
    game.setPersonPosition(want); game.leadPerson(max(0.f, v)); game.setPersonRotation(radian(atan2(dir.z, dir.x)));
    float edge = pushSide > 0 ? pushMin : pushMax; game.personReach(0, fromTruck(t, vector3(edge, 0.98f, pushAt - 0.24f * pushSide)), fromTruck(t, vector3(edge, 0.98f, pushAt + 0.24f * pushSide)), 3);
    offId = ""; offText = ""; sideHint = "A / D: steer    " + formatFloat(abs(v) * 2.237f, "", 0, 1) + " mph"; return true;
}
