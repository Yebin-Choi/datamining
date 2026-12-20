# -*- coding: utf-8 -*-
"""
층50. 강의에서 제시했지만 아직 쓰지 않은 세 데이터베이스를 붙인다.
Expression Atlas (w6-1) / BindingDB / UniChem.

왜 이 세 개인가 (체크리스트 채우기가 아니라, 각자 답하는 질문이 다르다)

  Expression Atlas  — "공유 유전자" 가 신경독성 맥락에서 의미를 가지려면 그
      유전자가 실제로 신경 조직에서 발현해야 한다. 두 노출축(향정신성
      중추억제제 / 가정용 살충제 성분)이 같은 유전자를 공유한다는 사실만으로는
      장부상의 우연과 구분되지 않는다. w6-1 이 말하는 그대로다:
      "Expression gives context - not mechanism proof."
      강의가 예로 든 E-MTAB-513(Illumina Body Map)을 포함해 사람 baseline
      RNA-seq 실험 세 개에서 조직별 TPM 을 받는다.

  BindingDB        — ChEMBL / PubChem BioAssay 와 독립적인 결합친화도(Ki, Kd,
      IC50) 출처. 같은 표적에 대해 서로 다른 출처가 측정값을 가지고 있는지는
      "이 표적이 정말 이 물질의 표적인가" 를 한 출처에 기대지 않고 보는
      유일한 방법이다. 삼각측량(37_source_triangulation)의 연장이다.

  UniChem          — 보고서는 "서로 다른 데이터베이스를 어떻게 연결했는가" 를
      설명해야 한다(과제 필수 항목 2). 지금까지의 연결은 분석자가 InChIKey 와
      CID 를 손으로 맞춘 것이었다. UniChem 은 그 연결을 출처가 있는 기록으로
      바꾼다. 감사 가능한 조인이 되는 것이지, 생물학적 의미가 생기는 것은 아니다.

입력
  data/04_drug_gene_nodes.csv            약물축 유전자 (gene_symbol, gene_id)
  data/45_insecticide_gene_nodes.csv     살충제축 유전자. 없으면 약물축만 쓰고
                                         그 사실을 gap 행으로 남긴다 (조용히 빠뜨리지 않는다).
  data/01_incb_targets.csv               약물 32종 중 격자에 쓰인 물질
  data/44_insecticide_identity.csv       살충제 성분 15종
  data/07_uniprot_proteins.csv           사람 reviewed 단백질 accession (BindingDB 표적축)

출력 (전부 새 파일. 기존 파일은 건드리지 않는다)
  data/50_expression_atlas.csv    한 행 = (유전자, 실험, 조직) 의 baseline 발현값
  data/50_bindingdb_affinity.csv  한 행 = (물질, 표적, 측정종류, 값, 단위)
  data/50_unichem_mapping.csv     한 행 = (물질, 외부 데이터베이스, 그 DB 의 식별자)
  data/50_lecture_db_gaps.csv     한 행 = 비었거나 실패한 (source, step, reason, detail)

HPA 와 섞지 않는 이유
  08_hpa_tissue.csv 는 Human Protein Atlas consensus nTPM 이고 이 파일은
  Expression Atlas 의 실험별 TPM 이다. 정규화도 다르고 실험 단위도 다르다.
  두 파일을 합치면 "같은 척도" 라는 거짓말이 생긴다. 파일을 분리해서 둔다.
  Expression Atlas 안에서도 실험이 다르면 값을 비교하지 않는다 (w6-1 11쪽).

재개 가능
  작은 HTTP 응답은 data/_cache_layer50.json 에 캐시한다.
  Expression Atlas TPM 행렬(실험당 12~45MB)은 우리 유전자만 걸러
  data/_cache_layer50_ea_<accession>.tsv 로 떨궈 둔다. 두 번째 실행은 받지 않는다.
"""
import csv
import hashlib
import io
import json
import os
import re
import sys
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
CACHE = os.path.join(DATA, "_cache_layer50.json")
TODAY = time.strftime("%Y-%m-%d")
UA = "datamining-coursework/1.0 (python-urllib)"
# EMBL-EBI 의 Expression Atlas 앞단은 'python-urllib' 가 들어간 User-Agent 를
# 403 으로 막는다. 우회가 아니라 그 반대다: 브라우저인 척하지 않고 이 과제
# 스크립트라는 정직한 이름만 보낸다. (확인: UA 없음/python-urllib -> 403,
#  'datamining-coursework/1.0' -> 200)
EBI_UA = "datamining-coursework/1.0"

GXA_JSON = "https://www.ebi.ac.uk/gxa/json/experiments/%s"
GXA_FTP = ("https://ftp.ebi.ac.uk/pub/databases/microarray/data/atlas/"
           "experiments/%s/%s-tpms.tsv")
