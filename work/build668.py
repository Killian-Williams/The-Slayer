"""Rebuild the thirteen private Motion 668 slots in an isolated scratch tree."""
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED = {
    'RunForward.hkx': 'ecd0bd1ea7b4ea7d788e7ad71b477b9d1faf25125ccefb72820b540f764ebea8',
    'RunForwardVar1.hkx': 'dd967e4586ea63e0e4432028405725146f4c0f77749086cc638a92ebc236c506',
    'RunForwardVar2.hkx': 'b344e125a9f6133461b6bb37350eabf13d4b4a1c0d9b8898fe860b749ab40be5',
    'RunForwardVar3.hkx': 'a5b34dcd8174bd3c18617b5ff56725be07f846596a8b91a88dc3e8cc3578e31b',
    'RunForwardLeft.hkx': '06ff9dcbe47c7e46417a13d1a31fba335c097dfbec92aabd706b584fc132a0b7',
    'RunForwardRight.hkx': '2576a7db6cf17bd013dabe33eb77c5761b1c645a1db4a167f703793f99e9a430',
    'SprintForward.hkx': '11ba8b990390293b24b11995e9dc42677601866b41eac3171b2905c6909fc14e',
    'SprintForwardVar1.hkx': 'fdf4289dfad2c40d877c40cc05eb9375e1136f5c05253c5703ed6a5d02b6a448',
    'RunLeft.hkx': '584fdfe2c87b0114f97af39dfba01ba064a69d89304469e987f6b7f1c5122c3e',
    'RunRight.hkx': '8ccb5332a123d3b5baefffc20baff447d6aff7aa9a8dc5024660333c5b9bb02d',
    'RunBackward.hkx': 'ddfb280fdab0e17efadce109bb4b584b40052075fe376972df6419d11276ee84',
    'RunBackwardLeft.hkx': 'e5e150ef5d9bac262377944679cdd17e1d0a90cfd835b337b8797af442d57f4c',
    'RunBackwardRight.hkx': '1b2bacaf31af356b9cf97e7a7935b757df708845fbf522a57db99cd3b29a62de',
}


def build(inputs, destination):
    scripts = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        work = Path(scratch) / 'work'
        work.mkdir()
        outputs = work.parent / 'outputs'
        source = outputs / 'SlayerSource'
        (source / 'motions').mkdir(parents=True)
        for file in ('rig2.json', 'motions/2.json', 'motions/668.json'):
            shutil.copyfile(inputs / 'SlayerSource' / file, source / file)
        for file in ('fit_mesh.json', 'joint.json'):
            shutil.copyfile(inputs / 'SlayerSource' / file, work / file)

        def run(script, *args):
            subprocess.run([sys.executable, '-B', scripts / (script + '.py'), *args],
                           cwd=work, check=True)

        run('runoptfine')
        run('runhk')
        run('diagbuild')
        for index in ('899', '894'):
            run('spfit', index)
            run('spcorrect', index)
        run('spaudit')
        for index in ('883', '882', '908', '874', '875'):
            run('sidefit', index)
        run('sideaudit')
        clips = list(outputs.glob('*/Data/Meshes/Actors/HorrorPrototype/Animations/*.hkx'))
        assert len(clips) == len(EXPECTED)
        for clip in clips:
            if hashlib.sha256(clip.read_bytes()).hexdigest() != EXPECTED[clip.name]:
                raise ValueError(f'Unexpected animation hash for {clip.name}')
            with (destination / clip.name).open('xb') as target:
                target.write(clip.read_bytes())
