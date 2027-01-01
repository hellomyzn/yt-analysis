# CLAUDE.md (プロジェクトメモリ)

## 概要

本プロジェクトは、Google Takeout(Googleアカウントのデータエクスポート)から取得した**視聴履歴・検索履歴・登録チャンネル**のJSONを取り込み、未取り込みの新規動画をCSV・Google Spreadsheet(GSS)へ差分追記する**個人用データ収集パイプライン**です。開発を進めるうえで遵守すべき標準ルールをここに定義します。

- **技術スタック**: Python 3(`src/`配下、`controllers/` → `services/` → `repositories/`の3層構成) + Docker(`docker-compose exec`経由でのみ実行、ホストに直接Pythonをインストールしない)+ Google Sheets API(`gspread`)。DBは使わず、JSON(Takeoutの生データ)・CSV(`src/src/data/`配下)・GSS(Google Spreadsheet)が永続化先。詳細は[architecture.md](./docs/dev/architecture.md)参照。

### よく使う開発コマンド

| コマンド | 内容 |
|---|---|
| `make up` | コンテナをビルド・起動(以降のコマンドの前提) |
| `make run` | コンテナ起動 → `python main.py`実行 → コンテナ停止 |
| `make down` | コンテナ停止 |
| `make python` | コンテナへのシェルログイン(`docker-compose exec python3 bash`) |
| `make lint` | `ruff check`(コンテナ内、要`make up`) |
| `make format` / `make format-check` | `ruff format`の適用 / 整形崩れの検出のみ |
| `make test` | `pytest --cov`実行(カバレッジ`fail_under`未満で失敗。現状ブートストラップ中の暫定値、[development-guidelines.md](./docs/dev/development-guidelines.md)「品質ゲート」参照) |
| `make test-integration` | 実際のGoogle Sheets APIへアクセスする統合テストを実行(要`config.ini`の`[GSPREAD_TEST]`、[development-guidelines.md](./docs/dev/development-guidelines.md)「テスト方針」参照)。`make test`には含まれない |
| `make check` | `lint` + `format-check` + `test`をまとめて実行 |

> **注**: 2027-01-01のlint/testツール導入時点で`src/`全体への一括整形は行っていないため、`make lint`・`make check`は既存コードの違反が原因で現状必ず失敗する(想定どおりの挙動であり原因不明のバグではない)。新規コミットの品質は`.githooks/pre-commit`(ステージ済みファイルのみ対象)で担保する。詳細は[development-guidelines.md](./docs/dev/development-guidelines.md)「品質ゲート」参照。

コーディング規約・レイヤーの責務・テスト方針・ログ設計・Git規約等は[development-guidelines.md](./docs/dev/development-guidelines.md)を参照。

## プロジェクト構造

### ドキュメントの分類

#### 1. 永続的ドキュメント(`docs/`)

パイプライン全体の「**何を作るか**」「**どう作るか**」を定義する恒久的なドキュメント。基本方針が変わらない限り更新しません。プロダクト・利用者向けドキュメントと、処理フローごとの設計書・シーケンス図は`docs/`直下、それ以外の開発者向け技術ドキュメント(全体構成・リポジトリ構造・開発ガイドライン)は`docs/dev/`配下に分けます。

**`docs/`直下**

