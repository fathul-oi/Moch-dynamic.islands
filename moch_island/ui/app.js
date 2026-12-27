const $ = s => document.querySelector(s), island = $('#island');
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const P = {  // thin line icons
  home:'M3 11 12 4l9 7M5 10v10h14V10', music:'M9 18V5l11-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M20 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  vol:'M4 9h4l5-4v14l-5-4H4zM17 8a6 6 0 0 1 0 8', wave:'M2 12q2.500-8 5 0t5 0 5 0 5 0', timer:'M12 8v5l3 2M9 2h6M20 13a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  drop:'M12 3s7 7 7 11a7 7 0 0 1-14 0c0-4 7-11 7-11z', moon:'M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10z', file:'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2M20 14v6h-6',
  stats:'M3 4h18v12H3zM8 21h8M12 16v5', gear:'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
  snip:'M7 3v14h14M3 7h14v14', check:'M5 13l4 4 10-10', bell:'M6 16V10a6 6 0 0 1 12 0v6l2 2H4zM10 21h4', move:'M12 7v8M5 9l7 2 7-2M8 21l4-6 4 6M12 3v1',
  prev:'M17 6 8 12l9 6zM6 6v12', next:'M7 6l9 6-9 6zM18 6v12', play:'M8 5l11 7-11 7z', pause:'M8 5v14M16 5v14'};
const icon = n => `<svg class="i" viewBox="0 0 24 24"><path d="${P[n]}"/></svg>`;
const btn = (a, v, html, cls = 'ghost') => `<button class="${cls}" data-a="${a}" data-v="${v}">${html}</button>`;
const TABS = {home:'Home', music:'Music', vol:'Audio', wave:'Visualizer', timer:'Pomodoro', drop:'Minum & Gerak', moon:'Jadwal Sholat', file:'File Drop', stats:'Screen Time', gear:'Pengaturan'};
let B, S, tab = 'home', open = false, lyrics = false, art = '', last = '', box = '', hoverT, drag = 0, sent = 0, pending, clicks = [], mood = ['', 0], active = Date.now();

const moch = (cls = '') => `<svg class="m ${cls}" viewBox="0 0 100 100"><g class="body">
<path class="st" d="M20 60 4 34M80 60 96 34" stroke="#3159c4" stroke-width="10" stroke-linecap="round" display="none"/>
<ellipse cx="34" cy="86" rx="11" ry="7" fill="#1d3688"/><ellipse cx="66" cy="86" rx="11" ry="7" fill="#1d3688"/>
<path d="M50 22C78 22 92 48 92 68S76 86 50 86 8 88 8 68 22 22 50 22" fill="#3159c4"/>
<ellipse cx="27" cy="43" rx="10" ry="6" transform="rotate(-32 27 43)" fill="#a9c2ff" opacity=".8"/>
<g class="leaf"><path d="M50 23V10" stroke="#5f9f3a" stroke-width="3"/><path d="M50 11Q35-2 31 12Q42 18 50 11Q60-1 69 9Q60 19 50 11" fill="#86c64f"/></g>
<g fill="#ff7d9e" opacity=".65" class="cheek"><ellipse cx="28" cy="65" rx="7" ry="4"/><ellipse cx="72" cy="65" rx="7" ry="4"/></g>
<g class="eyes" fill="#0d1330"><ellipse cx="38" cy="56" rx="5" ry="6"/><ellipse cx="62" cy="56" rx="5" ry="6"/></g>
<path class="shut" d="M32 56q6 5 12 0M56 56q6 5 12 0" fill="none" stroke="#0d1330" stroke-width="3" stroke-linecap="round"/>
<path class="mouth" fill="none" stroke="#0d1330" stroke-width="3" stroke-linecap="round"/>
<g class="x an"><path d="M30 44 45 50M70 44 55 50" stroke="#0d1330" stroke-width="4"/><g class="puff" fill="#dfe4f5"><circle cx="88" cy="24" r="7"/><circle cx="96" cy="14" r="4"/></g></g>
<g class="x hp"><path d="M14 58C10 8 90 8 86 58" fill="none" stroke="#f7b6d2" stroke-width="6"/><rect x="5" y="49" width="13" height="23" rx="6" fill="#f7b6d2"/><rect x="82" y="49" width="13" height="23" rx="6" fill="#f7b6d2"/></g>
<g class="x zz" fill="#bed2ff" font-weight="700"><text x="78" y="28">z</text><text x="90" y="15" font-size="12">z</text></g>
<g class="x gl"><path d="M39 70h22l-3 24H42z" fill="#fff5" stroke="#fff"/><path d="M41 79h18l-2 13H43z" fill="#8fd8ff"/></g>
<path class="x mo" d="M88 6a13 13 0 1 0 10 20 11 11 0 0 1-10-20z" fill="#ffd97a"/></g></svg>`;

