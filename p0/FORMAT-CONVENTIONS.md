# 現行の形式規約（ID、ダイジェスト、JSON 正規化、丸め、署名対象バイト列）

基準コミット: `3336bbc40e1c17a8311598ad22426a64219aa220`

この文書は、現行実装の規約を**読み取って記録**したものです。**現行実装は変更していません。** 規約を統一するかどうかは、P0b 以降の別の判断です。行番号は基準コミットのものです。

実測した項目は「実測」と明記します。それ以外は、コードの読み取りによる記述で、実行して確かめたものではありません。

---

## 1. ダイジェスト（種類ごとの規約）

現行のダイジェストは、**1 つの規約に統一されていません**。同じ JSON オブジェクトでも、関数によって異なるダイジェストになります。評価器や新しい署名形式は、ダイジェストの種類ごとに規則を明示する必要があります。

| 記号 | 関数（場所） | 入力 → バイト列 | ハッシュ | 主な用途 |
|---|---|---|---|---|
| **D1** | `builder.canonical` / `builder.digest`（builder.py:58〜63） | オブジェクト → `json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)` を UTF-8 に。`bytes` は変換せずそのまま | SHA-256（16 進、小文字） | 生成記録（`text_sha256`、`claim_sha256`、`template_sha256`＝`[ID, 関数のソース]` のダイジェスト）、根拠の `sha256`（`resolve`） |
| **D2** | `execution_record.canonical` / `digest`（execution_record.py:61〜68）、`_seal`（125） | `canonical` は D1 と同じ形式（`allow_nan=False`）。`digest(data)` は**バイト列のみ**。`_seal(entry)` は `record_sha256` を除いた記録の `digest(canonical(...))` | SHA-256 | 実行記録の封印（`record_sha256`） |
| **D2f** | `execution_record.hash_file`（100〜122） | ファイルの**生のバイト列**を 1 MiB ずつ読む。リンク、案件外、`MAX_BYTES`（200,000,000）超は拒否 | SHA-256 + サイズ | 結果ファイルなどの登録（`builder._file_sha`、builder.py:66、が使う） |
| **D3** | `ledger.digest`（ledger.py:73〜76）、`ledger.candidate_id`（79） | `json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))` を UTF-8 に。**`allow_nan` の指定なし**（D1、D2 と違い NaN を拒否しない） | SHA-256 | 判定の候補 ID と文脈ダイジェスト、`claim_id`（review.py:898）、`mapping_sha256`（review.py:1669、1699） |
| **D4** | `scholar.digest`（scholar.py:26〜27） | `json.dumps(obj, sort_keys=True, allow_nan=False)`。**区切りと `ensure_ascii` は既定**（`", "`、`": "`、ASCII エスケープ） | SHA-256 | 検索のキャッシュ鍵（`[ENDPOINT, 本体]`）、キャッシュ記録の照合（`builder.resolve` の検索リンク） |
| **D5** | `review.digest`（review.py:138） | **バイト列のみ**。用途では、テキストを `read()` で読んで `.encode()` した値を渡す（下の 2 を参照） | SHA-256 | テキストファイルの入力ダイジェスト、出典記録（`record_sha256`）、回答の本文（`response_sha256`） |
| **D6** | 評価のスナップショット（review.py:1465〜1469、1620、1621） | `inputs` の辞書（最初の 3 つは `reviews.md`、`response.md`、`evidence.json` の**本文**、他はダイジェスト文字列）を `review.pretty`（`indent=2`、`sort_keys` なし、`ensure_ascii=False`、末尾に改行）にして UTF-8 に | SHA-256 | `snapshot`（署名の `inputs_sha256`）。`response_hash = digest(draft.encode())` |
| **D7** | `attestation._json`（attestation.py:36〜37） | `json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n"`。キー順は挿入順 | （署名の対象のバイト列そのもの） | パケットの `claims.json` など、`attestation.json` の作成。確認資料（`_material`）のダイジェスト |
| **D8** | `metadata_check`（metadata_check.py:338） | 書誌のファイルの生のバイト列 | SHA-256 | `metadata_sha256` |

### 同じオブジェクトで結果が分かれる例

