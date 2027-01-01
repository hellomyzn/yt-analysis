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
        # A列(1列目)は使わず、id以降をB列から書き込む既存のセル配置(id=2,title=3,
        # channel=4,url=5,timestamp=6)に合わせるため、先頭に空文字を1つ入れる。
        return [["", *(str(value) for value in video)] for video in videos]

    def add_many(self, videos: list) -> None:
        # 以前は動画1件ごとにupdate_cellを5回(列ごと)呼んでいたが、新規動画をまとめて
        # append_rowsで1回のAPI呼び出しに集約する(Issue #6)。append_rowsは既存データの
        # 直後に自動で追記するため、書き込み先の行番号を自前で計算する必要も無くなった。
        if not videos:
            return

        rows = GssVideoRepository.build_rows(videos)
        max_attempts = 2
        last_error = None

        for attempt in range(1, max_attempts + 1):
            try:
                self.ws.append_rows(rows, value_input_option="USER_ENTERED")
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
