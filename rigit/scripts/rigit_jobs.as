// Rig It: the job board and the career paths. Included by rigit_game.as.
//   Trucking   haul crates, then fragile and heavy loads       Taxi       drive people, smoothly
//   Recovery   tow broken pickups with the tow rope            Hazard     blasting supplies and chemicals
//   Law        repossess trucks, bring in people who jumped bail (rigit_law.as); clearing out houses counts as trucking
//   A loaded trailer takes a fifth wheel bed, a wreck that can't roll takes a tow bed.
// Each path has its own reputation; more reputation means better pay and new kinds of work.

enum JobType { J_NONE = -1, J_HAUL, J_FRAGILE, J_HEAVY, J_TAXI, J_TOW, J_BLAST, J_CHEM, J_TRAILER, J_LIFT, J_REPO, J_BOUNTY, J_CLEAR, J_TOWN, J_FOOD, J_RUSH, J_NIGHT }
bool inTown(int type) { return type == J_TOWN || type == J_RUSH; }        // these end at a door, not at a depot
array<string> PATH_NAME = {"Trucking", "Taxi", "Recovery", "Hazard", "Law"};
array<int> rep = {0, 0, 0, 0, 0};
array<int> REP_STEPS = {0, 2, 5, 10, 18, 30, 50, 80, 120, 180, 260}; const array<string> RANK = {"new here", "known", "a regular", "trusted", "an expert", "an ace", "a veteran", "a master", "a legend", "a household name", "on the wall at the depot"}; const array<int> RANK_GIFT = {0, 0, 0, 0, 0, 0, 500, 1000, 2000, 4000, 10000};
int pathOf(int type) { return type <= J_HEAVY || type == J_TRAILER || type == J_CLEAR || type >= J_TOWN ? 0 : type == J_REPO || type == J_BOUNTY ? 4 : type == J_LIFT ? 2 : type == J_TAXI ? 1 : type == J_TOW ? 2 : 3; }
int level(int path) { int l = 0; for (uint i = 0; i < REP_STEPS.length(); i++) if (rep[path] >= REP_STEPS[i]) l = i; return l; }
int jobsDone() { return rep[0] + rep[1] + rep[2] + rep[3] + rep[4]; }

class Job
{
    int type = J_NONE; int src = 0; int dst = 0; int count = 0; string cargo = ""; float pay = 0; float limit = 0; float km = 0; bool first = false;
    string title() const
    {
        if (type == J_HAUL)    return formatInt(count) + " supply crates";
        if (type == J_FRAGILE) return formatInt(count) + " fragile crates";
        if (type == J_HEAVY)   return formatInt(count) + " loads of machine parts";
        if (type == J_TAXI)    return "One passenger";
        if (type == J_TOW)     return "Broken-down pickup";
        if (type == J_BLAST)   return formatInt(count) + " cases of blasting supplies";
        if (type == J_CHEM)    return formatInt(count) + " chemical drums";
        if (type == J_TRAILER) return "Loaded trailer";
        if (type == J_LIFT)    return "Wreck with a wheel off";
        if (type == J_REPO)    return "Repossess a truck";
        if (type == J_BOUNTY)  return "Bail jumper";
        if (type == J_CLEAR)   return "House clear-out, " + count + " boxes";
        if (type == J_FOOD)    return formatInt(count) + " crates of frozen food";
        if (type == J_RUSH)    return "A cooler, in a hurry";
        if (type == J_NIGHT)   return "Night freight, " + formatInt(count) + " crates";
        if (type == J_TOWN)    return "In town: " + formatInt(count) + (count == 1 ? " crate" : " crates");
        return "";
    }
}
Job job;                      // the active one
int stage = 0;                // 1 go and load, 2 deliver
array<Job@> board; int boardAt = -1; int boardSeed = -1;
array<int> cargoIds; array<float> cargoHealth;
float timeLeft = 0.f, comfort = 1.f; vector3 lastVel; bool riderIn = false; Ogre::SceneNode@ rider = null; int wreckId = -1, trailerId = -1; float waitTime = 0.f;