const slider = (k, label, min) => `<label>${label}<input type="range" data-sl="${k}" min="${min}" max="100"></label>`;
const GROUPS = {
  'Tampilan & Tema': [['mode', 'Mode tampilan', ['bubble', 'capsule', 'notch']], ['theme', 'Tema', ['glass', 'dark']], ['opacity', 'Opasitas'], ['autohide', 'Sembunyi otomatis'], ['autohide_delay', 'Jeda sembunyi (detik)'], ['sleepy_after', 'Moch mengantuk setelah (detik)']],
  'Audio & Kecerahan': [['lyrics', 'Tampilkan lirik']],
  'Snipping Tool & Shortcut': [['shortcut', 'Shortcut tangkap layar'], ['audio_mode', 'Audio rekaman', ['mute', 'system', 'both']], ['capture_pictures', 'Folder gambar'], ['capture_videos', 'Folder video']],
  'Pengingat': [['prayer', 'Waktu sholat'], ['city', 'Kota'], ['country', 'Negara'], ['method', 'Metode (20 = Kemenag)'], ['wellness', 'Minum & gerak'], ['water_min', 'Minum tiap (menit)'], ['move_min', 'Gerak tiap (menit)']],
  'File Drop': [['drop_dir', 'Folder tujuan'], ['drop_port', 'Port (0 = acak)']],
  'Sistem': [['notifications', 'Notifikasi desktop']]};
const send = (a, v = '') => B.act(a, String(v));
const bars = (cls = '') => `<div class="viz ${cls}">${'<i></i>'.repeat(12)}</div>`;
const card = (label, value, sub = '') => `<div class="card"><small>${label}</small><h1>${value}</h1><small>${sub}</small></div>`;
const slot = k => `<span data-t="${k}"></span>`;
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const hm = s => `${Math.floor(s / 3600)} j ${Math.floor(s / 60) % 60} m`;

function updateCard() {
  const u = S.update, c = S.cfg, busy = ['checking', 'updating'].includes(u.status);
  return `<div class="card group"><b>Pembaruan</b><div class="dim">v${esc(S.version)} · ${esc(u.message)}</div>${u.notes ? `<pre>${esc(u.notes)}</pre>` : ''}
    <label>GitHub Repo<input data-k="github_repo" placeholder="username/moch-island" value="${esc(c.github_repo)}"></label>
    <label>Cek pembaruan otomatis<input type="checkbox" data-k="auto_check_updates" ${c.auto_check_updates ? 'checked' : ''}></label>
    <div class="row">${busy ? '<span class="dim">Mohon tunggu…</span>' : u.status == 'done' ? btn('restart', '', 'Restart Sekarang', 'chip') : btn('check', '', 'Cek Pembaruan') + (u.can ? btn('upgrade', '', 'Perbarui Sekarang', 'chip') : '')}</div></div>`;
}

