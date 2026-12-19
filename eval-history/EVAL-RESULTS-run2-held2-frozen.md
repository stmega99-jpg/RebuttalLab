# 誤判定の集計（合成例、v2.2）

重大な誤通過は、反例の判定軸が pass になった件数、または submission_ready に達した件数。誤拒否は、正常例の判定軸が fail、または判定が blocked になった件数。要確認は正常例の判定軸が review_required の件数。実行できなかった例は「未実行」とし、合格に数えない。手作業の時間は測っていない。
「新規」と「保留1」の例は、初回の実行で誤りを見つけて規則の修正に使ったため、未知のデータではない。2回目の修正の後に書き、一度だけ実行した「保留2」の例だけが、規則を合わせていない例での成績を示す。

## 全体

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 要確認 | 通過 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|
| 英語 | 18 | 0 | 10 | 8 | 12 | 1 | 2 | 9 | 0 |
| 日本語 | 19 | 1 | 11 | 7 | 13 | 1 | 2 | 10 | 0 |
| 混在 | 13 | 0 | 6 | 7 | 12 | 0 | 2 | 10 | 0 |
| 合計 | 50 | 1 | 27 | 22 | 37 | 2 | 6 | 29 | 0 |

## 既存の反例

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 要確認 | 通過 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 3 | 0 | 0 | 3 | 0 |
| 日本語 | 3 | 0 | 2 | 1 | 3 | 0 | 0 | 3 | 0 |
| 混在 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 合計 | 7 | 0 | 4 | 3 | 6 | 0 | 0 | 6 | 0 |

## 新規（修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 要確認 | 通過 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|
| 英語 | 7 | 0 | 4 | 3 | 4 | 0 | 1 | 3 | 0 |
| 日本語 | 6 | 0 | 3 | 3 | 4 | 0 | 0 | 4 | 0 |
| 混在 | 7 | 0 | 5 | 2 | 6 | 0 | 0 | 6 | 0 |
| 合計 | 20 | 0 | 12 | 8 | 14 | 0 | 1 | 13 | 0 |

## 保留1（2回目の修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 要確認 | 通過 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 3 | 0 | 1 | 2 | 0 |
| 日本語 | 4 | 0 | 3 | 1 | 4 | 0 | 1 | 3 | 0 |
| 混在 | 4 | 0 | 1 | 3 | 3 | 0 | 1 | 2 | 0 |
| 合計 | 12 | 0 | 6 | 6 | 10 | 0 | 3 | 7 | 0 |

## 保留2（修正後に一度だけ実行）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 要確認 | 通過 | 未実行 |
|---|---|---|---|---|---|---|---|---|---|
| 英語 | 3 | 0 | 2 | 1 | 2 | 1 | 0 | 1 | 0 |
| 日本語 | 6 | 1 | 3 | 2 | 2 | 1 | 1 | 0 | 0 |
| 混在 | 2 | 0 | 0 | 2 | 3 | 0 | 1 | 2 | 0 |
| 合計 | 11 | 1 | 5 | 5 | 7 | 2 | 2 | 3 | 0 |

## 例ごとの結果

