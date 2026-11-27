# Comparative audit of AI contribution records

This directory contains the computational evaluation, row-level answers, and evidence for the manuscript. All publication histories, model labels, outputs, assessments, and manuscript passages in this experiment are constructed. Three synthetic manuscripts supply four separately identified document versions and six fragment targets. No registration service or online resolver is used.

## Reproduce

Keep this directory next to the accompanying `profile/` directory. The register arm imports its implementation and validates each deposit against its release schema. With Python 3.10+, install the two declared dependencies and run the evaluation:

```sh
python -m pip install -r requirements.txt
python evaluate.py --out reproduced
python check_sparql.py --out reproduced
python -m unittest -v test_evaluation.py
```

The evaluation and replay commands recompute the files committed under `results/`. The tests reproduce those files in a temporary directory, compare bytes, and exercise independent record and graph semantics. No external data, network communication, package registration, language model, or random generator is used during evaluation.

## Paired tasks

The five contribution versions come from five named generation activities in the base world. Two root outputs have the exact same UTF-8 bytes and distinct generation identifiers. Two intermediate versions each consult both roots, and a final version consults both intermediates. Each of those six inputs has one of two roles. A *material* input contributes to the recorded result. A *context* input is recorded as consulted. Reviews name a manuscript location and the exact contribution version assessed. Source links point to specific document passages. An access record represents the catalogue's declared policy.

The base world, eight changes, and the hand-written answer key occupy separate data files. The primary outcome is exact set equality on a case's one designated question, once for the base world and once for its changed partner. Eight pairs yield 16 tasks over nine distinct histories. The base world is reused across questions. This is a designed test suite with eight distinct task types. Replication totals concern deterministic checks.

| Case | Query supplied to reader | Paired change |
|---|---|---|
| I | Which generation produced the contribution cited at the specified fragment? | Exchange the generation identities of two byte-identical root outputs. |
| E | Which source passage is recorded as evidence for this fragment? | Exchange the two evidence links within a single version of paper A. Its reference list stays the same. |
| V | Which recorded assessment applies to the cited version at this fragment? | Exchange the two assessed versions. Both decisions and the manuscript location stay the same. |
| M | Which contribution version did this version-specific fragment incorporate? | Exchange the contributions cited at corresponding fragments in two versions of paper A. |
| C | Which recorded uses need inspection when the specified root version is corrected? | Exchange material and context roles on the inputs to the two intermediates. Include direct uses and descendants linked through a material path. |
| A | Which access state is catalogued for the specified source passage? | Exchange open and restricted states between two evidence objects. |
| F | Do the stored bytes match the provided reference fingerprint? | Change one digit in a deposited output. The external reference digest stays fixed. |
| D | Which model labels are reported for the incorporated outputs in the deposit? | Change the declared model label for all five activities. |

The reference string for F is UTF-8 text `Coefficient 0.40.` followed by one LF byte. Its SHA-256 is `4e5ffc773959f406b5c478e6c2f75af93059510abbee6beb6e14000fb12f6121`. In the changed history, the stored and internally recomputed digest agree with one another. The stored bytes differ from the separately supplied reference digest, so F returns “differs.”

## Encodings and query contract

| Encoding | Information available to its query program |
|---|---|
| Structured declaration | For each of the four manuscript versions, model list, source-passage reference list and set of recorded review dispositions. |
| Linked output archive | All declarations plus per-fragment version links, event and model identities, preserved bytes and digests, untyped parent links and source-access catalogue. |
| LEAP-AIC register | A release-0.2 deposit with exact fragment/version/source/review bindings and typed input edges. The evaluator calls the actual register's validation, resolution, applicable-review and correction-candidate APIs. |
| Integrated standards graph | Expanded JSON-LD with independently constructed PROV-O, Web Annotation, CiTO and DCMI statements, locally defined instance identifiers and role values. A separate graph reader answers the same questions using forward and inverse relations. |

Both full arms encode the same query-relevant facts. The archive is a specified strong repository scenario. No DOI provider, commercial repository, disclosure standard or publisher product is being scored. Cases scored on the **custodian's recorded data** include permission metadata for restricted evidence. Contents of restricted sources are never required for these tasks.

The graph uses `oa:hasTarget` and `oa:hasBody` for incorporation and assessment annotations, `cito:citesAsEvidence` for a fragment-to-source link, and `dcterms:accessRights` for the catalogue state. Each output has its own production activity belonging to its recorded event via `dcterms:isPartOf`; event identity may be shared by outputs. Input bindings use `prov:qualifiedUsage`, `prov:entity` and `prov:hadRole`. The role values are application-defined. The two graph algorithms for correction are implemented separately. The register internally builds parent-to-child indices over material edges. The RDF reader reconstructs qualified usages and follows the event/activity links. Both take the transitive closure and return the matching fragment identifiers. A second standards reader uses the RDFLib 7.1.4 JSON-LD parser and SPARQL engine. A CONSTRUCT query selects material qualified usages, then a property path finds derived versions. This reader independently reproduced all 16 paired and 128 supplementary answers. Standards and canonical term definitions:

