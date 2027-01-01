# タスクリスト

- [x] `footprints/youtube/videos.csv`とGSSエクスポートの差分を特定
- [x] 根本原因の特定(CSVの末尾行読み取りがvirtiofsの反映遅延で古い値を読み、IDが重複)
- [x] 実データの補修(`videos.csv`をバックアップ後、欠落していたID重複を解消して再採番。ユーザー承認済み)
- [x] コード改善
  - [x] `VideoService.check_csv_gss_consistency()` / `CsvGssMismatchError` を新設し、`add_new_videos()`実行時にCSV/GSSの最新URLが一致しない場合は中断してエラーを出すようにした
  - [x] `GssVideoRepository.get_latest_video_url()` / `extract_latest_url()` を新設
  - [x] `CsvVideoRepository.tail()` の素朴な`split(',')`を`csv.reader`に置き換え(タイトルにカンマを含む3,345件で列がズレていた関連バグを修正)
  - [x] `CsvVideoRepository.add()` に `flush()`/`fsync()` を追加(書き込み耐久性向上)
  - [x] `VideoService.__init__` をコンストラクタ注入対応にし、テスト容易性を確保
  - [x] テスト追加(`tests/unit/test_csv_video_repository.py`・`tests/unit/test_gss_video_repository.py`・`tests/service/test_video_service.py`)
- [x] `make test`/`make lint`/`make format-check`で確認、カバレッジ60.88%まで向上(`fail_under`を35→55へ引き上げ)

## 完了条件

- [x] 差分の内容・原因がこのディレクトリに記録されている。
- [x] 根本原因に対する修正が行われ、再発防止(テスト追加)がなされている。

## 既知の限界(次回以降の検討事項)

- `check_csv_gss_consistency()`は「直近1件のURL一致」しか見ないため、2件以上連続でズレた場合や、既に今回のような重複が発生した直後の1回の実行では検知できない可能性がある(今回の事故自体は次の正常な実行で検知できたはずの形)。より厳密にするなら件数(行数)の突き合わせも追加できるが、GSSの列全体読み取りのコストとのトレードオフがあるため今回は見送った。
- 今回の修正はCSV側の読み取り起因のズレを検知・防止するものであり、GSS側のAPIエラー等による書き込み漏れ(`gss_video_repository.py`の`except`節)はカバーしない。これは別種の失敗モードであり、必要なら別途`.steering/`で扱う。
