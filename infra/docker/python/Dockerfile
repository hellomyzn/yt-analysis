FROM python:3
USER root

RUN apt-get update
RUN apt-get -y install locales && \
    localedef -f UTF-8 -i ja_JP ja_JP.UTF-8
ENV LANG ja_JP.UTF-8
ENV LANGUAGE ja_JP:ja
ENV LC_ALL ja_JP.UTF-8
ENV TZ JST-9
ENV TERM xterm

RUN apt-get install -y vim less
RUN pip install --upgrade pip
RUN pip install --upgrade setuptools

RUN python -m pip install jupyterlab google gspread

# lint/format/test用(ruffはフォーマット出力の安定性のためバージョンを固定する。
# 上げる場合はpyproject.tomlの[tool.ruff]コメントと合わせて更新し、`make format`を再実行すること)
RUN python -m pip install "ruff==0.17.8" pytest pytest-cov
