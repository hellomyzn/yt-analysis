# 設計・検証アプローチ

## 調査方法

`footprints/youtube/videos.csv`(151,321行)と`~/Downloads/youtube 2026 - videos.csv`(GSSエクスポート、40,151行、id 111172〜151322)をPythonの`csv`モジュールで正しくパースし(Issue #1のような改行混在に対応するため、素朴な行分割ではなくcsvモジュールを使用)、id単位・URL単位で突き合わせた。

## 発見した差分(初期仮説 → 実際の原因で訂正)

- CSV: 当初「id 1〜151321、欠番・重複ID無し」と見えたが、実際には**id=128305が2行に重複して存在**しており、真の行数は151,322行(ユニークID数151,321)だった。dict構築時に重複IDの片方が上書きされて見えなくなっていたため、最初は「GSSにしかない動画が1件ある」ように誤認した(URL単位の全文検索で初めて、その「GSSにしかないはずの動画」がCSV内に実在する(ただし直前の行と同じID`128305`を名乗っている)ことが判明)。
- GSS(2026年以降エクスポート): id 111172〜151322、欠番・重複ID無し。
- 実際の内容: CSVの128304行目(id=128304, 「you can't outrun argus...」)の直後に、id=128305として「心底呆れる朝倉未来...」「魅惑の東南アジアタイに移住...」の**2行が連続して同じID`128305`で記録**されていた。GSS側はこの2行にそれぞれ`128305`・`128306`と正しく連番を振っている。
- この1箇所の重複の直後から、**GSS側のIDがCSV側より常に+1多い状態のまま、最新行までcontent(タイトル・チャンネル・URL)は一度も再ズレしていない**。つまり「1回だけ起きた孤立事故」であり、継続的に発生する系統的バグではない。
- 副次的な差異として、GSSはタイムスタンプ文字列を日時セルとして自動認識し表示形式を変換しており(`2026-06-12 14:14:36` → `6/12/2026 14:14:36`)、また先頭が`'`で始まるタイトル9件はGoogle Sheetsが「文字列強制」の接頭辞として解釈し表示上`'`を欠落させている(いずれもデータ欠落ではなく表示形式の差異)。

## 根本原因: CSVの「末尾を読んで次のIDを決める」方式が、書き込みの可視性遅延に弱い

`VideoService.add_new_videos()`(`src/services/video_service.py`)は、実行開始時に以下でCSV・GSSそれぞれの次のIDを**独立に**計算する。

```python
lv = self.csv_repo.get_latest_video()          # ファイル末尾を読む
csv_next_id = VideoService.get_csv_next_id(lv)  # 末尾id + 1
...
ids = self.gss_repo.retrieve_column_values(2)   # スプレッドシートの列全体を読む
gss_next_id = VideoService.get_gss_next_id(ids)
```

`get_csv_next_id`は「CSVファイルの末尾行のID+1」を次のIDとする方式であり、**直前の実行(別のコンテナプロセス)が書き込んだ内容が、次の実行開始時点で確実に見えている**ことに依存している。

- `CsvVideoRepository.add()`は`with open(path, 'a', ...) as f: writer.writerow(video)`のみで、明示的な`flush()`/`fsync()`を行わない。
- 本プロジェクトのCSVはDockerのbind mount(virtiofs)経由でホストのファイルシステムに書き込まれる。`make run`は`python main.py`実行直後に`make down`でコンテナを即座に停止する(待機なし)。
- Claude開発環境導入作業(本タスクの前段階)で、**同じvirtiofs bind mountで、ホスト側での書き込みがコンテナに即座に反映されない事例を実機で確認済み**(`.steering/20270101-adopt-claude-dev-environment/blockers.md`「3」参照)。今回はその逆方向(コンテナ→ホスト)だが、同じ機構に起因する可視性遅延と推測される。
- 具体的な発生シーケンス: ある実行(run N)で動画「心底呆れる朝倉未来...」がCSVに`id=128305`として追記されたが、コンテナ終了時点でホスト側ファイルへの反映が完了しきっていなかった。次の実行(run N+1、GSSには正しく`128306`を割り当てた動画「魅惑の東南アジア...」を処理した回)が`get_latest_video()`でファイル末尾を読んだ際、まだrun Nの書き込みが見えておらず、古い末尾(`id=128304`)を最新と誤認。その結果`csv_next_id`を128305から採番してしまい、既に存在するrun Nの行と同じIDが重複して書き込まれた。GSS側は列全体を都度読み直す方式(`retrieve_column_values`)かつHTTP API越しの同期書き込みのため、この可視性遅延の影響を受けず正しく採番できた。
- 2つのストアの状態を突き合わせて整合性を検証する仕組みが無いため、発生に気づけないまま以降ずっと+1ズレが積み重なっていた。

## 対応方針(コード改善)

1. **ずれの早期検知**: `add_new_videos()`の先頭で、CSVとGSSそれぞれの最新行のURLを比較する。両ストアに既存データがあるのに最新行のURLが一致しない場合、新しいカスタム例外`CsvGssMismatchError`(`src/services/video_service.py`)を送出して処理を中断する(`models/exceptions.py`相当を新設するほどの規模ではないため、既存コードに合わせてservice内に定義する)。これにより、今後同種の事故が起きた場合は次回実行時に気づける(黙って積み重なることを防ぐ)。
2. **書き込みの耐久性向上**: `CsvVideoRepository.add()`で、書き込み後に明示的に`f.flush()`・`os.fsync(f.fileno())`を呼び、Python/OSバッファに留まる時間を最小化する(virtiofs越しの反映タイミング問題を完全には解消できないが、発生確率を下げる)。
3. 上記いずれもテスト(`src/tests/service/test_video_service.py`・`src/tests/unit/test_csv_video_repository.py`)を追加する。

## 対応方針(既存データの補修)

CSVに残っているID重複([blockers.md](./blockers.md)参照)をどう扱うかはユーザーの判断を仰ぐ(`footprints/`配下の実データはリポジトリ外・本人の私物データであり、無断で書き換えない)。検討した選択肢・実施内容は[decisions.md](./decisions.md)参照。
