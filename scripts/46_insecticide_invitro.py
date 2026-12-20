# -*- coding: utf-8 -*-
"""
살충제 15종의 시험관(in vitro) 종점을 NICEATM ICE 에서 받는다.
약물 32종에 대해 23_ice_neuro_assays.py 가 한 일을 살충제 쪽에 그대로 포갠다.

왜 다시 받는가
  44_insecticide_collect.py 돌릴 때 ice.ntp.niehs.nih.gov 가 응답하지 않아
  15종 전부 access_blocked_timeout 으로 44_insecticide_gaps.csv 에 적혔다.
  그 기록은 남겨 둔다(지우지 않는다). 지금은 호스트가 살아 있어 다시 받는다.

방법
  POST https://ice.ntp.niehs.nih.gov/api/v1/search  {"chemids": [...]}
  - GET ?chemid= 와 달리 여러 물질을 한 번에 묻는다. 대신 아주 느리다.
    요청당 180초까지 기다리고 몇 개씩 끊어 묻는다.
  - 신경 관련 시험 분류는 23 의 NEURO / NOT_NEURO 정규식을 그대로 가져다 쓴다.
    같은 기준으로 걸러야 두 갈래(약물/살충제)를 이어 붙일 수 있다.
  - 출력 열은 23_ice_all_endpoints.csv / 23_ice_neuro_endpoints.csv 와 동일하다.
    다만 살충제에는 grid_class(약물 계열) 가 없으므로 빈칸으로 두고,
    물질명은 substance 열에 ingredient 를 넣는다.

ICE 가 비면 (보조 경로)
  EPA CompTox/ToxCast 쪽을 PubChem BioAssay 색인으로 받아
  46_insecticide_toxcast.csv 에 따로 쓴다. ICE 파일과 절대 섞지 않는다.
  두 자료는 시험 집합 자체가 달라서 한 표에 묶으면 비교가 거짓말이 된다.

한계
  시험관 자료다. 세포에서의 변화가 사람 신경독성을 뜻하지 않는다.
  서로 다른 시험의 값을 겨루어 순위를 매기지 않는다.
"""
import csv
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

ICE = "https://ice.ntp.niehs.nih.gov/api/v1/search"
PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
CACHE_PATH = os.path.join(DATA, "_cache_layer46.json")

# --- 23 에서 그대로 가져온 분류 기준 (바꾸면 두 갈래를 못 이어 붙인다) ---
NEURO = re.compile(
    r"\bneuro\w*|\bneurit\w*|\bneuron\w*|\bsynap\w*|\baxon\w*|\bdendrit\w*|"
    r"\bglia\w*|\bastrocyt\w*|\bmyelin\w*|\bnerve\b|\bbrain\b|\bhN2\b|"
    r"\bNOG\b|\bNFA\b|\bMEA\b|\bgaba\w*|\bopioid\b|\bopr[mkd]1\b|\bchrn\w*|"
    r"\bdrd\d\b|\bhtr\d\w*|\bslc6a\d\b|\bacetylcholinesterase\b|\b\w{0,2}ache\b",
    re.I)
NOT_NEURO = re.compile(r"neuropilin|nerve growth factor|\bngf\b|botulinum", re.I)

LIMIT = ("시험관 자료다. 세포에서의 변화가 사람 신경독성을 뜻하지 않는다. "
         "활성은 세포독성과 분리해 읽어야 한다. 서로 다른 시험의 값을 겨루어 "
         "순위를 매기지 않는다.")

ALL_COLS = ["substance", "grid_class", "casrn", "casrn_source", "dtxsid",
            "substance_name_ice", "assay", "endpoint", "value", "unit",
            "species", "receptor_species", "tissue", "assay_source",
            "in_vitro_format", "reference", "pubmed_id",
            "source_db", "source_url", "retrieved_date", "limitation"]
NEURO_COLS = ALL_COLS + ["matched_term"]

