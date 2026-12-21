/// \title RIG IT LIFTS
/// \brief Operates 2-post lifts from their control post: hold E to raise, Q to lower. Loaded automatically.
/// License: GPL-3.0-or-later.

#include "imgui_utils.as"
#include "rigit_lift_nodes.as"   // generated node numbers (rigit/tools/export_lift.py)

const float CONTROL_RANGE    = 2.6f;  // metres from the control post
const int CMD_UP = 1, CMD_DOWN = 2;

int driving = -1;   // instance id of the lift we are operating
float hookTimer = 0.f;

void main()
{
}

bool isLift(BeamClass@ t)
{
    return t.getTruckFileName().findFirst("rigit_lift") >= 0;
}

vector3 postCentre(BeamClass@ lift)
{
    vector3 c(0, 0, 0);
    for (int i = 0; i < 8; i++) c = c + lift.getNodePosition(CONTROL_POST_FIRST + i);
    return c * (1.f / 8.f);
}

float liftHeight(BeamClass@ lift)
{
    return lift.getNodePosition(CARRIAGE_HI).y - lift.getNodePosition(RAIL_BOTTOM).y - REST_GAP;
}

void release(BeamClass@ lift)
{
    lift.setCommandScriptInput(CMD_UP, 0.f);
    lift.setCommandScriptInput(CMD_DOWN, 0.f);
}

void frameStep(float dt)
{
    array<BeamClass@>@ all = game.getAllTrucks();
    BeamClass@ me = game.getCurrentTruck();
    vector3 pos = game.getPersonPosition();

    BeamClass@ near = null;
    if (@me == null)    // controls are on foot only
    {
        float best = CONTROL_RANGE;
        for (uint i = 0; i < all.length(); i++)
        {
            if (!isLift(all[i])) continue;
            vector3 c = postCentre(all[i]);
            float d = vector3(c.x - pos.x, 0, c.z - pos.z).length();
            if (d < best) { best = d; @near = all[i]; }
        }
    }

    // let go of the lift we were operating once we walk away from it (or get into a vehicle)
    if (driving >= 0 && (@near == null || near.getInstanceId() != driving))
    {
        for (uint i = 0; i < all.length(); i++)
            if (all[i].getInstanceId() == driving) release(all[i]);
        driving = -1;
    }

    if (@near == null) return;
    driving = near.getInstanceId();

    bool up = inputs.isKeyDown(KC_E);
    bool down = inputs.isKeyDown(KC_Q) && !up;
    near.setCommandScriptInput(CMD_UP, up ? 1.f : 0.f);
    near.setCommandScriptInput(CMD_DOWN, down ? 1.f : 0.f);

    float h = liftHeight(near);
    if (h < 0.f) h = 0.f;

    // the pads carry the vehicle by its frame lift points: while raising, keep asking the pad hooks
    // to lock (each only catches a lift point within 15 cm, so this happens as the pads meet the frame);
    // once its wheels are back on the floor (about 45 cm of lift left), let the vehicle go
    hookTimer -= dt;
    if (hookTimer <= 0.f)
    {
        hookTimer = 0.25f;
        if (up && h < TRAVEL * 0.6f) near.setHookGroupLocked(PAD_HOOK_GROUP, true);
        if (down && h < 0.45f) near.setHookGroupLocked(PAD_HOOK_GROUP, false);   // wheels are back on the floor
    }
    string state = up ? "RAISING" : (down ? "LOWERING" : "");
    drawPanel("LIFT  " + formatFloat(h, "", 0, 2) + " m   " + state, "Hold E: raise    Hold Q: lower");
}

void drawPanel(string line1, string line2)
{
    vector2 ds = game.getDisplaySize();
    ImGui::SetNextWindowPos(vector2(ds.x * 0.5f, ds.y - 70.f), 0, vector2(0.5f, 1.f));
    bool open = true;
    if (ImGui::Begin("rigit_lift_panel", open, 1|2|4|8|32|64|256))
    {
        ImGui::Text(line1);
        ImGui::Text(line2);
    }
    ImGui::End();
}
