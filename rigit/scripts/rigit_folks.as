// Rig It: what the people in the streets say. The engine decides who says something and when (PeopleLife.cpp), here are the words, over their heads.
// Included by rigit_list_play.as. Nothing of it is saved, and in co-op everybody hears his own.

// kinds, the same numbers as People::Kind
const int TK_CHAT = 1, TK_REPLY = 2, TK_HELLO = 3, TK_EXCUSE = 4, TK_WHOA = 5, TK_HORN = 6, TK_CRASH = 7, TK_CALL = 8, TK_WAIT = 9, TK_TRUCK = 10, TK_STARE = 11, TK_SCARED = 12, TK_GUEST = 13, TK_MORNING = 14, TK_EVENING = 15, TK_WRECK = 16, TK_FINE = 17, TK_BYE = 18, TK_SORRY = 19, TK_BUSY = 20, TK_N = 21;

// two people talking: what one says | what the other one answers
const array<string> TALK_CHAT = {
    "You see the game last night?|Don't remind me.", "They raised the price of pie again.|That's how it starts.", "My truck won't start when it's damp.|Distributor cap. It's always that.", "So I told him, that's not my cow.|And whose cow was it?", "You coming to the fair?|If my back lets me.",
    "Supposed to rain on the weekend.|They always say that.", "I haven't slept since Tuesday.|You look it, too.", "Somebody parked on my lawn.|Again?", "My cousin bought a boat.|He can't even swim.", "The coffee at the diner is getting better.|You must be coming down with something.",
    "They're paving Main Street next spring.|They said that last spring.", "I put the ladder right there.|And now it's gone?", "Did you fix that fence?|It's more of a suggestion now.", "Forty dollars for a haircut!|And that's what they did to you?", "My kid wants to be a trucker.|Good. We need somebody who can back up.",
    "I found a raccoon in the kitchen.|Did he do the dishes?", "She sold the house in two days.|To whom? The ghost?", "You still have my drill.|What drill?", "I'm on a diet.|Since lunch?", "Gas went up four cents.|I'm walking from now on.",
    "The new neighbor plays the tuba.|At night?", "I hit a pothole the size of Ohio.|The one by the bank? It has a name now.", "He says it only needs a gasket.|It never only needs a gasket.", "My sister is in town all week.|I'm sorry to hear that.", "Best chili in the county, he says.|There were two people in that contest.",
    "Saw a moose by the river.|How big?", "You owe me five bucks.|I was hoping you forgot.", "I bought it for the parts.|You bought four of them.", "The dog ate my hearing aid.|Come again?", "They want to put in a parking meter.|One? For the whole town?",
    "I'm taking up fishing.|You mean sitting.", "The mayor waved at me.|He waves at mailboxes.", "I washed the truck, so it's going to rain.|Thanks for that.", "Is that a new hat?|It's my brother's. He doesn't know.", "I had it running for a whole minute.|That's a record.",
    "They found his car in the lake.|Was he looking for it?", "Wedding's in June.|Whose?", "I quit. Second time this month.|See you there Monday.", "The church roof leaks.|Pray it stops.", "It's not the heat, it's my mother-in-law.|Oh, it's the heat, too." };
