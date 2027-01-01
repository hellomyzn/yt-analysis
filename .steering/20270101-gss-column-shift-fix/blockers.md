# 問題・障害の記録

## 1. GSS一括書き込み(`append_rows`)が1列右にずれる(Issue #12本体)

**症状**: PR #10マージ後に実行された`make run`で追加された新規動画(id=151323以降)が、GSS上で列が1つ右にずれて記録されていた(`['', '', 'Id', 'Title', ...]`のようにA列・B列が両方空になり、以降のデータが1列分ずれる)。

**原因**: `GssVideoRepository.add_many()`が使っていた`gspread.Worksheet.append_rows()`は、シート上で実際に値が入っている範囲(テーブル)を自動検出して、その直後に追記する。A列(1列目)は本リポジトリの旧実装(`update_cell`、col=2始まり)が一度も書き込んだことが無い列だったため、`append_rows`がテーブルの開始列をB列と誤認識し、渡した行の先頭要素が1列右にずれて書き込まれた。テスト用GSSで実機再現して確認済み。

**対応**: [decisions.md](./decisions.md)「1」参照。

## 2. 修正検証中、`table_range`指定によりヘッダー行を誤って上書き破壊した

**症状**: 根本原因1の修正案として`append_rows(..., table_range="A1")`を試したところ、新しい行のデータがヘッダー行(row 1)を上書きし、ヘッダー(`Id, Titles, Channels, Urls, timestamps`)が消失した。

**原因**: `table_range`で明示的に「テーブルはA1セルのみ」と指定したことで、`insert_data_option`のデフォルト(`OVERWRITE`)と組み合わさり、意図しない位置への上書きが発生した。`table_range`と`insert_data_option`の相互作用は直感的でなく、採用を見送った。

**対応**: 発生直後にテスト用GSS上でヘッダー行を手動復元した(実データへの影響は無し、テスト用GSSのみで発生)。根本原因1の修正は`table_range`ではなく、範囲を明示した`update(range_name=..., values=...)`を採用した([decisions.md](./decisions.md)「1」参照)。
