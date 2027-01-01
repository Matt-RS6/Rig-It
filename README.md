# Rig It

> The world is alive, and so is your engine

A multiplayer game about driving, wrecking, recovering and fixing trucks.
Built on the soft-body engine from [Rigs of Rods](https://www.rigsofrods.org). Licensed under GPL v3.

| Where | What |
|---|---|
| `rigit/content/` | Our vehicles and maps. Each folder becomes one bundle in the game |
| `rigit/scripts/` | Our game scripts |
| `rigit/wallpapers/` | Title and loading images |
| `rigit/tools/make_pak.py` | Packs all game data into `rigit.pak` |
| `rigit/rigit.iss` | Windows installer |
| `source/main/GameBrand.h` | Game name, version, and what the Play button starts |

**Windows build:** push to GitHub, open *Actions > Windows build*, and download the installer from the finished run.

**Releases:** every push to `main` is one. `rigit/VERSION` says which major release we are on. Raise it (0.1 to 0.2) for a major release: the whole game to download. Leave it, and the push becomes a hotfix (0.1.1, 0.1.2, ...): players download only what changed since the major release. See `rigit/tools/release.py`.

[CHANGELOG.md](CHANGELOG.md) has every version. The release page is made from it: write the new version at the top before pushing, `## 0.4 - its slogan` for a major release, `## Next` for a hotfix.

**Credits:** ground, bark and leaf scans from [ambientCG](https://ambientcg.com) (CC0). Starter, chime and lift recordings by freesound_community on [Pixabay](https://pixabay.com), cut and mixed for the game. The navigation voice is made with the speech synthesizer [eSpeak NG](https://github.com/espeak-ng/espeak-ng), the numbers on the Kumo's gauges are set in [Inter](https://rsms.me/inter) (SIL Open Font License).
