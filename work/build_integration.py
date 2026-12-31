"""Rebuild the private dual-attack test from the local outputs tree."""
import argparse
import json
import struct
import subprocess
from pathlib import Path

import build866 as base
import hk866
import build668
from fo import fields, master, records, root

PLUGIN = '0c07f512747da0c28b9716575c593ac33ca26e9a4b485c015c25d735b70a6015'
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
    'SustainedGrowl': {
        36: 'c090c07fec71b3df3beb11a9245574353ad71b62cd09e87497164a5e8a54ec38',
        38: '49a4e60d69713a770a2bda697252742c1f6cf7a1e8973efbe7dfb9ae949b22db',
    },
    'Cry': {
        25: '2a4d9c3b54489b9f81548ea8c9f6c0500e4a3873262ac33a36f4c2d8503ba969',
        28: '0a6d7600ad93c50a9df1e82a5c59b0ccdb114f0e1871494d9d0bf93755ca106a',
        29: '76c45cd54a3e6c61c25fd0768ec8c1d5595b26d16b3777cabd54ac3f180aa8ce',
        30: '1e44427fd6b30d2cb293f905ff4108a3ec512b3df3d967d1850fe058350fd61b',
    },
    'Growl': {
        129: 'f6081c71983a5ac3c6979baa431efb84e88f4218e64c1b4acde8160b7a4b480e',
        130: '544df9fc50f3f503de5fde5ae98ad1cbcb2cfbb777334832a440285bcc9867f6',
        131: 'be968cf636cfe7805d1827882bfd3c059123a3194adbca13d4be82f79d644ed9',
    },
}


# Preserve both sound marker IDs from the earlier attack test.
BINDINGS = {
    'Sweep': ('SweepDescriptor', 0x100080B),
    'DoubleRush': ('RushDescriptor', 0x100080C),
    'SustainedGrowl': ('EncounterVoice', 0x100080F),
    'Cry': ('PainVoice', 0x1000810),
    'Growl': ('DeathVoice', 0x1000811),
}


def group(tag, bodies):
    block = b''.join(bodies)
    return b'GRUP' + base.u(24 + len(block)) + tag + bytes(12) + block


def bind_sounds(vmad):
    # VMAD v6, object format 2. Sound properties reference SNDR directly.
    assert vmad.endswith(base.SCRIPT + bytes(3))
    def properties(entries):
        block = struct.pack('<H', len(entries))
        for name, form in entries:
            block += struct.pack('<H', len(name)) + name.encode('ascii')
            block += struct.pack('<BBHhI', 1, 1, 0, -1, form)
        return block

    attacks = [BINDINGS[k] for k in ('Sweep', 'DoubleRush')]
    reactions = [BINDINGS[k] for k in ('SustainedGrowl', 'Cry', 'Growl')]
    reactions.append(('VoiceHealth', 0x2D4))
    result = vmad[:4] + struct.pack('<H', 2) + vmad[6:-2] + properties(attacks)
    return result + struct.pack('<H7sB', 7, b'HPVoice', 0) + properties(reactions)


def build_plugin(source, output):
    raw = base.build_plugin(source / 'SlayerJoints/Data/HorrorPrototype.esp')
    base.check(raw, base.PLUGIN)
    pos = 24 + struct.unpack_from('<I', raw, 4)[0]
    header = bytearray(raw[:pos])
    struct.pack_into('<II', header, 34, 26, 0x812)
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
    for attack, variants in SOUNDS.items():
        prop, form = BINDINGS[attack]
        name = ('HP_SLY_' + (attack if prop.endswith("Descriptor") else prop)).encode()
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
        descriptors.append(base.record(b'SNDR', form, rows, 93))
        if not prop.endswith('Descriptor'):
            continue
        # Keep the original marker IDs reserved for compatibility.
        marker = [(b'EDID', base.z(name + b'Marker')), (b'OBND', bytes(12)), (b'SDSC', base.u(form))]
        markers.append(base.record(b'SOUN', form + 2, marker))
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
    build668.build(args.inputs.resolve(), folder)
    scripts = Path(__file__).resolve().parents[1] / 'scripts'
    inc = root / 'Data/Scripts/Source/Base'
    (output / 'Scripts').mkdir()
    for name in ('HPProbe866', 'HPVoice'):
        subprocess.run([root / 'Papyrus Compiler/PapyrusCompiler.exe', name + '.psc',
                        f'-i={inc};{scripts}', f'-o={output / "Scripts"}',
                        f'-f={inc / "Institute_Papyrus_Flags.flg"}'], cwd=scripts, check=True)
        compiled = (output / 'Scripts' / (name + '.pex')).read_bytes()
        assert compiled.startswith(bytes.fromhex('dec057fa03090200'))
    print('Verified plugin, sixteen animation clips and fourteen WAVs. Compiled both scripts.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()
