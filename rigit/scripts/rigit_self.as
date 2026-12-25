// Rig It: you, not the truck. Health (crashes, falls and cars hurt, food and time heal), sleep (a long day makes the edges of the picture dark),
// and what day it is. Included by rigit_game.as.

const array<string> WEEK = {"MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"}; int dayCount = 4; float hourWas = -1.f;      // it starts on a Friday
string weekday() { return WEEK[dayCount % 7]; }
bool weekend() { return dayCount % 7 >= 5; }

float health = 1.f, healRest = 0.f, hurtShow = 0.f, awake = 0.f, yawnIn = 30.f, blinkT = -1.f, tiredSeen = 0.f, fallFast = 0.f, bumpWait = 0.f, carLook = 0.f; vector3 velWas, velSlow, bodyWas; bool rodeWas = false;
void resetSelf() { health = 1.f; healRest = hurtShow = 0.f; awake = 0.f; dayCount = 4; hourWas = -1.f; blinkT = -1.f; rodeWas = false; bumpWait = 0.f; }
/// Hours without sleep, 16 is a long day. Coffee takes the edge off
float tired() { return clamp((awake - 14.f) / 6.f, 0.f, 1.f) * (wired > 0.f ? 0.45f : 1.f); }
void slept(bool full) { awake = full ? 0.f : max(0.f, awake - 8.f); health = full ? 1.f : min(1.f, health + 0.5f); blinkT = -1.f; }
void hurt(float by, string why)
{
    if (by <= 0.01f || darkT >= 0.f || napAt != 0 || sandbox) return; health -= by; healRest = 12.f; hurtShow = 1.f; if (by > 0.10f) play("drop_heavy", ear(), 0.35f);
    if (health <= 0.f) { health = 0.f; float bill = floor(min(max(money * 0.12f, 40.f), 400.f)); goDark(why, "hospital", bill); }
}
/// In the dark: they patch you up, for a price
void wakeUp(float bill)
{
    if (wantedNow()) { copLeaves(); squareWithThem(); } int best = 0; float bd = 1e9f; for (uint i = 0; i < HOSPITAL_AT.length(); i++) { float d = flat(HOSPITAL_AT[i], pos); if (d < bd) { bd = d; best = i; } }
    if (@me != null) { me.setParkingBrake(true); game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); } if (carryId >= 0) putDown(); if (creep) { creep = false; game.setPersonProne(false); hideNode(creepNode); @creepNode = null; }
    vector3 at = HOSPITAL_AT[best]; at.y = game.getSurfaceHeight(vector3(at.x, at.y + 3.f, at.z)) + 0.1f; standThere(at); health = 0.65f; float b = min(bill, money); money -= b; later(7.f); awake = max(0.f, awake - 5.f); saveSoon();
    bad("Patched up in " + HOSPITAL_TOWN[best] + (b > 0.f ? ", " + cash(b) : "") + ". Your truck is where you left it. Hold Backspace for a tow or a taxi");
}
void selfFrame(float dt)
{
    // the calendar
    float h = game.getHour(); if (hourWas >= 0.f) { float d = h - hourWas; if (d < -12.f) { d += 24.f; dayCount++; } if (d > 0.f && d < 10.f && napAt == 0) awake = min(26.f, awake + d); } hourWas = h; if (!story || tutStep >= 0) { awake = min(awake, 10.f); }
    if (hurtShow > 0.f) hurtShow -= dt * 0.8f; if (healRest > 0.f) healRest -= dt; else if (health < 1.f) health = min(1.f, health + dt * (fed > 0.f ? 0.006f : 0.0016f)); if (bumpWait > 0.f) bumpWait -= dt; if (!story || darkT >= 0.f || napAt != 0 || dt <= 0.f) return;
    if (@me != null)
    {
        // how much faster or slower than a tenth of a second ago
        vector3 v = me.getNodeVelocity(0); if (hasFrame(me)) v = frameVel(me); if (!rodeWas) velSlow = v; rodeWas = true; float jolt = (v - velSlow).length(); velSlow = velSlow + (v - velSlow) * clamp(dt / 0.12f, 0.f, 1.f);
        if (jolt > 8.f && jolt < 70.f && bumpWait <= 0.f) { bumpWait = 0.8f; hurt((jolt - 7.f) * 0.036f, "Lights out"); velSlow = v; } bodyWas = pos; fallFast = 0.f; return;
    }
    if (rodeWas) { rodeWas = false; bodyWas = pos; fallFast = 0.f; bumpWait = 1.f; }
    float down = (bodyWas.y - pos.y) / max(dt, 0.004f); bool moved = flat(bodyWas, pos) > 6.f || abs(bodyWas.y - pos.y) > 6.f; bodyWas = pos; if (moved) { fallFast = 0.f; return; }
    if (game.getPersonAirTime() > 0.25f) fallFast = max(fallFast, min(down, 40.f)); else { if (fallFast > 9.f && bumpWait <= 0.f) { bumpWait = 0.6f; hurt((fallFast - 8.f) * 0.085f, "That was a long way down"); } fallFast = 0.f; }
    // people do get run over
    carLook -= dt; if (carLook > 0.f || bumpWait > 0.f || @homeIn != null) return; carLook = 0.05f; array<ItemClass@>@ cars = game.getTrafficCars();
    for (uint i = 0; i < cars.length(); i++)
    {
        if (@cars[i] == null || cars[i].isRemoved()) continue; vector3 c = cars[i].getPosition(); if (flat(c, pos) > 4.f || abs(c.y - pos.y) > 3.f) continue; vector3 v = cars[i].getVelocity(); float s = v.length(); if (s < 3.5f) continue;
        vector3 l = cars[i].getRotation().Inverse() * (pos - c), hs = cars[i].getHalfSize(); if (abs(l.x) > hs.x + 0.35f || abs(l.z) > hs.z + 0.25f) continue;
        bumpWait = 1.2f; vector3 side = cross(vector3(0, 1, 0), v * (1.f / s)); if (side.dotProduct(pos - c) < 0.f) side = side * -1.f; game.setPersonPosition(pos + side * 1.3f + v * 0.12f); hurt((s - 2.f) * 0.045f, "Look both ways"); break;
    }
}
/// The bar in the corner, the only thing left when you drive through your own eyes. And the dark edges of a long day
void drawSelf(float dt)
{
    if (!story || napAt != 0 || darkT >= 0.f) return; DS = game.getDisplaySize(); U = DS.y / 1080.f; ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_self", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
    // heavy eyes: now and then the dark closes in from the edges and lifts again, slowly. It follows how tired you are instead of jumping there
    float t = tired(); tiredSeen += (t - tiredSeen) * clamp(dt * 0.8f, 0.f, 1.f); if (abs(t - tiredSeen) < 0.002f) tiredSeen = t; float heavy = 0.f; if (blinkT >= 0.f) { blinkT += dt; float q = blinkT / 3.2f; if (q >= 1.f) blinkT = -1.f; else { heavy = sin(q * 3.1416f); heavy *= heavy; } }
    if (tiredSeen > 0.f || hurtShow > 0.f)
    {
        float e = tiredSeen, a = 0.50f * e * e * (3.f - 2.f * e) + 0.02f * e; a += heavy * e * (0.72f - a) * 0.7f; float x = DS.x * (0.30f + 0.10f * heavy * e), y = DS.y * (0.32f + 0.12f * heavy * e); color k(0, 0, 0, a), z(0, 0, 0, 0); if (hurtShow > 0.f) { k = color(0.45f, 0.f, 0.f, max(a, hurtShow * 0.45f)); z = color(0.45f, 0.f, 0.f, 0); }
        dl.AddRectGradient(vector2(0, 0), vector2(x, DS.y), k, z, z, k); dl.AddRectGradient(vector2(DS.x - x, 0), DS, z, k, k, z); dl.AddRectGradient(vector2(0, 0), vector2(DS.x, y), k, k, z, z); dl.AddRectGradient(vector2(0, DS.y - y), DS, z, z, k, k);
    }
    if (t > 0.25f) { yawnIn -= dt; if (yawnIn <= 0.f) { yawnIn = game.rangeRandom(70.f, 130.f) - 45.f * t; blinkT = 0.f; if (flashTime <= 0.f) say(t > 0.8f ? "You can barely keep your eyes open. A bed would help, or a coffee" : "It's been a long day", 3.f); } }
    // health
    vector2 a = vector2(26 * U, DS.y - 19 * U), b = a + vector2(295 * U, 11 * U); color c = health > 0.5f ? rgb(0x6fbf5f) : health > 0.25f ? rgb(0xe8b13a) : rgb(0xd8402c); if (hurtShow > 0.f) c = color(1, 0.35f, 0.25f, 1);
    dl.AddRectFilled(a - vector2(2, 2) * U, b + vector2(2, 2) * U, rgb(0x14191d, 0.75f), 4 * U); dl.AddRectFilled(a, a + vector2(295.f * U * clamp(health, 0.f, 1.f), 11 * U), fade(c, 0.92f), 3 * U);
    ImGui::End();
}
