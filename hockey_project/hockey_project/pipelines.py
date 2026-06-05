import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from re import sub

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem


class HockeyProjectPipeline:
    def __init__(self, database_path):
        self.database_path = Path(database_path)

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler.settings.get("SQLITE_DB_PATH", "data/palmares.sqlite"))

    def open_spider(self, spider=None):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.database_path)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.cursor = self.connection.cursor()
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hockey_standings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_key TEXT NOT NULL UNIQUE,
                team TEXT NOT NULL,
                team_slug TEXT NOT NULL,
                year INTEGER NOT NULL,
                wins INTEGER,
                losses INTEGER,
                ot_losses INTEGER,
                win_pct REAL,
                goals_for INTEGER,
                goals_against INTEGER,
                goal_diff INTEGER,
                win_pct_band TEXT,
                goal_diff_status TEXT,
                source_url TEXT,
                scraped_at TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                UNIQUE(team, year)
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS oscar_films (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_key TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                year INTEGER NOT NULL,
                awards INTEGER,
                nominations INTEGER,
                best_picture INTEGER,
                source_url TEXT,
                scraped_at TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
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
        team = self.clean_text(adapter.get("team"))
        year = self.to_int(adapter.get("year"))
        if not team or year is None:
            raise DropItem(f"Invalid hockey row: team={team!r}, year={year!r}")

        team_slug = self.slugify(team)
        wins = self.to_int(adapter.get("wins"))
        losses = self.to_int(adapter.get("losses"))
        ot_losses = self.to_int(adapter.get("ot_losses"))
        win_pct = self.to_float(adapter.get("win_pct"))
        goals_for = self.to_int(adapter.get("goals_for"))
        goals_against = self.to_int(adapter.get("goals_against"))
        goal_diff = self.to_int(adapter.get("goal_diff"))
        record_key = adapter.get("record_key") or f"hockey:{team_slug}:{year}"
        scraped_at = adapter.get("scraped_at") or self.utc_now()

        self.cursor.execute(
            """
            INSERT INTO hockey_standings (
                record_key,
                team,
                team_slug,
                year,
                wins,
                losses,
                ot_losses,
                win_pct,
                goals_for,
                goals_against,
                goal_diff,
                win_pct_band,
                goal_diff_status,
                source_url,
                scraped_at,
                first_seen_at,
                last_seen_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(record_key) DO UPDATE SET
                team = excluded.team,
                team_slug = excluded.team_slug,
                year = excluded.year,
                wins = excluded.wins,
                losses = excluded.losses,
                ot_losses = excluded.ot_losses,
                win_pct = excluded.win_pct,
                goals_for = excluded.goals_for,
                goals_against = excluded.goals_against,
                goal_diff = excluded.goal_diff,
                win_pct_band = excluded.win_pct_band,
                goal_diff_status = excluded.goal_diff_status,
                source_url = excluded.source_url,
                scraped_at = excluded.scraped_at,
                last_seen_at = excluded.last_seen_at
            """,
            (
                record_key,
                team,
                team_slug,
                year,
                wins,
                losses,
                ot_losses,
                win_pct,
                goals_for,
                goals_against,
                goal_diff,
                self.win_pct_band(win_pct),
                self.goal_diff_status(goal_diff),
                adapter.get("source_url"),
                scraped_at,
                scraped_at,
                scraped_at,
            ),
        )
        self.connection.commit()
        return item

    def process_oscar_film(self, adapter, item):
        title = self.clean_text(adapter.get("title"))
        year = self.to_int(adapter.get("year"))
        if not title or year is None:
            raise DropItem(f"Invalid oscar row: title={title!r}, year={year!r}")

        record_key = adapter.get("record_key") or f"oscar:{self.slugify(title)}:{year}"
        scraped_at = adapter.get("scraped_at") or self.utc_now()
        self.cursor.execute(
            """
            INSERT INTO oscar_films (
                record_key,
                title,
                year,
                awards,
                nominations,
                best_picture,
                source_url,
                scraped_at,
                first_seen_at,
                last_seen_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(record_key) DO UPDATE SET
                title = excluded.title,
                year = excluded.year,
                awards = excluded.awards,
                nominations = excluded.nominations,
                best_picture = excluded.best_picture,
                source_url = excluded.source_url,
                scraped_at = excluded.scraped_at,
                last_seen_at = excluded.last_seen_at
            """,
            (
                record_key,
                title,
                year,
                self.to_int(adapter.get("awards")),
                self.to_int(adapter.get("nominations")),
                self.to_bool(adapter.get("best_picture")),
                adapter.get("source_url"),
                scraped_at,
                scraped_at,
                scraped_at,
            ),
        )
        self.connection.commit()
        return item

    def close_spider(self, spider=None):
        self.connection.close()

    @staticmethod
    def clean_text(value):
        return " ".join((value or "").split())

    @staticmethod
    def slugify(value):
        slug = sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
        return slug or "unknown"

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

    @staticmethod
    def win_pct_band(value):
        if value is None:
            return None
        if value >= 0.6:
            return "elite"
        if value >= 0.5:
            return "positive"
        if value >= 0.4:
            return "average"
        return "weak"

    @staticmethod
    def goal_diff_status(value):
        if value is None:
            return None
        if value > 0:
            return "positive"
        if value < 0:
            return "negative"
        return "neutral"

    @staticmethod
    def utc_now():
        return datetime.now(timezone.utc).isoformat()
