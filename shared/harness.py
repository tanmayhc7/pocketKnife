"""Test a tool's page with the real backend; only the native window is simulated."""
import json, os, pathlib, shutil, subprocess, sys, tempfile, urllib.parse
from playwright.sync_api import sync_playwright

shared = pathlib.Path(__file__).resolve().parent

def backend(tool, action, payload, env=None):
    """Run one backend action, returning (exit code, events)."""
    e = dict(os.environ, PYTHONPATH=str(shared), PYTHONDONTWRITEBYTECODE='1', **(env or {}))
    p = subprocess.run([sys.executable, str(shared.parent / tool / 'backend.py'), action, json.dumps(payload)],
                       capture_output=True, text=True, env=e, timeout=600)
    events = []
    for line in (p.stdout + p.stderr).splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            events.append({'type': 'log', 'text': line})
    return p.returncode, events

class App:
    def __init__(self, tool, env=None):
        self.tool, self.env, self.inbox, self.sent, self.picks, self.errors = tool, env or {}, [], [], [], []

    def __enter__(self):
        d = tempfile.mkdtemp()
        for f in ('pk.js', 'pk.css'):
            shutil.copy(shared / f, d)
        shutil.copy(shared.parent / self.tool / 'index.html', d)
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.page = self.browser.new_page(viewport={'width': 820, 'height': 800})
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.expose_function('bridge', lambda m: self.inbox.append(m))
        self.page.add_init_script('window.webkit={messageHandlers:{app:{postMessage:m=>window.bridge(m)}}}')
        self.page.goto(pathlib.Path(d, 'index.html').as_uri())
        self.pump()
        return self

    def __exit__(self, *a):
        self.browser.close()
        self.pw.stop()

    def native(self, kind, ident, text):
        self.page.evaluate('([k,d])=>PK.native(k,d)', [kind, urllib.parse.quote('%s|%s' % (ident, text), safe='')])

    def pump(self, ms=250):
        self.page.wait_for_timeout(ms)
        while self.inbox:
            m = self.inbox.pop(0)
            self.sent.append(m)
            if m[0] == 'run':
                code, events = backend(self.tool, m[2], json.loads(m[3]), self.env)
                for ev in events:
                    self.native('line', m[1], json.dumps(ev))
                self.native('done', m[1], code)
            elif m[0] == 'pick':
                paths = self.picks.pop(0) if self.picks else []
                for p in paths:
                    self.native('line', m[1], p)
                self.native('done', m[1], 0 if paths else 1)
            self.page.wait_for_timeout(100)

class Checks:
    def __init__(self):
        self.bad = []

    def __call__(self, label, ok, info=''):
        print(('ok   ' if ok else 'FAIL ') + label + ('' if ok else '  -> %s' % (info,)))
        if not ok:
            self.bad.append(label)

    def done(self):
        print('%d failing' % len(self.bad))
        sys.exit(1 if self.bad else 0)