vector3 srcPoint() { return job.type == J_BOUNTY ? POLICE_AT[job.src] : @jobHome() != null ? jobHome().dp(0.5f, 0.5f) : job.type == J_TAXI ? GAS_STATIONS[job.src] + yawV(GAS_YAW[job.src], 9.5f, -11.5f) : job.type == J_TOW || job.type == J_LIFT ? GAS_STATIONS[job.src] + yawV(GAS_YAW[job.src], -17.f, -7.f) : DEPOT_STOCK[job.src]; }
// Around town: gas stations, stores, hospitals, the police and motels all wait for something. One number: which list, and which one of it
int dropCount(int list) { return list == 0 ? GAS_STATIONS.length() : list == 1 ? homes.length() : list == 2 ? HOSPITAL_AT.length() : list == 3 ? POLICE_AT.length() : list == 4 ? MOTEL_AT.length() : 0; }
bool dropGood(int d) { int l = d / 10000, i = d % 10000; return d >= 0 && i < dropCount(l) && (l != 1 || (homes[i].pub && !homes[i].annex && some(HK_COUNTER[homes[i].kind]))); }
/// Not in the street: up on the sidewalk beside it
vector3 curbBy(vector3 p) { vector3 w, u; float o = game.nearestLane(p, w, u); if (o < 0.f || o > 4.f) return p; vector3 r(-u.z, 0, u.x), a = w + r * 4.4f; a.y = game.getSurfaceHeight(vector3(a.x, w.y + 2.f, a.z)); return a; }
vector3 dropAt(int d) { int l = d / 10000, i = d % 10000; if (!dropGood(d)) return vector3(0, 0, 0); return l == 0 ? GAS_STATIONS[i] + yawV(GAS_YAW[i], 9.5f, -11.5f) : l == 1 ? homes[i].dp(0.5f, 2.6f) : l == 2 ? HOSPITAL_AT[i] : l == 3 ? curbBy(POLICE_AT[i]) : MOTEL_AT[i]; }
string dropName(int d) { int l = d / 10000, i = d % 10000; if (!dropGood(d)) return "nobody"; string w = whereIs(dropAt(d)); return (l == 0 ? "the gas station" : l == 1 ? homes[i].name() : l == 2 ? "the hospital" : l == 3 ? "the police" : "the motel") + " in " + w; }
/// Somewhere near, and not the same place every time
int pickDrop(vector3 from, float far)
{
    array<int> L; for (int l = 0; l < 5; l++) for (int i = 0; i < dropCount(l); i++) { int d = l * 10000 + i; if (!dropGood(d)) continue; float m = flat(dropAt(d), from); if (m > 420.f && m < far) L.insertLast(d); }
    return L.length() == 0 ? -1 : L[int(game.rangeRandom(0.f, float(L.length()) - 0.01f))];
}
float dstYaw() { return inTown(job.type) ? 0.f : DEPOT_YAW[job.dst]; }
vector3 dstPoint() { return job.first && job.type == J_HAUL ? FARM_ZONE : inTown(job.type) ? dropAt(job.dst) : job.type == J_BOUNTY ? POLICE_AT[job.dst] : job.type == J_REPO ? DEPOT_PARK[job.dst] : job.type == J_TAXI ? GAS_STATIONS[job.dst] : job.type == J_TOW || job.type == J_LIFT || job.type == J_TRAILER ? DEPOT_PARK[job.dst] : DEPOT_ZONE[job.dst]; }
string srcName() { return job.type == J_BOUNTY ? "police in " + POLICE_TOWN[job.src] : @jobHome() != null ? "house in " + jobHome().town : job.type == J_TAXI || job.type == J_TOW || job.type == J_LIFT ? stationName(job.src) + " gas station" : DEPOT_TOWN[job.src] + " depot"; }
string dstName() { return job.first && job.type == J_HAUL ? "Halvorsen Farm" : inTown(job.type) ? dropName(job.dst) : job.type == J_BOUNTY ? "police in " + POLICE_TOWN[job.dst] : job.type == J_TAXI ? stationName(job.dst) + " gas station" : DEPOT_TOWN[job.dst] + " depot"; }
string stationName(int i) { int best = 0; float bd = 1e9f; for (uint k = 0; k < DEPOT_TOWN.length(); k++) { float d = flat(DEPOT_PARK[k], GAS_STATIONS[i]); if (d < bd) { bd = d; best = k; } } return DEPOT_TOWN[best]; }

// ---------------------------------------------------------------- the board

int nearDepot(vector3 p)
{
    int best = 0; float bd = 1e9f;
    for (uint i = 0; i < DEPOT_PARK.length(); i++) { float d = flat(DEPOT_PARK[i], p); if (d < bd) { bd = d; best = i; } }
    return best;
}
int nearStationOf(int depot) { int best = 0; float bd = 1e9f; for (uint i = 0; i < GAS_STATIONS.length(); i++) { float d = flat(GAS_STATIONS[i], DEPOT_PARK[depot]); if (d < bd) { bd = d; best = i; } } return best; }

