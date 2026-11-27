"""Reproduce the paired projection witnesses, field restorations and correction census."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path

from records import declaration, linked_archive, compact_profile
from records import query_declaration, query_archive, query_profile
from standards import standards_graph, query_standards
from aic_arm import aic_deposit, query_aic

HERE = Path(__file__).resolve().parent
REPRESENTATIONS = {
    "Declaration": (declaration, query_declaration),
    "Linked archive": (linked_archive, query_archive),
    "LEAP-AIC register": (aic_deposit, query_aic),
    "Integrated standards graph": (standards_graph, query_standards),
}


def load(name):
    return json.loads((HERE/"data"/name).read_text(encoding="utf-8"))


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode("utf-8")


def fingerprint(record):
    return sha256(canonical(record)).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False)+"\n", encoding="utf-8")


def write_csv(path, rows):
    with path.open("w",newline="",encoding="utf-8") as dest:
        writer = csv.DictWriter(dest,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def apply_patch(base, changes):
    world = deepcopy(base)
    for path, value in changes:
        record = world
        for key in path[:-1]:
            record = record[key]
        record[path[-1]] = value
    return world


def pair_experiment(base, pairs, oracle, out):
    rows, witnesses = [], []
    for case in pairs:
        cid, q, t = case['case'],case['question'],case['target']
        worlds = {'a': base, 'b': apply_patch(base, case["change"])}
        assert sorted(oracle[cid]['a']) != sorted(oracle[cid]['b'])
        for name, (encode, query) in REPRESENTATIONS.items():
            records = [canonical(encode(w)) for w in worlds.values()]
            same = records[0] == records[1]  # Check byte equality *before* hashing for citation.
            witnesses.append({
                'case':cid,'question':q,'representation':name,'identical_bytes':int(same),
                'sha256_a':sha256(records[0]).hexdigest(), 'sha256_b':sha256(records[1]).hexdigest()
            })
            for (member,_),raw in zip(worlds.items(),records):
                rec = json.loads(raw)
                answer = query(rec, q, t)
                expected = sorted(oracle[cid][member])
                score = "abstain" if answer is None else "exact" if answer==expected else "wrong"
                rows.append({
                    'case':cid,'member':member,'question':q,'target':t,'representation':name,
                    'expected':json.dumps(expected),'retrieved':json.dumps(answer),'score':score
                })
    write_csv(out/"pair_responses.csv", rows)
    write_csv(out/"pair_witnesses.csv",witnesses)
    summary = {}
    for name in REPRESENTATIONS:
        counts = Counter(row['score'] for row in rows if row['representation']==name)
        collisions = sum(row['identical_bytes'] for row in witnesses if row['representation']==name)
        summary[name] = {
            'exact':counts['exact'], 'abstentions':counts['abstain'], 'wrong':counts['wrong'],
            'tasks':len(pairs)*2,'colliding_pairs':collisions,'pairs':len(pairs),
            'forced_choice_upper_bound':2*len(pairs)-collisions,
        }
    return summary


def restoration_experiment(base, pairs, oracle, out):
    fields = {"evidence":"evidence_at", "review":"review_log", "affected":"input_roles"}
    rows = []
    for flags in product((False,True),repeat=3):
        enabled = {q for q,flag in zip(fields,flags) if flag}
        scores = Counter()
        for case in pairs:
            for side,world in [('a',base),('b',apply_patch(base,case["change"]))]:
                full = compact_profile(world)
                profile = {k:v for k,v in full.items() if k not in fields.values()}
                profile.update({fields[q]:full[fields[q]] for q in enabled})
                q = case['question']
                answer = (query_archive if q in fields and q not in enabled else query_profile)(
                    json.loads(canonical(profile)), q, case['target'])
                expected = sorted(oracle[case['case']][side])
                scores['abstain' if answer is None else 'exact' if expected==answer else 'wrong'] += 1
        rows.append({**dict(zip(fields,map(int,flags))),**{k:scores[k] for k in ('exact','abstain','wrong')}})
    write_csv(out/"restorations.csv",rows)
    return rows


EDGE_ORDER = [
    ('v-left','v-a'),('v-left','v-twin'),('v-right','v-a'),('v-right','v-twin'),
    ('v-tip','v-left'),('v-tip','v-right')
]


def formula_oracle(seed,bits):
    # Independently keyed by topology, without graph traversal or projected records.
    if seed == 'v-a':
        sites = {'paper-A/v1#p1'}
        left,right = bits[0],bits[2]
    else:
        sites = {'paper-A/v1#p2','paper-A/v2#p1'}
        left,right = bits[1],bits[3]
    if left:
        sites.add('paper-B/v1#fig1')
    if right:
        sites.add('paper-B/v1#methods')
    if (left and bits[4]) or (right and bits[5]):
        sites.add('paper-C/v1#s2')
    return sites


def untyped_traversal(archive, seed):
    reached = {seed}
    while True:
        extra = {v for v,info in archive["outputs"].items() if reached.intersection(info["parents"])}
        if extra <= reached:
            return {t for t,v in archive["anchors"].items() if v in reached}
        reached.update(extra)


def correction_census(base,out):
    rows, collapsed, rich, graphs = [],set(),set(),set()
    distribution = defaultdict(Counter)
    tallies = defaultdict(Counter)
    for bits in product((0,1),repeat=len(EDGE_ORDER)):
        world = deepcopy(base)
        for (child,parent), flag in zip(EDGE_ORDER,bits):
            world['versions'][child]['inputs'][parent] = 'material' if flag else 'context'
        archive, compact, graph = linked_archive(world),aic_deposit(world),standards_graph(world)
        collapsed.add(canonical(archive))
        rich.add(canonical(compact))
        graphs.add(canonical(graph))
        for seed in ('v-a','v-twin'):
            expected = formula_oracle(seed,bits)
            guesses = {
                'Register':set(query_aic(compact,'affected',seed)),
                'Graph':set(query_standards(graph,'affected',seed)),
                'All parents':untyped_traversal(archive,seed)
            }
            distribution[seed][tuple(sorted(expected))] += 1
            for key,guess in guesses.items():
                tallies[key].update({'exact':int(guess==expected),'tp':len(guess & expected),
                                     'fp':len(guess-expected),'fn':len(expected-guess)})
            rows.append({'configuration':''.join(map(str,bits)),'root':seed,
                         'expected':json.dumps(sorted(expected)),
                         **{key:json.dumps(sorted(guess)) for key,guess in guesses.items()}})
    write_csv(out/"correction_census.csv",rows)
    histogram = [
        {'root':seed,'expected':json.dumps(list(answers)),'count':n}
        for seed in sorted(distribution) for answers,n in sorted(distribution[seed].items())
    ]
    write_csv(out/"correction_answer_distribution.csv",histogram)
    return {
        'assignments':2**len(EDGE_ORDER),'seed_queries_per_assignment':2,'queries':len(rows),
        'distinct_archive_bytes':len(collapsed),'distinct_register_bytes':len(rich),'distinct_graph_bytes':len(graphs),
        'distinct_answer_sets_by_seed':{s:len(h) for s,h in distribution.items()},
        'best_fixed_answer_count_by_seed':{s:max(h.values()) for s,h in distribution.items()},
        'candidate_set_metrics':tallies,
    }


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    base,pairs,oracle = load('base_world.json'),load('pairs.json'),load('oracle.json')
    assert set(oracle)=={row['case'] for row in pairs}
    examples = out/'example_deposits'
    examples.mkdir(exist_ok=True)
    for name,(enc,_) in REPRESENTATIONS.items():
        fn = name.lower().replace(" ","_")
        write_json(examples/(fn+('.jsonld' if enc is standards_graph else '.json')), enc(base))
    summary = {
        'paired':pair_experiment(base,pairs,oracle,out),
        'restorations':restoration_experiment(base,pairs,oracle,out),
        'corrections':correction_census(base,out)
    }
    write_json(out/"summary.json",summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=HERE/'results')
    print(json.dumps(run(parser.parse_args().out),indent=2))
