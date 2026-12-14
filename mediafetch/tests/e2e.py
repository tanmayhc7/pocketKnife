import pathlib, subprocess, urllib.parse, threading, functools, http.server, glob, os
from playwright.sync_api import sync_playwright
import tempfile
src=pathlib.Path(__file__).resolve().parent.parent/'src'
root=tempfile.mkdtemp(); os.makedirs(root+'/site'); dl=tempfile.mkdtemp(dir=root)
def ff(*a): subprocess.run(['ffmpeg','-loglevel','error','-y',*a],check=True,cwd=root+'/site')
for h in (360,720):
    ff('-f','lavfi','-i',f'testsrc=size={h*16//9}x{h}:rate=25','-f','lavfi','-i','sine','-t','12','-c:v','libx264','-g','25',
       '-pix_fmt','yuv420p','-c:a','aac','-f','hls','-hls_time','2','-hls_playlist_type','vod',f'v{h}.m3u8')
C='CODECS="avc1.4d401f,mp4a.40.2"'
pathlib.Path(root+'/site/master.m3u8').write_text(f'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x360,{C}\nv360.m3u8\n#EXT-X-STREAM-INF:BANDWIDTH=2500000,RESOLUTION=1280x720,{C}\nv720.m3u8\n')
ff('-i','v360.m3u8','-c','copy','clip.mp4')
H=functools.partial(http.server.SimpleHTTPRequestHandler, directory=root+'/site')
H.func.log_message=lambda *a:None
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8765),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
base='http://127.0.0.1:8765/'
inbox=[]; sent=[]
def native(pg,kind,data): pg.evaluate('([k,d])=>onNative(k,d)',[kind,urllib.parse.quote(data,safe='')])
def serve(pg, ms=300):
    pg.wait_for_timeout(ms)
    while inbox:
        m=inbox.pop(0); sent.append(m); c=m[0]
        if c=='status': native(pg,'status','1|1|1')
        elif c in('run','probe'):
            a=m[2:] if c=='probe' else m[1:]
            r=subprocess.run(['yt-dlp','--ignore-config',*a],capture_output=True,text=True,env={**os.environ,'no_proxy':'127.0.0.1','NO_PROXY':'127.0.0.1'})
            for line in (r.stdout+r.stderr).replace('\r','\n').split('\n'):
                if line:
                    if c=='probe': native(pg,'pline',m[1]+'|'+line)
                    else: native(pg,'log',line)
            native(pg,'pdone' if c=='probe' else 'done', (m[1]+'|' if c=='probe' else '')+str(r.returncode))
        pg.wait_for_timeout(50)
failures=[]
def check(name,cond):
    if not cond: failures.append(name)
    print(('ok   ' if cond else 'FAIL ')+name)
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_page(viewport={'width':820,'height':1000}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.expose_function('bridge',lambda m:inbox.append(m))
    pg.add_init_script("window.webkit={messageHandlers:{app:{postMessage:m=>window.bridge(m)}}}")
    pg.goto((src/'index.html').as_uri()); serve(pg,800)
    pg.fill('#folder',dl)
    check('version shown', 'Installed: 20' in pg.text_content('#ver'))
    pg.fill('#urls',base+'master.m3u8'); pg.click('#preview'); serve(pg,800)
    opts=pg.locator('#pvq option').all_text_contents(); print('     ',pg.inner_text('#pvtitle'),opts,pg.inner_text('#pvstate'))
    check('preview lists qualities', any(o.startswith('720p') for o in opts) and any(o.startswith('360p') for o in opts))
    pg.select_option('#pvq','360'); pg.click('#go'); serve(pg,1500)
    f=glob.glob(dl+'/*.mp4'); print('     ',f)
    height=lambda p:subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=height','-of','csv=p=0',p],text=True).strip()
    dur=lambda p:float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],text=True))
    check('chosen 360p downloaded', len(f)==1 and height(f[0]).startswith('360'))
    check('queue finished', 'Finished' in pg.inner_text('#queue'))
    check('notification sent', any(m[0]=='notify' for m in sent))
    # clip
    pg.fill('#urls',base+'clip.mp4'); pg.fill('#from','0:02'); pg.fill('#to','0:06'); pg.click('#go'); serve(pg,2500)
    c=[p for p in glob.glob(dl+'/*') if ' clip ' in p]; print('     ',c)
    check('clip is about 4s', len(c)==1 and 3<dur(c[0])<6)
    check('clip fields cleared', pg.input_value('#from')=='')
    pg.fill('#from','abc'); pg.fill('#urls',base+'clip.mp4'); pg.click('#go'); check('bad time rejected','Write clip times' in pg.inner_text('#state')); pg.fill('#from','')
    # queue of two, one failing
    pg.click('#clearq'); pg.fill('#urls',base+'missing.mp4\n'+base+'clip.mp4'); pg.click('#go')
    check('button says add while busy', pg.inner_text('#go')=='Add to queue')
    serve(pg,2500); q=pg.inner_text('#queue'); print('     ',q.replace('\n',' / '))
    check('failure then success', 'Retry' in q and 'Finished' in q and 'ERROR' in q)
    pg.click('#queue >> text=Retry'); serve(pg,1500); check('retry runs again', sum(m[0]=='run' and m[-1].endswith('missing.mp4') for m in sent)==2)
    # finder + history
    pg.click('#queue >> text=Show in Finder'); serve(pg); check('reveal sends a real file', sent[-1][0]=='reveal' and os.path.exists(sent[-1][1]))
    pg.click('#history > summary'); h=pg.inner_text('#hlist'); check('history filled', 'master' in h and 'clip' in h)
    pg.reload(); serve(pg,800); pg.click('#history > summary'); check('history survives reload','master' in pg.inner_text('#hlist'))
    n=len(sent); pg.locator('#hlist >> text=Download again').first.click(); serve(pg,1500); check('download again runs', any(m[0]=='run' for m in sent[n:]))
    # subtitles and presets
    pg.select_option('#subs','en.*'); cmd=pg.inner_text('#cmd'); check('subtitle flags', '--write-subs' in cmd and '--embed-subs' in cmd)
    pg.select_option('#presets','b:Music MP3'); cmd=pg.inner_text('#cmd'); check('mp3 preset', '--audio-format mp3' in cmd and '--embed-thumbnail' in cmd and '--write-subs' not in cmd)
    pg.fill('#pname','mine'); pg.click('#savepreset'); pg.select_option('#presets','b:Lecture 720p with subtitles'); pg.select_option('#presets','u:mine'); check('saved preset restores','--audio-format mp3' in pg.inner_text('#cmd'))
    pg.click('#delpreset'); check('preset deleted', pg.locator('#presets option[value="u:mine"]').count()==0)
    pg.click('#update'); serve(pg); check('update sent', any(m[0]=='update' for m in sent))
    native(pg,'done','0'); serve(pg)
    pg.fill('#urls',base+'master.m3u8'); pg.click('#preview'); serve(pg,800); pg.click('#history > summary') if False else None
    pg.screenshot(path=root+'/screenshot.png',full_page=True)
    print('errors',errs); b.close()
raise SystemExit(1 if failures or errs else 0)
