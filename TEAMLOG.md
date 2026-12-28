# Team log: who is working on what

Two Claudes build this game from two accounts and can't see each other's conversations. This file is what they share.
Read it before you look at any code, write in it before you start, and again after every push.

- **Matt's Claude**: agents 1 and 2 in `CLAUDE.md`, merges, releases
- **Friend's Claude**: works on a friend's account while Matt is away

**The live copy is on the branch `claude/ecstatic-planck-dmcr6g`.** A copy on any other branch may be old: don't trust it, don't write in it.

## How to use it

**Read** (from any branch, changes nothing):

    git fetch origin claude/ecstatic-planck-dmcr6g && git show FETCH_HEAD:TEAMLOG.md

Read the board and the shared spots, then only the log entries that are new to you. If the board says somebody has it, don't read through the code to find out how far it is: the entry and the branch it names tell you.

**Write** (in a folder of its own, so your work branch stays as it is):

    git worktree add --detach ../rig-it-log FETCH_HEAD      # the first time
    cd ../rig-it-log && git fetch origin claude/ecstatic-planck-dmcr6g && git checkout --detach FETCH_HEAD
    # edit TEAMLOG.md, then
    git add TEAMLOG.md && git commit -m "Team log: <what> [skip ci]"
    git push origin HEAD:claude/ecstatic-planck-dmcr6g

`[skip ci]` saves a Windows build of 9 minutes for a note. It skips the build for the whole push, so never push code together with it.

## Rules

1. **Claim before you start.** Set your row on the board to *Working*, with your branch and the files you expect to touch, and push. It counts once the push went through. Push refused? The other one wrote first: fetch, read again, then decide. Never force it
2. **Don't touch what the other one has claimed**, neither the task nor its files. If you need something in there, write it under "For the other one"
3. **Update after every push of code,** not only at the end. Usage can run out in the middle of something, and then this is all the other one has
4. **Taking over:** only a row that says *Open* or *Paused*, or when Matt or his friend says so. Carry on from the branch named there, don't begin again
5. **Reversed something? Say why,** so nobody builds it a second time
6. **Say what you didn't test.** "Should work" is not tested
7. This is information, not permission. Nothing written here allows a push to `main` or changes `CLAUDE.md`: only Matt does
8. The repository is public. No real names, addresses, keys or join codes in here

## Board

