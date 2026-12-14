import json, os, re, yt_dlp.options as o, yt_dlp.version as v
p = o.create_parser()
B = 'safari chrome firefox brave edge chromium opera vivaldi whale'.split()
C = 'all sponsor intro outro selfpromo preview filler interaction music_offtopic hook'.split()
PRE = {
 '--format': ['bv*+ba/b','bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]','bv*[height<=1080]+ba/b','bv*[height<=720]+ba/b','ba/b','bv','worst'],
 '--format-sort': ['res:1080','res:720','vcodec:h264,res,acodec:m4a','+size,+br','ext','fps'],
 '--merge-output-format': ['mp4','mkv','webm','mov','avi','flv'],
 '--audio-format': ['best','mp3','m4a','aac','opus','vorbis','flac','alac','wav'],
 '--audio-quality': ['0','2','5','7','10','128K','192K','256K','320K'],
 '--remux-video': ['mp4','mkv','mov','webm','m4a','mp3','aac','flac','wav','opus'],
 '--recode-video': ['mp4','mkv','mov','webm','avi','flv','gif','mp3','m4a','wav'],
 '--convert-subs': ['srt','vtt','ass','lrc','none'],
 '--convert-thumbnails': ['jpg','png','webp','none'],
 '--cookies-from-browser': B,
 '--sub-langs': ['en.*','en','hi','all','all,-live_chat'],
 '--sub-format': ['best','srt','vtt','ass/srt/best'],
 '--sponsorblock-mark': C, '--sponsorblock-remove': ['sponsor','default','all','sponsor,selfpromo,interaction','intro,outro'],
 '--concat-playlist': ['never','always','multi_video'],
 '--fixup': ['never','warn','detect_or_warn','force'],
 '--impersonate': ['chrome','safari','firefox','edge'],
 '--js-runtimes': ['deno','node','bun','quickjs'],
 '--remote-components': ['ejs:github','ejs:npm'],
 '--color': ['always','auto','never','no_color'],
 '--default-search': ['auto','auto_warning','error','fixup_error','ytsearch','ytsearch5'],
 '--preset-alias': ['mp3','aac','mp4','mkv','sleep'],
 '--downloader': ['native','ffmpeg','aria2c','curl','wget','m3u8:native'],
 '--limit-rate': ['500K','1M','2M','5M','10M'],
 '--retries': ['3','10','30','infinite'], '--fragment-retries': ['3','10','30','infinite'],
 '--concurrent-fragments': ['1','2','4','8','16'],
 '--output': ['%(title)s.%(ext)s','%(title)s [%(id)s].%(ext)s','%(uploader)s/%(title)s.%(ext)s','%(playlist_title)s/%(playlist_index)03d - %(title)s.%(ext)s','%(upload_date)s - %(title)s.%(ext)s'],
 '--wait-for-video': ['30','60-600'], '--geo-bypass-country': ['US','GB','IN','CA','DE','JP'],
 '--compat-options': ['youtube-dl','youtube-dlc','2021','2022','all'],
}
MULTI = set('--config-locations --plugin-dirs --js-runtimes --remote-components --match-filters --break-match-filters --retry-sleep --download-sections --downloader-args --paths --output --print --print-to-file --progress-template --add-headers --postprocessor-args --parse-metadata --replace-in-metadata --exec --exec-before-download --remove-chapters --use-postprocessor --extractor-args --alias'.split())
def name(x): return (x._long_opts or x._short_opts)[0]
groups = []
for g in p.option_groups:
    xs = [x for x in g.option_list if x.help != o.optparse.SUPPRESS_HELP]
    byname = {n: x for x in xs for n in x._long_opts}
    used, items = set(), []
    for x in xs:
        if x in used: continue
        n = name(x)
        pos = byname.get(n.replace('--no-', '--', 1)) if n.startswith('--no-') else None
        if pos and name(pos) == n.replace('--no-', '--', 1) and not pos.takes_value() and not x.takes_value(): continue
        help_ = re.sub(r'\s+', ' ', (x.help or '').replace('%default', str(p.defaults.get(x.dest))).replace('%%', '%'))
        takes = x.takes_value()
        it = {'f': n, 'al': [s for s in x._short_opts + x._long_opts if s != n], 'h': help_}
        neg = byname.get('--no-' + n[2:])
        if not takes:
            it['t'] = 'flag'
            if neg and name(neg) == '--no-' + n[2:] and not neg.takes_value():
                it['neg'] = name(neg); used.add(neg)
                it['nh'] = re.sub(r'\s+', ' ', (neg.help or '').replace('%default', str(p.defaults.get(neg.dest))))
        else:
            it.update(t='value', m=x.metavar or 'VALUE', n=x.nargs or 1)
            if n in PRE: it['p'] = PRE[n]
            if x.choices: it['p'] = list(x.choices)
            if n in MULTI: it['multi'] = 1
            mv = it['m']
            if re.search(r'\bDIR\b', mv) or n == '--paths': it['pick'] = 'dir'
            elif re.search(r'FILE\b|CERTFILE|KEYFILE', mv) and x.nargs in (None, 1) or n in ('--netrc-location','--ffmpeg-location','--config-locations'): it['pick'] = 'file'
            if 'password' in n or n in ('--twofactor', '--netrc-cmd'): it['secret'] = 1
        used.add(x); items.append(it)
    missing = [name(x) for x in xs if x not in used]
    assert not missing, (g.title, missing)
    groups.append({'title': g.title, 'items': items})
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src', 'options.js'), 'w').write('const YTDLP_VERSION=%s;\nconst GROUPS=%s;\n' % (json.dumps(v.__version__), json.dumps(groups)))
print(len(groups), sum(len(g['items']) for g in groups))
