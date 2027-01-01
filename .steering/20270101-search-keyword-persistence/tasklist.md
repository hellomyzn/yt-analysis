# タスクリスト

- [ ] requirements.md / design.md の作成
- [ ] `feature/20270101-search-keyword-persistence`ブランチ作成
- [ ] `CsvSearchKeywordRepository`新設(`src/repositories/search_keywords/csv_search_keyword_repository.py`)
- [ ] `GssSearchKeywordRepository`新設(`src/repositories/search_keywords/gss_search_keyword_repository.py`)
- [ ] `SearchKeywordService`にDI・`reverse()`修正・`retrieve_new_search_keywords`/`check_csv_gss_consistency`/`add_new_search_keywords`を追加
- [ ] `YtAnalysisController.update()`の検索キーワードブロックを永続化ありに変更
- [ ] `config.ini.example`に`SPREADSHEET_NAME_SEARCH_KEYWORD`追加
- [ ] ユニットテスト追加(CSV/GSSリポジトリ)
- [ ] サービス層テスト追加(整合性チェック・順序・差分抽出・連続実行での重複無し・追記内容)
- [ ] 統合テスト追加(`tests/integration/test_gss_search_keyword_repository_integration.py`)
- [ ] 永続ドキュメント更新(architecture.md / workflow.md / product-requirements.md / repository-structure.md / design/update.md・README.md / sequence/update.md)
- [ ] `make check`(lint + format-check + test)で確認
- [ ] コミットを分割して作成・プッシュ
- [ ] PR作成(`feature/20270101-search-keyword-persistence` → `main`)
- [ ] 別セッションで`/pr-review`を実行

## 完了条件

- [ ] 新規の検索キーワードのみがCSV・GSSに追記される(重複追記が起きない)ことをテストで確認。
- [ ] `make run`を連続実行しても既存キーワードが再度追記されないことをテストで検証。

## 次回以降のタスク(今回のスコープ外)

- `SubscriptionService`(登録チャンネル)の永続化。
- 本番スプレッドシートに`search keywords`タブが無い場合の作成(ユーザー確認待ち)。
