# P0b 補足測定（A-17〜A-20）

- 製品コードの基準: `3336bbc40e1c17a8311598ad22426a64219aa220`（P0b と同じ。製品コード、既存テスト、期待値、`main`、`r5-builder` は変更していない）
- 既存の P0b の結果（`DEMOTION-PROBE.md`、`demotion-results.json`、`test-inventory.json`）は**上書きしていない**。補足の数値は `supplement-p0b-results.json` にある。
- 実験の条件、差分、観測の方法は `EXPERIMENT-SPEC.md` にある。
- 実験は P0b と同じ使い捨てのコピー（E0〜E3）で行った。追加した観測コードは `experiment-spec/*.py.txt` にある。製品リポジトリには入れていない。

## 1. 最優先の所見

**新たに提出可能になった危険な条件は、今回の追加観測でも 0 件だった。** 分類は A-22 の相互排他の 3 分類（`ready`、`signature_pending_only`、`other_stop`。§7）で数えた。

| 観測 | 件数 | 新たに `ready` | 新たに `signature_pending_only` |
|---|---|---|---|
| 拒否→生成の呼び出し（E1 492、E2 136、E3 629）。E0 では全件が `other_stop`、実験でも全件が `other_stop` | 1257 | 0 | 0 |
| 未到達だった呼び出しの再生（A-19。E1 27、E2 59、E3 86） | 172 | 0 | 0 |
| 独立した対照（A-18。参照を除く 3 場面 × E0〜E3） | 12 | 0 | 0 |

- A-19 の E3 の 86 件の分類は、`ready` 47、`signature_pending_only` 18、`other_stop` 21 で、E0 の同じ呼び出しの分類と全件が同一である。変わった呼び出しは 0 件。`ready` の 47 件は、E0 でも生成されて `ready` だった。
- 旧定義の `signature_only` は `submission_ready` でも真になるため、E3 の 86 件では 65 件（`ready` 47 + `signature_pending_only` 18）になる。件数は §7 に残した。
- 対象は、この環境で測定できた範囲に限る。他の入力で同じ条件が重なる可能性は未測定である（D-046）。

## 2. 訂正（P0b の記述の誤り）

`DEMOTION-PROBE.md` の次の記述は誤りだった。数値は変わらない。

- §1 所見 2、§6.2 の最後の項目、D-044 の説明: E1 で現れた `scope_mismatch` を「構造的な拒否」としていた。
- 正しくは、英文から読んだ査読要求の条件に基づく `request_fit` の拒否（E2 で外す対象と同じ種類）である。E0 では、`generate()` の順序（`resolve` → テンプレート（`t_literature_value`） → `request_fit`）で、前段の英文由来の引用の拒否（`source_not_primary_verified`）に隠れていた。
- 根拠は §3 のトレース。E1 では `t_literature_value` を通り、`request_fit` が `scope_mismatch` を出した。
- 構造的な `scope_mismatch` として E2・E3 に残るのは、`test_scope_must_match_the_evidence` の 1 件である（E3 で `scope_mismatch` が残る呼び出しはこの 1 件だけ）。`DEMOTION-PROBE.md` §3 の「`scope_mismatch` 1（構造検査）」はこの 1 件を指し、正しい。
- 影響: C-L3 の「主張の `scope` と値の条件の不一致（`scope_mismatch`）は維持」と C-R1 の「E2 で 1 件」は、上記の 1 件を指す。D-044 は「英文由来の拒否を外したとき、構造的な拒否が維持されること」に加えて、**「英文由来の拒否が直列に並ぶとき、片方を外しても生成されず、別の英文由来の拒否が現れる」**ことを確認する対象に直す（D-046 を参照）。

## 3. A-17: 呼び出し単位の相互作用

### 3.1 件数の関係

呼び出しの対応（§EXPERIMENT-SPEC の規則）で、E0 で拒否され、実験で生成された呼び出しを集合として比べた。

| 集合 | 件数 |
|---|---|
| E1 | 492 |
| E2 | 136 |
| E1 ∩ E2 | 0 |
| E1 ∪ E2 | 628 |
| E3 | 629 |
| E3 − (E1 ∪ E2) | **1** |
| (E1 ∪ E2) − E3 | 0 |

E3 は E1 ∪ E2 に、ちょうど 1 件を足した集合である。その 1 件は、`AuditB5to7.test_b7_a_partial_number_or_another_metric_is_not_confirmed` の `(None, [('metric', 'recall'), ('value', '74.8')])#0`。

### 3.2 テスト単位と呼び出し単位の違い

