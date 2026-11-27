"""Post-development counterexamples: break correlations of two apparently redundant fields.
This is a deliberate stress suite, not an independent empirical sample."""
from csa import *
import copy
w=worlds();extra=[]
for id,r,a in w:
 # swap reported model assignment; retain declared set
 if r[2][0]!=r[2][1]:
  t=list(r);t[2]=tuple(reversed(t[2]));v=list(a);v[5]=t[2][a[0]];extra.append((id+'M',tuple(t),tuple(v)))
 # stale digest preserved despite changed payload. Treat stored digest as untrusted.
 if a[6]=='differs':
  t=list(r);t[9]=sha256(b'Coefficient 0.40.\n').hexdigest();extra.append((id+'D',tuple(t),a))
# Reuse 512 full-factorial histories plus 512 challenge histories; exact group verification.
full=w+extra;assert len(full)==1024
base=json.loads((HERE/'results/csa_results.json').read_text())
valid=brute_all(full)
summary={'base':len(w),'challenge':len(extra),'combined':len(full),'queries':{},'greedy_counterexample':{}}
for j,q in enumerate(Q):
 old=[mask(*m) for m in base['queries'][q]['full_family_minima']];new=minimal(valid[j]);summary['queries'][q]={'base_minima_challenge':[{'fields':names(m),**stat(full,m,j)} for m in old],'combined_minima':[names(m) for m in new]}
 assert all(stat(full,m,j)['determines'] for m in new)
 assert all(not stat(full,m&~(1<<i),j)['determines'] for m in new for i in IDX[m])
summary['joint_minima']=[names(m) for m in workload(Q,valid)]
# Independent miniature counterexample to greedy deletion: A determines parity, B/C jointly do so.
rows=[((b^c,b,c),b^c) for b,c in product((0,1),repeat=2)]
def sufficient(fs):
 seen={}
 for vals,ans in rows:
  k=tuple(vals[i] for i in fs)
  if k in seen and seen[k]!=ans:return False
  seen[k]=ans
 return True
s=[0,1,2]
for i in range(3):
 if sufficient([j for j in s if j!=i]):s.remove(i)
assert s==[1,2] and sufficient([0]);summary['greedy_counterexample']={'deletion_order':['A','B','C'],'greedy':['B','C'],'minimum':['A'],'alternative_inclusion_minimal':['B','C']}
(HERE/'results/stress_results.json').write_text(json.dumps(summary,indent=2)+'\n');print('Combined histories',len(full),'challenge',len(extra));print('Failed base minima',[(q,r['fields'],r['ambiguous']) for q,v in summary['queries'].items() for r in v['base_minima_challenge'] if not r['determines']]);print('Joint minima',summary['joint_minima']);print('Greedy example',summary['greedy_counterexample'])
