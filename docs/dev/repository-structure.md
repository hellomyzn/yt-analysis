# リポジトリ構造定義書

## ディレクトリ構成

```
.
├── CLAUDE.md                        # プロジェクトメモリ(本体)
├── CLAUDE.local.md.example          # 個人設定のテンプレート(実体はGit管理対象外)
├── Makefile                         # docker-compose操作・lint/test実行の入口
├── docker-compose.yml               # コンテナ定義(python3サービス1つ)
├── pyproject.toml                   # ruff/pytest/coverage設定(コンテナ内cwd基準のパスで記述)
├── infra/docker/python/Dockerfile   # 実行イメージ定義
├── docs/                             # 永続的ドキュメント(product-requirements/workflow/glossary/design/sequence + dev/配下)
├── .steering/                        # 作業単位の記録(.steering/[YYYYMMDD]-[作業タイトル]/)
├── .claude/                          # Claude Code設定(settings.json/hooks/skills)
├── .githooks/                        # Git nativeなpre-commitフック実体
└── src/                              # Pythonソース(ホストの./srcがコンテナの/opt/workにマウントされる)
    ├── main.py                       # エントリポイント
    ├── controllers/                  # main.pyから呼ばれる唯一の層
    │   └── yt_analysis_controller.py
    ├── services/                     # ビジネスロジック
    │   ├── video_service.py
    │   ├── search_keyword_service.py
    │   └── subscription_service.py
    ├── repositories/
    │   ├── videos/                   # データアクセス(JSON/CSV/GSS)
    │   │   ├── json_video_repository.py
    │   │   ├── csv_video_repository.py
    │   │   └── gss_video_repository.py
    │   └── search_keywords/          # データアクセス(CSV/GSS。JSON読み込みはSearchKeywordServiceが直接行う)
    │       ├── csv_search_keyword_repository.py
    │       └── gss_search_keyword_repository.py
    ├── utils/
    │   └── logger.py                 # logging.config.dictConfig のセットアップ
    ├── config/
    │   ├── config.ini                # 実際の設定値(Git管理対象外、秘匿情報含む)
    │   ├── constant.py                # 環境変数から計算する定数
    │   └── logging_config.yaml       # logging.dictConfig定義
    ├── tests/                        # pytest(本移行で新設、testpathsは"tests")
    └── src/                           # 実行時生成物(Takeoutの生データ・ログ・サービスアカウントJSON)
        ├── data/                      # Git管理対象外
        ├── json/                     # Git管理対象外(サービスアカウントJSON)
        └── logs/                      # Git管理対象外
```

## ファイル配置ルール

- 新しいrepositoryは`src/repositories/<ドメイン>/`配下に追加する(現状`videos/`・`search_keywords/`。登録チャンネルの永続化を実装する場合は`src/repositories/subscriptions/`を新設する)。
- 秘匿情報(`config/config.ini`・サービスアカウントJSON・`.env`)は`src/src/`以下または`.gitignore`で除外されたパスにのみ置く。
- テストコードは`src/tests/`配下に置き、対象レイヤーに応じて`unit/`・`service/`等のサブディレクトリに分ける([development-guidelines.md](./development-guidelines.md)「テスト方針」参照)。
