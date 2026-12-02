#!/usr/bin/env python3
"""Bucket coverage: how many aggregators per bucket, given stake and bandwidth.

A bucket is a set of votes meant to be aggregated by some aggregator
(Barnabe, 2026-12-02). Each bucket has k aggregators, drawn by stake. A vote
is aggregated if at least one of them holds it at its cutoff. The question is
the k at which rounds finalise with very high probability, given how stake
sits on node classes and how many votes each class misses.

Model (an agent's, 2026-12-02; every number below is a toy input):

  Aggregator state. Drawn by stake. With probability f it is faulty and
  publishes nothing. Otherwise it is down with probability o, and otherwise
  it lands in class c with probability share[c] and misses a fraction
  miss[c] of its bucket's votes.

  Vote. A fraction b of votes reach no aggregator at all (signer side:
  a slow uplink, a late signer). The others are missed by each live
  aggregator independently: a vote is lost if every live aggregator of its
  bucket misses it. Faulty validators do not vote.

  Shock. With probability e a slot is degraded: every miss rate is
  multiplied by M (capped at 1) and the outage rate becomes o_shock.

  Finality. A round has U buckets per slot over R slots. It finalises if
  the votes aggregated reach 2/3 of stake:
      (1 - f) * mean over buckets of X >= 2/3,
  where X = (1 - b) * (1 - prod over live aggregators of miss) is the share
  of a bucket's honest votes that is aggregated, and X = 0 if none is live.

  Within a bucket X is its expectation over votes. With 1,500 or more votes
  per bucket the realised share is within a fraction of a percent of it.

P(round fails) is bounded above with a Chernoff bound over the buckets,
exactly for the discrete law of X, and summed over the number of shocked
slots. It is a bound, not an estimate.

Stdlib only. Run: python3 -I model.py
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Scenario:
    name: str
    share: dict[str, float]   # stake share per node class, sums to 1
    miss: dict[str, float]    # share of a bucket's votes a live aggregator of that class misses
    f: float = 0.0            # faulty stake: silent as voters and as aggregators
    o: float = 0.01           # benign outage of a live aggregator
    b: float = 0.0            # votes that reach no aggregator (signer side)
    e: float = 0.0            # probability that a slot is shocked
    M: float = 5.0            # miss multiplier in a shocked slot
    o_shock: float = 0.10     # outage in a shocked slot
    U: int = 64               # buckets per slot (Weave v0: 64 units)
    R: int = 8                # slots per round


# The miss rates are the Shadow study's at 1,600 votes per subnet and slot,
# 4 s window, every node on the subnet and forwarding: signatures missing at
# 8.0 s, 12.8 % (50/15), 4.1 % (50/25), 0.020 % (1 Gbit).
# research/pq-gasper/gossipsub/results/pq-gasper-one-subnet.md
MISS_1600 = {"50/15": 0.128, "50/25": 0.041, "1G": 0.0002}


def states(s: Scenario, shocked: bool) -> list[tuple[float, float]]:
    """(probability, miss) for one aggregator. miss = 1 means it is silent."""
    o = s.o_shock if shocked else s.o
    mult = s.M if shocked else 1.0
    out = [(s.f + (1 - s.f) * o, 1.0)]
    for c, p in s.share.items():
        out.append(((1 - s.f) * (1 - o) * p, min(1.0, s.miss[c] * mult)))
    return out


def bucket_law(s: Scenario, k: int, shocked: bool) -> list[tuple[float, float]]:
    """Discrete law of X, the aggregated share of a bucket's honest votes."""
    st = states(s, shocked)
    law: dict[float, float] = {}
    for combo in itertools.combinations_with_replacement(range(len(st)), k):
        counts = [combo.count(i) for i in range(len(st))]
        mult = math.factorial(k)
        for n in counts:
            mult //= math.factorial(n)
        p = mult
        prod = 1.0
        for i, n in enumerate(counts):
            p *= st[i][0] ** n
            prod *= st[i][1] ** n
        x = round((1 - s.b) * (1 - prod), 12)
        law[x] = law.get(x, 0.0) + p
    return sorted(law.items())


def mean(law):
    return sum(x * p for x, p in law)


def log_mgf(law, lam):
    """log E[exp(-lam * X)]"""
    return math.log(sum(p * math.exp(-lam * x) for x, p in law))


