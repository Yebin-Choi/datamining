# -*- coding: utf-8 -*-
"""
S3, FDA 라벨 본문에서 CYP 역할(기질 / 억제제 / 유도제)을 추출한다.

왜 필요한가
  구조화된 FDA 표(PGx 147행 + DDI 143행)에서 유전자가 붙는 격자 약물은
  codeine(CYP2D6), clobazam,diazepam(CYP2C19) 셋뿐이고 2D6 과 2C19 는 겹치지 않아,
  오피오이드x벤조 180쌍 중 공유 유전자 노드를 가진 쌍이 **0개**였다.
  M1(공통 노드 수)과 M3(CYP 경합 지수)가 둘 다 계산 불가능하다는 뜻이다.
  라벨 본문에는 CYP3A 가 14종, CYP2D6 이 8종에 언급되므로 여기서 역할을 뽑아야 한다.

이 스크립트의 v1 이 왜 폐기됐는가  (attempts_log.md #10)
  단순히 "문장에 CYP3A4 와 inhibitor 가 같이 나오면 억제제"로 세었더니 의미가 뒤집혔다.
    "buprenorphine and CYP3A4 inhibitors can increase the plasma concentration of
     buprenorphine"  ->  v1 은 부프레노르핀을 '억제제'로 기록. 실제로는 **기질**이다.
    "NNRTIs are metabolized principally by CYP3A4"
     ->  v1 은 이 문장이 실린 부프레노르핀 라벨의 근거로 삼았다. 주어는 NNRTI 다.
  M3 는 "A 가 기질이고 B 가 억제제인가"로 계산하므로, 이 방향이 뒤집히면 점수 전체가
  거짓이 된다. 그래서 v2 는 재현율을 버리고 정밀도를 택한다.

v2 의 규칙, 고정밀 세 가지만 채택하고 나머지는 전부 검수 대상으로 돌린다
  R1 기질(직접 진술)    <약물> ... (is|are) metabolized by CYP_X / a substrate of CYP_X
                        약물 이름이 동사 앞 가까이 있어야 하고, 더 가까운 다른 약물
                        이름이 있으면 기각한다.
  R2 기질(가해자 효과)  CYP_X (inhibitor|inducer) ... (increase|decrease) ...
                        (plasma concentration|exposure|AUC|Cmax) of <약물>
                        -> 농도가 변하는 쪽이 기질이다. 라벨 상호작용 표의 표준 문형.
  R3 억제제/유도제      <약물> (is|are) a(n) (potent|moderate|weak)? (inhibitor|inducer)
                        of CYP_X   - 약물 이름이 바로 앞에 와야 한다.
  부정문("is not metabolized by")은 negated=True 로 보관하고 집계에서 제외한다.

자체 검증
  FDA 가 공표한 사실 몇 개를 정답지로 두고 복원되는지 확인한다(midazolam,triazolam 은
  CYP3A 민감 기질, codeine 은 CYP2D6 기질, diazepam,clobazam 은 CYP2C19 기질).
  복원되지 않으면 경고를 찍는다. 숨기지 않는다.

레코드 단위
  한 행 = (약물, SPL 문서, 섹션, isoform, 역할) 하나의 근거 문장.

출력
  ../data/02_label_cyp_roles.csv     채택된 행 (근거 문장 포함)
  ../data/02_label_cyp_summary.csv   약물 x isoform x 역할 집계, M1/M3 가 읽는 것
  ../data/02_label_cyp_review.csv    기각,보류된 행 (왜 기각됐는지 포함)
  ../data/02_label_cyp_selfcheck.csv 정답지 복원 여부
"""
import os
import re
import sys
import time

import pandas as pd

try:                                   # Windows 콘솔이 cp949 라 한글/대시에서 죽는다
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
RETRIEVED = time.strftime("%Y-%m-%d")

ISOFORMS = {"CYP3A4", "CYP3A5", "CYP3A", "CYP2D6", "CYP2C19", "CYP2C9",
            "CYP1A2", "CYP2B6", "CYP2E1"}
ISO_RE = re.compile(r"\bCYP\s?-?\s?([1-4][A-Z]\d{0,2})\b", re.I)

SUBSTRATE_VERB = re.compile(
    r"\b(?:is|are|be)\s+(?:a\s+|an\s+)?(?:known\s+|sensitive\s+)?substrate(?:s)?\b"
    r"|\b(?:is|are|be)\s+(?:primarily|mainly|principally|extensively|partially|"
    r"largely|predominantly)?\s*metaboli[sz]ed\b", re.I)
ROLE_VERB = re.compile(
    r"\b(?:is|are|be)\s+(?:a\s+|an\s+)?(?:potent|moderate|weak|strong|mild)?\s*"
    r"(inhibitor|inducer)(?:s)?\s+of\b", re.I)
