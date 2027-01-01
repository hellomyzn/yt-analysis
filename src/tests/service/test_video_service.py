from unittest.mock import MagicMock

import pytest
from services.video_service import CsvGssMismatchError, VideoService


def make_service(csv_repo=None, gss_repo=None):
    return VideoService(
        json_repo=MagicMock(),
        csv_repo=csv_repo or MagicMock(),
        gss_repo=gss_repo or MagicMock(),
    )


class TestCheckCsvGssConsistency:
    def test_passes_when_urls_match(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_video.return_value = [["5", "title", "channel", "https://example.com/a", "t"]]
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/a"

        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        service.check_csv_gss_consistency()  # no exception

    def test_raises_when_urls_mismatch(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_video.return_value = [["5", "title", "channel", "https://example.com/a", "t"]]
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/b"

        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency()

    def test_skips_check_when_csv_is_empty(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_video.return_value = []
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = "https://example.com/a"

        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        service.check_csv_gss_consistency()  # no exception
        gss_repo.get_latest_video_url.assert_not_called()

    def test_skips_check_when_gss_is_empty(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_video.return_value = [["5", "title", "channel", "https://example.com/a", "t"]]
        gss_repo = MagicMock()
        gss_repo.get_latest_video_url.return_value = None

        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        service.check_csv_gss_consistency()  # no exception
