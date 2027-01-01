# 要求内容

## 背景

`footprints/youtube/videos.csv`(ローカルCSV)とGoogle Spreadsheet(GSS)に記録されている動画データの間に差分がある。GSS側のデータは2026年以降分をエクスポートし`~/Downloads/youtube 2026 - videos.csv`として用意した。関連: Issue #3、Issue #1(CSVの列ズレ)。

## やりたいこと

1. CSVとGSSの差分の内容を特定する。
2. なぜその差分が生まれたのか、`VideoService`/`CsvVideoRepository`/`GssVideoRepository`の実装を調査して根本原因を特定する。
3. 根本原因に対してコードを改善する(再発防止・早期検知)。

## 成功の定義

- 差分の具体的な内容(件数・該当レコード)が特定されている。
- 根本原因がコード上の具体的な箇所とともに説明されている。
- 再発時に検知できる仕組み、または再発自体を防ぐ仕組みがコードに追加され、テストでカバーされている。
