"""Third-party replay of the standards arm via RDFLib's JSON-LD parser and SPARQL."""
import argparse
from importlib.metadata import version
from itertools import product
from copy import deepcopy
import json
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.plugins.sparql import prepareQuery

import evaluate as ev
from standards import BASE, standards_graph

PREFIX = '''
PREFIX oa: <http://www.w3.org/ns/oa#>
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX cito: <http://purl.org/spar/cito/>
PREFIX dct: <http://purl.org/dc/terms/>
'''
USE = '?link oa:motivatedBy oa:linking ; oa:hasTarget ?target ; oa:hasBody ?ver . '
PATTERNS = {
    'generation':USE+'?ver prov:wasGeneratedBy/dct:isPartOf ?answer .',
    'incorporated':'?link oa:motivatedBy oa:linking ; oa:hasTarget ?target ; oa:hasBody ?answer .',
    'evidence':'?target cito:citesAsEvidence ?answer .',
    'review':USE+'''?r oa:motivatedBy oa:assessing ; oa:hasTarget ?target ; oa:hasBody ?answer ;
        prov:wasGeneratedBy/prov:used ?ver .''',
    'affected':'''?link oa:motivatedBy oa:linking ; oa:hasBody ?v ; oa:hasTarget ?answer .
        ?v prov:wasDerivedFrom* ?target .''',
    'access':'?target dct:accessRights ?answer .',
    'fixity':'''?target prov:value ?text .
        BIND(IF(SHA256(STR(?text))="4e5ffc773959f406b5c478e6c2f75af93059510abbee6beb6e14000fb12f6121",
        "agrees","differs") AS ?answer)''',
    'declared_models':'''?a oa:motivatedBy oa:linking ; oa:hasBody ?v .
        ?v prov:wasGeneratedBy/dct:isPartOf/prov:wasAssociatedWith ?answer .''',
}

SELECT = {k:prepareQuery(PREFIX+' SELECT DISTINCT ?answer WHERE { '+v+' }') for k,v in PATTERNS.items()}
MATERIAL = prepareQuery(PREFIX+'''
CONSTRUCT { ?v prov:wasDerivedFrom ?parent . }
WHERE { ?v prov:wasGeneratedBy/prov:qualifiedUsage ?use .
        ?use prov:hadRole <https://example.org/aic-benchmark/role/material> ; prov:entity ?parent . }
''')


def read_graph(record):
    graph=Graph().parse(data=json.dumps(record),format='json-ld')
    for triple in graph.query(MATERIAL):
        graph.add(triple)
    return graph


def query(graph,kind,target):
    answers = []
    for (value,) in graph.query(SELECT[kind],initBindings={'target':URIRef(BASE+target)}):
        text=str(value).removeprefix(BASE)
        if kind=='review':
            text=text.removeprefix('decision/')
        if kind=='access':
            text=text.removeprefix('access/')
        answers.append(text)
    return sorted(answers)


def run(out):
    base, pairs, oracle=ev.load('base_world.json'),ev.load('pairs.json'),ev.load('oracle.json')
    paired=[]
    for p in pairs:
        for member,world in [('a',base),('b',ev.apply_patch(base,p['change']))]:
            actual=query(read_graph(standards_graph(world)),p['question'],p['target'])
            expected=sorted(oracle[p['case']][member])
            if expected!=actual:
                raise AssertionError((p['case'],member,expected,actual))
            paired.append({'case':p['case'],'member':member,'answer':actual})
    outcomes=[]
    for bits in product((0,1),repeat=6):
        world=deepcopy(base)
        for (child,parent),b in zip(ev.EDGE_ORDER,bits):
            world['versions'][child]['inputs'][parent]='material' if b else 'context'
        graph=read_graph(standards_graph(world))
        for seed in ('v-a','v-twin'):
            actual=query(graph,'affected',seed)
            expected=sorted(ev.formula_oracle(seed,bits))
            if actual!=expected:
                raise AssertionError((bits,seed,expected,actual))
            outcomes.append({'mask':''.join(map(str,bits)),'seed':seed,'answer':actual})
    out.mkdir(exist_ok=True,parents=True)
    ev.write_json(out/'sparql_replay.json',{
        'rdflib_version':version('rdflib'),'paired_exact':len(paired),'census_exact':len(outcomes),
        'paired':paired,'census':outcomes,
    })
    print(f'{len(paired)} paired and {len(outcomes)} census answers match in RDFLib {version("rdflib")}.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ev.HERE/'results')
    run(parser.parse_args().out)