- D1 は `{"a":1}` のように区切りに空白を入れません。D4 は `{"a": 1}` と空白を入れます。同じオブジェクトでも、D1 と D4 のダイジェストは一致しません。
- D3 は `allow_nan` を禁止しないので、`NaN` を含むオブジェクトのダイジェストを作れます。D1、D2、D4 は例外になります。

---

## 2. テキストの読み込みと改行の正規化

- `review.read`（review.py:92〜96）: ファイルの先頭 2 バイトが UTF-16 の BOM（`FF FE` または `FE FF`）なら UTF-16、それ以外は `utf-8-sig`（UTF-8 の BOM を除く）で、`Path.read_text` により読む。`read_text` は**ユニバーサル改行**で、`\r\n` と `\r` を `\n` に変換する。したがって、**テキストファイルのダイジェスト（D5 + `.encode()`）は、生のバイト列ではなく、BOM を除き改行を `\n` にした本文に対するもの**で、Windows の CRLF のファイルでも LF のファイルと同じ値になる。
- 一方、D2f（`hash_file`）と `review.py hash` の通常ファイルは、生のバイト列に対するダイジェスト。`review.py hash` は、`.source.json` で終わるファイルだけ、`read()` した本文を使う（review.py:2407〜2409）。
- 書き出し: `review.save`（review.py:142）は UTF-8、`newline="\n"`、`"x"`（作成のみ、上書きしない）。`review.pretty`（147）は `indent=2`、`ensure_ascii=False`、`sort_keys` なし。`builder._write_json`（builder.py:83）は `sort_keys=True`、`indent=2`、一時ファイルから `os.replace`。

## 3. JSON の読み込みの規約

| 場所 | 規約 |
|---|---|
| `review.parse`（review.py:105〜108）、`review.unique`（99） | 重複キーを `duplicate_json_key` で拒否。トップレベルはオブジェクトのみ |
| `ledger._unique`（ledger.py:83）、`attestation._object`（40）、`metadata_check._unique`（66） | 同様に重複キーを拒否 |
| `builder._read_json`（builder.py:72） | `utf-8-sig` で読む。**重複キーの検査はない**（後の値が勝つ）。リンク、非ファイルは拒否 |
| 署名記録 | `_record22`（attestation.py:382）が、キー集合の**厳密な一致**を要求（`unsupported_record`） |

## 4. ID の規約

| 種類 | 規約 | 場所 |
|---|---|---|
| 判定の候補 ID | `^[A-Z]{1,3}-[0-9a-f]{16}$`。接頭辞 + `-` + D3 ダイジェストの先頭 16 桁（64 ビット） | ledger.py:66、`candidate_id`（79） |
| 接頭辞 | `quantity: Q`、`alias: A`、`request: RQ`、`completion: C`、`render: RD`、`direction: D`、`metadata: MD`、`comparison: CP`、`claim: CL`。名前の保留（種別 `name_hold`）は接頭辞 `N` | review.py:876、`name_candidates`（853） |
| issue ID | `(?:R[1-9]\d*\|AC\|Meta)\.[WQ]?[1-9]\d*`（例: `R1.Q1`、`AC.1`） | review.py:28、manuscript.py:10 |
| 出典 ID | `S[1-9]\d*`（ビルダーは `S\d+`） | review.py:29 |
| 主張 ID、根拠 ID | 自由な文字列（`claims.json`、`evidence.json` の `id`）。一意性は `builder.duplicate_ids`（builder.py:3462）が検査し、重複があれば拒否 | |
| 対象（entity） | `[a-z][a-z0-9_-]{0,31}` | builder.py:105 |
| 条件の値（dataset、split、setting） | `[A-Za-z0-9][A-Za-z0-9._-]{0,63}` | builder.py:106 |
| 出力の名前 | `draft-`、`submission-`、`internal-` + `secrets.token_hex(6)` | review.py:1816〜1818 |
| 案件のフォルダ | `case-` + `tempfile.mkdtemp` による乱数 | review.py:306（`initialize`） |
| **案件 ID（`case_id`）、承認 ID、提出先の識別子** | **現行には存在しない**（新設が必要な項目） | |