const array<string> TALK_HELLO = { "Hey there.", "How's it going?", "Afternoon.", "Hi.", "Howdy.", "Nice day, isn't it?", "Hey, neighbor.", "What's up?", "Doing all right?", "Good to see you.", "How are you?", "Take care now.", "Hey, how's the road?", "You're new around here.", "Hello there.", "Mind the step.", "Yep.", "Hmm.", "Not today, pal.", "Don't let me keep you.", "Keep it between the lines.", "Hey, I like the boots." };
const array<string> TALK_MORNING = { "Morning!", "Good morning.", "Up early, huh?", "Don't talk to me before coffee.", "Morning. Looks like a good one.", "Is it Friday yet?", "Off to work?" };
const array<string> TALK_EVENING = { "Evening.", "Good evening.", "Long day?", "Calling it a night?", "Get home safe.", "Nice night.", "Tavern's that way, if you're looking." };
const array<string> TALK_EXCUSE = { "Excuse me.", "Coming through.", "Pardon me.", "You going to stand there all day?", "Mind if I get by?", "Sidewalk's for walking.", "Some of us have places to be.", "Sorry, just squeezing by." };
const array<string> TALK_WHOA = { "Whoa!", "Hey! Watch it!", "Are you blind?", "This is a sidewalk!", "Slow down!", "Learn to drive!", "Holy smokes!", "Are you nuts?", "I'm walking here!", "Easy! Easy!", "Look where you're going!", "That was close!", "I saw my whole life. It was short on vacations." };
const array<string> TALK_HORN = { "All right, all right!", "I heard you!", "What?", "Hey, some folks are sleeping.", "Yeah, it works.", "Is that for me?", "Keep your shirt on.", "Do I know you?", "Hold your horses!", "My ears!", "Honk at somebody else.", "Nice horn. Now stop." };
const array<string> TALK_CRASH = { "Did you see that?", "Oh boy.", "That'll cost you.", "Ouch.", "Is everybody okay?", "There goes the bumper.", "Somebody call a tow truck.", "I felt that one.", "Good thing I walk.", "That sounded expensive.", "Well, that's one way to park.", "And that's why I sold mine." };
const array<string> TALK_CALL = { "No, I'm downtown.", "Tell him I called.", "Yeah. Yeah. Uh-huh.", "I said the blue one.", "You're breaking up.", "What do you mean, gone?", "I'll be home by six.", "No, you hang up.", "Can you hear me now?", "Did you feed the dog?", "Put your mother on.", "It was in the garage yesterday.", "I'm five minutes away. Ten, tops.", "Eggs, milk, and a fan belt." };
const array<string> TALK_WAIT = { "Come on already.", "She said ten minutes.", "Any day now.", "Where is he?", "I should have walked.", "Everybody's in a hurry today.", "Late again. Every time.", "Go ahead, take your time.", "Look at that traffic.", "I'll give him five more minutes." };
const array<string> TALK_TRUCK = { "Nice truck.", "What are you hauling?", "They don't make them like that anymore.", "My dad had one of those.", "What's she got under the hood?", "You want to sell it?", "How many miles on that?", "Lost, are you?", "Can it pull my brother-in-law out of a ditch?", "Good color on it.", "You can't park there. Kidding.", "Bet that drinks gas." };
const array<string> TALK_WRECK = { "Does that thing still run?", "You're missing a few parts there.", "Is that legal?", "I've seen better ones in the junk yard.", "Bless your heart. And your truck.", "Did you win, at least?", "Duct tape would help." };
const array<string> TALK_STARE = { "Can I help you?", "Do I have something on my face?", "Take a picture, it lasts longer.", "You're a quiet one.", "Something wrong?", "You need directions or something?", "We're good here, thanks.", "Personal space, friend." };
const array<string> TALK_SCARED = { "Get down!", "Run!", "Somebody call the sheriff!", "Oh no, oh no.", "Let me out of here!", "What was that?" };
const array<string> TALK_GUEST = { "Another one, please.", "Quiet in here today.", "I could sit here all day.", "Same as always.", "Who picked this song?", "Best seat in town.", "I'm just waiting for the rush to be over.", "Don't get old, kid.", "They know my order here.", "One more, then I'm going." };

