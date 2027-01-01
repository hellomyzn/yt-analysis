# 設計・検証アプローチ

## 実装

`VideoService`に純粋関数`normalize_title(title: str) -> str`を新設し、`" ".join(title.split())`で空白類(改行・タブ・連続スペース)を単一スペースに正規化する。`retrieve_videos()`内で、`lstrip("Watched ")`適用後のtitleにこれを適用する。

既存の`title == "Answered survey question"`判定・広告/取得不能データの除外ロジックはそのまま(これらは改行を含まない固定文字列・存在チェックのため影響なし)。

## テスト

- `tests/unit/test_video_service.py` `TestNormalizeTitle`: 改行除去・連続空白の圧縮・通常タイトルの非変更・空白のみの入力を検証(純粋関数、モック不要)。
- `tests/service/test_video_service.py` `TestRetrieveVideos`: 今回新設(`retrieve_videos()`のテストがこれまで無かった)。改行入りタイトルの正規化、広告/取得不能データの除外、視聴履歴0件の3ケースを検証。

## 検証結果

`make test`で36件全て成功、カバレッジ87.14%(`fail_under`を75→85に引き上げ、最終目標の80%を上回った)。`make lint`/`make format-check`を変更ファイルに対して実行しクリーンであることを確認。

## スコープ外

既存の`footprints/youtube/videos.csv`・GSSに既に記録されている、改行を含むタイトルの遡及的な正規化(データ補修)は今回は行わない。今後の実行で新規に追加される動画から正規化される。
