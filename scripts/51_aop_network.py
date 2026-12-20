# -*- coding: utf-8 -*-
"""AOP network 를 만들고 그 위에 두 노출군의 물질을 올린다.

강의자료 w14-1 의 ⑦쪽이 가리킨 다음 단계가 이것이다.
  "여러 AOP가 공유 사건(KE)으로 결합된 구조를 AOP network라고 부른다."
  "다음 단계: network 위에 물질을 올려 공통 노드 연결 수를 센다."

그리고 ⑩쪽이 상호작용의 판단 기준을 못박는다.
  "네트워크에서 공통 노드에 많이 연결되는 물질 조합일수록 상호작용이 높다고 본다."

29 는 AOP 173개와 주요 사건 857개를 받아 놓았지만 **AOP 사이의 연결은 만들지
않았다**. 즉 network 가 없었다. 이 파일이 그것을 만든다.

세 단계

  1. AOP network
     같은 주요 사건(KE)을 수록한 AOP 를 선으로 잇는다. 강의자료대로 이 선은
     **방향이 없다**. 같은 사건을 수록한다는 뜻일 뿐, 한 AOP 가 다른 AOP 를
     일으킨다는 뜻이 아니다.

  2. 물질을 network 위에 올린다
     물질이 AOP 에 닿는 경로를 두 가지로 **나누어** 기록한다. 섞으면 안 된다.
     강의자료 ⑧쪽의 실선/점선 구분이 그대로 이것이다.

       observed (실선)  AOP-Wiki 가 그 물질을 그 AOP 의 스트레서로 수록했다.
                        DB 가 기록한 연결이다.
       inferred (점선)  그 물질이 닿는 유전자가 그 AOP 의 주요 사건 제목에
                        이름으로 등장한다. **분석자가 제안한 해석 연결**이고,
                        AOP-Wiki 가 그렇게 말한 것이 아니다.

     점선은 문자열 일치로 만든다. 그래서 틀릴 수 있다. 무엇과 무엇이 일치했는지
     `matched_text` 에 그대로 남겨 채점자가 한 행씩 열어 볼 수 있게 한다.

  3. 공통 노드 연결 수
     물질 쌍마다 **공유 주요 사건(KE)** 과 **공유 AOP** 를 센다. 강의자료가 말한
     '공통 노드'가 이것이다. 교차 쌍(의약품 x 살충제)을 따로 떼어 보고한다.

왜 이 계산이 FAERS 와 다른 것을 말하는가
  FAERS 는 사람에게서 함께 보고되었는가를 센다. 살충제는 의약품 자발보고망에
  거의 올라오지 않으므로 그 격자에 두 노출군을 같이 올릴 수 없다. AOP network 는
  **사건 수준**에서 둘을 만나게 한다. 둘은 서로를 대신하지 못하고, 서로를
  검증하지도 않는다. 다른 질문에 답하는 다른 자료다.

한계 (결과 파일에 같이 적는다)
  * 공유 KE 는 두 AOP 가 같은 사건을 수록한다는 뜻이고, 두 물질이 그 사건을
    실제로 일으킨다는 뜻이 아니다.
  * 점선 연결은 제목 문자열 일치다. 같은 이름의 다른 것을 잡을 수 있다.
  * AOP-Wiki 의 AOP 는 개발 단계가 제각각이다. 승인된 것과 개발 중인 것을
    같은 무게로 세면 안 되므로 상태를 같이 적는다.
  * 스트레서 목록은 큐레이터가 적은 만큼만 있다. 어떤 물질이 없다는 것은
    그 물질이 그 경로로 작용하지 않는다는 뜻이 아니라 **수록되지 않았다**는 뜻이다.

입력  data/29_aopwiki_aops.csv           AOP 173개 (상태, 신경 여부, 스트레서)
      data/29_aopwiki_key_events.csv     주요 사건 857개
      data/48_aopwiki_neuro_events.csv   48 이 뽑은 사건별 유전자 (있으면 우선)
      data/04_drug_gene_nodes.csv        의약품 arm 유전자
      data/45_insecticide_gene_nodes.csv 살충제 arm 유전자

출력  data/51_aop_network_edges.csv      공유 KE 로 이어진 AOP 쌍
      data/51_aop_substance_links.csv    물질 -> AOP 연결 (observed / inferred)
      data/51_shared_node_pairs.csv      물질 쌍별 공통 노드 수
      data/51_aop_network_gaps.csv       비었던 입력과 그 이유
"""
import itertools
import os
import re
import sys
import time

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

