# 設計・検証アプローチ

## 移動

`git mv`で移動する(履歴を保持するため)。

- `docs/dev/design/` → `docs/design/`
- `docs/dev/sequence/` → `docs/sequence/`

## リンク修正の考え方

`docs/design/`・`docs/sequence/`は移動後も互いに兄弟ディレクトリ(`docs/`直下)のままなので、両者間の相対リンク(例: `design/update.md`から`../sequence/update.md`)は**変更不要**。変更が必要なのは、移動しない`docs/dev/architecture.md`・`docs/workflow.md`など、移動によって相対的な深さが1段浅くなったファイルへのリンクのみ。

| ファイル | 旧パス | 新パス | 深さの変化 |
|---|---|---|---|
| 設計書 | `docs/dev/design/*.md` | `docs/design/*.md` | `docs/`から2階層→1階層 |
| シーケンス図 | `docs/dev/sequence/*.md` | `docs/sequence/*.md` | `docs/`から2階層→1階層 |

修正対象のリンク(事前にgrepで洗い出し済み):

- `docs/design/README.md`: `../../workflow.md` → `../workflow.md`、`../architecture.md` → `../dev/architecture.md`(`../sequence/`は変更不要)
- `docs/design/update.md`: `../architecture.md` → `../dev/architecture.md`(`../sequence/update.md`は変更不要)
- `docs/sequence/template.md`: `../architecture.md` → `../dev/architecture.md`、`../../workflow.md` → `../workflow.md`(`../design/README.md`は変更不要)
- `docs/sequence/update.md`: 同上

## 参照元の更新

- `CLAUDE.md`: 「永続的ドキュメントの分類」節で、`design/`・`sequence/`を`docs/dev/配下`の箇条書きから`docs/`直下の箇条書きに移す。
- `.claude/skills/design-impl-check/SKILL.md`: `docs/dev/design/*.md`・`docs/dev/sequence/*.md`等の記述を`docs/design/*.md`・`docs/sequence/*.md`に置換。
- `.claude/skills/docs-consistency-check/SKILL.md`: `docs/dev/design/README.md`の記述を`docs/design/README.md`に置換。

## 対象外とするもの

- `.steering/20270101-adopt-claude-dev-environment/tasklist.md`: 当時(design/sequence新設時)の記録であり、書き換えない。
- `.steering/20270101-search-keyword-persistence/tasklist.md`: `design/update.md・README.md / sequence/update.md`という記述は既にパス非依存の短縮形であり、リンクではないため変更不要。

## 検証方法

- 移動・修正後、`grep -rn "dev/design\|dev/sequence"`でリポジトリ全体を検索し、`.steering/20270101-adopt-claude-dev-environment/`以外に該当が無いことを確認する(自動リンクチェッカーは無いため、grepによる手動確認とする)。
- 各Markdownファイルのリンク記法(`[label](path)`)を目視で確認し、実際に該当ファイルが存在するパスになっているか確認する。