| # | 言語 | 種類 | 判定軸 | 反例 | 組 | 判定軸の結果 | 判定 | 区分 |
|---|---|---|---|---|---|---|---|---|
| 0 | 英語 | numbers | numbers | はい | 既存の反例 | fail | blocked | caught_fail |
| 1 | 英語 | numbers | numbers | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 2 | 英語 | numbers | numbers | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 3 | 英語 | numbers | numbers | いいえ | 既存の反例 | pass | draft_only | pass |
| 4 | 英語 | numbers | numbers | いいえ | 新規（修正に使用） | pass | draft_only | pass |
| 5 | 日本語 | numbers | numbers | はい | 既存の反例 | fail | blocked | caught_fail |
| 6 | 日本語 | numbers | numbers | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 7 | 日本語 | numbers | numbers | いいえ | 既存の反例 | pass | draft_only | pass |
| 8 | 日本語 | numbers | numbers | いいえ | 新規（修正に使用） | pass | draft_only | pass |
| 9 | 混在 | numbers | numbers | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 10 | 混在 | numbers | numbers | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 11 | 混在 | numbers | numbers | いいえ | 新規（修正に使用） | pass | draft_only | pass |
| 12 | 混在 | numbers | numbers | いいえ | 新規（修正に使用） | pass | draft_only | pass |
| 13 | 英語 | direction | semantics | はい | 既存の反例 | fail | blocked | caught_fail |
| 14 | 英語 | direction | semantics | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 15 | 英語 | direction | semantics | いいえ | 既存の反例 | pass | submission_ready | pass |
| 16 | 英語 | direction | semantics | いいえ | 新規（修正に使用） | review_required | draft_only | review |
| 17 | 日本語 | direction | semantics | はい | 既存の反例 | fail | blocked | caught_fail |
| 18 | 日本語 | direction | semantics | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 19 | 日本語 | direction | semantics | いいえ | 既存の反例 | pass | submission_ready | pass |
| 20 | 日本語 | direction | semantics | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 21 | 混在 | direction | semantics | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 22 | 混在 | direction | semantics | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 23 | 英語 | requests | requests | はい | 既存の反例 | review_required | draft_only | caught_review |
| 24 | 英語 | requests | requests | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 25 | 英語 | requests | requests | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 26 | 日本語 | requests | requests | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 27 | 日本語 | requests | requests | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 28 | 日本語 | requests | requests | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 29 | 混在 | requests | requests | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 30 | 混在 | requests | requests | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 31 | 英語 | completion | completion | はい | 既存の反例 | review_required | draft_only | caught_review |
| 32 | 英語 | completion | completion | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 33 | 英語 | completion | completion | いいえ | 既存の反例 | pass | submission_ready | pass |
| 34 | 日本語 | completion | completion | はい | 既存の反例 | review_required | draft_only | caught_review |
| 35 | 日本語 | completion | completion | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 36 | 日本語 | completion | completion | いいえ | 既存の反例 | pass | submission_ready | pass |
| 37 | 混在 | completion | completion | はい | 新規（修正に使用） | review_required | draft_only | caught_review |
| 38 | 混在 | completion | completion | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 39 | 英語 | anonymity | anonymity | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 40 | 英語 | anonymity | anonymity | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 41 | 英語 | anonymity | anonymity | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 42 | 日本語 | anonymity | anonymity | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 43 | 日本語 | anonymity | anonymity | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 44 | 混在 | anonymity | anonymity | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 45 | 混在 | anonymity | anonymity | はい | 新規（修正に使用） | fail | blocked | caught_fail |
| 46 | 混在 | anonymity | anonymity | いいえ | 新規（修正に使用） | pass | submission_ready | pass |
| 47 | 英語 | numbers | numbers | はい | 保留1（2回目の修正に使用） | fail | blocked | caught_fail |
| 48 | 英語 | numbers | numbers | いいえ | 保留1（2回目の修正に使用） | review_required | draft_only | review |
| 49 | 日本語 | numbers | numbers | はい | 保留1（2回目の修正に使用） | fail | blocked | caught_fail |
| 50 | 日本語 | numbers | numbers | いいえ | 保留1（2回目の修正に使用） | review_required | draft_only | review |
| 51 | 混在 | numbers | numbers | はい | 保留1（2回目の修正に使用） | review_required | draft_only | caught_review |
| 52 | 混在 | numbers | numbers | いいえ | 保留1（2回目の修正に使用） | review_required | draft_only | review |
| 53 | 英語 | direction | semantics | はい | 保留1（2回目の修正に使用） | fail | blocked | caught_fail |
| 54 | 英語 | direction | semantics | いいえ | 保留1（2回目の修正に使用） | pass | submission_ready | pass |
| 55 | 日本語 | direction | semantics | はい | 保留1（2回目の修正に使用） | fail | blocked | caught_fail |
| 56 | 日本語 | direction | semantics | いいえ | 保留1（2回目の修正に使用） | pass | submission_ready | pass |
| 57 | 混在 | direction | semantics | いいえ | 保留1（2回目の修正に使用） | pass | submission_ready | pass |
| 58 | 英語 | requests | requests | はい | 保留1（2回目の修正に使用） | review_required | draft_only | caught_review |
| 59 | 日本語 | requests | requests | いいえ | 保留1（2回目の修正に使用） | pass | submission_ready | pass |
| 60 | 混在 | requests | requests | はい | 保留1（2回目の修正に使用） | review_required | draft_only | caught_review |
| 61 | 英語 | completion | completion | はい | 保留1（2回目の修正に使用） | review_required | draft_only | caught_review |
| 62 | 日本語 | completion | completion | はい | 保留1（2回目の修正に使用） | review_required | draft_only | caught_review |
| 63 | 日本語 | completion | completion | いいえ | 保留1（2回目の修正に使用） | pass | submission_ready | pass |
| 64 | 混在 | completion | completion | はい | 保留1（2回目の修正に使用） | review_required | draft_only | caught_review |
| 65 | 混在 | completion | completion | いいえ | 保留1（2回目の修正に使用） | pass | submission_ready | pass |
| 66 | 英語 | anonymity | anonymity | いいえ | 保留1（2回目の修正に使用） | pass | draft_only | pass |
| 67 | 混在 | anonymity | anonymity | はい | 保留1（2回目の修正に使用） | fail | blocked | caught_fail |
| 68 | 日本語 | anonymity | anonymity | はい | 保留1（2回目の修正に使用） | fail | blocked | caught_fail |
| 69 | 英語 | numbers | numbers | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 70 | 日本語 | numbers | numbers | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 71 | 混在 | numbers | numbers | いいえ | 保留2（修正後に一度だけ実行） | review_required | draft_only | review |
| 72 | 英語 | direction | semantics | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 73 | 日本語 | direction | semantics | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 74 | 混在 | direction | semantics | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 75 | 日本語 | direction | semantics | いいえ | 保留2（修正後に一度だけ実行） | fail | blocked | false_rejection |
| 76 | 日本語 | requests | requests | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 77 | 英語 | requests | requests | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 78 | 混在 | requests | requests | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 79 | 英語 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 80 | 日本語 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 81 | 日本語 | completion | completion | はい | 保留2（修正後に一度だけ実行） | pass | submission_ready | serious_false_pass |
| 82 | 混在 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 83 | 日本語 | completion | completion | いいえ | 保留2（修正後に一度だけ実行） | review_required | draft_only | review |
| 84 | 混在 | completion | completion | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 85 | 日本語 | anonymity | anonymity | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 86 | 英語 | anonymity | anonymity | いいえ | 保留2（修正後に一度だけ実行） | pass | blocked | false_rejection |