LIMIT_EDGE = (
    "An edge means two AOPs record the same key event. It is undirected and carries "
    "no claim that one AOP causes the other, and none that any substance triggers "
    "the shared event."
)
LIMIT_LINK = (
    "observed links are stressors AOP-Wiki itself records. inferred links are "
    "proposed by this analysis from a gene symbol appearing in a key event title, "
    "matched as text; the matched string is kept so each row can be checked. "
    "Absence of a substance is absence from the curation, not evidence it does not "
    "act through the pathway."
)
LIMIT_PAIR = (
    "Shared node counts follow the course rule that substances connected to more "
    "shared nodes are treated as higher-interaction candidates. The count is a "
    "screening quantity over curated pathway records, not a measured interaction."
)

GAPS = []


def gap(step, reason, detail=""):
    GAPS.append({"step": step, "reason": reason, "detail": detail,
                 "retrieved_date": TODAY})
    print("  [gap] %s: %s %s" % (step, reason, detail))


def read(fname, required=True):
    fp = os.path.join(DATA, fname)
    if not os.path.exists(fp):
        gap(fname, "input_missing", "이 파일을 만드는 단계가 아직 돌지 않았다")
        return pd.DataFrame()
    df = pd.read_csv(fp, encoding="utf-8-sig", low_memory=False)
    print("  %-38s %6d행" % (fname, len(df)))
    return df


# ───────────────────────────────────────────────────────────────────
# 1. AOP network: 같은 KE 를 수록한 AOP 를 잇는다
# ───────────────────────────────────────────────────────────────────
def build_network(ke, aops):
    if ke.empty:
        gap("network", "no_key_events", "주요 사건 파일이 비어 network 를 만들 수 없다")
        return pd.DataFrame()

    meta = {}
    if not aops.empty:
        for _, r in aops.iterrows():
            meta[r["aop_id"]] = {
                "title": r.get("title", ""),
                "status": r.get("status", ""),
                "is_nervous_system": r.get("is_nervous_system", ""),
            }

    rows = []
    for kid, grp in ke.groupby("key_event_id"):
        ids = sorted(set(grp["aop_id"]))
        if len(ids) < 2:
            continue                      # 공유되지 않은 사건은 network 에 선을 만들지 않는다
        title = grp["key_event_title"].iloc[0]
        nervous = bool(grp["is_nervous_system"].any())
        for a, b in itertools.combinations(ids, 2):
            rows.append({
                "aop_a": a, "aop_b": b,
                "aop_a_title": meta.get(a, {}).get("title", ""),
                "aop_b_title": meta.get(b, {}).get("title", ""),
                "aop_a_status": meta.get(a, {}).get("status", ""),
                "aop_b_status": meta.get(b, {}).get("status", ""),
                "shared_key_event_id": kid,
                "shared_key_event_title": title,
                "shared_event_is_nervous_system": nervous,
                "edge_direction": "undirected",
                "source_db": "AOP-Wiki XML distribution",
                "source_url": "https://aopwiki.org/events/%s" % kid,
                "retrieved_date": TODAY,
                "limitation": LIMIT_EDGE,
            })
    if not rows:
        gap("network", "no_shared_key_event",
            "두 AOP 가 함께 수록한 주요 사건이 없었다")
    return pd.DataFrame(rows)


