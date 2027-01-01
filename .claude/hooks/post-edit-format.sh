#!/bin/sh
# PostToolUse(Edit|Write)。編集・新規作成された.pyファイルをruff formatで自動整形する。
# ブロックしない(常にexit 0)。docs/dev/development-guidelines.md「品質ゲート」参照。
# lint/testはDocker専用のため、コンテナが起動していない場合は何もしない(失敗扱いにしない)。
file=$(jq -r '.tool_input.file_path // empty' 2>/dev/null)

case "$file" in
    *.py)
        ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
        [ -z "$ROOT" ] && exit 0

        case "$file" in
            "$ROOT"/src/*)
                rel_path="${file#"$ROOT"/src/}"
                (cd "$ROOT" && docker-compose exec -T python3 python -m ruff format "$rel_path") >/dev/null 2>&1
                ;;
        esac
        ;;
esac

exit 0
