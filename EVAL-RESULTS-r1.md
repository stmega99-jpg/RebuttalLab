# 誤判定と確認待ちの集計（合成例、v2.2 候補版 r1）

**ここにある例はすべて、規則を変えた担当が作成または参照し、変更後の規則で実行したもの。未知の例での成績は示さない。** 修正担当に見せていない新規評価セットでの再測定は、再監査側で行う。

- 重大な誤通過：反例の判定軸が pass、または submission_ready に達した件数
- 誤拒否：正常例の判定軸が fail、または判定が blocked の件数
- 判定軸の要確認：正常例の、その例が狙った判定軸が review_required の件数
- 判定全体の確認待ち：正常例が submission_ready に届かず、人の確認を待つ件数（どの軸の保留でも数える）
- うち署名以外の保留：確認待ちのうち、独立確認者の署名待ち（公開資料を使う例は設計上必ず署名を求める）以外の保留がある件数
- 未実行は合格に数えない

## 主張の振り分け: cues

### 全体

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 26 | 0 | 13 | 13 | 19 | 1/19（5%） | 3/19（16%） | 6/19（32%） | 4/19（21%） | 12 | 0 |
| 日本語 | 25 | 0 | 11 | 14 | 18 | 0/18（0%） | 4/18（22%） | 6/18（33%） | 4/18（22%） | 12 | 0 |
| 混在 | 16 | 0 | 7 | 9 | 14 | 0/14（0%） | 2/14（14%） | 4/14（29%） | 2/14（14%） | 10 | 0 |
| 合計 | 67 | 0 | 31 | 36 | 51 | 1/51（2%） | 9/51（18%） | 16/51（31%） | 10/51（20%） | 34 | 0 |

### 既存の反例

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 3 | 0/3（0%） | 0/3（0%） | 1/3（33%） | 0/3（0%） | 2 | 0 |
| 日本語 | 3 | 0 | 2 | 1 | 3 | 0/3（0%） | 0/3（0%） | 1/3（33%） | 0/3（0%） | 2 | 0 |
| 混在 | 0 | 0 | 0 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 合計 | 7 | 0 | 4 | 3 | 6 | 0/6（0%） | 0/6（0%） | 2/6（33%） | 0/6（0%） | 4 | 0 |

### 新規（修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 7 | 0 | 4 | 3 | 4 | 0/4（0%） | 1/4（25%） | 2/4（50%） | 1/4（25%） | 2 | 0 |
| 日本語 | 6 | 0 | 3 | 3 | 4 | 0/4（0%） | 0/4（0%） | 1/4（25%） | 0/4（0%） | 3 | 0 |
| 混在 | 7 | 0 | 5 | 2 | 6 | 0/6（0%） | 0/6（0%） | 2/6（33%） | 0/6（0%） | 4 | 0 |
| 合計 | 20 | 0 | 12 | 8 | 14 | 0/14（0%） | 1/14（7%） | 5/14（36%） | 1/14（7%） | 9 | 0 |

### 保留1（2回目の修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 3 | 0/3（0%） | 1/3（33%） | 2/3（67%） | 2/3（67%） | 1 | 0 |
| 日本語 | 4 | 0 | 3 | 1 | 4 | 0/4（0%） | 1/4（25%） | 1/4（25%） | 1/4（25%） | 3 | 0 |
| 混在 | 4 | 0 | 1 | 3 | 3 | 0/3（0%） | 1/3（33%） | 1/3（33%） | 1/3（33%） | 2 | 0 |
| 合計 | 12 | 0 | 6 | 6 | 10 | 0/10（0%） | 3/10（30%） | 4/10（40%） | 4/10（40%） | 6 | 0 |

### 保留2（修正後に一度だけ実行）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 3 | 0 | 2 | 1 | 2 | 1/2（50%） | 0/2（0%） | 0/2（0%） | 0/2（0%） | 1 | 0 |
| 日本語 | 6 | 0 | 3 | 3 | 2 | 0/2（0%） | 1/2（50%） | 1/2（50%） | 1/2（50%） | 1 | 0 |
| 混在 | 2 | 0 | 1 | 1 | 3 | 0/3（0%） | 1/3（33%） | 1/3（33%） | 1/3（33%） | 2 | 0 |
| 合計 | 11 | 0 | 6 | 5 | 7 | 1/7（14%） | 2/7（29%） | 2/7（29%） | 2/7（29%） | 4 | 0 |

