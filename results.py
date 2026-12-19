"""Render local results from validated fields rather than free-form summaries."""
import math
import re

import stats_check
import wildchat


def expect(condition):
    if not condition:
        raise ValueError("invalid result")


def count(data, name):
    n = data[name]
    expect(type(n) is int and n >= 0)
    return n


def percent(k, n):
    """Percent text that never shows a positive share as 0 or a partial share as 100 (I-07).

    Two significant digits of the smaller of k/n and 1-k/n are kept. Beyond ten decimals the
    proportion is written in scientific notation."""
    expect(type(k) is int and type(n) is int and 0 <= k <= n and n > 0)
    if k == 0:
        return "0%"
    if k == n:
        return "100%"
    from decimal import Decimal, ROUND_HALF_EVEN
    share = Decimal(k) / Decimal(n) * 100
    small = min(share, 100-share)
    decimals = max(2, 1 - small.adjusted())
    if decimals > 10:
        return f"{k/n:.2e} as a proportion" if k*2 <= n else f"1 - {(n-k)/n:.2e} as a proportion"
    step = Decimal(1).scaleb(-decimals)
    # Two significant digits of the distance to 0% or 100% cannot round to either end.
    text = share.quantize(step, rounding=ROUND_HALF_EVEN)
    text = f"{text}%"
    expect(text not in ("0%", "100%") and float(text[:-1]) not in (0.0, 100.0))
    return text


def rate(k, n, observed):
    if n == 0:
        expect(observed is None)
        return "undefined (0/0)"
    expect(type(observed) in (int, float) and math.isclose(k/n, observed, rel_tol=1e-12))
    return f"{k}/{n} ({percent(k, n)})"


def corpus(data):
    wildchat.checked_corpus(data)
    k, n, all_rows, total = [count(data,key) for key in
                             ("matched_rows","eligible_rows","language_rows","scanned")]
    expect(k <= n <= all_rows <= total)
    duplicates = count(data,"duplicate_rows") if "duplicate_rows" in data else 0
    expect(all_rows + count(data,"excluded_language") + duplicates + count(data,"timeout_rows") == total)
    expect(not duplicates or data.get("deduplicate") is True)
    expect(n + count(data,"no_eligible_text") == all_rows)
    expect(data["files"] and sum(count(f,"rows") for f in data["files"]) == total)
    expect(all(re.fullmatch("[a-f0-9]{64}", f["sha256"]) for f in data["files"]))
    expect(re.fullmatch("[a-f0-9]{64}", data["terms_sha256"]))
    expect(isinstance(data["dataset_version"], str) and data["dataset_version"].strip())
    text = ("Matching conversations among all included rows: "
            + rate(k, all_rows, data["fraction_all"])
            + ". Among rows with eligible text: " + rate(k, n, data["fraction_eligible"]) + ".")
    turns, hits = count(data,"eligible_turns"), count(data,"matched_turns")
    expect(turns >= n and k <= hits <= turns and hits-k <= turns-n)
    expect(bool(hits) == bool(k))
    return (text + " Matching turns: " + rate(hits,turns,data["fraction_turns"])
            + ". Longer conversations offer more chances for a match." + breakdown(data)
            + settings(data) + caveats(data))


def breakdown(data):
    """One exclusive account of every scanned row (v2.2, I-06).

    The corpus tool counts unknown languages inside excluded_language. The study tool counts
    them separately. Each part appears once here, and the parts must add up to the total."""
    total = count(data,"scanned") if "scanned" in data else sum(count(f,"rows") for f in data["files"])
    unknown = data.get("unknown_language")
    unknown = count(data,"unknown_language") if unknown is not None else 0
    if "matched_rows" in data:
        excluded = count(data,"excluded_language")
        expect(unknown <= excluded)
        other = excluded - unknown
        parts = [("eligible", count(data,"eligible_rows")),
                 ("no eligible text", count(data,"no_eligible_text"))]
    else:
        other = count(data,"excluded_language")
        eligible = sum(count(g,"eligible") for g in data["summary"]["groups"])
        parts = [("eligible", eligible), ("no eligible text", count(data,"no_text")),
                 ("outside the groups", count(data,"outside_groups")),
                 ("outside this split", count(data,"outside_split"))]
    parts += [("unknown language", unknown), ("other language", other),
              ("duplicates removed", count(data,"duplicate_rows") if "duplicate_rows" in data else 0),
              ("match timed out", count(data,"timeout_rows"))]
    expect(sum(v for _,v in parts) == total)
    shown = [f"{name} {value}" for name, value in parts if value or name == "eligible"]
    return f" Rows scanned: {total} ({', '.join(shown)})."