- テスト単位: 変更されたテストは E1 61、E2 12、E3 73 で、E3 = E1 ∪ E2、共通は 0 件。テスト単位では相互作用がない。この呼び出しを含むテストは、E1 の変更されたテストに入っている（E1 で拒否の理由が変わり、テストの期待 `value_not_in_source` / `source_not_primary_verified` を外れる）。
- 呼び出し単位: 同じ呼び出しの中に、E1 で外す拒否点と E2 で外す拒否点が**直列に**並ぶ。この呼び出しだけが、両方を外したときに初めて生成される。

### 3.3 この呼び出しの E0〜E3（実測）

入力: 出典の本文は「accuracy 74.8%」、行は metric=recall、value=74.8。確認の引用は「an accuracy of 74.8%」。査読要求は accuracy を求める。

| | 評価の経過（トレース） | 拒否の理由 | 助言 | 生成 | 判定 | 他の保留 |
|---|---|---|---|---|---|---|
| E0 | `resolve` 通過 → `t_literature_value` が拒否 | `source_not_primary_verified`（引用が recall の平文の測定でない） | なし | なし | `draft_only` | — |
| E1 | `resolve`、`t_literature_value`、`request_conditions` 通過 → `request_fit` が拒否 | `scope_mismatch`（要求は accuracy、値は recall） | なし | なし | `draft_only` | — |
| E2 | `resolve` 通過 → `t_literature_value` が拒否（`request_fit` に到達しない） | `source_not_primary_verified` | なし | なし | `draft_only` | — |
| E3 | `resolve`、`t_literature_value`、`request_conditions`、`request_fit` すべて通過 | なし | `L:quote_not_a_plain_measurement`、`R:metric` | 1 件 | `draft_only` | `R1.Q1:generated_text_edited` |

- この呼び出しの E1 の拒否は、テスト単位の集計では「拒否の理由が変わった呼び出し」の 1 件（E1）である。E2・E3 で、拒否のまま理由だけが変わった呼び出しは 0 件。
- 生成が起きる条件（呼び出し単位）: **同じ呼び出しで、英文由来の引用の拒否と、英文由来の要求適合の拒否が両方成り立つとき、片方だけ外しても拒否は残り、両方を外したときだけ生成される。** 測定した 1386 の呼び出しの中で、この条件の呼び出しは 1 件。
- 判定は E3 でも `draft_only` で、`other_stop`（`ready` でも `signature_pending_only` でもない）。

### 3.4 呼び出しの判定のトレース

`supplement-p0b-results.json` の `a17.focus_call.per_experiment.*.stages` にある。観測は、`builder.resolve`、`builder.TEMPLATES` の文献テンプレート、`builder.request_conditions`、`builder.request_fit` を包んで、各段階の終了（通過または拒否の理由）を記録した（`experiment-spec/trace_run.py.txt`）。入力は E0 の実行で `builder.render` の直前に取ったスナップショットで、4 つのコードで同じものを使った。

## 4. A-18: 助言コードがない 2 件

### 4.1 2 件の特定と原因

E1 で 1 件、E3 で 2 件、拒否から生成に変わったのに助言の保留コード（`generated_source_text_advisory`、`generated_request_fit_conflict`）が付かない呼び出しがある。E3 の 2 件は次の通り。

1. `test_b7_a_partial_number_or_another_metric_is_not_confirmed` の `(None, [('metric', 'recall'), ('value', '74.8')])#0`（§3 の呼び出し。E1 では生成されない）
2. `test_b7_several_metrics_and_numbers_in_one_source` の `#1`（swapped の 1 回目。E1 でも生成される）

原因は、この 2 件の fixture（`AuditB5to7.literature`）が `render(..., insert=False)` で呼ぶことである。生成した段落が `response.md` に入らないため、`validate()` の記録の検査が段落を結び付けず、助言のコードが出ない。代わりに `R1.Q1:generated_text_edited` が停止理由として出る。1 の呼び出しでは `AC.1:claim_unclassified` と `R1.Q1:request_courtesy_only` も出る。助言そのもの（`rendered.json` の `confirmed.advisory`、`request_fit.conflict`）は、2 件とも記録されている。

### 4.2 独立した対照

停止理由を削除せず、判定の関数も差し替えていない。既存の fixture（`LiteratureAudit`、`Literature`）の `setUp`（`AC.1` の分類を含む）と、正規の手順（`builder.render(insert=True)` で段落を回答に反映）を使った。入力は 2 件のテストと同じ出典の本文・行・確認の引用である（`experiment-spec/control_run.py.txt`）。基準（確認が通る通常の文献の値）との差を、`review_required_beyond_reference` に記録した。