# R2: 가해자가 이 약물의 노출을 바꾼다 -> 이 약물이 기질
EXPOSURE_RE = re.compile(
    r"\b(increase|increases|increased|decrease|decreases|decreased|reduce|reduces|"
    r"reduced|raise|raises|lower|lowers|elevate|elevates)\b[^.]{0,80}?"
    r"\b(?:plasma\s+)?(?:concentration(?:s)?|exposure|AUC|Cmax|levels?)\b"
    r"[^.]{0,40}?\bof\b", re.I)
PERP_RE = re.compile(r"\b(inhibitor|inducer)(?:s)?\b", re.I)

NEG_RE = re.compile(
    r"\b(?:not|neither|nor|does\s+not|do\s+not|did\s+not|is\s+not|are\s+not|"
    r"no\s+(?:significant|appreciable|clinically|meaningful))\b", re.I)

SENT_SPLIT = re.compile(r"(?<=[.;:])\s+(?=[A-Z(])")
WORD = re.compile(r"[a-z]{4,}")


def norm_iso(raw):
    s = re.sub(r"[\s-]+", "", raw.upper())
    if not s.startswith("CYP"):
        s = "CYP" + s
    return s


def sentences(text):
    text = re.sub(r"\s+", " ", str(text))
    return [s.strip() for s in SENT_SPLIT.split(text) if 15 < len(s.strip()) < 1200]


