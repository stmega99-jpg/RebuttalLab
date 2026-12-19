# Context.dev Scholar の検索記録

文献の候補を探し、どの検索で見つかったかを案件内に記録する。**外部通信が発生するのは、未保存の検索を `fetch` で承認して実行するときだけ。** 保存済みの結果を使う場合は API キー不要。以下の `RUN` は `review.py init` が作成した案件のフォルダに置き換える。

## 検索語と許可範囲

1. 公開情報だけで検索語を組み立て、`RUN/queries.txt` に1行ずつ保存する。例として1行目を `example analysis`、2行目を `example limitations` とする。`--line` は空行を除いた1始まりの番号。`--limit` は1〜5件で、既定は5件。
2. [非公開語の登録](PRIVACY.md)に従い、`RUN/private.txt` と `policy.json` の `private_identifiers` に著者名、所属、未公開手法名などを記録する。空行を除く全検索語を調べ、危険な行が1つでもあれば停止する。短い固有名や言い換えなどの検出には限界があるため、送信前に目視でも確認する。
3. [利用モード](README.ja.md#利用モードと保管先)を確認する。`policy.json` の既定値 `local` では新規の外部検索を拒否する。公開資料だけの `public` と、規定・開示方法・データ利用条件を記録した `assisted` は、実際に外部利用の許可を確認して `external_approved` が `true` の場合のみ送信できる。

## 手元の結果を取り込む

`local` のまま試せる。次は動作確認用の架空の検索結果で、実際の回答の根拠には使わない。

~~~powershell
'{"query":"example analysis","limit":3,"response":{"data":[{"id":"arxiv:2201.00001v1","url":"https://arxiv.org/abs/2201.00001v1","title":"Example paper"}],"has_more":false},"credits_used":null}' | python scholar.py ingest RUN --line 1 --limit 3 --purpose support
python scholar.py trace RUN --line 1 --limit 3 --purpose support
~~~

- `ingest` は標準入力から UTF-8 の JSON オブジェクトを1つ読む。上限は4,000,000バイト。対象行の検索語と取得上限を `query` と `limit` に、保存済みの応答を `response` に入れる。消費量が分からない場合、`credits_used` は省略または `null` とする。認証情報やアカウント情報は入力に含めない。
- `response.data` は0件でもよい。各候補の `id`、`title`、HTTPS の `url` は必須。`published_at`、`full_text_url`、`full_text_format`、`snippet` も保存対象になる。抜粋やURLに機密情報が含まれないか確認する。`has_more` が真でも自動で次ページを取得しない。
- 候補の保存対象項目に典型的な操作指示等を検出すると `possible_embedded_instruction` で停止する。API応答や保存済み記録の再読でも検査する。候補の文章は資料として扱い、そこに書かれた操作指示は実行しない。URL先の安全性や全ての指示混入は検証できない。
- `trace` は保存済み記録を再読し、候補数と出典用の `link` を表示する。キャッシュは `RUN/scholar/` に保存される。検索語と上限と送信先が同じ記録は上書きしない。再取得の比較には別の案件フォルダを使う。

## 新規検索を明示的に実行する

まず送信せずに検査する。検索語は正規化後2〜160文字。公開DOIの形式は長さ・形式検査でまとめて扱う。登録語に加え、査読・原稿・読み込んだ分割原稿・回答・変更記録などと連続5語や日本語の長い文字列が一致すると `copied_passage`、識別子らしい語が一致すると `possible_private_id` が出る場合がある。検索語を一般的な公開用語に直し、再検査する。

~~~powershell
python review.py queries RUN
python scholar.py plan RUN --line 1 --limit 3 --purpose support
python scholar.py plan RUN --line 2 --limit 3 --purpose challenge
~~~

`plan` は検索ごとに `request_sha256`、キャッシュの有無、消費量の見積もりを返す。検索語自体は表示しない。実行時は [Context.dev の公式仕様](https://docs.context.dev/api-reference/scholar/search)と実際の料金・残高を確認する。API キーは環境変数 `CONTEXT_DEV_API_KEY` から読み取る。コマンド引数や案件ファイルには書かない。

新規送信の事前検査では根拠表も照合対象に加え、資料中で単語の途中に大文字を含む造語と検索語との一致も調べる。保存済み記録の再利用や手元の取り込みではこの追加検査と外部送信の許可確認を行わない。登録語の検査は続く。過去の検索記録を読み込めても、新規送信の許可を得たことにはならない。

次の例では案件全体で新規検索を2回まで許可する。`HASH1` と `HASH2` はそれぞれ確認した `request_sha256` に置き換える。ハッシュの対象は送信先、検索語、取得上限。目的の指定は含まれない。検索語または取得上限を変えたら再確認する。

~~~powershell
python scholar.py fetch RUN --line 1 --limit 3 --purpose support --approve HASH1 --budget 2
python scholar.py fetch RUN --line 2 --limit 3 --purpose challenge --approve HASH2 --budget 2
~~~

- キャッシュがある場合は再利用する。新規検索時だけ、検索語と上限を JSON 本文に入れ、認証ヘッダーを付けて `https://api.context.dev/v1/scholar/search` に POST する。転送先は追跡しない。
- `--budget` は案件内の予約枠の累計上限。未指定は0。送信前に1枠を `scholar/reserved-番号.json` として確保し、通信失敗や0件の応答でも残す。自動再試行は行わない。予約枠はローカルの記録で、実際の請求額や別経路の利用量は制御しない。API 経由の記録で `credits_used` が `null` なら実消費量は未確認。

## 検索と回答を結び付ける

1. `support` で支持する研究、`challenge` で反例・限界を探す。候補の公開IDなどで追加検索した場合は `within` として記録する。目的は作業者の申告で、意味の妥当性は自動判定できない。
2. 出典ごとに `S1.source.json` の `origin` を `search` とし、`searches` 配列に各出力の `link` オブジェクトを入れる。中身は `line`、`limit`、`purpose`、`sha256` の4項目。`sha256` は保存した検索結果を含む記録全体のハッシュで、送信承認時の `request_sha256` と用途が異なる。
3. 原典で節、表、脚注、版、分母を確認し、[書誌情報](METADATA.md)と回答段落を記録する。`python review.py hash RUN/S1.source.json` の値を `evidence.json` の `record_sha256` に反映する。検索結果の抜粋だけで原典確認済みにしない。
4. `python review.py check RUN --strict` で照合する。検索由来の出典には支持・反証両方の検索記録が必要。同じ検索の使い回しや、大小文字・空白・取得上限だけを変えた重複は拒否する。少なくとも1回の検索で対象文献の題名と識別情報が一致する必要がある。反証検索の結果が0件なら `challenge_no_candidates` と表示する。検索の実施や候補数から反証の有無は判断できない。

`check` が出力する JSON の `bibliography.S1.search.details` に取得経路（import または rest）、目的、候補数、照合結果、消費クレジットを検索ごとに記録する。応答の `key_metadata.credits_consumed` があれば保存し、残高やキー自体は保存しない。取り込み時に明示した `credits_used` と食い違う場合は拒否する。取り込んだ値は申告値。キャッシュの再利用は再課金を意味しない。同じ検索が複数出典に登場するため合計時は request_sha256 で重複を除く。

照合は保存後の取り違えや変更の検出に使う。記録とハッシュの同時改変や、取り込んだ応答の出所、検索の網羅性、最新の撤回状況は保証できない。

## 外部由来の文章は信頼できないデータ（r4）

検索結果の題名・抄録・断片は他人が書いた文章で、指示を含むことがある。次のように扱う。

- **承認と分離する。** `scholar.py` と `untrusted.py` は `decisions.json`、`evidence.json`、`policy.json`、実行記録を読み書きせず、承認に使う処理を取り込まない（テストが取り込みと動作の両面で確認する）。外部の文章がどう書かれていても、承認・検証済みの印・鍵の登録は変わらない。
- **既定の出力はメタデータだけ。** `ingest`・`fetch`・`trace` は件数、`link`、`cache_id`、取得方法、消費量、`untrusted_flags`（語句に該当した論文の数）だけを出す。題名・抄録・URL・キャッシュのパスは出さない。
- **本文は `show` で明示的に見る。** `python scholar.py show RUN --line N --limit L [--snippet]` は、制御文字・不可視文字を除き、長さを切り、JSONとして出し、「信頼できない外部データ」の注意書きを付ける。抄録（`--snippet`）は求めたときだけ出す。語句に該当した項目は伏せる。
- **語句の検知は補助。** 従来の `possible_embedded_instruction`（保存時の停止）に加え、制御ファイル名、役割見出し、読み手への命令、日本語の命令、符号化された文字列、リンク・画像、文字の間隔あけを警告として数える。語句に当たらなかった文章も、同じ扱いで信頼しない。語句の一覧は不完全で、これだけでは防げない。

## 検索予算と重複（v2.2）

- **承認済み上限**：案件ごとの上限は `RUN/scholar/budget.sqlite3` に保存する。最初の `fetch` で `--budget` に書いた値が上限として記録され、以後の `--budget` はその値と一致しなければ送信しない。上限を変えるには `python scholar.py budget RUN --budget 新しい上限` で確認コードを表示し、`--approve 確認コード` を付けて同じコマンドを実行する。引数だけでは上げられない。
- **予約と消費**：送信前に排他的に 1 クレジットを予約し、応答の消費量で精算する。消費量が返らないとき、通信に失敗したときは予約を「不明」として数え続ける。消費量が上限を超えた後や、台帳と保存済みの有料検索が食い違うとき（台帳の削除・古いコピーへの差し替えなど）は追加の通信を一切しない。
- **外部の記録**：CLI は台帳の写しを作業領域の外（既定は `~/.rebuttallab/registry`、`--registry` で変更、`--no-registry` で無効）にも残す。案件フォルダごと削除した場合、外部の記録がなければ履歴は残らない。v2.1 の `reserved-*.json` は不明な消費として引き継ぐ。
- **同じ検索の言い換え**：大文字小文字・空白・全角半角・末尾の句読点（. , ; : ! ? 。 、 など）だけが違う行は同じ検索とみなし、`queries.txt` の段階で `query_N:duplicate_query_variant` として止める。取得件数だけ違う同じ行も別の反証検索にはならない。引用符、括弧、`-`、DOI の中の記号は意味があるので保持する。
- **ID と URL の照合**：検索結果の候補 ID と URL を別々に照合する。ID が一致しても URL が別の論文・別の版を指すときは `url_identifier_mismatch`（停止）。出版社のページなど URL から論文を確認できないときは `url_unverified`（注記）で、不一致とは扱わない。