// what they answer when you talk to them
const array<string> TALK_FINE = { "Can't complain. Well, I could, but nobody listens.", "Same old, same old.", "Better than yesterday.", "Knees hurt, so it's going to rain.", "Oh, you know. Bills.", "Pretty good. You?", "Living the dream. Somebody's dream.", "I've had coffee, so ask me again in an hour.", "Working hard, or hardly working. Mostly hardly.", "Fine, until my brother-in-law shows up.", "Couldn't be better. That's the problem.", "My truck started this morning, so it's a holiday." };
const array<string> TALK_BYE = { "See you around.", "Take it easy.", "Drive safe.", "Stay out of trouble.", "Mind how you go.", "All right then.", "Say hi to that truck of yours." };
const array<string> TALK_SORRY = { "No harm done. This time.", "All right. Just watch it.", "My heart will start again any minute.", "You can buy me a coffee for that.", "Well, at least you stopped.", "I've had worse. I've been married.", "Forget it. It's a wide road, use all of it but this part." };
const array<string> TALK_BUSY = { "Sorry, I'm in a hurry.", "Not now, friend.", "Another time.", "I've got a bus to catch." };
const array<string> TALK_NEWS = { "They sell cars at the auction every day now. Bring a flashlight and a friend.", "Never buy a car from a man in a plaid jacket. He'll sell you the jacket next.", "If they say one owner, ask who the other six were.", "The Kumo? Front wheels do all the work. My cousin swears by his. Mostly he swears.", "Somebody left a perfectly good engine at the junk yard. Well, an engine.", "The sheriff got softer lately. He even lets go if you're gone for a minute.", "A lift, a generator and a work light, that's all you need. And a divorce lawyer.", "Fuel injection. No choke, no pumping the pedal. What's a man supposed to do in the morning?", "Get a CB. The truckers know where the patrol cars sit before the patrol cars do.", "They say there's gold on the beach. They also say there's a fish in the lake with a wristwatch.", "If your air filter is black, that's not the color it came in." };

/// The lines of one kind, in a new order every time round: none comes twice before all of them had their turn
class TalkDeck
{
    array<string> lines; array<int> order; uint next = 0; int last = -1;
    TalkDeck() {} TalkDeck(const array<string> &in l) { lines = l; }
    string draw()
    {
        if (lines.length() == 0) return ""; if (next >= order.length())
        {
            order.resize(lines.length()); for (uint i = 0; i < order.length(); i++) order[i] = i; for (uint i = order.length() - 1; i > 0; i--) { uint k = uint(game.rangeRandom(0.f, float(i) + 0.99f)); int t = order[i]; order[i] = order[k]; order[k] = t; }
            if (order[0] == last && order.length() > 1) { order[0] = order[1]; order[1] = last; } next = 0;
        }
        last = order[next++]; return lines[last];
    }
}
class TalkLine { int no = 0; float age = 0.f; string a, b; }

