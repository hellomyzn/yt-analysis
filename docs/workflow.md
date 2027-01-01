# 運用ワークフロー

初めてこのプロジェクトを操作する人向けに、Google Takeoutのエクスポートから、CSV・Google Spreadsheetへの追記までの一連の流れを「いつ・誰が・何をするか」が分かる形でまとめる。

技術的な構成図・技術選定は[architecture.md](./dev/architecture.md)、詳細な設計・経緯は[.steering/20270101-adopt-claude-dev-environment/design.md](../.steering/20270101-adopt-claude-dev-environment/design.md)を参照。

人間が行う操作(🧑・黄色)と自動処理(🤖・緑色)を色分けしている。

```mermaid
flowchart TD
    classDef human fill:#fff3cd,stroke:#856404,color:#000
    classDef auto fill:#d4edda,stroke:#155724,color:#000

    A["🧑 Googleアカウントの設定からTakeoutをリクエストし\n視聴履歴・検索履歴・登録チャンネルをエクスポート"]:::human --> B["🧑 ダウンロードしたJSON/CSVを\nconfig/config.iniで指定したパスに配置"]:::human
    B --> C["🧑 make run"]:::human
    C --> D["🤖 VideoServiceが視聴履歴JSONを読み込み\n広告・取得不能データを除外"]:::auto
    D --> E["🤖 CSVの最新日時と比較し\n未取り込みの新規動画のみ抽出"]:::auto
    E --> F["🤖 新規動画にIDを採番し\nCSV・Google Spreadsheetへ追記"]:::auto
    C --> G["🤖 SearchKeywordServiceが検索履歴JSONを読み込み\n広告を除外"]:::auto
    G --> G2["🤖 CSVの最新日時と比較し\n未取り込みの新規検索キーワードのみ抽出"]:::auto
    G2 --> G3["🤖 新規検索キーワードにIDを採番し\nCSV・Google Spreadsheetへ追記"]:::auto
    C --> H["🤖 SubscriptionServiceが登録チャンネルCSVを読み込み\n(現状は取得のみ、永続化は未実装)"]:::auto
    F --> I["🧑 Google Spreadsheet/CSVを見て分析する"]:::human
    G3 --> I
```

- `make run`は`make up`(コンテナ起動)→`python main.py`実行→`make down`(コンテナ停止)を1コマンドで行う。
- 登録チャンネルは現状`retrieve_subscription()`でデータ取得のみ行い、永続化(CSV/GSS追記)は実装されていない([product-requirements.md](./product-requirements.md)・[architecture.md](./dev/architecture.md)「技術的制約・既知のリスク」参照)。検索キーワードは視聴履歴の動画と同じパターンで永続化される。
