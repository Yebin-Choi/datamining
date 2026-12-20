# -*- coding: utf-8 -*-
"""
S10, Solar Pro 4 로 보고서를 쓰고, 기계 검사로 평가하고, 고쳐서 다시 쓴다.

전략 C (사용자와 정한 것)
  숫자 문장은 build_inputs.py 가 이미 다 만들어 뒀다. Solar 는 배치와 해석만 한다.
  MAX_ROUNDS 회까지 시도해서 통과하지 못하면 전략 A(조립만)로 내린다.

각 회차에서 검사하는 것 (experiment/logs/critic/round{n}.json)
  검사 목록은 check() 안에 하나씩 주석을 달아 두었다. 여기 다시 적지 않는다 -
  두 번 적으면 한쪽이 옛 세대로 남고, 이 머리말이 실제로 그렇게 남아 있었다.
  통과는 "critical/major 0건" 이다. minor 는 사람이 보고 판단한다.
  참고문헌 목록은 생성 파일을 그대로 붙이고, 본문 검사는 그 제목에서 끊는다.

키는 제출 폴더 밖 .env 의 UPSTAGE_API_KEY 에서만 읽고, 출력하지 않는다.
"""
import csv
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SKILL = os.path.join(PROJ, "skill", "neuro-mixture-toxicity-report")
INP = os.path.join(SKILL, "inputs")
RUNS = os.path.join(PROJ, "experiment", "logs", "solar_runs")
CRIT = os.path.join(PROJ, "experiment", "logs", "critic")
os.makedirs(RUNS, exist_ok=True)
os.makedirs(CRIT, exist_ok=True)

API = "https://api.upstage.ai/v1/chat/completions"
MODEL = "solar-pro-4"
# 분량. 상수로 적지 않는다. **두 번 낡았다** - 5,000 일 때는 필수 내용이 안
# 들어갔고, 8,800 일 때는 사실이 늘어 바닥(9,130)보다 낮아졌다. 예산은 check()
# 안에서 facts.json 과 매니페스트로 계산한다(바닥 = 사실 문장 + 가드, 거기에
# 초록·결론·캡션·절별 연결 문장 몫). 사실이 늘면 예산도 같이 는다.
#
# 20쪽은 과제 규정이지만 **markdown 에서는 쪽수를 알 수 없다** - 70_render_report.py
# 가 docx 를 만든 뒤에 본다. 그래서 여기서는 쪽수를 판정하지 않고, 바닥이 상한에
# 가까워지면 C28 이 그 사실을 보고한다. 무엇을 뺄지는 사람이 정한다.

MAX_ROUNDS = 8          # 검사 20여 종을 동시에 맞춰야 한다. 5회는 빠듯했다.


# 키 파일은 **제출 폴더 밖에 둔다.** 전에는 final/.env 였는데, 저장소를 그대로
# 올리는 과제라 키가 폴더 안에 있는 것 자체가 위험하다(.gitignore 는 올리는
# 사람이 실수하면 소용이 없다). 그래서 datamining/_not_for_upload/.env 로 옮겼고,
# 여기서 두 자리를 다 본다. 어느 쪽에서 읽었는지도 **적지 않는다** - 경로를
# 찍으면 로그에 키 있는 곳이 남는다.
ENV_PATHS = (os.path.join(PROJ, ".env"),
             os.path.join(os.path.dirname(PROJ), "_not_for_upload", ".env"))


def key():
    """위 두 자리에서만 읽고 절대 출력하지 않는다.
    PowerShell 이 쓴 .env 에는 BOM 이 붙어 있어 utf-8 로 읽으면 첫 줄이
    '\ufeffUPSTAGE_API_KEY=' 가 되어 startswith 가 실패한다. utf-8-sig 로 읽는다.
    '=' 주변 공백과 따옴표도 허용한다."""
    for p in ENV_PATHS:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8-sig"):
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "UPSTAGE_API_KEY":
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    return os.environ.get("UPSTAGE_API_KEY", "").strip()


# 추론 설정. 파라미터를 안 보내면 Upstage 는 추론을 **끈 채로** 답한다
# (실측: reasoning_tokens=0). 즉 지금까지 이 보고서는 추론 없이 쓰였다.
# 유효값은 API 가 직접 알려준다: none, minimal, low, medium, high, xhigh, max.
# max 로 고정한다. 과제 지정이다. 단계별 1회차 비교는
# logs/reasoning_test/ 에 남겼다.
REASONING = os.environ.get("SOLAR_REASONING", "max")

# 추론 토큰은 **출력 예산에서 나간다**. max_tokens 가 빠듯하면 추론이 예산을
# 다 먹고 content=null, finish_reason="length" 로 돌아온다. 그래서 종전의
# 14,000 으로는 reasoning=max 를 켤 수 없다. 모델 한도는 출력 128K 이고
# 문맥은 512K 이므로 넉넉히 잡아도 된다.
# 60,000 으로는 모자랐다. reasoning=max 는 편차가 커서, 같은 프롬프트에
# 7,223 토큰만 쓰고 끝나기도 하고 60,000 을 통째로 다 쓰고 본문 없이
# 돌아오기도 했다. 모델 출력 한도가 128K 이므로 그쪽에 붙인다.
MAX_TOKENS = int(os.environ.get("SOLAR_MAX_TOKENS", "128000"))

# max 가 예산을 다 먹었을 때 내려갈 순서. 보고서를 못 쓰는 것보다 한 단계
# 낮추어 쓰는 편이 낫고, 무엇이 일어났는지는 기록에 남는다.
FALLBACK = ["max", "xhigh", "high"]

LAST_USAGE = {}


class _Starved(RuntimeError):
    """추론이 출력 예산을 다 써서 본문이 비어 돌아온 경우."""


def ask_resilient(messages, **kw):
    usage_out = kw.get("usage_out")
    """max 를 먼저 쓰되, 추론이 예산을 다 먹으면 한 단계씩 내려간다.

    과제 지정은 max 다. 그래서 max 를 버리지 않고, 실패했을 때만
    내려간다. 무엇이 일어났는지는 LAST_USAGE 의 downgraded_from 에 남는다.
    """
    start = kw.pop("reasoning", None) or REASONING
    chain = FALLBACK[FALLBACK.index(start):] if start in FALLBACK else [start]
    last = None
    # **빈 응답은 예산 문제가 아니었다.** 로그를 보면 finish_reason=stop 에
    # 추론 1,774토큰 / 예산 128,000토큰 이다 - 예산은 써보지도 않았다.
    # 그런데 여기서 바로 effort 를 내려버려서, 소유자가 거절한 품질
    # 저하(max → xhigh)가 **의도 없이** 일어나고 호출도 한 번 더 나갔다.
    # 3회차까지 7번. 먼저 **같은 effort 로** 다시 물어본다.
    SAME_TRIES = 3
    for eff in chain:
        tries = SAME_TRIES if eff == start else 1
        for t in range(tries):
            try:
                txt = ask(messages, reasoning=eff, **kw)
                if eff != start:
                    (LAST_USAGE if usage_out is None
                     else usage_out)["downgraded_from"] = start
                    print("   추론을 %s 에서 %s 로 내려 받았다 (%s)"
                          % (start, eff, last))
                return txt
            except _Starved as e:
                last = e
                print("   %s 가 본문 없이 돌아왔다 (%d/%d): %s"
                      % (eff, t + 1, tries, e))
    raise RuntimeError(
        "모든 추론 단계에서 본문이 비어 돌아왔다 (%s). 마지막: %s"
        % (", ".join(chain), last))


def ask(messages, max_tokens=None, temperature=0.2, reasoning=None,
        usage_out=None):
    # 절을 8 개씩 동시에 쓰면 LAST_USAGE 전역 하나를 여덟 스레드가 덮어쓴다.
    # 그러면 로그의 토큰 수가 어느 절 것인지 알 수 없다. 호출자가 자기 그릇을
    # 건네면 거기에 적는다.
    payload = {"model": MODEL, "messages": messages,
               "temperature": temperature,
               "max_tokens": max_tokens or MAX_TOKENS}
    eff = REASONING if reasoning is None else reasoning
    if eff:
        payload["reasoning_effort"] = eff
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API, data=body,
        headers={"Authorization": "Bearer %s" % key(),
                 "Content-Type": "application/json"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            ch = js["choices"][0]
            txt = ch["message"].get("content")
            u = js.get("usage", {}) or {}
            det = u.get("completion_tokens_details", {}) or {}
            dest = LAST_USAGE if usage_out is None else usage_out
            dest.clear()
            dest.update({
                # 누가 썼는지의 증거. 우리가 요청에 적은 MODEL 과 **서버가
                # 응답에 돌려준 모델 이름을 따로** 남긴다. 앞은 우리의 주장이고
                # 뒤가 증거다. 과제가 "보고서는 solar pro4 가 작성" 을 요구하므로
                # 둘이 어긋나면 그 자체로 보고해야 한다.
                "requested_model": MODEL,
                "served_model": js.get("model"),
                "response_id": js.get("id"),
                "created": js.get("created"),
                "reasoning_effort": payload.get("reasoning_effort", "off"),
                "prompt_tokens": u.get("prompt_tokens"),
                "completion_tokens": u.get("completion_tokens"),
                "reasoning_tokens": det.get("reasoning_tokens"),
                "finish_reason": ch.get("finish_reason"),
                "max_tokens": payload["max_tokens"]})
            # 다른 모델이 응답했으면 그 보고서는 과제 요구를 못 맞춘다.
            # 조용히 넘기지 않는다.
            served = str(js.get("model") or "")
            # **부분 문자열로 보면 같은 모델의 날짜 빌드를 다른 모델로 본다.**
            # 요청은 'solar-pro-4' 인데 서버는 'solar-pro4-260806' 을 돌려준다 -
            # 둘째 하이픈이 없는 같은 모델의 스냅샷이다. 그대로 비교해서 16개 절이
            # 통째로 멎었다. 하이픈과 밑줄을 지우고 접두사로 본다. 날짜 꼬리는
            # 받되 **다른 모델 이름은 그대로 막는다** - 과제가 작성자를 지정한다.
            norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
            if served and not norm(served).startswith(norm(MODEL)):
                # 작업 스레드 안이라 sys.exit 는 BaseException 으로 빠져나가
                # 절 하나가 "실패 이유 없이" 사라진다. 예외로 올려 C0 에 남긴다.
                raise RuntimeError(
                    "요청 모델 %r 인데 응답 모델은 %r 다. 과제는 보고서를 "
                    "solar pro4 가 쓰도록 요구한다." % (MODEL, served))
            # 추론이 예산을 다 먹으면 본문이 비어서 온다. 조용히 None 을
            # 넘기면 아래에서 AttributeError 로 터지고 원인이 안 보인다.
            if not txt:
                raise _Starved(
                    "본문 없이 응답했다 (finish_reason=%s, 추론 %s토큰 / "
                    "예산 %s토큰)"
                    % (ch.get("finish_reason"), det.get("reasoning_tokens"),
                       payload["max_tokens"]))
            return txt
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:200]
            if e.code in (429, 500, 502, 503) and i < 3:
                print("   HTTP %d, 재시도" % e.code)
                time.sleep(12 * (i + 1))
                continue
            raise RuntimeError("Upstage HTTP %d: %s" % (e.code, msg))
    raise RuntimeError("Upstage 응답 없음")


# ──────────────────────────────────────────────── 검사
# 쉼표는 **세 자리 묶음일 때만** 천 단위 구분자다. 첫 판은 `\d[\d,]*` 라서
# CSV 의 "1,10572" 를 한 덩어리로 먹었고, 그래서 내가 준 표의 숫자가 전부
# "지어낸 숫자"로 잡혔다.
NUM = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")


