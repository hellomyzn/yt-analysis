import json
import logging
from configparser import ConfigParser
from datetime import datetime

from repositories.search_keywords.csv_search_keyword_repository import CsvSearchKeywordRepository
from repositories.search_keywords.gss_search_keyword_repository import GssSearchKeywordRepository

logger_pro = logging.getLogger("production")


class CsvGssMismatchError(Exception):
    """CSVとGSSの最新検索キーワードが一致せず、ID採番がズレている疑いがある場合に送出する。"""


class SearchKeywordService(object):
    def __init__(self, csv_repo=None, gss_repo=None):
        config_file = "config/config.ini"
        CONFIG = ConfigParser()
        CONFIG.read(config_file)

        self.search_history_path = CONFIG["PATH"]["SEARCH_HISTORY"]
        self.csv_repo = csv_repo or CsvSearchKeywordRepository()
        self.gss_repo = gss_repo or GssSearchKeywordRepository()

    def retrieve_search_keywords(self):
        json_open = open(self.search_history_path, "r")
        search_history_json_data = json.load(json_open)
        # Takeoutの出力は新しい順のため、videosと同じく古い順に直す
        # (retrieve_new_search_keywords()がCSV末尾行のタイムスタンプを「その回の最新」
        # として比較するため、古い順でないと差分抽出が壊れる)
        search_history_json_data.reverse()

        search_keywords = []
        search_ads = []

        for s in search_history_json_data:
            if "details" in s:
                search_ads.append(s)
                continue

            # "Searched for "プレフィックスを除去する。str.strip()は引数を文字集合として
            # 扱うため、キーワードが"Searched for "に含まれる文字(s,e,a,r,c,h,d,f,o等)で
            # 始まる/終わる場合にキーワード自体を壊してしまう(例: "Searched for face" -> ""、
            # "Searched for race car" -> "")。removeprefix()で文字列として正確に除去する。
            keyword = s["title"].removeprefix("Searched for ")
            # 2023-06-18T12:12:24.318Z -> 2023-06-18 12:12:24
            # 2023-06-12T21:33:12Z -> 2023-06-12 21:33:12
            timestamp_str = s["time"].replace("T", " ").strip("Z").split(".")[0]
            timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")

            search_keywords.append([keyword, timestamp])

        return search_keywords, search_ads

    def retrieve_new_search_keywords(self, all_search_keywords: list) -> list:
        latest_search_keyword = self.csv_repo.get_latest_search_keyword()

        if not latest_search_keyword:
            return all_search_keywords

        latest_date_str = latest_search_keyword[0][-1]
        latest_date = datetime.strptime(latest_date_str, "%Y-%m-%d %H:%M:%S")

        new_search_keywords = []
        for k in all_search_keywords:
            timestamp = k[1]
            if timestamp > latest_date:
                new_search_keywords.append(k)

        return new_search_keywords

    @classmethod
    def get_csv_next_id(cls, latest_search_keyword: list) -> int:
        if not latest_search_keyword:
            return 1

        return int(latest_search_keyword[0][0]) + 1

    @classmethod
    def get_gss_next_id(cls, ids: list) -> int:
        if len(ids) == 1:
            return 1

        return int(ids[-1]) + 1

    def check_csv_gss_consistency(self, latest_csv: list) -> None:
        """CSVとGSSの最新検索キーワードのTimestampを突き合わせ、ID採番がズレていないかを確認する。

        `VideoService.check_csv_gss_consistency()`と同じ考え方(CSVの末尾行読み取りの
        可視性遅延によるID重複の再発検知、.steering/20270101-csv-gss-diff-investigation/design.md参照)。
        検索キーワードにはURLに相当する列が無いため、Timestamp列(秒単位で一意性が高い)を
        突き合わせ対象にする。

        実際の"search keywords"タブのTimestamp列(G列)には日付のみ許可する厳密な
        データ検証が設定されており、Google Sheetsが入力文字列を日付として解釈して
        表示形式を変えてしまう(例: "2026-01-01 00:00:00" → "2026-01-01 0:00:00"、
        時刻の0埋めが外れる)。そのため生文字列のまま比較すると常に不一致になって
        しまう(実機で確認、.steering/20270101-search-keyword-persistence/blockers.md参照)。
        `datetime`としてパースしてから比較することで、この表示形式差を吸収する。

        CSV・GSSの両方にまだデータが無い(初回実行)場合のみチェックをスキップする。
        片方にだけデータが無い状態は、ファイルが異常にリセットされた可能性がある
        ため不整合として扱う(安全側に倒す)。
        """
        csv_timestamp = latest_csv[0][-1] if latest_csv else None
        gss_timestamp = self.gss_repo.get_latest_search_keyword_timestamp()

        if csv_timestamp is None and gss_timestamp is None:
            return

        if csv_timestamp is None or gss_timestamp is None or not self._timestamps_match(csv_timestamp, gss_timestamp):
            raise CsvGssMismatchError(
                f"CSVとGSSの最新検索キーワードが一致しません(csv={csv_timestamp}, gss={gss_timestamp})。"
                "ID採番がズレている可能性があるため追記を中断しました。"
                "手動で両ストアの最新行を確認してください。"
            )

    @classmethod
    def _timestamps_match(cls, csv_timestamp: str, gss_timestamp: str) -> bool:
        try:
            return datetime.strptime(csv_timestamp, "%Y-%m-%d %H:%M:%S") == datetime.strptime(
                gss_timestamp, "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            return False

    def add_new_search_keywords(self, search_keywords: list) -> None:
        lk = self.csv_repo.get_latest_search_keyword()
        self.check_csv_gss_consistency(lk)

        csv_next_id = SearchKeywordService.get_csv_next_id(lk)

        ids = self.gss_repo.retrieve_column_values(2)
        gss_next_id = SearchKeywordService.get_gss_next_id(ids)
        gss_start_row = self.gss_repo.get_next_empty_row(2)

        search_keywords_to_gss = []
        for search_keyword in search_keywords:
            search_keyword_to_csv = search_keyword.copy()
            search_keyword_to_csv.insert(0, csv_next_id)
            self.csv_repo.add(search_keyword_to_csv)
            csv_next_id += 1

            search_keyword_to_gss = search_keyword.copy()
            search_keyword_to_gss.insert(0, gss_next_id)
            search_keywords_to_gss.append(search_keyword_to_gss)
            gss_next_id += 1

        self.gss_repo.add_many(search_keywords_to_gss, gss_start_row)