function views() {
  const c = S.cfg, m = S.media, st = S.stats;
  const cover = `<div class="cover" style="${art ? `background-image:url(data:image/*;base64,${art})` : ''}"></div>`;
  const toggle = (k, label) => `<label>${label}<input type="checkbox" data-k="${k}" ${c[k] ? 'checked' : ''}></label>`;
  return {
    home: () => `<div class="bento">${card('Sekarang', slot('time'), slot('date'))}<div class="card row">${moch('lg')}<div><b>Halo!</b><br><small>Moch siap menemani</small></div></div>${card('Volume', esc(S.sys.vol?.replace('Volume ', '') ?? '-'))}${card('Daya', esc(S.sys.bat ?? 'Adaptor'), esc(S.sys.bright ?? ''))}</div>`,
    music: () => !m ? '<div class="card">Belum ada media yang diputar.</div>' : `<div class="music-view">${cover}<div class="grow"><div class="row between"><b>${esc(m.title)}</b>${bars()}</div><small>${esc(m.artist)}</small>
      ${lyrics ? (m.lines.length ? m.lines.map((l, i) => `<div class="${i == 2 ? '' : 'dim'}">${esc(l) || '·'}</div>`).join('') : '<div class="dim">Lirik tidak ditemukan</div>')
        : `<div class="track"><i></i></div><div class="row between dim">${slot('pos')}${slot('left')}</div><div class="dim">${esc(m.lines[2]) || '&nbsp;'}</div>`}
      <div class="row" style="justify-content:space-around;margin-top:14px">${btn('media', 'previous', icon('prev'), '')}${btn('media', 'play-pause', icon(S.playing ? 'pause' : 'play'), '')}${btn('media', 'next', icon('next'), '')}</div></div></div>`,
    vol: () => `<div class="card">${slider('vol', 'Volume ' + slot('vol'), 0)}${slider('bright', 'Kecerahan ' + slot('bright'), 15)}</div>`,
    wave: () => `<div class="card">${bars('big')}</div>`,
    timer: () => `<div class="card"><small>Sesi fokus</small><h1 style="font-size:64px">${slot('pomo')}</h1><div class="row">${[5, 25, 50].map(n => btn('pomo', n, n + ' menit')).join('')}${btn('pomo', 0, 'Stop')}</div></div>`,
    drop: () => `<div class="bento">${card('Minum berikutnya', slot('water'))}${card('Gerak berikutnya', slot('move'))}<div class="card">${toggle('wellness', 'Pengingat aktif')}</div><div class="card">${btn('reset', '', 'Sudah, ulangi timer', 'chip')}</div></div>`,
    moon: () => `<div class="bento" style="grid-template-columns:repeat(3,1fr)">${Object.entries(S.prayers).map(([n, t]) => card(n, esc(t))).join('')}<div class="card">${toggle('prayer', 'Aktif')}<small>${c.city ? esc(c.city) : 'Isi kota di Pengaturan'}</small></div></div>`,
    file: () => S.drop ? `<div class="row" style="gap:18px"><div class="qr">${S.drop}</div><div><b>Pindai dengan HP</b><br><small>Wi-Fi yang sama</small><br><small>${esc(S.url)}</small><br><br>${btn('folder', '', 'Buka folder', 'chip')} ${btn('stop', '', 'Matikan')}</div></div>`
      : `<div class="card"><b>Kirim file dari HP</b><br><small>Server lokal mati otomatis setelah 5 menit.</small><br><br>${btn('drop', '', 'Tampilkan QR', 'chip')} ${btn('folder', '', 'Buka folder')}</div>`,
    stats: () => `<div class="bento">${card('Hari ini', hm(st.today))}${card('Paling sering', esc(st.top[0]), hm(st.top[1]))}${card('Rata-rata 7 hari', hm(st.avg))}${card('Jam tersibuk', st.peak == '-' ? '-' : String(st.peak).padStart(2, '0') + '.00')}</div>`,
    gear: () => `<div data-rev="${S.rev}">${Object.entries(GROUPS).map(([title, rows]) => `<div class="card group"><b>${title}</b>${title == 'Audio & Kecerahan' ? slider('vol', 'Volume', 0) + slider('bright', 'Kecerahan', 15) : ''}${rows.map(([k, label, opts]) =>
      typeof c[k] == 'boolean' ? toggle(k, label) : `<label>${label}${opts ? `<select data-k="${k}">${opts.map(o => `<option ${o == c[k] ? 'selected' : ''}>${o}</option>`).join('')}</select>` : `<input data-k="${k}" value="${esc(c[k])}">`}</label>`).join('')}</div>`).join('')}${updateCard()}${btn('quit', '', 'Keluar dari Moch Island')}</div>`,
  }[tab]();
}

function render() {
  if (!S) return;
  const t = S.toast, m = S.media;
  const view = open ? 'panel' : t ? 'toast' : S.playing || S.pomo ? 'music' : 'idle';
  const html = open ? `<div class="${tab == 'music' ? 'glow' : ''}"><header><nav>${Object.keys(TABS).slice(0, 9).map(k => btn('tab', k, icon(k), k == tab ? 'on' : '')).join('')}</nav><small class="grow">${TABS[tab]}</small>${tab == 'music' ? btn('lyrics', '', 'Lyrics', 'chip') : ''}${btn('snip', '', icon('snip'), 'badge')}${btn('tab', 'gear', icon('gear'), 'badge')}<span class="dim">⠿</span></header><main>${views()}</main></div>`
    : t ? `<div class="row pill">${moch()}<div class="grow"><b>${esc(t.title)}</b><br><small>${esc(t.sub)}</small></div>${t.folder ? btn('folder', t.folder, 'Buka folder', 'chip') : t.item ? btn('snooze', '', 'Tunda') + btn('done', '', icon('check'), 'badge') : `<span class="row badge" style="justify-content:center">${icon(t.icon)}</span>`}</div>`
    : view == 'music' ? `<div class="row pill">${moch()}<div class="grow"><b>${esc(S.playing ? m?.title : 'Fokus')}</b></div>${S.playing ? bars() : slot('pomo')}</div>`
    : `<div class="row pill">${moch()}${S.cfg.mode == 'bubble' ? '' : `<b style="margin-right:14px">${slot('time')}</b>`}</div>`;
  const rec = S.rec != null;
  const shown = rec ? `<div class="row pill">${moch()}<div class="grow"><span class="dot">●</span> <b>${slot('rec')}</b></div>${btn('rec_stop', '', 'Stop', 'chip')}</div>` : html;
  island.className = `${S.cfg.mode} ${S.cfg.theme} ${rec ? 'music' : view}`;
  island.style.opacity = S.cfg.opacity;
  if (shown != last) island.innerHTML = last = shown;
  const now = new Date(), vals = {
    time: now.toLocaleTimeString('id-ID', {hour: '2-digit', minute: '2-digit'}),
    date: now.toLocaleDateString('id-ID', {weekday: 'long', day: 'numeric', month: 'long'}),
    pos: m && clock(m.pos), left: m && '-' + clock(Math.max(m.len - m.pos, 0)),
    pomo: clock(S.pomo), water: clock(S.next.water), move: clock(S.next.move), vol: S.sys.vol?.replace('Volume ', '') ?? '-', bright: S.bright + '%', rec: rec && clock(S.rec)};
  island.querySelectorAll('[data-t]').forEach(e => e.textContent = vals[e.dataset.t]);
  const fill = $('.track i'), values = {vol: parseInt(vals.vol) || 0, bright: S.bright};
  if (fill && m?.len) fill.style.width = Math.min(m.pos / m.len * 100, 100) + '%';
  if (Date.now() > drag) island.querySelectorAll('[data-sl]').forEach(e => e.value = values[e.dataset.sl]);
  island.querySelectorAll('.viz i').forEach((e, i) => e.style.height = `${3 + S.bands[i % 12] * (e.parentNode.classList.contains('big') ? 160 : 18)}px`);
}

function accent(data) {  // dominant cover colour, weighted by saturation
  document.body.style.setProperty('--a', '#7fa4f5');
  if (!data) return;
  const img = new Image();
  img.onload = () => {
    const ctx = Object.assign(document.createElement('canvas'), {width: 16, height: 16}).getContext('2d');
    ctx.drawImage(img, 0, 0, 16, 16);
    const d = ctx.getImageData(0, 0, 16, 16).data, sum = [0, 0, 0];
    let total = 0;
    for (let i = 0; i < d.length; i += 4) {
      const w = Math.max(d[i], d[i+1], d[i+2]) - Math.min(d[i], d[i+1], d[i+2]) + 1;
      sum.forEach((_, j) => sum[j] += d[i+j] * w);
      total += w;
    }
    document.body.style.setProperty('--a', `rgb(${sum.map(v => Math.min(v / total + 40, 255) | 0)})`);
  };
  img.src = 'data:image/*;base64,' + data;
}

function animate(ms) {
  requestAnimationFrame(animate);
  if (!S) return;
  const t = ms / 1000, now = Date.now(), hour = new Date().getHours();
  const state = now < mood[1] ? mood[0] : S.toast ? S.toast.face : S.playing ? 'music'
    : now - active > S.cfg.sleepy_after * 1000 || hour >= 23 || hour < 4 ? 'sleepy' : 'idle';
  const speed = state == 'music' ? 7.5 : state == 'sleepy' ? 1.4 : 2.4;
  const hop = ['notify', 'happy', 'music'].includes(state) ? -Math.abs(Math.sin(t * speed)) * 5 : 0;
  const shake = state == 'angry' ? Math.sin(t * 55) * 2.5 : 0, k = Math.sin(t * speed) * .035;
  const blink = ['sleepy', 'happy', 'prayer'].includes(state) || t % 4 < .14;
  document.querySelectorAll('.m').forEach(el => {
    el.dataset.s = state;
    const q = s => el.querySelector(s), r = el.getBoundingClientRect();
    const dx = S.mouse[0] - r.x - r.width / 2, dy = S.mouse[1] - r.y - r.height / 2, d = Math.max(Math.hypot(dx, dy), 60);
    q('.body').setAttribute('transform', `translate(${50 + shake} ${92 + hop}) scale(${1 + k} ${1 - k}) translate(-50 -92)`);
    q('.leaf').setAttribute('transform', `rotate(${Math.sin(t * 2) * 8} 50 23)`);
    q('.eyes').setAttribute('transform', `translate(${dx / d * 3} ${dy / d * 3})`);
    q('.eyes').style.display = blink ? 'none' : '';
    q('.shut').style.display = blink ? '' : 'none';
    q('.cheek').style.opacity = state == 'angry' ? 1 : .65;
    q('.mouth').setAttribute('d', state == 'angry' ? 'M42 72q8-7 16 0' : state == 'notify' ? 'M47 68a3 4 0 1 0 6 0a3 4 0 1 0-6 0' : 'M43 67q7 7 14 0');
  });
  // peek mode, then report the visible area as the window's input mask
  const hide = S.cfg.autohide && !open && S.rec == null && !S.toast && now - active > S.cfg.autohide_delay * 1000;
  island.style.top = hide ? `${6 - island.offsetHeight}px` : S.cfg.mode == 'notch' ? '0px' : '8px';
  const r = island.getBoundingClientRect();
  const next = [r.x - 2, 0, r.width + 4, Math.max(r.bottom + 2, 7)].map(Math.round);
  if (String(next) != box) { box = String(next); B.shape(...next); }
}

island.onmouseover = e => {  // slower over the mascot so it can be poked
  active = Date.now(); clearTimeout(hoverT);
  if (!open && !S?.toast?.item && !S?.toast?.folder && S?.rec == null) hoverT = setTimeout(() => { open = true; render(); }, e.target.closest('.m') ? 900 : 250);
};
island.onmousemove = () => active = Date.now();
island.onmouseleave = () => { clearTimeout(hoverT); hoverT = setTimeout(() => { open = false; document.activeElement.blur(); send('keyboard', 0); render(); }, 600); };
island.onclick = e => {
  const el = e.target.closest('[data-a]');
  if (e.target.closest('.m')) {
    clearTimeout(hoverT);
    clicks = clicks.filter(c => Date.now() - c < 2000).concat(Date.now());
    if (Date.now() < mood[1] && mood[0] == 'angry') return;
    mood = clicks.length >= 4 ? ['angry', Date.now() + 6000] : ['happy', Date.now() + 1200];
  } else if (el) {
    const {a, v} = el.dataset;
    if (a == 'tab') { send('keyboard', 0); tab = v; } else if (a == 'lyrics') lyrics = !lyrics; else send(a, v);
    render();
  }
};
island.addEventListener('change', e => {
  if (e.target.dataset.k) {
    const i = e.target;
    send('set', JSON.stringify({[i.dataset.k]: i.type == 'checkbox' ? i.checked : i.value}));
  }
});
island.addEventListener('input', e => {  // 60 ms throttle, last value always sent
  const {sl} = e.target.dataset;
  if (!sl) return;
  drag = Date.now() + 1200;
  clearTimeout(pending);
  const go = () => { sent = Date.now(); send(sl, e.target.value); };
  if (Date.now() - sent > 60) go(); else pending = setTimeout(go, 60);
});
island.addEventListener('focusin', e => { if (e.target.matches('input:not([type])')) send('keyboard', 1); });
island.addEventListener('focusout', () => send('keyboard', 0));

new QWebChannel(qt.webChannelTransport, channel => {
  B = channel.objects.bridge;
  B.state.connect(json => {
    S = JSON.parse(json);
    if ('art' in S && S.art != art) accent(art = S.art);
    render();
  });
  requestAnimationFrame(animate);
});
