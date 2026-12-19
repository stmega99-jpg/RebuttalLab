# 独立確認を別の担当者の鍵で検証する

v2.2 では、公開文献を引用する案件、`--require-independent`、方針の `independent_required` のとき、提出可（`submission_ready`）に v2.2 の署名票（`attestation.json` と `attestation.sig`）が必要。確認者の事前登録鍵による Ed25519 署名で、確認者が各数値の対象を自分で選び、その組が提出文と一致することを照合する。v2.1 の判定票（`independent.json`）は履歴として残るだけで、確認には使わない（末尾の節）。署名だけで人物の身元、審査の質、研究の真偽は判定できない。

## 1　確認者が自分の環境で鍵を作る

PowerShellでプロジェクト直下から実行する。以下の `CASE`、`PACKET`、`NEW_KEYS`、`TRUSTED_PUBLIC` は実際のローカルパスに置き換える。鍵用の新規フォルダはプロジェクトと案件の外に置き、確認者だけにアクセスを許可した親フォルダを選ぶ。

~~~powershell
python attestation.py keygen NEW_KEYS
~~~

確認者本人が端末に同じパスフレーズを2回入力する。既存フォルダへの出力や、対話端末を使用しないパスフレーズ入力は拒否される。暗号化された秘密鍵 `reviewer-private.pem` とパスフレーズは確認者だけが保管する。チャット、判定票、コマンド引数には記載しない。

検証側は公開鍵 `reviewer-public.pem` の出所を案件と独立した経路で確認し、案件外の `TRUSTED_PUBLIC` として保管する。判定票に同封された未確認の鍵をそのまま信用すると、鍵の差し替えを検出できない。

~~~powershell
python attestation.py fingerprint TRUSTED_PUBLIC
~~~

資料作成前に出力された64桁の小文字の16進数を案件の `policy.json` に `reviewer_key_sha256` として追記する。これはEd25519の生の公開鍵のSHA-256。執筆者の公開鍵がある場合は同様に `author_key_sha256` を登録する。両者が同じ鍵なら停止する。方針ファイルと両方の鍵を同一人物が管理すれば自己承認は可能。本人確認と権限分離は運用で行う。

## 2　確認用の資料を準備する（v2.2）

~~~powershell
python attestation.py packet22 CASE PACKET --include-reviews
~~~

案件を署名票を無視して検査し、独立確認と原典照合以外に未解決の項目（fail または要確認）があれば `case_not_ready` で止まる。先に `review.py prepare` の確認表で判断を記録しておく。`policy.json` に `reviewer_key_sha256` がなければ止まる。新規の `PACKET` は案件の外に置く。手元の集計結果があれば [--replay](REPLAY.md) を packet22、check、export に同じ条件で指定する。

| ファイル | 内容 |
|---|---|
| response.md | 提出する回答本文（出典タグを処理し、集計結果を展開したもの） |
| claims.json | 数値ごとの `claim_id`、指摘、文中の位置（`reply_span`）、値、その文、関係する出典、対象の候補（`choose_entity_from`）。著者が付けた対象は含めない |
| sources.json | 出典ごとの URL、位置、根拠欄、公開ID |
| bundle.json | 照合の対象（案件のスナップショット、回答の SHA-256、対応表とその SHA-256） |
| attestation.json | 記入用の空欄の票 |
| reviews.md | `--include-reviews` のときだけ。番号付きの査読文 |

資料は登録語・不可視文字・埋め込み指示の検査を通ったものだけを書き出す。生ログや鍵は同封しない。

### r4: 実行・結果の完了報告も確認の対象に入る

確認資料に `completions.json` が加わる。実行・結果の完了報告ごとに、該当する文、段階（stage）、根拠の種類、そして登録済みの実行記録（実行ID、版、入力・出力のファイル名とSHA-256。ファイルの内容と著者の判断理由は含まない）か、著者が書いた代替根拠と確認範囲を示す。確認者は `completions` の各項目に `checked`（true/false）と理由を書く。署名が対象とするのは「文と記録（または書かれた根拠）の対応」で、**実験が行われたことの確認ではない**（署名票の `scope` に明記）。ファイル名に登録した非公開語や識別子が含まれると、確認資料は作られない（`material_failed_screening`）。解釈・修正の段階の完了報告は対象外で、自己確認のままになる。

| | 自己確認 | 独立確認（署名票が attested） |
|---|---|---|
| 確認する人 | 著者本人 | 鍵を案件の利用方針に登録した確認者（著者から独立している保証はない） |
| 実行・結果の完了報告 | 登録済み実行記録との対応を機械が照合 | さらに確認者が文と記録の対応を確認し署名 |
| 代替根拠だけの完了報告 | `submission_ready` にならない | 確認者が署名すれば進める |
| どちらも確認しないもの | 実験の実在、記録の内容が文の主張どおりか、科学的妥当性 | 同左 |

## 3　確認者が記入して署名する（v2.2）

確認者は原典を開き、回答と照合して `PACKET/attestation.json` の全項目を記入する。

- `issues`：指摘ごとに `approved`（true か false）と `reason`
- `sources`：出典ごとに `checked`（true か false）と `reason`
- `claims`：数値ごとに `entity_id`（`claims.json` の候補から、その数値が指す対象を選ぶ）、`checked`、`reason`

~~~json
{"entity_id": "ours", "checked": true, "reason": "Table 1 の Ours 行と一致"}
~~~

~~~powershell
python attestation.py sign22 PACKET NEW_KEYS/reviewer-private.pem
~~~

パスフレーズは端末で入力する（対話端末でなければ止まる）。空欄が残る票は署名できない。署名は `attestation.json` のバイト列全体に対して作り、`attestation.sig` に保存する。署名後に再保存して改行や空白が変わると検証できない。

## 4　検証側で最終判定する（v2.2）

`attestation.json` と `attestation.sig` をバイト列のまま案件直下に置く。

~~~powershell
python review.py check CASE --strict --reviewer-key TRUSTED_PUBLIC
python review.py export CASE --submission --strict --reviewer-key TRUSTED_PUBLIC --out SUBMIT
~~~

`attestation` が `attested` のとき独立確認が済む。確認者の選んだ対象が提出文の対象と違えば `attestation_target_mismatch`（停止）、差し戻し（false）は `independent_review_rejected`（停止）、署名後に回答・根拠・対応表が変われば `outdated`、署名や鍵が合わなければ `invalid` か `unverified` で、どれも提出可にならない。入力や回答を変えたら、新しい資料で確認し直す。

## v2.1 の判定票（履歴）

v2.1 の `attestation.py packet` / `sign` / `verify` と `independent.json` / `independent.sig` は残っているが、v2.2 の判定には使わない。案件にあれば `legacy_attestation_ignored`（要確認）になり、v2.2 の署名票が有効なら解ける。旧票のうち現在の版を指す明示的な差し戻しは引き続き停止する。旧票を消す必要はない。
