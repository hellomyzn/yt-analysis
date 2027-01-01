# タスクリスト

- [x] requirements.md / design.md の作成(※実装着手後に遡って作成。以後は着手前に作成する)
- [x] `VideoService.normalize_title()`を新設し`retrieve_videos()`に適用
- [x] テスト追加(`tests/unit/test_video_service.py` `TestNormalizeTitle`、`tests/service/test_video_service.py` `TestRetrieveVideos`)
- [x] `make test`/`make lint`/`make format-check`で確認、カバレッジ87.14%(`fail_under`を75→85に引き上げ)

## 完了条件

- [x] タイトルに改行・連続空白を含む動画データが単一行に正規化されて保存される。
- [x] 既存の広告・取得不能データの除外ロジックに影響が無い。

## 次回以降のタスク(今回のスコープ外)

- 既存の`footprints/youtube/videos.csv`・GSSに既に記録されている改行入りタイトルの遡及的な正規化(データ補修)。
