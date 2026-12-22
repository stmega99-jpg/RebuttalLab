# P0b 影響測定: builder の英文解析を助言専用にした場合の影響

> 訂正（補足測定）: §1 所見 2、§6.2、D-044 の「構造的な `scope_mismatch`」は誤りで、実際は英文由来の `request_fit` の拒否だった。数値は変わらない。`DEMOTION-PROBE-SUPPLEMENT.md` §2 を参照。

- 製品コードの基準: `3336bbc40e1c17a8311598ad22426a64219aa220`
- P0a の目録: `d8b64649b93c0290fb89c3ca5f48eedd781f7f82`
- 測定の範囲: 製品リポジトリの**外**に作った使い捨てのコピーだけ。製品のコード、既存のテスト、期待値、`main`、`r5-builder`、`claims.py`、`assertion.py` は変更していない。
- 結果は `demotion-results.json`（実行 ID ごと）と `test-inventory.json`（各テストの `p0b`）にある。この文書は、条件、方法、結果の要約、所見、未測定項目である。

## 1. 最優先の所見

**危険な反例が、新たに提出可能になった例は、測定できた範囲では 0 件だった。**

- 拒否から生成へ変わった呼び出し（E1: 492、E2: 136、E3: 629）のうち、提出可（`review.check` の判定が `submission_ready`）になったものは 0 件。署名に関する理由以外の停止理由がなくなったもの（署名のみ残り）も 0 件。
- 生成が成立していた呼び出しで、新たに提出可、または署名のみ残りになったものも 0 件。逆に、提出可・署名のみ残りだった呼び出しが、確認待ちに変わったものも 0 件（正常な例の過剰な確認待ちは、測定の範囲では起きていない）。
- ただし、測定は `builder.render` を通る呼び出しの直後の状態に限る。署名つきの提出は、この環境に `cryptography` がなく測れていない（署名のみ残りで代替）。未測定の項目は 8 節にある。

そのほかの主な所見（詳細は 6 節）:

1. 助言フラグ（`generated_source_text_advisory`、`generated_request_fit_conflict`）は、確認待ちとして残るが、**現行の仕組みには解消の経路がない**。承認の仕組み（T）が未実装のため、この実験では確認待ちが恒久的に残る（新規テスト D-042）。
2. 英文由来の拒否を外すと、その背後にあった**構造的な拒否が現れた**例が 1 件ある（`scope_mismatch`）。構造的な拒否は維持された（D-044）。
3. 旧実装が「人の確認を待つ」意図で書いていた経路（曖昧な split）は、実際には生成の拒否になっていた。助言化で意図に近づく（C-L4）。
4. P0a の静的分類と実測の差: 静的に A としたもののうち 8 件が、実測で C だった（静的な検出が、補助関数を経由する呼び出しを見逃した）。

## 2. 実験条件

| 実験 | 内容 | 変更したファイル |
|---|---|---|
| **E0** | 現行の無変更版（基準コミットのツリーと完全に一致することを確認） | なし |
| **E1** | 文献の英文解析だけを助言化 | `builder.py`、`verdict.py` |
| **E2** | 査読要求の英文解析だけを助言化 | `builder.py`、`verdict.py` |
| **E3** | E1 と E2 の両方 | `builder.py`、`verdict.py` |

どの実験でも、`claims.py`、`assertion.py`、`review.py` は E0 と同一（ファイルの比較で確認）。

### 助言化の定義

英文解析の判定だけを理由とする**生成の拒否**を、**確認待ち**に移す。

**助言化したもの**

