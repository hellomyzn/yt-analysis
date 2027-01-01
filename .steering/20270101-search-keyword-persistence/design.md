# 設計・検証アプローチ

## 既存実装の調査で分かったこと

- `SearchKeywordService.retrieve_search_keywords()`は`search-history.json`を読み込んだ配列をそのままの順序(Takeout出力は新しい順)で処理している。`JsonVideoRepository.get_all()`は読み込み直後に`reverse()`して古い順に直しているが、検索履歴側には同等の処理が無い。このままdiff抽出ロジックを追加すると、CSV末尾行が「その回の最古キーワード」になってしまい、次回実行時のタイムスタンプ比較が壊れる。→ 本実装で`search_history_json_data.reverse()`を追加し、動画と同じく古い順にする(バグ修正を兼ねる)。
- 動画の整合性チェック(`check_csv_gss_consistency`)はCSV/GSS最新行の**URL**を突き合わせている。検索キーワードにはURLに相当する列が無いため、CSVスキーマの`Timestamp`列を突き合わせ対象にする(タイムスタンプは秒単位で記録されており、キーワード文字列より衝突しにくい)。

## 採用する構成(動画実装と対になるよう1:1対応させる)

| 動画 | 検索キーワード |
|---|---|
| `VideoService.retrieve_videos()` | `SearchKeywordService.retrieve_search_keywords()`(既存、`reverse()`追加) |
| `VideoService.retrieve_new_videos()` | `SearchKeywordService.retrieve_new_search_keywords()`(新設) |
| `VideoService.check_csv_gss_consistency()`(URL突き合わせ) | `SearchKeywordService.check_csv_gss_consistency()`(新設、Timestamp突き合わせ) |
| `VideoService.add_new_videos()` | `SearchKeywordService.add_new_search_keywords()`(新設) |
| `CsvVideoRepository`(`Id,Titles,Channels,Urls,Timestamps`) | `CsvSearchKeywordRepository`(新設、`Id,Keywords,Timestamps`) |
| `GssVideoRepository`(列B〜F) | `GssSearchKeywordRepository`(新設、列B〜D: Id/Keyword/Timestamp) |
| `CsvGssMismatchError`(`video_service.py`内) | `CsvGssMismatchError`(`search_keyword_service.py`内、別クラス) |
| `GssWriteError`(`gss_video_repository.py`内) | `GssWriteError`(`gss_search_keyword_repository.py`内、別クラス) |

ドメインごとに例外クラスを定義する現状の方針(動画側も`video_service.py`/`gss_video_repository.py`にローカル定義)を踏襲し、共通基底クラスへの抽出は行わない(呼び出し箇所が2ドメイン分のみで、共有化のメリットが小さいため)。

## 新規ファイル

- `src/repositories/search_keywords/csv_search_keyword_repository.py`
  - `CsvSearchKeywordRepository.tail(path, n)`: `csv.reader`ベース(キーワードにカンマが含まれるケースを動画と同様に考慮)
  - `get_latest_search_keyword()`: CSV末尾1行
  - `add(row)`: 1行追記+`flush`+`fsync`(Issue #3対策を最初から踏襲)
- `src/repositories/search_keywords/gss_search_keyword_repository.py`
  - `connect_gspread()`: `GssVideoRepository`と同じ接続ロジック(`config.ini`の`[GSPREAD] SPREADSHEET_NAME_SEARCH_KEYWORD`を読む)
  - `retrieve_column_values(col)`
  - `get_latest_search_keyword_timestamp()`: D列(Timestamp)の最終値
  - `build_rows()`/`build_range()`(範囲は`B{row}:D{row}`、3列)
  - `add_many(rows, start_row)`: `update(range_name=..., value_input_option="USER_ENTERED")`で1回にまとめて書き込み、2回リトライ+60秒待機(Issue #12・レート制限対策を最初から踏襲)

## `SearchKeywordService`の変更

- コンストラクタに`csv_repo`/`gss_repo`の注入ポイントを追加(`VideoService.__init__`と同じDIパターン、テスト容易性のため)。
- `retrieve_search_keywords()`: JSON読み込み直後に`.reverse()`を追加(古い順に統一)。戻り値の各要素は`[keyword, timestamp]`(既存のまま)。
- `retrieve_new_search_keywords(all_keywords)`: `csv_repo.get_latest_search_keyword()`の末尾タイムスタンプ(列1、0-indexedで`[-1]`)より新しいものだけ抽出(`VideoService.retrieve_new_videos()`と同じロジック)。CSVが空なら全件を返す。
- `check_csv_gss_consistency(latest_csv)`: CSV最新行のTimestamp文字列と`gss_repo.get_latest_search_keyword_timestamp()`を突き合わせ、不一致なら`CsvGssMismatchError`を送出。両方空(初回実行)はスキップ、片方のみ空は不整合として扱う(動画と同じ安全側判断)。
- `add_new_search_keywords(keywords)`: CSVは1件ずつ`add()`、GSSは`retrieve_column_values(2)`からnext_id・start_rowを計算して`add_many()`で一括書き込み。

## `YtAnalysisController.update()`の変更

検索キーワードのブロックを、動画ブロックと同じtry/except構造に変更する。

```python
sks = SearchKeywordService()
search_keywords, search_ads = sks.retrieve_search_keywords()
del search_ads

new_search_keywords = sks.retrieve_new_search_keywords(search_keywords)
if new_search_keywords:
    try:
        sks.add_new_search_keywords(new_search_keywords)
    except (SearchKeywordCsvGssMismatchError, SearchKeywordGssWriteError) as e:
        logger_pro.error(str(e))
        print(f"ERROR: {e}")
        return
else:
    print("there is no new search keywords")
```

動画側の例外(`CsvGssMismatchError`/`GssWriteError`)と名前が衝突するため、インポート時に`as`でエイリアスする。

## 設定

`config.ini.example`の`[GSPREAD]`・`[GSPREAD_TEST]`に`SPREADSHEET_NAME_SEARCH_KEYWORD=search keywords`を追加する。実際の`config.ini`(gitignore対象)は編集・内容閲覧しない制約があるため、ユーザー自身に以下を依頼する:

1. 本番・テスト両方の`config.ini`に同キーを追加する。
2. 本番スプレッドシートに`search keywords`タブが実在するか確認する(無ければ作成する)。テスト用スプレッドシートには既に存在することをIssue本文で確認済み。

## テスト方針

- `unit/`: `CsvSearchKeywordRepository.tail()`(正常系・カンマを含むキーワード・空ファイル)、`GssSearchKeywordRepository.build_rows()`/`build_range()`/`add_many()`(リトライ・`GssWriteError`)。
- `service/`: `check_csv_gss_consistency()`の正常系・不整合・非対称ケース、`retrieve_search_keywords()`の順序(古い順になっていること)、`retrieve_new_search_keywords()`の差分抽出、**同じ入力で2回連続実行しても2回目は新規キーワードが0件になることを確認するテスト(Issueの完了条件に対応)**、`add_new_search_keywords()`のCSV/GSS書き込み内容。
- `integration/`: `tests/integration/test_gss_search_keyword_repository_integration.py`を新設。`[GSPREAD_TEST]`に`SPREADSHEET_NAME_SEARCH_KEYWORD`キーが無い場合は`pytest.skip`する(動画の統合テストと同じ、書き込み行は終了後に削除)。