# ───────────────────────────────────────────────────────────────────
# 2. 물질을 network 위에 올린다
# ───────────────────────────────────────────────────────────────────
def substance_links(aops, ke, nodes, neuro_events):
    links = []

    # (가) observed: AOP-Wiki 가 수록한 스트레서
    if not aops.empty and "our_substances_as_stressor" in aops.columns:
        n_obs = 0
        for _, r in aops.iterrows():
            s = str(r.get("our_substances_as_stressor", "") or "").strip()
            if not s or s.lower() == "nan":
                continue
            for name in re.split(r"[;,|]", s):
                name = name.strip()
                if not name:
                    continue
                n_obs += 1
                links.append({
                    "substance": name, "arm": "unassigned",
                    "aop_id": r["aop_id"], "aop_title": r.get("title", ""),
                    "aop_status": r.get("status", ""),
                    "link_type": "observed", "link_style": "solid",
                    "via": "aopwiki_stressor", "matched_text": name,
                    "key_event_id": "", "key_event_title": "",
                    "source_db": "AOP-Wiki XML distribution",
                    "source_url": "https://aopwiki.org/aops/%s" % r["aop_id"],
                    "retrieved_date": TODAY, "limitation": LIMIT_LINK,
                })
        if n_obs == 0:
            gap("observed_links", "no_stressor_match",
                "우리 물질이 AOP-Wiki 스트레서로 수록된 경우가 없었다")

    # (나) inferred: 물질이 닿는 유전자가 주요 사건 제목에 이름으로 나온다
    if nodes.empty:
        gap("inferred_links", "no_gene_nodes", "유전자 노드가 없어 점선을 만들 수 없다")
        return pd.DataFrame(links)

    # 48 이 사건별 단백질을 뽑아 두었으면 그것을 먼저 쓴다.
    # AOP-Wiki 는 유전자 기호가 아니라 **Protein Ontology 의 단백질 이름**으로
    # 적는다("acetylcholinesterase"). 우리 노드표는 기호로 되어 있다. 둘을 잇는
    # 다리는 NCBI Gene 의 description 이고, 그것은 04e 가 이미 받아 두었다.
    # 이름이 같다는 것만으로 잇는 것이므로 이 역시 점선이다.
    ev_gene = pd.DataFrame()
    if not neuro_events.empty:
        kcol = next((c for c in ("key_event_id", "event_id")
                     if c in neuro_events.columns), None)
        gcol = next((c for c in ("gene_symbol", "gene", "symbol")
                     if c in neuro_events.columns), None)
        pcol = next((c for c in ("named_gene_or_protein", "protein_name")
                     if c in neuro_events.columns), None)
        if kcol and gcol:
            ev_gene = neuro_events[[kcol, gcol]].dropna().rename(
                columns={kcol: "key_event_id", gcol: "gene_symbol"})
            ev_gene["gene_symbol"] = ev_gene.gene_symbol.astype(str).str.upper()
        elif kcol and pcol:
            desc2sym = {}
            sp = read("04e_gene_species.csv", required=False)
            if not sp.empty and "description" in sp.columns:
                for _, r in sp.iterrows():
                    d = str(r.get("description", "")).strip().lower()
                    if d and d != "nan":
                        desc2sym.setdefault(d, str(r.get("symbol", "")).upper())
            if desc2sym:
                ev = neuro_events[[kcol, pcol]].dropna().copy()
                # "cathepsin L1 (human)" 처럼 종이 괄호로 붙는다. 떼고 맞춘다.
                ev["_n"] = (ev[pcol].astype(str)
                            .str.replace(r"\s*\([^)]*\)\s*$", "", regex=True)
                            .str.strip().str.lower())
                ev["gene_symbol"] = ev["_n"].map(desc2sym)
                hit = ev[ev.gene_symbol.notna()]
                if not hit.empty:
                    ev_gene = hit.rename(columns={kcol: "key_event_id"})[
                        ["key_event_id", "gene_symbol"]]
                    print("  AOP 단백질 이름 -> NCBI description 일치 %d행" % len(ev_gene))
                else:
                    gap("inferred_links", "protein_name_no_match",
                        "AOP 가 적은 단백질 이름이 NCBI description 과 하나도 "
                        "맞지 않아 제목 문자열 일치로 되돌린다")
            else:
                gap("inferred_links", "no_gene_description",
                    "04e 에 description 이 없어 단백질 이름을 기호로 옮기지 못했다")
        else:
            gap("inferred_links", "neuro_events_schema",
                "48 파일에 사건id/유전자 열이 없어 제목 문자열 일치로 되돌린다")

    sub_gene = (nodes[["substance", "arm", "gene_symbol"]]
                .dropna().drop_duplicates())
    sub_gene["gene_symbol"] = sub_gene.gene_symbol.astype(str).str.upper()

    ke_small = ke[["aop_id", "key_event_id", "key_event_title"]].drop_duplicates()

    # 두 경로를 **둘 다** 쓴다. 하나만 쓰면 다른 하나가 찾은 연결이 통째로 사라진다.
    parts = []
    if not ev_gene.empty:
        m1 = ke_small.merge(ev_gene, on="key_event_id").merge(
            sub_gene, on="gene_symbol")
        if not m1.empty:
            m1 = m1.assign(via="key_event_protein_annotation",
                           matched_text=m1.gene_symbol)
            parts.append(m1)

    if True:
        # 제목에 유전자 기호가 **낱말로** 나올 때만 잡는다. 부분 문자열은 안 된다.
        # (AR 이 'ARREST' 안에서 잡히는 것 같은 사고를 막는다)
        syms = sorted(set(sub_gene.gene_symbol))
        syms = [s for s in syms if len(s) >= 3]   # 두 글자 기호는 오탐이 너무 많다
        if not syms:
            gap("inferred_links", "no_usable_symbols",
                "세 글자 이상 유전자 기호가 없어 제목 일치를 하지 않는다")
        else:
            pat = re.compile(r"\b(%s)\b" % "|".join(re.escape(s) for s in syms),
                             re.I)
            hits = []
            for _, r in ke_small.iterrows():
                for mt in pat.finditer(str(r.key_event_title)):
                    hits.append({"aop_id": r.aop_id,
                                 "key_event_id": r.key_event_id,
                                 "key_event_title": r.key_event_title,
                                 "gene_symbol": mt.group(1).upper(),
                                 "matched_text": mt.group(0)})
            if not hits:
                gap("inferred_links", "no_title_match",
                    "주요 사건 제목에서 유전자 기호를 찾지 못했다")
            else:
                m2 = pd.DataFrame(hits).merge(sub_gene, on="gene_symbol")
                if not m2.empty:
                    m2 = m2.assign(via="key_event_title_text_match")
                    parts.append(m2)

    if not parts:
        return pd.DataFrame(links)
    m = pd.concat(parts, ignore_index=True, sort=False).drop_duplicates(
        ["substance", "aop_id", "key_event_id", "gene_symbol", "via"])

    meta = {r["aop_id"]: r for _, r in aops.iterrows()} if not aops.empty else {}
    for _, r in m.iterrows():
        a = meta.get(r.aop_id, {})
        links.append({
            "substance": r.substance, "arm": r.arm,
            "aop_id": r.aop_id,
            "aop_title": a.get("title", "") if hasattr(a, "get") else "",
            "aop_status": a.get("status", "") if hasattr(a, "get") else "",
            "link_type": "inferred", "link_style": "dashed", "via": r.via,
            "matched_text": r.get("matched_text", r.gene_symbol),
            "key_event_id": r.key_event_id,
            "key_event_title": r.key_event_title,
            "source_db": "AOP-Wiki XML + gene nodes (link proposed by this analysis)",
            "source_url": "https://aopwiki.org/events/%s" % r.key_event_id,
            "retrieved_date": TODAY, "limitation": LIMIT_LINK,
        })
    return pd.DataFrame(links)


