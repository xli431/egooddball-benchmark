# SPDX-License-Identifier: Apache-2.0
"""CPU replay of fixed score and outcome files. No model weights or network required."""
import argparse
import csv
import hashlib
import json
import math
import random
from itertools import groupby
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).with_name("assets")
SIGNALS = ("Clock", "Command gap", "Low motion")


def load(name):
    path = ROOT / (name + ".csv")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != json.loads((ROOT / "hashes.json").read_text())[name]:
        raise ValueError("Data checksum mismatch: " + name)
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def metrics(y, scores, alarms):
    """Average precision at distinct thresholds, ROC with half credit for ties."""
    pos, neg = sum(y), len(y)-sum(y)
    if not pos or not neg:
        return None
    seen = tp = 0
    ap = area = 0.0
    for _, group in groupby(sorted(zip(scores, y), reverse=True), key=lambda r:r[0]):
        labels = [v for _,v in group]
        p = sum(labels)
        n = len(labels)-p
        area += n*(tp+p/2)
        tp += p
        seen += len(labels)
        ap += p*tp/seen
    missed = sum(a == 0 and b == 1 for a,b in zip(alarms,y))
    fp = sum(alarms)-pos+missed
    tpr, fpr = 1-missed/pos, fp/neg
    return dict(n=len(y), positive=pos, auroc=area/(pos*neg), ap=ap/pos,
                recall=tpr, fpr=fpr, bacc=(1+tpr-fpr)/2, missed=missed,
                coverage=1-sum(alarms)/len(y))


def quantile(values, q):
    v = sorted(values)
    i = q*(len(v)-1)
    lo = math.floor(i)
    return v[lo] + (i-lo)*(v[math.ceil(i)]-v[lo])


def interval(y, candidate, clock):
    rng = random.Random(42)
    strata = [[(a-b)*(2*k-1) for a,b,t in zip(candidate,clock,y) if t==k]
              for k in (0,1)]
    draws = [sum(sum(rng.choices(s,k=len(s)))/len(s) for s in strata)/2 for _ in range(2000)]
    return [quantile(draws,q) for q in (.025,.975)]


def parse(rows, start, cal_n, total):
    if len(rows)!=total:
        raise ValueError("Incomplete cohort")
    for j,r in enumerate(rows):
        length, y = int(r["length"]), int(r["failure"])
        split = "CAL" if j < cal_n else "TEST"
        if (int(r["seed"]) != start+j or r["split"] != split or y not in (0,1)
                or not 1 <= length <= 150 or (y and length!=150)):
            raise ValueError("Invalid split, endpoint or seed order")
        seq = []
        for i,pair in enumerate(r["samples"].split()):
            gap, motion = map(int,pair.split(":"))
            if min(gap,motion)<0:
                raise ValueError("Negative distance")
            seq.append((10*i,gap/10,-motion/10))
        if len(seq) != (length+9)//10:
            raise ValueError("Missing or excess calls")
        yield split, length, y, seq


def push(name):
    spec = (713000,96,256) if name=="pusht" else (714000,384,1024)
    rows = list(parse(load(name),*spec))
    cal = [seq for split,_,y,seq in rows if split=="CAL" and not y]
    if len(cal)<5:
        return {"status":"insufficient successful CAL episodes"}
    thresholds = [quantile([max(s[i] for s in seq) for seq in cal],.95) for i in range(3)]
    result = dict(cal_n=spec[1], cal_success=len(cal), thresholds=thresholds, windows={})
    for window,limit in [("full",15),("before50",5),("unfinished50",5)]:
        data = [(y,seq[:limit]) for split,length,y,seq in rows if split=="TEST"
                and (window!="unfinished50" or length>50)]
        labels = [y for y,_ in data]
        out = {}
        for k,method in enumerate(SIGNALS):
            scores = [max(s[k] for s in seq) for _,seq in data]
            flags = [int(x>thresholds[k]) for x in scores]
            if not k:
                clock = flags
            m = metrics(labels,scores,flags)
            if m:
                m["delta"] = m["bacc"]-out["Clock"]["bacc"] if k else 0.
                m["ci95"] = interval(labels,flags,clock) if k else [0.,0.]
            out[method] = m
        result["windows"][window] = out
    return result


def ur3():
    rows=load("ur3")
    results={}
    for target in ("Robot_ProtectiveStop","grip_lost"):
        sub=[r for r in rows if r["target"]==target]
        y=[int(r["label"]) for r in sub]
        results[target]={}
        for col in ("tool_current","all_currents","physical_multimodal"):
            results[target][col]=metrics(y,[float(r[col]) for r in sub],
                                        [int(r[col+"_alarm"]) for r in sub])
    return results


def paired():
    rows=load("paired")
    a,b = zip(*[(int(r["act_success"]),int(r["dp_success"])) for r in rows])
    delta=[y-x for x,y in zip(a,b)]
    rng=random.Random(42)
    boot=[mean(rng.choices(delta,k=len(rows))) for _ in range(2000)]
    return dict(n=len(rows),ACT=sum(a),Diffusion=sum(b),ACT_only=delta.count(-1),
                Diffusion_only=delta.count(1),difference=mean(delta),
                ci95=[quantile(boot,q) for q in (.025,.975)])


def run(suite="all"):
    out={"version":"EO-replay-1","status":"author replay"}
    if suite in ("pusht","all"):
        out.update(pilot=push("pusht"),replication=push("replication"),paired=paired())
    if suite in ("ur3","all"):
        out["ur3"]=ur3()
    return out


def table(report):
    lines = ["group,method,n,positive,auroc,ap,recall,fpr,bacc,missed,delta,lo95,hi95"]
    for key in ("pilot","replication","ur3"):
        entry = report.get(key,{})
        for g,methods in entry.get("windows",entry).items():
            if not isinstance(methods,dict):
                continue
            for method,r in methods.items():
                if r is None:
                    continue
                vals = [r[k] for k in ("n","positive","auroc","ap","recall","fpr","bacc","missed")]
                vals += [r.get("delta"), *r.get("ci95",[None,None])]
                lines.append(",".join([key+"/"+g,method]+[
                    "" if v is None else f"{v:.6f}" if isinstance(v,float) else str(v) for v in vals]))
    return "\n".join(lines)+"\n"


def main(argv):
    p=argparse.ArgumentParser(prog="egooddball benchmark")
    p.add_argument("--suite", choices=["pusht","ur3","all"],default="all")
    p.add_argument("--output",type=Path)
    a=p.parse_args(argv)
    report=run(a.suite)
    body=json.dumps(report,indent=2,allow_nan=False)+"\n"
    print(body)
    if a.output:
        a.output.mkdir(parents=True,exist_ok=False)
        (a.output/"results.json").write_text(body,encoding="utf-8")
        (a.output/"metrics.csv").write_text(table(report),encoding="utf-8")
