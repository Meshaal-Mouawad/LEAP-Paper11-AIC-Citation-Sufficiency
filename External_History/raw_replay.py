"""Optional reacquisition from public GitHub. Requires network, rdflib; token optional.
R2 originals remain unchanged. Store raw inputs and deviations in a separate directory.
This network route has not been executed in the restricted R2 container.
"""
import argparse,csv,hashlib,json,os,sys,datetime
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from rdflib import Graph,Namespace,RDF,URIRef
P=Path(__file__).resolve().parent
AP=Namespace('https://w3id.org/aiprov/ns#'); PROV=Namespace('http://www.w3.org/ns/prov#')

def rows(name):
    with (P/name).open(newline='') as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
def utf16(s):return len(s.encode('utf-16-le'))//2

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--offline',action='store_true',help='Use already cached raw inputs in --out. Never overwrite them.');p.add_argument('--graphs-only',action='store_true');args=p.parse_args();o=args.out;o.mkdir(parents=True,exist_ok=True)
    token=os.environ.get('GITHUB_TOKEN'); errors=[];checks=[]
    def get(name,url):
        path=o/name
        if path.exists():return path.read_bytes()
        if args.offline:raise FileNotFoundError(path)
        headers={'User-Agent':'LEAP-AIC-R2-replay'}
        if 'api.github.com' in url:
            headers['Accept']='application/vnd.github+json';headers['X-GitHub-Api-Version']='2022-11-28'
            if token:headers['Authorization']='Bearer '+token
        with urlopen(Request(url,headers=headers),timeout=60) as f:b=f.read()
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b);return b
    def ck(label,actual,expected):
        match=actual==expected;checks.append({'check':label,'match':match})
        if not match:errors.append({'check':label,'actual':actual,'expected':expected})
    def obj(g,u,p):return sorted(str(x) for x in g.objects(URIRef(u),p))
    graphs=json.loads((P/'graph_snapshots.json').read_text());ss=rows('graph_source_records.csv');cs=rows('graph_claim_records.csv')
    for s in graphs:
        name=s['name'];base='https://raw.githubusercontent.com/noheton/f-ai2-r/'+s['ref']+'/'
        b=get(name+'.ttl',base+'provenance.ttl');m=get(name+'.json',base+'doc/metrics.json')
        ck(name+' graph hash',sha(b),s['sha256']);ck(name+' metrics hash',sha(m),s['metrics_sha256'])
        g=Graph().parse(data=b,format='turtle');sources=set(str(x) for x in g.subjects(RDF.type,AP.Source));claims=set(str(x) for x in g.subjects(RDF.type,AP.Claim))
        ck(name+' graph counts',[len(g),len(sources),len(claims)],[s['triples'],s['sources'],s['claims']]);ck(name+' source inventory',sorted(sources),sorted(x['source_uri'] for x in ss if x['snapshot']==name and x['present']=='1'))
        for r in [x for x in ss if x['snapshot']==name]:
            u=r['source_uri'];present=u in sources;v=obj(g,u,AP.verificationState);ck(name+' '+u+' presence',present,r['present']=='1');ck(name+' '+u+' state',v,[r['explicit_state_uri']] if r['explicit_state_uri'] else [])
        for r in [x for x in cs if x['snapshot']==name]:
            u=r['claim_uri']
            for field,pred in [('generating_activity',PROV.wasGeneratedBy),('attributed_agent',PROV.wasAttributedTo),('verification_state',AP.verificationState)]:ck(name+' '+u+' '+field,obj(g,u,pred),[r[field]] if r[field] else [])
    if not args.graphs_only:
        for r in rows('raw_abstract_blobs.csv'):
            b=get('abstract_'+r['locator']+'.md','https://raw.githubusercontent.com/'+r['repo']+'/'+r['commit']+'/'+quote(r['path']));blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            ck('abstract '+r['locator']+' Git blob',blob,r['git_blob_sha']);ck('abstract '+r['locator']+' length',utf16(b.decode('utf-8')),int(r['utf16_units']))
        pr=rows('pr_records.csv');patch=rows('patch_records.csv')
        for r in pr:
            label=r['repo']+'#'+r['pr'];prefix=r['repo'].replace('/','__')+'/'+r['pr'];url='https://api.github.com/repos/'+r['repo']+'/pulls/'+r['pr']
            q=json.loads(get(prefix+'/pr.json',url));f=json.loads(get(prefix+'/files.json',url+'/files?per_page=100'));v=json.loads(get(prefix+'/reviews.json',url+'/reviews?per_page=100'))
            for field,actual in [('title',q['title']),('base_sha',q['base']['sha']),('head_sha',q['head']['sha']),('state',q['state']),('merged',str(int(q['merged']))),('commits',str(q['commits'])),('changed_files',str(q['changed_files'])),('review_count',str(len(v)))]:ck(label+' '+field,actual,r[field])
            expected={x['path']:int(x['patch_utf16_units']) for x in patch if x['repo']==r['repo'] and x['pr']==r['pr']};actual={x['filename']:utf16(x['patch']) if 'patch' in x else None for x in f if x['filename'].lower().endswith('.md')};ck(label+' patch paths and lengths',actual,expected)
    report={'run_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':len(checks),'matched':sum(x['match'] for x in checks),'differences':errors,'warning':'Live PR state and base/head/API patch representation may change. Differences are not silently substituted into R2.'};(o/'comparison.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return int(bool(errors))
if __name__=='__main__':sys.exit(main())
