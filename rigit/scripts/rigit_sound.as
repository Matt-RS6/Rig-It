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
void soundFrame(bool all = false)
{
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
    if (kind == "wheel") return "drop_tyre";
    if (kind == "gascan" || kind == "drum" || kind == "oil" || kind == "coolant" || kind == "atf") return "drop_can";
    if (kind == "pads" || kind == "seat" || kind.findFirst("crate") == 0) return "drop_light";
    int k = kindOf(kind); return k >= 0 && KD_KG[k] > 60 ? "drop_heavy" : k >= 0 ? "drop_metal" : "drop_light";
}

// ---- your own feet ----
vector3 stepPos; float stepLeft = 0.4f; bool aloft = false; float fallen = 0.f, topY = 0.f; int stepNo = 0, jumps = 0, airFrames = 0;
string underfoot()
{
    BeamClass@ t = workTruck(); if (@t != null && pos.y - game.getGroundHeight(pos) > 0.35f && flat(t.getVehiclePosition(), pos) < 6.f) return "metal";
    if (abs(pos.y - game.getGroundHeight(pos)) > 0.05f || inGarage(pos)) return "hard";         // floors, roads and pavements sit on top of the land
    return pos.y < 52.f || pos.y > 420.f ? "dirt" : "grass";
}
void feet(float dt)
{
    if (@me != null) { stepPos = pos; aloft = false; return; }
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
