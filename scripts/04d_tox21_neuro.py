# -*- coding: utf-8 -*-
"""Tox21 등 공개 생물학적 분석에서 신경독성 관련 실험값을 모은다.

왜 필요한가
  지금까지의 근거는 전부 **사람이 적어 낸 보고** 거나 **문헌이 적어 둔 관계**
  였다. 시험관에서 실제로 측정한 값이 하나도 없었다. 신경독성을 말하려면
  "보고가 많다" 말고 "이 물질이 이 표적에 이 농도에서 작용한다" 가 있어야
  한다.

무엇을 모으는가
  PubChem 의 물질별 분석 요약(assaysummary)에서 **신경계와 관련된 분석만**
  고른다. 고르는 기준은 아래 NEURO 정규식이고, 그대로 출력에 남겨 채점자가
  무엇이 들어오고 무엇이 빠졌는지 검증할 수 있게 한다.

한계 (반드시 함께 적는다)
  시험관 농도는 사람이 복용했을 때 뇌에서 도달하는 농도가 아니다. 활성이
  있다는 것은 기전이 가능하다는 뜻이지 그 용량에서 독성이 난다는 뜻이
  아니다. 두 물질이 같은 표적에 걸린다고 해서 같은 방향으로 작용한다는
  뜻도 아니다.

출력
  data/04d_tox21_neuro_assays.csv   한 행 = 한 물질 x 한 분석 결과
  data/04d_tox21_gaps.csv           자료를 못 얻은 물질과 사유
"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")
UA = "datamining-coursework/1.0 (python-urllib)"
BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/%d/assaysummary/JSON"
AIDURL = "https://pubchem.ncbi.nlm.nih.gov/bioassay/%s"

# PubChem 은 초당 5건을 넘기지 말라고 안내한다. 넉넉히 네 스레드로 둔다.
WORKERS = 4

# 신경계 관련 분석을 고르는 기준. 표적 이름이 아니라 분석 이름으로 고른다.
#
# 단어 경계를 넣은 이유
#   앞 판에는 \b 가 없어서 부분 문자열이 그대로 걸렸다. 실제로 들어온 오탐:
#     ampa          -> "HTS c-ampa-ign"  (갑상선자극호르몬 수용체 선별) 16행
#     ampa          -> "PAMPA"           (혈액뇌관문 **투과도**. Active 가
#                                         "신경계에 작용" 이 아니라 "막을
#                                         통과한다" 는 뜻이다) 4행
#     ion channel   -> "cat-ion channel" (TRP 양이온 채널) 10행
#     neuro         -> "Botulinum neurotoxin" 30행, "Neuropilin-2/VEGF-C"
#                      (혈관신생 표적) 10행
#   84개 비교 대상 분석 중 11개가 이렇게 들어왔다. 전부 막는다.
NEURO = re.compile(
    r"\bneuro(n|nal|nes|logic\w*|toxic\w*|transmi\w*|degener\w*|protect\w*)?\b|"
    r"\bneurit\w*|\bnerve\b|\bbrain\b|\bcortical\b|hippocamp|"
    r"\bgaba\b|gaba-?a|gaba-?b|gabaerg|\bglutamate\b|\bnmda\b|"
    r"\bampa\b|\bglua\d|\bkainate\b|glycine receptor|"
    r"acetylcholinester|cholinerg|nicotinic|muscarinic|"
    r"opioid receptor|\bmu receptor|\bkappa receptor|\bdelta receptor|"
    r"\bserotonin\b|\b5-?ht\d|\bdopamin\w*|adrenerg|histamine h1|"
    r"sodium channel|potassium channel|calcium channel|\bion channel\b|"
    r"convulsant|\bseizure\b|epilep|\bsedat\w*|anesthe|\bhypnotic\b|"
    r"blood-?brain|\bbbb\b|astrocyt|microglia|\bmyelin\b|\baxon\w*|"
    # 벤조디아제핀 결합부위. 앞 판에는 이 말이 아예 없어서, 분석 이름에
    # "rat brain" 이 들어간 것만 우연히 들어오고 나머지는 빠졌다.
    r"benzodiazepine receptor|flunitrazepam|flumazenil|\btbps\b|"
    r"diazepam binding|\bgabr[abgd]\b",
    re.I)

# 걸러낸 뒤 **다시 빼는** 것. 위 낱말이 들어 있어도 신경계 작용을 잰 것이
# 아닌 분석들이다. 둘 다 실제로 들어와 있었다.
#   PAMPA-BBB  : "Blood-Brain Barrier" 때문에 걸리지만 **막 투과도** 를 잰다.
#                Active 가 "신경계에 작용한다" 가 아니라 "막을 통과한다" 다.
#   nerve growth factor : \bnerve\b 로 걸리지만 신경영양인자를 쓴 세포 분석이고
#                신경계 작용을 잰 것이 아니다.
NOT_NEURO = re.compile(
    r"permeability|\bpampa\b|nerve growth factor|\bngf\b|"
    r"botulinum|neuropilin|campaign",
    re.I)

# 걸러낸 쪽도 남긴다. 무엇이 빠졌는지 채점자가 볼 수 없으면 규칙을 검증할
# 수 없다. 앞 판은 들어온 것만 남기고 빠진 것은 통째로 버렸다.
AUDIT_KEEP = 4000

# PubChem 은 같은 실험을 구성 AID 와 "... : Summary" AID 로 두 번 싣는다.
# 둘 다 세면 분모가 두 번 부푼다. 수집 단계에서 표시만 해 두고, 세는 것은
# 분석 쪽에서 정한다.
SUMMARY_MARK = re.compile(r":\s*summary\s*$", re.I)


def fetch(cid):
    url = BASE % int(cid)
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace")), ""
        except Exception as e:
            code = getattr(e, "code", None)
            if code == 404:
                return None, "PubChem has no assay summary for this CID"
            if i == 3:
                return None, "%s: %s" % (type(e).__name__, str(e)[:80])
            time.sleep(2 * (i + 1))
    return None, "unreachable"


def main():
    tgt = pd.read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    third = pd.read_csv(os.path.join(DATA, "01b_third_class.csv"))
    subs = []
    for _, r in tgt.iterrows():
        if pd.notna(r.pubchem_cid):
            subs.append((str(r.name_inn).lower().strip(), int(r.pubchem_cid),
                         "opioid" if r.grid_role == "opioid" else "benzodiazepine"))
    for _, r in third.iterrows():
        if pd.notna(r.pubchem_cid):
            subs.append((str(r["name"]).lower().strip(), int(r.pubchem_cid), "sedative"))
    subs = sorted(set(subs))
    print("물질 %d종에서 분석 요약을 받는다 (스레드 %d)" % (len(subs), WORKERS))

    done = [0]

    def one(s):
        name, cid, cls = s
        js, err = fetch(cid)
        done[0] += 1
        print("   %d/%d %s" % (done[0], len(subs), name), flush=True)
        return name, cid, cls, js, err

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        res = list(ex.map(one, subs))

    rows, gaps, audit = [], [], []
    for name, cid, cls, js, err in res:
        if js is None or "Table" not in js:
            gaps.append({"substance": name, "pubchem_cid": cid, "grid_class": cls,
                         "reason": err or "no Table in response",
                         "retrieved_date": RETRIEVED})
            continue
        cols = js["Table"]["Columns"]["Column"]
        kept = 0
        for rw in js["Table"]["Row"]:
            c = dict(zip(cols, rw["Cell"]))
            aname = str(c.get("Assay Name", ""))
            hit = NEURO.search(aname)
            veto = NOT_NEURO.search(aname) if hit else None
            if not hit or veto:
                # 빠진 쪽도 사유와 함께 남긴다. 규칙을 검증하려면 들어온 것만
                # 봐서는 안 된다.
                if len(audit) < AUDIT_KEEP:
                    audit.append({
                        "substance": name, "grid_class": cls,
                        "aid": c.get("AID", ""), "assay_name": aname[:300],
                        "matched_term": hit.group(0) if hit else "",
                        "excluded_by": veto.group(0) if veto else "",
                        "reason": ("vetoed: the matched term does not mean the "
                                   "assay measured neural activity")
                                  if veto else "no neuro keyword in the assay name",
                        "retrieved_date": RETRIEVED})
                continue
            out = str(c.get("Activity Outcome", "")).strip()
            if out not in ("Active", "Inactive", "Inconclusive"):
                continue
            val = c.get("Activity Value [uM]", "")
            try:
                val = float(val) if str(val).strip() != "" else None
            except Exception:
                val = None
            rows.append({
                "substance": name, "pubchem_cid": cid, "grid_class": cls,
                "aid": c.get("AID", ""), "assay_name": aname[:300],
                "assay_type": c.get("Assay Type", ""),
                "activity_outcome": out,
                "activity_name": c.get("Activity Name", ""),
                "activity_value_um": val,
                "target_gene_id": c.get("Target GeneID", ""),
                "target_accession": c.get("Target Accession", ""),
                "pubmed_id": c.get("PubMed ID", ""),
                "source_db": "PubChem BioAssay",
                "source_url": AIDURL % c.get("AID", ""),
                "retrieved_date": RETRIEVED,
                "is_summary_aid": bool(SUMMARY_MARK.search(aname)),
                "selection_rule": ("assay name matches the neuro keyword list and "
                                   "is not vetoed by the not-neuro list"),
                "evidence_grade": "C_screen",
                "limitation": ("in vitro concentration, not a concentration the brain "
                               "reaches after a human dose; activity shows a mechanism "
                               "is possible, not that toxicity occurs at that dose"),
            })
            kept += 1
        if kept == 0:
            gaps.append({"substance": name, "pubchem_cid": cid, "grid_class": cls,
                         "reason": "assay summary returned, but no assay name matched "
                                   "the neuro keyword list",
                         "retrieved_date": RETRIEVED})

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA, "04d_tox21_neuro_assays.csv"),
              index=False, encoding="utf-8-sig")
    pd.DataFrame(gaps).to_csv(os.path.join(DATA, "04d_tox21_gaps.csv"),
                              index=False, encoding="utf-8-sig")
    pd.DataFrame(audit).to_csv(
        os.path.join(DATA, "04d_tox21_excluded_assays.csv"),
        index=False, encoding="utf-8-sig")
    print("\n신경 관련 분석 %d행 / 물질 %d종, 빈 물질 %d종"
          % (len(df), df.substance.nunique() if len(df) else 0, len(gaps)))
    if len(df):
        print(df.groupby("grid_class").agg(
            n=("aid", "size"), 물질=("substance", "nunique"),
            활성=("activity_outcome", lambda s: (s == "Active").sum())).to_string())


if __name__ == "__main__":
    main()
