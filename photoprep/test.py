import os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks

check = Checks()
d = pathlib.Path(tempfile.mkdtemp())
im = 'magick' if subprocess.run(['which', 'magick'], capture_output=True).returncode == 0 else 'convert'
photo = d / 'IMG_1.jpg'
subprocess.run([im, '-size', '3000x2000', 'xc:teal', str(photo)], check=True)
subprocess.run(['exiftool', '-q', '-overwrite_original', '-GPSLatitude=32.7', '-GPSLatitudeRef=N', '-XMP:GPSLongitude=-117', '-Make=Cam', str(photo)], check=True)
original = photo.read_bytes()
tag = lambda p, *a: subprocess.run(['exiftool', '-s3', *a, str(p)], capture_output=True, text=True).stdout.strip()

with App('photoprep') as app:
    app.picks = [[str(photo)]]
    app.page.click('#add'); app.pump(); app.page.fill('#newname', 'trip'); app.page.click('#go'); app.pump(3000)
    out = d / 'prepared' / 'trip-001.jpg'
    check('makes a renamed copy', out.exists(), app.page.inner_text('body'))
    check('resizes to the longest side', tag(out, '-ImageSize') == '2048x1365', tag(out, '-ImageSize'))
    check('removes location', not tag(out, '-GPSLatitude', '-XMP:GPSLongitude'))
    check('keeps camera make', tag(out, '-Make') == 'Cam')
    check('leaves the original alone', photo.read_bytes() == original)
    check('no page errors', not app.errors, app.errors)
check.done()
