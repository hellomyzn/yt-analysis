from unittest.mock import MagicMock

import pytest
from services.video_service import CsvGssMismatchError, VideoService


def make_service(csv_repo=None, gss_repo=None):
    return VideoService(
        json_repo=MagicMock(),
        csv_repo=csv_repo or MagicMock(),
        gss_repo=gss_repo or MagicMock(),
    )


LATEST_CSV_VIDEO = [["5", "title", "channel", "https://example.com/a", "t"]]


class TestCheckCsvGssConsistency:
    def test_passes_when_urls_match(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/a"
        service = make_service(gss_repo=gss_repo)

        service.check_csv_gss_consistency(LATEST_CSV_VIDEO)  # no exception

    def test_raises_when_urls_mismatch(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/b"
        service = make_service(gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency(LATEST_CSV_VIDEO)

    def test_skips_check_when_both_csv_and_gss_are_empty(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = None
        service = make_service(gss_repo=gss_repo)

        service.check_csv_gss_consistency([])  # no exception

    def test_raises_when_csv_is_empty_but_gss_has_data(self):
        # CSVだけが空(異常リセット等)でGSSに既存データがある非対称なケースは
        # 「初回実行」と区別できないため、安全側に倒して不整合として扱う。
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/a"
        service = make_service(gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency([])

    def test_raises_when_gss_is_empty_but_csv_has_data(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = None
        service = make_service(gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency(LATEST_CSV_VIDEO)


class TestAddNewVideos:
    def test_writes_csv_per_video_and_gss_in_a_single_batch(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_video.return_value = LATEST_CSV_VIDEO  # latest id=5, url matches gss below
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/a"
        gss_repo.retrieve_column_values.return_value = ["Id", "1", "2", "3", "4", "5"]  # next id=6
        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        videos = [
            ["title1", "channel1", "https://example.com/b", "t1"],
            ["title2", "channel2", "https://example.com/c", "t2"],
        ]

        service.add_new_videos(videos)

        assert csv_repo.add.call_args_list == [
            (([6, "title1", "channel1", "https://example.com/b", "t1"],),),
            (([7, "title2", "channel2", "https://example.com/c", "t2"],),),
        ]
        gss_repo.add_many.assert_called_once_with(
            [
                [6, "title1", "channel1", "https://example.com/b", "t1"],
                [7, "title2", "channel2", "https://example.com/c", "t2"],
            ],
            7,  # start_row = len(ids)(6) + 1
        )
