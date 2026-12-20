# -*- coding: utf-8 -*-
"""
S0, 근거표에 넣기 전에 수집 파일을 검증한다.

왜 필요한가: 03a2 가 중간에 죽으면서 03_faers_pair_counts.csv 가 손상된 채
남았는데 _manifest.csv 에는 status=ok 로 등록되어 있었다. 근거표 완료 기준이
"16개 파일 전부"였으므로, 검증 단계가 없으면 가짜 ROR 수천 행이 facts.json 을
거쳐 Solar 에게 그대로 넘어간다. 그 경로에는 사람의 눈이 없다.

검사
  V1 수치 열 합계가 0인데 그 열에서 파생된 열(ror_*)에 값이 있다
  V2 서로 다른 반응어의 ROR 이 같은 행이 다수다 (반응별 계산이 아니라는 뜻)
  V3 ROR 이 물리적으로 말이 안 되는 범위다 (중위값 > 10000)
  V4 manifest 의 n_rows 와 실제 행 수가 다르다
  V5 파일이 비었다 (행 0)

손상 파일은 지우지 않는다. manifest 에 superseded_by 를 적고 근거표 입력에서
제외하되, 제외 사유를 근거표에 한 행으로 남긴다.

출력
  ../data/_input_validation.csv   파일 x 검사 x 판정
  ../data/_manifest.csv           검증 결과 열 추가 (status, superseded_by, excluded_from_evidence)
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")

# 손상으로 확인된 파일과 그것을 대체하는 파일
SUPERSEDED = {
    "44_insecticide_ice_endpoints.csv": (
        "46_insecticide_ice_neuro.csv",
        "44 wrote an empty file because ICE answered HTTP 429 to concurrent "
        "requests and the run recorded the block rather than inventing rows. "
        "Layer 46 refetched the same endpoint strictly sequentially with back-off "
        "and now holds 5,108 neuro-classified rows for 12 of the 15 ingredients, "
        "with headers byte-identical to the drug arm's 23_ice_neuro_endpoints.csv. "
        "The empty file is kept so the original block stays on the record."),
    "03_faers_pair_counts.csv": (
        "03_faers_ao_grid.csv",
        "03a2 crashed mid-run; the 15 per-reaction count columns are all zero while "
        "the ror_* columns retain values from an earlier broken computation. The AO "
        "grid built by 03a3 replaces it with per-cell explicit queries."),
    "44_insecticide_ctd.csv": (
        "48_ctd_neuro_disease.csv",
        "The CSV was written without quoting disease names that themselves contain "
        "commas and quotes, so every field after disease_name is shifted by one. "
        "inference_gene holds MESH ids and fragments of disease names such as "
        "'Xy Sex Reversal\"', while the gene symbol sits in inference_score. The row "
        "count is intact at 16,782, so no row-count check could see this. 48 "
        "re-derives the insecticide CTD rows from the bulk file."),
}

ROR_SANE_MAX = 10000.0


def load(p):
    if p.endswith(".parquet"):
        return pd.read_parquet(p)
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def check_file(fname, df):
    """한 파일에 대한 검사 결과 행들을 돌려준다."""
    out = []

    def rec(check, verdict, detail):
        out.append({"file": fname, "check": check, "verdict": verdict, "detail": detail})

    # V5 비었는가. gap 파일의 0행은 결함이 아니라 "확인했고 없었다"는 진술이다.
    if len(df) == 0:
        if "gaps" in fname:
            rec("V5_empty", "ok",
                "0 rows with a header: a positive statement that the collection step "
                "found no gaps, not a missing file")
        else:
            rec("V5_empty", "FAIL", "file has 0 rows")
        return out
    rec("V5_empty", "ok", "%d rows" % len(df))

    # V8 유전자 열에 유전자가 아닌 것이 들어 있다.
    #     attempts_log #127 에서 배운 것이다. 44_insecticide_ctd.csv 는 CTD 질환명
    #     안의 쉼표·따옴표 때문에 열이 통째로 한 칸 밀렸는데, **행 수는 16,782로
    #     멀쩡했다**. 행을 세는 검사로는 절대 보이지 않는 고장이다. 그래서 값의
    #     '모양'을 본다. 유전자 기호는 공백도 따옴표도 MESH: 접두어도 갖지 않는다.
    gene_cols = [c for c in df.columns
                 if re.search(r"(^|_)gene(_symbol)?$|^gene_symbol$|symbol$", c)
                 and df[c].dtype == object]
    for c in gene_cols:
        v = df[c].dropna().astype(str)
        v = v[v.str.strip() != ""]
        if v.empty:
            continue
        # 찾는 것은 '이상한 값' 이 아니라 **열이 밀린 흔적** 이다. 둘은 다르다.
        # 한 칸에 여러 유전자가 들어가거나("SLCO1B1, SLCO1B3",
        # "TPMT and/or NUDT15") 규제표가 설명을 적는 것("Nonspecific (NAT)")은
        # 정상이고, 그걸 잡으려고 문턱을 올리면 정작 고장을 놓친다.
        #
        # 밀림의 흔적은 셋이다. 따옴표가 값 안에 남아 있는 것(CSV 가 깨졌다는
        # 직접 증거), MESH: 같은 **다른 열의 식별자 접두어**, 그리고 유전자
        # 이름일 수 없는 긴 문장 조각.
        shift = re.compile(r'["\u201c\u201d]'            # 따옴표가 값 안에 있다
                           r'|^[A-Z]{2,}:[A-Za-z0-9]'    # MESH:, CHEBI: 같은 접두어
                           r'|(?:\S+\s+){3,}\S')         # 네 낱말 이상 = 문장 조각
        bad = v[v.str.contains(shift, regex=True)]
        share = len(bad) / float(len(v))
        if share > 0.02:
            rec("V8_gene_column_shape", "FAIL",
                "%s: %d of %d values (%.1f%%) carry a column-shift signature "
                "(an embedded quote, a foreign id prefix, or a sentence fragment); "
                "examples: %s" % (c, len(bad), len(v), 100 * share,
                                  " | ".join(bad.unique()[:3])))
        else:
            rec("V8_gene_column_shape", "ok",
                "%s: %d values, %d with a shift signature" % (c, len(v), len(bad)))

    ror_cols = [c for c in df.columns if c.startswith("ror") and df[c].dtype.kind in "fi"]
    cnt_cols = [c for c in df.columns
                if re.match(r"^n_", c) and c not in (
                    "n_pair_reports", "n_opioid_reports", "n_benzo_reports",
                    "n_drugs", "n_reactions", "n_opioids",
                    "n_benzos", "n_rows", "n_cols", "n_reports", "n_reports_global",
                    "n_pair_with_reaction", "n_reaction_global")
                and df[c].dtype.kind in "fi"]

    # V1a 건수 열이 전부 0이다.
    #     ROR 열이 있든 없든 FAIL 이다. 첫 판에서는 `if cnt_cols and ror_cols`
    #     였기 때문에 ror 열이 없는 03_faers_single_counts.csv 가 검사를 통째로
    #     건너뛰고 "ok" 를 받았다. 403 을 {} 로 삼켜 0이 된 열(attempts_log #1)은
    #     바로 그 고장이므로, 잡으려던 유형을 놓친 셈이다.
    if cnt_cols:
        # 전부 결측인 열은 0 이 아니다. 결측은 "모른다"는 참인 진술이고,
        # 0 은 "없다"는 거짓 주장이다. 둘을 구분해야 검사가 쓸모 있다.
        cnt_cols = [c for c in cnt_cols if df[c].notna().any()]
    if cnt_cols:
        zero = [c for c in cnt_cols if df[c].sum() == 0]
        if len(zero) == len(cnt_cols):
            rec("V1a_all_count_columns_zero", "FAIL",
                "every count column sums to 0 (%s); the collection step probably "
                "swallowed an error and wrote zeros" % ", ".join(zero))
        elif zero:
            rec("V1a_all_count_columns_zero", "FAIL",
                "%d of %d count columns sum to 0 (%s)"
                % (len(zero), len(cnt_cols), ", ".join(zero)))
        else:
            rec("V1a_all_count_columns_zero", "ok",
                "%d count columns all carry values" % len(cnt_cols))

    # V1b 건수는 0인데 파생 ROR 에는 값이 남아 있다 (더 나쁜 경우)
    if cnt_cols and ror_cols:
        zero = [c for c in cnt_cols if df[c].sum() == 0]
        live_ror = [c for c in ror_cols if df[c].notna().any()]
        if len(zero) == len(cnt_cols) and live_ror:
            rec("V1b_counts_zero_but_ror_present", "FAIL",
                "all %d count columns sum to 0 while %d ror columns still carry values"
                % (len(cnt_cols), len(live_ror)))
        else:
            rec("V1b_counts_zero_but_ror_present", "ok",
                "%d/%d count columns are all-zero" % (len(zero), len(cnt_cols)))

    # V2 서로 다른 반응어의 ROR 이 같다
    if len(ror_cols) >= 2:
        a, b = ror_cols[0], ror_cols[1]
        same = int((df[a] == df[b]).sum())
        if same > 0.5 * len(df):
            rec("V2_ror_identical_across_reactions", "FAIL",
                "%s == %s in %d/%d rows; ROR is not reaction-specific"
                % (a, b, same, len(df)))
        else:
            rec("V2_ror_identical_across_reactions", "ok",
                "%s == %s in %d/%d rows" % (a, b, same, len(df)))

    # V3 ROR 범위
    for c in ror_cols[:4]:
        med = df[c].median()
        if pd.notna(med) and med > ROR_SANE_MAX:
            rec("V3_ror_out_of_range", "FAIL",
                "%s median = %.1f (> %.0f)" % (c, med, ROR_SANE_MAX))
            break
    else:
        if ror_cols:
            rec("V3_ror_out_of_range", "ok",
                "%s median = %s" % (ror_cols[0], round(float(df[ror_cols[0]].median()), 3)
                                    if df[ror_cols[0]].notna().any() else "NA"))
    return out


def main():
    man_path = os.path.join(DATA, "_manifest.csv")
    man = pd.read_csv(man_path, encoding="utf-8-sig")

    rows = []
    for _, m in man.iterrows():
        fname = m["file"]
        p = os.path.join(DATA, fname)
        if not os.path.exists(p):
            rows.append({"file": fname, "check": "V0_exists", "verdict": "FAIL",
                         "detail": "listed in manifest but missing on disk"})
            continue
        df = load(p)
        rows.append({"file": fname, "check": "V0_exists", "verdict": "ok",
                     "detail": "%d rows x %d cols" % df.shape})
        # V4 manifest 행 수 대조
        declared = m.get("n_rows")
        if pd.notna(declared) and int(declared) != len(df):
            rows.append({"file": fname, "check": "V4_manifest_rowcount", "verdict": "FAIL",
                         "detail": "manifest says %s rows, file has %d"
                                   % (int(declared), len(df))})
        else:
            rows.append({"file": fname, "check": "V4_manifest_rowcount", "verdict": "ok",
                         "detail": "%d rows" % len(df)})
        rows.extend(check_file(fname, df))

    v = pd.DataFrame(rows)

    # --- 손상 파일 처리 -------------------------------------------------
    v["action"] = ""
    failed = sorted(v.loc[v.verdict == "FAIL", "file"].unique())
    man["superseded_by"] = ""
    man["excluded_from_evidence"] = False
    man["exclusion_reason"] = ""
    for fname, (by, why) in SUPERSEDED.items():
        sel = man.file == fname
        if sel.any():
            man.loc[sel, "status"] = "superseded"
            man.loc[sel, "superseded_by"] = by
            man.loc[sel, "excluded_from_evidence"] = True
            man.loc[sel, "exclusion_reason"] = why
            v.loc[v.file == fname, "action"] = "excluded from evidence table; superseded by " + by

    v.to_csv(os.path.join(DATA, "_input_validation.csv"), index=False, encoding="utf-8-sig")
    man.to_csv(man_path, index=False, encoding="utf-8-sig")

    # --- 보고 -----------------------------------------------------------
    nfail = int((v.verdict == "FAIL").sum())
    print("검사 %d건 | 실패 %d건 | 파일 %d개" % (len(v), nfail, man.shape[0]))
    if nfail:
        print("\n--- 실패 ---")
        print(v[v.verdict == "FAIL"][["file", "check", "detail"]].to_string(index=False))
    print("\n--- 근거표 입력에서 제외된 파일 ---")
    ex = man[man.excluded_from_evidence]
    if ex.empty:
        print("  (없음)")
    for _, r in ex.iterrows():
        print("  %s  ->  %s" % (r.file, r.superseded_by))

    usable = man[~man.excluded_from_evidence]
    print("\n근거표가 읽을 파일: %d개 (전체 %d개 중)" % (len(usable), len(man)))
    print("wrote _input_validation.csv, updated _manifest.csv")


if __name__ == "__main__":
    main()
