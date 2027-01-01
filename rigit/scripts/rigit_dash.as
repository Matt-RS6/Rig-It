// Rig It: the light in the Kumo's instruments. Numbers, needles and the two displays have materials of their own (pickup_klit.material), and they glow while the key is turned.
// The needles, the digits and the warning lamps themselves are moved by the engine (tools/kumo/build_kumo.py). Included by rigit_list_home.as.
const array<string> KL_ID = {"w", "o", "l", "k", "g", "b", "f"};      // white, orange red, display, what stands on it, green, blue, a gear's frame
const array<vector3> KL_ON = {vector3(0.92f, 0.92f, 0.88f), vector3(0.62f, 0.14f, 0.f), vector3(0.80f, 0.78f, 0.36f), vector3(0, 0, 0), vector3(0.20f, 0.95f, 0.30f), vector3(0.22f, 0.45f, 1.f), vector3(0.34f, 0.34f, 0.32f)};
class DashLight : Feature
{
    float k = -1.f, wait = 0.f;
    DashLight() { id = "dash"; }
    void leave() override { k = -1.f; }
    void frame(float dt) override
    {
        wait -= dt; if (wait > 0.f) return; wait = 0.1f; BeamClass@ t = seatedIn(); float to = 0.f;
        if (@t != null && hasFrame(t)) { Rig@ r = rigOf(t); EngineClass@ e = t.getEngine(); if (isKumo(r) && r.has(S_BATTERY) && @e != null && (e.hasContact() || e.isRunning())) to = 1.f; }
        if (to == k) return; k = to; game.setMaterialEmissive("pickup_kface", 0.95f * k, 0.95f * k, 0.95f * k); for (uint i = 0; i < KL_ID.length(); i++) game.setMaterialEmissive("pickup_lit_" + KL_ID[i], KL_ON[i].x * k, KL_ON[i].y * k, KL_ON[i].z * k);
    }
}
