import os, time
import pk

SKIP = {'Library', 'Applications', 'Pictures', 'Movies', 'Music'}


def kind(path):
    """What rebuildable clutter this folder is, or None. The only folders Sweep will ever trash."""
    name, parent = os.path.basename(path), os.path.dirname(path)
    has = lambda *p: os.path.exists(os.path.join(*p))
    if os.path.islink(path) or not os.path.isdir(path):
        return None
    if name == 'node_modules' and has(parent, 'package.json'):
        return 'Node packages'
    if has(path, 'pyvenv.cfg'):
        return 'Python environment'
    if name in ('__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'):
        return 'Python cache'
    if name == 'target' and has(parent, 'Cargo.toml'):
        return 'Rust build'
    if name == '.next' and has(parent, 'package.json'):
        return 'Next.js build'
    if name == 'DerivedData' and parent.endswith('Library/Developer/Xcode'):
        return 'Xcode build data'
    return None


def size(path):
    total, stack = 0, [path]
    while stack:
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    else:
                        total += e.stat(follow_symlinks=False).st_blocks * 512
        except OSError:
            pass
    return total


def walk(root):
    stack = [root]
    while stack:
        here = stack.pop()
        try:
            entries = list(os.scandir(here))
        except OSError:
            continue
        for e in entries:
            if not e.is_dir(follow_symlinks=False):
                continue
            found = kind(e.path)
            if found:
                yield e.path, found
            # hidden folders and app bundles belong to tools and apps, so they are left alone
            elif not e.name.startswith('.') and not e.name.endswith('.app') and e.name not in SKIP:
                stack.append(e.path)


def root_of(o):
    root = os.path.realpath(os.path.expanduser(o.get('root') or '~'))
    if not os.path.isdir(root):
        raise pk.Fail('Folder not found: ' + root)
    return root


def scan(o):
    root = root_of(o)
    xcode = os.path.join(os.path.expanduser('~'), 'Library/Developer/Xcode/DerivedData')
    found = list(walk(root))
    if root == os.path.realpath(os.path.expanduser('~')) and kind(xcode):
        found.append((xcode, kind(xcode)))
    for path, what in found:
        project = os.path.dirname(path)
        days = int((time.time() - os.path.getmtime(project)) / 86400)
        pk.emit('item', path=path, kind=what, size=size(path), days=max(days, 0))


def trash(o):
    root = root_of(o)
    for path in o.get('items') or []:
        real = os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))
        # check again: the folder may have changed since the scan
        if not real.startswith(root + os.sep) or not kind(real):
            pk.emit('skipped', path=path, text='no longer matches, left alone')
            continue
        try:
            pk.trash(real)
            pk.emit('trashed', path=path)
        except (pk.Fail, OSError) as e:
            pk.emit('skipped', path=path, text=str(e))


if __name__ == '__main__':
    pk.main({'scan': scan, 'trash': trash})