# ───────────────────────────────────────────────────────────────────
# 3. 공통 노드 연결 수
# ───────────────────────────────────────────────────────────────────
def shared_nodes(links):
    if links.empty:
        gap("shared_nodes", "no_links", "물질-AOP 연결이 없어 쌍을 셀 수 없다")
        return pd.DataFrame()

    arm_of = (links[links.arm != "unassigned"]
              .drop_duplicates("substance").set_index("substance").arm.to_dict())

    ke_of, aop_of = {}, {}
    for s, g in links.groupby("substance"):
        ke_of[s] = set(x for x in g.key_event_id if str(x).strip())
        aop_of[s] = set(g.aop_id)

    subs = sorted(ke_of)
    rows = []
    for a, b in itertools.combinations(subs, 2):
        ske, sao = ke_of[a] & ke_of[b], aop_of[a] & aop_of[b]
        if not (ske or sao):
            continue
        aa, ab = arm_of.get(a, "unassigned"), arm_of.get(b, "unassigned")
        rows.append({
            "substance_a": a, "substance_b": b, "arm_a": aa, "arm_b": ab,
            "pair_type": ("cross_domain"
                          if {aa, ab} == {"drug", "insecticide"}
                          else "within_%s" % aa if aa == ab else "mixed_or_unknown"),
            "n_shared_key_events": len(ske),
            "n_shared_aops": len(sao),
            "shared_key_event_ids": ";".join(sorted(ske)),
            "shared_aop_ids": ";".join(sorted(sao)),
            "source_db": "derived from 51_aop_substance_links.csv",
            "retrieved_date": TODAY, "limitation": LIMIT_PAIR,
        })
    if not rows:
        gap("shared_nodes", "no_pair_shares_a_node",
            "노드를 공유하는 물질 쌍이 없었다")
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(
        ["n_shared_key_events", "n_shared_aops"], ascending=False)


