// Rig It: co-op, what a save knows about everybody who was ever in it. Included by rigit_list_home.as.
//
// The host's save is the truth. In it every friend has a tree of his own, one value in a line, to look at and to repair with any text editor. [players] holds it as it is,
// [players_prev] as it was when he last came, which is used if the first one is damaged. His number is the one in his coop_me.txt: two friends of the same name are two players.
//   <number>.meta.       v: which table wrote it   no: goes up with every change   ticket: of the last handing over   name   first, last: day of this game   minutes   visits
//   <number>.<part>.     body, look, inventory, job, best, map, camp, garage, habits: see PL_TABLE
//   <number>.progress.   <feature>.<key>, whatever a feature about the player saves
// The host's own stay in [game] under the names they always had, plTree(db.pack("")) shows them as the same tree. A friend's game gets the save with his record laid over the host's
// things (adopt), plays, and tells what has changed (line g). The record goes on only from the one that was handed over, without a gap: a game that couldn't read it can't write it.
//
// Whose is what is in a save?
//   the player's    everything in PL_TABLE, look_, and the features in PL_HIS
//   a vehicle's     PL_CAR: the one the host drives; all the others, the friends' too, with number and owner in trade_
//   the world's     PL_WORLD: garage, things lying about, clock, radios, homes, shops and flats (with whose they are), and the features in PL_ALL
// A new feature says it itself with keptFor(): 1 the player's, 2 the world's. Who says nothing counts as the player's, and the log says so.

const string PL = "players", PL_PREV = "players_prev"; const int PL_V = 1;
/// The name in the save, the part of the record, what it is (f number, i whole number, b yes or no, v place, s text), and what a newcomer has. *: many of them, numbered
const array<string> PL_TABLE = {
    "money body f 800", "health body f 1", "awake body f 0", "hide body f 0", "playerPos body v", "placedOn body i",
    "packKind inventory i -1", "packOwn inventory i 0", "packs inventory i 0", "pack* inventory s", "bar* inventory s",
    "jobType job i -1", "jobSrc job i 0", "jobHome job s none", "jobDst job i 0", "jobCount job i 0", "jobCargo job s none", "jobPay job f 0", "jobLimit job f 0", "jobLeft job f 0", "jobFirst job b false", "jobStage job i 0", "jobCrates job s -", "duty job b false", "tipPath job i -1", "rep* job i",
    "dgBest best f 0", "trial* best f", "shown best i -1", "way map v -1 0 -1", "mapShow map s v", "tent camp i -1", "fire camp i -1",
    "own_car garage i 0", "own_sales garage s -", "dome habits i 2", "radioVol habits f 1", "portVol habits f 0.8" };
const array<string> PL_HIS = {"paths", "fish", "wild", "tavern", "hoops", "bench", "junk", "phone", "metal", "horseshoe", "trouble", "cabin", "outfit"}, PL_ALL = {"furn", "shops", "trade", "work", "trailers", "bikes"};
const array<string> PL_CAR = {"frame", "odo", "engineKm", "trim", "panels", "adj", "slot_", "truck", "fuel", "oil", "water", "transFluid", "clutch", "heat", "psi", "prop", "deco", "about", "paint", "dirt", "wheels", "padsOn", "parts", "tyre", "pads", "part"};
const array<string> PL_WORLD = {"version", "world", "goodTires", "soundTires", "drainPan", "home", "keys", "step", "item", "hour", "day", "shopLight", "yardLight", "radio", "portOn", "portAt", "stored", "store", "flat", "placed", "origin", "players_", "cp", "coop_"};

