import os, shutil, signal, subprocess, sys, tempfile
import pk

CRF = {'small': '30', 'balanced': '26', 'high': '22'}
AUDIO = {'mp3': ['-c:a', 'libmp3lame', '-q:a', '4'], 'm4a': ['-c:a', 'aac', '-b:a', '128k'],
         'wav': ['-c:a', 'pcm_s16le'], 'flac': ['-c:a', 'flac']}


def duration(path):
    out = pk.run([pk.need('ffprobe', 'brew install ffmpeg'), '-v', 'error', '-show_entries', 'format=duration',
                  '-of', 'csv=p=0', path], check=False).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def plan(o):
    """ffmpeg output options and the new extension."""
    mode = o.get('mode', 'video')
    height = int(o.get('height') or 0)
    if mode == 'video':
        scale = 'scale=-2:min(trunc(ih/2)*2\\,%d)' % height if height else 'scale=trunc(iw/2)*2:trunc(ih/2)*2'
        return ['-c:v', 'libx264', '-crf', CRF[o.get('quality', 'balanced')], '-pix_fmt', 'yuv420p', '-vf', scale,
                '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart'], '.mp4'
    if mode == 'audio':
        fmt = o.get('format', 'mp3')
        return ['-vn'] + AUDIO[fmt], '.' + fmt
    fmt = o.get('format', 'jpg')
    opts = ['-frames:v', '1']
    if height:
        opts += ['-vf', 'scale=-1:min(ih\\,%d)' % height]
    if fmt == 'jpg':
        opts += ['-q:v', {'small': '8', 'balanced': '4', 'high': '2'}[o.get('quality', 'balanced')]]
    if fmt == 'webp':
        opts += ['-quality', {'small': '50', 'balanced': '75', 'high': '92'}[o.get('quality', 'balanced')]]
    return opts, '.' + fmt


def convert(o):
    ffmpeg = pk.need('ffmpeg', 'brew install ffmpeg')
    opts, ext = plan(o)
    failed = 0
    for index, source in enumerate(pk.files(o)):
        target = pk.unique(os.path.splitext(source)[0] + ' small' + ext)
        total = duration(source)
        pk.emit('start', index=index, source=source)
        # ffmpeg reads "%d" in names as a pattern, so it only ever sees plain temporary names. This also
        # means a half-written file never appears under the final name.
        work = tempfile.mkdtemp(prefix='.shrink-', dir=os.path.dirname(target))
        safe_in = os.path.join(work, 'in' + os.path.splitext(source)[1])
        safe_out = os.path.join(work, 'out' + ext)
        os.symlink(source, safe_in)
        proc = subprocess.Popen([ffmpeg, '-nostdin', '-v', 'error', '-n', '-progress', 'pipe:1', '-i', safe_in]
                                + opts + [safe_out], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, errors='replace')
        done = False
        try:
            for line in proc.stdout:
                key, _, value = line.strip().partition('=')
                if key == 'out_time_us' and value.isdigit() and total:
                    pk.emit('progress', index=index, percent=min(99, int(int(value) / total / 10000)))
            error = proc.stderr.read().strip()
            done = proc.wait() == 0
            if done:
                target = pk.unique(target)
                os.rename(safe_out, target)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            shutil.rmtree(work, ignore_errors=True)
        if done:
            pk.emit('done', index=index, source=source, output=target,
                    before=os.path.getsize(source), after=os.path.getsize(target))
        else:
            failed += 1
            pk.emit('failed', index=index, source=source, text=(error.splitlines() or ['ffmpeg failed'])[-1])
    if failed:
        raise pk.Fail('%d file(s) could not be converted' % failed)


def cancelled(*_):
    sys.exit(130)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, cancelled)
    pk.main({'convert': convert})
