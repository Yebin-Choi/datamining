# -*- coding: utf-8 -*-
"""openFDA 공용 호출기. 키, 속도 제한, 스레드 풀, 캐시를 한 곳에 모은다.

왜 한 곳인가
  03a, 03a2, 03a3, 03b 가 각자 call() 과 sleep 을 갖고 있었다. 키를 넣는
  것도 각자였고 03a 는 아예 키를 쓰지 않았다. 수집을 다시 돌려야 하는데
  네 곳을 따로 고치면 한 곳을 빠뜨린다.

왜 스레드인가
  이 일은 CPU 가 아니라 네트워크가 느려서 오래 걸린다. 프로세스를 띄워도
  빨라지지 않는다. 스레드로 동시에 기다리는 것이 맞다.

속도 제한
  키가 있으면 분당 240 요청이다. 열 스레드가 눈치 없이 던지면 429 를
  받는다. 토큰 버킷으로 초당 RATE 건으로 묶는다.
"""
import io
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
BASE = "https://api.fda.gov/drug/event.json"
UA = "datamining-coursework/1.0 (python-urllib)"

# 다른 일에도 컴퓨터를 써야 한다. **여덟 개를 넘기지 않는다** - 이 컴퓨터는
# 논리 코어가 24 개지만 동시에 과제 여러 개를 돌리므로 8 이 상한이다.
# 44 번은 ICE 가 동시 요청에 HTTP 429 를 돌려줘 빈 파일을 쓴 적이 있다
# (09_validate_inputs.py 참고). 낮추는 쪽이 속도보다 안전하다.
WORKERS = 8
# 키가 있으면 분당 240. 초당 3.5 면 분당 210 이라 여유가 있다.
RATE = 3.5


ENV_PATHS = (os.path.join(PROJ, ".env"),
             os.path.join(os.path.dirname(PROJ), "_not_for_upload", ".env"))


def api_key():
    """키는 final/.env 또는 ../_not_for_upload/.env 에서 읽는다(앞이 우선).
    값과 경로를 출력하거나 저장하지 않는다."""
    for p in ENV_PATHS:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8-sig"):
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "OPENFDA_API_KEY":
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    return os.environ.get("OPENFDA_API_KEY", "").strip()


class Bucket(object):
    """초당 rate 건으로 묶는 토큰 버킷. 스레드가 여기서 줄을 선다."""

    def __init__(self, rate):
        self.rate = float(rate)
        self.lock = threading.Lock()
        self.next_at = time.time()

    def take(self):
        with self.lock:
            now = time.time()
            if self.next_at < now:
                self.next_at = now
            wait = self.next_at - now
            self.next_at += 1.0 / self.rate
        if wait > 0:
            time.sleep(wait)


_BUCKET = Bucket(RATE)
_KEY = None
_KEY_LOCK = threading.Lock()


def _key():
    global _KEY
    with _KEY_LOCK:
        if _KEY is None:
            _KEY = api_key()
    return _KEY


def call(url, tries=5):
    """(json, status). 검색 결과가 없으면 openFDA 는 404 를 준다."""
    k = _key()
    if k:
        url = url + ("&" if "?" in url else "?") + "api_key=" + k
    for i in range(tries):
        _BUCKET.take()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace")), 200
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, 404
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return None, e.code
        except Exception:
            if i == tries - 1:
                return None, -1
            time.sleep(2 * (i + 1))
    return None, -1


def q_drug(name):
    """제품명 필드 하나만 본다. 신고자가 적어 넣은 문자열이라 상표명으로 적힌
    보고는 통째로 빠진다. 과거 수집과 비교할 때만 쓰고, 새 수집에는 q_sub 를 쓴다."""
    return 'patient.drug.medicinalproduct:' + urllib.parse.quote('"%s"' % name, safe="")


# 성분 하나를 가리키는 이름이 FAERS 안에서 여러 개다. INCB 목록의 INN 하나로만
# 조회하면 그 이름으로 적힌 보고만 세어진다. 실제로 확인한 차이:
#   carisoprodol  제품명 10,149 vs 성분명 19,035 (상표 SOMA 10,816 이 따로 있다)
#   GHB           INCB 철자로 0 vs 성분명 sodium oxybate 65,821 (XYREM 62,252)
# 그래서 한 성분을 **알려진 모든 이름의 합집합** 으로 센다.
ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "xyrem", "ghb",
                                  "gamma-hydroxybutyric acid"],
    "carisoprodol": ["soma"],
    "meprobamate": ["miltown", "equanil"],
    "phenobarbital": ["luminal", "phenobarbitone"],
    "pentobarbital": ["nembutal", "pentobarbitone"],
    "amobarbital": ["amytal"],
    "secobarbital": ["seconal"],
    "methylphenobarbital": ["mephobarbital", "mebaral"],
    "pethidine": ["meperidine", "demerol"],
    "dihydrocodeine": ["dhc"],
}
FIELDS = ("patient.drug.openfda.generic_name",
          "patient.drug.openfda.substance_name",
          "patient.drug.medicinalproduct")


def names_for(name):
    """한 성분을 조회할 이름 전부. 출력에 그대로 남겨 채점자가 검증할 수 있게 한다."""
    n = name.lower().strip()
    return [n] + [a for a in ALIAS.get(n, []) if a != n]


def q_sub(name):
    """성분명 + 물질명 + 제품명 세 필드를, 알려진 이름 전부로 OR 조회한다."""
    terms = []
    for nm in names_for(name):
        q = '"%s"' % nm
        for f in FIELDS:
            terms.append("%s:%s" % (f, q))
    return urllib.parse.quote("(" + " OR ".join(terms) + ")", safe="")


def q_rx(term):
    return 'patient.reaction.reactionmeddrapt:' + urllib.parse.quote('"%s"' % term, safe="")


def total(search=None):
    url = BASE + "?limit=1" + ("&search=" + search if search else "")
    js, st = call(url)
    if js is None:
        return 0 if st == 404 else None
    return js["meta"]["results"]["total"]


def reaction_dist(search=None):
    url = (BASE + "?count=patient.reaction.reactionmeddrapt.exact&limit=1000"
           + ("&search=" + search if search else ""))
    js, st = call(url)
    if js is None:
        return {} if st == 404 else None
    return {r["term"]: r["count"] for r in js.get("results", [])}


def pmap(fn, items, workers=WORKERS, label=""):
    """items 를 스레드로 나눠 fn 에 넘기고 입력 순서대로 결과를 돌려준다.

    예외를 삼키지 않는다. 조용히 넘어간 실패가 빈 칸으로 남아 분석을
    망가뜨린 적이 있다 (attempts_log #2).
    """
    items = list(items)
    out = [None] * len(items)
    done = [0]
    lock = threading.Lock()

    def run(i_it):
        i, it = i_it
        v = fn(it)
        with lock:
            done[0] += 1
            if label and (done[0] % 25 == 0 or done[0] == len(items)):
                print("   %s %d/%d" % (label, done[0], len(items)), flush=True)
        return i, v

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, v in ex.map(run, enumerate(items)):
            out[i] = v
    return out