class PlRow { string key, part, kind, init; bool many = false; }
array<PlRow@> plRows; dictionary plOf;
void plTable()
{
    if (plRows.length() > 0) return;
    for (uint i = 0; i < PL_TABLE.length(); i++)
    {
        array<string>@ f = PL_TABLE[i].split(" "); PlRow r; r.key = f[0]; r.part = f[1]; r.kind = f[2]; for (uint k = 3; k < f.length(); k++) r.init += (k > 3 ? " " : "") + f[k];
        if (r.key.substr(r.key.length() - 1) == "*") { r.many = true; r.key = r.key.substr(0, r.key.length() - 1); } plRows.insertLast(@r); if (!r.many) plOf.set(r.key, @r);
    }
}
bool plNumber(string s, bool whole)
{
    bool some = false; for (uint i = 0; i < s.length(); i++) { uint8 c = s[i]; if (c >= 48 && c <= 57) some = true; else if (c == 45 && (i == 0 || !whole)) continue; else if (whole || (c != 46 && c != 43 && c != 101)) return false; } return some && s.length() < 24;
}
PlRow@ plRow(string key)
{
    plTable(); PlRow@ r = null; if (plOf.get(key, @r)) return r;
    for (uint i = 0; i < plRows.length(); i++) if (plRows[i].many && key.findFirst(plRows[i].key) == 0) { string n = key.substr(plRows[i].key.length()); if (plNumber(n, true) && n.substr(0, 1) != "-") return plRows[i]; } return null;
}
int plWhose(Feature@ f) { int w = f.keptFor(); return w != 0 ? w : PL_HIS.find(f.id) >= 0 ? 1 : PL_ALL.find(f.id) >= 0 ? 2 : 0; }
/// The name in the save -> its place in the tree, "" if it isn't about a player. And back
string plPath(string key)
{
    PlRow@ r = plRow(key); if (@r != null) return r.part + "." + key; int q = key.findFirst("_"); if (q < 1) return ""; string a = key.substr(0, q); if (a == "look") return "look." + key.substr(q + 1);
    Feature@ f = featureOf(a); return @f == null || plWhose(f) == 2 ? "" : "progress." + a + "." + key.substr(q + 1);
}
string plKey(string path)
{
    int q = path.findFirst("."); if (q < 1) return ""; string a = path.substr(0, q), r = path.substr(q + 1); if (a == "look") return "look_" + r; if (a != "progress") return a == "meta" ? "" : r;
    q = r.findFirst("."); return q < 1 ? "" : r.substr(0, q) + "_" + r.substr(q + 1);
}
/// Lines "name=value" of a save -> of the tree, only what is about a player. And back
string plTree(string flat_) { string o; array<string>@ l = flat_.split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); string p = q < 1 ? "" : plPath(l[i].substr(0, q)); if (p != "") o += p + l[i].substr(q) + "\n"; } return o; }
string plFlat(string tree) { string o; array<string>@ l = tree.split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); string k = q < 1 ? "" : plKey(l[i].substr(0, q)); if (k != "") o += k + l[i].substr(q) + "\n"; } return o; }
/// Can that be the value of it?
bool plGood(string path, string v)
{
    PlRow@ r = plRow(plKey(path)); string kind = @r != null ? r.kind : path.findFirst("look.") == 0 ? "i" : "s"; if (kind == "s") return true; if (kind == "b") return v == "true" || v == "false";
    array<string>@ a = v.split(" "); if (a.length() != (kind == "v" ? 3 : 1)) return false; for (uint i = 0; i < a.length(); i++) if (!plNumber(a[i], kind == "i")) return false; return true;
}

