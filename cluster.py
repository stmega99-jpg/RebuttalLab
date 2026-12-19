"""Paired cluster resampling from a compressed histogram, without identifiers."""
import math
from statistics import NormalDist


def _bca(samples,estimate,deleted,freq):
    """BCa on the cluster scale. Each compressed deletion has multiplicity freq."""
    import numpy as np
    center=np.sum(freq*deleted)/freq.sum()
    residual=center-deleted
    moment2=np.sum(freq*residual**2)
    if not moment2 or np.ptp(deleted)<1e-15:
        return None,"degenerate_interval"
    # Do not let a handful of influential clusters determine the correction.
    if moment2**2 < 10*np.sum(freq*residual**4):
        return None,"few_influential_clusters"
    acceleration=np.sum(freq*residual**3)/(6*moment2**1.5)
    rank=(np.count_nonzero(samples<estimate)+.5*np.count_nonzero(samples==estimate))/len(samples)
    if not 0<rank<1:
        return None,"degenerate_interval"
    normal=NormalDist()
    bias=normal.inv_cdf(rank)
    adjusted=[]
    for q in (.025,.975):
        z=bias+normal.inv_cdf(q)
        if 1-acceleration*z<=0:
            return None,"unstable_correction"
        corrected=normal.cdf(bias+z/(1-acceleration*z))
        if min(corrected,1-corrected)*len(samples)<5:
            return None,"insufficient_bootstrap_tail"
        adjusted.append(corrected)
    low,high=np.quantile(samples,adjusted)
    if math.isclose(low,high,abs_tol=1e-15):
        return None,"degenerate_interval"
    return [float(low),float(high)],"estimated"


# Interval gates (I-22). Two stricter gates were tested and rejected (STUDY.md, PREREG-I22*.md):
# "first-prereg" held up to 98% of ordinary cases without fixing coverage, and "cv-candidate"
# failed its confirmation on fresh seeds. v2.2 therefore keeps the v2.1 thresholds and adds the
# diagnostics to every result. The rejected gates stay here only so that the tests can compare
# rules on the same draws.
RULES = {
    "v2.2": dict(min_clusters=50, min_effective=50, max_share=.10, max_cv=None, max_influence=None,
                 min_outcome=10),
    "first-prereg": dict(min_clusters=50, min_effective=50, max_share=.05, max_cv=None,
                         max_influence=.10, min_outcome=10),
    "cv-candidate": dict(min_clusters=50, min_effective=50, max_share=.10, max_cv=1.25,
                         max_influence=None, min_outcome=10),
}
RULES["v2.1"] = RULES["v2.2"]


def gate(g, rule):
    """Status before bootstrapping: 'pending' when an interval may be computed."""
    if rule is None:
        return "pending" if g["eligible"] and g["clusters"]>1 else "too_few_clusters"
    r=RULES[rule]
    if g["clusters"]<r["min_clusters"]:
        return "too_few_clusters"
    if (g["effective_clusters"]<r["min_effective"] or g["largest_cluster_share"]>r["max_share"]
            or r["max_cv"] is not None and g["cluster_size_cv"]>r["max_cv"]):
        return "concentrated_clusters"
    if r["max_influence"] is not None and (g["largest_influence_share"] is None
                                           or g["largest_influence_share"]>r["max_influence"]):
        return "influential_cluster"
    if min(g["positive_clusters"],g["negative_clusters"])<r["min_outcome"]:
        return "sparse_outcomes"
    return "pending"


