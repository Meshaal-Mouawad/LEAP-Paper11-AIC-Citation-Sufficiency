"""Purposive source-located documentary audit. Rows are observations of published descriptions,
not reconstructed interaction histories; the three Winberg rows are task aggregates.
No original text/images or invented generation IDs. Answers are author-reported facts.
"""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import combinations
import csv,json
HERE=Path(__file__).resolve().parent
# Family, source URL, type, unit/locator, tool as described, context, condition,
# family-specific audit question, source-reported answer, inspection boundary.
D={
 'Donner':('https://doi.org/10.1002/asi.70090','dialogue','What subject or proposal does the published synopsis assign to this AI turn?','Appendix A Table A1 synopsis; original shared dialogue not inspected'),
 'Colombo':('https://doi.org/10.1177/20539517261451462','image','Which prompt operation is reported for this displayed image?','Figure captions; original generated image bytes and session not inspected'),
 'Joynt':('https://doi.org/10.1038/s41598-024-79705-4','image','What scene is described by the published panel caption?','Figure 1 caption; original image bytes and full prompts not inspected'),
 'Lee':('https://doi.org/10.1038/s41598-025-99423-9','literature extraction','What response or error does the paper report for this extraction case?','Results and discussion, Figure 3 discussion; underlying response tables not inspected'),
 'Sabounchi':('https://doi.org/10.1093/jamiaopen/ooag194','analysis','What output defect does the published comparison report for this panel?','DR vs ChatGPT, Figure 4 and text; raw session not inspected'),
 'Winberg':('https://doi.org/10.1186/s13561-025-00714-8','code task aggregate','What execution-error proportion is reported for this language/task group?','Results, Table 1; aggregate not an individual generated code file')}
R=[]
def add(f,loc,tool,context,condition,answer):
 url,typ,q,boundary=D[f];R.append(dict(id=f'{f}-{1+sum(r["family"]==f for r in R):02}',family=f,url=url,artifact=typ,locator=loc,tool=tool,context=context,condition=condition,question=q,reported_answer=answer,source_boundary=boundary,partition='development' if f in {'Donner','Colombo','Winberg'} else 'held_out'))
for turn,ans in [(1,'machine-in-world thought experiment'),(3,'five requirements for ANNA'),(5,'three positions on human/machine distinction'),(29,'conditions for documentary status'),(31,'understanding alone insufficient'),(39,'preserve or redact before deletion')]:
 add('Donner',f'Appendix A Table A1 turn {turn}','ChatGPT-4o','dialogue proper','AI turn',ans)
for loc,tool,ctx,cond,ans in [('Figure 4 left','SDXL','weighted prompt experiment','weighting','greater emphasis on mist'),('Figure 4 right','SDXL','weighted prompt experiment','weighting','greater emphasis on sunrise'),('Figure 12 image 1','ChatGPT-4o','biodiversity sequence','initial','initial biodiversity request'),('Figure 12 image 2','ChatGPT-4o','biodiversity sequence','repeat','request more biodiversity'),('Figure 12 image 3','ChatGPT-4o','biodiversity sequence','repeat','request more biodiversity'),('Figure 12 image 4','ChatGPT-4o','biodiversity sequence','repeat','request more biodiversity')]:add('Colombo',loc,tool,ctx,cond,ans)
for loc,tool,ans in [('Figure 1a','DALL-E 2','turkey inside cooling tower'),('Figure 1b','DALL-E 2','happy nuclear plant worker without risks'),('Figure 1c','Midjourney','nuclear power plant')]:add('Joynt',loc,tool,'nuclear images','illustration',ans)
for n,field,prompt,ans in [(39,'emission wavelength',1,'color instead of wavelength'),(39,'emission wavelength',2,'color instead of wavelength'),(39,'emission wavelength',3,'543 nm'),(46,'quantum efficiency',2,'incorrect percentage'),(46,'quantum efficiency',3,'incorrect percentage'),(50,'quantum efficiency',3,'incorrect percentage')]:
 add('Lee',f'Results: article {n}, {field}, Prompt {prompt}','ChatGPT 3.5',field,f'Prompt {prompt}',ans)
for loc,ctx,cond,ans in [('Figure 4E','first branch','CSV','mode omitted'),('Figure 4F','first branch','frontend display','mode and some values omitted'),('Figure 4G','first branch','follow-up display','regenerated values inconsistent with CSV'),('Figure 4H','second branch','initial','individual rather than population summaries'),('Figure 4I','second branch','clarification','incorrect output persisted'),('Figure 4J','third branch','initial','values truncated')]:add('Sabounchi',loc,'ChatGPT 5.3','CBC summary '+ctx,cond,ans)
for lang,ans in [('Python','50%'),('Stata','76%'),('R','67%')]:add('Winberg',f'Table 1, {lang}, Diff-in-Diff','ChatGPT4.0 Pro (as reported)','Diff-in-Diff',lang,ans)
assert len(R)==30 and len({(r['family'],r['locator']) for r in R})==30
# Encode selectors independently of answer. Constant family context is always known.
# Use finite corpus group homogeneity, not real search accuracy.
keys={'document':(), 'model':('tool',),'task':('tool','context','condition'),'component':('locator',)}
def evaluate(rows,fields,target):
 g=defaultdict(list)
 for r in rows:g[(r['family'],*(r[k] for k in fields))].append(r)
 good=sum(len(v) for v in g.values() if len({r[target] for r in v})==1)
 mixed=[{'selector':list(k),'units':[r['id'] for r in v],'answers':sorted({r[target] for r in v})} for k,v in g.items() if len({r[target] for r in v})>1]
 return dict(n=len(rows),determined=good,ambiguous=len(rows)-good,groups=len(g),mixed=mixed)
report={}
for scope,rows in [('all',R),('development',[r for r in R if r['partition']=='development']),('held_out',[r for r in R if r['partition']=='held_out'])]+[(f,[r for r in R if r['family']==f]) for f in D]:
 report[scope]={k:{'identity':evaluate(rows,fields,'id'),'reported_answer':evaluate(rows,fields,'reported_answer')} for k,fields in keys.items()}
# Exact minimal selectors from the development partition, evaluated with same schema on holdout.
fields=('tool','context','condition','locator');tr=[r for r in R if r['partition']=='development'];te=[r for r in R if r['partition']=='held_out']
for target in ('id','reported_answer'):
 valid=[s for n in range(5) for s in combinations(fields,n) if evaluate(tr,s,target)['ambiguous']==0]
 mins=[s for s in valid if not any(set(t)<set(s) for t in valid)]
 report['transfer_'+target]=[dict(fields=s,development=evaluate(tr,s,target),held_out=evaluate(te,s,target)) for s in mins]
out=HERE/'results';out.mkdir(exist_ok=True)
with (out/'public_records.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(R[0]));w.writeheader();w.writerows(R)
(out/'public_audit.json').write_text(json.dumps(report,indent=2)+'\n')
print('DOCUMENTARY UNITS:',len(R),'FAMILIES:',len(D))
for sc in ['all','development','held_out',*D]:
 print(sc,[(k,v['identity']['determined'],v['reported_answer']['determined']) for k,v in report[sc].items()])
print('transfer',[(k,[(x['fields'],x['held_out']['determined']) for x in report[k]]) for k in ('transfer_id','transfer_reported_answer')])