// ---------------------------------------------------------------- the records in the save
string plPack(LocalStorageClass@ d, string part, string head) { d.changeSection(part); string s = d.pack(head); d.changeSection("game"); return s; }
void plPut(LocalStorageClass@ d, string part, string id, string tree) { d.changeSection(part); d.unpack(tree, id + "."); d.changeSection("game"); }
void plWipe(LocalStorageClass@ d, string part, string id, bool meta) { array<string>@ l = plPack(d, part, id + ".").split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q > 0 && (meta || l[i].findFirst("meta.") != 0)) d.delete(part + "." + id + "." + l[i].substr(0, q)); } }
void plCopy(LocalStorageClass@ d, string from, string to, string id) { string s = plPack(d, from, id + "."); plWipe(d, to, id, true); plPut(d, to, id, s); }
array<string> plAll(LocalStorageClass@ d, string part) { array<string> o; array<string>@ l = plPack(d, part, "").split("\n"); for (uint i = 0; i < l.length(); i++) if (l[i].findFirst(".") == 8 && o.find(l[i].substr(0, 8)) < 0) o.insertLast(l[i].substr(0, 8)); return o; }
/// 0: he has none, 1: it is whole, 2: something in it can't be right, and what
int plState(LocalStorageClass@ d, string part, string id, string &out why)
{
    why = "there is none"; string s = plPack(d, part, id + "."), h = part + "." + id + "."; if (s == "") return 0; why = ""; int gone = 0; plTable();
    array<string>@ l = s.split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q < 1 || l[i].findFirst("meta.") == 0) continue; if (!plGood(l[i].substr(0, q), l[i].substr(q + 1))) { why = l[i]; return 2; } }
    for (uint i = 0; i < plRows.length(); i++) { PlRow@ r = plRows[i]; if (r.many || d.exists(h + r.part + "." + r.key)) continue; gone++; if (r.key == "money" || r.key == "playerPos" || r.key == "packs") { why = "no " + r.key; return 2; } }
    if (!d.exists(h + "meta.no") || !plNumber(d.getString(h + "meta.no"), true)) { why = "no count"; return 2; } if (gone > 3 && d.getInt(h + "meta.v") >= PL_V) { why = gone + " lines are gone"; return 2; }
    int n = d.getInt(h + "inventory.packs"); for (int i = 0; i < n; i++) if (!d.exists(h + "inventory.pack" + i)) { why = "the pack is short of number " + i; return 2; } return 1;
}
/// What isn't in it is what a newcomer has: his place is next to the host, his shirt has another color
void plFill(LocalStorageClass@ d, string id, int who)
{
    string h = PL + "." + id + "."; plTable(); for (uint i = 0; i < plRows.length(); i++)
    {
        PlRow@ r = plRows[i]; string k = h + r.part + "." + r.key; if (r.many || d.exists(k)) continue;
        if (r.key == "playerPos") d.setVector3(k, d.getVector3("playerPos") + vector3(1.f + 0.7f * (who / 2), 0.1f, who % 2 == 0 ? -0.6f : 0.6f)); else if (r.key == "placedOn") d.setInt(k, WORLD_NO); else d.setString(k, r.init);
    }
    for (int i = 0; i < BAR_N; i++) if (!d.exists(h + "inventory.bar" + i)) d.setString(h + "inventory.bar" + i, "-");
    for (int i = 0; i < LK_N; i++) if (!d.exists(h + "look." + LK_KEY[i]) && d.exists("look_" + LK_KEY[i])) d.setInt(h + "look." + LK_KEY[i], i == LK_TOPC ? (d.getInt("look_topc") + 2 + who % 5) % 8 : d.getInt("look_" + LK_KEY[i]));
    if (!d.exists(h + "meta.no")) d.setInt(h + "meta.no", 0); if (!d.exists(h + "meta.first")) d.setInt(h + "meta.first", dayCount + 1); d.setInt(h + "meta.v", PL_V);
}
void forgetKeys(LocalStorageClass@ d, string head) { array<string>@ l = d.pack(head).split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q > 0) d.delete(head + l[i].substr(0, q)); } }
/// Up to 0.6.3 it lay about as cp<number>_...: that goes over once, and then it is gone from there
void plCarry(LocalStorageClass@ d, string id)
{
    string head = "cp" + id + "_", old = d.pack(head), why; if (old == "") return;
    if (plState(d, PL, id, why) == 0)
    {
        string t; if (!d.exists(head + "own") && !d.exists(head + "money"))      // up to 0.5.3 he had what the host had, and keeps that. Only not what would be there twice: parcels on their way, fish in the cooler, a debt, a job
        {
            array<string>@ l = plTree(d.pack("")).split("\n"); const array<string> NOT = {"body.", "garage.", "camp.", "job.job", "job.duty", "job.tip", "map.way", "inventory.", "progress.phone.", "progress.junk.", "progress.fish.kept"};
            for (uint i = 0; i < l.length(); i++) { bool no = l[i] == ""; for (uint k = 0; k < NOT.length() && !no; k++) no = l[i].findFirst(NOT[k]) == 0; if (!no) t += l[i] + "\n"; }
        }
        plPut(d, PL, id, t + plTree(old)); d.setInt(PL + "." + id + ".meta.no", 1); plFill(d, id, plAll(d, PL).length()); plCopy(d, PL, PL_PREV, id); game.log("[RigIt] player " + id + ": carried over from before, $" + num(d.getFloat(PL + "." + id + ".body.money")));
    }
    forgetKeys(d, head);
}
void plCarryAll(LocalStorageClass@ d)
{
    array<string>@ l = d.pack("cp").split("\n"); string last; for (uint i = 0; i < l.length(); i++) { if (l[i].findFirst("_") != 8) continue; string id = l[i].substr(0, 8); if (id == last) continue; last = id; bool hex = true; for (uint k = 0; k < 8; k++) { uint8 c = id[k]; if (!(c >= 48 && c <= 57 || c >= 97 && c <= 102)) hex = false; } if (hex) plCarry(d, id); }
}
/// Host: a friend comes, and his record goes over with the save. If it is damaged, the one before it takes its place
void plHand(LocalStorageClass@ d, string id)
{
    plCarry(d, id); string why, w2, h = PL + "." + id + "."; int s = plState(d, PL, id, why), p = plState(d, PL_PREV, id, w2);
    if (s != 1 && p == 1) { plCopy(d, PL_PREV, PL, id); game.log("[RigIt] player " + id + ": his record is damaged (" + why + "), the one before it is used"); phoneText("Co-op", "What your save says about " + (d.exists(h + "meta.name") ? d.getString(h + "meta.name") : "a friend") + " was damaged. He gets what he had the time before."); }
    else if (s == 2) { game.log("[RigIt] player " + id + ": his record is damaged (" + why + "), what can be read of it is used"); array<string>@ l = plPack(d, PL, id + ".").split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q > 0 && l[i].findFirst("meta.") != 0 && !plGood(l[i].substr(0, q), l[i].substr(q + 1))) d.delete(h + l[i].substr(0, q)); } }
    int visits = d.exists(h + "meta.visits") ? d.getInt(h + "meta.visits") + 1 : 1; plFill(d, id, s == 0 ? int(plAll(d, PL).length()) + 1 : 1); int packs = d.getInt(h + "inventory.packs"); for (int i = 0; i < packs; i++) if (!d.exists(h + "inventory.pack" + i)) { d.setInt(h + "inventory.packs", i); break; }
    d.setInt(h + "meta.visits", visits); d.setString(h + "meta.ticket", visits + "-" + int(game.rangeRandom(100000.f, 999999.f))); plCopy(d, PL, PL_PREV, id); game.log("[RigIt] player " + id + ": handed over, number " + d.getInt(h + "meta.no") + ", $" + num(d.getFloat(h + "body.money")));
}

