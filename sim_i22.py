"""I-22 sensitivity test (new; see PREREG-I22.md). Synthetic data only.
Usage: python -I sim_i22.py TREE OUT.json [trials] [conditions...]"""
import json, math, sys, time
from collections import Counter
from pathlib import Path
import numpy as np
tree, out = Path(sys.argv[1]), Path(sys.argv[2])
trials = int(sys.argv[3]) if len(sys.argv) > 3 else 400
only = sys.argv[4:]
sys.path.insert(0, str(tree))
import cluster

REPS = 2000
CONDS = ["uniform", "geometric", "pareto", "size_correlated", "lognormal", "pareto_a2.5"]
ROUND = int(__import__("os").environ.get("I22_ROUND", "1"))
RULE_NAMES = ("v2.2", "first-prereg", "cv-candidate") if ROUND == 2 else ("v2.2", "first-prereg")
SIZES = [100, 300, 1000]
CAP = 10**7

def corr_p(s):
    return np.clip(0.35 - 0.05*np.log2(s), 0.02, 0.6)

def draw(cond, n, rng):
    if cond == "uniform":
        s = np.full(n, 20)
    elif cond in ("geometric", "size_correlated"):
        s = rng.geometric(1/20, n)
    elif cond == "pareto":
        s = np.minimum(np.ceil(5*rng.random(n)**(-1/1.5)), CAP).astype(np.int64)
    elif cond == "lognormal":
        s = np.minimum(np.ceil(np.exp(rng.normal(math.log(12), 1.0, n))), CAP).astype(np.int64)
    elif cond == "pareto_a2.5":
        s = np.minimum(np.ceil(12*rng.random(n)**(-1/2.5)), CAP).astype(np.int64)
    p = corr_p(s) if cond == "size_correlated" else rng.beta(2, 8, n)
    k = rng.binomial(s, p)
    return [[int(a), int(b), c] for (a, b), c in sorted(Counter(zip(k.tolist(), s.tolist())).items())]

def truth(cond):
    if cond != "size_correlated":
        return dict(value=0.2, method="exact: E[P]=2/(2+8), P independent of S")
    q = 1/20
    s = np.arange(1, 4000, dtype=float)
    pmf = (1-q)**(s-1)*q
    exact = float(np.sum(s*corr_p(s)*pmf)/np.sum(s*pmf))
    rng = np.random.default_rng(20261218)
    num = den = 0.
    vals = []
    for _ in range(20):
        x = rng.geometric(q, 10**6).astype(float)
        vals.append(float(np.sum(x*corr_p(x))/np.sum(x)))
    mc = float(np.mean(vals)); se = float(np.std(vals, ddof=1)/math.sqrt(len(vals)))
    return dict(value=exact, method="exact sum over the geometric pmf (support truncated at 4000, tail < 1e-80)",
                monte_carlo_2e7=mc, monte_carlo_se=se)

results = dict(round=ROUND, kind="I-22 sensitivity test (new, not the audit's original)", prereg="PREREG-I22.md",
               trials=trials, resamples=REPS, rules=cluster.RULES, conditions=[])
for ci_, cond in enumerate(CONDS):
    if only and cond not in only or ROUND == 1 and cond in ("lognormal", "pareto_a2.5"):
        continue
    t = truth(cond)
    for ni, n in enumerate(SIZES):
        start = time.time()
        rec = dict(condition=cond, clusters=n, truth=t, seed_entropy=[ci_, n] + ([7] if ROUND == 2 else []),
                   parameters=dict(uniform="size 20", geometric="Geometric(p=1/20), mean 20",
                                   pareto="ceil(5*U^(-1/1.5)), shape 1.5, cap 1e7",
                                   size_correlated="Geometric mean 20; p=clip(0.35-0.05*log2(s),0.02,0.6)",
                                   lognormal="ceil(exp(N(log 12, 1))), cap 1e7",
                                   **{"pareto_a2.5": "ceil(12*U^(-1/2.5)), shape 2.5, cap 1e7"})[cond]
                   + ("; P~Beta(2,8)" if cond != "size_correlated" else ""))
        tallies = {r: dict(computed=0, covered=0, held=Counter()) for r in RULE_NAMES}
        tallies["no_gate"] = dict(computed=0, covered=0, held=Counter())
        errors = 0
        for trial in range(trials):
            ss = np.random.SeedSequence([ci_, n, trial] + ([7] if ROUND == 2 else []))
            rng = np.random.default_rng(ss)
            hist = draw(cond, n, rng)
            seed = int(ss.generate_state(1, np.uint64)[0] % (2**63))
            try:
                out_ = cluster.summarize(hist, 1, seed, REPS, rule=None)
            except ValueError:
                errors += 1
                continue
            g = out_["groups"][0]
            ci = g["ci95"]
            covered = ci is not None and ci[0] <= t["value"] <= ci[1]
            for rule in RULE_NAMES + ("no_gate",):
                status = "pending" if rule == "no_gate" else cluster.gate(g, rule)
                if status == "pending" and ci is not None:
                    tallies[rule]["computed"] += 1
                    tallies[rule]["covered"] += int(covered)
                else:
                    tallies[rule]["held"][status if status != "pending" else g["interval_status"]] += 1
        for rule, tl in tallies.items():
            tl["hold_rate"] = 1 - tl["computed"]/trials
            tl["coverage_when_computed"] = tl["covered"]/tl["computed"] if tl["computed"] else None
            tl["coverage_counting_holds_as_misses"] = tl["covered"]/trials
            tl["held"] = dict(tl["held"])
        rec.update(rules=tallies, invalid_inputs=errors, seconds=round(time.time()-start, 1))
        results["conditions"].append(rec)
        print(cond, n, {r: (tl["computed"], tl["coverage_when_computed"]) for r, tl in tallies.items()}, rec["seconds"], flush=True)
out.write_text(json.dumps(results, indent=1, default=str))
