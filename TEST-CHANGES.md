# 既存テストの変更記録（v2.1 → v2.2）

v2.1 の 168 件のうち、v2.2 の仕様で意味が変わったテストだけを書き換えた。検査条件を緩めた変更はない。
各行の「旧」は v2.1 が確認していた内容、「新」は v2.2 で確認している内容、「理由」は仕様上の根拠である。

共通の理由（以下で番号だけ示す）

- R1 出力種別の明示：`export` は `draft` / `submission` / `internal` のどれかを必須にした。省略は `export_kind_required` で止まる（SPEC 2）。
- R2 判定の一本化：`check` と `export` は常に全規則で判定する。v2.1 の非厳格モードと `--draft` による理由の格下げは廃止。判定は `verdict`（blocked / draft_only / submission_ready）と判定軸で返し、`output_kind` は廃止（SPEC 2「--draft で拒否や改変を解除しない」）。
- R3 旧署名票：v2.1 の `independent.json` / `independent.sig` は読み取り専用の履歴。判定には使わず `legacy_attestation_ignored` を出す。現在の版を指す明示的な差し戻しだけは引き続き止める（SPEC 2「旧 checked-* と署名票は … v2.2 の判定に引き継がない」）。v2.2 の署名票は P1-A で実装する。
- R4 出力内容：草稿フォルダは response.md だけを持つ。checks.json と内部資料は作らず、試行の記録は `records/` に理由コードだけで残す（SPEC 1、I-18）。
- R5 `errors` の意味：`errors` は fail と review_required の合計（提出可にならない理由すべて）。止める理由だけを見る場合は `fail`、確認待ちは `review_required` を使う。

## P0 で変更したテスト

| テスト | 旧 | 新 | 理由 |
|---|---|---|---|
| test_audit（補助関数 run_case） | 非厳格 check の errors が空 | errors から、入力欠如による 3 コード（raw_review_not_supplied、policy_unrecorded、S1:replay_required）だけを名前指定で除外。除外するコードが fail でないことも毎回確認 | R2。入力欠如の扱いは test_final.test_old_case_is_not_strict で別に確認する |
| test_audit.test_generated_facts | `export(case)` の folder | `export(case, "draft")`、verdict が draft_only | R1 |
| test_final.test_old_case_is_not_strict | 非厳格 check は errors 空、警告に 2 件 | fail 空、review_required がちょうど 2 件、verdict draft_only | R2 |
| test_final.test_direct_source_is_not_an_escape | output_kind が draft | verdict draft_only、提出用書き出しは拒否され folder なし | R1, R2 |
| test_final.test_three_requests_need_three_answers | output_kind が draft | verdict draft_only | R2 |
| test_final.test_identifier_must_survive_export | strict 有無で draft_only 書き出しが止まる | draft と submission の両方で止まり verdict blocked | R1, R2 |
| test_final.test_no_diff_from_user_supplied_field | export で reserved_revision_diff | 3 種すべての書き出しで reserved_revision_diff | R1（対象を広げた） |
| test_final.test_offline_search_metadata_to_clean_response | errors が S1:primary_source_review_required だけ／草稿に checks.json | 独立確認の必要（reviewer_key_pin_required、independent_signature_required）も明示。fail は空。草稿フォルダは response.md だけで、記録は records/ | R4。公開文献を引用する案件の独立確認は v2.1 では書き出し時だけ課していた（SPEC 1 で維持） |
| test_final.test_pdf_failure_cannot_publish_partial_export | PDF 生成失敗で例外 | 内部用書き出しが pdf_generation_failed で拒否され、先に作った根拠表も含め何も残らない。提出用に --pdf は止まる | R1、SPEC 2「提出用への --pdf 指定は理由を返して停止」 |
| test_final.test_pdf_contents | 草稿書き出しの PDF に「草稿」 | 内部用書き出しの PDF に「内部確認用」と判定 | R1, R4 |
| test_final.test_revision_and_review_are_bound_to_inputs | v2.1 判定票の失効・署名要求 | 自己確認で submission_ready、独立確認必須なら independent_signature_required。旧判定票は legacy。現在の版への差し戻しは independent_review_rejected で止まる。差分は内部用書き出し | R1, R3 |
| test_final.test_signed_primary_review_bound_to_snapshot | 旧署名で一次資料確認が済む | 旧署名では一次資料確認は済まない（pending_sources に残る）。差し戻しは blocked のまま | R3 |
| test_final.test_signed_quantities_and_omitted_materials | 旧署名の数量確認の完全性 | 旧署名は完全でも draft_only | R3。数量確認の完全性の規則は P1-A の v2.2 署名票で再確認する（未完了の間は、この規則が通る経路は存在しない） |
| test_attestation.test_packet_excludes_original_inputs | 模擬報告に errors だけ | 模擬報告に fail も加える | packet は fail が空のときだけ作る（R5） |
| test_attestation.test_materials_and_key_policy | 資料の不足で independent_materials_required、完全なら checked | 資料の有無に関係なく旧署名は draft_only。署名改ざんの検出（verify が False）は維持 | R3。資料の完全性は P1-A で再確認 |
| test_attestation.test_signed_export_from_separate_packet | 旧署名で書き出し成功 | 署名検証は維持。書き出しは提出不可、checked-* も submission-* も作らない | R3 |
| test_privacy.test_anonymous_link_and_registered_name_in_response | export で private_term | 提出用と草稿の両方で private_term、folder なし | R1 |
| test_review.test_independent_record_bound_to_content | v2.1 判定票の失効コード | 旧判定票は legacy。差し戻しは independent_review_rejected（blocked）、本文が変われば差し戻しは失効するが提出可にもならない | R3 |
| test_review.test_init_to_export | 種別なし CLI export が成功 | 種別なしは export_kind_required（終了コード 1）。提出用は空欄回答で止まる。草稿は response.md だけ。根拠表は --internal --evidence | R1, R4 |
| test_review.test_limits_include_markdown | errors が字数超過 2 件だけ | fail が字数超過 2 件だけ | R5 |
| test_review.test_screening | 種別なし CLI export で private_term | `--submission --strict` で private_term | R1 |
| test_recheck.test_exploration_under_another_seed_is_recorded | 別シード探索の重なりは警告だけで errors 空 | S1:exploration_overlap_possible で draft_only | 監査 I-02（重なりの可能性がある間は独立検証を主張しない）。P1-B で重なりの判定を精密化する |
| test_recheck.test_local_inference_cannot_be_reversed_in_next_paragraph | `--draft` で replay_required を隠す | `--draft` でも S1:replay_required だけが残る | R2 |
| test_replay.test_registered_replay_is_read_only_and_scoped | export で replay_required／output_kind checked／複数登録は警告 | 提出用書き出しは拒否。replay 後は submission_ready。複数登録は S1:multiple_study_runs で draft_only | R1, R2。複数の登録から結果を選べるため、どれを報告するかは人が確認する |
| test_study.test_study_to_response | export の errors 空、output_kind draft | 草稿書き出し。fail 空、S1:replay_required が確認待ち、verdict draft_only | R1, R2 |

