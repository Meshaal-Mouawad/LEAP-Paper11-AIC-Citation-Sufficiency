"""Check declared release behavior using the public example and solely fictional fields."""
import base64
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PROFILE = Path(__file__).resolve().parents[1] / "profile"
sys.path.insert(0, str(PROFILE))
from register import GROUPS, Register, read_graph
from bind_manuscript import SENTENCE, record, verify

def main():
    graph = read_graph(PROFILE / "constructed.json")
    def member(group, ident):
        return next(row for row in graph[group] if row["id"] == "urn:example:" + ident)
    protected = member("versions", "v6")
    source = member("sources", "s2")
    source.update(access="restricted", label="Fictional trial ledger", locator="urn:sample:fictional-controlled-ledger")
    parent = member("versions", "v7")
    parent["access"] = "open"
    use = member("uses", "u5")
    extra = dict(parent, id="urn:sample:grandchild", dependencies=[{"role":"context", "version":parent["id"]}])
    graph["versions"].append(extra)
    extra_use = dict(use, id="urn:sample:grandchild-use", version=extra["id"])
    direct_use = dict(use, id="urn:sample:direct-use", version=protected["id"])
    graph["uses"].extend([direct_use, extra_use])
    register = Register(graph)
    open_graph = register.public()
    released = Register(open_graph)
    available_id = member("uses","u1")["id"]
    assert source["id"] in register.index and source["id"] not in released.index
    assert source["locator"] not in json.dumps(open_graph)
    assert source["label"] not in json.dumps(open_graph)
    assert not {protected["id"], parent["id"],extra["id"], use["id"], extra_use["id"],direct_use["id"]} & released.index.keys()
    assert register.current_reviews(available_id) == ["urn:example:r2"]
    assert released.current_reviews(available_id) == []
    assert set(released.index) <= set(register.index)
    assert register.resolve(source["id"])["access"] == "restricted"
    assert register.resolve(protected["id"])["bytes_b64"] not in json.dumps(open_graph)
    assert all(row["access"] == "open" for group in GROUPS for row in open_graph[group])
    assert released.public() == open_graph
    with TemporaryDirectory() as tmp:
        test = Path(tmp) / "manuscript.txt"
        test.write_text(SENTENCE + "\n", encoding="utf-8")
        certificate = record(test)
        verify(test, certificate)
        assert len(certificate["uses"]) == 1
        assert certificate["uses"][0]["selector"] == {"type":"TextQuoteSelector","exact":SENTENCE}
        assert base64.b64decode(certificate["versions"][0]["bytes_b64"]).decode() == SENTENCE
    print(json.dumps({
        "fixture":"constructed.json plus fictional restricted assessment and two descendant/use controls",
        "custodian_rows":len(register.index),"released_rows":len(released.index),
        "released_restricted_sources":0,"released_private_locator_or_label":False,
        "released_direct_or_descendant_uses":[uid for uid in [direct_use["id"],use["id"],extra_use["id"]] if uid in released.index],
        "complete_current_review_count":len(register.current_reviews(available_id)),
        "public_current_review_count":len(released.current_reviews(available_id)),
        "reprojection_stable":released.public()==open_graph,
        "worked_example_single_text_selector_verified":True},indent=2))
if __name__ == "__main__":
    main()
