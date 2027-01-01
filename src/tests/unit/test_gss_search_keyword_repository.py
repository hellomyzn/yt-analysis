from unittest.mock import MagicMock, patch

import gspread
import pytest
import requests
from repositories.search_keywords.gss_search_keyword_repository import GssSearchKeywordRepository, GssWriteError


def make_repo(ws=None):
    # __init__は実際にGoogle Sheets APIへ接続するため、インスタンス生成をバイパスして
    # self.wsだけをモックに差し替える(development-guidelines.mdのテスト方針参照)。
    repo = object.__new__(GssSearchKeywordRepository)
    repo.ws = ws or MagicMock()
    return repo


class TestBuildRows:
    def test_expands_to_six_columns_with_blank_gap_columns(self):
        # 実際の"search keywords"タブはB=Id, C=Keyword, D〜F=未使用の空白列, G=Timestamp
        # という構成のため、[id, keyword, timestamp]をB〜G列分の6要素に展開する。
        search_keywords = [[101, "keyword1", "2026-01-01 00:00:00"]]
        assert GssSearchKeywordRepository.build_rows(search_keywords) == [
            ["101", "keyword1", "", "", "", "2026-01-01 00:00:00"]
        ]

    def test_handles_multiple_search_keywords(self):
        search_keywords = [
            [101, "keyword1", "t1"],
            [102, "keyword2", "t2"],
        ]
        rows = GssSearchKeywordRepository.build_rows(search_keywords)
        assert len(rows) == 2
        assert rows[1] == ["102", "keyword2", "", "", "", "t2"]


class TestBuildRange:
    def test_single_row(self):
        assert GssSearchKeywordRepository.build_range(start_row=152, count=1) == "B152:G152"

    def test_multiple_rows(self):
        assert GssSearchKeywordRepository.build_range(start_row=152, count=3) == "B152:G154"


class TestAddMany:
    def test_does_nothing_when_no_search_keywords(self):
        ws = MagicMock()
        repo = make_repo(ws)

        repo.add_many([], start_row=2)

        ws.update.assert_not_called()

    def test_updates_the_computed_range_in_a_single_call(self):
        ws = MagicMock()
        repo = make_repo(ws)
        search_keywords = [[101, "keyword1", "t1"]]

        repo.add_many(search_keywords, start_row=152)

        ws.update.assert_called_once_with(
            range_name="B152:G152",
            values=[["101", "keyword1", "", "", "", "t1"]],
            value_input_option="USER_ENTERED",
        )

    def test_range_spans_all_new_rows(self):
        ws = MagicMock()
        repo = make_repo(ws)
        search_keywords = [
            [101, "keyword1", "t1"],
            [102, "keyword2", "t2"],
        ]

        repo.add_many(search_keywords, start_row=152)

        assert ws.update.call_args.kwargs["range_name"] == "B152:G153"

    @patch("repositories.search_keywords.gss_search_keyword_repository.time.sleep")
    def test_retries_once_on_api_error(self, mock_sleep):
        ws = MagicMock()
        ws.update.side_effect = [gspread.exceptions.APIError(MagicMock()), None]
        repo = make_repo(ws)

        repo.add_many([[101, "keyword1", "t1"]], start_row=152)

        assert ws.update.call_count == 2
        mock_sleep.assert_called_once_with(60)

    @patch("repositories.search_keywords.gss_search_keyword_repository.time.sleep")
    def test_retries_once_on_connection_error(self, mock_sleep):
        ws = MagicMock()
        ws.update.side_effect = [requests.exceptions.ConnectionError(), None]
        repo = make_repo(ws)

        repo.add_many([[101, "keyword1", "t1"]], start_row=152)

        assert ws.update.call_count == 2
        mock_sleep.assert_called_once_with(60)

    @patch("repositories.search_keywords.gss_search_keyword_repository.time.sleep")
    def test_raises_gss_write_error_when_all_attempts_fail(self, mock_sleep):
        ws = MagicMock()
        ws.update.side_effect = gspread.exceptions.APIError(MagicMock())
        repo = make_repo(ws)

        with pytest.raises(GssWriteError):
            repo.add_many([[101, "keyword1", "t1"]], start_row=152)

        assert ws.update.call_count == 2
        mock_sleep.assert_called_once_with(60)


class TestExtractLatestTimestamp:
    def test_returns_last_timestamp_when_data_present(self):
        timestamp_values = ["Timestamps", "2026-01-01 00:00:00", "2026-01-02 00:00:00"]
        assert GssSearchKeywordRepository.extract_latest_timestamp(timestamp_values) == "2026-01-02 00:00:00"

    def test_returns_last_timestamp_with_single_entry(self):
        timestamp_values = ["Timestamps", "2026-01-01 00:00:00"]
        assert GssSearchKeywordRepository.extract_latest_timestamp(timestamp_values) == "2026-01-01 00:00:00"

    def test_returns_none_when_only_header_present(self):
        assert GssSearchKeywordRepository.extract_latest_timestamp(["Timestamps"]) is None

    def test_returns_none_when_empty(self):
        assert GssSearchKeywordRepository.extract_latest_timestamp([]) is None


class TestGetLatestSearchKeywordTimestamp:
    def test_reads_column_g_not_d(self):
        # Timestamp列はG列(col=7)。videosタブと異なりB〜D列の連続構成ではない
        # (blockers.md参照)。
        ws = MagicMock()
        ws.col_values.return_value = ["Timestamps", "2026-01-01 00:00:00"]
        repo = make_repo(ws)

        assert repo.get_latest_search_keyword_timestamp() == "2026-01-01 00:00:00"
        ws.col_values.assert_called_once_with(7)


class TestGetNextEmptyRow:
    def test_returns_raw_count_plus_one(self):
        # 生の(空文字列を除去しない)件数を使う。"search keywords"タブは1行目が空白・
        # 2行目がヘッダーのため、空文字列を除去すると次の空き行番号がヘッダー行と
        # 重なってしまう(blockers.md参照)。
        ws = MagicMock()
        ws.col_values.return_value = ["", "Id"]
        repo = make_repo(ws)

        assert repo.get_next_empty_row(2) == 3

    def test_does_not_strip_interior_blanks(self):
        ws = MagicMock()
        ws.col_values.return_value = ["", "Id", "1", "2"]
        repo = make_repo(ws)

        assert repo.get_next_empty_row(2) == 5
