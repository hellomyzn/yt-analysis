from unittest.mock import MagicMock, patch

import gspread
import pytest
import requests
from repositories.videos.gss_video_repository import GssVideoRepository, GssWriteError


def make_repo(ws=None):
    # __init__は実際にGoogle Sheets APIへ接続するため、インスタンス生成をバイパスして
    # self.wsだけをモックに差し替える(development-guidelines.mdのテスト方針参照)。
    repo = object.__new__(GssVideoRepository)
    repo.ws = ws or MagicMock()
    return repo


class TestBuildRows:
    def test_converts_values_to_strings(self):
        videos = [[101, "title1", "channel1", "https://example.com/a", "2026-01-01 00:00:00"]]
        assert GssVideoRepository.build_rows(videos) == [
            ["101", "title1", "channel1", "https://example.com/a", "2026-01-01 00:00:00"]
        ]

    def test_handles_multiple_videos(self):
        videos = [
            [101, "title1", "channel1", "https://example.com/a", "t1"],
            [102, "title2", "channel2", "https://example.com/b", "t2"],
        ]
        rows = GssVideoRepository.build_rows(videos)
        assert len(rows) == 2
        assert rows[1] == ["102", "title2", "channel2", "https://example.com/b", "t2"]


class TestBuildRange:
    def test_single_row(self):
        assert GssVideoRepository.build_range(start_row=152, count=1) == "B152:F152"

    def test_multiple_rows(self):
        assert GssVideoRepository.build_range(start_row=152, count=3) == "B152:F154"


class TestAddMany:
    def test_does_nothing_when_no_videos(self):
        ws = MagicMock()
        repo = make_repo(ws)

        repo.add_many([], start_row=2)

        ws.update.assert_not_called()

    def test_updates_the_computed_range_in_a_single_call(self):
        ws = MagicMock()
        repo = make_repo(ws)
        videos = [[101, "title1", "channel1", "https://example.com/a", "t1"]]

        repo.add_many(videos, start_row=152)

        ws.update.assert_called_once_with(
            range_name="B152:F152",
            values=[["101", "title1", "channel1", "https://example.com/a", "t1"]],
            value_input_option="USER_ENTERED",
        )

    def test_range_spans_all_new_rows(self):
        ws = MagicMock()
        repo = make_repo(ws)
        videos = [
            [101, "title1", "channel1", "https://example.com/a", "t1"],
            [102, "title2", "channel2", "https://example.com/b", "t2"],
        ]

        repo.add_many(videos, start_row=152)

        assert ws.update.call_args.kwargs["range_name"] == "B152:F153"

    @patch("repositories.videos.gss_video_repository.time.sleep")
    def test_retries_once_on_api_error(self, mock_sleep):
        ws = MagicMock()
        ws.update.side_effect = [gspread.exceptions.APIError(MagicMock()), None]
        repo = make_repo(ws)

        repo.add_many([[101, "title1", "channel1", "https://example.com/a", "t1"]], start_row=152)

        assert ws.update.call_count == 2
        mock_sleep.assert_called_once_with(60)

    @patch("repositories.videos.gss_video_repository.time.sleep")
    def test_retries_once_on_connection_error(self, mock_sleep):
        ws = MagicMock()
        ws.update.side_effect = [requests.exceptions.ConnectionError(), None]
        repo = make_repo(ws)

        repo.add_many([[101, "title1", "channel1", "https://example.com/a", "t1"]], start_row=152)

        assert ws.update.call_count == 2
        mock_sleep.assert_called_once_with(60)

    @patch("repositories.videos.gss_video_repository.time.sleep")
    def test_raises_gss_write_error_when_all_attempts_fail(self, mock_sleep):
        # 2回ともAPIErrorで失敗した場合、例外を握りつぶさずGssWriteErrorとして
        # 送出する(呼び出し元が「CSVには書き込まれたがGSSには未反映」と気づけるように)。
        ws = MagicMock()
        ws.update.side_effect = gspread.exceptions.APIError(MagicMock())
        repo = make_repo(ws)

        with pytest.raises(GssWriteError):
            repo.add_many([[101, "title1", "channel1", "https://example.com/a", "t1"]], start_row=152)

        assert ws.update.call_count == 2
        mock_sleep.assert_called_once_with(60)


class TestExtractLatestUrl:
    def test_returns_last_url_when_data_present(self):
        url_values = ["Urls", "https://example.com/a", "https://example.com/b"]
        assert GssVideoRepository.extract_latest_url(url_values) == "https://example.com/b"

    def test_returns_last_url_with_single_entry(self):
        url_values = ["Urls", "https://example.com/a"]
        assert GssVideoRepository.extract_latest_url(url_values) == "https://example.com/a"

    def test_returns_none_when_only_header_present(self):
        assert GssVideoRepository.extract_latest_url(["Urls"]) is None

    def test_returns_none_when_empty(self):
        assert GssVideoRepository.extract_latest_url([]) is None