def p_round_fails(s: Scenario, k: int) -> float:
    """Upper bound on P((1-f) * mean X < 2/3) over U*R buckets."""
    t = (2 / 3) / (1 - s.f) if s.f < 1 else math.inf
    if t > 1:
        return 1.0
    calm, shock = bucket_law(s, k, False), bucket_law(s, k, True)
    n = s.U * s.R
    total = 0.0
    for j in range(s.R + 1):
        pj = math.comb(s.R, j) * s.e ** j * (1 - s.e) ** (s.R - j)
        if pj == 0:
            continue
        nb_shock = s.U * j
        nb_calm = n - nb_shock
        mu = (nb_calm * mean(calm) + nb_shock * mean(shock)) / n
        if mu <= t:
            total += pj
            continue
        # Chernoff: P(sum X <= n t) <= min_lam exp(lam n t) E[exp(-lam sum X)]
        best = 0.0  # log bound at lam = 0
        lo, hi = 0.0, 1.0
        f = lambda lam: lam * n * t + nb_calm * log_mgf(calm, lam) + nb_shock * log_mgf(shock, lam)
        while f(hi) < f(hi / 2):  # grow until past the minimum
            hi *= 2
            if hi > 1e7:
                break
        for _ in range(200):  # golden section on [lo, hi]
            a = lo + (hi - lo) * 0.382
            c = lo + (hi - lo) * 0.618
            if f(a) < f(c):
                hi = c
            else:
                lo = a
        best = min(best, f((lo + hi) / 2))
        total += pj * math.exp(best)
    return min(1.0, total)


def vote_miss(s: Scenario, k: int) -> float:
    """P(a given honest vote is not aggregated), calm slot."""
    q = sum(p * m for p, m in states(s, False))
    return s.b + (1 - s.b) * q ** k


def f_star(s: Scenario, k: int, eps: float) -> float:
    """Largest faulty stake share with P(round fails) <= eps."""
    lo, hi = 0.0, 1 / 3
    if p_round_fails(replace(s, f=0.0), k) > eps:
        return float("nan")
    for _ in range(40):
        mid = (lo + hi) / 2
        if p_round_fails(replace(s, f=mid), k) <= eps:
            lo = mid
        else:
            hi = mid
    return lo


def shares(fast: float) -> dict[str, float]:
    """Toy split: the rest of the stake goes 3:1 to 50/25 and 50/15."""
    rest = 1 - fast
    return {"1G": fast, "50/25": rest * 0.75, "50/15": rest * 0.25}


EPS = 1e-9   # per round. A round is 96 s, so about one failure in 3,000 years
KS = range(1, 7)


def table(title, rows, cols, cell):
    print(f"\n### {title}\n")
    print("| | " + " | ".join(str(c) for c in cols) + " |")
    print("|---|" + "---:|" * len(cols))
    for label, s in rows:
        print(f"| {label} | " + " | ".join(cell(s, c) for c in cols) + " |")


def fmt_p(p):
    if p >= 0.01:
        return f"{p:.2f}"
    if p < 1e-15:
        return "< 1e-15"
    return f"{p:.0e}"


def main():
    base = Scenario("base", shares(0.98), MISS_1600)
    print(f"# Bucket coverage, toy runs (eps = {EPS:g} per round, "
          f"{base.U} buckets per slot, {base.R} slots per round)")
    print("\nMiss rates per class: the Shadow study at 1,600 votes per subnet. "
          "Stake shares: toy, 3:1 between 50/25 and 50/15 below the 1 Gbit share.")

    fasts = [0.98, 0.8, 0.5]
    rows = [(f"1 Gbit stake {int(x*100)} %", replace(base, share=shares(x))) for x in fasts]

    table("1. A given honest vote not aggregated, calm slot, f = 0, o = 1 %",
          rows, list(KS), lambda s, k: fmt_p(vote_miss(s, k)))

    table("2. Same, with b = 1 % of votes that reach no aggregator",
          [(l, replace(s, b=0.01)) for l, s in rows], list(KS),
          lambda s, k: fmt_p(vote_miss(s, k)))

    table("3. Largest faulty stake with P(round fails) <= eps, no shocks "
          "(1/3 = 0.333 is the gadget's own bound)",
          rows, list(KS), lambda s, k: f"{f_star(s, k, EPS):.3f}")

    shock_rows = []
    for x in fasts:
        shock_rows.append((f"1 Gbit {int(x*100)} %, e = 5 %, M = 5, outage 10 %",
                           replace(base, share=shares(x), e=0.05)))
    for x in fasts:
        shock_rows.append((f"1 Gbit {int(x*100)} %, e = 20 %, M = 10, outage 30 %",
                           replace(base, share=shares(x), e=0.20, M=10, o_shock=0.30)))
    table("4. Largest faulty stake, with shocked slots", shock_rows, list(KS),
          lambda s, k: f"{f_star(s, k, EPS):.3f}")

    stress = []
    for mult in (1, 4, 16):
        miss = {c: min(1.0, m * mult) for c, m in MISS_1600.items()}
        stress.append((f"miss rates x{mult}, 1 Gbit 98 %", replace(base, miss=miss)))
        stress.append((f"miss rates x{mult}, 1 Gbit 80 %", replace(base, miss=miss, share=shares(0.8))))
    table("5. Largest faulty stake when every class misses more "
          "(a stand-in for a higher load per subnet)", stress, list(KS),
          lambda s, k: f"{f_star(s, k, EPS):.3f}")

    table("6. P(round fails) at f = 0.25, no shocks", rows, list(KS),
          lambda s, k: fmt_p(p_round_fails(replace(s, f=0.25), k)))


if __name__ == "__main__":
    main()
