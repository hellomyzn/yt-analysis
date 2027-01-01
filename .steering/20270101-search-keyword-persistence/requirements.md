# 要求内容

## 背景

Issue #15(Issue #9の優先順位決定より)。`SearchKeywordService.retrieve_search_keywords()`は既に検索履歴(`search-history.json`)を取得しているが、`YtAnalysisController.update()`内では取得後に`del`されるだけで、CSV・GSSへの永続化が行われていない。

## やりたいこと

検索キーワードを、動画(`videos.csv`/GSS `videos`シート)と同じ「CSV+GSS」の2ストア構成で永続化する。

- 新規の検索キーワードのみをCSV・GSSへ追記する(差分抽出ロジックを新設する。検索履歴JSON自体はTakeoutのフルエクスポートのため、差分抽出が無いと毎回全件が重複追記される)。
- CSVスキーマ: `Id, Keyword, Timestamp`。
- GSS: `search keywords`タブ(テスト用スプレッドシートには既に存在することを確認済み)。
- `VideoService`で過去に発生した事故(Issue #3: CSVの末尾行読み取りの可視性遅延によるID重複、Issue #12: GSS一括書き込みの列ズレ)を踏まえ、同じ設計パターン(`check_csv_gss_consistency`相当の整合性チェック、`update(range_name=...)`による一括書き込み)を最初から採用する。
- 命名は`VideoService`/`CsvVideoRepository`/`GssVideoRepository`に倣い、`SearchKeywordService`(既存)+`CsvSearchKeywordRepository`+`GssSearchKeywordRepository`(新設)とする。

## 成功の定義(完了条件)

- 新規の検索キーワードのみがCSV・GSSに追記される(重複追記が起きない)。
- `make run`を連続実行しても、既存のキーワードが再度追記されないことをテストで検証する。

## スコープ外

- 登録チャンネル(`SubscriptionService`)の永続化は別Issueとする。
- 本番スプレッドシートに`search keywords`タブが実在するかはユーザー確認が必要(本タスクでは確認できない。`config.ini`はgitignore対象・内容を貼り付けさせない制約があるため)。