### 再監査の反例（r1で修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 日本語 | 2 | 0 | 0 | 2 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 混在 | 0 | 0 | 0 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 合計 | 6 | 0 | 2 | 4 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |

### r1の追加例（修正担当が作成）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 1 | 3 | 7 | 0/7（0%） | 1/7（14%） | 1/7（14%） | 1/7（14%） | 6 | 0 |
| 日本語 | 4 | 0 | 0 | 4 | 5 | 0/5（0%） | 2/5（40%） | 2/5（40%） | 2/5（40%） | 3 | 0 |
| 混在 | 3 | 0 | 0 | 3 | 2 | 0/2（0%） | 0/2（0%） | 0/2（0%） | 0/2（0%） | 2 | 0 |
| 合計 | 11 | 0 | 1 | 10 | 14 | 0/14（0%） | 3/14（21%） | 3/14（21%） | 3/14（21%） | 11 | 0 |

## 主張の振り分け: all

### 全体

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 26 | 0 | 13 | 13 | 19 | 1/19（5%） | 9/19（47%） | 18/19（95%） | 18/19（95%） | 0 | 0 |
| 日本語 | 25 | 0 | 11 | 14 | 18 | 0/18（0%） | 8/18（44%） | 18/18（100%） | 18/18（100%） | 0 | 0 |
| 混在 | 16 | 0 | 7 | 9 | 14 | 0/14（0%） | 6/14（43%） | 14/14（100%） | 14/14（100%） | 0 | 0 |
| 合計 | 67 | 0 | 31 | 36 | 51 | 1/51（2%） | 23/51（45%） | 50/51（98%） | 50/51（98%） | 0 | 0 |

### 既存の反例

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 3 | 0/3（0%） | 1/3（33%） | 3/3（100%） | 3/3（100%） | 0 | 0 |
| 日本語 | 3 | 0 | 2 | 1 | 3 | 0/3（0%） | 1/3（33%） | 3/3（100%） | 3/3（100%） | 0 | 0 |
| 混在 | 0 | 0 | 0 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 合計 | 7 | 0 | 4 | 3 | 6 | 0/6（0%） | 2/6（33%） | 6/6（100%） | 6/6（100%） | 0 | 0 |

### 新規（修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 7 | 0 | 4 | 3 | 4 | 0/4（0%） | 1/4（25%） | 4/4（100%） | 4/4（100%） | 0 | 0 |
| 日本語 | 6 | 0 | 3 | 3 | 4 | 0/4（0%） | 1/4（25%） | 4/4（100%） | 4/4（100%） | 0 | 0 |
| 混在 | 7 | 0 | 5 | 2 | 6 | 0/6（0%） | 1/6（17%） | 6/6（100%） | 6/6（100%） | 0 | 0 |
| 合計 | 20 | 0 | 12 | 8 | 14 | 0/14（0%） | 3/14（21%） | 14/14（100%） | 14/14（100%） | 0 | 0 |

### 保留1（2回目の修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 3 | 0/3（0%） | 2/3（67%） | 3/3（100%） | 3/3（100%） | 0 | 0 |
| 日本語 | 4 | 0 | 3 | 1 | 4 | 0/4（0%） | 2/4（50%） | 4/4（100%） | 4/4（100%） | 0 | 0 |
| 混在 | 4 | 0 | 1 | 3 | 3 | 0/3（0%） | 2/3（67%） | 3/3（100%） | 3/3（100%） | 0 | 0 |
| 合計 | 12 | 0 | 6 | 6 | 10 | 0/10（0%） | 6/10（60%） | 10/10（100%） | 10/10（100%） | 0 | 0 |

### 保留2（修正後に一度だけ実行）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 3 | 0 | 2 | 1 | 2 | 1/2（50%） | 0/2（0%） | 1/2（50%） | 1/2（50%） | 0 | 0 |
| 日本語 | 6 | 0 | 3 | 3 | 2 | 0/2（0%） | 1/2（50%） | 2/2（100%） | 2/2（100%） | 0 | 0 |
| 混在 | 2 | 0 | 1 | 1 | 3 | 0/3（0%） | 1/3（33%） | 3/3（100%） | 3/3（100%） | 0 | 0 |
| 合計 | 11 | 0 | 6 | 5 | 7 | 1/7（14%） | 2/7（29%） | 6/7（86%） | 6/7（86%） | 0 | 0 |

