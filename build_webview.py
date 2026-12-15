"""Run with 64-bit Python 3.12 after installing requirements-webview-build.txt."""
import hashlib
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

import py7zr


ROOT = Path(__file__).resolve().parent
DIST = ROOT / 'dist-webview'
APP = DIST / 'heart'
ARCHIVE = DIST / 'heart.7z'


def manifest(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).digest()
            for p in folder.rglob('*') if p.is_file()}


def package():
    with tempfile.TemporaryDirectory(prefix='心率验证-', dir=DIST) as tmp:
        archive = Path(tmp) / ARCHIVE.name
        with py7zr.SevenZipFile(archive, 'w', filters=[{'id': py7zr.FILTER_LZMA2, 'preset': 7}]) as output:
            output.writeall(APP, arcname=APP.name)
        with py7zr.SevenZipFile(archive, 'r') as source:
            source.extractall(tmp)
        extracted = Path(tmp) / APP.name
        if manifest(APP) != manifest(extracted):
            raise RuntimeError('Archive verification failed')
        subprocess.run([str(extracted / 'heart.exe'), '--smoke-test'],
                       cwd=tmp, timeout=90, check=True)
        archive.replace(ARCHIVE)
    print(ARCHIVE, ARCHIVE.stat().st_size, hashlib.sha256(ARCHIVE.read_bytes()).hexdigest())


def installer():
    compiler = shutil.which('makensis') or Path(os.environ['ProgramFiles(x86)']) / 'NSIS/makensis.exe'
    # Delete only files shipped by this build, even in a custom install directory.
    files = list(APP.rglob('*'))
    steps = [f'Delete "$INSTDIR\\{p.relative_to(APP)}"' for p in files if p.is_file()]
    steps += [f'RMDir "$INSTDIR\\{p.relative_to(APP)}"' for p in
              sorted(files, key=lambda p: len(p.parts), reverse=True) if p.is_dir()]
    (DIST / 'uninstall.nsh').write_text('\n'.join(steps), encoding='utf-8-sig')
    subprocess.run([compiler, '/V2', '/INPUTCHARSET', 'UTF8', 'heart.nsi'], cwd=ROOT, check=True)


if __name__ == '__main__':
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm',
                    '--workpath', 'build-webview', '--distpath', DIST, 'heart_webview.spec'],
                   cwd=ROOT, check=True)
    package()
    installer()