const float PAY = 1.35f;       // what work is worth around here
Job@ makeJob(int type, int depot)
{
    Job j; j.type = type;
    bool st = type == J_TAXI || type == J_TOW || type == J_LIFT;
    j.src = st ? nearStationOf(depot) : depot;
    // prefer places within 14 km, further away as reputation grows
    int path = pathOf(type); float far = 6000.f + 3000.f * level(path); bool law = type == J_REPO || type == J_BOUNTY || type == J_CLEAR; if (law && !makeLawJob(j, type, depot, far * 0.7f)) { j.type = J_NONE; return j; }
    if (inTown(type)) { j.dst = -1; if (type == J_RUSH) { array<int> L; for (uint i = 0; i < HOSPITAL_AT.length(); i++) { float m = flat(HOSPITAL_AT[i], DEPOT_PARK[depot]); if (m > 1800.f && m < 15000.f) L.insertLast(20000 + i); } if (L.length() > 0) j.dst = L[int(game.rangeRandom(0.f, float(L.length()) - 0.01f))]; } else for (float r = 3500.f; r < 7500.f && j.dst < 0; r += 1500.f) j.dst = pickDrop(DEPOT_PARK[depot], r); if (j.dst < 0) { j.type = J_NONE; return j; } float m = 0.f; j.km = game.roadTrip(DEPOT_PARK[depot], dropAt(j.dst), m) > 0.f ? m / 1000.f : flat(DEPOT_PARK[depot], dropAt(j.dst)) * 1.35f / 1000.f; law = true; }
    for (int tries = 0; tries < 40 && !law; tries++)
    {
        int d = int(game.rangeRandom(0.f, float(DEPOT_TOWN.length()) - 0.01f)); if (d == depot) continue;
        j.dst = type == J_TAXI ? nearStationOf(d) : d;
        j.km = flat(DEPOT_PARK[depot], DEPOT_PARK[d]) * 1.35f / 1000.f;
        if (j.km * 1000.f < far + tries * 500.f) break;
    }
    float bonus = PAY * (1.f + 0.12f * min(5, level(path)) + 0.05f * max(0, level(path) - 5));
    if (type == J_HAUL)    { j.count = 3 + int(game.rangeRandom(0, 3.9f)); j.cargo = "crate";         j.pay = 70 + 32 * j.km + 8 * j.count; }
    if (type == J_TOWN)    { j.count = 1 + int(game.rangeRandom(0, 2.9f)); j.cargo = "crate";         j.pay = 70 + 34 * j.km + 10 * j.count; }
    if (type == J_NIGHT)   { j.count = 3 + int(game.rangeRandom(0, 3.9f)); j.cargo = "crate";         j.pay = 1.45f * (70 + 32 * j.km + 8 * j.count); }
    if (type == J_FOOD)    { j.count = 3 + int(game.rangeRandom(0, 2.9f)); j.cargo = "crate";         j.pay = 110 + 46 * j.km + 12 * j.count; j.limit = 150 + j.km * 74; }
    if (type == J_RUSH)    { j.count = 1;                                  j.cargo = "crate_fragile"; j.pay = 150 + 62 * j.km; j.limit = 95 + j.km * 60; }
    if (type == J_FRAGILE) { j.count = 2 + int(game.rangeRandom(0, 2.9f)); j.cargo = "crate_fragile"; j.pay = 100 + 42 * j.km + 14 * j.count; }
    if (type == J_HEAVY)   { j.count = 2 + int(game.rangeRandom(0, 2.9f)); j.cargo = "crate_heavy";   j.pay = 120 + 48 * j.km + 20 * j.count; }
    if (type == J_TAXI)    { j.count = 1; j.pay = 35 + 30 * j.km; j.limit = 150 + j.km * 75; }
    if (type == J_TOW)     { j.count = 1; j.pay = 160 + 58 * j.km; }
    if (type == J_LIFT)    { j.count = 1; j.pay = 270 + 84 * j.km; }
    if (type == J_TRAILER) { j.count = 6 + int(game.rangeRandom(0, 4.9f)); j.cargo = "crate_heavy"; j.pay = 250 + 96 * j.km + 12 * j.count; }
    if (type == J_BLAST)   { j.count = 2 + int(game.rangeRandom(0, 1.9f)); j.cargo = "crate_blast";   j.pay = 270 + 80 * j.km; }
    if (type == J_CHEM)    { j.count = 2 + int(game.rangeRandom(0, 2.9f)); j.cargo = "drum";          j.pay = 230 + 70 * j.km; j.limit = 200 + j.km * 80; }
    j.pay = floor(j.pay * bonus / 5.f + 0.5f) * 5.f;
    return j;
}
/// The first job in the other towns: to the nearest one waiting for something that is worth the drive
void firstDrop(Job@ j)
{
    float bd = 1e9f; vector3 from = DEPOT_PARK[REDFIELD]; for (int l = 0; l < 3; l++) for (int i = 0; i < dropCount(l); i++) { int d = l * 10000 + i; if (!dropGood(d)) continue; float m = flat(dropAt(d), from); if (m > 650.f && m < bd) { bd = m; j.dst = d; } }
    j.type = J_TOWN; j.count = 3; float m = 0.f; j.km = game.roadTrip(from, dropAt(j.dst), m) > 0.f ? m / 1000.f : bd * 1.35f / 1000.f;
}
void openBoard(int depot)
{
    Paths@ way_ = cast<Paths>(featureOf("paths")); if (@way_ != null && way_.open() && job.type == J_NONE) { way_.ask(); return; }
    if (tutStep == 12)
    {
        board.resize(0); Job j; j.type = J_HAUL; j.src = REDFIELD; j.count = 4; j.cargo = "crate"; j.pay = 200; j.first = true;
        j.km = flat(DEPOT_PARK[REDFIELD], FARM_ZONE) * 1.35f / 1000.f; if (DEPOT_TOWN[REDFIELD] != "Redfield") firstDrop(j); board.insertLast(@j); boardSeed = -2;
    }
    else if (boardAt != depot || boardSeed != jobsDone())
    {
        boardAt = depot; boardSeed = jobsDone(); board.resize(0);
        array<int> kinds = {J_TOWN, J_TOWN, J_HAUL, J_HAUL, J_TAXI};
        if (level(0) >= 1) kinds.insertLast(J_FRAGILE);
        if (level(0) >= 2) kinds.insertLast(J_HEAVY);
        float hr = game.getHour(); if (level(0) >= 1 && (hr >= 19.f || hr < 5.f)) { kinds.insertLast(J_NIGHT); kinds.insertLast(J_NIGHT); } if (level(0) >= 1) kinds.insertLast(J_RUSH); if (level(0) >= 2) kinds.insertLast(J_FOOD);
        if (level(1) >= 1) kinds.insertLast(J_TAXI);
        if (jobsDone() >= 3 || level(2) >= 1) kinds.insertLast(J_TOW);
        if (jobsDone() >= 3 || rig.kind[S_BED] == "bed_tow") kinds.insertLast(J_LIFT);
        if (level(0) >= 1 || rig.kind[S_BED] == "bed_fifth") kinds.insertLast(J_TRAILER);
        if (jobsDone() >= 6 || level(3) >= 1) { kinds.insertLast(J_BLAST); kinds.insertLast(J_CHEM); }
        if (jobsDone() >= 2) kinds.insertLast(J_CLEAR); if (jobsDone() >= 3 || level(4) >= 1) kinds.insertLast(J_REPO); if (jobsDone() >= 4 || level(4) >= 1) kinds.insertLast(J_BOUNTY);
        for (uint i = 0; i < kinds.length(); i++) { Job@ j = makeJob(kinds[i], depot); if (j.type != J_NONE) board.insertLast(j); }
    }
    showBoard("JOB BOARD   " + DEPOT_TOWN[depot]);
}
int dutyLine = -1, trialsLine = -1;
void showBoard(string title)
{
    openMenu("board", title);
    if (coopGuest && coopTitle != "") { menuNote = "The two of you already have a job."; menuLine("Give up this job", "no pay"); return; }
    if (job.type != J_NONE) { menuNote = "You already have a job: " + job.title() + " to " + dstName() + "."; menuLine("Give up this job", "no pay"); return; }
    menuNote = "Trucking " + stars(0) + "   Taxi " + stars(1) + "   Recovery " + stars(2) + "   Hazard " + stars(3) + "   Law " + stars(4);
    for (uint i = 0; i < board.length(); i++)
    {
        Job@ j = board[i]; Job keep = job; job = j; string to = dstName(); job = keep;
        string where = to; if (j.type == J_REPO || j.type == J_CLEAR) where = homes[j.src].town; menuLine(PATH_NAME[pathOf(j.type)] + ": " + j.title() + (j.type == J_REPO || j.type == J_CLEAR || j.type == J_BOUNTY ? " in " + (j.type == J_BOUNTY ? POLICE_TOWN[j.src] : where) : " to " + to) + (bedMissing(j.type) == "" ? "" : "  (" + bedMissing(j.type) + ")"), kmText(j.km * 1000.f) + "   " + cash(j.pay * tipOf(j.type)));
    }
    dutyLine = -1; if (tutStep < 0) { dutyLine = board.length(); menuLine(duty ? "Taxi: go off duty" : "Taxi: go on duty and drive around, people wave you down", duty ? cash(dutyMade) : "meter and tips"); }
    trialsLine = -1; if (tutStep < 0) { trialsLine = menuItems.length(); menuLine("Time trials, town to town", "medals"); }
    if (tutStep < 0 && jobsDone() < 3 && level(2) < 1) menuLine("(Recovery work opens after 3 jobs)", "");
    else if (tutStep < 0 && jobsDone() < 6 && level(3) < 1) menuLine("(Hazard work opens after 6 jobs)", "");
}
/// Some work takes the right bed on the truck
string bedMissing(int type) { return type == J_LIFT && rig.kind[S_BED] != "bed_tow" ? "tow bed" : type == J_TRAILER && rig.kind[S_BED] != "bed_fifth" ? "fifth wheel bed" : ""; }
string stars(int path) { string s = ""; int l = level(path); for (int i = 0; i < 5; i++) s += i < l ? "*" : "-"; return l > 5 ? s + " +" + (l - 5) : s; }
void boardChoice(int n)
{
    if (job.type != J_NONE) { closeMenu(); failJob("Job dropped"); return; }
    if (coopGuest && coopTitle != "") { closeMenu(); game.coopSend("J\tdrop"); return; }
    if (n == trialsLine && n >= 0) { openTrials(); return; } if (n == dutyLine) { closeMenu(); if (coopGuest) bad("Only the host can go on taxi duty"); else setDuty(!duty); return; } if (n >= int(board.length())) return;
    if (duty) { endFare(); waitTime = 0; }
    if (bedMissing(board[n].type) != "") { bad("That one needs a " + bedMissing(board[n].type) + " on the truck. The parts computer sells them"); return; }
    if (coopGuest) { coopTake(board[n]); closeMenu(); boardSeed = -3; return; }
    job = board[n]; stage = 1; closeMenu(); boardSeed = -3;
    cargoIds.resize(0); timeLeft = 0; comfort = 1.f; riderIn = false; wreckId = -1; trailerId = -1; waitTime = 0;
    good("Job taken: " + job.title() + " to " + dstName()); startLawJob();
    if (tutStep == 12) nextStep();
    saveSoon();
}
bool truckEyed(BeamClass@ t) { return hasFrame(t) && hitTruck(t, vector3(-0.9f, 0.2f, -1.0f), vector3(rigOf(t).tail() + 0.1f, 1.9f, 1.0f)) >= 0.f; }
/// The board hangs on the wall behind the place in front of it, a step away: whichever way that is, the dot is on it when it's on a board's worth of wall there
bool boardEyed(vector3 b) { return on(b + vector3(0, 1.55f, 0), 1.3f); }
void offerBoards()
{
    if (shopMine() && flat(pos, garagePoint(4.0f, 5.4f)) < 1.6f) { if (tutStep < 0 && on(garagePoint(4.0f, 6.6f, 1.6f), 1.2f)) offer("board", "Look at the job board", 0.2f); return; }
    for (uint i = 0; i < DEPOT_BOARD.length(); i++)
        if (flat(pos, DEPOT_BOARD[i]) < 2.2f) { if ((tutStep < 0 || tutStep == 12) && boardEyed(DEPOT_BOARD[i])) offer("board", "Look at the job board", 0.2f); }
}

