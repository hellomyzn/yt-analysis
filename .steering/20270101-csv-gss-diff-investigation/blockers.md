# 問題・障害の記録

## CSVとGSSのID採番が恒久的に+1ずれていた

**症状**: `footprints/youtube/videos.csv`とGoogle Spreadsheet(GSS)の2026年以降エクスポートを突き合わせたところ、ある1箇所(CSVのid=128305相当)以降、GSS側のIDがCSV側より常に+1多い状態になっており、最新行まで一度も再ズレしていなかった。

**調査で判明した実態**: CSVファイルには、`id=128305`というID値が2行に重複して使われていた(本来は2行とも別々の正しい動画データであり、内容自体に欠落は無かった)。一方GSSは、この2行に対して正しく`128305`・`128306`と連番を振っていた。

**根本原因**: `VideoService.add_new_videos()`は実行開始時に`CsvVideoRepository.get_latest_video()`(ファイル末尾行)を読んで次のIDを計算する。このCSVはDockerのbind mount(virtiofs)経由でホストのファイルシステムに書き込まれており、`make run`は`python main.py`実行直後に`make down`でコンテナを即座に停止する。ある実行(run N)でCSVへの書き込みがコンテナ終了時点までにホスト側ファイルへ反映しきれておらず、次の実行(run N+1)が`get_latest_video()`でファイル末尾を読んだ際にrun Nの書き込みがまだ見えず、古い末尾を最新と誤認してIDを再利用してしまった。GSS側は列全体を都度読み直す方式(`retrieve_column_values`)かつHTTP API越しの同期書き込みのため、この可視性遅延の影響を受けなかった。

同種のvirtiofs書き込み反映遅延は、本タスクの前段階(Claude開発環境導入作業)でも別方向(ホスト→コンテナ)で実機確認済み(`.steering/20270101-adopt-claude-dev-environment/blockers.md`「3」参照)。今回は逆方向(コンテナ→ホスト)だが、同じ機構に起因すると推測される。

**対応**: [decisions.md](./decisions.md)参照。
