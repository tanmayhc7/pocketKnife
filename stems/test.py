"""Runs the app against a stand-in for demucs that follows its 4.1 output layout.
It does not check real separation."""
import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks

check = Checks()
d = pathlib.Path(tempfile.mkdtemp()); stub = pathlib.Path(tempfile.mkdtemp())
fake = stub / 'demucs'
fake.write_text('''#!/usr/bin/env python3
import sys, pathlib
a = sys.argv[1:]
src = pathlib.Path(a[-1]); out = pathlib.Path(a[a.index('-o') + 1]) / a[a.index('-n') + 1] / src.stem
if src.read_bytes() == b'bad': sys.exit('Could not load file')
out.mkdir(parents=True)
ext = 'mp3' if '--mp3' in a else 'wav'
for n in (['vocals', 'no_vocals'] if '--two-stems' in a else ['vocals', 'drums', 'bass', 'other']):
    (out / (n + '.' + ext)).write_bytes(b'x')
sys.stderr.write(' 50%|#####     |\\r100%|##########|\\n')
''')
fake.chmod(0o755)
song = d / "My Song's [live] 100%.mp3"; song.write_bytes(b'ok')
broken = d / 'broken.mp3'; broken.write_bytes(b'bad')

with App('stems', {'PATH': str(stub) + os.pathsep + os.environ['PATH']}) as app:
    app.picks = [[str(song), str(broken)]]
    app.page.click('#add'); app.pump(); app.page.click('#go'); app.pump(2500)
    out = d / "My Song's [live] 100% stems"
    check('makes two stems', sorted(p.name for p in out.glob('*')) == ['no_vocals.mp3', 'vocals.mp3'], app.page.inner_text('body'))
    check('reports the file that failed', 'Could not load file' in app.page.inner_text('#results'))
    app.page.select_option('#mode', 'four'); app.page.select_option('#format', 'wav'); app.page.click('#go'); app.pump(2500)
    check('makes four stems without overwriting', len(list((d / "My Song's [live] 100% stems 2").glob('*.wav'))) == 4)
    check('leaves no work folders', not list(d.glob('.stems-*')))
    check('no page errors', not app.errors, app.errors)
check.done()