// ---------------------------------------------------------------- running a job

void spawnCargo(bool inTruck)
{
    cargoIds.resize(0); cargoHealth.resize(0);
    BeamClass@ t = actorById(truckId);
    for (int i = 0; i < job.count; i++)
    {
        vector3 at = DEPOT_STOCK[job.src] + yawV(DEPOT_YAW[job.src], (i / 3) * 0.9f, (i % 3) * 0.95f - 0.95f) + vector3(0, 0.05f, 0);
        ItemClass@ a = spawnItem(job.cargo, at, DEPOT_YAW[job.src]);
        if (@a == null) continue;
        cargoIds.insertLast(a.getId()); cargoHealth.insertLast(1.f);
        if (inTruck && @t != null) { carryId = a.getId(); vector3 w; if (freeSlot(t, a.getHalfSize().y, w)) a.carryTo(w, truckTurn(t)); carryId = -1; }
    }
}
vector3 yawV(float yaw, float x, float z) { float a = yaw * 0.0174533f; return vector3(x*cos(a) + z*sin(a), 0, -x*sin(a) + z*cos(a)); }

int cargoInBed(BeamClass@ t) { int n = 0; for (uint i = 0; i < cargoIds.length(); i++) { ItemClass@ a = itemById(cargoIds[i]); if (@a != null && cargoIds[i] != carryId && inBed(t, a.getPosition())) n++; } return n; }
int cargoInZone(BeamClass@ t)
{
    int n = 0;
    for (uint i = 0; i < cargoIds.length(); i++)
    {
        ItemClass@ a = itemById(cargoIds[i]); if (@a == null || cargoIds[i] == carryId) continue;
        vector3 p = a.getPosition(); if (flat(p, dstPoint()) < 5.5f && !inBed(t, p)) n++;
    }
    return n;
}
float cargoShape() { float s = 0; for (uint i = 0; i < cargoHealth.length(); i++) s += cargoHealth[i]; return cargoHealth.length() == 0 ? 1.f : s / cargoHealth.length(); }

