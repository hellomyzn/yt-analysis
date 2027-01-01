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
    def test_converts_values_to_strings(self):
        search_keywords = [[101, "keyword1", "2026-01-01 00:00:00"]]
        assert GssSearchKeywordRepository.build_rows(search_keywords) == [["101", "keyword1", "2026-01-01 00:00:00"]]

    def test_handles_multiple_search_keywords(self):
        search_keywords = [
            [101, "keyword1", "t1"],
            [102, "keyword2", "t2"],
        ]
        rows = GssSearchKeywordRepository.build_rows(search_keywords)
        assert len(rows) == 2
        assert rows[1] == ["102", "keyword2", "t2"]


class TestBuildRange:
    def test_single_row(self):
        assert GssSearchKeywordRepository.build_range(start_row=152, count=1) == "B152:D152"

    def test_multiple_rows(self):
        assert GssSearchKeywordRepository.build_range(start_row=152, count=3) == "B152:D154"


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
            range_name="B152:D152",
            values=[["101", "keyword1", "t1"]],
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

        assert ws.update.call_args.kwargs["range_name"] == "B152:D153"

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
