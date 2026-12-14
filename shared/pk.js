/* Shared page helpers. Text from files is only ever set with textContent. */
(() => {
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const post = (...a) => { const h = window.webkit?.messageHandlers?.app; if (h) h.postMessage(a.map(String)); };
const jobs = {};
let nextId = 0;
function start(send, onLine) {
  const id = ++nextId;
  const promise = new Promise(resolve => { jobs[id] = { onLine, resolve }; });
  send(id);
  promise.id = id;
  return promise;
}
window.PK = {
  $, el,
  native(kind, enc) {
    let d; try { d = decodeURIComponent(enc); } catch { d = unescape(enc); }
    const n = d.indexOf('|'), id = d.slice(0, n), text = d.slice(n + 1), job = jobs[id];
    if (!job) return;
    if (kind === 'line') job.onLine(text);
    else { delete jobs[id]; job.resolve(+text); }
  },
  /* run a backend action; onEvent gets each JSON event */
  call(action, payload = {}, onEvent = () => {}) {
    let error = '';
    const run = start(id => post('run', id, action, JSON.stringify(payload)), line => {
      let ev; try { ev = JSON.parse(line); } catch { ev = { type: 'log', text: line }; }
      if (ev.type === 'error') error = ev.text;
      onEvent(ev);
    });
    const done = run.then(code => ({ code, error: code ? error || 'Stopped' : '' }));
    done.id = run.id;
    return done;
  },
  cancel: id => post('cancel', id),
  /* kind: 'files' or 'dir'; resolves to a list of paths, empty if cancelled */
  pick(kind) {
    const paths = [];
    return start(id => post('pick', id, kind), l => paths.push(l)).then(() => paths);
  },
  reveal: p => post('reveal', p),
  copy: t => post('copy', t),
  notify: t => post('notify', t),
  size(b) { const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0; while (b >= 1000 && i < 4) { b /= 1000; i++; } return (i && b < 10 ? b.toFixed(1) : Math.round(b)) + ' ' + u[i]; },
  name: p => p.split('/').pop(),
  status(text, bad) { const s = $('status'); s.textContent = text; s.classList.toggle('bad', !!bad); },
  /* a button that must be clicked twice */
  confirm(button, ask, action) {
    const label = button.textContent; let armed = 0;
    button.onclick = () => {
      if (armed) { clearTimeout(armed); armed = 0; button.textContent = label; button.classList.remove('armed'); action(); return; }
      button.textContent = ask(); button.classList.add('armed');
      armed = setTimeout(() => { armed = 0; button.textContent = label; button.classList.remove('armed'); }, 4000);
    };
  },
  /* a removable list of chosen files */
  fileList(button, list, onChange = () => {}) {
    const paths = [];
    const draw = () => {
      list.replaceChildren(...paths.map((p, i) => el('div', { className: 'item row' },
        el('span', { className: 'grow path', textContent: p }),
        el('button', { textContent: '↑', title: 'Move up', disabled: !i, onclick: () => { paths.splice(i - 1, 0, ...paths.splice(i, 1)); draw(); } }),
        el('button', { textContent: 'Remove', onclick: () => { paths.splice(i, 1); draw(); } }))));
      onChange(paths);
    };
    button.onclick = async () => { for (const p of await window.PK.pick('files')) if (!paths.includes(p)) paths.push(p); draw(); };
    draw();
    return { paths, clear() { paths.length = 0; draw(); } };
  },
};
})();
