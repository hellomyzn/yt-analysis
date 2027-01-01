# プロダクト要求定義書

## 目的・動機

自分のYouTube利用傾向(視聴した動画・検索キーワード・登録チャンネル)を後から分析できるように、Googleアカウントのデータエクスポート(Google Takeout)を定期的に取り込み、CSV・Google Spreadsheet(GSS)へ蓄積する。

## やりたいこと

- Google Takeoutで出力される視聴履歴(`watch-history.json`)・検索履歴(`search-history.json`)・登録チャンネル(`subscriptions.csv`)を取り込む。
- 視聴履歴から広告・取得不能データ(詳細が取得できない動画)を除外し、実際に視聴した動画のみを抽出する。
- 検索履歴から広告を除外し、検索キーワードのみを抽出する。
- 既に取り込み済みの動画・検索キーワードは再取り込みしない(差分のみ追記)。
- 新規動画をCSV(`src/src/data/videos.csv`相当)とGoogle Spreadsheetの両方に、連番IDを振って追記する。
- 新規検索キーワードをCSV(`src/src/data/search_keywords.csv`相当)とGoogle Spreadsheetの両方に、連番IDを振って追記する。

## 成功の定義

- `make run`を実行すると、前回実行以降に新規に視聴した動画・検索したキーワードだけがCSV・GSSへ追記される(重複追記が起きない)。
- 視聴履歴中の広告・取得不能データ、検索履歴中の広告が誤って追記されない。

## 制約

- 個人利用(非営利・非商用)限定。
- Docker上でのみ実行する(ホストにPython実行環境を前提としない)。
- Google Sheets APIのレート制限の範囲内で完結させる(大量データを一度に投入する場合は`GssVideoRepository.add()`の1秒スリープ・レート制限時の60秒待機リトライに依存する)。
