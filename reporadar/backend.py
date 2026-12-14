import os, subprocess
import pk

SKIP = {'node_modules', 'Library', 'venv', 'Applications'}


def git(repo, *args):
    # no fsmonitor hook and no index writes: this only looks
    done = subprocess.run([pk.need('git', 'xcode-select --install'), '-c', 'core.fsmonitor=false',
                           '--no-optional-locks', '-C', repo, *args], capture_output=True, text=True, errors='replace')
    return done.returncode, done.stdout


def repos(root, depth=6):
    for path, dirs, files in os.walk(root):
        if '.git' in dirs or '.git' in files:
            yield path
        level = path[len(root):].count(os.sep)
        dirs[:] = [] if level >= depth else sorted(d for d in dirs if d not in SKIP and not d.startswith('.'))


def inspect(repo):
    code, out = git(repo, 'status', '--porcelain', '--untracked-files=all')
    if code:
        return None
    changed = len(out.splitlines())
    branch = git(repo, 'branch', '--show-current')[1].strip()
    has_remote = bool(git(repo, 'remote')[1].strip())
    head = ['HEAD'] if git(repo, 'rev-parse', '-q', '--verify', 'HEAD')[0] == 0 else []
    code, out = git(repo, 'rev-list', '--count', *head, '--branches', '--not', '--remotes')
    unpushed = int(out) if code == 0 else 0
    stashes = len(git(repo, 'stash', 'list')[1].splitlines())
    code, out = git(repo, 'log', '-1', '--format=%ct')
    return dict(path=repo, branch=branch or '(detached)', changed=changed, unpushed=unpushed,
                stashes=stashes, remote=has_remote, last=int(out) if code == 0 and out.strip() else 0)


def scan(o):
    root = os.path.abspath(os.path.expanduser(o['root']))
    if not os.path.isdir(root):
        raise pk.Fail('No such folder: ' + root)
    for repo in repos(root):
        info = inspect(repo)
        if info:
            pk.emit('item', **info)
        else:
            pk.emit('broken', path=repo)


if __name__ == '__main__':
    pk.main({'scan': scan})