string jobTitle = "", jobSays = "";      // for the other half of a co-op game
void updateJob(float dt)
{
    if (coopGuest) { if (coopTitle != "") { objTitle = coopTitle; objText = coopText; if (coopMark != "") mark(coopMarkAt, coopMark); } return; }        // the host's game runs the job
    runJob(dt); jobTitle = objTitle; jobSays = objText;
}
void runJob(float dt)
{
    if (job.type == J_NONE) { dutyFrame(actorById(truckId), dt); return; }
    BeamClass@ t = actorById(truckId); if (@t == null) return;
    vector3 tp = t.getVehiclePosition(); bool stopped = abs(t.getSpeed()) < 0.6f;
    objTitle = "JOB: " + job.title() + "   " + cash(job.pay);
    if (job.limit > 0.f && stage == 2)
    {
        timeLeft -= dt; objTitle += "   " + clock(timeLeft);
        if (timeLeft < -job.limit * 0.5f) { failJob("Way too late, job lost"); return; }
    }
    if (job.type == J_TAXI) { taxi(t, tp, stopped, dt); return; }
    if (job.type == J_TOW || job.type == J_LIFT)  { tow(t, dt); return; }
    if (job.type == J_TRAILER) { haulTrailer(t, dt); return; }
    if (job.type == J_REPO) { repo(t, dt); return; }
    if (job.type == J_BOUNTY) { bounty(t, tp, dt); return; }
    if (job.type == J_CLEAR && clearOut(t)) return;

    // ---- crates and drums ----
    if (stage == 1)
    {
        if (cargoIds.length() == 0 && flat(tp, DEPOT_STOCK[job.src]) < 220.f) spawnCargo(false);
        int n = cargoIds.length() == 0 ? 0 : cargoInBed(t);
        if (loadRoom(t) < job.count) { objText = "This truck can't take " + job.count + " of those. It needs a pickup bed, a flatbed, or a van or SUV with seats out."; unmark(); return; }
        if (flat(tp, DEPOT_STOCK[job.src]) > 30.f) { objText = "Drive to the " + srcName() + " and park near the stacked cargo."; mark(DEPOT_PARK[job.src], srcName()); return; }
        objText = (closedBody(rigOf(t).kind[S_CAB]) ? "Load the cargo in the back: " : "Load the cargo into the bed: ") + n + " of " + job.count + ". Pick one up with E, walk to the back of the truck, open it if it is shut, and press E to load.";
        mark(DEPOT_STOCK[job.src], "Cargo");
        if (n >= int(cargoIds.length()) && n > 0) { stage = 2; timeLeft = job.limit; good("All loaded. Drive like it's paid for by the piece"); saveSoon(); }
        else if (@me == null && carryId < 0 && !job.first && flat(pos, tp) < 6.f && offId == "" && truckEyed(t)) offer("crewload", "Have the dock crew load it, $10", 3.f, 1.5f);
        return;
    }
    watchCargo(t, dt);
    if (job.type == J_NONE) return;
    float d = flat(tp, dstPoint());
    int down = cargoInZone(t); int left = int(cargoIds.length());
    if (left == 0) { failJob("The cargo is gone"); return; }
    mark(dstPoint(), dstName());
    if (d > 30.f) { objText = "Deliver to " + dstName() + ", " + kmText(d) + " as the crow flies." + (needsCare() ? "\nCargo condition " + pct(cargoShape()) + ". Easy on the bumps." : ""); }
    else objText = (inTown(job.type) ? "Unload at the marker: " : "Unload inside the yellow box: ") + down + " of " + left + " down.";
    if (d < 14.f && @me == null && carryId < 0 && !job.first && down < left && flat(pos, tp) < 6.f && offId == "" && truckEyed(t)) offer("crewunload", "Have the dock crew unload it, $10", 3.f, 1.5f);
    if (down >= left)
    {
        float shape = needsCare() ? cargoShape() : 1.f;
        float p = job.pay * float(left) / float(job.count) * (0.35f + 0.65f * shape);
        if (job.limit > 0 && timeLeft < 0) p *= 0.6f;
        finishJob(p, left < job.count ? "short " + (job.count - left) : shape < 0.7f ? "with damage" : "delivered");
    }
}
bool needsCare() { return job.type == J_FRAGILE || job.type == J_CLEAR || job.type == J_BLAST; }
string clock(float s) { bool late = s < 0; if (late) s = -s; int m = int(s) / 60, x = int(s) % 60; return (late ? "LATE " : "") + m + ":" + (x < 10 ? "0" : "") + x; }

