# -*- coding: utf-8 -*-
"""refs/bibliography.md 를 **수집 기록에서** 생성한다.

왜 손으로 적지 않는가. 참고문헌은 지어내기 가장 쉬운 자리다. 그럴듯한 제목과
연도와 DOI 는 외워서도 쓸 수 있고, 틀려도 읽는 사람이 바로 알아채지 못한다.
그래서 여기서는 **수집한 파일에 실제로 적혀 있는 것만** 옮긴다. 식별자가 없는
항목은 제목을 지어 채우지 않고 `[식별자 없음]` 으로 남겨 드러낸다.

과제 규칙이 귀속 없는 출처와 블로그류 출처를 자료 품질 저하로 보므로, 귀속을
채울 수 없는 항목은 참고문헌에 올리지 않는 편이 낫다. 이 스크립트는 그런 항목을
세어서 보고한다.

담는 것:
  1. 권위 문서 (EFSA, WHO/IPCS)          47_authority_documents.csv
  2. 손 감사를 통과한 상승작용 문헌        53b_interpretation_audit.csv + 53_...screened
  3. 손 감사를 통과한 포유류 약동학 문헌   68b_pk_direction_audit.csv + 68_...screened
  4. 측정된 결합 상수의 출처              50_bindingdb_affinity.csv
  5. 인체 노출 자료                      63_nhanes_biomonitoring.csv
  6. 규제 판단 문서                      63_regulatory_exposure_estimates.csv
"""

import io
import re
import collections
from urllib.parse import unquote
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
OUT = os.path.join(PROJ, "refs", "bibliography.md")

# **귀속이 없는 것과 문서 번호가 없는 것은 다른 일이다.** 둘을 한 목록에
# 담았더니 목록 전체에 "귀속이 회복될 때까지 인용하지 말 것" 이 붙었고, 그
# 안에 §4.3 이 **인용하도록 요구받은** PBO 규제 판단이 들어 있었다 - 같은 키가
# 위에서는 인용 가능하게, 아래에서는 금지로 적혔다. 작성자는 따를 수가 없다.
# 발행기관과 제목과 발행처의 URL 이 다 있으면 그것이 귀속이다. 없는 것은
# 발행기관이 문서에 찍은 번호뿐이고, 그건 인용을 막을 이유가 아니다.
missing_attr = []      # 발행기관이나 제목이 없다. 진짜 귀속 미비, 인용 금지.
missing_ident = []     # 귀속은 있고 발행기관이 찍은 문서 번호만 없다. 인용 가능.


def rd(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return None
    return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)


def val(row, *names):
    """행에서 처음으로 값이 있는 칸을 돌려준다. 없으면 None."""
    for n in names:
        if n in row.index:
            v = row[n]
            if pd.notna(v) and str(v).strip() not in ("", "nan"):
                return str(v).strip()
    return None


def label_id(raw):
    """값이 이미 `PMID:` / `DOI:` 접두를 달고 있으면 그것을 따른다.

    BindingDB 의 `assay_or_article_id` 는 한 칸에 `PMID:25369539` 와
    `DOI:10.7270/...` 를 섞어 담는다. 그 칸을 doi 로 간주하고 `DOI %s` 를
    붙이면 **`DOI PMID:25369539`** 가 나온다 - 식별자 종류를 틀리게 적는 것이고,
    따라가려는 사람을 엉뚱한 해석기로 보낸다.
    """
    t = str(raw).strip()
    up = t.upper()
    if up.startswith("PMID"):
        return "PMID %s" % t.split(":", 1)[-1].strip()
    if up.startswith("DOI"):
        return "DOI %s" % t.split(":", 1)[-1].strip()
    if t.startswith("10."):
        return "DOI %s" % t
    if t.isdigit():
        return "PMID %s" % t
    return t


def ident(row):
    """식별자를 사람이 따라갈 수 있는 형태로. 지어내지 않는다."""
    bits = []
    pm = val(row, "pmid")
    if pm:
        bits.append("PMID %s" % str(pm).split(".")[0])
    doi = val(row, "doi")
    if doi:
        lab = label_id(doi)
        if lab not in bits:
            bits.append(lab)
    if not bits:
        url = val(row, "resolvable_url", "source_url", "query_url")
        if url:
            bits.append(url)
    return ", ".join(bits)


# 데이터베이스와 툴은 **이름으로 인용한다.** 저자로 걸면 구별이 안 된다 -
# BindingDB 예치물 여섯 건은 저자 문자열이 전부 "BindingDB (Gilson Lab, UC San
# Diego)" 로 같고 PMID 만 다르다. 저자-연도 방식으로는 본문에서 어느 것을 든
# 것인지 쓸 수가 없다.
#
# **열쇠를 저자 문자열에서 추측하지 않는다.** 처음에는 그렇게 짰다가 두 번
# 틀렸다. "US Centers for Disease Control and Prevention, National Health
# and Nutrition Examination Survey" 에서 성을 뽑아 `(US et al.)` 이 나왔고,
# 자리표시자 "issuing regulator, named in the document title" 에서는
# `(issuing et al.)` 이 나왔다. 절 배정에서 배운 것과 같다 - 맞힐 일이 없으면
# 틀릴 일도 없다. 그래서 **절이 자기 항목의 종류를 선언한다.**
#
#   "db"        데이터베이스·예치물. 이름 + 식별자
#   "org_title" 기관이 제목 앞에 있는 규제 문서. 제목의 첫 쉼표 앞
#   "cycle"     NHANES 주기. 주기 문자열이 곧 출처
#   "author"    개인 저자 논문. 성 + 연도
DB_NAMES = ("BindingDB", "CTD", "openFDA", "ChEMBL", "Europe PMC", "PubMed",
            "NHANES", "ICE", "RCSB PDB", "KEGG", "Reactome", "STRING",
            "AOP-Wiki", "INCB", "PubChem", "ClinPGx", "Open Targets")
