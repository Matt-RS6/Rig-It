// Rig It: the opening - an inherited garage, a pickup in pieces, and the first paid job. Included by rigit_game.as.

int tutStep = -1;             // -1 = finished
const int TUT_LAST = 15;
int REDFIELD = 9;
Ogre::SceneNode@ keyProp = null;

void nextStep() { tutStep++; if (tutStep > TUT_LAST) endTutorial(); game.log("[RigIt] tutorial step " + tutStep); saveSoon(); }
void endTutorial()
{
    tutStep = -1; unmark();
    openMenu("done", "OPEN FOR BUSINESS");
    menuNote = "That's the tour. The garage is yours.\n\nThe job board on the wall has work: trucking and taxi runs now, recovery after 3 jobs, hazardous loads after 6.\n\nTires, brakes and shocks wear out, and tires lose air, so keep an eye on them: the compressor is by the paint shelf. Everything on the truck comes off with the wrench (R), down to the bare frame, and other cabs, beds and engines go on. The heavy pieces hang from the garage hoist. There's paint on the shelf and a wash bucket out front.\n\nStuck or upside down? Hold BACKSPACE for a tow home.\n\nWhen the garage gets too small: grey houses on the map (M) are for sale, orange bags are stores you can walk into.";
    saveSoon();
}
/// The first thing a new game asks, and what F7 asks for as long as the tour runs
void askTour(bool fresh)
{
    openMenu("tour", fresh ? "WELCOME TO CALDER COUNTY" : "SKIP THE TOUR?"); menuNote = fresh ? "The tour takes you from the first wrench to the first paid job, about ten minutes." : "The truck gets put together, filled up and parked, and you start with $400.";
    menuLine(fresh ? "Show me around" : "No, carry on"); menuLine(fresh ? "Skip the tour" : "Yes, skip it");
}
void tourChoice(int n) { closeMenu(); if (n == 1 && tutStep >= 0) skipTour(); }
void skipTour()
{
    if (job.type != J_NONE) { job.first = false; failJob("Halvorsen will find somebody else"); } tutStep = -1; unmark();
    BeamClass@ t = actorById(truckId); if (@t == null) return; hasKeys = true; if (@keyProp != null) { keyProp.setVisible(false); @keyProp = null; }
    for (int i = 0; i < 4; i++) { if (!rig.has(S_WHEEL[i])) { rig.set(S_WHEEL[i], rig.kind[S_WHEEL[0]] != "" ? rig.kind[S_WHEEL[0]] : rig.kind[S_WHEEL[2]], 0.7f); rig.psi[i] = rig.psi[(i + 1) % 4]; } if (!rig.has(S_PADS[i]) || rig.cond[S_PADS[i]] < 0.5f) rig.set(S_PADS[i], "pads", 0.9f); }
    array<ItemClass@>@ all = game.getAllItems(); for (uint i = 0; i < all.length(); i++) if (all[i].getKind() == "wheel" || (all[i].getKind() == "pads" && info(all[i]).cond < 0.8f)) if (flat(all[i].getPosition(), gLift) < 14.f && all[i].getId() != carryId) dropItem(all[i].getId());
    // A wheel that is put on while that corner sits on the floor starts out half in the concrete and shakes the truck to bits. High on the lift there is room for it, otherwise a whole truck takes the place of this one
    BeamClass@ l = theLift(); float f = max(fuelIn(t), 45.f);
    if (t.getSectionConfig() == rig.config() || (upOnLift(t) && @l != null && liftHeight(l) > 0.45f)) @t = refit(rig);
    else
    {
        bool home = flat(t.getVehiclePosition(), gLift) < 6.f; vector3 at = home ? garagePoint(-1.42f, 0) : t.getVehiclePosition() + vector3(0, 0.3f, 0); float yaw = GARAGE_YAW;
        if (home && @l != null && liftHeight(l) > 0.02f) runLift(l, -1);
        int old = truckId; game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", -1}}); t.carryTo(at + vector3(0, 300.f, 0), quaternion(1, 0, 0, 0)); removeActor(old);
        BeamClass@ n = spawnRigAt(rig, at, yaw); if (@n == null) return; @t = n; truckId = rig.id; t.setParkingBrake(true); lastPosOk = false;
    }
    applyRig(rig, t); setFuel(t, f); if (money < 400.f) money = 400.f;
    openMenu("done", "OPEN FOR BUSINESS"); menuNote = "The garage is yours, and so is the pickup on the lift. If it's up, Q at the yellow box lets it down.\n\nThe job board on the wall has work. R takes out the wrench, M opens the map, and the computer sells parts."; saveSoon();
}
void setupTutorial()
{
    // the truck as the late uncle left it: filthy, dry, one wheel off, front left pads gone to metal
    rig.preset(0); rig.frame = 1;
    for (uint i = 0; i < NS; i++) rig.cond[i] = 0.7f;
    array<float> ty = {0.55f, 0.5f, 0.6f, 0.6f}, pa = {0.45f, 0.04f, 0.6f, 0.6f};
    for (int i = 0; i < 4; i++) { rig.cond[S_WHEEL[i]] = ty[i]; rig.cond[S_PADS[i]] = pa[i]; }
    rig.dirtAll(0.9f); rig.kind[S_WHEEL[1]] = ""; money = 120.f; hasKeys = false; tutStep = 0; odo = rig.odo = rig.eKm = 88412.f;
    for (uint i = 0; i < rep.length(); i++) rep[i] = 0;
}
/// The old pads are scrap: while the tour is about new ones, nothing offers to put them back on
bool tutScrap(ItemClass@ a) { return story && tutStep >= 0 && tutStep <= 6 && @a != null && a.getKind() == "pads" && info(a).cond < 0.8f; }
bool ownsGoodPads() { for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == "pads" && info(things[i]).cond > 0.8f) return true; return false; }

