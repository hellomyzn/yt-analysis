import csv
import logging
import os
from configparser import ConfigParser

from config import CSV_DIR_PATH

logger_pro = logging.getLogger("production")


class CsvVideoRepository(object):
    def __init__(self):
        config_file = "config/config.ini"
        CONFIG = ConfigParser()
        CONFIG.read(config_file)
        self.path = f"{CSV_DIR_PATH}/videos.csv"

    @classmethod
    def tail(cls, path: str, n: int) -> list:
        # csv.readerで読む(タイトルにカンマを含む行があると、素朴なsplit(',')では
        # 列がズレるため。2027-01-01のCSV/GSS差分調査で実データに3,345件の該当を確認済み)
        with open(path, "r", newline="", encoding="utf_8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        data_rows = rows[1:]  # skip header
        return data_rows[-n:] if data_rows else []

    def get_all(self) -> list:
        return []

    def get_latest_video(self) -> list:
        latest_video = CsvVideoRepository.tail(self.path, 1)
        return latest_video

    def add(self, video: int) -> None:
        with open(self.path, "a", encoding="utf_8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(video)
            f.flush()
            os.fsync(f.fileno())
        return None
