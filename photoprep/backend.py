import os, shutil, tempfile
import pk

STRIP = {'location': ['-gps:all=', '-xmp:geotag=', '-location:all='],
         # keep the colour profile and which way up the photo is
         'all': ['-all=', '-tagsfromfile', '@', '-icc_profile', '-orientation'],
         'none': []}


def prep(o):
    paths = pk.files(o)
    size = int(o.get('max') or 0)
    fmt = o.get('format', 'keep')
    strip = STRIP[o.get('strip', 'location')]
    name = (o.get('name') or '').strip()
    if '/' in name or name.startswith('.'):
        raise pk.Fail('The new name cannot contain / or start with a dot')
    exif = pk.need('exiftool', 'brew install exiftool') if strip else None
    magick = pk.need('magick', 'brew install imagemagick', 'convert') if size or fmt != 'keep' else None
    for number, source in enumerate(paths, 1):
        try:
            folder = os.path.join(os.path.dirname(source), 'prepared')
            os.makedirs(folder, exist_ok=True)
            stem, ext = os.path.splitext(os.path.basename(source))
            if fmt != 'keep':
                ext = '.' + fmt
            if name:
                stem = '%s-%03d' % (name, number)
            with tempfile.TemporaryDirectory(prefix='.work-', dir=folder) as work:
                # plain temporary names: ImageMagick reads [ ] % : in names as commands
                temp = os.path.join(work, 'out' + ext.lower())
                if magick:
                    link = os.path.join(work, 'in' + os.path.splitext(source)[1].lower())
                    os.symlink(source, link)
                    # JPEG and PNG hold one picture, so take the first of a GIF, TIFF or HEIC
                    first = '[0]' if ext.lower() in ('.jpg', '.jpeg', '.png', '.heic') else ''
                    args = [magick, link + first, '-auto-orient']
                    if size:
                        args += ['-resize', '%dx%d>' % (size, size)]
                    if ext.lower() in ('.jpg', '.jpeg'):
                        args += ['-background', 'white', '-alpha', 'remove', '-quality', '88']
                    pk.run(args + [temp])
                else:
                    shutil.copyfile(source, temp)
                if strip:
                    pk.run([exif, '-q', '-overwrite_original', *strip, temp])
                out = pk.unique(os.path.join(folder, stem + ext))
                os.rename(temp, out)
            pk.emit('done', source=source, path=out, before=os.path.getsize(source), after=os.path.getsize(out))
        except (pk.Fail, OSError) as e:
            pk.emit('failed', source=source, text=str(e))


if __name__ == '__main__':
    pk.main({'prep': prep})
