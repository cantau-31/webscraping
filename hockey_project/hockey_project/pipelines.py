# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
import sqlite3

from itemadapter import ItemAdapter


class HockeyProjectPipeline:
    def open_spider(self, spider=None):
        self.connection = sqlite3.connect("hockey.db")
        self.cursor = self.connection.cursor()
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hockey_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team TEXT NOT NULL,
                year INTEGER NOT NULL,
                wins INTEGER,
                losses INTEGER,
                ot_losses INTEGER,
                win_pct REAL,
                gf INTEGER,
                ga INTEGER,
                diff INTEGER,
                UNIQUE(team, year)
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS oscar_films (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                year INTEGER NOT NULL,
                awards INTEGER,
                nominations INTEGER,
                best_picture INTEGER,
                UNIQUE(title, year)
            )
            """
        )
        self.connection.commit()

    def process_item(self, item, spider=None):
        adapter = ItemAdapter(item)
        if "title" in adapter:
            return self.process_oscar_film(adapter, item)

        return self.process_hockey_stats(adapter, item)

    def process_hockey_stats(self, adapter, item):
        self.cursor.execute(
            """
            INSERT OR IGNORE INTO hockey_stats (
                team,
                year,
                wins,
                losses,
                ot_losses,
                win_pct,
                gf,
                ga,
                diff
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                adapter.get("team"),
                self.to_int(adapter.get("year")),
                self.to_int(adapter.get("wins")),
                self.to_int(adapter.get("losses")),
                self.to_int(adapter.get("ot_losses")),
                self.to_float(adapter.get("win_pct")),
                self.to_int(adapter.get("gf")),
                self.to_int(adapter.get("ga")),
                self.to_int(adapter.get("diff")),
            ),
        )
        self.connection.commit()
        return item

    def process_oscar_film(self, adapter, item):
        self.cursor.execute(
            """
            INSERT OR IGNORE INTO oscar_films (
                title,
                year,
                awards,
                nominations,
                best_picture
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                adapter.get("title"),
                self.to_int(adapter.get("year")),
                self.to_int(adapter.get("awards")),
                self.to_int(adapter.get("nominations")),
                self.to_bool(adapter.get("best_picture")),
            ),
        )
        self.connection.commit()
        return item

    def close_spider(self, spider=None):
        self.connection.close()

    @staticmethod
    def to_int(value):
        if value in (None, ""):
            return None
        return int(value)

    @staticmethod
    def to_float(value):
        if value in (None, ""):
            return None
        return float(value)

    @staticmethod
    def to_bool(value):
        return 1 if value else 0
