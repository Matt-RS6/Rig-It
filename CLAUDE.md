# Rig It: rules for everyone who works on this repository

## Branches
- `main` is public. Every push to it is a release to all players. Only the release agent merges into it, and only after a green Windows build and `rigit/tools/check/check.py` = OK
- `work`: hotfixes for the released version. `next`: the next big update. Everyone else works on a branch of their own, made from `next`, and hands it over for the merge
- Take the latest `next` into your branch before you hand it over. Small commits, `git add` with names, never everything at once

## Who does what
- Agent 1: the engine (`source/`), the map and roads, homes, furniture, stores, phone, trade, releases, changelog and version
- Agent 2: co-op (`source/main/network/Coop.*`, `rigit/scripts/rigit_coop.as` and the hooks they need elsewhere): a wallet and a truck of his own for every player, then making the rest hold up in co-op. The activities of 0.5 are done, agent 1 looks after them
- Need something from the other side? Write it into the handover, don't change it yourself

## New features
- One file of its own per feature, plugged in through `rigit/scripts/rigit_feature.as`. Agent 1 adds it to `rigit_list_home.as`, agent 2 to `rigit_list_play.as`
- `rigit_game.as` stays as it is. A hook is missing? Ask agent 1
- Save keys begin with the feature's name. A save from before must load without them
- An action is offered only while the dot is on the thing

## Content
- Sounds and pictures: self made or CC0, with the source noted. Nothing out of other people's mods
- Imperial units everywhere
- GitHub issues: read only. No comments, no closing, no "fixes #N"
