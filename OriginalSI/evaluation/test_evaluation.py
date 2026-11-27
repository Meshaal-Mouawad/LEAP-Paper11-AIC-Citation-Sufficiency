"""Reproducibility and semantic checks for the computational comparison."""
from copy import deepcopy
import csv
import json
from pathlib import Path
import tempfile
import unittest

import evaluate as ev
from aic_arm import aic_deposit, query_aic
from records import linked_archive
from standards import standards_graph, query_standards


class EvaluationChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = ev.load("base_world.json")
        cls.pairs = ev.load("pairs.json")
        cls.oracle = ev.load("oracle.json")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.summary = ev.run(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_declared_worlds_are_distinct(self):
        histories = [self.base] + [ev.apply_patch(self.base,p["change"]) for p in self.pairs]
        self.assertEqual(len(set(map(ev.canonical,histories))), 9)

    def test_pair_answers_always_differ(self):
        for expected in self.oracle.values():
            self.assertNotEqual(sorted(expected["a"]),sorted(expected["b"]))

    def test_published_outputs_reproduce_byte_for_byte(self):
        files = [p for p in self.out.rglob('*') if p.is_file()]
        for p in files:
            expected_path = ev.HERE/'results'/p.relative_to(self.out)
            self.assertEqual(p.read_bytes(),expected_path.read_bytes(),p.name)

    def test_evidence_swap_preserves_each_article_versions_declaration(self):
        pair = next(c for c in self.pairs if c["case"]=="E")
        b = ev.apply_patch(self.base,pair["change"])
        self.assertEqual(ev.declaration(self.base),ev.declaration(b))
        self.assertEqual(len(ev.declaration(self.base)),4)

    def test_archive_collision_members(self):
        with (self.out/'pair_witnesses.csv').open() as f:
            rows=[r for r in csv.DictReader(f) if r['representation']=='Linked archive']
        self.assertEqual({r['case'] for r in rows if r['identical_bytes']=='1'},{'E','V','C'})

    def test_outputs_are_correct_or_abstain(self):
        for result in self.summary['paired'].values():
            self.assertEqual(result['exact']+result['abstentions'],16)
            self.assertEqual(result['wrong'],0)

    def test_restore_only_targeted_bindings(self):
        for item in self.summary['restorations']:
            n=item['evidence']+item['review']+item['affected']
            self.assertEqual(item['exact'],10+2*n)
            self.assertEqual(item['wrong'],0)

    def test_census_preserves_known_margins(self):
        census=self.summary['corrections']
        self.assertEqual(census['queries'],128)
        self.assertEqual(census['distinct_archive_bytes'],1)
        self.assertEqual(census['distinct_register_bytes'],64)
        self.assertEqual(census['distinct_graph_bytes'],64)
        self.assertEqual(census['candidate_set_metrics']['All parents'],dict(exact=24,tp=376,fp=200,fn=0))

    def test_independent_roots_with_same_bytes_are_not_merged(self):
        a=linked_archive(self.base)
        self.assertEqual(a['outputs']['v-a']['sha256'],a['outputs']['v-twin']['sha256'])
        self.assertNotEqual(a['outputs']['v-a']['event'],a['outputs']['v-twin']['event'])
        self.assertNotIn('paper-A/v2#p1',ev.formula_oracle('v-a',(1,0,0,1,1,0)))

    def test_distinct_versions_of_one_event_can_have_distinct_dependencies(self):
        world=deepcopy(self.base)
        world['versions']['v-right']['event']='g-left'
        graph=standards_graph(world)
        register=aic_deposit(world)
        for seed in ('v-a','v-twin'):
            self.assertEqual(query_standards(graph,'affected',seed),query_aic(register,'affected',seed))
        self.assertEqual(query_standards(graph,'generation','paper-B/v1#methods'),['g-left'])

    def test_reversing_graph_node_order_does_not_change_results(self):
        graph=list(reversed(standards_graph(self.base)))
        for case in self.pairs:
            self.assertEqual(query_standards(graph,case['question'],case['target']),
                             sorted(self.oracle[case['case']]['a']))

    def test_affect_requires_material_path(self):
        w=deepcopy(self.base)
        w['versions']['v-left']['inputs']['v-a']='context'
        self.assertEqual(query_aic(aic_deposit(w),'affected','v-a'),['paper-A/v1#p1'])
        self.assertEqual(query_standards(standards_graph(w),'affected','v-a'),['paper-A/v1#p1'])


if __name__=='__main__':
    unittest.main(verbosity=2)
