# -*- coding: utf-8 -*-
"""
S5.6, 보고국가로 층화한 Mantel-Haenszel ROR.

21번에서 확인한 것: 점수 가능한 81쌍 중 29쌍(36%)이 단일국가 지배이고, 원시 ROR
상위 3쌍이 전부 그렇다(하이드로모르폰x클로바잠 115/115 CA, 메타돈x클로바잠 CA,
틸리딘x클로나제팜 95% DE). 원시 순위를 그대로 싣는 것은 국가별 보고 관행을
약리학으로 오독하는 것이다.

그래서 깃발만 꽂지 않고 **보정한다.** 보고국가를 층으로 두고 Mantel-Haenszel 로
층화 ROR 을 구한다. 층 안에서는 그 나라의 보고 관행이 분자와 분모에 똑같이 작용하므로
상쇄된다.

각 층(국가 k)의 2x2
            반응 있음      반응 없음
  쌍 지명    a_k           b_k
  쌍 미지명  c_k           d_k

  a_k  쌍 AND 반응 AND 국가   <- 21번의 count= 결과를 재사용한다(추가 요청 0)
  b_k  쌍 AND 국가 - a_k
  c_k  반응 AND 국가 - a_k
  d_k  국가 전체 - a_k - b_k - c_k

  ROR_MH = sum(a_k d_k / n_k) / sum(b_k c_k / n_k)
  분산은 Robins-Breslow-Greenland 로 구한다.

층은 쌍마다 보고가 많은 상위 4개국으로 제한한다(요청 예산 때문이다). 나머지 국가는
"그 밖"으로 묶지 않고 **제외하고**, 제외한 비중을 열로 적는다, 묶으면 그 안에서
다시 혼란이 생겨 보정의 의미가 사라진다.

한계
  이것은 보고 경향에 대한 보정이지 노출에 대한 보정이 아니다. FAERS 에는 분모가
  없으므로 보정 후에도 발생률,위험도,인과는 아니다. 층이 1개뿐인 쌍은 보정이
  불가능하고, 그 사실을 적는다.

출력 ../data/03_faers_ror_country_adjusted.csv
"""
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
BASE = "https://api.fda.gov/drug/event.json"
AO = "RESPIRATORY DEPRESSION"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")
CACHE = os.path.join(DATA, "_cache_mh.json")
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
MAX_STRATA = 4
# 층이 작으면 MH 는 산술적으로는 맞지만 쓸 수 없는 값을 낸다.
# 첫 판에서 HYDROMORPHONE x ALPRAZOLAM 이 그랬다: GB 층이 a=2, b=1 이어서
# 보정 ROR 이 831 로 튀었다. 보고 3건으로 보정하는 것은 보정이 아니다.
MIN_A_PER_STRATUM = 3      # 층 안에서 쌍 AND 반응이 최소 3건
MIN_PAIR_PER_STRATUM = 10  # 층 안에서 쌍 지명 보고가 최소 10건
MIN_COVERED = 20           # 쓰인 층들이 덮는 쌍 보고 총수
NREQ = [0]


def total(q, key):
    if key in cache:
        return cache[key]
    url = "%s?search=%s&limit=1" % (BASE, urllib.parse.quote(q, safe='":()[]+'))
    for i in range(3):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            n = js.get("meta", {}).get("results", {}).get("total", 0)
            cache[key] = n
            json.dump(cache, open(CACHE, "w", encoding="utf-8"))
            time.sleep(0.25)
            return n
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[key] = 0
                return 0
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(5 * (i + 1))
                continue
            raise
    return None


def mh(strata):
    """Mantel-Haenszel ROR + Robins-Breslow-Greenland 95% CI."""
    num = den = 0.0
    s_P_R = s_PS_QR = s_Q_S = 0.0
    used = 0
    for a, b, c, d in strata:
        n = a + b + c + d
        if n <= 0 or (a + b) == 0 or (c + d) == 0:
            continue
        # 0셀이 있는 층은 그 층만 0.5 보정한다. 전체에 거는 것보다 영향이 작다.
        if min(a, b, c, d) == 0:
            a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
            n = a + b + c + d
        R = a * d / n
        S = b * c / n
        P = (a + d) / n
        Q = (b + c) / n
        num += R
        den += S
        s_P_R += P * R
        s_PS_QR += P * S + Q * R
        s_Q_S += Q * S
        used += 1
    if used == 0 or den == 0 or num == 0:
        return None, None, None, used
    ror = num / den
    var = (s_P_R / (2 * num ** 2)
           + s_PS_QR / (2 * num * den)
           + s_Q_S / (2 * den ** 2))
    se = math.sqrt(var)
    lo = ror * math.exp(-1.96 * se)
    hi = ror * math.exp(1.96 * se)
    return ror, lo, hi, used


