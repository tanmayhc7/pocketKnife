import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks, backend

check = Checks()
d = os.path.realpath(tempfile.mkdtemp()); bin_ = tempfile.mkdtemp()
def make(*files):
    for f in files:
        p = pathlib.Path(d, f); p.parent.mkdir(parents=True, exist_ok=True); p.write_text('x' * 5000)
make('web/package.json', 'web/node_modules/a/i.js', 'py/.venv/pyvenv.cfg', 'py/__pycache__/a.pyc', 'notes/node_modules/keep.txt', 'rs/Cargo.toml', 'rs/target/a')

with App('sweep', {'PK_TRASH': bin_}) as app:
    app.page.fill('#root', d); app.page.click('#scan'); app.pump(600)
    text = app.page.inner_text('#items')
    check('finds clutter', all(s in text for s in ('node_modules', '.venv', '__pycache__', 'target')), text)
    check('leaves a node_modules with no package.json', 'notes' not in text)
    app.page.check('#all'); app.page.click('#trash'); app.pump()
    check('one click does not trash', os.path.exists(d + '/web/node_modules'))
    app.page.click('#trash'); app.pump(600)
    check('second click trashes', not os.path.exists(d + '/web/node_modules') and len(os.listdir(bin_)) == 4, os.listdir(bin_))
    check('project files stay', os.path.exists(d + '/web/package.json') and os.path.exists(d + '/notes/node_modules/keep.txt'))
    check('no page errors', not app.errors, app.errors)

code, ev = backend('sweep', 'trash', {'root': d, 'items': [d + '/web']}, {'PK_TRASH': bin_})
check('refuses a folder that is not clutter', os.path.exists(d + '/web') and ev[0]['type'] == 'skipped', ev)
check.done()