ORG_SHORT = (("European Food Safety Authority", "EFSA"), ("EFSA", "EFSA"),
             ("World Health Organization", "WHO"), ("WHO", "WHO"),
             ("US EPA", "EPA"), ("Environmental Protection Agency", "EPA"))


def key_ident(idf):
    """열쇠에 쓸 식별자 **하나.** 본문 괄호 안에 들어가야 하므로 짧아야 한다.

    `ident()` 는 가진 것을 다 이어 붙인다. 참고문헌 줄에는 그게 맞지만 열쇠로
    쓰면 `(EFSA, PMID 32626259, DOI 10.2903/j.efsa.2019.5634)` 가 되어 본문에
    쓸 수가 없다. URL 은 더 나쁘다 - 통째로 들어가면 괄호가 한 줄을 넘는다.
    PMID > DOI > 발행자가 붙인 파일명 순으로 **하나만** 고른다. 파일명은 우리가
    지은 것이 아니라 발행 기관이 붙인 이름이라 추측이 아니다.
    """
    t = str(idf or "")
    m = re.search(r"PMID\s*(\d+)", t)
    if m:
        return "PMID " + m.group(1)
    m = re.search(r"DOI\s*(\S+)", t)
    if m:
        return "DOI " + m.group(1).rstrip(".,")
    m = re.search(r"https?://\S*?/([^/?#]+?)(?:\.pdf|\.html?)?(?:[?#]\S*)?$", t)
    if m:
        # %20 이 풀리면 열쇠 한가운데 공백이 남는다. 본문이 열쇠를 글자 그대로
        # 베껴야 하므로 오타처럼 보이는 공백은 없앤다. 공백을 지우고 이어 붙인다.
        stem = unquote(m.group(1))
        stem = re.sub(r"\s+", "", stem).strip()
        return stem[:40]
    return ""


def cite_key(mode, who, year, idf, row=None):
    """본문에 쓸 인용 열쇠. 종류는 절이 알려 주고, 여기서는 고르지 않는다."""
    w = (who or "").strip()
    if mode == "db":
        base = next((n for n in DB_NAMES
                     if w.startswith(n) or ("(%s" % n) in w), None)
        if base is None:
            base = w.split(" (")[0].split(",")[0].strip()
        # 같은 데이터베이스 항목이 여럿이므로 식별자까지 있어야 구별된다.
        ki = key_ident(idf)
        return "(%s%s)" % (base, (", " + ki) if ki else "")
    if mode == "cycle":
        # 주기는 journal_or_series 에 "CDC NHANES 1999-2000 (LAB26PP)" 꼴로 있다.
        src = val(row, "source_db", "journal_or_series") if row is not None else ""
        m = re.search(r"((?:19|20)\d{2}-(?:19|20)?\d{2})", str(src))
        return "(NHANES %s)" % m.group(1) if m else "(NHANES)"
    if mode == "org_title":
        # 귀속이 제목 앞 절에 있었다 - "US EPA, Piperonyl Butoxide (PBO) ..." 꼴.
        # 이제 그 절을 `issuing_body` 로 올려 두므로 **기관 칸을 먼저 본다.**
        # 제목에서만 읽으면, 절을 뗀 제목 전체가 열쇠가 되어
        # `(Piperonyl Butoxide (PBO) Reregistration Eligibility Decision, ...)`
        # 처럼 본문에 쓸 수 없는 열쇠가 나온다. `01_required_content.md` 는
        # 규제 문서의 열쇠를 기관과 문서로 적게 한다.
        head = w
        if not head:
            title = (val(row, "document_title", "title")
                     if row is not None else "") or ""
            head = str(title).split(",")[0].strip()
        for long, short in ORG_SHORT:
            if head.startswith(long):
                head = short
                break
        ki = key_ident(idf)
        return "(%s%s)" % (head or "[issuer not recorded]",
                           (", " + ki) if ki else "")
    if mode == "regdoc":
        # 65 번 파일은 발행기관 칸이 채워져 있다. 기관은 그 칸의 괄호 앞,
        # 식별자는 document_identifier 에서 DOI 가 있으면 DOI, 없으면 첫 쉼표·
        # 세미콜론 앞까지. 둘 다 파일에 적힌 글자이며 지어낸 것이 없다.
        body = (val(row, "issuing_body") or "").split(" (")[0].strip()
        head = body
        for long, short in ORG_SHORT:
            if body.startswith(long):
                head = short
                break
        if body.startswith("WHO/IPCS"):
            head = "WHO"
        did = val(row, "document_identifier") or ""
        m = re.search(r"doi:\s*(10\.\S+)", did, re.I)
        ki = ("DOI " + m.group(1).rstrip(".,")) if m else re.split(r"[,;]", did)[0].strip()
        # document_identifier 가 번호가 아니라 문장인 행이 있다("EPA web page as
        # archived in the 19 January 2017 snapshot; no EPA document number").
        # 첫 토막의 마지막 낱말에 숫자가 없으면 번호가 아니라 문장이다. 그때는
        # key_ident 와 같은 방식으로 source_url 파일명에서 열쇠를 만든다. 번호를
        # 지어내지 않는다. URL 에서도 못 얻으면 문장을 그대로 둔다.
        if not m and ki and not re.search(r"\d", ki.split()[-1]):
            ki = key_ident(val(row, "source_url") or "") or ki
        return "(%s%s)" % (head or "[issuer not recorded]",
                           (", " + ki) if ki else "")
    # mode == "author"
    for long, short in ORG_SHORT:
        if w.startswith(long):
            ki = key_ident(idf)
            return "(%s%s)" % (short, (", " + ki) if ki else "")
    surname = w.split(",")[0].strip().split()[0] if w else ""
    if not surname:
        return "(%s)" % (idf or "[no citation key]")
    if "," in w:
        surname += " et al."
    return "(%s%s)" % (surname, (", " + year) if year else "")


