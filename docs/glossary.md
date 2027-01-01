# 用語集

| 用語 | 説明 |
|---|---|
| Google Takeout | Googleアカウントのデータをエクスポートできる公式サービス。本プロジェクトは視聴履歴(`watch-history.json`)・検索履歴(`search-history.json`)・登録チャンネル(`subscriptions.csv`)の出力を入力として使う。 |
| GSS | Google Spreadsheet(Google Sheets)の略。本ドキュメント・コード内(`GssVideoRepository`等)で使う略称。 |
| 視聴履歴(watch history) | Takeoutが出力するYouTube視聴履歴。1件ごとに`title`/`subtitles`(チャンネル名)/`titleUrl`/`time`等を持つJSON配列。広告は`details`キーを持つ、または`title`が`Answered survey question`になる。取得不能データは`subtitles`キーを持たない。 |
| 検索履歴(search history) | Takeoutが出力するYouTube検索履歴。`title`が`Searched for <キーワード>`形式。 |
| 登録チャンネル(subscriptions) | Takeoutが出力する登録チャンネル一覧CSV(チャンネルURL・チャンネル名等)。 |
| サービスアカウント(Service Account) | Google Sheets APIへのアクセスに使うGoogle Cloudの認証方式。JSON鍵ファイルのパスを`config.ini`の`GSPREAD.JSONF_PATH`で指定する。絶対にコミットしない([CLAUDE.md](../CLAUDE.md)「注意事項」参照)。 |
