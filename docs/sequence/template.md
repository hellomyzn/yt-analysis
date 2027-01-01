# <処理フロー名> のシーケンス図

[← 設計書一覧](../design/README.md) | [設計書](../design/<name>.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)の全体構成図、[workflow.md](../workflow.md)の利用者目線の操作フローとは別物で、`main`→`controller`→`service`→`repository`の実装レベルの呼び出し順を示す技術ドキュメント。

```mermaid
sequenceDiagram
    actor User
    participant Main as main.py
    participant Controller as <XxxController>
    participant Service as <XxxService>
    participant Repo as <XxxRepository>

    User->>Main: make <target>
    Main->>Controller: <主要メソッド>()
    Controller->>Service: <主要メソッド>()
    Service->>Repo: <呼び出し>
    Repo-->>Service: <戻り値>
    Service-->>Controller: <戻り値>
    Controller-->>User: ログ出力・標準出力
```
