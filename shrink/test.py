import os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks, backend

check = Checks()
d = tempfile.mkdtemp()
def ff(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True, cwd=d)
ff('-f', 'lavfi', '-i', 'testsrc=size=1280x720:rate=25', '-f', 'lavfi', '-i', 'sine', '-t', '3', '-pix_fmt', 'yuv420p', 'clip.mov')
ff('-f', 'lavfi', '-i', 'testsrc=size=801x601', '-frames:v', '1', 'pic.png')
P = lambda n: os.path.join(d, n)

with App('shrink') as app:
    app.picks.append([P('clip.mov')])
    app.page.click('#add'); app.pump()
    app.page.select_option('#height', '480'); app.page.click('#go'); app.pump(1500)
    check('video is converted', os.path.exists(P('clip small.mp4')), app.page.inner_text('body'))
    check('result shows sizes', '→' in app.page.inner_text('#results'))
    app.page.click('#go'); app.pump(1500)
    check('a second run does not overwrite', os.path.exists(P('clip small 2.mp4')))
    check('no page errors', not app.errors, app.errors)

for opts, name in (({'mode': 'audio', 'format': 'm4a'}, 'clip small.m4a'), ({'mode': 'image', 'format': 'jpg', 'height': '300'}, 'pic small.jpg')):
    code, ev = backend('shrink', 'convert', dict(opts, files=[P('pic.png' if opts['mode'] == 'image' else 'clip.mov')]))
    check(name + ' is made', code == 0 and os.path.exists(P(name)), ev)
check.done()
