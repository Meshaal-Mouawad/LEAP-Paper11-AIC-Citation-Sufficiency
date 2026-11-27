import base64
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from jsonschema import Draft202012Validator, ValidationError
from bind_manuscript import record, verify, SENTENCE
from register import Register, SCHEMA, digest, read_graph


HERE = Path(__file__).resolve().parent
ID = "urn:example:"


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.graph = read_graph(HERE/"constructed.json")
        self.registry = Register(self.graph)

    def test_schema_is_valid_draft2020_12(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_event_identity_stays_distinct_for_equal_bytes(self):
        a,b = [self.registry.resolve(ID+v) for v in ("v1","v2")]
        self.assertEqual(a["digest"], b["digest"])
        self.assertNotEqual(a["generation"], b["generation"])
        self.assertNotEqual(self.registry.affected_uses(a["id"]), self.registry.affected_uses(b["id"]))

    def test_same_generation_can_have_multiple_cited_versions(self):
        versions = [self.registry.resolve(ID+v) for v in ("v3","v4")]
        self.assertEqual(versions[0]["generation"], versions[1]["generation"])
        self.assertNotEqual(versions[0]["digest"],versions[1]["digest"])

    def test_mixed_agent_dependencies(self):
        combined = self.registry.resolve(ID+"v3")
        agents = []
        for dep in combined["dependencies"]:
            parent = self.registry.resolve(dep["version"])
            agents.append(self.registry.resolve(parent["generation"])["agent"])
        self.assertEqual(agents,["Fixture agent 1","Fixture agent 2"])

    def test_integrity_checks_actual_decoded_bytes(self):
        self.graph["versions"][0]["bytes_b64"] = base64.b64encode(b"Changed").decode()
        with self.assertRaisesRegex(ValueError,"digest"):
            Register(self.graph)

    def test_invalid_base64_rejected(self):
        self.graph["versions"][0]["bytes_b64"] = "/!/"
        with self.assertRaises(ValueError):
            Register(self.graph)

    def test_missing_open_bytes_rejected(self):
        del self.graph["versions"][0]["bytes_b64"]
        with self.assertRaisesRegex(ValueError,"bytes"):
            Register(self.graph)

    def test_future_and_context_only_uses_excluded_from_material_closure(self):
        self.assertEqual(self.registry.affected_uses(ID+"v3"),[ID+"u1"])
        self.assertEqual(self.registry.affected_uses(ID+"v1"),[ID+"u1",ID+"u2"])
        self.assertEqual(self.registry.affected_uses(ID+"v2"),[ID+"u1",ID+"u4"])

    def test_current_review_excludes_stale_version(self):
        self.assertEqual(self.registry.current_reviews(ID+"u1"),[ID+"r2"])
        self.assertEqual(self.registry.resolve(ID+"r2")["assessment"],"challenged")
        self.assertEqual(self.registry.current_reviews(ID+"u2"),[])

    def test_support_points_to_specific_use_and_source_selector(self):
        support = self.registry.resolve(ID+"support1")
        self.assertEqual(support["source_selector"],"Table 1, row 2")
        self.assertEqual(self.registry.resolve(support["use"])["version"],ID+"v4")

    def test_duplicate_identity_rejected_across_types(self):
        self.graph["works"][0]["id"]=ID+"v1"
        with self.assertRaisesRegex(ValueError,"Duplicate identity"):
            Register(self.graph)

    def test_unresolved_dependency_rejected(self):
        self.graph["versions"][3]["dependencies"][0]["version"]=ID+"absent"
        with self.assertRaisesRegex(ValueError,"Expected versions"):
            Register(self.graph)

    def test_multiple_roles_for_same_edge_rejected(self):
        deps = self.graph["versions"][3]["dependencies"]
        deps.append({"role":"context","version":deps[0]["version"]})
        with self.assertRaisesRegex(ValueError,"Duplicate parent"):
            Register(self.graph)

    def test_cycle_mixing_material_and_context_rejected(self):
        self.graph["versions"][0]["dependencies"]=[{"role":"context","version":ID+"v4"}]
        with self.assertRaisesRegex(ValueError,"cycle"):
            Register(self.graph)

    def test_unknown_fields_fail_closed(self):
        self.graph["uses"][0]["secret_prompt"]="sensitive sample"
        with self.assertRaises(ValidationError):
            Register(self.graph)

    def test_unsupported_provider_attestation_rejected(self):
        self.graph["generations"][0]["basis"]="provider-signed"
        with self.assertRaises(ValidationError):
            Register(self.graph)

    def test_full_custody_vs_open_export(self):
        open_graph = Register(self.registry.public())
        for rid in ("v6","v7","u5"):
            self.assertTrue(self.registry.resolve(ID+rid))
            with self.assertRaises(KeyError):
                open_graph.resolve(ID+rid)
        self.assertEqual(open_graph.public(),open_graph.graph)

    def test_closed_dependency_hidden_from_otherwise_open_review(self):
        self.graph["sources"][1]["access"]="metadata-only"
        reg=Register(Register(self.graph).public())
        self.assertEqual(reg.current_reviews(ID+"u1"),[])
        self.assertEqual(reg.resolve(ID+"support1")["source"],ID+"s1")

    def test_later_snapshot_preserves_every_historical_record(self):
        successor = deepcopy(self.graph)
        successor["sources"].append({"id":ID+"s3","access":"open","label":"Additional evidence","locator":ID+"additional"})
        self.registry.check_successor(Register(successor))
        successor["versions"][0]["creator"] = "Changed"
        with self.assertRaisesRegex(ValueError,"Changed or removed"):
            self.registry.check_successor(Register(successor))

    def test_deletion_of_unreferenced_historical_record_rejected(self):
        successor = deepcopy(self.graph)
        successor["reviews"].pop()
        with self.assertRaisesRegex(ValueError,"Changed or removed"):
            self.registry.check_successor(Register(successor))

    def test_resolution_isolation(self):
        self.registry.resolve(ID+"v1")["creator"]="edited"
        self.assertEqual(self.registry.resolve(ID+"v1")["creator"],"Fixture creator 1")

    def test_manuscript_hash_and_unique_selector(self):
        with tempfile.TemporaryDirectory() as scratch:
            p=Path(scratch)/"article.tex"
            p.write_text("Example.\n"+SENTENCE+"\n")
            graph=record(p)
            verify(p,graph)
            p.write_text("Revised example.\n"+SENTENCE+"\n")
            with self.assertRaisesRegex(ValueError,"differs"):
                verify(p,graph)

    def test_ambiguous_selector_rejected(self):
        with tempfile.TemporaryDirectory() as scratch:
            p=Path(scratch)/"article.tex"
            p.write_text(SENTENCE+"\n"+SENTENCE)
            with self.assertRaisesRegex(ValueError,"found 2"):
                record(p)

    def test_docx_selector_across_runs(self):
        with tempfile.TemporaryDirectory() as scratch:
            p=Path(scratch)/"article.docx"
            text = SENTENCE.split(" ",1)
            xml=('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                 '<w:body><w:p><w:r><w:t>'+text[0]+' </w:t></w:r><w:r><w:t>'+text[1]+
                 '</w:t></w:r></w:p></w:body></w:document>')
            with ZipFile(p,"w") as archive:
                archive.writestr("word/document.xml",xml)
            verify(p,record(p))


if __name__ == "__main__":
    unittest.main(verbosity=2)