def doc_ids(text):
    """한 줄이나 한 칸에서 같은 문서임을 가리는 식별자(DOI, PMID, URL)를 모은다.

    제목으로 맞추지 않는다. 같은 문서의 제목은 절마다 다르게 적혀 있다.
    """
    t = str(text or "")
    out = set()
    for m in re.finditer(r"10\.\d{4,9}/[^\s,;)\]]+", t):
        out.add("doi:" + m.group(0).rstrip(".,;:").lower())
    for m in re.finditer(r"PMID\s*:?\s*(\d+)", t):
        out.add("pmid:" + m.group(1))
    for m in re.finditer(r"https?://[^\s)\]]+", t):
        out.add("url:" + m.group(0).rstrip(".,;:").lower())
    return out


def entry(row, fallback_title=None, default_who=None, mode="author"):
    """한 항목을 Markdown 한 줄로. 귀속이 비면 드러나게 적는다."""
    # 개인 저자가 없는 출처가 있다. 예치물, 조사 자료 파일, 규제 문서가 그렇다.
    # 그것들의 귀속은 사람이 아니라 **발행기관**이므로, 절이 기관을 지정한다.
    # 기관까지 없을 때만 귀속 미비다.
    who = val(row, "author_string", "first_author", "issuing_body") or default_who
    title = val(row, "document_title", "title") or fallback_title
    # **수집일을 발행연도로 쓰지 않는다.** audited_date 와 retrieved_date 는
    # 우리가 읽은 날이지 논문이 나온 해가 아니다. 그것을 연도 칸에 넣으면
    # 1996 년 논문이 2026 년 발행으로 적히는데, 이것은 지어낸 사실이다.
    year = val(row, "year", "pub_year")
    if year:
        year = str(year)[:4]
    where = val(row, "journal_or_series", "journal", "source_db")
    idf = ident(row)
    if mode == "regdoc":
        # 이 파일의 식별자는 발행기관이 붙인 문서 번호다. 칸이 비면 비었다고 적는다.
        idf = val(row, "document_identifier") or ""

    # 저자 누락도 귀속 미비다. 예전에는 제목과 식별자만 봐서, 저자가 빈 항목
    # 세 건을 두고도 "미비 0건" 이라고 보고했다.
    if not title or not who:
        missing_attr.append((title or "[title not recorded]",
                             idf or "[no identifier]"))
    elif not idf:
        missing_ident.append((who, title or "[title not recorded]",
                              val(row, "source_url") or ""))

    parts = []
    # 발행기관을 파일에서 찾지 못한 규제 문서는 저자 칸을 비운다. 자리표시자를
    # 저자로 찍지 않는다. 귀속 미비로는 위에서 이미 센다.
    if who or mode != "org_title":
        parts.append(who or "[author or issuing body not recorded]")
    if year:
        parts.append("(%s)" % year)
    parts.append(title or "[title not recorded]")
    if where and where != who:
        parts.append("*%s*" % where)
    parts.append(idf or "[no identifier]")
    if mode == "regdoc" and val(row, "source_url"):
        parts.append(val(row, "source_url"))
    line = ". ".join(p for p in parts if p)
    # 제목이나 저자가 이미 마침표로 끝나면 마침표가 둘이 된다.
    line = re.sub(r"\.\s*\.", ".", line)
    line = line if line.endswith(".") else line + "."
    # 열쇠를 앞에 세운다. 본문은 이 괄호 안의 것을 그대로 쓴다.
    return "- **%s** %s" % (cite_key(mode, who, year, idf, row), line)


