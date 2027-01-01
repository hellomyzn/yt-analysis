# update のシーケンス図

[← 設計書一覧](../design/README.md) | [設計書](../design/update.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)の全体構成図、[workflow.md](../workflow.md)の利用者目線の操作フローとは別物で、`main`→`controller`→`service`→`repository`の実装レベルの呼び出し順を示す技術ドキュメント。

```mermaid
sequenceDiagram
    actor User
    participant Main as main.py
    participant Controller as YtAnalysisController
    participant VS as VideoService
    participant JRepo as JsonVideoRepository
    participant CRepo as CsvVideoRepository
    participant GRepo as GssVideoRepository
    participant SKS as SearchKeywordService
    participant SS as SubscriptionService

    User->>Main: make run
    Main->>Controller: update()
    Controller->>VS: retrieve_videos()
    VS->>JRepo: get_all()
    JRepo-->>VS: 視聴履歴JSON配列
    VS-->>Controller: (videos, video_ads, videos_unable)
    Controller->>VS: retrieve_new_videos(videos)
    VS->>CRepo: get_latest_video()
    CRepo-->>VS: CSV末尾1行
    VS-->>Controller: new_videos
    alt new_videosが空でない
        Controller->>VS: add_new_videos(new_videos)
        VS->>CRepo: get_latest_video()
        VS->>VS: check_csv_gss_consistency(latest_csv)
        Note right of VS: CSV/GSSの最新URLが不一致ならCsvGssMismatchErrorを送出
        VS->>GRepo: retrieve_column_values(2)
        loop 新規動画ごと
            VS->>CRepo: add(video)
        end
        VS->>GRepo: add_many(videos, start_row)
        Note right of GRepo: update(range_name="B<行>:F<行>")で1回の呼び出しにまとめて書き込み<br/>リトライしても失敗すればGssWriteErrorを送出
        GRepo-->>VS: (Google Spreadsheetへ追記完了)
    else new_videosが空
        Controller-->>User: "there is no new videos"
    end
    alt CsvGssMismatchError / GssWriteErrorが送出された場合
        Controller-->>User: "ERROR: ..." をログ・標準出力し処理を中断
    end
    Controller->>SKS: retrieve_search_keywords()
    SKS-->>Controller: (search_keywords, search_ads)(現状破棄)
    Controller->>SS: retrieve_subscription()
    SS-->>Controller: subscription(現状破棄)
```