# ICE 가 얇게 나온 물질만 보조 경로로 넘긴다.
#   (가) 종점이 아예 0건이거나
#   (나) 종점은 있는데 신경 관련이 0건인 경우
# (나) 를 넣는 이유: 이 과제의 결과축은 신경계다. Metofluthrin 처럼 종점 117건에
# 신경 종점 0건이면 신경 쪽으로는 빈손인 것이라 보조 경로를 한 번 더 두드린다.
THIN = 0
THIN_NEURO = 0

# --------------------------------------------------------------------------
# 캐시: 중단되어도 이어 돌릴 수 있게 응답을 통째로 적어 둔다.
# --------------------------------------------------------------------------
_cache = {}
_lock = threading.Lock()


def cache_load():
    global _cache
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                _cache = json.load(f)
            print("캐시 %d건 읽음" % len(_cache))
        except Exception as e:
            print("캐시 읽기 실패(무시하고 새로 받는다): %s" % e)
            _cache = {}


def cache_save():
    """스레드에서도 불린다. 통째로 다시 쓰되 임시파일 후 교체라 중간에 끊겨도 깨지지 않는다."""
    with _lock:
        snap = dict(_cache)
    tmp = CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False)
    os.replace(tmp, CACHE_PATH)


def fetch(key, url, post=None, timeout=180, tries=3):
    """캐시 우선. 실패는 캐시에 넣지 않아 다음 실행에서 다시 시도한다."""
    with _lock:
        if key in _cache:
            return _cache[key]
    last = "unreachable"
    for i in range(tries):
        try:
            if post is None:
                req = urllib.request.Request(url)
            else:
                req = urllib.request.Request(
                    url, data=json.dumps(post).encode("utf-8"),
                    headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read().decode("utf-8", "replace"))
            with _lock:
                _cache[key] = out
            cache_save()
            return out
        except urllib.error.HTTPError as e:
            if e.code == 404:
                out = {"__notfound__": True}
                with _lock:
                    _cache[key] = out
                cache_save()
                return out
            if e.code == 403:
                # 막힌 것이다. 우회하지 않는다.
                return {"__blocked__": "HTTP 403"}
            if e.code == 429:
                # 너무 빨리 물었다는 뜻이다. 속도를 늦추는 것이 올바른 응답이고
                # 우회가 아니다. 남은 시도에서 한참 쉬었다 한 번 더 묻는다.
                last = "HTTP 429 (rate limited)"
                if i == tries - 1:
                    return {"__blocked__": last}
                time.sleep(60.0 * (i + 1))
                continue
            last = "HTTP %d" % e.code
        except Exception as e:
            last = str(e)[:200]
        if i < tries - 1:
            time.sleep(5.0 * (i + 1))
    return {"__error__": last}


