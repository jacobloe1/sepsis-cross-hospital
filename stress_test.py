"""Recorded-availability audit and exploratory frozen-model vital-dropout test."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from core import DYNAMIC, STATIC, VITALS, read_patient, sirs
from evaluation import utility_parts
from final_analysis import interval, divide


def matrix(rows):
    return np.array([[np.nan if r[c] is None else r[c] for c in DYNAMIC+STATIC] for r in rows],float)


def features(raw,model):
    """Vectorized version of core.raw_features + saved Preprocessor.transform."""
    current=raw[:,:34]
    seen=~np.isnan(current)
    indices=np.maximum.accumulate(np.where(seen,np.arange(len(raw))[:,None],-1),axis=0)
    last=current[np.maximum(indices,0),np.arange(34)]
    last[indices<0]=np.nan
    x=np.concatenate([current,last,(~seen).astype(float),raw[:,34:]],axis=1)
    x=np.where(np.isnan(x),model['medians'],x)
    return np.clip((x-model['means'])/model['scales'],-10,10)


def probabilities(raw,model):
    z=np.einsum('ij,j->i',features(raw,model),np.asarray(model['weights']))+model['bias']
    z=np.clip(z,-35,35)
    calibrated=np.asarray(model['calibration_weights'])[0]*z+model['calibration_bias']
    return 1/(1+np.exp(-np.clip(calibrated,-35,35)))


def gate(raw,cutoff):
    vital=raw[:,[DYNAMIC.index(c) for c in VITALS]]
    last=np.maximum.accumulate(np.where(~np.isnan(vital),np.arange(len(raw))[:,None],-1000000),axis=0)
    missing=(np.arange(len(raw))[:,None]-last>=6).mean(axis=1)
    return (missing==1)|(missing>cutoff)


def totals(y,pred,abstain):
    u,best,inactive=utility_parts(y.tolist(),pred.tolist())
    onset=int(np.argmax(y))+6
    early=bool(y.any()) and any(pred[t] and onset-12<=t<=onset for t in range(len(y)))
    return [u-inactive,best-inactive,int((y*pred).sum()),int(y.sum()),int(early),int(y.any()),int(pred.sum()),len(y),int(abstain.sum())]


def audit(data,out):
    metadata={};cohorts={}
    for h in ('A','B'):
        observation=np.zeros(34,int);hours=0
        files=sorted((data/f'training_set{h}').rglob('*.psv'))
        if not files: raise ValueError(f'No hospital {h} files')
        for i,path in enumerate(files):
            patient=read_patient(path,h);raw=matrix(patient['rows']);y=patient['labels'];first=patient['rows'][0]
            observed=(~np.isnan(raw[:,:34])).sum(axis=0);observation+=observed;hours+=len(y)
            unit='1' if first['Unit1']==1 else ('2' if first['Unit2']==1 else 'unknown')
            metadata[patient['id']]=dict(age=first['Age'],sex=first['Gender'],unit=unit,hours=len(y),
                septic=bool(any(y)),positive_hours=sum(y),completeness=float(observed.sum()/(34*len(y))),
                no_recent_vitals_hours=int(gate(raw,1).sum()),sha256=patient['sha256'])
            if i%5000==0: print(f'audit {h}: {i}/{len(files)}',flush=True)
        vals=[v for pid,v in metadata.items() if pid.startswith(h+':')]
        def distribution(key):
            a=np.asarray([v[key] for v in vals if v[key] is not None],float)
            return dict(n=len(a),q25_median_q75=np.quantile(a,[.25,.5,.75]).tolist())
        cohorts[h]=dict(patients=len(vals),hours=hours,septic_patients=sum(v['septic'] for v in vals),
            patient_prevalence=sum(v['septic'] for v in vals)/len(vals),hour_prevalence=sum(v['positive_hours'] for v in vals)/hours,
            age=distribution('age'),stay_hours=distribution('hours'),completeness=distribution('completeness'),
            no_recent_vitals_fraction=sum(v['no_recent_vitals_hours'] for v in vals)/hours,
            sex={str(key):sum(v['sex']==key for v in vals) for key in (0.,1.,None)},
            unit={key:sum(v['unit']==key for v in vals) for key in ('1','2','unknown')},
            observed_fraction_by_variable={c:float(n/hours) for c,n in zip(DYNAMIC,observation)})
    (out/'patient_metadata.json').write_text(json.dumps(metadata,allow_nan=False)+'\n')
    (out/'case_mix.json').write_text(json.dumps(cohorts,indent=2,allow_nan=False)+'\n')
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--audit-only',action='store_true');args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    if not (args.out/'patient_metadata.json').exists(): audit(args.data,args.out)
    if args.audit_only:return
    saved=args.root/'seed42/A_only';model=json.loads((saved/'model.json').read_text())
    metadata=json.loads((args.out/'patient_metadata.json').read_text())
    manifest=json.loads((saved/'split_manifest.json').read_text())
    cohorts={'A_test':[v['id'] for v in manifest['test']], 'B_transfer':sorted(pid for pid in metadata if pid.startswith('B:'))}
    levels=(0,.25,.5,.75,1);result=dict(exploratory=True,seed=42,mask_seed=20261130,
        levels=list(levels),mechanism='nested independent observation dropout of seven vitals; one mask realization; frozen A-only fit and threshold',cohorts={})
    for cohort,ids in cohorts.items():
        caches={(level,method):[] for level in levels for method in ('logistic','logistic_abstain','sirs')}
        for i,pid in enumerate(ids):
            h,name=pid.split(':');path=args.data/f'training_set{h}'/f'{name}.psv'
            patient=read_patient(path,h)
            if patient['sha256']!=metadata[pid]['sha256']:raise ValueError(f'Data changed: {pid}')
            raw=matrix(patient['rows']);y=np.asarray(patient['labels'])
            maskseed=int.from_bytes(hashlib.sha256(f'20261130:{pid}'.encode()).digest()[:8],'little')
            uniforms=np.random.default_rng(maskseed).random((len(raw),len(VITALS)))
            columns=[DYNAMIC.index(c) for c in VITALS]
            for level in levels:
                corrupted=raw.copy();v=corrupted[:,columns].copy();v[uniforms<level]=np.nan;corrupted[:,columns]=v
                scores=probabilities(corrupted,model);abstain=gate(corrupted,model['recent_vitals95'])
                pred=(scores>=model['threshold']).astype(int)
                for method in ('logistic','logistic_abstain','sirs'):
                    if method=='logistic':chosen=pred
                    elif method=='logistic_abstain':chosen=pred*(~abstain)
                    else:
                        rows=[{c:None if np.isnan(x) else float(x) for c,x in zip(DYNAMIC+STATIC,row)} for row in corrupted]
                        chosen=np.array(list(sirs(rows)))
                    caches[(level,method)].append(totals(y,chosen,abstain if method=='logistic_abstain' else np.zeros(len(y))))
            if i%2000==0:print(f'stress {cohort}: {i}/{len(ids)}',flush=True)
        output=[]
        for level in levels:
            row=dict(dropout_probability=level,models={})
            for method in ('logistic','logistic_abstain','sirs'):
                stats=np.asarray(caches[(level,method)]);t=stats.sum(axis=0)
                row['models'][method]=dict(utility=t[0]/t[1],sensitivity_hour=t[2]/t[3],early_case_sensitivity=t[4]/t[5],
                    alert_hours_per_100=100*t[6]/t[7],coverage=1-t[8]/t[7],patients=len(stats),hours=int(t[7]))
            # Paired gate-vs-raw utility uncertainty under the same dropout realization.
            a=np.asarray(caches[(level,'logistic')]);b=np.asarray(caches[(level,'logistic_abstain')])
            rng=np.random.default_rng(42);draw=[]
            for start in range(0,1000,25):
                indices=rng.integers(0,len(a),size=(25,len(a)))
                draw.extend(divide(b[indices][:,:,0].sum(axis=1)-a[indices][:,:,0].sum(axis=1),a[indices][:,:,1].sum(axis=1)))
            row['gate_minus_raw_utility']=dict(point=row['models']['logistic_abstain']['utility']-row['models']['logistic']['utility'],**interval(draw))
            output.append(row)
        result['cohorts'][cohort]=output
        # Zero-dropout equivalence is an integration test of vectorized inference.
        expected=json.loads((saved/'metrics.json').read_text())['evaluations'][cohort]['models']
        for method in ('logistic','logistic_abstain','sirs'):
            for old,new in [('normalized_utility','utility'),('sensitivity_hour','sensitivity_hour'),('early_case_sensitivity','early_case_sensitivity')]:
                if abs(expected[method][old]-output[0]['models'][method][new])>1e-10:raise AssertionError(f'Baseline mismatch {cohort} {method} {old}')
        print(f'{cohort}: zero-dropout metrics match saved results',flush=True)
    (args.out/'stress.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('Saved stress.json',flush=True)

if __name__=='__main__':main()
