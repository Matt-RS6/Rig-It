# Handover: December 27 to Tuesday, December 29

For the Claude that takes over on a friend's account. Read `CLAUDE.md` first: its rules hold. Then this.
You start with an empty machine and none of the earlier conversation, so everything you need is meant to be in here.

## Where it stands

- **0.5.3 is released** (`main` = `next` = `work` when this was written). It gave co-op a vehicle for everyone, shared parts, jacks and fluids, and fixed the random crash
- The last check before the release was OK on all ten saves and on frame rate
- Wallets are still shared in co-op, and only the host can buy and sell vehicles

## Ground rules until Tuesday

- **Don't push to `main`.** That is a release to every player at once. Ask Matt first; without his yes it stays on a branch
- Work on a branch of your own, made from `next`, with a name that says what it is (`wallets`, `hide-ui`). Push it often. One branch per task
- Leave `next` and `work` as they are. Matt's Claude merges on Tuesday
- Every push builds Windows on GitHub (about 9 minutes). Red means not finished
- Tell Matt plainly what you tested and what you didn't. He tests on his PC and answers from his phone: short messages, no jargon
- After every push, and when you stop, write into `TEAMLOG.md` (it says where and how): what is done, what is half done, what you tried that didn't work

## What to do, in this order

### 1. Hide the UI for screenshots (small, a good first one)
GitHub #12: one key hides everything on the screen that isn't the world, the same key brings it back, and photos never have it in them.
The bug report's photo already leaves ImGui out: look for `photo` in `source/main/main.cpp`. The phone has a camera of its own. The keys are in `source/main/utils/InputEngine.cpp`; if you add or remove one, the enum, the table and the script binding must match, or the game doesn't start.

### 2. A wallet for every player (the big one)
Everyone shares `money` today (`purseFrame()` and the `m` line in `rigit/scripts/rigit_coop.as`).
- Each player has his own, kept in the host's save under his number (as `cp<number>_...` is for his place and pockets), so it's there when he comes back
- Whoever does a job, sells something or pays, it's his money. A way to hand cash to a friend who stands next to you
- An old co-op save: the money stays with the host, a friend starts with a fair sum. **Ask Matt how much**
- Decide what stays shared (homes, garages, rent) and write it into the changelog

### 3. Friends buy and sell vehicles too
`Trade` in `rigit_trade.as` stops early for a guest. The vehicles themselves are shared already (`rigit_cars.as`: every one has a number, `V` and `v` tell the others about a new or a sold one). Dealers' stock is made up separately in every game: it has to come from the host first. A friend's own truck (`friend` is set) can't be sold: keep that.

### 4. Go through everything with two players
None of this has been tried together since 0.5: fishing, pool, darts, cards, basketball, wildlife, junk yards and the hoist, hijackers and thieves, phone and 911, leaving in the middle of something and coming back, the host quitting. Also the creeper and washing from 0.5.3. Fix what breaks, write down what you can't fix.

### 5. If there's time: Xbox controller support
First item of 0.6 that stands on its own. The engine reads joysticks already (OIS); what is missing is a good default layout for driving, walking and the menus. It can't be tested without a controller: have Matt or a friend try it.

## Leave these alone

- **The map, motels in more towns, new lots.** The world's work folder (860 MB) is not in the repository, so it can't be rebuilt from here. The ten towns without a motel are on Matt's Claude's list
- **Weather and lighting**: benched by Matt until it's planned
- **Homes and lots must not move** before the 0.7 rebuild, and pay and rent stay as they are
- Anything out of other people's mods or games, the vehicle pack that was measured for reference included. Self made or CC0 only
- GitHub issues: read only

## Bugs that need somebody at a PC

- #4: the mouse can't leave the window. #5: getting out of the truck put you miles away. Both should be fixed; HybridLWB reported them and can say
- #6, #7, #8 are from version 0.2.3. The roads, the traffic and the water have been rebuilt since. Matt decides what gets closed

## If somebody crashes

