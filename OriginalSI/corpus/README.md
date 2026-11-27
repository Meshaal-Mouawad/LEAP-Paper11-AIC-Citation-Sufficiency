# Public records of generative AI contributions

Two analyses address different units. A documentary comparison describes five named contributions or tasks in released articles and supplements. An external recovery test uses all 636 spreadsheet rows in Walters and Wilder (2023) and their separately published 84 generated texts. The quantitative counts below refer only to that latter corpus. All primary material was inspected on 24 November 2026, Riyadh time.

## Documentary cases

Cases were selected purposively through web searches for published AI-generated figures, complete generated papers, source-checked generated references and detailed generative-AI task records. Cwik and Binkyte were targeted as documented alternatives. One example was selected per article/project to cover different relations between generated material and a publication. The study describes the available documentation of five examples. It cannot estimate how often authors release a given record or how reviewers perform.

The fields in `cases.json` name the unit, generating system or activity, visible output, evidence or input, publication location, and the target and scope of any reported human review. An inspectable output is the item presented by the source as the relevant generated material in its available publication form. The source package may reflect typesetting, transcription or redaction. A public rendering alone cannot authenticate original model-emitted bytes. Undetermined means that the specified evidence was not established from those named sources. A use ID, completed source assessment, general revision approval, unfinished checklist and redacted example each retain their original meanings.

| Unit | Available contribution | What the review record supports |
|---|---|---|
| Adesso, Figure 1 | Printed DALL-E 2 image and generation prompt in caption | Component-specific review undetermined |
| Walters and Wilder, GPT-3.5, topic 1, first reference | Archived conversation text and individual spreadsheet record | Source investigators classify this reference as fabricated and document the author discrepancy |
| Lu et al., generated workshop manuscript | Nature Figure 2 reproduces sections from the identified manuscript; supplement D.2.1 gives the paper | The team's released review marks a specific error in the generated manuscript's Figure 3 caption |
| Cwik, AIUSE-005 | Named use in revision V4.1, prompt/instruction and categories of suggestions | The author reports revision-level review; individual suggestion–passage mapping remains undetermined |
| Binkyte et al., AI-RO synthesis | Public reference notes, configuration, response hash, redacted demonstration draft | The released source-check table has nine rows with both check fields blank |

`source_files.json` lists direct downloads, byte counts and SHA-256 digests of the cited artifacts. The hashes were computed for this audit. The AI-RO archive is OSF file y56cb, v1, 39,928 bytes. Its archive SHA-256 matches the OSF API file metadata. The draft in the package explicitly describes itself as a redacted example. Its file digest differs from the synthesis log's response digest, as expected for this presentation. Each GitHub source is pinned to commit c05036b2e0dcc17056abfba398184f51a93087ca.

## Recovery of 636 real bibliographic occurrences

An occurrence is one entry in a generated paper's bibliography that the original investigators included in the “Works cited in those papers” worksheet. A repeated in-text citation to the same entry adds no row. The source investigators generated one paper for each combination of model version (GPT-3.5 or GPT-4) and 42 topics. The “Papers generated” worksheet independently specifies the number of entries in each bibliography. The extraction verifies that all 84 reported counts (range 2–17) agree exactly with the number of extracted rows. Original study cases, exclusions and fabrication labels are preserved. There is no separate human re-adjudication in this analysis.

### Within the compiled worksheet

The query target is the individual spreadsheet row. A query is resolved uniquely when no second row shares all selected field values. The raw string is the UTF-8 representation of the cell's decoded OOXML string (preserving case, punctuation and whitespace). Its SHA-256 digest is included in the distributed derived data. The folded string uses Python Unicode casefolding and collapses Unicode whitespace to single spaces. The citation number uses the two-decimal form of the stored numeric field. The native scoped key combines model, topic number and citation number. The stored citation number already incorporates the topic in this file.

| Query fields | Distinct keys | Uniquely resolved / 636 | Ambiguous rows | Mixed-fabrication groups |
|---|---:|---:|---:|---:|
| Model | 2 | 0 | 636 | 2 |
| Model and topic | 84 | 0 | 636 | 58 |
| Local citation number | 418 | 200 | 436 | 120 |
| Raw reference string | 636 | 636 | 0 | 0 |
| Folded reference string | 632 | 628 | 8 | 0 |
| Model, topic, local citation number | 636 | 636 | 0 | 0 |

A mixed group contains both investigator labels for whether the cited work is fabricated. A value of zero on the fabrication flag denotes their assessment of the work's existence, not correctness of every bibliographic detail or support for the generated claim. For number 1.01, worksheet rows 2 and 224 refer to different sources in GPT-3.5 and GPT-4. Their fabrication values are 1 and 0, respectively. The four folded-string collision groups compare models on topics 16, 20, 23 and 27. All eight entries in those groups were coded nonfabricated. The study recorded 195 fabricated works across the 636 occurrences (121/222 GPT-3.5 and 74/414 GPT-4).

