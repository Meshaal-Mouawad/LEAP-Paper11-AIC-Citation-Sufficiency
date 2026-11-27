"""Find each Appendix 3 citation string in the 84 Appendix 2 model/topic documents."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from recover_citations import DIGEST, NS, ROOT, SOURCE, sheet

DOC_DIGEST = 'ff3252bfc86242c6a687d9710d107512fca4b72bc58968c482685f81adeb51bb'
DOC_SOURCE = SOURCE.replace('MOESM3_ESM.xlsx','MOESM2_ESM.docx')
WORD_NS = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}


def documents(data):
    if hashlib.sha256(data).hexdigest() != DOC_DIGEST:
        raise ValueError('The generated-text appendix differs from the inspected publisher file.')
    with ZipFile(io.BytesIO(data)) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    blocks = {}
    key = None
    for p in root.findall('.//w:p', WORD_NS):
        line = ''.join(t.text or '' for t in p.findall('.//w:t', WORD_NS))
        heading = re.fullmatch(r'GPT-(3\.5|4), TOPIC (\d+)', line.strip(), re.I)
        if heading:
            key = heading[1], int(heading[2])
            assert key not in blocks
            blocks[key] = []
        elif key is not None:
            blocks[key].append(line)
    assert set(blocks) == {(m,t) for m in ['3.5','4'] for t in range(1,43)}
    return {k:'\n'.join(lines) for k,lines in blocks.items()}


def fold(s):
    return ' '.join(s.split()).casefold()


def gather(xlsx, docx):
    if hashlib.sha256(xlsx).hexdigest() != DIGEST:
        raise ValueError('The compiled data differ from the inspected publisher workbook.')
    document = documents(docx)
    folded = {k:fold(text) for k,text in document.items()}
    result = []
    with ZipFile(io.BytesIO(xlsx)) as z:
        table = ET.fromstring(z.read('xl/sharedStrings.xml'))
        strings = [''.join(t.text or '' for t in s.findall('.//s:t', NS)) for s in table]
        for row, r in sheet(z, 'xl/worksheets/sheet2.xml', strings):
            if r.get('A') not in {'3.5','4'} or not r.get('C','').isdigit():
                continue
            true = r['A'], int(r['C'])
            for name, needle, haystacks in [('exact',r['E'],document),('folded',fold(r['E']),folded)]:
                candidates = [k for k,t in haystacks.items() if needle in t]
                result.append({'worksheet_row':row,'rule':name,'model':true[0],'topic':true[1],
                               'candidate_count':len(candidates),'target_found':int(true in candidates),
                               'candidate_papers':'|'.join(f'GPT-{m}_topic_{t}' for m,t in candidates)})
    return result


def summarize(rows):
    answer = {}
    for name in ('exact','folded'):
        values = [r for r in rows if r['rule']==name]
        counts = Counter()
        for row in values:
            n = int(row['candidate_count'])
            found = bool(int(row['target_found']))
            if not n:
                counts['no_match'] += 1
            elif n == 1 and found:
                counts['unique_expected_paper'] += 1
            elif n > 1 and found:
                counts['ambiguous_including_expected'] += 1
            else:
                counts['matched_other_papers_only'] += 1
        answer[name] = {key:counts[key] for key in (
            'unique_expected_paper','ambiguous_including_expected','no_match','matched_other_papers_only')}
        answer[name]['total'] = len(values)
    return answer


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
            return urlopen(Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=60).read()
        rows = gather(source(args.workbook, SOURCE),source(args.documents, DOC_SOURCE))
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            with (args.out / 'transcript_matches.csv').open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    else:
        with (ROOT / 'transcript_matches.csv').open(newline='',encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
    report = json.dumps(summarize(rows), indent=2) + '\n'
    if args.out:
        (args.out / 'transcript_results.json').write_text(report)
    else:
        print(report, end='')


if __name__ == '__main__':
    main()
