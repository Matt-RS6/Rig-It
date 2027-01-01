// Rig It: sounds the scripts play - steps, items, tools, lift. The list is rigit/sounds/rigit.soundscript. Included by rigit_game.as.

class Snd { SoundScriptInstanceClassPtr@ s; bool looping = false; int used = 0; }
dictionary snd_; int sndFrame = 0; array<string> loops_;
Snd@ snd(string name)
{
    Snd@ s; if (snd_.exists(name)) { snd_.get(name, @s); return s; }
    Snd n; @n.s = game.createSoundScriptInstance("rigit/" + name, -1); snd_.set(name, @n); return n;     // nothing comes back if there is no sound card
}
/// Play it once, at a place in the world
void play(string name, vector3 at, float gain = 1.f) { Snd@ s = snd(name); SoundScriptInstanceClass@ i = s.s.getHandle(); if (@i == null) return; i.setPosition(at); i.setGain(gain); i.start(); }
void play(string name) { play(name, ear()); }
class Later { string name; float at; vector3 where; float gain; }
array<Later@> later_;
void later(string name, float wait, vector3 where, float gain = 1.f) { Later l; l.name = name; l.at = now + wait; l.where = where; l.gain = gain; later_.insertLast(l); }
/// Call every frame for as long as it should keep sounding
void playLoop(string name, vector3 at, float gain = 1.f)
{
    Snd@ s = snd(name); s.used = sndFrame; SoundScriptInstanceClass@ i = s.s.getHandle(); if (@i == null) return;
    i.setPosition(at); i.setGain(gain);
    if (!s.looping) { s.looping = true; loops_.insertLast(name); i.start(); }
}
class Span { string name; float until, gain; vector3 at; }
array<Span@> spans_;
/// A sound that runs on by itself: for this many seconds only
void playFor(string name, float secs, vector3 at, float gain = 1.f) { Span s; s.name = name; s.until = now + secs; s.at = at; s.gain = gain; spans_.insertLast(s); }
void soundFrame(bool all = false)
{
    if (all) spans_.resize(0); for (int k = int(spans_.length()) - 1; k >= 0; k--) { Span@ s = spans_[k]; if (now > s.until || s.until > now + 60.f) spans_.removeAt(k); else playLoop(s.name, s.at, s.gain * clamp((s.until - now) * 1.5f, 0.1f, 1.f)); }
    for (int k = int(loops_.length()) - 1; k >= 0; k--)
    {
        Snd@ s = snd(loops_[k]); if (!all && s.used == sndFrame) continue;
        s.looping = false; loops_.removeAt(k); SoundScriptInstanceClass@ i = s.s.getHandle(); if (@i != null) i.stop();
    }
    for (int k = int(later_.length()) - 1; k >= 0; k--) if (now >= later_[k].at) { play(later_[k].name, later_[k].where, later_[k].gain); later_.removeAt(k); }
    sndFrame++;
}
vector3 ear() { return @me == null ? pos + vector3(0, 1.2f, 0) : game.getCameraPosition(); }
string dropSound(string kind)
{
    if (isWheel(kind) || isTire(kind) || kind == HAUL_WHEEL) return "drop_tyre"; if (isRim(kind) || kind == "compressor" || kind == "floor_jack" || kind == "jack_stand" || kind == "straps") return "drop_metal";
    if (kind == "gascan" || kind == "drum" || kind == "oil" || kind == "coolant" || kind == "atf" || kind == "drain_pan") return "drop_can";
    if (kind == "pads" || kind == "seat" || kind.findFirst("crate") == 0) return "drop_light";
    int k = kindOf(kind); return k >= 0 && KD_KG[k] > 60 ? "drop_heavy" : k >= 0 ? "drop_metal" : "drop_light";
}

