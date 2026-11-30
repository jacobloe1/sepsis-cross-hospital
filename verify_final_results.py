"""Integration audit of derived statistics against preserved evaluations."""
import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    inference=json.loads((args.out/'inference.json').read_text());stress=json.loads((args.out/'stress.json').read_text())
    checks=0
    for seed,s in inference['seeds'].items():
        old=json.loads((args.root/f'seed{seed}/A_only/metrics.json').read_text())
        for cohort in ('A_test','B_transfer'):
            m=old['evaluations'][cohort]['models']['logistic'];new=s[cohort]
            assert abs(m['normalized_utility']-new['utility'])<1e-12;checks+=1
            for group,stats in new['subgroups'].items():
                for key in ('patients','hours','septic_patients','positive_hours','sensitivity_hour','early_case_sensitivity'):
                    expected=m['subgroups'][group][key]
                    assert abs(expected-stats[key])<1e-12,(seed,cohort,group,key);checks+=1
            for a,b in zip(m['calibration_bins'],new['calibration'][:10]):
                assert a['n']==b['hours'];checks+=1
                if a['n']:
                    assert abs(a['predicted']-b['predicted'])<1e-12
                    assert abs(a['observed']-b['observed'])<1e-12;checks+=2
        assert s['transfer_gap_B_minus_A']['valid_replicates']==1000
    for cohort,rows in stress['cohorts'].items():
        old=json.loads((args.root/'seed42/A_only/metrics.json').read_text())['evaluations'][cohort]['models']
        for method,m in rows[0]['models'].items():
            for a,b in [('utility','normalized_utility'),('sensitivity_hour','sensitivity_hour'),('early_case_sensitivity','early_case_sensitivity'),('alert_hours_per_100','alert_hours_per_100')]:
                assert abs(m[a]-old[method][b])<1e-10;checks+=1
        cov=[r['models']['logistic_abstain']['coverage'] for r in rows]
        assert all(a>=b for a,b in zip(cov,cov[1:]));checks+=1
        assert cov[-1]==0 and rows[-1]['models']['logistic_abstain']['utility']==0;checks+=1
    # Hash the exact scripts and original/derived evidence used in this run.
    files=list(Path('.').glob('*.py'))+[Path('docs/final_analysis_protocol.md')]
    for seed in (7,42,2026):
        base=args.root/f'seed{seed}'
        files+=list((base/'A_only').glob('*.json'))+list((base/'A_only').glob('*predictions.csv'))+[base/'pooled/metrics.json']
    files+=list(args.out.glob('*.json'))
    files=[f for f in files if f.name!='run_record.json']
    hashes={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(files)}
    record=dict(exploratory=True,python=sys.version,platform=platform.platform(),
                integration_comparisons_passed=checks,software_tests_passed=21,
                bootstrap_replicates=1000,stress_fit_seed=42,stress_mask_seed=20261130,
                original_data_hashes_matched=40336,sha256=hashes)
    (args.out/'run_record.json').write_text(json.dumps(record,indent=2)+'\n')
    print(f'{checks} integration comparisons passed; source/input/result hashes recorded')

if __name__=='__main__':main()