## 5. 署名対象のバイト列

- **v2.2**（attestation.py:404〜418 `sign22`、420〜 `evaluate22`）: 署名は `attestation.json` の**ファイルのバイト列そのもの**に対する Ed25519 署名（`key.sign(data)`、`data = _binary(RECORD22)`）。検証は `key.verify(署名, data)` の後に、`_record22` でキー集合を確認する。署名ファイルは `attestation.sig`。
- **署名記録が繰り返す束縛**（`binding`、attestation.py:275〜）: `rules_version`（`verdict.RULES_VERSION`＝`rebuttallab-rules-2.2.0-r4.0`）、`scope`、`inputs_sha256`（＝D6 の `snapshot`）、`candidate_sha256`（＝`response_sha256`）、`outputs`（`["response.md"]`、`OUTPUTS22`、262 行）、`mapping_sha256`（D3）、`verdict_reasons`（`attestation_reasons`）。
- `mapping["generated"]` の各要素のキー: `claim_id`、`issue`、`template`、`text_sha256`、`evidence_sha256s`、`numbers`、`comparison`、`scope`（review.py:1597〜1598）。
- **v2.1**（attestation.py:194 `sign`、214 `verify`）: `independent.json`（`RECORD`）のバイト列に署名し、`independent.sig` に書く。v2.2 では履歴として読み取るだけ（`review.independent`、review.py:825）。
- **鍵**: Ed25519。秘密鍵は PEM（PKCS8、`BestAvailableEncryption`）、公開鍵は PEM（SubjectPublicKeyInfo）。**鍵の指紋** `public_fingerprint`（attestation.py:87）は、公開鍵の生の 32 バイトの SHA-256（16 進）。`policy.json` の `reviewer_key_sha256`、`author_key_sha256` と比較する。
- 提出物（`export --submission`）は `response.md` の 1 ファイル（`SUBMISSION_FILES`、review.py:1799）。署名側の `OUTPUTS22` とは別の定数。

## 6. 丸め規則

- **builder**: `round_fraction`（builder.py:186）は、`Fraction` による**整数演算**での**偶数丸め**（half-even）。小数点以下の位は精度の指数で決まる。`display`（builder.py:2758）、`_shown`（2765）、`significant`（371）、`show_p`（391）、`decimal_text`（386）がこれを使う。
- **実測**（この作業の環境で、実装を変更せずに計算）: 分子 0〜2000、分母 {1, 2, 4, 5, 8, 16, 20, 25, 40, 100, 125, 1000}、精度 {1, 0.1, 0.01, 0.001} の 96,048 件で、`round_fraction` の結果は `Decimal.quantize(..., ROUND_HALF_EVEN)` と**全件一致**（不一致 0 件）。四捨五入（`ROUND_HALF_UP`）では 4,609 件で結果が異なる。この範囲を超えた値、負の値、大きな分子での一致は実測していない。
- **claims.py**: `ROUND_HALF_EVEN` を使う（claims.py:13、275 の `quantize`）。**results.py**: 有効数字 2 桁の割合の表示で `ROUND_HALF_EVEN`（results.py:30〜40）。これらは、builder の `round_fraction` とは別の関数で、用途も異なる（出力の目的が違う）。
- 評価器の丸めの独立照合の対象（P1 の作業）: `round_fraction`、`significant`、`show_p`、`results.py` の割合の表示、`claims.py` の `quantize`。

## 7. 確認していない点・注意

- ダイジェストの統一の是非、移行の影響（既存の署名済みの記録の検証可能性）は、この文書の範囲外（P0b 以降の判断）。
- 上の表の行番号は、基準コミット時点のもの。後のコミットで変わる。
- D6（スナップショット）のキー順は、`inputs` に追加される順序（コードの実行経路）に依存する。経路によって順序が変わる可能性を、網羅的には調べていない。
- Windows と Linux で、`read_text` のユニバーサル改行以外の差（パス区切り、大文字小文字の扱い）が、ダイジェストに及ぼす影響は、この環境では確認していない（大文字小文字の扱いは `execution_record.file_identity` が別に扱う）。
