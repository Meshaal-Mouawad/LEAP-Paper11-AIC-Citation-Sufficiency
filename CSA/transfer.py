"""Frozen lookup transfer: separate from retrospective held-out determinacy."""
from csa import *
w=worlds();tr=[x for x in w if dev(x)];te=[x for x in w if not dev(x)]
report=json.loads((HERE/'results/csa_results.json').read_text());out={}
for j,q in enumerate(Q):
 m=mask(*report['queries'][q]['chosen_development']);d={project(r,m):a[j] for _,r,a in tr}
 assert all(d[project(r,m)]==a[j] for _,r,a in tr)
 c=Counter();cases=[]
 for i,r,a in te:
  k=project(r,m);pred=d.get(k);status='unseen' if k not in d else 'exact' if pred==a[j] else 'wrong';c[status]+=1
  if status=='wrong' and len(cases)<2:cases.append({'world':i,'predicted':pred,'actual':a[j]})
 out[q]={'frozen_development_lookup':dict(c),'wrong_examples':cases}
(HERE/'results/transfer_results.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
