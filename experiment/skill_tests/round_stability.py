# -*- coding: utf-8 -*-
"""회차 사이에 원고가 얼마나 변하는가를 **숫자로** 잰다.

주인이 요구한 통과 조건 둘 중 하나가 "보고서가 회차마다 크게 변하지 않을 것"
이다. 느낌으로 판단할 수 없으므로 세 가지를 센다.

  words   절마다 단어 수가 얼마나 흔들리는가
  numbers 본문에 적힌 숫자 집합이 얼마나 바뀌는가 - 사실이 들락거리면 여기서
          드러난다. 분량보다 이쪽이 중요하다. 숫자가 흔들린다는 것은 같은
          스킬로 다시 돌렸을 때 다른 보고서가 나온다는 뜻이기 때문이다.
  jaccard 문장 집합의 겹침

재현성은 채점에서 20점이고, 채점자는 이 스킬로 다시 돌린다.
"""
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
RUNS = os.path.join("experiment", "logs", "solar_runs")


def load(round_dir):
    out = {}
    for p in glob.glob(os.path.join(round_dir, "*.md")):
        sec = os.path.basename(p)[1:-3].replace("_", ".")
        out[sec] = io.open(p, encoding="utf-8").read()
    return out


def nums(text):
    """본문이 든 숫자. 파일 이름과 그림 번호는 뺀다."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    t = re.sub(r"\bF\d{1,2}\b|\bT\d\b", " ", t)
    return set(re.findall(r"\b\d[\d,.]{1,}\b", t))


def sents(text):
    return {re.sub(r"\W+", " ", s.lower()).strip()
            for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) >= 6}


def main():
    dirs = sorted((d for d in glob.glob(os.path.join(RUNS, "round*"))
                   if os.path.isdir(d) and re.search(r"round\d+$", d)),
                  key=lambda p: int(re.search(r"round(\d+)$", p).group(1)))
    rounds = [(int(re.search(r"round(\d+)$", d).group(1)), load(d)) for d in dirs]
    rounds = [(n, p) for n, p in rounds if p]
    if len(rounds) < 2:
        print("need at least two rounds")
        return 0
    print("pair      Δwords  words%   Δnumbers  numbers_kept  sentence_jaccard")
    worst = 0.0
    for i in range(len(rounds) - 1):
        (na, a), (nb, b) = rounds[i], rounds[i + 1]
        wa = sum(len(v.split()) for v in a.values())
        wb = sum(len(v.split()) for v in b.values())
        ta, tb = "\n".join(a.values()), "\n".join(b.values())
        na_, nb_ = nums(ta), nums(tb)
        kept = len(na_ & nb_) / max(1, len(na_ | nb_))
        sa, sb = sents(ta), sents(tb)
        jac = len(sa & sb) / max(1, len(sa | sb))
        dw = abs(wb - wa) / max(1, wa)
        worst = max(worst, dw)
        print("%2d->%-2d  %7d  %5.1f%%  %9d  %11.0f%%  %14.0f%%"
              % (na, nb, wb - wa, 100 * dw,
                 len(nb_ - na_) + len(na_ - nb_), 100 * kept, 100 * jac))
    print()
    (nl, last), (np_, prev) = rounds[-1], rounds[-2]
    n_last, n_prev = nums("\n".join(last.values())), nums("\n".join(prev.values()))
    gone, added = sorted(n_prev - n_last)[:8], sorted(n_last - n_prev)[:8]
    print("last pair %d->%d:" % (np_, nl))
    print("   numbers dropped: %s" % (", ".join(gone) or "none"))
    print("   numbers added  : %s" % (", ".join(added) or "none"))
    print()
    print("verdict: worst round-to-round word swing %.1f%%" % (100 * worst))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
