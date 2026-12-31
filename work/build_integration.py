"""Rebuild the private dual-attack test from the local outputs tree."""
import argparse
import json
import struct
import subprocess
from pathlib import Path

import build866 as base
import hk866
from fo import fields, master, records, root

PLUGIN = '90d1bef205fe372624a9e8600fd78dadb479e26b9a59083a0b4ae9916288299e'
ANIMATIONS = {
    'Attack3': ('SlayerAttack/Attack866.json', b'HP_SweepCue',
                'cc28a505997ca2996d1815eafaaf25b4a30b1ba5818e41147688d43d4876011a'),
    'Attack1': ('DoubleRush/Attack3.json', b'HP_RushCue',
                'd4348782125908dec3005076067ddd5f978be4d911dd676a50ffc5ea133027dc'),
    'WalkForward': ('SlayerWalk/WalkForward.json', None,
                    '813509b4b5fa009c5064c09b0149f277edff71dc87ab31aabfb8451281d805f0'),
}
SOUNDS = {
    'Sweep': {47: 'f9e0c979fabf7393b179a12f14e19daec8f655cdc019037f1cf2a408b9f1f835',
              49: '0a76e9394f920126db0657f4b78de8b8ac8fc5d593db0d41364d2d23d38aec62'},
    'DoubleRush': {15: 'efd9996ce6b4d7b58794e28c54aabb7cf5bc5576675bf0240e1173fd7e5aca9e',
                   44: 'f75ce515a42322644254de06ba3df1ea5b75c4032e539e80607fbe719be68a78',
                   45: 'd67502ea3489623c110a1a0cb32760e901bd15fbdef7fe847c35917feb44ae25'},
}


def group(tag, bodies):
    block = b''.join(bodies)
    return b'GRUP' + base.u(24 + len(block)) + tag + bytes(12) + block


def bind_sounds(vmad):
    # VMAD v6, object format 2. Sound properties reference SNDR directly.
    assert vmad.endswith(base.SCRIPT + bytes(3))
    result = vmad[:-2] + struct.pack('<H', 2)
    for name, form in [(b'SweepDescriptor', 0x100080B), (b'RushDescriptor', 0x100080C)]:
        result += struct.pack('<H', len(name)) + name
        result += struct.pack('<BBHhI', 1, 1, 0, -1, form)
    return result


def build_plugin(source, output):
    raw = base.build_plugin(source / 'SlayerJoints/Data/HorrorPrototype.esp')
    base.check(raw, base.PLUGIN)
    pos = 24 + struct.unpack_from('<I', raw, 4)[0]
    header = bytearray(raw[:pos])
    struct.pack_into('<II', header, 34, 23, 0x80F)
    groups = {}
    while pos < len(raw):
        tag, size, kind = struct.unpack_from('<4sI4s', raw, pos)
        assert tag == b'GRUP' and size >= 24
        groups[kind] = raw[pos:pos+size]
        pos += size

    actors = groups[b'NPC_']
    entries = []
    pos = 24
    while pos < len(actors):
        tag, size, flags, form = struct.unpack_from('<4sIII', actors, pos)
        assert tag == b'NPC_' and not flags
        rows = list(fields(actors[pos+24:pos+24+size]))
        if form in (base.PROTOTYPE, base.TRIAL):
            rows = base.edit(rows, VMAD=bind_sounds(dict(rows)[b'VMAD']))
        entries.append(base.record(tag, form, rows))
        pos += 24 + size
    groups[b'NPC_'] = group(b'NPC_', entries)
    idle = groups[b'IDLE'][24:]
    rush = base.edit(fields(idle[24:]), EDID=base.z(b'HP_DRushIdle'), ENAM=base.z(b'meleeStart_1'))
    groups[b'IDLE'] = group(b'IDLE', [idle, base.record(b'IDLE', 0x100080A, rush)])

    template = next(list(fields(b)) for i, _, b in records(master, [b'SNDR']) if i == 0xD3994)
    descriptors, markers = [], []
    for j, (attack, variants) in enumerate(SOUNDS.items()):
        name = ('HP_SLY_' + attack).encode()
        paths = []
        for index, digest in variants.items():
            path = Path('Sound/FX/HorrorPrototype/Slayer') / f'HP_SLY_{attack}_{index}.wav'
            wav = (source / 'SlayerAudio/Data' / path).read_bytes()
            base.check(wav, digest)
            (output / path).parent.mkdir(parents=True, exist_ok=True)
            (output / path).write_bytes(wav)
            paths.append((b'ANAM', base.z(str(Path('Data') / path).encode())))
        rows = []
        for k, v in base.edit(template, EDID=base.z(name)):
            if k == b'ANAM':
                rows.extend(paths)
                paths = []
            else:
                rows.append((k, v))
        form = 0x100080B + j
        descriptors.append(base.record(b'SNDR', form, rows, 93))
        # Keep the original marker IDs reserved for compatibility.
        marker = [(b'EDID', base.z(name + b'Marker')), (b'OBND', bytes(12)), (b'SDSC', base.u(form))]
        markers.append(base.record(b'SOUN', 0x100080D + j, marker))
    groups[b'SOUN'] = group(b'SOUN', markers)
    groups[b'SNDR'] = group(b'SNDR', descriptors)
    order = b'RACE SOUN ARMO NPC_ IDLE CSTY ARMA SNDR'.split()
    plugin = header + b''.join(groups[k] for k in order)
    base.check(plugin, PLUGIN)
    (output / 'HorrorPrototype.esp').write_bytes(plugin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    output = args.destination.resolve()
    output.mkdir(parents=True, exist_ok=False)
    build_plugin(args.inputs, output)
    folder = output / 'Meshes' / base.PRIVATE.decode()
    folder.mkdir(parents=True)
    stock = b'SoundPlay.NPCFeralGhoulAttackDoubleSwipe'
    for name, (path, cue, digest) in ANIMATIONS.items():
        motion = json.loads((args.inputs / path).read_text())
        clip = hk866.encode(motion)
        if cue:
            assert clip.count(stock) == 1
            clip = clip.replace(stock, cue.ljust(len(stock), bytes(1)))
        base.check(clip, digest)
        dest = folder / (name + '.hkx')
        dest.write_bytes(clip)
        hk866.test(dest, motion)
    scripts = Path(__file__).resolve().parents[1] / 'scripts'
    inc = root / 'Data/Scripts/Source/Base'
    (output / 'Scripts').mkdir()
    subprocess.run([root / 'Papyrus Compiler/PapyrusCompiler.exe', 'HPProbe866.psc',
                    f'-i={inc};{scripts}', f'-o={output / "Scripts"}',
                    f'-f={inc / "Institute_Papyrus_Flags.flg"}'], cwd=scripts, check=True)
    assert (output / 'Scripts/HPProbe866.pex').read_bytes().startswith(bytes.fromhex('dec057fa03090200'))
    print('Verified plugin, three animation clips and five WAVs. Compiled HPProbe866.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()
