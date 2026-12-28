"""노션 커넥터 조회 결과(JSONL 기록)에서 일기 페이지만 골라 data/raw_pages.json 으로 저장. 읽기 전용.
사용: python tools/extract_pages.py <jsonl 파일/폴더> [...]"""
import json, re, sys
from pathlib import Path
SRC = "2dc5d750-ba6c-80c8-8fe6-000b140a8e95"
out = {}
def walk(o):
    if isinstance(o, dict):
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
    elif isinstance(o, str) and o.startswith('{"metadata":{"type":"page"}') and SRC in o:
        yield o
for a in sys.argv[1:]:
    p = Path(a)
    for f in (p.rglob("*.jsonl") if p.is_dir() else [p]):
        for line in f.open(encoding="utf-8"):
            if SRC not in line: continue
            try: rec = json.loads(line)
            except ValueError: continue
            for s in walk(rec):
                try: d = json.loads(s)
                except ValueError: continue
                t = d["text"]
                props = json.loads(re.search(r"<properties>\n(.*?)\n</properties>", t, re.S).group(1))
                body = re.search(r"<content>\n?(.*?)\n?</content>", t, re.S)
                pid = d["url"].split("?")[0].rsplit("/", 1)[1]
                out[pid] = dict(id=pid, url=d["url"].split("?")[0], emoji=(d.get("icon") or {}).get("emoji", ""),
                    title=d["title"], date=props.get("date:날짜:start", ""), word=props.get("Daily word", ""),
                    expr=props.get("주요표현", ""), example=props.get("예문", ""), body=body.group(1) if body else "",
                    edited=d.get("page_last_edited_at", ""), truncated=bool(d.get("truncated")))
rows = sorted(out.values(), key=lambda r: r["date"], reverse=True)
Path(__file__).parents[1].joinpath("data/raw_pages.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(rows), "pages; truncated:", sum(r["truncated"] for r in rows), "empty body:", [r["title"] for r in rows if len(r["body"]) < 40])
