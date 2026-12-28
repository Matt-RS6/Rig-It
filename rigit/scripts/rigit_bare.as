// Rig It: U hides everything that isn't the world, for screenshots, and U brings it back. Included by rigit_list_home.as.
//
// The engine does the hiding (GUIManager::IsBare) and knows its own menus. Here we tell it about ours: a menu nobody can see is a trap,
// so while one is open it is shown, and once it is shut the picture is clean again.

class BareView : Feature
{
    bool told = false;
    BareView() { id = "bare"; }
    void begin() override { shown(); }          // nobody starts a game without a display
    void leave() override { shown(); }
    void shown() { console.cVarSet("ui_hide_gui", "false"); tellMenu(false); }
    void tellMenu(bool m) { told = m; console.cVarSet("rigit_menu", m ? "true" : "false"); }
    void frame(float dt) override { bool m = menuId != ""; if (m != told) tellMenu(m); }
}
