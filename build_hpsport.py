# -*- coding: utf-8 -*-
# Build & deploy KRYSYS.HPSport .mtmod
# Run with: C:\Python27\python.exe build_hpsport.py

import glob
import os
import py_compile
import shutil
import sys
import tempfile
import zipfile

VER = '1.0.0'
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SRC_DIR, 'mod_HPSport.py')
TANKI_DIR = os.environ.get('TANKI_DIR', r'E:\Games\Tanki')
TANKI_VER = os.environ.get('TANKI_VERSION', '1.44.0.0')
TMP = os.path.join(tempfile.gettempdir(), 'hpsport_build')
GAME_MODS = os.path.join(TANKI_DIR, 'mods', TANKI_VER)
RES_MODS = os.path.join(TANKI_DIR, 'res_mods', TANKI_VER)
OUT_NAME = 'KRYSYS.HPSport_%s.mtmod' % VER
REL = 'res/scripts/client/gui/mods'
REL_FLASH = 'res/gui/flash'
SWF_DIR = os.path.join(SRC_DIR, 'swf')
SWF_SOURCES = [
    os.path.join(SWF_DIR, 'TeamHealth.swf'),
]


def main():
    print('[1/5] staging...')
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    stage_mods = os.path.join(TMP, REL.replace('/', os.sep))
    os.makedirs(stage_mods)
    staged_py = os.path.join(stage_mods, 'mod_HPSport.py')
    shutil.copy(SRC, staged_py)

    print('[2/5] py_compile (python 2.7, doraise)...')
    py_compile.compile(staged_py, doraise=True)
    print('      OK')

    print('[2b/5] staging bundled SWFs...')
    stage_flash = os.path.join(TMP, REL_FLASH.replace('/', os.sep))
    os.makedirs(stage_flash)
    for swf in SWF_SOURCES:
        if not os.path.exists(swf):
            raise Exception('SWF not found: %s' % swf)
        shutil.copy(swf, stage_flash)
        print('      + %s' % os.path.basename(swf))

    print('[2b2/5] recoloring playersHealth.swf to default palette (for .mtmod bundle)...')
    sys.path.insert(0, SRC_DIR)
    import recolor_playersHealth as rc
    rc.TOURN_ALLY = (68, 114, 196)
    rc.TOURN_ENEMY = (185, 66, 66)
    src_swf = os.path.join(SWF_DIR, 'playersHealth.swf')
    with open(src_swf, 'rb') as f:
        swf_data = f.read()
    recolored, solids, bitmaps = rc.recolor(swf_data)
    if len(solids) < 2 or len(bitmaps) < 2:
        raise Exception('recolor incomplete: solids=%r bitmaps=%r' % (solids, bitmaps))
    print('      OK: solids=%r bitmaps=%r ally=%s enemy=%s'
          % (solids, bitmaps, rc.TOURN_ALLY, rc.TOURN_ENEMY))
    krysys_ears_swf = os.path.join(stage_flash, 'krysys_ears.swf')
    with open(krysys_ears_swf, 'wb') as f:
        f.write(recolored)
    print('      + krysys_ears.swf (default colors, bundled in .mtmod)')

    print('[2b3/5] recoloring TeamHealth.swf to tournament palette...')
    import recolor_teamhealth as rct
    staged_th = os.path.join(stage_flash, 'TeamHealth.swf')
    with open(staged_th, 'rb') as f:
        th_data = f.read()
    th_out, abc_report, bmp_report = rct.recolor(th_data)
    ints, strs = abc_report
    if len(ints) < 5 or not strs:
        raise Exception('teamhealth recolor incomplete: %d ints, %r strs' % (len(ints), strs))
    with open(staged_th, 'wb') as f:
        f.write(th_out)
    print('      OK: %d ints, %d strings, bitmaps=%r' % (len(ints), len(strs), bmp_report))

    print('[3/5] zip (ZIP_STORED, dir entries, forward slashes)...')
    out_tmp = os.path.join(TMP, OUT_NAME)
    z = zipfile.ZipFile(out_tmp, 'w', zipfile.ZIP_STORED)
    dirs = set()
    for rel in (REL, REL_FLASH):
        parts = rel.split('/')
        for i in range(1, len(parts) + 1):
            dirs.add('/'.join(parts[:i]) + '/')
    for d in sorted(dirs):
        z.writestr(zipfile.ZipInfo(d), '')
    for rel, stage in ((REL, stage_mods), (REL_FLASH, os.path.join(TMP, REL_FLASH.replace('/', os.sep)))):
        for name in os.listdir(stage):
            fp = os.path.join(stage, name)
            if os.path.isfile(fp):
                z.write(fp, rel + '/' + name)
    z.close()
    print('      OK: %s' % out_tmp)

    print('[4/5] removing old mod from game mods...')
    removed = 0
    for old in glob.glob(os.path.join(GAME_MODS, 'KRYSYS.HPSport*.mtmod')):
        os.remove(old)
        removed += 1
        print('      removed: %s' % old)
    if not removed:
        print('      nothing to remove')

    print('[4b/5] writing krysys_ears.swf to res_mods + cleanup old hash files...')
    res_mods_flash = os.path.join(RES_MODS, 'gui', 'flash')
    if not os.path.exists(res_mods_flash):
        os.makedirs(res_mods_flash)
    for old in glob.glob(os.path.join(res_mods_flash, 'krysys_ears_*.swf')):
        os.remove(old)
        print('      removed old: %s' % os.path.basename(old))
    with open(os.path.join(res_mods_flash, 'krysys_ears.swf'), 'wb') as f:
        f.write(recolored)
    print('      -> krysys_ears.swf')

    print('[5/5] deploy...')
    dst = os.path.join(GAME_MODS, OUT_NAME)
    shutil.copy(out_tmp, dst)
    print('      -> %s' % dst)
    backup = os.path.join(SRC_DIR, OUT_NAME)
    shutil.copy(out_tmp, backup)
    print('      -> %s' % backup)
    print('DONE')


if __name__ == '__main__':
    try:
        main()
    except py_compile.PyCompileError:
        print('SYNTAX ERROR:')
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