def numbers_in(text):
    """본문의 수치 토큰. 절 번호(1.1)와 그림 이름(F1)은 뺀다."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)       # 그림 링크
    t = re.sub(r"\]\([^)]*\)", " ", t)
    t = re.sub(r"^\s*#+\s*[\d.]+\s", " ", t, flags=re.M)  # 절 번호 제목
    # 본문 안의 절 상호참조도 숫자가 아니다. "the molecular side of section 4.5" 의
    # 4.5 가 "지어낸 숫자"로 잡혀 5회를 돌았다. 제목만 걸러내서는 모자랐다.
    # "\u00a74.2" 꼴도 절 상호참조다. 1회차에서 4.2 가 3.1 과 4.3 두 곳에 있다는
    # C8 지적으로 올라왔는데, 본문이 \u00a74.2 라고 가리킨 것뿐이었다.
    t = re.sub(r"\u00a7\s*\d+(?:\.\d+)?", " ", t)
    t = re.sub(r"\b(?:in |of |see )?[Ss]ections?\s+\d+(?:\.\d+)?"
               r"(?:\s*(?:and|to|-|,)\s*\d+(?:\.\d+)?)*", " ", t)
    # **\d 하나는 F1~F9 밖에 못 지운다.** F13 의 13 이 본문 수치로 남아,
    # 그림을 부르는 문장 하나가 번호 10~15 인 사실을 전부 쓴 것으로 읽혔다
    # (C3 가 사실 18건의 가드를 요구했다). C1 은 자기 쪽 scrub 으로 살아
    # 있었고 C3·C8·C13 만 샜다.
    t = re.sub(r"\bF\d+\b", " ", t)
    t = re.sub(r"\bT\d+\b", " ", t)
    t = re.sub(r"\bCYP\s?\d\w*", " ", t)                  # CYP3A4 등
    t = re.sub(r"\b(19|20)\d{2}-\d{2}-\d{2}\b", " ", t)     # ISO 날짜
    t = re.sub(r"\b(19|20)\d{2}\b", " ", t)               # 연도
    out = set()
    for m in NUM.findall(t):
        v = m.rstrip(".")
        if v and v not in {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0"}:
            out.add(v)
    return out


# 금지 표현이 **부정문 안**에 있으면 위반이 아니라 오히려 요구한 것이다.
# 첫 판은 이걸 구분하지 못해서 "never causes, proves or risk of" 와
# "not incidence, risk or causality" 를 전부 치명 위반으로 잡았다.
# 한계를 제대로 적은 문장을 벌주는 검사기는 검사기가 아니다.
# none/nothing 은 \bno\b 로 잡히지 않는다. "None of these findings is a claim
# about incidence" 가 부정문인데도 치명 위반으로 올라와 회차를 하나 버렸다.
# #31 과 같은 종류의 오탐이다.
NEGATION = re.compile(
    r"\b(not|never|no|none|nothing|cannot|can't|without|rather than|instead of|"
    r"neither|nor|"
    r"does not|do not|is not|are not|must not|avoid|unlike|absent|false)\b", re.I)


def sentences(text):
    t = re.sub(r"\s+", " ", text)
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]


STOP = set("a an the of to in on for and or but with by at as is are was were be "
           "been that this these those it its from than then so not no only which "
           "what when where who whose how any each both all more most less fewer "
           "one two three per such same other others into over under between among "
           "there here does do did has have had can could may might must should "
           "would will shall if because while about across against within without "
           "after before during through above below up down out off again further "
           "once also very much many few own too s t".split())


def check(md, facts, figs, forbidden, extra_numbers=frozenset(), tabs=()):
    issues = []

    # **폐기된 사실은 검사 어디에도 참여하지 않는다.** facts.json 은 98건 전부를
    # 싣고 그중 둘(CL091·CL092)이 `section: "superseded"` 다. section_caps() 와
    # body_sections() 는 그 둘을 거르는데 check() 는 거르지 않아서, 두 사실의
    # 수치 - 180 pairs, 114, 171, tau-b 0.515 따위 - 가 C1 의 허용 목록에
    # 들어가 있었다. 06 B5 는 바로 그 "180 pairs" 를 **치명**으로 금지한다.
    # 금지된 숫자를 검사기가 허용하고 있었다는 뜻이다. 같은 둘이 floor 에도
    # 들어가 C28 의 9,000단어 바닥을 넘기고 allowance 를 깎았다.
    # 한 줄로 거르면 allowed·floor·C3·_gt 가 모두 같이 고쳐진다.
    facts = [f for f in facts
             if str(f.get("section", "")) not in ("", "superseded")]

    # **참고문헌 목록은 본문 검사에서 떼어 낸다.** 02:275 와 06 A5b 가 목록을
    # 요구하는데, 목록을 붙이면 DOI·PMID·accession 이 전부 "지어낸 숫자"(C1,
    # 치명)로 올라오고, 같은 저자 문자열이 C24 에, 반복된 서지 줄이 C7b 에,
    # 긴 대시가 C12 에 걸린다. 모델은 생성된 파일을 고칠 수 없으므로 전부
    # 만족 불가능한 지적이다. 목록이 **있는지**만 보고, 나머지 검사는 본문만 본다.
    _rsplit = re.split(r"^#+\s*References\b", md, maxsplit=1, flags=re.M)
    refs_text = _rsplit[1] if len(_rsplit) > 1 else ""
    md = _rsplit[0]
    if not refs_text.strip():
        issues.append({
            "check": "C26_references_missing", "severity": "critical",
            "detail": "The report has no `### References` section. "
                      "02_structure_and_placement.md requires it and "
                      "06_review_checklist.md A5b makes it critical.",
            "fix": "Append the reference list transcribed from "
                   "refs/bibliography.md, under the heading `### References`, "
                   "after section 6."})
    else:
        # 본문이 쓴 굵은 키가 목록에 있는가. A5b 가 묻는 방향이다.
        # **굵게 쓴 키만 찾아서 조용했다.** 1회차 본문은 `(EFSA, PMID 32626259)`
        # 처럼 굵게 쓰지 않았고, 그래서 집합이 비어 이 검사가 통째로 통과했다.
        # A5c 가 묻는 것은 키가 목록의 키와 글자 그대로 같은가이지 굵기가 아니다.
        used = set(re.findall(r"\*\*\(([^)]{2,80})\)\*\*", md))
        # 쉼표만 보고 열었더니 `(ACC, in uM)` 과 잔기 목록까지 인용 키로 봤다.
        # 식별자가 든 괄호만 받는다.
        # 한 괄호에 키 둘을 세미콜론으로 묶어 쓴다:
        # `(BindingDB, DOI ...; BindingDB, DOI ...)`. 통째로 비교하면 둘 다
        # 목록에 있는데도 "없는 키" 로 올라온다. 세미콜론에서 쪼갠다.
        for blob in re.findall(r"\(([A-Z][^()]{3,140})\)", md):
            for k in blob.split(";"):
                k = k.strip()
                # 인용 키는 `(출처, 식별자)` 다. 식별자만 든 괄호 - 사실 문장의
                # `(DOI:10.7270/..., DOI:10.7270/...)` 같은 - 는 키가 아니다.
                if (re.search(r"\b(?:PMID|PMCID|DOI)\b|\bPMC\d", k)
                        and ", " in k
                        and not re.match(r"(?:PMID|PMC|DOI)\b", k)):
                    used.add(k)
        gone = sorted(k for k in used if k not in refs_text)
        if gone:
            issues.append({
                "check": "C26_citation_not_listed", "severity": "major",
                "detail": "These keys are cited in the body but do not appear "
                          "in the reference list: " + ", ".join(gone[:8]),
                "fix": "Copy each entry from refs/bibliography.md into the "
                       "reference list, character for character."})

    # 초안에 한글이 남았는가. 06 F1/F2 는 치명이고 SKILL.md:149 는 "이건 네가
    # 확인할 수 있다" 고 적는데, **확인하는 것이 아무것도 없었다.**
    _kr = re.findall(r"[\uac00-\ud7a3]+", md)
    if _kr:
        issues.append({
            "check": "C27_hangul_in_draft", "severity": "critical",
            "detail": "The draft contains Korean: " + ", ".join(sorted(set(_kr))[:8]),
            "fix": "The report body is English throughout. Rewrite those "
                   "sentences in English; do not leave a Korean gloss."})
    allowed = set(extra_numbers)
    for f in facts:
        allowed |= numbers_in(f["sentence"])
        allowed |= numbers_in(f.get("guard", ""))
    # 백분율,소수의 표기 흔들림을 허용하기 위해 정규화판도 넣는다
    norm = {a.replace(",", "") for a in allowed}

    # 그림,표 번호는 숫자가 아니라 이름표다. F14 나 Figure 14 의 14 를
    # 사실에 없는 수치로 잡으면 고칠 수 없는 치명 지적이 된다.
    md_nonum = re.sub(r"\b(?:F|Figure|Table|T)\s*\d+\b", " ", md, flags=re.I)
    # **인용 식별자도 수치가 아니다.** 01_required_content.md 가 본문 인용을
    # `(EFSA, PMID 32626259)`, `(RDKit 2026.09.2)`, `(EPA, EPA 738-R-06-004)`
    # 로 **요구하는데**, 그 안의 숫자가 전부 "지어낸 수치"(치명)로 올라왔다.
    # 1회차에서 25개가 그렇게 잡혔다 - DOI 접미사 007·045, 버전 09.2,
    # DOI 접두사 10.7270 따위다. 요구한 것을 벌주면 모델은 고칠 수 없다.
    # 참고문헌 목록을 제목에서 끊어 낸 것과 같은 이유다.
    md_nonum = re.sub(r"\*\*\([^)]{2,90}\)\*\*", " ", md_nonum)
    md_nonum = re.sub(r"\((?:[^()]*\b(?:PMID|PMC|DOI|doi|ISBN|accession)\b"
                      r"[^()]*)\)", " ", md_nonum)
    md_nonum = re.sub(r"\b(?:PMID|PMC|DOI|doi)\s*:?\s*[\w./-]+", " ", md_nonum)
    md_nonum = re.sub(r"\b(?:RDKit|gnina|Open Babel|OpenBabel)\s*v?[\d.]+",
                      " ", md_nonum)
    md_nonum = re.sub(r"\bEPA\s+[\dA-Z-]+R?-[\dA-Z-]+\b", " ", md_nonum)
    md_nonum = re.sub(r"\(?\bCL\d{3}\b\)?", " ", md_nonum)   # C14 가 이름으로 잡는다
    invented = []
    for n in sorted(numbers_in(md_nonum)):
        if n in allowed or n.replace(",", "") in norm:
            continue
        invented.append(n)
    if invented:
        issues.append({"check": "C1_invented_numbers", "severity": "critical",
                       "detail": "These figures appear in the draft but in no fact "
                                 "sentence: %s" % ", ".join(invented[:25]),
                       "fix": "Remove each one or replace it with the exact wording of "
                              "the fact that supplies it. Do not round or recompute."})

    # C2 는 **단언문**에서만, **단어 단위로** 잡는다.
    #  * 부정문 안의 같은 단어는 요구된 한계 서술이다.
    #  * 부분 문자열로 찾으면 "provenance" 가 "proven" 에 걸린다. 실제로 걸렸고,
    #    5회를 돌 동안 모델은 고칠 수 없는 지적을 받고 있었다.
    #  * 표 행(|...|)은 내가 CSV 로 준 내 텍스트다. 모델의 문장이 아니다.
    # **가드 자체는 검사 대상이 아니다.** 금지어를 쓰지 말라는 규칙의 예외가
    # 바로 가드다 - 04_voice.md 는 CL039 의 "clinically significant CYP3A4
    # inhibitor ... would set aside a regulator's finding" 와 CL077 의 "read
    # causation backwards" 를 **허용된 부인 형식으로 그대로 인용한다.** 그런데
    # 두 문장 다 부정어가 없어서 NEGATION 에 걸리지 않고, 모델은 가드를 고쳐야만
    # 치명 지적을 지울 수 있는데 가드를 고치는 것은 그 자체로 치명이다.
    # 만족 불가능한 지적이었다. 사실의 guard 와 많이 겹치는 문장은 건너뛴다.
    # **가드를 통째로 비교하면 희석된다.** CL077 의 가드는 두 문장이고, 금지어가
    # 든 것은 둘째 문장뿐이라 전체 집합과의 겹침이 0.55 에 못 미쳤다. 문장 단위로 쪼갠다.
    _gt = [set(re.sub(r"\W+", " ", g.lower()).split()) - STOP
           for f in facts for g in sentences(f.get("guard") or "") if g.strip()]
    def _from_guard(sent):
        t = set(re.sub(r"\W+", " ", sent.lower()).split()) - STOP
        if not t:
            return False
        return any(g and len(t & g) / max(len(t), len(g)) >= 0.55 for g in _gt)

    bad = []
    prose = "\n".join(l for l in md.split("\n") if not l.lstrip().startswith("|"))
    for sent in sentences(prose):
        if NEGATION.search(sent) or _from_guard(sent):
            continue
        for ph in forbidden["never_write"]:
            if re.search(r"\b%s\b" % re.escape(ph), sent, re.I):
                bad.append((ph, sent[:140]))
    if bad:
        issues.append({"check": "C2_forbidden_phrases", "severity": "critical",
                       "detail": "Asserted (not disclaimed) forbidden phrasing: "
                                 + " | ".join('"%s" in: %s' % b for b in bad[:6]),
                       "fix": "Rewrite those sentences using: %s"
                              % ", ".join(forbidden["write_instead"][:4])})

    missing_guard = []
    paras = [p for p in md.split("\n\n") if p.strip()]
    for f in facts:
        core = numbers_in(f["sentence"])
        if not core or not f.get("guard"):
            continue
        used = [i for i, p in enumerate(paras) if core & numbers_in(p)]
        if not used:
            continue
        # 절차 절(3장)의 사실은 수치를 한정하지 않으므로, 가드가 문서 어딘가에
        # 있으면 족하다. 여기서 또 요구하면 공유 가드의 사본이 하나 더 늘고
        # C13 과 부딪힌다.
        gw = {w for w in re.findall(r"[a-z]{6,}", f["guard"].lower())}
        need = max(3, len(gw) // 6) if len(gw) >= 5 else max(2, len(gw) - 1)
        if str(f.get("section", "")).startswith("3."):
            doc = set(re.findall(r"[a-z]{6,}", md.lower()))
            if len(gw & doc) >= need:
                continue
        ok = False
        for i in used:
            ctx = " ".join(paras[i:i + 2]).lower()
            if len(gw & set(re.findall(r"[a-z]{6,}", ctx))) >= need:
                ok = True
                break
        if not ok:
            missing_guard.append(f)
    if missing_guard:
        _mg = "; ".join(
            '§%s, the sentence beginning "%s", needs the guard "%s"'
            % (x.get("section", "?"),
               " ".join((x.get("sentence") or "").split()[:8]),
               " ".join((x.get("guard") or "").split()[:28]))
            for x in missing_guard[:4])
        issues.append({"check": "C3_missing_guards", "severity": "major",
                       "detail": "%d statement(s) are written without the guard "
                                 "that belongs with them. %s"
                                 % (len(missing_guard), _mg),
                       "fix": "Put each guard in the same paragraph as the "
                              "sentence it guards, or the next one. You may "
                              "reword it into the paragraph's flow, but every "
                              "limit and every number in it must survive. If "
                              "several facts in one paragraph share the same "
                              "guard, write it once for all of them: one "
                              "statement satisfies this check for every fact "
                              "in that paragraph, and repeating it is a "
                              "repeated sentence, which is its own failure."})

    # **표 5개는 아무 검사도 받지 않았다.** table_manifest.json 은 프롬프트에만
    # 들어가고 check() 에는 넘어오지도 않았는데, 06 E1(15 그림과 5 표가 모두
    # 나온다)과 E6(번호로 가리킨다)은 둘 다 치명이다. 그림 쪽 C5/C5b 를 그대로 본뜬다.
    # **자리표시자 줄과 본문 언급을 따로 본다.** 번호가 어디든 한 번 보이면
    # 통과시키면, 본문이 "T3 는 ..." 이라고 부르기만 하고 표를 안 꽂아도
    # 조용하다. 그림 쪽 C5(배치)/C5b(참조)와 같은 두 갈래로 간다.
    placed = lambda n: re.search(r"^\s*\*\*\s*(?:%s|Table %s)\s*[:.]"
                                 % (n, n[1:]), md, re.M)
    notab = [t["number"] for t in tabs if not placed(t["number"])]
    _tbody = "\n".join(l for l in md.split("\n")
                       if not re.match(r"^\s*\*\*\s*[FT]\d+\s*[:.]", l))
    unreft = [t["number"] for t in tabs
              if t["number"] not in notab
              and not re.search(r"\b(?:%s|Table %s)\b"
                                % (t["number"], t["number"][1:]), _tbody)]
    if unreft:
        issues.append({"check": "C5e_tables_not_referenced", "severity": "critical",
                       "detail": "These tables are placed but never named in the "
                                 "prose: %s" % ", ".join(unreft),
                       "fix": "Name the table in the sentence that uses it. A table "
                              "the text never points at is an orphan."})
    if notab:
        issues.append({"check": "C5c_tables_missing", "severity": "critical",
                       "detail": "These tables never appear in the draft: %s"
                                 % ", ".join(notab),
                       "fix": "Place each one as a `**T<n>: <title>**` line in the "
                              "section table_manifest.json gives, with its "
                              "explanation immediately below it."})
    # **손으로 친 마크다운 파이프 표는 워드 파일에 한 글자도 안 들어간다.**
    # 70_render_report.py 는 `|` 로 시작하는 줄을 버리고(그 자리에 CSV 에서
    # 읽은 진짜 표를 꽂는다), 표를 찾는 단서는 `**T<n>: <제목>**` 캡션 줄
    # 하나뿐이다. 그러니 초안이 표를 파이프로 적어 두면 C5c 는 캡션이 없다고
    # 잡거나, 캡션과 파이프를 둘 다 적었으면 조용히 통과시키고 렌더러가
    # 파이프 쪽을 버린다. 그림 쪽 C5f 와 같은 구멍이 표 쪽에도 있었다.
    _pipe = [l for l in md.split("\n")
             if re.match(r"^\s*\|", l) and l.count("|") >= 3]
    if _pipe:
        issues.append({"check": "C5g_table_typed_as_markdown", "severity": "critical",
                       "detail": "The draft types %d Markdown pipe-table row(s), "
                                 "beginning: %s. The renderer discards every line "
                                 "that starts with a pipe and builds the table from "
                                 "the CSV instead, so these rows reach the Word file "
                                 "as nothing at all."
                                 % (len(_pipe), _pipe[0].strip()[:90]),
                       "fix": "Delete the pipe rows. A table is placed with one line, "
                              "`**T<n>: <the title from table_manifest.json>**`, and "
                              "the sentences that read it immediately below. The "
                              "renderer fills the rows from report/tables/<file>; do "
                              "not transcribe them."})

    for t in tabs:
        want = str(t.get("section", ""))
        if t["number"] in notab or not want:
            continue
        sec_txt = re.search(r"^#+\s*(?:Section\s*|\u00a7\s*)?%s\b.*?(?=^#+\s|\Z)"
                            % re.escape(want), md, re.M | re.S)
        if sec_txt and not re.search(r"\b(?:%s|Table %s)\b"
                                     % (t["number"], t["number"][1:]),
                                     sec_txt.group(0)):
            issues.append({
                "check": "C5d_table_in_wrong_section", "severity": "major",
                "detail": "%s is not in section %s, where its manifest placement "
                          "puts it." % (t["number"], want),
                "fix": "Move the `**%s: ...**` line into section %s."
                       % (t["number"], want)})

    # **두 번이나 틀렸던 숫자를 지시로만 막고 있었다.** B3 과 03:110 이 "44
    # databases" 와 "22 databases" 를 금지하는데, 정작 초안을 검사하는 쪽에는
    # 그 시험이 없었다. 이 프로젝트에서 실제로 두 번 틀린 바로 그 숫자다.
    _ADJ = (r"(?:\s+(?:distinct|different|external|separate|source|public"
            r"|individual|unique|discrete|curated|named))*")
    for wrong, why in ((r"\b44" + _ADJ + r"\s+(?:data\s?bases|databases|data sources)\b",
                        "44 is the number of access-route strings, not databases"),
                       (r"\b22" + _ADJ + r"\s+(?:data\s?bases|databases|data sources)\b",
                        "22 counts this project's derived layer and the chemical "
                        "list the course supplied as databases"),
                       (r"\b(?:15|27|30)" + _ADJ + r"\s+(?:data\s?bases|databases|data sources)\b",
                        "the count of databases carrying evidence is 20; 15, 27 "
                        "and 30 are other things entirely and B5 forbids any of "
                        "them as a database count"),
                       (r"\b45" + _ADJ + r"\s+(?:access routes|routes)\b",
                        "45 is T1's whole route sum including the derived layer; "
                        "01_required_content.md forbids naming it in prose, and "
                        "the external count is 40"),
                       (r"\b44\s+(?:distinct\s+)?(?:external\s+)?access routes\b",
                        "40 external access routes is the current count; 44 is "
                        "the evidence table's source_db strings, 4 of them derived")):
        m = None
        for _sent in sentences(prose):
            _m = re.search(wrong, _sent, re.I)
            if _m and not _from_guard(_sent):
                m = _m
                break
        if m:
            issues.append({
                "check": "C16_inflated_source_count", "severity": "critical",
                "detail": "The draft writes '%s'. %s." % (m.group(0), why),
                "fix": "Write 20 external databases reached through 40 access "
                       "routes, as the section 2.1 fact and its guard give them."})

    # sentinel 이 초안까지 흘러가도 잡는 것이 없었다. C4·C5 는 치명이다.
    for sent in ("UNTRANSLATED", "UNDESCRIBED"):
        if sent in md:
            bad_s = [s.strip() for s in sentences(md) if sent in s][:3]
            issues.append({
                "check": "C17_sentinel_in_draft", "severity": "critical",
                "detail": "A %s marker reached the draft: %s"
                          % (sent, " / ".join(bad_s)),
                "fix": "That marker means the skill is missing a translation or "
                       "a description. Report it and stop; do not write around "
                       "it and do not invent the missing text."})

    # **절 목록을 손으로 적지 않는다.** 이 목록은 구조 개편 전 번호(5.1, 5.2)
    # 로 남아 있었다. 02 는 5 장에 소절이 없다고 적으므로 5.1 과 5.2 는 영원히
    # 없고, 그래서 이 검사는 매 회차 같은 지적을 올려 **통과가 불가능했다.**
    # 게다가 4.4~4.7 이 빠져 있어서, 필수인 조합 절이 없어도 조용히 통과했다.
    # 사실 등록부가 정한 절을 그대로 쓴다.
    sec_list = body_sections(facts)
    need = list(sec_list)
    # **부분 문자열로 보면 "5" 는 어떤 초안에서도 발견된다.** 5 장(Discussion)이
    # 통째로 빠져도 C4 가 조용했다. 5 장은 다른 절에서 오는 가드 셋이 내리는
    # 자리라, 조용히 빠지면 치명 C2/C3 셋이 같이 묻힌다. 제목으로 본다.
    absent = [s for s in need
              if not re.search(r"^#+\s*(?:Section\s*|\u00a7\s*)?%s\b"
                               % re.escape(s), md, re.M)]
    if absent:
        issues.append({"check": "C4_structure", "severity": "major",
                       "detail": "Missing numbered subsections: %s" % ", ".join(absent),
                       "fix": "The headings are in 02_structure_and_placement.md, not in SKILL.md. You are asked for one section at a time, so if a heading is reported missing here it is the form that is wrong, not the content: write it as `## <number> <title>`, taking the number and title from that file."})

    nofig = [f["number"] for f in figs
             if f["file"] not in md and f["number"] not in md]
    # C5b 그림을 본문이 이름으로 가리켰는가. 링크만 꽂혀 있고 본문이 한 번도
    # "F4" 라고 부르지 않으면, 그림은 글 사이에 떨어져 있을 뿐 어느 주장을
    # 받치는지 독자가 알 수 없다. SKILL.md 가 요구하는데 검사가 없었다.
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    # 06 E6 은 "번호로 가리킨다" 이지 매니페스트 철자를 강요하지 않는다.
    # 1회차 본문은 "Figure 3 shows ..." 로 썼는데 `\bF3\b` 만 찾아 열 장이
    # "한 번도 불리지 않았다" 로 올라왔다. 두 철자 다 받는다.
    unref = [f["number"] for f in figs
             if not re.search(r"\b(?:%s|Figure\s+%s)\b"
                              % (f["number"], f["number"][1:]), body, re.I)]
    if unref:
        issues.append({"check": "C5b_figures_not_referenced", "severity": "critical",
                       "detail": "These figures are placed but never named in the "
                                 "prose: %s" % ", ".join(unref),
                       "fix": "Name the figure in the sentence that uses it, e.g. "
                              "\"...only over pairs both methods can score (F4).\" "
                              "A figure the text never points at is an orphan."})

    if nofig:
        issues.append({"check": "C5_figures", "severity": "major",
                       "detail": "Figures never placed: %s" % ", ".join(nofig),
                       "fix": "Embed each with its manifest file path and refer to it "
                              "in the surrounding text."})

    # C5f 그림이 **마크다운 이미지 문법으로** 꽂혔는가. C5 는 번호만 보므로
    # 본문이 "F5" 라고 부르기만 해도 통과한다. 그래서 스킬만 넣고 돌린 회차는
    # 15장을 전부 `[Figure: see report/figures]` 같은 자리표시 줄로 쓰고
    # 검사를 통과했고, **렌더러가 그림 0장짜리 docx 를 냈다.** 렌더러는
    # `![caption](path)` 만 그림으로 본다(70_render_report.py:132). 번호를
    # 부르는 것과 그림을 꽂는 것은 다른 일이고, 둘 다 필요하다.
    links = dict((m.group(2).strip(), m.group(1))
                 for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", md))
    noembed = [f["number"] for f in figs
               if not any(f["file"] in p for p in links)]
    if noembed:
        issues.append({"check": "C5f_figure_not_embedded", "severity": "critical",
                       "detail": "These figures are named in the prose but never "
                                 "embedded as an image, so the Word file renders "
                                 "without them: %s" % ", ".join(noembed),
                       "fix": "Place each on its own line as "
                              "![<number>: <title>](report/figures/<the file field "
                              "from figure_manifest.json>), then the caption, then "
                              "the sentences that explain it. A line that only says "
                              "a figure belongs here, or a bare caption, puts no "
                              "picture in the document."})

    # **E2 는 치명인데 그림 쪽에는 그 검사가 없었다.** 표는 C5d·C11 두 갈래로
    # 절을 보는데 그림은 하나도 없다. 그리고 70_render_report.py 는 그림을
    # **나타난 순서대로 다시 번호 매긴다** - 그래서 F9 를 4.5 에 꽂으면 조용히
    # 다른 번호의 그림이 되고, 본문이 부르는 번호와 그림이 어긋난다. 눈에
    # 보이는 경고가 하나도 없이 어긋나므로 치명으로 잡는다.
    for f in figs:
        want = str(f.get("section", ""))
        if f["number"] in nofig or not want:
            continue
        if f["file"] not in md:
            continue          # 아예 안 박혔다. 그건 C5f 의 몫이다.
        _m = re.search(r"^(?:#+|\*\*)\s*(?:Section\s*|§\s*)?%s\b.*?"
                       r"(?=^(?:#+|\*\*)\s*(?:Section\s*|§\s*)?\d"
                       r"|^#+\s*References\b|\Z)"
                       % re.escape(want), md, re.M | re.S)
        sec_txt = _m.group(0) if _m else ""
        if sec_txt and f["file"] not in sec_txt:
            issues.append({
                "check": "C5h_figure_in_wrong_section", "severity": "critical",
                "detail": "%s is embedded outside section %s, where "
                          "figure_manifest.json places it."
                          % (f["number"], want),
                "fix": "Move the `![%s: ...](%s)` line into section %s. The renderer "
                       "numbers figures by the order they appear, so a figure in the "
                       "wrong section silently becomes a figure with the wrong number."
                       % (f["number"], f["file"], want)})

    # C7 같은 문단을 두 번 쓰지 않았는가. 1회차에서 한 문단이 그대로 두 번 나왔고,
    # 한계 문장만 모아 쌓아 놓은 문단도 있었다. 둘 다 읽는 사람에게 손해다.
    seen, dup = {}, []
    for par in paras:
        k = re.sub(r"\W+", " ", par.lower()).strip()
        if len(k) < 120:
            continue
        if k in seen:
            dup.append(par[:90])
        seen[k] = 1
    # C7b 한 문단 안에서 같은 문장을 두 번 쓴 경우. C7 은 문단 단위로 비교해서,
    # 문단 **안쪽**의 말더듬이는 통과시켰다. 실제로 3.2 절이 가드 두 문장을
    # 그대로 이어 붙여 두 번 말한 채로 "지적 0건" 을 받았다. 읽는 사람은 그
    # 자리에서 보고서를 믿지 않게 된다.
    stut = []
    for par in paras:
        seen_s = {}
        for sent in sentences(par):
            k = re.sub(r"\W+", " ", sent.lower()).strip()
            if len(k) < 40:
                continue
            if k in seen_s:
                stut.append(sent[:90])
            seen_s[k] = 1
    if stut:
        issues.append({"check": "C7b_repeated_sentence", "severity": "critical",
                       "detail": "These sentences are written twice inside one "
                                 "paragraph: %s" % " | ".join(stut[:3]),
                       "fix": "Delete the second copy. A guard is stated once, beside "
                              "the number it qualifies."})

    if dup:
        issues.append({"check": "C7_duplicated_paragraphs", "severity": "major",
                       "detail": "These paragraphs appear more than once: %s"
                                 % " | ".join(dup[:4]),
                       "fix": "Keep each passage once, in the section where it belongs. "
                              "Do not repeat a Results paragraph in the Discussion, and "
                              "do not collect every limitation into one block: each "
                              "limitation belongs beside the number it qualifies."})

    # C8 Discussion 이 Results 의 숫자를 다시 쓰지 않았는가.
    # C7(완전 동일 문단)은 줄바꿈만 달라도 통과시킨다. 실제 초안에서 5.2 가
    # 4.2 의 tau-b 0.09 / -0.18 / 겹침 0 을 문장만 바꿔 그대로 반복했다.
    # 같은 숫자를 두 장에서 다시 읽히게 하는 것이 여기서 막으려는 일이다.
    # C8 도 인용 식별자를 수치로 보면 안 된다. 1회차에서 DOI 접두사 10.7270 과
    # 22806 이 "4.3 과 4.4 두 절에 같은 숫자" 로 올라왔다 - 같은 논문을 두 번
    # 인용한 것뿐이다. C1 이 쓰는 scrub 을 그대로 쓴다.
    md_c8 = md_nonum

    def section(md_text, head):
        # 종료 패턴이 `#` 하나만 받아, 모델이 제목 깊이를 바꾸면 절을
        # 못 찾고 고칠 수 없는 지적을 돌려줬다 (#76 에서 네 회차를 태웠다).
        # 깊이를 보지 않고 "다음 번호 붙은 제목" 에서 끊는다.
        # 깊이만 고쳤고 **접두사는 못 고쳤다.** "## Section 4.3 ..." 이나
        # "## \u00a74.3 ..." 이면 여기서 ""를 돌려주는데, 02·05·06 이 본문 내내
        # \u00a74.3 으로 적으므로 모델이 베끼기 쉬운 쪽이 그쪽이다. ""를 받으면
        # C18(치명)·C8·C23 이 **조용히 통과한다.** 침묵이 제일 위험한 실패다.
        # **굵은 글씨 소제목도 받는다.** `#` 만 받던 동안, 모델이 `02` 가 쓰는
        # 꼴 그대로 `**4.4 The named combination.**` 라고 적으면 여기서 ""를
        # 돌려줬고 C8·C18·C23·C30·C31 이 전부 조용히 통과했다. `02` 자신이
        # 소제목을 굵은 줄로 적으므로 모델이 베끼기 쉬운 쪽이 바로 그 꼴이다.
        # 2026-12-20 감사가 짚었고 재현했다.
        m = re.search(r"^(?:#+|\*\*)\s*(?:Section\s*|§\s*)?%s\b.*?"
                      r"(?=^(?:#+|\*\*)\s*(?:Section\s*|§\s*)?\d"
                      r"|^#+\s*References\b|\Z)"
                      % head, md_text, re.M | re.S)
        return m.group(0) if m else ""

    # 격자 크기 180, 임계값 80%, 채점 가능 81쌍 같은 기준 수량은 두 장에 나와도
    # 반복이 아니다. 그래서 결과가 아닌 사실(1~3장)과 한계 문장, T1 의 숫자는 뺀다.
    structural = set(extra_numbers)
    for f in facts:
        if not f.get("is_result", True):
            structural |= numbers_in(f["sentence"])
        structural |= numbers_in(f.get("guard", ""))
        # 6장이 **집인** 사실은 6장에서 제 수치를 말해도 반복이 아니다.
        # C8 은 맨 숫자만 비교하므로, 값이 우연히 같으면 서로 상관없는 두 사실이
        # 충돌한다. 실제로 "공유 CYP 쌍 19개"(6.1 이 집)와 "기대 절반 미만
        # 19쌍"(4.2)이 값이 같다는 이유만으로 걸렸다. 모델은 고칠 길이 없었다.
        if str(f.get("section", "")).startswith("6"):
            structural |= numbers_in(f["sentence"])
    # **맨 숫자를 비교하므로 서로 상관없는 두 사실이 값으로 충돌한다.** 6장 사실만
    # 빼 두었더니 42(2.3 의 relation type 수 / 4.3), 75(4.7 의 연령대 / 1.3),
    # 95(4.7 의 신뢰구간 / 1.3)가 걸렸다. 어느 쪽을 지워도 그 절이 집인 필수
    # 사실이 빠지므로 모델에게는 고칠 길이 없다. 두 개 이상의 사실 문장에
    # 나오는 값은 그 자체로 어느 한 절의 결과값이 아니다.
    _seen = {}
    for f in facts:
        for v in numbers_in(f["sentence"]):
            _seen[v] = _seen.get(v, 0) + 1
    structural |= {v for v, c in _seen.items() if c > 1}

    # **B8 이 실제로 금하는 것을 센다.** 예전 이 검사는 4 장의 숫자가 6 장에
    # 다시 나오는지 봤다. 그때는 6 장이 Discussion 이었다. 지금 구조에서 5 가
    # Discussion 이고 6 은 Conclusion 인데, `02` 와 B8 은 **둘 다** 숫자를 다시
    # 말하는 것을 허용한다 - 한계를 "걷히면 결론이 어떻게 달라지는가" 로 쓰려면
    # 그 크기를 말해야 하고, 결론은 자기 절이 이미 준 숫자를 다시 든다. 그래서
    # 옛 검사를 5 로 옮기면 주석이 옳다고 적어 둔 바로 그 문장을 잡는다.
    # 금지되는 것은 **본문 절 두 곳에 같은 숫자가 나오는 것**이다. 초록(0)과
    # 결론(6)은 재진술이 일인 절이라 빼고 센다.
    body_secs = [s for s in sec_list if s not in ("0", "6")]
    where = {}
    for s in body_secs:
        t = section(md_c8, s)
        if not t:
            continue
        for n in numbers_in(t) - structural:
            where.setdefault(n, []).append(s)
    twice = {n: ss for n, ss in where.items() if len(ss) > 1}
    if twice:
        issues.append({
            "check": "C8_number_in_two_sections", "severity": "major",
            "detail": "These figures appear in more than one body section, which "
                      "B8 allows only for the Conclusion: "
                      + "; ".join("%s in %s" % (n, ", ".join(ss))
                                  for n, ss in sorted(twice.items())[:12]),
            "fix": "Each number belongs to the one section that owns its fact. "
                   "Leave it there and refer to that section instead of "
                   "restating the figure."})

    # C9(5장의 글자 수량 금지)는 **철회했다.** 그 검사는
    #   * 내가 SKILL 에 모범 예시로 적은 "under the two methods" 를 반려했고,
    #   * 사실 문장에 그대로 있는 "the two strongest raw signals" 도 반려했다.
    # 정당한 영어를 금지하는 검사는 모델을 막다른 길에 몰아넣는다. twenty->two
    # 같은 수량 변조는 기계로 잡는 대신 SKILL 에서 금지하고, 산출물을 읽어서 본다.
    # 자동 검사가 못 보는 것이 있다는 사실 자체를 보고서 2.3 에 적는다.

    # C10 이름 붙은 분자 실체를 지어내지 않았는가.
    # numbers_in() 이 CYP3A4 같은 토큰을 숫자 검사에서 제외하는데(절 번호,유전자명과
    # 섞이기 때문), 그 결과 **이름 자체가 어느 검사에도 걸리지 않는 사각지대**가 됐다.
    # 실제로 모델이 "Both drugs are recorded substrates of CYP3A4" 를 써 넣었다.
    # 어느 사실도 특정 아이소폼을 지명하지 않는다, 지어낸 주장이다.
    ENT = re.compile(r"\bCYP\d[A-Z]?\d*\b|\bSLC\w+\b|\bABC[B-G]\d\b", re.I)
    known = set()
    for f in facts:
        known |= {e.upper() for e in ENT.findall(f["sentence"] + " " + f.get("guard", ""))}
    known |= {e.upper() for e in ENT.findall(" ".join(
        str(v) for fig in figs for v in fig.values()))}
    prose_only = "\n".join(l for l in md.split("\n") if not l.lstrip().startswith("|"))
    made_up = sorted({e.upper() for e in ENT.findall(prose_only)} - known)
    if made_up:
        issues.append({
            "check": "C10_named_entity_not_in_facts", "severity": "critical",
            "detail": "These enzymes or transporters are named in the draft but in no "
                      "fact: %s" % ", ".join(made_up),
            "fix": "Remove the name. The facts speak of 'a cytochrome P450 isoform' "
                   "without identifying which one, because the pair-level result does "
                   "not identify one. Naming an isoform asserts something the data do "
                   "not say."})

    # C11 두 표가 정해진 절에 있는가. 초안이 T1(출처)을 2.3(검증 장치) 안에 넣은 적이
    # 있다. 렌더러는 자리표시자를 만난 곳에 표를 꽂으므로, 틀린 절에 들어가면 그대로
    # 틀린 자리에 실린다.
    # 매니페스트는 표를 T1~T5 로 부르고 06 E7 과 04_voice.md 가 그 이름을
    # 요구한다. "Table 1" 만 찾던 검사는 **규정대로 쓴 초안에서는 영원히 침묵했다.**
    for tag, want in (("T1", "2.1"), ("T2", "2.3")):
        alt = r"\*\*(?:%s|Table %s)\b" % (tag, tag[1:])
        m = re.search(r"^#+\s*(?:Section\s*|\u00a7\s*)?%s\b.*?(?=^#+\s|\Z)"
                      % re.escape(want), md, re.M | re.S)
        if m and re.search(alt, md) and not re.search(alt, m.group(0)):
            issues.append({
                "check": "C11_table_in_wrong_section", "severity": "major",
                "detail": "%s is not in section %s, where its manifest "
                          "placement puts it." % (tag, want),
                "fix": "Move the `**%s: ...**` placeholder line into section %s."
                       % (tag, want)})

    # C12 키보드로 치지 않는 문자가 섞였는가. 긴 대시와 중앙점은 사람이 글을 쓸 때
    # 거의 쓰지 않아서, 보는 사람에게 기계가 쓴 글이라는 표시로 읽힌다.
    TYPO = {"\u2014": "em dash", "\u2013": "en dash", "\u00b7": "middle dot",
            "\u2022": "bullet", "\u2026": "ellipsis",
            "\u2018": "curly quote", "\u2019": "curly apostrophe",
            "\u201c": "curly quote", "\u201d": "curly quote"}
    found = sorted({v for k, v in TYPO.items() if k in md})
    if found:
        issues.append({
            "check": "C12_non_keyboard_characters", "severity": "major",
            "detail": "The draft uses characters a person would not type: %s"
                      % ", ".join(found),
            "fix": "Use a plain hyphen -, a comma, three full stops, or straight "
                   "quotes. Better, recast the sentence: one that needed a long dash "
                   "usually wanted two sentences."})

    # C13 같은 가드를 몇 번이고 되풀이한 경우. 가드는 수치 옆에 한 번 서는
    # 것이지, 글 전체에 뿌리는 것이 아니다. "FAERS has no exposure denominator"
    # 가 네 번 나온 초안이 지적 0건을 받았다. 네 사실이 저마다 같은 가드를
    # 들고 있어서인데, 짧은 보고서에서 같은 단서를 다섯 번 말하면 그 단서가
    # 오히려 묽어진다.
    # 한 가드를 여러 사실이 공유하면, 그 사실들이 사는 결과 절마다 한 번씩은
    # 서야 한다. 상한을 2 로 고정하면 C3 와 부딪힌다. 결과 절의 수에 1 을 더해
    # (연구 전체를 규정하는 1.2 의 한 번) 상한으로 삼는다.
    homes = {}
    for f in facts:
        g = (f.get("guard") or "").strip()
        if len(g) < 60:
            continue
        sec = str(f.get("section", ""))
        homes.setdefault(g, set())
        if f.get("is_result", True):
            homes[g].add(sec)
    over, seen_guard = [], set()
    for f in facts:
        g = (f.get("guard") or "").strip()
        if len(g) < 60:
            continue
        GUARD_CAP = max(2, len(homes.get(g, ())),
                        sum(1 for x in facts if (x.get("guard") or "").strip() == g))
        first = sentences(g)[0] if sentences(g) else g
        key = re.sub(r"\W+", " ", first.lower()).strip()
        if len(key) < 40:
            continue
        if first[:70] in seen_guard:
            continue                      # 같은 가드를 사실 수만큼 또 세지 않는다
        seen_guard.add(first[:70])
        gw = set(key.split()) - STOP
        n = 0
        for sent in sentences(md):
            sw = set(re.sub(r"\W+", " ", sent.lower()).split()) - STOP
            # 0.65 는 느슨해서 FAERS 를 언급할 뿐인 다른 문장까지 끌어왔다
            # (3개 사실이 쓰는 가드를 7번으로 셌다). 거의 그대로 다시 쓴
            # 경우만 잡는다.
            if gw and sw and len(gw & sw) / max(len(gw), len(sw)) >= 0.80:
                n += 1
        if n > GUARD_CAP:
            over.append("\"%s\" appears %d times; at most %d"
                        % (first[:70], n, GUARD_CAP))
    if over:
        issues.append({"check": "C13_guard_repeated", "severity": "major",
                       "detail": "These guards are stated more than %d times: %s"
                                 % (GUARD_CAP, " | ".join(over[:3])),
                       "fix": "State the guard beside the number it qualifies and in "
                              "section 1.2 if it frames the whole study. Do not restate "
                              "it in a procedure section where it qualifies nothing."})

    # C14 작업 비계가 본문에 남은 경우. 초안 하나가 "Guard: ..." 를 25곳에
    # 라벨로 달고 나왔다. 가드는 **문장으로 녹여 쓰는 것**이지 이름표를 붙이는
    # 것이 아니다. 읽는 사람에게는 보고서가 아니라 작업 파일로 보인다.
    # **주장 번호가 본문에 24곳 나왔다.** `(CL007)` 처럼 괄호에 넣어 인용처럼
    # 썼는데, 이것은 작업 파일의 내부 번호이고 독자에게는 아무 뜻도 없다.
    # 비계로 이름 지어 잡지 않으면 C1 이 007·045·081 을 "지어낸 수치" 로
    # 올려서, 모델은 고칠 곳을 못 찾는다. **지적은 고칠 수 있는 말로 해야 한다.**
    SCAFFOLD = [r"\bCL\d{3}\b",
                r"^\s*\**\s*Guard\s*:", r"^\s*\**\s*Fact\s*:",
                r"^\s*\**\s*Source\s*:", r"^\s*\**\s*Limitation\s*:",
                r"^\s*\**\s*Caveat\s*:", r"\bfacts\.json\b",
                r"^\s*\**\s*id\s*:"]
    found_sc = []
    for pat in SCAFFOLD:
        n = len(re.findall(pat, md, re.M | re.I))
        if n:
            _hits = re.findall(pat, md, re.M | re.I)
            _shown = sorted({h if isinstance(h, str) else h[0]
                             for h in _hits if h})[:8]
            found_sc.append("%s (%d%s)"
                            % (pat.strip("^\\s*"), n,
                               ": " + ", ".join(_shown) if _shown else ""))
    if found_sc:
        issues.append({"check": "C14_scaffolding_in_prose", "severity": "critical",
                       "detail": "The draft carries working labels into the report: %s"
                                 % ", ".join(found_sc),
                       "fix": "Write the guard as a sentence in the paragraph, with no "
                              "label. \"FAERS has no exposure denominator, so this is "
                              "disproportionality in reporting\" is a sentence; "
                              "\"Guard: FAERS has no exposure denominator\" is a note "
                              "to yourself."})

    # C15 초록. 스킬이 "150단어 이내 한 문단, 1장 앞" 을 요구한다.
    # C24 숫자 없는 주장의 반복. (C16 은 자료원 개수 검사가 이미 쓴다.)
    # C8 은 숫자만 보기 때문에 숫자가 없는
    # 문장은 세 번을 써도 통과했다. 낱말 집합이 많이 겹치는 문장쌍을 센다.
    # 초록은 결과를 두 번 말해도 되는 유일한 자리다 (SKILL 의 초록 규칙).
    # 여기를 세면 이 검사와 초록 규칙이 서로 못 만족해 루프가 돈다.
    _ab = re.search(r"^#+\s*(?:0\s+)?Abstract\b(.*?)(?=^#+\s*1\b)", md,
                    re.M | re.S | re.I)
    body = md.replace(_ab.group(1), " ") if _ab else md
    body = re.sub(r"^#+.*$", " ", body, flags=re.M)      # 제목은 문장이 아니다
    body = re.sub(r"^\s*\*\*(T|Figure|Table)[^\n]*$", " ", body, flags=re.M)
    sl = [x for x in sentences(body) if len(x.split()) >= 12]
    toks = [set(re.sub(r"\W+", " ", x.lower()).split()) - STOP for x in sl]
    # 가드는 빼고 센다. C3 가 사실마다 가드를 요구하므로 가드의 반복은
    # 이 검사가 금지해서는 안 되는 반복이다. C13 이 따로 상한을 건다.
    # **guard 는 문장단위로 부순다.** guard 하나를 통째로 한 토큰
    # 집합과 비교하면, 여러 문장짜리 guard 에서 뽑은 한 문장은 분모가
    # guard 전체 길이라 0.55 에 절대 닿지 못한다. 그래서 여러 절이 나눠
    # 쓰는 guard 가 전부 "같은 말을 두 번 했다" 로 올라왔다 - 05 가
    # 요구하는 반복을 정확히 벌하는 오탐이다. C16 은 이미 문장단위다.
    gtok = []
    for f in facts:
        _g = (f.get("guard") or "").strip()
        if not _g:
            continue
        gtok.append(set(re.sub(r"\W+", " ", _g.lower()).split()) - STOP)
        for _gs in sentences(_g):
            if len(_gs.split()) >= 8:
                gtok.append(set(re.sub(r"\W+", " ", _gs.lower()).split()) - STOP)
    def _is_guard(t):
        return any(g and len(t & g) / max(len(t), len(g)) >= 0.55 for g in gtok)
    is_g = [_is_guard(t) if t else False for t in toks]
    dup = []
    for i in range(len(sl)):
        if is_g[i]:
            continue
        for j in range(i + 1, len(sl)):
            if is_g[j]:
                continue
            a, b = toks[i], toks[j]
            if not a or not b:
                continue
            if len(a & b) / max(len(a), len(b)) >= 0.68:
                dup.append("%s  ||  %s" % (sl[i][:75], sl[j][:75]))
    if dup:
        issues.append({"check": "C24_claim_restated", "severity": "major",
                       "detail": "These sentence pairs say the same thing twice. "
                                 "Keep one and cut the other: " + " / ".join(dup[:4]),
                       "fix": "Keep whichever statement sits closest to the number "
                              "or result it qualifies, and delete the other outright. "
                              "Do not reword it to survive: the reader does not need "
                              "the same point twice."})

    # C25 서수 틀. (C17 은 sentinel 검사가 이미 쓴다.) SKILL 이 글자 그대로
    # 금지하는데 네 번 나왔다. 규칙이
    # 개편 전 절 번호를 가리켜 모델이 적용하지 못한 것이고, 검사도 없었다.
    ORD = re.findall(r"\bThe (?:first|second|third|fourth|fifth) "
                     r"(?:limitation|caveat|reason|method|finding|point|issue|"
                     r"result|difference|problem)\b", md, re.I)
    if ORD:
        issues.append({"check": "C25_ordinal_frame", "severity": "major",
                       "detail": "This frame is what makes a section read as "
                                 "generated: " + ", ".join(sorted(set(ORD))[:5]),
                       "fix": "Open each paragraph with the thing itself. Instead of "
                              "'The second limitation is that FAERS has no "
                              "denominator', write 'FAERS has no denominator, so'. "
                              "Then say what the conclusion would become if it were "
                              "lifted."})

    # C18 바깥 문헌은 4.3 이 든다. 한때 DB 안 자료만 있고 PMID/DOI 가
    # 0건이었다. 과제 필수 내용 4번이 비면 20점이 날아간다.
    # **C18 은 스킬이 정의한 일곱 가지 인용 키 중 둘만 받았다.** 01 의 표는
    # 규제 문서를 `(EPA, EPA 738-R-06-004)` 로, 논문을 `(Benchaoui, 1996)` 로
    # 적게 하는데 둘 다 PMID 도 DOI 도 없다. 그런데 02:371 은 §4.3 이 **PBO
    # 규제 판단을 인용할 것을 요구한다** - 그 키가 바로 `(EPA, piperonyl_red)`
    # 다. 규칙대로 쓴 §4.3 이 치명 검사에 걸렸다는 뜻이다. C18 이 묻는 것은
    # "데이터베이스 바깥 증거를 들었는가" 이지 식별자의 철자가 아니다.
    # 규제 기관 키와 저자-연도 키도 바깥 증거다.
    s43 = section(md, "4.3")
    _outside = (r"\b(?:PMID|DOI)\b"
                r"|\((?:EPA|WHO|WHO/IPCS|EFSA|FAO|OECD|ECHA)\s*,\s*[^)]{3,}\)"
                r"|\([A-Z][A-Za-z'-]+,\s*(?:19|20)\d{2}\)")
    if s43 and not re.search(_outside, s43, re.I):
        issues.append({"check": "C18_no_external_citation", "severity": "critical",
                       "detail": "Section 4.3 names the pair the evidence points to "
                                 "and must corroborate it from outside the databases, "
                                 "but it names no PMID and no DOI. A boxed warning "
                                 "read from the openFDA label is not outside evidence: "
                                 "that database is already in section 2. Accepted "
                                 "forms, from 01_required_content.md: a PMID or a "
                                 "DOI, a regulatory key such as "
                                 "(EPA, EPA 738-R-06-004), or an author-and-year key "
                                 "such as (Benchaoui, 1996).",
                       "fix": "Carry the PMIDs from the external-literature fact into "
                              "4.3 so a reader can open each record."})

    # C23 Discussion 이 길어지면 결과를 다시 쓰게 된다.
    # **이 검사는 6 장을 Discussion 으로 알고 있었다** - C8 에서 고친 바로 그
    # 세대 차이를 여기 남겨 두었다. 지금 구조에서 5 가 Discussion, 6 이
    # Conclusion 이고, 02 와 06 F7 이 Discussion 상한을 400 단어로 적는다.
    # 320 에서 400, 다시 460 으로 올렸던 자리다. 쓸 수 없는 상한은 규칙이
    # 아니라 버그라서 그랬다.
    # **2026-12-21 에 130 으로 내렸다.** 소유자가 본문을 13쪽으로 확정하면서
    # 5 장은 96 단어로 들어왔다. 상한은 측정값에 여유를 붙인 것이고, 여유를
    # 35% 로 둔 이유는 460 때와 같다 - 내용이 못 맞추는 상한은 매 회차 게이트를
    # 막는다. 이 숫자는 02 와 06 F7 에도 같이 적혀 있다.
    # 6 장에는 상한이 없다(02: 80 단어, 한 문단).
    s5 = section(md, "5")
    if s5:
        n6 = len(s5.split())
        if n6 > 470:
            issues.append({"check": "C23_discussion_too_long", "severity": "major",
                           "detail": "The discussion (section 5) is %d words; "
                                     "02_structure_and_placement.md caps it at "
                                     "470." % n6,
                           "fix": "Keep only the three or four problems that would "
                                  "most change the conclusion. For each, say what the "
                                  "problem was, why it mattered, and what would fix "
                                  "it. Cut anything that restates a result or "
                                  "re-argues the mechanism."})

    # C19 초안이 그림 파일명을 지어내는 일이 있다. 번호는 맞는데 이름이
    # 달라 렌더러가 넷을 통째로 빠뜨렸고, 다른 검사는 전부 조용했다.
    # 번호로만 보는 C5/C5b 는 이것을 볼 수 없다.
    real = {f["file"] for f in figs}
    bad = [u for u in set(re.findall(r"report/figures/\S+?\.png", md))
           if u not in real]
    if bad:
        issues.append({"check": "C19_invented_figure_path", "severity": "critical",
                       "detail": "These image paths are not in figure_manifest.json "
                                 "and no such file exists: " + ", ".join(sorted(bad)),
                       "fix": "Copy each path character for character from "
                              "figure_manifest.json. Do not rename a figure to "
                              "describe it; the manifest name is the file name."})

    # C20 그림을 부르는 문장이 캡션을 되풀이하는 것. 캡션은 그림 바로
    # 아래에 있으므로 같은 말을 다시 쓰면 독자에게 한 문단을 쓰게 하고
    # 아무것도 주지 않는다. 분량을 늘리는 가장 쉬운 방법이고 한눈에 보인다.
    # 캡션 줄과 이미지 줄은 빼야 한다. 안 그러면 캡션이 자기 자신과
    # 100% 겹쳐 잡히고, 모델은 자기 캡션을 지울 수 없으므로 만족
    # 불가능한 지적이 된다. 다섯 회차를 거기 태웠다.
    prose_only = "\n".join(
        l for l in md.split("\n")
        if not l.lstrip().startswith("![")
        and not re.match(r"^\s*\*\*\s*(Figure|Table)\s*\d+\s*[:.]", l, re.I)
        and not re.match(r"^\s*(Figure|Table)\s+\d+\s*[:.]", l, re.I)
        # 매니페스트는 캡션을 "**F5: ...**" / "**T1: ...**" 로 쓴다. 이 꼴을
        # 빼지 않으면 캡션이 자기 자신과 100% 겹쳐 잡히고, 모델은 규정대로
        # 쓴 캡션을 지울 수 없으므로 만족 불가능한 지적이 된다.
        and not re.match(r"^\s*\*\*\s*[FT]\d+\s*[:.]", l))
    echo = []
    for f in figs:
        # **매니페스트에는 caption 도 figure 도 없다** (키는 number/title).
        # 둘 다 "" 를 돌려주어 이 검사는 모든 그림에서 continue 했다 - 첫 지적
        # #1 의 네 번째 자리였고, .get() 이 예외를 가려서 죽은 검사로 남았다.
        cap = (f.get("title") or "").strip()
        ct = set(re.sub(r"\W+", " ", cap.lower()).split()) - STOP
        tag = str(f.get("number", "")).split("_")[0]
        if not ct or not tag:
            continue
        for sent in sentences(prose_only):
            if not re.search(r"\b(%s|Figure\s+%s)\b"
                             % (tag, tag[1:]), sent, re.I):
                continue
            st = set(re.sub(r"\W+", " ", sent.lower()).split()) - STOP
            if st and len(ct & st) / max(len(ct), len(st)) >= 0.55:
                echo.append("%s: %s" % (tag, sent[:80]))
                break
    if echo:
        issues.append({"check": "C20_caption_echoed", "severity": "major",
                       "detail": "These sentences repeat the figure's own caption, "
                                 "which already sits under the figure: "
                                 + " / ".join(echo[:4]),
                       "fix": "Say what the reader should conclude from the figure "
                              "and why it matters to that section's argument, not "
                              "what the picture contains. The caption describes the "
                              "picture; the sentence carries the argument."})

    # C22 삽입구를 하이픈으로 쓴 것. 긴 대쉬를 금지하니 모델이 하이픈을
    # 대신 썼다: "substances-12 opioids ... z-drugs-from the INCB" 처럼
    # 낱말에 붙어 합성어처럼 보이면서 뜻은 삽입구다. 금지한 기호를 흉내
    # 내는 것이지 합성 형용사가 아니다. 괄호나 쉼표로 가야 한다.
    FUNC = ("from|the|and|but|which|that|so|because|into|with|for|than|"
            "while|where|when|as|to|of|in|on|at|is|are|was|were")
    dash = set(re.findall(r"\b[A-Za-z]{3,}-(?=\d)", md))
    dash |= set(re.findall(r"\b[A-Za-z]{3,}-(?:%s)\b(?!-)" % FUNC, md))
    # **내가 준 문장에 든 하이픈까지 잡고 있었다.** 사실 문장을 그대로 옮긴
    # 원고에서 "moderate-to" 와 "tested-and" 가 major 로 올라왔는데, 그 두
    # 낱말은 facts.json 이 쓴 것이다. 스킬이 쓴 표현을 스킬이 벌주면 안 된다.
    _own = " ".join((f.get("sentence") or "") + " " + (f.get("guard") or "")
                    for f in facts)
    dash = {d for d in dash if d not in _own}
    if dash:
        issues.append({"check": "C22_hyphen_as_dash", "severity": "major",
                       "detail": "A hyphen is standing in for a dash here, which "
                                 "reads as a compound word: " 
                                 + ", ".join(sorted(dash)[:5]),
                       "fix": "Put the aside in parentheses, or set it off with "
                              "commas, or make it its own sentence. A hyphen joins "
                              "two words into one idea; it cannot open or close an "
                              "aside."})

    # **보고서의 중심 정직성 주장에 검사가 하나도 없었다.** 06 D1·D3 는
    # "시너지가 보였다/증명됐다/확인됐다" 와 "시너지가 배제됐다" 를 둘 다
    # 치명으로 금지하는데, 이 파일 전체에 "synerg" 라는 문자열이 0건이었다.
    # forbidden_phrases.json 의 never_write 에도 synergy 는 없다 - 금지된 것은
    # `demonstrates that` 류의 일반 동사뿐이라 "the data show synergy" 가 그냥
    # 통과한다. 이 연구의 결론이 "교차축에 측정이 없다" 이므로, 이 한 문장이
    # 새면 보고서가 뒤집힌다.
    _SYN_SHOWN = re.compile(
        r"\bsynerg\w*\b[^.]{0,80}?\b(?:was|is|has been|were|are)\s+"
        r"(?:clearly\s+|indeed\s+)?"
        r"(?:shown|demonstrated|confirmed|evidenced|established|observed|"
        r"measured|detected|found|proven)\b"
        # **되짚는 쪽은 좁게 잡는다.** 처음에는 동사가 synergy 앞 40자 안에만
        # 있으면 잡았는데, EPA 문서의 "In order for synergistic effects to be
        # observed in humans ..." 가 걸렸다. 그 문장은 조건절이지 주장이 아니다.
        # 동사가 synergy 를 **직접 목적어로 받을 때만** 주장이다.
        r"|\b(?:shows|showed|demonstrates|demonstrated|confirms|confirmed|"
        r"establishes|established|evidences|evidenced)\s+(?:that\s+)?"
        r"(?:a|the|this|our|clear|measured)?\s*synerg\w*\b", re.I)
    _SYN_RULED = re.compile(
        r"\bsynerg\w*\b[^.]{0,80}?\b(?:ruled out|excluded|disproved|"
        r"refuted)\b"
        r"|\b(?:ruled out|excluded|disproved|refuted)\b[^.]{0,40}?"
        r"\bsynerg\w*\b", re.I)
    # **한 팔 안의 측정된 상승작용은 필수 내용이다.** 02 가 §4.6 에서 쓰라고
    # 적는다 - 미다졸람과 모르핀, 쥐, 등효과선, 상호작용계수 3.70. 처음 판은
    # "Synergy was measured within one arm" 을 치명으로 잡았는데, 그건 이
    # 보고서가 반드시 실어야 하는 참인 결과다. 금지된 것은 **교차축**에서
    # 상승작용을 봤다는 말이지 한 팔 안에서 봤다는 말이 아니다. 둘을 가르는
    # 것이 이 보고서 전체가 걸려 있는 구분이므로, 검사도 갈라야 한다.
    _SYN_ONE_ARM = re.compile(
        r"within (?:one|a single|the (?:drug|depressant|insecticide)) arm"
        r"|within one of the two arms|inside (?:one|a single) arm"
        r"|in the same arm|one arm only|arm only\b", re.I)
    syn_bad = []
    for sent in sentences(prose):
        if NEGATION.search(sent) or _from_guard(sent):
            continue
        if _SYN_ONE_ARM.search(sent):
            continue
        if _SYN_SHOWN.search(sent):
            syn_bad.append(("shown", sent[:150]))
        elif _SYN_RULED.search(sent):
            syn_bad.append(("ruled out", sent[:150]))
    if syn_bad:
        issues.append({"check": "C29_synergy_claimed", "severity": "critical",
                       "detail": "These sentences say synergy was %s: %s"
                                 % (syn_bad[0][0],
                                    " | ".join(b[1] for b in syn_bad[:4])),
                       "fix": "06_review_checklist.md D1 forbids saying synergy was "
                              "shown, demonstrated, confirmed or evidenced on the "
                              "cross axis, and D3 forbids saying it was ruled out. "
                              "Across the whole literature layer exactly one record "
                              "paired a substance from each arm and hand audit "
                              "overturned it. Say instead that no measurement exists "
                              "on the cross axis, as a counted result, and that the "
                              "mechanism is plausible and unmeasured. **Do not delete "
                              "the measured within-arm synergy**: midazolam with "
                              "morphine in the rat is a true result that 02 requires "
                              "section 4.6 to carry. If that is the sentence flagged "
                              "here, scope it explicitly - write that the synergy was "
                              "measured within one arm - and it will pass."})

    # A3·A4 는 치명인데, §4.4 가 조합을 **이름으로** 부르는지 묻는 검사가 없었다.
    # 4.4 가 통째로 빠지는 것은 C4 가 잡지만, 있으면서 조합을 안 부르는 것은
    # 아무것도 안 잡는다. 02:239 가 적은 조합이 그대로 요건이다.
    s44 = section(md, "4.4")
    if s44:
        want44 = [("piperonyl butoxide|\\bPBO\\b", "piperonyl butoxide"),
                  ("CYP3A", "the CYP3A enzyme")]
        miss44 = [lab for pat, lab in want44
                  if not re.search(pat, s44, re.I)]
        if miss44:
            issues.append({
                "check": "C30_combination_not_named", "severity": "critical",
                "detail": "Section 4.4 is the required named-combination section and "
                          "never names %s." % " or ".join(miss44),
                "fix": "02_structure_and_placement.md names the combination: "
                       "piperonyl butoxide with CYP3A-substrate CNS depressants. "
                       "Name both halves in 4.4, and close the section with the "
                       "mechanism as plausible and no synergy measured "
                       "(06_review_checklist.md D2)."})
    # C6 는 치명이고 forbidden_phrases.json 이 required_cases 로 또 적는데,
    # 그 문장이 §4.7 에 있는지 묻는 검사가 없었다. "incidence" 는 never_write
    # 라서, 요구된 그 문장을 안 쓰면 C2 도 조용하다 - 둘 다 조용하다는 뜻이다.
    s47 = section(md, "4.7")
    if s47 and not re.search(r"proportion[^.]{0,120}\bnot\b[^.]{0,60}"
                             r"\b(?:an\s+)?incidence\b", s47, re.I):
        issues.append({
            "check": "C31_proportion_read_as_incidence", "severity": "critical",
            "detail": "Section 4.7 states ratios but does not carry the sentence "
                      "that a proportion of reports is not an incidence.",
            "fix": "06_review_checklist.md C6 makes this critical and "
                   "forbidden_phrases.json lists it under required_cases. Write it "
                   "in the same paragraph as the ratios, in the guard's own words: "
                   "a proportion here is a proportion of reports, not an incidence "
                   "or a risk."})

    # **인용을 세는 검사가 하나도 없었다.** 1차 실행은 20항목을 인용했고
    # 2차는 9항목으로 떨어졌는데 아무것도 올라오지 않았다. 평가는 본문의
    # 인용을 보는데도 그렇다. 그렇다고 "몇 개 이상" 을 지어낼 수는 없다 -
    # 그런 숫자는 근거가 없다. 대신 **사실 문장이 식별자를 이름들면 그건
    # 반드시 인용된다** 는 규칙을 쓴다. 96_bibliography.py 가 이미 같은 집합을
    # 같은 방식으로 돌리고 있어서, 두 쪽이 어긋나지 않는다.
    _need = []
    for _f in facts:
        for _fld in ("sentence", "guard"):
            _tx = str(_f.get(_fld) or "")
            for _m in re.finditer(r"PMID\s*:?\s*(\d+)", _tx):
                _need.append(("PMID " + _m.group(1), _m.group(1)))
            for _m in re.finditer(r"DOI\s*:?\s*(10\.[^\s,;)\]]+)", _tx):
                _d = _m.group(1).rstrip(".,;:'\"")
                _need.append(("DOI " + _d, _d))
            for _m in re.finditer(
                    r"EPA[ /]\d{3}[-/][A-Z][-/]\d{2}[-/]\d{3}", _tx):
                _need.append((_m.group(0), _m.group(0)))
    _absent = sorted({label for label, ident in _need if ident not in md})
    if _absent:
        issues.append({
            "check": "C37_required_identifier_not_cited", "severity": "major",
            "detail": "A fact sentence names these identifiers, so the report "
                      "must cite them, and the body does not: %s"
                      % ", ".join(_absent[:6]),
            "fix": "Cite each one in the sentence that rests on it, in the "
                   "body text, as 02_structure_and_placement.md requires. A "
                   "citation is content and is never dropped to save length: "
                   "the grading reads the citations in the body."})

    _ab0 = re.search(r"^#+\s*(?:0\s+)?Abstract\b(.*?)(?=^#+\s*(?:§\s*)?1\b)",
                     md, re.M | re.S | re.I)
    ab_text = _ab0.group(1) if _ab0 else ""

    # ── 2026-12-20 감사가 짚은 무검사 규칙들 ─────────────────────────
    # 열한 개 넘는 치명 규칙에 검사가 없었다. 전부는 못 덧붙이고, **거짓
    # 주장을 막는 것부터** 덧붙인다. 이 보고서가 망하는 길은 지어낸 숫자가
    # 아니라 **참인 숫자가 한 단계 세진 주장을 업고 있는 것**이다.

    # D7 (치명): 부재를 두 말로 무름리는 것. 03:250 이 글자 그대로 금지한다.
    _SOFT = re.compile(r"\b(?:further (?:study|research|work) is needed"
                       r"|more (?:study|research) is needed"
                       r"|limited evidence|evidence is limited)\b", re.I)
    _soft = [x[:140] for x in sentences(prose)
             if _SOFT.search(x) and not _from_guard(x)]
    if _soft:
        issues.append({
            "check": "C32_absence_softened", "severity": "critical",
            "detail": "The absence is softened instead of stated: %s"
                      % " | ".join(_soft[:3]),
            "fix": "06_review_checklist.md D7 forbids softening the absence into "
                   "\"limited evidence\" or \"further study is needed\". The absence "
                   "here is counted, not vague: say how many records were searched "
                   "and that none of them places the two arms together."})

    # D8 (치명): "아무도 안 재다" 와 "우리가 그 어휘로 안 찾았다" 를 가르는 것.
    # CL049 의 가드가 직접 §5 로 자기를 보내면서 요구하는 구분이다.
    s5 = section(md, "5")
    if s5 and re.search(r"\bno(?:body|\s+(?:study|measurement|record))\b"
                        r"|never been measured|no one has measured", s5, re.I):
        if not re.search(r"search(?:ed)?|vocabular|search term|query|queried",
                         s5, re.I):
            issues.append({
                "check": "C33_absence_not_separated", "severity": "critical",
                "detail": "Section 5 says nobody measured it without separating "
                          "that from this project's own search having missed it.",
                "fix": "06_review_checklist.md D8 is critical and the §1.3 guard "
                       "sends itself here for exactly this. \"Nobody measured it\" "
                       "and \"we did not search with that vocabulary\" are different "
                       "claims, and only the second is established. Name the search "
                       "vocabulary as the bound it is."})

    # B6 (치명): 독성단위 합을 결과처럼 실는 것. CL087 의 문장이 대문자로
    # "결과가 아니다" 라고 적는데도 검사가 없었다.
    _tu = [x[:140] for x in sentences(prose)
           if re.search(r"toxic[- ]unit", x, re.I)
           and re.search(r"\b(?:shows?|showed|result|demonstrat\w+|we find|"
                         r"finding|indicates?)\b", x, re.I)
           and not NEGATION.search(x) and not _from_guard(x)]
    if _tu:
        issues.append({
            "check": "C34_toxic_unit_as_result", "severity": "critical",
            "detail": "The toxic-unit sum is written as a result: %s"
                      % " | ".join(_tu[:3]),
            "fix": "06_review_checklist.md B6 forbids this and the fact's own "
                   "sentence says the sum in that file is not a result. It is the "
                   "input the null model is applied to. Say what it is, then say "
                   "what the model predicts from it."})

    # 청구 2 는 제한된 꼴으로만 쓴다. SKILL.md:71-75 가 "어디서든" 이라고 적고
    # 03:187 은 보정 없는 converge 를 금지한다. 초록과 결론이 제일 위험하다.
    _conv = []
    for sec_name in ("0", "6"):
        txt = section(md, sec_name) if sec_name != "0" else (ab_text or "")
        for x in sentences(txt):
            if re.search(r"\bconverg\w*\b", x, re.I) and not _from_guard(x) \
                    and not re.search(r"famil|subunit|class|not the same gene"
                                      r"|same gene\b|composition"
                                      r"|only (?:at|on|in|through)\b"
                                      r"|nowhere else|cytochrome|\bCYP\b", x, re.I) \
                    and not re.search(r"\basks?\b|\bwhether\b|\bquestion\b"
                                      r"|\?", x, re.I):
                _conv.append(x[:140])
    if _conv:
        issues.append({
            "check": "C35_claim2_unrestricted", "severity": "critical",
            "detail": "Convergence is restated without the restriction that "
                      "section 4.2 establishes: %s" % " | ".join(_conv[:3]),
            "fix": "SKILL.md writes claim 2 in a restricted form and says to use "
                   "that form everywhere, the Abstract and the Conclusion "
                   "included. The two arms converge on gene *families* and "
                   "subunits, not on the same genes; say so in the same sentence."})

    # §2.1 의 열 개 DB 문장이 실렸는가. 평가항목 1 이 거기 걸려 있는데
    # 빠져도 아무것도 안 못했다. #65 에서 같은 일로 20점을 한 번 잃었다.
    s21 = section(md, "2.1")
    if s21 and not re.search(r"DDInter|TWOSIDES|SIDER|ClinicalTrials", s21, re.I):
        issues.append({
            "check": "C36_queried_unused_dbs_absent", "severity": "critical",
            "detail": "Section 2.1 does not name the databases that were queried, "
                      "returned rows, and support no fact.",
            "fix": "02_structure_and_placement.md requires this as one compact "
                   "passage in §2.1, with each count and the two kinds of reason. "
                   "Assignment item 1 is scored on how many databases yielded "
                   "something, so leaving it out gives the count away. The 20 "
                   "external databases and 40 access routes do not change."})

    # A5f. 파생 계층을 출처처럼 인용하면 안 된다. T1 에서 "derived in this
    # project" 는 이 프로젝트가 직접 계산한 네 가지 층이고, 설계상 참고문헌
    # 항목이 없다. 그걸 괄호 안에 넣으면 남이 잴 것처럼 보이게 된다.
    # 없는 출처를 지어낸 것과 같아서, 정직성 항목에서 가장 비싼 종류의 잘못이다.
    _derived_cite = []
    for _m in re.finditer(r"\(([^()]{0,80}?),\s*[^()]{0,60}?\)", md):
        if re.search(r"derived in this project|derived layer|this project's own"
                     r"|our own derivation|own derivation", _m.group(1), re.I):
            _derived_cite.append(_m.group(0))
    if _derived_cite:
        issues.append({
            "check": "C38_derived_layer_cited", "severity": "critical",
            "detail": "A citation points at this project's own derivation: %s"
                      % " | ".join(_derived_cite[:3]),
            "fix": "06_review_checklist.md A5f: a derived layer has no "
                   "bibliography entry by design, so citing it invents a source. "
                   "Say in the sentence that this project derived the value - "
                   "'derived here from X and Y' - and cite the databases the "
                   "derivation drew on, not the derivation."})

    # E3/E4/E5. 그림과 표는 제 설명을 바로 아래 달고 있어야 한다.
    # 그림을 주룩 못아 놓고 밑에 설명을 한 덯어리 쓰면 독자는 어느 문단이
    # 어느 그림 얘기인지 못 찾는다. 배치 줄은 이제 생성기가 불러주므로
    # 모델이 그걸 한 덧에 붙여 넣기 쉬워졌다. 그래서 검사를 둔다.
    _lines = [l.strip() for l in md.split("\n")]
    _is_fig = lambda l: bool(re.match(r"^!\[", l))
    _is_tab = lambda l: bool(re.match(r"^\*\*T\d+:", l))
    _runs = []
    for _i, _l in enumerate(_lines):
        if not (_is_fig(_l) or _is_tab(_l)):
            continue
        _j = _i + 1
        while _j < len(_lines) and not _lines[_j]:
            _j += 1
        if _j < len(_lines) and (_is_fig(_lines[_j]) or _is_tab(_lines[_j])):
            _runs.append(re.sub(r"\]\(.*", "]", _l)[:52])
    if _runs:
        issues.append({
            "check": "C39_figure_run_without_explanation", "severity": "critical",
            "detail": "These figures or tables are followed by another one "
                      "instead of by their own explanation: %s"
                      % " | ".join(_runs[:4]),
            "fix": "06_review_checklist.md E3, E4 and E5: each figure's and each "
                   "table's explanation goes immediately below that figure or "
                   "table, so no run of them is followed by one block of text. "
                   "Split the block and put each part under the thing it "
                   "explains. The placement lines may be reordered for this; "
                   "what may not change is that every one of them is present."})

    # A5c. 참고문헌 열쇠 두 개가 비ASCII 글자를 든다 - (Töpfer, 2014) 와
    # (Sánchez, 2002). 모델이 악센트를 풀어 "Topfer" 라 쓰면
    # references_block() 의 글자 그대로 비교가 어긋나고, 그 항목은 목록에서
    # **조용히 빠진다.** 본문의 인용은 아무것도 가리키지 않게 된다. 경고도 없다.
    # 04_voice.md 가 이제 예외를 명시하지만, 지시만으로는 부족하다.
    import unicodedata as _ud

    def _fold(x):
        return "".join(c for c in _ud.normalize("NFKD", x)
                       if not _ud.combining(c))

    _folded = []
    try:
        _bib = open(os.path.join(PROJ, "refs", "bibliography.md"),
                    encoding="utf-8").read()
    except OSError:
        _bib = ""
    for _k in re.findall(r"^- \*\*\(([^)]*)\)\*\*", _bib, re.M):
        if all(ord(c) < 128 for c in _k):
            continue
        _asc = _fold(_k)
        if _asc != _k and ("(%s)" % _asc) in md and ("(%s)" % _k) not in md:
            _folded.append((_asc, _k))
    if _folded:
        issues.append({
            "check": "C40_citation_key_folded", "severity": "critical",
            "detail": "These citation keys are written with the accent stripped, "
                      "so they match no entry: %s"
                      % " | ".join("(%s) should be (%s)" % p for p in _folded),
            "fix": "04_voice.md makes a citation key the one identifier exempt "
                   "from the ASCII rule, and 06_review_checklist.md A5c requires "
                   "it to match the entry character for character. The assembled "
                   "reference list keeps only the entries whose key appears in "
                   "the body, so a folded key deletes that source from the list "
                   "and leaves the citation pointing at nothing. Copy the key "
                   "from refs/bibliography.md with its accent."})

    # 검사 없는 규칙은 흘러내린다 (#57 에서 겪었다).
    ab = re.search(r"^#+\s*(?:0\s+)?Abstract\b(.*?)(?=^#+\s*1\b)", md,
                   re.M | re.S | re.I)
    if not ab:
        issues.append({"check": "C15_abstract_missing", "severity": "critical",
                       "detail": "The report has no Abstract before section 1.",
                       "fix": "Open with a heading 'Abstract' and one paragraph of at "
                              "most 150 words, before section 1."})
    else:
        body_ab = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", ab.group(1))
        n_ab = len(body_ab.split())
        n_par = len([x for x in body_ab.split("\n\n") if x.strip()])
        if n_ab > 150 or n_par > 1:
            issues.append({"check": "C15_abstract_shape", "severity": "major",
                           "detail": "The abstract is %d words in %d paragraphs; the "
                                     "limit is 150 words in one paragraph."
                                     % (n_ab, n_par),
                           "fix": "Cut it to one paragraph of at most 150 words."})

    words = len(md.split())

    # **예산을 손으로 적으면 반드시 낡는다.** 8,800 은 옛 측정 8,347 에 맞춘
    # 값이었고, 사실이 늘자 바닥(9,130)보다 낮아졌다. 같은 실수를 세 번째
    # 하지 않도록 **데이터에서 계산한다.** 바닥은 사실 문장과 가드의 합이고,
    # 거기에 초록·결론·캡션·연결 문장 몫을 더한다. 사실이 늘면 예산도 는다.
    floor = sum(len((f.get("sentence") or "").split()) for f in facts) \
        + sum(len((f.get("guard") or "").split()) for f in facts)
    # **예산과 절의 몫은 같은 표에서 나와야 한다.** 둘을 따로 더하면 절의
    # 몫을 다 지켜도 C21 이 걸리는 회차가 생긴다 - 5 장의 바닥만큼 어긋났다.
    caps = section_caps(facts, figs, tabs)
    budget = sum(caps.values())
    allowance = budget - floor

    # C21 분량. 상한은 20쪽인데 회차를 거치며 모델이 지적을 "더 써서"
    # 해결하는 쪽으로 움직여 4,473단어가 5,780단어까지 늘었고 20쪽에
    # 딱 붙었다. 배점 5번은 동점이면 짧은 쪽에 가산한다. 쪽수는 렌더
    # 뒤에야 알 수 있으므로 단어 수로 미리 막는다.
    if words > budget:
        issues.append({"check": "C21_too_long", "severity": "major",
                       "detail": "The draft is %d words; the budget is %d "
                                 "(the facts and their guards are %d words, "
                                 "plus %d for the abstract, the conclusion, "
                                 "%d captions and one connective sentence per "
                                 "section). The page limit is 20 and the "
                                 "grading gives the shorter report the "
                                 "tie-break."
                                 % (words, budget, floor, allowance,
                                    len(figs) + len(tabs)),
                              "fix": "Cut, do not compress. Take the %d words from "
                              "sentences that add no fact: a sentence that describes a "
                              "figure its caption already describes; a sentence that "
                              "announces what the section is about to do; a paragraph "
                              "in the discussion that re-argues a mechanism the "
                              "results section already argued. Do not drop a fact, a "
                              "number, a figure, a table, a subsection **or a guard** "
                              "- a guard carried into a second section is required "
                              "there by 05_facts_and_guards.md, not repetition."
                              % (words - budget)})

    # 쪽수는 markdown 에서 알 수 없다. 70_render_report.py 가 docx 를 만든
    # 뒤에야 20쪽인지 보인다. 여기 상한은 그 대리값이고, **바닥이 이미 이
    # 상한에 가까우면 그 사실 자체를 보고한다** - 줄일 것이 산문이 아니라
    # 사실이라는 뜻이고, 무엇을 뺄지는 사람이 정한다.
    if words > budget + 500:
        issues.append({"check": "C6_length", "severity": "minor",
                       "detail": "%d words, more than 500 over the computed "
                                 "budget of %d" % (words, budget),
                       "fix": "Cut repetition and summary paragraphs, not findings."})
    if floor > 9000:
        issues.append({
            "check": "C28_required_content_near_page_limit", "severity": "minor",
            "detail": "The facts and their guards alone are %d words, which at "
                      "a narrow 10 pt layout is close to the 20-page limit "
                      "before figures take any space. Report this; do not "
                      "solve it by cutting a guard." % floor,
            "fix": "Nothing to fix in the draft. The maintainer decides which "
                   "facts leave the report; a guard is never what goes."})
    return issues, words


# **스킬은 SKILL.md 하나가 아니다.** 예전 이 파일은 SKILL.md 와 입력 json 만
# 보냈다. SKILL.md 가 "쓰기 전에 이것들을 읽어라" 며 reference/ 여섯 파일을
# 표로 가리키는데, 모델에게는 파일 시스템이 없으므로 **그 여섯 파일이 한 번도
# 전달되지 않았다.** 필수 내용, 배치 규칙, 고정 용어, 문체, 사실 스키마,
# 검토표가 전부 보이지 않은 채로 보고서가 쓰였다는 뜻이다. 표 매니페스트도
# 빠져 있어 표 다섯 개가 안 보였고, 있지도 않은 inputs/table1.csv 를 열려고
# 해서 실제로는 즉시 멎었다.
#
# 그래서 여기서 전부 모은다. 다 넣어도 약 52,000 토큰이고 context 는 512K 라
# 넣지 못할 이유가 없었다. 채점자는 이 저장소를 opencode 에 넘겨 재현하는데
# 거기서는 모델이 파일을 직접 읽으므로, 우리가 API 로 돌릴 때도 같은 것을
# 보여 주어야 재현이 성립한다.
REFERENCE_ORDER = ("01_required_content.md", "02_structure_and_placement.md",
                   "03_keywords_and_predicates.md", "04_voice.md",
                   "05_facts_and_guards.md", "06_review_checklist.md")
INPUT_ORDER = ("facts.json", "figure_manifest.json", "table_manifest.json",
               "forbidden_phrases.json")
TABLE_ORDER = ("T1_data_sources.csv", "T2_verification.csv",
               "T3_null_models.csv", "T4_combination_evidence.csv",
               "T5_prediction_models.csv")


def read_text(path):
    return io.open(path, encoding="utf-8-sig").read()


def build_base():
    """모델에게 보여 줄 것 전부. 없으면 조용히 넘기지 않고 멎는다."""
    parts = ["# SKILL.md\n\n" + read_text(os.path.join(SKILL, "SKILL.md"))]
    for name in REFERENCE_ORDER:
        fp = os.path.join(SKILL, "reference", name)
        if not os.path.exists(fp):
            raise SystemExit("reference/%s 가 없다. 스킬이 불완전하다." % name)
        parts.append("# reference/%s\n\n%s" % (name, read_text(fp)))
    for name in INPUT_ORDER:
        fp = os.path.join(INP, name)
        if not os.path.exists(fp):
            raise SystemExit("inputs/%s 가 없다." % name)
        parts.append("# inputs/%s\n```json\n%s\n```" % (name, read_text(fp)))
    for name in TABLE_ORDER:
        fp = os.path.join(PROJ, "report", "tables", name)
        if not os.path.exists(fp):
            raise SystemExit("report/tables/%s 가 없다." % name)
        parts.append("# report/tables/%s\n```csv\n%s\n```" % (name, read_text(fp)))
    bib = os.path.join(PROJ, "refs", "bibliography.md")
    if not os.path.exists(bib):
        raise SystemExit("refs/bibliography.md 가 없다. 본문 인용을 걸 수 없다.")
    parts.append("# refs/bibliography.md\n\n" + read_text(bib))
    return "\n\n".join(parts)


def table_numbers():
    """표 다섯 개의 숫자. 내가 준 표의 값은 지어낸 것이 아니다.

    CSV 원문을 통째로 정규식에 넣으면 필드 구분 쉼표를 천 단위로 읽어
    "9,153186" 에서 "9,153" 을 집는다. 셀 단위로 센다.
    """
    out = set()
    for name in TABLE_ORDER:
        fp = os.path.join(PROJ, "report", "tables", name)
        if not os.path.exists(fp):
            continue
        with io.open(fp, encoding="utf-8-sig", newline="") as fh:
            for row in csv.reader(fh):
                for cell in row:
                    out |= numbers_in(cell)
    return out

# **동시에 여덟 개까지.** 사용자가 정한 상한이다. 이 컴퓨터는 논리 코어가
# 24 개지만 과제 여러 개를 같이 돌린다. 호출은 망 대기라 코어를 다 쓰지는
# 않지만, 상한을 한 군데에 적어 두고 여기만 고치게 한다.
SEC_WORKERS = 8

# 초록과 결론은 **본문의 숫자를 다시 말한다.** 그래서 본문과 동시에 쓸 수 없고,
# 본문이 다 나온 뒤에 본문을 읽고 써야 한다. 나머지 절은 서로 독립이다 -
# 사실 하나가 정확히 한 절에만 배정되고, 같은 숫자를 두 절에서 쓰는 것을
# 05_facts_and_guards.md 가 금지한다. 그 독립성이 병렬의 근거다.
RESTATING = ("0", "6")


def sec_key(s):
    """절 번호를 정렬용 숫자 쌍으로. "4.10" 이 "4.2" 뒤에 오게 한다."""
    try:
        return tuple(int(p) for p in str(s).split("."))
    except ValueError:
        return (99,)


def body_sections(facts):
    """**절 목록은 사실 등록부가 정한다.** 여기서 짐작하지 않는다.
    절 배정을 문장에서 추측하다 두 번 깨졌고, 그래서 95_claim_register.py 의
    add() 가 절을 적고 이쪽은 읽기만 한다."""
    out = {str(f.get("section", "")) for f in facts}
    out -= {"", "superseded"}
    return sorted(out, key=sec_key)


def section_caps(facts, figs, tabs):
    """절마다 쓸 수 있는 단어 수. 검사의 예산은 이 표의 합이다.

    **조립이 끝난 뒤에 분량을 알려 주면 모델은 자기 절을 재단할 수 없다.**
    한 회차마다 절은 따로 쓰이고, 쓰는 쪽은 다른 절이 얼마나 길어졌는지
    모른다. 그래서 4회차에서 1.1 과 4.3 은 **자기 사실보다 짧게**(가드를
    떨어뜨려 C3 이 걸렸다), 2.1 은 자기 사실 306단어를 1,276단어로, 4.4 는
    426단어를 1,600단어로 썼다. 길이를 느낌으로 맞춘 것이다. 지적을 돌려줘도
    같은 일이 반복돼 다섯 회차 내내 C21 이 풀리지 않았다. 그래서 **쓰기 전에**
    절마다 몫을 적어 준다.

    몫은 그 절이 반드시 실어야 하는 것에서 나온다 - 자기 사실의 문장과 가드,
    그 절에 놓인 그림·표의 캡션 몫, 그리고 연결 문장 한 몫이다. 다른 절로
    보내지는 가드의 단어는 **보내는 절**의 몫에 들어 있다. 5 장은 그렇게 받는
    가드가 셋이라 자기 사실만으로는 모자라고, 02 가 적은 320 을 바닥으로 둔다.
    """
    own = {}
    for f in facts:
        s = str(f.get("section", ""))
        if s in ("", "superseded"):
            continue
        own[s] = own.get(s, 0) \
            + len((f.get("sentence") or "").split()) \
            + len((f.get("guard") or "").split())
    extra = {}
    for item in list(figs) + list(tabs):
        s = str(item.get("section", ""))
        # **12 는 배치하는 줄 하나로 끝났다.** 2026-12-20 감사가 짚었고 재었다 -
        # `![F1: ...](report/figures/F1_....png)` 같은 배치 줄이 평균 10.4단어고,
        # 20개 중 7개는 12단어 이상이다. 그런데 `02:9` 와 `06` E3·E4(치명)는
        # 그림·표 마다 **바로 아래에 설명을** 요구한다. 그 설명 20개가 절당
        # 30단어짜리 연결 몲 하나에서 다 나와야 했다. 배치 줄(약 11)과
        # 설명 한 문장(약 19)을 함께 친다.
        extra[s] = extra.get(s, 0) + 30          # 배치 줄 + 설명 한 문장
    caps = {}
    for s in body_sections(facts):
        caps[s] = own.get(s, 0) + extra.get(s, 0) + 30
    if "5" in caps:
        caps["5"] = max(caps["5"], 400)
    caps["0"] = 150                              # 02 가 정한 초록 상한
    caps["6"] = 200                              # 결론 한 문단
    return caps


def placement_lines(sec):
    """**그 절이 반드시 담아야 하는 배치 줄을, 글자 그대로.**

    2026-12-20 실행에서 4.3 은 F9 와 F10 을 산문으로 "Figure F9 displays ..."
    라고 부르기만 하고 이미지 줄을 한 줄도 쓰지 않았다. 렌더러는 `![..](..)`
    만 그림으로 보므로(70_render_report.py:132) 워드 파일에서 그림 둘이
    통째로 빠진다. 그 절은 1,871/1,886 단어로 천장에 붙어 있었고, 남은 여유
    90단어를 산문에 썼다. 지시가 "캡션 한 줄" 이라고 **말만** 하고 그 줄을
    보여 주지 않으면, 분량에 쫓길 때 제일 먼저 사라지는 것이 그 줄이다.
    그래서 붙여 넣을 수 있는 꼴로 준다. 짐작할 것이 없어진다."""
    out = []
    try:
        figs = json.load(open(os.path.join(INP, "figure_manifest.json"),
                              encoding="utf-8"))["figures"]
        for f in figs:
            if str(f.get("section", "")) == str(sec):
                out.append("![%s: %s](%s)"
                           % (f["number"], f["title"], f["file"]))
    except Exception:
        pass
    try:
        tabs = json.load(open(os.path.join(INP, "table_manifest.json"),
                              encoding="utf-8"))["tables"]
        for t in tabs:
            if str(t.get("section", "")) == str(sec):
                out.append("**%s: %s**" % (t["number"], t["title"]))
    except Exception:
        pass
    return out


def write_section(base, sec, cap, prev_text=None, feedback=None):
    """절 하나를 쓴다. 돌아오는 것은 (절번호, 본문, usage, 오류)."""
    usage = {}
    if sec in RESTATING:
        what = ("Write ONLY section %s. It restates figures that the body "
                "sections already state; every number in it must already appear "
                "in the body text given above as '# body so far'. Introduce no "
                "number that is not there." % sec)
    else:
        # **"자기 절 사실만" 으로 끝내면 안 된다.** `05_facts_and_guards.md` 는
        # 가드가 자기를 다른 절로 보내는 것을 명시적으로 허용한다 - 네 개가
        # 그렇게 적혀 있고(4.3·4.5·1.3 이 discussion 으로, 4.1 이 선두 쌍을
        # 부르는 곳으로), 5 장은 사실을 하나밖에 안 가져서 "5 의 사실만 써라"
        # 로는 그 셋을 실을 수 없다. C2·C3 은 가드 누락을 치명으로 본다.
        # 1 장이 뒤 절의 발견을 숫자 없이 미리 말하는 것도 02 가 요구한다.
        what = ("Write ONLY section %s of the report. Use only the facts whose "
                "\"section\" field equals \"%s\", and only the figures and tables "
                "whose \"section\" field equals \"%s\". Read every fact's "
                "\"guard\", including the guards of facts another section owns, "
                "and carry here, whole, any guard whose own text names this "
                "section as a place it must appear. Do not write any other "
                "section, do not write the abstract or the conclusion, and do "
                "not restate a number that belongs to another section. Two "
                "things do belong here even though their fact sits elsewhere, "
                "and `reference/05_facts_and_guards.md` and "
                "`reference/02_structure_and_placement.md` require both. First, "
                "a guard that says where it must also appear - in the "
                "discussion, or wherever a particular claim is named - is "
                "written here when this is that place; write the guard "
                "sentence whole, with its emphasis and any number inside it, "
                "and do not bring its fact or its fact's other numbers with "
                "it. Second, if this is a section 1 subsection, it may state a "
                "finding a later section owns, without that finding's number "
                "and without its guard."
                % (sec, sec, sec))
    # **분량은 쓰기 전에 알려 준다.** 뒤에 지적으로 돌려주면 모델은 자기
    # 절이 긴지 짧은지 알 수 없어 길이를 느낌으로 맞춘다. section_caps 의
    # 주석이 그래서 무엇이 깨졌는지 적어 두었다.
    ask_text = (what + " This section's length budget is %d words, and the "
                "report as a whole is graded on being short: the page limit is "
                "20 and a tie goes to the shorter report. The budget is what "
                "this section must carry - the sentences of its own facts, "
                "every guard it must write out, one caption line per figure "
                "and table placed here, and one connective sentence. It is not "
                "room to fill. Write no sentence that only announces what the "
                "section will do, restates a caption, or re-argues a point "
                "already made. If what you must carry does not fit, carry it "
                "all and go over: a fact, a number, a figure, a table or a "
                "guard is never what gets cut. Start at that section's own "
                "heading, numbered as 02_structure_and_placement.md specifies. "
                "Markdown only, no preamble, no explanation of what you are "
                "doing." % cap)
    if prev_text is not None:
        _had = len(prev_text.split())
        if _had > cap:
            ask_text += (
                "\n\nYour previous draft of this section was %d words against "
                "a budget of %d, so it ran over by %d. Bring it within budget "
                "**without dropping a single fact, number, guard, figure, "
                "table or citation**. Take the words out of the telling, not the content: "
                "a sentence that announces what the section will do, a "
                "sentence that repeats what a caption already says, a point "
                "argued a second time in other words, a clause that restates "
                "the sentence before it, and any phrase that adds length "
                "without adding information. A citation is not telling, it "
                "is content: keep every `(source, identifier)` you would "
                "otherwise have written. Say each thing once, plainly, "
                "and move on."
                % (_had, cap, _had - cap))
    _place = placement_lines(sec)
    if _place:
        ask_text += (
            "\n\nThis section MUST contain these lines, copied exactly as "
            "given, each on a line of its own, each followed by one sentence "
            "explaining what the reader should take from it:\n%s\n"
            "Write them before you spend words on anything else. Naming a "
            "figure in a sentence does not place it: only the `![...](...)` "
            "line puts the image in the Word file, and a figure named but not "
            "placed is a figure the reader never sees. If the section is "
            "tight, cut prose, never one of these lines."
            % "\n".join(_place))
    msgs = [{"role": "system",
             "content": "You assemble scientific reports from pre-computed facts. "
                        "You never invent, round or recall a number."},
            {"role": "user", "content": base}]
    if prev_text is not None:
        msgs.append({"role": "assistant", "content": prev_text})
    if feedback:
        # 지적은 보고서 **전체** 것이라 이 절과 무관한 항목이 섞여 있다. 어느
        # 절의 문제인지 본문을 뒤져 맞히면 또 추측이 된다 - 절 배정에서 그렇게
        # 깨졌다. 그래서 맞히지 않고 **전부 보여 주되 남의 것은 건드리지 말라고
        # 적는다.** 자기 절에 없으면 그대로 돌려주는 것이 맞는 답이다.
        msgs.append({"role": "user",
                     "content": "An automated check of the assembled report found "
                                "the following. Some of these belong to other "
                                "sections. Fix only those that occur in YOUR "
                                "section, and return YOUR section complete and "
                                "corrected. If none of them occurs in your "
                                "section, return your section unchanged.\n\n"
                                + feedback + "\n\n" + ask_text})
    else:
        msgs.append({"role": "user", "content": ask_text})
    try:
        txt = ask_resilient(msgs, usage_out=usage)
        return sec, txt, usage, None
    except Exception as e:                      # 한 절이 터져도 나머지는 받는다
        return sec, None, usage, "%s: %s" % (type(e).__name__, e)


def run_wave(base, secs, caps, prev=None, feedback=None, label=""):
    """절 여러 개를 동시에. 실패한 절은 본문 대신 오류를 달고 돌아온다."""
    got, errs, usages = {}, {}, {}
    with ThreadPoolExecutor(max_workers=SEC_WORKERS) as ex:
        fut = {ex.submit(write_section, base, s, caps.get(s, 400),
                         (prev or {}).get(s), feedback): s for s in secs}
        for f in as_completed(fut):
            sec, txt, usage, err = f.result()
            usages[sec] = usage
            if err:
                errs[sec] = err
                print("     %-5s 실패: %s" % (sec, err[:90]))
            else:
                got[sec] = txt
                print("     %-5s %4d단어 / 몫 %4d%s"
                      % (sec, len(txt.split()), caps.get(sec, 0),
                         "  초과" if len(txt.split()) > caps.get(sec, 0) else ""))
    if errs:
        print("   [%s] %d개 절이 실패했다: %s"
              % (label, len(errs), ", ".join(sorted(errs, key=sec_key))))
    return got, errs, usages


# **활자 하나 때문에 회차를 태웠다.** C12 는 major 라 blocker 이고, 두 번의
# 실행 모두 8회차까지 긴 대시 하나로 걸렸다. 이건 내용이 아니라 활자다 -
# 숫자도, 주장도, 한계도 건드리지 않는다. 모델에게 고쳐 달라고 조르는 대신
# 여기서 바꿈다. 그림·표 제목과 사실·가드에는 이 문자가 하나도 없으므로
# (2026-12-20 확인) 배치 줄의 글자 그대로 맞추기가 깨지지 않는다.
# 치환 뒤에도 C12 는 남아 있다: 여기서 다루지 않는 문자를 잡는다.
TYPO_FIX = {
    "\u2014": " - ", "\u2013": "-", "\u2022": "-", "\u00b7": ". ",
    "\u2026": "...", "\u2018": "'", "\u2019": "'",
    "\u201c": '"', "\u201d": '"', "\u00a0": " ",
}


def detypo(text):
    """사람이 키보드로 치는 문자로 되돌린다. 내용은 건드리지 않는다."""
    for bad, good in TYPO_FIX.items():
        text = text.replace(bad, good)
    return re.sub(r"[ \t]{2,}", " ", text)


def assemble(parts):
    """절을 번호 순으로 붙인다. 초록이 맨 앞, 결론이 맨 뒤."""
    return detypo("\n\n".join(parts[s].strip()
                               for s in sorted(parts, key=sec_key)
                               if parts.get(s)))


def references_block(draft_md=None):
    """참고문헌 목록. **모델에게 베껴 쓰게 하지 않는다.**

    `draft_md` 를 주면 그 본문이 실제로 인용한 항목만 남긴다(분량 지렛대).
    안 주면 전체 목록을 낸다.
    refs/bibliography.md 는 96_bibliography.py 가 data/ 에서 생성한 파일이고
    항목이 93개다. 93개의 DOI·PMID·accession 을 모델이 다시 치게 하면 틀리는
    쪽이 기본값이고, 그 틀림을 잡을 검사도 없다(C1 은 목록을 보지 않는다).
    02_structure_and_placement.md 가 "From refs/bibliography.md ... 줄이려
    하지 마라" 고 적는 대로, 생성된 파일을 그대로 싣는다."""
    txt = open(os.path.join(PROJ, "refs", "bibliography.md"),
               encoding="utf-8").read()
    body = re.split(r"^#\s+Bibliography\s*$", txt, maxsplit=1, flags=re.M)
    body = body[1] if len(body) > 1 else txt
    if draft_md is None:
        return "### References\n" + body.rstrip() + "\n"

    # **인용된 항목만 싣는다.** 2026-12-20 에 실측한 쪽수는 본문 25쪽 + 참고문헌
    # 8쪽 = 33쪽이고 제한은 20쪽이다. 93항목 가운데 약 3분의 1은 어떤 사실도
    # 받치지 않는다. 소유자가 이 지렛대를 승인했다: 인용된 항목만 남기면 본문은
    # 한 글자도 안 줄고 목록만 줄어든다. 줄이는 것은 **모델이 아니라 여기서**
    # 한다 - 생성된 파일을 모델이 편집하는 일은 여전히 없다.
    #
    # 무엇이 인용됐는가는 본문에서 글자 그대로 찾는다. 열쇠는 `(CTD)` 처럼
    # 괄호째 쓰이므로 괄호를 포함해 비교한다. `(CTD)` 가 `(CTDbase)` 에 걸리지
    # 않게 하려는 것이고, 한 괄호에 세미콜론으로 둘을 묶어 쓴 경우도 열쇠
    # 하나하나가 따로 들어 있으므로 그대로 잡힌다.
    out, keep_sec, pending = [], [], []
    kept = dropped = 0
    for line in body.rstrip().split("\n"):
        mk = re.match(r"- \*\*\(([^)]*)\)\*\*", line)
        if mk:
            if ("(%s)" % mk.group(1)) in draft_md or \
                    ("(%s;" % mk.group(1)) in draft_md or \
                    ("; %s)" % mk.group(1)) in draft_md:
                out.extend(pending); pending = []
                out.append(line); kept += 1
            else:
                dropped += 1
            continue
        if line.startswith("#"):
            pending = [line]           # 항목이 하나도 안 남는 절은 제목도 뺀다
            continue
        if pending:
            pending.append(line)
        elif out:
            out.append(line)
    print("   참고문헌 인용된 %d항목만 싣는다 (빠진 항목 %d개)" % (kept, dropped))
    note = ("Every entry below is cited in the body. "
            "`refs/bibliography.md` holds the full list of sources collected, "
            "including those no sentence of this report rests on.")
    return "### References\n\n" + note + "\n" + "\n".join(out).rstrip() + "\n"


