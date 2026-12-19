# 2群の比率を比較する

`stats_check.py` は「対象のうち何件が条件を満たすか」を2群で比べる。**独立群は該当件数と総数、対応ありは同じ対象を測った4セル**を使う。分母の定義、選定基準、観測期間が揃っているかを先に確認する。集計値だけで検定できるが、査読回答の厳格な最終出力には [観測行からの再集計](REPLAY.md) が必要。

## 見本を実行する

Python 3.13.7、SciPy 1.16.2 で確認。プロジェクト直下の PowerShell から実行できる。

~~~powershell
@'
{
  "family": "Example",
  "planned_count": 2,
  "comparisons": [
    {"id":"A", "a":[6,8], "b":[1,5], "basis":"independent_samples"},
    {"id":"B", "a":[8,10], "b":[1,6], "basis":"randomized_once"}
  ]
}
'@ | python stats_check.py -
~~~

比較Aの該当率は75%と20%。効果量 `difference_a_minus_b` は0.55で、A群のほうが55パーセントポイント高い。比較Bの両側p値は約0.035、2件をまとめて補正したp値は約0.070。結果の解釈には事前に決めた判断基準と補正後の値を使う。

## 実データでの入力

同じ形式のUTF-8ファイルを `python stats_check.py plan.json` のように指定する。入力と結果は実行ごとにローカルで保管する。出力には入力した識別子が残るので、一般的な記号を使う。

- `family` には一緒に補正する仮説群の識別子、`planned_count` には事前に定めた全比較数を指定する。関連する比較を結果ごとに分割すると、補正の意味が失われる。単一比較では1を指定する。
- `comparisons` の各項目には重複しない `id`、各群の `a` と `b` を入れる。各群の形式は `[該当件数, 総数]`。両方とも整数で、総数は正、該当件数は0から総数まで。2群合計の上限は内部計算のオーバーフローを避けるため2,147,483,647件。
- `basis` は**比較ごと**に下表から指定する。集計値だけでは独立性を検証できない。観測単位、抽出方法、同一対象の重複確認、比較範囲を決めた根拠を案件の `evidence.json` に記録する。回答の自動生成に使う比較IDは英数字、ハイフン、アンダースコアで1〜32文字にする。

| basis | 該当する設計 |
|---|---|
| `independent_samples` | 各群内でも群間でも独立した観測単位を標本抽出 |
| `randomized_once` | 独立した各対象をいずれか一群に無作為に割り付け、対象ごとに一度観測 |
| `paired` | 同一対象の前後比較や対応のある測定 |
| `clustered` | 同一利用者の複数会話など、まとまりのある観測 |
| `unknown` | 独立性の根拠が足りない |

WildChatで会話が別の行でも、同一利用者の反復があり得る。判断できない場合は `unknown` を使う。対象発話のある会話群と、その会話を含む全会話群にも重複がある。

## 比較表から入力を作る（v2.2）

表計算で作った比較表は CSV（UTF-8）か TSV で保存し、JSON を手で書かずに入力を作れる。

~~~powershell
python import_table.py comparisons table.csv --family Example --out stats-in
python stats_check.py stats-in/plan.json
~~~

列は `id`、`basis` と、独立群なら `a_hits`、`a_total`、`b_hits`、`b_total`、対応ありなら `both`、`a_only`、`b_only`、`neither`。表に載せた比較がそのまま比較計画の全体（`scope`）と `planned_count` になるので、計画した比較は全部載せる。`family.json`（件数なしのIDと設計）も同時にでき、[原データとの照合](REPLAY.md) に使える。未知の列、小数、該当件数が総数を超える行、IDの重複、設計の違う列の混在、Excel など他の形式は理由を示して停止し、出力先は作らない。既存のフォルダには書かない。設計（basis）の選択はツールが決めない。

## 分割された集計を一つの仮説群として補正する

複数ファイルに分けて集計した場合も、同じ仮説群の全比較に一度でHolm補正をかける。上の見本なら、件数を集計する前に次の `family.json` を保存する。比較IDと設計はすべて列挙し、件数は含めない。

~~~json
{"family":"Example","planned_count":2,"comparisons":[{"id":"A","basis":"independent_samples"},{"id":"B","basis":"randomized_once"}]}
~~~

`part-a.json` と `part-b.json` は冒頭の集計JSONと同じ形式で、各ファイルの `comparisons` に該当する比較だけを入れる。次のコマンドで全体の計画と突き合わせる。

~~~powershell
python stats_check.py part-a.json --family-plan family.json --include part-b.json
~~~

- `--include` はファイルごとに繰り返せる。1ファイルだけでも `--family-plan` を指定できる。集計ファイルごとの family 名が異なっても、指定した計画の名前・比較数・順序で統合する。
- 計画にないID、IDの重複、設計の相違、計画の列挙漏れ、各ファイルの申告数より小さい全体計画は拒否する。計画に載っていて集計が届いていない比較があれば、全比較の推論を保留する。
- `family_and_design_self_reported` は設計と比較範囲が申告に基づくという注意。予定が1件なら `single_comparison_family` も付く。事前登録の時刻や、申告外の試行の有無は確認できない。
- 案件内に複数の検定結果があれば `separate_statistical_families`、再集計に同一の観測ファイル列を使っていれば `shared_observations` が出る。別々の出典を自動でまとめて補正する機能はない。比較範囲が共通なら、元の集計をまとめてから判定し直す。

## 効果量と区間

### 対応のある2値データ

同じ対象について条件AとBを測った場合は、各比較の a と b の代わりに pairs を指定する。順序は **両方該当、Aだけ、Bだけ、両方非該当**。各ペア同士の独立性を確認する。

~~~json
{"family":"Example","planned_count":1,"comparisons":[{"id":"A","basis":"paired","pairs":[4,1,9,2]}]}
~~~

