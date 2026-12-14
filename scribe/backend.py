import os, shutil, signal, subprocess, sys, tempfile
import pk

MODELS = {'tiny': 'fastest, rough', 'base': 'fast', 'small': 'good', 'medium': 'best, slow'}
URL = 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-%s.bin'


def data():
    return os.environ.get('PK_DATA') or os.path.expanduser('~/Library/Application Support/Scribe')


def model_path(name):
    if name not in MODELS:
        raise pk.Fail('Unknown model: ' + name)
    return os.path.join(data(), 'ggml-%s.bin' % name)


def models(o):
    for name, note in MODELS.items():
        pk.emit('model', name=name, note=note, ready=os.path.isfile(model_path(name)))


def download(o):
    target = model_path(o['model'])
    os.makedirs(data(), exist_ok=True)
    part = target + '.part'
    pk.emit('status', text='Downloading the %s model…' % o['model'])
    try:
        pk.run([pk.need('curl', 'brew install curl'), '-fL', '--no-progress-meter', '-o', part,
                os.environ.get('PK_MODEL_URL', URL) % o['model']])
        with open(part, 'rb') as f:
            if f.read(4) != b'lmgg':  # every ggml model starts like this
                raise pk.Fail('That download was not a model. Check your internet connection and try again.')
        os.replace(part, target)
    finally:
        if os.path.exists(part):
            os.remove(part)


def free_base(stem):
    """A name where neither the .txt nor the .srt exists yet."""
    base, n = stem, 2
    while os.path.lexists(base + '.txt') or os.path.lexists(base + '.srt'):
        base = '%s %d' % (stem, n)
        n += 1
    return base


def transcribe(o):
    ffmpeg = pk.need('ffmpeg', 'brew install ffmpeg')
    whisper = pk.need('whisper-cli', 'brew install whisper-cpp', 'whisper-cpp')
    model = model_path(o.get('model', 'base'))
    if not os.path.isfile(model):
        raise pk.Fail('Download the model first')
    failed = 0
    for index, source in enumerate(pk.files(o)):
        pk.emit('status', text='Listening to %s…' % os.path.basename(source))
        work = tempfile.mkdtemp(prefix='scribe-')
        try:
            probe = pk.run([pk.need('ffprobe', 'brew install ffmpeg'), '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', source])
            if not probe.stdout.strip():
                raise pk.Fail('This file has no audio track')
            wav, out = os.path.join(work, 'audio.wav'), os.path.join(work, 'out')
            pk.run([ffmpeg, '-nostdin', '-v', 'error', '-i', source, '-vn', '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', wav])
            pk.run([whisper, '-m', model, '-f', wav, '-l', o.get('language') or 'auto', '-otxt', '-osrt', '-of', out, '-np'])
            base = free_base(os.path.splitext(source)[0])
            shutil.move(out + '.txt', base + '.txt')
            shutil.move(out + '.srt', base + '.srt')
            with open(base + '.txt', encoding='utf-8', errors='replace') as f:
                text = f.read()
            pk.emit('done', source=source, txt=base + '.txt', srt=base + '.srt', text=text)
        except (pk.Fail, OSError) as e:
            failed += 1
            pk.emit('failed', source=source, text=str(e))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    if failed:
        raise pk.Fail('%d file(s) could not be transcribed' % failed)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))
    pk.main({'models': models, 'download': download, 'transcribe': transcribe})