// ---- walls, and the cab: what is outside sounds like it ----
void muffleFrame()
{
    if (@me != null) { bool eyes = ownEyes(me); game.muffle(eyes ? 2 : 0, !eyes ? 0.f : cabDoorOpen(rigOf(me)) ? 0.4f : 1.f); return; }
    bool shop_ = inGarage(pos); game.muffle(indoors() || @homeIn != null || shop_ ? 1 : 0, shop_ ? 0.8f : 1.f);
}
// ---- birds by day, crickets by night, all of it quiet ----
const array<string> BIRDS = {"thrush_1", "thrush_2", "chirp_1", "chirp_2", "song_1", "song_2", "garden_1", "garden_3", "mixed_1", "crow_1", "crow_2", "crow_3"}; float birdWait = 4.f; uint birdSeed = 91; int birdLast = -1;
float chance() { birdSeed = birdSeed * 1103515245 + 12345; return float((birdSeed >> 8) & 0xffff) / 65536.f; }
void natureFrame(float dt)
{
    if (dt <= 0.f || dt > 0.5f) return; bool in_ = inGarage(pos) || indoors(), aboard = @me != null; float h = game.getHour(), hush = in_ ? 0.30f : aboard ? (abs(me.getSpeed()) > 9.f ? 0.f : 0.40f) : 1.f;
    if (isDark()) { if (hush > 0.f && pos.y < 700.f) playLoop("nature_crickets", ear() + vector3(5, 0, 3), 0.16f * hush * (1.f - 0.8f * townie)); return; }
    birdWait -= dt; if (birdWait > 0.f) return; birdWait = (2.5f + 9.f * chance() * (h > 5.f && h < 9.f ? 0.5f : 1.f)) * (1.f + 1.6f * townie); if (hush <= 0.f || pos.y > 1100.f) return;
    bool sea = pos.y < 62.f; int k = int(chance() * BIRDS.length()) % int(BIRDS.length()); if (k == birdLast) k = (k + 1) % int(BIRDS.length()); birdLast = k; string b = h > 5.f && h < 7.6f && !sea && chance() < 0.10f ? "rooster" : BIRDS[k];
    float a = chance() * 6.283f, d = 9.f + 20.f * chance(); play("bird_" + b, ear() + vector3(cos(a) * d, 4.f + 6.f * chance(), sin(a) * d), (0.22f + 0.16f * chance()) * hush);
}

