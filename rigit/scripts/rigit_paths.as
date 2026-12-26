// Rig It: after the tour, somebody asks what you want to be known for. A choice, not a contract: it opens that kind of work right away, with something to
// start on. Everything else stays open. Included by rigit_list_play.as.

const array<string> PATH_SAYS = {"crates, food, trailers", "people, on time", "breakdowns and wrecks", "explosives, chemicals", "repos, bail jumpers"};
const array<string> PATH_START = {"straps, a jack stand", "$120", "$250", "$150", "cuffs and $60"};
class Paths : Feature
{
    int chosen = -1; float t = 0.f; bool asked = false;
    Paths() { id = "paths"; }
    void leave() override { chosen = -1; asked = false; t = 0.f; }
    void frame(float dt) override
    {
        if (tutStep >= 0 || chosen >= 0 || coopGuest) return; if (jobsDone() > 4) { chosen = 9; return; } if (jobsDone() < 1 || asked || job.type != J_NONE || @me != null || menuId != "" || screen != SCR_NONE || carryId >= 0 || wantedNow()) { t = 0.f; return; } t += dt; if (t < 5.f) return; ask();
    }
    void ask() { asked = true; openMenu("paths", "WHAT DO YOU WANT TO BE KNOWN FOR?"); menuNote = "Darlene at the depot: \"First job done, and nobody complained. I can put a word in for you with one crew. Which one?\"\n\nYou can still take any other work."; for (uint i = 0; i < PATH_NAME.length(); i++) menuLine(PATH_NAME[i] + ": " + PATH_SAYS[i], PATH_START[i]); menuLine("Let me think about it"); }
    void menu(int n) override
    {
        closeMenu(); if (n < 0 || n >= int(PATH_NAME.length())) { say("Look at any job board when you've made up your mind", 4.f); return; } chosen = n; rep[n] = max(rep[n], REP_STEPS[1]); if (n == 0) { setBeside("straps"); setBeside("jack_stand"); } else if (n == 4) { if (!gearToPocket("cuffs")) money += 30; money += 60; } else money += n == 1 ? 120 : n == 2 ? 250 : 150;
        play("cash"); good(PATH_NAME[n] + " it is. To start on: " + PATH_START[n]); phoneText("Darlene", "Told them about you. " + PATH_NAME[n] + " jobs are on every board now, and they pay a little better for you."); saveSoon();
    }
    /// The job board asks again
    bool open() { return chosen < 0 && jobsDone() >= 1 && tutStep < 0; }
    void save(LocalStorageClass@ d) override { d.setInt("paths_chosen", chosen); }
    void load(LocalStorageClass@ d) override { leave(); if (d.exists("paths_chosen")) chosen = d.getInt("paths_chosen"); }
}