### Linking two separately released artifacts

Here the query target changes to the parent document in Supplementary Appendix 2. The target for each Appendix 3 row is the document with the matching model and topic in Appendix 2. Each document is the ordered sequence of Word paragraphs after its model/topic heading and before the next heading. A repeated text match within the same document returns one candidate document. Model and topic headings are excluded from scoring. The results assess recovery of a document. They do not determine the exact character span, original conversation event or scientific truth of a citation.

The literal procedure searches the complete workbook string as a substring in every candidate document, with adjacent Word paragraphs separated by a newline. The folded procedure first applies casefolding and whitespace collapse to both query and documents. All corpus material, including continuation turns, is retained as archived. An empty result means the specified textual search did not match.

| Procedure | Unique expected document | Tied/ambiguous including expected | No match | Wrong only |
|---|---:|---:|---:|---:|
| Literal substring, 84 candidate papers | 553 | 1 | 82 | 0 |
| Folded substring, 84 candidate papers | 545 | 10 | 81 | 0 |
| Ranked trigrams, 84 candidate papers | 626 | 9 | 0 | 1 |
| Ranked trigrams, 42 candidates of known model | 636 | 0 | 0 | 0 |

The additional lexical matching rule is descriptive sensitivity analysis. It uses Unicode NFKC normalization, casefolding, maximal alphanumeric tokens separated by a single space and sets of consecutive character trigrams. The Sørensen–Dice coefficient is calculated between the query and each paragraph. A paper receives its highest paragraph score. Scores use exact rational comparisons to retain ties. The ranker has no training or tuned hyperparameters and always returns at least one best candidate. One rule considers all 84 documents; the other uses the recorded model to restrict candidates to 42. The unrestricted ranker's sole misidentification is row 596. The competing document has the same topic and the other model. The native model/topic metadata directly names all 84 target documents. No timing, human evaluation or original model execution was measured.

A concrete cause of literal failure is visible in worksheet row 12. In the GPT-3.5, topic 3 transcript, a surname is split between two responses, with a user continuation instruction between the fragments. The compiled reference joins the two fragments. This explains this occurrence only.

## Reproduction

Python 3.10 or later suffices. With this directory as the working directory, these three commands recompute summaries from the included row-level records.

```sh
python recover_citations.py
python match_transcripts.py
python rank_transcripts.py
```

To regenerate the row-level tables from the publisher's own files, the following commands download the originals into memory, verify their expected SHA-256, and write the results to a directory of your choice. The scripts also accept `--workbook` and, for document matching, `--documents` for previously downloaded copies. Compare the six CSV and JSON files with the included versions. The distributed derived records contain local labels and hashes in place of the full generated texts.

```sh
python recover_citations.py --fetch --out replay
python match_transcripts.py --fetch --out replay
python rank_transcripts.py --fetch --out replay
python verify.py
```

## References

Adesso, G. (2023). Towards the ultimate brain: Exploring scientific discovery with ChatGPT AI. *AI Magazine, 44*(3), 328–342. https://doi.org/10.1002/aaai.12113

Binkyte, R., Abuaddba, S., Arachchige, C. M., Ding, M., Fernandes, N., & Fritz, M. (2026). Inspectable AI for science: A research object approach to generative AI governance. In *2026 IEEE Security and Privacy Workshops (SPW)* (pp. 315–324). IEEE. https://doi.org/10.1109/SPW72489.2026.00039 ; released artifact https://osf.io/zbrvu/

Cwik, J. C. (2026). Disclosure is not documentation: An open science framework for documenting generative AI use in scholarly research and publication workflows. *Research Integrity and Peer Review, 11*, 47. https://doi.org/10.1186/s41073-026-00245-8

Lu, C., Lu, C., Lange, R. T., Yamada, Y., Hu, S., Foerster, J., Ha, D., & Clune, J. (2026). Towards end-to-end automation of AI research. *Nature, 651*(8107), 914–919. https://doi.org/10.1038/s41586-026-10265-5

Walters, W. H., & Wilder, E. I. (2023). Fabrication and errors in the bibliographic citations generated by ChatGPT. *Scientific Reports, 13*, 14045. https://doi.org/10.1038/s41598-023-41032-5

Walters, W. H., & Wilder, E. I. (2023). Supplementary Appendix 2 (generated texts) and Supplementary Appendix 3 (compiled data) accompanying *Fabrication and errors in the bibliographic citations generated by ChatGPT*. Springer Nature. The source manifest gives the two publisher file links. The article identifies these supplements with its article DOI.
