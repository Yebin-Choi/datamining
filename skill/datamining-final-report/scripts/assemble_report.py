# -*- coding: utf-8 -*-
"""Build report.md from the per-section files in `sections/`.

Why this script exists. The report is written one section per response, and a
section has to be saved before the next one is written. Writing each section
into report.md directly destroys the report: a write replaces a file, so the
finished document ends up holding only the sections written last. That is not a
hypothetical - it happened on a real run, which ended with a report.md that held
nothing but the conclusion and the references.

So no response ever writes report.md. Each section is saved as its own file
under `sections/`, where a section cannot overwrite another one, and this script
puts them in order. Run it as often as you like: it reads the files and writes
report.md, and nothing it does depends on what happened in an earlier response.

    python scripts/assemble_report.py

It places a section by the heading written inside the file, not by the file's
name, and it takes the order from `reference/01_placement.md`. It inserts the
numbered parent headings, which carry no prose of their own. It tells you which
sections are still missing and refuses to pretend a gap is not there.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PLACEMENT = os.path.join(SKILL, "reference", "01_placement.md")
INPUTS = os.path.join(SKILL, "inputs")


def _written(d):
    """True when d holds a saved section, not just its readme."""
    if not os.path.isdir(d):
        return False
    for n in os.listdir(d):
        if n.lower().endswith(".md") and n.lower() != "readme.md":
            return True
    return False


def _pick_sections():
    """Find the sections folder wherever the writing actually happened.

    A shell command runs from the project root, so `sections/` there is what a
    model creates when it is told to save under `sections/`. The skill's own
    folder is the other place it can be. Take whichever holds sections; with
    neither, take the skill's, so a first run has somewhere to go.
    """
    for d in (os.path.join(os.getcwd(), "sections"), os.path.join(SKILL, "sections")):
        if _written(d):
            return d
    return os.path.join(SKILL, "sections")


SECTIONS = _pick_sections()
OUT = os.path.join(os.path.dirname(SECTIONS), "report.md")


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def heading_tree():
    """The report's headings, in order, from the placement file's own tree."""
    block = read(PLACEMENT).split("```")[1]
    out = []
    for line in block.split("\n"):
        m = re.match(r"^(#{2,3})\s+(.*)$", line.strip())
        if m:
            out.append((len(m.group(1)), m.group(2).strip()))
    if not out:
        raise SystemExit("01_placement.md: could not read the heading tree")
    return out


def norm(s):
    return " ".join(s.lower().replace("\u2013", "-").split())


def lead_number(s):
    m = re.match(r"^(\d+(?:\.\d+)?)\b", s.strip())
    return m.group(1) if m else None


def first_heading(text):
    for line in text.split("\n"):
        m = re.match(r"^(#{1,6})\s+(.*)$", line.strip())
        if m:
            return m.group(2).strip()
    return None


def check_figures_and_tables(by_index, tree):
    """Each section's own figures and tables, present and in the right shape.

    A figure left out of the draft is absent from the finished document: the
    renderer places images where it finds image lines and keeps no list of its
    own. A table placeholder in the wrong shape is worse, because the renderer
    skips it and the document simply has no table there.
    """
    import json
    try:
        figs = json.load(io.open(os.path.join(INPUTS, "figure_manifest.json"),
                                 encoding="utf-8"))
        tabs = json.load(io.open(os.path.join(INPUTS, "table_manifest.json"),
                                 encoding="utf-8"))
    except (IOError, ValueError):
        return []
    recs = (figs if isinstance(figs, list) else figs.get("figures", []))
    trec = (tabs if isinstance(tabs, list) else tabs.get("tables", []))
    def bare(n):
        # The manifest writes its numbers with a leading letter, as "F1" or
        # "T3". The patterns below supply that letter themselves, so keep the
        # digits only; leaving the prefix on builds a pattern looking for
        # "FF1" and every figure is then reported missing.
        return re.sub(r"^[FT]", "", str(n or "").strip())

    want = {}
    for r in recs:
        want.setdefault(norm(str(r.get("section", ""))), {"F": [], "T": []})["F"].append(
            bare(r.get("number")))
    for r in trec:
        want.setdefault(norm(str(r.get("section", ""))), {"F": [], "T": []})["T"].append(
            bare(r.get("number")))

    bad = []
    for i, (depth, title) in enumerate(tree):
        if i not in by_index:
            continue
        num = lead_number(title) or norm(title)
        need = want.get(norm(num)) or want.get(norm(title)) or None
        if not need:
            continue
        name, text = by_index[i]
        for f in need["F"]:
            if not re.search(r"!\[[^\]]*\]\([^)]*F%s[_.]" % re.escape(f), text):
                bad.append("%s: figure F%s is missing" % (name, f))
        for t in need["T"]:
            if re.search(r"(?m)^\*\*\s*T%s\b.*\*\*\s*$" % re.escape(t), text):
                continue
            loose = re.search(r"(?m)^\s*(?:\*\*)?\s*(?:T|Table)\s*%s\s*[:.]" % re.escape(t),
                              text)
            if loose:
                bad.append("%s: the placeholder for T%s is not in the form "
                           "`**T%s: Title**` - %r" % (name, t, t,
                                                      loose.group(0).strip()[:40]))
            else:
                bad.append("%s: table T%s is missing" % (name, t))
    return bad


def main():
    tree = heading_tree()
    if not os.path.isdir(SECTIONS):
        raise SystemExit("sections/ does not exist yet: no section has been saved")

    files = sorted(f for f in os.listdir(SECTIONS)
                   if f.endswith(".md") and f.lower() != "readme.md")
    if not files:
        raise SystemExit("sections/ is empty: no section has been saved")

    # Place each file by the heading inside it. The file name is not trusted:
    # a section placed by its name would be misplaced by a careless rename.
    by_index, unmatched, clashes = {}, [], []
    for name in files:
        text = read(os.path.join(SECTIONS, name)).strip()
        # SKILL.md gives the word count one line of its own at the top of the cut
        # response, so that the count has somewhere to go that is not the report.
        # Take that line off here. Telling a model to count but never to state the
        # count asks it to do the counting silently; twice a run answered with
        # "The prose counts 297 words, which is inside the bounds of 222 to 302"
        # as the section's first sentence. A line removed here cannot do that.
        text = re.sub(r"(?i)\A\s*WORDS\s*:[^\n]*\n+", "", text).strip()
        if not text:
            unmatched.append((name, "the file is empty"))
            continue
        head = first_heading(text)
        if head is None:
            unmatched.append((name, "no heading line"))
            continue
        hit = [i for i, (_, t) in enumerate(tree) if norm(t) == norm(head)]
        if not hit:
            num = lead_number(head)
            if num:
                hit = [i for i, (_, t) in enumerate(tree) if lead_number(t) == num]
        if not hit:
            unmatched.append((name, "heading %r is not in the tree" % head[:50]))
            continue
        i = hit[0]
        if i in by_index:
            clashes.append((name, by_index[i][0], tree[i][1]))
            continue
        by_index[i] = (name, text)

    # Parent headings carry no prose, so no file holds them. Insert them above
    # the first child that is present: a parent with no child under it would
    # head an empty stretch of document.
    body, missing = [], []
    for i, (depth, title) in enumerate(tree):
        is_parent = depth == 2 and re.match(r"^\d+\s", title) and not any(
            t.startswith(title.split()[0] + ".") for _, t in [tree[i]])
        has_child = any(lead_number(t) and lead_number(t).startswith(
            title.split()[0] + ".") for d, t in tree if d == 3)
        if has_child and i not in by_index:
            if any(j in by_index for j in range(i + 1, len(tree))
                   if (lead_number(tree[j][1]) or "").startswith(title.split()[0] + ".")):
                body.append("## " + title)
            else:
                missing.append(title + " (and every section under it)")
            continue
        if i in by_index:
            body.append(by_index[i][1])
        else:
            missing.append(title)

    if not by_index:
        # Not one section was placed. Writing report.md here would overwrite a
        # perfectly good report with an empty file - exactly the accident this
        # script exists to prevent.
        print("No section was placed, so report.md was left as it is.")
        for name, why in unmatched:
            print("  NOT PLACED: %s - %s" % (name, why))
        print("Write each section as its own file under sections/, then run this again.")
        return 1
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n\n".join(body) + "\n")

    n_words = len(" ".join(
        ln for ln in "\n".join(body).split("\n")
        if not ln.startswith("![") and not ln.startswith("|")
        and not ln.startswith("#") and not re.match(r"^\s*\*\*\s*T\d+", ln)).split())
    print("report.md written: %d of %d headings, %d prose words"
          % (len(by_index), len(tree), n_words))
    for name, other, title in clashes:
        print("  TWO FILES CLAIM ONE SECTION: %s and %s both say %r - one of them is"
              " misplaced, and only the first was used" % (other, name, title))
    for name, why in unmatched:
        print("  NOT PLACED: %s - %s" % (name, why))
    for title in missing:
        print("  MISSING: %s" % title)
    ft = check_figures_and_tables(by_index, tree)
    for one in ft:
        print("  FIGURE OR TABLE: %s" % one)
    if missing or unmatched or clashes or ft:
        print("The report is incomplete. Write the sections named above, save each one as its"
              " own file under sections/, and run this script again. Do not hand-write"
              " report.md to fill a gap.")
        return 1
    print("Every section is present, with its figures and tables. Next: python scripts/make_docx.py report.md"
          " Datamining_report.docx")
    return 0


if __name__ == "__main__":
    sys.exit(main())
