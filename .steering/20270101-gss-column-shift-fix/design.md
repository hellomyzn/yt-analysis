# 設計・検証アプローチ

## 根本原因の実機確認

テスト用GSS(`config.ini`の`[GSPREAD_TEST]`、実際にクローンされた`videos`シート、10行の実データ+ヘッダー)で再現実験を行った。

1. `append_rows(["", "1", "title1", ...], value_input_option="USER_ENTERED")`を、A列が一度も書き込まれていないシートに対して実行 → 新しい行が`["", "", "1", "title1", ...]`(A列・B列が両方空、Cから先にデータ)という形で1列右にずれて書き込まれることを確認。既存のkindle2jpeg・本リポジトリでの推測(「A列が常に空だとテーブル範囲外とみなされる」)が実機で裏付けられた。
2. 代替案として`table_range="A1"`を試したところ、`insert_data_option`のデフォルト(`OVERWRITE`)と組み合わさり、**ヘッダー行(row 1)を上書き破壊してしまう**危険な挙動を確認した(実機で発生させ、その場で手動復旧した)。`table_range`はinsert_data_optionとの相互作用が分かりにくく、採用を見送った。
3. 書き込み先の範囲を明示的に指定する`Worksheet.update(range_name="B<行>:F<行>", values=..., value_input_option=...)`を試したところ、列ズレ無く意図した行・列に正しく書き込まれることを確認した。

## 採用した修正

`GssVideoRepository.add_many()`を`append_rows`から`update(range_name=..., values=...)`に変更した。

- `build_rows(videos)`: 各動画を`[id, title, channel, url, timestamp]`の文字列リストに変換する(A列用の空文字は不要になった。書き込み先をB列からと明示するため)。
- `build_range(start_row, count)`: `f"B{start_row}:F{end_row}"`形式のA1範囲文字列を組み立てる(純粋関数、ユニットテスト対象)。
- `add_many(videos, start_row)`: 呼び出し元(`VideoService.add_new_videos`)が`retrieve_column_values(2)`の結果から計算した`start_row`を受け取る(Issue #6導入前の`gss_next_empty_row`の考え方に近いが、1件ずつではなく1回の`update()`呼び出しでまとめて書き込む点は維持)。

`VideoService.add_new_videos()`は、`gss_start_row = len(ids) + 1`を計算し、`gss_repo.add_many(videos_to_gss, gss_start_row)`として渡すように変更した。

## 統合テスト層の新設

モックを使うユニット・サービス層テストでは、今回のような「gspreadのAPIが実際にどう振る舞うか」由来の不具合(`append_rows`のテーブル範囲自動検出)を検知できなかった。そのため、実際にGoogle Sheets APIへアクセスする統合テスト層を新設した。

- `src/tests/integration/test_gss_video_repository_integration.py`
- `config.ini`の`[GSPREAD_TEST]`セクション(ユーザーが用意したテスト専用スプレッドシート)を使う。セクションが無い環境では`pytest.skip`する。
- `gss_repo`フィクスチャ: テスト実行前の行数を記録し、テスト終了後(失敗時も含め`yield`後の後処理として)書き込んだ行を`delete_rows`で削除してシートを元に戻す。
- テストケース:
  1. `test_writes_correct_columns_without_shift`: Issue #12の回帰テスト。`add_many`で書き込んだ後、実際のセル内容を読み返し、列がズレていないことを確認する。
  2. `test_get_latest_video_url_reflects_written_data`: 書き込み後に`get_latest_video_url()`が正しく最新URLを返すことを確認する。
- `pyproject.toml`に`integration`マーカーを登録。`make test`は`--ignore=tests/integration`で除外し、新設した`make test-integration`で明示的に実行する(実APIアクセスを伴うため、コミット前の`.githooks/pre-commit`には含めない)。

## 設定

`config.ini`に`[GSPREAD_TEST]`セクション(`JSONF_PATH`・`SPREADSHEET_KEY`・`SPREADSHEET_NAME_VIDEO`)を追加した。既存の`[GSPREAD] SPREADSHEET_NAME_TEST`(本番スプレッドシート内の別タブ)とは別物であり、今回はユーザーが新規に用意した独立したスプレッドシートを使う。`config.ini.example`を新設し、両方の区別をコメントで明記した。

## 既存データの補修

id=151323以降の7,855件が実際のGSS上で列ズレしたまま残っている。この補修は本タスクのスコープ外とし、別途対応する(次回以降のタスク参照)。
