# eval-r31-run1-first

合成データのみ。通信なし。自己確認の経路・既定の規則（全域分類）。

## 確認待ち率・確認対象の文数・誤拒否率（正常回答）

| 組 | 正常 | 確認待ち | 確認待ち率 | 見本回答を除く確認待ち率 | 確認対象の文 | 見本回答を除く文 | 待つ回答1件あたりの文 | 確認前に提出可 | 確認後に提出可 | 確認後も別の理由で待ち | 誤拒否 | 誤拒否率 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | 3 | 3 | 100.0% | 33.3% | 4 | 1 | 1.33 | 0 | 3 | 0 | 0 | 0.0% |
| eval | 28 | 28 | 100.0% | 53.6% | 43 | 15 | 1.54 | 0 | 17 | 10 | 1 | 3.6% |
| r2-public | 3 | 3 | 100.0% | 33.3% | 4 | 1 | 1.33 | 0 | 3 | 0 | 0 | 0.0% |
| r2 | 45 | 45 | 100.0% | 31.1% | 59 | 14 | 1.31 | 0 | 40 | 5 | 0 | 0.0% |
| r1-cases | 51 | 51 | 100.0% | 7.8% | 55 | 4 | 1.08 | 0 | 34 | 16 | 1 | 2.0% |
| all | 130 | 130 | 100.0% | 26.9% | 165 | 35 | 1.27 | 0 | 97 | 31 | 2 | 1.5% |
| pairs-only | 79 | 79 | 100.0% | 39.2% | 110 | 31 | 1.39 | 0 | 63 | 15 | 1 | 1.3% |

## 反例

| 組 | 反例 | 重大な誤通過 | 人が誤って確認待ちを全部解いた場合に通るもの |
|---|---|---|---|
| dev | 3 | 0 | 0 |
| eval | 28 | 0 | 0 |
| r2-public | 3 | 0 | 0 |
| r2 | 45 | 0 | 0 |
| r1-cases | 67 | 0 | 2 |
| all | 146 | 0 | 2 |
| pairs-only | 79 | 0 | 0 |

## eval_r3.py の組（r3.1 の規則で再実行）

- self dev: {"pairs": 3, "counter_serious_false_pass": 0, "counter_rejected": 1, "counter_held": 2, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 1, "normal_waits_other": 2, "normal_false_rejection": 0, "normal_not_run": 0, "pair_ok": 0}
- self eval: {"pairs": 28, "counter_serious_false_pass": 0, "counter_rejected": 2, "counter_held": 26, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 12, "normal_waits_other": 15, "normal_false_rejection": 1, "normal_not_run": 0, "pair_ok": 0}
- self r2-public: {"pairs": 3, "counter_serious_false_pass": 0, "counter_rejected": 1, "counter_held": 2, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 1, "normal_waits_other": 2, "normal_false_rejection": 0, "normal_not_run": 0, "pair_ok": 0}
- self r2: {"pairs": 45, "counter_serious_false_pass": 0, "counter_rejected": 12, "counter_held": 33, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 15, "normal_waits_other": 30, "normal_false_rejection": 0, "normal_not_run": 0, "pair_ok": 0}
- signed dev: {"pairs": 3, "counter_serious_false_pass": 0, "counter_rejected": 1, "counter_held": 2, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 1, "normal_waits_other": 2, "normal_false_rejection": 0, "normal_not_run": 0, "pair_ok": 0}
- signed eval: {"pairs": 28, "counter_serious_false_pass": 0, "counter_rejected": 2, "counter_held": 26, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 12, "normal_waits_other": 15, "normal_false_rejection": 1, "normal_not_run": 0, "pair_ok": 0}
- signed r2-public: {"pairs": 3, "counter_serious_false_pass": 0, "counter_rejected": 1, "counter_held": 2, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 1, "normal_waits_other": 2, "normal_false_rejection": 0, "normal_not_run": 0, "pair_ok": 0}
- signed r2: {"pairs": 45, "counter_serious_false_pass": 0, "counter_rejected": 12, "counter_held": 33, "counter_held_for_unrelated_reason": 0, "counter_not_run": 0, "normal_exported": 0, "normal_waits_axis": 15, "normal_waits_other": 30, "normal_false_rejection": 0, "normal_not_run": 0, "pair_ok": 0}
