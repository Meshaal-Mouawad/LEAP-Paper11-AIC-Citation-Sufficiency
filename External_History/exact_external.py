"""Exact selector minima and repair certificates for observed external records.
All candidate sets are fixed to observed fields. No answer field is eligible for
state/merge/head/patch-length queries. Occurrence identity has the explicit tuple
as answer; its identifying fields are eligible by design. Family scope is closed.
"""
import csv,itertools,json
from pathlib import Path
P=Path(__file__).resolve().parent

def rows(n):
    with (P/n).open(newline='') as f:return list(csv.DictReader(f))

def powerset(fs):return [frozenset(x) for i in range(len(fs)+1) for x in itertools.combinations(fs,i)]

def sufficient(rs,ks,ans):
    seen={}
    for x in rs:
        k=tuple(x[f] for f in ks); v=tuple(x[f] for f in ans)
        if k in seen and seen[k]!=v:return False
        seen[k]=v
    return True

def certificate(rs,ks,ans,fs):
    for a,b in itertools.combinations(rs,2):
        if all(a[f]==b[f] for f in ks) and any(a[f]!=b[f] for f in ans):
            keep=set(fs)|set(ans)|{'url','source_uri','snapshot','claim_uri','path'}
            return {'a':{k:v for k,v in a.items() if k in keep},'b':{k:v for k,v in b.items() if k in keep},'distinguishing_fields':[f for f in fs if a[f]!=b[f]]}
    return None

def analyze(rs,fs,ans,start):
    assert rs, 'Cannot evaluate an empty history family'
    subs=powerset(fs);passed=[s for s in subs if sufficient(rs,s,ans)];mini=[s for s in passed if not any(t<s for t in passed)];repair=[s-start for s in passed if start<=s];rmin=[s for s in repair if not any(t<s for t in repair)]
    def order(ss):return sorted([sorted(x) for x in ss],key=lambda x:(len(x),x))
    # independent pairwise hitting-set test: opposite answers must differ on a selected field
    diff={frozenset(f for f in fs if a[f]!=b[f]) for a,b in itertools.combinations(rs,2) if any(a[f]!=b[f] for f in ans)}
    checked=[s for s in subs if all(s&d for d in diff)];assert set(checked)==set(passed)
    return {'n':len(rs),'candidate_fields':fs,'answer_fields':ans,'subsets_tested':len(subs),'sufficient_subsets':len(passed),'minimal_sets':order(mini),'minimum_size':min(map(len,mini)) if mini else None,'starting_profile':sorted(start),'minimal_additions':order(rmin),'counterexample':certificate(rs,start,ans,fs)}

def main():
    pr=rows('pr_records.csv');pa=rows('patch_records.csv');gs=rows('graph_source_records.csv');cl=rows('graph_claim_records.csv');cs={x['source_uri'] for x in gs if x['snapshot']=='historical' and x['present']=='1'};common=[x for x in gs if x['source_uri'] in cs]
    f=['repo','model','base_sha','pr'];g=['source_uri','snapshot','graph_sha256'];pf=f+['path']
    configs={
        'pr_head':(pr,f,['head_sha'],{'repo','model','base_sha'}),
        'pr_merge':(pr,f,['merged'],{'repo','model'}),
        'pr_reviews':(pr,f,['review_count'],{'repo','model'}),
        'patch_occurrence':(pa,pf,['repo','pr','path'],{'repo','model','base_sha','path'}),
        'patch_length':(pa,pf,['patch_utf16_units'],{'repo','model','base_sha','path'}),
        'graph_common_state':(common,g,['state'],{'source_uri'}),
        'graph_union_state':(gs,g,['state'],{'source_uri'}),
        'graph_union_presence':(gs,g,['present'],{'source_uri'}),
        'claim_state':(cl,['claim_uri','snapshot'],['verification_state'],{'claim_uri'}),
        'development_merge':([x for x in pr if x['partition']=='development'],f,['merged'],set()),
        'heldout_merge':([x for x in pr if x['partition']=='held_out'],f,['merged'],set()),
    }
    out={k:analyze(rs,fs,ans,frozenset(start)) for k,(rs,fs,ans,start) in configs.items()}
    (P/'exact_external_results.json').write_text(json.dumps(out,indent=2)+'\n')
    for k,v in out.items():print(k,':',v['n'],'observations;',v['subsets_tested'],'subsets;',v['minimal_sets'],'repair',v['minimal_additions'])
    print('PASS: two exact procedures agree across all',sum(x['subsets_tested'] for x in out.values()),'candidate subsets in',len(out),'query/family combinations.')
if __name__=='__main__':main()
