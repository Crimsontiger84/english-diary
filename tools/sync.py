"""노션 English Diary -> 로컬 페이지 동기화 (노션은 읽기만 함)

Claude 가 노션 커넥터로 조회하면 그 결과가 이 PC의 세션 기록에 남는다. 이 스크립트는 그 기록에서 원문을 그대로 읽어
data/raw_pages.json, data/diary.js 를 갱신한다. (AI가 본문을 옮겨 적지 않으므로 내용이 바뀌지 않는다)

  python tools/sync.py plan    최근 목록 조회와 저장본을 비교해, 본문을 가져올 페이지 id 를 출력
  python tools/sync.py apply   가져온 본문을 합치고 화면 데이터를 다시 만든다
  python tools/sync.py publish 바뀐 일기가 있을 때만 data/ 두 파일을 커밋해 GitHub(공개)에 올린다
"""
import datetime as dt, json, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import build_data as B

ROOT = Path(__file__).parents[1]
RAW, LOG = ROOT / "data/raw_pages.json", ROOT / "data/sync.log"
SRC = "2dc5d750-ba6c-80c8-8fe6-000b140a8e95"
WINDOW = 90 * 60        # 최근 90분 안의 조회 결과만 사용
RECENT_DAYS = 14        # 최근 2주 일기는 나중에 고쳤을 수 있어 매번 본문을 다시 확인
MAX_REMOVE = 3          # 한 번에 이보다 많이 사라지면 오류로 보고 중단

def fail(msg): log("FAIL " + msg); print("FAIL", msg); sys.exit(1)
def log(msg):
    with LOG.open("a", encoding="utf-8") as f: f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M} {msg}\n")
def norm(s): return re.sub(r"\s+", "", B.plain(str(s or "")))

def strings(o):
    if isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
    elif isinstance(o, str): yield o

def records():
    """최근 세션 기록의 (시각, 도구 결과 JSON)"""
    base, now = Path.home() / ".claude/projects", time.time()
    for f in [*base.glob("*/*.jsonl"), *base.glob("*/*/subagents/*.jsonl"), *base.glob("*/*/tool-results/*")]:
        try:
            mt = f.stat().st_mtime
            if now - mt > WINDOW: continue
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError: continue
        if SRC not in text: continue
        if f.suffix != ".jsonl":
            cands = [(mt, text)]
        else:
            cands = []
            for line in text.splitlines():
                if SRC not in line: continue
                try: rec = json.loads(line)
                except ValueError: continue
                if rec.get("type") != "user": continue
                try: ts = dt.datetime.fromisoformat(rec["timestamp"].replace("Z", "+00:00")).timestamp()
                except (KeyError, ValueError): continue
                if now - ts <= WINDOW: cands += [(ts, s) for s in strings(rec.get("message"))]
        for ts, s in cands:
            s = s.strip()
            if s.startswith("{") and SRC in s:
                try: yield ts, json.loads(s)
                except ValueError: pass

def listing(recs):
    best = None
    for ts, d in recs:
        rows = d.get("results")
        if isinstance(rows, list) and rows and all({"url", "t", "d", "w", "e", "x"} <= set(r) for r in rows) and (not best or ts > best[0]):
            best = (ts, d)
    if not best: fail("최근 목록 조회 결과를 찾지 못함")
    if best[1].get("has_more"): fail("목록이 잘려서 전체가 아님")
    return best[0], {r["url"].rsplit("/", 1)[1]: r for r in best[1]["results"]}

def page(d):
    t = d["text"]; p = re.search(r"<properties>\n(.*?)\n</properties>", t, re.S); b = re.search(r"<content>\n?(.*)\n?</content>", t, re.S)
    if not p or d.get("truncated"): return None
    p, url = json.loads(p[1]), d["url"].split("?")[0]
    return dict(id=url.rsplit("/", 1)[1], url=url, emoji=(d.get("icon") or {}).get("emoji", ""), title=d["title"], date=(p.get("date:날짜:start") or "")[:10],
        word=p.get("Daily word") or "", expr=p.get("주요표현") or "", example=p.get("예문") or "", body=b[1].rstrip("\n") if b else "", edited=d.get("page_last_edited_at", ""), truncated=False)

def todo(rows, old):
    """본문을 가져올 id: 새 일기, 속성이 바뀐 일기, 최근 2주 일기. 날짜나 단어가 아직 비어 있으면 작성 중으로 보고 건너뛴다."""
    since, out, draft = (dt.date.today() - dt.timedelta(days=RECENT_DAYS)).isoformat(), [], []
    for i, r in rows.items():
        if not r["d"] or not norm(r["w"]): draft.append(r["t"] or i); continue
        o = old.get(i)
        if not o or r["d"][:10] >= since or any(norm(r[a]) != norm(o[b]) for a, b in dict(t="title", d="date", w="word", e="expr", x="example").items()): out.append(i)
    return out, draft

