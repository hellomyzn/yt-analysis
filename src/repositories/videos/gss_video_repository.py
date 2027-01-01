import logging
import time
from configparser import ConfigParser

import gspread
from google.oauth2.service_account import Credentials

logger_pro = logging.getLogger("production")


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
        self.sleep_time_sec = 1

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

    def add(self, video: list, row: int) -> None:
        import requests

        for col, value in enumerate(video, start=2):
            try:
                self.ws.update_cell(row, col, str(value))
                time.sleep(self.sleep_time_sec)
            except gspread.exceptions.APIError as exc:
                print(f"API ERROR: {exc}")
                time.sleep(60)
                self.ws.update_cell(row, col, str(value))
                print(f"Successed: row: {row}, col: {col}, value: {value}")
                time.sleep(self.sleep_time_sec)
            except requests.exceptions.ConnectionError as exc:
                print(f"Connection Error: {exc}")
                time.sleep(60)
                self.ws.update_cell(row, col, str(value))
                print(f"Successed: row: {row}, col: {col}, value: {value}")
                time.sleep(self.sleep_time_sec)

        return None
