"""Exact finite-family field sufficiency and repair. Constructed histories only."""
from itertools import product
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import json,csv
HERE=Path(__file__).resolve().parent
F=('anchor_map','generation_map','model_map','declared_models','passage_evidence','review_scope','review_decision','material_roles','payload_bytes','content_digest','access_catalog')
Q=('generation','adopted','evidence','review','correction','model_at_use','fixity','access')
N=len(F); ALL=(1<<N)-1; MASKS=range(1<<N)
IDX={m:tuple(i for i in range(N) if m>>i&1) for m in MASKS}
def names(m):return [F[i] for i in IDX[m]]
def mask(*fs):return sum(1<<F.index(f) for f in fs)
DECL=mask('declared_models')
ARCH=mask('declared_models','anchor_map','generation_map','model_map','payload_bytes','content_digest','access_catalog')
def record(bits):
 a,g,m,e,s,d,c,b,x=bits
 payload=(b'Coefficient 0.40.\n',b'Coefficient 0.41.\n')[b]
 return ((a,1-a,2,3),(g,1-g),('model-A','model-B') if m else ('model-A','model-A'),('model-A','model-B') if m else ('model-A',),(e,1-e),(s,1-s),(d,1-d),('material','context','material') if not c else ('context','material','context'),payload.hex(),sha256(payload).hexdigest(),('open','restricted') if not x else ('restricted','open'))
def reference(bits):
 a,g,m,e,s,d,c,b,x=bits; event=a^g
 assessment='supported' if (a^s^d)==0 else 'challenged'
 correction=tuple(sorted(('P' if a==0 else 'Pprime','P2','P3') if not c else ('P' if a==0 else 'Pprime','P3')))
 return (event,a,e,assessment,correction,'model-B' if m and event else 'model-A','differs' if b else 'agrees','restricted' if x else 'open')
def worlds():return [(''.join(map(str,b)),record(b),reference(b)) for b in product((0,1),repeat=9)]
def dev(w):
 a,g,m,e,s,d,c,b,x=map(int,w[0]);return a==g and s==d and e==c
def project(r,m):return tuple(r[i] for i in IDX[m])
def stat(w,m,qi):
 groups=defaultdict(list)
 for id,r,a in w:groups[project(r,m)].append((id,a[qi]))
 exact=amb=modal=0;witness=None
 for items in groups.values():
  c=Counter(a for _,a in items);modal+=max(c.values())
  if len(c)==1:exact+=len(items)
  else:
   amb+=len(items)
   if witness is None:
    p=items[0];q=next(t for t in items if t[1]!=p[1]);witness=[{'world':p[0],'answer':p[1]},{'world':q[0],'answer':q[1]}]
 return {'determines':amb==0,'exact_safe':exact,'ambiguous':amb,'forced_choice_ceiling':modal,'witness':witness}
def minimal(valid):
 keep=[]
 for m in sorted(set(valid),key=lambda m:(m.bit_count(),m)):
  if not any(m&k==k for k in keep):keep.append(m)
 return keep
def brute_all(w):
 good=[[] for _ in Q]
 for m in MASKS:
  first={};bad=0
  for _,r,a in w:
   key=project(r,m)
   if key not in first:first[key]=a
   else:
    old=first[key]
    for j in range(len(Q)):
     if old[j]!=a[j]:bad|=1<<j
   if bad==(1<<len(Q))-1:break
  for j in range(len(Q)):
   if not bad>>j&1:good[j].append(m)
 return good
def conflict_sets(w):
 diffs=[set() for _ in Q]
 for i,(_,r,a) in enumerate(w):
  for _,t,b in w[i+1:]:
   diff=sum(1<<k for k in range(N) if r[k]!=t[k])
   for j in range(len(Q)):
    if a[j]!=b[j]:diffs[j].add(diff)
 return [minimal(ds) for ds in diffs]
def hit_solver(conflicts,allowed=ALL,retain=0):
 need=[d&allowed&~retain for d in conflicts if not d&retain]
 if 0 in need:return []
 return minimal(m for m in MASKS if not m&~(allowed&~retain) and all(m&d for d in need))
def greedy(w,qi):
 m=ALL
 for i in range(N):
  k=m&~(1<<i)
  if stat(w,k,qi)['determines']:m=k
 return m
def workload(qs,valid):
 good=set(MASKS)
 for q in qs:good.intersection_update(valid[Q.index(q)])
 return minimal(good)