void updateTutorial(float dt)
{
    if (tutStep < 0) return;
    BeamClass@ t = actorById(truckId); BeamClass@ l = theLift();
    if (@t == null) return;
    float h = @l == null ? 0.f : liftHeight(l);
    objTitle = "GETTING STARTED   " + (tutStep + 1) + " / " + (TUT_LAST + 1) + "     F7: skip"; if (menuId == "" && screen == SCR_NONE && inputs.isKeyDownValueBounce(KC_F7, 0.5f)) askTour(false);
    if (!hasKeys && @keyProp == null) @keyProp = spawnProp("rigit_keys.mesh", garagePoint(-8.88f, 4.0f, 1.52f), GARAGE_YAW);
    favSlot = (tutStep >= 2 && tutStep <= 4) || tutStep == 6 ? S_PADS[1] : tutStep == 7 ? S_WHEEL[1] : -1;
    if (tutStep == 0)
    {
        objText = "Walk to the workbench (WASD, mouse to look) and read the note."; mark(garagePoint(-7.6f, -1.5f), "Workbench");
        if (flat(pos, garagePoint(-7.9f, -1.5f)) < 1.6f) offer("note", "Read the note", 0.1f);
    }
    else if (tutStep == 1)
    {
        objText = "Take the truck keys off the hook on the back wall."; mark(garagePoint(-8.0f, 4.0f), "Keys");
        if (flat(pos, garagePoint(-8.1f, 4.0f)) < 1.5f) offer("keys", "Take the keys", 0.1f);
    }
    else if (tutStep == 2)
    {
        objText = "The pickup is missing its front left wheel, and the brake pads on that corner are shot. Raise it: stand at the yellow control box and tap E. Wait until the lift is up."; mark(garagePoint(0.65f, 2.05f), "Lift controls");
        if (h > 0.95f) nextStep();
    }
    else if (tutStep == 3)
    {
        objText = "Take out your wrench: press 1, or R."; unmark();
        if (tool == T_WRENCH) nextStep();
    }
    else if (tutStep == 4)
    {
        objText = "Go to the bare front left hub. With the wrench out, every part in reach has a marker: its ring shows how worn it is. Look at the one on the hub and hold E to pull the brake pads."; mark(cornerPos(rig, t, 1), "Front left hub");
        if (!rig.has(S_PADS[1])) nextStep();
    }
    else if (tutStep == 5)
    {
        ItemClass@ c = carried(); bool old = @c != null && info(c).kind == "pads" && info(c).cond < 0.8f;
        objText = old ? "Those are scrap. Take them to the parts computer and hold E: it buys used parts, even these. Then order new pads on it, $45." : "Use the parts computer and buy a set of brake pads at Corner Supply, $45."; mark(garagePoint(4.0f, -6.6f), "Parts computer");
        if (ownsGoodPads()) nextStep();
    }
    else if (tutStep == 6)
    {
        bool got = carriedKind() == "pads";
        objText = got ? "Take the pads to the front left hub and hold E to fit them." : "Pick up the new pads from the shelf.";
        vector3 w = garagePoint(-3.0f, 5.1f); for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == "pads" && info(things[i]).cond > 0.8f) w = things[i].getPosition();
        mark(got ? cornerPos(rig, t, 1) : w, got ? "Front left hub" : "New pads");
        if (rig.has(S_PADS[1]) && rig.cond[S_PADS[1]] > 0.8f) nextStep();
    }
    else if (tutStep == 7)
    {
        bool got = carriedKind() == "wheel";
        objText = got ? "Bolt the wheel on: hold E at the front left hub." : "Now the wheel. It's lying on the floor on that side of the truck.";
        vector3 w = garagePoint(-4.2f, 4.0f); if (!got) for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == "wheel") w = things[i].getPosition();
        mark(got ? cornerPos(rig, t, 1) : w, got ? "Front left hub" : "Wheel");
        if (rig.has(S_WHEEL[1])) nextStep();
    }
    else if (tutStep == 8)
    {
        objText = "Set it down: tap Q at the lift controls."; mark(garagePoint(0.65f, 2.05f), "Lift controls");
        if (h < 0.05f && liftGoing == 0) nextStep();
    }
    else if (tutStep == 9)
    {
        EngineClass@ e = t.getEngine(); bool got = carriedKind() == "gascan"; vector3 w = garagePoint(-7.0f, -4.6f);
        if (!got) for (uint i = 0; i < things.length(); i++) if (things[i].getKind() == "gascan" && flat(things[i].getPosition(), gLift) < 14.f) w = things[i].getPosition();
        objText = got ? "Stand beside the bed and hold E to pour." : "The tank is dry. Grab the gas can by the workbench."; mark(got ? fromTruck(t, vector3(2.9f, 0, 1.15f)) : w, got ? "Filler" : "Gas can");
        if (@e != null && e.getFuel() > 9.5f) nextStep();
    }
    else if (tutStep == 10)
    {
        objText = carryId >= 0 ? "Put the can down (step back, E) and climb in: ENTER." : "Climb in: press ENTER beside the cab."; mark(fromTruck(t, vector3(1.3f, 0, 1.25f)), "Your pickup");
        if (@me != null && me.getInstanceId() == truckId) nextStep();
    }
    else if (tutStep == 11)
    {
        objText = "V turns the key, hold F until the engine catches. W: gas.  S: brake.  A/D: steer.  C: camera.\nLeft Shift moves the gear lever along P R N D, left Ctrl moves it back. Put it in R to back out of the garage, then in D and off to the freight depot. The blue line on the small map shows the way."; mark(DEPOT_PARK[REDFIELD], "Redfield depot");
        if (flat(t.getVehiclePosition(), DEPOT_PARK[REDFIELD]) < 13.f) nextStep();
    }
    else if (tutStep == 12)
    {
        objText = "Stop, get out (ENTER) and take a job from the board on the depot wall."; mark(DEPOT_BOARD[REDFIELD], "Job board");
    }
    // 13: the job itself writes the objective
    else if (tutStep == 14)
    {
        objText = "Paid! Now fill up at the Redfield gas station. Stop under the canopy and hold E."; mark(GAS_STATIONS[nearStationOf(REDFIELD)], "Gas station");
        EngineClass@ e = t.getEngine(); if (@e != null && nearestStation(t.getVehiclePosition()) >= 0 && e.getFuel() > 25.f) nextStep();
        if (@e != null && e.getFuel() > 55.f) nextStep();
    }
    else if (tutStep == 15)
    {
        objText = "Head home to the garage."; mark(garagePoint(16, 0), "Home");
        if (flat(t.getVehiclePosition(), garagePoint(12, 0)) < 16.f) nextStep();
    }
}
bool tutorialAction(string id)
{
    if (id == "note")
    {
        openMenu("note", "A NOTE, IN PENCIL");
        menuNote = "Kid,\n\nThe garage is yours now, and so is the old Solide U1500. It ran when I parked it. Then I started on the front left brakes and got distracted for about six years.\n\nWheel's on the floor. Pads you'll have to buy, I left $120 in the drawer. Gas can's by the bench, probably still good.\n\nThe depot down the road always needs a driver. Halvorsen pays on time and talks too much.\n\nThere's a bed in the corner. The roof only leaks when it rains.\n\nDon't sell the truck.\n\n- Uncle Ray";
        nextStep(); return true;
    }
    if (id == "keys")
    {
        hasKeys = true; play("keys_up"); if (@keyProp != null) { keyProp.setVisible(false); @keyProp = null; }
        BeamClass@ t = actorById(truckId); if (@t != null) { applyRig(rig, t); }
        good("Truck keys. The fob is a tiny plastic trout"); nextStep(); return true;
    }
    return false;
}
