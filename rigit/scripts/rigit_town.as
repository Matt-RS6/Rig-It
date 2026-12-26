// Rig It: which town you are in. Its name comes up when you arrive, and stands on the small map (rigit_map.as). Plugged in by rigit_list_home.as.

string placeNow = "";
class TownName : Feature
{
    float look = 0.f, shown = 9.f; string was = "", big = "";
    TownName() { id = "town"; }
    void begin() override { look = 0.f; shown = 9.f; was = placeNow = placeName(pos); }
    void frame(float dt) override
    {
        shown += dt; look -= dt; if (look > 0.f) return; look = 0.5f; string p = placeName(pos); placeNow = p; if (p == was) return;
        if (p != "" && p != big) { big = p; shown = 0.f; } was = p;
    }
    void draw(float dt) override
    {
        if (shown > 4.5f || homeIn !is null) return; float a = clamp(shown / 0.6f, 0.f, 1.f) * clamp((4.5f - shown) / 1.2f, 0.f, 1.f); DS = game.getDisplaySize(); U = DS.y / 1080.f; vector2 c(DS.x * 0.5f, DS.y * 0.13f);
        ImGui::SetNextWindowPos(vector2(0, 0)); ImGui::SetNextWindowSize(DS); bool open = true; ImGui::Begin("rigit_town", open, 1|2|4|8|16|32|128|256|512); @dl = ImGui::GetWindowDrawList();
        vector2 h = ImGui::TextSize(F_HEAD, 58 * U, big) * 0.5f + vector2(26, 6) * U; dl.AddRectFilled(c - h, c + h, rgb(0x14191d, 0.55f * a), 8 * U);
        txtMid(F_HEAD, 58, c + vector2(2, 2) * U, rgb(0x0c1013, 0.7f * a), big); txtMid(F_HEAD, 58, c, rgb(0xf4f2ea, a), big); ImGui::End();
    }
}