/// Lost and damaged cargo
void watchCargo(BeamClass@ t, float dt)
{
    vector3 tp = t.getVehiclePosition();
    for (uint i = 0; i < cargoIds.length(); i++)
    {
        ItemClass@ a = itemById(cargoIds[i]); if (@a == null) { cargoIds.removeAt(i); cargoHealth.removeAt(i); return; }
        float jolt = a.takeHardestHit(), soft = 1.6f;       // m/s of sudden stop; ordinary driving stays below this
        if (cargoIds[i] == carryId) continue;
        if (jolt > soft && needsCare())
        {
            cargoHealth[i] = clamp(cargoHealth[i] - (jolt - soft) * 0.07f, 0, 1);
            if (job.type == J_BLAST && jolt > 7.f) { blast(t, a); return; }
        }
        if (a.getPosition().distance(tp) > 90.f && flat(a.getPosition(), dstPoint()) > 30.f && flat(a.getPosition(), srcPoint()) > 30.f)
        {
            bad("Lost some cargo on the road"); dropItem(cargoIds[i]); cargoIds.removeAt(i); cargoHealth.removeAt(i); return;
        }
    }
}
/// It says "handle with care" on the side for a reason
void blast(BeamClass@ t, ItemClass@ a)
{
    Rig@ r = rigOf(t); array<string> panels = {"hood", "door_FL", "door_FR", "tailgate", "fender_L", "fender_R", "bumper_rear"};
    vector3 v = frameVel(t);
    for (uint i = 0; i < panels.length(); i++)
    {
        int p = slotOf(panels[i]); if (!r.has(p)) continue;
        ItemClass@ d = spawnItem(r.kind[p], fromTruck(t, r.slotPos(p)) + vector3(0, 1.6f + 0.2f * i, 0), truckYaw(t), r.cond[p]);
        if (@d != null) { paintItem(d, r.c1[p], r.c2[p], 1.f); d.setVelocity(v + vector3(game.rangeRandom(-5, 5), game.rangeRandom(6, 11), game.rangeRandom(-5, 5))); }
        r.kind[p] = "";
    }
    for (int i = 0; i < 4; i++) r.cond[S_WHEEL[i]] *= 0.5f;
    r.dirtAll(1.f); refit(r); failJob("BOOM. The panels went that way");
}

