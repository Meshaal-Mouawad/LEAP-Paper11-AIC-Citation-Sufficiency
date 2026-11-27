"""Second deterministic implementation of the grouped determinacy checks."""
import csv,json,itertools
from pathlib import Path
P=Path(__file__).resolve().parent
read=lambda fn:list(csv.DictReader((P/fn).open(newline='')))
r=json.loads((P/'results.json').read_text());pr=read('pr_records.csv');pa=read('patch_records.csv');gr=read('graph_source_records.csv');cl=read('graph_claim_records.csv');common={x['source_uri'] for x in gr if x['snapshot']=='historical' and x['present']=='1'};gr0=[x for x in gr if x['source_uri'] in common]
def check(rows,keys,answer,expected):
 bad=set()
 for i,j in itertools.combinations(range(len(rows)),2):
  a,b=rows[i],rows[j]
  if all(a[k]==b[k] for k in keys) and answer(a)!=answer(b):bad.update((i,j))
 assert len(rows)-len(bad)==expected,(keys,len(rows)-len(bad),expected)
 return len(rows)-len(bad)
for name,keys in {'model':['model'],'repo_model':['repo','model'],'repo_base_model':['repo','base_sha','model'],'local_pr':['pr'],'repo_pr':['repo','pr'],'head_sha':['head_sha']}.items():
 for q,k in {'head_commit':'head_sha','merge_status':'merged','formal_review_count':'review_count','pr_state':'state'}.items():check(pr,keys,lambda x:x[k],r['pr_results'][name][q]['determinate_rows'])
for name,keys in {'repo_model_path':['repo','model','path'],'repo_base_model_path':['repo','base_sha','model','path'],'local_pr_path':['pr','path'],'repo_pr_path':['repo','pr','path'],'head_path':['head_sha','path']}.items():
 for q,k in {'patch_occurrence':['repo','pr','path'],'patch_length':['patch_utf16_units']}.items():check(pa,keys,lambda x:tuple(x[f] for f in k),r['patch_results'][name][q]['determinate_rows'])
for sec,rows in [('graph_common',gr0),('graph_union',gr)]:
 for name,keys in {'source_only':['source_uri'],'snapshot_only':['snapshot'],'source_snapshot':['source_uri','snapshot'],'source_graph_digest':['source_uri','graph_sha256']}.items():
  for q,k in {'recorded_state':'state','presence':'present'}.items():check(rows,keys,lambda x:x[k],r[sec][name][q]['determinate_rows'])
for name,keys in {'claim_only':['claim_uri'],'claim_snapshot':['claim_uri','snapshot']}.items():
 for q,k in {'generation':'generating_activity','agent':'attributed_agent','recorded_state':'verification_state'}.items():check(cl,keys,lambda x:x[k],r['claims'][name][q]['determinate_rows'])
assert sum(int(x['changed_files']) for x in pr)==len(pa)==249
assert len(set(x['head_sha'] for x in pr))==29
assert all(len(x['base_sha'])==len(x['head_sha'])==40 for x in pr)
assert sum(int(x['review_count']) for x in pr)==12
assert r['transfer']['heldout_correct']==4 and r['transfer']['heldout_wrong']==1
print('PASS: 56 grouped profile/query determinations reproduced by pairwise collisions (24 PR + 10 patch + 16 graph + 6 claim). Counts/identity/transfer assertions PASS.')