def main():
    ls = pd.read_csv(os.path.join(DATA, "02_fda_label_sections.csv"), encoding="utf-8-sig")
    full = pd.read_csv(os.path.join(DATA, "01_incb_fulllist.csv"), encoding="utf-8-sig")

    # 다른 약물 이름 사전, 주어가 이 약물이 아닌 문장을 기각하기 위해
    other_names = set()
    for col in ("name_en", "name_other", "name_inn"):
        if col in full.columns:
            other_names |= {str(x).lower() for x in full[col].dropna()
                            if isinstance(x, str) and len(str(x)) > 4}
    print("라벨 섹션 %d개 | 약물 %d종 | 타약물 사전 %d개"
          % (len(ls), ls.drug.nunique(), len(other_names)))

    kept, rejected = [], []
    for _, r in ls.iterrows():
        inn = str(r.drug).lower()
        queried = str(r.label_name_queried).lower()
        aliases = {a for a in (inn, queried) if a and a != "nan"}
        alias_re = re.compile(r"\b(?:%s)\w*" % "|".join(re.escape(a) for a in aliases), re.I)
        others = other_names - aliases

        for sent in sentences(r.text):
            isos = {norm_iso(m.group(1)) for m in ISO_RE.finditer(sent)}
            isos = {i for i in isos if i in ISOFORMS}
            if not isos:
                continue
            low = sent.lower()
            negated = bool(NEG_RE.search(sent))
            mine = [m.start() for m in alias_re.finditer(sent)]
            # 이 문장에 등장하는 '다른 약물' 이름 위치
            theirs = [m.start() for m in WORD.finditer(low) if m.group(0) in others]

            hit = None

            # --- R3: <약물> is a(n) inhibitor/inducer of CYP_X -------------
            m = ROLE_VERB.search(sent)
            if m and mine:
                before = [p for p in mine if p < m.start()]
                if before:
                    gap = m.start() - max(before)
                    nearer = [p for p in theirs if max(before) < p < m.start()]
                    if gap <= 60 and not nearer:
                        hit = (m.group(1).lower(), "R3_direct_role", "strong")

            # --- R1: <약물> is metabolized by / is a substrate of ----------
            if hit is None:
                m = SUBSTRATE_VERB.search(sent)
                if m and mine:
                    before = [p for p in mine if p < m.start()]
                    if before:
                        gap = m.start() - max(before)
                        nearer = [p for p in theirs if max(before) < p < m.start()]
                        if gap <= 60 and not nearer:
                            hit = ("substrate", "R1_direct_substrate", "strong")

            # --- R2: 가해자가 이 약물의 노출을 바꾼다 -> 이 약물이 기질 ----
            if hit is None and PERP_RE.search(sent):
                m = EXPOSURE_RE.search(sent)
                if m:
                    tail = sent[m.end():m.end() + 90]
                    if alias_re.search(tail):
                        hit = ("substrate", "R2_perpetrator_effect", "strong")

            row = {
                "drug": r.drug, "label_name_queried": r.label_name_queried,
                "grid_role": r.grid_role, "set_id": r.set_id, "section": r.section,
                "negated": negated, "evidence_sentence": sent[:500],
            }
            if hit is None:
                row.update({"isoform": ";".join(sorted(isos)), "role": None,
                            "rule": None, "confidence": None,
                            "reject_reason": "mentions a CYP isoform but no high-precision "
                                             "role pattern with this drug as the subject"})
                rejected.append(row)
                continue
            role, rule, conf = hit
            for iso in isos:
                k = dict(row)
                k.update({"isoform": iso, "role": role, "rule": rule,
                          "confidence": conf, "reject_reason": ""})
                (rejected if negated else kept).append(k)
                if negated:
                    k["reject_reason"] = "negated statement"

    df = pd.DataFrame(kept).drop_duplicates(
        subset=["drug", "set_id", "section", "isoform", "role", "evidence_sentence"])
    rej = pd.DataFrame(rejected)

    for d in (df, rej):
        if not d.empty:
            d["source_db"] = "openFDA /drug/label.json (section free text)"
            d["retrieved_date"] = RETRIEVED
            d["extraction_method"] = "regex, high-precision subject-anchored rules (v2)"
            d["text_fidelity"] = "verbatim"
            d["reviewed"] = False
    if not df.empty:
        df["key_limitation"] = (
            "Roles are inferred from label prose, not a structured field. Only three "
            "subject-anchored patterns are accepted; recall is deliberately low. R2 "
            "infers substrate status from a perpetrator's effect on this drug's exposure.")

    df.to_csv(os.path.join(DATA, "02_label_cyp_roles.csv"), index=False, encoding="utf-8-sig")
    rej.to_csv(os.path.join(DATA, "02_label_cyp_review.csv"), index=False, encoding="utf-8-sig")

    summ = (df.groupby(["drug", "grid_role", "isoform", "role"])
            .agg(n_sentences=("evidence_sentence", "size"),
                 n_sections=("section", "nunique"),
                 rules=("rule", lambda s: ";".join(sorted(set(s)))))
            .reset_index()) if not df.empty else pd.DataFrame()
    if not summ.empty:
        summ["source_db"] = "openFDA /drug/label.json (section free text)"
        summ["retrieved_date"] = RETRIEVED
    summ.to_csv(os.path.join(DATA, "02_label_cyp_summary.csv"),
                index=False, encoding="utf-8-sig")

    # --- 자체 검증: FDA 가 공표한 사실이 복원되는가 ----------------------
    truth = [("MIDAZOLAM", "CYP3A", "substrate", "FDA DDI table: sensitive CYP3A substrate"),
             ("TRIAZOLAM", "CYP3A", "substrate", "FDA DDI table: sensitive CYP3A substrate"),
             ("CODEINE", "CYP2D6", "substrate", "FDA PGx table section 1"),
             ("DIAZEPAM", "CYP2C19", "substrate", "FDA PGx table section 3"),
             ("CLOBAZAM", "CYP2C19", "substrate", "FDA PGx table section 1")]
    chk = []
    for drug, iso, role, why in truth:
        if summ.empty:
            found = False
        else:
            s = summ[(summ.drug == drug) & (summ.role == role)]
            found = bool(len(s[s.isoform.str.startswith(iso)]))
        chk.append({"drug": drug, "isoform": iso, "role": role,
                    "recovered_from_label": found, "known_from": why})
    chkdf = pd.DataFrame(chk)
    chkdf.to_csv(os.path.join(DATA, "02_label_cyp_selfcheck.csv"),
                 index=False, encoding="utf-8-sig")

    # --- 보고 -----------------------------------------------------------
    print("\n채택 %d행 | 기각,보류 %d행" % (len(df), len(rej)))
    if not summ.empty:
        print("조합 %d개 | 약물 %d종" % (len(summ), summ.drug.nunique()))
        print("\n규칙별 채택 수:")
        print(df.rule.value_counts().to_string())
        print("\nisoform x 역할 별 약물 수:")
        print(summ.groupby(["isoform", "role"]).drug.nunique().to_string())

    print("\n--- 자체 검증 (FDA 공표 사실이 라벨에서 복원되는가) ---")
    print(chkdf.to_string(index=False))
    miss = chkdf[~chkdf.recovered_from_label]
    if len(miss):
        print("!! %d/%d 복원 실패, 라벨 본문만으로는 못 잡는 사실이 있다는 뜻이다."
              % (len(miss), len(chkdf)))
        print("   이 조합들은 구조화된 FDA 표에서 직접 가져와 근거표에서 합친다.")

    # --- 공유 노드가 생기는 쌍 (이 단계의 존재 이유) ---------------------
    if not summ.empty:
        genes = {}
        for _, r in summ.iterrows():
            genes.setdefault(r.drug, set()).add(r.isoform.replace("CYP3A4", "CYP3A")
                                                .replace("CYP3A5", "CYP3A"))
        ops = sorted(summ.loc[summ.grid_role == "opioid", "drug"].unique())
        bzs = sorted(summ.loc[summ.grid_role == "benzodiazepine_or_zdrug", "drug"].unique())
        shared = [(o, b, sorted(genes[o] & genes[b])) for o in ops for b in bzs
                  if genes.get(o, set()) & genes.get(b, set())]
        print("\n공유 CYP 노드를 가진 오피오이드x벤조 쌍: %d / 180" % len(shared))
        for o, b, g in shared[:15]:
            print("   %-14s x %-16s %s" % (o, b, ",".join(g)))


if __name__ == "__main__":
    main()
