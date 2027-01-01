---
name: dependency-audit
description: 本プロジェクト(yt-analysis)の依存ライブラリのバージョン・既知脆弱性(CVE)を点検する(pending diffのセキュリティレビューではなく、依存全体の定期点検)
---

本プロジェクトの依存は固定のlockファイルを持たず、以下に分散して宣言されている。まずこれらを確認する:

- `infra/docker/python/Dockerfile`の`pip install`行: `jupyterlab`, `google`, `gspread`、および本移行で追加した`ruff`(バージョン固定)・`pytest`・`pytest-cov`
- ホスト側のツールは無し(lint/testも含め全てコンテナ内で完結する)

## 手順

1. `make up`でコンテナを起動し、`docker-compose exec python3 pip show <package>`またはPyPIで各パッケージの現在のインストール済みバージョンと最新バージョンを確認する。
2. 各パッケージ名でCVE/既知の脆弱性を調べる(PyPI Advisory Database、GitHub Security Advisories、OSVなど)。インターネット検索が必要な場合はWebSearch/WebFetchを使う。
3. `gspread`・`google-auth`(Google Sheets APIクライアント)は外部サービス連携の要であるため、通常のCVEに加えて「Google側のAPI仕様変更の告知(非推奨化等)」も確認する。
4. ベースイメージ`python:3`(`FROM python:3`、タグ未固定)のPythonバージョン・EOL状況も確認する。タグが未固定であることのリスク(ビルドのたびにイメージが変わりうる)も指摘に含める。

## 対応方針

- 深刻な脆弱性が見つかった場合でも、その場でバージョンを上げない。`.steering/[YYYYMMDD]-dependency-update/`を新規作成し、`requirements.md`(何が見つかったか)→`design.md`(どう上げるか、互換性リスク)→`tasklist.md`の順で記録してから対応する(`CLAUDE.md`の開発プロセスに従う)。
- 軽微な更新(破壊的変更が無いパッチ更新等)は、見つかったバージョンとその根拠を報告したうえで、ユーザーの判断を仰いでから`infra/docker/python/Dockerfile`等を更新する(無断で更新しない)。
- 全パッケージが現状で問題なければ「問題なし」と明記して終わる(無理に指摘を作らない)。

## 報告形式

パッケージごとに: 現在のバージョン → 最新バージョン → 既知の脆弱性(あれば深刻度とCVE番号)→ 対応要否、を一覧で報告する。
