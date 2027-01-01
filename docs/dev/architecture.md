# 技術仕様書

## 構成図

```mermaid
flowchart LR
    subgraph Host
        TO[Takeoutエクスポート\nJSON/CSV]
        CFG[config/config.ini]
    end

    subgraph "Docker Container (python3 service)"
        MAIN[main.py]
        CTRL[YtAnalysisController]
        VS[VideoService]
        SKS[SearchKeywordService]
        SS[SubscriptionService]
        JREPO[JsonVideoRepository]
        CREPO[CsvVideoRepository]
        GREPO[GssVideoRepository]
        SKCREPO[CsvSearchKeywordRepository]
        SKGREPO[GssSearchKeywordRepository]
    end

    GSS[(Google Spreadsheet)]
    CSV[(videos.csv)]
    SKCSV[(search_keywords.csv)]

    TO --> JREPO
    CFG --> CTRL
    MAIN --> CTRL
    CTRL --> VS
    CTRL --> SKS
    CTRL --> SS
    VS --> JREPO
    VS --> CREPO
    VS --> GREPO
    CREPO --> CSV
    GREPO -->|gspread + Google Sheets API| GSS
    SKS --> SKCREPO
    SKS --> SKGREPO
    SKCREPO --> SKCSV
    SKGREPO -->|gspread + Google Sheets API| GSS
```

## 技術選定

- **Python 3**(`src/`配下、`controllers/` → `services/` → `repositories/`の3層構成)。`cli/`層は持たない(`main.py`からの単一エントリポイントのみのため。複数のサブコマンドが必要になった時点で導入を検討する)。
- **Docker**: 実行環境は`infra/docker/python/Dockerfile`でビルドするコンテナに統一する。ホストにPython・pip依存をインストールしない。
- **gspread + google-auth**: Google Sheets APIクライアント。サービスアカウント認証(`Credentials.from_service_account_file`)。
- **config.ini(`configparser`)**: 設定管理。DIフレームワーク・`.env`は使わず、各クラスがコンストラクタで`config/config.ini`を読む(重複はあるが、現状は意図的に素朴な実装に留めている。[development-guidelines.md](./development-guidelines.md)「設計レビュー」参照)。

## 技術的制約・既知のリスク

- **Google Sheets APIのレート制限**: `GssVideoRepository.add()`は1セルずつ`update_cell`を呼ぶ。レート制限(`gspread.exceptions.APIError`)・接続断(`requests.exceptions.ConnectionError`)時は60秒待機してリトライする簡易実装になっている。大量データ投入時はレート制限に達しやすい。
- **登録チャンネルの永続化が未実装**: `SubscriptionService.retrieve_subscription()`はデータ取得のみで、`YtAnalysisController.update()`内では取得後に`del`されるだけで、CSV/GSSへの追記は行われない([workflow.md](../workflow.md)参照)。検索履歴は`SearchKeywordService`によりCSV・GSSへ永続化される(`VideoService`と同じ差分追記パターン)。
- **lint/testはDocker専用**: `ruff`/`pytest`はコンテナイメージにのみインストールされ、ホストには入れない。`make lint`/`make test`等を実行する前に`make up`でコンテナが起動している必要がある。
- **`pyproject.toml`のパスはコンテナ内cwd基準**: `docker-compose.yml`の`working_dir`がホストの`./src/`をマウントした`/opt/work`であるため、`pyproject.toml`内の`testpaths`等は`src/`からの相対パスで書く([development-guidelines.md](./development-guidelines.md)「品質ゲート」参照)。
