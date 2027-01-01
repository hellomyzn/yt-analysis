#!/bin/sh
# PreToolUse(Bash)。コマンドに"git commit"が含まれる場合のみ、.githooks/pre-commitと
# 同じ品質ゲート(lint/format/test)を実行し、失敗したらexit 2でBashツール呼び出し自体を
# ブロックする(docs/dev/development-guidelines.md「品質ゲート」参照)。
# ロジックの実体は.githooks/pre-commitに一本化し、ここでは重複させない
# (git commitを人間が直接叩いた場合にもcore.hooksPath経由で同じスクリプトが効く)。
command=$(jq -r '.tool_input.command // empty' 2>/dev/null)

# 単純な部分一致("git commit"を含む)だと、`git log --grep "git commit"`のような
# 無関係なコマンドにも誤反応する。コマンド区切り(;/&/|/(/行頭)の直後に`git`が来て、
# (env代入や`-C <dir>`・`--no-pager`等のグローバルオプションを挟んだ上で)`commit`に
# 到達する場合のみ対象にする。完全な shell 解析ではないため、`git log --grep commit`
# (クォート無しでcommitという単語が引数に来る場合)のような残存する誤検知や、
# このパターンで拾いきれない未知の回避経路が残りうる。本フックは飽くまで早期警告の
# ベストエフォート層であり、最終防衛線は`.githooks/pre-commit`
# (`git config core.hooksPath .githooks`で有効化、全コミット経路に効く)側に置く
# 設計であることをdocs/dev/development-guidelines.md「品質ゲート」に明記している。
if ! printf '%s' "$command" | grep -qE '(^|[;&|([:space:]])git([[:space:]]+(-[A-Za-z0-9]+|--[A-Za-z0-9.-]+(=[^[:space:]]*)?|-C[[:space:]]+[^[:space:]]+|[A-Za-z0-9_./=-]+))*[[:space:]]+commit([[:space:]]|$)'; then
    exit 0
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$ROOT" ]; then
    exit 0
fi

if "$ROOT/.githooks/pre-commit"; then
    exit 0
else
    echo "lint/format/testのいずれかが失敗したため、git commitをブロックしました(詳細は上記の出力を参照)。" >&2
    echo "lint/testはDocker専用です。'make up' でコンテナを起動してから '.githooks/pre-commit' を手動実行して修正し、再試行してください。" >&2
    exit 2
fi