## P1-A で変更したテスト

| テスト | 旧 | 新 | 理由 |
|---|---|---|---|
| test_final.test_revision_and_review_are_bound_to_inputs | TeX の差分だけで修正を承認 | まず R1.Q1:revision_render_unverified（確認待ち）を確認し、本文に修正文がある PDF を置くと verified_in_pdf・errors 空 | I-15。TeX の差分だけでは本文に表示されることを示せない（\if0、白文字など）。表示は PDF の可視テキストか人の確認で示す |
| test_final.test_three_requests_need_three_answers | 対応表なしで unmapped_requests | 対応表なしでも要求を自動で対応付け、2 件しか答えない回答は R1.Q1:request_unresolved（draft_only）、3 件とも答えれば解消 | I-13。要求と回答の自動対応付け（多対多）に置き換えた。対応表の手入力を前提にしない（過剰な手入力を避ける） |
| test_v22_p0.test_internal_files_never_leak | revised.tex の差分で修正を承認 | 同じ修正文を含む revised.pdf を置く | I-15。上と同じ |

新しい確認は test_v22_p1a.py（27 件、反例と正常例の対）にある。v2.1 の `unmapped_requests` は出さなくなったが、同じ状況は `request_unresolved` で止まる（緩めていない）。

## P1-B で変更したテスト

| テスト | 旧 | 新 | 理由 |
|---|---|---|---|
| test_replay（setUp・run_study） | 登録簿なしで実行・照合 | 一時フォルダの登録簿を使い、manifest に `registry` を書く | I-01/I-03。登録時の記録を作業領域の外で照合する設計にしたため |
| test_replay.test_registered_replay_is_read_only_and_scoped | 別の作業領域で同じ研究を再登録できた | 登録簿ありの再登録は ValueError。登録簿を使わずに再登録した場合は従来どおり multiple_study_runs で止まることを確認 | I-03。別の場所での再登録を新規扱いにしない |
| test_recheck.test_exploration_under_another_seed_is_recorded | exploration_overlap_possible と「may overlap」 | exploration_overlap と重なった検証単位の件数（生の値は出さない） | I-02。重なりを推定でなく実測する |
| test_final（出典の作成部分） | 取得日なしの書誌記録 | `metadata_retrieved` に当日を記録 | I-12。取得日のない「撤回なし」は要確認になったため。検査は緩めていない |
| test_v22_p1a（Case.paper） | 同上 | 同上 | I-12。同上 |
| test_scholar.setUp | 環境変数なし | `REBUTTALLAB_REGISTRY` を一時フォルダに向ける | I-19。CLI が外部の予算記録を書くため、テストがホームフォルダに書かないようにする |
| test_scholar.test_fetch_posts_only_approved_fields_and_reuses_cache_locally | `reserved-*.json` が 1 個 | 予算台帳で approved=1・unknown=1（応答に消費量がないため不明として予約を維持） | I-19。予約ファイルを案件単位の台帳に置き換えた |
| test_scholar.test_duplicate_search_cannot_be_relabelled_as_challenge | 大文字・空白違いの 2 行を取り込んでから audit で duplicate | その 2 行（末尾句点・全角句点の場合も）を queries.txt の段階で duplicate_query_variant として拒否。同じ行の目的付け替えは従来どおり audit で duplicate | I-20。取り込む前に止める（強化） |
| test_scholar.test_support_plus_empty_challenge_and_digest_change | audit の戻り値に url 項目なし | `url_conflicts=0`・`url_verified=True` を追加 | I-21。ID と URL の照合結果を分けて返す |
| test_scholar.test_title_identifier_and_edition_must_agree | ID 一致でも URL が `https://example.invalid` なら別論文（False） | ID 一致なら同一論文（True）とし、URL は `unverified` と別に報告。URL が別の版を指す場合は従来どおり False で、`url_conflict` が True | I-21。仕様が「URL から論文を確認できない場合は不一致と断定せず URL 未確認と表示する」と定めるため。ID の一致は引き続き必須で、URL が別の論文・版を名指しする場合は停止する |

