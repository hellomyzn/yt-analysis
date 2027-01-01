# <処理フロー名> — <一言で何をする処理か>

[← 設計書一覧](./README.md)

> この`_template.md`は新しい設計書を書く際の雛形(空のテンプレート)。新規作成時は本ファイルを`<フロー名>.md`としてコピーし、`README.md`の一覧表にも1行追加すること。

## 概要

- **Makefileコマンド**: `make <target>`
- **実行環境**: コンテナ(`docker-compose exec python3 ...`。本プロジェクトは全処理がコンテナ内でのみ実行される)
- **目的**: この処理が何を入力に何を行い、何を出力/副作用として残すかを2〜3行で書く。冪等性(再実行した場合に何が起きるか)があれば明記する。

## 引数・オプション

引数が無い場合は「引数なし」とだけ書く。

## 依存関係

- `main.py` → `controllers/<name>_controller.py`(`<XxxController>.<主要メソッド名>`) → `services/<name>_service.py`(`<XxxService>.<主要メソッド名>`) → 呼び出す`repositories/`とその中の主要メソッド
- 外部サービス呼び出し(Google Sheets API等)があれば明記。無ければ「外部サービス呼び出しなし」と書く
- 参照する`config/config.ini`のセクション・キーがあれば列挙する

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。該当するステップが無い場合は「(該当なし)」とその理由を書く。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `main.py` | `controllers/`の1メソッドを呼ぶだけ |
| 2. バリデーション | | 形式チェック・ドメイン固有の入力チェックをどこで行っているか |
| 3. ビジネスロジック | `services/<name>_service.py:<主要メソッド>()` | 処理の本体(分岐・ループ・外部呼び出しの要点) |
| 4. データ書き込み | `repositories/<name>_repository.py:<書き込みメソッド>()` | ファイルシステム/Google Spreadsheet等への書き込み内容 |
| 5. レスポンス組み立て | `controllers/<name>_controller.py` | 結果をもとに何をログ出力・標準出力するか |

## シーケンス図

[sequence/<name>.md](../sequence/<name>.md)
