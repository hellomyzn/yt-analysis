import csv

from repositories.videos.csv_video_repository import CsvVideoRepository


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf_8") as f:
        writer = csv.writer(f)
        writer.writerow(["Id", "Titles", "Channels", "Urls", "Timestamps"])
        writer.writerows(rows)


class TestTail:
    def test_returns_last_row(self, tmp_path):
        path = tmp_path / "videos.csv"
        write_csv(
            path,
            [
                ["1", "first video", "channel A", "https://example.com/a", "2026-01-01 00:00:00"],
                ["2", "second video", "channel B", "https://example.com/b", "2026-01-02 00:00:00"],
            ],
        )
        assert CsvVideoRepository.tail(str(path), 1) == [
            ["2", "second video", "channel B", "https://example.com/b", "2026-01-02 00:00:00"]
        ]

    def test_handles_title_containing_comma(self, tmp_path):
        # 素朴なsplit(',')だと列がズレるタイトル(実データで3,345件確認済み)
        path = tmp_path / "videos.csv"
        write_csv(
            path,
            [
                [
                    "1",
                    "workouts, cooking, outfits etc.",
                    "channel A",
                    "https://example.com/a",
                    "2026-01-01 00:00:00",
                ],
            ],
        )
        result = CsvVideoRepository.tail(str(path), 1)
        assert result[0][1] == "workouts, cooking, outfits etc."
        assert result[0][3] == "https://example.com/a"

    def test_returns_empty_list_when_no_data_rows(self, tmp_path):
        path = tmp_path / "videos.csv"
        write_csv(path, [])
        assert CsvVideoRepository.tail(str(path), 1) == []