- W3C PROV-O, https://www.w3.org/TR/prov-o/
- W3C Web Annotation Data Model, https://www.w3.org/TR/annotation-model/
- CiTO, https://sparontologies.github.io/cito/current/cito.html
- DCMI Metadata Terms, https://www.dublincore.org/specifications/dublin-core/dcmi-terms/
- W3C JSON-LD 1.1, https://www.w3.org/TR/json-ld11/

## Primary results

| Encoding | Exact answers / 16 | Abstentions / 16 | Wrong answers / 16 | Indistinguishable opposite-answer pairs / 8 | Upper bound on correct forced guesses / 16 |
|---|---:|---:|---:|---:|---:|
| Structured declaration | 2 | 14 | 0 | 7 | 9 |
| Linked output archive | 10 | 6 | 0 | 3 | 13 |
| LEAP-AIC register | 16 | 0 | 0 | 0 | 16 |
| Integrated standards graph | 16 | 0 | 0 | 0 | 16 |

Every query receives a target, a question, and only the serialized deposit for its arm. It has no case ID, changed-world flag, original unprojected world or answer key. An abstention indicates the implemented reader lacks the binding needed for an exact answer. Both members of each abstained pair have byte-identical projected deposits and different oracle answers. Equality is checked directly on deterministically serialized bytes before hashes are recorded. For an identical input, a deterministic reader must return one answer and can be correct on at most one member. This yields the upper bounds in the table. A reader permitted to guess a fixed answer can outperform abstention-based coverage while introducing errors.

The archive cannot distinguish E, V and C. Restoring each of the three bindings in isolation recovers its corresponding two answers. All eight subsets are evaluated. Their exact-answer totals are 10, 12, 14 and 16 for subsets of sizes zero, one, two and three.

## Supplementary correction census

With the six possible input links fixed, the census enumerates all 64 assignments of the labels material and context. It queries both byte-identical root versions for every assignment, giving 128 exact candidate-set tasks. A separate oracle evaluates the direct Boolean path conditions for this topology. For either seed, the left and right intermediates are affected exactly when their respective edges from the seed are material. The terminal version is affected exactly when at least one affected intermediate enters it on a material edge. Source and manuscript identities remain fixed.

All 64 cases produce one identical untyped archive. For each seed there are seven distinct correct sets, with a modal answer occurring in 16/64 role assignments. Consequently every deterministic reader forced to choose on just the untyped archive and supplied seed can answer at most 32/128 exactly under the enumerated uniform family. Following every recorded input edge yields 24/128 exact candidate sets and 376 true, 200 extra and zero missed location flags across the 128 queries. The register and standards graph both return 128/128 exact candidate sets. A flag is one (role assignment, seed, manuscript fragment) triple. The census uses the same topology as the paired C case.

## File index

- `data/base_world.json` and `data/pairs.json` define the nine histories used for the primary comparison. `data/oracle.json` records the expected answers explicitly.
- `records.py` serializes reduced records and restores selected binding families for the factorial analysis.
- `aic_arm.py` builds release deposits, binds text selectors to constructed work text, and queries the reference register. A synthetic assessment record supplies invariant required review metadata.
- `standards.py` encodes expanded JSON-LD and queries its nodes directly. The example uses a fully specified application mapping.
- `check_sparql.py` runs eight SPARQL task queries through RDFLib 7.1.4. The exact per-query answers are in `results/sparql_replay.json`.
- `evaluate.py` scores answers, tests equality of projected bytes, restores individual bindings and enumerates input-role assignments.
- `results/pair_responses.csv` contains all 64 encoding–task responses. `results/pair_witnesses.csv` contains the 32 equality tests with both SHA-256 values.
- `results/restorations.csv`, `results/correction_census.csv` and `results/correction_answer_distribution.csv` report the subset analysis, the per-query correction answers and their counts.
- `results/example_deposits/` contains each base-world representation. `results/summary.json` contains the aggregate results.

## Limitations

The benchmark evaluates retrieval of recorded assertions. Source truth, human review quality, disclosure accuracy, production-time attribution, access enforcement and publisher adoption require different observations. The finite correction family varies six edge labels on one fixed topology; it gives an exact information bound for that family. The pair selection and fixture oracle were designed for this work. This repository records no estimates of the frequency of these conditions in submitted manuscripts or of human verification time.