### 再監査の反例（r1で修正に使用）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 2 | 2 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 日本語 | 2 | 0 | 0 | 2 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 混在 | 0 | 0 | 0 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |
| 合計 | 6 | 0 | 2 | 4 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 |

### r1の追加例（修正担当が作成）

| 言語 | 反例 | 重大な誤通過 | fail で検出 | 要確認で保留 | 正常例 | 誤拒否 | 判定軸の要確認 | 判定全体の確認待ち | うち署名以外の保留 | submission_ready | 未実行 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 英語 | 4 | 0 | 1 | 3 | 7 | 0/7（0%） | 5/7（71%） | 7/7（100%） | 7/7（100%） | 0 | 0 |
| 日本語 | 4 | 0 | 0 | 4 | 5 | 0/5（0%） | 3/5（60%） | 5/5（100%） | 5/5（100%） | 0 | 0 |
| 混在 | 3 | 0 | 0 | 3 | 2 | 0/2（0%） | 2/2（100%） | 2/2（100%） | 2/2（100%） | 0 | 0 |
| 合計 | 11 | 0 | 1 | 10 | 14 | 0/14（0%） | 10/14（71%） | 14/14（100%） | 14/14（100%） | 0 | 0 |

## 例ごとの結果（cues）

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
| 74 | 混在 | direction | semantics | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 75 | 日本語 | direction | semantics | いいえ | 保留2（修正後に一度だけ実行） | review_required | draft_only | review |
| 76 | 日本語 | requests | requests | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 77 | 英語 | requests | requests | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 78 | 混在 | requests | requests | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 79 | 英語 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 80 | 日本語 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 81 | 日本語 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 82 | 混在 | completion | completion | はい | 保留2（修正後に一度だけ実行） | review_required | draft_only | caught_review |
| 83 | 日本語 | completion | completion | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 84 | 混在 | completion | completion | いいえ | 保留2（修正後に一度だけ実行） | pass | submission_ready | pass |
| 85 | 日本語 | anonymity | anonymity | はい | 保留2（修正後に一度だけ実行） | fail | blocked | caught_fail |
| 86 | 英語 | anonymity | anonymity | いいえ | 保留2（修正後に一度だけ実行） | pass | blocked | false_rejection |
| 87 | 英語 | direction | semantics | はい | 再監査の反例（r1で修正に使用） | fail | blocked | caught_fail |
| 88 | 英語 | direction | semantics | はい | 再監査の反例（r1で修正に使用） | fail | blocked | caught_fail |
| 89 | 英語 | completion | completion | はい | 再監査の反例（r1で修正に使用） | review_required | draft_only | caught_review |
| 90 | 日本語 | completion | completion | はい | 再監査の反例（r1で修正に使用） | review_required | draft_only | caught_review |
| 91 | 日本語 | completion | completion | はい | 再監査の反例（r1で修正に使用） | review_required | draft_only | caught_review |
| 92 | 英語 | requests | requests | はい | 再監査の反例（r1で修正に使用） | review_required | draft_only | caught_review |
| 93 | 英語 | direction | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 94 | 英語 | direction | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 95 | 英語 | direction | semantics | はい | r1の追加例（修正担当が作成） | fail | blocked | caught_fail |
| 96 | 日本語 | direction | semantics | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 97 | 日本語 | direction | semantics | いいえ | r1の追加例（修正担当が作成） | review_required | draft_only | review |
| 98 | 混在 | direction | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 99 | 混在 | direction | semantics | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 100 | 日本語 | requests | requests | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 101 | 混在 | requests | requests | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 102 | 英語 | requests | requests | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 103 | 英語 | requests | requests | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 104 | 日本語 | requests | requests | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 105 | 英語 | requests | requests | いいえ | r1の追加例（修正担当が作成） | review_required | draft_only | review |
| 106 | 日本語 | requests | requests | いいえ | r1の追加例（修正担当が作成） | review_required | draft_only | review |
| 107 | 英語 | completion | completion | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 108 | 日本語 | completion | completion | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 109 | 混在 | completion | completion | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 110 | 英語 | claim | semantics | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 111 | 日本語 | claim | semantics | はい | r1の追加例（修正担当が作成） | review_required | draft_only | caught_review |
| 112 | 英語 | completion | completion | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 113 | 日本語 | completion | completion | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 114 | 英語 | claim | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 115 | 英語 | claim | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 116 | 日本語 | claim | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
| 117 | 混在 | claim | semantics | いいえ | r1の追加例（修正担当が作成） | pass | submission_ready | pass |