| 実験 | 場所 | 旧（拒否・降格） | 新（助言） |
|---|---|---|---|
| E1 | `resolve`（出典記録）: `quote_confirms` が偽 | 機械確認済みにならず、`primary_verified` から降格し、`source_not_primary_verified` で拒否 | 記録に `quote_not_a_plain_measurement` を残す |
| E1 | `resolve`: `quote_verdict` が `contradictory` | `source_condition_mismatch` で拒否 | `split_contradictory` を残す |
| E1 | `resolve`: `quote_verdict` が `ambiguous` / `unlocated` | 降格し、`source_not_primary_verified` で拒否 | `split_ambiguous` / `split_unlocated` を残す |
| E1 | `resolve`: `source_conflict_detail`（finding と passage の英文の競合） | 降格し、`source_not_primary_verified` で拒否 | `source_conflict_<種類>` を残す |
| E2 | `request_fit`: 値が、英文から読んだ要求の条件を満たさない | `scope_mismatch` で拒否 | `request_fit.conflict` に残す |
| E2 | `request_fit`: 禁止された条件を、値がすべて満たす | `scope_mismatch` で拒否 | 同上 |

助言が付いた主張は、生成が成立し、次の確認待ちコードが付く（`verdict.TABLE` に追加。どちらも REVIEW）。

- `generated_source_text_advisory`（provenance）: E1
- `generated_request_fit_conflict`（completion）: E2

**維持したもの**（変更していない）

- 構造的な矛盾、ダイジェストの不一致、根拠の欠落、登録の不整合、統計計算の不一致、必須確認の欠落による拒否。具体的には次の通り。
  - 確認項目の対象、指標、値、位置、条件が、行と一致しないこと。確認項目がないこと。引用が finding に含まれないこと（`structural` が空のときだけ、`primary_verified` から降格）。
  - 値が出典の本文にないこと（`value_not_in_source`）。位置の書式、検索の記録、結果表、計画、統計の再計算、重複 ID、主張の `scope` と値の条件の構造的な不一致（`_scope_check`）。
  - 査読要求の本文の画面検査（`request_text_failed_screening`、`request_text_has_number`）。
- `review.py` の数値の読み取り（`quantity_not_in_finding` など）。
- `free_text_conflicts`（builder の自由記述との矛盾検出）。変更していない。

**英文解析の失敗を成功に置き換えたり、常に真を返したりはしていない。** 解析器は従来どおり実行され、疑いを出した場合だけ記録に残す。助言の種類と件数が測定結果に出ている（E1: `source_conflict_*` 450 件、`quote_not_a_plain_measurement` 110 件、`split_*` 202 件。E2: metric 39、split 61、dataset 39 件）。

### 変更箇所（E3 と E0 の差分）

E1 は `resolve` と `t_literature_value` の変更、`verdict.py` の `generated_source_text_advisory` だけ。E2 は `request_fit` の変更、`verdict.py` の `generated_request_fit_conflict` だけ。E3 は両方。

