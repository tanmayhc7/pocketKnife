const $=id=>document.getElementById(id);
const send=(...a)=>{const h=window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.app; if(h)h.postMessage(a.map(String));};
const el=(tag,props={},...kids)=>{const e=Object.assign(document.createElement(tag),props);e.append(...kids);return e;};
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))||d}catch{return d}};
const save=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};
const OPTS=[];

/* split like a shell: quotes and backslashes, nothing is expanded */
function split(s){const out=[];let cur='',q='',has=false;
 for(let i=0;i<s.length;i++){const c=s[i];
  if(q){ if(c===q)q=''; else if(c==='\\'&&q==='"'&&'"\\'.includes(s[i+1]))cur+=s[++i]; else cur+=c; }
  else if(c==='"'||c==="'"){q=c;has=true}
  else if(c==='\\'&&i+1<s.length){cur+=s[++i];has=true}
  else if(/\s/.test(c)){if(has||cur){out.push(cur)}cur='';has=false}
  else cur+=c;}
 if(has||cur)out.push(cur);return out;}

function build(){
 $('ver').textContent='Options generated from yt-dlp '+YTDLP_VERSION+'.';
 for(const g of GROUPS){
  const badge=el('span',{className:'badge'}), body=el('div',{className:'body'});
  const det=el('details',{},el('summary',{},g.title+' ('+g.items.length+')',badge),body);
  for(const o of g.items){
   const label=el('div',{},el('code',{textContent:[o.f,...o.al].join(', ')+(o.m?' '+o.m:'')}),el('small',{textContent:o.h+(o.neg?'  |  '+o.neg+': '+o.nh:'')}));
   const ctl=el('div',{className:'ctl'}); const row=el('div',{className:'opt'},label,ctl);
   const item={o,row,det,badge,group:g.title};
   if(o.t==='flag'){
    const s=el('select',{},new Option('Default',''),new Option(o.neg?'Yes  ('+o.f+')':'On',o.f));
    if(o.neg)s.add(new Option('No  ('+o.neg+')',o.neg));
    ctl.append(s);item.get=()=>s.value;item.put=v=>s.value=v||'';
   }else{
    const input=o.multi?el('textarea',{rows:2,placeholder:o.m+'  (one per line)'}):el('input',{type:o.secret?'password':'text',placeholder:o.m});
    input.autocapitalize='off';input.spellcheck=false;
    let sel=null;
    if(o.p){sel=el('select',{},new Option('Default',''));for(const v of o.p)sel.add(new Option(v,v));sel.add(new Option('Custom…','__c'));
     input.hidden=true;ctl.append(sel);
     sel.onchange=()=>{input.hidden=sel.value!=='__c';input.value=sel.value==='__c'?'':sel.value;update()};}
    ctl.append(input);
    if(o.pick){const b=el('button',{textContent:'Browse…',onclick:()=>{if(sel){sel.value='__c';input.hidden=false}send('pick',o.pick,OPTS.indexOf(item))}});ctl.append(b);}
    item.input=input;item.get=()=>input.value;
    item.put=v=>{v=v||'';input.value=v;if(sel){sel.value=!v?'':o.p.includes(v)?v:'__c';input.hidden=sel.value!=='__c'}};
   }
   OPTS.push(item);body.append(row);
  }
  $('groups').append(det);
 }
}

function optionArgs(o,v){
 if(o.t==='flag')return v?[v]:[];
 const lines=o.multi?v.split('\n'):[v]; const out=[];
 for(let line of lines){
  if(!line.trim())continue;
  if(o.n>1){const p=split(line);if(p.length!==o.n)throw new Error(o.f+' needs '+o.n+' values on each line (quote values with spaces)');out.push(o.f,...p);}
  else out.push(o.f+'='+(o.secret?line:line.trim()));
 }
 return out;
}

