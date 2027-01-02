// Rig It: engine families. The engine itself is a bare long block; head, intake, exhaust manifold and starter are parts of their own.
// engine_i4, v6s (the small V6, takes what the big one takes), v6, v8 burn gas, d4 and d6 are diesels. A turbo is a kit for the block you have: a manifold with a t behind
// its name, and the engine's code gets a T while it is on. Upgrades are the same parts with _s behind the name. Included by rigit_game.as.

int S_HEAD = -1, S_INTAKE = -1, S_MANIFOLD = -1, S_STARTER = -1;
void initMotor() { S_HEAD = slotOf("head"); S_INTAKE = slotOf("intake"); S_MANIFOLD = slotOf("manifold"); S_STARTER = slotOf("starter"); }

/// "engine_d4" -> "d4", "manifold_v6t" -> "v6t"
string motorOf(string k) { int i = k.findFirst("_"); return i < 0 ? "" : k.substr(i + 1); }
bool isDiesel(string k) { string f = motorOf(k); return k.findFirst("engine_") == 0 && f.findFirst("d") >= 0; }
bool isTurbo(string k) { string f = motorOf(plainPart(k)); return k.findFirst("manifold_") == 0 && f.length() > 2 && f.substr(f.length() - 1) == "t"; }
bool turboOn(const Rig@ r) { return S_MANIFOLD >= 0 && r.has(S_MANIFOLD) && isTurbo(r.kind[S_MANIFOLD]); }
/// Is this one of the places on the engine itself?
bool onMotor(int s) { return s >= 0 && (s == S_CAMS || s == S_INJ || s == S_HEAD || s == S_INTAKE || s == S_MANIFOLD || s == S_STARTER); }
/// The part that belongs in such a place on this engine
string motorPart(string engine, int s)
{
    if (s == S_STARTER) return kumoPart(engine) ? "k_starter" : "starter"; if (engine == "" || !onMotor(s)) return "";
    string f = motorOf(engine); if (f == "v6s") f = "v6"; return SL_ID[s] + "_" + f;
}
/// The better one is called the same with _s behind it
string plainPart(string k) { return k.length() > 2 && k.substr(k.length() - 2) == "_s" ? k.substr(0, k.length() - 2) : k; }
bool sporty(Rig@ r, int s) { return s >= 0 && r.has(s) && plainPart(r.kind[s]) != r.kind[s]; }
/// What the upgrades make of the engine: torque down low and up top, a higher redline, the turbo's patience
void tuneOf(Rig@ r, float &out low, float &out top, float &out revs, float &out lag)
{
    low = 1.f; top = 1.f; revs = 0.f; lag = 1.f; if (!r.has(S_ENGINE)) return; string e = r.kind[S_ENGINE]; bool d = isDiesel(e), t = turboOn(r);
    if (sporty(r, S_HEAD)) { low *= d ? 1.05f : 1.02f; top *= d ? 1.05f : 1.06f; revs += d ? 100.f : 450.f; }
    if (sporty(r, S_INTAKE)) { low *= d ? 1.02f : 0.985f; top *= d ? 1.04f : 1.05f; revs += d ? 0.f : 200.f; }
    if (sporty(r, S_MANIFOLD)) { if (t) { low *= 0.96f; top *= 1.16f; lag *= 1.55f; revs += 100.f; } else { low *= 1.02f; top *= 1.04f; } }
    if (isKumo(r)) { pipeTune(r, t, low, top); if (t && sporty(r, slotOf("exhaust"))) lag *= 0.85f; } else if (sporty(r, slotOf("exhaust"))) { top *= t ? 1.04f : 1.02f; if (t) lag *= 0.85f; }
    smallTune(r, low, top, revs);
}
void applyTune(Rig@ r, BeamClass@ t)
{
    EngineClass@ e = t.getEngine(); if (@e == null || !r.has(S_ENGINE)) return; float a, b, c, d; tuneOf(r, a, b, c, d); e.setTune(a, b, c, d); e.setLaunch(launchOf(r));
}
/// Does this head, intake or manifold go on this engine? Anything that isn't one fits as far as the engine is concerned
bool suitsMotor(string engine, string k)
{
    int i = kindOf(k); if (i < 0 || engine == "") return true; int s = KD_FIT[i][0]; return !onMotor(s) || motorPart(engine, s) == plainPart(k) || (s == S_MANIFOLD && motorPart(engine, s) + "t" == plainPart(k)) || (s == S_INTAKE && (motorPart(engine, s) + "f" == k || motorPart(engine, s) + "c" == k));
}
/// Put everything on a bare engine, as worn, painted and dirty as the block: for trucks from before these were separate parts
void dressMotor(Rig@ r)
{
    if (!r.has(S_ENGINE)) return; array<int> S = {S_HEAD, S_INTAKE, S_MANIFOLD, S_STARTER};
    for (uint i = 0; i < S.length(); i++) { int s = S[i]; if (s < 0 || r.has(s)) continue; r.set(s, motorPart(r.kind[S_ENGINE], s), r.cond[S_ENGINE]); r.c1[s] = r.c1[S_ENGINE]; r.c2[s] = r.c2[S_ENGINE]; r.dirt[s] = r.dirt[S_ENGINE]; }
    fillSmall(r);
}
/// Every part on the engine belongs to this engine. Used trucks came with a V8 block under a diesel's head, manifolds and turbo (0.6.8 and before): those get what the block
/// needs, a turbo for a turbo, as good as what they had. True if something was wrong
bool matchMotor(Rig@ r)
{
    if (!r.has(S_ENGINE)) return false; string e = r.kind[S_ENGINE], f = motorOf(e); if (f == "v6s") f = "v6"; bool was = false; array<int> S = {S_HEAD, S_INTAKE, S_MANIFOLD, S_CAMS, S_INJ};
    for (uint i = 0; i < S.length(); i++)
    {
        int s = S[i]; if (s < 0 || !r.has(s)) continue; if (s == S_INJ && !isDiesel(e)) { r.kind[s] = ""; was = true; continue; }
        string k = r.kind[s]; if (k.substr(SL_ID[s].length() + 1, f.length()) == f) continue; string n = motorPart(e, s), t = n + (s == S_MANIFOLD && isTurbo(k) ? "t" : ""); if (kindOf(t) < 0) t = n; if (plainPart(k) != k && kindOf(t + "_s") >= 0) t += "_s"; if (kindOf(t) < 0) continue; r.kind[s] = t; was = true;
    }
    if (was) fillSmall(r); return was;
}
/// What keeps the engine itself from starting, "" if nothing. Without its exhaust manifold it runs, and everybody knows it
string motorProblem(Rig@ r)
{
    if (!r.has(S_HEAD)) return r.kind[S_ENGINE] == "engine_256p" || r.kind[S_ENGINE] == "engine_306p" || motorOf(r.kind[S_ENGINE]).findFirst("v") == 0 || motorOf(r.kind[S_ENGINE]).findFirst("d6") == 0 ? "No cylinder heads" : "No cylinder head";
    if (!r.has(S_INTAKE)) return "No intake manifold";
    if (!r.has(S_STARTER)) return "No starter motor";
    return "";
}
