from repositories.videos.gss_video_repository import GssVideoRepository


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
