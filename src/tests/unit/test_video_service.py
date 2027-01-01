from services.video_service import VideoService


class TestGetCsvNextId:
    def test_increments_from_latest_id(self):
        latest_video = [["5", "title", "channel", "url", "2024-01-01 00:00:00"]]
        assert VideoService.get_csv_next_id(latest_video) == 6

    def test_increments_from_double_digit_id(self):
        latest_video = [["12", "title", "channel", "url", "2024-01-01 00:00:00"]]
        assert VideoService.get_csv_next_id(latest_video) == 13

    def test_returns_one_when_no_existing_video(self):
        assert VideoService.get_csv_next_id([]) == 1


class TestGetGssNextId:
    def test_increments_from_latest_id(self):
        ids = ["ID", "1", "2", "3"]
        assert VideoService.get_gss_next_id(ids) == 4

    def test_increments_from_double_digit_id(self):
        ids = ["ID", "1", "10"]
        assert VideoService.get_gss_next_id(ids) == 11

    def test_returns_one_when_only_header_present(self):
        assert VideoService.get_gss_next_id(["ID"]) == 1


class TestNormalizeTitle:
    def test_replaces_embedded_newline_with_space(self):
        # Issue #1: タイトルに改行が含まれるとCSVが複数行にまたがって見える
        title = "今まで泣いたのは、カード乱闘がなくなったときだけ。\nみんなはいつ戻ってきてほしい？"
        assert VideoService.normalize_title(title) == (
            "今まで泣いたのは、カード乱闘がなくなったときだけ。 みんなはいつ戻ってきてほしい？"
        )

    def test_collapses_multiple_whitespace(self):
        assert VideoService.normalize_title("workouts,  cooking,\toutfits") == "workouts, cooking, outfits"

    def test_leaves_single_line_title_unchanged(self):
        assert VideoService.normalize_title("normal title") == "normal title"

    def test_returns_empty_string_for_whitespace_only(self):
        assert VideoService.normalize_title("   \n  ") == ""
