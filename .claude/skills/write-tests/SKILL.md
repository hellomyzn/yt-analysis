---
name: write-tests
description: 本プロジェクト(yt-analysis)のテスト方針に沿って、指定したクラス/メソッドのpytestテストを作成する
---

対象(`$ARGUMENTS`)のpytestテストを、[development-guidelines.md](../../../docs/dev/development-guidelines.md)の「テスト方針」に従って作成してください。

## 配置の判断

- `src/tests/unit/`: モック不要な純粋関数・クラス(例: `VideoService.get_csv_next_id`/`get_gss_next_id`のような`@classmethod`)。
- `src/tests/service/`: service層(`VideoService`/`SearchKeywordService`/`SubscriptionService`)。コンストラクタ内で生成される`repositories/`(`JsonVideoRepository`/`CsvVideoRepository`/`GssVideoRepository`)を`unittest.mock.MagicMock`でモックし、分岐(新規動画の抽出条件、広告/取得不能データの除外等)を検証する。
- `controllers/`: `services/`をモックし、呼び出し順・標準出力への表示内容を検証する。

## ケース設計(必須)

- 正常系: 最低2ケース
- 異常系(例外系): 最低2ケース(`None`や想定外の型を渡した場合も対象に含める)
- 境界値: 該当する場合は最低1ケース(空リスト・空文字列、視聴履歴データに`details`(広告)や`subtitles`欠落(取得不能)が含まれる場合等)

### 呼び出し時の書き方(推奨)

分岐が多い関数・条件が複雑な関数をテストする際は、`$ARGUMENTS`で対象を指定するだけでなく、正常系・異常系・境界値それぞれで網羅してほしい具体的なケースを列挙すると、意図したケースの抜け漏れが減る。例:

```
services/video_service.py の VideoService.retrieve_videos のユニットテストを生成してください。
以下のケースを網羅すること:
【正常系】
- 正常な視聴履歴が複数件ある
- 広告(detailsキーを含む)が正しく除外される
【異常系】
- subtitlesキーが無いデータ(取得不能)が正しく除外される
- titleがWatchedで始まらないデータが除外される
【境界値】
- 視聴履歴が0件
```

テストファイル名は既存の命名(`test_<対象モジュール名>.py`)に合わせ、既存ファイルがあれば新規ファイルを作らず追記する。

## 安全ルール

- `GssVideoRepository`はコンストラクタで実際のGoogle Sheets APIに接続する(`Credentials.from_service_account_file`)ため、サービス層・コントローラ層のテストでは**必ずモックする**。実際のサービスアカウントJSON・スプレッドシートに接続・書き込みするテストは書かない。
- `CsvVideoRepository`のファイルI/Oを直接検証するテストを書く場合は、`monkeypatch`で書き込み先パスを`tmp_path`配下に差し替え、実データ(`src/src/data/videos.csv`)を書き換えない。

## 完了確認

テスト追加後、`make up`が起動していることを確認してから`make test`を実行し、追加したテストが通ること・対象ファイルのカバレッジが向上していることを確認してから報告してください。
