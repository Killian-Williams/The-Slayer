# The Slayer

## Motion 668 locomotion checkpoint

The private race uses Motion 668 for all eight run directions and both sprint variants. The shared graph and vanilla actors are unchanged.

| Slots | Cycle | Adaptation |
| --- | --- | --- |
| RunForward and Var1 through Var3 | 0.50 s | Same stride with separate diagnostic annotations |
| RunForwardLeft and RunForwardRight | 0.50 s | Rotated stride with torso compensation and native travel |
| RunLeft and RunRight | 0.77 and 0.90 s | Different lead feet and native lateral travel |
| RunBackward, RunBackwardLeft and RunBackwardRight | 0.77 s | Retreat paths with forward-facing upper body |
| SprintForward and SprintForwardVar1 | 0.63 s | Independent contact timing and native travel of 189.5 and 233.0 game units |

The five new directional clips looped exactly after decoding. Maximum offline planted blade drift was below 0.14 game units per stance. In the directional trial the first eight requests produced two hit markers each. The ninth stopped after two player hits. The actor resumed attacking. The recording and run-state log cannot identify individual directional weights or confirm a sustained retreat.

The visual substitution trial produced a distinctive wide-arm run. The four normal forward clips were restored afterward. In the sprint diagnostic test the actor repeatedly reported IsSprinting=True during pursuit, returned to False at close range and completed three attacks. The graph variable confirms sprint activation. Neither SprintStart nor SprintStop produced a callback, and the active HKX variant remains unknown. The logger polls on the existing timer, so sampling intervals vary.

For a repeat test, record a fresh prototype closing a long gap in an open room. Compare the same actor's SPRINT sample, IsSprinting, HitFrame and AttackEnd entries in the HP866 user log. REGISTER entries only report subscriptions. Watch for planted blade drift when changing direction. The diagonal half-blend estimate is an offline approximation.

## Combat audio and vocal reactions

[HPVoice](scripts/HPVoice.psc) runs on the two private actors alongside the attack driver. It plays one of two encounter growls, four pain cries or three death calls. The control actor keeps its earlier configuration.

| Trigger | Descriptor | Source sound IDs | Trial evidence |
| --- | --- | --- | --- |
| Combat entry | 080F | 36, 38 | 38 at 45.86 s |
| Health loss after a hit | 0810 | 25, 28, 29, 30 | 30 at 13.21 s, 28 at 17.49 s, 29 at 69.49 s |
| Dying or death | 0811 | 129, 130, 131 | 131 at 40.51 s, 130 at 69.99 s |

The assignments follow the source motion dependencies. The encounter growls come from a rising motion. The final trial confirmed all three categories by audio comparison and event logging. It did not exercise every variant. The script limits encounter calls to once per 15 seconds and pain cries to once per 1.6 seconds. Death stops the current voice and plays once. Native death physics remain active.

To test reactions, start recording before spawning a fresh actor. Allow two attacks, land two nonlethal hits two seconds apart, then finish the encounter. Listen through the collapse and check HPVoice entries in the HP866 log.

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

Use Windows, Python 3.12, NumPy 2.1.1, SciPy 1.14.1, PyTorch 2.14.1+cpu, the tested PC game archives and the Creation Kit Papyrus compiler with its base sources. Check the game path in work/fo.py. The builder requires these local inputs under the first argument.

- SlayerSource/rig2.json, SlayerSource/motions/2.json and SlayerSource/motions/668.json from the private extraction
- SlayerSource/fit_mesh.json and SlayerSource/joint.json from the mesh preparation workspace
- SlayerJoints/Data/HorrorPrototype.esp and the matching private mesh and material installation
- SlayerAttack/Attack866.json, DoubleRush/Attack3.json and SlayerWalk/WalkForward.json containing retargeted transforms
- SlayerAudio/Data/Sound/FX/HorrorPrototype/Slayer with the fourteen prepared mono WAVs named in [the integration builder](work/build_integration.py)

Run from the repository root. Choose a fresh destination outside the game directory.

```powershell
python work/build_integration.py outputs outputs/CombatCheckpoint/Data
```

The builder checks the plugin, sixteen HKX clips and fourteen WAVs against the tested hashes, decodes every animation and compiles both scripts. PEX output can vary between builds. The builder does not install files or launch the game.

For a repeat test, use a disposable room and find the current ID with `help "Slayer Prototype" 4 NPC_`. Spawn one fresh prototype, record at least four attacks with sound, and quit without saving. Check SFX_BIND, AUDIO, HitFrame and CONTACT in the HP866 user log.

The [locomotion builder](work/build668.py) runs the solvers in a temporary directory, preserves native travel and footstep annotations, and verifies all thirteen generated files. Numerical variation across environments may cause hash checks to fail. Use the tested versions above and keep the source inputs private.

### History

- [Forward and diagonal runs with sprint diagnostics](https://github.com/Killian-Williams/The-Slayer/commit/af2bd6adecc3a1e27ef3f775aebf2453d6776c98)
- [Encounter, pain and death audio](https://github.com/Killian-Williams/The-Slayer/commit/73a195bec5a24c652003a1ed5a527631101c696a)
- [Dual attacks and verified attack sounds](https://github.com/Killian-Williams/The-Slayer/commit/ab07f6bb34237bb08eb8df119f2fa30f4e22a203)
- [Motion 866 and the original trial driver](https://github.com/Killian-Williams/The-Slayer/commit/87c2d8af5e96c31e09601c3b51c43dabbe61a8f3)
- [Mesh preparation and offline retargeting](CHECKPOINT.md)