// ---- the city: a hum that never quite stops, and what goes on a few blocks away. Every neighborhood has its own ----
float townie = 0.f, cityWait = 8.f, townTick = 0.f, townWant = 0.f, townRough = 0.f, clubWait = 0.f; vector3 clubAt; int townHood = -1;
void aside(string name, float gain) { float a = chance() * 6.283f; play("city_" + name, ear() + vector3(cos(a) * 24.f, 3.f, sin(a) * 24.f), gain); }
void cityFrame(float dt)
{
    if (dt <= 0.f || dt > 0.5f) return; townTick -= dt;
    if (townTick <= 0.f) { townTick = 1.f; townHood = hoodAt(pos); { float h = ear().y - game.getGroundHeight(ear()); game.setCloseView(townHood >= 0 && h < 22.f); } townRough = roughAt(pos); townWant = townHood >= 0 ? (HOOD[townHood] == "Downtown" ? 1.f : townRough < 0.12f ? 0.55f : 0.8f) : townAt(pos) >= 0 ? 0.32f : 0.f; }
    townie += clamp(townWant - townie, -dt * 0.12f, dt * 0.12f); if (townie < 0.04f) { cityWait = 6.f; return; }
    bool late = isLate(), in_ = indoors() || inGarage(pos), aboard = @me != null; float v = aboard ? abs(me.getSpeed()) : 0.f, hush = (in_ ? 0.30f : aboard ? clamp(0.55f - v * 0.03f, 0.f, 0.55f) : 1.f); if (hush <= 0.f) return;
    playLoop("city_hum", ear() + vector3(4, 2, -4), 0.20f * townie * hush * (late ? 0.55f : 1.f));
    // somebody's stereo, late, down where nobody complains
    clubWait -= dt; if (late && townRough > 0.45f && !in_) { if (clubAt.x != 0.f && flat(clubAt, pos) < 75.f) playLoop("city_music", clubAt, 0.55f * hush); else if (clubWait <= 0.f) { clubWait = 20.f; float a = chance() * 6.283f; clubAt = chance() < 0.6f ? pos + vector3(cos(a) * 38.f, 1.f, sin(a) * 38.f) : vector3(0, 0, 0); } }
    cityWait -= dt; if (cityWait > 0.f) return; cityWait = (7.f + 20.f * chance()) / (0.35f + 0.65f * townie) * (late ? 1.5f - 0.8f * townRough : 1.f); if (v > 14.f) return;
    float x = chance(), g = (0.16f + 0.16f * chance()) * hush; bool homes_ = townRough < 0.3f; string h = townHood >= 0 ? HOOD[townHood] : "";
    if (late && townRough > 0.5f && x < 0.13f) { aside("pops", g * 1.3f); if (evNext > 9.f && chance() < 0.7f) evNext = 9.f; }      // and a minute later the ones in a hurry come by
    else if (x < 0.13f + 0.10f * townRough) aside("alarm", g * 0.7f);
    else if (x < 0.42f) aside("dog_" + (1 + int(chance() * 2.99f)), g * (homes_ || late ? 1.f : 0.7f));
    else if (x < 0.50f && (h == "Ironside" || h == "Stockyards" || h == "South Calumet" || h == "Old Mill" || h == "The Flats")) aside("train", g * 1.2f);
    else if (x < 0.50f && (h == "Harbor Point" || h == "Bayfront" || h == "Downtown" || h == "Uptown")) aside("ship", g * 1.2f);
    else if (townHood >= 0 || x > 0.8f) aside("horn_" + (1 + int(chance() * 2.99f)), g * (late ? 0.7f : 1.f));
}

// ---- your own feet ----
vector3 stepPos; float stepLeft = 0.4f; bool aloft = false; float fallen = 0.f, topY = 0.f; int stepNo = 0, jumps = 0, airFrames = 0;
string underfoot()
{
    BeamClass@ t = workTruck(); if (@t != null && pos.y - game.getGroundHeight(pos) > 0.35f && flat(t.getVehiclePosition(), pos) < 6.f) return "metal";
    if (abs(pos.y - game.getGroundHeight(pos)) > 0.05f || inGarage(pos) || game.isPaved(pos)) return "hard";         // floors, roads and pavements sit on top of the land
    return pos.y < 52.f || pos.y > 420.f ? "dirt" : "grass";
}
void feet(float dt)
{
    if (@me != null || game.coopRiding()) { stepPos = pos; aloft = false; return; }
    airFrames = game.getPersonAirTime() > 0.14f ? airFrames + 1 : 0; bool air = airFrames > 2; float d = flat(pos, stepPos); stepPos = pos;
    if (game.getPersonJumps() != jumps) { jumps = game.getPersonJumps(); play("jump", pos, 0.7f); }
    if (air) { if (!aloft) { aloft = true; topY = pos.y; } if (pos.y > topY) topY = pos.y; return; }
    if (aloft) { aloft = false; fallen = topY - pos.y; play("land", pos, clamp(0.25f + fallen * 0.35f, 0.25f, 1.f)); play("step_" + underfoot() + "_" + (stepNo++ % 4), pos, 0.5f); stepLeft = 0.5f; }
    if (d <= 0.f || d > 1.5f || dt <= 0.f) return;                                             // standing, or put somewhere else
    float speed = d / dt; bool run = speed > 4.f; stepLeft -= d;
    if (stepLeft > 0.f) return;
    stepLeft = run ? 1.35f : 0.78f; stepNo = (stepNo + 1 + int(now * 7.f) % 2) % 4;
    play("step_" + underfoot() + "_" + stepNo, pos, run ? 0.6f : 0.34f);
}
