# The Slayer

## Motion 866 in-game checkpoint

The Slayer Sweep Trial plays a grounded, rotating two-blade attack on Fallout 4's feral ghoul skeleton. This repository contains development source. Game data, compiled plugins, footage, logs and extracted assets remain local.

The [earlier checkpoint](CHECKPOINT.md) describes preparation of the mesh and offline retarget. The current checkpoint adds the [HKX encoder](work/hk866.py), [plugin builder](work/build866.py) and [Papyrus driver](scripts/HPProbe866.psc).

### Test configuration

| Local ID | Role |
| --- | --- |
| 0800 | Private-race baseline |
| 0804 | Private race with its own animation path first and the native path second |
| 0805 | Original-race comparison actor |
| 0808 | Slayer Sweep Trial, the only base actor that enables scripted requests |
| 0809 | IDLE dispatching meleeStart_3 through the feral ghoul root graph |

The trial keeps the native attack-data source. The driver checks the combat target, distance, detection, facing and readiness. It tries PlayIdle first and switches methods if no hit marker arrives before the result check. It does not apply scripted damage. The diagnostic driver has a 12-request cap per fresh actor and a bounded sampling timer.

### Recorded results

| Clip | PlayIdle accepted | PlayAnimation accepted | AttackEnd | weaponSwing | HitFrame |
| --- | --- | --- | --- | --- | --- |
| Native double swipe | 11/11 | Unused | 11 | 22 | 22 |
| Motion 866 | 6/6 | 0/1 | 6 | 12 | 12 |

The third-person recording shows the crouch, sweep and recovery around 24–26 seconds. The first result check reported zero markers before two delayed callbacks arrived. Count the event stream separately from the per-request summary. The fallback failed once. Hit markers alone do not establish health damage, and the test used god mode.

### Rebuild the checkpoint locally

Use Windows, Python 3.12, NumPy and SciPy. Check the game directory in work/fo.py. The readers depend on the tested PC archive layout and the encoder checks the original Attack3 hash. Run from the repository root with an existing local SlayerJoints skin plugin and the retargeted Attack866.json. The destination must be new.

```powershell
python work/build866.py outputs/SlayerJoints/Data/HorrorPrototype.esp outputs/SlayerAttack/Attack866.json outputs/Checkpoint866
```

The builder stages HorrorPrototype.esp and Meshes/Actors/HorrorPrototype/Animations/Attack3.hkx. It verifies both against the recorded SHA-256 digests, decodes the 41 samples on 65 tracks and checks joint error. The tested rebuild matched both installed binaries byte for byte. The maximum joint-position error after compression was 0.096 game units.

Change into the scripts directory first so the compiler does not interpret the folder as a namespace. Compile HPProbe866.psc with the Fallout 4 Creation Kit Papyrus compiler, the base script sources and Institute_Papyrus_Flags.flg. Place the resulting HPProbe866.pex under Scripts in the staging directory. The installed PEX matched the trial binary. Recompilation can change compiler metadata. The existing private mesh, materials and textures are required separately. These tools do not install the trial.

For a repeat test, use a clean disposable room and find the current form ID with `help "Slayer Sweep Trial" 4 NPC_`. Spawn one trial actor, record the approach and recovery, and quit without saving. With Papyrus logging enabled, review the HP866 user log for REQUEST, RETURN, HitFrame and AttackEnd.
