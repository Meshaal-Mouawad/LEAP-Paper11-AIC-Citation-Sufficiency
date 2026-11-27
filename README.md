# LEAP-AIC — Citation Sufficiency Analysis

Replication data and software for **Citation Sufficiency for Scholarly AI Contributions Across Changing Publication Histories**, Meshaal Obaid Mouawad, Mississippi State University. Research baseline: R11. This is a public-release subset, not the internal research archive or manuscript submission.

## Contents
- `CSA/`: 512 base histories, 512 challenge variants, exact selector and transfer experiments, and 30 documentary observations.
- `OriginalSI/evaluation/`: paired tasks and exhaustive correction graph census.
- `OriginalSI/corpus/`: 636 derived bibliographic occurrence records and transcript matching outcomes.
- `OriginalSI/external/` and `External_History/`: derived provenance and revision metadata, source locators, and verification routines.
- `P4_replay/`: original-input replay wrapper and derived result tables.
- `Profile/` and `OriginalSI/profile/`: reference register and manuscript binding.
- `verification/`: selected R11 computational analysis summaries.

## Reproduce
Python 3.10+; create an environment and install `requirements.txt`. Run in a working copy, since some scripts write results in place.

```bash
(cd CSA && python -m unittest -v test_csa.py)
(cd OriginalSI/evaluation && python -m unittest -v test_evaluation.py)
(cd OriginalSI/profile && python -m unittest -v test_profile.py)
(cd OriginalSI/corpus && python recover_citations.py && python match_transcripts.py && python rank_transcripts.py)
(cd External_History && python evaluate.py && python verify.py && python exact_external.py)
```

For exact original-input replay, obtain the four named source files using `P4_replay/inputs/README.md` and the source manifest `OriginalSI/corpus/source_files.json`. The release graph and checksum are available at https://github.com/noheton/f-ai2-r/releases/tag/v0.18.0. Run `python P4_replay/replay_originals.py --out replay_new` after populating the inputs directory. This requires original source bytes; the frozen derived output is included separately. The selected R11 verification summaries are archived outputs; the private full-package A01 orchestration and its raw workbook extract are not distributed in this subset. Historical source notes retain their original context and are not new review decisions.

The constructed data are synthetic; observed records are derived from identified published sources. See `RIGHTS.md` and the source ledgers. Dataset DOI and repository URL will be linked after registration.
