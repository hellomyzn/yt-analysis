# 要求内容

## 背景

ユーザーから、`docs/dev/design/`・`docs/dev/sequence/`を`docs/dev/`配下ではなく`docs/`直下に揃えてほしいという指摘があった。

## やりたいこと

- `docs/dev/design/` → `docs/design/`に移動する。
- `docs/dev/sequence/` → `docs/sequence/`に移動する。
- `docs/dev/architecture.md`・`docs/dev/repository-structure.md`・`docs/dev/development-guidelines.md`は`docs/dev/`配下に残す(対象外)。
- 上記の移動に伴い、ファイル間の相対リンク切れが起きないよう、参照元(`CLAUDE.md`・`docs/`配下の各ファイル・`.claude/skills/`配下のSKILL.md)をすべて更新する。

## 成功の定義

- `docs/design/`・`docs/sequence/`が`docs/`直下に存在し、`docs/dev/`配下からは無くなっている。
- 移動前に存在していた全てのMarkdownリンクが、移動後も正しいパスを指している(リンク切れが無い)。
- `CLAUDE.md`の「永続的ドキュメントの分類」節が、新しい配置を正しく説明している。
- `.claude/skills/design-impl-check/SKILL.md`・`.claude/skills/docs-consistency-check/SKILL.md`が新しいパスを参照している。

## スコープ外

- 過去の`.steering/`配下の記録(例: `.steering/20270101-adopt-claude-dev-environment/tasklist.md`)は、当時の事実を記録したものであり書き換えない。
- `docs/`の内容そのものの見直し(文章の修正等)は、移動に伴うパス修正の範囲に限定する。
