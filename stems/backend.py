import os, re, signal, subprocess, sys, tempfile
import pk


def separate(tool, args, source):
    """Run demucs, passing on its progress. Raises with its last message if it fails."""
    p = subprocess.Popen([tool, *args, source], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                         stdin=subprocess.DEVNULL)
    tail, line, last = [], b'', -1
    while True:
        chunk = p.stderr.read1(4096)
        if not chunk:
            break
        *done, line = re.split(rb'[\r\n]', line + chunk)  # progress bars redraw with \r
        for text in (part.decode('utf-8', 'replace').strip() for part in done):
            found = re.match(r'(.*?)(\d+)%\|', text)
            if found:  # demucs's own bar has no label; the model download's has one
                now = ('download' if found[1].strip() else 'progress', int(found[2]))
                if now != last:
                    last = now
                    pk.emit(now[0], percent=now[1])
            elif text:
                tail = (tail + [text])[-3:]
    if line.strip():
        tail = (tail + [line.decode('utf-8', 'replace').strip()])[-3:]
    if p.wait():
        raise pk.Fail(tail[-1] if tail else 'demucs failed')


def split(o):
    paths = pk.files(o)
    tool = pk.need('demucs', 'bash setup.sh stems (see the pocketKnife README)')
    pk.need('ffmpeg', 'brew install ffmpeg')
    fmt = 'wav' if o.get('format') == 'wav' else 'mp3'
    two = o.get('mode') != 'four'
    wanted = ['vocals', 'no_vocals'] if two else ['vocals', 'drums', 'bass', 'other']
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(130))  # so the work folder is removed
    for source in paths:
        pk.emit('start', source=source)
        stem, ext = os.path.splitext(os.path.basename(source))
        folder = os.path.dirname(source)
        try:
            with tempfile.TemporaryDirectory(prefix='.stems-', dir=folder) as work:
                link = os.path.join(work, 'track' + ext.lower())
                os.symlink(source, link)
                args = ['-n', 'htdemucs', '-o', work] + (['--two-stems', 'vocals'] if two else [])
                separate(tool, args + (['--mp3'] if fmt == 'mp3' else []), link)
                made = os.path.join(work, 'htdemucs', 'track')
                names = ['%s.%s' % (n, fmt) for n in wanted]
                if not all(os.path.isfile(os.path.join(made, n)) for n in names):
                    raise pk.Fail('demucs finished without making the stems')
                out = pk.unique(os.path.join(folder, stem + ' stems'))
                os.rename(made, out)
            pk.emit('done', source=source, path=out, stems=names)
        except (pk.Fail, OSError) as e:
            pk.emit('failed', source=source, text=str(e))


if __name__ == '__main__':
    pk.main({'split': split})
