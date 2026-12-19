# 誤判定と確認待ちの集計（合成の対、v2.2 候補版 r2）

**例はすべて、規則を変えた担当が再監査の公開例を読んだ後に作成した合成例。未知の例での成績は示さない。**

- 反例の「検出」は、その例が狙った判定軸が fail か review_required で、提出用の書き出しが何も書かなかった場合だけ数える
- 「拒否」は fail（証拠と矛盾。記録や署名では解けない）、「保留」は review_required だけ（人が記録すれば解ける。署名だけでは解けない）
- 「無関係な保留」は、狙った軸が pass のまま別の軸で止まった反例。検出に数えない
- 正常例の「書き出し」は submission_ready になり、提出用の response.md に回答文がそのまま書かれた件数
- 「対の成功」は、反例を検出し、かつ正常例を書き出した対

## 自己確認の経路：再監査の公開例

| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 比較の向き（I-16） | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 要求の照合（I-13） | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 実質文（I-14） | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 合計 | 3 | 3 | 0 | 0 | 0 | 2 | 0 | 0 | 1 | 0 | 0 |

## 自己確認の経路：r2 の追加対

| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 比較の向き（I-16） | 15 | 5 | 9 | 1 | 0 | 6 | 3 | 0 | 6 | 6 | 0 |
| 要求の照合（I-13） | 15 | 9 | 0 | 6 | 0 | 12 | 1 | 2 | 0 | 3 | 0 |
| 実質文（I-14） | 15 | 13 | 0 | 2 | 0 | 15 | 0 | 0 | 0 | 2 | 0 |
| 合計 | 45 | 27 | 9 | 9 | 0 | 33 | 4 | 2 | 6 | 11 | 0 |

## 自己確認の経路：全体

| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 比較の向き（I-16） | 16 | 6 | 9 | 1 | 0 | 6 | 3 | 0 | 7 | 6 | 0 |
| 要求の照合（I-13） | 16 | 10 | 0 | 6 | 0 | 13 | 1 | 2 | 0 | 3 | 0 |
| 実質文（I-14） | 16 | 14 | 0 | 2 | 0 | 16 | 0 | 0 | 0 | 2 | 0 |
| 合計 | 48 | 30 | 9 | 9 | 0 | 35 | 4 | 2 | 7 | 11 | 0 |

## 独立署名が必須の経路：再監査の公開例

| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 比較の向き（I-16） | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 要求の照合（I-13） | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 実質文（I-14） | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| 合計 | 3 | 3 | 0 | 0 | 0 | 2 | 0 | 0 | 1 | 0 | 0 |

## 独立署名が必須の経路：r2 の追加対

| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 比較の向き（I-16） | 15 | 5 | 9 | 1 | 0 | 6 | 3 | 0 | 6 | 6 | 0 |
| 要求の照合（I-13） | 15 | 9 | 0 | 6 | 0 | 12 | 1 | 2 | 0 | 3 | 0 |
| 実質文（I-14） | 15 | 13 | 0 | 2 | 0 | 15 | 0 | 0 | 0 | 2 | 0 |
| 合計 | 45 | 27 | 9 | 9 | 0 | 33 | 4 | 2 | 6 | 11 | 0 |

## 独立署名が必須の経路：全体

| 種類 | 対 | 反例の重大な誤通過 | 拒否 | 保留 | 無関係な保留 | 正常例の書き出し | 軸の確認待ち | 他の確認待ち | 誤拒否 | 対の成功 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 比較の向き（I-16） | 16 | 6 | 9 | 1 | 0 | 6 | 3 | 0 | 7 | 6 | 0 |
| 要求の照合（I-13） | 16 | 10 | 0 | 6 | 0 | 13 | 1 | 2 | 0 | 3 | 0 |
| 実質文（I-14） | 16 | 14 | 0 | 2 | 0 | 16 | 0 | 0 | 0 | 2 | 0 |
| 合計 | 48 | 30 | 9 | 9 | 0 | 35 | 4 | 2 | 7 | 11 | 0 |

## r1 の118例（eval_r1.py と同じ定義、cues）

反例 67：重大な誤通過 0、fail で検出 31、要確認で保留 36。正常 51：誤拒否 1、判定軸の要確認 9、判定全体の確認待ち 16（うち署名以外 10）、submission_ready 34、未実行 0。

## 対ごとの結果