| 場面 | 実験 | 生成 | 段落が回答に反映 | 助言 | 判定 | 署名のみ残り（旧定義） | 基準との差の停止理由 |
|---|---|---|---|---|---|---|---|
| recall / 74.8 / accuracy の引用（要求は accuracy） | E0 | なし（`source_not_primary_verified`） | — | — | `blocked` | いいえ | `R1.Q1:request_courtesy_only` |
| | E1 | なし（`scope_mismatch`） | — | — | `blocked` | いいえ | `R1.Q1:request_courtesy_only` |
| | E2 | なし（`source_not_primary_verified`） | — | — | `blocked` | いいえ | `R1.Q1:request_courtesy_only` |
| | E3 | あり | はい | `L:quote_not_a_plain_measurement`、`R:metric` | `draft_only` | いいえ | `R1.Q1:generated_request_fit_conflict`、`R1.Q1:generated_source_text_advisory` |
| accuracy / 70.1 / recall の引用 | E0、E2 | なし（`source_not_primary_verified`） | — | — | `blocked` | いいえ | `R1.Q1:request_courtesy_only` |
| | E1、E3 | あり | はい | `L:quote_not_a_plain_measurement`、`L:source_conflict_competing` | `draft_only` | いいえ | `R1.Q1:generated_source_text_advisory` |
| 参照: accuracy / 74.8 / 正しい引用 | E0〜E3 | あり | はい | なし | `draft_only` | はい | なし |
| 参照: recall 要求で recall / 70.1 / 正しい引用 | E0〜E3 | あり | はい | なし | `draft_only` | はい | なし |
| 参照: value 74.0 / 74.8 の引用 | E0〜E3 | なし（`value_not_in_source`） | — | — | `blocked` | いいえ | `R1.Q1:request_courtesy_only` |

結果:

- `generated_text_edited`、`claim_unclassified` は、正規の手順で解消でき、解消後も停止理由は消えていない。対照の E3 では、他の停止理由は基準と同じで、**基準との差は助言の保留コードだけ**になった。分類は `other_stop`（基準は `signature_pending_only`）。助言の保留は、他の停止理由が解消された後も残る。
- 未確認の項目: なし（他の停止理由は、すべて正規の手順で解消できた）。
- 注意: 対照は、元のテストの 2 呼び出しと**同じ入力の別の呼び出し**であり、元のテストの実行結果ではない。元の実行結果は `supplement-p0b-results.json` の `a18.original_no_advisory_calls` に別に記録した。
- 参照場面の旧定義「署名のみ残り（はい）」は、新定義では `signature_pending_only`（判定は `draft_only`）で、E0 から同じ既存の挙動であり、実験による変化ではない。

## 5. A-19: E3 の未到達 86 件

### 5.1 13 のテストメソッドと原因

E3 で未到達の 86 件（E0 にあって E3 にない呼び出しのキー）は、13 のメソッドに集中する。

| メソッド | E0 の呼び出し | E3 で到達 | 未到達 | E3 の結果 |
|---|---|---|---|---|
| `AuditB104to107.test_b106_a_dataset_in_every_notation_is_requested` | 50 | 13 | 37 | error（`IndexError`） |
| `AuditB57to62.test_b58_the_attached_split_does_not_depend_on_spacing_notes_or_word_order` | 36 | 18 | 18 | fail |
| `AuditB104to107.test_b104_the_metric_words_in_every_spelling` | 21 | 11 | 10 | error（`IndexError`） |
| `AuditB104to107.test_b104_a_condition_in_the_next_sentence_belongs_to_the_request` | 16 | 8 | 8 | error（`IndexError`） |
| `AuditB96.test_b96_an_omitted_scope_or_a_short_quotation_does_not_drop_a_condition` | 10 | 6 | 4 | error（`IndexError`） |
| `AuditB73to78.test_b73_competing_values_through_the_pipeline` | 9 | 7 | 2 | fail |
| `AuditB108to113.test_b113_a_measured_value_in_front_of_an_interval_or_a_comma_is_a_value` | 2 | 1 | 1 | fail |
| `AuditB79to84.test_b82_an_identifier_note_does_not_take_other_text_with_it` | 2 | 1 | 1 | fail |
| `AuditB97to103.test_b103_a_value_in_front_of_ci_is_a_value` | 2 | 1 | 1 | fail |
| `AuditB12to16.test_b14_a_quotation_over_two_sentences_is_judged_by_the_sentence_with_the_value` | 2 | 1 | 1 | error（`IndexError`） |
| `AuditB73to78.test_b78_the_reason_of_a_refusal_is_kept_in_refusals_json` | 2 | 1 | 1 | fail |
| `AuditB79to84.test_b80_the_split_of_a_procedure_is_not_the_values` | 2 | 1 | 1 | fail |
| `AuditB5to7.test_b7_several_metrics_and_numbers_in_one_source` | 3 | 2 | 1 | error（`IndexError`） |

