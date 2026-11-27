# Historical replay of a published provenance graph

## Research question

Which archived input reproduces the production-state counts reported for a real AI-assisted paper? We examined the public provenance record for Florian Krebs's *F(AI)²R: Who Did What, and Who Checked?* The target is Table II (printed page 7 of the PDF in the v0.18.0 release). Its caption expressly dates the quantities to the time of writing. We compared the three directly reproducible graph cardinalities in that table: triples, sources and claims. Logged activities aggregate a producer-specific type list, while other rows involve reference checks, human status, telemetry or costs. We selected this publicly accessible case for its explicit authoring-time declarations, deposited graphs and preserved revision history. It supplies one external demonstration.

## Retrieval and deterministic query

1. Enumerate the released versions in the publisher's record family: https://zenodo.org/api/records/21836247/versions . The response at inspection contained two versions. v0.17.0 is https://doi.org/10.5281/zenodo.21667684 and v0.18.0 is https://doi.org/10.5281/zenodo.21836247. In each, take the matching named metrics JSON and provenance TTL.
2. Identify the newest commit modifying `doc/metrics.json` reachable from release tag v0.18.0. The tag points to `5cac5009802107d80a32a01bd08f7d46e48acb05`. Git equivalent: `git log -1 --format=%H 5cac5009802107d80a32a01bd08f7d46e48acb05 -- doc/metrics.json`. Result: `75ff0c3eeb66bc6733dd75ee6958276e980f8f1d`. Take `doc/metrics.json` and `provenance.ttl` at that commit. This selection rule uses file history, independent of the resulting count.
3. Compare the three metrics JSON files byte for byte. Read `triples`, `sources` and `claims`. The field `_generated` records 2026-07-28 11:53:18 UTC. Read the identical quantities using direct graph cardinalities and explicit RDF types, without inference. This matches the original [count definitions, lines 57–78](https://github.com/noheton/f-ai2-r/blob/5cac5009802107d80a32a01bd08f7d46e48acb05/scripts/build_metrics.py#L57-L78). The observation concerns reproducibility of a recorded quantity under input selection. It makes no judgment about whether the public project's snapshotting policy is appropriate.
4. Query all explicit `aiprov:Claim` instances in v0.18.0 for `prov:wasGeneratedBy`, `prov:wasAttributedTo`, and `aiprov:verificationState`. Only explicitly recorded triples were read. The script does not judge whether the claim text is correct.

## Reproduce

Run from this directory using Python 3, an empty cache and a network connection. Cached runs then work offline. Six source files are fingerprinted before parsing. The two release-file hashes for v0.18.0 may also be checked against the deposited checksum manifest. A cache with changed bytes raises an error.

```sh
python -m pip install -r requirements.txt
python replay.py --cache /tmp/fai2r-archive --out /tmp/fai2r-output
diff observed/counts.csv /tmp/fai2r-output/counts.csv
diff observed/result.json /tmp/fai2r-output/result.json
```

## Results

| Quantity | At writing (published Table II and identical metrics JSON files) | v0.17.0 release graph | v0.18.0 release graph | Graph at last metrics change |
|---|---:|---:|---:|---:|
| RDF triples | 3,323 | 3,366 | 3,652 | 3,323 |
| Sources | 75 | 75 | 90 | 75 |
| Claims | 8 | 8 | 8 | 8 |
| Exact agreements with published counts | — | 2/3 | 1/3 | 3/3 |

Hash prefixes of the three graph files, in the same order as the three observed graph columns, are `9b0910cc`, `30525336` and `ae25a6a1`. All three metrics JSON files have SHA-256 `c7e29e4ffb24cc680d883cbba21ab69042d7f744df6b1e2b9803eed491dcaef2`. The differing RDF counts reflect an evolving graph and the stated temporal scope of the published table. One unchanged field provides a control against treating every quantity as changed. The historical commit provides a reproducible locator in the existing platform.

The v0.18.0 graph also explicitly attributed all eight claims to the recorded AI agent, linked each to its generating activity and assigned each the recorded state `ai-confirmed`. For example, the persisted record for `claim/c4` identifies `activity/s06-dilution-section`, `agent/claude-code` and `verification/ai-confirmed`. The full identifiers queried are in `observed/result.json`. A downstream citation can preserve these distinctions when it links to a claim or excerpt. The result describes what the originating archive records.

## Sources

Krebs, F. (2026). *F(AI)²R provenance record and analysis data* (Version 0.17.0) [Software and data]. Zenodo. https://doi.org/10.5281/zenodo.21667684

Krebs, F. (2026). *F(AI)²R provenance record and analysis data (aiprov)* (Version 0.18.0) [Software and data]. Zenodo. https://doi.org/10.5281/zenodo.21836247

Krebs, F. (2026). *F(AI)²R: Who did what, and who checked? Verifiable AI provenance as an executable skill* [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2607.25637 (the arXiv record can be updated; the PDF used for Table II is `paper-v0.18.0.pdf` in Zenodo, SHA-256 `19cf43bb55581004be56484169c4d64310b14fc945dc67b0a8ef58b0e38c9221`).
