import datetime as dt
import logging
from configparser import ConfigParser
from datetime import datetime

from repositories.videos.csv_video_repository import CsvVideoRepository
from repositories.videos.gss_video_repository import GssVideoRepository
from repositories.videos.json_video_repository import JsonVideoRepository

logger_pro = logging.getLogger("production")


class CsvGssMismatchError(Exception):
    """CSVとGSSの最新動画が一致せず、ID採番がズレている疑いがある場合に送出する。"""


class VideoService:
    """Video Service"""

    @classmethod
    def normalize_title(cls, title: str) -> str:
        # タイトルに改行・連続空白が含まれると、CSVが複数行にまたがって見えたり
        # (Issue #1)、GSSのセルが複数行表示になったりするため、空白類
        # (改行・タブ・連続スペース等)を単一スペースに正規化して1行に収める。
        return " ".join(title.split())

    def __init__(self, json_repo=None, csv_repo=None, gss_repo=None):
        config_file = "config/config.ini"
        config = ConfigParser()
        config.read(config_file)

        self.json_repo = json_repo or JsonVideoRepository()
        self.csv_repo = csv_repo or CsvVideoRepository()
        self.gss_repo = gss_repo or GssVideoRepository()

    def retrieve_videos(self) -> tuple:
        # get json video data

        watch_history_json_data = self.json_repo.get_all()

        # retreive specific data
        videos = []
        video_ads = []
        videos_unable = []

        for w in watch_history_json_data:
            if "details" in w:
                video_ads.append(w)
                continue

            if "subtitles" not in w:
                videos_unable.append(w)
                continue

            title_prefix = w["title"].split()[0]
            if title_prefix != "Watched":
                continue

            title = VideoService.normalize_title(w["title"].lstrip("Watched "))

            if title == "Answered survey question":
                video_ads.append(w)
                continue

            channel = w["subtitles"][0]["name"]
            url = w["titleUrl"]
            # 2023-06-18T12:12:24.318Z -> 2023-06-18 12:12:24
            # 2023-06-12T21:33:12Z -> 2023-06-12 21:33:12
            timestamp_str = w["time"].replace("T", " ").strip("Z").split(".")[0]
            timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
            time_gap = dt.timedelta(hours=9)
            timestamp_jp = timestamp + time_gap

            videos.append([title, channel, url, timestamp_jp])

        logger_pro.info(f"videos: {len(videos)}")
        logger_pro.info(f"ads: {len(video_ads)}")
        logger_pro.info(f"unable: {len(videos_unable)}")

        return videos, video_ads, videos_unable

    def retrieve_new_videos(self, all_videos: list) -> list:
        # TODO: test case for if there is no data on csv

        # # get latest date
        latest_video = self.csv_repo.get_latest_video()

        if not latest_video:
            return all_videos

        latest_date_str = latest_video[0][-1]
        latest_date = datetime.strptime(latest_date_str, "%Y-%m-%d %H:%M:%S")

        new_videos = []
        for v in all_videos:
            timestamp = v[3]
            if timestamp > latest_date:
                new_videos.append(v)

        return new_videos

    @classmethod
    def get_csv_next_id(cls, latest_video: list) -> int:
        if not latest_video:
            return 1

        return int(latest_video[0][0]) + 1

    @classmethod
    def get_gss_next_id(cls, ids: list) -> int:
        if len(ids) == 1:
            return 1

        return int(ids[-1]) + 1

    def check_csv_gss_consistency(self, latest_csv: list) -> None:
        """CSVとGSSの最新動画のURLを突き合わせ、ID採番がズレていないかを確認する。

        CSVはファイル末尾行を読んで次のIDを決めるため、直前の実行の書き込みが
        (Dockerのbind mount越しに)まだ反映されていないタイミングで次の実行が
        始まると、GSS側と異なるIDが採番されうる(2027-01-01に実際に発生した事故の
        再発検知。.steering/20270101-csv-gss-diff-investigation/design.md参照)。

        `latest_csv`は呼び出し元(`add_new_videos`)が既に読んだ`get_latest_video()`の
        結果を渡す(ここで改めてCSV全体を読み直さないため。151k行規模のファイルを
        1回の実行で2回パースしないようにする配慮)。

        CSV・GSSの両方にまだデータが無い(初回実行)場合のみチェックをスキップする。
        片方にだけデータが無い状態は、ファイルが異常にリセットされた可能性がある
        ため不整合として扱う(安全側に倒す)。
        """
        csv_url = latest_csv[0][3] if latest_csv else None
        gss_url = self.gss_repo.get_latest_video_url()

        if csv_url is None and gss_url is None:
            return

        if csv_url != gss_url:
            raise CsvGssMismatchError(
                f"CSVとGSSの最新動画が一致しません(csv={csv_url}, gss={gss_url})。"
                "ID採番がズレている可能性があるため追記を中断しました。"
                "手動で両ストアの最新行を確認してください。"
            )

    def add_new_videos(self, videos) -> None:
        lv = self.csv_repo.get_latest_video()
        self.check_csv_gss_consistency(lv)

        csv_next_id = VideoService.get_csv_next_id(lv)

        ids = self.gss_repo.retrieve_column_values(2)
        gss_next_id = VideoService.get_gss_next_id(ids)
        gss_start_row = len(ids) + 1

        videos_to_gss = []
        for video in videos:
            video_to_csv = video.copy()
            video_to_csv.insert(0, csv_next_id)
            self.csv_repo.add(video_to_csv)
            csv_next_id += 1

            video_to_gss = video.copy()
            video_to_gss.insert(0, gss_next_id)
            videos_to_gss.append(video_to_gss)
            gss_next_id += 1

        self.gss_repo.add_many(videos_to_gss, gss_start_row)
