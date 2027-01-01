# 設計・検証アプローチ

## 主な設計判断

1. **lint/testはDocker内で実行する**: yt-analysisは`docker-compose exec python3 ...`でしかPythonを動かさない(kindle2jpegのような「ホストでpytest」という前提が無い)。`.githooks/pre-commit`・`Makefile`のlint/testターゲットは`docker-compose exec -T python3 python -m ruff/pytest`で実行する。コミット前に`make up`でコンテナが起動している必要がある。
2. **`pyproject.toml`をコンテナ内から見えるようにする**: `docker-compose.yml`は元々`./src`しか`/opt/work`にマウントしていなかった。リポジトリ直下に置く`pyproject.toml`をコンテナから見えるよう、`./pyproject.toml → ${WORKDIR}/pyproject.toml`のbind mountを追加した(設定の単一ソースをリポジトリ直下に保つため)。
3. **`cli/`層は導入しない**: kindle2jpegは複数CLI(`template`/`pdf`/`status`等)を持つため`cli/`層があるが、yt-analysisは`main.py`1本のバッチ実行のみ。`development-guidelines.md`には実態通り(`main.py → controllers/ → services/ → repositories/`、`cli/`層なし)を記載した。
4. **カバレッジゲートはブートストラップする**: 既存テストが0件の状態で`fail_under=80`にすると`make test`が即失敗するため、`fail_under=35`(シードテスト追加後の実測39%に安全マージンを見た値)から開始する。80%到達は次回以降のタスク。
   - 実装時に判明した点: `pytest-cov`は`[tool.coverage.report] fail_under`を自動では見ない。明示的に`--cov-fail-under`を渡す必要があったため、`Makefile`の`test`ターゲットで`pyproject.toml`から`grep`して渡すようにした([development-guidelines.md](../../docs/dev/development-guidelines.md)参照)。
5. **Git nativeフック(`.githooks/pre-commit`)の有効化は手動のまま**: kindle2jpeg同様、`git config core.hooksPath .githooks`は自動実行しない。一方`.claude/settings.json`のhookは配置した時点でClaude Code経由のGit commitに即効く。
6. **seedテストを最小限追加する**: pytestはテスト0件だとexit code 5(no tests collected)でゲートが即失敗するため、`VideoService.get_csv_next_id`/`get_gss_next_id`(副作用の無い`@classmethod`)への最小限のunit testを追加した。「テスト充実」の前倒しではなく、ゲートを機能させるための最小シード。

## ログ設計ルールの調査結果

`src/utils/logger.py`・`src/config/logging_config.yaml`を調査し、以下を`docs/dev/development-guidelines.md`の「ログ設計ルール」に明文化した。

- `production`ロガー(`debug/info/warning/error`の各`FileHandler` + `RotatingFileHandler`の`root_file_handler`、`src/logs/`配下)と`console`ロガー(標準出力のみ)の2系統が既に定義されている。
- フォーマットは`[LEVEL] [time] name {path@func:line} : message`。
- 各`FileHandler`は`mode: 'w'`(**実行のたびに上書き**)。ローテーションがあるのは`root_file_handler`のみ。

### 既知のギャップ(今回は修正せず、ドキュメント化と次回タスク化のみ)

- (a) 全ハンドラが`mode: 'w'`で毎回上書きのため、`make run`を連続実行すると前回分のログが消える。
- (b) `gss_video_repository.py`のエラーハンドリングの一部が`print()`直書きで`logger_pro`を経由していない。
- (c) `logger.py`の`setup_logging`の`default_level=logging.info`はレベル定数(`logging.INFO`)ではなく関数オブジェクトを渡してしまっている(設定ファイルが存在する限り通らない経路だが、フォールバック時にバグる)。

## 検証方法

1. `docker-compose build`(Dockerfileへのruff/pytest追加を反映)
2. `make up`
3. `make lint` / `make format-check` / `make test` / `make check` を実行し、新設ターゲットが実際に動作することを確認
4. `make down`