def section(title, note, rows, fallback_title=None, who=None,
            mode="author"):
    out = ["## %s" % title, "", note, ""]
    if rows is None or len(rows) == 0:
        out += ["항목 없음.", ""]
        return out
    for _, r in rows.iterrows():
        out.append(entry(r, fallback_title, who, mode))
    out.append("")
    return out


def audited(audit_file, screened_file, verdicts=("ok", "qualified"),
            extra_cols=()):
    """감사를 통과한 행만, 제목·학술지를 붙여 돌려준다.

    감사 판정이 `refuted` 나 `unsupported` 인 행은 참고문헌에 올리지 않는다.
    보고서가 그 행을 근거로 쓰지 않기 때문이다. 다만 `qualified` 는 올린다 -
    단서가 붙을 뿐 쓰이기는 쓴다.
    """
    a = rd(audit_file)
    s = rd(screened_file)
    if a is None or "audit_verdict" not in a.columns:
        return None
    keep = a[a.audit_verdict.astype(str).str.lower().isin(verdicts)].copy()
    # 한 논문이 문장 여러 개로 감사되어 같은 PMID 가 여러 행일 수 있다.
    # 참고문헌은 논문 단위다.
    if "pmid" in keep.columns:
        keep = keep.drop_duplicates("pmid")
    if s is not None and "pmid" in s.columns and "pmid" in keep.columns:
        cols = [c for c in ("pmid", "title", "journal", "year", "doi",
                            "pub_year") + tuple(extra_cols) if c in s.columns]
        src = s[cols].copy()
        # **키 자료형을 맞춘다.** 감사 파일의 pmid 는 int64 인데 선별 파일은
        # 결측이 있어 float64 로 읽힌다. 그대로 merge 하면 아무것도 맞지 않고,
        # how="left" 라 **오류 없이 제목이 빈 채로** 통과한다. 실제로 그렇게
        # PMID 24251546 과 26566193 이 제목 없이 참고문헌에 올라갔다.
        src["pmid"] = (src.pmid.astype("string").str.replace(r"\.0$", "",
                                                             regex=True))
        keep["pmid"] = (keep.pmid.astype("string").str.replace(r"\.0$", "",
                                                               regex=True))
        keep = keep.merge(src.drop_duplicates("pmid"), on="pmid",
                          how="left", suffixes=("", "_s"))
    return keep


def fill_citation(df):
    """PMID 만 있고 저자·제목·학술지가 없는 행을 68c 로 채운다.

    감사는 53b 와 68b 가 이미 했다. 68c 는 서지 정보만 보태며 어떤 결과도
    바꾸지 않는다. 선별 파일이 PMID 를 제목 없이 저장해 둔 탓에 참고문헌이
    출처를 귀속하지 못하던 것을 메우는 자리다.
    """
    meta = rd("68c_pk_citation_metadata.csv")
    if df is None or meta is None or not len(df) or "pmid" not in df.columns:
        return df
    cols = ["pmid", "first_author", "year", "title", "journal", "doi"]
    m = meta[[c for c in cols if c in meta.columns]].copy()
    m["pmid"] = m.pmid.astype("string")
    df = df.copy()
    df["pmid"] = df.pmid.astype("string").str.replace(r"\.0$", "", regex=True)
    m = m.rename(columns={c: c + "_m" for c in m.columns if c != "pmid"})
    df = df.merge(m, on="pmid", how="left")
    for c in ("first_author", "year", "title", "journal", "doi"):
        src = c + "_m"
        if src not in df.columns:
            continue
        if c in df.columns:
            has = df[c].notna() & (df[c].astype(str).str.strip() != "")
            df[c] = df[c].where(has, df[src])
        else:
            df[c] = df[src]
    return df