- **product-requirements.md** - プロダクト要求定義書(目的・動機、やりたいこと一覧、成功の定義、制約)
- **workflow.md** - 運用ワークフロー(Google Takeoutエクスポート→取り込みの操作フローをMermaidで記載)
- **glossary.md** - 用語集(Takeout、GSS、視聴履歴/検索履歴/登録チャンネル等、本プロジェクト特有の用語定義)
- **design/** - 処理フローごとの設計書(`design/README.md`に一覧)
- **sequence/** - シーケンス図(Mermaidでの処理フロー)

**`docs/dev/`配下(開発者向け技術ドキュメント)**

- **architecture.md** - 技術仕様書(構成図、技術選定、技術的制約・リスク)
- **repository-structure.md** - リポジトリ構造定義書(フォルダ・ファイル構成、ファイル配置ルール)
- **development-guidelines.md** - 開発ガイドライン(コーディング規約、命名規則、ログ設計、Git規約、品質ゲート)

#### 2. 作業単位のドキュメント(`.steering/[YYYYMMDD]-[作業タイトル]/`)

特定の作業における「**今回何をするか**」を定義する一時的なステアリングファイル。作業完了後も参照用として保持し、新しい作業では新しいディレクトリを作成します。

- **requirements.md** - 今回の作業の要求内容
- **design.md** - 実装・検証アプローチ
- **tasklist.md** - タスクリストと進捗状況
- **blockers.md** - (オプション) 問題・障害の記録
- **decisions.md** - (オプション) 重要な決定事項の記録

### ステアリングディレクトリの命名規則

```
.steering/[YYYYMMDD]-[作業タイトル]/
```

例: `.steering/20270101-adopt-claude-dev-environment/`

## 開発プロセス

### 新しい作業に着手するとき

1. `.steering/[YYYYMMDD]-[作業タイトル]/` を作成
2. `requirements.md` → `design.md` → `tasklist.md` の順に作成(大きな方針転換を伴う場合は都度確認を挟む)
3. 変更が`docs/`の恒久的な方針に影響する場合は該当ファイルを更新
4. `main`から`feature/[YYYYMMDD]-[作業タイトル]`ブランチを作成する(steeringディレクトリ名とブランチ名を一致させ、追跡しやすくする。ブランチ運用の詳細は[development-guidelines.md](./docs/dev/development-guidelines.md)「Git規約」参照)
5. `tasklist.md` に基づいて実装・検証を進める(コミットは小さく区切り、1コミット=1変更の粒度を保つ)
6. 実装完了後、`feature/[YYYYMMDD]-[作業タイトル]` → `main`へのPull Requestを作成する
7. 実装したエージェントとは別のエージェント(fork不可。独立した視点を保つため新規セッションで起動する)で`.claude/skills/pr-review/SKILL.md`(`/pr-review`)を実行し、PRをレビューする
8. レビューの指摘に対応し、問題が無くなった時点で`main`にマージする。`main`へのマージはユーザー自身が判断・実行する(都度確認する。AIが自動でマージしない)

上記4・6のブランチ作成・PR作成は、このワークフロー自体が事前承認された標準プロセスであるため、都度確認を挟まずに進めてよい。ただし`main`ブランチへのマージ・push、および`force push`等の破壊的操作は、本ルールでは事前承認されない(都度確認する)。

**軽量な例外(ブランチ・PR不要なケース)**: コード・永続ドキュメント(`docs/`)の変更を一切伴わない、`.steering/`配下の記録更新のみは、上記1〜8のフル手順を省略してよい。ただし`main`への直接コミットになるため、都度ユーザーに確認してから行う。コード変更や`docs/`の恒久的な方針変更を伴う場合はこの例外を適用せず、通常のフル手順に従う。

### 作業中に失敗・問題が発生したとき

対象の作業ディレクトリ(`.steering/[YYYYMMDD]-[作業タイトル]/`)に以下を記録する。過去の失敗・判断の経緯を後から追えるようにするためのログであり、省略しない。

1. `blockers.md` に、発生した問題・症状・調査で分かった根本原因を記録する(ファイルが無ければ新規作成)
2. その問題への対応として下した決断を `decisions.md` に記録する(決定日・背景・検討した選択肢・採用理由を含める)
3. `blockers.md`と`decisions.md`は相互に関連付けて、後から経緯を追えるようにする
4. 対応が`Makefile`やパイプラインスクリプトの恒久的な挙動変更を伴う場合は、変更後に実機で簡単な動作確認を行ってから記録を完了とする

### 指示範囲外への波及リスクとAI出力のレビュー原則

AIは指示された範囲内では正確に処理を実行する一方、指示されていない別モジュールへの波及までは自動でカバーしきれない(対象モジュール単体のテストが通過していても、呼び出し元のシグネチャ変更で統合時に壊れうる)。AIが変更したコード(自分自身の変更・subagentへの委譲結果の両方を含む)は鵜呑みにせず、必ず差分を確認し、影響範囲や変更の妥当性をレビューする。

PRのレビュー観点・手順は`.claude/skills/pr-review/SKILL.md`に集約した(重複管理を避けるため、ここには転記しない)。レビューで見つかった不整合への対応として下したルール変更は、本ファイル・`docs/`・`pr-review` Skillのうち適切な場所に反映し、再発防止を定着させる。

## 注意事項

- 本ツールは個人利用(非営利・非商用)限定。
- **Google認証情報は絶対にコミットしない**: `src/config/config.ini`(GSSサービスアカウントJSONパス・スプレッドシートキーを含む)・サービスアカウントJSON本体は`.gitignore`で除外済み。AIに内容を貼り付けさせる・入力させることもしない。
- **外部API(Google Sheets API)のレート制限**: `GssVideoRepository.add()`は1セルずつ`update_cell`を呼ぶため、レート制限(`APIError`)・接続断(`ConnectionError`)に遭遇しうる。新しい外部API呼び出しを追加する際は、事前にレート制限・クォータを調べ、現状の60秒待機+リトライのようなフォールバックを踏襲する。
- `.steering/`のディレクトリ名は日付と作業タイトルで明確に識別できるようにする。
- 永続的ドキュメント(`docs/`)と作業単位のドキュメント(`.steering/`)を混同しない。
- lint/testはDocker経由でのみ実行できる(ホストにruff/pytestは入れない)。`make lint`/`make test`等を実行する前に`make up`でコンテナが起動していることを確認する。
