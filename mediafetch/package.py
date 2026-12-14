import os, shutil, struct, plistlib, subprocess, sys, zipfile
from PIL import Image, ImageDraw
root=os.path.dirname(os.path.abspath(__file__))
src=root+'/src'; out=root+'/build'; app=out+'/stage/MediaFetch.app/Contents'
shutil.rmtree(out, ignore_errors=True); os.makedirs(app+'/MacOS'); os.makedirs(app+'/Resources')
# tools: override with environment variables if they are not on PATH
RCODESIGN=os.environ.get('RCODESIGN','rcodesign'); HFSPLUS=os.environ.get('HFSPLUS','hfsplus'); DMG=os.environ.get('DMG','dmg')
# cross-compile both architectures
for arch in ('aarch64','x86_64'):
    subprocess.run([sys.executable,'-m','ziglang','cc','-target',arch+'-macos.11.0','-Os','-s',src+'/main.c','-o',f'{out}/bin-{arch}'],check=True)
# universal binary
parts=[(0x01000007,3,open(out+'/bin-x86_64','rb').read()),(0x0100000c,0,open(out+'/bin-aarch64','rb').read())]
head=struct.pack('>II',0xcafebabe,2); off=0x4000; body=bytearray(0x4000)
for cpu,sub,data in parts:
    head+=struct.pack('>IIIII',cpu,sub,off,len(data),14)
    body[off:]=data; off=(off+len(data)+0x3fff)&~0x3fff; body+=bytes(off-len(body))
body[:len(head)]=head
open(app+'/MacOS/MediaFetch','wb').write(body); os.chmod(app+'/MacOS/MediaFetch',0o755)
for f in ('index.html','app.js','options.js'): shutil.copy(f'{src}/{f}',app+'/Resources')
# icon: gradient tile with a download arrow
S=1024; stops=[(109,40,217),(219,39,119),(249,115,22)]
g=Image.new('RGB',(S,S)); d=ImageDraw.Draw(g)
for i in range(2*S):
    t=i/(2*S-1)*2; k=min(int(t),1); f=t-k
    d.line([(i,0),(0,i)],fill=tuple(round(a+(b-a)*f) for a,b in zip(stops[k],stops[k+1])),width=2)
mask=Image.new('L',(S,S),0); ImageDraw.Draw(mask).rounded_rectangle([100,100,924,924],185,fill=255)
icon=Image.new('RGBA',(S,S)); icon.paste(g,(0,0),mask); d=ImageDraw.Draw(icon)
d.rounded_rectangle([457,270,567,580],45,fill='white'); d.polygon([(340,500),(684,500),(512,690)],fill='white')
d.rounded_rectangle([320,730,704,800],35,fill='white')
icon.save(app+'/Resources/icon.icns')
plistlib.dump(dict(CFBundleName='MediaFetch',CFBundleDisplayName='MediaFetch',CFBundleIdentifier='local.mediafetch',
  CFBundleExecutable='MediaFetch',CFBundleIconFile='icon',CFBundlePackageType='APPL',CFBundleShortVersionString='1.2',
  CFBundleVersion='3',LSMinimumSystemVersion='11.0',NSHighResolutionCapable=True,
  LSApplicationCategoryType='public.app-category.utilities'), open(app+'/Info.plist','wb'))
def run(*a): subprocess.run(a,check=True,stdout=subprocess.DEVNULL)
run(RCODESIGN,'sign',out+'/stage/MediaFetch.app')
# disk image
raw=out+'/raw.img'; open(raw,'wb').truncate(12*1024*1024); run('mkfs.hfsplus','-v','MediaFetch',raw)
hfs=HFSPLUS
run(hfs,raw,'addall',out+'/stage')
run(hfs,raw,'symlink','/Applications','/Applications')
run(hfs,raw,'chmod','100755','/MediaFetch.app/Contents/MacOS/MediaFetch')
run(DMG,raw,out+'/MediaFetch.dmg')
with zipfile.ZipFile(out+'/MediaFetch.dmg.zip','w',zipfile.ZIP_DEFLATED) as z: z.write(out+'/MediaFetch.dmg','MediaFetch.dmg')
