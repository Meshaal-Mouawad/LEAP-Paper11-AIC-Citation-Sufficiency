"""Materialize a fully valid deposit and query the local LEAP-AIC 0.2 register."""
import base64
import hashlib
import sys
from pathlib import Path

PROFILE_DIR = Path(__file__).resolve().parent.parent / 'profile'
sys.path.insert(0,str(PROFILE_DIR))
from register import Register

BASE = 'https://example.org/aic-benchmark/'
FIXITY_TARGET = '4e5ffc773959f406b5c478e6c2f75af93059510abbee6beb6e14000fb12f6121'


def rid(label):
    return BASE+label


def make_work_text(anchors):
    return {anchor: 'Synthetic manuscript passage '+anchor+'.' for anchor in anchors}


def aic_deposit(world):
    sections = {k:[] for k in ('generations','versions','sources','works','uses','supports','reviews')}
    sections['profile'] = 'LEAP-AIC/0.2'
    for gen,model in sorted(world['generation_models'].items()):
        sections['generations'].append({
            'id':rid(gen),'access':'open','agent':'Synthetic drafting activity',
            'provider':None,'model':model,'snapshot':None,'basis':'reported'
        })
    for v,version in sorted(world['versions'].items()):
        data = version['text'].encode('utf-8')
        sections['versions'].append({
            'id':rid(v),'generation':rid(version['event']),'access':'open','creator':'Synthetic generator',
            'media_type':'text/plain; charset=utf-8','digest':'sha256:'+hashlib.sha256(data).hexdigest(),
            'bytes_b64':base64.b64encode(data).decode('ascii'),
            'dependencies':[{'version':rid(parent),'role':role} for parent,role in sorted(version['inputs'].items())]
        })
    for src,state in sorted(world['sources'].items()):
        sections['sources'].append({'id':rid(src),'label':'Synthetic source passage','access':state,'locator':rid(src)})
    reviewed = rid('synthetic-assessment-record')
    sections['sources'].append({
        'id':reviewed,'label':'Fixture assessment record; supplied as test input','access':'open','locator':reviewed
    })
    passages = make_work_text(sorted(world['uses']))
    for paper in sorted({a.split('#')[0] for a in passages}):
        text = '\n'.join(t for anchor,t in passages.items() if anchor.split('#')[0]==paper)+'\n'
        sections['works'].append({
            'id':rid(paper),'access':'open','label':paper,'media_type':'text/plain; charset=utf-8',
            'digest':'sha256:'+hashlib.sha256(text.encode('utf-8')).hexdigest()
        })
    for anchor,use in sorted(world['uses'].items()):
        paper=anchor.split('#')[0]
        sections['uses'].append({
            'id':rid(anchor),'access':'open','version':rid(use['version']),'work':rid(paper),
            'selector':{'type':'TextQuoteSelector','exact':passages[anchor]},'relation':'uses'
        })
        for src in sorted(use['evidence']):
            sections['supports'].append({
                'id':rid('support-'+str(len(sections['supports'])+1)),'access':'open',
                'use':rid(anchor),'source':rid(src),'source_selector':src.split('#')[1],'basis':'asserted'
            })
    for rev,r in sorted(world['reviews'].items()):
        sections['reviews'].append({
            'id':rid(rev),'access':'open','use':rid(r['target']),'version':rid(r['version']),
            'assessor':'Fixture procedure','assessment':r['decision'],'evidence':reviewed
        })
    return sections


def query_aic(deposit, question, target):
    register = Register(deposit)
    if question == 'declared_models':
        versions = {u['version'] for u in register.graph['uses']}
        generations = {register.resolve(v)['generation'] for v in versions}
        return sorted({register.resolve(e)['model'] for e in generations})
    target_id = rid(target)
    item = register.resolve(target_id)
    if question == 'incorporated':
        return [item['version'].removeprefix(BASE)]
    if question == 'generation':
        return [register.resolve(item['version'])['generation'].removeprefix(BASE)]
    if question == 'evidence':
        return sorted(s['source'].removeprefix(BASE) for s in register.graph['supports'] if s['use']==target_id)
    if question == 'review':
        return sorted(register.resolve(r)['assessment'] for r in register.current_reviews(target_id))
    if question == 'affected':
        return sorted(u.removeprefix(BASE) for u in register.affected_uses(target_id))
    if question == 'access':
        return [item['access']]
    if question == 'fixity':
        raw = base64.b64decode(item['bytes_b64'],validate=True)
        return ['agrees' if hashlib.sha256(raw).hexdigest()==FIXITY_TARGET else 'differs']
    raise KeyError(question)