def settings(data):
    """Settings are stated apart from counts, so a zero count is not read as a setting (I-06)."""
    language = data.get("language")
    parts = [f"conversation language {language}" if language else "no conversation language filter"]
    if data.get("turn_language"):
        parts.append(f"utterance language {data['turn_language']}")
    expect(type(data.get("deduplicate")) is bool)
    parts.append("duplicate events removed (conversation, IP, time in UTC, model and turns)"
                 if data["deduplicate"] else "duplicates kept")
    mode = data["match_mode"].rsplit("_",1)[-1]
    expect(mode in ("word","substring","regex"))
    parts.append(f"{mode} matching")
    return " Settings: " + "; ".join(parts) + "."


def caveats(data):
    text=""
    if data["timeout_rows"]:
        text+=f" Matching timed out for {data['timeout_rows']} excluded rows."
    if "substring_matching" in data["warnings"]:
        text+=" Substring matches may occur within unrelated words."
    if "missing_event_timestamp" in data["warnings"]:
        text+=(f" Duplicate detection found no time for {data['dedup_missing_timestamp_rows']} rows.")
    if "ambiguous_event_timestamp" in data["warnings"]:
        text+=(f" {data['dedup_ambiguous_timestamp_rows']} rows had a time without a time zone"
               " or not in ISO form; they matched only the same written time.")
    if "identity_unknown" in data["warnings"]:
        text+=(f" {data['dedup_identity_unknown_rows']} rows lacked a conversation or IP identifier"
               " and could not be checked for duplicates.")
    return text


def comparisons(data):
    rows = data["comparisons"]
    plan = [{k:r[k] for k in (("id","pairs","basis") if "pairs" in r else ("id","a","b","basis"))}
            for r in rows]
    source = dict(family=data["family"], planned_count=data["planned_count"], comparisons=plan)
    if "scope" in data:
        source["scope"] = data["scope"]
    recalculated = stats_check.analyze(source)
    expect(data.get("scope") == recalculated.get("scope"))
    expect(data["inference"] == recalculated["inference"])
    expect(data["reasons"] == recalculated["reasons"])
    expect(data["warnings"] == recalculated["warnings"])
    expect(rows == recalculated["comparisons"])
    lines = []
    for r in recalculated["comparisons"]:
        expect(re.fullmatch("[A-Za-z0-9_-]{1,32}",r["id"]))
        text = (f"Comparison {r['id']}: group A " + rate(*r["a"],r["rate_a"])
                + ", group B " + rate(*r["b"],r["rate_b"])
                + f"; difference A minus B {r['difference_a_minus_b']:.6g}.")
        if data["inference"] == "withheld":
            text += " Inference was withheld."
        else:
            if "pairs" in r:
                _,a,b,_ = r["pairs"]
                text += f" Exact McNemar test (A only: {a}, B only: {b})."
                low,high = r["difference_ci95_paired"]
                text += f" Conservative paired 95% CI [{low:.6g}, {high:.6g}]."
            else:
                low,high = r["difference_ci95_newcombe"]
                text += f" Newcombe 95% CI [{low:.6g}, {high:.6g}]."
            p = r["p_holm"]
            text += (f" Holm-adjusted p = {p:.6g}." if p is not None
                     else f" Holm-adjusted log10(p) = {r['log10_p_holm']:.8g}.")
            if r.get("methods_disagree"):
                low,high = r["difference_ci95_paired"]
                test = "below" if r["log10_p_holm"] < math.log10(.05) else "not below"
                ci = "excludes" if low > 0 or high < 0 else "includes"
                text += (f" The two methods disagree: the adjusted p is {test} 0.05 while the"
                         f" conservative interval {ci} 0. No direction is claimed.")
        lines.append(text)
    if data["inference"]!="withheld":
        lines.append(f"Holm adjustment covers only the {data['planned_count']} declared comparison(s).")
        lines.extend(stats_check.interval_notes(recalculated))  # r4 (SG-3)
    scope = data.get("scope")
    if scope is None:
        lines.append("The full comparison plan was not declared, so these results are not confirmatory.")
    elif len(scope["comparisons"]) > data["planned_count"]:
        if "basis" in scope:
            lines.append(f"This family is {data['planned_count']} of {len(scope['comparisons'])} planned"
                         f" comparisons, declared as a separate family: {scope['basis']}")
        else:
            lines.append(f"This family is {data['planned_count']} of {len(scope['comparisons'])} planned"
                         " comparisons with no recorded basis for a separate family.")
    lines.append("The design and family scope are self-reported.")
    return " ".join(lines)