```diff
--- E0/builder.py
+++ E3/builder.py
@@ -2532,36 +2532,48 @@
             # B-10/B-14: the evaluation split is read from the sentence that states the confirmed
             # value, never from words elsewhere in the source (see quote_verdict).
             match, verdicts = [], []
+            structural, advisory, doubts = [], [], []   # PROBE: what the structure confirms, and what only the English reading doubts
             for c in confirmations:
                 if not (isinstance(c, dict) and c.get("entity") == row["entity"] and c.get("metric") == row["metric"]
                         and c.get("value") == row["value"] and c.get("locator") == locator
                         and isinstance(c.get("quote"), str)
                         and all(c.get(k) == row["conditions"].get(k) for k in CONDITION_KEYS)
-                        and c["quote"] in finding and quote_confirms(c["quote"], row)):
+                        and c["quote"] in finding):
+                    continue
+                structural.append(c)
+                if not quote_confirms(c["quote"], row):
+                    doubts.append("quote_not_a_plain_measurement")
                     continue
                 # B-14: the split is read from the sentence that states the value, wherever the
                 # quotation begins and however many sentences it spans.
                 verdict = quote_verdict(c["quote"], source_texts, row)
                 if verdict == "contradictory":
-                    raise Refusal("source_condition_mismatch")
+                    doubts.append("split_contradictory")
+                    continue
                 if verdict in ("ambiguous", "unlocated"):
+                    doubts.append("split_" + verdict)
                     continue                       # not machine-confirmed: waits for a person
                 match.append(c)
                 verdicts.append(verdict)
+            if not match:
+                advisory.extend(doubts)              # PROBE: a doubt counts only when no confirmation of the value stands
             named = [("finding", finding)] + [(f"passage {i + 1}", p) for i, p in enumerate(passages)]
             conflict_detail = source_conflict_detail(named, row)
             conflict = None if conflict_detail is None else (
                 f"{conflict_detail['where']}: {CONFLICT_REASONS[conflict_detail['kind']]}")
             if conflict:
+                advisory.append("source_conflict_" + conflict_detail["kind"])
                 match, verdicts = [], []
             stated = bool(verdicts) and all(v == "consistent" for v in verdicts)
-            if verification == "primary_verified" and not match:
-                verification = "metadata_matched"   # not confirmed value by value: not a verified claim
+            if verification == "primary_verified" and not structural:
+                verification = "metadata_matched"   # PROBE: only a missing structural confirmation demotes it
             values.append(dict(row, locator=locator, confirmed=dict(
-                machine=["value", "unit", "metric word next to the value"] + (["split"] if stated and match else []),
-                person=["entity", "dataset", "location"] + ([] if stated and match else ["split"]) + ["setting"],
+                machine=([] if advisory else ["value", "unit", "metric word next to the value"]) + (["split"] if stated and match else []),
+                person=["entity", "dataset", "location"] + ([] if stated and match else ["split"]) + ["setting"]
+                       + (["value, unit, metric word next to the value"] if advisory else []),
                 confirmed_from="finding", read_for_conflicts=["finding"] + [f"passage {i + 1}" for i in range(len(passages))],
-                conflict=conflict, conflict_detail=conflict_detail)))
+                conflict=conflict, conflict_detail=conflict_detail,
+                **({"advisory": sorted(set(advisory))} if advisory else {}))))
         out["values"] = values
@@ -2991,7 +3003,8 @@
         text += (f" The authors judged {', '.join(name(c) for c in contradicting)} to report a contradicting result.")
     notes = (["challenge_candidates_unreviewed"] if unreviewed or unlisted or inconsistent else []) + \
             (["contradicting_source_recorded"] if contradicting else []) + \
-            (["challenge_version_conflict"] if versioned else [])
+            (["challenge_version_conflict"] if versioned else []) + \
+            (["source_text_advisory"] if (v.get("confirmed") or {}).get("advisory") else [])
     if any(s["outcome"] == "partial" for s in support + challenge):
         text += " The recorded searches returned partial result lists and are not exhaustive."
@@ -3401,6 +3414,7 @@
     unreadable = set(requested.get("unreadable", ()))
     forbidden = requested.get("forbidden", [])
     partial = set()
+    conflict = set()                                # PROBE: aspects whose English-derived condition the values contradict
 
     def have(n, aspect):
@@ -3410,8 +3424,9 @@
             continue                                # the reach of the negation is unclear: a person decides
         for n in numbers:
             hits = [have(n, aspect) in values for aspect, values in group.items()]
-            _require(not all(hits), "scope_mismatch")
-            if any(hits):
+            if all(hits):
+                conflict |= set(group)              # PROBE: was _require(not all(hits), "scope_mismatch")
+            elif any(hits):
                 partial |= set(group)
     for aspect in ASPECTS:
         wanted = set(requested[aspect])
@@ -3422,16 +3437,21 @@
         if aspect in unreadable or aspect in partial:
             fit["unreadable"].append(aspect)
             continue
+        if aspect in conflict:
+            fit.setdefault("conflict", []).append(aspect)
+            continue
         if not wanted:
             fit["not_requested"].append(aspect)
         else:
-            for n in numbers:
-                got = have(n, aspect)
-                _require(got is not None and got in wanted, "scope_mismatch")
+            if any(have(n, aspect) is None or have(n, aspect) not in wanted for n in numbers):
+                fit.setdefault("conflict", []).append(aspect)     # PROBE: was _require(..., "scope_mismatch")
+                continue
             (fit["matched"] if len(wanted) == 1 else fit["person"]).append(aspect)
         if any(aspect in f for f in forbidden):
             fit["avoided"].append(aspect)
     fit["notes"] = ["request_fit_unconfirmed"] if (fit["person"] or fit["unreadable"]) and numbers else []
+    if fit.get("conflict"):
+        fit["notes"] = fit["notes"] + ["request_fit_conflict"]
     return fit
--- E0/verdict.py
+++ E3/verdict.py
@@ -62,7 +62,9 @@
     "generated_challenge_version_conflict": ("provenance", REVIEW),
+    "generated_source_text_advisory": ("provenance", REVIEW),
     "generated_request_fit_unconfirmed": ("completion", REVIEW),
+    "generated_request_fit_conflict": ("completion", REVIEW),
     "revision_not_rendered": ("completion", FAIL), "revision_render_unverified": ("completion", REVIEW),
```

