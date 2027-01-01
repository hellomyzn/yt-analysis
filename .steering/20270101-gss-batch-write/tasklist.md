# タスクリスト

- [x] requirements.md / design.md の作成
- [x] `GssVideoRepository.add()`を`add_many()`(`append_rows`による一括追記)に置き換え
- [x] `VideoService.add_new_videos()`をGSS向け行をまとめてから1回で追記する形に変更
- [x] テスト追加(`tests/unit/test_gss_video_repository.py`・`tests/service/test_video_service.py`)
- [x] `make test`/`make lint`/`make format-check`で確認、カバレッジ77.03%まで向上(`fail_under`を55→75へ引き上げ)

## 完了条件

- [x] 新規動画の追加がGSSへのAPI呼び出し1回(バッチ)で完了する。
- [x] レート制限・接続エラー時のリトライが維持されている。
- [x] テストで検証されている。
