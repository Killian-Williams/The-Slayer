"""Build the Motion 866 checkpoint in a fresh output directory, without installing."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import hk866
from fo import fields, master, records

BASE = '352289a6a2ae465a089d53685820078adcf491dc5fd80dff41159b08497dd0ae'
PLUGIN = 'bf32f174ced052d90bb2003cfc2a1df9c0d2d9a975621d209c97516a328718e0'
CLIP = '12fb58f31fcc9bfae78fa9b685b6e406d9166f84470e17c55022d54f4fafd9b1'
VANILLA = 0x6B4EC
PROTOTYPE, STYLE, SKIN, BODY, RACE, CONTROL, ALT_SKIN, ALT_BODY, TRIAL, IDLE = range(
    0x01000800, 0x0100080A
)
PRIVATE = rb'Actors\HorrorPrototype\Animations'
SCRIPT = b'HPProbe866'


def check(blob, expected):
    actual = hashlib.sha256(blob).hexdigest()
    if actual != expected:
        raise ValueError(f'Expected {expected}, got {actual}')


def u(value):
    return struct.pack('<I', value)


def z(value):
    return value + bytes(1)


def record(tag, form, rows, version=131):
    body = b''.join(struct.pack('<4sH', k, len(v)) + v for k, v in rows)
    return struct.pack('<4sIIIIHH', tag, len(body), 0, form, 0, version, 0) + body


def edit(rows, **changes):
    return [(k, changes.get(k.decode(), v)) for k, v in rows]


def private_race():
    base = next(fields(b) for i, _, b in records(master, [b'RACE']) if i == VANILLA)
    rows = edit(base, EDID=z(b'HP_SlayerRace'), FULL=z(b'Slayer Prototype'),
                DESC=bytes(1), WNAM=u(SKIN))
    first = next(i for i, (k, _) in enumerate(rows) if k == b'SAPT')
    assert b'SharedCoreWrapping' in rows[first - 1][1]
    assert rows[first][1] == z(rb'Actors\FeralGhoul\Animations')
    rows.insert(first, (b'SAPT', z(PRIVATE)))
    return rows


def instrument(rows):
    # Use a private race for presentation, but keep the native source of attacks.
    for k, v in edit(rows, RNAM=u(RACE), ATKR=u(VANILLA)):
        if k == b'ACBS':
            assert v[14:16] == bytes.fromhex('2c06')
            v = v[:15] + bytes([4]) + v[16:]
        if k == b'TPTA':
            assert v[36:40] == u(0x758AD)
            v = v[:36] + bytes(4) + v[40:]
        yield k, v
        if k == b'EDID':
            yield b'VMAD', struct.pack('<4H', 6, 2, 1, len(SCRIPT)) + SCRIPT + bytes(3)


def build_plugin(path):
    check(path.read_bytes(), BASE)
    tags = [b'TES4', b'ARMO', b'NPC_', b'CSTY', b'ARMA']
    src = {i: list(fields(b)) for i, _, b in records(path, tags)}
    header = edit(src[0], HEDR=struct.pack('<fII', 1., 16, 0x80A))
    actor = list(instrument(src[PROTOTYPE]))
    control = edit(actor, EDID=z(b'HP_RaceControl'), FULL=z(b'Slayer Race Control'),
                   RNAM=u(VANILLA), WNAM=u(ALT_SKIN))
    trial = edit(actor, EDID=z(b'HP_SweepTrial'), FULL=z(b'Slayer Sweep Trial'))
    skin = edit(src[SKIN], RNAM=u(RACE))
    alt_skin = edit(src[SKIN], EDID=z(b'HP_ControlSkin'), MODL=u(ALT_BODY))
    body = edit(src[BODY], RNAM=u(RACE))
    alt_body = edit(src[BODY], EDID=z(b'HP_ControlBody'))
    graph = next(dict(fields(b)) for i, _, b in records(master, [b'IDLE']) if i == 0x71DC7)
    assert graph[b'ENAM'] == z(b'meleeStart_1')
    idle = [(b'EDID', z(b'HP_SweepIdle')), (b'DNAM', graph[b'DNAM']),
            (b'ENAM', z(b'meleeStart_3')), (b'ANAM', bytes(8)), (b'DATA', bytes(6))]
    groups = [
        (b'RACE', [(RACE, private_race())]),
        (b'ARMO', [(SKIN, skin), (ALT_SKIN, alt_skin)]),
        (b'NPC_', [(PROTOTYPE, actor), (CONTROL, control), (TRIAL, trial)]),
        (b'CSTY', [(STYLE, src[STYLE])]),
        (b'ARMA', [(BODY, body), (ALT_BODY, alt_body)]),
        (b'IDLE', [(IDLE, idle)]),
    ]
    result = record(b'TES4', 0, header)
    for tag, entries in groups:
        version = 125 if tag == b'CSTY' else 131
        block = b''.join(record(tag, i, rows, version) for i, rows in entries)
        result += b'GRUP' + u(24 + len(block)) + tag + bytes(12) + block
    return result


def main():
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skin_plugin', type=Path)
    parser.add_argument('motion_json', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    motion = json.loads(args.motion_json.read_text())
    plugin = build_plugin(args.skin_plugin)
    check(plugin, PLUGIN)
    clip = hk866.encode(motion)
    check(clip, CLIP)
    args.output.mkdir(parents=True, exist_ok=False)
    dest = args.output / 'Meshes' / PRIVATE.decode() / 'Attack3.hkx'
    dest.parent.mkdir(parents=True)
    dest.write_bytes(clip)
    hk866.test(dest, motion)
    (args.output / 'HorrorPrototype.esp').write_bytes(plugin)
    print('Both artifacts match the Motion 866 checkpoint.')


if __name__ == '__main__':
    main()
