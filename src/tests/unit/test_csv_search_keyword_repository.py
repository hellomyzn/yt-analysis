import csv

from repositories.search_keywords.csv_search_keyword_repository import CsvSearchKeywordRepository


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf_8") as f:
        writer = csv.writer(f)
        writer.writerow(["Id", "Keywords", "Timestamps"])
        writer.writerows(rows)


class TestTail:
    def test_returns_last_row(self, tmp_path):
        path = tmp_path / "search_keywords.csv"
        write_csv(
            path,
            [
                ["1", "first keyword", "2026-01-01 00:00:00"],
                ["2", "second keyword", "2026-01-02 00:00:00"],
            ],
        )
        assert CsvSearchKeywordRepository.tail(str(path), 1) == [["2", "second keyword", "2026-01-02 00:00:00"]]

    def test_handles_keyword_containing_comma(self, tmp_path):
        # 素朴なsplit(',')だと列がズレるキーワード(videosのタイトルで実際に確認済みの事故と同種)
        path = tmp_path / "search_keywords.csv"
        write_csv(
            path,
            [
                ["1", "workouts, cooking, outfits", "2026-01-01 00:00:00"],
            ],
        )
        result = CsvSearchKeywordRepository.tail(str(path), 1)
        assert result[0][1] == "workouts, cooking, outfits"
        assert result[0][2] == "2026-01-01 00:00:00"

    def test_returns_empty_list_when_no_data_rows(self, tmp_path):
        path = tmp_path / "search_keywords.csv"
        write_csv(path, [])
        assert CsvSearchKeywordRepository.tail(str(path), 1) == []


class TestGetLatestSearchKeyword:
    def test_returns_tail_of_one(self, tmp_path):
        path = tmp_path / "search_keywords.csv"
        write_csv(path, [["1", "keyword", "2026-01-01 00:00:00"]])
        repo = object.__new__(CsvSearchKeywordRepository)
        repo.path = str(path)

        assert repo.get_latest_search_keyword() == [["1", "keyword", "2026-01-01 00:00:00"]]


class TestAdd:
    def test_appends_row_to_csv(self, tmp_path):
        path = tmp_path / "search_keywords.csv"
        write_csv(path, [])
        repo = object.__new__(CsvSearchKeywordRepository)
        repo.path = str(path)

        repo.add([1, "new keyword", "2026-01-01 00:00:00"])

        with open(path, newline="", encoding="utf_8") as f:
            rows = list(csv.reader(f))
        assert rows[-1] == ["1", "new keyword", "2026-01-01 00:00:00"]