（差分は、読みやすさのために、文脈の行の一部と、日時の記載を省いている。）

変更後のファイルの SHA-256 は `demotion-results.json` の `experiments` にある。

## 3. 再現条件

1. 基準コミットのツリーを、製品リポジトリの外に取り出す: `git archive 3336bbc40e1c17a8311598ad22426a64219aa220` の出力を、4 つの空のフォルダ（E0〜E3）に展開する。E0 は、取り出したツリーと完全に一致する（`diff -r` で確認）。
2. E1〜E3 のフォルダの `builder.py` と `verdict.py` に、上の差分のうち該当する部分（E1: `resolve` と `t_literature_value` と `generated_source_text_advisory`、E2: `request_fit` と `generated_request_fit_conflict`、E3: 両方）を適用する。
3. 各フォルダで、全テストを `unittest` の探索で 1 回ずつ実行する。環境は `run_tests.py` と同じ（`netguard` によるネットワーク遮断、プロキシは閉じたポート、バイトコードを書かない）。
4. 実行は、テストと期待値を変更せず、観測だけを行う包みを付けた独立のスクリプトで行った（下の 4 節）。このスクリプトと、結果の集計のスクリプトは、許可された変更の範囲（`p0/` の文書と測定結果）に合わせて、コミットに含めていない。観測点と集計の規則は、この文書に記載している。
5. **決定性**: E0 を 2 回実行し、882 件の結果、`render` の呼び出しの詳細、メッセージが完全に一致した（差 0 件）。
6. 実行時間（この環境、4 実験を並行）: 約 112〜118 秒。

## 4. 測定方法

観測の包みを、次の 3 か所に付けた。製品の挙動は変えない。

| 観測点 | 記録するもの |
|---|---|
| `builder.render`（呼び出しごと） | 生成された主張の数、拒否の理由、**直後の** `review.check` の結果（判定、署名のみ残りか、FAIL と REVIEW のコード）、記録に残った助言の種類 |
| `review.check`（テスト自身の呼び出し） | 判定、コード |
| `confirmation_gates.outcome` | テスト自身の提出の可否（提出可か） |

- **呼び出しの対応づけ**: E0 と各実験の `render` の呼び出しを、`subTest` のラベルと、その中での出現順で対応づけた。サブテストの一部で例外が出て、後続の呼び出しが実行されない場合は、対応する呼び出しがなく、未測定として数える。
- **提出可の判定**: 直後の `review.check` の判定が `submission_ready`（提出可）。署名のみ残り: `fail` がなく、署名に関する理由（`independent_signature_required`、`reviewer_key_pin_required`、`legacy_attestation_ignored`、`*:primary_source_review_required`、`*:completion_manual_basis`）以外の `review_required` がない状態。これは、`attestation.packet22` が確認パケットを作る条件と同じ除外の規則。
- 測定できない項目は、推定で補わず、未測定として理由を記録した（8 節、`demotion-results.json` の各テストの `not_measured_reason`）。

## 5. 環境制約

