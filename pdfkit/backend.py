import os, re, tempfile
import pk


def qpdf(*args):
    p = pk.run([pk.need('qpdf', 'brew install qpdf'), *args], check=False)
    if p.returncode not in (0, 3):  # 3 means it worked but complained about the file
        text = (p.stderr or p.stdout).strip()
        if 'invalid password' in text:
            raise pk.Fail('This PDF needs a password. Save an unlocked copy first.')
        raise pk.Fail(text.splitlines()[-1] if text else 'qpdf failed')
    return p.stdout


def pages(path):
    return int(qpdf('--show-npages', path))


def finish(temp, wanted):
    out = pk.unique(wanted)
    os.rename(temp, out)
    pk.emit('done', path=out, size=os.path.getsize(out), pages=pages(out))


def work(o):
    paths = pk.files(o)
    op = o['op']
    first = paths[0]
    folder = os.path.dirname(first)
    stem = os.path.splitext(os.path.basename(first))[0]
    if op == 'merge':
        if len(paths) < 2:
            raise pk.Fail('Add at least two PDFs to merge')
        with tempfile.TemporaryDirectory(prefix='.pdfkit-', dir=folder) as tmp:
            temp = os.path.join(tmp, 'out.pdf')
            qpdf('--empty', '--pages', *paths, '--', temp)
            finish(temp, os.path.join(folder, 'merged.pdf'))
        return
    for source in paths:
        folder = os.path.dirname(source)
        stem = os.path.splitext(os.path.basename(source))[0]
        try:
            with tempfile.TemporaryDirectory(prefix='.pdfkit-', dir=folder) as tmp:
                temp = os.path.join(tmp, 'out.pdf')
                if op == 'pick':
                    spec = (o.get('pages') or '').replace(' ', '').lower().replace('end', 'z')
                    if not re.fullmatch(r'[0-9z]+(-[0-9z]+)?(,[0-9z]+(-[0-9z]+)?)*', spec):
                        raise pk.Fail('Write pages like 3,1,2 or 5-end')
                    count = pages(source)
                    if any(n != 'z' and not (n.isdigit() and 1 <= int(n) <= count) for n in re.split('[-,]', spec)):
                        raise pk.Fail('This PDF has pages 1 to %d' % count)
                    qpdf(source, '--pages', '.', spec, '--', temp)
                    finish(temp, os.path.join(folder, stem + ' pages.pdf'))
                elif op == 'rotate':
                    angle = {'90': '+90', '180': '+180', '270': '+270'}[str(o['angle'])]
                    qpdf(source, '--rotate=' + angle, temp)
                    finish(temp, os.path.join(folder, stem + ' rotated.pdf'))
                elif op == 'split':
                    count = pages(source)
                    out = pk.unique(os.path.join(folder, stem + ' split'))
                    parts = tempfile.mkdtemp(dir=tmp)
                    for n in range(1, count + 1):
                        qpdf(source, '--pages', '.', str(n), '--', os.path.join(parts, '%s page %0*d.pdf' % (stem, len(str(count)), n)))
                    os.rename(parts, out)
                    os.chmod(out, 0o755)
                    pk.emit('done', path=out, pages=count)
                elif op == 'compress':
                    level = o.get('level') if o.get('level') in ('screen', 'ebook', 'printer') else 'ebook'
                    pages(source)  # gives a clear message for locked files
                    pk.run([pk.need('gs', 'brew install ghostscript'), '-sDEVICE=pdfwrite', '-dPDFSETTINGS=/' + level,
                            '-dSAFER', '-dNOPAUSE', '-dBATCH', '-dQUIET', '-sOutputFile=' + temp, source])
                    if os.path.getsize(temp) >= os.path.getsize(source):
                        pk.emit('same', source=source)
                    else:
                        finish(temp, os.path.join(folder, stem + ' compressed.pdf'))
                else:
                    raise pk.Fail('Unknown operation')
        except (pk.Fail, OSError) as e:
            pk.emit('failed', source=source, text=str(e))


if __name__ == '__main__':
    pk.main({'work': work})