新しい確認は test_v22_p1b.py（35 件）にある。P1-A の段階のコードで実行すると 57 件が失敗・エラーになり、反例が実際に再現されることを確認した。

## 判定規則の変更でテストに影響しなかったもの

- `structural_reference_unverified`（「Section 5 を参照」など）は v2.1 と同じく注記扱い（提出可を止めない）。原稿の位置照合は P1 以降。

## P1-C で変更したテスト

検査を緩めた変更はありません。新しい仕様で入力や期待値が変わったものだけです。

| テスト | 変更 | 理由 |
|---|---|---|
| test_lab.test_cli_unicode_in_cp932_environment | 日本語を含む語句に `--match substring` を付け、付けない場合に停止することを追加で確認 | I-05: 分かち書きのない文字を単語照合すると黙って取りこぼすため、照合方式の明示が必須になった |
| test_lab.test_cli_terms_file_is_private_and_exclusive | 同上（語句ファイルに「例」を含む） | I-05 |
| test_lab.test_parquet_directory_and_sorted_shards | `--match substring` を付けた。件数の期待値は同じ | I-05 |
| test_lab.test_reproducible_sample_across_batches_and_files | 2つのシャードの行グループの大きさを90と120に変え、バイト列を別にした | I-04: 中身が同じ入力ファイルは停止する。元のテストは同じバイト列を2回渡していた。検査したい「バッチとファイルをまたぐ抽出の再現性」は変わらない |
| test_stats.test_family_split_needs_full_plan | まとめた族の比較相手に `scope` を加えた。分割した族の p < .05 の確認はそのまま | I-09: 族をまとめると計画全体が `scope` として結果に入る |
| test_stats.test_family_cli | 同上 | I-09 |
| test_audit.Audit.test_generated_stats | 入力に `scope`（比較1件）を加えた | I-09: `scope` がないと `family_scope_undeclared`（要確認）が出る。このテストは別の検査を確かめるため、計画を宣言した |
| test_replay.ReplayTests.test_binary_units_and_paired_cells | 計画に `scope` を加えた | I-09。replay.py も `scope` を受け付けるようにした |
| test_recheck.AuditBoundaries.test_local_inference_cannot_be_reversed_in_next_paragraph | 入力に `scope` を加えた | I-09。残るべき指摘（解釈の要確認と再現の要求）は同じ |
| test_v22_p1a.Case.local | 合成の比較結果に `scope` を加えた | I-09。方向の検査だけを確かめるため |

新規: test_v22_p1c.py（25件）。P1-B の版に対して実行すると23件が失敗またはエラーになります（陰性対照）。成功する2件は、旧版でも正しかった正常例（別IP・別モデルの同文を統合しない）と、旧版では `scope` 自体が拒否されるため結果が同じになる不正入力の検査です。

## P2 で変更したテスト

既存テストの変更はない。P2 の新しい試験は `test_v22_p2.py`（21件）。P1-C 時点のコードに対して実行すると、`review.py` に関わる14件が失敗する（`import_table.py` を一時的に置いた場合。置かない場合はモジュールが無く全件が読み込み失敗）。残る7件は新しい `import_table.py` 自体の試験6件と、一括承認の操作が無いことの確認。


## 最終段階で変更したテスト

既存テストの変更はない。新規は次の2ファイル。

- `test_v22_e2e.py`（10件）: 初期化 → 判断記録 → 署名 → 提出用出力 → 再読込の一連の流れ、署名後の差し替え、入力欠落、非対応形式（PDF・xlsx）、失敗時に途中の出力を残さないこと、v2.1 の記録の扱い、作成した全ファイルの匿名性を確かめる。P2 時点のコードでは8件が失敗する。
- `test_v22_eval.py`（10件）: 評価セット（`eval_v22.py`、87例）を全件実行し、重大な誤通過が0件であること、未実行が0件であること、誤拒否は規則どおりの `unrecognized_citation` だけであることを確かめる。日本語の構造参照・完了文、英日混在の要求、日本語の「上回る／下回る」の主語も個別に試す。P2 時点のコードでは12件の小試験が失敗する。

