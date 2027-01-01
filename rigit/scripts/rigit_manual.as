// Rig It: the repair manuals, on the phone. Nobody wrote them: every page comes out of the same table that decides what blocks what (rigit_parts_data.as), so
// the book is never wrong about the car, and what is off already is crossed out. Plugged in by rigit_list_play.as.
Manual@ theManual = null;
const array<string> MAN_KIND = {"Morizaki Kumo", "Solide U1500"};
class Manual : Feature
{
    int car = -1, group = -1, was = -1; Manual() { id = "manual"; @theManual = this; }
    void begin() override { phoneAdd("manual", "Manuals", 0x8f3b2e); }
    void leave() override { car = group = was = -1; }
    /// Yours, one after the other
    Rig@ rigNo(int i) { if (i == 0) return rig; int n = 1; for (uint k = 0; k < fleet.length(); k++) if (!coopOn || fleet[k].friend == mySelf()) { if (n == i) return fleet[k].r; n++; } return null; }
    bool shown(Rig@ r, int s) { return r.has(s) && s != S_CAB && slTitle(r, s) != ""; }
    /// What has to come off before s, in an order that works. 1000 and up: something else than a part, see F_OIL
    void before(Rig@ r, int s, array<int>@ out_, int deep = 0)
    {
        if (deep > 14) return; array<int>@ f = slOff(r, s); for (uint i = 0; i < f.length(); i++) if (f[i] >= 1000 && out_.find(f[i]) < 0) out_.insertLast(f[i]); for (uint i = 0; i < f.length(); i++) { int n = f[i]; if (n >= 1000 || out_.find(n) >= 0) continue; if (!r.has(n) || wentAlong(r, n)) continue; before(r, n, out_, deep + 1); if (out_.find(n) < 0) out_.insertLast(n); }
    }
    string hours(int steps) { return steps <= 1 ? "Easy" : steps <= 4 ? "An hour" : steps <= 9 ? "An afternoon" : "A weekend"; }
    void page(Phone@ p)
    {
        Rig@ r = car < 0 ? null : rigNo(car); if (@r == null) car = -1;
        if (was >= 0 && p.open_ < 0) { if (was < 1000) p.open_ = -1; else if (group >= 0) {} was = -1; }      // back from a page to the list it was in
        if (@r == null) { group = -1; p.title("Manuals"); p.words("The factory books for what you own. What is off already is crossed off."); for (int i = 0; i < 12; i++) { Rig@ q = rigNo(i); if (@q == null) break; if (p.row(rigName(q), MAN_KIND[isKumo(q) ? 0 : 1] + " repair manual")) { car = i; p.scroll = p.scrollTo_ = 0.f; } } return; }
        if (p.open_ < 0)
        {
            p.title(isKumo(r) ? "Morizaki Kumo" : "Solide U1500"); if (p.row("Another vehicle", rigName(r))) { car = -1; group = -1; p.scroll = p.scrollTo_ = 0.f; return; }
            for (uint g = 0; g < GROUPS.length(); g++) { bool head_ = false; for (uint s = 0; s < NS; s++) { if (SL_GROUP[s] != int(g) || !shown(r, s)) continue; if (!head_) { p.head(GROUPS[g]); head_ = true; } array<int> b; before(r, s, @b); string side = sideName(s); if (p.row(slTitle(r, s), b.length() == 0 ? "Comes right off" : b.length() == 1 ? "One step before it" : b.length() + " steps before it", pct(r.cond[s]))) { p.open_ = s; was = s; p.scroll = p.scrollTo_ = 0.f; return; } } }
            return;
        }
        int s = p.open_; was = s; if (s >= int(NS) || !shown(r, s)) { p.open_ = -1; return; } array<int> b; before(r, s, @b); array<int>@ on_ = slOn(r, s); BeamClass@ t = actorById(r.id);
        p.title(slTitle(r, s)); string use = slUse(r, s); if (use != "") p.words(use, rgb(0xb9c1c8)); int k = kindOf(r.kind[s]); if (k >= 0) p.words("Fitted: " + lower(kindTitle(r.kind[s])) + ", " + int(KD_KG[k] * 2.2046f + 0.5f) + " lb, " + pct(r.cond[s]) + " good");
        p.head("You need"); bool under = slReach(r, s) == 1, heavy = heavyKind(r.kind[s]); for (uint i = 0; i < b.length(); i++) if (b[i] < 1000) { under = under || slReach(r, b[i]) == 1; heavy = heavy || (r.has(b[i]) && heavyKind(r.kind[b[i]])); } p.words("A wrench" + (slReach(r, s) == 2 ? ", a jack under that corner" : under ? ", a lift, or a jack and two stands" : "") + (heavy ? ", an engine hoist" : "") + (b.find(F_OIL) >= 0 || b.find(F_WATER) >= 0 || b.find(F_TRANS) >= 0 ? ", a drain pan" : "") + ". " + hours(b.length() + 1) + ".");
        p.head("Taking it off"); int n = 1; if (under || slReach(r, s) == 2) { p.words(n + ".  Raise the " + (isKumo(r) ? "car" : "truck")); n++; }
        for (uint i = 0; i < b.length(); i++) { bool done = b[i] >= 1000 && @t != null && (b[i] == F_HOOD ? bayOpen(r, t) : drained(r, b[i])); p.words(n + ".  " + (b[i] == F_HOOD ? "Open the hood" : b[i] == F_OIL ? "Drain the oil" : b[i] == F_WATER ? "Drain the coolant" : b[i] == F_TRANS ? "Drain the transmission" : "Take off: " + lower(slTitle(r, b[i]))) + (done ? "  (done)" : ""), done ? rgb(0x6f7a82) : color(0.86f, 0.88f, 0.90f, 1)); n++; }
        if (s == S_SUBF) { for (int i = 0; i < DROP_N; i++) { bool done = undone(r, i); p.words(n + ".  " + DROP_OFF[i] + (done ? "  (done)" : ""), done ? rgb(0x6f7a82) : color(0.86f, 0.88f, 0.90f, 1)); n++; } p.words(n + ".  Roll the cradle under it and let the car down onto it"); n++; }
        p.words(n + ".  Unbolt the " + lower(slTitle(r, s)) + (s == S_SUBF ? ". Raise the car: engine, gearbox, rack, axles, arms and knuckles stay on the cradle" : ""));
        p.head("Putting it back"); string w = "The same way back to front."; if (on_.length() > 0) { w += " It bolts to: "; for (uint i = 0; i < on_.length(); i++) w += (i > 0 ? ", " : "") + lower(slTitle(r, on_[i])); w += "."; } if (b.find(F_OIL) >= 0) w += " Then 5 quarts of oil."; if (b.find(F_WATER) >= 0) w += " Then fill up the coolant."; if (b.find(F_TRANS) >= 0) w += " Then fresh transmission fluid."; p.words(w);
        array<int> fits; for (uint i = 0; i < KD_ID.length(); i++) if (KD_FIT[i].find(s) >= 0 && ofMake(r, i) && KD_ID[i] != r.kind[s] && !kumoBody(KD_ID[i]) && !mixedWheel(KD_ID[i])) fits.insertLast(i);
        if (fits.length() > 0) { p.head("Also fits"); for (uint i = 0; i < fits.length() && i < 14; i++) p.row(KD_TITLE[fits[i]], KD_ABOUT[fits[i]].length() > 66 ? KD_ABOUT[fits[i]].substr(0, 64) + "..." : KD_ABOUT[fits[i]], cash(KD_PRICE[fits[i]]), false); }
    }
}
