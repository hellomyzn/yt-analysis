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
