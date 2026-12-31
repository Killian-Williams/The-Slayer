# The Slayer

## Dual attacks and original attack audio

The private prototype alternates the Motion 866 sweep with Motion 3 Double Rush. Both use the feral ghoul graph and native hit handling. This checkpoint also stages the Motion 6 forward walk. The repository contains development source only. Extracted assets, compiled files, saves, logs and recordings stay local.

### What the playtest established

The 23.7-second recording included three Double Rush sequences and two sweeps. Audio comparison matched all five variants. The HP866 log showed both sound properties resolved and separate playback IDs for the attacks.

| Attack | Private slot | Graph event | Sound descriptor | Matched variants |
| --- | --- | --- | --- | --- |
| Sweep | Attack3.hkx | meleeStart_3 | 080B | 47, 49 |
| Double Rush | Attack1.hkx | meleeStart_1 | 080C | 15, 44, 45 |

The [Papyrus driver](scripts/HPProbe866.psc) enables scripted requests for local IDs 0800 and 0808. The race control 0805 remains excluded. Requests are capped at 12 and gated by combat state, range, facing, detection and readiness. The hit probe observes contact and health. It does not inflict damage.

The plugin binds SweepDescriptor and RushDescriptor directly to SNDR records in the two actors' VMAD properties. The old SOUN markers at 080D and 080E returned None when cast to Sound. The driver now retries descriptor lookup if necessary. It requests one sound per sequence, including both swings in each Double Rush sample.

The walk passed offline loop and contact checks. Footstep events alone do not identify the clip playing in game. Confirm forward walking separately. A hit event alone does not establish damage.

### Rebuild the private update

Use Windows, Python 3.12, NumPy, SciPy, the tested PC game archives and the Creation Kit Papyrus compiler with its base sources. Check the game path in work/fo.py. The builder requires these local inputs under the first argument.

- SlayerJoints/Data/HorrorPrototype.esp and the matching private mesh and material installation
- SlayerAttack/Attack866.json, DoubleRush/Attack3.json and SlayerWalk/WalkForward.json containing retargeted transforms
- SlayerAudio/Data/Sound/FX/HorrorPrototype/Slayer with the five prepared mono WAVs named in [the integration builder](work/build_integration.py)

Run from the repository root. Choose a fresh destination outside the game directory.

```powershell
python work/build_integration.py outputs outputs/CombatCheckpoint/Data
```

The builder checks the plugin, three HKX clips and five WAVs against the tested hashes, decodes every animation and compiles the script. PEX output can vary between builds. The builder does not install files or launch the game.

For a repeat test, use a disposable room and find the current ID with `help "Slayer Prototype" 4 NPC_`. Spawn one fresh prototype, record at least four attacks with sound, and quit without saving. Check SFX_BIND, AUDIO, HitFrame and CONTACT in the HP866 user log.

### History

- [Motion 866 and the original trial driver](https://github.com/Killian-Williams/The-Slayer/commit/87c2d8af5e96c31e09601c3b51c43dabbe61a8f3)
- [Mesh preparation and offline retargeting](CHECKPOINT.md)
