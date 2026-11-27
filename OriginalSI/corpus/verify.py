"""Check each saved summary independently from its row records."""
import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

base = Path(__file__).resolve().parent
for module,summary in [('recover_citations.py','occurrence_results.json'),
                       ('match_transcripts.py','transcript_results.json'),
                       ('rank_transcripts.py','ranked_results.json')]:
    observed=json.loads(subprocess.check_output([sys.executable,str(base/module)]))
    assert observed==json.loads((base/summary).read_text()), summary
with (base/'occurrences.csv').open() as file:
    rows=list(csv.DictReader(file))
assert len(rows)==636
assert len({r['worksheet_row'] for r in rows})==636
labels=Counter((r['model'],r['topic']) for r in rows)
assert len(labels)==84 and min(labels.values())==2 and max(labels.values())==17
assert sum(int(r['work_fabricated']) for r in rows)==195
for filename,key in [('transcript_matches.csv','rule'),('ranked_matches.csv','mode')]:
    with (base/filename).open() as file:
        matches=list(csv.DictReader(file))
    assert len(matches)==1272 and len({(r['worksheet_row'],r[key]) for r in matches})==1272
cases=json.loads((base/'cases.json').read_text())
manifest={r['filename'] for r in json.loads((base/'source_files.json').read_text())}
assert len({r['doi'] for r in cases})==5
assert {file for r in cases for file in r['files']}==manifest
print('Verified 3 summaries, 636 unique occurrence rows, 84 groups, both sets of 1,272 matching results, and 5 cases.')
