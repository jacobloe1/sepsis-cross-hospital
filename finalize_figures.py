"""Create scientific figures and a machine-readable final evidence summary."""
import argparse
import json
import statistics
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args();out=args.out
    inference=json.loads((out/'inference.json').read_text());mix=json.loads((out/'case_mix.json').read_text());stress=json.loads((out/'stress.json').read_text())
    colors={'A_test':'#237c72','B_transfer':'#b84c43'}
    fig,ax=plt.subplots(figsize=(7,3.3),layout='constrained')
    for i,seed in enumerate(('7','42','2026')):
        s=inference['seeds'][seed]
        points=[s['A_test']['utility'],s['B_transfer']['utility'],s['pooled_random']['normalized_utility']]
        ax.plot(range(3),points,marker='o',label=f'Seed {seed}')
    ax.set(xticks=range(3),xticklabels=['A holdout','B transfer','Pooled random'],ylabel='Normalized utility',title='Saved fits: transfer gap and separate pooled experiment')
    ax.legend();ax.grid(axis='y',alpha=.25);fig.savefig(out/'utility_comparison.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(9,3.7),layout='constrained')
    for cohort in colors:
        bins=inference['seeds']['42'][cohort]['calibration'][:10]
        b=[x for x in bins if x['hours'] and x['observed_interval']['ci95'][0] is not None]
        x=np.array([v['predicted'] for v in b]);y=np.array([v['observed'] for v in b]);ci=np.array([v['observed_interval']['ci95'] for v in b])
        axes[0].errorbar(x,y,yerr=np.maximum(0,np.array([y-ci[:,0],ci[:,1]-y])),fmt='o-',color=colors[cohort],label=cohort,capsize=3)
        axes[1].plot([v['low']+.05 for v in b],[v['hours'] for v in b],'o-',color=colors[cohort],label=cohort)
        for v in b:
            if v['hours']<1000:axes[0].annotate(f"{v['patients']} pts",(v['predicted'],v['observed']),fontsize=6,xytext=(0,5),textcoords='offset points')
    axes[0].plot([0,1],[0,1],'--',color='gray');axes[0].set(xlim=(0,1),ylim=(0,1),xlabel='Mean predicted risk',ylabel='Observed positive-hour fraction',title='Seed 42: patient bootstrap 95% intervals')
    axes[1].set(yscale='log',xlabel='Risk-bin midpoint',ylabel='Hours (log scale)',title='Bin support; sparse bins remain uncertain')
    for ax in axes:ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.savefig(out/'calibration.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(9,3.4),layout='constrained')
    for cohort in colors:
        rows=stress['cohorts'][cohort];x=[100*r['dropout_probability'] for r in rows]
        for method,style in [('logistic','-'),('logistic_abstain','--'),('sirs',':')]:
            axes[0].plot(x,[r['models'][method]['utility'] for r in rows],style,marker='o',color=colors[cohort],label=f'{cohort[0]}: '+{'logistic':'LR','logistic_abstain':'gated LR','sirs':'SIRS'}[method])
        axes[1].plot(x,[100*r['models']['logistic_abstain']['coverage'] for r in rows],'o-',color=colors[cohort],label=cohort)
    axes[0].set(xlabel='Suppressed vital observations (%)',ylabel='Normalized utility',title='Exploratory dropout: frozen seed-42 fit')
    axes[1].set(xlabel='Suppressed vital observations (%)',ylabel='Prediction coverage (%)',ylim=(0,105),title='Missingness gate coverage')
    for ax in axes:ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.savefig(out/'dropout_stress.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,3.5),layout='constrained')
    keys=list(inference['seeds']['42']['B_transfer']['subgroups'])
    for j,seed in enumerate(('7','42','2026')):
        gs=inference['seeds'][seed]['B_transfer']['subgroups'];y=np.arange(len(keys))+(j-1)*.2
        point=np.array([gs[k]['gap_to_overall']*100 for k in keys]);ci=np.array([gs[k]['gap_interval']['ci95'] for k in keys])*100
        ax.errorbar(point,y,xerr=np.maximum(0,np.array([point-ci[:,0],ci[:,1]-point])),fmt='o',label=f'Seed {seed}',capsize=2,markersize=3)
    ax.axvline(0,color='gray');ax.axvline(-10,color='red',linestyle=':');ax.set(yticks=range(len(keys)),yticklabels=keys,xlabel='Hourly sensitivity gap to overall B (percentage points)',title='Pointwise patient-bootstrap 95% intervals')
    ax.legend(fontsize=7);ax.tick_params(axis='y',labelsize=7);fig.savefig(out/'subgroup_gaps.png',dpi=180);plt.close(fig)
    lines=['# Final exploratory evidence','', 'All follow-up analyses are exploratory because Hospital B was already inspected. Models and thresholds are frozen; intervals are conditional on those fits, not retraining or new-hospital intervals.','','## Transfer and pooled comparison','','| Seed | A utility | B utility | B minus A (95% CI) | Pooled utility |','|---|---:|---:|---|---:|']
    for seed,s in inference['seeds'].items():
        ci=s['transfer_gap_B_minus_A']['ci95'];lines.append(f"| {seed} | {s['A_test']['utility']:.4f} | {s['B_transfer']['utility']:.4f} | {s['transfer_gap_B_minus_A']['point']:.4f} [{ci[0]:.4f}, {ci[1]:.4f}] | {s['pooled_random']['normalized_utility']:.4f} |")
    lines+=['','The A and B bootstrap samples are independent patients. Pooled random fitting includes B development data and differs in exposure and case mix; this is not an isolated causal estimate of splitting strategy. Three-seed sample SD is distinct from these bootstrap intervals.','','## Case mix and recorded availability','','| Measure | A (full cohort) | B (full cohort) |','|---|---:|---:|']
    for label,a,b in [('Patients',mix['A']['patients'],mix['B']['patients']),('Ever-positive patients (%)',100*mix['A']['patient_prevalence'],100*mix['B']['patient_prevalence']),('Positive hours (%)',100*mix['A']['hour_prevalence'],100*mix['B']['hour_prevalence']),('Median age',mix['A']['age']['q25_median_q75'][1],mix['B']['age']['q25_median_q75'][1]),('Median stay hours',mix['A']['stay_hours']['q25_median_q75'][1],mix['B']['stay_hours']['q25_median_q75'][1]),('Median completeness (%)',100*mix['A']['completeness']['q25_median_q75'][1],100*mix['B']['completeness']['q25_median_q75'][1])]:lines.append(f'| {label} | {a:.2f} | {b:.2f} |')
    lines+=['','Observation frequency means nonmissing hourly records, not the number of actual clinical measurements. See case_mix.json for all 34 variables and demographic/unit counts. These comparisons identify possible explanations, not causes.','','## Subgroups','','| Seed | B unit-2 sensitivity | Gap to overall B (95% CI), percentage points | Septic patients |','|---|---:|---|---:|']
    for seed,s in inference['seeds'].items():
        g=s['B_transfer']['subgroups']['unit:2'];ci=g['gap_interval']['ci95'];lines.append(f"| {seed} | {100*g['sensitivity_hour']:.1f}% | {100*g['gap_to_overall']:.2f} [{100*ci[0]:.2f}, {100*ci[1]:.2f}] | {g['septic_patients']} |")
    lines+=['','Intervals are pointwise, unadjusted, patient-clustered and reuse draws for subgroup and overall. Groups overlap. A point estimate exceeding the ten-point proposed deficit is not proof the true deficit exceeds ten points. Full hourly and early-case sensitivity intervals/counts are in inference.json.','','## Calibration','','| Cohort | Risk bin | Hours | Patients | Predicted | Observed (95% CI) |','|---|---|---:|---:|---:|---|']
    for cohort in ('A_test','B_transfer'):
        for b in inference['seeds']['42'][cohort]['calibration']:
            if b['hours'] and (b['bin']=='threshold_region' or b['low']==.3):
                ci=b['observed_interval']['ci95'];lines.append(f"| {cohort} | {b['bin']} | {b['hours']} | {b['patients']} | {b['predicted']:.4f} | {b['observed']:.4f} [{ci[0]:.4f}, {ci[1]:.4f}] |")
    lines+=['','Threshold region is [0.5t, 2t), where t is the A-tuned probability threshold. Ten-bin ECE can hide higher-risk failures. Intervals resample whole patients, not hours. Sparse/single-patient bins cannot establish adequate calibration.','','## Controlled vital-dropout stress','','| Cohort | Suppressed | LR utility | Gated utility | SIRS utility | LR sensitivity | Gated coverage | Gate minus LR utility (95% CI) |','|---|---:|---:|---:|---:|---:|---:|---|']
    for cohort,rows in stress['cohorts'].items():
        for r in rows:
            m=r['models'];ci=r['gate_minus_raw_utility']['ci95'];lines.append(f"| {cohort} | {100*r['dropout_probability']:.0f}% | {m['logistic']['utility']:.4f} | {m['logistic_abstain']['utility']:.4f} | {m['sirs']['utility']:.4f} | {100*m['logistic']['sensitivity_hour']:.1f}% | {100*m['logistic_abstain']['coverage']:.1f}% | {r['gate_minus_raw_utility']['point']:.4f} [{ci[0]:.4f}, {ci[1]:.4f}] |")
    lines+=['','All patients/hours remain in denominators. Other inputs and labels are unchanged. The SIRS comparator sees the same corrupted vitals. Zero-dropout metrics match saved original revised results within 1e-10. One nested independent mask per patient tests observation dropout only: it does not simulate a validated hospital mechanism, missing-not-at-random shift, or clinical intervention. Bootstrap intervals do not include mask or retraining uncertainty.','','## Supported conclusion','','In this two-hospital retrospective experiment, capped logistic regression improves normalized utility over a partial SIRS rule but loses utility on transfer. Pooled random performance is higher than transfer performance, with confounding from B development exposure and cohort composition. Subgroup/calibration failures and the dropout experiment narrow reliance; the results do not establish clinical safety, benefit, or a generally useful abstention policy.','','## Interpretation of the stress result', '', 'The gate reduces utility at 75% suppression on both cohorts, with paired conditional intervals excluding zero. Raw utility is non-monotonic despite decreasing hourly sensitivity, so an improved composite score under some corruption levels does not establish robustness. The other inputs, case mix, changing alert burden and score definition remain relevant. A zero-coverage policy is no model service, not evidence of safe deferral.', '', '## Remaining limits','','Only two hospitals; no independent fresh validation after B inspection; 50,000-hour fit/preprocessing cap; heuristic partial SIRS; no clinical review; pointwise subgroup intervals; no causal attribution, prospective outcomes or actual notification workflow. Boosted trees and training-cap/convergence sensitivity remain unimplemented. The independent dropout stress uses one saved fit and one mask realization.']
    (out/'findings.md').write_text('\n'.join(lines)+'\n')
    print('Figures and findings saved')

if __name__=='__main__':main()
