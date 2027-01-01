# update — Takeoutデータの取り込みとCSV/GSSへの差分追記

[← 設計書一覧](./README.md)

## 概要

- **Makefileコマンド**: `make run`(内部で`make up` → `python main.py` → `make down`を実行)
- **実行環境**: コンテナ(`docker-compose exec python3 bash -c "python main.py"`)
- **目的**: Google Takeoutの視聴履歴(JSON)・検索履歴(JSON)・登録チャンネル(CSV)を読み込み、視聴履歴・検索履歴のうち未取り込みの新規データのみをCSV・Google Spreadsheetへ連番IDを振って追記する。登録チャンネルは現状取得のみで永続化は行わない([architecture.md](../dev/architecture.md)「技術的制約・既知のリスク」参照)。再実行しても、既に追記済みの動画・検索キーワードは重複追記されない(CSVの最新日時より新しいものだけを抽出するため)。

## 引数・オプション

引数なし。

## 依存関係

- `main.py` → `controllers/yt_analysis_controller.py`(`YtAnalysisController.update()`) → `services/video_service.py`(`VideoService.retrieve_videos()`・`retrieve_new_videos()`・`add_new_videos()`)、`services/search_keyword_service.py`(`SearchKeywordService.retrieve_search_keywords()`・`retrieve_new_search_keywords()`・`add_new_search_keywords()`)、`services/subscription_service.py`(`SubscriptionService.retrieve_subscription()`)
- `VideoService`が呼ぶrepository: `repositories/videos/json_video_repository.py`(`JsonVideoRepository.get_all()`)、`repositories/videos/csv_video_repository.py`(`CsvVideoRepository.get_latest_video()`・`add()`)、`repositories/videos/gss_video_repository.py`(`GssVideoRepository.retrieve_column_values()`・`add()`)
- `SearchKeywordService`が呼ぶrepository: `repositories/search_keywords/csv_search_keyword_repository.py`(`CsvSearchKeywordRepository.get_latest_search_keyword()`・`add()`)、`repositories/search_keywords/gss_search_keyword_repository.py`(`GssSearchKeywordRepository.retrieve_column_values()`・`add_many()`)。検索履歴JSONの読み込みは`SearchKeywordService`自身が行う(動画のような専用`Json*Repository`は無い)
- 外部サービス呼び出し: Google Sheets API(`gspread`、`GssVideoRepository`・`GssSearchKeywordRepository`経由)
- 参照する`config/config.ini`: `[LOG] LOG_CONFIG_PATH`、`[PATH] WATCH_HISTORY` / `SEARCH_HISTORY` / `SUBSCRIPTION_HISTORY`、`[GSPREAD] JSONF_PATH` / `SPREADSHEET_KEY` / `SPREADSHEET_NAME_VIDEO` / `SPREADSHEET_NAME_SEARCH_KEYWORD`

## データフロー

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `main.py` | `YtAnalysisController().update()`を呼ぶだけ |
| 2. バリデーション | `services/video_service.py:VideoService.retrieve_videos()`、`services/search_keyword_service.py:SearchKeywordService.retrieve_search_keywords()` | 視聴履歴JSONの各要素について、`details`キーを持つもの(広告)・`subtitles`キーを持たないもの(取得不能)・タイトルが`Watched`で始まらないもの・`Answered survey question`を除外する。タイトルは`normalize_title()`で改行・連続空白を単一スペースに正規化する(Issue #1)。検索履歴JSONは`details`キーを持つもの(広告)を除外し、`Searched for `プレフィックスを除去してキーワードを取り出す |
| 3. ビジネスロジック | `services/video_service.py:VideoService.retrieve_new_videos()`、`services/search_keyword_service.py:SearchKeywordService.retrieve_new_search_keywords()` | CSVの最新日時(`CsvVideoRepository.get_latest_video()`/`CsvSearchKeywordRepository.get_latest_search_keyword()`)より新しいタイムスタンプのものだけを抽出する |
| 4. データ書き込み | `services/video_service.py:VideoService.add_new_videos()` → `repositories/videos/csv_video_repository.py:CsvVideoRepository.add()` / `repositories/videos/gss_video_repository.py:GssVideoRepository.add_many()`、`services/search_keyword_service.py:SearchKeywordService.add_new_search_keywords()` → `repositories/search_keywords/csv_search_keyword_repository.py:CsvSearchKeywordRepository.add()` / `repositories/search_keywords/gss_search_keyword_repository.py:GssSearchKeywordRepository.add_many()` | CSV・GSSそれぞれ独立に次のIDを採番し(`get_csv_next_id()`/`get_gss_next_id()`)、CSVは1件ずつ、GSSはまとめて1回の`update()`呼び出しで追記する(Issue #6/#12のパターンを検索キーワードにも最初から適用) |
| 5. レスポンス組み立て | `controllers/yt_analysis_controller.py:YtAnalysisController.update()` | 新規データが無い場合は`print("there is no new videos")`/`print("there is no new search keywords")`。結果はログ(`logger_pro`)・標準出力のみで、HTTPレスポンス・終了コードに相当するものは無い |

## シーケンス図

[sequence/update.md](../sequence/update.md)
