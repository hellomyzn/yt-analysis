from services.search_keyword_service import SearchKeywordService


class TestGetCsvNextId:
    def test_increments_from_latest_id(self):
        latest_search_keyword = [["5", "keyword", "2024-01-01 00:00:00"]]
        assert SearchKeywordService.get_csv_next_id(latest_search_keyword) == 6

    def test_increments_from_double_digit_id(self):
        latest_search_keyword = [["12", "keyword", "2024-01-01 00:00:00"]]
        assert SearchKeywordService.get_csv_next_id(latest_search_keyword) == 13

    def test_returns_one_when_no_existing_search_keyword(self):
        assert SearchKeywordService.get_csv_next_id([]) == 1


class TestGetGssNextId:
    def test_increments_from_latest_id(self):
        ids = ["ID", "1", "2", "3"]
        assert SearchKeywordService.get_gss_next_id(ids) == 4

    def test_increments_from_double_digit_id(self):
        ids = ["ID", "1", "10"]
        assert SearchKeywordService.get_gss_next_id(ids) == 11

    def test_returns_one_when_only_header_present(self):
        assert SearchKeywordService.get_gss_next_id(["ID"]) == 1


class TestTimestampsMatch:
    def test_returns_true_for_identical_strings(self):
        assert SearchKeywordService._timestamps_match("2026-01-01 00:00:00", "2026-01-01 00:00:00") is True

    def test_returns_true_when_gss_display_drops_leading_zero(self):
        # G列の日付検証によりGoogle Sheetsが表示形式を変える(秒単位の0埋めが外れる)
        # ケースの回帰テスト(blockers.md参照)。
        assert SearchKeywordService._timestamps_match("2026-01-01 00:00:00", "2026-01-01 0:00:00") is True

    def test_returns_false_for_different_timestamps(self):
        assert SearchKeywordService._timestamps_match("2026-01-01 00:00:00", "2026-01-02 00:00:00") is False

    def test_returns_false_when_gss_value_is_not_a_parseable_timestamp(self):
        assert SearchKeywordService._timestamps_match("2026-01-01 00:00:00", "not a timestamp") is False
