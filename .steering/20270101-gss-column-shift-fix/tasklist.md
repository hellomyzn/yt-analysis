# タスクリスト

- [x] requirements.md / design.md / blockers.md / decisions.md の作成
- [x] テスト用GSSで`append_rows`の列ズレを実機再現・原因特定
- [x] `GssVideoRepository.add_many()`を`update(range_name=..., values=...)`方式に修正
- [x] `VideoService.add_new_videos()`を`start_row`を渡す形に変更
- [x] 既存テストの更新(`build_rows`・`build_range`・`add_many`・サービス層テスト)
- [x] 統合テスト層の新設(`tests/integration/`、`make test-integration`、`pyproject.toml`にマーカー登録)
- [x] `config.ini`に`[GSPREAD_TEST]`追加、`config.ini.example`新設
- [x] `make test`/`make test-integration`/lint/format-checkで確認、カバレッジ78.99%

## 完了条件

- [x] 新規動画の追加がGSS上で列ズレ無く記録されることを実機(テスト用GSS)で確認。
- [x] `make test-integration`が実際にGSSへ書き込み・検証・クリーンアップを行い、シートの状態を変えないことを確認。

## 次回以降のタスク(今回のスコープ外)

- 既存の列ズレデータ(id=151323以降、7,855件)の補修(本番スプレッドシートの影響範囲調査を要する)。
- カバレッジ`fail_under`を75%→80%まで引き上げる。
