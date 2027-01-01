# 決定事項

## 2027-01-01: `SearchKeywordService.retrieve_search_keywords()`のキーワード抽出バグを本タスクで修正する

### 背景

実装中に、既存コードの`keyword = s['title'].strip('Searched for ').lstrip()`が`str.strip()`を
プレフィックス除去のつもりで使っているが、実際には引数を**文字集合**として扱うため、
`"Searched for "`を構成する文字(`s,e,a,r,c,h,d,f,o,空白`)でキーワードの先頭・末尾が
始まる/終わる場合にキーワード自体を壊すバグを発見した。

実際に動作確認したところ:
- `"Searched for face"` → `""`
- `"Searched for race car"` → `""`
- `"Searched for hello world"` → `"llo worl"`
- 日本語キーワード(例: `"Searched for 検索"` → `"検索"`)は影響を受けない(文字集合に日本語文字が含まれないため)。

### 検討した選択肢

1. **このタスクでは触らず、別Issueとして切り出す**: このバグはこれまで`retrieve_search_keywords()`の
   戻り値が`YtAnalysisController.update()`内で`del`されて捨てられていたため無害だった。
2. **本タスックで修正する**: 本Issue(#15)はまさにこの戻り値を初めて永続化する変更であり、
   修正しなければ壊れたキーワードがそのままCSV・GSSに書き込まれてしまう。

### 採用: 2

本Issueの目的が「検索キーワードを正しく永続化する」である以上、キーワード抽出自体が壊れていては
成功の定義を満たせない。`str.strip("Searched for ")` → `str.removeprefix("Searched for ")`に
修正した(`src/services/search_keyword_service.py`)。動画側の`w["title"].lstrip("Watched ")`
(同種のバグが潜在する可能性がある)は本Issueのスコープ外のため今回は触れない。別Issueとして
切り出すことを推奨する。

## 2027-01-01: PRレビュー指摘(docker-compose.ymlのbind mount漏れ)への対応方針(blockers.md参照)

### 検討した選択肢

1. **ユーザーに`docker-compose.yml`の修正と、ホスト側`search_keywords.csv`の事前作成を依頼する**:
   インフラ定義(`docker-compose.yml`)・`.env`で管理される`FOOTPRINTS_DIR`はリポジトリ外の
   個人用ディレクトリであり、AIがホストファイルシステムに直接書き込む範囲について慎重になるべき
   という判断もあり得る。
2. **Claudeが`docker-compose.yml`を修正し、ユーザーの承認を得たうえでホスト側ファイルも作成する**:
   `docker-compose.yml`はリポジトリ内のコード変更なので通常の実装作業の範囲内。ホスト側
   `search_keywords.csv`の作成は、Dockerが「存在しないファイルのbind mountで空ディレクトリを
   自動生成してしまう」既知の不具合を回避するための前提条件であり、これが無いとPRの実装自体が
   機能しない(動作確認ができない)。ただしリポジトリ外のファイルシステム操作のため、実行前に
   `AskUserQuestion`でユーザーに確認を取った。

### 採用: 2

ユーザーの承認を得たうえで、`docker-compose.yml`にbind mountを追加し、ホスト側
`${FOOTPRINTS_DIR}/search_keywords.csv`にヘッダー行のみのファイルを作成した。`make up`後に
`/opt/csv/search_keywords.csv`が正しくファイルとしてマウントされていることを実機確認し、
`make test`で75件成功・カバレッジ91.54%を再確認した(リグレッション無し)。
