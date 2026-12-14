"""Helpers shared by every pocketKnife backend. Python 3.9+, standard library only."""
import json, os, shutil, subprocess, sys

EXTRA = ['/opt/homebrew/bin', '/usr/local/bin', os.path.expanduser('~/.local/bin'), '/usr/sbin']


class Fail(Exception):
    """An error whose message is shown to the person."""


def emit(type, **fields):
    print(json.dumps(dict(type=type, **fields)), flush=True)


def find(*names):
    path = os.pathsep.join([os.environ.get('PATH', '')] + EXTRA)
    for name in names:
        found = shutil.which(name, path=path)
        if found:
            return found
    return None


def need(name, install, *alternatives):
    found = find(name, *alternatives)
    if not found:
        raise Fail(name + ' is not installed. In Terminal run: ' + install)
    return found


def run(args, check=True, **kw):
    p = subprocess.run(args, capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL, **kw)
    if check and p.returncode:
        lines = (p.stderr or p.stdout).strip().splitlines()
        raise Fail(lines[-1] if lines else os.path.basename(args[0]) + ' failed')
    return p


def unique(path):
    """A path that does not exist yet, so nothing is ever overwritten."""
    stem, ext = os.path.splitext(path)
    out, n = path, 2
    while os.path.lexists(out):
        out = '%s %d%s' % (stem, n, ext)
        n += 1
    return out


def files(payload):
    paths = payload.get('files') or []
    if not paths:
        raise Fail('Choose at least one file')
    for p in paths:
        if not os.path.isfile(p):
            raise Fail('File not found: ' + p)
    return paths


def trash(path):
    """Move to the Trash (recoverable). PK_TRASH redirects this in tests."""
    test_dir = os.environ.get('PK_TRASH')
    if test_dir:
        shutil.move(path, unique(os.path.join(test_dir, os.path.basename(path))))
        return
    if sys.platform != 'darwin':
        raise Fail('Moving to the Trash needs macOS')
    import ctypes as c
    objc = c.CDLL('/usr/lib/libobjc.A.dylib')
    c.CDLL('/System/Library/Frameworks/Foundation.framework/Foundation')
    objc.objc_getClass.restype = objc.sel_registerName.restype = c.c_void_p
    def msg(obj, sel, *args, types=()):
        f = c.CFUNCTYPE(c.c_void_p, c.c_void_p, c.c_void_p, *types)(('objc_msgSend', objc))
        return f(obj, objc.sel_registerName(sel.encode()), *args)
    text = msg(objc.objc_getClass(b'NSString'), 'stringWithUTF8String:', os.fsencode(path), types=(c.c_char_p,))
    url = msg(objc.objc_getClass(b'NSURL'), 'fileURLWithPath:', text, types=(c.c_void_p,))
    manager = msg(objc.objc_getClass(b'NSFileManager'), 'defaultManager')
    ok = msg(manager, 'trashItemAtURL:resultingItemURL:error:', url, None, None, types=(c.c_void_p,) * 3)
    if not (ok or 0) & 0xff:
        raise Fail('Could not move to the Trash: ' + path)


def main(actions):
    try:
        action, payload = sys.argv[1], json.loads(sys.argv[2])
        actions[action](payload)
    except Fail as e:
        emit('error', text=str(e))
        sys.exit(1)
    except (OSError, subprocess.SubprocessError, KeyError, ValueError) as e:
        emit('error', text='%s: %s' % (type(e).__name__, e))
        sys.exit(1)
