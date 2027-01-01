# update — Takeoutデータの取り込みとCSV/GSSへの差分追記

[← 設計書一覧](./README.md)

## 概要

- **Makefileコマンド**: `make run`(内部で`make up` → `python main.py` → `make down`を実行)
- **実行環境**: コンテナ(`docker-compose exec python3 bash -c "python main.py"`)
- **目的**: Google Takeoutの視聴履歴(JSON)・検索履歴(JSON)・登録チャンネル(CSV)を読み込み、視聴履歴のうち未取り込みの新規動画のみをCSV・Google Spreadsheetへ連番IDを振って追記する。検索履歴・登録チャンネルは現状取得のみで永続化は行わない([architecture.md](../dev/architecture.md)「技術的制約・既知のリスク」参照)。再実行しても、既に追記済みの動画は重複追記されない(CSVの最新日時より新しいものだけを抽出するため)。

## 引数・オプション

引数なし。

## 依存関係

- `main.py` → `controllers/yt_analysis_controller.py`(`YtAnalysisController.update()`) → `services/video_service.py`(`VideoService.retrieve_videos()`・`retrieve_new_videos()`・`add_new_videos()`)、`services/search_keyword_service.py`(`SearchKeywordService.retrieve_search_keywords()`)、`services/subscription_service.py`(`SubscriptionService.retrieve_subscription()`)
- `VideoService`が呼ぶrepository: `repositories/videos/json_video_repository.py`(`JsonVideoRepository.get_all()`)、`repositories/videos/csv_video_repository.py`(`CsvVideoRepository.get_latest_video()`・`add()`)、`repositories/videos/gss_video_repository.py`(`GssVideoRepository.retrieve_column_values()`・`add()`)
- 外部サービス呼び出し: Google Sheets API(`gspread`、`GssVideoRepository`経由)
- 参照する`config/config.ini`: `[LOG] LOG_CONFIG_PATH`、`[PATH] WATCH_HISTORY` / `SEARCH_HISTORY` / `SUBSCRIPTION_HISTORY`、`[GSPREAD] JSONF_PATH` / `SPREADSHEET_KEY` / `SPREADSHEET_NAME_VIDEO`

## データフロー

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `main.py` | `YtAnalysisController().update()`を呼ぶだけ |
| 2. バリデーション | `services/video_service.py:VideoService.retrieve_videos()` | 視聴履歴JSONの各要素について、`details`キーを持つもの(広告)・`subtitles`キーを持たないもの(取得不能)・タイトルが`Watched`で始まらないもの・`Answered survey question`を除外する。タイトルは`normalize_title()`で改行・連続空白を単一スペースに正規化する(Issue #1) |
| 3. ビジネスロジック | `services/video_service.py:VideoService.retrieve_new_videos()` | CSVの最新日時(`CsvVideoRepository.get_latest_video()`)より新しいタイムスタンプの動画のみを抽出する |
| 4. データ書き込み | `services/video_service.py:VideoService.add_new_videos()` → `repositories/videos/csv_video_repository.py:CsvVideoRepository.add()` / `repositories/videos/gss_video_repository.py:GssVideoRepository.add_many()` | CSV・GSSそれぞれ独立に次のIDを採番し(`get_csv_next_id()`/`get_gss_next_id()`)、CSVは1件ずつ、GSSは新規動画をまとめて1回の`update()`呼び出しで追記する(Issue #6/#12) |
| 5. レスポンス組み立て | `controllers/yt_analysis_controller.py:YtAnalysisController.update()` | 新規動画が無い場合は`print("there is no new videos")`。結果はログ(`logger_pro`)・標準出力のみで、HTTPレスポンス・終了コードに相当するものは無い |

## シーケンス図

[sequence/update.md](../sequence/update.md)
