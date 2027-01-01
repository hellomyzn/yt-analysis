import logging
import time
from configparser import ConfigParser

import gspread
import requests
from google.oauth2.service_account import Credentials

logger_pro = logging.getLogger("production")


class GssWriteError(Exception):
    """GSSへの書き込みがリトライしても失敗した場合に送出する。"""


class GssVideoRepository(object):
    def __init__(self):
        config_file = "config/config.ini"
        CONFIG = ConfigParser()
        CONFIG.read(config_file)
        self.ws = GssVideoRepository.connect_gspread(
            CONFIG["GSPREAD"]["JSONF_PATH"],
            CONFIG["GSPREAD"]["SPREADSHEET_KEY"],
            CONFIG["GSPREAD"]["SPREADSHEET_NAME_VIDEO"],
        )

    @classmethod
    def connect_gspread(cls, jsonf: str, key: str, sheet_name: str) -> gspread:
        scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
        credentials = Credentials.from_service_account_file(jsonf, scopes=scopes)
        gc = gspread.authorize(credentials)
        SPREADSHEET_KEY = key
        worksheet = gc.open_by_key(SPREADSHEET_KEY).worksheet(sheet_name)

        return worksheet

    @classmethod
    def tail(cls, path: str, n: int) -> list:
        return []

    def get_all(self) -> list:
        return []

    def get_latest_video(self) -> list:
        latest_video = GssVideoRepository.tail(self.path, 1)
        return latest_video

    def retrieve_column_values(self, col: int) -> list:
        cols = list(filter(None, self.ws.col_values(col)))
        return cols

    @classmethod
    def extract_latest_url(cls, url_values: list) -> str | None:
        # url_values[0]はヘッダーのため、ヘッダーのみ(1件)の場合はまだデータが無い
        if len(url_values) <= 1:
            return None

        return url_values[-1]

    def get_latest_video_url(self) -> str | None:
        # URL列(col=5。video_to_gss=[id, title, channel, url, timestamp]をenumerate(start=2)で
        # 書き込んでいるため、id=2, title=3, channel=4, url=5, timestamp=6)
        url_values = self.retrieve_column_values(5)
        return GssVideoRepository.extract_latest_url(url_values)

    @classmethod
    def build_rows(cls, videos: list) -> list:
        return [[str(value) for value in video] for video in videos]

    @classmethod
    def build_range(cls, start_row: int, count: int) -> str:
        end_row = start_row + count - 1
        return f"B{start_row}:F{end_row}"

    def add_many(self, videos: list, start_row: int) -> None:
        """videos: 各要素は[id, title, channel, url, timestamp]のリスト。
        start_row: 書き込み開始行(1-indexed)。呼び出し元(VideoService.add_new_videos)が
        retrieve_column_values(2)の結果から計算して渡す。

        以前は動画1件ごとにupdate_cellを5回(列ごと)呼んでいたため、これをまとめて
        append_rowsで1回のAPI呼び出しに集約していた(Issue #6)。しかしappend_rowsは
        「シート上で実際に値が入っている範囲」を自動検出して追記位置を決めるため、
        A列(id列の左隣、常に空)が一度も書き込まれていないとA列をテーブル外と誤認識し、
        書き込み先が1列右にずれる不具合が発生した(2027-01-01, Issue #12で実機確認)。
        このため、書き込み先の範囲(B列〜F列、行番号は明示計算)をAPIに直接指定する
        update()に変更した(1回のAPI呼び出しで済む点はappend_rowsと同じ)。
        """
        if not videos:
            return

        rows = GssVideoRepository.build_rows(videos)
        range_name = GssVideoRepository.build_range(start_row, len(videos))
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
        # 呼び出し元(VideoService.add_new_videos → controller)が捕捉できる例外として送出する。
        raise GssWriteError(
            f"GSSへの書き込みが{max_attempts}回とも失敗しました({len(videos)}件の新規動画が未反映です): {last_error}"
        ) from last_error