def main():
    cc = pd.read_csv(os.path.join(DATA, "03_faers_country_confounding.csv"),
                     encoding="utf-8-sig")
    # 원시 점추정을 같이 들고 간다. 하한과 점추정을 비교하면 사과와 오렌지가 된다.
    _sc = pd.read_csv(os.path.join(DATA, "methods_scores.csv"), encoding="utf-8-sig")
    sc_point = {(r.opioid, r.benzodiazepine): r.m4_ror for _, r in _sc.iterrows()}
    print("보정 대상 %d쌍 (국가 분포를 이미 가지고 있다)" % len(cc))

    # 국가별 전역값은 쌍과 무관하므로 한 번만 받는다
    needed = set()
    dist = {}
    for _, r in cc.iterrows():
        d = {}
        for part in str(r.country_distribution).split(";"):
            if "=" in part:
                k, v = part.rsplit("=", 1)
                try:
                    d[k] = int(v)
                except ValueError:
                    pass
        dist[(r.opioid, r.benzodiazepine)] = d
        needed |= set(list(d)[:MAX_STRATA])
    print("필요한 국가 층 %d개: %s" % (len(needed), ", ".join(sorted(needed))))

    rx_c, tot_c = {}, {}
    for k in sorted(needed):
        rx_c[k] = total('patient.reaction.reactionmeddrapt:"%s" AND '
                        'primarysourcecountry:"%s"' % (AO, k), "rxc:%s" % k)
        tot_c[k] = total('primarysourcecountry:"%s"' % k, "totc:%s" % k)
        print("   %-4s 반응 %9s / 전체 %10s" % (k, f"{rx_c[k]:,}", f"{tot_c[k]:,}"))

    rows = []
    for _, r in cc.sort_values("m4_ror_lo95", ascending=False).iterrows():
        o, b = r.opioid, r.benzodiazepine
        d = dist[(o, b)]
        top = sorted(d.items(), key=lambda kv: -kv[1])[:MAX_STRATA]
        covered = sum(v for _, v in top)
        strata, detail = [], []
        for k, a in top:
            pc = total('patient.drug.medicinalproduct:"%s" AND '
                       'patient.drug.medicinalproduct:"%s" AND '
                       'primarysourcecountry:"%s"' % (o.lower(), b.lower(), k),
                       "pc:%s:%s:%s" % (o, b, k))
            if pc is None:
                continue
            bb = max(0, pc - a)
            cc_ = max(0, rx_c.get(k, 0) - a)
            dd = max(0, tot_c.get(k, 0) - a - bb - cc_)
            if a < MIN_A_PER_STRATUM or pc < MIN_PAIR_PER_STRATUM:
                detail.append("%s(a=%d,pair=%d,SKIPPED:too small)" % (k, a, pc))
                continue
            strata.append((a, bb, cc_, dd))
            detail.append("%s(a=%d,b=%d)" % (k, a, bb))
        ror, lo, hi, used = mh(strata)
        covered_used = sum(x[0] + x[1] for x in strata)
        if covered_used < MIN_COVERED:
            ror = lo = hi = None
        rows.append({
            "opioid": o, "benzodiazepine": b, "pair": r.pair,
            "ror_raw_point": sc_point.get((o, b)),
            "ror_raw_lo95": r.m4_ror_lo95,
            "ror_mh": (round(ror, 3) if ror else None),
            "ror_mh_lo95": (round(lo, 3) if lo else None),
            "ror_mh_hi95": (round(hi, 3) if hi else None),
            "n_strata_used": used,
            "pair_reports_in_used_strata": covered_used,
            "adjustable": bool(used >= 2 and ror is not None),
            "strata_detail": " ".join(detail),
            "reports_covered_by_strata": covered,
            "reports_with_country": r.n_reports_with_country,
            "fraction_covered": (round(covered / r.n_reports_with_country, 3)
                                 if r.n_reports_with_country else None),
            "single_country_dominated": r.single_country_dominated,
        })
        print("   %-30s raw %9.1f -> MH %10s (쓴 층 %d, 보고 %d)"
              % (r.pair[:30], sc_point.get((o, b)) or float("nan"),
                 ("%.1f" % ror) if ror else "보정불가", used, covered_used))

    out = pd.DataFrame(rows)
    out["method"] = ("Mantel-Haenszel stratified ROR with Robins-Breslow-Greenland "
                     "95%% CI, strata = up to %d reporter countries" % MAX_STRATA)
    out["source_db"] = "openFDA /drug/event.json (FAERS)"
    out["retrieved_date"] = RETRIEVED
    out["key_limitation"] = (
        "This adjusts for reporting PROPENSITY by country, not for exposure. FAERS has "
        "no denominator of treated patients, so neither the raw nor the adjusted ROR is "
        "an incidence, a risk or a causal estimate. Pairs with one usable stratum "
        "(adjustable=False) cannot be adjusted: their raw value is confounded with a "
        "single country's reporting practice and this project does not rank them. "
        "Strata smaller than a=%d or %d pair reports are dropped, and a pair needs %d "
        "pair reports inside the usable strata: Mantel-Haenszel on three reports is "
        "arithmetically defined but meaningless."
        % (MIN_A_PER_STRATUM, MIN_PAIR_PER_STRATUM, MIN_COVERED))
    out.to_csv(os.path.join(DATA, "03_faers_ror_country_adjusted.csv"),
               index=False, encoding="utf-8-sig")

    adj = out[out.adjustable]
    print("\n보정 가능 %d / %d쌍 | 요청 %d회" % (len(adj), len(out), NREQ[0]))
    print("\n보정 후 상위 10 (MH 하한 95% 순)")
    print(adj.nlargest(10, "ror_mh_lo95")[
        ["pair", "ror_raw_point", "ror_mh", "ror_mh_lo95", "n_strata_used",
         "pair_reports_in_used_strata", "single_country_dominated"]]
        .to_string(index=False))
    print("\n보정으로 순위가 가장 크게 움직인 쌍")
    adj2 = adj[adj.ror_raw_point.notna()].copy()
    adj2["fold_change"] = (adj2.ror_mh / adj2.ror_raw_point).round(2)
    print(adj2.reindex(adj2.fold_change.sub(1).abs().sort_values(ascending=False).index)
          .head(8)[["pair", "ror_raw_point", "ror_mh", "fold_change",
                    "single_country_dominated"]].to_string(index=False))


if __name__ == "__main__":
    main()
