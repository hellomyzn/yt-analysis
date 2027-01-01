from configparser import ConfigParser

import pytest
from repositories.search_keywords.gss_search_keyword_repository import GssSearchKeywordRepository


def _load_test_config():
    config = ConfigParser()
    config.read("config/config.ini")
    if not config.has_section("GSPREAD_TEST"):
        return None
    section = config["GSPREAD_TEST"]
    if "SPREADSHEET_NAME_SEARCH_KEYWORD" not in section:
        return None
    return section


@pytest.fixture
def gss_repo():
    """統合テスト用GSSへの接続。実際にGoogle Sheets APIへアクセスする
    (ネットワーク・サービスアカウント認証情報が必要)。config.iniに
    [GSPREAD_TEST]セクション、またはSPREADSHEET_NAME_SEARCH_KEYWORDキーが
    無い環境ではスキップする。
    テスト終了後、書き込んだ行を必ず削除してシートを元の行数に戻す。
    """
    section = _load_test_config()
    if section is None:
        pytest.skip(
            "config.iniに[GSPREAD_TEST]セクションまたはSPREADSHEET_NAME_SEARCH_KEYWORDキーが"
            "無いため統合テストをスキップします"
        )

    ws = GssSearchKeywordRepository.connect_gspread(
        section["JSONF_PATH"], section["SPREADSHEET_KEY"], section["SPREADSHEET_NAME_SEARCH_KEYWORD"]
    )
    repo = object.__new__(GssSearchKeywordRepository)
    repo.ws = ws

    initial_row_count = len(ws.get_all_values())

    yield repo

    current_row_count = len(ws.get_all_values())
    if current_row_count > initial_row_count:
        ws.delete_rows(initial_row_count + 1, current_row_count)


@pytest.mark.integration
class TestAddManyIntegration:
    def test_writes_correct_columns_without_shift(self, gss_repo):
        # Issue #12と同種の回帰テスト: 書き込み先の範囲を明示指定しない実装に戻すと
        # 列がズレる不具合を、実際のGoogle Sheets APIで検知する。
        existing_ids = gss_repo.retrieve_column_values(2)
        start_row = len(existing_ids) + 1

        search_keywords = [
            [999001, "integration test keyword 1", "t1"],
            [999002, "integration test keyword 2", "t2"],
        ]

        gss_repo.add_many(search_keywords, start_row)

        written = gss_repo.ws.get_all_values()[start_row - 1 : start_row - 1 + len(search_keywords)]
        # timestamp列(4列目)はGoogle Sheetsが日時として自動認識し表示形式を変える
        # ことがあるため、列ズレの検知に直接関係するA〜C列(空,Id,Keyword)のみ厳密に比較する。
        assert [row[:3] for row in written] == [
            ["", "999001", "integration test keyword 1"],
            ["", "999002", "integration test keyword 2"],
        ]
        assert all(row[3] for row in written)  # timestamp列が空でないこと(列ズレで別の値が入っていないか)

    def test_get_latest_search_keyword_timestamp_reflects_written_data(self, gss_repo):
        existing_ids = gss_repo.retrieve_column_values(2)
        start_row = len(existing_ids) + 1

        search_keywords = [[999003, "integration test keyword 3", "2026-01-01 00:00:00"]]
        gss_repo.add_many(search_keywords, start_row)

        assert gss_repo.get_latest_search_keyword_timestamp() == "2026-01-01 00:00:00"
