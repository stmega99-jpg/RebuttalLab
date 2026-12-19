"""Check one family of preplanned, two-group comparisons of binary outcomes."""
import argparse
from decimal import Decimal, localcontext
from functools import lru_cache
import json
import math
from wildchat import wilson
from pathlib import Path
import platform
import sys


INDEPENDENT = ("independent_samples", "randomized_once")
DESIGNS = INDEPENDENT + ("unknown", "paired", "clustered")


def holm(pvalues):
    """Step down in increasing p order, then return to the input order."""
    size = len(pvalues)
    adjusted = [0.0] * size
    running = 0.0
    for rank, index in enumerate(sorted(range(size), key=pvalues.__getitem__)):
        running = max(running, pvalues[index] * (size - rank))
        adjusted[index] = min(1.0, running)
    return adjusted


def _log_factorial(n):
    """Use extra precision to distinguish near-ties between opposite tails."""
    if n < 128:
        return Decimal(math.factorial(n)).ln()
    # Stirling expansion through n^-9. The first omitted term at 128 is < 2e-25.
    x = Decimal(n)
    h = 1 / x
    return ((x + Decimal("0.5")) * x.ln() - x + Decimal("0.91893853320467274178032973640561764")
            + h/12 - h**3/360 + h**5/1260 - h**7/1680 + h**9/1188)


def _tail_factor(start, limit, step, ratio):
    """Sum probabilities relative to the largest term of a monotone tail."""
    def terms():
        term = 1.
        yield term
        for j in range(start, limit, step):
            r = ratio(j)
            term *= r
            # Adjacent ratios decrease outwards, so the omitted mass is
            # bounded by the remaining geometric series.
            if term <= 1e-17 * (1-r):
                break
            yield term
    return math.fsum(terms())


def extreme_log10(table):
    """Two-sided Fisher test using hypergeometric tail ratios and log masses."""
    x, y = table[0][0], table[1][0]
    n, m = map(sum, table)
    s = x+y
    lo, hi = max(0,s-m), min(n,s)
    mode = (n+1)*(s+1)//(n+m+2)
    if x == mode:
        return 0.
    with localcontext() as ctx:
        ctx.prec = 40
        logfac = lru_cache(maxsize=256)(_log_factorial)
        def weight(j):
            return -(logfac(j)+logfac(n-j)+logfac(s-j)+logfac(m-s+j))
        observed = weight(x)
        if observed >= weight(mode) - Decimal("1e-20"):
            return 0.
        # Binary search only the opposite side of the mode. An out-of-support
        # sentinel means this side has no tables as rare as the observed one.
        excluded, included = mode, hi+1 if x < mode else lo-1
        while abs(included-excluded) > 1:
            mid = (included+excluded)//2
            if weight(mid) <= observed + Decimal("1e-20"):
                included = mid
            else:
                excluded = mid
        left, right = sorted((x, included))
        log_pmf = (observed + logfac(n)+logfac(m)+logfac(s)+logfac(n+m-s)-logfac(n+m))
        mass = 0.
        if left >= lo:
            mass += math.exp(float(weight(left)-observed)) * _tail_factor(
                left, lo, -1, lambda j: j*(m-s+j)/((n-j+1)*(s-j+1)))
        if right <= hi:
            mass += math.exp(float(weight(right)-observed)) * _tail_factor(
                right, hi, 1, lambda j: (n-j)*(s-j)/((j+1)*(m-s+j+1)))
        return min(0., (float(log_pmf) + math.log(mass))/math.log(10))


def _probability(log10_p):
    """Subnormal numbers lack enough significant digits for decimal reporting."""
    if log10_p < math.log10(sys.float_info.min):
        return None
    probability = 10**log10_p
    return probability if probability >= sys.float_info.min else None


def effect(row):
    x,n = row["a"]
    y,m = row["b"]
    a,b = x/n,y/m
    la,ua = wilson(x,n)
    lb,ub = wilson(y,m)
    d = row["difference_a_minus_b"]
    row["difference_ci95_newcombe"] = [max(-1.,d-math.hypot(a-la,ub-b)),
                                       min(1.,d+math.hypot(ua-a,b-lb))]
    row["sample_odds_ratio"] = x*(m-y)/((n-x)*y) if (n-x)*y else None
    row["risk_ratio"] = (x*m)/(n*y) if y else None


