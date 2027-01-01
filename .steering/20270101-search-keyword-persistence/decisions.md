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
