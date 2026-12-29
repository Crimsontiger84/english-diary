"""B안 시안(design-b.html)에 월별 현황과 목록 보기를 더해 정식 화면 index.html 을 만든다. (한 번만 쓰는 전환 스크립트)"""
from pathlib import Path

ROOT = Path(__file__).parents[1]
s = (ROOT / "design-b.html").read_text(encoding="utf-8")


def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


r("<title>English Diary · B 단어 사전</title>", "<title>English Diary</title>")
r('<a href="index.html">시안 목록</a>', '<a href="https://crimsontiger84.github.io/">← Brad\'s 서재</a>')
r('노션 읽기 전용 · <span id="sync">', '노션 읽기 전용 · 마지막 동기화 <span id="sync">')
r('<dl id="st"></dl></div>', '<dl id="st"></dl><div class="mb" id="mb" role="group" aria-label="월별 일기 수, 누르면 그 달만 보기"></div></div>')
r('<select id="sort"', '<div class="view" role="group" aria-label="보기 방식"><button type="button" data-v="card">카드</button><button type="button" data-v="list">목록</button></div><select id="sort"')
r(".top small{", """.mb{display:grid;grid-template-columns:repeat(12,1fr);gap:4px;margin-top:22px}
.mb button{border:0;background:none;padding:0;height:104px;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;font-size:13px;line-height:1.5}
.mb i{width:100%;height:var(--h);background:var(--ink)}.mb span{padding-top:3px;width:100%;text-align:center;border-top:1px solid}.mb b{font-weight:600}.mb button:disabled{opacity:.5}
.mb button:hover:enabled i,.mb button[aria-pressed=true] i{background:var(--pen)}.mb button[aria-pressed=true] span{font-weight:800}
.view{display:flex;border:1px solid}.view button{min-height:42px;border:0;background:#fff;padding:0 14px;font-size:15px}.view button[aria-pressed=true]{background:var(--ink);color:#fff}
.rows{border-bottom:1px solid}.row{position:relative;display:grid;grid-template-columns:6.6em minmax(0,1.1fr) minmax(0,1.2fr) minmax(0,2fr);gap:6px 24px;padding-block:15px;align-items:baseline;border-top:1px solid #cfcfcf}.row:first-child{border-top:0}.row:hover{background:#fffbd9}
.row time{font-size:14px;color:var(--sub)}.row h3{font:400 22px/1.2 var(--serif)}.row .m{font-size:15px;font-weight:600}.row .q{font:400 16px/1.5 var(--serif)}
.row .open{all:unset;cursor:pointer}.row .open::after{content:"";position:absolute;inset:0}.row .open:focus-visible::after{outline:3px solid var(--focus);outline-offset:-3px}
.top small{""")
r("border-right:0;white-space:nowrap}", "border-right:1px solid;align-self:stretch;display:flex;align-items:center;white-space:nowrap}")
r(".card{min-height:0}}", ".card{min-height:0}.row{grid-template-columns:1fr auto}.row h3{grid-column:1;grid-row:1}.row time{grid-column:2;grid-row:1}.row .m,.row .q{grid-column:1/-1}.row .m:empty{display:none}.mb button{height:88px}}")
r("{const L=ENTRIES[0];", """{const L=ENTRIES[0],mx=Math.max(...byMonth);let view='card';try{view=localStorage.edView||view}catch{}
$('#mb').innerHTML=byMonth.map((n,i)=>`<button type="button" ${n?`data-month="${i+1}"`:'disabled'} aria-label="${i+1}월 ${n}편" style="--h:${Math.round(n/mx*50)}px"><b>${n||''}</b><i></i><span>${i+1}</span></button>`).join('');
$('#mb').addEventListener('click',ev=>{const b=ev.target.closest('[data-month]');if(b&&+b.dataset.month===state.month){ev.stopPropagation();state.month=0;render()}});
$$('[data-v]').forEach(b=>b.onclick=()=>{view=b.dataset.v;try{localStorage.edView=view}catch{}render()});
""")
r("start({list:l=>`<div class=\"g\">${l.map(card).join('')}</div>`,after(){", """const row=e=>`<article class="row pad"><time datetime="${e.date}">${day(e)}</time><h3 lang="en"><button class="open" type="button" data-open="${e.id}">${esc(e.word)}</button></h3><p class="m">${esc(e.mean)}</p><p class="q" lang="en">${e.ex||e.exprh}</p></article>`;
start({list:l=>view==='card'?`<div class="g">${l.map(card).join('')}</div>`:`<div class="rows">${l.map(row).join('')}</div>`,after(){$$('[data-v]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===view));""")
(ROOT / "index.html").write_text(s, encoding="utf-8")
print("index.html 생성")