def label(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("Expected a nonempty family or comparison ID without outer spaces.")
    return value


def group(pair):
    if (not isinstance(pair, list) or len(pair) != 2
            or any(type(n) is not int for n in pair)
            or not 0 <= pair[0] <= pair[1] or pair[1] == 0):
        raise ValueError("Each group requires integer [events, total], 0 <= events <= total and total > 0.")
    return pair


def paired_counts(cells):
    """Order: both yes, A only, B only, neither."""
    if (not isinstance(cells, list) or len(cells) != 4 or
            any(type(c) is not int or c < 0 for c in cells) or not sum(cells)):
        raise ValueError("Expected four nonnegative integer paired cells with positive total.")
    both, a, b, _ = cells
    return [both+a, sum(cells)], [both+b, sum(cells)]


def paired_interval(cells):
    """Bonferroni projection of two exact marginal intervals for discordant pairs."""
    from scipy.special import betaincinv
    n = sum(cells)
    def bounds(k):
        # Four one-sided errors, each with probability at most 0.05/4.
        low = float(betaincinv(k, n-k+1, .0125)) if k else 0.
        high = float(betaincinv(k+1, n-k, .9875)) if k < n else 1.
        if not 0 <= low <= k/n <= high <= 1:
            raise ValueError("Paired interval is outside the supported numeric range.")
        return low,high
    la,ua = bounds(cells[1])
    lb,ub = bounds(cells[2])
    return [la-ub, ua-lb]


def mcnemar_log10(cells):
    from scipy.stats import binomtest
    _, a, b, _ = cells
    n, k = a+b, min(a,b)
    if not n:
        return 0.
    p = binomtest(k, n, p=0.5, alternative="two-sided").pvalue
    if not 0 <= p <= 1:
        return None
    if p >= sys.float_info.min * (n+1):
        return math.log10(p)
    with localcontext() as ctx:
        ctx.prec = 40
        log_pmf = (_log_factorial(n)-_log_factorial(k)-_log_factorial(n-k)
                   - n*Decimal(2).ln())
    mass = _tail_factor(k, 0, -1, lambda j: j/(n-j+1))
    return (float(log_pmf)+math.log(2*mass))/math.log(10)


def _plan_fields(plan):
    if (not isinstance(plan, dict) or not {"family", "planned_count", "comparisons"} <= set(plan)
            <= {"family", "planned_count", "comparisons", "scope"}):
        raise ValueError("Expected family, planned_count and comparisons.")
    family = label(plan["family"])
    planned, comparisons = plan["planned_count"], plan["comparisons"]
    if (type(planned) is not int or not isinstance(comparisons, list)
            or not 0 < len(comparisons) <= planned):
        raise ValueError("Expected 1 to planned_count comparisons and an integer planned_count.")
    return family, planned, comparisons


def assemble_family(scope, parts):
    """Use an explicit full list of IDs and designs, preserving its planned order."""
    family, planned, definitions = _plan_fields(scope)
    expected = {}
    if len(definitions) != planned:
        raise ValueError("Family plan must declare every planned comparison.")
    for row in definitions:
        if (not isinstance(row,dict) or set(row) != {"id","basis"}
                or label(row["id"]) in expected or row["basis"] not in DESIGNS):
            raise ValueError("Family plan needs unique IDs and recognized designs.")
        expected[row["id"]] = row["basis"]
    found = {}
    for partial in parts:
        _, count, rows = _plan_fields(partial)
        if count > planned:
            raise ValueError("Family plan cannot narrow a declared comparison count.")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Invalid comparison.")
            name = label(row.get("id"))
            if name in found or name not in expected or row.get("basis") != expected[name]:
                raise ValueError("Duplicate ID, undeclared comparison or changed design.")
            found[name] = row
    if not found:
        raise ValueError("Expected at least one comparison.")
    # analyze() withholds the whole family if any planned ID is missing. The full plan is the
    # scope, so an assembled family needs no further input (v2.2, I-09).
    full = checked_scope(scope.get("scope"), list(expected)) if "scope" in scope else None
    return dict(family=family, planned_count=planned,
                scope=full or dict(comparisons=list(expected)),
                comparisons=[found[name] for name in expected if name in found])


def checked_scope(scope, family_ids):
    """Validate the full comparison plan that a family belongs to (v2.2, I-09).

    scope = {"comparisons": [every comparison ID in the study], "basis": optional text}. A family
    that covers only part of the plan needs a recorded basis for being a separate family."""
    if (not isinstance(scope, dict) or not {"comparisons"} <= set(scope) <= {"comparisons", "basis"}
            or not isinstance(scope["comparisons"], list) or not scope["comparisons"]):
        raise ValueError("Scope needs the list of every planned comparison ID.")
    ids = [label(x) for x in scope["comparisons"]]
    if len(set(ids)) != len(ids) or not set(family_ids) <= set(ids):
        raise ValueError("Scope must list unique IDs that include this family.")
    if "basis" in scope and not (isinstance(scope["basis"], str) and 20 <= len(scope["basis"].strip()) <= 500):
        raise ValueError("A separate-family basis needs 20 to 500 characters.")
    return dict(comparisons=ids, **({"basis": scope["basis"].strip()} if "basis" in scope else {}))


def analyze(plan):
    family, planned, comparisons = _plan_fields(plan)

    seen, reasons, tables, rows = set(), [], [], []
    if len(comparisons) != planned:
        reasons.append("incomplete_family")
    for original in comparisons:
        item = original
        paired = isinstance(item,dict) and set(item)=={"id","basis","pairs"} and item["basis"]=="paired"
        if paired:
            a,b = paired_counts(item["pairs"])
            item = dict(id=item["id"], basis="paired", a=a, b=b)
        if not isinstance(item, dict) or set(item) != {"id", "a", "b", "basis"}:
            raise ValueError("Each comparison requires id, a, b and basis.")
        name = label(item["id"])
        if name in seen or item["basis"] not in DESIGNS:
            raise ValueError("Duplicate comparison ID or unrecognized independence basis.")
        seen.add(name)
        if not paired and item["basis"] not in INDEPENDENT and "independence_unverified" not in reasons:
            reasons.append("independence_unverified")
        x, n = group(item["a"])
        y, m = group(item["b"])
        # Protect integer products in SciPy's internal calculation of the mode.
        if n + m > 2**31 - 1:
            raise ValueError("Combined sample size exceeds the supported limit.")
        tables.append([[x, n - x], [y, m - y]])
        rows.append(dict(item, rate_a=x/n, rate_b=y/m, difference_a_minus_b=(x*m - y*n)/(n*m)))
        if paired:
            rows[-1]["pairs"] = original["pairs"]

    warnings = ["family_and_design_self_reported"]
    if planned == 1:
        warnings.append("single_comparison_family")
    scope = None
    if "scope" in plan:
        if not all(isinstance(r, dict) for r in comparisons):
            raise ValueError("Invalid comparison.")
        scope = checked_scope(plan["scope"], [label(r.get("id")) for r in comparisons])
        if len(scope["comparisons"]) > planned:
            # Part of a larger plan: Holm over this family alone is confirmatory only when the
            # split was planned. Otherwise it would lower p-values by splitting (I-09).
            if "basis" in scope:
                warnings.append("separate_family_declared")
            else:
                reasons.append("family_split_without_basis")
                warnings.append("family_split_without_basis")
        elif "basis" in scope:
            raise ValueError("A basis applies only to a family that is part of a larger plan.")
        elif len(scope["comparisons"]) != planned:
            raise ValueError("Scope must list every planned comparison.")
    else:
        warnings.append("family_scope_undeclared")
    report = dict(family=family, planned_count=planned, comparisons=rows, warnings=warnings,
                  python=platform.python_version(), inference="withheld", reasons=reasons)
    if scope is not None:
        report["scope"] = scope
    if reasons:
        return report

    import scipy
    from scipy.stats import fisher_exact

    report["scipy"] = scipy.__version__
    logs = []
    for row, table in zip(rows,tables):
        if "pairs" in row:
            logs.append(mcnemar_log10(row["pairs"]))
        else:
            p = float(fisher_exact(table, alternative="two-sided").pvalue)
            if not 0 <= p <= 1:
                reasons.append("p_out_of_numeric_range")
                return report
            # The mass of the observed table can underflow before the total
            # p-value does. Allow one factor for the number of possible tables.
            threshold = sys.float_info.min * (sum(map(sum,table))+1)
            logs.append(math.log10(p) if p >= threshold else extreme_log10(table))
    if any(v is None or not math.isfinite(v) or v > 0 for v in logs):
        reasons.append("p_out_of_numeric_range")
        return report
    adjusted = [0.] * planned
    running = -math.inf
    for rank,i in enumerate(sorted(range(planned),key=logs.__getitem__)):
        running = max(running,logs[i]+math.log10(planned-rank))
        adjusted[i] = min(0.,running)
    for row, raw, adj in zip(rows,logs,adjusted):
        if "pairs" in row:
            row.update(log10_p_mcnemar=raw, p_mcnemar_exact=_probability(raw),
                       difference_ci95_paired=paired_interval(row["pairs"]))
        else:
            effect(row)
            row.update(log10_p_fisher=raw,p_fisher_two_sided=_probability(raw))
        row.update(log10_p_holm=adj,p_holm=_probability(adj))
        if "pairs" in row:
            # v2.2 (I-08): the exact test and the conservative interval can disagree. Report both
            # and withhold a directional claim instead of keeping the more favourable one.
            low, high = row["difference_ci95_paired"]
            if (adj < math.log10(.05)) != (low > 0 or high < 0):
                row["methods_disagree"] = True
                if "methods_disagree" not in warnings:
                    warnings.append("methods_disagree")
    report["inference"] = ("exact_two_sided_holm" if any("pairs" in r for r in rows)
                           else "fisher_two_sided_holm")
    return report


ALPHA_LOG10 = math.log10(.05)
INTERVAL_SCOPE = ("The confidence interval of each comparison is not adjusted for multiple comparisons; "
                  "only the p-value is (Holm).")


def interval_state(row):
    """(adjusted p below 0.05, interval excludes 0) for a row that has an adjusted p-value."""
    low, high = row["difference_ci95_paired"] if "pairs" in row else row["difference_ci95_newcombe"]
    return row["log10_p_holm"] < ALPHA_LOG10, bool(low > 0 or high < 0)


def interval_differs(row):
    """True when the Holm-adjusted p-value and the unadjusted 95% interval point different ways.

    r4 (SG-3). The interval answers "what difference is plausible for this comparison alone"; the
    adjusted p-value answers "is it surprising given all planned comparisons". They can differ for
    valid reasons (more than one planned comparison, or two different methods), so this is a note
    for the reader, never an error. Paired rows already report this as `methods_disagree`."""
    if "log10_p_holm" not in row or row.get("methods_disagree"):
        return False
    below, excludes = interval_state(row)
    return below != excludes


def interval_notes(report):
    """Plain sentences for a reader about the unadjusted intervals of an analyzed family.

    Empty when inference was withheld. The first sentence is given once when more than one
    comparison was planned; a sentence per row is given when the two results differ. analyze()'s
    own output is unchanged, so stored results from earlier versions still replay."""
    if report.get("inference") == "withheld":
        return []
    notes = []
    if report["planned_count"] > 1:
        notes.append(INTERVAL_SCOPE)
    for row in report["comparisons"]:
        if interval_differs(row):
            below, _ = interval_state(row)
            notes.append(
                f"Comparison {row['id']}: the adjusted p is {'below' if below else 'not below'} 0.05 while the "
                f"unadjusted interval {'includes' if below else 'excludes'} 0. The two answer different "
                "questions; treat any claim of direction with caution.")
    return notes


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON key.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="UTF-8 JSON file or - for stdin. See STATS.md.")
    parser.add_argument("--family-plan",type=Path,help="Complete list of planned comparison IDs and designs.")
    parser.add_argument("--include",type=Path,action="append",default=[],
                        help="More counts to pool under --family-plan. Repeat for each file.")
    args = parser.parse_args()
    if args.include and not args.family_plan:
        parser.error("--include requires --family-plan.")
    def load(data):
        return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    try:
        data = sys.stdin.buffer.read() if args.plan == "-" else Path(args.plan).read_bytes()
        plan = load(data)
        if args.family_plan:
            plan = assemble_family(load(args.family_plan.read_bytes()),
                                   [plan]+[load(path.read_bytes()) for path in args.include])
        report = analyze(plan)
        print(json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2))
        for note in interval_notes(report):
            print("NOTE: " + note, file=sys.stderr)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        parser.error("Cannot read UTF-8 JSON input.")
    except ImportError:
        parser.error("Install SciPy from requirements.txt for statistical inference.")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
