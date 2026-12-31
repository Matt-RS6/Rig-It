# The release check

Before every release, on the Linux test build:

    python3 rigit/tools/check/check.py --log

It loads every save in `saves/` in the real game, waits, saves again, and loads that once more. It fails if

- the story does not come up, or a script reports an error
- the game crashes on the way from one save to another, or back to the menu, without being closed in between
- the truck sinks, falls, rolls off or stands somewhere else than it did, or you do
- money, homes, apartments, parts of the truck or things you own are gone
- downtown Ashburn got slower than the limits in `fps.py`, or 25 % slower than in the release before (`history.csv`)

`last.txt` holds the last result. Only release when it ends with `OK`.

## Saves

One file per version and situation, named by the version that wrote it. They are never changed. **Add one before every release that changes what is saved.** 0.1 and 0.2 are real saves of those builds; 0.3 and 0.4.1 were put together from the places that map had.

## Also here

- `balance.py`: what every job pays by the hour, and what things cost, straight from the scripts
- `paving.py`: does the ground poke through driveways, paths and parking lots? `--fix OUT.raw` lowers it under the paving by as little as it takes. Run it on the finished map, after everything else that changes the land
- `harness/`: the scripts that build, pack, start and steer the game on Linux. They expect the engine build in `/home/claude/ror` (or `ROR=`) and a home folder for the game in `/home/claude/rigit-home` (or `RIGIT_HOME=`)
