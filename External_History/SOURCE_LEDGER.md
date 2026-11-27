# R2 public evidence ledger — 24 November 2026

## R3_P1 source correction — 25 November 2026

The original ledger below is retained. Two source transcriptions were checked again for the P1 intake. Manubot manuscript PR30 has ten formal review submissions (eight COMMENTED and two APPROVED); CCC PR30 has two COMMENTED submissions, giving twelve across the two reviewed proposals. The PhenoPLIER PR62 changed path content/04.20.00.traits_clustering.md measures 16,745 UTF-16 units. Matching base/head hashes, unique review IDs and diff SHA-256 are preserved in ../project/evidence/P1_SOURCE_RECEIPT.json.

The working CSVs, generator and result witnesses contain these corrections. The exact original R2 values remain in ../Prior_Versions/LEAP_AIC_CSA_R2_Research_Package.zip. A targeted replay preserves all determinacy counts, transfer results, minimal sets and repairs; the output delta is in ../project/verification/correction_result_delta.json. This amendment does not change source selection or mark other original artifacts as freshly retrieved.

## Acquisition and reproducibility

The primary sources were retrieved and inspected using the public repository connector. Three full Turtle graphs and their metrics JSON files were processed in the connector's JavaScript execution environment; a strict flat-Turtle parser consumed the entire retrieved token stream and deduplicated RDF triples. SHA-256 was computed over the UTF-8 graph bytes and checked against the previous recorded inputs (hash implementation checked against the standard `abc` vector). The resulting counts and source/claim projections were transcribed to local files; the complete external graph bytes were not copied to this container. The 29 public PR records, all 249 returned Markdown file patches, formal review lists, and five full abstract versions were inspected using repository retrieval. PR and patch projections in this package preserve the observed fields, locators and measured patch lengths, not copies of every raw external object. Git blob identity is taken from the API; the five actual abstract texts were also compared. A distinct second local implementation checks group-determinacy counts by enumerating pairs with equal projections and unequal answers.

Run `python evaluate.py` and `python verify.py` from this directory to reproduce the reported comparisons from the frozen derived inputs. `raw_replay.py` is an additional source-reacquisition route for a network-enabled machine (`pip install rdflib`; `python raw_replay.py --out raw_check`); it records mismatches rather than replacing R2. A GitHub token supplied through the environment may be needed for API rate limits. The network route is provided but was not executed in the restricted container. For manually downloaded files, `--offline` checks a cache prepared with the specified filenames. A live PR base, head, status or API patch can change, so record retrieval date and any differences. Do not silently update the frozen corpus.

## Primary source 1 — F(AI)²R

- Historical commit: https://github.com/noheton/f-ai2-r/tree/75ff0c3eeb66bc6733dd75ee6958276e980f8f1d
- v0.17.0 Git tree: https://github.com/noheton/f-ai2-r/tree/v0.17.0
- v0.18.0 Git commit: https://github.com/noheton/f-ai2-r/tree/5cac5009802107d80a32a01bd08f7d46e48acb05
- Producer count definitions: https://github.com/noheton/f-ai2-r/blob/5cac5009802107d80a32a01bd08f7d46e48acb05/scripts/build_metrics.py#L57-L78
- Zenodo deposits: https://doi.org/10.5281/zenodo.21667684 and https://doi.org/10.5281/zenodo.21836247 (prior manuscript Table II, printed p. 7, as documented in R1).
- See `graph_snapshots.json` for file URLs, complete SHA-256 digests, API blob IDs, byte lengths, explicit RDF counts, and state counts. Source and claim projection rows are in `graph_source_records.csv` and `graph_claim_records.csv`. `graph_changed_audit_counts.csv` records changes in associated audit-event counts. A source state is the recorded relation, not adjudicated correctness. The historical and v0.17.0 graphs match the prior hashes; the v0.18.0 Git graph differs from the prior Zenodo deposit. The metrics file is unchanged across the three retrieved graphs.

## Primary source 2 — Manubot AI-assisted authoring

Pividori, M., & Greene, C. S. (2024). A publishing infrastructure for artificial intelligence (AI)-assisted academic authoring. *Journal of the American Medical Informatics Association, 31*(9), 2103–2113. https://doi.org/10.1093/jamia/ocae139. Published article inspected for the repository-based author assessment design. Three original manuscript project repositories were selected based on that study. Exact included URLs are in `pr_records.csv`:

- https://github.com/greenelab/ccc-manuscript (12 PRs)
- https://github.com/greenelab/phenoplier_manuscript (12 PRs)
- https://github.com/greenelab/manubot-gpt-manuscript (5 PRs)

All 29 matching titles returned from the search were retained. The other two manuscript names were searched but not located by that route; the original paper links separate assessment repositories. The search is not exhaustive of every AI revision. Individual patch paths and UTF-16 code-unit counts are in `patch_records.csv`. Full abstract file commit/blob locators for the same-base counterexample are in `raw_abstract_blobs.csv`. PR state and formal review counts describe the retrieved records only. The connector did not return review commit binding. The proposal head is not necessarily a raw model response (notably PR30 of Manubot-AI has 12 commits). No final publication adoption, individual generation events or independent scientific validation are inferred.

## Original artifacts not freshly recovered

- Exact Zenodo v0.18.0 graph: https://zenodo.org/api/records/21836247/files/provenance-v0.18.0.ttl/content ; previously recorded SHA-256 `3052533609f6c73b4c0e686e45aa88abc388eeba827d02eb518cd47163535657`. Direct binary download was unavailable in this environment. The archived original result is kept and distinguished from the Git artifact.
- Walters and Wilder (2023), https://doi.org/10.1038/s41598-023-41032-5, generated papers in Supplementary Appendix 2: https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-023-41032-5/MediaObjects/41598_2023_41032_MOESM2_ESM.docx . The exact original archive of 84 generated texts was not reacquired. The original 636-row workbook is retained and hash-verified in the baseline. Existing archived transcript retrieval results are not labeled as freshly reproduced.

## Scope and design decisions

This is retrospective source-based evaluation of recorded revision and provenance histories. The graph case was exploratory; the PR selection and family split were written before retrieving detailed PR outcomes. No preregistration or independent human coding is claimed. The empirical corpus comprises 29 related revision proposals across three projects plus three snapshots from a fourth project. They are heterogeneous, clustered units, not 32 independent complete AI production histories. No pooling into a general success rate. All results are AI-assisted; human analysis remains outstanding.

## P3 recovery — 26 November 2026

Both exact outstanding originals now available locally, with archived SHA-256 matches: `../project/P4_replay/inputs/walters_s2.docx` and `../project/P4_replay/inputs/provenance-v0.18.0.ttl`. Release checksum manifest also supplied; graph entry matches. The duplicate DOCX is not a second observation. Acquisition closed; fresh P4 computations not executed during P3. See `../project/evidence/P3_SOURCE_INTAKE.json` and `../project/VALIDATION_PROTOCOL.md`.
