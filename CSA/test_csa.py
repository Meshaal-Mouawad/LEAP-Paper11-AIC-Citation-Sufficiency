import unittest
from csa import *
class CSA(unittest.TestCase):
 def test_subset_equivalence_small(self):
  # XOR requires both input blocks when no correlated aggregate is available.
  w=worlds()[:16];a=brute_all(w);b=conflict_sets(w)
  self.assertTrue(all(minimal(v)==hit_solver(c) for v,c in zip(a,b)))
 def test_full_unknown(self):
  r=worlds()[0][1];self.assertFalse(stat([('A',r,(0,)),('B',r,(1,))],ALL,0)['determines'])
 def test_privacy_impossible(self):
  self.assertEqual(hit_solver([mask('payload_bytes')],allowed=ALL&~mask('payload_bytes')),[])
 def test_alternative_repairs(self):
  self.assertEqual(hit_solver([mask('payload_bytes','content_digest')]),[mask('payload_bytes'),mask('content_digest')])
 def test_already_sufficient(self):
  self.assertEqual(hit_solver([mask('payload_bytes')],retain=mask('payload_bytes')),[0])
 def test_heldout_counterexample(self):
  w=worlds();self.assertTrue(stat([x for x in w if dev(x)],0,0)['determines']);self.assertFalse(stat([x for x in w if not dev(x)],0,0)['determines'])
 def test_full_minimum(self):
  r=json.loads((HERE/'results/stress_results.json').read_text());self.assertEqual(len(r['joint_minima']),1);self.assertEqual(len(r['joint_minima'][0]),9)
if __name__=='__main__':unittest.main()
