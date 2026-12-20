# -*- coding: utf-8 -*-
"""§2d 의 충실한 초안 시험을 다시 세운다.

사실 문장과 가드를 **그대로** 싣고, 절마다 연결 문장 하나, 그림은 이미지
문법으로, 표는 캡션 줄로 꽂는다. 산문을 거의 안 넣으므로 여기서 나오는
치명 지적은 전부 스킬이나 검사기 쪽 결함이다.
"""
import io, json, os, re, sys, importlib.util
sys.stdout.reconfigure(encoding='utf-8')

spec = importlib.util.spec_from_file_location("gen", "scripts/60_run_solar.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)

facts = json.load(open(os.path.join(g.INP, "facts.json"), encoding="utf-8"))["facts"]
figs = json.load(open(os.path.join(g.INP, "figure_manifest.json"), encoding="utf-8"))["figures"]
forb = json.load(open(os.path.join(g.INP, "forbidden_phrases.json"), encoding="utf-8"))
tabs = json.load(open(os.path.join(g.INP, "table_manifest.json"), encoding="utf-8"))["tables"]

TITLE = {"0": "Abstract", "1.1": "The two substance groups",
         "1.2": "Mixture toxicity, additivity and synergy",
         "1.3": "What this study adds", "2.1": "What each database was asked",
         "2.2": "How the sources were joined", "2.3": "What came back",
         "3.1": "The analysis pipeline", "3.2": "The null model",
         "4.1": "Reported co-occurrence", "4.2": "Where the two arms meet",
         "4.3": "The cytochrome bridge", "4.4": "The named combination",
         "4.5": "Measured neuroactivity", "4.6": "The cross-domain absence",
         "4.7": "Individual differences", "5": "Discussion", "6": "Conclusion"}

body = g.body_sections(facts)
own = {}
for f in facts:
    s = str(f.get("section", ""))
    if s in ("", "superseded"):
        continue
    own.setdefault(s, []).append(f)

# 가드가 자기를 다른 절로 보내는 경우: 그 절에도 한 번 싣는다. **한 번만** 싣는다
# - 예전 시험 도구가 들어오는 가드를 두 번 써서 major 를 하나 만들었다.
inbound = {}
for f in facts:
    gtext = f.get("guard") or ""
    s = str(f.get("section", ""))
    for m in re.finditer(r"\bsection\s+(\d+(?:\.\d+)?)|\u00a7\s*(\d+(?:\.\d+)?)", gtext):
        tgt = m.group(1) or m.group(2)
        if tgt != s and tgt in body:
            inbound.setdefault(tgt, set()).add(f["id"])

out = ["# Shared Neurotoxicity Targets Between Scheduled CNS Depressants and "
       "Household Insecticide Ingredients", ""]
abstract_done = False
for sec in ["0"] + body + ["6"]:
    if sec in ("0", "6") and sec in own:
        pass
    out.append("## %s %s" % (sec, TITLE.get(sec, "Section %s" % sec)))
    out.append("")
    if sec == "0":
        out.append("This study asks whether scheduled CNS depressants and household "
                   "insecticide ingredients converge on the same genes, proteins "
                   "and pathways, and what the measured record settles. No "
                   "measurement exists on the cross axis.")
        out.append("")
        continue
    said = set()
    for f in own.get(sec, []):
        out.append(f["sentence"])
        if f.get("guard"):
            out.append(f["guard"])
        out.append("")
        said.add(f["id"])
    for fid in sorted(inbound.get(sec, ())):
        if fid in said:
            continue
        gf = next(x for x in facts if x["id"] == fid)
        out.append(gf["guard"])
        out.append("")
    for fg in figs:
        if str(fg.get("section")) == sec:
            out.append("![%s: %s](%s)" % (fg["number"], fg["title"], fg["file"]))
            out.append("")
            out.append("%s. %s." % (fg["number"], fg["title"].rstrip(".")))
            out.append("The figure is read in the sentences above (%s)." % fg["number"])
            out.append("")
    for tb in tabs:
        if str(tb.get("section")) == sec:
            out.append("**%s: %s**" % (tb["number"], tb["title"]))
            out.append("")
            out.append("%s gives the rows this section reads." % tb["number"])
            out.append("")

md_body = "\n".join(out).rstrip() + "\n"
md = md_body + "\n\n" + g.references_block(md_body)
io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "faithful_draft.md"), "w", encoding="utf-8").write(md)

issues, words = g.check(md, facts, figs, forb, g.table_numbers(), tabs)
caps = g.section_caps(facts, figs, tabs)
print("faithful draft: %d words / budget %d / %d issues (critical %d, major %d, minor %d)"
      % (words, sum(caps.values()), len(issues),
         sum(1 for i in issues if i["severity"] == "critical"),
         sum(1 for i in issues if i["severity"] == "major"),
         sum(1 for i in issues if i["severity"] == "minor")))
for i in issues:
    print("  [%-8s] %s: %s" % (i["severity"], i["check"], i["detail"][:220]))
