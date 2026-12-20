# -*- coding: utf-8 -*-
"""
Upstage API 연결 확인. 보고서 생성(P7)이 전부 여기에 매달려 있으므로 먼저 확인한다.

하는 일
  1. final/.env 에서 UPSTAGE_API_KEY 를 읽는다 (키는 출력하지 않는다)
  2. /v1/models 로 사용 가능한 모델 id 목록을 받는다  -> 정확한 Solar 모델명 확인
  3. 그 중 solar 계열 모델 하나로 짧은 영문 생성을 시켜 실제 응답을 본다

출력: ../data/_solar_check.json  (모델 목록 + 테스트 응답. 키는 저장하지 않는다)
"""
import json
import os
import urllib.error
import urllib.request

# **이 파일은 프로그램이지 모듈이 아니다.** 전체가 최상위 코드라 import 하는
# 것만으로 Upstage 에 실제 요청이 나가고 data/_solar_check.json 을 덮어쓴다.
# 실제로 그렇게 됐다 - api_key() 하나를 시험하려고 import 했다가 호출이 두 번
# 나갔다. 조용히 API 를 부르느니 import 를 시끄럽게 막는다.
if __name__ != "__main__":
    raise ImportError(
        "00_check_solar.py is a program, not a module: importing it sends a "
        "live Upstage request and overwrites data/_solar_check.json. Run it "
        "as a script.")

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
BASE = "https://api.upstage.ai/v1"


ENV_PATHS = (os.path.join(PROJ, ".env"),
             os.path.join(os.path.dirname(PROJ), "_not_for_upload", ".env"))


def api_key():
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


KEY = api_key()
if not KEY:
    raise SystemExit("UPSTAGE_API_KEY not found in final/.env")


def call(path, payload=None):
    url = BASE + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Authorization": "Bearer " + KEY,
                 "Content-Type": "application/json"},
        method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read().decode("utf-8", "replace")), r.status
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read()[:400].decode("utf-8", "replace")
        except Exception:
            pass
        return {"error": body}, e.code
    except Exception as ex:
        return {"error": repr(ex)[:200]}, -1


out = {}

# --- 1. 모델 목록 -------------------------------------------------------
js, st = call("/models")
out["models_status"] = st
if st != 200:
    print("models: HTTP %s  %s" % (st, js.get("error", "")[:200]))
    out["models"] = []
else:
    ids = sorted(m.get("id", "") for m in js.get("data", []))
    out["models"] = ids
    print("사용 가능한 모델 %d개:" % len(ids))
    for i in ids:
        print("   ", i)

# --- 2. solar 계열 하나로 실제 생성 ------------------------------------
cands = [m for m in out.get("models", []) if "solar" in m.lower()]
# 최신(pro) 우선
cands.sort(key=lambda m: ("pro" not in m, m), reverse=False)
model = cands[0] if cands else "solar-pro2"
out["model_tested"] = model
print("\n테스트 모델: %s" % model)

prompt = ("Write exactly two sentences of neutral academic English describing "
          "that a reporting odds ratio measures disproportionality in spontaneous "
          "reports and is not an incidence or a risk.")
js, st = call("/chat/completions", {
    "model": model,
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.2,
    "max_tokens": 200,
})
out["chat_status"] = st
if st == 200:
    txt = js["choices"][0]["message"]["content"].strip()
    out["sample_output"] = txt
    usage = js.get("usage", {})
    out["usage"] = usage
    print("\n--- 생성 결과 ---")
    print(txt)
    print("\n토큰: %s" % usage)
else:
    out["sample_output"] = None
    print("\nchat: HTTP %s  %s" % (st, str(js.get("error", ""))[:300]))

p = os.path.join(PROJ, "data", "_solar_check.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\nwrote %s" % p)
