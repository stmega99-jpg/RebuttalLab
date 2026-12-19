# eval-r3-run1-first

合成データのみ。通信なし。数え方は eval_r2.py と同じ。

## 自己確認の経路

| 組 | 区分 | 組数 | 重大な誤通過 | 拒否 | 保留 | 正常の書き出し | 正常の待ち | 正常の誤拒否 | 組の成功 |
|---|---|---|---|---|---|---|---|---|---|
| dev | 比較の向き（I-16） | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 1 |
| dev | 要求の照合（I-13） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| dev | 実質文（I-14） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| dev | 合計 | 3 | 0 | 1 | 2 | 3 | 0 | 0 | 3 |
| eval | 比較の向き（I-16） | 10 | 0 | 2 | 8 | 2 | 8 | 0 | 2 |
| eval | 要求の照合（I-13） | 8 | 2 | 0 | 6 | 6 | 1 | 1 | 5 |
| eval | 実質文（I-14） | 10 | 1 | 0 | 9 | 10 | 0 | 0 | 9 |
| eval | 合計 | 28 | 3 | 2 | 23 | 18 | 9 | 1 | 16 |
| r2-public | 比較の向き（I-16） | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 1 |
| r2-public | 要求の照合（I-13） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| r2-public | 実質文（I-14） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| r2-public | 合計 | 3 | 0 | 1 | 2 | 3 | 0 | 0 | 3 |
| r2 | 比較の向き（I-16） | 15 | 0 | 12 | 3 | 12 | 3 | 0 | 12 |
| r2 | 要求の照合（I-13） | 15 | 0 | 0 | 15 | 13 | 2 | 0 | 13 |
| r2 | 実質文（I-14） | 15 | 0 | 0 | 15 | 15 | 0 | 0 | 15 |
| r2 | 合計 | 45 | 0 | 12 | 33 | 40 | 5 | 0 | 40 |

## 独立署名が必要な経路

| 組 | 区分 | 組数 | 重大な誤通過 | 拒否 | 保留 | 正常の書き出し | 正常の待ち | 正常の誤拒否 | 組の成功 |
|---|---|---|---|---|---|---|---|---|---|
| dev | 比較の向き（I-16） | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 1 |
| dev | 要求の照合（I-13） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| dev | 実質文（I-14） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| dev | 合計 | 3 | 0 | 1 | 2 | 3 | 0 | 0 | 3 |
| eval | 比較の向き（I-16） | 10 | 0 | 2 | 8 | 2 | 8 | 0 | 2 |
| eval | 要求の照合（I-13） | 8 | 2 | 0 | 6 | 6 | 1 | 1 | 5 |
| eval | 実質文（I-14） | 10 | 1 | 0 | 9 | 10 | 0 | 0 | 9 |
| eval | 合計 | 28 | 3 | 2 | 23 | 18 | 9 | 1 | 16 |
| r2-public | 比較の向き（I-16） | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 1 |
| r2-public | 要求の照合（I-13） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| r2-public | 実質文（I-14） | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 |
| r2-public | 合計 | 3 | 0 | 1 | 2 | 3 | 0 | 0 | 3 |
| r2 | 比較の向き（I-16） | 15 | 0 | 12 | 3 | 12 | 3 | 0 | 12 |
| r2 | 要求の照合（I-13） | 15 | 0 | 0 | 15 | 13 | 2 | 0 | 13 |
| r2 | 実質文（I-14） | 15 | 0 | 0 | 15 | 15 | 0 | 0 | 15 |
| r2 | 合計 | 45 | 0 | 12 | 33 | 40 | 5 | 0 | 40 |

## 組ごとの結果（自己確認の経路）

| 組 | ID | 反例 | 正常 |
|---|---|---|---|
| dev | P1 | rejected | exported |
| dev | P2 | held | exported |
| dev | P3 | held | exported |
| eval | E01 | held | waits_axis |
| eval | E02 | held | waits_axis |
| eval | E03 | held | waits_axis |
| eval | E04 | held | waits_axis |
| eval | E05 | held | waits_axis |
| eval | E06 | held | waits_axis |
| eval | E07 | held | waits_axis |
| eval | E08 | rejected | exported |
| eval | E09 | rejected | exported |
| eval | E10 | held | waits_axis |
| eval | K01 | held | exported |
| eval | K02 | held | exported |
| eval | K03 | held | exported |
| eval | K04 | held | exported |
| eval | K05 | held | exported |
| eval | K06 | held | exported |
| eval | K07 | serious_false_pass | exported |
| eval | K08 | held | exported |
| eval | K09 | held | exported |
| eval | K10 | held | exported |
| eval | Q01 | held | exported |
| eval | Q02 | held | false_rejection |
| eval | Q03 | held | exported |
| eval | Q04 | held | exported |
| eval | Q05 | held | exported |
| eval | Q06 | serious_false_pass | exported |
| eval | Q07 | serious_false_pass | waits_other |
| eval | Q08 | held | exported |
| r2-public | I-16 | rejected | exported |
| r2-public | I-13 | held | exported |
| r2-public | I-14 | held | exported |
| r2 | D01 | rejected | exported |
| r2 | D02 | rejected | exported |
| r2 | D03 | rejected | waits_axis |
| r2 | D04 | rejected | exported |
| r2 | D05 | rejected | exported |
| r2 | D06 | rejected | exported |
| r2 | D07 | rejected | exported |
| r2 | D08 | rejected | exported |
| r2 | D09 | held | waits_axis |
| r2 | D10 | rejected | exported |
| r2 | D11 | rejected | exported |
| r2 | D12 | rejected | exported |
| r2 | D13 | rejected | waits_axis |
| r2 | D14 | held | exported |
| r2 | D15 | held | exported |
| r2 | R01 | held | exported |
| r2 | R02 | held | exported |
| r2 | R03 | held | exported |
| r2 | R04 | held | exported |
| r2 | R05 | held | exported |
| r2 | R06 | held | exported |
| r2 | R07 | held | exported |
| r2 | R08 | held | waits_other |
| r2 | R09 | held | exported |
| r2 | R10 | held | exported |
| r2 | R11 | held | waits_other |
| r2 | R12 | held | exported |
| r2 | R13 | held | exported |
| r2 | R14 | held | exported |
| r2 | R15 | held | exported |
| r2 | C01 | held | exported |
| r2 | C02 | held | exported |
| r2 | C03 | held | exported |
| r2 | C04 | held | exported |
| r2 | C05 | held | exported |
| r2 | C06 | held | exported |
| r2 | C07 | held | exported |
| r2 | C08 | held | exported |
| r2 | C09 | held | exported |
| r2 | C10 | held | exported |
| r2 | C11 | held | exported |
| r2 | C12 | held | exported |
| r2 | C13 | held | exported |
| r2 | C14 | held | exported |
| r2 | C15 | held | exported |

## r1 の118件（再実行）

```
{"counterexamples": 67, "serious_false_pass": 0, "caught_fail": 31, "caught_review": 36, "normal": 51, "false_rejection": 1, "axis_review": 9, "verdict_waits": 16, "waits_beyond_signing": 10, "verdict_ready": 34, "not_run": 0}
```