GXA_PAGE = "https://www.ebi.ac.uk/gxa/experiments/%s"
BDB_BY_TARGET = ("https://bindingdb.org/rest/getLigandsByUniprots"
                 "?uniprot=%s&cutoff=%d&code=0&response=application/json")
BDB_BY_COMPOUND = "https://bindingdb.org/rest/getTargetByCompound"
BDB_PAGE = "https://www.bindingdb.org/uniprot/%s"
UNICHEM = "https://www.ebi.ac.uk/unichem/api/v1/compounds"

# 사람 baseline RNA-seq 실험 세 개.
#   E-MTAB-513  강의 w6-1 이 직접 예로 든 Illumina Body Map (16조직, 반복 1).
#   E-MTAB-2836 Human Protein Atlas 조직 RNA-seq (29조직) - 대뇌피질 포함.
#   E-GTEX-8    GTEx (50+조직) - 뇌 세부 영역과 경골신경(tibial nerve)이 있는
#               유일한 실험. "신경 조직" 을 뇌 하나로 뭉개지 않으려면 필요하다.
# 세 실험의 값은 서로 비교하지 않는다. experiment_accession 을 반드시 들고 다닌다.
EXPERIMENTS = ["E-MTAB-513", "E-MTAB-2836", "E-GTEX-8"]

# 신경 조직 판정. UBERON 라벨 문자열로 본다. 애매한 것(뇌하수체, 망막)은
# 넣지 않는다 - 넣고 빼는 기준을 코드에 적어 두는 쪽이 사후 해명보다 낫다.
NERVE_PAT = re.compile(
    r"(brain|cerebr|cerebell|cortex|nerve|neural|spinal|hippocamp|hypothalam"
    r"|amygdala|substantia nigra|putamen|caudate|nucleus accumbens"
    r"|anterior cingulate|frontal cortex|cortical|medulla oblongata)",
    re.I)
# 'cortex' 는 신장피질(cortex of kidney)과 부신피질에도 붙는다. 신경 조직이
# 아닌 cortex 를 먼저 걷어낸다. GTEx 의 'cortex of kidney' 가 실제로 걸렸다.
NOT_NERVE_PAT = re.compile(r"(kidney|renal|adrenal|ovar|thymus|hair follicle)", re.I)


def is_nervous(tissue):
    t = tissue or ""
    return bool(NERVE_PAT.search(t)) and not NOT_NERVE_PAT.search(t)

LIM_EA = ("Baseline expression means the gene's RNA is present in that tissue in "
          "that experiment. It does not mean the chemical reaches that tissue, is "
          "active there, or causes an effect there. Values from different "
          "experiments are not comparable: each experiment has its own samples, "
          "donors and pipeline, so compare tissues within one accession only. "
          "TPM is a within-sample share, not a molecule count, and RNA is not protein.")
LIM_BDB = ("Affinities measured in different assays are not ranked against each "
           "other: assay format, construct, species and conditions differ, so a "
           "smaller Ki from one paper is not evidence of a stronger target than a "
           "larger Ki from another. Values are as deposited, including censored "
           "ones such as '>10000'. Binding is not a human effect.")
LIM_UNICHEM = ("An identifier mapping is an identity claim and nothing more: it says "
               "two databases hold a record for the same structure. It carries no "
               "biological meaning, no activity and no evidence about toxicity. "
               "UniChem matches standard InChI, so salts, mixtures and "
               "stereo-undefined records may map to a different entry than expected.")

# UniChem 은 특허(SureChEMBL)와 임상시험 등록번호(ClinicalTrials)까지 돌려준다.
# 그것도 식별자 매핑이긴 하지만, 이 과제에서 실제로 조인에 쓰는 화학 데이터베이스는
# 아래 목록이다. 행을 버리지 않고 표시만 해서, 보고서의 조인 감사표가
# 수백 개의 NCT 번호에 묻히지 않게 한다.
CORE_CHEM_SOURCES = {
    "chembl", "pubchem", "drugbank", "chebi", "drugcentral", "hmdb",
    "bindingdb", "kegg_ligand", "comptox", "fdasrs", "lincs", "pharmgkb",
    "rhea", "zinc",
}

cache = {}
if os.path.exists(CACHE):
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except Exception:
        cache = {}

GAPS = []


def gap(source, step, reason, detail=""):
    GAPS.append({"source": source, "step": step, "reason": reason,
                 "detail": str(detail)[:400], "retrieved_date": TODAY})
    print("  [gap] %s / %s / %s %s" % (source, step, reason, str(detail)[:120]))


def flush_cache():
    tmp = CACHE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    os.replace(tmp, CACHE)


