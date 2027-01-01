import csv
import logging
import os
from configparser import ConfigParser

from config import CSV_DIR_PATH

logger_pro = logging.getLogger("production")


class CsvSearchKeywordRepository(object):
    def __init__(self):
        config_file = "config/config.ini"
        CONFIG = ConfigParser()
        CONFIG.read(config_file)
        self.path = f"{CSV_DIR_PATH}/search_keywords.csv"

    @classmethod
    def tail(cls, path: str, n: int) -> list:
        # csv.readerで読む(キーワードにカンマを含む行があると、素朴なsplit(',')では
        # 列がズレるため。videosのCSVで実際に発生した事故と同じ対策を最初から踏襲する)
        with open(path, "r", newline="", encoding="utf_8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        data_rows = rows[1:]  # skip header
        return data_rows[-n:] if data_rows else []

    def get_latest_search_keyword(self) -> list:
        latest_search_keyword = CsvSearchKeywordRepository.tail(self.path, 1)
        return latest_search_keyword

    def add(self, search_keyword: list) -> None:
        with open(self.path, "a", encoding="utf_8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(search_keyword)
            f.flush()
            os.fsync(f.fileno())
        return None
