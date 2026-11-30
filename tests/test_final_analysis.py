"""Numerical equivalence and bootstrap edge cases for exploratory analyses."""
import unittest
import numpy as np
from core import DYNAMIC, STATIC, Logistic, Preprocessor, recent_vital_missingness
from final_analysis import divide, interval, bootstrap_cohort
from stress_test import features, probabilities, matrix, gate


class FinalAnalysisTests(unittest.TestCase):
    def test_vector_inference_matches_causal_pipeline(self):
        rows=[]
        for t in range(15):
            row={c:None for c in DYNAMIC+STATIC}
            row.update(HR=80.+t if t%3==0 else None, Temp=37. if t==8 else None,Age=64.,Gender=1.,ICULOS=float(t+2))
            rows.append(row)
        pre=Preprocessor().fit([dict(rows=rows)],100,0)
        saved=dict(medians=pre.medians,means=pre.means,scales=pre.scales,
                   weights=np.linspace(-.1,.1,108).tolist(),bias=-2.,calibration_weights=[.7],calibration_bias=-.4)
        expected=np.asarray(list(pre.transform(rows)))
        np.testing.assert_allclose(features(matrix(rows),saved),expected,atol=1e-12)
        model=Logistic();model.weights=saved['weights'];model.bias=saved['bias']
        cal=Logistic();cal.weights=[.7];cal.bias=-.4
        np.testing.assert_allclose(probabilities(matrix(rows),saved),[cal.predict([max(-35,min(35,model.logit(x)))]) for x in expected],atol=1e-12)
        np.testing.assert_array_equal(gate(matrix(rows),pre.recent_vitals95),pre.abstention_flags(rows,'recent-vitals'))
        # All suppressed vitals are withheld, including before any first observation.
        raw=matrix(rows);raw[:,:7]=np.nan
        self.assertTrue(gate(raw,2/7).all())

    def test_undefined_denominators_not_zero(self):
        self.assertTrue(np.isnan(divide(1.,0.)))
        self.assertEqual(interval([np.nan])['valid_replicates'],0)
        self.assertEqual(interval([np.nan])['ci95'],[None,None])

    def test_cluster_bootstrap_constant_patient_ratios(self):
        # Each patient has identical sensitivity and utility. Correct intervals collapse.
        stats=np.zeros((4,52));stats[:,:8]=[2,4,3,6,1,1,1,10]
        stats[:,8:12]=[10,6,5,1]
        result,draw=bootstrap_cohort(stats,np.array([['unit:1']]*4),100,9)
        np.testing.assert_allclose(draw,.5)
        self.assertEqual(result['subgroups']['unit:1']['gap_interval']['ci95'],[0.,0.])
        self.assertEqual(result['calibration'][0]['observed_interval']['ci95'],[.6,.6])
        self.assertEqual(result['calibration'][1]['observed_interval']['valid_replicates'],0)

if __name__=='__main__':unittest.main()