def run():
 w=worlds();tr=[x for x in w if dev(x)];te=[x for x in w if not dev(x)];assert (len(w),len(tr),len(te))==(512,64,448)
 train=brute_all(tr);test=brute_all(te);allvalid=brute_all(w)
 cf=conflict_sets(w);cftr=conflict_sets(tr);cfte=conflict_sets(te)
 assert all(minimal(v)==hit_solver(c) for vv,cc in [(train,cftr),(test,cfte),(allvalid,cf)] for v,c in zip(vv,cc))
 rows=[];report={'constructed_histories':len(w),'development':len(tr),'held_out':len(te),'candidate_blocks':F,'queries':{},'workloads':{},'checks':{}}
 for qi,q in enumerate(Q):
  dm=minimal(train[qi]);tm=minimal(test[qi]);fm=minimal(allvalid[qi]);chosen=dm[0];g=greedy(tr,qi)
  repairs=hit_solver(cf[qi],retain=chosen)
  assert repairs and all(stat(w,chosen|r,qi)['determines'] for r in repairs)
  assert all(not stat(w,chosen|(r&~(1<<j)),qi)['determines'] for r in repairs for j in IDX[r])
  privacy=ALL&~mask('payload_bytes','content_digest','passage_evidence','material_roles');blocked=hit_solver(cf[qi],allowed=privacy)
  rec={'development_minima':[names(m) for m in dm],'held_out_minima':[names(m) for m in tm],'full_family_minima':[names(m) for m in fm],'chosen_development':names(chosen),'development_greedy':names(g),'held_out_chosen':stat(te,chosen,qi),'full_family_chosen':stat(w,chosen,qi),'repairs_from_development':[names(r) for r in repairs],'repair_verified_full_family':stat(w,chosen|repairs[0],qi),'privacy_available_minima':[names(r) for r in blocked],'declaration':stat(te,DECL,qi),'archive':stat(te,ARCH,qi),'full':stat(te,ALL,qi),'development_block_count':chosen.bit_count(),'minimum_full_family_block_count':fm[0].bit_count(),'repair_block_count':repairs[0].bit_count()}
  report['queries'][q]=rec;rows.append([q,len(dm),chosen.bit_count(),len(fm),fm[0].bit_count(),rec['held_out_chosen']['exact_safe'],rec['held_out_chosen']['ambiguous'],repairs[0].bit_count(),int(bool(blocked))])
 for name,qs in {'figure':['generation','adopted','fixity'],'literature':['evidence','review'],'code':['adopted','generation','fixity','review'],'analysis':['evidence','review','correction','access'],'all':list(Q)}.items():
  m=workload(qs,allvalid);report['workloads'][name]={'queries':qs,'minimal_sets':[names(k) for k in m],'minimum_blocks':m[0].bit_count()}
 control=[('U0',w[0][1],('true',)),('U1',w[0][1],('false',))];noanswer=stat(control,ALL,0);assert not noanswer['determines']
 report['checks']={'all_subsets_compared_per_family':1<<N,'agreement_exact_solvers':True,'repair_minimality_verified':True,'missing_truth_control':noanswer,'privacy_blocked_queries':[q for q,r in report['queries'].items() if not r['privacy_available_minima']]}
 for _,r,a in w:
  anchors,events,models,decl,ev,sc,ds,roles,payload,digest,access=r;v=anchors[0];event=events[v];decision=('supported','challenged')[ds[sc.index(v)]]
  reached={0}
  for (src,dst),role in zip([(0,2),(0,3),(2,3)],roles):
   if src in reached and role=='material':reached.add(dst)
  sites=tuple(sorted(n for n,ver in zip(('P','Pprime','P2','P3'),anchors) if ver in reached))
  out=(event,v,ev[0],decision,sites,models[event],'agrees' if bytes.fromhex(payload)==b'Coefficient 0.40.\n' else 'differs',access[0]);assert out==a
 report['checks']['full_record_semantic_replay']=len(w)*len(Q)
 out=HERE/'results';out.mkdir(exist_ok=True);(out/'csa_results.json').write_text(json.dumps(report,indent=2)+'\n')
 with (out/'csa_summary.csv').open('w',newline='') as f:
  wr=csv.writer(f);wr.writerow(['query','dev_minima_count','dev_blocks','full_minima_count','full_min_blocks','heldout_safe','heldout_ambiguous','repair_blocks','privacy_possible']);wr.writerows(rows)
 with (out/'worlds.jsonl').open('w') as f:
  for id,r,a in w:f.write(json.dumps({'id':id,'partition':'development' if dev((id,r,a)) else 'held_out','record':dict(zip(F,r)),'reference':dict(zip(Q,a))})+'\n')
 print(json.dumps({'worlds':len(w),'dev':len(tr),'heldout':len(te),'queries':rows,'workloads':{k:v['minimum_blocks'] for k,v in report['workloads'].items()},'checks':report['checks']},indent=2))
if __name__=='__main__':run()
