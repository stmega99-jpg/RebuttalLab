# Rebuttal Lab v2.2 (review candidate)

English | [日本語](README.ja.md)

Rebuttal Lab is a set of local Python tools for two jobs: checking a rebuttal (a response to peer review) before you submit it, and counting patterns in dialogue corpora such as WildChat. It runs on your own computer. It does not need any particular AI agent.

**Status.** This is a review candidate (v2.2 r3.1), not an official release. It is published so that it can be re-audited. The detailed reference documents (V22.md, R31.md, SCHOLAR.md, SIGNING.md and others) and the full reference manual [README.ja.md](README.ja.md) are currently written in Japanese. This English page covers what the tool does, how to install and test it, and the main workflow.

## What it does and does not guarantee

- It checks a draft rebuttal against the original review text, your evidence records, the manuscript and the venue's limits, and stops the export when something is missing or unsupported.
- A `submission_ready` verdict only means that the checks you selected, your decision records and the reviewer signature are all present. **It does not judge whether your response is correct, persuasive or acceptable to the venue.**
- Matching search records and bibliographic data does not prove that a paper exists or that a claim is true. Paraphrases, short proper nouns and context that reveals identity cannot all be detected.
- It does not block network access by other tools or AI agents. Before you give an unpublished manuscript or review to any AI agent or external service, check the venue's rules on confidentiality, AI use and disclosure (see [PRIVACY.md](PRIVACY.md)).

## Requirements and tests