class Folks : Feature
{
    array<TalkDeck> decks(TK_N); array<TalkLine> lines(8); int at_ = 0;
    Folks()
    {
        id = "folks"; decks[TK_CHAT] = TalkDeck(TALK_CHAT); decks[TK_HELLO] = TalkDeck(TALK_HELLO); decks[TK_EXCUSE] = TalkDeck(TALK_EXCUSE); decks[TK_WHOA] = TalkDeck(TALK_WHOA); decks[TK_HORN] = TalkDeck(TALK_HORN); decks[TK_CRASH] = TalkDeck(TALK_CRASH); decks[TK_CALL] = TalkDeck(TALK_CALL); decks[TK_WAIT] = TalkDeck(TALK_WAIT);
        decks[TK_TRUCK] = TalkDeck(TALK_TRUCK); decks[TK_STARE] = TalkDeck(TALK_STARE); decks[TK_SCARED] = TalkDeck(TALK_SCARED); decks[TK_GUEST] = TalkDeck(TALK_GUEST); decks[TK_MORNING] = TalkDeck(TALK_MORNING); decks[TK_EVENING] = TalkDeck(TALK_EVENING); decks[TK_WRECK] = TalkDeck(TALK_WRECK); decks[TK_FINE] = TalkDeck(TALK_FINE); decks[TK_BYE] = TalkDeck(TALK_BYE); decks[TK_SORRY] = TalkDeck(TALK_SORRY); decks[TK_BUSY] = TalkDeck(TALK_BUSY); news = TalkDeck(TALK_NEWS);
    }
    /// The truck he sits in looks like it: parts gone or worn out
    bool wreck() { float sum = 0.f; int n = 0; for (uint i = 0; i < NS; i++) if (rig.kind[i] != "") { sum += rig.cond[i]; n++; } return n > 0 && sum / n < 0.35f; }
    string words(int no, int kind, float &out age)
    {
        for (uint i = 0; i < lines.length(); i++) if (lines[i].no == no) { if (kind == TK_REPLY && lines[i].a != "") { lines[i].a = ""; lines[i].age = 0.f; } age = lines[i].age; return kind == TK_REPLY ? lines[i].b : lines[i].a; }
        age = 0.f; int d = kind; float h = game.getHour(); if (kind == TK_REPLY) d = TK_CHAT; if (kind == TK_HELLO && game.rangeRandom(0.f, 1.f) < 0.45f) d = h > 4.f && h < 10.5f ? TK_MORNING : h > 18.f || h < 4.f ? TK_EVENING : TK_HELLO; if (kind == TK_TRUCK && wreck()) d = TK_WRECK; if (d < 1 || d >= TK_N) return "";
        string s; for (int i = 0; i < 4; i++) { s = decks[d].draw(); if (s != "Afternoon." || (h > 12.f && h < 18.f)) break; } TalkLine l; l.no = no; int cut = s.findFirst("|"); l.a = cut < 0 ? s : s.substr(0, cut); l.b = cut < 0 ? s : s.substr(cut + 1); lines[at_] = l; at_ = (at_ + 1) % int(lines.length()); return kind == TK_REPLY ? l.b : l.a;
    }
    void draw(float dt) override
    {
        for (uint i = 0; i < lines.length(); i++) lines[i].age += dt; vector3 head; int kind = 0; float left = 0.f; if (tutStep >= 0 || game.peopleTalk(0, head, kind, left) == 0) return; thePhone.layer("rigit_folks"); vector3 eye = game.getCameraPosition(), dir = game.getCameraDirection();
        for (int n = 2; n >= 0; n--)
        {
            int no = game.peopleTalk(n, head, kind, left); if (no == 0) continue; float age = 0.f; string s = words(no, kind, age); vector2 p; float d = (head - eye).length(); if (s == "" || (head - eye).dotProduct(dir) < 0.3f || !game.getScreenPosFromWorldPos(head + vector3(0, 0.22f, 0), p)) continue;
            float a = clamp(min(age * 6.f, left * 4.f), 0.f, 1.f), size = clamp(27.f - d * 0.55f, 17.f, 25.f), w = 300 * U; vector2 t = ImGui::TextSize(F_BOLD, size * U, s, w); p.x = clamp(p.x, t.x * 0.5f + 20 * U, DS.x - t.x * 0.5f - 20 * U); p.y = max(p.y, t.y + 90 * U); vector2 b = p - vector2(t.x * 0.5f, t.y + 12 * U), pad = vector2(11, 6) * U;
            fillBox(b - pad, t + pad * 2.f, color(0.06f, 0.07f, 0.08f, 0.62f * a), 8); dl.AddTriangleFilled(p + vector2(-7, -6) * U, p + vector2(7, -6) * U, p + vector2(0, 3) * U, color(0.06f, 0.07f, 0.08f, 0.62f * a)); dl.AddTextSized(F_BOLD, size * U, b, color(1, 1, 1, a), s, w);
        }
        thePhone.endLayer();
    }