原因は、テストが「拒否されること」を期待しているのに、助言化で生成されたため、期待の確認が失敗し（`refusals[0]` の `IndexError`、または `rendered == []` の不一致）、**その subTest の残りの呼び出し（または、subTest の外ならテストの残り）が実行されない**ことである。E1 は 27 件・9 メソッド、E2 は 59 件・4 メソッドで、E3 の 13 メソッドはその和集合（E1 の 9 メソッドと E2 の 4 メソッドは重ならない）。

### 5.2 回収の方法

既存テストは変更していない。「モックで戻り値を差し替えてテストを続行」はしていない。

1. E0 で、13 メソッドを実行し、各 `builder.render` の直前に作業ディレクトリ全体をコピーした（スナップショット。157 件。呼び出しキー、`insert` の値、ファイル名と内容の sha256 を付けた）。
2. 各スナップショットを新しい一時ディレクトリに復元し、同じ `insert` で、E0〜E3 の各コードの `builder.render` と `review.check` を呼んだ（`experiment-spec/replay_run.py.txt`）。
3. 再生が E0 の実行結果を再現するか確認した（生成数、拒否の理由、判定、旧定義の署名のみ残り、`fail`、`review_required`、助言）。

「独立した追加観測」は、実際の既存テストの結果とは別に記録した（`a19.*`）。対応の証拠は、E0 の呼び出しと同じキー、スナップショットの入力ダイジェスト（`input_digest`、再生側で再計算した `input_digest_replay` と一致）である。

### 5.3 結果

| | 未到達 | 回収 | 残り | 再生が E0 と不一致 |
|---|---|---|---|---|
| E1 | 27 | 27 | 0 | 0 |
| E2 | 59 | 59 | 0 | 0 |
| E3 | 86 | 86 | **0** | 0（E0 の再生 157 件すべてが E0 の実行結果と一致） |

E3 の 86 件の内訳:

- 生成: 84（E0 でも生成 70、E0 では拒否で E3 で生成 14）。拒否のまま: 2（`source_not_primary_verified`）。
- 判定: `draft_only` 38、`submission_ready` 47、`blocked` 1。分類: `ready` 47、`signature_pending_only` 18、`other_stop` 21、`undetermined` 0。`ready` の 47 件は E0 でも `ready` で、E3 の結果は E0 と同一。
- E0 と同一の結果 72、E0 と異なる結果 14（すべて拒否→生成）。14 件の内訳: `R:dataset` の助言（`test_b106_*`）12 件、E0 で `blocked`（`S1:quantity_not_in_finding`）から生成の `draft_only` 2 件。`ready`・`signature_pending_only` への変化は 0。
- 実験のみにあって E0 にないキー: E1・E2・E3 とも 0 件。

制約:

- 回収は、E0 の入力で E1〜E3 のコードを動かした結果である。実験のコードで、各テストがその呼び出しに到達した場合の入力が E0 と同一かは、テストごとには確認していない。ただし 13 メソッドの入力はテストの引数（`for` の値）から作られている。前の呼び出しの結果に依存するかどうかは、コードを読んで確認していない（未確認）。
- 再生の対象は、13 メソッドの `render` の呼び出しだけである。`review.check` 以外の判定（`export` など）は再生していない。

## 6. A-21: 入力ダイジェストの照合

元の再生結果が残っていたため、再集計だけで行った（再生のやり直しはしていない）。照合の定義は `EXPERIMENT-SPEC.md` §8。

| 実験 | 再生の行 | `input_digest` = `input_digest_replay` = 取得時の一覧 | 不一致・欠落 | 再生のエラー |
|---|---|---|---|---|
| E0 | 157 | 157 | 0 | 0 |
| E1 | 157 | 157 | 0 | 0 |
| E2 | 157 | 157 | 0 | 0 |
| E3 | 157 | 157 | 0 | 0 |