def summarize(histogram, groups, seed, repetitions, rule="v2.2"):
    """rule=None skips the gates (simulation only); the BCa checks still apply."""
    import numpy as np
    if rule is not None and rule not in RULES:
        raise ValueError("Invalid cluster rule")
    if (type(groups) is not int or groups not in (1,2) or type(seed) is not int
            or not 0 <= seed < 2**63 or type(repetitions) is not int
            or not 1000 <= repetitions <= 20000 or not isinstance(histogram,list)):
        raise ValueError("Invalid cluster parameters")
    for row in histogram:
        if (not isinstance(row,list) or len(row)!=2*groups+1
                or any(type(v) is not int or not 0<=v<=2**31-1 for v in row)
                or not row[-1] or not sum(row[1:-1:2])
                or any(k>n for k,n in zip(row[:-1:2], row[1:-1:2]))):
            raise ValueError("Invalid cluster counts")
    if sum(row[-1] for row in histogram)>2**31-1:
        raise ValueError("Too many clusters")
    values=np.asarray(histogram,dtype=np.int64).reshape(-1,2*groups+1)
    freq=values[:,-1]
    matrix=values[:,:-1]
    total=int(freq.sum())
    output=dict(clusters=total,groups=[],shared_clusters=None, difference=None,
                difference_ci95=None,difference_status="not_applicable",invalid_draws=0,
                interval_status="estimated",interval_method="cluster_bca")
    for i in range(groups):
        hits, sizes=matrix[:,2*i],matrix[:,2*i+1]
        k,n=int(freq@hits),int(freq@sizes)
        active=int(freq@(sizes>0))
        positive=int(freq@(hits>0))
        negative=int(freq@(hits<sizes))
        largest=int(sizes.max(initial=0))
        effective=float(n**2/np.sum(freq*sizes.astype(float)**2)) if n else 0.
        # v2.2 (I-22): concentration and influence, reported whether or not an interval is shown.
        present=sizes>0
        cv=None
        if active:
            mean=n/active
            cv=float(np.sqrt(np.sum(freq[present]*(sizes[present]-mean)**2)/active)/mean)
        influence=None
        if active>1 and n and int(sizes.max(initial=0))<n:
            deleted=np.where(present,(k-hits)/np.where(present,n-sizes,1),k/n)
            center=np.sum(freq[present]*deleted[present])/active
            spread=(deleted-center)**2
            total_spread=float(np.sum(freq[present]*spread[present]))
            influence=float(spread[present].max()/total_spread) if total_spread>0 else None
        g=dict(matched=k,eligible=n,clusters=active,
            max_cluster_size=largest,positive_clusters=positive,negative_clusters=negative,
            effective_clusters=effective,largest_cluster_share=largest/n if n else None,
            cluster_size_cv=cv,largest_influence_share=influence,
            fraction=k/n if n else None, cluster_any_fraction=positive/active if active else None,
            ci95=None)
        g["interval_status"]=gate(g,rule) if n else "too_few_clusters"
        output["groups"].append(g)
    if groups==2:
        output["shared_clusters"]=int(freq@((matrix[:,1]>0)&(matrix[:,3]>0)))
        a,b=output["groups"]
        if a["eligible"] and b["eligible"]:
            output["difference"]=a["fraction"]-b["fraction"]
    if not any(g["interval_status"]=="pending" for g in output["groups"]):
        output["interval_status"]=output["groups"][0]["interval_status"]
        if groups==2:
            output["difference_status"]="group_interval_withheld"
        return output
    # Each draw selects entire clusters. A single multiplicity is used for both
    # arms, including any cluster that contributed rows to only one arm.
    rng=np.random.default_rng(seed)
    draws=np.full((repetitions,groups),np.nan)
    block=max(1,min(256,500000//len(freq)))
    for start in range(0,repetitions,block):
        weights=rng.multinomial(total,freq/total,size=min(block,repetitions-start))
        counts=weights@matrix
        valid=counts[:,1::2]>0
        output["invalid_draws"]+=int((~valid.all(axis=1)).sum())
        np.divide(counts[:,::2],counts[:,1::2],out=draws[start:start+len(weights)],where=valid)
    deleted={}
    for i,g in enumerate(output["groups"]):
        if g["interval_status"]=="pending":
            if np.isnan(draws[:,i]).any():
                g["interval_status"]="empty_group_in_bootstrap"
            else:
                deleted[i]=(g["matched"]-matrix[:,2*i])/(g["eligible"]-matrix[:,2*i+1])
                g["ci95"],g["interval_status"]=_bca(draws[:,i],g["fraction"],deleted[i],freq)
        if g["ci95"] is None and output["interval_status"]=="estimated":
            output["interval_status"]=g["interval_status"]
    if groups==2:
        if output["interval_status"]!="estimated":
            output["difference_status"]="group_interval_withheld"
        else:
            interval,status=_bca(draws[:,0]-draws[:,1],output["difference"],deleted[0]-deleted[1],freq)
            output["difference_ci95"]=interval
            output["difference_status"]=output["interval_status"]=status
    return output