    // ---------------------------------------------------------------- you talk to them
    TalkDeck news; int with_ = 0; float since = 99.f, told = 99.f; vector2 toldAt; string askedFor = "", heard = ""; int talkN = 0;
    void frame(float dt) override { since += dt; told += dt; if (menuId == "folks" && with_ != 0) { if (since > 40.f) { closeMenu(); with_ = 0; } } }
    void leave() override { with_ = 0; }
    void offers(BeamClass@ t) override
    {
        if (@me != null || carryId >= 0 || tool != T_NONE || menuId != "") return; vector3 head; int who = game.personAhead(game.getCameraPosition(), game.getCameraDirection(), 2.9f, head); if (who <= 0) return; offer("folks:talk:" + who, "Talk", 0.35f);
    }
    /// He says this, whatever he was saying before
    bool speak(string s, float seconds) { heard = s; int no = game.personAnswer(with_, seconds); if (no == 0) return false; TalkLine l; l.no = no; l.a = l.b = s; lines[at_] = l; at_ = (at_ + 1) % int(lines.length()); return true; }
    string where_(vector3 p)
    {
        vector3 d = p - pos; float m = flat(p, pos) / 1609.f, a = atan2(d.x, -d.z) * 57.29578f; while (a < 0.f) a += 360.f; string w = WAYS[int(a / 45.f + 0.5f) % 8]; float ft = flat(p, pos) * 3.2808f;
        return ft < 400.f ? "Right over there, to the " + w : m < 0.2f ? "A few hundred feet " + w : m < 0.4f ? "A quarter mile " + w : m < 0.7f ? "Half a mile " + w : m < 1.4f ? "About a mile " + w : "About " + int(m + 0.5f) + " miles " + w;
    }
    bool nearestOf(string what, vector3 &out at, string &out name)
    {
        float d = 1e9f; name = ""; if (what == "gas") { for (uint i = 0; i < GAS_STATIONS.length(); i++) { float e = flat(GAS_STATIONS[i], pos); if (e < d) { d = e; at = GAS_STATIONS[i]; name = "gas station"; } } }
        else if (what == "parts" || what == "food") { int k = what == "parts" ? HK_SUPPLY : HK_DINER; for (uint i = 0; i < homes.length(); i++) if (homes[i].kind == k) { float e = flat(homes[i].at, pos); if (e < d) { d = e; at = homes[i].at; name = k == HK_SUPPLY ? "Corner Supply" : "Blue Heron Diner"; } } }
        else if (what == "cars") { for (uint i = 0; i < DEAL_POS.length(); i++) { float e = flat(DEAL_POS[i], pos); if (e < d) { d = e; at = dealPoint(i, vector3(21.f, 0, 0)); name = dealName(i); } } }
        else for (uint i = 0; i < YARD_POS.length(); i++) { float e = flat(YARD_POS[i], pos); if (e < d) { d = e; at = YARD_POS[i]; name = YARD_NAME[i]; } }
        return d < 1e8f;
    }
    void show()
    {
        openMenu("folks", "TALK"); menuNote = "\"" + heard + "\""; if (askedFor != "") menuLine("Mark it on my map"); menuLine("How's it going?"); menuLine("Heard anything new?"); menuLine("Where can I get gas?"); menuLine("Where do they sell parts?"); menuLine("Anybody selling cars around here?"); menuLine("Is there a junk yard?"); menuLine("Where can I eat?"); menuLine("Sorry about the driving"); menuLine("So long");
    }
    void action(string what, BeamClass@ t) override
    {
        array<string>@ f = what.split(":"); if (f.length() < 2) return; int who = parseInt(f[1]); if (who != with_) { talkN = 0; askedFor = ""; } with_ = who; since = 0.f; talkN++; float h = game.getHour(); string s = talkN > 5 ? decks[TK_BUSY].draw() : h > 4.f && h < 10.5f ? decks[TK_MORNING].draw() : h > 18.f || h < 4.f ? decks[TK_EVENING].draw() : decks[TK_HELLO].draw();
        if (!speak(s, 5.f) || talkN > 5) return; show();
    }
    void menu(int n) override
    {
        if (n < 0 || n >= int(menuItems.length())) { closeMenu(); if (n != -2) return; speak(decks[TK_BYE].draw(), 2.4f); return; } string l = menuItems[n], what = l == "Where can I get gas?" ? "gas" : l == "Where do they sell parts?" ? "parts" : l == "Anybody selling cars around here?" ? "cars" : l == "Is there a junk yard?" ? "junk" : l == "Where can I eat?" ? "food" : ""; since = 0.f;
        if (l == "Mark it on my map") { askedFor = ""; setWay(toldAt); closeMenu(); good("Waypoint set"); return; }
        if (l == "So long") { closeMenu(); speak(decks[TK_BYE].draw(), 2.4f); return; }
        if (what != "") { vector3 at; string name; if (nearestOf(what, at, name)) { toldAt = vector2(at.x, at.z); askedFor = what; speak(upper1(name) + "? " + where_(at) + ".", 6.f); } else speak("Not that I know of.", 3.f); }
        else speak(l == "How's it going?" ? decks[TK_FINE].draw() : l == "Heard anything new?" ? news.draw() : decks[TK_SORRY].draw(), 6.f); show();
    }
}
