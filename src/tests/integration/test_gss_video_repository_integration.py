from configparser import ConfigParser

import pytest
from repositories.videos.gss_video_repository import GssVideoRepository


def _load_test_config():
    config = ConfigParser()
    config.read("config/config.ini")
    if not config.has_section("GSPREAD_TEST"):
        return None
    return config["GSPREAD_TEST"]


@pytest.fixture
def gss_repo():
    """統合テスト用GSSへの接続。実際にGoogle Sheets APIへアクセスする
    (ネットワーク・サービスアカウント認証情報が必要)。config.iniに
    [GSPREAD_TEST]セクションが無い環境ではスキップする。
    テスト終了後、書き込んだ行を必ず削除してシートを元の行数に戻す。
    """
    section = _load_test_config()
    if section is None:
        pytest.skip("config.iniに[GSPREAD_TEST]セクションが無いため統合テストをスキップします")

    ws = GssVideoRepository.connect_gspread(
        section["JSONF_PATH"], section["SPREADSHEET_KEY"], section["SPREADSHEET_NAME_VIDEO"]
    )
    repo = object.__new__(GssVideoRepository)
    repo.ws = ws

    initial_row_count = len(ws.get_all_values())

    yield repo

    current_row_count = len(ws.get_all_values())
    if current_row_count > initial_row_count:
        ws.delete_rows(initial_row_count + 1, current_row_count)


@pytest.mark.integration
class TestAddManyIntegration:
    def test_writes_correct_columns_without_shift(self, gss_repo):
        # Issue #12の回帰テスト: append_rowsがA列(常に空)をテーブル外と誤認識し、
        # 書き込み先が1列右にずれていた不具合を、実際のGoogle Sheets APIで検知する。
        existing_ids = gss_repo.retrieve_column_values(2)
        start_row = len(existing_ids) + 1

        videos = [
            [999001, "integration test title 1", "integration test channel 1", "https://example.com/it-1", "t1"],
            [999002, "integration test title 2", "integration test channel 2", "https://example.com/it-2", "t2"],
        ]

        gss_repo.add_many(videos, start_row)

        written = gss_repo.ws.get_all_values()[start_row - 1 : start_row - 1 + len(videos)]
        # timestamp列(6列目)はGoogle Sheetsが日時として自動認識し表示形式を変える
        # ことがあるため、列ズレの検知に直接関係するA〜E列(空,Id,Title,Channel,Url)
        # のみ厳密に比較する。
        assert [row[:5] for row in written] == [
            ["", "999001", "integration test title 1", "integration test channel 1", "https://example.com/it-1"],
            ["", "999002", "integration test title 2", "integration test channel 2", "https://example.com/it-2"],
        ]
        assert all(row[5] for row in written)  # timestamp列が空でないこと(列ズレで別の値が入っていないか)

    def test_get_latest_video_url_reflects_written_data(self, gss_repo):
        existing_ids = gss_repo.retrieve_column_values(2)
        start_row = len(existing_ids) + 1

        videos = [[999003, "integration test title 3", "integration test channel 3", "https://example.com/it-3", "t3"]]
        gss_repo.add_many(videos, start_row)

        assert gss_repo.get_latest_video_url() == "https://example.com/it-3"
