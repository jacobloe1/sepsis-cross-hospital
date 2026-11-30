"""Generate final-report tables and stress interpretation from saved analyses."""
import json
from pathlib import Path


def main():
    root=Path(__file__).resolve().parent
    results=root/'results/final_exploratory';report=root/'reports/final'
    data=json.loads((results/'inference.json').read_text());stress=json.loads((results/'stress.json').read_text())
    lines=[r'\begin{table}[!ht]',r'\centering\small',r'\begin{tabular}{lrrrr}',r'\toprule',r'Seed & A utility & B utility & B$-$A [95\% CI] & Pooled utility\\',r'\midrule']
    for seed,s in data['seeds'].items():
        g=s['transfer_gap_B_minus_A'];lo,hi=g['ci95']
        lines.append(f"{seed} & {s['A_test']['utility']:.4f} & {s['B_transfer']['utility']:.4f} & {g['point']:.4f} [{lo:.4f},{hi:.4f}] & {s['pooled_random']['normalized_utility']:.4f}"+r'\\')
    lines += [r'\bottomrule',r'\end{tabular}',r'\caption{Frozen logistic fits. B$-$A intervals independently resample whole patients in each hospital (1,000 replicates); they are conditional on each fit. The separate pooled model includes B development patients.}',r'\end{table}']
    (report/'transfer_table.tex').write_text('\n'.join(lines)+'\n')
    lines=[r'\begin{table}[!ht]',r'\centering\small',r'\begin{tabular}{lrr}',r'\toprule',r'Seed & B unit-2 sensitivity & Gap to overall B [95\% CI], pp\\',r'\midrule']
    for seed,s in data['seeds'].items():
        g=s['B_transfer']['subgroups']['unit:2'];lo,hi=g['gap_interval']['ci95']
        lines.append(f"{seed} & {100*g['sensitivity_hour']:.1f}\\% & {100*g['gap_to_overall']:.2f} [{100*lo:.2f},{100*hi:.2f}]"+r'\\')
    lines += [r'\bottomrule',r'\end{tabular}',r'\caption{Pointwise subgroup-minus-overall hourly sensitivity differences; intervals reuse patient draws for subgroup and overall.}',r'\label{tab:groups}',r'\end{table}']
    (report/'subgroup_table.tex').write_text('\n'.join(lines)+'\n')
    b=stress['cohorts']['B_transfer'];middle=b[2];end=b[-1]
    text=(f"On B at 50\\% suppression, raw/gated utility is {middle['models']['logistic']['utility']:.4f}/{middle['models']['logistic_abstain']['utility']:.4f}, "
          f"with {100*middle['models']['logistic_abstain']['coverage']:.1f}\\% coverage. At 75\\%, the gate reduces utility on both cohorts "
          "(paired intervals exclude zero). At 100\\%, coverage and gated utility are zero. Raw utility is non-monotonic while sensitivity declines: "
          "a higher score alone does not establish robustness. Mask/retraining uncertainty and real hospital missingness mechanisms remain untested.")
    (report/'stress_interpretation.tex').write_text(text+'\n')

if __name__=='__main__':main()