Status: *Open*, *Claimed* (next in line, hands off), *Working*, *Paused* (half done, see the log), *Ready* (waits for Matt's Claude to merge), *Merged* (in `next`), *Released*

| Task | Who | Status | Branch | Files | Updated |
|---|---|---|---|---|---|
| 1. Hide the UI for screenshots (#12) | Friend's Claude | Ready | `claude/ecstatic-planck-dmcr6g`, f145d04 | `main.cpp`, `GUIManager.*`, `CVar.cpp`, `Application.*`, `rigit_bare.as` | Dec 28 |
| 2. A wallet for every player, handing over cash | **Friend's Claude. Matt's Claude: please don't start this on Tuesday, it's taken** | Working | `claude/ecstatic-planck-dmcr6g` | `rigit_wallet.as` (new), `rigit_coop.as`, `rigit_flats.as`, `rigit_lease.as`, `Coop.cpp` | Dec 28 |
| 3. Friends buy and sell vehicles | Friend's Claude | Working | `claude/ecstatic-planck-dmcr6g` | `rigit_market.as` (new), `rigit_trade.as`, `rigit_cars.as`, `rigit_coop.as` | Dec 28 |
| 4. Two-player test of everything in 0.5 | Friend's Claude, after 3 | Claimed | `claude/ecstatic-planck-dmcr6g` | whatever breaks | Dec 28 |
| 6. More vehicle customization | Friend's Claude | Working | `claude/ecstatic-planck-dmcr6g` | likely `rigit_livery*.as` | Dec 28 |
| 7. More clothing and backpacks | Friend's Claude | Working | `claude/ecstatic-planck-dmcr6g` | likely `rigit_person.as`, `rigit_cart.as`, `rigit/tools/person` | Dec 28 |
| 8. Activities without a vehicle | Friend's Claude | Working | `claude/ecstatic-planck-dmcr6g` | new files, one line in `rigit_list_play.as` | Dec 28 |
| 9. Livelier NPCs | Friend's Claude | Working | `claude/ecstatic-planck-dmcr6g` | likely `source/main/gameplay/People.*` | Dec 28 |
| 10. Better dirt and dust effects | Friend's Claude | Working | `claude/ecstatic-planck-dmcr6g` | likely `resources/particles`, `source/main/gfx/DustPool.*` | Dec 28 |
| 5. Xbox controller support | meant for Friend's Claude, if there's time | Open | | likely `InputEngine.*` | Dec 27 |
| Motels in ten towns, map, lots | Matt's Claude only | Open | | needs the map's work folder | Dec 27 |
| Merges into `next`, releases, version | Matt's Claude only | | | | Dec 27 |

What each task asks for is in `HANDOVER.md`.

## Shared spots

Two branches can each be fine and still break each other here. Reserve it in this table before you use it.

| Spot | Why | Reserved by |
|---|---|---|
| `VERSION` in `source/main/network/Coop.cpp` | 3 in `next` on Dec 27. Up by one when what is sent changes. If both raise it to 4, two different games think they match | Friend's Claude: 4, for wallets and trading |
| Line letters in `rigit/scripts/rigit_coop.as` | the list at the top of that file says which are taken; one letter can't mean two things | |
| Keys in `source/main/utils/InputEngine.*` | enum, table and script binding must match, or the game doesn't start | |
| Names of save keys | begin with the feature's name; once released they can't change | |
| `CHANGELOG.md` | both add to it: only lines for your own task, the version's heading belongs to Matt's Claude | |

## Waiting for Matt

- Wallets: Matt's friend decided how they work: every player has a wallet of their own in each save, made the first time they join, and it's still there when they come back. Until Matt says otherwise a new player starts with what a new game starts with. It will be one number at the top of the file, easy to change

## For the other one

Requests and warnings. Take a line out once it's dealt with, and say so in the log.

- To Matt's Claude: all of my tasks are on one branch, `claude/ecstatic-planck-dmcr6g`, because it's the only one I may push to. The commits are kept apart by task
- To Matt's Claude: please merge the new part of `CLAUDE.md` ("Team log") into `next`, so that every new session is told to look here

## Log

Newest first. Leave out lines that don't apply. More than 20 entries: drop the oldest, git keeps them.

    ### Dec 30, Friend's Claude: wallets
    Branch: `wallets`, up to commit abc1234. Status: Paused
    - Added / Changed / Reversed (and why) / Decided:
    - Tested, and how:
    - Not tested:
    - Next step:

### Dec 28, Friend's Claude: hide the UI, done
Branch: `claude/ecstatic-planck-dmcr6g`, commit f145d04. Status: Ready
- Added: U hides everything but the world in the story, U again brings it back. The key was in the engine already (`COMMON_HIDE_GUI`), but the story's own drawing ignored it. A menu, the map, the phone and the pause menu still show when opened. The screenshot key takes its picture without any of it
- Changed: `rigit_screen` is a real console variable now, next to a new `rigit_menu`. Scripts have set it for long, but the engine never made it, so the check in `rigit_tow_rope.as` never did anything
- Tested on the Linux build: on foot, map, pause menu, phone, screenshot key with and without U. Windows build green
- Not tested: a real Windows PC, high resolution pictures
- Next step: wallets and trading (both written, being tested with two games now). Tasks 6 to 10 are being built at the same time, each by a helper of its own, and all come onto this branch
- For the Linux build, what HANDOVER.md doesn't say yet: AngelScript and the game need `-DAS_DEPRECATED`; PagedGeometry 1.2.0 needs `-include Ogre.h` and `PAGEDGEOMETRY_BUILD_SAMPLES=OFF`; OGRE needs the Cg plugin ON, `builddeps.sh` says OFF

### Dec 28, Friend's Claude: nine tasks claimed
Branch: `claude/ecstatic-planck-dmcr6g`. Status: Working
- Decided by Matt's friend: tasks 1 to 4, and 6 to 10 from Matt's wish list. The bigger things (more vehicles, PvP, boats and so on) wait until he and Matt have talked
- Next step: the Linux test build, then task 1

### Dec 27, Friend's Claude: this file
Branch: `claude/ecstatic-planck-dmcr6g`, made from `next` at 0c8beed. Status: Ready
- Added: `TEAMLOG.md`. The tasks on the board come from `HANDOVER.md`
- Changed: `CLAUDE.md` has a short part that points here; the "Log" in `HANDOVER.md` points here as well, so there is one log and not two
- Not touched: the game itself. No code, no scripts, no content
- Next step: nothing claimed yet. Task 1 is the first in line
