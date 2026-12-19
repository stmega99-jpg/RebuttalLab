# Edits for the public release / 公開にあたっての編集記録

2026-12-19. The repository was first published as the v2.2 r3.1 review candidate, unchanged. The edits below were made for the public release only. No code, test or evaluation file was changed, and the test suite gives the same result (429 tests pass with the network blocked).

2026年12月19日。最初の公開は v2.2 r3.1 候補版のままだった。以下は公開のための編集で、コード・テスト・評価ファイルは変えていない（通信を遮断したテストは変更前と同じ429件合格）。

| File / ファイル | Edit / 編集 |
|---|---|
| LICENSE | Added (MIT, copyright stmega99-jpg). / MIT ライセンスを追加（著作権者 stmega99-jpg）。 |
| README.md | Now the English README, built around plain Python commands; an AI agent is optional. Adds the Context.dev own-key note, the ambassador disclosure in English and Japanese, a "not an official Context.dev product" statement, and the license. / 英語の README に変更。Python のコマンドを中心に構成し、AIエージェントは任意の扱い。Context.dev の各自キーの説明、日英のアンバサダー開示、公式製品ではない旨、ライセンスを追加。 |
| README.ja.md | The former README.md (Japanese). Agent-neutral wording; the r3.1 default `claim_screening: all` corrected (the old text said `cues`); same Context.dev and license sections. / 旧 README.md（日本語）。エージェントに依存しない書き方に変更。`claim_screening` の既定を r3.1 の実装どおり `all` に訂正（旧記述は `cues`）。Context.dev とライセンスの節を追加。 |
| AGENTS.md, STUDY.md, SCHOLAR.md, REPLAY.md | Agent-neutral wording in AGENTS.md; references to the Japanese README now point to README.ja.md. / AGENTS.md をエージェントに依存しない書き方に。日本語 README への参照先を README.ja.md に変更。 |
| R1.md, R2.md, R3.md | The independent auditor's nickname was replaced with the generic term "独立監査担当" (independent auditor), in four places. The original records are kept privately. / 独立監査の担当者の呼称を一般表記「独立監査担当」に置き換えた（4か所）。元の記録は非公開の原本として保管している。 |
| .gitignore, RELEASE-FILES.txt | The allow-list now matches the released files (it had not been updated since r1). Everything else, including case folders, manuscripts, reviews and keys, stays excluded. / 許可リストを公開ファイルと一致させた（r1 以来更新されていなかった）。案件フォルダ・原稿・査読・鍵などそれ以外は引き続き追跡しない。 |