- この環境: Linux、Python 3.11、PyPI に接続できない。
- **依存不足でモジュールを import できない 4 つ**（`test_cluster_audit`、`test_lab`、`test_study`、`test_v22_p1c`。`pyarrow` が未導入。計 57 件）は、実行できていない。すべての実験で `not_measured`。
- **E0（無変更）の時点で、失敗・エラーが 84 件**（`test_builder` 以外）。メッセージから、依存の未導入が原因のもの: `cryptography` 37、`regex` 22、SciPy 14（エラー）+ 1（失敗）、PyMuPDF 4、reportlab 3。ほか 3 件（`test_metadata_check` の 2 件、`test_v22_p0` の 1 件）は、原因が未確認（依存不足の可能性）。これらは製品の失敗ではなく、環境による。助言化の影響は判定できない。
- skip は 3 件（`defusedxml`、SciPy、PyMuPDF の未導入）。
- **署名つきの提出**: `cryptography` が未導入のため、実際の署名と提出は測れない。署名のみ残りを代替の指標とした。
- Windows は測っていない。

## 6. 結果

### 6.1 合否（実行 ID 939 件）

| 実験 | 合格 | 失敗 | エラー | skip | 未測定 |
|---|---|---|---|---|---|
| E0 | 795 | 3 | 81 | 3 | 57 |
| E1 | 734 | 59 | 86 | 3 | 57 |
| E2 | 783 | 8 | 88 | 3 | 57 |
| E3 | 722 | 64 | 93 | 3 | 57 |

- E0 の失敗・エラー（84 件）は環境による（5 節）。
- E0 に対して結果が変わったテストは、すべて `test_builder` のもの。E1: 61 件（失敗 +56、エラー +5）、E2: 12 件（失敗 +5、エラー +7）、E3: 73 件（失敗 +61、エラー +12）。**`test_builder` 以外では変化 0 件。**
- E3 で変わったテストは、E1 の 61 件と E2 の 12 件の和集合に完全に一致し（重なり 0 件、E3 だけで変わったもの 0 件）、2 つの助言化の間に結果上の相互作用はない。
- サブテストの失敗数: E0 8、E1 478、E2 141、E3 611（総数は約 4,960）。
- 失敗の形（変わったテストの最初のメッセージ）: 「生成されないことの期待（`rendered == []`）が崩れた」E1 54・E2 5・E3 60、「`refusals[0]` が存在しない（IndexError）」E1 5・E2 7・E3 12、「生成が成立しない（`rendered == ["C1"]` が偽）はずという期待が崩れた」E1 1・E3 1、その他 1（E1 のみ。拒否の理由の集合の期待が崩れた）。

### 6.2 生成と提出の遷移（対応づけられた `render` の呼び出し）

| 項目 | E1 | E2 | E3 |
|---|---|---|---|
| 対応づけた呼び出し | 1,445 | 1,413 | 1,386 |
| 拒否 → 生成 | **492** | **136** | **629** |
| 生成 → 拒否 | 0 | 0 | 0 |
| 生成のまま、新たに提出可 | 0 | 0 | 0 |
| 生成のまま、新たに署名のみ残り | 0 | 0 | 0 |
| 拒否 → 生成 のうち、判定が提出可 | **0** | **0** | **0** |
| 同、署名のみ残り | **0** | **0** | **0** |
| 同、判定が確認待ち（`draft_only`） | 444 | 136 | 581 |
| 同、判定が停止（`blocked`） | 48 | 0 | 48 |
| 同、助言の確認待ちコードが付いた | 491 | 136 | 627 |
| 拒否のまま（理由が変わったものを含む） | 269（変化 1） | 617 | 120 |
| E0 の呼び出しのうち、実験で到達しなかったもの（未測定） | 27 | 59 | 86 |

