"""Local LEAP-AIC register 0.2. Validate a deposit, resolve a record, trace an impact.

The public command projects a pre-authorized open record set. The directory holding
the full deposit is private to its custodian and requires access control elsewhere.
"""
import argparse
import base64
from collections import defaultdict, deque
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


HERE = Path(__file__).resolve().parent
GROUPS = ("generations", "versions", "sources", "works", "uses", "supports", "reviews")
SCHEMA = json.loads((HERE / "profile.schema.json").read_text(encoding="utf-8"))


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def requirement(condition, message):
    if not condition:
        raise ValueError(message)


def read_graph(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Register:
    """Validate the full JSON deposit at initialization; resolve returns isolated copies."""

    def __init__(self, graph):
        self.graph = deepcopy(graph)
        Draft202012Validator(SCHEMA).validate(self.graph)
        self.index = {}
        self.children = defaultdict(set)
        for group in GROUPS:
            for row in self.graph[group]:
                identifier = row["id"]
                requirement(identifier not in self.index, "Duplicate identity: " + identifier)
                self.index[identifier] = (group, row)
        self._validate_links()

    def _row(self, identifier, group):
        item = self.index.get(identifier)
        requirement(item is not None and item[0] == group, "Expected " + group + ": " + identifier)
        return item[1]

    def _validate_links(self):
        degrees = {}
        all_children = defaultdict(set)
        for version in self.graph["versions"]:
            self._row(version["generation"], "generations")
            parents = set()
            for dependency in version["dependencies"]:
                parent = dependency["version"]
                self._row(parent, "versions")
                requirement(parent not in parents, "Duplicate parent within a version")
                parents.add(parent)
                all_children[parent].add(version["id"])
                if dependency["role"] == "material":
                    self.children[parent].add(version["id"])
            degrees[version["id"]] = len(parents)
            if "bytes_b64" in version:
                raw = base64.b64decode(version["bytes_b64"], validate=True)
                requirement(digest(raw) == version["digest"], "Output bytes do not match digest")
            requirement(version["access"] != "open" or "bytes_b64" in version,
                        "An open version requires deposited bytes")
        queue = deque(identifier for identifier, count in degrees.items() if count == 0)
        remaining = len(degrees)
        while queue:
            current = queue.popleft()
            remaining -= 1
            for child in all_children[current]:
                degrees[child] -= 1
                if not degrees[child]:
                    queue.append(child)
        requirement(remaining == 0, "Version dependencies contain a cycle")
        for use in self.graph["uses"]:
            self._row(use["version"], "versions")
            self._row(use["work"], "works")
        for support in self.graph["supports"]:
            self._row(support["use"], "uses")
            self._row(support["source"], "sources")
        for review in self.graph["reviews"]:
            self._row(review["use"], "uses")
            self._row(review["version"], "versions")
            self._row(review["evidence"], "sources")

    def resolve(self, identifier):
        return deepcopy(self.index[identifier][1])

    def current_reviews(self, use_id):
        use = self._row(use_id, "uses")
        return sorted(r["id"] for r in self.graph["reviews"]
                      if r["use"] == use_id and r["version"] == use["version"])

    def affected_uses(self, version_id):
        self._row(version_id, "versions")
        affected_versions = {version_id}
        queue = deque([version_id])
        while queue:
            for child in self.children[queue.popleft()]:
                if child not in affected_versions:
                    affected_versions.add(child)
                    queue.append(child)
        return sorted(use["id"] for use in self.graph["uses"] if use["version"] in affected_versions)

    def check_successor(self, successor):
        """Require every earlier record to remain byte-semantically identical in a new snapshot."""
        for identifier, (group, row) in self.index.items():
            requirement(identifier in successor.index and successor.index[identifier] == (group, row),
                        "Changed or removed historical record: " + identifier)

    def public(self):
        """Export explicitly open rows whose required references can also be released.

        A dependency list is indivisible: an open version with a restricted ancestor
        is withheld, including descendants, instead of publishing a partial lineage.
        """
        public = {rid for rid, (_, row) in self.index.items() if row["access"] == "open"}
        while True:
            visible = {rid for rid in public if self._references(*self.index[rid]) <= public}
            if visible == public:
                break
            public = visible
        out = {"profile": self.graph["profile"]}
        for group in GROUPS:
            out[group] = [deepcopy(r) for r in self.graph[group] if r["id"] in public]
        return out

    @staticmethod
    def _references(group, row):
        if group == "versions":
            return {row["generation"]} | {d["version"] for d in row["dependencies"]}
        if group == "uses":
            return {row["work"], row["version"]}
        if group == "supports":
            return {row["source"], row["use"]}
        if group == "reviews":
            return {row["use"], row["version"], row["evidence"]}
        return set()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deposit")
    parser.add_argument("action", choices=("validate", "resolve", "affected", "reviews", "export-open", "check-successor"))
    parser.add_argument("id", nargs="?")
    parser.add_argument("--open-view", action="store_true")
    args = parser.parse_args()
    register = Register(read_graph(args.deposit))
    if args.open_view:
        register = Register(register.public())
    if args.action in ("resolve", "affected", "reviews") and not args.id:
        parser.error("operation requires a record identifier")
    if args.action == "check-successor":
        if not args.id or args.open_view:
            parser.error("check-successor requires a full successor deposit path")
        successor = Register(read_graph(args.id))
        register.check_successor(successor)
        result = {"historical_records_preserved": len(register.index), "successor_records":len(successor.index)}
    elif args.action == "validate":
        result = {g: len(register.graph[g]) for g in GROUPS}
    elif args.action == "resolve":
        result = register.resolve(args.id)
    elif args.action == "affected":
        result = register.affected_uses(args.id)
    elif args.action == "reviews":
        result = register.current_reviews(args.id)
    else:
        result = register.public()
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