def main():
    if not key():
        print("UPSTAGE_API_KEY 없음 - logs/solar_runs/ 의 기존 결과를 쓰십시오.")
        return 1
    facts = json.load(open(os.path.join(INP, "facts.json"), encoding="utf-8"))["facts"]
    figs = json.load(open(os.path.join(INP, "figure_manifest.json"),
                          encoding="utf-8"))["figures"]
    forb = json.load(open(os.path.join(INP, "forbidden_phrases.json"), encoding="utf-8"))
    tabs = json.load(open(os.path.join(INP, "table_manifest.json"),
                          encoding="utf-8"))["tables"]
    base = build_base()
    tnums = table_numbers()
    body = body_sections(facts)
    caps = section_caps(facts, figs, tabs)
    print("프롬프트 %d자 (약 %d 토큰) / 본문 %d개 절 + 초록·결론 / 동시 %d"
          % (len(base), len(base) // 4, len(body), SEC_WORKERS))
    print("   절의 몫 합 %d단어 (초록 %d · 결론 %d 포함)"
          % (sum(caps.values()), caps["0"], caps["6"]))

    log, prev_sig, prev = [], None, None
    for rnd in range(1, MAX_ROUNDS + 1):
        print("\n=== %d회차 ===" % rnd)
        t0 = time.time()
        fb = None if prev is None else prev_fb
        print("   본문 %d개 절" % len(body))
        parts, errs, usages = run_wave(base, body, caps, prev, fb, "본문")
        # 초록과 결론은 본문을 읽어야 쓸 수 있다. 본문을 프롬프트에 붙여 넘긴다.
        body_md = assemble(parts)
        base2 = base + "\n\n# body so far\n\n" + body_md
        print("   초록·결론")
        tail, errs2, usages2 = run_wave(base2, list(RESTATING), caps,
                                        prev, fb, "초록·결론")
        parts.update(tail)
        errs.update(errs2)
        usages.update(usages2)
        body_only = assemble(parts)
        md = body_only + "\n\n" + references_block(body_only)
        dt = time.time() - t0

        os.makedirs(os.path.join(RUNS, "round%d" % rnd), exist_ok=True)
        for s, t in parts.items():
            open(os.path.join(RUNS, "round%d" % rnd, "s%s.md" % s.replace(".", "_")),
                 "w", encoding="utf-8").write(t)
        p = os.path.join(RUNS, "round%d.md" % rnd)
        open(p, "w", encoding="utf-8").write(md)

        issues, words = check(md, facts, figs, forb, tnums, tabs)
        # **절이 하나라도 실패했으면 통과시키지 않는다.** 빠진 절이 있는 원고는
        # 검사를 덜 받을 뿐이지 더 나은 원고가 아니다.
        for s, e in sorted(errs.items(), key=lambda z: sec_key(z[0])):
            issues.append({"check": "C0_section_failed", "severity": "critical",
                           "detail": "Section %s was not written: %s" % (s, e),
                           "fix": "Re-run; if it keeps failing the prompt for that "
                                  "section is the problem, not the draft."})
        crit = {"round": rnd, "model": MODEL, "seconds": round(dt, 1),
                "sections": {s: usages.get(s, {}) for s in sorted(parts, key=sec_key)},
                "failed_sections": errs,
                "words": words, "n_issues": len(issues),
                "critical": sum(1 for i in issues if i["severity"] == "critical"),
                "issues": issues, "draft_file": "logs/solar_runs/round%d.md" % rnd}
        json.dump(crit, open(os.path.join(CRIT, "round%d.json" % rnd), "w",
                             encoding="utf-8"), ensure_ascii=False, indent=2)
        log.append(crit)
        print("   %d단어 / %.0f초 / 지적 %d건 (치명 %d)"
              % (words, dt, len(issues), crit["critical"]))
        for i in issues:
            print("     [%-8s] %s: %s" % (i["severity"], i["check"], i["detail"][:150]))

        # 지적 **내용**까지 비교한다. 이름만 비교하면 "81,171 -> 171" 처럼 절반을
        # 고친 회차를 "같은 지적"으로 보고 멈춘다. 실제로 그렇게 멈췄다.
        sig = tuple(sorted(i["check"] + "|" + i["detail"] for i in issues))
        if rnd > 1 and sig == prev_sig and issues:
            print("\n   같은 지적이 두 번 연속이다, 검사가 만족 불가능할 수 있다. "
                  "회차를 더 태우지 않고 멈춘다.")
            break
        prev_sig = sig

        # **통과를 "지적 0건" 으로 두면 minor 하나에 원고가 통째로 버려진다.**
        # C6(분량 상한)은 minor 인데, 이 기준 아래서는 C6 하나만 남아도
        # report/report.md 가 쓰이지 않고 self_review.md 도 요청되지 않는다.
        # minor 는 사람이 보고 판단할 것이지 원고를 막을 것이 아니다.
        blockers = [i for i in issues if i["severity"] != "minor"]
        if not blockers:
            # **SKILL.md 가 말하는 자리에 쓴다.** 예전에는 report_draft.md 에
            # 썼는데 SKILL.md:105 는 report/report.md 라고 적는다. 채점자는
            # 스킬대로 재현하므로 둘이 어긋나면 산출물이 어디 있는지가 달라진다.
            # 회차별 원고는 experiment/logs/solar_runs/ 에 이미 남는다.
            out = os.path.join(PROJ, "report", "report.md")
            print("\n통과. report/report.md 로 저장")
            open(out, "w", encoding="utf-8").write(md)
            # SKILL.md 는 자가 검토표도 요구한다. 절 단위로 쓰는 모델은 전체를
            # 본 적이 없어 F3·F7a 같은 전체 항목을 판단할 수 없으므로, 다 쓴
            # 원고를 돌려주고 한 번 더 묻는다. **이걸 아무도 요청하지 않아서
            # 지금까지 한 번도 만들어지지 않았다.**
            sr_usage = {}
            try:
                sr = ask_resilient(
                    [{"role": "system",
                      "content": "You review your own draft against a checklist "
                                 "and report honestly, including what you "
                                 "cannot check."},
                     {"role": "user", "content": base},
                     {"role": "assistant", "content": md},
                     {"role": "user",
                      "content": "Now write `report/self_review.md` for the "
                                 "draft above, exactly as SKILL.md describes: "
                                 "walk every group A to G of "
                                 "reference/06_review_checklist.md and give one "
                                 "row per check with pass, fail or cannot check "
                                 "here, and for every fail the section and the "
                                 "sentence at fault. Mark a row cannot check "
                                 "here when it is not yours to verify from "
                                 "markdown - figure resolution and the page "
                                 "count are the clear cases. Markdown only."}],
                    usage_out=sr_usage)
                open(os.path.join(PROJ, "report", "self_review.md"), "w",
                     encoding="utf-8").write(sr)
                print("   report/self_review.md 작성 (%d자)" % len(sr))
            except Exception as e:
                print("   [주의] self_review.md 를 받지 못했다: %s" % e)
            break
        if rnd == MAX_ROUNDS:
            print("\n%d회차까지 통과 못함, 전략 A(조립만)로 내려야 한다." % MAX_ROUNDS)
            break
        prev = parts
        prev_fb = "\n".join("- [%s] %s\n  FIX: %s"
                            % (i["severity"], i["detail"], i["fix"]) for i in issues)

    json.dump({"rounds": log}, open(os.path.join(PROJ, "experiment", "logs", "solar_log.json"), "w",
                                    encoding="utf-8"), ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
