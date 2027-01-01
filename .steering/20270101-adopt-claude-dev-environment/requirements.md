# 要求内容

## 背景

`~/projects/kindle2jpeg`には、`CLAUDE.md`・`.claude/`(hooks・skills)・`.githooks/`・`docs/`・`.steering/`からなるClaude Codeとの協働ルール一式が既に育っている。yt-analysis(Google Takeoutの視聴履歴・検索履歴・登録チャンネルのJSONを取り込み、新規動画をCSV・Google Spreadsheetへ差分追記するパイプライン。`main.py → controllers/ → services/ → repositories/`構成、Docker専用実行)には同等のものが一切ない。

ユーザーの最終目標は「ドキュメント整備 → リファクタ → テスト充実 → Claude開発環境充実 → 機能拡充」だが、本作業はそのうち「ルール・ドキュメント・品質ゲートの枠組みを用意する」部分に限定する。

## やりたいこと

- kindle2jpegの`CLAUDE.md`/`.claude/`/`.githooks/`/`docs/`/`.steering/`の枠組みをyt-analysisに移植する。ただし中身はそのままコピーせず、yt-analysisの実態(Google Takeout/CSV/GSS、`cli/`層が無い単一エントリポイント、lint/testツール未導入、Docker専用実行)に合わせて書き直す。
- ログ設計(kindle2jpegの開発ガイドラインにある「ログ設計ルール」相当)をyt-analysisの実装(`src/utils/logger.py`・`src/config/logging_config.yaml`)の実態調査に基づいてきちんと文書化する。
- 今回スコープ外にする作業(既存コードのリファクタ本体、カバレッジ80%到達、`core.hooksPath`の有効化、機能拡充)は次回以降のタスクとして`tasklist.md`に明記する。

## 成功の定義

- `CLAUDE.md`・`.claude/settings.json`・hooks(2本)・skills(6個)・`.githooks/pre-commit`・`pyproject.toml`・`docs/`一式・本steeringディレクトリが揃っている。
- `make lint`/`make format`/`make format-check`/`make test`/`make check`が新設され、Docker経由で実際に動作する(`docker-compose build`→`make up`→各ターゲット実行で確認)。
- pytestが最低限のシードテスト(`VideoService`の純粋な`@classmethod`)を検出・実行し、空コレクションで失敗しない。
- `development-guidelines.md`に、現状のログ実装の実態・レベル使い分け・既知のギャップが明文化されている。

## 詳細設計

設計の全文は承認済みプラン(`/Users/myzn/.claude/plans/luminous-percolating-rainbow.md`)を参照。要点は`design.md`に転記する。
