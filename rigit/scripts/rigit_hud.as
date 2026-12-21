/// \title RIG IT HUD
/// \brief Fuel gauge, gas stations, gas cans and on-screen hints. Loaded automatically.
/// License: GPL-3.0-or-later.

#include "imgui_utils.as"
#include "rigit_places.as"

const float STATION_RANGE = 16.f;   // m from the station centre
const float PUMP_RATE     = 6.f;    // litres per second at a pump
const float CAN_SIZE      = 20.f;   // litres in a full gas can
const float CAN_POUR      = 10.f;   // litres per press of E
const float CAN_RANGE     = 5.f;    // m between your vehicle and the can
const float SLOW          = 1.f;    // m/s, you must be stopped to refuel

dictionary canFuel;                 // gas can instance id -> litres left
float hintTime = 0.f;               // shows the "get out" hint for a while after getting in
int lastTruck = -1;
string flash = "";
float flashTime = 0.f;

void main()
{
}

void frameStep(float dt)
{
    flashTime = flashTime > 0 ? flashTime - dt : 0;
    BeamClass@ me = game.getCurrentTruck();
    if (@me == null)
    {
        lastTruck = -1;
        drawOnFoot();
        return;
    }
    if (me.getInstanceId() != lastTruck) { lastTruck = me.getInstanceId(); hintTime = 12.f; }
    hintTime = hintTime > 0 ? hintTime - dt : 0;

    EngineClass@ e = me.getEngine();
    string prompt = "";
    if (@e != null)
    {
        int station = nearestStation(me.getVehiclePosition());
        bool slow = me.getSpeed() < SLOW;
        if (station >= 0)
        {
            if (!slow) prompt = "Stop at the pump to refuel";
            else if (e.getFuel() >= e.getFuelCapacity() - 0.05f) prompt = "Tank full";
            else
            {
                prompt = "Hold E to fill up";
                if (inputs.isKeyDown(KC_E))
                {
                    e.addFuel(PUMP_RATE * dt);
                    refillCansNear(stationPos(station));
                    prompt = "Filling...";
                }
            }
        }
        BeamClass@ can = nearestCan(me.getVehiclePosition());
        if (@can != null && slow && prompt == "")
        {
            float left = canLeft(can);
            if (left <= 0.05f) prompt = "Gas can is empty, fill it at a station";
            else if (e.getFuel() >= e.getFuelCapacity() - 0.05f) prompt = "Tank full";
            else
            {
                prompt = "Press E to pour the gas can (" + fmt(left) + " L)";
                if (inputs.isKeyDownValueBounce(KC_E, 0.4f))
                {
                    float put = e.addFuel(left < CAN_POUR ? left : CAN_POUR);
                    canFuel.set("" + can.getInstanceId(), left - put);
                    say("Poured " + fmt(put) + " L");
                }
            }
        }
        drawFuel(e, prompt);
    }
    else if (hintTime > 0)
    {
        drawHint("ENTER: get out    V: map (click to teleport)");
    }
}

// ---------------------------------------------------------------- helpers

vector3 stationPos(int i)
{
    if (i < int(GAS_STATIONS.length())) return GAS_STATIONS[i];
    return EXTRA_STATIONS[i - GAS_STATIONS.length()];
}

int nearestStation(vector3 pos)
{
    for (uint i = 0; i < GAS_STATIONS.length(); i++)
        if (GAS_STATIONS[i].distance(pos) < STATION_RANGE) return int(i);
    for (uint i = 0; i < EXTRA_STATIONS.length(); i++)
        if (EXTRA_STATIONS[i].distance(pos) < STATION_RANGE) return int(GAS_STATIONS.length() + i);
    return -1;
}

bool isCan(BeamClass@ t)
{
    return t.getTruckFileName().findFirst("rigit_gascan") >= 0;
}

BeamClass@ nearestCan(vector3 pos)
{
    array<BeamClass@>@ all = game.getAllTrucks();
    BeamClass@ best = null; float bd = CAN_RANGE;
    for (uint i = 0; i < all.length(); i++)
    {
        if (!isCan(all[i])) continue;
        float d = all[i].getVehiclePosition().distance(pos);
        if (d < bd) { bd = d; @best = all[i]; }
    }
    return best;
}

float canLeft(BeamClass@ can)
{
    string k = "" + can.getInstanceId();
    float v = CAN_SIZE;
    if (canFuel.exists(k)) canFuel.get(k, v);
    return v;
}

void refillCansNear(vector3 pos)
{
    array<BeamClass@>@ all = game.getAllTrucks();
    for (uint i = 0; i < all.length(); i++)
        if (isCan(all[i]) && all[i].getVehiclePosition().distance(pos) < STATION_RANGE + 6.f)
            canFuel.set("" + all[i].getInstanceId(), CAN_SIZE);
}

string fmt(float v) { return formatFloat(v, "", 0, 1); }
void say(string s) { flash = s; flashTime = 2.f; }

// ---------------------------------------------------------------- drawing

const int FLAGS = 1|2|4|8|32|64|256;   // no title, resize, move, scrollbar, collapse, auto resize, saved settings

void drawFuel(EngineClass@ e, string prompt)
{
    vector2 ds = game.getDisplaySize();
    ImGui::SetNextWindowPos(vector2(ds.x * 0.5f, ds.y - 20.f), 0, vector2(0.5f, 1.f));
    bool open = true;
    if (ImGui::Begin("rigit_fuel", open, FLAGS))
    {
        float frac = e.getFuel() / e.getFuelCapacity();
        string bar = "";
        for (int i = 0; i < 20; i++) bar += (i < int(frac * 20.f + 0.5f)) ? "|" : ".";
        ImGui::Text("Fuel  [" + bar + "]  " + fmt(e.getFuel()) + " / " + fmt(e.getFuelCapacity()) + " L");
        if (frac < 0.15f) ImGui::TextColored(color(1, 0.35f, 0.25f, 1), e.getFuel() <= 0.f ? "Out of fuel" : "Low fuel");
        if (prompt != "") ImGui::TextColored(color(1, 0.85f, 0.3f, 1), prompt);
        if (flashTime > 0) ImGui::Text(flash);
        if (hintTime > 0) ImGui::TextDisabled("ENTER: get out    V: map (click to teleport)");
    }
    ImGui::End();
}

void drawHint(string text)
{
    vector2 ds = game.getDisplaySize();
    ImGui::SetNextWindowPos(vector2(ds.x * 0.5f, ds.y - 20.f), 0, vector2(0.5f, 1.f));
    bool open = true;
    if (ImGui::Begin("rigit_hint", open, FLAGS)) ImGui::Text(text);
    ImGui::End();
}

void drawOnFoot()
{
    vector3 me = game.getPersonPosition();
    array<BeamClass@>@ all = game.getAllTrucks();
    for (uint i = 0; i < all.length(); i++)
    {
        if (isCan(all[i])) continue;
        if (all[i].getVehiclePosition().distance(me) < 6.f) { drawHint("Press ENTER to get in    V: map"); return; }
    }
}