### この段階で見つかり、直した欠陥

| 見つけた試験 | 欠陥 | 修正 |
|---|---|---|
| 端から端までの試験 | 実行IDを判断記録に書く手段がなく、回答に書くと数値の照合で止まった | `decisions.json` の `run_id` 欄に一つ書けば、次の `prepare` で残りの欄を実行ログから写す。回答には実行IDを書かない旨を文書に記載 |
| 端から端までの試験 | v2.1 の `independent.json` が残っていると v2.2 の署名票が作れなかった | 旧記録は履歴として扱い、`legacy_attestation_ignored` は署名を妨げない。ただし現在の版を指す旧記録の拒否は引き続き止める |
| 評価セット（新規例） | 日本語の「表5」「式(2)」「第3節」が構造参照として扱われず、「確認し、」などの完了文を見逃した | 構造参照と完了の語を追加。英語の "note 5" と揃えるため「脚注」は構造参照に含めない |
| 評価セット（保留1回目） | 英日混在の段落が一文として扱われ、「評価したところ…見られた」「評価した結果…だった」を完了文と判定できなかった（重大な誤通過3件） | 文の区切りに日本語を加え、日本語の過去形と作業語の組み合わせを完了の兆候とした。予定の文は除く |
| 評価セット（保留2回目、凍結） | 「改訂版では表5に新しい結果を掲載しています。」の誤通過1件、「群Aは群Bを下回った。」の主語の取り違え1件 | 「〜しています」を完了の兆候に加え、「Xを上回る／下回る」の比較で「を」の付いた側を比較対象とした |

保留2回目の結果は修正前に保存してある（`eval-history/`）。修正後の数値は同じ例で測り直したものなので、未知の例に対する性能を示すものではない。


## r1（再監査を受けた修正一周目）で変更したテスト

既存テストの検査内容（何を入力し、何を期待するか）は変えていない。変更は次の2点で、どちらも Windows で同じ検査を実行できるようにするためのもの。