def load_ingredients():
    out = []
    p = os.path.join(DATA, "44_insecticide_identity.csv")
    with open(p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            nm = (r.get("ingredient") or "").strip()
            if not nm:
                continue
            out.append({
                "ingredient": nm,
                "cid": (r.get("pubchem_cid") or "").strip(),
                "cas": (r.get("cas_pubchem") or "").strip(),
                "inchikey": (r.get("inchikey") or "").strip(),
            })
    return out


def ice_rows(ing, eps, chemid, chemid_kind):
    """ICE 종점 목록 -> (전체행, 신경행, 탈락시험dict)"""
    rows, neuro, excluded = [], [], {}
    for e in eps:
        assay = (e.get("assay") or "")
        rec = {
            "substance": ing["ingredient"],
            "grid_class": "",          # 살충제에는 약물 계열 축이 없다
            "casrn": chemid if chemid_kind == "cas_pubchem" else ing["cas"],
            "casrn_source": chemid_kind,
            "dtxsid": e.get("dtxsid", ""),
            "substance_name_ice": e.get("substanceName", ""),
            "assay": assay, "endpoint": e.get("endpoint", ""),
            "value": e.get("value", ""), "unit": e.get("unit", ""),
            "species": e.get("species", ""),
            "receptor_species": e.get("receptorSpecies", ""),
            "tissue": e.get("tissue", ""),
            "assay_source": e.get("assaySource", ""),
            "in_vitro_format": e.get("inVitroAssayFormat", ""),
            "reference": e.get("reference", ""),
            "pubmed_id": e.get("pubMedId", ""),
            "source_db": "NICEATM ICE (EPA invitroDB)",
            "source_url": "https://ice.ntp.niehs.nih.gov/",
            "retrieved_date": TODAY, "limitation": LIMIT,
        }
        rows.append(rec)
        # ICE 시험명은 밑줄로 이어 붙인다. 밑줄은 단어문자라 \bNeuron 이
        # "_NeuronCount" 에 걸리지 않는다. 밑줄을 공백으로 바꿔 둔다(23 과 동일).
        hay = re.sub(r"[_\-]", " ", assay + " " + (e.get("endpoint") or "")
                     + " " + (e.get("tissue") or ""))
        if NEURO.search(hay) and not NOT_NEURO.search(hay):
            rec2 = dict(rec)
            rec2["matched_term"] = NEURO.search(hay).group(0)
            neuro.append(rec2)
        elif NOT_NEURO.search(hay):
            excluded[assay] = "vetoed_by_NOT_NEURO"
        else:
            excluded.setdefault(assay, "no_neuro_term")
    return rows, neuro, excluded


def extract_endpoints(res):
    """ICE 응답에서 종점 목록을 꺼낸다. 응답 모양이 바뀌어도 버티게 둔다."""
    if isinstance(res, list):
        return res
    if not isinstance(res, dict):
        return []
    for k in ("endPoints", "endpoints", "results", "data"):
        v = res.get(k)
        if isinstance(v, list):
            return v
    return []


def toxcast_for(ing):
    """PubChem BioAssay 색인으로 ToxCast/CompTox 종점을 받는다 (보조 경로)."""
    cid = ing["cid"]
    if not cid:
        return [], "no_pubchem_cid", ""
    url = "%s/compound/cid/%s/assaysummary/JSON" % (PUG, cid)
    js = fetch("pc_assay:%s" % cid, url, timeout=120)
    if isinstance(js, dict) and "__blocked__" in js:
        return [], "access_blocked", js["__blocked__"]
    if isinstance(js, dict) and "__error__" in js:
        return [], "request_failed", js["__error__"]
    if isinstance(js, dict) and js.get("__notfound__"):
        return [], "no_pubchem_assay", "HTTP 404"
    tbl = (js or {}).get("Table", {})
    cols = tbl.get("Columns", {}).get("Column", [])
    out = []
    for r in tbl.get("Row", []):
        d = dict(zip(cols, r.get("Cell", [])))
        src = str(d.get("Assay Source") or d.get("Source") or "")
        name = str(d.get("Assay Name") or "")
        # ToxCast/Tox21/CompTox 유래만 남긴다. 나머지는 문헌 결합실험 창고다.
        hay = src + " " + name
        if not re.search(r"toxcast|tox21|comptox|epa|ncct|cctc?e", hay, re.I):
            continue
        hay2 = re.sub(r"[_\-]", " ", name)
        mt = NEURO.search(hay2)
        out.append({
            "substance": ing["ingredient"],
            "pubchem_cid": cid,
            "casrn": ing["cas"],
            "aid": d.get("AID", ""),
            "assay_name": name[:300],
            "assay_source": src,
            "target_geneid": d.get("Target GeneID", ""),
            "target_accession": d.get("Target Accession", ""),
            "target_name": str(d.get("Target Name") or "")[:200],
            "activity_outcome": d.get("Activity Outcome", ""),
            "activity_name": d.get("Activity Name", ""),
            "activity_value_um": d.get("Activity Value [uM]", ""),
            "neuro_match": (mt.group(0) if (mt and not NOT_NEURO.search(hay2))
                            else ""),
            "source_db": "PubChem BioAssay (EPA ToxCast/Tox21 색인분)",
            "source_url": "https://pubchem.ncbi.nlm.nih.gov/compound/%s#section=BioAssay-Results" % cid,
            "retrieved_date": TODAY,
            "limitation": LIMIT + " ICE 자료와 시험 집합이 달라 한 표로 묶지 않는다.",
        })
    if not out:
        return [], "no_toxcast_assay", "assaysummary 행 %d개 중 EPA 유래 없음" % len(tbl.get("Row", []))
    return out, "", ""


def dump(name, data, cols):
    p = os.path.join(DATA, name)
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(data)
    return p


def main():
    cache_load()
    ings = load_ingredients()
    print("살충제 성분 %d종\n" % len(ings))

    all_rows, neuro_rows, gaps = [], [], []
    excluded = {}
    per_ing = {}

    # --- 1단계: ICE -------------------------------------------------------
    # 한 물질에 3700여 종점이 돌아오고 한 요청이 175초쯤 걸린다(예비 확인).
    # 처음에 3가닥을 동시에 보냈더니 ICE 가 HTTP 429 로 끊었다. 한 번에 하나씩,
    # 사이를 두고 묻는다(요청 속도를 늦추는 것이지 제한을 우회하는 것이 아니다).
    # 응답은 캐시에 쌓이므로 중단되어도 이어 돌릴 수 있다.
    PAUSE = 10.0

    def one(ing):
        cid_val = ing["cas"] or ing["inchikey"]
        k = "cas_pubchem" if ing["cas"] else ("inchikey" if ing["inchikey"] else "")
        if not cid_val:
            return ing, "", "", None, 0.0
        t0 = time.time()
        cached = cid_val in [kk.split(":", 1)[1] for kk in _cache if kk.startswith("ice1:")]
        res = fetch("ice1:" + cid_val, ICE, post={"chemids": [cid_val]},
                    timeout=300, tries=3)
        if not cached:
            time.sleep(PAUSE)
        return ing, cid_val, k, res, time.time() - t0

    blocked = False
    for _ing in ings:
            ing, cid_val, k, res, dt = one(_ing)
            name = ing["ingredient"]
            if not cid_val:
                gaps.append({"ingredient": name, "step": "ice",
                             "reason": "no_chemid",
                             "detail": "CASRN/InChIKey 둘 다 없음"})
                per_ing[name] = 0
                continue
            if isinstance(res, dict) and "__blocked__" in res:
                blocked = True
                gaps.append({"ingredient": name, "step": "ice",
                             "reason": "access_blocked",
                             "detail": "%s. 우회하지 않고 이 출처를 멈춘다"
                                       % res["__blocked__"]})
                per_ing[name] = 0
                print("  %-22s 차단됨 (%s)" % (name, res["__blocked__"]))
                continue
            if isinstance(res, dict) and ("__error__" in res or res.get("__notfound__")):
                det = res.get("__error__", "HTTP 404")
                gaps.append({"ingredient": name, "step": "ice",
                             "reason": "request_failed", "detail": str(det)[:200]})
                per_ing[name] = 0
                print("  %-22s 요청 실패: %s" % (name, str(det)[:80]))
                continue

            eps = extract_endpoints(res)
            if not eps:
                gaps.append({"ingredient": name, "step": "ice",
                             "reason": "no_ice_endpoint",
                             "detail": "chemid=%s (%s) 로 질의, 종점 0건" % (cid_val, k)})
                per_ing[name] = 0
                print("  %-22s %-14s 종점 없음" % (name, cid_val))
                continue

            r, n, ex = ice_rows(ing, eps, cid_val, k)
            all_rows.extend(r)
            neuro_rows.extend(n)
            for a, v in ex.items():
                if v == "vetoed_by_NOT_NEURO":
                    excluded[a] = v
                else:
                    excluded.setdefault(a, v)
            per_ing[name] = len(r)
            print("  %-22s %-14s 종점 %-5d 신경 %-4d (%.0fs)"
                  % (name, cid_val, len(r), len(n), dt))
    if blocked:
        print("  ICE 가 막아 일부 물질을 못 받았다. 우회하지 않는다.")

    p1 = dump("46_insecticide_ice_all.csv", all_rows, ALL_COLS)
    p2 = dump("46_insecticide_ice_neuro.csv", neuro_rows, NEURO_COLS)
    p3 = dump("46_insecticide_ice_excluded.csv",
              [{"assay": k, "excluded_by": v} for k, v in sorted(excluded.items())],
              ["assay", "excluded_by"])

    # --- 2단계: ICE 가 얇은 물질만 보조 경로 -------------------------------
    neuro_per_ing = {}
    for r in neuro_rows:
        neuro_per_ing[r["substance"]] = neuro_per_ing.get(r["substance"], 0) + 1
    thin = [i for i in ings
            if per_ing.get(i["ingredient"], 0) <= THIN
            or neuro_per_ing.get(i["ingredient"], 0) <= THIN_NEURO]
    tox_rows = []
    if thin:
        print("\nICE 가 얇은 물질 %d종 (종점<=%d 또는 신경 종점<=%d)"
              " -> PubChem/ToxCast 보조 경로" % (len(thin), THIN, THIN_NEURO))
        for ing in thin:
            rows, reason, detail = toxcast_for(ing)
            if reason:
                gaps.append({"ingredient": ing["ingredient"], "step": "toxcast",
                             "reason": reason, "detail": detail})
                print("  %-22s %s" % (ing["ingredient"], reason))
            else:
                tox_rows.extend(rows)
                nn = sum(1 for r in rows if r["neuro_match"])
                print("  %-22s ToxCast 종점 %-4d 신경어 %d"
                      % (ing["ingredient"], len(rows), nn))
            time.sleep(0.4)

    TOX_COLS = ["substance", "pubchem_cid", "casrn", "aid", "assay_name",
                "assay_source", "target_geneid", "target_accession",
                "target_name", "activity_outcome", "activity_name",
                "activity_value_um", "neuro_match",
                "source_db", "source_url", "retrieved_date", "limitation"]
    p5 = dump("46_insecticide_toxcast.csv", tox_rows, TOX_COLS) if tox_rows else None

    p4 = dump("46_invitro_gaps.csv", gaps,
              ["ingredient", "step", "reason", "detail"])

    # --- 보고 -------------------------------------------------------------
    print("\n" + "=" * 62)
    print("46_insecticide_ice_all.csv       %6d행" % len(all_rows))
    print("46_insecticide_ice_neuro.csv     %6d행 (물질 %d종)"
          % (len(neuro_rows), len({r["substance"] for r in neuro_rows})))
    print("46_insecticide_ice_excluded.csv  %6d행" % len(excluded))
    print("46_insecticide_toxcast.csv       %6d행" % len(tox_rows))
    print("46_invitro_gaps.csv              %6d행" % len(gaps))

    print("\n성분별 ICE 종점 / 신경 종점")
    nn = {}
    for r in neuro_rows:
        nn[r["substance"]] = nn.get(r["substance"], 0) + 1
    for ing in ings:
        s = ing["ingredient"]
        print("   %-24s %5d / %4d" % (s, per_ing.get(s, 0), nn.get(s, 0)))

    byassay = {}
    for r in neuro_rows:
        byassay.setdefault(r["assay"], set()).add(r["substance"])
    print("\n신경 시험별 물질 수 (상위 20)")
    for a, s in sorted(byassay.items(), key=lambda x: (-len(x[1]), x[0]))[:20]:
        print("   %-52s %d" % (a[:52], len(s)))

    print("\n저장: %s" % ", ".join(
        os.path.basename(p) for p in (p1, p2, p3, p4, p5) if p))


if __name__ == "__main__":
    main()
