# タスクリスト

- [x] requirements.md / design.md の作成
- [x] `CLAUDE.md` / `CLAUDE.local.md.example` の作成
- [x] `.claude/settings.json` / `.claude/hooks/*.sh` / `.claude/skills/*` (6個) の作成
- [x] `.githooks/pre-commit` / `pyproject.toml` の作成
- [x] `Makefile` / `docker-compose.yml` / `infra/docker/python/Dockerfile` / `.gitignore` の更新
- [x] `docs/product-requirements.md` / `workflow.md` / `glossary.md` / `docs/dev/*` の作成(development-guidelines.mdのログ設計ルール含む)
- [x] `docs/dev/design/` / `docs/dev/sequence/` のテンプレート・`update`フロードキュメントの作成
- [x] `src/tests/unit/test_video_service.py` の作成(シードテスト)
- [x] 検証: `docker-compose build` → `make up` → `make lint`/`format-check`/`test`/`check` → `make down`(実機で発覚した3件の不具合は`blockers.md`/`decisions.md`に記録し、設計側を修正済み)

## 完了条件

- [x] 上記全項目が完了し、`make test`がDocker上で実際に成功する(カバレッジ39.22%、暫定基準35%をクリア)。`make lint`/`make format-check`/`make check`も実際に動作することを確認済み(既存コードの未整形・lint違反は既存債務として検出されるが、これは設計通りの挙動であり、ステージ済みファイルのみを見る`.githooks/pre-commit`は妨げられない)。

## 次回以降のタスク(今回のスコープ外)

- 既存コード(`controllers/`・`services/`・`repositories/`)のクリーンアーキテクチャ整備・本格的なリファクタ
- カバレッジ`fail_under`を35%→80%まで段階的に引き上げる(3サービス・3リポジトリへのテスト追加)
- 既存コードへの`ruff check`/`ruff format`適用(`make lint`/`make format-check`で検出された既存債務。一括整形するか、触れたファイルから順次整形するかは着手時に判断する)
- `git config core.hooksPath .githooks`の有効化(ユーザー自身の判断で実行)
- ログ設計で見つかった既知のギャップの実装修正:
  - 各`FileHandler`の`mode: 'w'`(実行ごとの上書き)を見直す(タイムスタンプ付きファイル名・追記モード等)
  - `gss_video_repository.py`の`print()`直書き箇所を`logger_pro`経由に統一する
  - `logger.py`の`setup_logging`の`default_level=logging.info`を`logging.INFO`に修正する
- yt-analysisの機能拡充(ユーザーの最終目標)