Players@ thePlayers;
class Players : Feature
{
    LocalStorageClass@ book, box; dictionary told; array<string> mine; string ticket = "", last = "", quick = "", why = ""; int no = 0, car = 0; float tQuick = 0.f, tAll = 0.f, tMinute = 60.f; bool lost = false, fresh = false, crates = false; vector3 wayWas;
    Players() { id = "players"; @thePlayers = this; }
    int keptFor() override { return 2; }

    // ---------------------------------------------------------------- a friend's game
    /// Before anything is read: what is about the host goes out of the save, and his own record comes in its place
    void adopt(LocalStorageClass@ d)
    {
        string me_ = game.coopSelf(), h = PL + "." + me_ + "."; told.deleteAll(); mine.resize(0); last = quick = ticket = ""; crates = fresh = false; no = car = 0; lost = plState(d, PL, me_, why) != 1 || !d.exists("version") || !d.exists(h + "meta.ticket");
        if (lost) { game.log("[RigIt] what the host's save says about me can't be read: " + why); return; } ticket = d.getString(h + "meta.ticket"); no = d.getInt(h + "meta.no"); fresh = no == 0; vector3 host = d.getVector3("playerPos");
        array<string>@ l = d.pack("").split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q > 0 && plPath(l[i].substr(0, q)) != "") d.delete(l[i].substr(0, q)); }
        string t = plPack(d, PL, me_ + "."); @l = t.split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q > 0 && l[i].findFirst("meta.") != 0) told.set(l[i].substr(0, q), l[i].substr(q + 1)); } d.unpack(plFlat(t), "");
        if (d.getInt("placedOn") != WORLD_NO) d.setVector3("playerPos", host + vector3(1.f, 0.1f, 0.6f)); d.setString("placed", spot(d.getVector3("playerPos")) + " " + WORLD_NO); d.setInt("step", -1); d.setBool("keys", true); wayWas = d.getVector3("way"); car = d.getInt("own_car");
        int j = d.getInt("jobType"); crates = d.getInt("jobStage") == 2 && d.getString("jobCargo") != "none" && j != J_TRAILER && j != J_CLEAR && j != J_REPO && j != J_BOUNTY; if (crates) d.setInt("jobStage", 1);      // they go onto his truck, and he hasn't got it yet
    }
    /// Everything that is about me, under the names a save has for it
    void write(LocalStorageClass@ d)
    {
        d.setString("money", num(money + (buyWhat != "" ? buyCost : 0.f))); d.setFloat("health", floor(health * 50.f) / 50.f); d.setFloat("awake", floor(awake * 50.f) / 50.f); d.setInt("hide", int((poState >= PO_CHASE ? HIDE_FOR : poHide) / 5.f + 0.9f) * 5);
        BeamClass@ t = game.coopRiding() ? carOf(game.coopRidesIn()) : actorById(truckId); vector3 p = (@me != null || game.coopRiding()) && @t != null ? fromTruck(t, vector3(1.3f, 0, 1.6f)) : pos; d.setVector3("playerPos", vector3(floor(p.x + 0.5f), p.y, floor(p.z + 0.5f))); d.setInt("placedOn", WORLD_NO);
        savePack(d); saveLook(d); saveFun(d); saveOwnSales(d); for (int i = 0; i < BAR_N; i++) d.setString("bar" + i, bar_[i] == "" ? "-" : bar_[i]); if (rigFriend == mySelf()) car = rigKey; d.setInt("own_car", car);
        d.setInt("jobType", job.type); d.setInt("jobSrc", job.src); d.setString("jobHome", @jobHome() == null ? "none" : jobHome().id); d.setInt("jobDst", job.dst); d.setInt("jobCount", job.count); d.setString("jobCargo", job.cargo == "" ? "none" : job.cargo); d.setFloat("jobPay", job.pay); d.setFloat("jobLimit", job.limit);
        d.setInt("jobLeft", job.type == J_NONE ? 0 : int(floor(timeLeft / 5.f)) * 5); d.setBool("jobFirst", job.first); d.setInt("jobStage", stage); d.setBool("duty", duty); d.setInt("tipPath", tipPath); for (uint i = 0; i < rep.length(); i++) d.setInt("rep" + i, rep[i]); CoOp@ c = cast<CoOp>(featureOf("coop")); d.setString("jobCrates", @c == null ? "-" : c.uidsOf(cargoIds));
        d.setVector3("way", hasWay ? vector3(way.x, 0, way.y) : vector3(-1, 0, -1)); d.setString("mapShow", lgPack()); d.setInt("dome", domeMode); d.setFloat("radioVol", radioVol); d.setFloat("portVol", portVol); for (uint i = 0; i < features.length(); i++) if (plWhose(features[i]) != 2) features[i].save(d);
    }
    /// What has changed since the last time goes to the host. all: he asked for the whole of it
    void tell(bool all)
    {
        if (!coopOn || lost) return; if (@box == null) @box = LocalStorageClass("coop_own", "game", "Savegames"); box.deleteAll(); write(box); string s = box.pack(""); bool first = mine.length() == 0; if (s == last && !all) return; last = s;
        string o; array<string> now_; dictionary has; array<string>@ l = s.split("\n");
        for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); string p = q < 1 ? "" : plPath(l[i].substr(0, q)), v, w; if (p == "") continue; v = l[i].substr(q + 1); now_.insertLast(p); has.set(p, true); if (!all && told.get(p, w) && w == v) continue; told.set(p, v); o += p + "=" + v + "\n"; }
        for (uint i = 0; i < mine.length(); i++) if (!has.exists(mine[i])) { told.delete(mine[i]); o += mine[i] + "\n"; } mine = now_;
        if (o == "" && !first) return; no++; game.coopSend("g" + TB + game.coopSelf() + TB + ticket + TB + no + TB + (all ? "all" : "some") + TB + o);
    }
    /// The host didn't take it. false: he never will, this game began without the record
    bool answer(array<string>@ f) { if (f[1] != "all" || f.length() < 3) { lost = true; bad("Your friend's game doesn't know you as you are here. Nothing of yours is changed there, join again"); return false; } no = parseInt(f[2]); tell(true); return true; }
    string hot() { return num(money) + "\n" + join(pack_, "\n") + "\n" + join(bar_, "\n") + "\n" + packKind + " " + car + " " + job.type; }

    // ---------------------------------------------------------------- the host's
    /// Only a game that began with the record it was handed may go on writing it, and it may not leave anything out
    void hear(string s, array<string>@ f, int from)
    {
        if (coopGuest || @book == null || f.length() < 6) return; string who = f[1], h = PL + "." + who + "."; if (who.length() != 8 || f[2] == "" || f[2] != book.getString(h + "meta.ticket")) { game.log("[RigIt] player " + who + ": not taken, that game didn't begin with his record"); game.coopSendTo(from, "y" + TB + "no"); return; }
        if (!selfOf.exists("" + from)) { selfOf.set("" + from, who); book.setString(h + "meta.name", game.coopName(from)); } bool all = f[4] == "all"; int n = parseInt(f[3]), have = book.getInt(h + "meta.no"); if (n <= have || (!all && n != have + 1)) { game.log("[RigIt] player " + who + ": number " + n + " after " + have + ", the whole of it once more"); game.coopSendTo(from, "y" + TB + "all" + TB + have); return; }
        int at = 0; for (int i = 0; i < 5; i++) at = s.findFirst(TB, at) + 1; string was = book.getString(h + "body.money"); if (all) plWipe(book, PL, who, false);
        array<string>@ l = s.substr(at).split("\n"); for (uint i = 0; i < l.length(); i++) { if (l[i] == "" || l[i].findFirst("meta.") == 0) continue; int q = l[i].findFirst("="); if (q < 0) book.delete(h + l[i]); else if (plGood(l[i].substr(0, q), l[i].substr(q + 1))) book.setString(h + l[i].substr(0, q), l[i].substr(q + 1)); else game.log("[RigIt] player " + who + ": left out, " + l[i]); }
        if (all) plFill(book, who, 1); book.setInt(h + "meta.no", n); book.setInt(h + "meta.last", dayCount + 1); if (book.getString(h + "body.money") != was && saveTimer > 4.f) saveTimer = 4.f;
    }
    /// He left, or his line is dead: that is how he will find it. The crates of his job go, he brings them along again
    void gone(int from)
    {
        string who; if (coopGuest || @book == null || !selfOf.get("" + from, who)) return; string h = PL + "." + who + "."; CoOp@ c = cast<CoOp>(featureOf("coop")); if (@c != null) c.dropCrates(book.getString(h + "job.jobCrates")); book.setString(h + "job.jobCrates", "-");
        book.save(); game.log("[RigIt] player " + who + " " + book.getString(h + "meta.name") + ": left, number " + book.getInt(h + "meta.no") + ", $" + book.getString(h + "body.money"));
    }
    void goneAll() { array<string>@ k = selfOf.getKeys(); for (uint i = 0; i < k.length(); i++) gone(parseInt(k[i])); selfOf.deleteAll(); }

    // ---------------------------------------------------------------- both
    void begin() override
    {
        @book = db; tQuick = tAll = 0.f; tMinute = 60.f; sorted(); if (lost && coopGuest) return;
        if (coopGuest)
        {
            if (wayWas.x > 0.f) { way = v2(wayWas); hasWay = true; } if (crates && rigFriend == mySelf() && job.type != J_NONE) { stage = 2; spawnCargo(true); } crates = false; return;
        }
        // the crates of a friend's job that lay about when this was saved: he brings them along again
        if (db.exists("players_crates") && db.getString("players_crates") != "-") { array<string>@ n = db.getString("players_crates").split(" "), k = saveNo.getKeys(); for (uint i = 0; i < k.length(); i++) { int q = -1; if (saveNo.get(k[i], q) && n.find("" + q) >= 0) dropItem(parseInt(k[i])); } }
        plCarryAll(db); array<string> l = plAll(db, PL); for (uint i = 0; i < l.length(); i++) { string h = PL + "." + l[i] + ".", w; int s = plState(db, PL, l[i], w); game.log("[RigIt] player " + l[i] + " " + db.getString(h + "meta.name") + ": $" + db.getString(h + "body.money") + ", last here on day " + db.getInt(h + "meta.last") + ", number " + db.getInt(h + "meta.no") + (s == 1 ? "" : ", DAMAGED: " + w)); }
    }
    void leave() override { if (@book != null && !coopGuest) book.save(); @book = null; told.deleteAll(); mine.resize(0); last = quick = ticket = ""; lost = fresh = crates = false; }
    void frame(float dt) override
    {
        if (!coopOn) return;
        if (!coopGuest) { tMinute -= dt; if (tMinute > 0.f) return; tMinute = 60.f; array<string>@ k = selfOf.getKeys(); for (uint i = 0; i < k.length(); i++) { string s; if (!selfOf.get(k[i], s)) continue; string h = PL + "." + s + ".meta."; book.setInt(h + "minutes", (book.exists(h + "minutes") ? book.getInt(h + "minutes") : 0) + 1); book.setInt(h + "last", dayCount + 1); } return; }
        // money and pockets at once, and what was bought or sold along with them, so that never only one of the two is written down. The rest every few seconds
        tQuick -= dt; tAll -= dt; if (tAll > 0.f) { if (tQuick > 0.f) return; tQuick = 0.25f; string s = hot(); if (s == quick) return; quick = s; } else tAll = 3.f; tell(false);
    }
    /// With every save: when the menu opens, too, so nothing is missing when he leaves
    void save(LocalStorageClass@ d) override
    {
        if (coopGuest) { tell(false); return; } string o; CoOp@ c = cast<CoOp>(featureOf("coop")); array<string>@ k = selfOf.getKeys();
        for (uint i = 0; i < k.length() && @c != null && @book != null; i++) { string s; if (!selfOf.get(k[i], s)) continue; array<int> a = c.idsOf(book.getString(PL + "." + s + ".job.jobCrates")); for (uint j = 0; j < a.length(); j++) { int q = -1; if (saveNo.get("" + a[j], q)) o += (o == "" ? "" : " ") + q; } } if (o != "" || d.exists("players_crates")) d.setString("players_crates", o == "" ? "-" : o);
    }
    /// Has anybody forgotten to say whose something is? Then it stands in the log
    void sorted()
    {
        LocalStorageClass@ d = LocalStorageClass("coop_sorted", "game", "Savegames"); for (uint i = 0; i < features.length(); i++) { Feature@ f = features[i]; if (f.id == id || plWhose(f) != 0) continue; d.deleteAll(); f.save(d); if (d.pack("") != "") game.log("[RigIt] WARNING: nobody has said whose the data of the feature " + f.id + " is, see whose() in rigit_feature.as. It counts as the player's"); }
        string o; int n = 0; array<string>@ l = db.pack("").split("\n"); for (uint i = 0; i < l.length(); i++) { int q = l[i].findFirst("="); if (q < 1) continue; string k = l[i].substr(0, q); bool ok = plPath(k) != ""; for (uint j = 0; j < PL_CAR.length() && !ok; j++) ok = k.findFirst(PL_CAR[j]) == 0; for (uint j = 0; j < PL_WORLD.length() && !ok; j++) ok = k.findFirst(PL_WORLD[j]) == 0; for (uint j = 0; j < PL_ALL.length() && !ok; j++) ok = k.findFirst(PL_ALL[j] + "_") == 0; if (!ok && n++ < 8) o += " " + k; }
        if (n > 0) game.log("[RigIt] WARNING: nobody has said whose these " + n + " in the save are, see rigit_players.as:" + o);
    }
}
