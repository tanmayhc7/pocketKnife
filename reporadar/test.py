import os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks

check = Checks()
root = pathlib.Path(tempfile.mkdtemp())
def git(repo, *a):
    subprocess.run(['git', '-C', str(repo), '-c', 'user.email=t@t', '-c', 'user.name=t', '-c', 'commit.gpgsign=false', *a], check=True, capture_output=True)
def make(name, pushed=True):
    r = root / name; r.mkdir()
    git(r, 'init', '-q'); (r / 'a').write_text('a'); git(r, 'add', 'a'); git(r, 'commit', '-qm', 'a')
    if pushed:
        bare = pathlib.Path(tempfile.mkdtemp()); git(bare, 'init', '-q', '--bare')
        git(r, 'remote', 'add', 'origin', str(bare)); git(r, 'push', '-q', 'origin', 'HEAD')
    return r
make('cleanrepo'); (make('dirtyrepo') / 'new').write_text('x'); make('localrepo', pushed=False)

with App('reporadar') as app:
    app.page.fill('#root', str(root)); app.page.click('#scan'); app.pump(1500)
    text = app.page.inner_text('#items')
    check('lists uncommitted work', 'dirtyrepo' in text and '1 uncommitted' in text, text)
    check('lists unpushed work', 'localrepo' in text and '1 not pushed' in text and 'no remote' in text, text)
    check('hides clean repos', 'cleanrepo' not in text, text)
    app.page.check('#all')
    check('can show clean repos', 'cleanrepo' in app.page.inner_text('#items'))
    check('no page errors', not app.errors, app.errors)
check.done()