def http(url, key=None, data=None, headers=None, tries=3, sleep=0.3, timeout=180):
    """작은 응답용 GET/POST. (text, status) 를 돌려준다. status<0 은 네트워크 실패."""
    if key and key in cache:
        return cache[key], 200
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
    hdr = {"User-Agent": UA}
    if headers:
        hdr.update(headers)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=body, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                txt = r.read().decode("utf-8", "replace")
            if key:
                cache[key] = txt
            time.sleep(sleep)
            return txt, 200
        except urllib.error.HTTPError as e:
            # 403/429 는 "막혔다" 로 정직하게 적고 넘어간다. 우회하지 않는다.
            if e.code in (500, 502, 503, 504) and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            return "", e.code
        except Exception as e:
            if i == tries - 1:
                return str(e), -1
            time.sleep(3 * (i + 1))
    return "", -1


# ---------------------------------------------------------------- 입력 읽기

def read_csv(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_genes():
    """두 축의 유전자 기호. 살충제축 파일이 아직 없으면 gap 으로 남긴다."""
    arms = {}
    d = read_csv(os.path.join(DATA, "04_drug_gene_nodes.csv"))
    if d is None:
        gap("input", "load_genes", "file_missing", "04_drug_gene_nodes.csv")
    else:
        for r in d:
            s = (r.get("gene_symbol") or "").strip().upper()
            if s:
                arms.setdefault(s, set()).add("drug")

    p45 = os.path.join(DATA, "45_insecticide_gene_nodes.csv")
    i = read_csv(p45)
    if i is None:
        gap("input", "load_genes", "insecticide_gene_file_absent",
            "45_insecticide_gene_nodes.csv was not present at run time; the "
            "Expression Atlas layer covers the drug arm only. Re-run after that "
            "file exists to add the insecticide arm.")
    else:
        for r in i:
            s = (r.get("gene_symbol") or "").strip().upper()
            if s:
                arms.setdefault(s, set()).add("insecticide")
    out = {}
    for s, a in arms.items():
        out[s] = "both" if len(a) == 2 else sorted(a)[0]
    return out


def load_substances():
    """(name, arm, inchikey, smiles) 목록. 두 축 모두."""
    subs = []
    d = read_csv(os.path.join(DATA, "01_incb_targets.csv"))
    if d is None:
        gap("input", "load_substances", "file_missing", "01_incb_targets.csv")
    else:
        seen = set()
        for r in d:
            n = (r.get("requested_name") or "").strip()
            ik = (r.get("inchikey") or "").strip()
            if not n or n in seen:
                continue
            seen.add(n)
            subs.append({"substance": n,
                         "arm": "drug",
                         "role": (r.get("grid_role") or "").strip(),
                         "inchikey": ik,
                         "smiles": (r.get("smiles_isomeric") or "").strip(),
                         "pubchem_cid": (r.get("pubchem_cid") or "").strip()})
    i = read_csv(os.path.join(DATA, "44_insecticide_identity.csv"))
    if i is None:
        gap("input", "load_substances", "file_missing", "44_insecticide_identity.csv")
    else:
        for r in i:
            n = (r.get("ingredient") or "").strip()
            if not n:
                continue
            subs.append({"substance": n,
                         "arm": "insecticide",
                         "role": "insecticide_ingredient",
                         "inchikey": (r.get("inchikey") or "").strip(),
                         "smiles": (r.get("smiles") or "").strip(),
                         "pubchem_cid": (r.get("pubchem_cid") or "").strip()})
    return subs


def load_human_proteins(gene_arms):
    """우리 유전자 집합에 속한 사람 reviewed 단백질. BindingDB 표적축의 질의 목록."""
    rows = read_csv(os.path.join(DATA, "07_uniprot_proteins.csv"))
    if rows is None:
        gap("input", "load_proteins", "file_missing", "07_uniprot_proteins.csv")
        return []
    out = {}
    for r in rows:
        if (r.get("tax_id") or "").strip() != "9606":
            continue
        acc = (r.get("accession") or "").strip()
        sym = (r.get("symbol") or "").strip().upper()
        if not acc or not sym:
            continue
        out[acc] = {"accession": acc, "symbol": sym,
                    "protein_name": (r.get("protein_name") or "").strip(),
                    "arm": gene_arms.get(sym, "unknown")}
    # 07_uniprot_proteins.csv 는 약물축 유전자에서 만들어졌다. 그대로 쓰면
    # BindingDB 에 살충제축 표적을 한 번도 묻지 않게 된다 - 그러면 "살충제축
    # 기록 0건" 은 데이터베이스의 사실이 아니라 우리가 묻지 않은 결과다.
    # 그래서 두 축이 공유하는 유전자(gene_arm='both')만큼은 여기서 직접
    # UniProt accession 을 푼다. 07 과 같은 방식: reviewed + 사람만.
    shared = sorted(s for s, a in gene_arms.items()
                    if a == "both" and s not in {v["symbol"] for v in out.values()})
    if shared:
        print("  공유 유전자 %d개의 UniProt accession 을 추가로 푼다" % len(shared))
    for n, sym in enumerate(shared, 1):
        q = "gene_exact:%s AND organism_id:9606 AND reviewed:true" % sym
        url = ("https://rest.uniprot.org/uniprotkb/search?query=%s&format=json"
               "&fields=accession,protein_name,gene_primary&size=1"
               % urllib.parse.quote(q))
        txt, st = http(url, key="up:%s" % sym, timeout=90,
                       headers={"User-Agent": EBI_UA})
        if st != 200:
            gap("UniProt", "resolve_shared_gene", "request_failed",
                "%s HTTP %s" % (sym, st))
            continue
        try:
            res = json.loads(txt).get("results", [])
        except Exception:
            gap("UniProt", "resolve_shared_gene", "unparsable_response", sym)
            continue
        if not res:
            gap("UniProt", "resolve_shared_gene", "no_reviewed_entry",
                "%s has no human reviewed (Swiss-Prot) entry under this exact "
                "gene name; BindingDB was therefore not asked about it" % sym)
            continue
        acc = res[0].get("primaryAccession")
        if not acc or acc in out:
            continue
        out[acc] = {"accession": acc, "symbol": sym,
                    "protein_name": ((res[0].get("proteinDescription") or {})
                                     .get("recommendedName", {})
                                     .get("fullName", {}) or {}).get("value", ""),
                    "arm": "both"}
        if n % 20 == 0:
            print("    %d/%d" % (n, len(shared)))
            flush_cache()
    flush_cache()

    covered = {v["symbol"] for v in out.values()}
    missing = sorted(set(gene_arms) - covered)
    if missing:
        gap("BindingDB", "target_list", "no_uniprot_accession_for_gene",
            "%d of our %d genes have no human reviewed UniProt accession in "
            "07_uniprot_proteins.csv and are not shared by both arms, so BindingDB "
            "was never asked about them. That file was built from the drug arm's "
            "gene-species table; the genes added here are the ones both arms share. "
            "Examples: %s"
            % (len(missing), len(gene_arms), ", ".join(missing[:15])))
    return sorted(out.values(), key=lambda x: x["symbol"])


# ------------------------------------------------------------- 1) UniChem

def run_unichem(subs):
    """물질 InChIKey -> 각 외부 DB 의 식별자. 조인을 '주장' 에서 '기록' 으로 바꾼다."""
    print("\n[1/3] UniChem - 물질 식별자 교차 매핑 (%d 물질)" % len(subs))
    out = []
    inchi_by_sub = {}
    for n, s in enumerate(subs, 1):
        ik = s["inchikey"]
        if not ik:
            gap("UniChem", "map_substance", "no_inchikey_in_input", s["substance"])
            continue
        txt, st = http(UNICHEM, key="uc:%s" % ik, data={"type": "inchikey", "compound": ik},
                       headers={"Content-Type": "application/json",
                                "User-Agent": EBI_UA}, timeout=90)
        if st == 403 or st == 429:
            gap("UniChem", "map_substance", "access_blocked",
                "%s HTTP %d" % (s["substance"], st))
            continue
        if st != 200:
            gap("UniChem", "map_substance", "request_failed",
                "%s HTTP %s %s" % (s["substance"], st, txt[:120]))
            continue
        try:
            js = json.loads(txt)
        except Exception as e:
            gap("UniChem", "map_substance", "unparsable_response",
                "%s %s" % (s["substance"], e))
            continue
        comps = js.get("compounds") or []
        if not comps:
            gap("UniChem", "map_substance", "no_mapping_returned",
                "%s inchikey=%s (UniChem response: %s)"
                % (s["substance"], ik, js.get("response")))
            continue
        c = comps[0]
        inchi = (c.get("inchi") or {}).get("inchi", "")
        if inchi:
            inchi_by_sub[s["substance"]] = inchi
        srcs = c.get("sources") or []
        for src in srcs:
            out.append({
                "substance": s["substance"],
                "arm": s["arm"],
                "role": s["role"],
                "query_inchikey": ik,
                "unichem_uci": c.get("uci"),
                "standard_inchikey": c.get("standardInchiKey"),
                "standard_inchi": inchi,
                "mapped_source_id": src.get("id"),
                "mapped_source_name": src.get("longName"),
                "mapped_source_short": src.get("shortName"),
                "external_id": src.get("compoundId"),
                "external_url": src.get("url") if src.get("baseIDURLAvailable") else "",
                "is_core_join_source":
                    (src.get("shortName") or "").lower() in CORE_CHEM_SOURCES,
                "n_sources_for_substance": len(srcs),
                "source_db": "UniChem (EMBL-EBI) API v1",
                "source_url": "https://www.ebi.ac.uk/unichem/api/v1/compounds "
                              "(POST type=inchikey compound=%s)" % ik,
                "retrieved_date": TODAY,
                "limitation": LIM_UNICHEM,
            })
        print("  %3d/%d %-28s -> %2d sources" % (n, len(subs), s["substance"][:28], len(srcs)))
        flush_cache()
    return out, inchi_by_sub


# --------------------------------------------------- 2) Expression Atlas

def gxa_tissue_map(acc):
    """assay group id -> (조직 라벨, UBERON, 반복수). 실험 메타데이터를 먼저 읽는다 (w6-1 15쪽)."""
    txt, st = http(GXA_JSON % acc, key="gxa_meta:%s" % acc, timeout=300,
                   headers={"User-Agent": EBI_UA})
    if st != 200:
        gap("Expression Atlas", "experiment_metadata", "request_failed",
            "%s HTTP %s" % (acc, st))
        return None, None
    try:
        js = json.loads(txt)
    except Exception as e:
        # 잘린 응답은 캐시에서 지워 다음 실행이 다시 받게 한다.
        cache.pop("gxa_meta:%s" % acc, None)
        gap("Expression Atlas", "experiment_metadata", "unparsable_response",
            "%s %s" % (acc, e))
        return None, None
    tmap = {}
    for h in js.get("columnHeaders", []):
        tmap[h.get("assayGroupId")] = {
            "tissue": h.get("factorValue") or "",
            "ontology": h.get("factorValueOntologyTermId") or "",
            "replicates": (h.get("assayGroupSummary") or {}).get("replicates", ""),
        }
    exp = js.get("experiment") or {}
    meta = {"accession": exp.get("accession") or acc,
            "type": exp.get("type") or "",
            "description": (exp.get("description") or "")[:200],
            "species": exp.get("species") or ""}
    return tmap, meta


def gxa_filtered_matrix(acc, symbols):
    """
    실험 전체 TPM 행렬을 한 번만 받아 우리 유전자 행만 남긴다.
    강의 w6-1 의 "1 DOWNLOAD TPM -> 2 FILTER GENES" 를 그대로 한다.
    걸러낸 행만 캐시하므로 두 번째 실행은 네트워크를 쓰지 않는다.

    캐시가 유전자 집합에 묶여 있다는 점이 중요하다. 살충제축 유전자 파일이
    나중에 생기면 질의할 기호가 늘어나는데, 예전 캐시를 그대로 쓰면 새 유전자가
    조용히 빠진다. 기호 집합의 지문을 첫 줄에 적어 두고, 달라지면 다시 받는다.
    """
    fp = "#symbols=%d:%s" % (len(symbols),
                             hashlib.sha1(
                                 "\t".join(sorted(symbols)).encode("utf-8")).hexdigest())
    cpath = os.path.join(DATA, "_cache_layer50_ea_%s.tsv" % acc)
    if os.path.exists(cpath):
        with open(cpath, encoding="utf-8") as f:
            lines = [l.rstrip("\n") for l in f if l.strip()]
        if lines and lines[0] == fp:
            return [l.split("\t") for l in lines[1:]], True
        print("  %s: 유전자 집합이 바뀌어 캐시를 버리고 다시 받는다" % acc)

    url = GXA_FTP % (acc, acc)
    req = urllib.request.Request(url, headers={"User-Agent": EBI_UA})
    kept, header = [], None
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            for raw in io.TextIOWrapper(r, encoding="utf-8", errors="replace"):
                line = raw.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if header is None:
                    header = parts
                    kept.append(parts)
                    continue
                if len(parts) > 1 and parts[1].strip().upper() in symbols:
                    kept.append(parts)
    except urllib.error.HTTPError as e:
        gap("Expression Atlas", "download_tpm_matrix",
            "access_blocked" if e.code in (403, 429) else "request_failed",
            "%s HTTP %d" % (acc, e.code))
        return None, False
    except Exception as e:
        gap("Expression Atlas", "download_tpm_matrix", "request_failed",
            "%s %s" % (acc, e))
        return None, False

    if header is None:
        gap("Expression Atlas", "download_tpm_matrix", "empty_matrix", acc)
        return None, False
    with open(cpath, "w", encoding="utf-8", newline="") as f:
        f.write(fp + "\n")
        for row in kept:
            f.write("\t".join(row) + "\n")
    return kept, False


def parse_quartiles(cell):
    """Atlas 는 'min,q1,median,q3,max' 로 적는다. 중앙값과 원문을 둘 다 남긴다."""
    cell = (cell or "").strip()
    if not cell:
        return None, ""
    parts = [p.strip() for p in cell.split(",") if p.strip() != ""]
    if not parts:
        return None, cell
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None, cell
    med = nums[len(nums) // 2] if len(nums) % 2 else nums[len(nums) // 2 - 1]
    if len(nums) == 5:
        med = nums[2]
    return med, cell


def run_expression_atlas(gene_arms):
    print("\n[2/3] Expression Atlas - baseline 조직 발현 (%d 유전자, 실험 %d개)"
          % (len(gene_arms), len(EXPERIMENTS)))
    symbols = set(gene_arms)
    out = []
    for acc in EXPERIMENTS:
        tmap, meta = gxa_tissue_map(acc)
        if not tmap:
            continue
        mat, cached = gxa_filtered_matrix(acc, symbols)
        if not mat or len(mat) < 2:
            if mat is not None:
                gap("Expression Atlas", "filter_genes", "no_gene_matched",
                    "%s: none of our %d symbols appear in the matrix" % (acc, len(symbols)))
            continue
        header = mat[0]
        n_before = len(out)
        for row in mat[1:]:
            ens = row[0].strip()
            sym = row[1].strip().upper()
            for j in range(2, min(len(row), len(header))):
                gid = header[j].strip()
                t = tmap.get(gid)
                if not t:
                    continue
                med, raw = parse_quartiles(row[j])
                if med is None:
                    continue           # 값이 없는 칸은 없는 채로 둔다 (w6-1 17쪽)
                tissue = t["tissue"]
                out.append({
                    "gene_symbol": sym,
                    "gene_arm": gene_arms.get(sym, "unknown"),
                    "ensembl_gene_id": ens,
                    "experiment_accession": meta["accession"],
                    "experiment_type": meta["type"],
                    "experiment_description": meta["description"],
                    "assay_group_id": gid,
                    "tissue": tissue,
                    "tissue_ontology_id": t["ontology"],
                    "n_replicates": t["replicates"],
                    "expression_unit": "TPM",
                    "value_median_tpm": med,
                    "value_quartiles_raw": raw,
                    "is_nervous_tissue": is_nervous(tissue),
                    "source_db": "Expression Atlas (EMBL-EBI), baseline RNA-seq",
                    "source_url": GXA_PAGE % meta["accession"],
                    "retrieved_date": TODAY,
                    "limitation": LIM_EA,
                })
        n_nerve = sum(1 for r in out[n_before:] if r["is_nervous_tissue"])
        print("  %-12s %2d조직 / 유전자행 %4d -> %6d행 (신경조직 %d행)%s"
              % (acc, len(tmap), len(mat) - 1, len(out) - n_before, n_nerve,
                 " [cache]" if cached else ""))
        flush_cache()

    # Atlas 세 실험 어디에도 행이 없는 유전자. 조용히 빠뜨리지 않는다.
    got = {r["gene_symbol"] for r in out}
    absent = sorted(symbols - got)
    if absent:
        gap("Expression Atlas", "filter_genes", "gene_absent_from_all_experiments",
            "%d of %d genes have no row in any of %s. Usually the symbol is a "
            "pseudogene, a withdrawn symbol or an identifier the Atlas matrices "
            "do not carry. Examples: %s"
            % (len(absent), len(symbols), "/".join(EXPERIMENTS), ", ".join(absent[:20])))
    return out


# --------------------------------------------------------- 3) BindingDB

AFF_RE = re.compile(r"^\s*([<>~=]*)\s*([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\s*$")


def parse_affinity(v):
    m = AFF_RE.match(str(v or ""))
    if not m:
        return "", None
    rel = m.group(1) or "="
    try:
        return rel, float(m.group(2))
    except ValueError:
        return rel, None


def smiles_for(sub, inchi_by_sub):
    """물질의 SMILES. 파일에 없으면 UniChem 이 돌려준 표준 InChI 에서 만든다."""
    if sub["smiles"]:
        return sub["smiles"], "input_file"
    inchi = inchi_by_sub.get(sub["substance"])
    if not inchi:
        return "", ""
    try:
        from rdkit import Chem
        from rdkit import RDLogger
        RDLogger.DisableLog("rdApp.*")
        m = Chem.MolFromInchi(inchi)
        if m is None:
            return "", ""
        return Chem.MolToSmiles(m), "unichem_inchi_via_rdkit"
    except Exception:
        return "", ""


def run_bindingdb(subs, proteins, inchi_by_sub):
    """
    두 방향으로 묻는다.
      by_compound : 물질 구조 -> 표적.  물질 중심이라 직접적이지만 BindingDB 가
                    문헌 식별자를 돌려주지 않는다.
      by_target   : 우리 표적(UniProt) -> 리간드 전부. 문헌(PMID/DOI)이 붙는다.
                    여기서 '우리 물질' 만 남기려면 신원 일치가 필요하므로
                    리간드 SMILES 를 InChIKey 로 바꿔 우리 InChIKey 와 맞춘다.
                    exact = 27자리 전부 일치, skeleton = 앞 14자리(골격)만 일치.
                    skeleton 일치는 염/입체가 다른 기록일 수 있으므로 등급을 남긴다.
    """
    print("\n[3/3] BindingDB - 측정된 결합친화도")
    out = []
    try:
        from rdkit import Chem
        from rdkit import RDLogger
        RDLogger.DisableLog("rdApp.*")
    except Exception as e:
        Chem = None
        gap("BindingDB", "identity_match", "rdkit_unavailable", str(e))

    # 우리 물질의 InChIKey 색인
    exact_ix, skel_ix = {}, {}
    for s in subs:
        ik = (s["inchikey"] or "").upper()
        if not ik:
            continue
        exact_ix[ik] = s
        skel_ix.setdefault(ik.split("-")[0], s)

    # --- by_compound ---------------------------------------------------
    n_ok = 0
    for s in subs:
        smi, smi_src = smiles_for(s, inchi_by_sub)
        if not smi:
            gap("BindingDB", "by_compound", "no_structure_for_query",
                "%s: no SMILES in the input file and no UniChem InChI to build one"
                % s["substance"])
            continue
        url = BDB_BY_COMPOUND + "?" + urllib.parse.urlencode(
            {"smiles": smi, "cutoff": "0.95"})
        txt, st = http(url, key="bdbc:%s" % (s["inchikey"] or smi), timeout=240)
        if st in (403, 429):
            gap("BindingDB", "by_compound", "access_blocked",
                "%s HTTP %d" % (s["substance"], st))
            continue
        if st != 200:
            gap("BindingDB", "by_compound", "request_failed",
                "%s HTTP %s" % (s["substance"], st))
            continue
        try:
            js = json.loads(txt)
        except Exception:
            gap("BindingDB", "by_compound", "unparsable_response", s["substance"])
            continue
        body = js.get("getLindsByUniprotResponse") or {}
        rows = body.get("bdb.affinities") or []
        if not rows:
            gap("BindingDB", "by_compound", "no_record_returned",
                "%s (structure search at 0.95 similarity returned 0 hits)" % s["substance"])
            continue
        for a in rows:
            rel, val = parse_affinity(a.get("bdb.affinity"))
            out.append({
                "substance": s["substance"], "arm": s["arm"], "role": s["role"],
                "substance_inchikey": s["inchikey"],
                "query_mode": "by_compound",
                "query_key": "SMILES (%s)" % (smi_src or "input_file"),
                "bindingdb_monomer_id": a.get("bdb.monomerid"),
                "target_name": a.get("bdb.target"),
                "target_uniprot": "", "target_gene_symbol": "", "target_arm": "",
                "target_species": a.get("bdb.species"),
                "measure": a.get("bdb.affinity_type"),
                "relation": rel, "value": val, "unit": "nM",
                "value_as_deposited": a.get("bdb.affinity"),
                "assay_or_article_id": "",
                "assay_or_article_id_note":
                    "BindingDB getTargetByCompound does not return the article or "
                    "assay identifier; the ligand id is the only record pointer here",
                "identity_match_level": "structure_query_0.95",
                "ligand_smiles": a.get("bdb.smiles"),
                "source_db": "BindingDB REST (getTargetByCompound)",
                "source_url": "https://bindingdb.org/rest/getTargetByCompound?smiles=...",
                "retrieved_date": TODAY, "limitation": LIM_BDB,
            })
        n_ok += 1
        print("  by_compound %-28s %3d rows" % (s["substance"][:28], len(rows)))
        flush_cache()
    print("  by_compound: 물질 %d/%d 에서 기록 있음" % (n_ok, len(subs)))

    # --- by_target -----------------------------------------------------
    ik_of_smiles = {}

    def ikey(smi):
        if Chem is None or not smi:
            return ""
        if smi in ik_of_smiles:
            return ik_of_smiles[smi]
        try:
            m = Chem.MolFromSmiles(smi)
            k = Chem.MolToInchiKey(m) if m is not None else ""
        except Exception:
            k = ""
        ik_of_smiles[smi] = k
        return k

    for p in proteins:
        ck = "bdbt:%s" % p["accession"]
        if ck in cache:
            matched = cache[ck]["matched"]
            n_rows = cache[ck]["n_rows"]
            cached = True
            if n_rows == 0:
                # 캐시에서 읽어도 "빈 결과" 는 똑같이 gap 으로 남겨야
                # 처음 실행과 다시 실행의 gap 파일이 같아진다 (재현성).
                gap("BindingDB", "by_target", "no_record_returned",
                    "%s (%s): BindingDB holds no affinity at or below 10000 nM"
                    % (p["symbol"], p["accession"]))
        else:
            cached = False
            txt, st = http(BDB_BY_TARGET % (p["accession"], 10000), timeout=600)
            if st in (403, 429):
                gap("BindingDB", "by_target", "access_blocked",
                    "%s (%s) HTTP %d" % (p["symbol"], p["accession"], st))
                continue
            if st != 200:
                gap("BindingDB", "by_target", "request_failed",
                    "%s (%s) HTTP %s" % (p["symbol"], p["accession"], st))
                continue
            try:
                js = json.loads(txt)
            except Exception:
                gap("BindingDB", "by_target", "unparsable_response",
                    "%s (%s)" % (p["symbol"], p["accession"]))
                continue
            rows = (js.get("getLindsByUniprotsResponse") or {}).get("affinities") or []
            n_rows = len(rows)
            if not rows:
                gap("BindingDB", "by_target", "no_record_returned",
                    "%s (%s): BindingDB holds no affinity at or below 10000 nM"
                    % (p["symbol"], p["accession"]))
                cache[ck] = {"n_rows": 0, "matched": []}
                flush_cache()
                continue
            matched = []
            for a in rows:
                k = ikey(a.get("smile"))
                if not k:
                    continue
                s = exact_ix.get(k)
                lvl = "inchikey_exact"
                if s is None:
                    s = skel_ix.get(k.split("-")[0])
                    lvl = "inchikey_skeleton"
                if s is None:
                    continue
                matched.append({"substance": s["substance"], "level": lvl,
                                "ligand_inchikey": k, "row": a})
            cache[ck] = {"n_rows": n_rows, "matched": matched}
            flush_cache()

        for m in matched:
            s = next((x for x in subs if x["substance"] == m["substance"]), None)
            a = m["row"]
            rel, val = parse_affinity(a.get("affinity"))
            pmid = (a.get("pmid") or "").strip()
            doi = (a.get("doi") or "").strip()
            art = ("PMID:%s" % pmid) if pmid else (("DOI:%s" % doi) if doi else "")
            out.append({
                "substance": m["substance"],
                "arm": s["arm"] if s else "", "role": s["role"] if s else "",
                "substance_inchikey": s["inchikey"] if s else "",
                "query_mode": "by_target",
                "query_key": "UniProt %s" % p["accession"],
                "bindingdb_monomer_id": a.get("monomerid"),
                "target_name": a.get("query") or p["protein_name"],
                "target_uniprot": p["accession"],
                "target_gene_symbol": p["symbol"],
                "target_arm": p["arm"],
                "target_species": "",
                "measure": a.get("affinity_type"),
                "relation": rel, "value": val, "unit": "nM",
                "value_as_deposited": a.get("affinity"),
                "assay_or_article_id": art,
                "assay_or_article_id_note":
                    "" if art else "no PMID or DOI recorded on this BindingDB row",
                "identity_match_level": m["level"],
                "ligand_smiles": a.get("smile"),
                "source_db": "BindingDB REST (getLigandsByUniprots, cutoff 10000 nM)",
                "source_url": BDB_PAGE % p["accession"],
                "retrieved_date": TODAY, "limitation": LIM_BDB,
            })
        if matched or not cached:
            print("  by_target  %-8s %-7s rows=%-6d our-substance rows=%d%s"
                  % (p["symbol"][:8], p["accession"], n_rows, len(matched),
                     " [cache]" if cached else ""))
    return out


# ------------------------------------------------------------------ 쓰기

def write_csv(path, rows, cols=None):
    if not rows:
        return 0
    if cols is None:
        cols = []
        for r in rows:
            for k in r:
                if k not in cols:
                    cols.append(k)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    t0 = time.time()
    gene_arms = load_genes()
    subs = load_substances()
    proteins = load_human_proteins(gene_arms)
    print("유전자 %d개 (약물축 %d, 살충제축 %d, 공유 %d) / 물질 %d종 / 사람 단백질 %d개"
          % (len(gene_arms),
             sum(1 for v in gene_arms.values() if v in ("drug", "both")),
             sum(1 for v in gene_arms.values() if v in ("insecticide", "both")),
             sum(1 for v in gene_arms.values() if v == "both"),
             len(subs), len(proteins)))

    uc, inchi_by_sub = run_unichem(subs)
    ea = run_expression_atlas(gene_arms)
    bd = run_bindingdb(subs, proteins, inchi_by_sub)

    n1 = write_csv(os.path.join(DATA, "50_expression_atlas.csv"), ea)
    n2 = write_csv(os.path.join(DATA, "50_bindingdb_affinity.csv"), bd)
    n3 = write_csv(os.path.join(DATA, "50_unichem_mapping.csv"), uc)
    for name, n, src in (("50_expression_atlas.csv", n1, "Expression Atlas"),
                         ("50_bindingdb_affinity.csv", n2, "BindingDB"),
                         ("50_unichem_mapping.csv", n3, "UniChem")):
        if n == 0:
            gap(src, "write_output", "no_rows_to_write", name)
    write_csv(os.path.join(DATA, "50_lecture_db_gaps.csv"), GAPS,
              ["source", "step", "reason", "detail", "retrieved_date"])
    flush_cache()

    print("\n== 결과 ==")
    print("50_expression_atlas.csv    %6d행" % n1)
    print("50_bindingdb_affinity.csv  %6d행" % n2)
    print("50_unichem_mapping.csv     %6d행" % n3)
    print("50_lecture_db_gaps.csv     %6d행" % len(GAPS))
    print("소요 %.1f분" % ((time.time() - t0) / 60.0))


if __name__ == "__main__":
    main()
