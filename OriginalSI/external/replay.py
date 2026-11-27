"""Reproduce the independent F(AI)²R external artifact case; requires RDFLib."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from rdflib import Graph, Namespace, RDF

AIPROV = Namespace("https://w3id.org/aiprov/ns#")
PROV = Namespace("http://www.w3.org/ns/prov#")
TAG_COMMIT = "5cac5009802107d80a32a01bd08f7d46e48acb05"
SNAPSHOT_COMMIT = "75ff0c3eeb66bc6733dd75ee6958276e980f8f1d"
ZENODO = "https://zenodo.org/api/records/21836247/files/"
GIT = "https://raw.githubusercontent.com/noheton/f-ai2-r/"
INPUTS = {
    "release.ttl": (ZENODO + "provenance-v0.18.0.ttl/content",
                    "3052533609f6c73b4c0e686e45aa88abc388eeba827d02eb518cd47163535657"),
    "release.json": (ZENODO + "metrics-v0.18.0.json/content",
                     "c7e29e4ffb24cc680d883cbba21ab69042d7f744df6b1e2b9803eed491dcaef2"),
    "historical.ttl": (GIT + SNAPSHOT_COMMIT + "/provenance.ttl",
                       "ae25a6a197db6a791675376753c0bb29e3d3fecbc27e4360551b9b0cd0f88ae7"),
    "historical.json": (GIT + SNAPSHOT_COMMIT + "/doc/metrics.json",
                        "c7e29e4ffb24cc680d883cbba21ab69042d7f744df6b1e2b9803eed491dcaef2"),
}
INPUTS.update({
    "prior.ttl": ("https://zenodo.org/api/records/21667684/files/provenance-v0.17.0.ttl/content",
                  "9b0910cc4102fbd9bec71ece20d9406eabaebedef5c5edd8c5f0f42789175314"),
    "prior.json": ("https://zenodo.org/api/records/21667684/files/metrics-v0.17.0.json/content",
                   "c7e29e4ffb24cc680d883cbba21ab69042d7f744df6b1e2b9803eed491dcaef2"),
})
QUANTITIES = ("triples", "sources", "claims")


def input_bytes(cache, name):
    url, expected = INPUTS[name]
    path = cache / name
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(url, timeout=45) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Input SHA-256 mismatch: " + name)
    if not path.exists():
        path.write_bytes(data)
    return data


def parse_graph(data):
    return Graph().parse(data=data, format="turtle")


def counts(graph):
    return {
        "triples": len(graph),
        "sources": len(set(graph.subjects(RDF.type, AIPROV.Source))),
        "claims": len(set(graph.subjects(RDF.type, AIPROV.Claim))),
    }


def query_claims(graph):
    def objects(node, predicate):
        return sorted(str(item) for item in graph.objects(node, predicate))

    rows = []
    for claim in sorted(graph.subjects(RDF.type, AIPROV.Claim)):
        rows.append({
            "claim": str(claim),
            "generating_activity": objects(claim, PROV.wasGeneratedBy),
            "attributed_agent": objects(claim, PROV.wasAttributedTo),
            "verification_state": objects(claim, AIPROV.verificationState),
        })
    return rows


def replay(cache):
    cache.mkdir(exist_ok=True, parents=True)
    data = {name: input_bytes(cache, name) for name in INPUTS}
    if not data["release.json"] == data["historical.json"] == data["prior.json"]:
        raise ValueError("The three metrics snapshots have different bytes.")
    metrics = json.loads(data["release.json"])
    prior = counts(parse_graph(data["prior.ttl"]))
    historical = counts(parse_graph(data["historical.ttl"]))
    release_graph = parse_graph(data["release.ttl"])
    released = counts(release_graph)
    rows = [{
        "quantity": key, "reported": metrics[key], "v0.17.0_graph": prior[key], "v0.18.0_graph": released[key],
        "historical_graph": historical[key],
    } for key in QUANTITIES]
    claims = query_claims(release_graph)
    return {
        "record_dois": {"0.17.0": "10.5281/zenodo.21667684", "0.18.0": "10.5281/zenodo.21836247"},
        "tag_commit": TAG_COMMIT, "last_metrics_commit": SNAPSHOT_COMMIT,
        "metrics_generated_utc": metrics["_generated"],
        "quantities": rows, "claim_records": claims,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Cache of original public inputs")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    args = parser.parse_args()
    result = replay(args.cache)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    with (args.out / "counts.csv").open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(result["quantities"][0]))
        writer.writeheader()
        writer.writerows(result["quantities"])
    for row in result["quantities"]:
        print(row["quantity"], row["reported"], row["v0.17.0_graph"], row["v0.18.0_graph"], row["historical_graph"])


if __name__ == "__main__":
    main()
