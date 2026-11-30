"""Exploratory fixed-fit analyses; see docs/final_analysis_protocol.md."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from evaluation import utility_parts


def interval(values):
    values = np.asarray(values)
    good = values[np.isfinite(values)]
    return dict(ci95=np.quantile(good, [.025, .975]).tolist() if len(good) else [None, None],
                valid_replicates=len(good))


def divide(a, b):
    return np.divide(a, b, out=np.full(np.broadcast(a, b).shape, np.nan), where=np.asarray(b) != 0)


def read_stats(path, groups, threshold):
    """Patient additive sufficient statistics preserve temporal dependence."""
    stats, ids = [], []
    with path.open() as f:
        for pid, rows in itertools.groupby(csv.DictReader(f), lambda r: r['patient_id']):
            rows = list(rows)
            y = np.array([int(r['label']) for r in rows])
            s = np.array([float(r['probability']) for r in rows])
            pred = np.array([int(r['logistic']) for r in rows])
            u, best, inactive = utility_parts(y.tolist(), pred.tolist())
            onset = int(np.argmax(y)) + 6
            detected = int(bool(y.any()) and any(pred[t] and onset-12 <= t <= onset for t in range(len(y))))
            # utility numerator/denominator, TP, positives, early detection, septic,
            # patient count, hours, then count/positives/sum-score/patient-bin flag.
            row = [u-inactive, best-inactive, int((y*pred).sum()), int(y.sum()), detected, int(y.any()), 1, len(y)]
            for i in range(11):
                mask = (np.minimum((s*10).astype(int), 9) == i) if i < 10 else ((s >= threshold*.5) & (s < threshold*2))
                row.extend([int(mask.sum()), int(y[mask].sum()), float(s[mask].sum()), int(mask.any())])
            stats.append(row); ids.append(pid)
    return ids, np.asarray(stats, float), np.asarray([groups[pid] for pid in ids])


def bootstrap_cohort(stats, groups, nboot, seed):
    keys = sorted(set(groups.flatten()))
    memberships = np.array([[key in row for key in keys] for row in groups], float)
    # Group totals: TP, positive hours, detected patients, septic patients, n patients, hours.
    gstats = np.einsum('ng,nk->ngk', memberships, stats[:, 2:8]).reshape(len(stats), -1)
    allstats = np.concatenate([stats, gstats], axis=1)
    rng = np.random.default_rng(seed)
    draws = []
    # Multinomial counts are exactly whole-patient bootstrap multiplicities.
    for start in range(0, nboot, 25):
        counts = rng.multinomial(len(stats), np.full(len(stats), 1/len(stats)), size=min(25,nboot-start))
        draws.append(np.einsum('bn,nk->bk', counts, allstats, optimize=False))
    sums = np.concatenate(draws)
    overall = divide(sums[:, 2], sums[:, 3])
    subgroup_results = {}
    for j, key in enumerate(keys):
        point = gstats.sum(axis=0).reshape(len(keys),6)[j]
        d = sums[:, stats.shape[1]:].reshape(nboot,len(keys),6)[:,j,:]
        subgroup_results[key] = dict(patients=int(point[4]), hours=int(point[5]), septic_patients=int(point[3]),
            positive_hours=int(point[1]), sensitivity_hour=float(divide(point[0],point[1])),
            early_case_sensitivity=float(divide(point[2],point[3])),
            sensitivity_interval=interval(divide(d[:,0],d[:,1])),
            early_case_interval=interval(divide(d[:,2],d[:,3])),
            gap_to_overall=float(divide(point[0],point[1])-divide(stats[:,2].sum(),stats[:,3].sum())),
            gap_interval=interval(divide(d[:,0],d[:,1])-overall))
    bins=[]
    for j in range(11):
        offset=8+j*4
        point=stats[:,offset:offset+4].sum(axis=0)
        d=sums[:,offset:offset+4]
        bins.append(dict(bin=str(j) if j<10 else 'threshold_region', low=j/10 if j<10 else None,
            high=(j+1)/10 if j<10 else None, hours=int(point[0]), positive_hours=int(point[1]), patients=int(point[3]),
            observed=float(divide(point[1],point[0])), predicted=float(divide(point[2],point[0])),
            observed_interval=interval(divide(d[:,1],d[:,0])),
            calibration_gap=float(divide(point[2]-point[1],point[0])),
            gap_interval=interval(divide(d[:,2]-d[:,1],d[:,0]))))
    return dict(utility=float(divide(stats[:,0].sum(), stats[:,1].sum())),
                utility_interval=interval(divide(sums[:,0],sums[:,1])),subgroups=subgroup_results, calibration=bins), divide(sums[:,0],sums[:,1])


def clean(obj):
    if isinstance(obj, dict): return {k:clean(v) for k,v in obj.items()}
    if isinstance(obj,list): return [clean(v) for v in obj]
    if isinstance(obj,float) and not np.isfinite(obj): return None
    return obj


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--metadata',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--bootstrap',type=int,default=1000)
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    metadata=json.loads(args.metadata.read_text())
    output=dict(exploratory=True,bootstrap_replicates=args.bootstrap,
                method='whole-patient multinomial bootstrap; fixed fits; independent A/B; pointwise linear percentile CI; excludes retraining and multiple-comparison correction',seeds={})
    for seed in (7,42,2026):
        base=args.root/f'seed{seed}'
        model=json.loads((base/'A_only/model.json').read_text());cut=model['completeness_cut']
        groups={pid:[f'age:{"unknown" if v["age"] is None else ("under65" if v["age"]<65 else "65plus")}',
                     f'sex:{"unknown" if v["sex"] is None else int(v["sex"])}',f'unit:{v["unit"]}',
                     f'completeness:{"below_training_median" if v["completeness"]<cut else "at_or_above_training_median"}'] for pid,v in metadata.items()}
        result={}; samples={}
        for j,cohort in enumerate(('A_test','B_transfer')):
            print(f'seed{seed}: {cohort} bootstrap',flush=True)
            ids,stats,g=read_stats(base/'A_only'/f'{cohort}_predictions.csv',groups,model['threshold'])
            result[cohort],samples[cohort]=bootstrap_cohort(stats,g,args.bootstrap,seed+j*100000)
        delta=samples['B_transfer']-samples['A_test']
        result['transfer_gap_B_minus_A']=dict(point=result['B_transfer']['utility']-result['A_test']['utility'],**interval(delta))
        pooled=json.loads((base/'pooled/metrics.json').read_text())
        result['pooled_random']=pooled['evaluations']['pooled_random_test']['models']['logistic']
        result['threshold']=model['threshold'];output['seeds'][str(seed)]=result
    (args.out/'inference.json').write_text(json.dumps(clean(output),indent=2,allow_nan=False)+'\n')
    print('Saved inference.json',flush=True)

if __name__=='__main__': main()