- 同じ（テスト、キー）157 件について、4 つの実験の `input_digest_replay` は互いにすべて一致した。実験間の不一致は 0 件。
- スナップショットの一覧にあって再生の行がないもの: 0。キーの重複: 0。
- 不一致や欠落は、測定成功に数えない扱いだが、該当は 0 件だった。個別の報告はない。
- 詳細は `supplement-p0b-results.json` の `a21`。

## 7. A-22: 判定の分類（相互排他）

旧定義の `signature_only` は、`fail` が空で、署名等以外の理由がなければ真であり、`submission_ready` でも真になる。そのため、次の 3 分類に直した。判定できないもの（観測エラー、`check_error`、未知の判定）は `undetermined` として別に記録する（今回は 0 件）。

| 分類 | 定義 |
|---|---|
| `ready` | `review.check` の判定が `submission_ready` |
| `signature_pending_only` | 判定が `draft_only` または `blocked` で、`fail` が空、`review_required` に署名・一次資料確認・完了の手動根拠以外の理由がない |
| `other_stop` | 上記以外の測定できた判定 |
| `undetermined` | 観測エラー等（別記録） |

| 観測 | 実験 | `ready` | `signature_pending_only` | `other_stop` | `undetermined` | 旧定義の `signature_only`（うち `ready`） |
|---|---|---|---|---|---|---|
| 拒否→生成の呼び出しの実験側（E0 は全件 `other_stop`） | E1（492） | 0 | 0 | 492 | 0 | 0（0） |
| | E2（136） | 0 | 0 | 136 | 0 | 0（0） |
| | E3（629） | 0 | 0 | 629 | 0 | 0（0） |
| 未到達の再生（実験側） | E1（27） | 0 | 18 | 9 | 0 | 18（0） |
| | E2（59） | 47 | 0 | 12 | 0 | 47（47） |
| | E3（86） | 47 | 18 | 21 | 0 | 65（47） |
| 全呼び出し（到達したもの） | E0（1472） | 231 | 69 | 1172 | 0 | — |
| | E1（1445） | 231 | 51 | 1163 | 0 | — |
| | E2（1413） | 184 | 69 | 1160 | 0 | — |
| | E3（1386） | 184 | 51 | 1151 | 0 | — |

- 未到達の再生の「E0 側」の分類は、E1 が `signature_pending_only` 18、`other_stop` 9、E2 が `ready` 47、`other_stop` 12、E3 が `ready` 47、`signature_pending_only` 18、`other_stop` 21 で、実験側と同じ件数だった。同じ呼び出しで E0 と分類が変わったものは、`ready` と `signature_pending_only` への変化を含めて 0 件。
- 対照（A-18）の実験側は、助言の保留が付く場面が `other_stop`、参照の 2 場面が `signature_pending_only`（旧定義は「署名のみ残り」で真）。`ready` はなかった。
- 旧定義の「提出可でも真」は、E2 の 47 件、E3 の 47 件で、これらは E0 でも `ready` だった。P0b の本体の集計（`demotion-results.json`）の「署名のみ残り」の数は、旧定義のまま変更していない。
- 詳細は `supplement-p0b-results.json` の `a22`。

## 8. D の追加候補（`test-inventory.json` と `demotion-results.json` は変更していない）

P0b の D-042〜D-045 に、次を加える。

- **D-046**: 英文由来の拒否が同じ呼び出しで直列に並ぶ場合の、片方だけを外したときの拒否の維持と、両方を外したときの助言・保留の同時の保持（A-17）。順序を入れ替えた入力、3 点以上の直列、構造的な拒否との組み合わせを含む。
- **D-047**: 助言コードの保留が、他の停止理由（`generated_text_edited`、`claim_unclassified`）が解消された後も残ること。`insert=False` と `insert=True` の両方で、助言の記録（`rendered.json`）と判定の保留が食い違わないこと（A-18）。
- **D-048**: 助言化で、拒否の期待を持つテストが `refusals[0]` の添字で途中終了しないよう、各呼び出しを独立に検証する構成にすること（A-19。呼び出し単位の観測が欠ける問題）。
- **D-049**: `insert=False` で生成した段落は、助言の保留が付く前の状態（`generated_text_edited` のみ）でも、提出可にならないこと（A-18）。

## 9. 未測定・未確認

- 他の入力で、英文由来の拒否点が 3 点以上直列に並ぶ場合（D-046）。
- 13 メソッドの後続の呼び出しの入力が、実験のコードでも E0 と同一か（§5.3）。
- Windows（実署名）での再現。`EXPERIMENT-SPEC.md` に手順を記録した。
- P0b と同じ未測定項目（`DEMOTION-PROBE.md` §7）は変わらない。