def git(*a):
    p = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, encoding="utf-8", errors="replace", timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip()

def publish():
    files = ["data/raw_pages.json", "data/diary.js"]
    hide = hidden()
    if any(i in (ROOT / f).read_text(encoding="utf-8") for f in files for i in hide): fail("숨긴 일기가 데이터에 들어 있어 올리지 않음")
    if git("rev-parse", "--abbrev-ref", "HEAD")[1] != "main": fail("main 브랜치가 아니어서 올리지 않음")
    if git("diff", "--quiet", "HEAD", "--", files[0])[0]:            # 일기 원문이 바뀐 경우만
        c, o = git("commit", "-q", "-m", f"Sync diary {dt.date.today()}", "--", *files)
        if c: fail("커밋 실패: " + o[-300:])
    c, ahead = git("rev-list", "--count", "origin/main..HEAD")
    if c: fail("원격 비교 실패: " + ahead[-300:])
    if ahead == "0": print("OK 바뀐 일기가 없어 올리지 않음"); return
    c, o = git("push", "-q", "origin", "main")
    if c: fail("GitHub 업로드 실패(커밋은 로컬에 보관, 다음 실행 때 다시 올림): " + o[-300:])
    log("OK GitHub 업로드"); print("OK GitHub 업로드 완료")

def hidden():
    """공개하지 않을 일기 id. 파일이 없으면 숨긴 글이 다시 공개될 수 있으므로 멈춘다. (이 파일은 저장소에 올리지 않음)"""
    try: return {h["id"] for h in json.loads((ROOT / "data/hidden.json").read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError): fail("data/hidden.json(숨김 목록)을 읽지 못함")

def main(cmd):
    hide = hidden()
    old = {r["id"]: r for r in json.loads(RAW.read_text(encoding="utf-8"))}
    recs = list(records()); ts, rows = listing(recs); rows = {i: r for i, r in rows.items() if i not in hide}; need, draft = todo(rows, old)
    gone = [i for i in old if i not in rows]
    if len(gone) > MAX_REMOVE: fail(f"노션 목록에서 {len(gone)}편이 한꺼번에 사라짐. 확인 필요, 반영하지 않음")
    if cmd == "plan":
        print(f"노션 {len(rows)}편, 저장본 {len(old)}편, 삭제됨 {len(gone)}편, 작성 중 {len(draft)}편, 숨김 {len(hide)}편"); print("FETCH", " ".join(need) or "없음"); return
    got = {}
    for t, d in sorted(recs, key=lambda x: x[0]):
        if (d.get("metadata") or {}).get("type") == "page" and (p := page(d)) and p["id"] in rows: got[p["id"]] = p
    miss = [i for i in need if i not in got]
    if miss: fail("본문을 가져오지 못한 페이지: " + " ".join(miss))
    new = dict(old); [new.pop(i) for i in gone]
    added, changed = [], []
    for i in need:
        if i not in old: added.append(got[i])
        elif {k: v for k, v in got[i].items() if k != "edited"} != {k: v for k, v in old[i].items() if k != "edited"}: changed.append(got[i])
        new[i] = got[i]
    out = sorted(new.values(), key=lambda r: r["date"], reverse=True)
    entries = B.build(out)                       # 변환이 실패하면 여기서 멈추고 기존 파일은 그대로 남는다
    bad = [e["title"] for e in entries if not (e["date"] and e["word"] and e["secs"])]
    if bad: fail("변환 결과가 비어 있음: " + ", ".join(bad))
    if added or changed or gone:
        RAW.with_name("raw_pages.prev.json").write_text(RAW.read_text(encoding="utf-8"), encoding="utf-8")
        B.save(RAW, json.dumps(out, ensure_ascii=False, indent=1))
    B.write_js(entries, f"{dt.datetime.now():%Y-%m-%d %H:%M}")
    msg = f"OK 전체 {len(out)}편, 추가 {len(added)}, 수정 {len(changed)}, 삭제 {len(gone)}, 작성 중 {len(draft)}"
    names = [f"{r['date']} {r['title']}" for r in added + changed]
    log(msg + (" | " + "; ".join(names) if names else "")); print(msg); [print(" -", n) for n in names]
    nomean = [e["word"] for e in entries if e["id"] in {r["id"] for r in added} and not e["mean"]]
    if nomean: print("뜻을 찾지 못한 새 단어(빈칸으로 표시):", ", ".join(nomean))

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("plan", "apply", "publish"): sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    publish() if sys.argv[1] == "publish" else main(sys.argv[1])