- **生成の拒否から変わった呼び出しの E0 での理由**: E1: `source_not_primary_verified` 456、`source_condition_mismatch` 36。E2: `scope_mismatch` 136。（理由は呼び出しごとに 1 つ以上。）
- 判定が `blocked` の 48 件は、`S1:quantity_not_in_finding`（`review.py` の数値の読み取り）で停止した。これは助言化の対象外の経路が、生成後も止めた。
- 助言の確認待ちコードが付かなかった 1〜2 件は、生成された段落が回答と一致せず（`generated_text_edited`）、別の確認待ちで止まったもの。
- **既存の停止理由**: 英文由来の拒否の理由は、設計どおり消えた。ほかの拒否理由は維持された（E1/E3 で残った `source_not_primary_verified` は 14 件）。拒否から生成へ変わった呼び出しで E0 にあった確認待ちコードのうち消えたのは `request_courtesy_only` と `citation_mismatch` だけで、これは「回答の段落がない」ことによるコードが、段落の生成によって解消したもの（助言化による緩和ではない）。新たに現れたコードは、助言の確認待ちコードと、`generated_text_edited` のみ。
- **維持された拒否理由（E3、呼び出し数）**: `scope_mismatch` 1（構造検査）、`no_registered_run` 6、`value_not_in_source` 5、`inference_mismatch` 30、`inference_design_conflict` 9、`search_record_mismatch` 9、`challenge_review_unmatched` 5、`inference_observation_conflict` 8、`invalid_results_file` 4、`invalid_slot` 4、`inference_design_unknown` 4 ほか（全体は `demotion-results.json`）。
- **拒否の理由が変わった呼び出し**: 1 件（E1）。`AuditB5to7.test_b7_a_partial_number_or_another_metric_is_not_confirmed`: 英文由来の `source_not_primary_verified` が外れて、その背後にあった構造的な `scope_mismatch`（主張の `scope` と値の条件の不一致）が現れ、拒否は維持された。

### 6.3 助言の種類

- E1: `source_conflict_competing` 223、`source_conflict_withdrawn` 87、`source_conflict_qualified` 77、`source_conflict_corrected` 26、`source_conflict_unreadable` 24、`source_conflict_about_value` 13、`quote_not_a_plain_measurement` 110、`split_unlocated` 161、`split_contradictory` 36、`split_ambiguous` 5。
- E2: `split` 61、`metric` 39、`dataset` 39。

## 7. 分類の再評価

実測で確定できるのは A（現行期待を維持）だけである。B（構造化入力の追加で維持）は、この実験が構造化入力を追加していないため判定できず、実測で期待が崩れたものは、**暫定の C**とし、B との区別は**未確定**とした。

| 分類（`p0b`） | 件数 | 状態 |
|---|---|---|
| A（実測: E0〜E3 で合格） | 722 | `measured` |
| A（暫定: E0 で失敗。環境） | 84 | `provisional_environment_failure_at_E0` |
| A（暫定: skip） | 3 | `provisional_skipped` |
| A（暫定: この環境で import できない） | 57 | `provisional_not_measured` |
| C（暫定: 実測で期待が崩れた。B との区別は未確定） | 73 | `provisional` |

P0a の静的分類との対応（`test_builder` のみ）:

| P0a → P0b | 件数 | 説明 |
|---|---|---|
| A → A | 253 | |
| B → A | 40 | 静的には B（正常対照）だが、追加なしで期待が維持された。epoch 3 の承認要件の追加による影響は未測定 |
| B → C | 5 | 実測で期待が崩れた |
| C → C | 60 | 静的な C が、実測で確認された |
| C → A | 6 | 静的な C だが、実測では衝突しなかった（主に構造的な拒否理由） |
| A → C | 8 | 静的な検出が見逃した（補助関数を経由する呼び出し）。実測で衝突 |

- C のうち、**拒否から生成へ変わる呼び出しを持つテストは、すべて期待が崩れた**（拒否から生成へ変わりながら合格したテストは 0 件）。逆に、A（実測）のテストには、生成の可否が変わった呼び出しがない。
- 既存テストの修正や緩和は行っていない。

### C の系統（旧保証、新保証、変更理由、代替の否定対照）

テストごとの記録は、`test-inventory.json` の各テストの `p0b.c_record` にある。系統のテスト数は重複する（1 つのテストが複数の系統に属する）。

