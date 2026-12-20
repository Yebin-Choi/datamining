# -*- coding: utf-8 -*-
"""스킬만 주고 Solar Pro 4 에게 보고서를 쓰게 한다.

교수님 환경은 opencode + solar pro 4 다. 거기서는 scripts/60_run_solar.py 의
검증 루프도, 라운드별 비평도, 그 어느 것도 돌지 않는다. 모델이 보는 건
SKILL.md 와 그 밑의 파일들뿐이다. 그러니 재현성 시험은 **그 조건 그대로**
돌려야 한다. 60_run_solar.py 로 돌린 결과는 우리 생성기의 성능이지 스킬의
성능이 아니다.

그래서 이 스크립트는 프롬프트 뼈대를 일부러 비워 둔다. 모델에게 주는 건
스킬 파일 전문과 "다음 절을 쓰라"는 한 줄이다. 절 순서, 분량, 그림 위치,
핵심 문장 - 전부 스킬이 말해야 한다. 스킬이 말하지 않으면 안 나온다. 그게
시험의 요지다.

    python experiment/skill_only_run.py [출력폴더]

출력은 experiment/report_runs/skillonly_<시각>/ 에 report.md 와 round log.
"""
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SKILL = os.path.join(PROJ, "skill", "datamining-final-report")
API = "https://api.upstage.ai/v1/chat/completions"
MODEL = "solar-pro-4"
REASONING = os.environ.get("SOLAR_REASONING", "max")
# 절 하나는 길어야 450 단어다. 128K 를 다 줄 이유가 없고, 상한을 낮게 잡으면
# 잘림이 **보인다**: finish_reason 이 length 로 오면 그 절은 상한에 걸린 것이다.
# 1 회차 실측: 16,000 으로는 모자랐다. 절 하나가 72 단어까지 쓰이고
# finish_reason=length 로 끊겼다 - 산문이 길어서가 아니라 reasoning=max 가
# 예산을 먼저 먹기 때문이다. 추론 토큰은 출력 예산에서 나간다.
MAX_TOKENS = int(os.environ.get("SOLAR_MAX_TOKENS", "48000"))

ENV_PATHS = (os.path.join(PROJ, ".env"),
             os.path.join(os.path.dirname(PROJ), "_not_for_upload", ".env"))


def key():
    """키는 읽기만 하고 절대 출력하지 않는다. 경로도 안 찍는다."""
    for p in ENV_PATHS:
        if not os.path.exists(p):
            continue
        for line in io.open(p, encoding="utf-8-sig"):
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "UPSTAGE_API_KEY":
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    return os.environ.get("UPSTAGE_API_KEY", "").strip()


def read(path):
    return io.open(path, encoding="utf-8").read()


def skill_bundle():
    """opencode 가 스킬을 읽는 것과 같은 것을 한 덩어리로 만든다.

    순서는 SKILL.md 가 지시한 순서 그대로다. 순서를 우리가 바꾸면 '읽는
    순서' 지시 자체를 시험하지 못한다."""
    parts = ["# SKILL.md\n\n" + read(os.path.join(SKILL, "SKILL.md"))]
    ref = os.path.join(SKILL, "reference")
    for name in sorted(os.listdir(ref)):
        if name.endswith(".md"):
            parts.append("# reference/%s\n\n%s" % (name, read(os.path.join(ref, name))))
    inp = os.path.join(SKILL, "inputs")
    for name in sorted(os.listdir(inp)):
        if name.endswith(".json"):
            parts.append("# inputs/%s\n\n```json\n%s\n```" % (name, read(os.path.join(inp, name))))
    return "\n\n---\n\n".join(parts)


