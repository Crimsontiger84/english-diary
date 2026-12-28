"""data/raw_pages.json(노션 원본) -> data/diary.js(웹 화면용). 본문은 순서를 지키고, 확신이 있을 때만 구역 이름을 붙인다."""
import html, json, re
from pathlib import Path
ROOT = Path(__file__).parents[1]
KO = re.compile(r"[가-힣]"); EN = re.compile(r"[A-Za-z]")
OKTAGS = "b|i|u|s|code"

def plain(s): return html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\\", "").strip()
def inline(s):
    s = re.sub(r"\\\*\\\*(.+?)\\\*\\\*", r"<b>\1</b>", s).replace("\\*\\*", "")
    s = re.sub(r"\\([~*\[\]_`$|<>^\\{}])", r"\1", s)
    s = html.escape(html.unescape(s), quote=False)
    s = re.sub(rf"&lt;(/?)({OKTAGS})&gt;", r"<\1\2>", s)
    s = re.sub(r"&lt;br ?/?&gt;", "<br>", s)
    s = re.sub(r"&lt;a href=\"(https?://[^\"&]+)\"&gt;", r'<a href="\1" target="_blank" rel="noopener">', s).replace("&lt;/a&gt;", "</a>")
    s = re.sub(r"&lt;/?(span|mention|p|img)\b.*?&gt;", "", s)
    return s.strip()
def ko_main(s):
    t = plain(s); return len(KO.findall(t)) * 2 > len(EN.findall(t))

def parse(lines):
    """줄 목록 -> 블록 목록 [(type, payload)]"""
    out, i = [], 0
    def until(tag, i):
        depth, buf = 1, []
        while i < len(lines):
            l = lines[i].strip()
            if re.match(rf"<{tag}\b", l) and not l.endswith("/>"): depth += 1
            if l == f"</{tag}>":
                depth -= 1
                if not depth: return buf, i + 1
            buf.append(lines[i]); i += 1
        return buf, i
    while i < len(lines):
        raw = lines[i]; l = raw.strip()
        if not l or re.match(r"<p\b[^>]*/>$|<empty-block/>$", l): i += 1; continue
        if re.match(r"<callout\b", l):
            b, i = until("callout", i + 1); out.append(("callout", parse(b))); continue
        if re.match(r"<table\b", l):
            b, i = until("table", i + 1)
            rows = [re.findall(r"<td[^>]*>(.*?)</td>", r, re.S) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", "\n".join(b), re.S)]
            out.append(("table", rows)); continue
        m = re.match(r"<(ul|ol)\b", l)
        if m:
            b, i = until(m[1], i + 1); items, j = [], 0
            while j < len(b):
                if re.match(r"<li\b", b[j].strip()):
                    d, k, buf = 1, j + 1, []
                    while k < len(b):
                        t = b[k].strip()
                        if re.match(r"<li\b", t): d += 1
                        if t == "</li>":
                            d -= 1
                            if not d: break
                        buf.append(b[k]); k += 1
                    items.append(parse(buf)); j = k + 1
                else: j += 1
            out.append((m[1], items)); continue
        if re.match(r"</?(p|columns|column|details|summary|span)\b[^>]*>$", l): i += 1; continue
        if re.match(r"-{3,}$", l): out.append(("hr", None)); i += 1; continue
        m = re.match(r"(#+) (.*)", l)
        if m: out.append(("h", re.sub(r"\s*\{.*?\}$", "", m[2]))); i += 1; continue
        if l.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip()); i += 1
            out.append(("quote", parse(buf))); continue
        m = re.match(r"(\s*)(-|\d+\.) (.*)", raw)
        if m:
            ind, typ, items = len(m[1].expandtabs(4)), "ul" if m[2] == "-" else "ol", []
            while i < len(lines):
                m = re.match(r"(\s*)(-|\d+\.) (.*)", lines[i])
                if not m or len(m[1].expandtabs(4)) != ind or (m[2] == "-") != (typ == "ul"): break
                buf = [m[3]]; i += 1
                while i < len(lines) and lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) > len(m[1]):
                    buf.append(lines[i].strip() if len(lines[i].expandtabs(4)) and not re.match(r"\s*(-|\d+\.) ", lines[i]) else lines[i]); i += 1
                items.append(parse(buf))
            out.append((typ, items)); continue
        out.append(("p", l)); i += 1
    return out

