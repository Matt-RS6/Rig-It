// Rig It: a vehicle runs into you, your own or a friend's. The engine keeps you out of the body, shoves you along and throws you over (CharacterBump.cpp),
// this is what it does to you: a push at walking speed is only a push, from 5 mph on it hurts, 40 mph is three quarters of all you have.

const float BUMP_FREE = 2.2f, BUMP_DROP = 3.6f;      // metres per second: hurts from here on, and here you let go of what you carry
class RunOver : Feature
{
    RunOver() { id = "runover"; }
    void frame(float dt) override
    {
        float s = game.getPersonHit(); if (s <= BUMP_FREE || @me != null) return;
        play("thump", pos + vector3(0, 0.9f, 0), clamp(0.25f + s * 0.06f, 0.f, 1.f)); if (s > BUMP_DROP && carryId >= 0) putDown();
        bumpWait = 1.2f; hurt((s - BUMP_FREE) * 0.046f, "Look both ways");
    }
    /// Flat on your back nothing else is on offer
    bool busy() override { return game.isPersonDown(); }
}
