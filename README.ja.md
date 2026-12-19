# Rebuttal Lab v2.2（再監査用の候補版）

[English](README.md) | 日本語

対話コーパスの分析と査読回答の点検用。[v2.2 の検証結果・移行手順・残課題](V22.md)、[v2.1 の検証結果](V21.md)、[旧監査26項目](AUDIT.md) を参照。v2.1 からの移行は V22.md の「移行手順」に従う。**未公開原稿や査読をAIエージェントや外部サービスへ入力する前に、投稿先の守秘・AI利用・開示規定を確認する。** ローカル処理に限定したい場合はPC上でPythonだけを実行する。送信範囲、著者名・所属などの登録、匿名リポジトリの例外は [匿名性と守秘の点検](PRIVACY.md) を参照。

旧版の集計JSONや実行台帳は上書きしない。照合には当時のコードと入力が必要。新版での再集計は別の実行として記録する。確認側を既に見た場合、同じ入力を再分割しても独立した検証とは呼べない。

**公開文献がある場合**　原典を照合した旨の v2.2 署名票（[SIGNING.md](SIGNING.md)）がなければ判定は `draft_only` で、提出用の書き出しは止まる。作業中は `check --strict` で検査し、`export --draft` で非公開の草稿を作る。検索記録と書誌の一致だけで文献の実在や主張の正しさは証明できない。