見本は16対中Aが5件、Bが13件、差は−0.5。不一致10対のうちAだけが1件、Bだけが9件で、正確McNemar検定の両側p値は22/1024（約0.0215）。不一致0対ではp値1を返す。出力は `p_mcnemar_exact`、`log10_p_mcnemar` と共通の `p_holm`。Fisherとの混在時も一つの仮説群として補正し、`inference` は `exact_two_sided_holm` となる。

`difference_ci95_paired` は対応のある比率差の保守的な95%区間。全ペアを分母として「Aだけ」「Bだけ」の割合にそれぞれClopper–Pearsonの97.5%区間を作る。4つの片側に各1.25%を割り当て、下限をAの下限−Bの上限、上限をAの上限−Bの下限とする。これはBonferroni法で2つの割合を同時に扱った区間で、McNemar検定とは計算方法が異なる。見本の区間は約 [−0.826, +0.069] で、両側p値が0.05未満でもゼロを含む。区間は比較ごとに計算しており、仮説群全体の同時信頼区間には使えない。

paired で a と b のみを渡すと、対応情報が欠けているため従来通り検定は保留。clustered の周辺合計からもクラスタ内相関は復元できない。会話ログからのクラスタ単位の区間推定には [study.py](STUDY.md) を使う。

### 独立した2群

独立性と比較数を確認できた場合、difference_ci95_newcombe は2群のWilson区間を組み合わせた比率差の95%区間。比較ごとの区間で、多重比較に対する同時信頼区間ではない。sample_odds_ratio は標本オッズ比、risk_ratio はリスク比。分母ゼロの場合は null とする。

### 区間と補正済みp値の違い（r4）

`difference_ci95_newcombe`・`difference_ci95_paired` は**比較ごとの、多重比較で補正していない**95%区間で、`p_holm` は Holm 補正済みのp値。比較が複数あれば、区間が0を除いても補正後のp値が0.05未満にならないことが、正しい計算でも起こる（例: 5/20 対 0/20 を3比較の1つとすると、Fisher p=0.0471、Holm補正後 p=0.141、Newcombe区間は約 [0.038, 0.469]）。`results.render` は、比較が複数なら区間が補正されていない旨の1文を加え、補正後のp値と区間の判断が分かれる比較には注意の1文を加える。`stats_check.py` は同じ注意を標準エラー出力に出す。**計算結果は変えず、結果を拒否しない**。`analyze()` の出力に項目を足していないので、旧版で保存した結果も再計算で照合できる。

### 非常に小さいp値

通常の浮動小数点計算で精度を失い得る場合、Fisher検定では超幾何分布の反対側の裾の境界を二分探索し、隣り合う確率の比で両裾を集計する。McNemar検定では同じ考え方で二項分布の裾を集計する。Holm補正も対数で計算する。

正規化された浮動小数点数で表現できないほど小さい値は、通常表記の `p_fisher_two_sided`、`p_mcnemar_exact`、`p_holm` の該当欄が `null` になる。対応する `log10_p_fisher`、`log10_p_mcnemar`、`log10_p_holm` を確認する。たとえば独立群の単一比較で3,750/25,000対1,230/25,000なら、補正後の常用対数は約−322.1814。p値をゼロとして報告しない。

## 出力を判定する

- `inference` が `fisher_two_sided_holm` の場合は、各比較の2×2表から [SciPyのFisher正確検定](https://docs.scipy.org/doc/scipy-1.16.2/reference/generated/scipy.stats.fisher_exact.html) の両側p値 `p_fisher_two_sided` を計算し、全比較を対象に [Holm法](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html) で補正した `p_holm` を表示する。群間差の大きさは `difference_a_minus_b` で見る。因果関係や母集団への一般化には別途設計の検討が必要。
- `withheld` の場合は全比較について件数・比率・比率差だけを返す。`reasons` に `independence_unverified`（独立性を確認できない比較あり）、`incomplete_family`（予定件数に不足）、`p_out_of_numeric_range`（数値精度の限界）のいずれかが入る。検定できなかったことを「差がない」と解釈しない。
- 形式の誤り、重複IDや不正な件数は終了コード2。部分的な結果は出力しない。

## 比較計画の範囲を宣言する（v2.2）

Holm 補正は比較の族の大きさで決まる。族を後から分けると補正が弱くなるため、入力に研究全体の比較計画を `scope` として書く。

```json
{"family": "Main", "planned_count": 2,
 "scope": {"comparisons": ["c1", "c2"]},
 "comparisons": [...]}
```

- `scope.comparisons` は研究で計画した比較IDのすべて。この族のIDを必ず含む。
- 族が計画の一部だけなら、事前に別の族と決めていた根拠を `scope.basis`（20〜500字）に書く。根拠は本文に出る（`separate_family_declared`）。
- 根拠のない分割は推論を保留する（`family_split_without_basis`、要確認）。
- `scope` がなければ補正済みの結果を確証的な結論として扱わない（`family_scope_undeclared`、要確認）。本文にもその旨が出る。
- `--family-plan` で族をまとめた場合は、その計画が `scope` になるため追加の入力は要らない。
- 計画が本当に事前に決まっていたかは、この入力だけでは確かめられない。事前登録の記録と照合する。

## 手法の判断が分かれる場合（v2.2）

対応のある2値データでは、正確McNemar検定のHolm補正後のp値と、保守的な対応差の区間の判断が分かれることがある（例: 対応表 [40, 15, 5, 40] で p = 0.0414、区間 [-0.0434, 0.2342]）。

- 分かれた比較には `methods_disagree: true` を付け、警告 `methods_disagree`（要確認）を出す。
- 本文には両方の結果と、方向を主張しないことを書く。都合のよい方だけを残さない。
