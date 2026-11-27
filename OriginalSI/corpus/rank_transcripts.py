"""Rank the public generated papers by their best matching paragraph."""
import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from recover_citations import DIGEST, NS, ROOT, SOURCE, sheet
from match_transcripts import DOC_SOURCE, documents


def trigrams(text):
    lowered = unicodedata.normalize('NFKC', text).casefold()
    cleaned = ' '.join(re.findall(r'[^\W_]+', lowered, flags=re.UNICODE))
    return {cleaned[i:i+3] for i in range(len(cleaned)-2)}


def gather(xlsx, docx):
    if hashlib.sha256(xlsx).hexdigest() != DIGEST:
        raise ValueError('The compiled data differ from the inspected publisher workbook.')
    texts = documents(docx)
    postings = defaultdict(list)
    labels, sizes = [], []
    for label, doc in texts.items():
        for para in doc.split('\n'):
            grams = trigrams(para)
            if not grams:
                continue
            ix = len(labels)
            labels.append(label)
            sizes.append(len(grams))
            for gram in grams:
                postings[gram].append(ix)
    records = []
    with ZipFile(io.BytesIO(xlsx)) as z:
        table = ET.fromstring(z.read('xl/sharedStrings.xml'))
        strings = [''.join(t.text or '' for t in s.findall('.//s:t', NS)) for s in table]
        for row, r in sheet(z, 'xl/worksheets/sheet2.xml', strings):
            if r.get('A') not in {'3.5','4'} or not r.get('C','').isdigit():
                continue
            target = r['A'], int(r['C'])
            query = trigrams(r['E'])
            overlap = Counter(i for g in query for i in postings[g])
            best = {label: (0,1) for label in texts}
            for i,n in overlap.items():
                den = len(query) + sizes[i]
                a,b = best[labels[i]]
                if n*b > a*den:
                    best[labels[i]] = n, den
            scores = {k:Fraction(2*n,d) for k,(n,d) in best.items()}
            for mode in ('all_papers','known_model'):
                candidates = list(texts) if mode == 'all_papers' else [k for k in texts if k[0] == target[0]]
                top = max(scores[k] for k in candidates)
                tied = [k for k in candidates if scores[k]==top]
                rank = 1+sum(scores[k]>scores[target] for k in candidates)
                records.append(dict(worksheet_row=row, mode=mode, target_model=target[0],target_topic=target[1],
                                    top_score=f'{float(top):.6f}', target_rank=rank, top_count=len(tied),
                                    top_papers='|'.join(f'GPT-{m}_topic_{t}' for m,t in tied)))
    return records


def summarize(rows):
    report = {}
    for mode in ('all_papers','known_model'):
        sub = [r for r in rows if r['mode'] == mode]
        rank1 = [r for r in sub if int(r['target_rank']) == 1]
        report[mode] = dict(n=len(sub),
                            unique_expected_top=sum(int(r['top_count']) == 1 for r in rank1),
                            tied_top_including_expected=sum(int(r['top_count']) > 1 for r in rank1),
                            expected_below_top=len(sub)-len(rank1),
                            worst_expected_rank=max(int(r['target_rank']) for r in sub))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workbook',type=Path)
    parser.add_argument('--documents',type=Path)
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--out',type=Path)
    args = parser.parse_args()
    if args.fetch and (args.workbook or args.documents):
        parser.error('Provide files or use --fetch.')
    if bool(args.workbook) != bool(args.documents):
        parser.error('Both source files are required.')
    if args.fetch or args.workbook:
        def source(path,url):
            if path:
                return path.read_bytes()
            return urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
        rows = gather(source(args.workbook,SOURCE),source(args.documents,DOC_SOURCE))
        if args.out:
            args.out.mkdir(parents=True,exist_ok=True)
            with (args.out / 'ranked_matches.csv').open('w',newline='',encoding='utf-8') as f:
                writer = csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    else:
        with (ROOT / 'ranked_matches.csv').open(newline='',encoding='utf-8') as f:
            rows=list(csv.DictReader(f))
    report=json.dumps(summarize(rows),indent=2)+'\n'
    if args.out:
        (args.out / 'ranked_results.json').write_text(report)
    else:
        print(report,end='')


if __name__ == '__main__':
    main()
