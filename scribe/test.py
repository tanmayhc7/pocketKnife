"""Needs whisper-cli on PATH and a model: set PK_TEST_MODEL to a ggml file (whisper.cpp's for-tests model works)."""
import os, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks, backend

check = Checks()
d, data = tempfile.mkdtemp(), tempfile.mkdtemp()
shutil.copy(os.environ['PK_TEST_MODEL'], data + '/ggml-base.bin')
subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine', '-t', '3', d + '/talk.m4a'], check=True)
pathlib.Path(d, 'talk.txt').write_text('my own notes')

with App('scribe', {'PK_DATA': data}) as app:
    app.picks.append([d + '/talk.m4a'])
    app.page.click('#add'); app.pump()
    app.page.click('#go'); app.pump(1500)
    check('writes a transcript and subtitles', os.path.exists(d + '/talk 2.txt') and os.path.exists(d + '/talk 2.srt'), app.page.inner_text('body'))
    check('keeps an existing .txt', pathlib.Path(d, 'talk.txt').read_text() == 'my own notes')
    app.page.select_option('#model', 'small')
    check('offers to download a missing model', app.page.is_visible('#get'))
    check('no page errors', not app.errors, app.errors)

code, ev = backend('scribe', 'download', {'model': 'tiny'}, {'PK_DATA': data, 'PK_MODEL_URL': 'file:///nonexistent/%s'})
check('a failed download leaves no partial model', code == 1 and not [f for f in os.listdir(data) if 'tiny' in f], (ev, os.listdir(data)))
check.done()
