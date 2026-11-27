"""Structured declaration, linked archive, and compact contribution-profile encoders."""
from base64 import b64encode, b64decode
from hashlib import sha256

REFERENCE_HASH = "4e5ffc773959f406b5c478e6c2f75af93059510abbee6beb6e14000fb12f6121"


def digest_outcome(payload):
    return ["agrees" if sha256(payload).hexdigest() == REFERENCE_HASH else "differs"]


def declaration(world):
    # A disclosure is available for EACH manuscript version, not only the collection.
    papers = {}
    for target, use in world["uses"].items():
        paper = target.split("#")[0]
        entry = papers.setdefault(paper, {"models": set(), "references": set(), "decisions": set()})
        event = world["versions"][use["version"]]["event"]
        entry["models"].add(world["generation_models"][event])
        entry["references"].update(use["evidence"])
    for review in world["reviews"].values():
        papers[review["target"].split("#")[0]]["decisions"].add(review["decision"])
    return {paper: {key:sorted(value) for key,value in record.items()} for paper,record in papers.items()}


def linked_archive(world):
    events = [
        {"identifier": k, "model": model} for k,model in sorted(world["generation_models"].items())
    ]
    deposit = {}
    for version, item in world["versions"].items():
        payload = item["text"].encode("utf-8")
        deposit[version] = {
            "event": item["event"], "payload_base64": b64encode(payload).decode("ascii"),
            "sha256": sha256(payload).hexdigest(), "parents": sorted(item["inputs"]),
        }
    return {
        "declarations": declaration(world), "events": events, "outputs": deposit,
        "anchors": {url: u["version"] for url,u in world["uses"].items()},
        "access_catalog": world["sources"].copy()
    }


def compact_profile(world):
    deposit = linked_archive(world)
    deposit["input_roles"] = [
        [version, parent, role] for version, item in sorted(world["versions"].items())
        for parent, role in sorted(item["inputs"].items())
    ]
    deposit["evidence_at"] = {target: sorted(use["evidence"]) for target,use in world["uses"].items()}
    deposit["review_log"] = [
        {"id": k, **rec} for k,rec in sorted(world["reviews"].items())
    ]
    return deposit


def query_declaration(decl, question, target):
    if question == "declared_models":
        return sorted({m for paper in decl.values() for m in paper["models"]})
    return None


def query_archive(archive, question, target):
    if question == "declared_models":
        return query_declaration(archive["declarations"], question, target)
    if question == "incorporated":
        return [archive["anchors"][target]]
    if question == "generation":
        return [archive["outputs"][archive["anchors"][target]]["event"]]
    if question == "access":
        return [archive["access_catalog"][target]]
    if question == "fixity":
        return digest_outcome(b64decode(archive["outputs"][target]["payload_base64"], validate=True))
    return None


def query_profile(profile, question, target):
    if question == "evidence":
        return profile["evidence_at"][target]
    if question == "review":
        version = profile["anchors"][target]
        return sorted({r["decision"] for r in profile["review_log"]
                       if r["target"] == target and r["version"] == version})
    if question == "affected":
        # Fixed point over material edges, including the originally corrected revision.
        reached = {target}
        while True:
            children = {child for child,parent,role in profile["input_roles"]
                        if role == "material" and parent in reached}
            if children <= reached:
                return sorted(t for t,v in profile["anchors"].items() if v in reached)
            reached.update(children)
    return query_archive(profile, question, target)