def sections():
    """쓸 절 목록을 01_placement.md 에서 읽는다. 여기에 손으로 적으면
    스킬과 어긋나고, 어긋나면 어느 쪽이 맞는지 아무도 모른다."""
    txt = read(os.path.join(SKILL, "reference", "01_placement.md"))
    m = re.search(r"## Section by section(.*?)\n\n\*\*", txt, re.S)
    out = []
    for line in m.group(1).split("\n"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 4 or c[0] in ("Section", "---") or set(c[0]) <= set("-"):
            continue
        name = c[0].replace("- ", "").replace("**", "").strip()
        if not re.match(r"^(\d|Abstract)", name):
            continue
        if c[1] == "heading only":
            continue
        out.append((name, c[1], c[2], c[3]))
    return out


def ask(messages, log):
    payload = {"model": MODEL, "messages": messages, "temperature": 0.2,
               "max_tokens": MAX_TOKENS, "reasoning_effort": REASONING}
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer %s" % key(),
                 "Content-Type": "application/json"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            ch = js["choices"][0]
            u = js.get("usage", {}) or {}
            det = u.get("completion_tokens_details", {}) or {}
            log.update({"served_model": js.get("model"),
                        "finish_reason": ch.get("finish_reason"),
                        "completion_tokens": u.get("completion_tokens"),
                        "reasoning_tokens": det.get("reasoning_tokens"),
                        "prompt_tokens": u.get("prompt_tokens")})
            # 과제가 작성자를 지정한다. 다른 모델이 답했으면 그대로 보고한다.
            norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
            served = js.get("model") or ""
            if served and not norm(served).startswith(norm(MODEL)):
                raise RuntimeError("응답 모델이 %r 다" % served)
            txt = ch["message"].get("content")
            if not txt:
                # 2 회차 실측: 추론만 하고 본문 없이 돌아오는 절이 18 개 중
                # 2 개 있었다 (finish_reason=stop 인데 content 가 비었다).
                # 교수님 환경에서도 같은 일이 나지만 거기서는 사람이 한 번 더
                # 시키면 그만이다. 그러니 여기서도 한 번 더 시킨다.
                if i < 3:
                    time.sleep(3)
                    continue
                raise RuntimeError("본문 없이 응답 (finish_reason=%s, 추론 %s토큰)"
                                   % (ch.get("finish_reason"), det.get("reasoning_tokens")))
            return txt
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:200]
            if e.code in (429, 500, 502, 503) and i < 3:
                time.sleep(5 * (i + 1))
                continue
            raise RuntimeError("HTTP %d: %s" % (e.code, msg))
    raise RuntimeError("재시도 소진")


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        PROJ, "experiment", "report_runs",
        "skillonly_" + time.strftime("%Y%m%d-%H%M"))
    os.makedirs(out_dir, exist_ok=True)

    bundle = skill_bundle()
    secs = sections()
    # 지시는 스킬에 있다. 여기서는 스킬을 건넬 뿐이다.
    system = (bundle + "\n\n---\n\nThe files above are your skill. Follow them. "
              "Write the report one section per response, as SKILL.md requires.")

    body, logs = [], []
    t0 = time.time()
    for i, (name, words, lo, hi) in enumerate(secs):
        # 직전 절의 마지막 문장을 되짚게 한다. 잘렸으면 거기서 드러난다.
        tail = ""
        if body:
            prev = [s for s in re.split(r"(?<=[.!?])\s+", body[-1].strip()) if s]
            tail = ("\n\nThe last sentence you wrote was:\n\n%s\n\nIf that sentence "
                    "is incomplete, say so before continuing." % prev[-1][:400])
        user = ("Write section %s now, and nothing else. Its bounds are %s to %s "
                "words of prose (the finished section measured %s)." % (name, lo, hi, words)) + tail
        log = {"section": name, "bounds": [lo, hi]}
        t1 = time.time()
        try:
            txt = ask([{"role": "system", "content": system},
                       {"role": "user", "content": user}], log)
        except Exception as e:
            log["error"] = str(e)
            logs.append(log)
            print("  %-18s 실패: %s" % (name, str(e)[:70]))
            continue
        log["seconds"] = round(time.time() - t1, 1)
        prose = [ln for ln in txt.split("\n")
                 if not ln.startswith("![") and not ln.startswith("|")
                 and not re.match(r"^\s*\*\*\s*T\d+", ln)]
        log["words"] = len(" ".join(prose).split())
        log["in_bounds"] = int(lo) <= log["words"] <= int(hi)
        body.append(txt)
        logs.append(log)
        print("  %-18s %4d단어 (%s~%s) %s  %.0f초  %s"
              % (name, log["words"], lo, hi, "O" if log["in_bounds"] else "X",
                 log["seconds"], log["finish_reason"]))
        sys.stdout.flush()

    io.open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8",
            newline="\n").write("\n\n".join(body))
    io.open(os.path.join(out_dir, "rounds.json"), "w", encoding="utf-8",
            newline="\n").write(json.dumps(logs, ensure_ascii=False, indent=1))
    okn = sum(1 for g in logs if g.get("in_bounds"))
    cut = [g["section"] for g in logs if g.get("finish_reason") == "length"]
    print("\n절 %d/%d 작성, 분량 통과 %d, 전체 %.1f분"
          % (len([g for g in logs if "words" in g]), len(secs), okn,
             (time.time() - t0) / 60.0))
    if cut:
        print("상한에 걸려 잘린 절: %s" % ", ".join(cut))
    print(out_dir)


if __name__ == "__main__":
    main()
