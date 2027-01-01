---
name: tech-debt-review
description: 本プロジェクト(yt-analysis)の設計・リファクタリング候補・テスト戦略・技術的負債を定期的に棚卸しする(レビューのみ、実装はしない)
---

以下4観点で現状を棚卸しし、レポートしてください。**このSkillはレビューのみを行い、コード変更は行いません。** 対応が必要な指摘が見つかった場合は、個別に実装するのではなく「対応が必要な項目一覧」として報告し、まとまった作業になりそうなら`.steering/[YYYYMMDD]-[作業タイトル]/`を新規作成して着手することをユーザーに提案してください(`CLAUDE.md`の開発プロセスに従う)。

## 1. 設計レビュー

- [development-guidelines.md](../../../docs/dev/development-guidelines.md)の「レイヤーの責務」(`controllers/` → `services/` → `repositories/`)に違反する直接呼び出しが無いか(`controllers/`から`repositories/`を直接呼ぶ等)。
- 各`Service`/`Repository`が`config/config.ini`を自前で`ConfigParser().read()`して読んでおり、設定読み込みロジックが重複している(`video_service.py`・`search_keyword_service.py`・`subscription_service.py`・`json_video_repository.py`・`csv_video_repository.py`・`gss_video_repository.py`の6箇所)。この重複が新たに増えていないか、共通化すべき規模になっていないかを確認する。
- `repositories/videos/`のような「外部API(Google Sheets)」「ファイルI/O(JSON/CSV)」が混在する境界に、新たにProtocol化すべき依存が増えていないか(過度な抽象化を避ける既存方針を優先しつつ判断する)。

## 2. リファクタリング候補

- `GssVideoRepository.add()`はGoogle Sheets APIを1セルずつ呼ぶ(`update_cell`)ため、行単位での`batch_update`等への置き換え余地が無いか確認する(API呼び出し回数がレート制限に直結するため)。
- 重複ロジック(複数ファイルで同じ処理が再実装されている箇所、例: Takeoutのタイムスタンプ文字列パース `w['time'].replace("T", " ").strip("Z").split('.')[0]` が`video_service.py`・`search_keyword_service.py`の両方に存在する)。
- 推測のリファクタリング提案はしない。実際のコードを読んで具体的な箇所(ファイル:行)を指摘する。

## 3. テスト戦略の確認

- `make up`でコンテナを起動した上で`make test`(`pytest --cov --cov-report=term-missing`)を実行し、カバレッジが`pyproject.toml`の`fail_under`を割っていないか、割っている場合はどのモジュールか。
- 新しく追加されたrepository/service/controllerに、正常系/異常系/境界値が揃っているか([development-guidelines.md](../../../docs/dev/development-guidelines.md)「テスト方針」参照)。
- `fail_under`は移行当初のブートストラップ値である(`.steering/20270101-adopt-claude-dev-environment/tasklist.md`参照)。テストが増えてきたタイミングで引き上げを提案する。

## 4. 技術的負債の棚卸し

- `TODO`/`FIXME`コメント(例: `video_service.py`の`# TODO: test case for if there is no data on csv`)の現状を確認する。
- [development-guidelines.md](../../../docs/dev/development-guidelines.md)「ログ設計ルール」の既知のギャップ(`mode: 'w'`上書き、`print()`直書き、`setup_logging`のデフォルトレベル引数バグ)が未対応のまま残っていないか確認する。
- 依存ライブラリ(`gspread`, `google`, `jupyterlab`)のメンテナンス状況に懸念が無いか(具体的なバージョン・CVEの調査は`/dependency-audit`に任せ、ここでは「調査が必要そうな兆候」の指摘に留める)。

## 報告形式

4観点それぞれについて「問題なし」または「指摘事項(ファイル:行、具体的な内容、対応要否)」を箇条書きで報告する。対応が必要な項目は優先度(今すぐ/次回でよい)を添える。
