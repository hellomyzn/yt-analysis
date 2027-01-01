# 問題・障害の記録

## 2027-01-01: `docker-compose.yml`にsearch_keywords.csv用のbind mountが無く、永続化が機能しない

### 症状

PR #17の独立レビュー(`/pr-review`)で指摘。実装したコード(`CsvSearchKeywordRepository`・
`SearchKeywordService`・テスト)は正しかったが、`docker-compose.yml`に`search_keywords.csv`用の
bind mount定義を追加し忘れていた。videoの`${FOOTPRINTS_DIR}/videos.csv` → `/opt/csv/videos.csv`
と同様のマウントが無いため、コンテナ内の`/opt/csv/search_keywords.csv`はコンテナの書き込み可能
レイヤーにしか存在しない。`make run`は実行のたびに`make down`でコンテナを破棄するため、このままだと
**毎回CSVが消え、次回実行時に全件を「新規」と誤判定してGSSへ重複追記する**(Issue #15の完了条件に
直接違反する)。

### 根本原因

`docker-compose.yml`の編集漏れ(videoの実装をコピーする際、repository/service/testsは複製したが
インフラ定義の複製を失念した)。

### 追加で判明した問題(Dockerの既知の挙動)

`docker-compose.yml`にbind mountを追加した後、`${FOOTPRINTS_DIR}/search_keywords.csv`が
ホスト側にまだ存在しない状態で`make up`すると、Dockerが自動的に**空のディレクトリ**を
同名で作成してしまう(実機で確認: `ls -la`で`search_keywords.csv/`というディレクトリが
生成されているのを確認した)。この状態でコンテナを起動すると、`CsvSearchKeywordRepository`が
このディレクトリをファイルとして開こうとして失敗する。

### 対応(decisions.md参照)

1. `docker-compose.yml`に`${FOOTPRINTS_DIR}/search_keywords.csv` → `/opt/csv/search_keywords.csv`
   のbind mountを追加した。
2. ユーザー承認のもと、ホスト側の`${FOOTPRINTS_DIR}/search_keywords.csv`にヘッダー行
   (`Id,Keywords,Timestamps`)のみの空ファイルを事前作成した(Dockerが誤って空ディレクトリを
   作ってしまっていた分は削除してから作成)。
3. `make up` → コンテナ内で`/opt/csv/search_keywords.csv`が正しくファイルとしてマウントされている
   ことを実機確認(`test -f`で確認)。
4. `make test`を再実行し、75件成功・カバレッジ91.54%を再確認(リグレッション無し)。
5. `docs/dev/development-guidelines.md`に、この種の個別ファイルbind mount追加時の注意点として
   「ホスト側ファイルの事前作成が必須」というルールを明記した(再発防止)。

## 2027-01-01: 実際の"search keywords"タブが想定(B〜D列の連続構成)と異なり、GSSへの書き込みが機能しない

### 症状

PR #17の再レビューで、ユーザー承認のうえ実際のテスト用GSSに対して`make test-integration`を実行した
ところ、新設した統合テスト2件が失敗した。`Id`・`Keyword`列は書き込まれるのに`Timestamp`列(D列の
つもりだった)が空のままになっていた。

### 根本原因(実機で確認)

実際の"search keywords"タブ(テスト用・本番用とも)は、`videos`タブと同じ「ヘッダーが1行目、
B〜F列が連続」という構成ではなく、以下の異なる構成だった:

- 1行目は空白、**2行目がヘッダー**(`frozen_row_count=2`)。
- ヘッダーの内容は `B='Id', C='keywords', D/E/F=空白(未使用のスペーサー列), G='timestamps'`。
- G列には「日付のみ有効」という厳密なデータ検証(`DATE_IS_VALID`, `strict: true`)と
  `DATE`書式(`m/d/yyyy`)が設定されている。

このため、当初実装した`GssSearchKeywordRepository`(B=Id, C=Keyword, D=TimestampというB〜D列の
連続構成を想定)には2つのズレがあった:

1. **列のズレ**: Timestampの書き込み先はD列ではなくG列だった。D〜F列は未使用のスペーサーであり、
   書き込んでも何の意味も持たない(かつ元のタブ構成から見ても壊れていない)。
2. **行番号のズレ**: `retrieve_column_values()`が`filter(None, ...)`で空文字列を除去してから
   件数を数えていたため、1行目の空白行が失われ、次の空き行番号が実際より1行手前(ヘッダー行その
   もの)になってしまっていた。`videos`タブはヘッダーが1行目にあり空白の先頭行が無いため、この
   ズレは発生しない(videosとsearch keywordsでタブの設計が異なることに気づかなかった)。

### 副作用

この調査のために実際のテスト用スプレッドシートへ複数回書き込みを行った結果、当時のタブの999行目
(既存データの末尾、内容は周囲と同じ壊れた数式だったと推測)を意図せず上書きした。ユーザーに報告し、
ユーザー自身がテスト用・本番用の両方の"search keywords"タブを作り直すことで対応した(作り直し後も
同じB/C/G列構成・1行目空白+2行目ヘッダーという設計は維持されており、これが本タブの正式な仕様で
あることを確認した)。

### 対応(decisions.md参照)

1. `GssSearchKeywordRepository.build_rows()`を、`[id, keyword, timestamp]`をD〜F列を空文字列で
   埋めたB〜G列分の6要素に展開するよう修正。`build_range()`の終端列も`D`→`G`に変更。
   `get_latest_search_keyword_timestamp()`の参照列も`4`(D)→`7`(G)に変更。
2. 行番号計算を、空文字列除去前の生の件数を返す新メソッド`get_next_empty_row(col)`に切り出し、
   `SearchKeywordService.add_new_search_keywords()`の`gss_start_row`計算をこちらに置き換えた
   (次ID計算用の`retrieve_column_values()`・`get_gss_next_id()`は空文字列除去が必要なロジックの
   ままなので変更しない)。
3. G列の日付検証により、書き込んだタイムスタンプ文字列をGoogle Sheetsが日付として解釈し、
   表示形式を変えてしまう(例: `"2026-01-01 00:00:00"` → `"2026-01-01 0:00:00"`、秒単位の0埋めが
   外れる)ことを実機で確認した。そのため`SearchKeywordService.check_csv_gss_consistency()`を
   生文字列の完全一致比較から、両者を`datetime.strptime()`でパースしてから比較する方式
   (`_timestamps_match()`)に変更した(`strptime`は0埋めの有無を区別しないため表示形式差を吸収
   できる)。
4. `tests/integration/test_gss_search_keyword_repository_integration.py`・
   `tests/unit/test_gss_search_keyword_repository.py`・`tests/service/test_search_keyword_service.py`
   を新しい列構成・行番号計算に合わせて更新し、実際のテスト用GSS(作り直し後)に対して
   `make test-integration`が2件ともパスすることを確認した。テスト後、シートの行数が
   書き込み前(ヘッダーのみ2行)に正しく戻っていることも確認した。
