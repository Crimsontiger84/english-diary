/* 세 시안이 함께 쓰는 동작: 데이터, 필터, 검색, 상세 열기/닫기, 이전/다음 */
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ENTRIES = window.DIARY.entries.map(e => {
  const [y, m, d] = e.date.split('-').map(Number), wd = new Date(y, m - 1, d).getDay();
  return {...e, y, m, d, wd, text: [e.title, e.word, e.mean, e.expr, e.ex, e.date, ...e.secs.map(s => s.h)].join(' ').replace(/<[^>]+>/g, ' ').toLowerCase()};
});
const WD = '일월화수목금토';
const day = e => `${e.m}월 ${e.d}일 (${WD[e.wd]})`;
const LABEL = {ko: '한국어로 먼저 쓴 글', me: '내가 쓴 영어', fix: '교정한 문장', natural: '더 자연스러운 표현', notes: '수정 포인트와 메모', word: '오늘의 단어', etc: '메모'};
const byMonth = Array.from({length: 12}, (_, i) => ENTRIES.filter(e => e.m === i + 1).length);
const uniqWords = new Set(ENTRIES.map(e => e.word.toLowerCase())).size;
const sec = (e, k) => e.secs.filter(s => s.k === k).map(s => s.h).join('');
const firstLine = h => { const t = h.replace(/<\/?(b|i|u|s|code)>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim(), m = t.match(/^.{25,}?[.!?](?=\s|$)/); return m ? m[0] : t; };
const notion = e => `<a href="${esc(e.url)}" target="_blank" rel="noopener">노션 원본 열기</a>`;
const block = (s, cls = '') => `<section class="sec ${s.k} ${cls}"><h3>${LABEL[s.k]}</h3><div class="prose">${s.h}</div></section>`;

const state = {month: 0, letter: '', q: '', sort: 'new'};
let shown = ENTRIES, cur = null, pushed = false, opts = {};

function filtered() {
  const q = state.q.trim().toLowerCase().replace(/'/g, '’');
  const r = ENTRIES.filter(e => (!state.month || e.m === state.month) && (!state.letter || letterOf(e) === state.letter)
    && (!q || e.text.replace(/'/g, '’').includes(q)));
  const s = {new: (a, b) => b.date.localeCompare(a.date), old: (a, b) => a.date.localeCompare(b.date), word: (a, b) => key(a).localeCompare(key(b))}[state.sort];
  return r.sort(s);
}
const key = e => e.word.toLowerCase().replace(/^(be|to) (?=\w)/, '').replace(/[^a-z ]/g, '');
const letterOf = e => key(e)[0].toUpperCase();

function render() {
  shown = filtered();
  $('#list').innerHTML = shown.length ? opts.list(shown) : `<div class="empty"><p>조건에 맞는 일기가 없습니다.</p><button type="button" data-reset>전체 일기 보기</button></div>`;
  $('#count').textContent = `${shown.length}편`;
  $$('[data-month]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.month === state.month));
  $$('[data-letter]').forEach(b => b.setAttribute('aria-pressed', b.dataset.letter === state.letter));
  opts.after?.();
}
const monthButtons = () => `<button type="button" data-month="0">전체 <i>${ENTRIES.length}</i></button>` +
  byMonth.map((n, i) => n ? `<button type="button" data-month="${i + 1}">${i + 1}월 <i>${n}</i></button>` : '').reverse().join('');

function show(id, fromHistory) {
  const e = ENTRIES.find(x => x.id === id); if (!e) return;
  const dlg = $('#reader'), wasOpen = dlg.open; cur = e;
  if (!shown.includes(e)) { Object.assign(state, {month: 0, letter: '', q: ''}); if ($('#q')) $('#q').value = ''; render(); }
  $('#rbody').innerHTML = opts.detail(e); $('#rbody').scrollTop = 0;
  const i = shown.indexOf(e);
  $('#pos').textContent = `${i + 1} / ${shown.length}`;
  $('#prev').disabled = i <= 0; $('#next').disabled = i >= shown.length - 1;
  if (!wasOpen) dlg.showModal();
  if (!fromHistory) { if (wasOpen) history.replaceState(history.state, '', '#' + id); else { history.pushState({r: 1}, '', '#' + id); pushed = true; } }
}
function step(n) { const e = shown[shown.indexOf(cur) + n]; if (e) show(e.id); }

function start(o) {
  opts = o;
  if ($('#months')) $('#months').innerHTML = monthButtons();
  document.addEventListener('click', ev => {
    const t = ev.target.closest('[data-open],[data-month],[data-letter],[data-reset],[data-close]'); if (!t) return;
    if (t.dataset.open) show(t.dataset.open);
    else if ('month' in t.dataset) { state.month = +t.dataset.month; render(); }
    else if ('letter' in t.dataset) { state.letter = state.letter === t.dataset.letter ? '' : t.dataset.letter; render(); }
    else if ('reset' in t.dataset) { Object.assign(state, {month: 0, letter: '', q: ''}); $('#q').value = ''; render(); }
    else $('#reader').close();
  });
  $('#q').addEventListener('input', ev => { state.q = ev.target.value; render(); });
  $('#sort').addEventListener('change', ev => { state.sort = ev.target.value; render(); });
  $('#prev').onclick = () => step(-1); $('#next').onclick = () => step(1);
  const dlg = $('#reader');
  dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close(); });
  dlg.addEventListener('keydown', ev => { if (ev.key === 'ArrowLeft') step(-1); if (ev.key === 'ArrowRight') step(1); });
  dlg.addEventListener('close', () => { if (pushed) { pushed = false; history.back(); } else if (location.hash) history.replaceState(null, '', location.pathname + location.search); });
  addEventListener('popstate', () => { const id = location.hash.slice(1); if (id) show(id, true); else if (dlg.open) { pushed = false; dlg.close(); } });
  render();
  if (location.hash.length > 1) show(location.hash.slice(1), true);
}