void taxi(BeamClass@ t, vector3 tp, bool stopped, float dt)
{
    if (!riderIn)
    {
        if (stage == 1 && riderId < 0 && flat(tp, srcPoint()) < 200.f) { vector3 g = srcPoint(); g.y = game.getGroundHeight(vector3(g.x, g.y + 3.f, g.z)); riderId = game.addPerson("", g, game.rangeRandom(0.f, 6.2f)); }
        float d = flat(tp, srcPoint()); objText = "Pick up your passenger at the " + srcName() + ". Stop next to them."; mark(srcPoint(), "Passenger");
        if (d < 9.f && stopped && @me != null) { waitTime += dt; objText = "Passenger getting in..."; if (riderId >= 0) game.directPerson(riderId, 1, fromTruck(t, vector3(1.45f, 0, -1.35f)), 2.0f); } else waitTime = 0;
        if (waitTime > 1.f && (riderId < 0 || game.personState(riderId) == 2 || waitTime > 9.f)) { play("door_open", pos, 0.7f); play("door_shut", pos, 0.7f); if (riderId >= 0) game.directPerson(riderId, 4, vector3(float(truckId), 0, 0), 0.f); riderIn = true; stage = 2; timeLeft = job.limit; comfort = 1.f; lastVel = frameVel(t); good("\"" + dstName() + ", please. No rush. Well, some rush.\""); }
        return;
    }
    vector3 v = frameVel(t); vector3 dv = v - lastVel; lastVel = v; dv.y *= 0.5f;
    if (dt > 0.001f && dt < 0.12f) { float g = dv.length() / dt / 9.81f; if (g > 0.55f) comfort = clamp(comfort - (g - 0.55f) * dt * 0.10f, 0, 1); }
    objText = "Take your passenger to the " + dstName() + ".\nRide comfort " + pct(comfort); mark(dstPoint(), dstName());
    if (flat(tp, dstPoint()) < 16.f && stopped) { waitTime += dt; if (waitTime > 1.f) { float tip = timeLeft > 0 ? job.pay * 0.35f * comfort : 0; finishJob((timeLeft > 0 ? job.pay : job.pay * 0.7f) + tip, tip > 5 ? "fare and a " + cash(tip) + " tip" : "fare, no tip"); } }
    else waitTime = 0;
}
int riderId = -1;
void dropRider()
{
    if (riderId < 0) return; BeamClass@ t = actorById(truckId); if (riderIn && @t != null) { play("door_shut", pos, 0.7f); vector3 o = fromTruck(t, vector3(1.5f, 0, -1.6f)); game.directPerson(riderId, 1, o + (o - fromTruck(t, vector3(1.5f, 0, 0))) * 9.f, 1.5f); } letGo(riderId); riderId = -1;
}

void tow(BeamClass@ t, float dt)
{
    vector3 at = srcPoint(); vector3 tp = t.getVehiclePosition();
    BeamClass@ w = actorById(wreckId);
    if (@w == null)
    {
        if (flat(tp, at) < 300.f && wreckId < 0)
        {
            at.y = game.getGroundHeight(vector3(at.x, at.y + 3.f, at.z)) + 0.4f;
            Rig r; r.preset(int(game.rangeRandom(0, 6.9f))); int c = int(game.rangeRandom(0, 11.9f)); r.paintAll(PAINT_COL[c], PAINT_COL[8]); r.dirtAll(0.8f);
            if (job.type == J_LIFT) { int k = int(game.rangeRandom(0, 1.99f)); r.kind[S_WHEEL[k]] = r.kind[S_PADS[k]] = r.kind[S_BRAKE[k]] = ""; }
            @w = spawnRigAt(r, at, GAS_YAW[job.src] + 180);
            if (@w != null) { wreckId = w.getInstanceId(); applyRig(r, w); }
        }
        objText = "A pickup broke down at the " + srcName() + ". Go and get it."; mark(at, "Breakdown"); return;
    }
    float toDst = flat(w.getVehiclePosition(), dstPoint());
    if (flat(w.getVehiclePosition(), srcPoint()) < 25.f) { objText = job.type == J_LIFT ? "It has a front wheel missing. Back the tow bar up to its front end, stop and press E to lift it." : rig.kind[S_BED] == "bed_tow" ? "Back the tow bar up to either end of it, stop and press E." : "Back up to the broken pickup, stop within 10 m and press G to hook up the tow rope."; mark(w.getVehiclePosition(), "Breakdown"); return; }
    stage = 2; bool held = @pulledBy(w) != null; objText = held || job.type == J_LIFT ? "Tow it to the " + dstName() + ".\nIn the yard: stop and hold E to set it down." : "Tow it to the " + dstName() + ". Pull away gently and keep the rope tight.\nPress G to unhook once it's in the yard."; mark(dstPoint(), dstName());
    if (toDst < 14.f && !held && w.getSpeed() < 0.5f && abs(t.getSpeed()) < 0.5f) { waitTime += dt; if (waitTime > 1.5f) finishJob(job.pay, "towed in"); } else waitTime = 0;
}

