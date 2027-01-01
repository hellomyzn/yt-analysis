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
