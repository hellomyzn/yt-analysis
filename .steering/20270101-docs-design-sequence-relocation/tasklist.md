# タスクリスト

- [x] requirements.md / design.md の作成
- [x] `feature/20270101-docs-design-sequence-relocation`ブランチ作成
- [x] `git mv docs/dev/design docs/design`
- [x] `git mv docs/dev/sequence docs/sequence`
- [x] `docs/design/README.md`・`docs/design/update.md`・`docs/sequence/template.md`・`docs/sequence/update.md`内のリンク修正
- [x] `CLAUDE.md`の分類節を更新
- [x] `.claude/skills/design-impl-check/SKILL.md`・`.claude/skills/docs-consistency-check/SKILL.md`のパス参照を更新
- [x] `docs/dev/development-guidelines.md`・`docs/dev/repository-structure.md`の残存参照も更新
- [x] `docs-consistency-check`Skillに記載のPythonスニペットでリンク切れが無いことを確認(`_template.md`内の`<name>.md`プレースホルダーによる2件の誤検知のみ、移動前から同じ性質で実害無し)
- [ ] コミット・プッシュ
- [ ] PR作成(`feature/20270101-docs-design-sequence-relocation` → `main`)

## 完了条件

- [x] `docs/design/`・`docs/sequence/`が`docs/`直下に存在する。
- [x] 全てのMarkdownリンクが正しいパスを指している。
