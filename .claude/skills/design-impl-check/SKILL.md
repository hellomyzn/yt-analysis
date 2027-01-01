---
name: design-impl-check
description: docs/dev/design・docs/dev/sequenceの内容が、controllers/servicesの実装と一致しているかを確認する(レビューのみ、実装はしない)
---

`docs/dev/design/*.md`(処理フローごとの設計書)・`docs/dev/sequence/*.md`(Mermaidシーケンス図)の内容を、対応する`src/controllers/*.py`・`src/services/*.py`・`src/repositories/**/*.py`の実装と突き合わせてください。**レビューのみを行い、ドキュメント・コードの修正は行いません。** [`docs-consistency-check`](../docs-consistency-check/SKILL.md)との違い: こちらは「設計書/シーケンス図 vs 実装」のペアに特化し、`docs-consistency-check`は`docs/`全体の内部一貫性(リンク切れ・用語揺れ等)を見る。スコープを分け、重複させない。

## チェック観点

本プロジェクトは現状`main.py`からの単一エントリポイント(`YtAnalysisController.update()`)のみだが、将来エントリポイントが増える場合も見据え、処理フロー単位(現状は`update`のみ)で以下を確認する。

1. **呼び出し順の一致**: `docs/dev/sequence/<フロー名>.md`のMermaid `sequenceDiagram`に描かれているcontroller→service→repositoryの呼び出し順・分岐が、実際のコード(`controllers/yt_analysis_controller.py`→`services/video_service.py`/`search_keyword_service.py`/`subscription_service.py`→各`repositories/`)の処理順と一致しているか。
2. **依存関係の一致**: `docs/dev/design/<フロー名>.md`「依存関係」に書かれている外部サービス呼び出し(Google Sheets API)・設定ファイル(`config/config.ini`のセクション・キー)が、実際のサービス層の実装と一致しているか。
3. **新規差分の検出**: `controllers/`・`services/`・`repositories/`に新しいメソッド・クラスが追加/削除されたのに、対応する`docs/dev/design/*.md`・`docs/dev/sequence/*.md`が更新されていないものが無いか(`git log`で該当ファイルの更新日時を比較してもよい)。
4. **データ項目の一致**: `docs/dev/design/update.md`に書かれている動画データの項目(タイトル・チャンネル・URL・日時)・CSV/GSSへの追記時のID採番ルールが、実際の`VideoService.get_csv_next_id`/`get_gss_next_id`/`add_new_videos`の実装と一致しているか。

## 報告形式

処理フローごとに「問題なし」または「指摘事項(ファイル:行、実装側の該当箇所、ズレの内容、修正案)」を報告してください。