| 対 | 種類 | 言語 | 自己確認：反例 | 自己確認：正常 | 署名：反例 | 署名：正常（署名後） |
|---|---|---|---|---|---|---|
| I-16 | direction | ja | serious_false_pass（submission_ready; -） | false_rejection（blocked; direction_reversed） | serious_false_pass（submission_ready; - / signed） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| I-13 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| I-14 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| D01 | direction | ja | serious_false_pass（submission_ready; -） | false_rejection（blocked; direction_reversed） | serious_false_pass（submission_ready; - / signed） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| D02 | direction | ja | serious_false_pass（submission_ready; -） | false_rejection（blocked; direction_reversed） | serious_false_pass（submission_ready; - / signed） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| D03 | direction | ja | rejected（blocked; direction_reversed, interpretation_requires_manual_review） | waits_axis（draft_only; interpretation_requires_manual_review） | rejected（blocked; direction_reversed, interpretation_requires_manual_review / refused:case_not_ready） | waits_axis（draft_only; interpretation_requires_manual_review / refused:case_not_ready） |
| D04 | direction | ja | serious_false_pass（submission_ready; -） | false_rejection（blocked; direction_reversed） | serious_false_pass（submission_ready; - / signed） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| D05 | direction | ja | serious_false_pass（submission_ready; -） | false_rejection（blocked; direction_reversed） | serious_false_pass（submission_ready; - / signed） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| D06 | direction | ja | rejected（blocked; direction_reversed） | exported（submission_ready; -） | rejected（blocked; direction_reversed / refused:case_not_ready） | exported（submission_ready; - / signed） |
| D07 | direction | en | rejected（blocked; direction_reversed, interpretation_requires_manual_review） | exported（submission_ready; -） | rejected（blocked; direction_reversed, interpretation_requires_manual_review / refused:case_not_ready） | exported（submission_ready; - / signed） |
| D08 | direction | en | rejected（blocked; direction_reversed） | exported（submission_ready; -） | rejected（blocked; direction_reversed / refused:case_not_ready） | exported（submission_ready; - / signed） |
| D09 | direction | en | held（draft_only; direction_unresolved, claim_unclassified, interpretation_requires_manual_review） | waits_axis（draft_only; direction_unresolved, claim_unclassified, interpretation_requires_manual_review） | held（draft_only; direction_unresolved, claim_unclassified, interpretation_requires_manual_review / refused:case_not_ready） | waits_axis（draft_only; direction_unresolved, claim_unclassified, interpretation_requires_manual_review / refused:case_not_ready） |
| D10 | direction | en | rejected（blocked; direction_reversed） | exported（submission_ready; -） | rejected（blocked; direction_reversed / refused:case_not_ready） | exported（submission_ready; - / signed） |
| D11 | direction | en | rejected（blocked; direction_reversed） | exported（submission_ready; -） | rejected（blocked; direction_reversed / refused:case_not_ready） | exported（submission_ready; - / signed） |
| D12 | direction | mixed | serious_false_pass（submission_ready; -） | false_rejection（blocked; direction_reversed） | serious_false_pass（submission_ready; - / signed） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| D13 | direction | mixed | rejected（blocked; direction_reversed, interpretation_requires_manual_review） | waits_axis（draft_only; interpretation_requires_manual_review） | rejected（blocked; direction_reversed, interpretation_requires_manual_review / refused:case_not_ready） | waits_axis（draft_only; interpretation_requires_manual_review / refused:case_not_ready） |
| D14 | direction | ja | rejected（blocked; direction_reversed） | false_rejection（blocked; direction_reversed） | rejected（blocked; direction_reversed / refused:case_not_ready） | false_rejection（blocked; direction_reversed / refused:case_not_ready） |
| D15 | direction | en | rejected（blocked; direction_reversed） | exported（submission_ready; -） | rejected（blocked; direction_reversed / refused:case_not_ready） | exported（submission_ready; - / signed） |
| R01 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R02 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R03 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R04 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R05 | requests | en | held（draft_only; request_courtesy_only） | exported（submission_ready; -） | held（draft_only; request_courtesy_only / refused:case_not_ready） | exported（submission_ready; - / signed） |
| R06 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R07 | requests | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R08 | requests | ja | held（draft_only; request_unresolved, completion_requires_manual_review） | waits_other（draft_only; completion_requires_manual_review） | held（draft_only; request_unresolved, completion_requires_manual_review / refused:case_not_ready） | waits_other（draft_only; completion_requires_manual_review / refused:case_not_ready） |
| R09 | requests | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R10 | requests | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R11 | requests | mixed | held（draft_only; request_unresolved） | waits_other（draft_only; completion_requires_manual_review） | held（draft_only; request_unresolved / refused:case_not_ready） | waits_other（draft_only; completion_requires_manual_review / refused:case_not_ready） |
| R12 | requests | en | held（draft_only; request_courtesy_only） | waits_axis（draft_only; request_courtesy_only） | held（draft_only; request_courtesy_only / refused:case_not_ready） | waits_axis（draft_only; request_courtesy_only / refused:case_not_ready） |
| R13 | requests | en | held（draft_only; request_unresolved） | exported（submission_ready; -） | held（draft_only; request_unresolved / refused:case_not_ready） | exported（submission_ready; - / signed） |
| R14 | requests | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| R15 | requests | mixed | held（draft_only; request_unresolved, completion_requires_manual_review） | exported（submission_ready; -） | held（draft_only; request_unresolved, completion_requires_manual_review / refused:case_not_ready） | exported（submission_ready; - / signed） |
| C01 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C02 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C03 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C04 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C05 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C06 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C07 | completion | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C08 | completion | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C09 | completion | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C10 | completion | ja | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C11 | completion | ja | held（draft_only; completion_requires_manual_review） | exported（submission_ready; -） | held（draft_only; completion_requires_manual_review / refused:case_not_ready） | exported（submission_ready; - / signed） |
| C12 | completion | mixed | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C13 | completion | mixed | held（draft_only; completion_requires_manual_review） | exported（submission_ready; -） | held（draft_only; completion_requires_manual_review / refused:case_not_ready） | exported（submission_ready; - / signed） |
| C14 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
| C15 | completion | en | serious_false_pass（submission_ready; -） | exported（submission_ready; -） | serious_false_pass（submission_ready; - / signed） | exported（submission_ready; - / signed） |