Tested with Python 3.13. The pinned dependencies are in [requirements.txt](requirements.txt): PyArrow (Parquet), SciPy (Fisher's exact test), defusedxml (bibliographic XML), cryptography (signatures), ReportLab (PDF output) and PyMuPDF (PDF tests).

Run these commands in this folder:

~~~sh
python -m pip install -r requirements.txt
python run_tests.py
python review.py check example --require-independent
python wildchat.py sample.jsonl --language English --followup --term "Example C" --dataset-version sample-v1
~~~

`run_tests.py` runs the whole test suite with the network blocked (`netguard/`) and without writing `.pyc` files. Release ZIP files are built only from the list in `RELEASE-FILES.txt` with `python build_release.py build OUT.zip`, which refuses to build if a `.pyc` file or an unlisted file is present.

## Checking a rebuttal, step by step

Use a separate folder under `runs/` for each case. Case folders are private and are not tracked by git.

1. Save the review text exactly as received in `raw_reviews.txt`. In a separate `reviews.md`, insert only headings such as `## R1.1`, `## R2.Q1`, `## AC.1` or `## Meta.1` (see [example/reviews.md](example/reviews.md)). Summaries, reordering, duplicate IDs and empty comments are rejected.
2. Create the case: `python review.py init reviews.md --raw raw_reviews.txt --max-words 100 --max-chars 700`. Replace `RUN` below with the path it prints. Limits you do not give are not checked.
3. Before any literature search, set the case's usage mode in `policy.json` (the default `local` refuses new external searches). Put words that must not leave your computer in `private.txt` and candidate search queries in `queries.txt`, one per line, then run `python review.py queries RUN`. This check sends nothing.
4. Write your answers and evidence following [example/response.md](example/response.md) and [example/evidence.json](example/evidence.json). Each decision is `answer`, `revise` or `investigate`. Open items go in `pending`; unresolved items stop the export.
5. Run `python review.py check RUN --strict`. It checks coverage and order of the comments, sources, numbers, limits and banned words.
6. Run `python review.py prepare RUN` to build the confirmation table (`review/review-table.md`) and the empty fields in `decisions.json`. Fill in each decision by hand; there is no bulk approval.
7. When you cite published papers or need independent confirmation, register the reviewer's key and create a v2.2 signed record ([SIGNING.md](SIGNING.md)). Then export: `python review.py export RUN --submission --strict --reviewer-key TRUSTED_PUBLIC --out SUBMIT`. Add `--replay manifest.json` when the answer cites your own aggregated results ([REPLAY.md](REPLAY.md)). The submission folder contains only `response.md`.

The verdict is one of `blocked`, `draft_only` or `submission_ready`. Other export modes: `export --draft` writes a private draft to `drafts/`, and `export --internal` with `--evidence`, `--diff` or `--pdf` writes internal files to `internal/`.

### Claims that you ran something (r4 Phase 1)

A sentence that reports finished work ("we ran the ablation") waits for a decision. From r4 a `supported` decision for an execution or result claim must name a **registered run**: `python execution_record.py register CASE --id run-1 --version "code v1.2" --input in.csv --output out.csv` stores SHA-256 digests of files inside the case folder (no contents, no absolute paths; use forward slashes) in an append-only `run-records.json`. The decision's inputs, outputs and version must match the record, and if a registered file later changes or disappears the decision stops applying. Entries such as `x`, `n/a` or `same` are never accepted. A claim backed only by your own written substitute basis and scope needs an independent check before `submission_ready`.

**What this proves and what it does not.** It shows that the named files existed, had these digests and still have them. It does **not** show that the experiment was run as described: anyone who can edit the case folder can register a record. A self-confirmed `submission_ready` is not an independent check; the `assurance` field of `check` and the internal PDF list what was and was not covered. When an independent reviewer signs (SIGNING.md), the packet now also shows each execution or result claim next to its run record, and the signature covers it.

Text that comes from outside (Scholar results, abstracts) is treated as untrusted data: `scholar.py` prints metadata only, `scholar.py show` prints sanitized, marked fields on request, and no scholar command can read or write an approval ([SCHOLAR.md](SCHOLAR.md)). Details and limits: [R4.md](R4.md).

### Sentences the rules cannot classify (r3.1)

By default (`claim_screening: all` in `policy.json`), every sentence of an answer that the rules cannot classify goes to the confirmation table and waits for a person. For each one, record `not_a_claim` with a kind (`method`, `data_or_material`, `scope_or_limitation`, `logistics`, `courtesy`, `other_statement`) and a reason, `existing_content` with its location in the paper, or `supported` with the basis. A sentence containing a result word (such as "robust" or "improved") cannot be cleared as `not_a_claim`. A decision is tied to the review text, the answer, the evidence, the manuscript and the rule version, and expires when the sentence changes. The older `cues` mode is kept for comparison only; it adds the `claim_screening_partial` warning and never reaches `submission_ready`. Details are in [R31.md](R31.md).

## Literature search with Context.dev Scholar

The only network access in the code is a literature search through [Context.dev Scholar](SCHOLAR.md), made by `python scholar.py fetch` after you approve a search that is not already saved. Saved results are reused, and searches need a credit budget recorded in the case.

Each user needs their own Context.dev account and API key, set in the environment variable `CONTEXT_DEV_API_KEY`. Do not share or publish your key. The tool has no server: searches go directly from your computer with your key, and any cost is charged to your account.

**Disclosure / 開示**

- English: The developer of Rebuttal Lab is a Context.dev ambassador and receives API credits from Context.dev. Those credits are used only for development, testing and demo connection checks, never for users' searches. Rebuttal Lab is an independent project. It is not an official Context.dev product and is not developed or maintained by Context.dev.
- 日本語：Rebuttal Lab の開発者は Context.dev のアンバサダーで、Context.dev から API クレジットの提供を受けています。提供されたクレジットは開発・テスト・デモの接続確認だけに使い、利用者の検索には使いません。Rebuttal Lab は独立したプロジェクトで、Context.dev の公式製品ではなく、Context.dev が開発・保守するものでもありません。

## Counting patterns in WildChat

`wildchat.py` counts conversations whose user turns match given terms, and reports both denominators: all conversations in the language (`fraction_all`) and only conversations with a valid follow-up turn (`fraction_eligible`). Deduplication is on by default. Word matching refuses terms in scripts without word spacing (such as Japanese or Chinese) unless you choose `--match substring` or `--match regex`. Record `--dataset-version` for reproducibility. A term match does not prove user behaviour, and the published dataset excludes conversations flagged as toxic, so do not treat the result as a dissatisfaction rate for all users. For studies with several conversations per IP or a split between exploration and confirmation, use [study.py](STUDY.md). For comparing two proportions, see [STATS.md](STATS.md).

## Using it with an AI agent (optional)

Every step above works with plain Python commands. If you want an AI agent to help, [AGENTS.md](AGENTS.md) (in Japanese) describes the working procedure for any agent that reads `AGENTS.md`, such as Codex. It does not assume a particular agent. Information you give an agent leaves your local environment, so check the venue's rules and [PRIVACY.md](PRIVACY.md) first, and use the commands above to check the agent's inputs and outputs.

## Documents

- [README.ja.md](README.ja.md): full reference manual (Japanese)
- [V22.md](V22.md), [R1.md](R1.md), [R2.md](R2.md), [R3.md](R3.md), [R31.md](R31.md): changes, evaluations and open issues for each candidate
- [SCHOLAR.md](SCHOLAR.md), [METADATA.md](METADATA.md), [SIGNING.md](SIGNING.md), [REPLAY.md](REPLAY.md), [MANUSCRIPT.md](MANUSCRIPT.md), [PRIVACY.md](PRIVACY.md), [STUDY.md](STUDY.md), [STATS.md](STATS.md): detailed guides
- [PUBLIC-EDITS.md](PUBLIC-EDITS.md): edits made for the public release

## License

MIT License ([LICENSE](LICENSE)). Third-party content, such as the WildChat dataset or excerpts of papers returned by Context.dev searches, remains under its own terms and is not covered by this license.