| ファイル | 変更 | 理由 | 検査強度 |
|---|---|---|---|
| `test_v22_e2e.py` の `cli`（2か所） | `subprocess.run` に `timeout=300` を追加 | 再監査の Windows 実行で、署名コマンドが NUL を端末と誤認して入力待ちのまま止まった。入力待ちになったら失敗として終わるようにした | 下げていない（止まる代わりに失敗する） |
| `test_v22_p0.py` の `tree()` | 相対パスを `str()` から `as_posix()` に | 作られたファイルの一覧を `"folder/file"` の文字列と比べている。Windows では区切りが `\` になり、正しい出力でも一致しなかった | 下げていない（比べる内容は同じ） |

新規は次の2ファイル（31件）。合計 346 件（v2.2 の 315 件を含む）。

- `test_r1.py`（22件）: 再監査の反例を引用どおりに回帰試験にした（I-16 の2文、I-14 の3文、I-13 の1組）。各反例が submission_ready にならず、提出用の書き出しが `verdict_not_submission_ready` で拒否され `response.md` が作られないことを確かめる。正しい向きの比較、実行記録を書けば完了の保留が解けること、各要求に答えれば要求の軸が通ることも確かめ、一律の拒否になっていないことを見る。ほかに、規則で読めない比較を人が読み、その読みを根拠の値と照合する流れ（逆なら停止、根拠にない対象は記入不備、比較でないなら理由が必要）、分類できない結果の主張の確認と差し戻し、予定・先行研究・方法の説明が振り分けられないこと、法助動詞で主張が隠れないこと、`claim_screening` の `all` と不正値、署名される対応表に振り分けの結果が入ること。
- `test_r1_windows.py`（9件）: Windows の挙動を Linux 上で模擬する。NUL を端末と誤認しないこと（Windows の `msvcrt` と `GetConsoleMode` の応答を差し替え）、端末がなければ合言葉を聞く前に止まること、検索予算の拒否・失敗の経路で開いた SQLite 接続をすべて閉じること、閉じ忘れの `ResourceWarning` が出ないこと。**Windows 実機では実行していない。**

陰性対照: v2.2 の `scholar.py` に戻すと `test_r1_windows.py` の2件（接続の閉じ忘れ、`ResourceWarning`）が失敗する。v2.2 のコードに対しては `test_r1.py` の反例試験が失敗する（反例の再現は `repro-v22.json`）。

### この段階で見つかり、直した欠陥

| 見つけた試験・方法 | 欠陥 | 修正 |
|---|---|---|
| 再監査 I-16 | "trailed"、"below" などの語と、英語の裸の文字（"B's rate"）を比較として読めず、検査されずに通った | 比較の語と英語の裸の文字ラベルを追加。それでも読めない比較の文（手掛かり語＋根拠の対象名）は人が読み、機械がその読みを値と照合する |
| 再監査 I-14 | "complete"、「完了済み」、「認めた」が完了の語になく、検査されずに通った | 完了・観察・結果・全称の手掛かり語による振り分けを追加し、規則に当たらない文も完了の確認に回す |
| 再監査 I-13 | "and justify" の手前で分割した断片が "and" で始まるため要求と見なされず前の要求に合流し、要求が一つのコメントは任意の回答で充足扱いになった | 分割した断片を要求として扱い、日本語の「…し、…してください」も分割。要求か懸念を含むコメントは、一つでも語の照合を必須にした |
| `python -X dev` の `ResourceWarning` | 検索予算の拒否・不整合の経路で SQLite 接続（外部記録の写し）が閉じられていなかった（6件） | すべての経路で接続を閉じる `_close_all` を追加 |
| 再監査の Windows 実行 | 署名の合言葉の入力で、NUL を端末と誤認して入力待ちになった | Windows では `GetConsoleMode` が成功する場合だけ端末とみなす |

既存の単独要求の扱いを全面的に語の照合へ変えると、既存試験38件が失敗した（ほとんどが要求を含まない見本コメント「Example question.」）。要求も懸念も含まない一般的なコメントだけは従来どおり任意の実質的な回答で充足とし、既存試験は変更していない。

## r2 で変更したテスト

既存のテスト（r1 時点の 346 件）は変更していない。r2 の確認は新しい `test_r2.py`（30 件）にある。内訳：I-16 の公開例と、助詞・所有表現・群の順序・観測値の大小を変えた対（10 組×値の2通り）、主語が書かれていない比較の保留と人の読み取り。I-13 の公開例、人による回答文の指定、繰り返しだけの回答、列挙された対象、理由の要求、称賛への謝辞、限定を含むコメント、指摘ごとの結果、報告に査読文を写さないこと。I-14 の公開例、実行記録による解除、手掛かり語のない結果文、文ごとの分類と理由、`claim_screening: all`。独立署名が必須の経路で、3種類の反例に署名用の資料が作られないこと、完全な署名票があっても保留・拒否が解けないこと、証拠と矛盾する比較は人の判断でも署名でも解けないこと、保留は人の記録と署名で解けること、正常例は署名して書き出せること。各試験は判定軸と提出用の書き出し（response.md の有無と本文）の両方を確かめる。


## r3 で変更したテスト

既存のテスト（r2 時点の 376 件）は変更していない。r3 の確認は新しい `test_r3.py`（28件）と `test_release.py`（9件）にある。

- `test_r3.py`：再監査の反例3件（「凌ぐ」の比較、「済んでおります」の完了、「と、」の列挙）と正常の対を、自己確認の経路と独立署名が必要な経路で確認。比較の動詞の変化形、未知の動詞で二つの対象を名指す文の確認待ちと記入の照合、並記された数値の扱い、完了の他の語形、3状態の分割、評価初回で見つかった3件（K07・Q06・Q07）とつなぎ語、承認の失効（査読文・回答・根拠・原稿・規則の版・出典の記録の変更で失効し、他の指摘の変更では失効しない）、手入力の出典の取得経路と検証履歴。各試験は判定軸と提出用の書き出し（response.md の有無と本文）の両方を確かめる。
- `test_release.py`：一覧どおりの ZIP の組み立てと照合、同じ中身で同じバイト列になること、`__pycache__`・pyc・一覧外・欠落・不正な一覧・既存の出力での拒否、この版の一覧の内容、通信遮断が接続と名前解決を止めること、実行手順の環境変数。

陰性対照：`test_r3.py` を r2 のコードに対して実行すると28件中23件が失敗する。

全域分類（未分類の文を既定で確認待ちにする）は、既存試験51件の書き換えが必要になるため r3 では入れていない（R3.md 7章）。

## r3.1（全域分類）で変更したテスト

規則に当たらない回答文を既定で確認待ちにした（全域分類）ため、正常な回答の書き出しを確かめていた試験が失敗した。r3 時点の 413 件のうち 60 件（既存 51 件、r3 新規 9 件）が失敗し、そのうち 58 件を書き換えた。2 件は製品側の修正で、テストを変えずに合格した。期待値を「合格」から「確認待ち」へ置き換えただけの変更はない。書き換えた各試験は、共通手順 `confirmation_gates.gate`（G）で次の4つを確かめてから、元の期待を確かめる。

1. 確認前：指定した文だけが確認待ちで、submission_ready にならず、提出用の書き出しは何も書かない。
2. 不適切な確認6通り（理由なし、種類なし、不明な種類、論文内の位置のない既存記述、中身のない根拠、不明な判断）では解けず、書き出しは何も書かない。
3. 差し戻し（unsupported）で拒否（blocked）になる。
4. 適切な確認（種類と理由を付けた not_a_claim など）の後に、元の試験の期待どおりになる。

書き出しの確認は案件フォルダの写しで行う。案件そのものに残るのは判断の記録（decisions.json）と確認用フォルダ（review/）だけ。

理由の記号：

- A：見本回答（「Example answer.」「Example text.」「Sample A.」）は規則で分類できない文なので確認待ちになる。
- B：正常な回答文そのもの（例：「The file format is CSV.」）が規則で分類できず確認待ちになる。
- C：既定の振り分け方が cues（手掛かり語のある文だけ）から all（規則に当たらない文すべて）に変わったことを確かめる試験。
- G：上の4段階の確認を追加。
- S：独立署名が必須の経路で、確認待ちの文が残る間は署名用の資料を作れない（case_not_ready）ことも確認。

| テスト | r3 の期待 | r3.1 の期待 | 理由 |
|---|---|---|---|
| test_r2.I16Direction.test_public_example_correct_is_exported | 正しい向きの文が意味確認 pass・submission_ready・書き出し | 見本回答「Example answer.」（AC.1）が確認待ちであることを確認（G）。確認後に同じ期待 | A・G |
| test_r2.I13Requests.test_public_example_both_answers_are_exported | 2要求とも回答済みで書き出し | 回答文と見本回答が確認待ち（G、回答文は data_or_material）。確認後に書き出し | A・B・G |
| test_r2.I13Requests.test_a_request_for_a_reason_needs_a_reason | 理由付きの回答で要求 pass・書き出し | 理由付きの回答文と見本回答が確認待ち（G、method）。確認後に書き出し | A・B・G |
| test_r2.I14Sentences.test_normal_sentence_is_exported | 計画の文で完了 pass・書き出し | 見本回答が確認待ち（G）。確認後に書き出し | A・G |
| test_r2.I14Sentences.test_recorded_run_clears_the_hold | 実行記録で完了の保留が解け書き出し | 実行記録の後、見本回答が確認待ち（G）。確認後に書き出し | A・G |
| test_r2.I14Sentences.test_each_sentence_has_a_class_and_a_reason | 6文それぞれ分類と理由があり、すべて書き出し（「We sampled randomly.」は unclassified のまま書き出し） | 各文の分類と理由は同じ。unclassified の文と見本回答が確認待ち（G）、確認後は記録の state が cleared になり書き出し。各文を新しい案件で実行 | A・B・G |
| test_r2.I14Sentences.test_policy_all_still_holds_the_unclassified_rest | claim_screening=all のときだけ確認待ち、理由は policy_all | 既定でも all でも確認待ち。記録は cls=unclassified・reason=no_rule_matched・state=pending、書き出しなし | C |
| test_r2.SignedRoute.test_holds_clear_after_a_person_decides_and_the_reviewer_signs | 要求の判断の後、署名用資料を作り署名して書き出し | 要求の判断の後も署名用資料は作れない（case_not_ready）。3文の確認（G、署名必須の経路）後に資料・署名・書き出し | A・B・G・S |
| test_r2.SignedRoute.test_completion_hold_clears_with_a_run_record_and_a_signature | 実行記録の後、署名して書き出し | 実行記録の後も資料は作れない。見本回答の確認（G）後に署名・書き出し | A・G・S |
| test_r2.SignedRoute.test_normal_answers_are_signed_and_exported | 正常3例が署名待ち→署名→書き出し | 署名待ちの段階で資料は作れない。確認待ちの文（見本回答と、要求の例では回答文）を確認（G）した後に署名・書き出し | A・B・G・S |
| test_r3.C1Comparison.test_normal_pair_is_exported | 「AがBを凌ぐ」が意味確認 pass・書き出し | 見本回答が確認待ち（G）。確認後に同じ期待 | A・G |
| test_r3.C1Comparison.test_kana_and_conjugated_forms | 正しい向きの3文が書き出し | 各組を新しい案件で実行。正しい文は見本回答の確認（G）後に書き出し。誤りの文の拒否は変わらず | A・G |
| test_r3.C2Completion.test_normal_pair_is_exported | 計画の文が書き出し | 見本回答の確認（G）後に書き出し | A・G |
| test_r3.C2Completion.test_recorded_run_clears_the_hold | 実行記録で保留が解け書き出し | 実行記録の後、見本回答の確認（G）後に書き出し | A・G |
| test_r3.C3Requests.test_normal_pair_is_exported | 2項目の回答が書き出し | 回答文と見本回答が確認待ち（G、data_or_material）。確認後に書き出し | A・B・G |
| test_r3.DecisionsLapse.test_each_change_makes_the_decision_lapse | 完了の判断の後に書き出し、各変更で失効 | 完了の判断の後、見本回答の確認（G）を経て書き出し。各変更での失効の期待は同じ | A・G |
| test_r3.DecisionsLapse.test_a_change_to_another_issue_leaves_the_decision | 同上の準備の後、別の指摘の変更で失効しない | 準備に G を追加。期待は同じ | A・G |
| test_r3.EvalRun1Fixes.test_k07_phrasal_completion_is_held | 計画の文が書き出し | 見本回答の確認（G）後に書き出し | A・G |
| test_r3.R3SignedRoute.test_normal_answers_are_signed_and_exported | 正常3例が署名→書き出し | 署名待ちの段階で資料は作れない。確認待ちの文の確認（G）後に署名・書き出し | A・B・G・S |
| test_r1.ReauditCounterexamples.test_i16_correct_direction_is_not_failed | 正しい向きの2文で意味確認 pass | 各文を新しい案件で実行。R1.Q1 に向き・意味の保留がないことを先に確認し、見本回答の確認（G）後に意味確認 pass | A・G |
| test_r1.ClaimScreening.test_unclassified_result_claim_waits_for_a_person | 主張の保留が1件。判断の記入不足では解けず、根拠付きで解け、差し戻しで拒否 | 期待は同じ。保留は AC.1 の見本回答にも付くため、R1.Q1 の保留を指定して取り出す | A |
| test_r1.ClaimScreening.test_plans_and_cited_prior_work_are_not_screened | 計画・先行研究・節の参照・「We sampled randomly.」の5文に主張の保留がない | 4文は同じ期待。「We sampled randomly.」は確認待ちになり、G（method）で確認前・不適切な確認・差し戻し・適切な確認を検証 | B・C・G |
| test_r1.ClaimScreening.test_policy_all_screens_every_unclassified_sentence | 既定では保留なし、all で保留、不正値で拒否 | 既定でも all でも保留。cues では文は保留されないが claim_screening_partial で提出不可。不正値は拒否 | C |
| test_v22_p1a.ComparisonDirection.test_correct_direction_passes | 正しい向きの3文で fail なし・submission_ready | fail なしは同じ。見本回答の確認（G）後に submission_ready | A・G |
| test_v22_p1a.QuantityTargets.test_normal_cases_pass_numbers | 確認待ちは独立署名・鍵の固定・原典照合の3件だけ | 確認前は3件＋R1.Q1 の見本回答（claim_unclassified）。G の後は元の3件だけ | A・G |
| test_v22_p1a.RequestCoverage.test_answered_requests_pass | 回答済みの3例で要求 pass・submission_ready | 要求 pass は同じ。見本回答の確認（G）後に submission_ready（回答文は計画・謝辞・理由付き見送りとして規則で分類され、確認待ちにならないことも G が確認） | A・G |
| test_v22_p1a.RevisionDisplay.test_visible_revision_needs_display_confirmation | PDF で表示を確認できれば submission_ready | PDF での確認は同じ。見本回答の確認（G）後に submission_ready | A・G |
| test_v22_p1a.RevisionDisplay.test_display_confirmed_by_a_person | 表示確認の記入で submission_ready、差し戻しで拒否 | 表示確認の後、見本回答の確認（G）を経て submission_ready。差し戻しの期待は同じ | A・G |
| test_v22_p1a.SignedAttestation（7件：test_packet_never_shows_the_authors_targets、test_correct_attestation_clears_independence、test_incomplete_record_cannot_be_signed、test_reversed_target_is_rejected、test_tampered_record_or_wrong_key、test_change_after_signing_is_outdated、test_changed_mapping_is_outdated） | 準備（setUp）の直後に署名用資料を作れる | 準備で、見本回答が残る間は資料を作れない（case_not_ready）ことを確かめ、G（署名鍵を指定）の後に各試験を元の期待のまま実行 | A・G・S |
| test_v22_p0.NameVariants.test_ambiguous_name_is_held_and_decided_once | prepare の新しい判断欄は名前の保留1件 | 名前の保留1件＋規則で分類できない回答文2件（R1.Q1・AC.1）。2件の指摘先も確認。名前の判断の扱いは同じ | A・B |
| test_v22_p0.Outputs.test_submission_contains_only_the_answer | 初期状態で submission_ready、書き出しは response.md と記録だけ | 見本回答2文の確認（G）後に、同じ期待（作られるファイルの検査は G の後の状態から） | A・G |
| test_v22_p0.Outputs.test_internal_files_never_leak | 内部資料は拒否、草稿と提出用は response.md だけ書き出し | AC.1 の見本回答の確認（G）後に同じ期待 | A・G |
| test_v22_p0.Outputs.test_failure_leaves_no_partial_output | 提出用書き出しの選別段階で中断しても部分出力なし | 書き出しが選別段階に届くよう、先に見本回答2文の確認（G）。期待は同じ | A・G |
| test_v22_p0.Outputs.test_cli_contract | 初期状態の check --strict が終了コード0 | 初期状態では3（確認待ち）になることを確認し、G の後に0。以降の期待は同じ | A・G |
| test_v22_p0.Rules.test_legacy_signature_and_exports_are_history_only | 自己確認では旧署名があっても submission_ready | 見本回答2文の確認（G）後に同じ期待 | A・G |
| test_v22_p0.Rules.test_quantities_need_confirmation | 数量の3文は保留、節の参照は submission_ready | 数量の保留は同じ。節の参照は AC.1 の見本回答の確認（G）後に submission_ready | A・G |
| test_v22_p0.Rules.test_completion_claims_need_evidence | 完了の3文は保留、計画の文は submission_ready | 完了の保留は同じ。計画の文は AC.1 の見本回答の確認（G）後に submission_ready | A・G |
| test_v22_p2.ChangedItems.test_wrong_old_quote_is_not_carried | 回答の変更後、次の確認項目はすべて「変更後に再確認」 | 次の確認項目のうち要求の項目がすべて「変更後に再確認」（規則で分類できない文の項目も並ぶため）。最後に回答文（existing_content、Section 6）と見本回答の G を追加 | A・B・G |
| test_v22_p2.EvidenceReuse.test_one_answer_sentence_serves_two_requests_each_decided_once | 次の確認項目は要求2件、下書きの再提示1件、両方の判断で要求 pass | 要求の項目を指定して取り出す。期待は同じ。最後に回答文（existing_content、Section 5）と見本回答の G を経て submission_ready | A・B・G |
| test_v22_p2.EvidenceReuse.test_person_typed_fields_are_never_replaced | 人が書いた欄は prepare で上書きされない | 要求の項目を指定して取り出す。G で他の判断を記録した後も、人が書いた欄が残ることを追加で確認 | A・G |
| test_v22_e2e.LocalResultFlow.test_observation_table_to_replayed_result | 観測表から作った結果で正しい向きの文が submission_ready | AC.1 の見本回答の確認（G、再現用の対応表を指定）後に同じ期待。逆向きの拒否は同じ | A・G |
| test_final.FinalTests.test_raw_coverage_and_offsets | 初期状態でエラーなし | 見本回答2文の確認（G）後にエラーなし。以降は同じ | A・G |
| test_final.FinalTests.test_old_case_is_not_strict | 入力の欠落2件だけが確認待ち | 先に見本回答2文の確認（G）。期待は同じ | A・G |
| test_final.FinalTests.test_no_revision_evidence_no_completion | 完了の24文は保留、計画の文はエラーなし | 保留は同じ。計画の文は AC.1 の見本回答の確認（G）後にエラーなし | A・G |
| test_final.FinalTests.test_revision_and_review_are_bound_to_inputs | PDF での表示確認後にエラーなし・submission_ready | PDF での確認の後、AC.1 の見本回答の確認（G）を経て同じ期待。以降は同じ | A・G |
| test_final.FinalTests.test_three_requests_need_three_answers | 3要求に3回答でエラーなし | 3つの回答文と見本回答が確認待ち（G）。確認後にエラーなし。以降は同じ | A・B・G |
| test_final.FinalTests.test_unsupported_completed_claim_variants | 完了の7文は保留、計画の文はエラーなし | 保留は同じ。計画の文は G の後にエラーなし | A・G |
| test_final.FinalTests.test_offline_search_metadata_to_clean_response | 確認待ちは原典照合・鍵の固定・独立署名の3件 | 確認前は R1.Q1 の見本回答も確認待ち。G の後は元の3件。以降は同じ | A・G |
| test_audit.Audit.test_limitations | 限界を認める文でエラーなし | 確認前は claim_unclassified だけ。G（scope_or_limitation）の後にエラーなし | B・G |
| test_privacy.PrivacyWorkflow.test_anonymous_link_and_registered_name_in_response | 匿名化サービスを許可するとエラーなし | 許可後のエラーは claim_unclassified だけ。リンクの文の G（data_or_material）の後にエラーなし。登録名の検出の期待は同じ | B・G |
| test_recheck.AuditBoundaries.test_output_counts_match_selected_policy | 数え方の設定で語数・文字数が変わりエラーなし | 語数・文字数の期待は同じ。エラーは claim_unclassified だけになり、G の後にエラーなし | A・G |
| test_recheck.AuditBoundaries.test_local_inference_cannot_be_reversed_in_next_paragraph | 記述的な文は再現要求だけが残る | 確認前は claim_unclassified と再現要求。G（method）の後は再現要求だけ | B・G |

テストを変えずに合格した2件：

- test_v22_p0.NameVariants.test_counterexamples_block、test_review.ReviewTests.test_screening：全域分類を入れた直後に失敗したが、原因は製品側（確認待ちの案内文に回答の文を最大40字写しており、登録名が報告に出た）。案内文を位置の表示に改め、テストは変更せずに合格。

新規：`test_r31.py`（16件）。全域分類の記録・1文ごとの判断・文の変更での失効・案内文に文を写さないこと・cues では提出不可、結果の語を含む文は「主張でない」で片付けられないこと、明白な矛盾（逆向きの比較、読み取りが値と逆、数値の食い違い）が他の判断・架空の判断・署名で解けないこと（自己確認と独立署名の両方）、不適切な判断では署名用資料が作れないこと、検査漏れの検出（固定の乱数種で作った60通りの回答と、コーパスの全文）と、その検出器が漏れを見つけられること（陰性対照）。

陰性対照：`test_r31.py` を r3 のコードに対して実行すると16件中11件が失敗する。合格する5件は、r3 でも成り立っていた矛盾の拒否4件と、検出器そのものの確認1件。
