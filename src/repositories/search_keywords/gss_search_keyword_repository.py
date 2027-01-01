import logging
import time
from configparser import ConfigParser

import gspread
import requests
from google.oauth2.service_account import Credentials

logger_pro = logging.getLogger("production")


class GssWriteError(Exception):
    """GSSへの書き込みがリトライしても失敗した場合に送出する。"""


class GssSearchKeywordRepository(object):
    def __init__(self):
        config_file = "config/config.ini"
        CONFIG = ConfigParser()
        CONFIG.read(config_file)
        self.ws = GssSearchKeywordRepository.connect_gspread(
            CONFIG["GSPREAD"]["JSONF_PATH"],
            CONFIG["GSPREAD"]["SPREADSHEET_KEY"],
            CONFIG["GSPREAD"]["SPREADSHEET_NAME_SEARCH_KEYWORD"],
        )

    @classmethod
    def connect_gspread(cls, jsonf: str, key: str, sheet_name: str) -> gspread:
        scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
        credentials = Credentials.from_service_account_file(jsonf, scopes=scopes)
        gc = gspread.authorize(credentials)
        SPREADSHEET_KEY = key
        worksheet = gc.open_by_key(SPREADSHEET_KEY).worksheet(sheet_name)

        return worksheet

    def retrieve_column_values(self, col: int) -> list:
        cols = list(filter(None, self.ws.col_values(col)))
        return cols

    @classmethod
    def extract_latest_timestamp(cls, timestamp_values: list) -> str | None:
        # timestamp_values[0]はヘッダーのため、ヘッダーのみ(1件)の場合はまだデータが無い
        if len(timestamp_values) <= 1:
            return None

        return timestamp_values[-1]

    def get_latest_search_keyword_timestamp(self) -> str | None:
        # Timestamp列(col=4。search_keyword_to_gss=[id, keyword, timestamp]をenumerate(start=2)で
        # 書き込んでいるため、id=2, keyword=3, timestamp=4)
        timestamp_values = self.retrieve_column_values(4)
        return GssSearchKeywordRepository.extract_latest_timestamp(timestamp_values)

    @classmethod
    def build_rows(cls, search_keywords: list) -> list:
        return [[str(value) for value in search_keyword] for search_keyword in search_keywords]

    @classmethod
    def build_range(cls, start_row: int, count: int) -> str:
        end_row = start_row + count - 1
        return f"B{start_row}:D{end_row}"

    def add_many(self, search_keywords: list, start_row: int) -> None:
        """search_keywords: 各要素は[id, keyword, timestamp]のリスト。
        start_row: 書き込み開始行(1-indexed)。呼び出し元(SearchKeywordService.add_new_search_keywords)が
        retrieve_column_values(2)の結果から計算して渡す。

        `GssVideoRepository.add_many()`と同じ理由(Issue #12: append_rowsがA列を
        テーブル外と誤認識し書き込み先が1列右にずれる不具合)で、書き込み先の範囲
        (B列〜D列、行番号は明示計算)をAPIに直接指定するupdate()を使う。
        """
        if not search_keywords:
            return

        rows = GssSearchKeywordRepository.build_rows(search_keywords)
        range_name = GssSearchKeywordRepository.build_range(start_row, len(search_keywords))
        max_attempts = 2
        last_error = None

        for attempt in range(1, max_attempts + 1):
            try:
                self.ws.update(range_name=range_name, values=rows, value_input_option="USER_ENTERED")
                return
            except gspread.exceptions.APIError as exc:
                print(f"API ERROR: {exc}")
                last_error = exc
            except requests.exceptions.ConnectionError as exc:
                print(f"Connection Error: {exc}")
                last_error = exc

            if attempt < max_attempts:
                time.sleep(60)

        # リトライしても失敗した場合、ここで例外を握りつぶすと「CSVにはN件書き込まれたが
        # GSSには1件も反映されていない」状態に気づけないまま処理が正常終了してしまうため、
        # 呼び出し元(SearchKeywordService.add_new_search_keywords → controller)が
        # 捕捉できる例外として送出する。
        raise GssWriteError(
            f"GSSへの書き込みが{max_attempts}回とも失敗しました"
            f"({len(search_keywords)}件の新規検索キーワードが未反映です): {last_error}"
        ) from last_error
