# 保存済み書誌情報の確認

arXiv HTML の可視テキストでは英語の撤回・訂正通知の代表的な表現も検査する。見出ししか保存されていない場合、本文の通知は検出できない。検出時は草稿でも停止し、非検出時も撤回状況は未確認。原典と主張の対応は [確認者の判定](SIGNING.md) として別途記録する。

公開文献の回答案と、別途保存した書誌情報の間で、論文の取り違え、版の相違、撤回・訂正の手掛かりを検査する。検査自体には外部通信もAPIキーも不要。記録の取得時点や発行元の真正性までは判定できない。

## 手順

1. 出典IDを決める。ここでは S1 とする。案件直下に、対象論文1件だけを含む応答を `S1.metadata.json`、`S1.metadata.xml`、`S1.metadata.html` のいずれか1ファイルとして保存する。上限は8 MiB。認証情報、リクエストヘッダー、ローカルパスは保存しない。
2. `S1.source.json` に正確な `url` と `title` を記録する。加えて `authors`（順番どおりの文字列配列）、`year`（西暦4桁）を記録すると照合される。URLからIDを特定できない場合は `doi`、`arxiv`、`pmid`、`openalex` のいずれかを記録する。URLと明示したIDはすべて一致が必要。
3. `python review.py hash RUN/S1.metadata.json` の値を任意の `metadata_sha256` として S1.source.json に固定できる。RUN は案件ディレクトリに置き換える。キャッシュの欠落や差し替えを検出したい場合に使う。S1.source.json を変更したら、その内容も再確認し、対応する evidence.json の record_sha256 を更新する。
4. `python review.py check RUN` を実行する。確認後に原文の脚注や対象データを改めて確認し、内容と修正記録を結び付ける。

`--strict` では保存資料と題名、著者順、年、IDの一致を要求する。arXiv は版を固定する。手動転記だけでは合格しない。公開文献の引用段落ごとに照合済みの `arXiv:2501.00001v2`、`doi:10.0000/example`、`PMID:1234`、`OpenAlex:W123` などの公開IDと `[S1]` を併記し、数値を含むIDは `finding` にも記録する。書き出すと内部参照だけが除かれる。ここで示したIDは書式見本。

## 対応形式

| 保存元 | 読み取る形式・範囲 |
|---|---|
| [arXiv](https://info.arxiv.org/help/api/user-manual.html) | Atom XMLのfeed内の単一entry、またはentry単体。idに含まれる版を比較。年はpublishedの年。 |
| arXivの論文ページ | UTF-8のHTML。citation_title、citation_date、citation_author、citation_arxiv_idを読む。ページタイトルの角括弧内のIDやcanonical URLも照合する。 |
| [Crossref](https://github.com/CrossRef/rest-api-doc/blob/master/api_format.md) | 単一のwork JSONまたはmessageで包んだ応答。年はpublishedを優先し、次にissuedを使う。update-toやupdated-byなどの更新情報を点検する。 |
| [OpenAlex](https://help.openalex.org/data/works/attributes/) | workのJSONまたはresults配列が1件の応答。ids、publication_year、is_retracted、is_pulledなどを確認する。版を含まないarXiv IDだけでは特定版との一致は確認できない。 |
| [PubMed](https://dtd.nlm.nih.gov/ncbi/pubmed/doc/out/230101/el-CommentsCorrections.html) | 単一のPubmedArticleを持つXMLまたは単一UIDのESummary形式のJSON。XMLではCommentsCorrectionsの関係種別を点検。年は雑誌掲載年、なければArticleDateの年。JSONではpubdateの年。 |

API応答やHTMLを保存できない場合、arXivの公開ページを直接確認した人が下記の形式で書誌情報を転記できる。以下の例は架空の入力見本。検査結果には必ず `operator_transcription` の警告が残る。外部サービスからの応答や第三者確認として扱わない。

~~~json
{
  "provider": "arxiv_manual",
  "url": "https://arxiv.org/abs/2501.00001v2",
  "title": "Example study",
  "authors": ["Example A"],
  "year": 2025
}
~~~

## 結果の読み方

- `matched` は保存した記録同士が一致したことだけを示す。人名と題名はUnicode NFKC、大小文字、連続空白を正規化し、著者順・句読点・イニシャルは区別する。著者名や年の省略、arXivの版の省略は警告になる。異なる出版形態や改訂での題名変更は、同じ研究でも再確認が必要になる。
- `missing` は書誌未照合。キャッシュが未指定でファイルがない場合に返る。metadata_sha256 があるのに対応ファイルがない場合は停止する。
- `blocked` は値の不一致、読み取れない記録、複数候補、撤回・訂正を示す項目など。通知論文と通知対象論文の違いや掲載年の違いも含め、発行元で確認する。撤回を扱った研究の題名など、誤検出の可能性がある。
- `retraction_status` の `signal` は撤回関連の記載あり、`unknown` は未確認。撤回表示がない場合や is_retracted が false でも最新状況は保証しない。ページ上の自由記述やすべての掲載後の更新を検出する機能はない。
- XMLの実体宣言や外部実体を拒否し、HTMLのリンクやスクリプトは実行しない。キャッシュが古い場合、または複数のローカル記録が一緒に書き換えられた場合は、発行元での再照合が必要。

## 取得日と確認期限（v2.2）

撤回の旗がない記録は「取得日の時点で旗がなかった」ことしか示さない。出典記録（`S1.source.json`）に取得日 `metadata_retrieved`（`YYYY-MM-DD`）を書く。

| 状態 | 扱い |
|---|---|
| 期限内（既定は取得日から 90 日） | 注記 `retraction_unconfirmed` のみ |
| 期限切れ | `retraction_status_stale`（要確認） |
| 取得日なし | `retraction_status_undated`（要確認） |
| 未来の日付 | `retraction_status_future`（停止） |
| 撤回・訂正の旗あり | `retraction_or_notice`（停止） |

期限は `policy.json` の `metadata_freshness`（`fast_moving` 30 日、`default` 90 日、`archival` 365 日）か `metadata_max_age_days`（1〜3650）で決める。要確認のときは `decisions.json` に種類 `metadata` の項目が作られる。出版社か索引の現在のページを人が見て、`rechecked_not_retracted` と確認日 `checked_on`・確認先 `checked_where` を記録すると解除される。確認日も同じ期限で切れるため、古い確認や署名で期限は延びない。撤回が見つかれば `retracted_or_notice` を選ぶと停止する。ツールは自動で取りに行かない。取得日は記録者の申告で、ツールは真正性を確かめられない。
