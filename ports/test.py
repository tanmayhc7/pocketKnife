import os, pathlib, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks, backend

check = Checks()
serve = 'import socket,signal,time,sys\ns=socket.socket();s.bind(("127.0.0.1",0));s.listen();print(s.getsockname()[1],flush=True)\nif len(sys.argv)>1: signal.signal(signal.SIGTERM, signal.SIG_IGN)\ntime.sleep(60)'
def server(*a):
    p = subprocess.Popen([sys.executable, '-c', serve, *a], stdout=subprocess.PIPE, text=True)
    return p, int(p.stdout.readline())
easy, port = server(); hard, port2 = server('ignore')

with App('ports') as app:
    app.pump(600)
    app.page.fill('#filter', str(port))
    check('lists a listening port', str(port) in app.page.inner_text('#items'), app.page.inner_text('#items'))
    button = app.page.locator('#items button', has_text='Stop')
    button.click(); app.pump()
    check('one click does not stop', easy.poll() is None)
    app.page.locator('#items button', has_text='Click again').click(); app.pump(800)
    check('second click stops it', easy.wait(5) is not None and 'Stopped' in app.page.inner_text('#status'))
    check('no page errors', not app.errors, app.errors)

code, ev = backend('ports', 'stop', {'pid': hard.pid, 'port': port2})
check('reports a process that ignores Stop', ev[0]['type'] == 'alive', ev)
code, ev = backend('ports', 'stop', {'pid': hard.pid, 'port': port2 + 1})
check('refuses a pid that is not on that port', code == 1 and hard.poll() is None, ev)
backend('ports', 'stop', {'pid': hard.pid, 'port': port2, 'force': True})
check('force stop works', hard.wait(5) is not None)
check.done()
