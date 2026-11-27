# LEAP-AIC text contribution profile 0.2

A citation binds an individually identified contribution version to an exact passage of one version of a scholarly work. A separate support assertion links that use to a location in an evidentiary source. The author can cite the conventional source and deposit the AI contribution record alongside it.

## Record contract

| Record | Required meaning |
| --- | --- |
| Generation | A reported production event. Record a stable identifier, the declared agent, and the provider, model and snapshot if known. An unknown value is JSON null. The identifier must distinguish separate events that emit the same bytes. |
| Version | A citable byte sequence in a generation's revision history. Give it its own identifier, credited version creator, media type, SHA-256 fingerprint, access class and qualified predecessors. An open version must preserve the original bytes. A human-edited version names its editor separately from the originating event's agent. A subsequent AI call is a new generation; its version may depend on a preceding version. |
| Work | A particular manuscript file. Store the media type and the SHA-256 of the complete serialization. Different file serializations can have different work identifiers even when they display the same text. |
| Use | An immutable triple joining a work version, a selected passage and a contribution version. Record whether the passage quotes, adapts or uses the contribution. The local text profile requires an exact text selector. |
| Source | An evidentiary source or assessment record with a locator. A DOI and a table/section selector are suitable for a paper. Sources can also be data or code. The citation does not reveal undisclosed training inputs. |
| Support | A deposited assertion that a particular source location supports a particular use. A known citation belongs here even if the author has yet to verify support. |
| Review | An assessment event with a use identifier, the exact contribution version assessed, an assessor, an outcome and an evidence record. Report all matching assessments, including disagreement. A review on a different version is retained as historical evidence. |

All local identities must be unique across record types. The implementation accepts URI-shaped identifiers and resolves identifiers only against the supplied local deposit. Content digests are calculated over original bytes; normalization applies only when selecting manuscript text. The supplied example uses UUID URNs. Public resolver URLs and DOI registration require a separately designated repository.

## Dependency and correction rule

A predecessor is **material** when the depositor asserts that the later version uses its content in a way relevant to a correction. An edge is **context** when it records consulted material without carrying that correction dependency. Materiality is an explicit judgment. A producer records one role for each source-version/target-version pair in this text profile. Dependency edges form a directed acyclic graph.

For a corrected version, include a use if its cited version is the corrected version or if a directed path consisting entirely of material edges connects them. All queries range over recorded uses and the graph visible to the requester. The result lists passages for inspection. It does not assert that each passage contains an error. Affected-use lookup costs O(V+E+U) with an existing child-edge index, for V versions, E declared relationships and U uses. Whole-deposit loading and validation are separate operations.

A review is current for a use when both the use identifier and the cited version match. Outcomes can be supported, challenged or inconclusive. A new use or a new version requires matching review evidence to carry a review status.

## Preservation and access

Each deposited record is immutable within a history. A corrective statement, version or review receives a new record. The successor checker compares an earlier full deposit against a proposed successor and rejects changed or missing historical records. Inspecting one snapshot alone cannot establish its custody history.

An open version includes exact base64-encoded bytes and their SHA-256. Restricted and metadata-only records remain in custody. The open projection emits explicitly open records only when every required endpoint, including dependency ancestors, can also be released. If restricted review evidence is omitted, public resolution can return no matching review even when a custodian has one. Counts apply to the supplied view. A repository must approve every free-text field and the underlying document for release before exporting a public view. Store the full deposit separately. The local exporter neither authenticates users nor decides which facts an organization may release.

## Relationship to established formats

The underlying standards already provide relevant structures. PROV-O supplies activities, agents, entities and qualified relations with roles. W3C Web Annotation supplies source/selector targets, including text-quote selectors. A DataCite deposit can connect separately registered resources through version or other relationships. This profile specifies the identifiers, qualified dependency roles and join keys used by its queries. Its compact JSON is a native application serialization. The separate evaluation directory contains the integrated standards representation used for comparison.

- PROV-O, W3C Recommendation, 30 April 2013. https://www.w3.org/TR/prov-o/
- Web Annotation Data Model, W3C Recommendation, 23 February 2017. https://www.w3.org/TR/annotation-model/
- DataCite Metadata Schema 4.6, RelatedIdentifier. https://datacite-metadata-schema.readthedocs.io/en/4.6/properties/relatedidentifier/
- RFC 9562, Universally Unique IDentifiers (UUIDs), May 2024. https://www.rfc-editor.org/rfc/rfc9562

## Executable checks

Run all commands from this directory. Python 3.12 and jsonschema 4.26.0 were used for the reference run.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python check_closure.py --check closure_results.json
python register.py constructed.json validate
python register.py constructed.json affected urn:example:v1
python register.py constructed.json reviews urn:example:u1
python register.py constructed.json resolve urn:example:v4 --open-view
python register.py constructed.json export-open
python register.py constructed.json check-successor constructed.json
```

The constructed deposit contains artificial fixture content. Two independent generations produce the same bytes, a third combines their contributions, a later creator revises the result, an additional version cites a predecessor as context, and a final lineage includes restricted evidence. Querying v1 returns u1 and u2. Only r2 currently applies to u1 and its outcome is challenged. The local profile unit suite exercises 24 named cases.

The exhaustive experiment enumerates three possible roles (absent, context, material) for six forward edges on four ordered vertices. Each vertex has one recorded use. The reference oracle enumerates ordered subsequences of the vertices to find material paths and includes a zero-length path for direct use. The candidate implementation searches indexed material child edges. All 729 graphs, 16 origin/use pairs per graph and 11,664 decisions are included. The controls are direct-use lookup and reachability through both roles. Classification counts include every ordered pair, including pairs incompatible with the fixed temporal order. They describe this finite design space.

## The article's own worked example

The identifier specialist produced the sentence stored by `bind_manuscript.py` during development of the article. The generating agent transmitted the exact string to the lead agent, who incorporated it into the manuscript. The accepted deposit records the slice of the agent output designated as the contribution. The system and agent are self-reported. No independently verified model snapshot or human assessment is supplied.

The binder records the complete manuscript file digest and requires one exact sentence after joining whitespace runs. DOCX extraction joins Word text nodes within paragraphs. PDF extraction uses Poppler pdftotext. For TeX, Markdown or plain text the binder reads the UTF-8 source. All forms retain their own raw-byte digest. The current worked example does not need semantic normalization, stemming or punctuation changes.

```sh
python bind_manuscript.py verify ../LEAP_AIC_JASIST_Article.pdf manuscript_record.json
```

Run this command from the profile directory of the supplied supplement. Reissued files must receive their own binding. Run `python bind_manuscript.py create manuscript.docx replacement.json --title "Title"` to create one. An implementation can retain multiple bindings for different public renderings of the same paper.