def render(bs, loose=True):
    h = ""
    for t, v in bs:
        if t == "p": h += f"<p>{inline(v)}</p>"
        elif t == "h": h += f"<h4>{inline(v)}</h4>"
        elif t in ("ul", "ol"): h += f"<{t}>" + "".join(f"<li>{render(x)}</li>" for x in v) + f"</{t}>"
        elif t == "quote": h += f"<blockquote>{render(v)}</blockquote>"
        elif t == "callout": h += render(v)
        elif t == "table": h += "<div class=scroll><table>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in v) + "</table></div>"
    return h
def text(bs):
    r = ""
    for t, v in bs:
        if t in ("p", "h"): r += " " + v
        elif t in ("ul", "ol"): r += " ".join(text(x) for x in v)
        elif t in ("quote", "callout"): r += text(v)
        elif t == "table": r += " ".join(c for x in v for c in x)
    return r

HEAD = [("내 글", "me"), ("Original", "me"), ("자연스러운 교정", "fix"), ("쉬운 표현", "natural"), ("수정 포인트", "notes"), ("패턴 복습", "word"), ("Morning", "etc")]
def sections(bs):
    out, seq, cur, after = [], ["me", "fix", "natural"], None, False
    def add(k, b):
        if out and out[-1][0] == k and k not in ("me", "fix"): out[-1][1].append(b)
        else: out.append([k, [b]])
    n = 0
    for b in bs:
        t, v = b
        if t == "hr": after = True; cur = None if cur != "word" else cur; continue
        if t == "h":
            k = next((k for s, k in HEAD if s in v), None)
            if k: cur = k; after = after or k in ("word",)
            if k is None or k == "etc": add(cur or "etc", b)
            continue
        if cur: add(cur, b); continue
        if after: add("word", b); continue
        # 구분선 이전: 한국어 원문 / 내 글 / 교정 / 자연스러운 버전 / 메모
        if t == "p": parts = [b]
        elif t == "ul": parts = [("ul", [x]) for x in v]
        else: parts = [b]
        for p in parts:
            s = text([p])
            if t in ("callout", "quote", "table"):
                add("notes" if ko_main(s) or KO.search(s) else "natural", p)
            elif ko_main(s): add("ko" if n == 0 else "notes", p)
            elif KO.search(s) and t == "ul" and n: add("notes", p)
            else: add(seq[min(n, 2)], p); n += 1
    return out

IRR = dict(take="took|taken", come="came", get="got|gotten", keep="kept", feel="felt", hold="held", blow="blew|blown", give="gave|given", think="thought", buy="bought", go="went|gone|going", be="am|is|are|was|were|been|being|’m|’s|’re", put="putting", cut="cutting", **{"break": "broke|broken"}, show="showing", have="had|has", stay="stayed")
def mark(word, ex):
    """예문 속 오늘의 단어 위치를 표시. 못 찾으면 표시하지 않는다."""
    ex = inline(re.sub(r"</?(b|i|u|s|code)>", "", ex))
    for w in word.split("/"):
        toks = [x for x in re.findall(r"[A-Za-z’'-]+", w) if x.lower() not in ("someone", "oneself", "one’s", "one's", "ing", "~ing", "be", "gum") and x != "-"]
        if not toks: continue
        def rx(x):
            x = x.lower(); st = re.escape(x)
            stem = st[:-1] if x.endswith("e") else st
            alts = [st + r"(?:s|es|ed|d|ing)?", stem + r"(?:ed|ing|es)"] + ([IRR[x]] if x in IRR else []) + ([st + st[-1] + "(?:ed|ing)"] if x.isalpha() else [])
            return r"(?:" + "|".join(alts) + ")"
        m = re.search(r"\b" + r"(?:\s+[\w’']+){0,2}?[\s,]+".join(rx(x) for x in toks) + r"\b", ex, re.I)
        if m: return ex[:m.start()] + "<mark>" + m[0] + "</mark>" + ex[m.end():]
    return ex

def clean_mean(c):
    c = re.sub(r"\s+", " ", plain(c)); c = re.sub(r"[\"”]\s*,\s*[\"“]", ", ", c.split("=")[0]); c = re.split(r"(?<=[가-힣])[\"”]\s*\(", c)[0]
    c = re.sub(r"^[^가-힣(~]*", "", c).strip(" \"“”'’‘:.,")
    if len(c) >= 60: c = re.sub(r"\s*\([^)]*\)$", "", c)
    return c if 1 < len(c) < 60 else ""
