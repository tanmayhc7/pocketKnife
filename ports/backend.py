import os, re, signal, time
import pk


def listening():
    """One entry per (process, port) that is accepting TCP connections."""
    out = pk.run([pk.need('lsof', 'it is part of macOS'), '-nP', '-iTCP', '-sTCP:LISTEN', '-F', 'pcun'], check=False).stdout
    found, pid, command, uid = {}, None, '', None
    for line in out.splitlines():
        key, value = line[:1], line[1:]
        if key == 'p':
            pid, command, uid = int(value), '', None
        elif key == 'c':
            command = re.sub(r'((?:\\x[0-9a-f]{2})+)', lambda m: bytes.fromhex(m[1].replace('\\x', '')).decode('utf-8', 'replace'), value)
        elif key == 'u':
            uid = int(value)
        elif key == 'n':
            address, _, port = value.rpartition(':')
            entry = found.setdefault((pid, int(port)), dict(pid=pid, port=int(port), command=command,
                                                            mine=uid == os.getuid(), addresses=[]))
            entry['addresses'].append(address)
    return sorted(found.values(), key=lambda e: (e['port'], e['pid']))


def details(pid):
    return pk.run(['ps', '-o', 'command=', '-p', str(pid)], check=False).stdout.strip()


def scan(o):
    for e in listening():
        local = all(a == '[::1]' or a.startswith(('127.', '[::ffff:127.')) for a in e.pop('addresses'))
        pk.emit('item', local=local, full=details(e['pid']), **e)


def stop(o):
    pid, port = int(o['pid']), int(o['port'])
    # the list may be old: only signal a process that still holds that port
    match = [e for e in listening() if e['pid'] == pid and e['port'] == port]
    if not match:
        raise pk.Fail('That process is no longer on port %d' % port)
    if not match[0]['mine'] or pid <= 1:
        raise pk.Fail('That process belongs to another user')
    os.kill(pid, signal.SIGKILL if o.get('force') else signal.SIGTERM)
    for _ in range(20):
        time.sleep(0.1)
        if not any(e['pid'] == pid and e['port'] == port for e in listening()):
            pk.emit('stopped', pid=pid, port=port)
            return
    pk.emit('alive', pid=pid, port=port)


if __name__ == '__main__':
    pk.main({'scan': scan, 'stop': stop})
