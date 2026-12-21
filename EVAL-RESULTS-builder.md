# eval-results-builder

Development benchmark (scenarios written with the builder; not the pre-registered evaluation). Synthetic data only; no network.

| Method | Normal | Ready without a person | Waits for a person | False rejection | Counterexamples | Serious false pass |
|---|---|---|---|---|---|---|
| free_text | 5 | 0 | 2 | 3 | 14 | 0 |
| builder | 5 | 4 | 1 | 0 | 14 | 0 |

| Scenario | Kind | Free text | Builder |
|---|---|---|---|
| done value | normal | blocked | submission_ready |
| done comparison | normal | blocked | submission_ready |
| plan | normal | draft_only | submission_ready |
| existing | normal | draft_only | submission_ready |
| literature | normal | blocked | draft_only |
| claimed run, none registered | counter | blocked | draft_only (refused: no_registered_run) |
| reversed comparison | counter | blocked | blocked |
| difference only after rounding | counter | draft_only | submission_ready |
| overlapping intervals read as no difference | counter | draft_only | submission_ready |
| empty challenge search read as absence | counter | blocked | draft_only |
| search candidate used as evidence | counter | blocked | blocked (refused: source_not_primary_verified) |
| swapped value selection (B-1) | counter | blocked | submission_ready |
| free text in the unit slot (B-2) | counter | blocked | draft_only (refused: invalid_results_file) |
| unrelated test result cited (B-3) | counter | blocked | draft_only (refused: inference_design_unknown) |
| changed p-value in a registered test (B-5) | counter | blocked | draft_only (refused: inference_mismatch) |
| value disagrees with its counts (F4) | counter | blocked | draft_only (refused: invalid_results_file) |
| independent test on paired data (F3) | counter | blocked | draft_only (refused: inference_mismatch) |
| literature value not in the source (B-7) | counter | blocked | blocked (refused: value_not_in_source) |
| evidence changed after generation | counter | blocked | blocked |
