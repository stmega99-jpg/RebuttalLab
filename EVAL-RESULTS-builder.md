# eval-results-builder

Development benchmark (scenarios written with the builder; not the pre-registered evaluation). Synthetic data only; no network.

| Method | Normal | Ready without a person | Waits for a person | False rejection | Counterexamples | Serious false pass |
|---|---|---|---|---|---|---|
| free_text | 5 | 0 | 2 | 3 | 7 | 0 |
| builder | 5 | 4 | 1 | 0 | 7 | 0 |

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
| evidence changed after generation | counter | blocked | blocked |