def clustered(data, replayed=False):
    from study import fingerprint, checked_summary
    expect(data["phase"] in ("explore","confirm"))
    expect(data["output_sha256"]==fingerprint({k:v for k,v in data.items() if k!="output_sha256"}))
    expect(re.fullmatch("[a-f0-9]{64}",data["plan_sha256"]))
    if data["phase"]=="confirm":
        record=data["registration"]
        expect(isinstance(record,dict) and record["phase"]=="register")
        expect(record["plan_sha256"]==data["plan_sha256"] and record["code_sha256"]==data["code_sha256"])
        expect(record["files"]==[f["sha256"] for f in data["files"]])
    else:
        expect(data["registration"] is None)
    summary=checked_summary(data)
    expect(summary==data["summary"])
    total=sum(count(f,"rows") for f in data["files"])
    expect(all(re.fullmatch("[a-f0-9]{64}",f["sha256"]) for f in data["files"]))
    excluded=sum(count(data,k) for k in ("duplicate_rows","outside_split","outside_groups",
                                          "unknown_language","excluded_language","no_text","timeout_rows"))
    expect(total==excluded+sum(g["eligible"] for g in summary["groups"]))
    def ci(interval):
        if interval is None:
            return " Interval withheld."
        return f" Approximate IP-cluster bootstrap 95% CI [{interval[0]:.6g}, {interval[1]:.6g}]."
    phase="Exploratory" if data["phase"]=="explore" else (
        "Registered split" if replayed else "Unverified split")
    lines=[phase+" analysis of eligible conversations."]
    expect(len(data["group_totals"])==len(summary["groups"]))
    expect(sum(count(t,"rows") for t in data["group_totals"])==total-excluded+data["no_text"])
    for label,g,t in zip("AB",summary["groups"],data["group_totals"]):
        n,k=count(t,"turns"),count(t,"matched_turns")
        expect(g["eligible"]<=t["rows"] and n>=g["eligible"] and g["matched"]<=k<=n)
        expect(k-g["matched"]<=n-g["eligible"] and bool(g["matched"])==bool(k))
        value=rate(g["matched"],g["eligible"],g["fraction"])
        lines.append(f"Group {label}: {value} across {g['clusters']} IP clusters."+ci(g["ci95"])
                     + f" Including rows without eligible text: {g['matched']}/{t['rows']}."
                     + " Matching turns: "+rate(k,n,t["fraction_turns"])+".")
    lines.append("Longer conversations offer more chances for a match.")
    lines.append(concentration(summary))
    if summary["difference"] is not None:
        comparison=data["length_comparison"]
        lines.append(f"Unadjusted difference A minus B: {summary['difference']:.6g}."+
                     ci(summary["difference_ci95"]))
        if comparison["turn_difference"] is not None:
            lines.append(f"Turn-rate difference A minus B: {comparison['turn_difference']:.6g}.")
        estimate=comparison["standardized_difference"]
        if estimate is None:
            lines.append("No common eligible conversation lengths. Length adjustment was withheld.")
        else:
            lines.append(f"Descriptive difference standardized over {comparison['common_lengths']} "
                         f"shared length(s): {estimate:.6g}.")
            if comparison["status"]=="partial_overlap":
                lines.append("This estimate excludes lengths absent from either group.")
    return " ".join(x for x in lines if x)+breakdown(data)+settings(data)+caveats(data)


def concentration(summary):
    """Cluster diagnostics for every group, and why an interval was withheld (I-22)."""
    text=[]
    for label,g in zip("AB",summary["groups"]):
        if "largest_cluster_share" not in g or not g["eligible"]:
            continue
        line=(f"Group {label} cluster sizes: largest {g['max_cluster_size']}"
              f" ({g['largest_cluster_share']:.3g} of rows), coefficient of variation"
              f" {g['cluster_size_cv']:.3g}, effective clusters {g['effective_clusters']:.4g}")
        if g.get("largest_influence_share") is not None:
            line+=f", largest single-cluster share of jackknife variance {g['largest_influence_share']:.3g}"
        line+="."
        if g["ci95"] is None and g["interval_status"]!="pending":
            line+=f" Interval withheld: {g['interval_status'].replace('_',' ')}; the point estimate stands."
        text.append(line)
    return " ".join(text)


def render(data, *, replayed=False):
    if data.get("kind")=="cluster_study":
        expect("comparisons" not in data and "matched_rows" not in data)
        return clustered(data,replayed=replayed)
    if "comparisons" in data and "matched_rows" not in data:
        return comparisons(data)
    if "matched_rows" in data and "inference" not in data:
        return corpus(data)
    raise ValueError("unrecognized result")
