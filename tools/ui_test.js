// 브라우저 콘솔/자동화에서 실행하는 동작 점검. 실패 목록을 돌려준다.
(async () => {
  const N = ENTRIES.length, bad = [], ok = (c, m) => { if (!c) bad.push(m); }, w = ms => new Promise(r => setTimeout(r, ms));
  const wide = t => { const o = document.documentElement; ok(o.scrollWidth <= innerWidth, `${t}: 가로 넘침 ${o.scrollWidth}>${innerWidth}`); };
  const cards = () => $$('#list [data-open]').length, dlg = $('#reader');
  ok(cards() === N, '카드 수 ' + cards()); wide('목록');
  for (const e of ENTRIES) { show(e.id); const b = $('#rbody'); ok(b.scrollWidth <= b.clientWidth + 1, '상세 넘침 ' + e.date); ok(b.textContent.includes(e.word) && b.textContent.length > 300, '상세 내용 ' + e.date); ok(!/undefined|null|&lt;|<\/?b>/.test(b.textContent), '깨진 글자 ' + e.date); }
  ok($('#next').disabled && $('#pos').textContent === `${N} / ${N}`, '마지막 위치'); $('#prev').click(); ok($('#pos').textContent === `${N - 1} / ${N}`, '이전 버튼');
  dlg.close(); await w(200); ok(!location.hash, '닫은 뒤 주소'); 
  $('#list [data-open]').click(); ok(dlg.open && location.hash, '카드 클릭'); history.back(); await w(300); ok(!dlg.open, '뒤로가기로 닫기');
  $('#q').value = 'golf'; $('#q').dispatchEvent(new Event('input')); const n = cards(); ok(n > 0 && n < N, '검색 ' + n);
  $('#q').value = 'zzzz'; $('#q').dispatchEvent(new Event('input')); ok($('.empty'), '빈 화면'); $('[data-reset]').click(); ok(cards() === N, '초기화');
  if ($('[data-month="11"]')) { $('[data-month="11"]').click(); ok(cards() === byMonth[10], '11월 ' + cards()); state.month = 0; render(); }
  if ($('[data-letter="T"]')) { $('[data-letter="T"]').click(); ok(shown.every(e => letterOf(e) === 'T'), '글자 필터'); $('[data-letter="T"]').click(); }
  if ($('[data-v="table"]')) { $('[data-v="table"]').click(); ok(cards() === N, '표'); wide('표'); $('[data-v="card"]').click(); }
  if ($('[data-v="list"]')) { $('[data-v="list"]').click(); ok(cards() === N, '목록 보기 ' + cards()); wide('목록 보기'); $('[data-v="card"]').click();
    const nov = $('#mb [data-month="11"]'); nov.click(); ok(cards() === byMonth[10], '막대 필터'); nov.click(); ok(cards() === N, '막대 해제'); }
  return {page: document.title, width: innerWidth, golf: n, fail: bad};
})()