/// Fifth wheel work: hook up at one depot, drop it at another
void haulTrailer(BeamClass@ t, float dt)
{
    BeamClass@ w = actorById(trailerId); vector3 spot = DEPOT_PARK[job.src] + yawV(DEPOT_YAW[job.src], 3.f, 7.2f);
    if (@w == null)
    {
        if (flat(t.getVehiclePosition(), spot) < 260.f && trailerId < 0)
        {
            float yaw = DEPOT_YAW[job.src] + 180.f; spot.y = game.getGroundHeight(vector3(spot.x, spot.y + 2.f, spot.z)) + 0.1f;
            @w = game.spawnRig("rigit_trailer.truck", spot, yaw, "");
            if (@w != null)
            {
                trailerId = w.getInstanceId(); actors.insertLast(w); w.setParkingBrake(true); cargoIds.resize(0); cargoHealth.resize(0);
                for (int i = 0; i < job.count; i++) { ItemClass@ a = spawnItem(job.cargo, spot + yawV(yaw, 3.0f + (i / 2) * 1.05f, i % 2 == 0 ? -0.5f : 0.5f) + vector3(0, 1.1f, 0), yaw); if (@a != null) { cargoIds.insertLast(a.getId()); cargoHealth.insertLast(1.f); } }
            }
        }
        objText = "Pick up the loaded trailer at the " + srcName() + "."; mark(spot, "Trailer"); return;
    }
    bool held = @pulledBy(w) != null; vector3 at = w.getVehiclePosition(); int on = 0;
    for (uint i = 0; i < cargoIds.length(); i++) { ItemClass@ a = itemById(cargoIds[i]); if (@a != null && a.getPosition().y > nodeAt(w, "tl_e2R").y - 0.2f && flat(a.getPosition(), nodeAt(w, "tl_e2R")) < 4.6f) on++; }
    if (!held && flat(at, dstPoint()) > 20.f) { objText = "Back the fifth wheel under the trailer's neck, stop and press E to lock it."; mark(nodeAt(w, "tl_K"), "Kingpin"); return; }
    if (stage < 2) { stage = 2; good("Loaded trailer on. Swing wide"); saveSoon(); }
    objText = "Take the trailer to the " + dstName() + ". " + on + " of " + job.count + " loads on it.\nIn the yard: stop and hold E to drop it."; mark(dstPoint(), dstName());
    if (!held && flat(at, dstPoint()) < 20.f && w.getSpeed() < 0.5f) { waitTime += dt; if (waitTime > 1.f) finishJob(job.pay * float(on) / float(job.count), on < job.count ? "short " + (job.count - on) : "trailer delivered"); } else waitTime = 0;
}

void clearJob()
{
    endLawJob();
    if (trailerId >= 0 && @actorById(trailerId) != null) { BeamClass@ h = pulledBy(actorById(trailerId)); if (@h != null) h.setHookGroupLocked(PLATE, false); removeActor(trailerId); }
    trailerId = -1;
    for (uint i = 0; i < cargoIds.length(); i++) { if (cargoIds[i] == carryId) carryId = -1; if (@itemById(cargoIds[i]) != null) dropItem(cargoIds[i]); }
    cargoIds.resize(0); cargoHealth.resize(0); dropRider();
    if (wreckId >= 0 && @actorById(wreckId) != null) removeActor(wreckId);
    wreckId = -1; Job none; job = none; stage = 0; unmark(); saveSoon();
}
void failJob(string why) { bool f = job.first; clearJob(); bad(why); if (f && tutStep >= 0) { tutStep = 12; } }
void finishJob(float pay, string how)
{
    int path = pathOf(job.type); int before = level(path); if (tipPath == path && !job.first) { pay *= 1.25f; how += ", with Darlene's tip"; tipPath = -1; } rep[path]++; bool f = job.first; clearJob();
    earn(floor(pay + 0.5f), how);
    if (level(path) > before) { int l = level(path); good("+" + cash(pay) + "  " + how + ".  " + PATH_NAME[path] + ": you're " + RANK[l] + " now"); if (RANK_GIFT[l] > 0) { money += RANK_GIFT[l]; phoneText("The depot", rep[path] + " jobs in " + lower(PATH_NAME[path]) + ". You're " + RANK[l] + " around here. The bosses put " + cash(RANK_GIFT[l]) + " in your account."); } }
    if (f && tutStep >= 0) nextStep();
}
bool jobAction(string id)
{
    BeamClass@ t = actorById(truckId); if (lawAction(id)) return true;
    if (id == "board") { openBoard(nearDepot(pos)); return true; }
    if (id == "crewload" && @t != null)
    {
        if (!spend(10, "the dock crew")) return true;
        for (uint i = 0; i < cargoIds.length(); i++)
        {
            ItemClass@ a = itemById(cargoIds[i]); vector3 w; if (@a == null || inBed(t, a.getPosition())) continue;
            carryId = cargoIds[i]; if (freeSlot(t, a.getHalfSize().y, w)) a.carryTo(w, truckTurn(t)); carryId = -1;
        }
        return true;
    }
    if (id == "crewunload")
    {
        if (!spend(10, "the dock crew")) return true;
        for (uint i = 0; i < cargoIds.length(); i++) { ItemClass@ a = itemById(cargoIds[i]); if (@a != null) a.carryTo(dstPoint() + yawV(dstYaw(), float(i / 3) * 0.95f - 1.f, float(i % 3) * 1.f - 1.f) + vector3(0, 0.4f, 0), yawQ(dstYaw())); }
        return true;
    }
    return false;
}