| 系統 | テスト数 | 旧保証 | 新保証（実測） | 変更理由 | 代替の否定対照 |
|---|---|---|---|---|---|
| **C-L1** 出典の英文の競合 | 50 | 出典の本文に、値を取り下げる・訂正する・競合する英文があれば、生成を拒否（`source_not_primary_verified`） | 生成され、`source_conflict_<種類>` が記録に残り、`generated_source_text_advisory` で確認待ち。提出可・署名のみ残りは 0 件 | 英文の語の読みだけを理由に、拒否を確定しない | 構造的な拒否理由の維持（実測）、`quantity_not_in_finding` による停止 48 件（実測）、構造化した出典記録の矛盾は block（D-043） |
| **C-L2** 引用が平文の測定でない | 24 | `quote_confirms` が偽なら、機械確認済みにならず拒否 | `quote_not_a_plain_measurement` を残して確認待ち | 同上 | 確認項目と行の不一致、引用が finding にない場合は降格のまま（実測の維持）。位置と値の構造化入力の不一致は block（D-043） |
| **C-L3** split が矛盾 | 7 | 引用文の split が矛盾すると読めたら `source_condition_mismatch` で拒否 | `split_contradictory` を残して確認待ち | 同上 | 主張の `scope` と値の条件の不一致（`scope_mismatch`）は維持。構造化した条件の組の矛盾は block（D-043） |
| **C-L4** split が曖昧・位置不明 | 41 | 曖昧または位置不明は、「人の確認を待つ」意図でありながら、実装では拒否（`source_not_primary_verified`） | `split_ambiguous` / `split_unlocated` を残して確認待ち | 旧実装の意図（確認待ち）に近づく | 構造的な拒否は維持。抜粋の位置を持つ構造化入力で、位置が見つからなければ block（D-043） |
| **C-R1** 要求と値の条件の矛盾 | 13 | 査読要求の英文から読んだ条件を値が満たさなければ `scope_mismatch` で拒否 | `request_fit.conflict` を残し、`generated_request_fit_conflict` で確認待ち。提出可は 0 件 | 査読要求の適合を、英文の読みだけで確定しない | 主張の `scope` と値の条件の構造的な不一致は維持（E2 で 1 件）、`unreadable` は従来の `generated_request_fit_unconfirmed`、構造化した `request_items` の矛盾は block（D-043、P4 以降） |
| **C-X** 他の理由 | 0 | — | — | — | — |

## 8. 未測定項目

| 項目 | 理由 | 件数 |
|---|---|---|
| 依存不足で import できない 4 モジュール | `pyarrow` が未導入 | 57 件 |
| E0 で失敗・エラーのテストへの助言化の影響 | 依存の未導入など（5 節）。E1〜E3 でも同じ失敗 | 84 件 |
| skip のテスト | 依存の未導入 | 3 件 |
| E0 の `render` の呼び出しのうち、実験で到達しなかったもの | テストが非サブテストの例外で中断（`refusals[0]` の IndexError など） | E1: 27、E2: 59、E3: 86 件 |
| `builder.render` を通らない経路の提出可否 | 観測点は `render` の直後だけ（`builder.generate`、`validate` の直接呼び出し、関数の直接検査は対象外） | 該当テストすべて |
| 署名つきの提出 | `cryptography` 未導入。署名のみ残りで代替 | — |
| B の確認（構造化入力、epoch 3 の承認） | 新しい 7 要素モデルは未実装で、実験に含めていない | — |
| `free_text_conflicts`、`review` の数値の読み取り | 実験で変更していない | — |
| Windows | この環境は Linux | — |

## 9. D（将来必要な新規テスト）の更新

P0a の D（41 件）に、次の 4 件を追加した（`test-inventory.json` の `new_tests_needed`）。いずれも未作成。

- D-042: 助言フラグの確認待ちを解消する承認の経路（今回の実験には解消の経路がない）
- D-043: 助言化で拒否から生成へ移った各系統の、構造化入力による否定対照
- D-044: 英文由来の拒否を外したときに現れる構造的な拒否の維持
- D-045: 助言フラグに対応する理由コードの、分類表（`verdict`）との整合

## 10. 位置づけ

この測定は、P1 の設計の入力であり、P1 の実装ではない。新しい 7 要素モデルは実装していない。助言化の実験は製品に入れない。