基本の使い方は、このフォルダで Python のコマンドを実行すること。集計・統計検証・下書きの検査・書き出しはオフラインで動き、特定のAIエージェントを必要としない。AIエージェントと組み合わせる場合は [AIエージェントと使う（任意）](#aiエージェントと使う任意) を参照。外部通信するのは [scholar.py の fetch](SCHOLAR.md) で未取得の検索を明示的に承認した場合だけ。

## 見本で動作確認

案件ごとに `runs` 以下の別フォルダを使う。[査読2件の回答例](demo.md) では、文献の選定件数と最終集計件数を区別している。

Python 3.13で確認。Parquetには PyArrow、Fisher正確検定には SciPy、書誌XMLには defusedxml、署名には cryptography、PDF作成には ReportLab、PDFのテストには PyMuPDF を使う。以下はこのフォルダ内で実行する。

~~~powershell
python -m pip install -r requirements.txt
python run_tests.py
python review.py check example --require-independent
python wildchat.py sample.jsonl --language English --followup --term "Example C" --dataset-version sample-v1
~~~

r3.1 では、規則で分類できない回答文はすべて確認待ちになる。確認表の各行に、主張でなければ not_a_claim と種類（method・data_or_material・scope_or_limitation・logistics・courtesy・other_statement）、論文に既にある記述なら existing_content と位置、根拠があれば supported と根拠を、理由とともに記入する（[R31.md](R31.md)）。

`run_tests.py`（r3）は通信を遮断し（`netguard/`）、pyc を書かずに全試験を実行する。配布用 ZIP は `python build_release.py build OUT.zip` で `RELEASE-FILES.txt` の一覧どおりに作る（pyc や一覧外のファイルがあれば作らない）。

互換性確認用の `example` は76語、505文字。原文・書誌等がない旧形式なので `--strict` では停止する。独立確認記録が一致すると `independent` が `recorded` になる。内部タグを除去し、結果を展開した後で、見出しを含む本文全体を数える。文字数は改行をLFにそろえたUnicodeコードポイント数、語数は空白区切り。投稿システムの数え方に違いがあればそちらを優先する。

### 最終検査を試す

配布用コードの `python -m unittest test_final test_scholar` は合成データを一時フォルダで作り、検査から書き出しまでを再現する。実際の検索は発生しない。作業環境に `runs/final-demo` がある場合は、模擬査読2件と公開論文で次の操作も試せる。個別案件のフォルダは配布用コードに含めない。

~~~powershell
python review.py check runs/final-demo --strict --require-independent
python review.py export runs/final-demo --internal --evidence --pdf --strict --require-independent
~~~

この模擬案件は73語、482文字。取り込んだ検索記録3件と [arXivの書誌](https://arxiv.org/abs/2507.23158v2) の抜粋をオフライン照合する。模擬原稿の改訂前後、[表1・脚注5](https://arxiv.org/html/2507.23158v2#S3.T1) の選定109件と分析108件を別のエージェントも確認した。撤回の有無は未確認。v2.2 では署名票と判断記録がそろうまで `draft_only` で、提出用（`--submission`）は止まる。不足する項目は `check` の `review_required` と `review.py prepare` の確認表に出る。

| オプション | 検査と出力 |
|---|---|
| `export --draft` | 非公開の草稿（`drafts/` に `response.md` だけ）を作る。fail か名前の保留が一つでもあれば作らない。判定は変えない（`check --draft` は受け付けるが判定に影響しない） |
| `export --submission` | 提出用。`--strict` が必須。`submission_ready` のときだけ、`response.md` だけを新しいフォルダ（`--out`）に作る |
| `export --internal` | 内部用。`--evidence`、`--diff`、`--pdf` で選んだファイルを非公開の一時フォルダで検査してから `internal/` に一括で確定する |
| `--strict` | 査読原文、利用方針、公開文献の書誌照合と回答中の公開IDを要求。検索出典は支持・反証双方の異なる検索記録が必要。既存の独立判定には変換後の回答ハッシュも必要 |
| `--require-independent` | v2.2 署名票による独立確認を必須にする（公開文献がある案件では指定しなくても必須） |
| `--reviewer-key 公開鍵` | v2.2 署名票の[署名検証](SIGNING.md)を行う。`policy.json` の `reviewer_key_sha256` と一致する鍵だけを信用する。確認者の身元や鍵の独立管理は運用側で確認する |
| `--replay manifest.json` | [原データから再集計](REPLAY.md)して各ローカル出典と照合。厳格な最終出力でローカル出典があれば必須 |
| `export --internal --pdf` | 回答案・根拠・限界・警告を含む内部用 `review-report.pdf`。提出用に `--pdf` を付けると止まる |

PDFはWindowsのBIZ UDゴシックと、Linuxの一部の標準配置にあるIPAゴシックを順に探す。別の日本語TrueTypeフォントを使う場合は環境変数 `REBUTTAL_FONT_JAPANESE` と `REBUTTAL_FONT_STRONG` に標準・太字のファイルパスを設定する。未対応の文字やフォント不足で失敗した場合、内部用書き出し全体を取り消して何も残さない。PDFは査読作業用で、提出原稿の組版や読取りは行わない。

### 投稿規定に合わせた計数

既定では変換後の見出しと空白を含める。案件の `policy.json` に `"counting":{"include_id_headings":false,"include_whitespace":false}` を追加すれば、指摘ID見出しを数えず、文字数から空白・改行も除外できる。それぞれ個別に指定可能。見出しを除く場合は各回答の前後の空白を取り、空行1行で結合する。語数は常に空白で区切る。投稿先の独自処理は再現していない。設定は検査結果に記録し、提出本文自体の書式は変えない。

## Context.dev について

文献検索には [Context.dev Scholar](SCHOLAR.md) を使う。利用者は各自の Context.dev アカウントと API キーを用意し、環境変数 `CONTEXT_DEV_API_KEY` に設定する。キーは共有・公開しない。このツールにサーバーはなく、検索は利用者の手元から利用者のキーで直接送られ、費用も利用者のアカウントに計上される。

**開示（Disclosure）**

- 日本語：Rebuttal Lab の開発者は Context.dev のアンバサダーで、Context.dev から API クレジットの提供を受けている。提供されたクレジットは開発・テスト・デモの接続確認だけに使い、利用者の検索には使わない。Rebuttal Lab は独立したプロジェクトで、Context.dev の公式製品ではなく、Context.dev が開発・保守するものでもない。
- English: The developer of Rebuttal Lab is a Context.dev ambassador and receives API credits from Context.dev. Those credits are used only for development, testing and demo connection checks, never for users' searches. Rebuttal Lab is an independent project. It is not an official Context.dev product and is not developed or maintained by Context.dev.

## 査読から回答まで

下のコマンドを順に実行する。AIエージェントに任せる場合も、各段階で入力と結果を確認できる。

1. 原文を `raw_reviews.txt` に保全し、別の `reviews.md` に [書式例](example/reviews.md) のような見出しだけを挿入する。例は `## R1.1`、`## R2.Q1`、`## AC.1`、`## Meta.1`。本文中の `### ` で始まる副見出しは保持する。要約、並べ替え、重複ID、空の指摘は受け付けない。
2. `python review.py init reviews.md --raw raw_reviews.txt --max-words 100 --max-chars 700` で新規案件を作る。以降の `RUN` は出力された相対パスに置き換える。指定のない上限は検査しない。`coverage` はBOMと改行を正規化した原文の0始まりの文字位置で、終了位置を含まない。指摘の間の空白以外は原文と逐字照合する。同じ段落に複数の要求があっても、回答の意味上の抜けまでは判定できない。
3. 検索前に下記の利用モードを設定する。外部に出せない語を `private.txt`、検索候補を `queries.txt` に1行ずつ入れ、`python review.py queries RUN` で検査する。査読文・原稿・草稿・変更記録・参考文献との連続5語の一致、日本語の長い一致、一部の識別子も検出する。検査自体は送信しない。続く[検索の記録](SCHOLAR.md)と[書誌の照合](METADATA.md)は別々に行う。
4. [回答例](example/response.md) と [根拠表の入力例](example/evidence.json) に沿って記入する。判断は `answer`（回答）、`revise`（修正）、`investigate`（要検証）。懸案は `pending` に文字列のリストで残す。未解決項目や要検証の判断がある場合、書き出しは停止する。
5. `python review.py check RUN --strict` で指摘の対応・順序、出典、数値、制限、禁止語を点検する。節・表・図・査読者・行の単独番号は構造参照として扱い、出典タグなしの段落では目視確認を促す。人数・測定値・割合には根拠が必要。独立確認には [確認者向け資料と判定票](SIGNING.md) を用意する。入力を修正したら再確認を行う。
6. 公開文献を引用する場合や独立確認が必要な場合は [確認者の鍵を登録して v2.2 の署名票を作成](SIGNING.md) し、署名後に `python review.py export RUN --submission --strict --reviewer-key TRUSTED_PUBLIC --out SUBMIT` を実行する。集計結果があれば `--replay manifest.json` も指定する。草稿は `python review.py export RUN --draft`（非公開の `drafts/`）、内部用は `--internal --evidence`（`--diff`、`--pdf`）。提出用フォルダには `response.md` だけを作る。判定は `verdict`（`blocked`、`draft_only`、`submission_ready`）と判定軸で返る。`submission_ready` は指定した検査と判断記録・署名がそろったことだけを示し、投稿の可否を判定しない。

### ひとつの指摘に複数の要求があるとき

初期化時に疑問符、箇条書き、一部の英語表現から分割候補を作り、`evidence.json` の該当指摘の `responses` に入れる。旧案件では `python review.py requests RUN` で非公開の `request-template.json` を新規作成し、各IDの配列を該当する `responses` に転記する。既存資料は上書きしない。

~~~json
{"responses":[{"request":"Why A?","answer":"Example A."},{"request":"Why B?","answer":"Example B."}]}
~~~

原文を順番に漏れなく分割し、各 answer に変換前の同じ指摘の回答中で一度だけ出現する箇所を記入する。分割数を減らす場合は同じ指摘に `merge_reason` も記す。空欄は厳格な最終検査で停止する。引用箇所の消失や原文との不一致は草稿でも停止。同じ回答箇所を複数回使うと警告する。検査結果の `request_map` は各回答の見出しと前後の空白を除いた本文内の文字位置を0始まり、末尾を含まない区間で示す。候補の過不足と回答の意味は人が確認する。

### 確認表と判断の記録（v2.2）

`python review.py prepare RUN` は、査読・回答・原稿・結果から機械が確認候補を作り、`review/review-table.md`（確認表）と `review/candidates.json` を更新し、`decisions.json` に未記入の欄を追加する。原本は書き換えない。標準出力には候補ID、種類、指摘ID、状態、開く位置だけを出し、原文は出さない。

- 各候補に開く位置を `response.md:行:列`（1始まり、改行はLF、Unicodeコードポイント）で付ける。書誌の再確認は `evidence.json`、表示確認は `revised.tex` の位置。
- 確認表は「記入不備」「変更後に再確認」「未判断」「差し戻し済み」「確認済み」の順に並ぶ。回答を直すと候補IDが変わり、前の判断は外れる。その候補は「変更後に再確認」として先頭に出て、前の判断のIDが付く。前の判断は記録として残る。
- 記入欄の再利用：(1) 直前の判断（同じ指摘・同じ種類）の記入欄、(2) 同じ種類の確認済み判断の記入欄のうち、その候補自身の検査（引用が回答や根拠に一度だけあるか等）を通るもの、(3) 実行ログか回答が引く手元の結果ファイルの実行ID・入力・出力・版、を未記入の欄に写す。完了の段階（stage）は写さない。判断と理由は写さず、一件ずつ人が書く。人が書いた欄は上書きしない。まとめて承認する操作はない。
- `--runs runs.csv` で自分のスクリプトが残した実行ログ（CSV、TSV、JSON Lines。列は `run_id`、`inputs`、`outputs`、`version`）を読む。確認表にログの実行IDが候補として並ぶので、`decisions.json` のその項目の `run_id` 欄に一つ書けば、次の `prepare` で入力・出力・版の欄を写す。実行IDは回答に書かない（査読者に見え、`run-7` の 7 などの数字が根拠のない数量として停止する）。数字を含まないIDを段落に一つだけ書いた場合も写す。ログの内容が事実かどうかは確かめない。
- **規則で分類できない記述（r1）**：完了・観察・結果・比較・全称の手掛かり語を含むのに、どの規則にも当てはまらない回答文は、通さずに確認表へ回す。完了や結果の報告に見える文は `completion`（実行ID・入力・出力・版、または代替資料と範囲）。根拠の対象を名指しする比較で向きを読み取れない文は `comparison`：`decision` を `read` にし、`subject` と `object` に根拠の対象（選択肢）を、`relation` に `higher`・`lower`・`equal` のどれかを書く。機械はその読みを根拠の値と照合し、逆なら停止する。比較でなければ `not_a_comparison` と理由。その他の結果の主張は `claim`：根拠があれば `supported` と `basis`、既存の記述なら `existing_content` と `location`、主張でなければ `not_a_claim` と理由、根拠がなければ `unsupported`（停止）。
- **結果の言い回しと文ごとの記録（r2）**：手掛かり語がなくても、変化やその不在（no change、did not move、変わらなかった）、同一性（the same ranking、同じ結論）、句動詞（turned up、came out）、譲歩節のあとの過去形の結果（〜しても…なかった）は `completion` の確認に回す。回答のすべての文に分類と理由を付け、署名される対応表の `mapping.sentences` に残す（`greeting`・`background`・`decline`・`question`・`plan`・`not_done`・`prior_work`・`definition`・`pointer`・`needs_evidence`・`unclassified`）。どの規則にも当たらない文は `unclassified`（`no_rule_matched`）として一覧に残り、人が確認できる。r2 の既定ではこれを保留にしなかった（r3.1 の既定は次の項目）。
- **比較の主語（r2）**：「Bより」「Bの成功率よりも」「Bに比べて」「than B」「compared with B」の B は比較の基準（object）で、主語にはしない。主語は文中のもう一方の対象で、文が主語を書いていない、または候補が複数で決められないときは `comparison` の確認に回す。「もう一方の群」を主語として補うことはしない。
- **要求の照合（r2）**：「describe X and state Y」のように動詞が並ぶ要求は別々に照合する。一つの要求に列挙された対象（precision, recall and calibration error、データ形式とライセンス）は、それぞれに答える文が必要。回答文は査読文にない語・数値・本文の位置を含む必要があり、要求の語を繰り返しただけでは答えたことにならない。理由を求める要求（why、justify、なぜ、根拠）には理由を述べる文が必要。照合できない要求の確認項目は、査読文の中の位置（文字の範囲）と、答えが見つからない対象の位置を示す。`mapping.requests` には要求ごとに状態・位置・理由を残し、別の指摘の結果を隠さない。要求も懸念も含まない肯定的な評価のコメント（The writing is lucid.）には謝辞だけで足りる（`acknowledged`）。限定や否定の語（only、のみ）を含むコメントには実質的な回答が要る。
- **全域分類（r3.1）**：`policy.json` の `claim_screening` の既定は `all` で、規則で分類できない回答文をすべて確認表に回す。`cues`（手掛かり語のある文だけを回す従来方式）は比較用に残しているが、`claim_screening_partial` の警告が付き、提出可にはならない（[R31.md](R31.md)）。

### 実行・結果の完了報告と実行記録（r4 Phase 1）

「実験を実施した」と読める文は確認表で人の判断を待つ。r4 から、実行・結果の完了報告を `supported` にするには**登録済みの実行記録**が要る。`python execution_record.py register 案件 --id run-1 --version "code v1.2" --input in.csv --output out.csv` で、ファイルのSHA-256（内容や絶対パスは保存しない）を追記専用の `run-records.json` に記録する。判断欄の inputs・outputs・version は記録と一致し、`record_sha256` 欄に記録の値を書く（`prepare` が提示する）。登録した入力・出力ファイルが後で変わる・消えると、その判断は外れる。`x`・`n/a`・`同上` のような空虚な記入は受け付けない。実行記録がなく、人が書いた代替根拠（substitute）と確認範囲（scope）だけの完了報告は、独立確認がなければ `submission_ready` にならない。

**保証できること・できないこと。** 登録時点のファイルが存在し、同じ内容のままであることまで。実験が書かれたとおりに行われたことは**保証しない**（案件フォルダを編集できる人は記録を登録できる）。自己確認の `submission_ready` は独立した確認ではない。`check` の `assurance` と内部用PDFに、確認した範囲と確認していない範囲を出す。独立確認者が署名する場合（[SIGNING.md](SIGNING.md)）、確認資料に実行・結果の完了報告と実行記録の対応が加わり、署名の対象になる。

外部由来の文章（Scholarの検索結果・抄録）は信頼できないデータとして扱う。`scholar.py` の既定出力はメタデータだけで、本文は `scholar.py show` が無害化して印を付けて出す。scholar の各コマンドは承認の記録を読み書きしない（[SCHOLAR.md](SCHOLAR.md)）。詳細と限界は [R4.md](R4.md)。

### 利用モードと保管先

`init --workspace 保存先` を指定すると案件フォルダを分離できる。新規案件の `policy.json` は local が既定。local は検索前検査を拒否するが、保存済み資料でのオフライン点検は可能。public は公開資料のみ、assisted はAI支援を使えることを確認した案件に用いる。後者では venue_rules、disclosure、data_terms に規定の根拠、開示の扱い、データ利用条件を記録する。両モードとも外部利用の許可を実際に確認した場合だけ external_approved を true にする。これは自己申告で、通信の遮断や利用許諾を行う機能ではない。旧案件は unrecorded と表示し、検索前検査には設定が必要。

### 引用と守秘の範囲

- 公開文献は [S1.source.json](example/S1.source.json) のように論文名、URL、原文の位置、要旨、確認済み回答段落を記録。検索経由は origin を search として検索履歴も残す。手入力の出典は direct とし、取得経路（acquisition）と検証履歴（verification）を必須とする（r3、[R3.md](R3.md)）。報告では Context.dev Scholar 経由と区別して表示する。passages は照合済みの回答段落で、原文の転載ではない。本文には論文IDと内部参照 `[S1]` を併記する。段落とラベルを含めて照合するため、数値の入れ替えや文言変更時は再確認が必要。
- `python review.py hash RUN/S1.source.json` の値を evidence.json の該当出典の record_sha256 に入れる。url、locator、finding を記録に合わせ、原典確認後だけ verified を true にする。古い案件は複製してこの記録を追加し、独立確認を取り直す。照合済みの段落と記録を同時に偽造する行為は検出できない。
- 手元の結果は現行版の wildchat.py（--dataset-version 必須）、study.py か stats_check.py の出力を S1.json として保存。出典には file、sha256（同じ hash コマンドで取得）、locator、verified、会話集計の場合は sampling_limits（標本・フィルタの偏り）を記す。finding は省略する。回答中の独立した段落に `[S1]` のみを置くと、書き出し時に集計値または検定結果から英文が生成される。[原データとの照合](REPLAY.md) がない場合は未検証の草稿に限定する。任意のテキストや旧形式の結果は受け付けない。
- 完了を表す代表的な文言や出典のない数量表現は保留する。[原稿差分と対応表](MANUSCRIPT.md) で確認した短い編集報告だけを例外とする。原稿の編集を根拠に実験の実施は承認しない。言い換えのすべてを判定できるわけではない。
- 回答の算用数字は出典の `finding` と突合する。Group A、Group B の直後にある数値の取り違えなどは停止する。公開出典の数値については [署名付き判定票](SIGNING.md) で対象、単位、原典位置も確認する。集計値に続く優越や実証の断言は一部の表現を保留する。意味や分母の取り違え、出典の真偽、原文と要約の一致は別途照合する。ネット上の本文の自動再取得はしない。
- メール、パス、URL、識別子、登録した禁止語などを回答と検索候補で検出する。短い固有名詞、言い換え、匿名性を損なう文脈をすべて判定する機能はない。AIエージェントや外部ツールの通信を強制的に遮断する仕組みもない。案件フォルダは内部用で、公開用の見本には使わない。

## AIエージェントと使う（任意）

このツールは Python のコマンドだけで使える。AIエージェントと組み合わせる場合、[AGENTS.md](AGENTS.md) が作業手順になる。AGENTS.md は、このファイルを読むエージェント（Codex など）向けに書いた手順で、特定のエージェントを前提にしない。エージェントに渡した情報はローカル処理の範囲を出るため、投稿先の規定と [匿名性と守秘の点検](PRIVACY.md) を先に確認する。エージェントを使う場合も、上の各段階のコマンドで入力と結果を確かめられる。

依頼例：

> 添付原稿を模擬査読して。結論を最も揺るがす指摘を3件選び、反例になる研究も検索して、根拠表と英語の回答案を作って。

> 添付の査読と原稿から、合計500語以内でリバタルを作って。未実施の追加実験は別にまとめて。

> WildChatで、英語の会話のうち、ユーザーが2回目以降の発言で「try again」と書いた会話の割合を調べて。対象は添付したParquetだけ。これを不満率と呼べるかも検討して。

## WildChatの分母を選ぶ

**同一IPから複数会話がある研究や探索と検証の分離には [study.py の手順](STUDY.md) を使う。** 以下の wildchat.py は単独の記述集計で、検証用の行も含め入力全体を読める。

- 重複除外は v2.2 から既定で有効（無効にするには `--no-deduplicate`）。言語の絞り込み後に conversation_hash、hashed_ip、UTCに直した日時、モデル、言語、対象となる会話の発話者・本文・言語の組で同一の行を除く。`Z` と `+00:00` など同じ時点の別表記は同じ日時として扱う。本文が同じでもIPやモデルが違えば別の行のまま残す。除外数は duplicate_rows。ハッシュかIPがない行は除かずに残し、`dedup_identity_unknown_rows` に数える。日時がない行は `dedup_missing_timestamp_rows`、時差のない日時やISO形式でない日時は `dedup_ambiguous_timestamp_rows` に数え、本文に件数を出す。中身が同じファイルを別の名前で2回渡すと、件数が倍になるため停止する。
- `--turn-language English` は対象話者の発話順を決めた後に、個々の発話の language で絞る。未検出の発話は一致しない。
- 既定の `--match word` はUnicodeの単語文字で前後が続かない語句に限定する。日本語・中国語・韓国語・タイ語など分かち書きのない文字を含む語句では、黙って取りこぼすため停止する（v2.2）。その場合は `--match substring` か `--match regex` を明示する。自動で部分一致に切り替えることはない。`--match regex` はNFKC正規化済み本文に、指定の正規表現を大小文字を無視して適用する。word と regex は1パターン・1発話の照合が0.1秒を超えたら、その会話行全体を除外して続行する。除外数を timeout_rows に記録し、分母への影響に注意する。

見本の4行中、英語が3行。そのうち有効な2回目以降のユーザー発言がある会話は2行、検索語が一致するのは1行。

| 問い | 出力 | 見本 |
|---|---|---|
| 英語の全会話のうち、後続発言で一致した割合 | `matched_rows / language_rows` → `fraction_all` | 1/3 |
| 有効な後続発言がある英語会話に限った一致割合 | `matched_rows / eligible_rows` → `fraction_eligible` | 1/2 |

分母がゼロなら比率は null。旧 `fraction` は後者の別名。`wilson95_all_if_iid` と `wilson95_if_iid` はそれぞれの分母での独立同分布を仮定した参考区間で、重複利用者や抽出の偏りは補正しない。2群の比率差、独立性、検定、多重比較は [STATS.md](STATS.md) を参照。

- [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M#data-fields) の `conversation` 内の `role` と `content` を使う。`--language` は会話単位の最頻言語。`--followup` は対象の発話者の null・空白だけの発言を除いてから、最初の有効な発言を飛ばす。
- 通常の検索語は前後空白を保持してNFKC正規化し、大小文字を無視する。`--term` を複数回指定するとどれか1つでも一致した会話行を1件と数える。発話数が多いと一致する機会も増えるため、発話単位の率と長さ別集計 by_length も表示する。
- `--exact-turn 2` は対象話者の2回目の有効発言だけを数える。`--followup` とは併用不可。`--after-reply` は空でないassistantの発言の直後のユーザー発言に限定する。fraction_turns は発言単位の比率。言語指定時の不明行は excluded_language の内数として unknown_language に記録。直下にParquetがなければ data 内も探す。
- [公開版の説明](https://huggingface.co/datasets/allenai/WildChat-1M#dataset-description)では毒性と判定された会話が除外されている。反復利用やフィルタによる偏りを踏まえ、全利用者の不満率として扱わない。
- 複数ファイルは指定順、ディレクトリは直下のParquetだけを名前順に読む。標本は対象発話のある行から一致・不一致別に最大 `--sample` 件。位置は1始まりの入力番号と物理行番号の組。JSONLの空行も行番号に含める。
- 再現のため `--dataset-version` に公開の版を指定し、入力順と結果JSONを保管する。ファイルとスクリプトのSHA-256、実行環境、乱数シード、標本数が出力される。ハッシュ取得と集計で入力を2回読む。
- 非公開の語句はUTF-8のJSON文字列配列を `--terms-file` で渡す。通常は検索語を出力せず、正規化済み配列のSHA-256を残す。ハッシュでも短い語は推測されうる。`--include-terms` を指定した場合のみ語句も出力する。

## ライセンス

MIT License（[LICENSE](LICENSE)）。WildChat などのデータセットや、Context.dev の検索結果に含まれる論文の抜粋など、第三者の内容にはそれぞれの利用条件が適用され、このライセンスの対象外。
