"""Recover the authors' citation-occurrence keys from Walters and Wilder's Appendix 3."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ('https://static-content.springer.com/esm/art%3A10.1038%2F'
          's41598-023-41032-5/MediaObjects/41598_2023_41032_MOESM3_ESM.xlsx')
DIGEST = 'c35535822a581e2692b572c6e3fd09f63b67fc6947a5d75d234ec5dbe7530cef'
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def sheet(archive, path, strings):
    root = ET.fromstring(archive.read(path))
    for row in root.findall('.//s:row', NS):
        values = {}
        for cell in row.findall('s:c', NS):
            value = cell.findtext('s:v', default='', namespaces=NS)
            if value:
                if cell.get('t') == 's':
                    value = strings[int(value)]
                key = re.match(r'[A-Z]+', cell.attrib['r']).group()
                values[key] = value
        if values:
            yield int(row.get('r')), values


def extract(workbook):
    if hashlib.sha256(workbook).hexdigest() != DIGEST:
        raise ValueError('The workbook differs from the inspected publisher file.')
    with ZipFile(io.BytesIO(workbook)) as archive:
        shared = ET.fromstring(archive.read('xl/sharedStrings.xml'))
        strings = [''.join(t.text or '' for t in s.findall('.//s:t', NS)) for s in shared]
        papers = list(sheet(archive, 'xl/worksheets/sheet1.xml', strings))
        citations = list(sheet(archive, 'xl/worksheets/sheet2.xml', strings))
    assert papers[0][1]['F'] == 'Number of works listed in the bibliography'
    assert citations[0][1]['E'] == 'ChatGPT citation'
    assert citations[0][1]['N'] == 'Work itself is fabricated'
    # The worksheet includes summary or legend cells outside the two data tables.
    paper_counts = {(r['A'], int(r['C'])): int(r['F']) for _, r in papers
                    if r.get('A') in {'3.5', '4'} and r.get('C', '').isdigit()}
    records = []
    for number, cell in citations:
        if cell.get('A') not in {'3.5','4'} or not cell.get('C', '').isdigit():
            continue
        assert cell['N'] in {'0','1'}
        label = Decimal(cell['D']).quantize(Decimal('0.01'))
        raw = cell['E']
        records.append({
            'worksheet_row': number,
            'model': cell['A'],
            'topic': int(cell['C']),
            'citation_number': f'{label:.2f}',
            'raw_string_sha256': hashlib.sha256(raw.encode('utf-8')).hexdigest(),
            'folded_string_sha256': hashlib.sha256(' '.join(raw.split()).casefold().encode('utf-8')).hexdigest(),
            'work_fabricated': int(cell['N']),
        })
    pairs = Counter((r['model'], r['topic']) for r in records)
    assert dict(pairs) == {k:v for k,v in paper_counts.items() if v > 0}
    return records, paper_counts


KEYS = {
    'model': ('model',),
    'topic': ('topic',),
    'model_topic': ('model', 'topic'),
    'citation_number': ('citation_number',),
    'raw_string': ('raw_string_sha256',),
    'folded_string': ('folded_string_sha256',),
    'model_plus_raw_string': ('model', 'raw_string_sha256'),
    'model_topic_citation_number': ('model', 'topic', 'citation_number'),
}


def summarize(records):
    result = {
        'n_occurrences': len(records),
        'n_papers_with_citations': len({(r['model'], r['topic']) for r in records}),
        'n_topics': len({r['topic'] for r in records}),
        'fabrication_codings': dict(sorted(Counter(r['work_fabricated'] for r in records).items())),
        'by_model': {}, 'keys': {}
    }
    for model in sorted({r['model'] for r in records}):
        sub = [r for r in records if r['model'] == model]
        result['by_model'][model] = {
            'occurrences':len(sub), 'coded_fabricated': sum(r['work_fabricated'] for r in sub)}
    for name, fields in KEYS.items():
        groups = defaultdict(list)
        for r in records:
            groups[tuple(r[k] for k in fields)].append(r)
        single = sum(len(g) == 1 for g in groups.values())
        collisions = [g for g in groups.values() if len(g) > 1]
        mixed = [g for g in collisions if len({r['work_fabricated'] for r in g}) > 1]
        result['keys'][name] = {
            'distinct_keys': len(groups), 'uniquely_recovered_occurrences': single,
            'ambiguous_occurrences':len(records) - single,
            'collision_groups':len(collisions), 'largest_candidate_set':max(map(len,groups.values())),
            'mixed_fabrication_groups':len(mixed),
            'occurrences_in_mixed_fabrication_groups':sum(map(len,mixed))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workbook', type=Path)
    parser.add_argument('--fetch', action='store_true', help='retrieve the publisher workbook')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.fetch and args.workbook:
        parser.error('Select either --fetch or --workbook')
    if args.fetch or args.workbook:
        workbook = (args.workbook.read_bytes() if args.workbook else
                    urlopen(Request(SOURCE, headers={'User-Agent':'Mozilla/5.0'}), timeout=60).read())
        records, papers = extract(workbook)
        assert len(papers) == 84 and sum(papers.values()) == len(records) == 636
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            with (args.out / 'occurrences.csv').open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(records[0]))
                writer.writeheader()
                writer.writerows(records)
    else:
        with (ROOT / 'occurrences.csv').open(newline='',encoding='utf-8') as f:
            records = list(csv.DictReader(f))
        for r in records:
            r['topic'] = int(r['topic'])
            r['work_fabricated'] = int(r['work_fabricated'])
    result = summarize(records)
    if args.out:
        (args.out / 'occurrence_results.json').write_text(json.dumps(result, indent=2) + '\n')
    else:
        print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
