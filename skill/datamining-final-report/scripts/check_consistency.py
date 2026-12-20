# -*- coding: utf-8 -*-
"""Check whether the skill's files contradict one another.

This skill has always broken in the same way. One file says "6 tables" while
the manifest hands over 5; one instruction says 17 pages while another file
says 20. It happens because a person forgets to fix both files at once, and
the side that reads them - the model - has no way of telling which one is
right. So the machine counts instead.

There is one rule. A fact lives in exactly one place. Numbers live only in
inputs/*.json, length lives only in 01_placement.md, vocabulary lives only in
04_keywords.md. This script looks for places where that rule has been broken
and for files that state different counts of the same thing.

    python scripts/check_consistency.py

Exit code 1 if there is even one failure.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
REF = os.path.join(SKILL, "reference")
INPUTS = os.path.join(SKILL, "inputs")

FAIL = []
OK = []


def fail(msg):
    FAIL.append(msg)


def ok(msg):
    OK.append(msg)


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def load(name):
    with io.open(os.path.join(INPUTS, name), encoding="utf-8") as fh:
        return json.load(fh)


# -- 1. Is every file that should be there present, and does the reading order
#       in SKILL.md agree with it?
EXPECTED = ["01_placement.md", "02_content.md", "03_core_sentences.md",
            "03b_sentence_slots.md",
            "04_keywords.md", "05_predicates.md", "06_sentence_form.md",
            "07_style.md", "08_checklist.md"]
present = sorted(f for f in os.listdir(REF) if f.endswith(".md"))
missing = [f for f in EXPECTED if f not in present]
extra = [f for f in present if f not in EXPECTED]
if missing:
    fail("reference 에 없는 파일: %s" % ", ".join(missing))
if extra:
    fail("reference 에 목록에 없는 파일이 있다 (읽는 순서 밖이라 모델이 안 읽는다): %s"
         % ", ".join(extra))
if not missing and not extra:
    ok("reference 파일 %d 개, 목록과 일치" % len(EXPECTED))

skill_md = read(os.path.join(SKILL, "SKILL.md"))
for name in EXPECTED:
    if name not in skill_md:
        fail("SKILL.md 의 읽는 순서에 %s 가 없다" % name)
if all(name in skill_md for name in EXPECTED):
    # 번호 목록만 본다. 파일 전체의 첫 등장을 보면, 산문에서 파일 이름을
    # 언급하기만 해도 순서가 틀렸다고 한다.
    _list = "\n".join(l for l in skill_md.split("\n")
                      if re.match(r"^\s*\d+\.\s+`?reference/", l))
    _src = _list if all(n in _list for n in EXPECTED) else skill_md
    order = [_src.index(n) for n in EXPECTED]
    if order != sorted(order):
        fail("SKILL.md 의 읽는 순서가 번호 순이 아니다")
    else:
        ok("SKILL.md 의 읽는 순서가 번호 순과 일치")

# -- 2. Figures and tables: the manifest is the single source. Did
#       01_placement carry it over unchanged?
figs = load("figure_manifest.json")["figures"]
tabs = load("table_manifest.json")["tables"]
placement = read(os.path.join(REF, "01_placement.md"))

for item, kind in [(figs, "그림"), (tabs, "표")]:
    for it in item:
        if it["number"] not in placement:
            fail("%s %s 가 01_placement.md 에 없다" % (kind, it["number"]))
ok("매니페스트의 그림 %d 개, 표 %d 개" % (len(figs), len(tabs)))

# A figure or table number that appears in 01_placement but not in the
# manifest is a contradiction in the other direction, so check that too.
known = set(f["number"] for f in figs) | set(t["number"] for t in tabs)
for m in re.finditer(r"\b([FT]\d{1,2})\b", placement):
    if m.group(1) not in known:
        fail("01_placement.md 가 매니페스트에 없는 %s 를 가리킨다" % m.group(1))

# -- 3. The report's length belongs only in 01_placement.md. Any other file
#       that names a page count or a document word count becomes a place that
#       will drift out of step the next time the length is changed. The "22
#       words a sentence" and "85 words a paragraph" in 06 and 07 describe
#       prose style rather than document length, so they are allowed. 08 may
#       repeat the 20-page ceiling and nothing else.
PAGE_PAT = re.compile(r"\b(\d{1,3})\s*pages?\b", re.I)
DOCLEN_PAT = re.compile(r"\b(\d{3,5})\s*words?\b", re.I)
for name in EXPECTED:
    if name == "01_placement.md":
        continue
    body = read(os.path.join(REF, name))
    for m in PAGE_PAT.finditer(body):
        if m.group(1) != "20":
            fail("%s 가 20 쪽 아닌 쪽수를 말한다 (%s)" % (name, m.group(0).strip()))
    for m in DOCLEN_PAT.finditer(body):
        fail("%s 가 보고서 분량을 말한다 (%s). 분량은 01_placement.md 에만 둔다."
             % (name, m.group(0).strip()))
if not any("\ubd84\ub7c9" in f or "\ucabd\uc218" in f for f in FAIL):
    ok("분량 규정은 01_placement.md 한 곳에만 있음")

# -- 4. A result number may only be one that facts.json holds. Numbers inside
#       an example sentence quoted from the finished report are legitimate, so
#       anything present in that report's body passes as well. List numbering
#       ("item 23") and numbers inside a code span are not result numbers.
facts_raw = read(os.path.join(INPUTS, "facts.json"))
FINAL = os.path.join(os.path.dirname(os.path.dirname(SKILL)),
                     "experiment", "report_runs", "FINAL_20261221", "report.md")
final_raw = read(FINAL) if os.path.exists(FINAL) else ""
NUM = re.compile(r"(?<![\w.])(\d[\d,]{2,})(?![\w%])")
for name in EXPECTED:
    if name in ("01_placement.md", "03_core_sentences.md"):
        continue
    body = read(os.path.join(REF, name))
    body = re.sub(r"`[^`]*`", " ", body)          # code spans
    body = re.sub(r"(?m)^\s*\d+\.\s", " ", body)  # list numbering
    body = re.sub(r"items? \d+( to \d+)?", " ", body, flags=re.I)
    _body = body
    if name == "03b_sentence_slots.md":
        # 글자수 상한과 문장 번호는 지시 값이지 보고서가 말할 수치가 아니다.
        # 'must use' 칸의 수는 지우지 않는다 - 그건 보고서가 말할 수치다.
        _body = re.sub(r"<=\s*\d+\s*chars", "", _body)
        # 범위로 적힌 칸(`240-330 chars`)의 두 수도 지시 값이다.
        _body = re.sub(r"\d+\s*-\s*\d+\s*chars", "", _body)
        _body = re.sub(r"^\|\s*\d+\s*\|", "| |", _body, flags=re.M)
        _body = re.sub(r"\b\d+ sentences\b", "sentences", _body)
    for m in NUM.finditer(_body):
        n = m.group(1)
        if n in facts_raw or n in final_raw:
            continue
        if n.replace(",", "") in ("2000", "1000", "300"):   # technical values such as dpi
            continue
        fail("%s 에 facts.json 에도 확정본에도 없는 수 %s 가 있다" % (name, n))
ok("결과 수치는 facts.json 또는 확정본에 있는 것만 사용")

# -- 5. Every sentence quoted in 03_core_sentences must appear in the finished
#       report word for word.
core_path = os.path.join(REF, "03_core_sentences.md")
if os.path.exists(FINAL) and os.path.exists(core_path):
    final_txt = " ".join(read(FINAL).split())
    quoted = re.findall(r"^>\s*(.+?)\s*$", read(core_path), re.M)
    bad = [q for q in quoted if " ".join(q.split()) not in final_txt]
    if bad:
        for q in bad[:5]:
            fail("03_core_sentences.md 의 인용문이 확정본에 없다: %s..." % q[:60])
    else:
        ok("핵심 문장 %d 개, 모두 확정본에 그대로 있음" % len(quoted))
elif not os.path.exists(FINAL):
    ok("확정본이 이 트리에 없어 핵심 문장 대조는 건너뜀 (제출본에서는 정상)")

# -- 6. Do the forbidden-phrase list and the keyword file disagree?
forb_path = os.path.join(INPUTS, "forbidden_phrases.json")
if os.path.exists(forb_path):
    forb = load("forbidden_phrases.json")
    words = forb if isinstance(forb, list) else forb.get("phrases", [])
    kw = read(os.path.join(REF, "04_keywords.md")).lower()
    for w in words:
        if isinstance(w, str) and w.lower() in kw:
            # If the keyword file names the phrase in order to say "do not
            # write this", its presence there is correct, not a conflict.
            idx = kw.index(w.lower())
            around = kw[max(0, idx - 120):idx + 40]
            if not any(k in around for k in ("not ", "never", "avoid", "instead")):
                fail("금지어 %r 가 04_keywords.md 에 금지 표시 없이 들어 있다" % w)
    ok("금지어 %d 개 대조 완료" % len(words))

# -- Results
# -- 7. Do two files repeat the same sentence? A fact must live in one place
#       only: held in two, it turns into a silent contradiction the moment one
#       of them is edited and the other is not. There are eight reference
#       files and more than ten thousand words, which is past what anyone can
#       check by eye.
import difflib

_sents = []
for _name in EXPECTED:
    _t = read(os.path.join(REF, _name))
    _t = re.sub(r"```.*?```", " ", _t, flags=re.S)        # drop code examples
    _t = re.sub(r"^\s*[>|#].*$", " ", _t, flags=re.M)     # and quotes, tables, headings
    for _one in re.split(r"(?<=[.!?])\s+", _t):
        _one = " ".join(_one.split())
        if len(_one.split()) >= 10:
            _sents.append((_name, _one))
_dup = []
for _i in range(len(_sents)):
    for _j in range(_i + 1, len(_sents)):
        if _sents[_i][0] == _sents[_j][0]:
            continue
        if difflib.SequenceMatcher(None, _sents[_i][1], _sents[_j][1]).ratio() >= 0.80:
            _dup.append("%s / %s: %s" % (_sents[_i][0], _sents[_j][0], _sents[_i][1][:64]))
if _dup:
    for _d in _dup[:8]:
        fail("두 파일이 같은 말을 한다 - " + _d)
else:
    ok("파일끼리 겹치는 문장 없음 (문장 %d 개 대조)" % len(_sents))


# -- 8. Do two files state different numbers for the same thing? When a
#       length, a count or a page figure disagrees, the model follows one of
#       the two, and we have no way of knowing which.
_pat = {
    "절 수": r"\b(\d+)\s+sections?\b",
    "그림 수": r"\b(\d+)\s+figures?\b",
    "표 수": r"\b(\d+)\s+tables?\b",
    "쪽수": r"\b(\d+)\s+pages?\b",
    "핵심 문장 수": r"\b(\d+)\s+sentences across\b",
    "참고문헌 수": r"\b(\d+)\s+(?:reference|entries)\b",
}
_seen = {}
for _rel in ["SKILL.md"] + [os.path.join("reference", _n) for _n in EXPECTED]:
    _t = read(os.path.join(SKILL, _rel))
    _t = re.sub(r"```.*?```", " ", _t, flags=re.S)
    for _label, _rx in _pat.items():
        for _m in re.finditer(_rx, _t):
            _seen.setdefault(_label, {}).setdefault(_m.group(1), set()).add(
                os.path.basename(_rel))
_bad = []
for _label, _vals in sorted(_seen.items()):
    if len(_vals) > 1:
        _bad.append("%s: %s" % (_label, " / ".join(
            "%s 이라고 한 곳 %s" % (_v, ",".join(sorted(_f))) for _v, _f in sorted(_vals.items()))))
if _bad:
    for _b in _bad:
        fail("파일끼리 수가 어긋난다 - " + _b)
else:
    ok("파일끼리 어긋나는 수 없음 (%d 가지 대조)" % len(_seen))


# 13. 절을 report.md 에 쓰라고 시키는 줄.
#     수가 어긋나는 것은 잡으면서 같은 일을 다르게 시키는 것은 못 잡았다. 그래서
#     "report.md 에 이어 붙여라" 가 sections/ 규칙 옆에 살아 있었다 - 오픈코드에서
#     보고서를 통째로 날려먹은 바로 그 지시다. 모델은 그 줄을 따를 수 있고,
#     그러면 한 절을 쓸 때마다 보고서가 그 절 하나로 덮인다.
#     지시의 모순을 일반적으로 판단할 수는 없으니 좁게 잡는다: 쓰는 곳은
#     sections/ 하나뿐이고, report.md 는 assemble_report.py 만 쓴다.
_wr = []
for _name in ["../SKILL.md"] + list(EXPECTED):
    _t = read(os.path.join(REF, _name))
    for _i, _line in enumerate(_t.split("\n"), 1):
        if "report.md" not in _line or "assemble_report" in _line:
            continue
        if re.search(r"(?i)\b(append|add|write|save|put)\b[^.]{0,60}report\.md", _line) \
                and "never" not in _line.lower():
            _wr.append("%s:%d" % (_name, _i))
if _wr:
    for _w in _wr:
        fail("절을 report.md 에 쓰라는 지시가 남아 있다 - " + _w)
else:
    ok("절을 report.md 에 쓰라는 지시 없음 (쓰는 곳은 sections/ 하나)")


# 14. 고정 문장이 다른 참고 파일에도 적혀 있는가. 고정 문장은 03 에만 있어야 한다.
#     두 곳에 있으면 모델은 두 번 쓰거나, 다른 파일의 지시에 맞춰 고쳐 쓴다.
_core_txt = read(os.path.join(REF, "03_core_sentences.md"))
_quotes = [" ".join(_q.split()) for _q in re.findall(r"(?m)^\s*>\s?(.+)$", _core_txt)]
_elsewhere = []
for _name in EXPECTED:
    if _name.startswith("03"):
        continue
    _t = " ".join(read(os.path.join(REF, _name)).split()).lower()
    for _q in _quotes:
        if len(_q.split()) >= 10 and _q.lower()[:70] in _t:
            _elsewhere.append("%s: %s" % (_name, _q[:56]))
if _elsewhere:
    for _e in _elsewhere[:6]:
        fail("고정 문장이 다른 파일에도 있다 - " + _e)
else:
    ok("고정 문장 %d 개가 03 밖에 없음" % len(_quotes))

# 15. 한 파일 안에서 같은 줄이 두 번. 03 에 "Place it ..." 이 문장마다 두 번씩
#     들어 있었는데 파일끼리만 대조하느라 못 잡았다.
_inner = []
for _name in ["../SKILL.md"] + list(EXPECTED):
    _prev = None
    for _line in read(os.path.join(REF, _name)).split("\n"):
        _k = " ".join(_line.split())
        if not _k:
            continue                      # 빈 줄은 사이를 띄울 뿐이다
        if len(_k.split()) >= 6 and _k == _prev:
            _inner.append("%s: %s" % (_name, _k[:52]))
        _prev = _k
if _inner:
    for _i2 in _inner[:6]:
        fail("한 파일 안에서 같은 줄이 되풀이된다 - " + _i2)
else:
    ok("한 파일 안에서 되풀이되는 줄 없음")


# 16. 집계를 적는 자리가 둘인가. 한때 SKILL.md 가 첫 줄에 `WORDS: ...` 를 적으라
#     하면서 끝줄에 `[2.1: 15 sentences, ...]` 도 적으라 했다. 모델은 둘 다
#     따랐고, 조립 스크립트는 첫 줄만 떼므로 끝줄이 보고서에 남았다 - 한 판에서
#     17 개 절이 그 줄로 끝났다.
_all_md = read(os.path.join(SKILL, "SKILL.md"))
for _n in EXPECTED:
    _all_md += "\n" + read(os.path.join(REF, _n))
_top = "WORDS:" in _all_md
_brack = bool(re.search(r"\[\s*[\w.]+\s*:\s*\d+\s+sentences", _all_md))
if _top and _brack:
    fail("집계를 적는 자리가 둘이다 - 첫 줄 `WORDS:` 와 끝줄 대괄호 집계")
else:
    ok("집계를 적는 자리는 하나 (%s)" % ("첫 줄 WORDS:" if _top else "대괄호" if _brack else "없음"))


print("=" * 60)
for m in OK:
    print("  통과  " + m)
for m in FAIL:
    print("  실패  " + m)
print("=" * 60)
print("통과 %d / 실패 %d" % (len(OK), len(FAIL)))
sys.exit(1 if FAIL else 0)
