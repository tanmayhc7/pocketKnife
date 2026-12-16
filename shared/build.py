"""Build a pocketKnife tool into a universal Mac app and DMG (cross-built on Linux).
Usage: python3 shared/build.py <tool folder>. Tool paths come from RCODESIGN, HFSPLUS and DMG."""
import json, os, plistlib, shutil, struct, subprocess, sys, zipfile
from PIL import Image, ImageDraw, ImageFont

shared = os.path.dirname(os.path.abspath(__file__))
tool = os.path.abspath(sys.argv[1])
cfg = json.load(open(tool + '/tool.json'))
name, out = cfg['name'], tool + '/build'
exe = name.replace(' ', '')
app = '%s/stage/%s.app/Contents' % (out, name)
shutil.rmtree(out, ignore_errors=True)
os.makedirs(app + '/MacOS')
os.makedirs(app + '/Resources')

def sh(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL)

parts = []
for arch, cpu, sub in (('x86_64', 0x01000007, 3), ('aarch64', 0x0100000c, 0)):
    sh(sys.executable, '-m', 'ziglang', 'cc', '-target', arch + '-macos.11.0', '-Os', '-s', shared + '/main.c', '-o', out + '/bin-' + arch)
    parts.append((cpu, sub, open(out + '/bin-' + arch, 'rb').read()))
head, body = struct.pack('>II', 0xcafebabe, 2), bytearray(0x4000)
for cpu, sub, data in parts:
    head += struct.pack('>IIIII', cpu, sub, len(body), len(data), 14)
    body += data
    body += bytes(-len(body) % 0x4000)
body[:len(head)] = head
open('%s/MacOS/%s' % (app, exe), 'wb').write(body)
os.chmod('%s/MacOS/%s' % (app, exe), 0o755)

for f in ('pk.py', 'pk.js', 'pk.css'):
    shutil.copy('%s/%s' % (shared, f), app + '/Resources')
for f in ('index.html', 'backend.py'):
    shutil.copy('%s/%s' % (tool, f), app + '/Resources')

icon = Image.new('RGBA', (1024, 1024))
if os.path.exists(tool + '/icon.svg'):  # drawn by assets/make_icons.py; needs `pip install cairosvg`
    import cairosvg, io
    art = Image.open(io.BytesIO(cairosvg.svg2png(url=tool + '/icon.svg', output_width=824, output_height=824)))
    icon.paste(art, (100, 100), art)
else:
    d = ImageDraw.Draw(icon)
    d.rounded_rectangle([100, 100, 924, 924], 185, fill=cfg.get('color', '#5b54d6'))
    d.text((512, 512), cfg['glyph'], font=ImageFont.load_default(size=360), fill='white', anchor='mm')
icon.save(app + '/Resources/icon.icns')
plistlib.dump(dict(CFBundleName=name, CFBundleDisplayName=name, CFBundleExecutable=exe,
                   CFBundleIdentifier='local.pocketknife.' + exe.lower(), CFBundleIconFile='icon',
                   CFBundlePackageType='APPL', CFBundleShortVersionString=cfg['version'], CFBundleVersion=cfg['version'],
                   LSMinimumSystemVersion='11.0', NSHighResolutionCapable=True), open(app + '/Info.plist', 'wb'))
sh(os.environ.get('RCODESIGN', 'rcodesign'), 'sign', '%s/stage/%s.app' % (out, name))

hfs, raw = os.environ.get('HFSPLUS', 'hfsplus'), out + '/raw.img'
open(raw, 'wb').truncate(12 * 1024 * 1024)
sh('mkfs.hfsplus', '-v', exe, raw)
sh(hfs, raw, 'addall', out + '/stage')
sh(hfs, raw, 'symlink', '/Applications', '/Applications')
sh(hfs, raw, 'chmod', '100755', '/%s.app/Contents/MacOS/%s' % (name, exe))
dmg = '%s/%s.dmg' % (out, exe)
sh(os.environ.get('DMG', 'dmg'), raw, dmg)
os.remove(raw)
with zipfile.ZipFile(dmg + '.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(dmg, exe + '.dmg')
print(dmg)
