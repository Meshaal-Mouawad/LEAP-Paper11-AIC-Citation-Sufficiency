"""Independent expanded JSON-LD encoding and graph-native queries.

Uses PROV-O, Web Annotation, CiTO, DCMI and RDF. Local IRIs are individuals
(e.g., decisions and dependency roles). No LEAP-specific predicates are used.
"""
from collections import defaultdict, deque
from hashlib import sha256

PROV = "http://www.w3.org/ns/prov#"
OA = "http://www.w3.org/ns/oa#"
CITO = "http://purl.org/spar/cito/"
DCT = "http://purl.org/dc/terms/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
BASE = "https://example.org/aic-benchmark/"
REF_HASH = "4e5ffc773959f406b5c478e6c2f75af93059510abbee6beb6e14000fb12f6121"


def iri(x):
    return BASE+x


def local(x):
    return x.removeprefix(BASE)


class Builder:
    def __init__(self):
        self.nodes = {}

    def node(self, id_, type_=None):
        node = self.nodes.setdefault(id_, {"@id":id_})
        if type_:
            node.setdefault("@type", [])
            if type_ not in node["@type"]:
                node["@type"].append(type_)
        return node

    def add(self, subject, predicate, value, literal=False):
        objects = self.node(subject).setdefault(predicate, [])
        term = {"@value" if literal else "@id": value}
        if term not in objects:
            objects.append(term)

    def export(self):
        # Entity and property order carry no information.
        return [self.nodes[k] for k in sorted(self.nodes)]


def standards_graph(world):
    b = Builder()
    for event, model in sorted(world["generation_models"].items()):
        b.node(iri(event), PROV+"Activity")
        b.node(iri(model), PROV+"SoftwareAgent")
        b.add(iri(event), PROV+"wasAssociatedWith", iri(model))
    for version, item in sorted(world["versions"].items()):
        obj, gen = iri(version), iri("production/"+version)
        b.node(gen, PROV+"Activity")
        b.add(gen, DCT+"isPartOf", iri(item["event"]))
        b.node(obj, PROV+"Entity")
        b.add(obj, PROV+"wasGeneratedBy", gen)
        b.add(obj, PROV+"value", item["text"], literal=True)
        for parent, role in sorted(item["inputs"].items()):
            u = iri("qualified-usage/"+version+"/"+parent)
            role_id = iri("role/"+role)
            b.node(u, PROV+"Usage")
            b.node(role_id, PROV+"Role")
            b.add(gen, PROV+"used", iri(parent))
            b.add(gen, PROV+"qualifiedUsage", u)
            b.add(u, PROV+"entity", iri(parent))
            b.add(u, PROV+"hadRole", role_id)
    for evidence, access in sorted(world["sources"].items()):
        b.node(iri(evidence), PROV+"Entity")
        b.node(iri("access/"+access), DCT+"RightsStatement")
        b.add(iri(evidence), DCT+"accessRights", iri("access/"+access))
    for i,(anchor, use) in enumerate(sorted(world["uses"].items())):
        link = iri("incorporation/"+str(i+1))
        b.node(link, OA+"Annotation")
        b.add(link, OA+"motivatedBy", OA+"linking")
        b.add(link, OA+"hasTarget", iri(anchor))
        b.add(link, OA+"hasBody", iri(use["version"]))
        for ev in sorted(use["evidence"]):
            b.add(iri(anchor), CITO+"citesAsEvidence", iri(ev))
    for key,review in sorted(world["reviews"].items()):
        review_id = iri(key)
        activity = iri("assessment/"+key)
        b.node(review_id, OA+"Annotation")
        b.add(review_id, OA+"motivatedBy", OA+"assessing")
        b.add(review_id, OA+"hasTarget", iri(review["target"]))
        b.add(review_id, OA+"hasBody", iri("decision/"+review["decision"]))
        b.node(activity, PROV+"Activity")
        b.add(activity, PROV+"used", iri(review["version"]))
        b.add(review_id, PROV+"wasGeneratedBy", activity)
    return b.export()


class Graph:
    def __init__(self, nodes):
        self.by_sp = defaultdict(set)
        self.by_po = defaultdict(set)
        for node in nodes:
            subject = node["@id"]
            for pred,objects in node.items():
                if pred.startswith("@"):
                    continue
                for obj in objects:
                    value = obj["@id"] if "@id" in obj else obj["@value"]
                    self.by_sp[subject,pred].add(value)
                    self.by_po[pred,value].add(subject)

    def objects(self, s, p):
        return self.by_sp.get((s,p), set())

    def subjects(self, p, o):
        return self.by_po.get((p,o), set())

    def annotations(self, anchor, motivation):
        return self.subjects(OA+"hasTarget",anchor) & self.subjects(OA+"motivatedBy",OA+motivation)

    def incorporated(self, anchor):
        return {v for link in self.annotations(anchor,"linking") for v in self.objects(link,OA+"hasBody")}


def query_standards(nodes, question, target):
    g = Graph(nodes)
    anchor = iri(target)
    if question == "generation":
        processes = {p for v in g.incorporated(anchor) for p in g.objects(v,PROV+"wasGeneratedBy")}
        return sorted({local(e) for p in processes for e in g.objects(p,DCT+"isPartOf")})
    if question == "incorporated":
        return sorted(map(local,g.incorporated(anchor)))
    if question == "evidence":
        return sorted(map(local,g.objects(anchor,CITO+"citesAsEvidence")))
    if question == "review":
        versions = g.incorporated(anchor)
        decisions = set()
        for ann in g.annotations(anchor,"assessing"):
            activities = g.objects(ann,PROV+"wasGeneratedBy")
            if any(g.objects(a,PROV+"used") & versions for a in activities):
                decisions |= g.objects(ann,OA+"hasBody")
        return sorted(d.removeprefix(iri("decision/")) for d in decisions)
    if question == "affected":
        pending, reached = deque([anchor]), set()
        material = g.subjects(PROV+"hadRole",iri("role/material"))
        while pending:
            version = pending.popleft()
            if version in reached:
                continue
            reached.add(version)
            for usage in g.subjects(PROV+"entity",version) & material:
                for gen in g.subjects(PROV+"qualifiedUsage",usage):
                    pending.extend(g.subjects(PROV+"wasGeneratedBy",gen))
        links = set.union(set(), *(g.subjects(OA+"hasBody",v) for v in reached))
        links &= g.subjects(OA+"motivatedBy",OA+"linking")
        return sorted({local(t) for link in links for t in g.objects(link,OA+"hasTarget")})
    if question == "access":
        return sorted(x.removeprefix(iri("access/")) for x in g.objects(anchor,DCT+"accessRights"))
    if question == "fixity":
        value, = g.objects(anchor,PROV+"value")
        return ["agrees" if sha256(value.encode("utf-8")).hexdigest()==REF_HASH else "differs"]
    if question == "declared_models":
        # Only models associated with generation activities of incorporated outputs.
        versions = {v for a in g.subjects(OA+"motivatedBy",OA+"linking") for v in g.objects(a,OA+"hasBody")}
        processes = {p for v in versions for p in g.objects(v,PROV+"wasGeneratedBy")}
        generations = {e for p in processes for e in g.objects(p,DCT+"isPartOf")}
        return sorted({local(m) for e in generations for m in g.objects(e,PROV+"wasAssociatedWith")})
    raise KeyError(question)
