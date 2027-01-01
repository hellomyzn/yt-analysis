# タスクリスト

- [x] requirements.md / design.md の作成
- [x] `feature/20270101-search-keyword-persistence`ブランチ作成
- [x] `CsvSearchKeywordRepository`新設(`src/repositories/search_keywords/csv_search_keyword_repository.py`)
- [x] `GssSearchKeywordRepository`新設(`src/repositories/search_keywords/gss_search_keyword_repository.py`)
- [x] `SearchKeywordService`にDI・`reverse()`修正・`retrieve_new_search_keywords`/`check_csv_gss_consistency`/`add_new_search_keywords`を追加(併せて`strip()`のキーワード破壊バグも修正、decisions.md参照)
- [x] `YtAnalysisController.update()`の検索キーワードブロックを永続化ありに変更
- [x] `config.ini.example`に`SPREADSHEET_NAME_SEARCH_KEYWORD`追加
- [x] ユニットテスト追加(CSV/GSSリポジトリ)
- [x] サービス層テスト追加(整合性チェック・順序・差分抽出・連続実行での重複無し・追記内容)
- [x] 統合テスト追加(`tests/integration/test_gss_search_keyword_repository_integration.py`)
- [x] 永続ドキュメント更新(architecture.md / workflow.md / product-requirements.md / repository-structure.md / design/update.md・README.md / sequence/update.md)
- [x] `make check`相当(lint + format-check + test、新規/変更ファイルに絞って実行。既存違反による`make lint`全体失敗は既知のためCLAUDE.md記載の通り無視)で確認、カバレッジ91.54%
- [x] コミットを分割して作成・プッシュ
- [x] PR作成(`feature/20270101-search-keyword-persistence` → `main`、#17)
- [x] 別セッションで`/pr-review`を実行
- [x] レビュー指摘(`docker-compose.yml`のbind mount漏れ、高重要度)への対応(blockers.md/decisions.md参照)
- [x] 実際の"search keywords"タブでの`make test-integration`実機確認で発覚した列・行番号のズレ、
      および日付検証列の表示形式差によるCsvGssMismatchErrorの誤検知を修正(blockers.md参照)

## 完了条件

- [x] 新規の検索キーワードのみがCSV・GSSに追記される(重複追記が起きない)ことをテストで確認(`tests/service/test_search_keyword_service.py::TestRerunDoesNotDuplicate`)。
- [x] `make run`を連続実行しても既存キーワードが再度追記されないことをテストで検証(同上、および`TestRetrieveNewSearchKeywords::test_returns_empty_when_rerun_with_already_persisted_keywords`)。さらに実機(`docker-compose.yml`修正後)でbind mountが正しくファイルとして機能することを確認済み。
- [x] 実際のテスト用GSS(作り直し後)に対して`make test-integration`を実行し、2件ともパス・シートの行数が元に戻ることを確認済み。

## 次回以降のタスク(今回のスコープ外)

- `SubscriptionService`(登録チャンネル)の永続化。
- 本番スプレッドシートに`search keywords`タブが無い場合の作成(ユーザー確認待ち)。本番`config.ini`への`SPREADSHEET_NAME_SEARCH_KEYWORD`キー追加もユーザー自身が行う必要がある(`config.ini`はgitignore対象でAIが閲覧・編集しない)。
- `VideoService.retrieve_videos()`の`w["title"].lstrip("Watched ")`に同種の文字集合ストリップバグが
  潜在していないか調査する(decisions.md参照。本Issueでは`SearchKeywordService`側のみ修正した)。
- `tests/integration/test_gss_search_keyword_repository_integration.py`は、テスト用スプレッドシートの
  `config.ini`([GSPREAD_TEST])に`SPREADSHEET_NAME_SEARCH_KEYWORD`キーを追加するまで`pytest.skip`される。
- PRレビューの低重要度指摘: `YtAnalysisController.update()`の例外捕捉時の`return`が、検索キーワード
  ブロックだけでなく後続の`SubscriptionService`呼び出しも止めてしまう(動画ブロックの既存パターンを
  踏襲したもので本PR由来の新規バグではない)。ブロック単位でのスキップに見直すかは別Issueで検討する。