# ───────────────────────────────────────────────────────────────────
def main():
    print("입력 읽기")
    aops = read("29_aopwiki_aops.csv")
    ke = read("29_aopwiki_key_events.csv")
    neuro_events = read("48_aopwiki_neuro_events.csv", required=False)

    drug = read("04_drug_gene_nodes.csv")
    ins = read("45_insecticide_gene_nodes.csv", required=False)
    frames = []
    if not drug.empty:
        d = drug.rename(columns={"drug": "substance"})[["substance", "gene_symbol"]]
        d = d.assign(arm="drug")
        frames.append(d)
    if not ins.empty:
        i = ins.rename(columns={"drug": "substance"})[["substance", "gene_symbol"]]
        i = i.assign(arm="insecticide")
        frames.append(i)
    nodes = (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame())

    print("\n1. AOP network (공유 주요 사건으로 AOP 를 잇는다)")
    edges = build_network(ke, aops)
    if not edges.empty:
        edges.to_csv(os.path.join(DATA, "51_aop_network_edges.csv"),
                     index=False, encoding="utf-8-sig")
        n_aop = len(set(edges.aop_a) | set(edges.aop_b))
        print("  선 %d개, 이어진 AOP %d개, 공유 사건 %d개 (신경 사건 %d개)"
              % (len(edges), n_aop, edges.shared_key_event_id.nunique(),
                 edges[edges.shared_event_is_nervous_system]
                 .shared_key_event_id.nunique()))
        top = (edges.groupby(["shared_key_event_id", "shared_key_event_title"])
                    .size().sort_values(ascending=False).head(5))
        for (kid, t), n in top.items():
            print("    %-52s 선 %d" % (str(t)[:52], n))

    print("\n2. 물질을 network 위에 올린다")
    links = substance_links(aops, ke, nodes, neuro_events)
    if not links.empty:
        links.to_csv(os.path.join(DATA, "51_aop_substance_links.csv"),
                     index=False, encoding="utf-8-sig")
        print("  연결 %d개 (실선 %d / 점선 %d), 물질 %d종, AOP %d개"
              % (len(links),
                 int((links.link_type == "observed").sum()),
                 int((links.link_type == "inferred").sum()),
                 links.substance.nunique(), links.aop_id.nunique()))

    print("\n3. 공통 노드 연결 수")
    pairs = shared_nodes(links)
    if not pairs.empty:
        pairs.to_csv(os.path.join(DATA, "51_shared_node_pairs.csv"),
                     index=False, encoding="utf-8-sig")
        print("  노드를 공유하는 쌍 %d개" % len(pairs))
        print(pairs.pair_type.value_counts().to_string())
        cx = pairs[pairs.pair_type == "cross_domain"]
        if not cx.empty:
            print("\n  교차 쌍 상위:")
            for _, r in cx.head(8).iterrows():
                print("    %-20s x %-22s 사건 %2d  AOP %2d"
                      % (r.substance_a[:20], r.substance_b[:22],
                         r.n_shared_key_events, r.n_shared_aops))
        else:
            gap("cross_domain", "none",
                "의약품 x 살충제 교차 쌍이 노드를 공유하지 않았다")

    pd.DataFrame(GAPS or [{"step": "", "reason": "", "detail": "",
                           "retrieved_date": TODAY}]).to_csv(
        os.path.join(DATA, "51_aop_network_gaps.csv"),
        index=False, encoding="utf-8-sig")
    print("\n빈 입력/빈 결과 %d건" % len(GAPS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
