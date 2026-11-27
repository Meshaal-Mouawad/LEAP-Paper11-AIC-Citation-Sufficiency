"""Observed explicit property projections from the three full GitHub graph texts."""
import csv,json
from pathlib import Path
P=Path(__file__).resolve().parent
snapshots=[
 {'name':'historical','ref':'75ff0c3eeb66bc6733dd75ee6958276e980f8f1d','blob':'a6d0033241880c7f1457b537448d9f0b1ff0253b','sha256':'ae25a6a197db6a791675376753c0bb29e3d3fecbc27e4360551b9b0cd0f88ae7','bytes':316794,'triples':3323,'sources':75,'claims':8,'audit_linked_sources':73,'original_sha_match':True},
 {'name':'git_017','ref':'v0.17.0','blob':'7412008b25bffc6667b4a1e3d0a9cadeddda61f4','sha256':'9b0910cc4102fbd9bec71ece20d9406eabaebedef5c5edd8c5f0f42789175314','bytes':320720,'triples':3366,'sources':75,'claims':8,'audit_linked_sources':75,'original_sha_match':True},
 {'name':'git_018','ref':'5cac5009802107d80a32a01bd08f7d46e48acb05','blob':'febf4014d3814cf77336f29ea6586d62747504ef','sha256':'e7fbb4a4f01451be5cdec756320a2bababd2ee67d22a1d5fbdf43516380bdba1','bytes':351508,'triples':3627,'sources':90,'claims':8,'audit_linked_sources':89,'original_sha_match':False}]
for s in snapshots:s.update(metrics_blob='21ea8c930487242843961a6ba8c3a76f3a450675',metrics_sha256='c7e29e4ffb24cc680d883cbba21ab69042d7f744df6b1e2b9803eed491dcaef2',metrics_bytes=2052,metrics_generated='2026-07-28T11:53:18+00:00',metrics_triples=3323,metrics_sources=75,metrics_claims=8,graph_url=f'https://github.com/noheton/f-ai2-r/blob/{s["ref"]}/provenance.ttl',metrics_url=f'https://github.com/noheton/f-ai2-r/blob/{s["ref"]}/doc/metrics.json')
# Retain the historical empty state separately from a node not explicitly typed Source in a snapshot.
groups={
 'VVV':'''02-background-tex 03-dilution-tex 05-skill-tex 06-meta-experiment-tex 07-discussion-tex CHANGELOG-md README-md SKILL-md VERIFICATION-md aiprov-promote-yml aiprovenance-v0-skill build_metrics-py build_paper_preview-py build_review_list-py dashboard-html fabricated-citations2023 gpt-fabricated2024 main-pdf main-tex metrics-json operators-json paper-preview-html provenance-ttl provlog-py references-bib''',
 'HHH':'''aas-part1-idta aas-part1-v30rc02 agent-skills-spec anthropic-pricing attention2017 better-architecture2025 chatgpt-wrote-it2023 datasheets2021 easa-ai-concept2024 eu-ai-act2024 fair2016 fair2r-repo hmc-conference2025 memas2024 model-collapse2024 modelcards2019 obscurity-is-dead oecd-ai-principles opm2010 pav2013 perverse-incentives2017 prov-agent2025 prov-o2013 provenance-overview2022 publishing-strain2024 rocrate2022 shepard shepard-fork uncertainty-prov2026 unhide-helmholtz-kg urhg-para2 usco-ai-copyrightability2025''',
 'DDD':'ai-hallucination2023 doctors-vs-algorithms2026',
 'AAA':'''c2pa-spec chatgpt-priorities2023 credit-niso2022 credit2019 hmc in-toto2019 llm-homogenization2024 manubot2019 micropub2014 nanopub2010 oecd-aim paper-mills2021 resistance-welding2024 ultrasonic-welding2025''',
 'EVV':'aiprov-schema-ttl panel-2026-07-28-json',
 'NNR':'bacon1620 fair2r-data2026 hmc-kip2022 kant-groundwork kant-krv plato-theaetetus popper1959 traceability1994 wittgenstein-tractatus',
 'NNA':'esa-a2i-roadmap eu-ai-icons2026 fairdo2020 retracted-citations2022',
 'NNV':'faq-ai-gwp2025',
 'NNE':'venues-md'}
values={'V':'source-vendored','H':'human-confirmed','D':'human-read','A':'ai-confirmed','R':'reference-resolved','E':'NO_STATE_RECORDED','N':'SOURCE_NOT_RECORDED'}
from collections import Counter
base='https://noheton.org/f-ai2-r/prov/'
rows=[]
for pattern,ids in groups.items():
 for id in ids.split():
  for s,state in zip(snapshots,pattern):
   rows.append(dict(source_uri=base+'source/'+id,snapshot=s['name'],graph_sha256=s['sha256'],present=int(state!='N'),state=values[state],explicit_state_uri=base+'verification/'+values[state] if state not in 'EN' else ''))
assert len(rows)==270 and len({r['source_uri'] for r in rows})==90
for s in snapshots:
 c=Counter(r['state'] for r in rows if r['snapshot']==s['name']);assert len([r for r in rows if r['snapshot']==s['name'] and r['present']])==s['sources'];s['state_counts']=dict(c)
# Claim records are stable across the three graphs.
claims=[]
for s in snapshots:
 for i,activity in enumerate(['s01-bootstrap','s01-bootstrap','s05-literature-sweep','s06-dilution-section','s07-eu-ai-act','s08-paper-scaffolding','s22-vendored-gate','s47-novelty-sweep'],1):
  claims.append(dict(claim_uri=base+f'claim/c{i}',snapshot=s['name'],generating_activity=base+'activity/'+activity,attributed_agent=base+'agent/claude-code',verification_state=base+'verification/ai-confirmed'))
# Counts of linked AuditPass events for all IDs with varying sets, as returned by the connector analysis.
audit_changes={'aiprov-schema-ttl':[0,1,1],'bacon1620':[0,0,1],'esa-a2i-roadmap':[0,0,1],'eu-ai-icons2026':[0,0,1],'fair2r-data2026':[0,0,1],'fairdo2020':[0,0,2],'faq-ai-gwp2025':[0,0,3],'hmc-kip2022':[0,0,1],'kant-groundwork':[0,0,1],'kant-krv':[0,0,1],'panel-2026-07-28-json':[0,1,1],'plato-theaetetus':[0,0,1],'popper1959':[0,0,1],'retracted-citations2022':[0,0,2],'traceability1994':[0,0,1],'wittgenstein-tractatus':[0,0,1]}
audit_rows=[dict(source_uri=base+'source/'+id,snapshot=s['name'],auditpass_count=count) for id,counts in audit_changes.items() for s,count in zip(snapshots,counts)]
for name,data in [('graph_source_records.csv',rows),('graph_claim_records.csv',claims),('graph_changed_audit_counts.csv',audit_rows)]:
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys());w.writeheader();w.writerows(data)
(P/'graph_snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n')
print('source-snapshot records',len(rows),'claim-snapshot records',len(claims))