`Documents\My Games\Rig It\logs`: `crash.txt` (where, or the error in words), `RoR.log` (this session), `RoR.last.log` (the one before). Ask them not to start the game twice after a crash. A friend's note is also written into the host's `RoR.log` when he rejoins: look for `game went down`.
The numbers in `crash.txt` are offsets into the module; the names to them are in `rigit.map`, an artifact of every Windows build.

## Building and testing on Linux

You can work without it: scripts and C++ can be checked by the Windows build, but it doesn't compile the AngelScript. **A mistake in a script only shows when the game starts**, so for anything beyond the smallest change you want this. The scripts in `rigit/tools/check/harness` are copies of the ones used so far. They have only ever run on one machine, so expect to fix a path here and there.

Ubuntu 24.04, 8 GB of memory, about 5 GB of disk, no graphics card needed. The first build takes an hour or more.

1. Clone the repository to `/home/claude/rig-it` and once more to `/home/claude/ror/engine-2026.01`. Copy the harness to `/home/claude/ror`
2. Packages: `ninja-build cmake xvfb xdotool imagemagick rapidjson-dev nvidia-cg-toolkit nvidia-cg-dev` and the dev packages of ois, openal, curl, openssl, freeimage, freetype, fmt, pugixml, zzip, GL, GLU, Xaw, Xrandr
3. Into `/home/claude/ror/deps`, built and installed into `/home/claude/ror/prefix` (`builddeps.sh` has the switches for OGRE, SocketW and MyGUI):

   | What | From | Version |
   |---|---|---|
   | OGRE, with the Cg plugin on | OGRECave/ogre | v1.11.6 |
   | MyGUI | MyGUI/mygui | MyGUI3.4.0 |
   | AngelScript (`sdk/angelscript/projects/cmake`) | anjo76/angelscript | v2.38.0 |
   | Caelum | RigsOfRods/ogre-caelum | 70fcf62 |
   | PagedGeometry | AnotherFoxGuy/ogre-pagedgeometry | v1.2.0 |
   | SocketW | AnotherFoxGuy/SocketW | a437a35 |
   | jsoncpp | open-source-parsers/jsoncpp | 1.9.5 |

4. The game: `cmake -S engine-2026.01 -B b-ror -GNinja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=/home/claude/ror/prefix -DCMAKE_CXX_FLAGS="-w -fpermissive"`, then `./build.sh`
5. `/home/claude/rigit-test` gets `plugins.cfg`, `/home/claude/rigit-home/.rigit/config` gets `ogre.cfg` (both in the harness). For two players a second home, `/home/claude/rigit-home2`

Then:

- `./chk2.sh | grep -a "Error ="`: do the scripts compile? Nothing means yes
- `python3 rigit/tools/check/check.py`: loads all old saves, 40 minutes. With names of saves behind it, only those. Frame rate depends on the machine: compare with the last release on the same one, not with `history.csv`
- One game to try something in: `harness/duo/one2.sh "<script that runs on F10>"`
- Two games: copy `harness/duo/` to `/tmp` and `up.py` to `/tmp/door/`, then `bash /tmp/up5.sh "<F10 script>"`, keys with `/tmp/key.sh h|g <key> <seconds>`, state with `/tmp/st.sh`. **It runs without a network on purpose** (`unshare -n`): hosting knocks at the router to open a port, and that must never happen on a machine that isn't yours. Two games need about 9 GB, so add swap

## Things that cost time before

- `rigit_coop.as` starts with a list of every line the two games send each other. Keep it true. Change what is sent and `VERSION` in `Coop.cpp` goes up by one, or two versions of the game misunderstand each other
- Whoever drives or works on a vehicle works out its physics (`coopIsMine`). Everybody else shows it. A change made by someone who isn't the one gets overwritten unless it's sent to him
- The engine keeps its own count of oil, coolant and transmission fluid. Set them with `setFluid()`, not in the script's `Rig` alone
- An item that turns into something else while in use (jack, creeper) disappears for the others unless that something is sent as well
- A model that doesn't exist used to end the game. Check a mesh is there before asking for it by a name put together from parts
- `git add` with names. `gfxmark`, `rigit/tools/radio/` and `rigit/content/radio` never go in

## Log

Kept in `TEAMLOG.md`, for both sides.
