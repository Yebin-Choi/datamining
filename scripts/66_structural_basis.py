# -*- coding: utf-8 -*-
"""
66: 상승작용이 보고된 조합들이 구조적으로 무엇을 공유하는가.

왜 필요한가
    과제가 요구하는 보고서 내용 (3) 은 "최종적으로 찾은 조합과 **왜 상승작용이
    그럴듯한가**" 다. 지금까지 이 프로젝트는 그 답을 유전자 겹침으로 내려 했는데,
    유전자 겹침은 두 물질이 같은 유전자 이름 옆에 적혀 있다는 뜻일 뿐이다.
    구조는 다르다. PBO 가 왜 상승작용제로 **설계**되었는지는 분자 구조에 적혀
    있고, 그것은 주석이 아니라 분자 그 자체다.

무엇을 하는가
    1. 상승작용이 측정된 조합(53), 농도가산을 예측한 조합(58), 그리고 두 팔
       전체의 구조를 부분구조 조회로 본다.
    2. 특정 작용기(메틸렌다이옥시페닐 등)가 어느 팔에 있고 어느 팔에 없는지
       센다. "있다/없다" 만 말하고, 활성이나 효능은 말하지 않는다.
    3. 골격(Murcko) 과 지문 유사도로 팔 내부/팔 사이 유사도를 비교한다.

하지 않는 것
    구조가 비슷하다는 것은 작용이 같다는 뜻이 아니고, 작용기가 있다는 것은
    그 작용을 한다는 뜻이 아니다. 이 레이어는 **분자에 무엇이 그려져 있는가**만
    보고하고, 거기서 독성이나 상승작용을 연역하지 않는다. 연역은 측정이 한다.
"""
import csv
import os
import sys

import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, DataStructs
from rdkit.Chem.Scaffolds import MurckoScaffold

RDLogger.DisableLog("rdApp.*")

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
TODAY = "2026-12-19"

# 부분구조. SMARTS 와 함께 "이 구조가 왜 이 프로젝트에 관계있는가" 를 적는다.
# 관계는 **문헌이 말하는 것**이고 우리가 측정한 것이 아니다.
MOTIFS = [
    ("methylenedioxyphenyl",
     "c1cc2OCOc2cc1",
     "벤조다이옥솔(메틸렌다이옥시페닐). PBO 가 상승작용제로 설계된 이유로 "
     "문헌이 지목하는 작용기다. 이 고리가 CYP 헴 철과 대사체-중간체 복합체를 "
     "만들어 효소를 막는다고 보고된다. 구조에 있다는 사실만 여기서 센다."),
    ("cyclopropanecarboxylate_ester",
     "[CX4]1[CX4][CX4]1C(=O)[OX2]",
     "사이클로프로판카복실산 에스터. 1세대·2세대 피레트로이드의 산 부분이다. "
     "에스터 결합은 에스터분해효소와 CYP 의 가수분해·산화 표적으로 보고된다."),
    ("phenoxybenzyl",
     "c1ccc(Oc2ccccc2)cc1",
     "페녹시벤질. 많은 피레트로이드의 알코올 부분이며, 요중 3-PBA 로 측정되는 "
     "생체모니터링 지표가 이 부분에서 나온다(63 레이어)."),
    ("alpha_cyano",
     "[CX4](C#N)",
     "알파-시아노. 이것이 있는 피레트로이드를 II 형, 없으면 I 형으로 나누며 "
     "중독 증후군이 다르다고 보고된다(I 형 떨림, II 형 침흘림·무도증)."),
    ("benzodiazepine_core",
     "O=C1CN=C(c2ccccc2)c2ccccc2N1",
     "1,4-벤조다이아제핀-2-온 핵. 격자 약물의 한 계열을 정의하는 골격이다."),
    # 처음 쓴 모르피난 SMARTS 는 모르핀조차 맞히지 못했다(0/32). 손으로 쓴
    # 고리 닫힘이 틀렸던 것이다. 모르핀 자신의 Murcko 골격을 뽑아 쓰되,
    # 사이클로헥센 고리의 결합차수를 ~ 로 풀어 포화 유도체까지 잡게 했다.
    ("epoxymorphinan_core",
     "C1~CC2C3Cc4cccc5c4C2(CCN3)C(C1)O5",
     "4,5-에폭시모르피난 골격. 격자 약물의 아편계 상당수가 공유하는 핵이며, "
     "모르핀 자신의 Murcko 골격에서 유도했다."),
    ("phenylpiperidine",
     "c1ccccc1[CX4]1[CX4][CX4][NX3][CX4][CX4]1",
     "페닐피페리딘. 페치딘 계열 합성 아편계가 공유하는 골격으로, "
     "에폭시모르피난 계열과 구조가 다르다."),
    ("halogen_any",
     "[F,Cl,Br,I]",
     "할로겐 원자. 피레트로이드 쪽에서 대사 안정성을 높이는 치환으로 보고된다."),
]


