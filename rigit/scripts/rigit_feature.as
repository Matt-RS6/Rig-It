// Rig It: how a new thing plugs into the game. Included by rigit_game.as.
//
//   class Darts : Feature { Darts() { id = "darts"; } void frame(float dt) override { ... } ... }      in a file of its own
//   plug(Darts());                                                                                    in one of the lists: rigit_list_home.as, rigit_list_play.as
//
// Nothing else has to change. Everything below is called for you, only in the story, and only what you override does anything:
//   begin    the world stands and the save is loaded            leave    back to the menu, or another save: let go of every handle you keep
//   frame    every frame, wherever the player is                offers   he is on foot with nothing else going on: offer("darts:throw", "Throw", distance)
//   action   E was pressed on an offer that begins with "darts:". The rest of its name comes without that
//   draw     on top of the picture, when no screen is open       screen   your own full screen, while openScreen(number) with your number is open
//   menu     a line of openMenu("darts", ...) was chosen, -2 = closed without
//   save, load     with the save. Name your keys "darts_...", and expect none of them in an old save
//   whose    whose that is: 1 the player's (his place, his score: it goes into his own record in co-op, rigit_players.as), 2 the world's (the same for everybody)
//   still    instead of frame while the pause menu is open
//   busy     true: the player is in the middle of it. Other offers, tools and the hotbar wait
// The rule of the house: an offer only while the dot in the middle is on the thing, see aimOff().

class Feature
{
    string id = ""; int number = 0;                       // number: your screen, given by plug()
    void begin() {}
    void leave() {}
    void frame(float dt) {}
    void offers(BeamClass@ t) {}
    void action(string what, BeamClass@ t) {}
    void draw(float dt) {}
    void screen_(float dt) { closeScreen(); }
    void menu(int line) { closeMenu(); }
    void save(LocalStorageClass@ d) {}
    void load(LocalStorageClass@ d) {}
    int keptFor() { return 0; }
    void whilePaused() {}
    bool busy() { return false; }
}
const int SCR_FEATURE = 100; array<Feature@> features;
void plug(Feature@ f) { f.number = SCR_FEATURE + features.length(); features.insertLast(f); }
Feature@ featureOf(string id) { for (uint i = 0; i < features.length(); i++) if (features[i].id == id) return features[i]; return null; }

void featuresList() { if (features.length() > 0) return; listHome(); listPlay(); }
void featuresBegin() { if (story) for (uint i = 0; i < features.length(); i++) features[i].begin(); }
void featuresLeave() { for (uint i = 0; i < features.length(); i++) features[i].leave(); }
void featuresFrame(float dt) { if (story) for (uint i = 0; i < features.length(); i++) features[i].frame(dt); }
void featuresStill() { if (story) for (uint i = 0; i < features.length(); i++) features[i].whilePaused(); }
void featuresOffer(BeamClass@ t) { if (story && tutStep < 0) for (uint i = 0; i < features.length(); i++) features[i].offers(t); }
bool featuresAction(string what, BeamClass@ t) { int c = what.findFirst(":"); if (c < 1) return false; Feature@ f = featureOf(what.substr(0, c)); if (@f == null) return false; f.action(what.substr(c + 1), t); return true; }
void featuresDraw(float dt) { if (story) for (uint i = 0; i < features.length(); i++) features[i].draw(dt); }
bool featuresScreen(float dt) { int i = screen - SCR_FEATURE; if (i < 0 || i >= int(features.length())) return false; features[i].screen_(dt); return true; }
bool featuresMenu(string id, int line) { Feature@ f = featureOf(id); if (@f == null) return false; f.menu(line); return true; }
void featuresSave(LocalStorageClass@ d) { for (uint i = 0; i < features.length(); i++) features[i].save(d); }
void featuresLoad(LocalStorageClass@ d) { for (uint i = 0; i < features.length(); i++) features[i].load(d); }
bool featuresBusy() { if (story) for (uint i = 0; i < features.length(); i++) if (features[i].busy()) return true; return false; }
