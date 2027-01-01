# 設計書 一覧

本ディレクトリは、`src/controllers/`配下の各処理フローの設計書(引数・依存関係)を記載する。利用者目線の操作手順は[../workflow.md](../workflow.md)、全体構成は[../dev/architecture.md](../dev/architecture.md)を参照。各処理フローの詳細な呼び出し順(シーケンス図)は[../sequence/](../sequence/)配下。

| Makefileコマンド | エントリポイント | 設計書 | シーケンス図 | 概要 |
|---|---|---|---|---|
| `make run` | `main.py` → `YtAnalysisController.update()` | [update.md](./update.md) | [sequence/update.md](../sequence/update.md) | Takeout視聴履歴を取り込み、新規動画をCSV・Google Spreadsheetへ追記する(検索履歴・登録チャンネルは現状取得のみ) |

## 各設計書の「データフロー」節について

各設計書の「依存関係」節は呼び出し関係を一列で示すだけなので、入力を受け取ってから出力を返すまで、処理のどの段階で何が起きているかを追いやすいように「データフロー」節を設けている。本プロジェクトはHTTP API・DBを持たないバッチ処理ツールのため、一般的なWebアプリのAPI仕様書にあるようなトレース観点(ルーティング/バリデーション/ビジネスロジック/DB書き込み/レスポンス組み立ての5段階)を、下表のように読み替えて適用している。

| 観点 | 本プロジェクトでの対応 |
|---|---|
| 1. ルーティング | `main.py`。対応する`controllers/`の1メソッドを呼ぶだけ。 |
| 2. バリデーション(入力チェック) | 独立したバリデーション層・argparseは無い(コマンドライン引数を取らない)。ドメイン固有の入力チェック(データ欠落の除外等)は`services/`側の最初の分岐で行っている。 |
| 3. ビジネスロジック | `services/<name>_service.py`の主要メソッド本体。 |
| 4. データベースへの書き込み | DBは無いため、ファイルシステムへの書き込み(CSV追記)・Google Sheets API経由の送信と読み替える(`repositories/`配下)。 |
| 5. レスポンスの組み立て | `controllers/<name>_controller.py`。結果をもとに何をログ出力・標準出力するかを決定する(HTTPレスポンス・終了コードに相当するものは持たない)。 |

新しい設計書を書く際は[_template.md](./_template.md)を雛形として使う。
