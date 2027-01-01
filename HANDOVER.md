# Handover, last changed December 28

For the Claude that takes over on a friend's account. Read `CLAUDE.md` first: its rules hold. Then this.
You start with an empty machine and none of the earlier conversation, so everything you need is meant to be in here.

## Where it stands

- **0.5.3 is released** (`main`)
- **`next` holds everything after it:** wallets, trading for friends, hidden UI, truck extras, clothes, activities on foot, livelier people, new dust (merged December 28 from `claude/ecstatic-planck-dmcr6g`). It becomes 0.5.4 once Matt has played it
- `VERSION` in `Coop.cpp` is 4 in `next`: everybody needs the same build to play together
- What was tested and what wasn't is in `TEAMLOG.md`

## Ground rules

- **Don't push to `main`.** That is a release to every player at once. Ask Matt first; without his yes it stays on a branch
- Take the latest `next` into your branch before you start a task, and again before you hand it over
- Leave `next` and `work` as they are. Matt's Claude merges
- Every push builds Windows on GitHub (about 9 minutes). Red means not finished. `[skip ci]` on the last commit skips it, so hand over with a commit that has been built
- Tell Matt plainly what you tested and what you didn't. He tests on his PC and answers from his phone: short messages, no jargon
- After every push, and when you stop, write into `TEAMLOG.md` (it says where and how): what is done, what is half done, what you tried that didn't work

## Next tasks for the friend's Claude, in this order

Matt chose these on December 28. One task at a time, each handed over by itself: a big merge is hard to test on a real PC.

### 1. What breaks in the playtest
Comes before everything else, whenever something turns up. Matt and his friends play the test build `test-0.5.4-coop`; what they find goes under "For the other one" in `TEAMLOG.md`.

### 2. Friends buy shops and garages too
Matt said yes. Today `rigit_start.as` turns a guest away ("Only the host can buy it").
- Whoever buys it pays from his own wallet and is the only one who can sell it. Everybody can use it, like a home somebody else has leased
- `shareShops()` and `takeShops()` carry who owns what to a friend, but not back to the host: that is the part to build
- Two buy the same one at the same moment: the first one has it, the other one keeps his money
- It has to be there after the owner left and came back, and a save from before must load with the host as the owner

### 3. Xbox controller support
A good default layout for driving, walking and the menus. The engine reads joysticks already (OIS).
- On foot: sticks to walk and look, one button for what E does, one each for jump, crouch, the hotbar and the phone. In the truck: triggers for gas and brake, stick to steer, buttons for ignition, starter, lever and lights
- Every menu, the map, the phone and the shop computer have to work without a mouse. Offers on the screen name the button instead of the key while a controller is in use
- Keyboard and mouse go on working the way they do. The `InputEngine` enum, table and script binding must match, or the game doesn't start
- It can't be tested on the Linux machine: say so, and ask for somebody with a controller

### 4. Truck gear
From the roadmap for 0.6. Real parts that go on and come off by hand like the rest, with weight, wear and a price. The roof lights from Calder Graphics stay what they are.
- Front and rear: bull bars, more bumpers, light bars
- Roof and bed: roof racks, bed racks, ladder racks, spare tire holders, camper shells, and a full camper you can sleep in
- Sides: side steps
- Exhausts: single, dual, side exit and stacks, each with a sound of its own
- Windshield wipers with speeds and blades that wear. Rain comes much later, so they only move for now
- Not yet: the snow plow, it waits for snow

### 5. Trailers
Flatbed, box and car hauler. They hitch to the truck, brake, have lights, wear tires, and carry cargo that can be strapped down. A vehicle drives onto the hauler and stays on it. In co-op the trailer moves with whoever pulls it, for everybody.

**Built, Jan 1, on `claude/ecstatic-planck-dmcr6g`, waits for the merge.** What you need to know to go on with it:
- The models and `.truck` files come out of `rigit/tools/trailer/export.py` (`common.py`, `flat.py`, `box.py`, `car.py`), which also writes `rigit_trailer_data.as`. Don't edit those by hand. They are in `rigit/content/trailers`, because `rigit/tools/truck/export.py` empties `content/pickup`
- Every vehicle has the ball already: node `fr_HT`, lock group 8. The coupler `tl_C` is on the trailer. A new vehicle needs that node, or it can't pull
- The car hauler ties a vehicle down with hook group -9 to its frame nodes, lock group 7. A new vehicle needs that group on its frame, or it can't be tied
- Trailers have the keys 700 to 899 in each player's own thousand, so they never meet a vehicle's key
- `rigit_trailers.as` keeps and hitches them, `_load` is cargo and straps, `_car` the hauler, `_doors` the box, `_shop` the phone and the salesman, `_coop` the lines `h i o e E`
- What is weak: see "Known" in the team log of Jan 1

### 6. The front-wheel-drive car
The biggest one. **Write a short plan first and let Matt see it before you build:** what it looks like, its parts, and what has to change in the truck's part system to carry a second kind of vehicle. Decided so far:
- A car of our own design, no real make or model. Same style as the truck: low poly, clean lines, no gaps
- A full front cradle: engine, transaxle and subframe come out of the bottom as one unit
- CV axles, struts and a transaxle as real parts that wear
- A cradle stand for the shop floor that carries the whole unit and rolls
- Taking it out: raise the car and drain it; front suspension off; axles, hoses, wiring, exhaust, shifter and steering shaft off; stand under the cradle; lower the car onto it; unbolt the subframe; raise the car and roll the stand out. Back in the other way round. The subframe bolts only come loose once the stand carries the weight
- Taxi work in the new car

## What stays with Matt's Claude

- Motels in the ten towns without one, and everything else on the map
- Merges into `next`, releases, the version and its heading in the changelog
- A save from 0.5.4 for `rigit/tools/check/saves`, with two wallets in it, before that is released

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
   | AngelScript (`sdk/angelscript/projects/cmake`) | any mirror of AngelScript | **2.35.1**, the version in `conanfile.py`. Not a newer one: 2.38 accepts scripts the real game refuses |
   | Caelum | RigsOfRods/ogre-caelum | 70fcf62 |
   | PagedGeometry | AnotherFoxGuy/ogre-pagedgeometry | v1.2.0 |
   | SocketW | AnotherFoxGuy/SocketW | a437a35 |
   | jsoncpp | open-source-parsers/jsoncpp | 1.9.5 |

   What a second machine needed besides: PagedGeometry with `-DPAGEDGEOMETRY_BUILD_SAMPLES=OFF` and `-include Ogre.h`, the game with `-DAS_DEPRECATED`. Without Caelum's own files the clock stands still at noon: to see something at night, change `darkness()` in the test copy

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
