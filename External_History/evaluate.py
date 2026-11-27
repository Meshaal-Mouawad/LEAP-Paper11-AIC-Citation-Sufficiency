"""Finite-corpus determinacy on observed external metadata and recorded outcomes."""
import csv,json,itertools
from pathlib import Path
from collections import Counter,defaultdict
P=Path(__file__).resolve().parent
def read(n):
 with (P/n).open(newline='') as f:return list(csv.DictReader(f))
def summarize(rows,fields,answer):
 g=defaultdict(list)
 for r in rows:g[tuple(r[k] for k in fields)].append(r)
 good=[v for v in g.values() if len({answer(r) for r in v})==1];bad=[v for v in g.values() if len({answer(r) for r in v})>1]
 return {'n':len(rows),'distinct_keys':len(g),'determinate_rows':sum(map(len,good)),'ambiguous_rows':sum(map(len,bad)),'mixed_groups':len(bad),'witness':[[{k:r[k] for k in fields},answer(r),r.get('url',r.get('source_uri',r.get('claim_uri'))),r.get('snapshot',r.get('pr'))] for r in next(([v[0],next(r for r in v if answer(r)!=answer(v[0]))] for v in bad),[])]}
def assess(rows,profiles,answers):return {label:{q:summarize(rows,fields,ans) for q,ans in answers.items()} for label,fields in profiles.items()}
prs=read('pr_records.csv');patches=read('patch_records.csv');src=read('graph_source_records.csv');cl=read('graph_claim_records.csv');audit=read('graph_changed_audit_counts.csv');blobs=read('raw_abstract_blobs.csv')
prprofiles={'model':('model',),'repo_model':('repo','model'),'repo_base_model':('repo','base_sha','model'),'local_pr':('pr',),'repo_pr':('repo','pr'),'head_sha':('head_sha',)}
pranswers={'head_commit':lambda r:r['head_sha'],'merge_status':lambda r:r['merged'],'formal_review_count':lambda r:r['review_count'],'pr_state':lambda r:r['state']}
patchprofiles={'repo_model_path':('repo','model','path'),'repo_base_model_path':('repo','base_sha','model','path'),'local_pr_path':('pr','path'),'repo_pr_path':('repo','pr','path'),'head_path':('head_sha','path')}
patchanswers={'patch_occurrence':lambda r:(r['repo'],r['pr'],r['path']),'patch_length':lambda r:r['patch_utf16_units']}
common_ids={r['source_uri'] for r in src if r['snapshot']=='historical' and r['present']=='1'};common=[r for r in src if r['source_uri'] in common_ids];assert len(common)==225 and len(common_ids)==75
q={'recorded_state':lambda r:r['state'],'presence':lambda r:r['present']}
prof={'source_only':('source_uri',),'snapshot_only':('snapshot',),'source_snapshot':('source_uri','snapshot'),'source_graph_digest':('source_uri','graph_sha256')}
dev=[r for r in prs if r['partition']=='development'];hold=[r for r in prs if r['partition']=='held_out'];assert len(dev)==24 and len(hold)==5
# Frozen development merge-status lookup: no predictors needed in the observed development family.
assert {r['merged'] for r in dev}=={'0'}
transfer={'development_n':len(dev),'development_merge_status_counts':dict(Counter(r['merged'] for r in dev)),'heldout_n':len(hold),'heldout_merge_status_counts':dict(Counter(r['merged'] for r in hold)),'development_constant_prediction':'0','heldout_correct':sum(r['merged']=='0' for r in hold),'heldout_wrong':sum(r['merged']!='0' for r in hold),'heldout_witness':[r['url'] for r in hold if r['merged']!='0']}
report={'scope':{'pr_records':len(prs),'project_families':len({r['repo'] for r in prs}),'file_patches':len(patches),'formal_review_submissions':sum(int(r['review_count']) for r in prs),'prs_with_review':sum(int(r['review_count'])>0 for r in prs),'pr_state_counts':dict(Counter(r['state'] for r in prs)),'merged_counts':dict(Counter(r['merged'] for r in prs)),'pr_model_counts':dict(Counter(r['model'] for r in prs)),'graph_snapshots':3,'source_union':90,'source_common':75,'claim_snapshots':len(cl)},'pr_results':assess(prs,prprofiles,pranswers),'patch_results':assess(patches,patchprofiles,patchanswers),'graph_common':assess(common,prof,q),'graph_union':assess(src,prof,q),'claims':assess(cl,{'claim_only':('claim_uri',),'claim_snapshot':('claim_uri','snapshot')},{'generation':lambda r:r['generating_activity'],'agent':lambda r:r['attributed_agent'],'recorded_state':lambda r:r['verification_state']}),'transfer':transfer,'raw_file_control':{'files':len(blobs),'distinct_git_blobs':len({r['git_blob_sha'] for r in blobs}),'distinct_revisions':len({r['git_blob_sha'] for r in blobs if r['locator']!='base'}),'common_base_and_model_prs':[19,21,22,23]},'audit_counts':{'changed_source_ids':len({r['source_uri'] for r in audit}),'common_source_ids':len({r['source_uri'] for r in audit}&common_ids)}}
assert report['pr_results']['repo_pr']['head_commit']['determinate_rows']==29
assert report['patch_results']['repo_pr_path']['patch_occurrence']['determinate_rows']==len(patches)
assert report['graph_common']['source_snapshot']['recorded_state']['determinate_rows']==225
assert report['graph_union']['source_snapshot']['recorded_state']['determinate_rows']==270
assert report['claims']['claim_only']['recorded_state']['determinate_rows']==24
assert report['raw_file_control']['distinct_revisions']==4
(P/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report['scope'],indent=2))
for label,results in [('PR',report['pr_results']),('Patch',report['patch_results']),('Graph common',report['graph_common']),('Graph union',report['graph_union']),('Claims',report['claims'])]:
 print(label)
 for name,qs in results.items(): print(name,[(q,r['determinate_rows'],r['n'],r['mixed_groups']) for q,r in qs.items()])
print('Transfer',transfer)
print('Raw',report['raw_file_control'])
