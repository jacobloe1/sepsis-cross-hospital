"""Verify final audit patients against the immutable saved cohort manifest."""
import argparse,json
from pathlib import Path


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    metadata=json.loads((args.out/'patient_metadata.json').read_text())
    source=json.loads((args.root/'seed42/cohort_manifest.json').read_text())
    assert len(source)==len(metadata)==40336
    for row in source:
        m=metadata[row['id']]
        assert row['sha256']==m['sha256'] and row['hours']==m['hours'],row['id']
    manifest=json.loads((args.root/'seed42/A_only/split_manifest.json').read_text())
    vals=[metadata[v['id']] for v in manifest['test']]
    import numpy as np
    summary=dict(patients=len(vals),septic_patients=sum(v['septic'] for v in vals),
        hours=sum(v['hours'] for v in vals),patient_prevalence=sum(v['septic'] for v in vals)/len(vals),
        hour_prevalence=sum(v['positive_hours'] for v in vals)/sum(v['hours'] for v in vals),
        age_median=float(np.median([v['age'] for v in vals])),completeness_median=float(np.median([v['completeness'] for v in vals])),
        stay_hours_median=float(np.median([v['hours'] for v in vals])))
    result=dict(patient_hashes_matched=len(source),saved_manifest=str(args.root/'seed42/cohort_manifest.json'),seed42_A_test_case_mix=summary)
    (args.out/'input_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