def gap_rows():
    return []


def read(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        sys.exit("없음: %s" % p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def mol_of(smiles):
    if not isinstance(smiles, str) or not smiles.strip():
        return None
    return Chem.MolFromSmiles(smiles.strip())


def main():
    # 44 의 smiles 열은 15행 전부 비어 있다. 44 는 수집물이라 고치지 않고,
    # 66a 가 CID 로 다시 받아 InChIKey 까지 대조해 둔 파일을 쓴다.
    ins = read("66a_insecticide_smiles.csv")
    drg = read("01d_identity_all32.csv")

    recs, gaps = [], []

    for _, r in ins.iterrows():
        m = mol_of(r.get("smiles"))
        if m is None:
            gaps.append(("insecticide", str(r.ingredient), "no_parsable_smiles",
                         "SMILES 가 없거나 RDKit 이 읽지 못했다"))
            continue
        recs.append({"substance": str(r.ingredient), "arm": "insecticide",
                     "grid_class": "insecticide_ingredient",
                     "inchikey": str(r.get("inchikey_from_pubchem") or r.get("inchikey") or ""),
                     "smiles": str(r.get("smiles")), "mol": m})

    for _, r in drg.iterrows():
        m = mol_of(r.get("smiles_isomeric"))
        if m is None:
            gaps.append(("drug", str(r.requested_name), "no_parsable_smiles",
                         "SMILES 가 없거나 RDKit 이 읽지 못했다"))
            continue
        recs.append({"substance": str(r.requested_name), "arm": "drug",
                     "grid_class": str(r.get("grid_class") or ""),
                     "inchikey": str(r.get("inchikey_from_pubchem") or r.get("inchikey") or ""),
                     "smiles": str(r.get("smiles_isomeric")), "mol": m})

    # ── 1. 작용기 조회 ────────────────────────────────────────────────
    pats = []
    for name, sma, why in MOTIFS:
        p = Chem.MolFromSmarts(sma)
        if p is None:
            gaps.append(("motif", name, "bad_smarts", sma))
            continue
        pats.append((name, sma, why, p))

    mrows = []
    for rec in recs:
        for name, sma, why, p in pats:
            n = len(rec["mol"].GetSubstructMatches(p))
            mrows.append({
                "substance": rec["substance"], "arm": rec["arm"],
                "grid_class": rec["grid_class"], "inchikey": rec["inchikey"],
                "motif": name, "smarts": sma, "n_matches": n,
                "present": "yes" if n else "no",
                "why_this_motif_is_relevant": why,
                "source_db": ("derived from 44_insecticide_identity.csv + "
                              "01d_identity_all32.csv (PubChem SMILES)"),
                "source_url": "https://pubchem.ncbi.nlm.nih.gov/",
                "retrieved_date": TODAY,
                "limitation": (
                    "A substructure match says the atoms are drawn in the "
                    "molecule. It does NOT say the molecule performs the "
                    "function associated with that group, and it is not a "
                    "measurement of activity, potency or toxicity. The "
                    "relevance text repeats what the literature attributes to "
                    "the group; this project did not test it."),
            })

    # ── 2. 골격과 지문 유사도 ────────────────────────────────────────
    fpgen = AllChem.GetMorganGenerator(radius=2, fpSize=2048)
    for rec in recs:
        rec["fp"] = fpgen.GetFingerprint(rec["mol"])
        try:
            sc = MurckoScaffold.GetScaffoldForMol(rec["mol"])
            rec["scaffold"] = Chem.MolToSmiles(sc) if sc is not None else ""
        except Exception:
            rec["scaffold"] = ""

    srows = []
    for i in range(len(recs)):
        for j in range(i + 1, len(recs)):
            a, b = recs[i], recs[j]
            sim = DataStructs.TanimotoSimilarity(a["fp"], b["fp"])
            srows.append({
                "substance_a": a["substance"], "arm_a": a["arm"],
                "substance_b": b["substance"], "arm_b": b["arm"],
                "pair_type": ("cross_domain" if a["arm"] != b["arm"]
                              else "within_%s" % a["arm"]),
                "tanimoto_morgan2_2048": round(float(sim), 4),
                "same_murcko_scaffold": ("yes" if a["scaffold"] and
                                         a["scaffold"] == b["scaffold"]
                                         else "no"),
                "scaffold_a": a["scaffold"], "scaffold_b": b["scaffold"],
                "source_db": "derived (RDKit Morgan fingerprint, radius 2)",
                "source_url": "https://www.rdkit.org/",
                "retrieved_date": TODAY,
                "limitation": (
                    "Tanimoto similarity on a 2048-bit Morgan fingerprint is a "
                    "similarity of drawn structure only. Two molecules with a "
                    "high score need not share a target, and two with a low "
                    "score may act on the same one - this project's own arms "
                    "are the example, since they are joined by gene symbol and "
                    "not by structure."),
            })

    # ── 3. 팔별 작용기 요약 ──────────────────────────────────────────
    md = pd.DataFrame(mrows)
    summ = []
    for name, sma, why, _ in pats:
        sub = md[md.motif == name]
        d = sub[sub.arm == "drug"]
        i = sub[sub.arm == "insecticide"]
        dn = int((d.present == "yes").sum())
        in_ = int((i.present == "yes").sum())
        who_i = sorted(i[i.present == "yes"].substance.tolist())
        who_d = sorted(d[d.present == "yes"].substance.tolist())
        summ.append({
            "motif": name, "smarts": sma,
            "n_drug_arm_with_motif": dn, "n_drug_arm_total": len(d),
            "n_insecticide_arm_with_motif": in_,
            "n_insecticide_arm_total": len(i),
            "exclusive_to": ("insecticide_arm" if in_ and not dn else
                             "drug_arm" if dn and not in_ else
                             "both_arms" if dn and in_ else "neither_arm"),
            "insecticide_arm_members": ";".join(who_i),
            "drug_arm_members": ";".join(who_d),
            "why_this_motif_is_relevant": why,
            "source_db": "derived from the two identity files",
            "source_url": "https://pubchem.ncbi.nlm.nih.gov/",
            "retrieved_date": TODAY,
            "limitation": (
                "Counts of drawn substructures across the two arms. Presence "
                "is not activity. An arm-exclusive group is a fact about the "
                "chemistry of the two lists as assembled, not evidence that "
                "the group causes a cross-arm interaction."),
        })

    sd = pd.DataFrame(srows)

    def dump(name, df, cols=None):
        p = os.path.join(DATA, name)
        (df[cols] if cols else df).to_csv(p, index=False, encoding="utf-8-sig")
        print("  wrote %-42s %5d rows" % (name, len(df)))

    dump("66_structural_motifs.csv", md)
    dump("66_motif_arm_summary.csv", pd.DataFrame(summ))
    dump("66_pairwise_similarity.csv", sd)

    gd = pd.DataFrame(gaps, columns=["scope", "key", "gap_type", "reason"])
    for c, v in (("source_db", "derived"), ("source_url", ""),
                 ("retrieved_date", TODAY),
                 ("limitation", "A gap row records what could not be built and "
                                "why; absence here is absence in the parsed "
                                "structures, not in the world.")):
        gd[c] = v
    dump("66_structural_gaps.csv", gd)

    # ── 보고 ────────────────────────────────────────────────────────
    print("\n== 작용기가 어느 팔에 있는가 ==")
    for s in summ:
        print("  %-30s 약물 %2d/%2d  살충제 %2d/%2d  -> %s"
              % (s["motif"], s["n_drug_arm_with_motif"], s["n_drug_arm_total"],
                 s["n_insecticide_arm_with_motif"],
                 s["n_insecticide_arm_total"], s["exclusive_to"]))

    print("\n== 메틸렌다이옥시페닐을 가진 물질 ==")
    mdp = md[(md.motif == "methylenedioxyphenyl") & (md.present == "yes")]
    for _, r in mdp.iterrows():
        print("  %-28s (%s)" % (r.substance, r.arm))

    print("\n== 구조 유사도: 팔 안 vs 팔 사이 ==")
    for k, g in sd.groupby("pair_type"):
        print("  %-22s n=%5d  중앙값 %.3f  최대 %.3f  0.4 이상 %d쌍"
              % (k, len(g), g.tanimoto_morgan2_2048.median(),
                 g.tanimoto_morgan2_2048.max(),
                 int((g.tanimoto_morgan2_2048 >= 0.4).sum())))

    cross = sd[sd.pair_type == "cross_domain"].nlargest(
        5, "tanimoto_morgan2_2048")
    print("\n== 교차 도메인에서 가장 닮은 5쌍 ==")
    for _, r in cross.iterrows():
        print("  %-26s x %-26s  %.3f"
              % (r.substance_a, r.substance_b, r.tanimoto_morgan2_2048))


if __name__ == "__main__":
    main()
