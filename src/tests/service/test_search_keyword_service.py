import csv as csv_module
import json
from datetime import datetime
from unittest.mock import MagicMock

import pytest
from repositories.search_keywords.csv_search_keyword_repository import CsvSearchKeywordRepository
from services.search_keyword_service import CsvGssMismatchError, SearchKeywordService


def make_service(csv_repo=None, gss_repo=None):
    return SearchKeywordService(
        csv_repo=csv_repo or MagicMock(),
        gss_repo=gss_repo or MagicMock(),
    )


def make_service_with_history(path, csv_repo=None, gss_repo=None):
    # __init__は実際にconfig/config.iniからSEARCH_HISTORYパスを読むため、
    # テスト用JSONファイルを使うにはインスタンス生成をバイパスする。
    service = object.__new__(SearchKeywordService)
    service.search_history_path = str(path)
    service.csv_repo = csv_repo or MagicMock()
    service.gss_repo = gss_repo or MagicMock()
    return service


LATEST_CSV_SEARCH_KEYWORD = [["5", "keyword", "2026-01-01 00:00:00"]]


class TestCheckCsvGssConsistency:
    def test_passes_when_timestamps_match(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = "2026-01-01 00:00:00"
        service = make_service(gss_repo=gss_repo)

        service.check_csv_gss_consistency(LATEST_CSV_SEARCH_KEYWORD)  # no exception

    def test_raises_when_timestamps_mismatch(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = "2026-01-02 00:00:00"
        service = make_service(gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency(LATEST_CSV_SEARCH_KEYWORD)

    def test_skips_check_when_both_csv_and_gss_are_empty(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = None
        service = make_service(gss_repo=gss_repo)

        service.check_csv_gss_consistency([])  # no exception

    def test_raises_when_csv_is_empty_but_gss_has_data(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = "2026-01-01 00:00:00"
        service = make_service(gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency([])

    def test_raises_when_gss_is_empty_but_csv_has_data(self):
        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = None
        service = make_service(gss_repo=gss_repo)

        with pytest.raises(CsvGssMismatchError):
            service.check_csv_gss_consistency(LATEST_CSV_SEARCH_KEYWORD)


class TestRetrieveSearchKeywords:
    def test_returns_keywords_in_chronological_order(self, tmp_path):
        # TakeoutのJSONは新しい順のため、返り値は古い順に直っていること
        # (retrieve_new_search_keywords()がCSV末尾=最新という前提で動くため)。
        path = tmp_path / "search-history.json"
        path.write_text(
            json.dumps(
                [
                    {"title": "Searched for newer keyword", "time": "2026-01-02T00:00:00Z"},
                    {"title": "Searched for older keyword", "time": "2026-01-01T00:00:00Z"},
                ]
            ),
            encoding="utf-8",
        )
        service = make_service_with_history(path)

        search_keywords, search_ads = service.retrieve_search_keywords()

        assert [k[0] for k in search_keywords] == ["older keyword", "newer keyword"]
        assert search_ads == []

    def test_excludes_ads(self, tmp_path):
        path = tmp_path / "search-history.json"
        path.write_text(
            json.dumps(
                [
                    {"title": "Searched for ad", "details": [{"name": "From Google Ads"}]},
                    {"title": "Searched for normal keyword", "time": "2026-01-01T00:00:00Z"},
                ]
            ),
            encoding="utf-8",
        )
        service = make_service_with_history(path)

        search_keywords, search_ads = service.retrieve_search_keywords()

        assert len(search_keywords) == 1
        assert search_keywords[0][0] == "normal keyword"
        assert len(search_ads) == 1

    def test_extracts_keyword_without_corrupting_text_starting_or_ending_with_prefix_letters(self, tmp_path):
        # 既存バグの回帰テスト: str.strip("Searched for ")は引数を文字集合として扱うため、
        # "Searched for face"や"Searched for race car"が空文字列になっていた。
        path = tmp_path / "search-history.json"
        path.write_text(
            json.dumps(
                [
                    # TakeoutのJSONは新しい順のため、入力データも新しい順で与える
                    {"title": "Searched for race car", "time": "2026-01-01T00:00:01Z"},
                    {"title": "Searched for face", "time": "2026-01-01T00:00:00Z"},
                ]
            ),
            encoding="utf-8",
        )
        service = make_service_with_history(path)

        search_keywords, _ = service.retrieve_search_keywords()

        assert [k[0] for k in search_keywords] == ["face", "race car"]

    def test_returns_empty_lists_when_no_history(self, tmp_path):
        path = tmp_path / "search-history.json"
        path.write_text("[]", encoding="utf-8")
        service = make_service_with_history(path)

        assert service.retrieve_search_keywords() == ([], [])


class TestRetrieveNewSearchKeywords:
    def test_returns_all_when_csv_has_no_data(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_search_keyword.return_value = []
        service = make_service(csv_repo=csv_repo)
        all_keywords = [["k1", datetime(2026, 1, 1)], ["k2", datetime(2026, 1, 2)]]

        assert service.retrieve_new_search_keywords(all_keywords) == all_keywords

    def test_returns_only_keywords_newer_than_latest_csv_timestamp(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_search_keyword.return_value = [["3", "k0", "2026-01-01 00:00:00"]]
        service = make_service(csv_repo=csv_repo)
        all_keywords = [
            ["k1", datetime(2026, 1, 1, 0, 0, 0)],
            ["k2", datetime(2026, 1, 2, 0, 0, 0)],
        ]

        assert service.retrieve_new_search_keywords(all_keywords) == [["k2", datetime(2026, 1, 2, 0, 0, 0)]]

    def test_returns_empty_when_rerun_with_already_persisted_keywords(self):
        # Issueの完了条件(連続実行しても重複追記されない)の直接的な検証:
        # CSVの最新行が既に全件分反映されている状態で、同じ全件リストを再度渡しても
        # 新規として検出されない。
        csv_repo = MagicMock()
        csv_repo.get_latest_search_keyword.return_value = [["2", "k2", "2026-01-02 00:00:00"]]
        service = make_service(csv_repo=csv_repo)
        already_persisted = [
            ["k1", datetime(2026, 1, 1, 0, 0, 0)],
            ["k2", datetime(2026, 1, 2, 0, 0, 0)],
        ]

        assert service.retrieve_new_search_keywords(already_persisted) == []


class TestAddNewSearchKeywords:
    def test_writes_csv_per_keyword_and_gss_in_a_single_batch(self):
        csv_repo = MagicMock()
        csv_repo.get_latest_search_keyword.return_value = LATEST_CSV_SEARCH_KEYWORD  # latest id=5
        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = "2026-01-01 00:00:00"
        gss_repo.retrieve_column_values.return_value = ["Id", "1", "2", "3", "4", "5"]  # next id=6
        gss_repo.get_next_empty_row.return_value = 7  # 生の件数(6)+1
        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        search_keywords = [
            ["keyword1", "t1"],
            ["keyword2", "t2"],
        ]

        service.add_new_search_keywords(search_keywords)

        assert csv_repo.add.call_args_list == [
            (([6, "keyword1", "t1"],),),
            (([7, "keyword2", "t2"],),),
        ]
        gss_repo.add_many.assert_called_once_with(
            [
                [6, "keyword1", "t1"],
                [7, "keyword2", "t2"],
            ],
            7,  # get_next_empty_row(2)の戻り値
        )


class TestRerunDoesNotDuplicate:
    def test_running_add_new_search_keywords_twice_does_not_duplicate_csv_rows(self, tmp_path):
        path = tmp_path / "search_keywords.csv"
        with open(path, "w", newline="", encoding="utf_8") as f:
            csv_module.writer(f).writerow(["Id", "Keywords", "Timestamps"])

        csv_repo = object.__new__(CsvSearchKeywordRepository)
        csv_repo.path = str(path)

        gss_repo = MagicMock()
        gss_repo.get_latest_search_keyword_timestamp.return_value = None
        gss_repo.retrieve_column_values.return_value = ["Id"]
        gss_repo.get_next_empty_row.return_value = 2

        service = make_service(csv_repo=csv_repo, gss_repo=gss_repo)

        all_keywords = [
            ["keyword1", datetime(2026, 1, 1, 0, 0, 0)],
            ["keyword2", datetime(2026, 1, 2, 0, 0, 0)],
        ]

        # 1回目の実行(make run相当)
        new_keywords_first_run = service.retrieve_new_search_keywords(all_keywords)
        service.add_new_search_keywords(new_keywords_first_run)

        # GSS側も1回目の書き込みが反映された状態を模倣する
        gss_repo.get_latest_search_keyword_timestamp.return_value = "2026-01-02 00:00:00"
        gss_repo.retrieve_column_values.return_value = ["Id", "1", "2"]
        gss_repo.get_next_empty_row.return_value = 4

        # 2回目の実行(同じ検索履歴全件を再取得したと仮定。make runを連続実行するケース)
        new_keywords_second_run = service.retrieve_new_search_keywords(all_keywords)
        service.add_new_search_keywords(new_keywords_second_run)

        with open(path, newline="", encoding="utf_8") as f:
            rows = list(csv_module.reader(f))

        assert new_keywords_second_run == []
        assert rows[1:] == [
            ["1", "keyword1", "2026-01-01 00:00:00"],
            ["2", "keyword2", "2026-01-02 00:00:00"],
        ]
