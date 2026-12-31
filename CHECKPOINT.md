# Slayer prototype checkpoint

The private test build uses a separate NPC and skin on the Fallout 4 feral ghoul skeleton. The last in-game test covered movement, attacks and ragdoll with the stock animation graph. The first custom attack is an offline retarget of source motion 866. This checkpoint predates HKX conversion.

## Reproducing the retarget

These are development scripts for the original workspace layout. They require local game data, extracted source material and intermediate mesh files. No game assets, generated meshes, animations, plugins, saves or videos are included.

* Run from work with Python 3.12, NumPy, SciPy, PyTorch and Pillow. Check the game path in fo.py first. Archive offsets and clip indices are specific to the tested installation.
* Supply outputs/SlayerSource/rig2.json and motions/2.json and motions/866.json under that source folder. Place fit_mesh.json and joint.json in work. The latter contains the refined body weights.
* Run python optimize866.py to solve the 65-track animation, then run bake866.py in Blender 5.3 with the local SlayerNative.blend open. The script saves and reloads a new scene and checks all 41 samples. Use preview866.py with the local SlayerMaterials texture folder for a silent review.
* Inspect the crouch for hip compression. The source markers have no gameplay effect until they are mapped and tested. No shared animation should be replaced.

The NIF and plugin tools are separate snapshots of the prototype build process. They require additional local inputs. No installer is included.
