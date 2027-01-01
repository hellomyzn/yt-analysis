# 問題・障害の記録

## 1. `docker-compose.yml`でpyproject.tomlを`/opt/work`直下にマウントすると起動失敗

**症状**: `./pyproject.toml → ${WORKDIR}/pyproject.toml`(`/opt/work/pyproject.toml`)のbind mountを追加した状態で`make up`を実行すると、以下のエラーでコンテナ起動に失敗した。

```
Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime create failed:
runc create failed: unable to start container process: error during container init: error mounting
"/host_mnt/.../pyproject.toml" to rootfs at "/opt/work/pyproject.toml": create mountpoint for /opt/work/pyproject.toml mount:
mountpoint "/run/host_virtiofs/.../src/pyproject.toml" is outside of rootfs ...
```

**原因**: `/opt/work`自体が既に`./src/`のbind mount先であり、その内側(`/opt/work/pyproject.toml`)へ個別ファイルを追加マウントする「ネストしたbind mount」を、Docker Desktop(virtiofs)が許容しなかった。

**対応**: [decisions.md](./decisions.md)「1」参照。

## 2. `pytest-cov`が`[tool.coverage.report] fail_under`を自動で見ない

**症状**: `pyproject.toml`に`fail_under = 50`を設定した状態で`make test`(`pytest --cov --cov-report=term-missing`)を実行すると、実測カバレッジ39%にもかかわらず終了コード0で成功してしまった。

**原因**: `pytest-cov`(7.1.0)は、単体の`coverage report --fail-under`コマンドとは異なり、`[tool.coverage.report] fail_under`を読んでも自動では反映しない。`--cov-fail-under`をpytestのコマンドライン引数として明示的に渡す必要がある(`python -m pytest --help`の`--cov-fail-under=MIN`説明で確認)。

**対応**: [decisions.md](./decisions.md)「2」参照。

## 3. `pyproject.toml`を編集してもコンテナが古い内容を読み続けた

**症状**: Edit toolで`pyproject.toml`を複数回編集した後に`make test`を実行すると、コンテナ内の`python -m pytest`が`UnicodeDecodeError`(マルチバイト文字の途中で切れている)を起こした。`docker-compose exec python3 wc -c /pyproject.toml`で確認すると、ホスト側のファイルサイズ(1847バイト)と食い違う古いサイズ(1782バイト)が返ってきた。

**原因**: 個別ファイルのbind mount(`./pyproject.toml → /pyproject.toml`)は、編集ツールがファイルをin-place書き換えではなくリネーム等で差し替えた場合、コンテナが起動中にキャッシュした古いinodeの内容を参照し続けることがある(Docker Desktop virtiofsでの既知の挙動)。

**対応**: [decisions.md](./decisions.md)「3」参照。