def meaning(word, secs):
    """본문에서 오늘의 단어 뜻을 찾는다. '단어: 뜻' 줄을 먼저 보고, 확실하지 않으면 빈칸으로 둔다."""
    key = re.sub(r"[^a-z]", "", re.sub(r"~ing|someone|something|oneself|myself|^be ", "", word.lower().split("/")[0]))
    if not key: return ""
    flat = {"word": [], "notes": []}
    def walk(x, o):
        for t, v in x:
            if t in ("p", "h"): o.extend(re.split(r"<br ?/?>", v))
            elif t in ("ul", "ol"): [walk(y, o) for y in v]
            elif t in ("quote", "callout"): walk(v, o)
    for k, bs in secs:
        if k in flat: walk(bs, flat[k])
    for k in ("word", "notes"):                       # 단어: 뜻
        for l in flat[k]:
            m = re.match(r"([A-Za-z~][^:→]{1,60}?)\s*:\s*(.+)", plain(re.sub(r"</?(b|i|u|code)>", "", l)))
            if m and key in re.sub(r"[^a-z]", "", m[1].lower()) and KO.search(m[2]) and not re.search(r"습니다|에요|예요|세요|보다", m[2]):
                if c := clean_mean(re.split(r"\.\s", m[2])[0]): return c
    for i, l in enumerate(flat["word"]):              # 단어 줄 바로 다음 줄에 뜻
        if key[:9] in re.sub(r"[^a-z]", "", plain(l).lower()):
            for c in [l] + flat["word"][i + 1:i + 3]:
                if KO.search(c) and "예문" not in c and not re.search(r"[A-Za-z]{3,}.*[.?!]", plain(c)) and (c := clean_mean(c)): return c
            break
    return ""

# 자동 추출이 틀린 항목만, 노션 본문에 적힌 뜻으로 직접 지정 (""= 본문에 뜻 풀이가 없음)
MEAN = {"2026-12-28": "(아이디어·이야기 등을) 떠올리다, 생각해내다", "2026-12-08": "계단을 이용하다", "2026-11-30": "스스로를 다독여(채찍질해) ~하다", "2026-11-17": "~하는 것을 두려워하다, 무서워하다", "2026-11-13": "~에게 미안한 마음이 들다, ~가 안쓰럽다",
    "2026-11-10": "(감기·병 등을) 이겨내다, 털고 낫다", "2026-11-06": "(감기, 몸살 등 비교적 가벼운 병에) 걸리다",
    "2026-10-27": "~하기로 되어 있다", "2026-05-20": "(몸을) 구부정하게 서다/앉다/걷다", "2026-04-06": "그렇긴 하지만, 그건 그렇고, 그럼에도 불구하고",
    "2026-04-01": "신중하게 고려하다, 다시 생각하다", "2026-01-08": "차갑게 대하다"}
def unbold(k, h):
    """교정문 전체가 굵게 된 경우 강조 의미가 없으므로 굵기를 푼다."""
    b = sum(len(plain(x)) for x in re.findall(r"<b>(.*?)</b>", h))
    return re.sub(r"</?b>", "", h) if k in ("me", "fix", "natural") and b > .7 * max(1, len(plain(h))) else h

def save(path, text):
    tmp = path.with_suffix(path.suffix + ".tmp"); tmp.write_text(text, encoding="utf-8"); tmp.replace(path)
def build(rows):
    out = []
    for r in rows:
        secs = sections(parse(r["body"].split("\n")))
        word = re.sub(r"\s+", " ", plain(r["word"]))
        out.append(dict(id=r["id"], url=r["url"], emoji=r["emoji"], title=r["title"].strip(), date=r["date"], word=word,
            mean=MEAN.get(r["date"], meaning(word, secs)), expr=re.sub(r"\s+", " ", plain(r["expr"])).replace(" .", ".").strip(), exprh=mark(word, r["expr"] or ""), ex=mark(word, r["example"] or ""),
            secs=[dict(k=k, h=unbold(k, render(b))) for k, b in secs]))
    return out
def write_js(entries, synced):
    save(ROOT / "data/diary.js", "window.DIARY=" + json.dumps(dict(synced=synced, entries=entries), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n")

if __name__ == "__main__":
    import datetime
    rows = json.loads((ROOT / "data/raw_pages.json").read_text(encoding="utf-8")); e = build(rows)
    write_js(e, f"{datetime.datetime.now():%Y-%m-%d %H:%M}"); print(len(e), "편 다시 만듦")