function seconds(t){t=t.trim();if(!t)return null;if(!/^(\d+:){0,2}\d+(\.\d+)?$/.test(t))throw new Error('Write clip times like 90, 1:30 or 1:02:03');return t.split(':').reduce((s,p)=>s*60+ +p,0)}
function clipArgs(){
 const s=seconds($('from').value),e=seconds($('to').value);
 if(s===null&&e===null)return [];
 if(e!==null&&e<=(s||0))throw new Error('Clip end must be after its start');
 const a=['--download-sections','*'+(s||0)+'-'+(e===null?'inf':e),'--force-keyframes-at-cuts'];
 /* a different name, so a clip is not skipped because the full video is already saved */
 if(!OPTS.some(i=>i.o.f==='--output'&&i.get().trim()))a.push('-o','%(title)s [%(id)s] clip %(section_start)s-%(section_end)s.%(ext)s');
 return a;
}
function args(url){
 const a=[]; const folder=$('folder').value.trim(); let q=$('quality').value; let h='';
 if(preview&&$('pvq').value&&(url===undefined?urls()[0]:url)===preview.url)h=$('pvq').value;
 const typed=split($('extra').value);
 const extracting=OPTS.some(i=>i.o.f==='--extract-audio'&&i.get())||typed.some((x,n)=>x==='-x'||x==='--extract-audio'||((x==='-t'||x==='--preset-alias')&&/^(mp3|aac)$/.test(typed[n+1])));
 /* a resolution picked for this video means video, even if the main setting is audio */
 if(h&&h!=='audio'&&(q==='mp3'||q==='m4a'))q='mp4';
 /* remuxing to MP4 after extracting audio would turn the .mp3/.m4a back into .mp4 */
 if(extracting||(h==='audio'&&q==='mp4'))q='';
 if(q==='mp4')a.push('-S','vcodec:h264,res,acodec:m4a','--merge-output-format','mp4','--remux-video','mp4');
 else if(q==='mp3'||q==='m4a')a.push('-x','--audio-format',q,'--audio-quality','0');
 else if(q)a.push('-S','res:'+q);
 if(h==='audio')a.push('-x','--audio-format','m4a','--audio-quality','0');
 else if(h){const n=a.indexOf('-S'),sort='res:'+h+(q==='mp4'?',vcodec:h264,acodec:m4a':'');if(n<0)a.push('-S',sort);else a[n+1]=sort;}
 const lang=$('subs').value;
 if(lang){a.push('--write-subs','--write-auto-subs','--sub-langs',lang);if($('embed').checked&&q!=='mp3'&&q!=='m4a'&&h!=='audio')a.push('--embed-subs');}
 a.push(...clipArgs());
 if($('playlist').value)a.push($('playlist').value);
 a.push('-P',folder||'~/Downloads'); /* --paths settings come later and override it */
 for(const i of OPTS)a.push(...optionArgs(i.o,i.get()));
 a.push(...split($('extra').value));
 return a;
}
const urls=()=>$('urls').value.split(/\s+/).filter(Boolean);
const quote=s=>/^[\w@%+=:,.\/-]+$/.test(s)?s:"'"+s.replace(/'/g,"'\\''")+"'";
const secretFlags=()=>new Set(OPTS.filter(i=>i.o.secret).flatMap(i=>[i.o.f,...i.o.al]));
const PRIVATE=['--username','--ap-username','--add-headers','--exec','--exec-before-download'];
const attachedLogin=x=>/^-[pu2]./.test(x); /* -pSECRET, -uNAME */
function masked(a){const s=secretFlags();return a.map((x,n)=>{if(attachedLogin(x))return x.slice(0,2)+'••••';const k=x.split('=')[0];if(x.includes('=')&&s.has(k))return k+'=••••';if(s.has(a[n-1]))return '••••';return x});}
function command(mask){
 let a=args();if(mask)a=masked(a);
 const u=urls();return ['yt-dlp',...a,...(u.length?['--',...u]:[])].map(quote).join(' ');
}

const isPrivate=i=>i.o.secret||PRIVATE.includes(i.o.f);
/* everything worth remembering, minus logins and commands */
function snapshot(){
 const s={quality:$('quality').value,playlist:$('playlist').value,folder:$('folder').value,subs:$('subs').value,embed:$('embed').checked,o:{}};
 for(const i of OPTS)if(i.get()&&!isPrivate(i))s.o[i.o.f]=i.get();
 return s;
}
function apply(s){
 $('quality').value=s.quality??'mp4';$('playlist').value=s.playlist??'--no-playlist';$('folder').value=s.folder||'';
 $('subs').value=s.subs||'';$('embed').checked=s.embed!==false;
 for(const i of OPTS)if(!isPrivate(i))i.put((s.o||{})[i.o.f]||'');
}
function update(){
 let total=0;const per=new Map();
 for(const i of OPTS){const on=!!i.get().trim();i.row.classList.toggle('set',on);per.set(i.badge,(per.get(i.badge)||0)+on);total+=on;}
 for(const[b,n]of per)b.textContent=n?n+' set':'';
 $('total').textContent=total?total+' set':'';
 try{$('cmd').textContent=command(true)}catch(e){$('cmd').textContent=e.message}
 $('go').textContent=queue.some(x=>x.state==='running'||x.state==='waiting')?'Add to queue':'Download';
 save('mf',snapshot());
}

function filter(){
 const q=$('search').value.trim().toLowerCase();const open=new Set();
 for(const i of OPTS){const hit=!q||[i.o.f,...i.o.al,i.o.neg||'',i.o.h,i.group].join(' ').toLowerCase().includes(q);i.row.hidden=!hit;if(hit)open.add(i.det);}
 for(const d of new Set(OPTS.map(i=>i.det))){d.hidden=!open.has(d);d.open=!!q&&open.has(d);}
}

let buf=[],timer=null;
let batch={ok:0,bad:0};
let queue=[],nextId=1,maintenance='',preview=null,probeSeq=0;
const probes={};
let lookup=0; /* only the newest preview may update the screen */
const BUILTIN={'Music MP3':{quality:'mp3',playlist:'--no-playlist',o:{'--embed-metadata':'--embed-metadata','--embed-thumbnail':'--embed-thumbnail'}},
 'Lecture 720p with subtitles':{quality:'720',playlist:'--no-playlist',subs:'en.*',embed:true}};
const current=()=>queue.find(x=>x.state==='running');
const say=t=>$('state').textContent=t;
function log(line){buf.push(line);if(!timer)timer=setTimeout(()=>{const l=$('log');l.append(buf.join('\n')+'\n');buf=[];timer=null;
  while(l.textContent.length>200000)l.firstChild.remove();l.scrollTop=l.scrollHeight},80);}
const button=(text,onclick)=>el('button',{className:'small',textContent:text,onclick});

/* ---------- queue ---------- */
const LABEL={waiting:'Waiting',running:'Downloading',done:'Finished',error:'Failed (see Log)',cancel:'Cancelled'};
function render(){
 $('queue').replaceChildren(...(queue.length?queue.map(x=>{
  const acts=[];
  if(x.state==='running')acts.push(button('Cancel',()=>send('cancel')));
  if(x.state==='waiting')acts.push(button('Remove',()=>{queue=queue.filter(y=>y!==x);render()}));
  if(x.state==='error'||x.state==='cancel')acts.push(button('Retry',()=>{Object.assign(x,{state:'waiting',pct:0,info:'',error:'',files:[]});render();pump()}));
  if(x.state!=='running'&&x.state!=='waiting'&&x.files.length)acts.push(button('Show in Finder',()=>send('reveal',x.files.at(-1))));
  x.name=el('div',{className:'name grow',textContent:x.title||x.url||'yt-dlp command'});
  x.sub=el('div',{className:'sub',textContent:x.state==='running'&&x.info?x.info:x.state==='error'&&x.error?x.error:LABEL[x.state]});
  const box=el('div',{className:'item'},el('div',{className:'row'},x.name,...acts),x.sub);
  if(x.state==='running'){x.bar=el('progress',{max:100,value:x.pct});box.append(x.bar);}
  return box;}):[el('div',{className:'sub',textContent:'Nothing queued.'})]));
 $('update').disabled=!!maintenance||!!current();
 update();
}
function pump(){
 if(maintenance||current())return;
 const x=queue.find(y=>y.state==='waiting');if(!x)return;
 x.state='running';render();
 send('run','--newline','--progress','--color=never','--no-quiet','--print','before_dl:MFTITLE %(title)s','--print','after_move:MFFILE %(filepath)s',
  ...x.args,...(x.url?['--',x.url]:[]));
}
const NOURL=/^(-U|--update|--update-to|--version|--help|--rm-cache-dir|--list-extractors|--extractor-descriptions|--list-impersonate-targets|--ap-list-mso|--dump-user-agent|--load-info-json|--batch-file|-a)(=|$)/;
function enqueue(){
 const u=urls();let jobs;
 try{
  const list=u.length?u:[''];
  jobs=list.map(url=>({url,args:args(url)}));
 }catch(e){say(e.message);return}
 if(!u.length&&!jobs[0].args.some(x=>NOURL.test(x))){say('Paste a URL first');return}
 for(const j of jobs)queue.push({id:nextId++,state:'waiting',pct:0,info:'',error:'',files:[],
  title:preview&&preview.url===j.url?preview.title:'',...j});
 say(jobs.length>1?jobs.length+' links added':'');
 $('urls').value='';$('from').value='';$('to').value='';clearPreview();render();pump();
}
function finished(code){
 if(maintenance){const what=maintenance;maintenance='';say(code==='0'?what+' finished':what+' failed (see Log)');send('status');version();render();pump();return}
 const x=current();if(!x)return;
 x.state=code==='0'?'done':code==='cancel'?'cancel':'error';x.pct=code==='0'?100:x.pct;
 if(x.url&&x.files.length)remember(x); /* keep what was saved, even if the run failed part-way */
 if(x.state==='done')batch.ok++;if(x.state==='error')batch.bad++;
 render();pump();
 if(!current()&&!queue.some(y=>y.state==='waiting')){
  const{ok,bad}=batch;batch={ok:0,bad:0};
  if(x.state!=='cancel')send('notify',bad?ok+' finished, '+bad+' failed':x.state==='done'&&ok===1?'Finished: '+(x.title||x.url):ok+' downloads finished');
 }
}
function onLine(line){
 const x=current();
 if(maintenance||!x){log(line);return}
 if(line.startsWith('MFTITLE ')){x.title=line.slice(8);if(x.name)x.name.textContent=x.title;return}
 if(line.startsWith('MFFILE ')){x.files.push(line.slice(7));(x.titles||={})[line.slice(7)]=x.title;return}
 const m=line.match(/^\[download\]\s+([\d.]+)%/);
 if(m){x.pct=+m[1];x.info=line.replace('[download]','').trim();if(x.bar){x.bar.value=x.pct;x.sub.textContent=x.info}return}
 if(line.startsWith('ERROR:'))x.error=line;
 log(line);
}

/* ---------- history ---------- */
function stripSecrets(a){const s=secretFlags();for(const i of OPTS)if(PRIVATE.includes(i.o.f))[i.o.f,...i.o.al].forEach(f=>s.add(f));
 const out=[];for(let n=0;n<a.length;n++){if(attachedLogin(a[n]))continue;const k=a[n].split('=')[0];if(s.has(k)){if(!a[n].includes('='))n++;continue}out.push(a[n])}return out;}
function remember(x){
 const h=load('mfh',[]).filter(e=>!x.files.includes(e.file));
 for(const file of new Set(x.files))h.unshift({title:x.titles[file]||x.url,url:x.url,file,when:Date.now(),args:stripSecrets(x.args)});
 save('mfh',h.slice(0,100));history_();
}
function history_(){
 const h=load('mfh',[]);
 $('hlist').replaceChildren(...(h.length?h.map(e=>el('div',{className:'item row'},
  el('div',{className:'grow',style:'min-width:0'},el('div',{className:'name',textContent:e.title}),el('div',{className:'sub',textContent:new Date(e.when).toLocaleString()})),
  button('Show in Finder',()=>send('reveal',e.file)),
  button('Download again',()=>{queue.push({id:nextId++,state:'waiting',pct:0,info:'',error:'',files:[],url:e.url,title:e.title,args:e.args});render();pump()})
 )):[el('div',{className:'sub',textContent:'No downloads yet.'})]));
}

/* ---------- presets ---------- */
function presetList(select){
 const mine=load('mfp',{});
 $('presets').replaceChildren(new Option('Choose…',''),...Object.keys(BUILTIN).map(n=>new Option(n,'b:'+n)),...Object.keys(mine).map(n=>new Option(n,'u:'+n)));
 $('presets').value=select||'';$('delpreset').disabled=!$('presets').value.startsWith('u:');
}

/* ---------- preview ---------- */
function probe(args,done){const tag='p'+(++probeSeq);probes[tag]={lines:[],done};send('probe',tag,...args);}
function version(){probe(['--version'],(lines,code)=>{if(code==='0')$('ver').textContent='Options generated from yt-dlp '+YTDLP_VERSION+'. Installed: '+lines.at(-1)+'.'});}
function clearPreview(){lookup++;preview=null;$('pv').hidden=true;$('pvstate').textContent='';}
const clock=s=>{s=Math.round(s);const h=Math.floor(s/3600),m=Math.floor(s/60)%60;return(h?h+':'+String(m).padStart(2,'0'):m)+':'+String(s%60).padStart(2,'0')};
const size=b=>b?' (about '+(b>=1e9?(b/1e9).toFixed(1)+' GB':Math.max(1,Math.round(b/1e6))+' MB')+')':'';
function showPreview(url,d){
 preview={url,title:d.title||url};
 const list=d._type==='playlist';
 $('pvtitle').textContent=preview.title;
 $('pvmeta').textContent=list?'Playlist, '+(d.playlist_count||(d.entries||[]).length)+' videos':[d.uploader,d.duration?clock(d.duration):''].filter(Boolean).join(' · ');
 const thumb=d.thumbnail||(d.thumbnails||[]).at(-1)?.url||'';
 $('thumb').hidden=!/^https:/.test(thumb);$('thumb').src=$('thumb').hidden?'':thumb;
 const f=d.formats||[];
 const bytes=x=>x.filesize||x.filesize_approx||(x.tbr&&d.duration?x.tbr*125*d.duration:0);
 const audio=Math.max(0,...f.filter(x=>x.vcodec==='none').map(bytes));
 const by=new Map();
 for(const x of f)if(x.height&&x.vcodec!=='none'){const b=bytes(x)&&bytes(x)+(x.acodec==='none'?audio:0);by.set(x.height,Math.max(by.get(x.height)||0,b));}
 $('pvq').replaceChildren(new Option('Use the Quality setting below',''),...[...by.keys()].sort((a,b)=>b-a).map(h=>new Option(h+'p'+size(by.get(h)),h)),
  ...(f.some(x=>x.acodec&&x.acodec!=='none')?[new Option('Audio only, M4A'+size(audio),'audio')]:[]));
 $('pv').hidden=false;$('pvstate').textContent='';
}
function doPreview(){
 const url=urls()[0];if(!url){$('pvstate').textContent='Paste a URL first';return}
 let a;try{a=args(url)}catch(e){$('pvstate').textContent=e.message;return}
 clearPreview();const mine=lookup;$('pvstate').textContent='Looking up…';
 probe([...a,'-J','--flat-playlist','--no-warnings','--color=never','--',url],(lines,code)=>{
  if(mine!==lookup)return;
  if(urls()[0]!==url){$('pvstate').textContent='';return}
  const json=lines.find(l=>l.startsWith('{'));
  try{showPreview(url,JSON.parse(json))}catch{$('pvstate').textContent=lines.find(l=>l.startsWith('ERROR:'))||'Could not read that link';}
  update();});
}

/* ---------- messages from the app ---------- */
window.onNative=(kind,enc)=>{
 let d;try{d=decodeURIComponent(enc)}catch{d=unescape(enc)}
 const cut=()=>{const n=d.indexOf('|');return[d.slice(0,n),d.slice(n+1)]};
 if(kind==='log')onLine(d);
 else if(kind==='done')finished(d);
 else if(kind==='pline'){const[t,l]=cut();probes[t]?.lines.push(l);}
 else if(kind==='pdone'){const[t,c]=cut();const p=probes[t];delete probes[t];p?.done(p.lines,c);}
 else if(kind==='note')say(d);
 else if(kind==='status'){const[y,f,j]=d.split('|');const miss=[];
  if(y!=='1')miss.push('yt-dlp is required.');
  if(f!=='1')miss.push('ffmpeg is missing: needed to merge video and audio, to clip and to make MP3s.');
  if(j!=='1')miss.push('deno is missing: YouTube downloads need it.');
  $('warn').style.display=miss.length?'block':'none';$('install').hidden=y==='1';
  $('warntext').textContent=miss.join(' ')+(f!=='1'||j!=='1'?' In Terminal run: brew install ffmpeg deno':'');}
 else if(kind==='folder'){$('folder').value=d;update();}
 else if(kind==='pick'){const[n,p]=cut();const i=OPTS[+n];
  i.input.hidden=false;i.input.value=i.o.multi&&i.input.value?i.input.value+'\n'+p:p;update();}
};

/* ---------- start ---------- */
build();
apply(load('mf',{}));$('extra').value='';
document.addEventListener('input',e=>{if(e.target.id==='search')filter();else{if(e.target.id==='urls'&&preview&&urls()[0]!==preview.url)clearPreview();update()}});
document.addEventListener('change',e=>{if(e.target.id!=='presets')update()});
$('go').onclick=enqueue;
$('preview').onclick=doPreview;
$('pvq').onchange=update;
$('stopall').onclick=()=>{queue=queue.filter(x=>x.state!=='waiting');if(current())send('cancel');render()};
$('clearq').onclick=()=>{queue=queue.filter(x=>x.state==='waiting'||x.state==='running');render()};
$('clearh').onclick=()=>{save('mfh',[]);history_()};
$('presets').onchange=()=>{const v=$('presets').value;$('delpreset').disabled=!v.startsWith('u:');if(!v)return;
 const n=v.slice(2);const p=v[0]==='b'?{...BUILTIN[n],folder:$('folder').value}:load('mfp',{})[n];$('extra').value=p.extra||'';apply(p);$('pvq').value='';update();say('Preset applied: '+n)};
$('savepreset').onclick=()=>{const n=$('pname').value.trim();if(!n){say('Type a preset name first');return}
 const m=load('mfp',{});m[n]=snapshot();
 const typed=split($('extra').value),safe=stripSecrets(typed).length===typed.length;
 if(safe)m[n].extra=$('extra').value;
 save('mfp',m);$('pname').value='';presetList('u:'+n);say('Preset saved: '+n+(safe?'':' (without Extra arguments, which hold a login or command)'))};
$('delpreset').onclick=()=>{const v=$('presets').value;if(!v.startsWith('u:'))return;const m=load('mfp',{});delete m[v.slice(2)];save('mfp',m);presetList();say('Preset deleted')};
$('choose').onclick=()=>send('folder');
$('open').onclick=()=>send('open',$('folder').value.trim()||'~/Downloads');
const maintain=(cmd,what)=>{if(maintenance||current())return;maintenance=what;say(what+'…');render();send(cmd)};
$('install').onclick=()=>maintain('install','Install');
$('update').onclick=()=>maintain('update','Update');
$('recheck').onclick=()=>{send('status');version()};
$('reset').onclick=()=>{for(const i of OPTS)i.put('');$('extra').value='';$('search').value='';filter();update()};
$('copy').onclick=()=>{try{send('copy',command(false));say('Command copied')}catch(e){say(e.message)}};
presetList();history_();render();send('status');version();
