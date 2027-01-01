from configparser import ConfigParser
from datetime import datetime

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
        # このタブはB=Id, C=Keyword, D〜F=未使用の空白列, G=Timestampという構成
        # (videosタブと異なりB〜D列の連続構成ではない。blockers.md参照)。
        start_row = gss_repo.get_next_empty_row(2)

        search_keywords = [
            [999001, "integration test keyword 1", "2026-01-01 00:00:00"],
            [999002, "integration test keyword 2", "2026-01-02 00:00:00"],
        ]

        gss_repo.add_many(search_keywords, start_row)

        written = gss_repo.ws.get_all_values()[start_row - 1 : start_row - 1 + len(search_keywords)]
        # 列ズレの検知に直接関係するA〜C列(空,Id,Keyword)・D〜F列(未使用の空白列、
        # 値が入っていたら列ズレ)を厳密に比較する。G列(Timestamp)はGoogle Sheetsが
        # 日付として自動認識し表示形式を変える(秒単位の0埋めが外れる等)ため、
        # 厳密な文字列一致ではなく空でないことのみ確認する。
        assert [row[:6] for row in written] == [
            ["", "999001", "integration test keyword 1", "", "", ""],
            ["", "999002", "integration test keyword 2", "", "", ""],
        ]
        assert all(row[6] for row in written)  # Timestamp列(G)が空でないこと

    def test_get_latest_search_keyword_timestamp_reflects_written_data(self, gss_repo):
        start_row = gss_repo.get_next_empty_row(2)

        search_keywords = [[999003, "integration test keyword 3", "2026-01-01 00:00:00"]]
        gss_repo.add_many(search_keywords, start_row)

        # G列はデータ検証により日付として解釈され、秒単位の0埋めが外れる等
        # 表示形式が変わりうる(例: "2026-01-01 0:00:00")。そのためdatetimeとして
        # パースしてから比較する(SearchKeywordService._timestamps_matchと同じ方式)。
        written_timestamp = gss_repo.get_latest_search_keyword_timestamp()
        assert datetime.strptime(written_timestamp, "%Y-%m-%d %H:%M:%S") == datetime(2026, 1, 1, 0, 0, 0)