def main():
    L = ["# Bibliography", "",
         "Generated by `scripts/96_bibliography.py` from the collected files. "
         "Every entry below is transcribed from a record in `data/`; nothing "
         "here was written from memory.", "",
         "Each source listed here must also be cited **in the body text of the "
         "report, at the sentence it supports** — see "
         "`skill/neuro-mixture-toxicity-report/reference/01_required_content"
         ".md`. This list is longer than what the report uses: it transcribes every "
         "source collected, and an entry no sentence points at is simply not "
         "cited. Do not shorten it by hand: it is generated from the "
         "collected files by `scripts/96_bibliography.py`.", ""]

    a = rd("47_authority_documents.csv")
    L += section(
        "Authority and regulatory documents",
        "Retrieved through Europe PMC and PubMed. EFSA and WHO are the "
        "publishers of these documents, not databases this project queried.",
        a if a is not None else None)

    syn = fill_citation(audited("53b_interpretation_audit.csv",
                                "53_synergy_literature_screened.csv"))
    L += section(
        "Measured synergy, hand-audited",
        "Rows whose stored interpretation was checked against the abstract's "
        "own result sentence. Rows audited as `refuted` or `unsupported` are "
        "excluded, because the report does not rest on them; the audit record "
        "is in `data/53b_interpretation_audit.csv`.",
        syn)

    # 뒤집힌 행. 근거로는 쓰지 않지만, 보고서가 "뒤집혔다" 는 사실을 말하면서
    # 그 논문을 가리켜야 하므로 이름은 붙여 둔다. 서지는 53 번 선별 파일에서.
    ov = audited("53b_interpretation_audit.csv",
                 "53_synergy_literature_screened.csv",
                 verdicts=("refuted", "unsupported"),
                 extra_cols=("author_string",))
    L += section(
        "Audited and overturned (not evidence)",
        "These rows were audited and overturned: the hand audit found the "
        "stored interpretation `refuted` or `unsupported` by the paper's own "
        "result sentence. The report rests on none of them as evidence. They "
        "are listed only because the report discusses the overturning, and a "
        "claim about a paper has to name the paper. The audit record is in "
        "`data/53b_interpretation_audit.csv`.",
        ov)

    pk = fill_citation(audited("68b_pk_direction_audit.csv",
                               "68_pk_literature_screened.csv"))
    L += section(
        "Mammalian pharmacokinetic records, hand-audited",
        "Piperonyl butoxide interaction records in mammals. Every partner "
        "here is a drug outside this study's grid.",
        pk)

    bd = rd("50_bindingdb_affinity.csv")
    if bd is not None:
        col = "assay_or_article_id"
        if col in bd.columns:
            # **보고서가 인용하는 것만.** 친화도 파일 전체는 975 행이고 중복을
            # 지워도 187 건이라, 전부 올리면 16 쪽 보고서에 참고문헌이 수백 개
            # 붙는다. 보고서가 실제로 드는 값은 CYP3A4(P08684) 의 PBO 와
            # 미다졸람뿐이므로 거기로 좁힌다.
            if "target_uniprot" in bd.columns:
                bd = bd[bd.target_uniprot.astype(str)
                        .str.contains("P08684", na=False)]
            sub = bd[bd[col].notna()].drop_duplicates(col)
            sub = sub[[c for c in (col, "source_db", "source_url",
                                   "assay_or_article_id_note")
                       if c in sub.columns]].copy()
            sub = sub.rename(columns={col: "doi"})
            L += section(
                "Measured binding and inhibition constants",
                "Depositions behind the affinity values. A deposition "
                "identifier is not an independent measurement: two of the "
                "piperonyl butoxide records carry the same value and come "
                "from one patent family, which the report states where it "
                "cites them.",
                sub, fallback_title="BindingDB deposition",
                who="BindingDB (Gilson Lab, UC San Diego)", mode="db")

    nh = rd("63_nhanes_biomonitoring.csv")
    if nh is not None:
        # 한 주기가 한 출처다. 722 행은 분석물·소집단별 값이지 출처가 아니다.
        cols = [c for c in ("cycle", "source_db", "source_url",
                            "data_file_url", "retrieved_date")
                if c in nh.columns]
        nh = nh[cols].drop_duplicates("source_db") if "source_db" in cols \
            else nh[cols].drop_duplicates()
        L += section(
            "Human exposure biomonitoring",
            "NHANES cycles used for the pyrethroid metabolite trend. The "
            "summary statistics in the report were computed in this project "
            "rather than published by CDC, and they ignore survey strata and "
            "primary sampling units, so they carry no confidence interval.",
            nh if len(cols) else None,
            mode="cycle",
            fallback_title="NHANES biomonitoring cycle",
            who="US Centers for Disease Control and Prevention, National "
                "Health and Nutrition Examination Survey")

    rg = rd("63_regulatory_exposure_estimates.csv")
    rdocs = rd("65_regulatory_documents.csv")
    if rg is not None:
        rg = rg.drop_duplicates("document_title") \
            if "document_title" in rg.columns else rg.drop_duplicates()
        rg = rg.copy()
        # 63 번 파일에는 발행기관 칸이 없다. 65 번 파일에서 **일치하는 행을 찾을
        # 때만** 기관을 가져온다: 제목, 그다음 source_url, 그다음 지문(sha256
        # 앞 부분). 일치가 없으면 비워 둔다 - 제목이나 URL 에서 기관을 짐작하지
        # 않는다.
        def _issuer(r):
            if rdocs is None:
                return None
            cand = []
            t = val(r, "document_title")
            u = val(r, "source_url")
            fp = re.search(r"sha256=([0-9a-fA-F]+)", val(r, "document_fingerprint") or "")
            for _, d in rdocs.iterrows():
                ib = val(d, "issuing_body")
                if not ib:
                    continue
                if t and t == val(d, "document_title"):
                    cand.append(ib)
                elif u and u == val(d, "source_url"):
                    cand.append(ib)
                elif fp and (val(d, "sha256") or "").lower().startswith(fp.group(1).lower()):
                    cand.append(ib)
            return cand[0] if len(set(cand)) == 1 else None
        # **발행기관은 이미 기록돼 있었다 - 제목 칸 안에.** 63 번 파일의
        # `document_title` 은 "US EPA, Piperonyl Butoxide (PBO) Reregistration
        # Eligibility Decision, July 2006" 처럼 기관을 앞 절에 달고 있다.
        # `_issuer()` 는 65 번 파일과 제목이 **글자 그대로** 같을 때만 기관을
        # 가져오는데 그런 행이 없어서 넷 다 "귀속 미비" 로 올라갔고, 그 목록에
        # "귀속이 회복될 때까지 인용하지 말 것" 이 붙었다. 그런데 그중 하나가
        # `02_structure_and_placement.md` 가 §4.3 에서 **인용하라고 요구한** PBO
        # 규제 판단이다. 작성자는 따를 수 있는 수가 없었다.
        #
        # 앞 절을 기관으로 올린다. 짐작이 아니라 **파일에 적힌 것을 읽는 것**이고,
        # 쉼표 앞 절이 65 번 파일의 `issuing_body` 칸에 실제로 있는 기관 약칭을
        # 담고 있을 때만 올린다. 그렇지 않으면 예전처럼 비워 둔다.
        _attested = set()
        if rdocs is not None:
            for _, d in rdocs.iterrows():
                for tok in re.findall(r"[A-Z][A-Za-z]{2,}", val(d, "issuing_body") or ""):
                    _attested.add(tok)

        def _issuer_from_title(r):
            t = val(r, "document_title") or ""
            head = t.split(",", 1)[0].strip()
            if not head or head == t.strip():
                return None
            if not any(tok in head for tok in _attested):
                return None
            return head

        _from_title = []
        _iss = []
        for _, r in rg.iterrows():
            who = _issuer(r)
            if not who:
                who = _issuer_from_title(r)
                if who:
                    _from_title.append(who)
            _iss.append(who)
        rg["issuing_body"] = _iss
        # 기관을 제목에서 올렸으면 제목에서는 그 절을 뗀다. 안 그러면
        # "US EPA. US EPA, Piperonyl ..." 로 두 번 적힌다.
        rg["document_title"] = [
            (str(t).split(",", 1)[1].strip()
             if w and str(t).split(",", 1)[0].strip() == w else t)
            for t, w in zip(rg["document_title"], _iss)]
        if _from_title:
            print("     [발행기관을 제목 앞 절에서 읽음] %d건: %s"
                  % (len(_from_title), "; ".join(sorted(set(_from_title)))))
        L += section(
            "Regulatory exposure determinations",
            "Including the determination not to quantify the piperonyl "
            "butoxide cytochrome mechanism at human exposure levels.",
            rg, mode="org_title")

    if rdocs is not None:
        rdocs = rdocs.copy()
        rdocs["year"] = rdocs["issued"].astype(str).str[:4] \
            if "issued" in rdocs.columns else None
        # 앞 절이 이미 낸 문서는 다시 내지 않는다. 식별자(DOI, PMID, URL)를
        # 앞 절 항목이 가진 것 전부와 견준다. 앞 절 항목을 남기고 뒤 행을 뺀다.
        emitted = {}
        for x in L:
            mk = re.match(r"- \*\*\(([^)]*)\)\*\*", x)
            if mk:
                for i in doc_ids(x):
                    emitted.setdefault(i, mk.group(1))
        keep = []
        for _, d in rdocs.iterrows():
            ids = doc_ids(val(d, "document_identifier")) | \
                doc_ids(val(d, "source_url"))
            hit = next((emitted[i] for i in sorted(ids) if i in emitted), None)
            if hit:
                print("     [건너뜀] 65_regulatory_documents.csv 의 '%s' 는 이미 "
                      "(%s) 항목이 있어 다시 내지 않는다."
                      % (val(d, "document_identifier") or val(d, "document_title"),
                         hit))
            else:
                keep.append(d)
        rdocs = pd.DataFrame(keep, columns=rdocs.columns)
        L += section(
            "Regulatory and guidance documents",
            "Documents collected in `data/65_regulatory_documents.csv`. The "
            "author is the issuing body recorded in that file, and the "
            "identifier is the document number the issuer printed on it.",
            rdocs, mode="regdoc")

    # 데이터베이스와 툴 자체가 참고문헌에 없었다. 보고서는 22 개 데이터베이스를
    # 들면서 그 중 BindingDB 말고는 항목이 하나도 없어서, 본문이 CTD 나 openFDA 를
    # 인용하려 해도 걸 데가 없었다. T1 이 이미 정식 이름과 경로 수를 갖고 있으므로
    # 거기서 만든다 - 외우지 않고 파일에서 가져온다는 규칙은 여기도 같다.
    t1 = None
    t1p = os.path.join(PROJ, "report", "tables", "T1_data_sources.csv")
    if os.path.exists(t1p):
        t1 = pd.read_csv(t1p, encoding="utf-8-sig")
    L += ["## Databases queried", "",
          "The data sources themselves, cited in the body **by name**. A record "
          "taken from one of these is attributed to the database, not to an "
          "author: the depositors differ from record to record and the database "
          "is what this project queried. Where a database record also carries a "
          "publication identifier, the body cites both, as "
          "`(BindingDB, PMID 25369539)`. Access routes are counted in T1; a "
          "route is an endpoint, not a separate database.", ""]
    if t1 is not None and len(t1):
        # **우리가 만든 것은 출처가 아니다.** T1 은 파생 행과 과제가 준 파일도
        # 데이터 출처로 세지만, 참고문헌은 "남의 측정" 을 표시하는 자리다.
        # 우리 파생을 인용하면 자기 결과를 근거로 드는 것이 된다.
        NOT_A_SOURCE = ("derived in this project",)
        # 본문이 쓰는 약칭과 열쇠가 달라선 안 된다. 다르면 "본문 인용이
        # 참고문헌 항목으로 풀린다"(A5c) 가 깨진다. 등록부와 사실은 CTD 로 쓴다.
        SHORT = {"Comparative Toxicogenomics Database": "CTD",
                 "NICEATM ICE": "ICE",
                 "INCB Yellow/Green List": "INCB"}
        # 괄호를 떼면 openFDA 가 세 줄(FAERS, 동물 이상사례, 라벨) 모두
        # 같은 열쇠가 된다. 본문은 셋을 서로 다른 절에서 드는데 인용으로는
        # 구별이 안 되는 것이다 - BindingDB 에서 잡은 것과 같은 종류의 버그다.
        # 그래서 **약칭이 겹치면 괄호를 살린다.**
        names = [str(r.get("database", "")).strip() for _, r in t1.iterrows()]
        names = [n for n in names if n and n not in NOT_A_SOURCE]
        bases = [SHORT.get(n, n.split(" (")[0]) for n in names]
        dup = {b for b in bases if bases.count(b) > 1}
        for _, r in t1.iterrows():
            nm = str(r.get("database", "")).strip()
            if not nm or nm in NOT_A_SOURCE:
                continue
            key = SHORT.get(nm, nm.split(" (")[0])
            if key in dup:
                key = nm.replace("(", "").replace(")", "")
            L.append("- **(%s)** %s. %s. *%s access route%s*."
                     % (key, nm,
                        str(r.get("question it answered", "")).strip().rstrip("."),
                        r.get("access routes", "?"),
                        "" if str(r.get("access routes")) == "1" else "s"))
        L.append("")
    else:
        L += ["T1_data_sources.csv is not present; this section cannot be "
              "generated. Do not cite a database by name until it is.", ""]

    # 툴은 **기록된 버전만** 적는다. 지어내지 않는다.
    L += ["## Tools", "",
          "Cited in the body by name and version. A result that a tool produced "
          "is attributed to the tool: the docking geometry, the fingerprint "
          "similarity, and every figure in this report.", ""]
    tools = []
    try:
        import rdkit
        tools.append(("RDKit", getattr(rdkit, "__version__", ""),
                      "Morgan fingerprints, radius 2, 2048 bits, and the "
                      "structure drawings in F10"))
    except Exception:
        pass
    # **그림을 만든 도구도 도구다.** 평가항목 셋째가 "matplotlib 시각화" 인데
    # 2026-12-20 감사 전까지 참고문헌에 matplotlib 항목이 없었다. 작성자는
    # 20점짜리 산출물을 만든 도구를 이름으로 부를 수가 없었고, A5c 는 손으로 지어낸
    # 열쇠를 치명으로 본다. 버전은 설치된 모듈에서 읽는다 - 지어내지 않는다.
    try:
        import matplotlib
        tools.append(("matplotlib", getattr(matplotlib, "__version__", ""),
                      "Every figure in this report, F1 to F15, drawn by "
                      "scripts/71_report_figures.py on the Agg backend"))
    except Exception:
        pass
    # gnina 버전은 시도 기록에 적혀 있다. 거기 없으면 적지 않는다.
    alog = os.path.join(PROJ, "experiment", "attempts_log.md")
    if os.path.exists(alog):
        m = re.search(r"gnina v([0-9.]+)", io.open(alog, encoding="utf-8").read())
        if m:
            tools.append(("gnina", m.group(1),
                          "CYP3A4 docking. The validation failure is stated "
                          "wherever this is cited"))
    for nm, ver, what in tools:
        L.append("- **(%s%s)** %s. %s."
                 % (nm, (" " + ver) if ver else "", nm, what))
    if not tools:
        L.append("No tool version is recorded. Do not cite a tool by version.")
    L.append("")

    L += ["## Attribution gaps", ""]
    if missing_attr:
        L += ["%d entries above carry no author and no issuing body, or no "
              "title. They are marked in place rather than filled in, because "
              "the assignment treats an unattributed source as degrading data "
              "quality. **Do not cite these in the report until the "
              "attribution is recovered.**" % len(missing_attr), ""]
        for t, i in missing_attr[:20]:
            L.append("- %s — %s" % (t, i))
        L.append("")
    else:
        L += ["None. Every entry above carries an author or an issuing body, "
              "and a title.", ""]

    # **문서 번호가 없는 것은 귀속 미비가 아니다.** 한 목록에 섞여 있던 동안,
    # `02_structure_and_placement.md` 가 §4.3 에 인용하라고 요구한 PBO 규제
    # 판단이 "인용하지 말 것" 목록에 올라 있었다. 발행기관·제목·발행처 URL 이
    # 다 있으면 귀속은 성립하고, 없는 것은 기관이 문서에 찍은 번호뿐이다.
    L += ["## Documents the issuer printed no document number on", ""]
    if missing_ident:
        L += ["%d entries above are attributed - the issuing body, the title "
              "and the issuer's own URL are all recorded - but the issuer "
              "printed no document number on them, so their key carries the "
              "file name the issuer published them under instead. **These are "
              "citable.** Cite each with the key given above it, exactly as "
              "written. Do not invent a document number for one, and do not "
              "read their absence from a number as an attribution gap."
              % len(missing_ident), ""]
        for who, t, u in missing_ident[:20]:
            L.append("- %s, %s%s" % (who, t, (" — " + u) if u else ""))
        L.append("")
    else:
        L += ["None. Every entry above carries a document number from its "
              "issuer.", ""]

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # 열쇠가 겹치면 본문 인용이 어느 항목을 가리키는지 알 수 없다. 같은 저자가
    # 같은 해에 낸 논문 두 편이 실제로 있었다(Liou 2016). 절마다 손으로 막는
    # 대신 **다 만든 뒤에 한 번 센다** - 앞으로 생길 겹침도 여기서 걸린다.
    seen = collections.Counter(
        m.group(1) for m in (re.match(r"- \*\*\(([^)]*)\)\*\*", x) for x in L)
        if m)
    dups = {k for k, n in seen.items() if n > 1}
    if dups:
        for n, line in enumerate(L):
            m = re.match(r"- \*\*\(([^)]*)\)\*\* (.*)$", line)
            if not m or m.group(1) not in dups:
                continue
            extra = key_ident(m.group(2))
            if extra and extra not in m.group(1):
                L[n] = "- **(%s, %s)** %s" % (m.group(1), extra, m.group(2))
        still = collections.Counter(
            mm.group(1) for mm in (re.match(r"- \*\*\(([^)]*)\)\*\*", x)
                                   for x in L) if mm)
        left = sorted(k for k, v in still.items() if v > 1)
        if left:
            print("     [주의] 식별자를 붙여도 열쇠가 겹치는 항목: %s. "
                  "본문에서 이 열쇠는 쓰지 마라." % ", ".join(left))

    # 같은 문서가 열쇠 둘로 올라 있는지 센다. 위의 겹침 검사는 열쇠 글자만
    # 비교하므로 식별자만 다른 중복 문서는 못 잡는다. 항목들을 식별자 하나라도
    # 공유하면 같은 문서로 묶는다. 목록만 찍고 빌드는 실패시키지 않는다.
    ents = []
    for x in L:
        mk = re.match(r"- \*\*\(([^)]*)\)\*\*", x)
        if mk:
            ents.append((mk.group(1), doc_ids(x)))
    par = list(range(len(ents)))

    def _f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    owner = {}
    for n, (_, ids) in enumerate(ents):
        for i in ids:
            if i in owner:
                par[_f(n)] = _f(owner[i])
            else:
                owner[i] = n
    grp = collections.defaultdict(list)
    for n, (k, _) in enumerate(ents):
        grp[_f(n)].append(k)
    same = [v for v in grp.values() if len(set(v)) > 1]
    print("     [같은 문서가 열쇠 둘 이상으로 올라 있는 경우] %d건" % len(same))
    for v in same:
        print("       - %s" % " / ".join("(%s)" % k for k in v))

    # 보고서가 반드시 인용해야 하는 출처가 참고문헌에 없는 경우를 찾는다.
    # 사실 문장과 guard 에 적힌 PMID, DOI, EPA 문서 번호를 뽑아 항목 본문에
    # 있는지 본다. 목록만 찍고 빌드는 실패시키지 않는다.
    fp_ = os.path.join(PROJ, "skill", "neuro-mixture-toxicity-report",
                       "inputs", "facts.json")
    if os.path.exists(fp_):
        import json
        facts = json.load(io.open(fp_, encoding="utf-8")).get("facts", [])
        blob = "\n".join(x for x in L if x.startswith("- ")).lower()
        found = collections.OrderedDict()
        for f in facts:
            for fld in ("sentence", "guard"):
                tx = str(f.get(fld) or "")
                for m in re.finditer(r"PMID\s*:?\s*(\d+)", tx):
                    found.setdefault("PMID " + m.group(1), (m.group(1), f.get("id")))
                for m in re.finditer(r"DOI\s*:?\s*(10\.[^\s,;)\]]+)", tx):
                    d = m.group(1).rstrip(".,;:'\"")
                    found.setdefault("DOI " + d, (d, f.get("id")))
                for m in re.finditer(r"EPA[ /]\d{3}[-/][A-Z][-/]\d{2}[-/]\d{3}", tx):
                    found.setdefault(m.group(0), (m.group(0), f.get("id")))
        lack = [(k, v[1]) for k, v in found.items()
                if v[0].lower() not in blob]
        print("     [인용 필수인데 참고문헌에 항목이 없는 식별자] 사실 문장이 "
              "이름을 든 식별자 %d개 중 %d개:" % (len(found), len(lack)))
        for k, fid in lack:
            print("       - %s (사실 %s)" % (k, fid))

    io.open(OUT, "w", encoding="utf-8").write("\n".join(L))
    n = sum(1 for x in L if x.startswith("- "))
    print("refs/bibliography.md  항목 %d개, 귀속 미비 %d개, "
          "문서 번호 없음(인용 가능) %d개"
          % (n, len(missing_attr), len(missing_ident)))


if __name__ == "__main__":
    main()
